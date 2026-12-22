"""Base class for Sage factories (``IBITypeObjectFactory``)."""

from __future__ import annotations

from typing import Any, ClassVar, Generic, TypeVar

from sage100.exceptions import SageObjectError
from sage100.objects.base import ComWrapper
from sage100.objects.collection import SageCollection

__all__ = ["Factory"]

T = TypeVar("T", bound=ComWrapper)


class Factory(ComWrapper, Generic[T]):
    """A Sage factory: the entry point for reading objects of one type.

    Subclasses set ``item_type`` and add the lookups their Sage interface
    documents (``ExistNumero``/``ReadNumero``, ``QueryXxx``…). Only members
    present in the Sage reference are exposed.
    """

    __sage_interface__ = "IBITypeObjectFactory"
    item_type: ClassVar[type[Any]] = ComWrapper
    __slots__ = ()

    def list(self) -> SageCollection[T]:
        """All objects of this factory (``List``)."""
        return self._collection("List")

    def list_forward(self) -> SageCollection[T]:
        """All objects, optimised forward-only collection (``ListForward``).

        Sage documents ``ListForward`` as faster than ``List``.
        """
        return self._collection("ListForward")

    # -- helpers for subclasses -------------------------------------------
    def _collection(self, member: str, *args: Any) -> SageCollection[T]:
        raw = self._dispatch.call(member, *args) if args else self._dispatch.get(member)
        return SageCollection(self._dispatch.wrap(raw, "IBICollection"), self.item_type)

    def _read(self, member: str, *args: Any) -> T:
        raw = self._dispatch.call(member, *args)
        if raw is None:
            raise SageObjectError(
                f"{member} returned no object.",
                operation=f"{self.sage_interface()}.{member}",
            )
        item: T = self.item_type.wrap(self._dispatch, raw)
        return item

    def _exists(self, member: str, *args: Any) -> bool:
        return bool(self._dispatch.call(member, *args))
