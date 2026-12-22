from __future__ import annotations

import datetime as dt
from decimal import Decimal
from enum import IntEnum

import pytest

from sage100.com.conversion import COM_ZERO_DATE, NOTHING, from_com, to_com
from sage100.exceptions import SageConversionError

from fakes import NULL, FakeBackend, FakeDispatch


class DocumentType(IntEnum):
    DEVIS = 0
    BON_COMMANDE = 1


@pytest.mark.parametrize(
    "value",
    [True, False, 0, -(2**31), 2**31 - 1, 1.5, "abc", "", Decimal("12.3456")],
)
def test_passthrough_values(backend: FakeBackend, value: object) -> None:
    out = to_com(value, backend)
    assert out == value
    assert type(out) is type(value)


def test_bool_is_not_treated_as_int(backend: FakeBackend) -> None:
    assert to_com(True, backend) is True


def test_int_enum_becomes_plain_int(backend: FakeBackend) -> None:
    out = to_com(DocumentType.BON_COMMANDE, backend)
    assert out == 1
    assert type(out) is int


@pytest.mark.parametrize("value", [2**31, -(2**31) - 1])
def test_int_out_of_range(backend: FakeBackend, value: int) -> None:
    with pytest.raises(SageConversionError, match="32-bit"):
        to_com(value, backend, what="argument 0 of X")


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_non_finite_float(backend: FakeBackend, value: float) -> None:
    with pytest.raises(SageConversionError, match="finite"):
        to_com(value, backend)


def test_decimal_precision_and_range(backend: FakeBackend) -> None:
    with pytest.raises(SageConversionError, match="4 decimal places"):
        to_com(Decimal("1.23456"), backend)
    with pytest.raises(SageConversionError, match="currency range"):
        to_com(Decimal("922337203685478"), backend)
    with pytest.raises(SageConversionError, match="finite"):
        to_com(Decimal("NaN"), backend)


def test_dates(backend: FakeBackend) -> None:
    naive = dt.datetime(2025, 1, 15, 10, 30)
    assert to_com(naive, backend) == naive
    assert to_com(dt.date(2025, 1, 15), backend) == dt.datetime(2025, 1, 15)
    aware = dt.datetime(2025, 1, 15, tzinfo=dt.UTC)
    with pytest.raises(SageConversionError, match="timezone-aware"):
        to_com(aware, backend)


def test_none_is_rejected_with_hint(backend: FakeBackend) -> None:
    with pytest.raises(SageConversionError) as info:
        to_com(None, backend, what="argument 1 of QueryTiers")
    assert "NOTHING" in str(info.value)
    assert "argument 1 of QueryTiers" in str(info.value)


def test_nothing_and_objects(backend: FakeBackend) -> None:
    assert to_com(NOTHING, backend) is NULL
    raw = FakeDispatch()
    assert to_com(raw, backend) is raw

    class Wrapper:
        def __sage_dispatch__(self) -> FakeDispatch:
            return raw

    assert to_com(Wrapper(), backend) is raw
    assert repr(NOTHING) == "NOTHING"
    assert not NOTHING


def test_unsupported_type(backend: FakeBackend) -> None:
    with pytest.raises(SageConversionError, match="unsupported type bytes"):
        to_com(b"raw", backend)


def test_error_message_does_not_contain_value(backend: FakeBackend) -> None:
    with pytest.raises(SageConversionError) as info:
        to_com(2**40, backend, what="argument 0 of Foo")
    assert str(2**40) not in str(info.value)


def test_from_com_scalars(backend: FakeBackend) -> None:
    for value in (None, True, 3, 2.5, "x", Decimal("1.5")):
        assert from_com(value, backend) == value


def test_from_com_strips_tzinfo_without_shifting(backend: FakeBackend) -> None:
    class PyTime(dt.datetime):  # stands in for pywintypes.TimeType
        pass

    value = PyTime(2025, 3, 1, 8, 0, tzinfo=dt.UTC)
    out = from_com(value, backend)
    assert out == dt.datetime(2025, 3, 1, 8, 0)
    assert out.tzinfo is None
    assert type(out) is dt.datetime


def test_from_com_tuple_and_dispatch(backend: FakeBackend) -> None:
    raw = FakeDispatch()
    assert from_com((1, "a", raw), backend) == (1, "a", raw)


def test_from_com_unsupported(backend: FakeBackend) -> None:
    with pytest.raises(SageConversionError, match="unsupported type"):
        from_com(object(), backend, what="result of Foo")


def test_zero_date_constant() -> None:
    assert dt.datetime(1899, 12, 30) == COM_ZERO_DATE
