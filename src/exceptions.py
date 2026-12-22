"""Exception hierarchy for the sage100 package.

Every exception raised on purpose by this package derives from
:class:`Sage100Error`, so callers can catch the whole family with one clause
while still being able to discriminate the failure category::

    Sage100Error
    ├── SageConfigurationError   invalid arguments or settings (also a ValueError)
    ├── SageConversionError      a value cannot be converted to/from COM (also a TypeError)
    ├── SageInstallationError    Sage COM components missing, unregistered or wrong bitness
    ├── SageConnectionError      opening/closing a company, or using a closed one
    │   └── SageAuthenticationError
    └── SageComError             a COM call failed (carries the HRESULT)
        ├── SageThreadingError   wrong thread or apartment
        ├── SageObjectError      member or object not available on this Sage version
        └── SageOperationError   Sage rejected the operation (business error message)

Error messages never contain passwords. Values passed to COM are not included
in messages either, because they may contain company data; only member names,
argument positions and types are reported.
"""

from __future__ import annotations

__all__ = [
    "Sage100Error",
    "SageAuthenticationError",
    "SageComError",
    "SageConfigurationError",
    "SageConnectionError",
    "SageConversionError",
    "SageInstallationError",
    "SageObjectError",
    "SageOperationError",
    "SageThreadingError",
]


def _hex(hresult: int) -> str:
    return f"0x{hresult & 0xFFFFFFFF:08X}"


class Sage100Error(Exception):
    """Base class for all errors raised by this package.

    Attributes:
        message: Human-readable description, safe to log.
        operation: The operation being attempted, for example
            ``"IBOClientFactory3.ReadNumero"`` or ``"open_accounting"``.
        hint: Optional actionable advice for resolving the problem.
    """

    def __init__(
        self,
        message: str,
        *,
        operation: str | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.operation = operation
        self.hint = hint

    def _details(self) -> list[str]:
        details = []
        if self.operation:
            details.append(f"operation={self.operation}")
        return details

    def __str__(self) -> str:
        text = self.message
        details = self._details()
        if details:
            text += f" [{', '.join(details)}]"
        if self.hint:
            text += f"\nHint: {self.hint}"
        return text


class SageConfigurationError(Sage100Error, ValueError):
    """Invalid configuration or argument supplied by the caller."""


class SageConversionError(Sage100Error, TypeError):
    """A value cannot be converted between Python and COM without losing meaning."""


class SageInstallationError(Sage100Error):
    """Sage 100 Objets Métiers is missing, not registered, or not loadable here.

    Typical causes are a missing runtime, an unregistered ``Objets100c.dll``,
    running on a non-Windows platform, or a 32/64-bit mismatch between Python
    and the COM server.
    """


class SageConnectionError(Sage100Error):
    """A company database could not be opened or closed, or is no longer open."""


class SageAuthenticationError(SageConnectionError):
    """The supplied Sage user name or password was rejected."""


class SageComError(Sage100Error):
    """A COM call failed.

    Attributes:
        hresult: The HRESULT returned by COM, as a signed 32-bit integer.
        sage_code: The ``scode`` reported in ``EXCEPINFO`` by Sage, if any.
        source: The ``EXCEPINFO`` source string, if any.
        argument_index: Zero-based position (in Python call order) of the
            argument COM blamed, when COM reported one.
    """

    def __init__(
        self,
        message: str,
        *,
        hresult: int | None = None,
        sage_code: int | None = None,
        source: str | None = None,
        argument_index: int | None = None,
        operation: str | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message, operation=operation, hint=hint)
        self.hresult = hresult
        self.sage_code = sage_code
        self.source = source
        self.argument_index = argument_index

    def _details(self) -> list[str]:
        details = super()._details()
        if self.hresult is not None:
            details.append(f"hresult={_hex(self.hresult)}")
        if self.sage_code is not None and self.sage_code != self.hresult:
            details.append(f"sage_code={_hex(self.sage_code)}")
        if self.argument_index is not None:
            details.append(f"argument={self.argument_index}")
        return details


class SageThreadingError(SageComError):
    """A COM object was used from the wrong thread, or COM is in the wrong apartment.

    Sage COM objects are bound to the single-threaded apartment (STA) that
    created them. Create and use each connection on one thread.
    """


class SageObjectError(SageComError):
    """A COM member or object is not available.

    Usually means the member does not exist in the installed Sage version, or
    the wrapper targets an interface the object does not implement.
    """


class SageOperationError(SageComError):
    """Sage rejected the operation and returned a business error message."""
