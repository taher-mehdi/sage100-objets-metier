from __future__ import annotations

import threading

import pytest

from sage100.com.activation import create_object
from sage100.com.lifecycle import ComScope
from sage100.com.runtime import ComApartment
from sage100.exceptions import (
    SageConfigurationError,
    SageInstallationError,
    SageThreadingError,
)

from fakes import CPTA_CLSID, RPC_E_CHANGED_MODE, FakeBackend, FakeDispatch


def test_apartment_is_balanced(backend: FakeBackend) -> None:
    with ComApartment(backend) as outer:
        assert outer.active
        assert backend.depth() == 1
        with ComApartment(backend):
            assert backend.depth() == 2
        assert backend.depth() == 1
    assert backend.depth() == 0
    assert not outer.active


def test_exit_is_idempotent(backend: FakeBackend) -> None:
    apartment = ComApartment(backend)
    apartment.enter()
    apartment.exit()
    apartment.exit()
    assert backend.depth() == 0


def test_double_enter_rejected(backend: FakeBackend) -> None:
    apartment = ComApartment(backend)
    apartment.enter()
    with pytest.raises(SageThreadingError, match="already active"):
        apartment.enter()
    apartment.exit()


def test_mta_thread_is_reported(backend: FakeBackend) -> None:
    backend.fail_initialize_with = RPC_E_CHANGED_MODE
    with pytest.raises(SageThreadingError, match="multithreaded") as info:
        ComApartment(backend).enter()
    assert info.value.hint is not None
    assert "coinit_flags" in info.value.hint


def test_exit_on_other_thread_rejected(backend: FakeBackend) -> None:
    apartment = ComApartment(backend)
    apartment.enter()
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            apartment.exit()
        except BaseException as exc:
            errors.append(exc)

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert isinstance(errors[0], SageThreadingError)
    apartment.exit()
    assert backend.depth() == 0


def test_scope_repr_and_closed(backend: FakeBackend) -> None:
    scope = ComScope(backend, "accounting")
    assert "open" in repr(scope)
    scope.mark_closed()
    assert scope.closed
    assert "closed" in repr(scope)


@pytest.mark.parametrize("target", [CPTA_CLSID, CPTA_CLSID.strip("{}"), CPTA_CLSID.lower()])
def test_create_object_accepts_clsid_forms(
    backend: FakeBackend, scope: ComScope, target: str
) -> None:
    backend.register(CPTA_CLSID, lambda: FakeDispatch(type_name="BSCPTAApplication100c"))
    obj = create_object(target, scope, label="BSCPTAApplication100c")
    assert obj.type_name == "BSCPTAApplication100c"


def test_create_object_not_registered(scope: ComScope) -> None:
    with pytest.raises(SageInstallationError, match="could not be created") as info:
        create_object(CPTA_CLSID, scope, label="BSCPTAApplication100c")
    assert info.value.operation is not None
    assert CPTA_CLSID in info.value.operation


def test_create_object_requires_target(scope: ComScope) -> None:
    with pytest.raises(SageConfigurationError):
        create_object("  ", scope, label="x")
