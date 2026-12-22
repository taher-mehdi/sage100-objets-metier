r"""Read-only access to the COM class registrations in the Windows registry.

The :class:`RegistryReader` protocol isolates discovery logic from ``winreg``
so it can be tested with :class:`DictRegistry` on any platform.

Paths are relative to the *classes root* (what ``HKEY_CLASSES_ROOT`` shows),
for example ``"Objets100c.Cpta.Stream\\CLSID"`` or ``"CLSID\\{...}\\InprocServer32"``.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator, Mapping
from enum import StrEnum
from typing import Any, Protocol

__all__ = ["DictRegistry", "RegistryReader", "RegistryView", "WinRegistryReader"]


class RegistryView(StrEnum):
    """Which registry view to read (see "Registry redirector" in Windows docs)."""

    #: The view CoCreateInstance uses in *this* process.
    NATIVE = "native"
    #: The 32-bit view (``WOW6432Node`` on 64-bit Windows).
    WOW64_32 = "32-bit"
    #: The 64-bit view.
    WOW64_64 = "64-bit"


class RegistryReader(Protocol):
    """Minimal read-only registry interface used by discovery."""

    def read_value(self, path: str, name: str, view: RegistryView) -> str | None:
        """Return a string value (``""`` = default value) or ``None`` if absent."""

    def key_exists(self, path: str, view: RegistryView) -> bool:
        """Return whether the key exists."""

    def subkeys(self, path: str, view: RegistryView) -> Iterable[str]:
        """Yield the names of the immediate subkeys of ``path`` (``""`` = root)."""


class DictRegistry:
    """In-memory registry for tests and offline diagnostics.

    Args:
        views: Mapping of view → {key path → {value name → value}}. Key paths
            are case-insensitive, like the real registry. The ``NATIVE`` view
            falls back to ``native_fallback`` when it has no entry of its own.
        native_fallback: The view NATIVE resolves to (the process bitness).
    """

    def __init__(
        self,
        views: Mapping[RegistryView, Mapping[str, Mapping[str, str]]],
        native_fallback: RegistryView = RegistryView.WOW64_32,
    ) -> None:
        self._views = {
            view: {
                path.lower(): {k.lower(): v for k, v in values.items()}
                for path, values in keys.items()
            }
            for view, keys in views.items()
        }
        self._original = {
            view: {path.lower(): path for path in keys} for view, keys in views.items()
        }
        self._native_fallback = native_fallback

    def _resolve(self, view: RegistryView) -> RegistryView:
        if view is RegistryView.NATIVE and view not in self._views:
            return self._native_fallback
        return view

    def read_value(self, path: str, name: str, view: RegistryView) -> str | None:
        keys = self._views.get(self._resolve(view), {})
        return keys.get(path.lower(), {}).get(name.lower())

    def key_exists(self, path: str, view: RegistryView) -> bool:
        keys = self._views.get(self._resolve(view), {})
        prefix = path.lower() + "\\"
        return path.lower() in keys or any(k.startswith(prefix) for k in keys)

    def subkeys(self, path: str, view: RegistryView) -> Iterator[str]:
        view = self._resolve(view)
        prefix = (path.lower() + "\\") if path else ""
        seen: set[str] = set()
        for lower, original in self._original.get(view, {}).items():
            if lower.startswith(prefix):
                child = original[len(prefix) :].split("\\", 1)[0]
                if child and child.lower() not in seen:
                    seen.add(child.lower())
                    yield child


class WinRegistryReader:  # pragma: no cover - exercised on Windows only
    r""":class:`RegistryReader` backed by :mod:`winreg`.

    Looks in ``HKEY_CURRENT_USER\\Software\\Classes`` then
    ``HKEY_LOCAL_MACHINE\\SOFTWARE\\Classes``, which is how ``HKEY_CLASSES_ROOT``
    merges per-user and machine-wide registrations.
    """

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise OSError("WinRegistryReader is only available on Windows.")
        import winreg

        self._winreg: Any = winreg
        self._roots = (
            (winreg.HKEY_CURRENT_USER, "Software\\Classes"),
            (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\Classes"),
        )
        self._flags = {
            RegistryView.NATIVE: 0,
            RegistryView.WOW64_32: winreg.KEY_WOW64_32KEY,
            RegistryView.WOW64_64: winreg.KEY_WOW64_64KEY,
        }

    def _open(self, path: str, view: RegistryView) -> Iterator[object]:
        wr = self._winreg
        access = wr.KEY_READ | self._flags[view]
        for hive, base in self._roots:
            full = f"{base}\\{path}" if path else base
            try:
                yield wr.OpenKey(hive, full, 0, access)
            except OSError:
                continue

    def read_value(self, path: str, name: str, view: RegistryView) -> str | None:
        wr = self._winreg
        for key in self._open(path, view):
            with key:  # type: ignore[attr-defined]
                try:
                    value, kind = wr.QueryValueEx(key, name)
                except OSError:
                    continue
            if kind == wr.REG_EXPAND_SZ:
                value = wr.ExpandEnvironmentStrings(value)
            return str(value)
        return None

    def key_exists(self, path: str, view: RegistryView) -> bool:
        for key in self._open(path, view):
            key.Close()  # type: ignore[attr-defined]
            return True
        return False

    def subkeys(self, path: str, view: RegistryView) -> Iterator[str]:
        wr = self._winreg
        seen: set[str] = set()
        for key in self._open(path, view):
            with key:  # type: ignore[attr-defined]
                index = 0
                while True:
                    try:
                        name = wr.EnumKey(key, index)
                    except OSError:
                        break
                    index += 1
                    if name.lower() not in seen:
                        seen.add(name.lower())
                        yield name
