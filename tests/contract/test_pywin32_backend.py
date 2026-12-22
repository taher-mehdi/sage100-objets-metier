"""Contract tests of the COM layer against a real COM server shipped with Windows.

``Scripting.Dictionary`` (scrrun.dll) is available on every Windows install in
both 32- and 64-bit flavours, so these tests check the real pywin32 behaviour
our conversion and error policies rely on (argument order, VT_DATE, VT_CY,
null object references, EXCEPINFO mapping) without needing Sage.

They run on the Windows CI jobs and are skipped elsewhere.
"""

from __future__ import annotations

import datetime as dt
import sys
import threading
from collections.abc import Iterator
from decimal import Decimal

import pytest

from sage100.com import NOTHING, ComApartment, ComDispatch, ComScope, create_object
from sage100.exceptions import SageObjectError, SageOperationError, SageThreadingError

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="needs Windows COM")


@pytest.fixture
def dictionary() -> Iterator[ComDispatch]:
    with ComApartment() as apartment:
        scope = ComScope(apartment.backend, "contract")
        obj = create_object("Scripting.Dictionary", scope, label="IDictionary")
        yield obj
        obj.release()
        scope.mark_closed()


def test_argument_order_is_preserved(dictionary: ComDispatch) -> None:
    dictionary.call("Add", "key", "value")
    assert dictionary.call("Item", "key") == "value"
    assert dictionary.get("Count") == 1
    assert dictionary.call("Exists", "key") is True


@pytest.mark.parametrize(
    "value",
    [True, False, 0, -5, 2**31 - 1, 1.25, "été", Decimal("1234.5678")],
)
def test_scalar_round_trip(dictionary: ComDispatch, value: object) -> None:
    dictionary.call("Add", "k", value)
    out = dictionary.call("Item", "k")
    assert out == value
    assert type(out) is type(value)


def test_date_round_trip_is_naive(dictionary: ComDispatch) -> None:
    value = dt.datetime(2025, 1, 15, 10, 30, 0)
    dictionary.call("Add", "d", value)
    out = dictionary.call("Item", "d")
    assert out == value
    assert out.tzinfo is None
    assert type(out) is dt.datetime


def test_date_only_becomes_midnight(dictionary: ComDispatch) -> None:
    dictionary.call("Add", "d", dt.date(2024, 2, 29))
    assert dictionary.call("Item", "d") == dt.datetime(2024, 2, 29)


def test_nothing_and_objects(dictionary: ComDispatch) -> None:
    dictionary.call("Add", "n", NOTHING)
    assert dictionary.call("Item", "n") is None
    dictionary.call("Add", "self", dictionary)
    inner = dictionary.wrap(dictionary.call("Item", "self"))
    assert inner.get("Count") == 2


def test_server_exception_maps_to_operation_error(dictionary: ComDispatch) -> None:
    dictionary.call("Add", "dup", 1)
    with pytest.raises(SageOperationError) as info:
        dictionary.call("Add", "dup", 2)
    assert info.value.operation is not None
    assert info.value.operation.endswith(".Add")


def test_unknown_member(dictionary: ComDispatch) -> None:
    with pytest.raises(SageObjectError):
        dictionary.get("NoSuchMember")


def test_property_put(dictionary: ComDispatch) -> None:
    dictionary.set("CompareMode", 1)  # TextCompare; allowed while empty
    assert dictionary.get("CompareMode") == 1


def test_wrong_thread(dictionary: ComDispatch) -> None:
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            dictionary.get("Count")
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert isinstance(errors[0], SageThreadingError)


def test_interface_key_and_type_name(dictionary: ComDispatch) -> None:
    backend = dictionary.scope.backend
    raw = dictionary.__sage_dispatch__()
    assert backend.interface_key(raw)
    assert backend.type_name(raw)


# ------------------------------------------------- type-library enumerations
from sage100.com.typelib import TypeLibEnum  # noqa: E402


class CompareMethod(TypeLibEnum):
    """Enumeration of the Microsoft Scripting Runtime type library."""

    BINARY = "BinaryCompare"
    TEXT = "TextCompare"


def test_enum_resolved_from_real_typelib(dictionary: ComDispatch) -> None:
    assert dictionary.enum_value(CompareMethod.TEXT) == 1
    dictionary.set("CompareMode", CompareMethod.TEXT)
    assert dictionary.to_enum(CompareMethod, dictionary.get("CompareMode")) is CompareMethod.TEXT
