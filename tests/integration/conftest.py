"""Integration tests against a real Sage 100 installation.

They are skipped unless all of the following hold:

* running on Windows with pywin32 installed;
* ``SAGE100_TEST_MAE`` points to the ``.mae`` file of a **test** company;
* for commercial tests, ``SAGE100_TEST_GCM`` points to its ``.gcm`` file.

Optional: ``SAGE100_TEST_USER`` / ``SAGE100_TEST_PASSWORD``.

Tests marked ``writes`` additionally require ``SAGE100_TEST_ALLOW_WRITES=1``.
Never point these variables at a production company.
"""

from __future__ import annotations

import os
import sys

import pytest

from sage100 import Credentials


def _env(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    reason = None
    if sys.platform != "win32":
        reason = "integration tests need Windows"
    elif _env("SAGE100_TEST_MAE") is None:
        reason = "set SAGE100_TEST_MAE to a test company to run integration tests"
    allow_writes = _env("SAGE100_TEST_ALLOW_WRITES") == "1"
    for item in items:
        if "integration" not in item.keywords:
            continue
        if reason:
            item.add_marker(pytest.mark.skip(reason=reason))
        elif "writes" in item.keywords and not allow_writes:
            item.add_marker(pytest.mark.skip(reason="set SAGE100_TEST_ALLOW_WRITES=1"))


@pytest.fixture(scope="session")
def mae_path() -> str:
    value = _env("SAGE100_TEST_MAE")
    assert value is not None
    return value


@pytest.fixture(scope="session")
def gcm_path() -> str:
    value = _env("SAGE100_TEST_GCM")
    if value is None:
        pytest.skip("set SAGE100_TEST_GCM to run commercial integration tests")
    return value


@pytest.fixture(scope="session")
def credentials() -> Credentials:
    return Credentials.from_env(prefix="SAGE100_TEST_")
