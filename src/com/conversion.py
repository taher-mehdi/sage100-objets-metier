"""Conversion of values between Python and COM ``VARIANT`` types.

pywin32 performs the low-level marshalling. This module adds an explicit,
documented policy on top so that ambiguous or lossy conversions fail loudly
instead of silently producing wrong data.

Python → COM (arguments and property values)

=====================  ==========================  ===================================
Python value           Sent as                     Notes
=====================  ==========================  ===================================
``bool``               ``VT_BOOL``                 checked before ``int``
``int`` / ``IntEnum``  ``VT_I4``                   must fit in a signed 32-bit integer
``float``              ``VT_R8``                   NaN and infinities are rejected
``decimal.Decimal``    ``VT_CY`` (currency)        at most 4 decimal places, CY range
``str``                ``VT_BSTR``
``datetime.datetime``  ``VT_DATE``                 must be naive (Sage dates are local)
``datetime.date``      ``VT_DATE`` at midnight
:data:`NOTHING`        null ``VT_DISPATCH``        VB ``Nothing`` for object arguments
wrapped Sage object    ``VT_DISPATCH``             its underlying COM reference
``None``               *rejected*                  ambiguous: use :data:`NOTHING`
=====================  ==========================  ===================================

COM → Python (return values)

``VT_EMPTY``/``VT_NULL`` become ``None`` (pywin32 does not distinguish them),
``VT_DATE`` becomes a naive :class:`datetime.datetime`, ``VT_CY`` and
``VT_DECIMAL`` become :class:`decimal.Decimal`, ``VT_DISPATCH`` stays a raw
reference that callers wrap. Any other type raises
:class:`~sage100.exceptions.SageConversionError`.
"""

from __future__ import annotations

import datetime as _dt
import math
from decimal import Decimal
from enum import IntEnum
from typing import Any, Final, Protocol, runtime_checkable

from sage100.com.backend import ComBackend
from sage100.exceptions import SageConversionError

__all__ = [
    "COM_ZERO_DATE",
    "NOTHING",
    "SupportsDispatch",
    "from_com",
    "to_com",
]

INT32_MIN: Final = -(2**31)
INT32_MAX: Final = 2**31 - 1
CURRENCY_LIMIT: Final = Decimal("922337203685477.5807")

#: COM's day zero (``DATE`` value 0.0). Sage commonly uses it for "no date".
COM_ZERO_DATE: Final = _dt.datetime(1899, 12, 30)


class _Nothing:
    """Singleton marshalled as a null object reference (VB ``Nothing``)."""

    _instance: _Nothing | None = None

    def __new__(cls) -> _Nothing:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "NOTHING"

    def __bool__(self) -> bool:
        return False


#: Pass this where Sage expects an object argument that may be ``Nothing``.
NOTHING: Final = _Nothing()


@runtime_checkable
class SupportsDispatch(Protocol):
    """An object that can be passed to COM as an object reference."""

    def __sage_dispatch__(self) -> Any:
        """Return the raw IDispatch handle to marshal."""


def to_com(value: Any, backend: ComBackend, *, what: str = "value") -> Any:
    """Validate and convert a Python value before passing it to COM.

    Args:
        value: The value to send.
        backend: COM backend, used for object references and ``NOTHING``.
        what: Description used in error messages, e.g. ``"argument 2 of
            ReadPiece"``. Must not contain the value itself.

    Returns:
        A value pywin32 marshals to the documented ``VARIANT`` type.

    Raises:
        SageConversionError: The value is unsupported, ambiguous or out of range.
    """
    if value is None:
        raise SageConversionError(
            f"{what} is None, which is ambiguous for COM.",
            hint="Pass sage100.NOTHING for an empty object reference.",
        )
    if value is NOTHING:
        return backend.null_dispatch()
    if isinstance(value, bool):
        return value
    if isinstance(value, IntEnum):
        value = int(value)
    if isinstance(value, int):
        if not INT32_MIN <= value <= INT32_MAX:
            raise SageConversionError(f"{what} does not fit in a 32-bit integer.")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SageConversionError(f"{what} is not a finite number.")
        return value
    if isinstance(value, Decimal):
        return _check_currency(value, what)
    if isinstance(value, str):
        return value
    if isinstance(value, _dt.datetime):
        if value.tzinfo is not None and value.utcoffset() is not None:
            raise SageConversionError(
                f"{what} is a timezone-aware datetime.",
                hint="Sage stores local dates; pass a naive datetime.",
            )
        return value.replace(tzinfo=None)
    if isinstance(value, _dt.date):
        return _dt.datetime(value.year, value.month, value.day)
    if isinstance(value, SupportsDispatch):
        return value.__sage_dispatch__()
    if backend.is_dispatch(value):
        return value
    raise SageConversionError(f"{what} has unsupported type {type(value).__name__}.")


def _check_currency(value: Decimal, what: str) -> Decimal:
    if not value.is_finite():
        raise SageConversionError(f"{what} is not a finite decimal.")
    exponent = value.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -4:
        raise SageConversionError(
            f"{what} has more than 4 decimal places, which COM currency cannot hold.",
            hint="Round it explicitly with Decimal.quantize(Decimal('0.0001')) or pass a float.",
        )
    if abs(value) > CURRENCY_LIMIT:
        raise SageConversionError(f"{what} is outside the COM currency range.")
    return value


def from_com(value: Any, backend: ComBackend, *, what: str = "value") -> Any:
    """Normalise a value returned by COM.

    Raw IDispatch references are returned unchanged; wrapping them in a typed
    object is the caller's job.

    Raises:
        SageConversionError: COM returned a type this package does not handle.
    """
    if value is None or isinstance(value, bool | int | float | str | Decimal):
        return value
    if isinstance(value, _dt.datetime):
        # pywintypes.TimeType is a datetime subclass that may carry a UTC
        # tzinfo even though COM DATE has no time zone: drop it without shifting.
        return _dt.datetime(
            value.year,
            value.month,
            value.day,
            value.hour,
            value.minute,
            value.second,
            value.microsecond,
        )
    if backend.is_dispatch(value):
        return value
    if isinstance(value, tuple):
        return tuple(from_com(item, backend, what=f"{what}[{i}]") for i, item in enumerate(value))
    raise SageConversionError(f"{what}: COM returned unsupported type {type(value).__name__}.")
