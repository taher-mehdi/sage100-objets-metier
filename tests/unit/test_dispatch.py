from __future__ import annotations

import logging
import threading

import pytest

from sage100.com.backend import (
    DISPATCH_METHOD,
    DISPATCH_PROPERTYGET,
    DISPATCH_PROPERTYPUT,
    DISPATCH_PROPERTYPUTREF,
)
from sage100.com.conversion import NOTHING
from sage100.com.dispatch import ComDispatch
from sage100.com.hresult import DISP_E_EXCEPTION
from sage100.com.lifecycle import ComScope
from sage100.exceptions import (
    SageConnectionError,
    SageConversionError,
    SageObjectError,
    SageOperationError,
    SageThreadingError,
)

from fakes import NULL, FakeBackend, FakeDispatch, com_error

GET = DISPATCH_METHOD | DISPATCH_PROPERTYGET


def client(iid: str | None = "{IID-CLIENT}") -> FakeDispatch:
    d = FakeDispatch(type_name="IBOClient3", iid=iid)
    d.prop("CT_Num", "CARAT").prop("CT_Intitule", "Carat SA").prop("Tiers", None, putref=True)
    d.method("CAPeriode", lambda start, end: 42.0)
    return d


def test_get_set_call(scope: ComScope) -> None:
    raw = client()
    obj = ComDispatch(raw, scope)
    assert obj.get("CT_Num") == "CARAT"
    obj.set("CT_Intitule", "Nouveau")
    assert raw["CT_Intitule"] == "Nouveau"
    assert obj.call("CAPeriode", 1, 2) == 42.0
    assert raw.log == [
        ("CT_Num", GET, ()),
        ("CT_Intitule", DISPATCH_PROPERTYPUT, ("Nouveau",)),
        ("CAPeriode", GET, (1, 2)),
    ]


def test_member_names_are_case_insensitive(scope: ComScope) -> None:
    obj = ComDispatch(client(), scope)
    assert obj.get("ct_num") == "CARAT"


def test_dispid_cache_is_shared_per_interface(backend: FakeBackend, scope: ComScope) -> None:
    objects = [ComDispatch(client(), scope) for _ in range(50)]
    for obj in objects:
        obj.get("CT_Num")
        obj.get("CT_Num")
    assert backend.get_ids_calls == 1


def test_dispid_cache_per_object_without_typeinfo(backend: FakeBackend, scope: ComScope) -> None:
    objects = [ComDispatch(client(iid=None), scope) for _ in range(3)]
    for obj in objects:
        obj.get("CT_Num")
        obj.get("CT_Num")
    assert backend.get_ids_calls == 3


def test_unknown_member_maps_to_object_error(scope: ComScope) -> None:
    obj = ComDispatch(client(), scope)
    with pytest.raises(SageObjectError) as info:
        obj.get("DoesNotExist")
    assert info.value.operation == "IBOClient3.DoesNotExist"


def test_sage_exception_maps_to_operation_error(scope: ComScope) -> None:
    raw = client()

    def fail() -> None:
        raise com_error(DISP_E_EXCEPTION, "Exception occurred.", "Le compte n'existe pas")

    raw.method("Write", fail)
    with pytest.raises(SageOperationError, match="Le compte n'existe pas") as info:
        ComDispatch(raw, scope).call("Write")
    assert info.value.operation == "IBOClient3.Write"
    assert isinstance(info.value.__cause__, Exception)


def test_object_values_use_putref(scope: ComScope) -> None:
    raw = client()
    other = ComDispatch(client(), scope)
    ComDispatch(raw, scope).set("Tiers", other)
    assert raw.log[-1][0:2] == ("Tiers", DISPATCH_PROPERTYPUTREF)
    ComDispatch(raw, scope).set("Tiers", NOTHING)
    assert raw["Tiers"] is NULL


def test_putref_falls_back_to_put(scope: ComScope) -> None:
    raw = client().prop("Journal", None)  # no putref support
    ComDispatch(raw, scope).set("Journal", ComDispatch(client(), scope))
    flags = [entry[1] for entry in raw.log]
    assert flags == [DISPATCH_PROPERTYPUTREF, DISPATCH_PROPERTYPUT]


def test_putref_fallback_does_not_hide_other_errors(scope: ComScope) -> None:
    raw = client().prop("Journal", None, readonly=True)
    with pytest.raises(SageObjectError):
        ComDispatch(raw, scope).set("Journal", ComDispatch(client(), scope))


def test_dispatch_results_stay_raw(scope: ComScope) -> None:
    child = client()
    raw = FakeDispatch(type_name="IBOClientFactory3").method("ReadNumero", lambda n: child)
    factory = ComDispatch(raw, scope)
    result = factory.call("ReadNumero", "CARAT")
    assert result is child
    wrapped = factory.wrap(result, "IBOClient3")
    assert wrapped.scope is scope
    assert wrapped.get("CT_Num") == "CARAT"


def test_arguments_are_validated_before_the_call(scope: ComScope) -> None:
    raw = client()
    with pytest.raises(SageConversionError, match="argument 1 of CAPeriode"):
        ComDispatch(raw, scope).call("CAPeriode", 1, None)
    assert raw.log == []


def test_release(scope: ComScope) -> None:
    obj = ComDispatch(client(), scope)
    obj.release()
    obj.release()
    assert obj.released
    with pytest.raises(SageConnectionError, match="released"):
        obj.get("CT_Num")


def test_closed_scope(scope: ComScope) -> None:
    obj = ComDispatch(client(), scope)
    scope.mark_closed()
    with pytest.raises(SageConnectionError, match="closed"):
        obj.get("CT_Num")


def test_wrong_thread_is_rejected(scope: ComScope) -> None:
    raw = client()
    obj = ComDispatch(raw, scope)
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            obj.get("CT_Num")
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=worker, name="worker-1")
    thread.start()
    thread.join()
    assert len(errors) == 1
    assert isinstance(errors[0], SageThreadingError)
    assert "worker-1" in str(errors[0])
    assert raw.log == []


def test_null_reference_rejected(scope: ComScope) -> None:
    with pytest.raises(SageObjectError, match="null"):
        ComDispatch(None, scope)


def test_type_name_and_repr(scope: ComScope) -> None:
    obj = ComDispatch(client(), scope)
    assert obj.type_name == "IBOClient3"
    assert "IBOClient3" in repr(obj)


def test_debug_log_has_types_not_values(scope: ComScope, caplog: pytest.LogCaptureFixture) -> None:
    obj = ComDispatch(client(), scope, "IBOClient3")
    with caplog.at_level(logging.DEBUG, logger="sage100.com"):
        obj.set("CT_Intitule", "TopSecretCustomer")
    assert "CT_Intitule" in caplog.text
    assert "str" in caplog.text
    assert "TopSecretCustomer" not in caplog.text


def test_non_com_exceptions_propagate(scope: ComScope) -> None:
    raw = client().method("Explode", lambda: (_ for _ in ()).throw(KeyError("x")))
    with pytest.raises(KeyError):
        ComDispatch(raw, scope).call("Explode")
