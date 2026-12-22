"""Opening and closing Sage 100 company databases.

The opening sequences follow the Sage 100 Objets Métiers reference (v12):

* Accounting: create ``BSCPTAApplication100c``, set ``Name`` (or
  ``CompanyServer``/``CompanyDatabaseName``), set ``UserName``/``UserPwd`` on
  its ``IBILoggable`` interface when needed, then call ``Open()``.
* Commercial: configure an accounting object the same way *without opening
  it*, assign it to ``BSCIALApplication100c.CptaApplication``, configure the
  commercial object, then call ``Open()`` on it. That opens both databases;
  ``Close()`` on the commercial object closes both.

Each opened application owns a COM apartment on the calling thread and must
be used and closed on that thread. Use the objects as context managers so
they are closed deterministically.
"""

from __future__ import annotations

import logging
import os
import warnings
from types import TracebackType
from typing import Any, ClassVar, Self, TypeVar

from sage100.com.activation import create_object
from sage100.com.backend import ComBackend
from sage100.com.dispatch import ComDispatch
from sage100.com.lifecycle import ComScope
from sage100.com.runtime import ComApartment
from sage100.config import CompanyLocation, Credentials
from sage100.discovery.installation import SageInstallation, SageModule, discover
from sage100.exceptions import SageComError, SageConnectionError
from sage100.modules.accounting import (
    CurrencyFactory,
    CustomerFactory,
    GeneralAccountFactory,
    JournalFactory,
    SupplierFactory,
    TaxFactory,
    ThirdPartyFactory,
)
from sage100.modules.commercial import ArticleFactory, DepotFactory, FamilyFactory
from sage100.objects.factory import Factory

__all__ = [
    "AccountingApplication",
    "CommercialApplication",
    "Loggable",
    "SageApplication",
    "open_accounting",
    "open_commercial",
]

logger = logging.getLogger("sage100")

F = TypeVar("F", bound=Factory[Any])


class Loggable:
    """Read-only view of the ``IBILoggable`` interface of an open application."""

    __slots__ = ("_dispatch",)

    def __init__(self, dispatch: ComDispatch) -> None:
        self._dispatch = dispatch

    @property
    def user_name(self) -> str:
        """Sage user name used for the connection (``UserName``)."""
        return str(self._dispatch.get("UserName"))

    @property
    def is_logged(self) -> bool:
        """Whether the user is authenticated (``IsLogged``)."""
        return bool(self._dispatch.get("IsLogged"))

    @property
    def is_administrator(self) -> bool:
        """Whether the user has administrator rights (``IsAdministrator``)."""
        return bool(self._dispatch.get("IsAdministrator"))


class SageApplication:
    """Common behaviour of the accounting and commercial application objects.

    Instances are created by :func:`open_accounting` and
    :func:`open_commercial`; do not instantiate them directly.
    """

    MODULE: ClassVar[SageModule]

    def __init__(
        self,
        dispatch: ComDispatch,
        *,
        apartment: ComApartment | None,
        location: CompanyLocation,
    ) -> None:
        self._dispatch: ComDispatch | None = dispatch
        self._apartment = apartment
        self._location = location
        self._linked = False
        self._factories: dict[str, Factory[Any]] = {}

    # --------------------------------------------------------------- state
    @property
    def scope(self) -> ComScope:
        """Thread and lifetime owner of every object obtained from this application."""
        return self._live("scope").scope

    @property
    def closed(self) -> bool:
        """Whether :meth:`close` has run (or the owning connection was closed)."""
        return self._dispatch is None or self._dispatch.scope.closed

    @property
    def location(self) -> CompanyLocation:
        """The company database this application was opened on."""
        return self._location

    @property
    def raw(self) -> ComDispatch:
        """The underlying application object, for members not wrapped yet.

        Calls made through it are thread-checked and error-mapped, but their
        names and argument types are not verified by this package.
        """
        return self._live("raw")

    def _live(self, operation: str) -> ComDispatch:
        if self._dispatch is None:
            raise SageConnectionError(
                f"The {self.MODULE.value} connection is closed.", operation=operation
            )
        self._dispatch.scope.check(operation)
        return self._dispatch

    # ---------------------------------------------------------- properties
    @property
    def name(self) -> str:
        """Value of the application's ``Name`` property (company file path)."""
        return str(self._live("Name").get("Name"))

    @property
    def is_open(self) -> bool:
        """``IsOpen``: whether Sage reports the database as open."""
        return bool(self._live("IsOpen").get("IsOpen"))

    @property
    def loggable(self) -> Loggable:
        """The ``IBILoggable`` interface (current user information)."""
        app = self._live("Loggable")
        return Loggable(app.wrap(app.get("Loggable"), "IBILoggable"))

    def _factory(self, member: str, factory_type: type[F]) -> F:
        """Return the factory exposed by application property ``member``.

        Factories are created once per connection (they belong to the
        application object) and released when the connection closes.
        """
        app = self._live(member)
        cached = self._factories.get(member)
        if cached is None:
            cached = factory_type.wrap(app, app.get(member))
            self._factories[member] = cached
        return cached  # type: ignore[return-value]

    # ------------------------------------------------------------ lifetime
    def close(self) -> None:
        """Close the database and release COM resources. Idempotent.

        Must be called on the thread that opened the application.

        Raises:
            SageConnectionError: Sage reported an error while closing, or this
                is the accounting company linked to a commercial application
                (close the commercial application instead).
        """
        if self._linked and not self.closed:
            raise SageConnectionError(
                "This accounting company was opened through a commercial application.",
                operation="close",
                hint="Close the CommercialApplication; Sage closes both databases.",
            )
        dispatch = self._dispatch
        if dispatch is None or dispatch.scope.closed:
            self._dispatch = None
            return
        dispatch.scope.check("close")
        try:
            if dispatch.get("IsOpen"):
                dispatch.call("Close")
        except SageComError as exc:
            raise SageConnectionError(
                f"Sage reported an error while closing {self._location.describe()}: {exc.message}",
                operation=f"{self.MODULE.class_name}.Close",
            ) from exc
        finally:
            self._release()
            dispatch.scope.mark_closed()
            self._dispatch = None
            if self._apartment is not None:
                self._apartment.exit()
                self._apartment = None
            logger.info("Closed %s company %s", self.MODULE.value, self._location.describe())

    def _release(self) -> None:
        for factory in self._factories.values():
            factory.release()
        self._factories.clear()
        if self._dispatch is not None:
            self._dispatch.release()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def __del__(self) -> None:
        # Never call COM from a finaliser: it may run on another thread or
        # during interpreter shutdown. Warn so leaks are visible.
        if (
            getattr(self, "_dispatch", None) is not None
            and not getattr(self, "_linked", False)
            and not self.closed
        ):
            warnings.warn(
                f"{type(self).__name__} for {self._location.describe()} was not closed; "
                "use it as a context manager or call close().",
                ResourceWarning,
                stacklevel=1,
            )

    def __repr__(self) -> str:
        state = "closed" if self.closed else "open"
        return f"<{type(self).__name__} {self._location.describe()!r} ({state})>"


class AccountingApplication(SageApplication):
    """An open accounting company (``BSCPTAApplication100c``, ``.mae``)."""

    MODULE = SageModule.ACCOUNTING

    @property
    def journals(self) -> JournalFactory:
        """Journals (``FactoryJournal``)."""
        return self._factory("FactoryJournal", JournalFactory)

    @property
    def accounts(self) -> GeneralAccountFactory:
        """General accounts (``FactoryCompteG``)."""
        return self._factory("FactoryCompteG", GeneralAccountFactory)

    @property
    def third_parties(self) -> ThirdPartyFactory:
        """All third parties (``FactoryTiers``)."""
        return self._factory("FactoryTiers", ThirdPartyFactory)

    @property
    def customers(self) -> CustomerFactory:
        """Customers (``FactoryClient``)."""
        return self._factory("FactoryClient", CustomerFactory)

    @property
    def suppliers(self) -> SupplierFactory:
        """Suppliers (``FactoryFournisseur``)."""
        return self._factory("FactoryFournisseur", SupplierFactory)

    @property
    def currencies(self) -> CurrencyFactory:
        """Currencies (``FactoryDevise``)."""
        return self._factory("FactoryDevise", CurrencyFactory)

    @property
    def taxes(self) -> TaxFactory:
        """Taxes (``FactoryTaxe``)."""
        return self._factory("FactoryTaxe", TaxFactory)


class CommercialApplication(SageApplication):
    """An open commercial company (``BSCIALApplication100c``, ``.gcm``).

    Opening it also opens the linked accounting company, available as
    :attr:`accounting`. Closing it closes both.
    """

    MODULE = SageModule.COMMERCIAL

    def __init__(
        self,
        dispatch: ComDispatch,
        *,
        apartment: ComApartment | None,
        location: CompanyLocation,
        accounting: AccountingApplication,
    ) -> None:
        super().__init__(dispatch, apartment=apartment, location=location)
        self._accounting = accounting
        accounting._linked = True

    @property
    def accounting(self) -> AccountingApplication:
        """The linked accounting company opened together with this one.

        It becomes closed when this commercial application is closed.
        """
        return self._accounting

    @property
    def articles(self) -> ArticleFactory:
        """Articles (``FactoryArticle``)."""
        return self._factory("FactoryArticle", ArticleFactory)

    @property
    def families(self) -> FamilyFactory:
        """Article families (``FactoryFamille``)."""
        return self._factory("FactoryFamille", FamilyFactory)

    @property
    def depots(self) -> DepotFactory:
        """Depots (``FactoryDepot``)."""
        return self._factory("FactoryDepot", DepotFactory)

    def _release(self) -> None:
        self._accounting._release()
        self._accounting._dispatch = None
        super()._release()


# ---------------------------------------------------------------- helpers
def _configure(
    app: ComDispatch, location: CompanyLocation, credentials: Credentials | None
) -> None:
    if location.path:
        app.set("Name", location.path)
    else:
        app.set("CompanyServer", location.server)
        app.set("CompanyDatabaseName", location.database)
    if credentials is not None and (credentials.username or credentials.password):
        loggable = app.wrap(app.get("Loggable"), "IBILoggable")
        try:
            if credentials.username is not None:
                loggable.set("UserName", credentials.username)
            if credentials.password is not None:
                loggable.set("UserPwd", credentials.password)
        finally:
            loggable.release()


def _open(app: ComDispatch, module: SageModule, location: CompanyLocation) -> None:
    try:
        app.call("Open")
    except SageComError as exc:
        raise SageConnectionError(
            f"Sage could not open {location.describe()}: {exc.message}",
            operation=f"{module.class_name}.Open",
            hint=(
                "Check the path, that the company is not locked exclusively, the user "
                "name and password, and that the database version matches the runtime."
            ),
        ) from exc
    if not app.get("IsOpen"):
        raise SageConnectionError(
            f"Open() returned but Sage reports {location.describe()} as not open.",
            operation=f"{module.class_name}.Open",
        )


def _resolve_clsid(
    module: SageModule, clsid: str | None, installation: SageInstallation | None
) -> str:
    if clsid:
        return clsid
    return (installation or discover()).require(module).clsid


def open_accounting(
    path: str | os.PathLike[str] | None = None,
    *,
    server: str | None = None,
    database: str | None = None,
    credentials: Credentials | None = None,
    clsid: str | None = None,
    installation: SageInstallation | None = None,
    backend: ComBackend | None = None,
) -> AccountingApplication:
    r"""Open an accounting company (``.mae``) and return it.

    Example (illustrative; requires Windows, 32-bit Python and Sage):
        >>> from sage100 import Credentials, open_accounting
        >>> with open_accounting(
        ...     r"C:\Sage\Data\BIJOU.mae", credentials=Credentials.from_env()
        ... ) as cpta:  # doctest: +SKIP
        ...     print(cpta.loggable.user_name)

    Args:
        path: Path to the ``.mae`` file. Mutually exclusive with
            ``server``/``database``.
        server: SQL Server instance (``CompanyServer``).
        database: SQL database name (``CompanyDatabaseName``).
        credentials: Sage user; omit for unprotected databases.
        clsid: Explicit CLSID or ProgID; skips registry discovery.
        installation: A previous :func:`~sage100.discover` result to use.
        backend: COM backend override (tests).

    Raises:
        SageConfigurationError: Invalid location arguments.
        SageInstallationError: Sage is not installed or not loadable here.
        SageConnectionError: Sage refused to open the company.
    """
    location = CompanyLocation.coerce(path, server, database)
    apartment = ComApartment(backend)
    apartment.enter()
    scope = ComScope(apartment.backend, SageModule.ACCOUNTING.value)
    app: ComDispatch | None = None
    try:
        target = _resolve_clsid(SageModule.ACCOUNTING, clsid, installation)
        app = create_object(target, scope, label=SageModule.ACCOUNTING.class_name)
        _configure(app, location, credentials)
        _open(app, SageModule.ACCOUNTING, location)
    except BaseException:
        if app is not None:
            app.release()
        scope.mark_closed()
        apartment.exit()
        raise
    logger.info("Opened accounting company %s", location.describe())
    return AccountingApplication(app, apartment=apartment, location=location)


def open_commercial(
    path: str | os.PathLike[str] | None = None,
    *,
    accounting_path: str | os.PathLike[str] | None = None,
    server: str | None = None,
    database: str | None = None,
    accounting_server: str | None = None,
    accounting_database: str | None = None,
    credentials: Credentials | None = None,
    accounting_credentials: Credentials | None = None,
    accounting_clsid: str | None = None,
    commercial_clsid: str | None = None,
    installation: SageInstallation | None = None,
    backend: ComBackend | None = None,
) -> CommercialApplication:
    r"""Open a commercial company (``.gcm``) together with its accounting company.

    Example (illustrative; requires Windows, 32-bit Python and Sage):
        >>> with open_commercial(
        ...     r"C:\Sage\Data\BIJOU.gcm",
        ...     accounting_path=r"C:\Sage\Data\BIJOU.mae",
        ...     credentials=Credentials.from_env(),
        ... ) as cial:  # doctest: +SKIP
        ...     print(cial.is_open, cial.accounting.is_open)

    Args:
        path: Path to the ``.gcm`` file (or use ``server``/``database``).
        accounting_path: Path to the linked ``.mae`` file (or use
            ``accounting_server``/``accounting_database``).
        server: SQL Server instance of the commercial database.
        database: SQL database name of the commercial database.
        accounting_server: SQL Server instance of the accounting database.
        accounting_database: SQL database name of the accounting database.
        credentials: Sage user for the commercial database.
        accounting_credentials: Sage user for the accounting database;
            defaults to ``credentials``.
        accounting_clsid: Explicit CLSID/ProgID for ``BSCPTAApplication100c``.
        commercial_clsid: Explicit CLSID/ProgID for ``BSCIALApplication100c``.
        installation: A previous :func:`~sage100.discover` result to use.
        backend: COM backend override (tests).

    Raises:
        SageConfigurationError: Invalid location arguments.
        SageInstallationError: Sage is not installed or not loadable here.
        SageConnectionError: Sage refused to open the companies.
    """
    location = CompanyLocation.coerce(path, server, database)
    cpta_location = CompanyLocation.coerce(accounting_path, accounting_server, accounting_database)
    if accounting_credentials is None:
        accounting_credentials = credentials
    apartment = ComApartment(backend)
    apartment.enter()
    scope = ComScope(apartment.backend, SageModule.COMMERCIAL.value)
    cpta: ComDispatch | None = None
    cial: ComDispatch | None = None
    try:
        if installation is None and not (accounting_clsid and commercial_clsid):
            installation = discover()
        cpta = create_object(
            _resolve_clsid(SageModule.ACCOUNTING, accounting_clsid, installation),
            scope,
            label=SageModule.ACCOUNTING.class_name,
        )
        _configure(cpta, cpta_location, accounting_credentials)
        cial = create_object(
            _resolve_clsid(SageModule.COMMERCIAL, commercial_clsid, installation),
            scope,
            label=SageModule.COMMERCIAL.class_name,
        )
        cial.set("CptaApplication", cpta)
        _configure(cial, location, credentials)
        _open(cial, SageModule.COMMERCIAL, location)
    except BaseException:
        for obj in (cial, cpta):
            if obj is not None:
                obj.release()
        scope.mark_closed()
        apartment.exit()
        raise
    logger.info(
        "Opened commercial company %s with accounting %s",
        location.describe(),
        cpta_location.describe(),
    )
    accounting = AccountingApplication(cpta, apartment=None, location=cpta_location)
    return CommercialApplication(
        cial, apartment=apartment, location=location, accounting=accounting
    )
