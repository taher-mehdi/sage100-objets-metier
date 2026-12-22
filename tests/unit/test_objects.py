from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from sage100.com.dispatch import ComDispatch
from sage100.com.lifecycle import ComScope
from sage100.com.typelib import TypeLibEnum
from sage100.exceptions import SageConnectionError, SageConversionError, SageObjectError
from sage100.objects import (
    BoolField,
    DateField,
    EnumField,
    Factory,
    FloatField,
    IntField,
    PersistentObject,
    RefField,
    SageCollection,
    StrField,
)

from fakes import SAGE_ENUMS, FakeBackend, FakeDispatch, make_collection, make_record


class JournalType(TypeLibEnum):
    VENTE = "JournalTypeVente"


class Thing(PersistentObject):
    __sage_interface__ = "IBOThing"
    __sage_key__ = "th_code"
    __slots__ = ()

    th_code = StrField("TH_Code", "Code.", writable=True)
    th_flag = BoolField("TH_Flag")
    th_count = IntField("TH_Count")
    th_amount = FloatField("TH_Amount")
    th_date = DateField("TH_Date")
    th_type = EnumField("TH_Type", JournalType)
    parent = RefField("Parent", lambda: Thing)


class ThingFactory(Factory[Thing]):
    __sage_interface__ = "IBOThingFactory"
    item_type = Thing
    __slots__ = ()

    def read(self, code: str) -> Thing:
        return self._read("ReadCode", code)


def thing(**overrides: object) -> FakeDispatch:
    fields: dict[str, object] = {
        "TH_Code": "A1",
        "TH_Flag": True,
        "TH_Count": 3,
        "TH_Amount": 2.5,
        "TH_Date": dt.datetime(2025, 1, 15),
        "TH_Type": 10,
        "Parent": None,
    }
    fields.update(overrides)
    return make_record("IBOThing", **fields)


@pytest.fixture
def obj(backend: FakeBackend, scope: ComScope) -> Thing:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    return Thing(ComDispatch(thing(), scope, "IBOThing"))


def test_field_conversions(obj: Thing) -> None:
    assert obj.th_code == "A1"
    assert obj.th_flag is True
    assert obj.th_count == 3
    assert obj.th_amount == 2.5
    assert obj.th_date == dt.datetime(2025, 1, 15)
    assert obj.th_type is JournalType.VENTE
    assert obj.parent is None
    assert obj.ismodified is False
    assert obj.ispersistant is True


def test_lenient_but_lossless_conversions(scope: ComScope) -> None:
    o = Thing(ComDispatch(thing(TH_Code=None, TH_Flag=-1, TH_Amount=Decimal("1.25")), scope))
    assert o.th_code == ""
    assert o.th_flag is True
    assert o.th_amount == 1.25


def test_zero_date_is_none(scope: ComScope) -> None:
    o = Thing(ComDispatch(thing(TH_Date=dt.datetime(1899, 12, 30)), scope))
    assert o.th_date is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("TH_Code", 5),
        ("TH_Count", "3"),
        ("TH_Count", True),
        ("TH_Amount", "x"),
        ("TH_Date", "2025"),
    ],
)
def test_type_mismatch_is_reported(scope: ComScope, field: str, value: object) -> None:
    o = Thing(ComDispatch(thing(**{field: value}), scope))
    attr = field.lower()
    with pytest.raises(SageConversionError, match=field) as info:
        getattr(o, attr)
    assert info.value.operation == f"IBOThing.{field}"


def test_fields_are_read_only(obj: Thing) -> None:
    with pytest.raises(AttributeError, match="read-only"):
        obj.th_code = "B"


def test_reference_field(scope: ComScope) -> None:
    child = Thing(ComDispatch(thing(Parent=thing(TH_Code="P")), scope))
    parent = child.parent
    assert isinstance(parent, Thing)
    assert parent.th_code == "P"
    assert parent.raw.scope is scope
    assert parent.raw.type_name == "IBOThing"


def test_field_metadata() -> None:
    fields = Thing.sage_fields()
    assert fields["th_code"].sage_name == "TH_Code"
    assert fields["th_code"].writable
    assert "ismodified" in fields
    assert "(Sage: ``TH_Code``)" in (Thing.th_code.__doc__ or "")


def test_persist_read_refresh(obj: Thing) -> None:
    obj.read()
    obj.refresh()
    assert [e[0] for e in obj.raw.__sage_dispatch__().log][-2:] == ["Read", "Refresh"]


def test_repr(obj: Thing, scope: ComScope) -> None:
    assert repr(obj) == "<Thing 'A1'>"
    scope.mark_closed()
    assert repr(obj) == "<Thing>"  # never raises


def test_release(obj: Thing) -> None:
    obj.release()
    with pytest.raises(SageConnectionError):
        _ = obj.th_code


# ----------------------------------------------------------------- collection
def test_collection_sequence(scope: ComScope) -> None:
    items = [thing(TH_Code=c) for c in "ABCD"]
    col: SageCollection[Thing] = SageCollection(ComDispatch(make_collection(items), scope), Thing)
    assert len(col) == 4
    assert col[0].th_code == "A"
    assert col[-1].th_code == "D"
    assert [t.th_code for t in col[1:3]] == ["B", "C"]
    assert [t.th_code for t in col] == ["A", "B", "C", "D"]
    with pytest.raises(IndexError):
        col[4]
    assert "Thing" in repr(col)
    # 1-based Item on the COM side
    log = col.raw.__sage_dispatch__().log
    assert ("Item", 3, (1,)) in log


def test_empty_collection(scope: ComScope) -> None:
    col = SageCollection(ComDispatch(make_collection([]), scope), Thing)
    assert len(col) == 0
    assert list(col) == []


# -------------------------------------------------------------------- factory
def test_factory_list_and_read(scope: ComScope) -> None:
    records = [thing(TH_Code="A"), thing(TH_Code="B")]
    raw = FakeDispatch(type_name="IBOThingFactory")
    raw.method("List", lambda: make_collection(records))
    raw.method("ListForward", lambda: make_collection(records))
    raw.method("ReadCode", lambda code: next(r for r in records if r["TH_Code"] == code))
    factory = ThingFactory(ComDispatch(raw, scope))
    assert [t.th_code for t in factory.list()] == ["A", "B"]
    assert len(factory.list_forward()) == 2
    assert factory.read("B").th_code == "B"


def test_factory_read_none(scope: ComScope) -> None:
    raw = FakeDispatch(type_name="IBOThingFactory").method("ReadCode", lambda code: None)
    with pytest.raises(SageObjectError, match="returned no object"):
        ThingFactory(ComDispatch(raw, scope)).read("X")
