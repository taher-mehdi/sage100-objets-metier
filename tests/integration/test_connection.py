"""Read-only connection tests (Phase 2). Results are recorded in the compatibility matrix."""

from __future__ import annotations

import threading

import pytest

from sage100 import (
    Credentials,
    SageConnectionError,
    SageModule,
    SageThreadingError,
    discover,
    open_accounting,
    open_commercial,
)

pytestmark = pytest.mark.integration


def test_discovery_finds_loadable_components() -> None:
    installation = discover()
    registration = installation.require(SageModule.ACCOUNTING)
    assert registration.clsid.startswith("{")


def test_open_and_close_accounting(mae_path: str, credentials: Credentials) -> None:
    with open_accounting(mae_path, credentials=credentials) as cpta:
        assert cpta.is_open
        assert cpta.name
        assert isinstance(cpta.loggable.is_logged, bool)
    assert cpta.closed


def test_reopen_after_close(mae_path: str, credentials: Credentials) -> None:
    for _ in range(2):
        with open_accounting(mae_path, credentials=credentials) as cpta:
            assert cpta.is_open


def test_invalid_path_raises_connection_error(credentials: Credentials) -> None:
    with pytest.raises(SageConnectionError):
        open_accounting(r"C:\does\not\exist\NOPE.mae", credentials=credentials)


def test_wrong_password_is_rejected(mae_path: str) -> None:
    # Records how Sage reports bad credentials; see docs/guides/errors.md.
    with pytest.raises(SageConnectionError):
        open_accounting(mae_path, credentials=Credentials("NO_SUCH_USER_X", "wrong"))


def test_cross_thread_use_is_blocked(mae_path: str, credentials: Credentials) -> None:
    errors: list[BaseException] = []
    with open_accounting(mae_path, credentials=credentials) as cpta:

        def worker() -> None:
            try:
                _ = cpta.is_open
            except BaseException as exc:
                errors.append(exc)

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
    assert isinstance(errors[0], SageThreadingError)


def test_connection_per_thread(mae_path: str, credentials: Credentials) -> None:
    results: list[bool] = []

    def worker() -> None:
        with open_accounting(mae_path, credentials=credentials) as cpta:
            results.append(cpta.is_open)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert results == [True]


def test_open_commercial(mae_path: str, gcm_path: str, credentials: Credentials) -> None:
    with open_commercial(gcm_path, accounting_path=mae_path, credentials=credentials) as cial:
        assert cial.is_open
        assert cial.accounting.is_open
    assert cial.closed
