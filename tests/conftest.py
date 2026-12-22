from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from sage100.com.dispatch import clear_dispid_cache
from sage100.com.lifecycle import ComScope
from sage100.com.typelib import clear_enum_cache

from fakes import FakeBackend


@pytest.fixture
def backend() -> Iterator[FakeBackend]:
    clear_dispid_cache()
    clear_enum_cache()
    fake = FakeBackend()
    yield fake
    clear_dispid_cache()
    clear_enum_cache()


@pytest.fixture
def scope(backend: FakeBackend) -> ComScope:
    return ComScope(backend, "test")
