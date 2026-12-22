"""In-memory stand-ins for pywin32 and Sage COM objects.

The fakes model the IDispatch behaviour sage100 relies on (DISPID lookup,
Invoke flags, COM errors with EXCEPINFO) closely enough to test the
pure-Python layers. They are *not* evidence of real Sage behaviour; contract
and integration tests cover that on Windows.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sage100.com.backend import (
    DISPATCH_METHOD,
    DISPATCH_PROPERTYGET,
    DISPATCH_PROPERTYPUT,
    DISPATCH_PROPERTYPUTREF,
)
from sage100.com.hresult import (
    DISP_E_EXCEPTION,
    DISP_E_MEMBERNOTFOUND,
    DISP_E_UNKNOWNNAME,
    REGDB_E_CLASSNOTREG,
    RPC_E_CHANGED_MODE,
    ComErrorInfo,
)


class FakeComError(Exception):
    """Mimics pywintypes.com_error: args = (hresult, message, excepinfo, argerr)."""


def com_error(
    hresult: int,
    message: str = "",
    description: str | None = None,
    scode: int | None = None,
    argerr: int | None = None,
) -> FakeComError:
    excepinfo = None
    if description is not None or scode is not None:
        excepinfo = (0, "Objets100c", description, None, 0, scode)
    return FakeComError(hresult, message, excepinfo, argerr)


class NullDispatch:
    """Marker the fake backend returns for NOTHING."""

    def __repr__(self) -> str:
        return "<null dispatch>"


NULL = NullDispatch()


@dataclass
class Member:
    """A fake COM member. ``value`` for properties, ``method`` for methods."""

    value: Any = None
    method: Callable[..., Any] | None = None
    putref: bool = False  # accepts DISPATCH_PROPERTYPUTREF
    readonly: bool = False


@dataclass(eq=False)
class FakeDispatch:
    """A fake IDispatch object with case-insensitive members."""

    type_name: str = "IFake"
    iid: str | None = "{00000000-0000-0000-0000-000000000001}"
    typelib: str | None = "{LIB-OBJETS100C}"
    members: dict[str, Member] = field(default_factory=dict)
    log: list[tuple[str, int, tuple[Any, ...]]] = field(default_factory=list)
    #: When set, unknown members are created on demand and return auto(name, *args).
    auto: Callable[..., Any] | None = None

    def add(self, name: str, member: Member) -> FakeDispatch:
        self.members[name] = member
        return self

    def prop(self, name: str, value: Any = None, **kw: Any) -> FakeDispatch:
        return self.add(name, Member(value=value, **kw))

    def method(self, name: str, fn: Callable[..., Any]) -> FakeDispatch:
        return self.add(name, Member(method=fn))

    def __getitem__(self, name: str) -> Any:
        return self.members[name].value


class FakeBackend:
    """Implements sage100.com.backend.ComBackend in memory."""

    def __init__(self) -> None:
        self.classes: dict[str, Callable[[], FakeDispatch]] = {}
        self.init_depth: dict[int, int] = {}
        self.fail_initialize_with: int | None = None
        self.get_ids_calls = 0
        self.global_log: list[tuple[str, str, int, tuple[Any, ...]]] = []
        self._dispids: dict[str, int] = {}
        # type library key -> {enum name -> {constant name -> value}}
        self.enums: dict[str, dict[str, dict[str, int]]] = {"{LIB-OBJETS100C}": {}}
        self.typelib_calls = 0

    # -- apartment
    def co_initialize(self) -> None:
        if self.fail_initialize_with is not None:
            raise com_error(self.fail_initialize_with, "Cannot change thread mode")
        tid = threading.get_ident()
        self.init_depth[tid] = self.init_depth.get(tid, 0) + 1

    def co_uninitialize(self) -> None:
        tid = threading.get_ident()
        assert self.init_depth.get(tid, 0) > 0, "CoUninitialize without CoInitialize"
        self.init_depth[tid] -= 1

    def depth(self) -> int:
        return self.init_depth.get(threading.get_ident(), 0)

    # -- activation
    def register(self, clsid: str, factory: Callable[[], FakeDispatch]) -> None:
        self.classes[clsid.upper()] = factory

    def create_instance(self, clsid_or_progid: str) -> Any:
        factory = self.classes.get(clsid_or_progid.upper())
        if factory is None:
            raise com_error(REGDB_E_CLASSNOTREG, "Class not registered")
        return factory()

    # -- dispatch
    def _dispid_for(self, name: str) -> int:
        key = name.lower()
        if key not in self._dispids:
            self._dispids[key] = 1000 + len(self._dispids)
        return self._dispids[key]

    def _name_for(self, dispid: int) -> str:
        return next(k for k, v in self._dispids.items() if v == dispid)

    def get_ids_of_names(self, raw: Any, name: str) -> int:
        self.get_ids_calls += 1
        if raw.auto is not None and not any(k.lower() == name.lower() for k in raw.members):
            auto = raw.auto
            raw.method(name, lambda *args: auto(name, *args))
        if not any(k.lower() == name.lower() for k in raw.members):
            raise com_error(DISP_E_UNKNOWNNAME, "Unknown name.")
        return self._dispid_for(name)

    def invoke(self, raw: Any, dispid: int, flags: int, args: tuple[Any, ...]) -> Any:
        key = self._name_for(dispid)
        name, member = next((k, m) for k, m in raw.members.items() if k.lower() == key)
        raw.log.append((name, flags, args))
        self.global_log.append((raw.type_name, name, flags, args))
        if flags & (DISPATCH_PROPERTYPUT | DISPATCH_PROPERTYPUTREF):
            if member.readonly or member.method is not None:
                raise com_error(DISP_E_MEMBERNOTFOUND, "Member not found.")
            if flags & DISPATCH_PROPERTYPUTREF and not member.putref:
                raise com_error(DISP_E_MEMBERNOTFOUND, "Member not found.")
            (member.value,) = args
            return None
        assert flags == DISPATCH_METHOD | DISPATCH_PROPERTYGET
        if member.method is not None:
            return member.method(*args)
        if args:
            raise com_error(DISP_E_EXCEPTION, "Exception occurred.", "Property takes no args")
        return member.value

    def interface_key(self, raw: Any) -> str | None:
        return raw.iid  # type: ignore[no-any-return]

    def type_name(self, raw: Any) -> str | None:
        return raw.type_name  # type: ignore[no-any-return]

    def is_dispatch(self, value: Any) -> bool:
        return isinstance(value, FakeDispatch | NullDispatch)

    def null_dispatch(self) -> Any:
        return NULL

    def typelib_enums(self, raw: Any) -> tuple[str, dict[str, dict[str, int]]] | None:
        self.typelib_calls += 1
        if raw.typelib is None:
            return None
        return raw.typelib, self.enums.get(raw.typelib, {})

    def error_info(self, exc: BaseException) -> ComErrorInfo | None:
        if not isinstance(exc, FakeComError):
            return None
        hresult, message, excepinfo, argerr = exc.args
        return ComErrorInfo(
            hresult=hresult,
            message=message,
            description=excepinfo[2] if excepinfo else None,
            source=excepinfo[1] if excepinfo else None,
            scode=excepinfo[5] if excepinfo else None,
            argerr=argerr,
        )


# ------------------------------------------------------------ Sage-like fakes
CPTA_CLSID = "{309DE0FB-9FB8-4F4E-8295-CC60C60DAA33}"
CIAL_CLSID = "{ED0EC116-16B8-44CC-A68A-41BF6E15EB3F}"


def make_loggable() -> FakeDispatch:
    d = FakeDispatch(type_name="IBILoggable", iid="{IID-LOGGABLE}")
    d.prop("UserName", "<Administrateur>").prop("UserPwd", "")
    d.prop("IsLogged", True, readonly=True).prop("IsAdministrator", True, readonly=True)
    return d


def make_application(
    type_name: str,
    *,
    open_error: FakeComError | None = None,
    close_error: FakeComError | None = None,
    stays_closed: bool = False,
) -> FakeDispatch:
    """A fake BSCPTAApplication100c / BSCIALApplication100c."""
    app = FakeDispatch(type_name=type_name, iid=f"{{IID-{type_name}}}")
    loggable = make_loggable()
    app.prop("Name", "").prop("CompanyServer", "").prop("CompanyDatabaseName", "")
    app.prop("Loggable", loggable, readonly=True)
    app.prop("IsOpen", False, readonly=True)
    app.prop("CptaApplication", None, putref=True)

    def open_() -> None:
        if open_error is not None:
            raise open_error
        if not stays_closed:
            app.members["IsOpen"].value = True

    def close() -> None:
        if close_error is not None:
            raise close_error
        app.members["IsOpen"].value = False

    app.method("Open", open_).method("Close", close)
    return app


__all__ = [
    "CIAL_CLSID",
    "CPTA_CLSID",
    "NULL",
    "RPC_E_CHANGED_MODE",
    "FakeBackend",
    "FakeComError",
    "FakeDispatch",
    "Member",
    "com_error",
    "make_application",
    "make_loggable",
]


# ------------------------------------------------------- business fakes (3a)
SAGE_ENUMS: dict[str, dict[str, int]] = {
    # Values are arbitrary on purpose: sage100 must read them from the typelib.
    "JournalType": {
        "JournalTypeVente": 10,
        "JournalTypeAchat": 11,
        "JournalTypeTresorerie": 12,
        "JournalTypeGeneral": 13,
        "JournalTypeSituation": 14,
    },
    "TiersType": {
        "TiersTypeClient": 20,
        "TiersTypeFournisseur": 21,
        "TiersTypeSalarie": 22,
        "TiersTypeAutre": 23,
    },
    "CompteGType": {"CompteGTypeDetail": 30, "CompteGTypeTotal": 31},
    "FamilleType": {"FamilleTypeDetail": 40, "FamilleTypeTotal": 41, "FamilleTypeCentral": 42},
    "SuiviStockType": {"SuiviStockTypeAucun": 50, "SuivistockTypeSerie": 51},
}


def make_collection(items: list[FakeDispatch]) -> FakeDispatch:
    """A fake IBICollection (1-based Item)."""
    col = FakeDispatch(type_name="IBICollection", iid="{IID-IBICollection}")
    col.method("Count", lambda: len(items))

    def item(index: int) -> FakeDispatch:
        if not 1 <= index <= len(items):
            raise com_error(DISP_E_EXCEPTION, "Exception", "Index hors limites")
        return items[index - 1]

    col.method("Item", item)
    return col


def make_record(type_name: str, **fields: Any) -> FakeDispatch:
    """A fake persistent object with the given Sage properties."""
    rec = FakeDispatch(type_name=type_name, iid=f"{{IID-{type_name}}}")
    rec.prop("IsModified", False, readonly=True).prop("IsPersistant", True, readonly=True)
    rec.method("Read", lambda: None).method("Refresh", lambda: None)
    for name, value in fields.items():
        if callable(value) and not isinstance(value, FakeDispatch):
            rec.method(name, value)
        else:
            rec.prop(name, value)
    return rec


def make_factory(
    type_name: str,
    records: dict[str, FakeDispatch],
    *,
    exist: str = "ExistNumero",
    read: str = "ReadNumero",
    extra: dict[str, Callable[..., Any]] | None = None,
) -> FakeDispatch:
    """A fake factory keyed by one string (``ExistNumero``/``ReadNumero`` style)."""
    fac = FakeDispatch(type_name=type_name, iid=f"{{IID-{type_name}}}")
    fac.method(exist, lambda key: key in records)

    def read_one(key: str) -> FakeDispatch:
        if key not in records:
            raise com_error(DISP_E_EXCEPTION, "Exception", f"{key} : enregistrement inexistant")
        return records[key]

    fac.method(read, read_one)
    fac.method("List", lambda: make_collection(list(records.values())))
    fac.method("ListForward", lambda: make_collection(list(records.values())))
    for name, fn in (extra or {}).items():
        fac.method(name, fn)
    return fac
