"""Enumerations resolved by name from the COM type library at runtime.

Sage's reference warns that the numeric values of Objets Métiers enumeration
constants may change between versions and that only the constant *names* are
stable. sage100 therefore never hard-codes those numbers: a
:class:`TypeLibEnum` member carries the constant name (for example
``"TiersTypeClient"``), and the number is looked up in the type library of the
object being called, the first time it is needed.

The tables are cached per type library (keyed by its GUID) for the life of
the process; they contain only names and integers, never COM references.

Constant names are matched case-insensitively (the reference spells a few
differently from one another, e.g. ``SuivistockTypeSerie``).

Plain ``int`` values are still accepted wherever an enumeration is expected,
for constants this package does not declare yet.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, TypeVar

from sage100.com.backend import ComBackend
from sage100.exceptions import SageConversionError, SageObjectError

__all__ = ["TypeLibEnum", "clear_enum_cache", "enum_from_value", "enum_to_value"]

E = TypeVar("E", bound="TypeLibEnum")

# typelib key -> {enum name -> {constant name -> value}}
_ENUM_CACHE: dict[str, dict[str, dict[str, int]]] = {}
# interface IID -> typelib key, so later lookups need no COM call
_RAW_TABLES: dict[str, str] = {}


class TypeLibEnum(StrEnum):
    """Base class for enumerations defined in a COM type library.

    The Python class name must equal the enumeration name in the type
    library, and each member's value is the constant name::

        class TiersType(TypeLibEnum):
            CLIENT = "TiersTypeClient"
            FOURNISSEUR = "TiersTypeFournisseur"
    """

    @classmethod
    def typelib_name(cls) -> str:
        """Name of the enumeration in the type library."""
        return cls.__name__


def clear_enum_cache() -> None:
    """Forget cached enumeration tables (mainly useful in tests)."""
    _ENUM_CACHE.clear()
    _RAW_TABLES.clear()


def _table(backend: ComBackend, raw: Any, interface_key: str | None) -> dict[str, dict[str, int]]:
    if interface_key is not None and interface_key in _RAW_TABLES:
        return _ENUM_CACHE[_RAW_TABLES[interface_key]]
    found = backend.typelib_enums(raw)
    if found is None:
        raise SageObjectError(
            "This COM object exposes no type library, so enumeration constants "
            "cannot be resolved by name.",
            hint="Pass the integer value of the constant instead.",
        )
    key, enums = found
    _ENUM_CACHE.setdefault(key, enums)
    if interface_key is not None:
        _RAW_TABLES[interface_key] = key
    return _ENUM_CACHE[key]


def _constants(
    backend: ComBackend, raw: Any, interface_key: str | None, enum_cls: type[TypeLibEnum]
) -> dict[str, int]:
    table = _table(backend, raw, interface_key)
    wanted = enum_cls.typelib_name().lower()
    constants = next((v for k, v in table.items() if k.lower() == wanted), None)
    if constants is None:
        raise SageObjectError(
            f"Enumeration {enum_cls.typelib_name()} is not defined in this Sage type library.",
            hint="The installed Objets Métiers version may predate it; pass an integer.",
        )
    return constants


def enum_to_value(
    member: TypeLibEnum, backend: ComBackend, raw: Any, interface_key: str | None = None
) -> int:
    """Return the integer value of ``member`` in the type library of ``raw``."""
    constants = _constants(backend, raw, interface_key, type(member))
    wanted = member.value.lower()
    for name, number in constants.items():
        if name.lower() == wanted:
            return number
    raise SageConversionError(
        f"Constant {member.value} is not defined in enumeration "
        f"{type(member).typelib_name()} of the installed Sage version."
    )


def enum_from_value(
    enum_cls: type[E], value: int, backend: ComBackend, raw: Any, interface_key: str | None = None
) -> E | int:
    """Map an integer returned by COM to a member of ``enum_cls``.

    Returns the plain integer when the type library defines a constant this
    package does not declare (e.g. added by a newer Sage version).

    Raises:
        SageConversionError: The integer matches no constant of the enumeration.
    """
    constants = _constants(backend, raw, interface_key, enum_cls)
    members = {m.value.lower(): m for m in enum_cls}
    for name, number in constants.items():
        if number == value:
            return members.get(name.lower(), value)
    raise SageConversionError(
        f"{value} is not a constant of enumeration {enum_cls.typelib_name()}."
    )
