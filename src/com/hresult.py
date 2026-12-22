"""HRESULT constants and translation of COM failures into sage100 exceptions.

This module is pure Python so the mapping can be unit-tested on any platform.
The pywin32-specific part (reading fields out of ``pywintypes.com_error``) lives
in :mod:`sage100.com.backend`, which produces a :class:`ComErrorInfo`.
"""

from __future__ import annotations

from dataclasses import dataclass

from sage100.exceptions import (
    SageComError,
    SageInstallationError,
    SageObjectError,
    SageOperationError,
    SageThreadingError,
)

__all__ = [
    "CLASS_E_CLASSNOTAVAILABLE",
    "CO_E_CLASSSTRING",
    "CO_E_NOTINITIALIZED",
    "DISP_E_BADPARAMCOUNT",
    "DISP_E_EXCEPTION",
    "DISP_E_MEMBERNOTFOUND",
    "DISP_E_PARAMNOTFOUND",
    "DISP_E_PARAMNOTOPTIONAL",
    "DISP_E_TYPEMISMATCH",
    "DISP_E_UNKNOWNNAME",
    "E_ACCESSDENIED",
    "E_NOINTERFACE",
    "REGDB_E_CLASSNOTREG",
    "RPC_E_CHANGED_MODE",
    "RPC_E_WRONG_THREAD",
    "ComErrorInfo",
    "to_signed",
    "translate",
]


def to_signed(hresult: int) -> int:
    """Normalise an HRESULT to the signed 32-bit form used by pywin32."""
    hresult &= 0xFFFFFFFF
    return hresult - 0x1_0000_0000 if hresult & 0x8000_0000 else hresult


E_NOINTERFACE = to_signed(0x80004002)
E_ACCESSDENIED = to_signed(0x80070005)
DISP_E_UNKNOWNNAME = to_signed(0x80020006)
DISP_E_MEMBERNOTFOUND = to_signed(0x80020003)
DISP_E_PARAMNOTFOUND = to_signed(0x80020004)
DISP_E_TYPEMISMATCH = to_signed(0x80020005)
DISP_E_EXCEPTION = to_signed(0x80020009)
DISP_E_BADPARAMCOUNT = to_signed(0x8002000E)
DISP_E_PARAMNOTOPTIONAL = to_signed(0x8002000F)
REGDB_E_CLASSNOTREG = to_signed(0x80040154)
CLASS_E_CLASSNOTAVAILABLE = to_signed(0x80040111)
CO_E_CLASSSTRING = to_signed(0x800401F3)
CO_E_NOTINITIALIZED = to_signed(0x800401F0)
RPC_E_CHANGED_MODE = to_signed(0x80010106)
RPC_E_WRONG_THREAD = to_signed(0x8001010E)

_ARGUMENT_ERRORS = {
    DISP_E_TYPEMISMATCH: "argument has a type the COM member does not accept",
    DISP_E_PARAMNOTFOUND: "argument not found",
    DISP_E_BADPARAMCOUNT: "wrong number of arguments",
    DISP_E_PARAMNOTOPTIONAL: "a required argument is missing",
}


@dataclass(frozen=True, slots=True)
class ComErrorInfo:
    """Backend-neutral description of a failed COM call.

    Attributes:
        hresult: Signed HRESULT of the failed call.
        message: System message for ``hresult`` (may be localised).
        description: ``EXCEPINFO.bstrDescription`` set by the server, if any.
        source: ``EXCEPINFO.bstrSource``, if any.
        scode: ``EXCEPINFO.scode``, if any.
        argerr: Index of the offending argument *in COM order* (reversed
            relative to the Python call), if COM reported one.
    """

    hresult: int
    message: str = ""
    description: str | None = None
    source: str | None = None
    scode: int | None = None
    argerr: int | None = None


def translate(
    info: ComErrorInfo,
    *,
    operation: str,
    argument_count: int = 0,
) -> SageComError | SageInstallationError:
    """Map a failed COM call to the most specific sage100 exception.

    Args:
        info: Details of the COM failure.
        operation: Human-readable name of what was attempted, e.g.
            ``"IBOClientFactory3.ReadNumero"``. Never include argument values.
        argument_count: Number of arguments passed, used to convert COM's
            reversed argument index back to the Python position.

    Returns:
        An exception instance; the caller raises it ``from`` the original error.
    """
    hr = to_signed(info.hresult)
    argument_index = None
    if info.argerr is not None and 0 <= info.argerr < argument_count:
        argument_index = argument_count - 1 - info.argerr
    sage_code = None if info.scode is None else to_signed(info.scode)
    system_message = info.message.strip() or "COM call failed"

    def make(cls: type[SageComError], message: str, hint: str | None = None) -> SageComError:
        return cls(
            message,
            hresult=hr,
            sage_code=sage_code,
            source=info.source,
            argument_index=argument_index,
            operation=operation,
            hint=hint,
        )

    if hr == DISP_E_EXCEPTION or (info.description and hr not in _ARGUMENT_ERRORS):
        return make(SageOperationError, (info.description or system_message).strip())

    if hr in (DISP_E_UNKNOWNNAME, DISP_E_MEMBERNOTFOUND, E_NOINTERFACE):
        return make(
            SageObjectError,
            f"COM member or interface not available: {system_message}",
            "The member may not exist in the installed Sage version, or the "
            "object is not of the expected type.",
        )

    if hr in _ARGUMENT_ERRORS:
        where = f" (argument {argument_index})" if argument_index is not None else ""
        return make(
            SageComError,
            f"Invalid arguments{where}: {_ARGUMENT_ERRORS[hr]}",
            "Check the argument types against the Sage Objets Métiers reference.",
        )

    if hr in (RPC_E_WRONG_THREAD, CO_E_NOTINITIALIZED, RPC_E_CHANGED_MODE):
        return make(
            SageThreadingError,
            f"COM threading error: {system_message}",
            "Create and use each Sage connection on a single thread, inside a "
            "single-threaded apartment (see the COM threading guide).",
        )

    if hr in (REGDB_E_CLASSNOTREG, CLASS_E_CLASSNOTAVAILABLE, CO_E_CLASSSTRING):
        return SageInstallationError(
            f"Sage COM class could not be created: {system_message}",
            operation=operation,
            hint=(
                "Check that the Sage 100 Objets Métiers runtime is installed and "
                "registered, and that Python's bitness matches it (Objets100c.dll "
                "is a 32-bit library: use a 32-bit Python). Run "
                "`python -m sage100 doctor` for a diagnosis."
            ),
        )

    if hr == E_ACCESSDENIED:
        return make(
            SageComError,
            f"Access denied: {system_message}",
            "Check file and registry permissions for the current Windows user.",
        )

    return make(SageComError, system_message)
