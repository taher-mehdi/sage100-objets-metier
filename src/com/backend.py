"""The thin boundary between sage100 and the COM implementation (pywin32).

Everything above this module talks to a :class:`ComBackend`. The production
backend wraps ``pythoncom``/``pywintypes``; unit tests substitute a fake one so
the rest of the package can be tested on any platform without Sage.

Only this module imports pywin32, and only lazily, so ``import sage100`` works on
Linux and macOS (useful for documentation builds and static analysis).
"""

from __future__ import annotations

import sys
from functools import cache
from typing import Any, Protocol, runtime_checkable

from sage100.com.hresult import ComErrorInfo
from sage100.exceptions import SageInstallationError

__all__ = [
    "DISPATCH_METHOD",
    "DISPATCH_PROPERTYGET",
    "DISPATCH_PROPERTYPUT",
    "DISPATCH_PROPERTYPUTREF",
    "ComBackend",
    "Pywin32Backend",
    "default_backend",
]

# IDispatch::Invoke flags (oaidl.h). Stable Windows ABI constants.
DISPATCH_METHOD = 0x1
DISPATCH_PROPERTYGET = 0x2
DISPATCH_PROPERTYPUT = 0x4
DISPATCH_PROPERTYPUTREF = 0x8


@runtime_checkable
class ComBackend(Protocol):
    """Operations sage100 needs from a COM implementation.

    ``raw`` objects passed around are opaque IDispatch handles owned by the
    backend (``PyIDispatch`` for pywin32).
    """

    def co_initialize(self) -> None:
        """Enter a single-threaded apartment on the calling thread."""

    def co_uninitialize(self) -> None:
        """Leave the apartment entered by the matching :meth:`co_initialize`."""

    def create_instance(self, clsid_or_progid: str) -> Any:
        """Create a COM object and return its IDispatch handle."""

    def get_ids_of_names(self, raw: Any, name: str) -> int:
        """Return the DISPID of ``name`` on ``raw``."""

    def invoke(self, raw: Any, dispid: int, flags: int, args: tuple[Any, ...]) -> Any:
        """Call ``IDispatch::Invoke``; ``args`` are in Python (left-to-right) order."""

    def interface_key(self, raw: Any) -> str | None:
        """Return a stable identifier of the object's dispatch interface, if known."""

    def type_name(self, raw: Any) -> str | None:
        """Return the type-library name of the object's interface, if known."""

    def is_dispatch(self, value: Any) -> bool:
        """Return whether ``value`` is a raw IDispatch handle."""

    def null_dispatch(self) -> Any:
        """Return a value that marshals as a null object reference (VB ``Nothing``)."""

    def error_info(self, exc: BaseException) -> ComErrorInfo | None:
        """Return details if ``exc`` is a COM error from this backend, else ``None``."""

    def typelib_enums(self, raw: Any) -> tuple[str, dict[str, dict[str, int]]] | None:
        """Return the enumerations of the type library that defines ``raw``.

        The result is ``(typelib_key, {enum_name: {constant_name: value}})``, or
        ``None`` when the object exposes no type information.
        """


class Pywin32Backend:
    """Production backend built on pywin32 (``pythoncom`` and ``pywintypes``)."""

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise SageInstallationError(
                f"Sage 100 Objets Métiers requires Windows (running on {sys.platform!r}).",
                hint="Pure-Python helpers still work, but COM access needs Windows.",
            )
        try:
            import pythoncom
            import pywintypes
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise SageInstallationError(
                "pywin32 is not installed or failed to import.",
                hint="Install it with `pip install pywin32` in this (32-bit) Python.",
            ) from exc
        self._pythoncom: Any = pythoncom
        self._pywintypes: Any = pywintypes

    # -- apartment ---------------------------------------------------------
    def co_initialize(self) -> None:
        self._pythoncom.CoInitializeEx(self._pythoncom.COINIT_APARTMENTTHREADED)

    def co_uninitialize(self) -> None:
        self._pythoncom.CoUninitialize()

    # -- activation --------------------------------------------------------
    def create_instance(self, clsid_or_progid: str) -> Any:
        pc = self._pythoncom
        # pywin32 accepts a "{CLSID}" string or a ProgID (resolved with CLSIDFromProgID).
        return pc.CoCreateInstance(
            clsid_or_progid,
            None,
            pc.CLSCTX_INPROC_SERVER | pc.CLSCTX_LOCAL_SERVER,
            pc.IID_IDispatch,
        )

    # -- dispatch ----------------------------------------------------------
    def get_ids_of_names(self, raw: Any, name: str) -> int:
        return int(raw.GetIDsOfNames(name))

    def invoke(self, raw: Any, dispid: int, flags: int, args: tuple[Any, ...]) -> Any:
        # pywin32 converts Python values to VARIANTs and reverses argument
        # order as IDispatch::Invoke requires.
        result_wanted = not flags & (DISPATCH_PROPERTYPUT | DISPATCH_PROPERTYPUTREF)
        return raw.Invoke(dispid, 0, flags, result_wanted, *args)

    def interface_key(self, raw: Any) -> str | None:
        try:
            attr = raw.GetTypeInfo().GetTypeAttr()
        except self._pywintypes.com_error:
            return None
        iid = getattr(attr, "iid", None)
        if iid is None and isinstance(attr, tuple):  # older pywin32 returns a tuple
            iid = attr[0]
        return None if iid is None else str(iid)

    def type_name(self, raw: Any) -> str | None:
        try:
            return str(raw.GetTypeInfo().GetDocumentation(-1)[0])
        except self._pywintypes.com_error:
            return None

    def is_dispatch(self, value: Any) -> bool:
        # PyIDispatch / PyIDispatchEx are the pywin32 wrapper types for IDispatch.
        return type(value).__name__ in {"PyIDispatch", "PyIDispatchEx"}

    def null_dispatch(self) -> Any:
        from win32com.client import VARIANT

        return VARIANT(self._pythoncom.VT_DISPATCH, None)

    def error_info(self, exc: BaseException) -> ComErrorInfo | None:
        if not isinstance(exc, self._pywintypes.com_error):
            return None
        hresult, message, excepinfo, argerr = (list(exc.args) + [None] * 4)[:4]
        description = source = None
        scode = None
        if excepinfo:
            # (wCode, source, description, helpFile, helpContext, scode)
            source, description = excepinfo[1], excepinfo[2]
            scode = excepinfo[5] if len(excepinfo) > 5 else None
        return ComErrorInfo(
            hresult=int(hresult or 0),
            message=str(message or ""),
            description=description or None,
            source=source or None,
            scode=scode or None,
            argerr=argerr if isinstance(argerr, int) else None,
        )

    def typelib_enums(self, raw: Any) -> tuple[str, dict[str, dict[str, int]]] | None:
        pc = self._pythoncom
        try:
            typelib, _index = raw.GetTypeInfo().GetContainingTypeLib()
            libattr = typelib.GetLibAttr()
            key = str(getattr(libattr, "guid", None) or libattr[0])
            enums: dict[str, dict[str, int]] = {}
            for i in range(typelib.GetTypeInfoCount()):
                if typelib.GetTypeInfoType(i) != pc.TKIND_ENUM:
                    continue
                enum_name = str(typelib.GetDocumentation(i)[0])
                info = typelib.GetTypeInfo(i)
                attr = info.GetTypeAttr()
                count = getattr(attr, "cVars", None)
                if count is None:  # older pywin32: TYPEATTR tuple, cVars at index 7
                    count = attr[7]
                constants: dict[str, int] = {}
                for j in range(count):
                    vardesc = info.GetVarDesc(j)
                    memid: Any = getattr(vardesc, "memid", None)
                    value: Any = getattr(vardesc, "value", None)
                    if memid is None:
                        memid, value = vardesc[0], vardesc[1]
                    constants[str(info.GetNames(memid)[0])] = int(value)
                enums[enum_name] = constants
        except self._pywintypes.com_error:
            return None
        return key, enums


@cache
def default_backend() -> ComBackend:
    """Return the process-wide pywin32 backend, creating it on first use.

    Raises:
        SageInstallationError: Not on Windows, or pywin32 is unavailable.
    """
    return Pywin32Backend()
