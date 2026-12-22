# COM threading and lifecycle

Sage 100 Objets Métiers objects live in a **single-threaded apartment
(STA)**. That has three practical consequences.

## 1. One connection per thread

An object may only be used on the thread that created it. sage100 checks this
on every call and raises `SageThreadingError` instead of letting COM hang or
marshal the call to another apartment.

```python
import threading
from sage100 import open_accounting


def worker(path: str) -> None:
    # Each thread opens (and closes) its own connection.
    with open_accounting(path) as cpta:
        ...


threading.Thread(target=worker, args=(r"C:\Sage\Data\BIJOU.mae",)).start()
```

Do not use thread pools to run Sage calls concurrently on a shared
connection, and do not wrap Sage calls in `async` functions: COM calls are
blocking. Whether Sage allows several simultaneous connections to the same
company depends on your licence and edition; verify before relying on it.

## 2. Apartments are entered and left deterministically

`open_accounting()` / `open_commercial()` enter an STA on the calling thread
(`CoInitializeEx(COINIT_APARTMENTTHREADED)`) and `close()` leaves it on the
same thread after releasing every COM reference. Calls nest safely.

If a thread was already initialised as a multithreaded apartment (MTA),
opening fails with `SageThreadingError`. With pywin32, set
`sys.coinit_flags = 2` before importing `pythoncom` if another library
changed the default.

To use the low-level layer directly, manage the apartment yourself:

```python
from sage100.com import ComApartment, ComScope, create_object

with ComApartment() as apartment:
    scope = ComScope(apartment.backend, "tools")
    obj = create_object("Objets100c.Cpta.Stream.1", scope, label="BSCPTAApplication100c")
    ...
    obj.release()
    scope.mark_closed()
```

## 3. Lifetimes are explicit

* Use applications as **context managers**, or call `close()` in `finally`.
* Closing invalidates every object obtained from that connection; using one
  afterwards raises `SageConnectionError` rather than touching freed COM state.
* `ComDispatch.release()` drops one reference immediately.
* Garbage collection is **not** relied upon. An application that is never
  closed emits a `ResourceWarning`; finalisers never call COM because they
  can run on another thread or during interpreter shutdown.
