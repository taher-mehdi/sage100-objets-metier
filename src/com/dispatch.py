"""Late-bound ``IDispatch`` calls with scope checks, conversion and error mapping.

:class:`ComDispatch` is the single choke point through which every Sage COM
call flows. Business wrappers never touch pywin32 directly; they call
:meth:`ComDispatch.get`, :meth:`ComDispatch.set` and :meth:`ComDispatch.call`.

DISPIDs are cached per *interface* (keyed by the interface IID reported by the
object's type information), not per object, so iterating over a thousand
customers resolves each member name once. Objects without type information
fall back to a per-object cache. Live COM references are never cached here.
"""

from __future__ import annotations

import logging
from typing import Any, Final

from sage100.com.backend import (
    DISPATCH_METHOD,
    DISPATCH_PROPERTYGET,
    DISPATCH_PROPERTYPUT,
    DISPATCH_PROPERTYPUTREF,
)
from sage100.com.conversion import NOTHING, SupportsDispatch, from_com, to_com
from sage100.com.hresult import DISP_E_MEMBERNOTFOUND, translate
from sage100.com.lifecycle import ComScope
from sage100.com.typelib import E, TypeLibEnum, enum_from_value, enum_to_value
from sage100.exceptions import SageConnectionError, SageObjectError

__all__ = ["ComDispatch", "clear_dispid_cache"]

logger = logging.getLogger("sage100.com")

_UNSET: Final = object()
_GET_FLAGS: Final = DISPATCH_METHOD | DISPATCH_PROPERTYGET

# (interface IID, lower-cased member name) -> DISPID. DISPIDs are fixed by an
# interface's definition, so sharing them across objects of the same interface
# (and across threads) is safe. Only plain ints are stored.
_DISPID_CACHE: dict[tuple[str, str], int] = {}


def clear_dispid_cache() -> None:
    """Forget all cached DISPIDs (mainly useful in tests)."""
    _DISPID_CACHE.clear()


class ComDispatch:
    """A COM object reference bound to a :class:`ComScope`.

    This is the low-level escape hatch for members the typed API does not
    cover yet. Prefer the typed wrappers when they exist: they document which
    members are verified and convert values to the right Python types.

    Args:
        raw: The backend's IDispatch handle.
        scope: Lifetime and thread owner of the reference.
        label: Interface name used in error messages (e.g. ``"IBOClient3"``).
            When omitted it is looked up from type information on demand.
    """

    __slots__ = ("__weakref__", "_iface_key", "_label", "_local_ids", "_raw", "_scope")

    def __init__(self, raw: Any, scope: ComScope, label: str | None = None) -> None:
        if raw is None:
            raise SageObjectError("COM returned a null object reference.", operation=label)
        self._raw = raw
        self._scope = scope
        self._label = label
        self._iface_key: Any = _UNSET
        self._local_ids: dict[str, int] = {}

    # ------------------------------------------------------------------ info
    @property
    def scope(self) -> ComScope:
        """The scope this reference belongs to."""
        return self._scope

    @property
    def released(self) -> bool:
        """Whether :meth:`release` has been called."""
        return self._raw is None

    @property
    def type_name(self) -> str:
        """Interface name from type information, or the label given at creation."""
        if self._label is None and self._raw is not None:
            self._label = self._scope.backend.type_name(self._raw) or "IDispatch"
        return self._label or "IDispatch"

    def __repr__(self) -> str:
        state = "released" if self._raw is None else self._scope.name
        return f"<ComDispatch {self._label or 'IDispatch'} ({state})>"

    # ------------------------------------------------------------- lifetime
    def release(self) -> None:
        """Drop this wrapper's COM reference now instead of waiting for GC.

        Idempotent. Other wrappers of the same COM object keep their own
        references.
        """
        self._raw = None

    def __sage_dispatch__(self) -> Any:
        return self._live_raw("pass as argument")

    def _live_raw(self, operation: str) -> Any:
        self._scope.check(operation)
        if self._raw is None:
            raise SageConnectionError(
                f"This {self.type_name} reference has been released.", operation=operation
            )
        return self._raw

    def wrap(self, raw: Any, label: str | None = None) -> ComDispatch:
        """Wrap a raw reference returned by this object, in the same scope."""
        return ComDispatch(raw, self._scope, label)

    # ---------------------------------------------------------------- calls
    def get(self, name: str) -> Any:
        """Read property ``name`` (or call the argument-less method ``name``)."""
        return self._invoke(name, _GET_FLAGS, ())

    def call(self, name: str, *args: Any) -> Any:
        """Call method (or parameterised property) ``name`` with ``args``."""
        return self._invoke(name, _GET_FLAGS, args)

    def set(self, name: str, value: Any) -> None:
        """Assign property ``name``.

        Object values (wrapped Sage objects, raw references, :data:`NOTHING`)
        are assigned by reference (``PROPERTYPUTREF``, VB ``Set``); if the
        member only supports ``PROPERTYPUT`` the assignment is retried once
        with it. Other values use ``PROPERTYPUT``.
        """
        backend = self._scope.backend
        by_ref = (
            value is NOTHING or isinstance(value, SupportsDispatch) or backend.is_dispatch(value)
        )
        if not by_ref:
            self._invoke(name, DISPATCH_PROPERTYPUT, (value,))
            return
        try:
            self._invoke(name, DISPATCH_PROPERTYPUTREF, (value,))
        except SageObjectError as exc:
            if exc.hresult != DISP_E_MEMBERNOTFOUND:
                raise
            self._invoke(name, DISPATCH_PROPERTYPUT, (value,))

    # ---------------------------------------------------------- enumerations
    def _interface(self, raw: Any) -> str | None:
        if self._iface_key is _UNSET:
            self._iface_key = self._scope.backend.interface_key(raw)
        return self._iface_key  # type: ignore[no-any-return]

    def _enum_arg(self, raw: Any, member: TypeLibEnum) -> int:
        return enum_to_value(member, self._scope.backend, raw, self._interface(raw))

    def enum_value(self, member: TypeLibEnum) -> int:
        """Integer value of ``member`` in this object's type library."""
        raw = self._live_raw("enum_value")
        return self._enum_arg(raw, member)

    def to_enum(self, enum_cls: type[E], value: int) -> E | int:
        """Map an integer read from this object to a member of ``enum_cls``."""
        raw = self._live_raw("to_enum")
        return enum_from_value(enum_cls, value, self._scope.backend, raw, self._interface(raw))

    # ------------------------------------------------------------ internals
    def _operation(self, name: str) -> str:
        return f"{self.type_name}.{name}"

    def _dispid(self, raw: Any, name: str) -> int:
        key = name.lower()
        cached = self._local_ids.get(key)
        if cached is not None:
            return cached
        backend = self._scope.backend
        iface = self._interface(raw)
        if iface is not None:
            cached = _DISPID_CACHE.get((iface, key))
        if cached is None:
            try:
                cached = backend.get_ids_of_names(raw, name)
            except Exception as exc:
                info = backend.error_info(exc)
                if info is None:
                    raise
                raise translate(info, operation=self._operation(name)) from exc
            if iface is not None:
                _DISPID_CACHE[(iface, key)] = cached
        self._local_ids[key] = cached
        return cached

    def _invoke(self, name: str, flags: int, args: tuple[Any, ...]) -> Any:
        raw = self._live_raw(name)
        backend = self._scope.backend
        converted = tuple(
            to_com(
                self._enum_arg(raw, arg) if isinstance(arg, TypeLibEnum) else arg,
                backend,
                what=f"argument {i} of {name}",
            )
            for i, arg in enumerate(args)
        )
        dispid = self._dispid(raw, name)
        if logger.isEnabledFor(logging.DEBUG):
            # Member names and argument *types* only: values may be confidential.
            logger.debug(
                "COM %s.%s flags=%d args=(%s)",
                self._label or "IDispatch",
                name,
                flags,
                ", ".join(type(a).__name__ for a in args),
            )
        try:
            result = backend.invoke(raw, dispid, flags, converted)
        except Exception as exc:
            info = backend.error_info(exc)
            if info is None:
                raise
            raise translate(
                info, operation=self._operation(name), argument_count=len(args)
            ) from exc
        if flags & (DISPATCH_PROPERTYPUT | DISPATCH_PROPERTYPUTREF):
            return None
        return from_com(result, backend, what=f"result of {name}")
