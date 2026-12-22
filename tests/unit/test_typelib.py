from __future__ import annotations

import pytest

from sage100.com.dispatch import ComDispatch
from sage100.com.lifecycle import ComScope
from sage100.com.typelib import TypeLibEnum
from sage100.exceptions import SageConversionError, SageObjectError

from fakes import SAGE_ENUMS, FakeBackend, FakeDispatch


class TiersType(TypeLibEnum):
    CLIENT = "TiersTypeClient"
    FOURNISSEUR = "TiersTypeFournisseur"


class SuiviStockType(TypeLibEnum):
    SERIE = "SuiviStockTypeSerie"  # the reference spells it "SuivistockTypeSerie"


class Unknown(TypeLibEnum):
    A = "UnknownA"


@pytest.fixture
def factory(backend: FakeBackend, scope: ComScope) -> tuple[FakeDispatch, ComDispatch]:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    raw = FakeDispatch(type_name="IBOTiersFactory3", iid="{IID-TIERSFACTORY}")
    raw.method("QueryTypeNumeroOrderNumero", lambda t, a, b: (t, a, b))
    raw.prop("CT_Type", 21)
    return raw, ComDispatch(raw, scope)


def test_enum_argument_resolved_by_name(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    raw, obj = factory
    obj.call("QueryTypeNumeroOrderNumero", TiersType.CLIENT, "A", "Z")
    assert raw.log[-1][2] == (20, "A", "Z")


def test_int_still_accepted(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    raw, obj = factory
    obj.call("QueryTypeNumeroOrderNumero", 99, "A", "Z")
    assert raw.log[-1][2] == (99, "A", "Z")


def test_reverse_mapping(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    _, obj = factory
    assert obj.to_enum(TiersType, obj.get("CT_Type")) is TiersType.FOURNISSEUR
    assert obj.enum_value(TiersType.FOURNISSEUR) == 21


def test_constant_unknown_to_python_returns_int(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    _, obj = factory
    assert obj.to_enum(TiersType, 22) == 22  # TiersTypeSalarie, not declared above


def test_value_not_in_typelib(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    _, obj = factory
    with pytest.raises(SageConversionError, match="not a constant"):
        obj.to_enum(TiersType, 999)


def test_case_insensitive_constant_names(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    _, obj = factory
    assert obj.enum_value(SuiviStockType.SERIE) == 51
    assert obj.to_enum(SuiviStockType, 51) is SuiviStockType.SERIE


def test_missing_enum(factory: tuple[FakeDispatch, ComDispatch]) -> None:
    _, obj = factory
    with pytest.raises(SageObjectError, match="not defined"):
        obj.enum_value(Unknown.A)


def test_missing_constant(backend: FakeBackend, factory: tuple[FakeDispatch, ComDispatch]) -> None:
    backend.enums["{LIB-OBJETS100C}"] = {"TiersType": {"TiersTypeClient": 20}}
    _, obj = factory
    with pytest.raises(SageConversionError, match="TiersTypeFournisseur"):
        obj.enum_value(TiersType.FOURNISSEUR)


def test_no_type_library(scope: ComScope) -> None:
    obj = ComDispatch(FakeDispatch(typelib=None, iid=None), scope)
    with pytest.raises(SageObjectError, match="type library"):
        obj.enum_value(TiersType.CLIENT)


def test_table_loaded_once_per_typelib(backend: FakeBackend, scope: ComScope) -> None:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    for _ in range(5):
        obj = ComDispatch(FakeDispatch(iid="{IID-SAME}"), scope)
        obj.enum_value(TiersType.CLIENT)
    assert backend.typelib_calls == 1
