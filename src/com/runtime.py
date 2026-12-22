"""COM apartment management.

Sage 100 Objets Métiers objects must be created and used inside a
single-threaded apartment (STA). :class:`ComApartment` enters an STA on the
current thread and leaves it deterministically, on the same thread.

``CoInitializeEx`` is reference counted per thread, so apartments nest: each
successful enter is paired with exactly one ``CoUninitialize`` on exit. Opening
a connection with :func:`sage100.open_accounting` manages its own apartment;
use :class:`ComApartment` directly only when working with :class:`ComDispatch`
or worker threads.
"""

from __future__ import annotations

import gc
import threading
from types import TracebackType

from sage100.com.backend import ComBackend, default_backend
from sage100.com.hresult import RPC_E_CHANGED_MODE
from sage100.exceptions import SageThreadingError

__all__ = ["ComApartment"]


class ComApartment:
    """Context manager that keeps the current thread in a COM STA.

    Example:
        >>> import threading
        >>> from sage100.com import ComApartment
        >>> def worker():
        ...     with ComApartment():
        ...         ...  # open a connection and use it on this thread only

    Args:
        backend: COM backend; defaults to pywin32.
    """

    def __init__(self, backend: ComBackend | None = None) -> None:
        self._backend = backend
        self._thread_id: int | None = None

    @property
    def backend(self) -> ComBackend:
        """The backend used by this apartment."""
        if self._backend is None:
            self._backend = default_backend()
        return self._backend

    @property
    def active(self) -> bool:
        """Whether :meth:`enter` succeeded and :meth:`exit` has not run yet."""
        return self._thread_id is not None

    def enter(self) -> None:
        """Initialise COM as an STA on the calling thread.

        Raises:
            SageThreadingError: The thread is already in a multithreaded
                apartment (MTA), or the apartment is already active.
        """
        if self._thread_id is not None:
            raise SageThreadingError("This ComApartment is already active.")
        backend = self.backend
        try:
            backend.co_initialize()
        except Exception as exc:
            info = backend.error_info(exc)
            if info is not None and info.hresult == RPC_E_CHANGED_MODE:
                raise SageThreadingError(
                    "This thread is already initialised as a multithreaded COM apartment.",
                    hresult=info.hresult,
                    operation="CoInitializeEx",
                    hint=(
                        "Sage objects need a single-threaded apartment. Use a thread "
                        "that has not called CoInitializeEx(COINIT_MULTITHREADED), or "
                        "set sys.coinit_flags = 2 before importing pythoncom."
                    ),
                ) from exc
            raise
        self._thread_id = threading.get_ident()

    def exit(self) -> None:
        """Leave the apartment entered by :meth:`enter`. Idempotent.

        Runs a garbage collection first so that unreachable COM wrappers are
        released before COM is uninitialised.

        Raises:
            SageThreadingError: Called from a different thread than :meth:`enter`.
        """
        if self._thread_id is None:
            return
        if threading.get_ident() != self._thread_id:
            raise SageThreadingError(
                "A COM apartment must be left on the thread that entered it.",
                operation="CoUninitialize",
            )
        gc.collect()
        self._thread_id = None
        self.backend.co_uninitialize()

    def __enter__(self) -> ComApartment:
        self.enter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.exit()
