"""Low-level COM layer: apartments, activation, dispatch and value conversion.

Most applications do not need this package directly. It is public so that
advanced users can reach Sage members the typed API does not cover yet, with
the same thread checks, conversions and error mapping. Using it bypasses the
verification status documented for typed wrappers: you are responsible for
checking member names and argument types against the Sage reference.
"""

from sage100.com.activation import create_object
from sage100.com.backend import ComBackend, default_backend
from sage100.com.conversion import COM_ZERO_DATE, NOTHING, from_com, to_com
from sage100.com.dispatch import ComDispatch, clear_dispid_cache
from sage100.com.lifecycle import ComScope
from sage100.com.runtime import ComApartment

__all__ = [
    "COM_ZERO_DATE",
    "NOTHING",
    "ComApartment",
    "ComBackend",
    "ComDispatch",
    "ComScope",
    "clear_dispid_cache",
    "create_object",
    "default_backend",
    "from_com",
    "to_com",
]
