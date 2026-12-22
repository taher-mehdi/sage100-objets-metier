"""Ownership and lifetime tracking for COM objects.

Every wrapped COM reference belongs to a :class:`ComScope`. A scope records the
thread (and therefore the single-threaded apartment) that created it and
whether it is still open. Wrappers check their scope before each COM call, so
misuse fails with a clear Python exception instead of a crash, a hang, or a
call silently marshalled to another apartment.

Checking costs one ``threading.get_ident()`` call and one attribute read.
"""

from __future__ import annotations

import threading

from sage100.com.backend import ComBackend
from sage100.exceptions import SageConnectionError, SageThreadingError

__all__ = ["ComScope"]


class ComScope:
    """The lifetime and thread affinity shared by a group of COM references.

    A scope is typically owned by one Sage application object (one open
    company). Closing the scope invalidates every wrapper created under it.

    Args:
        backend: The COM backend used for calls made under this scope.
        name: Short label used in error messages, e.g. ``"accounting"``.
    """

    __slots__ = ("_closed", "backend", "name", "thread_id", "thread_name")

    def __init__(self, backend: ComBackend, name: str) -> None:
        current = threading.current_thread()
        self.backend = backend
        self.name = name
        self.thread_id = threading.get_ident()
        self.thread_name = current.name
        self._closed = False

    @property
    def closed(self) -> bool:
        """Whether the scope has been closed."""
        return self._closed

    def check(self, operation: str) -> None:
        """Raise if the scope cannot be used from the calling thread right now.

        Raises:
            SageConnectionError: The scope has been closed.
            SageThreadingError: Called from a thread other than the owner.
        """
        if self._closed:
            raise SageConnectionError(
                f"The {self.name} connection is closed.",
                operation=operation,
                hint="Objects obtained from a connection cannot be used after it is closed.",
            )
        if threading.get_ident() != self.thread_id:
            raise SageThreadingError(
                f"COM object of the {self.name} connection used from thread "
                f"{threading.current_thread().name!r}; it belongs to thread "
                f"{self.thread_name!r}.",
                operation=operation,
                hint=(
                    "Sage COM objects live in a single-threaded apartment. Open a "
                    "separate connection per thread instead of sharing one."
                ),
            )

    def mark_closed(self) -> None:
        """Invalidate the scope. Idempotent."""
        self._closed = True

    def __repr__(self) -> str:
        state = "closed" if self._closed else "open"
        return f"<ComScope {self.name!r} {state} thread={self.thread_name!r}>"
