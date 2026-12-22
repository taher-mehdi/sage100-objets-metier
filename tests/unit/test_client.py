from __future__ import annotations

import gc
import logging
import threading
from pathlib import Path

import pytest

from sage100 import (
    CommercialApplication,
    CompanyLocation,
    Credentials,
    SageConfigurationError,
    SageConnectionError,
    SageInstallationError,
    SageThreadingError,
    open_accounting,
    open_commercial,
)
from sage100.com.backend import DISPATCH_PROPERTYPUTREF
from sage100.com.hresult import DISP_E_EXCEPTION
from sage100.discovery import DictRegistry, RegistryView, discover

from fakes import (
    CIAL_CLSID,
    CPTA_CLSID,
    FakeBackend,
    FakeDispatch,
    com_error,
    make_application,
)

MAE = r"C:\Sage\Data\BIJOU.mae"
GCM = r"C:\Sage\Data\BIJOU.gcm"


@pytest.fixture
def apps(backend: FakeBackend) -> dict[str, FakeDispatch]:
    created: dict[str, FakeDispatch] = {}

    def factory(type_name: str):  # type: ignore[no-untyped-def]
        def make() -> FakeDispatch:
            created[type_name] = make_application(type_name)
            return created[type_name]

        return make

    backend.register(CPTA_CLSID, factory("BSCPTAApplication100c"))
    backend.register(CIAL_CLSID, factory("BSCIALApplication100c"))
    return created


def names(app: FakeDispatch) -> list[str]:
    return [entry[0] for entry in app.log]


# ----------------------------------------------------------- accounting
def test_open_accounting_sequence(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    with open_accounting(
        MAE, credentials=Credentials("USER1", "1234"), clsid=CPTA_CLSID, backend=backend
    ) as cpta:
        assert backend.depth() == 1
        app = apps["BSCPTAApplication100c"]
        assert app["Name"] == MAE
        loggable = app["Loggable"]
        assert loggable["UserName"] == "USER1"
        assert loggable["UserPwd"] == "1234"
        assert names(app)[-2:] == ["Open", "IsOpen"]
        assert cpta.is_open
        assert cpta.name == MAE
        assert cpta.loggable.user_name == "USER1"
        assert cpta.loggable.is_logged
        assert cpta.loggable.is_administrator
        assert cpta.raw.type_name == "BSCPTAApplication100c"
        assert "open" in repr(cpta)
    assert cpta.closed
    assert names(app)[-1] == "Close"
    assert backend.depth() == 0
    assert "closed" in repr(cpta)


def test_open_accounting_without_credentials_leaves_loggable_alone(
    backend: FakeBackend, apps: dict[str, FakeDispatch]
) -> None:
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=backend):
        assert apps["BSCPTAApplication100c"]["Loggable"].log == []


def test_open_accounting_sql_location(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    with open_accounting(server="SRV\\SAGE", database="BIJOU", clsid=CPTA_CLSID, backend=backend):
        app = apps["BSCPTAApplication100c"]
        assert app["CompanyServer"] == "SRV\\SAGE"
        assert app["CompanyDatabaseName"] == "BIJOU"
        assert app["Name"] == ""


def test_open_accepts_pathlike(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    with open_accounting(Path("bijou.mae"), clsid=CPTA_CLSID, backend=backend) as cpta:
        assert cpta.location.path == "bijou.mae"


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"path": MAE, "server": "S", "database": "D"}, {"server": "S"}, {"path": "  "}],
)
def test_invalid_location(backend: FakeBackend, kwargs: dict[str, str]) -> None:
    with pytest.raises(SageConfigurationError):
        open_accounting(clsid=CPTA_CLSID, backend=backend, **kwargs)  # type: ignore[arg-type]
    assert backend.depth() == 0


def test_open_failure_cleans_up(backend: FakeBackend) -> None:
    backend.register(
        CPTA_CLSID,
        lambda: make_application(
            "BSCPTAApplication100c",
            open_error=com_error(DISP_E_EXCEPTION, "Exception", "Accès refusé"),
        ),
    )
    with pytest.raises(SageConnectionError, match="Accès refusé") as info:
        open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    assert info.value.operation == "BSCPTAApplication100c.Open"
    assert backend.depth() == 0


def test_open_returns_but_not_open(backend: FakeBackend) -> None:
    backend.register(
        CPTA_CLSID, lambda: make_application("BSCPTAApplication100c", stays_closed=True)
    )
    with pytest.raises(SageConnectionError, match="not open"):
        open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    assert backend.depth() == 0


def test_class_not_registered(backend: FakeBackend) -> None:
    with pytest.raises(SageInstallationError):
        open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    assert backend.depth() == 0


def test_clsid_from_installation(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    reg = DictRegistry(
        {
            RegistryView.WOW64_32: {
                "Objets100c.Cpta.Stream\\CLSID": {"": CPTA_CLSID},
                f"CLSID\\{CPTA_CLSID}\\LocalServer32": {"": "server.exe"},
            }
        }
    )
    with open_accounting(MAE, installation=discover(reg), backend=backend) as cpta:
        assert cpta.is_open


def test_close_is_idempotent_and_blocks_further_use(
    backend: FakeBackend, apps: dict[str, FakeDispatch]
) -> None:
    cpta = open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    raw = cpta.raw
    cpta.close()
    cpta.close()
    with pytest.raises(SageConnectionError, match="closed"):
        _ = cpta.is_open
    with pytest.raises(SageConnectionError, match="closed"):
        raw.get("Name")
    assert names(apps["BSCPTAApplication100c"]).count("Close") == 1


def test_close_error_still_releases(backend: FakeBackend) -> None:
    backend.register(
        CPTA_CLSID,
        lambda: make_application(
            "BSCPTAApplication100c", close_error=com_error(DISP_E_EXCEPTION, "x", "Busy")
        ),
    )
    cpta = open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    with pytest.raises(SageConnectionError, match="Busy"):
        cpta.close()
    assert cpta.closed
    assert backend.depth() == 0


def test_use_from_other_thread(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    errors: list[BaseException] = []
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=backend) as cpta:

        def worker() -> None:
            try:
                _ = cpta.is_open
            except BaseException as exc:
                errors.append(exc)

        t = threading.Thread(target=worker)
        t.start()
        t.join()
    assert isinstance(errors[0], SageThreadingError)


def test_unclosed_application_warns(backend: FakeBackend, apps: dict[str, FakeDispatch]) -> None:
    cpta = open_accounting(MAE, clsid=CPTA_CLSID, backend=backend)
    with pytest.warns(ResourceWarning, match="not closed"):
        cpta.__del__()
    cpta._dispatch = None  # keep the real finaliser quiet
    gc.collect()
    # Leave the fake apartment balanced for the following tests.
    backend.init_depth.clear()


def test_password_never_logged_or_repr(
    backend: FakeBackend, apps: dict[str, FakeDispatch], caplog: pytest.LogCaptureFixture
) -> None:
    secret = "S3cr3t-Pa55"
    creds = Credentials("USER1", secret)
    assert secret not in repr(creds)
    assert secret not in str(creds)
    with (
        caplog.at_level(logging.DEBUG, logger="sage100"),
        open_accounting(MAE, credentials=creds, clsid=CPTA_CLSID, backend=backend),
    ):
        pass
    assert secret not in caplog.text
    assert "UserPwd" in caplog.text  # the member name is logged, the value is not


# ----------------------------------------------------------- commercial
def test_open_commercial_follows_documented_sequence(
    backend: FakeBackend, apps: dict[str, FakeDispatch]
) -> None:
    with open_commercial(
        GCM,
        accounting_path=MAE,
        credentials=Credentials("USER1", "1234"),
        accounting_clsid=CPTA_CLSID,
        commercial_clsid=CIAL_CLSID,
        backend=backend,
    ) as cial:
        cpta_app = apps["BSCPTAApplication100c"]
        cial_app = apps["BSCIALApplication100c"]
        # The accounting object is configured but never opened directly.
        assert "Open" not in names(cpta_app)
        assert cpta_app["Name"] == MAE
        assert cpta_app["Loggable"]["UserName"] == "USER1"
        # Linked by reference before the commercial database is opened.
        link = cial_app.log[0]
        assert link[0] == "CptaApplication"
        assert link[1] == DISPATCH_PROPERTYPUTREF
        assert cial_app["CptaApplication"] is cpta_app
        order = names(cial_app)
        assert order.index("CptaApplication") < order.index("Name") < order.index("Open")
        assert cial_app["Name"] == GCM
        assert isinstance(cial, CommercialApplication)
        assert cial.accounting.location.path == MAE
        with pytest.raises(SageConnectionError, match="commercial application"):
            cial.accounting.close()
    assert cial.closed
    assert cial.accounting.closed
    assert names(apps["BSCIALApplication100c"])[-1] == "Close"
    assert "Close" not in names(apps["BSCPTAApplication100c"])
    assert backend.depth() == 0


def test_open_commercial_separate_accounting_credentials(
    backend: FakeBackend, apps: dict[str, FakeDispatch]
) -> None:
    with open_commercial(
        GCM,
        accounting_path=MAE,
        credentials=Credentials("CIAL_USER", "a"),
        accounting_credentials=Credentials("CPTA_USER", "b"),
        accounting_clsid=CPTA_CLSID,
        commercial_clsid=CIAL_CLSID,
        backend=backend,
    ):
        assert apps["BSCPTAApplication100c"]["Loggable"]["UserName"] == "CPTA_USER"
        assert apps["BSCIALApplication100c"]["Loggable"]["UserName"] == "CIAL_USER"


def test_open_commercial_failure_cleans_up(backend: FakeBackend) -> None:
    backend.register(CPTA_CLSID, lambda: make_application("BSCPTAApplication100c"))
    backend.register(
        CIAL_CLSID,
        lambda: make_application(
            "BSCIALApplication100c",
            open_error=com_error(DISP_E_EXCEPTION, "x", "Base comptable introuvable"),
        ),
    )
    with pytest.raises(SageConnectionError, match="introuvable"):
        open_commercial(
            GCM,
            accounting_path=MAE,
            accounting_clsid=CPTA_CLSID,
            commercial_clsid=CIAL_CLSID,
            backend=backend,
        )
    assert backend.depth() == 0


def test_open_commercial_requires_accounting_location(backend: FakeBackend) -> None:
    with pytest.raises(SageConfigurationError):
        open_commercial(GCM, backend=backend)


# --------------------------------------------------------------- config
def test_credentials_from_env() -> None:
    creds = Credentials.from_env(environ={"SAGE100_USER": "u", "SAGE100_PASSWORD": "p"})
    assert creds == Credentials("u", "p")
    assert Credentials.from_env(environ={}) == Credentials()
    assert "password=None" in repr(Credentials("u"))


def test_company_location_describe() -> None:
    assert CompanyLocation(path=MAE).describe() == MAE
    assert CompanyLocation(server="S", database="D").describe() == "S/D"
