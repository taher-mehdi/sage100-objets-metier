"""Typed, Pythonic view of Sage ``IBICollection`` objects."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Generic, TypeVar, overload

from sage100.com.dispatch import ComDispatch
from sage100.objects.base import ComWrapper

__all__ = ["SageCollection"]

T = TypeVar("T", bound=ComWrapper)


class SageCollection(Sequence[T], Generic[T]):
    """A Sage collection (``IBICollection``) as a read-only Python sequence.

    Indexing is **0-based** in Python and translated to Sage's 1-based
    ``Item``. Negative indices and slices are supported. Each access is a COM
    call; ``len()`` reads ``Count`` every time, because Sage collections may
    reflect database changes.

    Example (illustrative):
        >>> for journal in cpta.journals.list():  # doctest: +SKIP
        ...     print(journal.jo_num, journal.jo_intitule)
    """

    __slots__ = ("_dispatch", "_item_type")

    def __init__(self, dispatch: ComDispatch, item_type: type[T]) -> None:
        self._dispatch = dispatch
        self._item_type = item_type

    @property
    def raw(self) -> ComDispatch:
        """The underlying ``IBICollection``."""
        return self._dispatch

    def __len__(self) -> int:
        return int(self._dispatch.get("Count"))

    def _item(self, position: int) -> T:
        return self._item_type.wrap(self._dispatch, self._dispatch.call("Item", position + 1))

    @overload
    def __getitem__(self, index: int) -> T: ...

    @overload
    def __getitem__(self, index: slice) -> list[T]: ...

    def __getitem__(self, index: int | slice) -> T | list[T]:
        count = len(self)
        if isinstance(index, slice):
            return [self._item(i) for i in range(*index.indices(count))]
        if index < 0:
            index += count
        if not 0 <= index < count:
            raise IndexError(f"collection index out of range (size {count})")
        return self._item(index)

    def __iter__(self) -> Iterator[T]:
        for position in range(len(self)):
            yield self._item(position)

    def __repr__(self) -> str:
        return f"<SageCollection of {self._item_type.__name__}>"
