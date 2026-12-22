"""Base classes for wrapped Sage COM objects."""

from __future__ import annotations

from typing import Any, ClassVar, Self, TypeVar

from sage100.com.dispatch import ComDispatch
from sage100.exceptions import Sage100Error
from sage100.objects.fields import BoolField, Field

__all__ = ["ComWrapper", "PersistentObject"]

R = TypeVar("R")


class ComWrapper:
    """A typed view over one COM object.

    Subclasses declare their Sage interface in ``__sage_interface__`` and
    their properties with :mod:`~sage100.objects.fields` descriptors. The
    underlying reference stays bound to its connection: it cannot be used
    after the connection is closed or from another thread.
    """

    __sage_interface__: ClassVar[str] = "IDispatch"
    #: Name of the field shown by ``repr()`` (usually the business key).
    __sage_key__: ClassVar[str | None] = None

    __slots__ = ("__weakref__", "_dispatch")

    def __init__(self, dispatch: ComDispatch) -> None:
        self._dispatch = dispatch

    @classmethod
    def wrap(cls, parent: ComDispatch, raw: Any) -> Self:
        """Wrap a raw reference returned by ``parent`` (same connection)."""
        return cls(parent.wrap(raw, cls.__sage_interface__))

    @classmethod
    def sage_interface(cls) -> str:
        """Name of the Sage interface this class wraps."""
        return cls.__sage_interface__

    @classmethod
    def sage_fields(cls) -> dict[str, Field[Any]]:
        """All declared fields, by Python attribute name (including inherited)."""
        fields: dict[str, Field[Any]] = {}
        for klass in reversed(cls.__mro__):
            for name, value in vars(klass).items():
                if isinstance(value, Field):
                    fields[name] = value
        return fields

    @property
    def raw(self) -> ComDispatch:
        """The underlying COM object, for members not wrapped yet (unverified)."""
        return self._dispatch

    def __sage_dispatch__(self) -> Any:
        return self._dispatch.__sage_dispatch__()

    def release(self) -> None:
        """Drop this wrapper's COM reference now."""
        self._dispatch.release()

    def _call_as(self, field: Field[R], *args: Any) -> R:
        """Call ``field.sage_name`` with ``args`` and convert like ``field``.

        Used for Sage methods and parameterised properties (``Solde()``,
        ``CT_Stat(n)``…) so their results follow the same conversion rules
        as fields.
        """
        return field.convert(self, self._dispatch.call(field.sage_name, *args))

    def __repr__(self) -> str:
        key = ""
        if self.__sage_key__:
            try:
                key = f" {getattr(self, self.__sage_key__)!r}"
            except Sage100Error:
                key = ""
        return f"<{type(self).__name__}{key}>"


class PersistentObject(ComWrapper):
    """An object stored in a Sage database (``IBIPersistObject``).

    Only read-side members are exposed in this version.
    """

    __sage_interface__ = "IBIPersistObject"
    __slots__ = ()

    ismodified = BoolField("IsModified", "Whether a property was changed since the last write.")
    ispersistant = BoolField("IsPersistant", "Whether the object exists in the database.")

    def read(self) -> None:
        """Reload the object from the database (``Read()``)."""
        self._dispatch.call("Read")

    def refresh(self) -> None:
        """Re-read the object if it was modified (``Refresh()``)."""
        self._dispatch.call("Refresh")
