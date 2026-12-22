"""Typed descriptors mapping Python attributes to Sage COM properties.

Each business wrapper declares its properties once, with the Sage name
verbatim::

    class Journal(PersistentObject):
        jo_num = StrField("JO_Num", "Journal code.", writable=True)
        jo_type = EnumField("JO_Type", JournalType, "Journal type.", writable=True)

Reading the attribute performs one COM property read and converts the result
to the declared Python type. In this version every field is **read-only from
Python**; ``writable`` records what the Sage reference allows and will be
enabled together with persistence (``Write``) in a later phase.

Conversion rules:

* ``StrField``: ``str``; an empty VARIANT becomes ``""``.
* ``BoolField``: ``bool`` (integers 0/non-zero accepted).
* ``IntField``: ``int``.
* ``FloatField``: ``float`` (``int``/``Decimal`` accepted and converted).
* ``DateField``: naive ``datetime``; COM day zero (1899-12-30), which Sage
  uses for "no date", becomes ``None``. *Pending verification on Sage.*
* ``EnumField``: member of a :class:`~sage100.com.typelib.TypeLibEnum`,
  resolved by constant name in the Sage type library.
* ``RefField``: the referenced business object, or ``None`` for ``Nothing``.

Any other type raises :class:`~sage100.exceptions.SageConversionError` naming
the field, so a mismatch between this package and the installed Sage version
is reported instead of being silently converted.
"""

from __future__ import annotations

import datetime as _dt
from collections.abc import Callable
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Generic, TypeVar, overload

from sage100.com.conversion import COM_ZERO_DATE
from sage100.com.typelib import TypeLibEnum
from sage100.exceptions import SageConversionError

if TYPE_CHECKING:
    from sage100.objects.base import ComWrapper

__all__ = [
    "BoolField",
    "DateField",
    "EnumField",
    "Field",
    "FloatField",
    "IntField",
    "RefField",
    "StrField",
]

T = TypeVar("T")
W = TypeVar("W", bound="ComWrapper")
EnumT = TypeVar("EnumT", bound=TypeLibEnum)


class Field(Generic[T]):
    """Base descriptor: reads Sage property ``sage_name`` and converts it.

    Args:
        sage_name: Property name in the Sage interface, e.g. ``"CT_Num"``.
        doc: One-line description (shown in the API reference).
        writable: Whether the Sage reference documents the property as
            read/write. Informational until writes are supported.
    """

    python_type: str = "Any"

    def __init__(self, sage_name: str, doc: str = "", *, writable: bool = False) -> None:
        self.sage_name = sage_name
        self.writable = writable
        self.name = sage_name.lower()
        self.__doc__ = f"{doc} (Sage: ``{sage_name}``)" if doc else f"Sage ``{sage_name}``."

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    @overload
    def __get__(self, obj: None, objtype: type | None = None) -> Field[T]: ...

    @overload
    def __get__(self, obj: ComWrapper, objtype: type | None = None) -> T: ...

    def __get__(self, obj: ComWrapper | None, objtype: type | None = None) -> Field[T] | T:
        if obj is None:
            return self
        return self.convert(obj, obj._dispatch.get(self.sage_name))

    def __set__(self, obj: ComWrapper, value: object) -> None:
        raise AttributeError(
            f"{type(obj).__name__}.{self.name} ({self.sage_name}) is read-only in this "
            "version of sage100; writes arrive with persistence support."
        )

    def convert(self, obj: ComWrapper, value: Any) -> T:
        """Convert a value returned by COM into the field's Python type."""
        raise NotImplementedError

    def _mismatch(self, obj: ComWrapper, value: Any) -> SageConversionError:
        return SageConversionError(
            f"{type(obj).__name__}.{self.name} ({self.sage_name}) expected "
            f"{self.python_type}, COM returned {type(value).__name__}.",
            operation=f"{obj.sage_interface()}.{self.sage_name}",
        )


class StrField(Field[str]):
    """A ``String`` property."""

    python_type = "str"

    def convert(self, obj: ComWrapper, value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        raise self._mismatch(obj, value)


class BoolField(Field[bool]):
    """A ``Boolean`` property."""

    python_type = "bool"

    def convert(self, obj: ComWrapper, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return value != 0
        raise self._mismatch(obj, value)


class IntField(Field[int]):
    """A ``Short``/``Long``/``Integer`` property."""

    python_type = "int"

    def convert(self, obj: ComWrapper, value: Any) -> int:
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        raise self._mismatch(obj, value)


class FloatField(Field[float]):
    """A ``Double`` property."""

    python_type = "float"

    def convert(self, obj: ComWrapper, value: Any) -> float:
        if isinstance(value, float):
            return value
        if isinstance(value, int | Decimal) and not isinstance(value, bool):
            return float(value)
        raise self._mismatch(obj, value)


class DateField(Field["_dt.datetime | None"]):
    """A ``Date`` property; COM day zero (Sage "no date") becomes ``None``."""

    python_type = "datetime"

    def convert(self, obj: ComWrapper, value: Any) -> _dt.datetime | None:
        if value is None:
            return None
        if isinstance(value, _dt.datetime):
            return None if value == COM_ZERO_DATE else value
        raise self._mismatch(obj, value)


class EnumField(Field["EnumT | int"], Generic[EnumT]):
    """A property typed with a Sage enumeration.

    Returns a member of ``enum_cls``; returns the raw ``int`` if the installed
    Sage version defines a constant this package does not declare yet.
    """

    python_type = "int"

    def __init__(
        self, sage_name: str, enum_cls: type[EnumT], doc: str = "", *, writable: bool = False
    ) -> None:
        super().__init__(sage_name, doc, writable=writable)
        self.enum_cls = enum_cls

    def convert(self, obj: ComWrapper, value: Any) -> EnumT | int:
        if isinstance(value, int) and not isinstance(value, bool):
            return obj._dispatch.to_enum(self.enum_cls, value)
        raise self._mismatch(obj, value)


class RefField(Field["W | None"], Generic[W]):
    """A property returning another Sage object (``None`` for ``Nothing``).

    Args:
        sage_name: Property name.
        target: The wrapper class, or a zero-argument callable returning it
            (to break import cycles between modules).
        doc: Description.
        writable: Documented as read/write by Sage.
    """

    python_type = "object"

    def __init__(
        self,
        sage_name: str,
        target: type[W] | Callable[[], type[W]],
        doc: str = "",
        *,
        writable: bool = False,
    ) -> None:
        super().__init__(sage_name, doc, writable=writable)
        self._target = target

    @property
    def target(self) -> type[W]:
        """The wrapper class of the referenced object."""
        target = self._target
        if isinstance(target, type):
            return target
        resolved = target()
        self._target = resolved
        return resolved

    def convert(self, obj: ComWrapper, value: Any) -> W | None:
        if value is None:
            return None
        if obj._dispatch.scope.backend.is_dispatch(value):
            return self.target.wrap(obj._dispatch, value)
        raise self._mismatch(obj, value)
