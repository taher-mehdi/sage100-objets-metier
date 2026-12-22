"""Discover which Sage 100 Objets Métiers COM components are installed and usable.

Discovery answers three questions for each module (accounting and commercial):

1. Which ProgIDs and CLSIDs are registered, and in which registry view?
2. Where is the COM server, and what is its CPU architecture and threading model?
3. Can *this* Python process load it? ``CoCreateInstance`` only sees the
   registry view native to the process, and an in-process DLL must have the
   same bitness as Python. Sage documents ``Objets100c.dll`` as 32-bit.

Results are cached per process (registry scans are slow); call
:func:`clear_discovery_cache` after installing or registering Sage.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum
from functools import cache

from sage100.discovery.pe import Architecture, pe_architecture, python_architecture
from sage100.discovery.registry import RegistryReader, RegistryView, WinRegistryReader
from sage100.exceptions import SageInstallationError

__all__ = [
    "ComponentInfo",
    "ComponentRegistration",
    "SageInstallation",
    "SageModule",
    "clear_discovery_cache",
    "discover",
]

logger = logging.getLogger("sage100.discovery")


class SageModule(StrEnum):
    """Sage 100 Objets Métiers application classes."""

    #: ``BSCPTAApplication100c`` (Comptabilité).
    ACCOUNTING = "accounting"
    #: ``BSCIALApplication100c`` (Gestion commerciale).
    COMMERCIAL = "commercial"

    @property
    def base_prog_id(self) -> str:
        """Version-independent ProgID documented by Sage."""
        return {
            SageModule.ACCOUNTING: "Objets100c.Cpta.Stream",
            SageModule.COMMERCIAL: "Objets100c.Cial.Stream",
        }[self]

    @property
    def extra_prog_id_prefixes(self) -> tuple[str, ...]:
        """ProgID prefixes searched only in exhaustive mode.

        ``Sage.BS*.Application.*`` comes from the objets_metier_rs resolver and
        has not been confirmed against Sage documentation.
        """
        return {
            SageModule.ACCOUNTING: ("Objets100c.Cpta.Stream.", "Sage.BSCpta.Application."),
            SageModule.COMMERCIAL: ("Objets100c.Cial.Stream.", "Sage.BSCial.Application."),
        }[self]

    @property
    def class_name(self) -> str:
        """Sage application class name."""
        return {
            SageModule.ACCOUNTING: "BSCPTAApplication100c",
            SageModule.COMMERCIAL: "BSCIALApplication100c",
        }[self]


@dataclass(frozen=True, slots=True)
class ComponentRegistration:
    """One registration of a Sage application class in one registry view."""

    module: SageModule
    prog_id: str
    clsid: str
    view: RegistryView
    server_kind: str  # "inproc" or "local"
    server_path: str | None
    threading_model: str | None
    architecture: Architecture

    def loadable_by(self, python_arch: Architecture) -> bool:
        """Whether ``CoCreateInstance`` from a process of ``python_arch`` can use it.

        True when the registration is in the process's native view and is
        either an out-of-process server or a DLL of the same architecture as
        Python (an unknown DLL architecture is given the benefit of the doubt).
        """
        if self.view is not RegistryView.NATIVE:
            return False
        if self.server_kind == "local":
            return True
        return self.architecture in (python_arch, Architecture.UNKNOWN)


@dataclass(frozen=True, slots=True)
class ComponentInfo:
    """Everything discovery found for one module."""

    module: SageModule
    registrations: tuple[ComponentRegistration, ...] = ()

    def usable_for(self, python_arch: Architecture) -> ComponentRegistration | None:
        """The first registration a process of ``python_arch`` can load, if any."""
        return next((r for r in self.registrations if r.loadable_by(python_arch)), None)

    @property
    def usable(self) -> ComponentRegistration | None:
        """The first registration the running Python can load, if any."""
        return self.usable_for(python_architecture())

    @property
    def installed(self) -> bool:
        """Whether any registration was found, usable or not."""
        return bool(self.registrations)


@dataclass(frozen=True, slots=True)
class SageInstallation:
    """Result of :func:`discover`."""

    accounting: ComponentInfo
    commercial: ComponentInfo
    python_architecture: Architecture = field(default_factory=python_architecture)

    def component(self, module: SageModule) -> ComponentInfo:
        """Return the information for ``module``."""
        return self.accounting if module is SageModule.ACCOUNTING else self.commercial

    def require(self, module: SageModule) -> ComponentRegistration:
        """Return a registration usable from this process, or explain why there is none.

        Raises:
            SageInstallationError: Nothing usable is registered.
        """
        info = self.component(module)
        usable = info.usable_for(self.python_architecture)
        if usable is not None:
            return usable
        py = self.python_architecture.value
        if not info.installed:
            raise SageInstallationError(
                f"No {module.class_name} COM registration was found "
                f"(ProgID {module.base_prog_id}).",
                operation="discover",
                hint=(
                    "Install the Sage 100 Objets Métiers runtime (or the SDK) on this "
                    "machine, or pass an explicit clsid= if Sage is deployed side by side."
                ),
            )
        found = ", ".join(
            f"{r.clsid} in the {r.view.value} view ({r.architecture.value} {r.server_kind})"
            for r in info.registrations
        )
        raise SageInstallationError(
            f"{module.class_name} is registered but cannot be loaded by this "
            f"{py} Python: found {found}.",
            operation="discover",
            hint=(
                "Objets100c.dll is a 32-bit COM library. Run your code with a 32-bit "
                "(x86) Python build, e.g. `py -3.12-32`."
                if self.python_architecture is not Architecture.X86
                else "Re-register Objets100c.dll (regsvr32, as administrator) and retry."
            ),
        )


def _resolve_prog_id(
    reader: RegistryReader, prog_id: str, view: RegistryView, depth: int = 0
) -> str | None:
    """Resolve a ProgID to a CLSID following ``CurVer`` and the ``.1`` convention."""
    if depth > 4:
        return None
    clsid = reader.read_value(f"{prog_id}\\CLSID", "", view)
    if clsid:
        return _normalise_clsid(clsid)
    curver = reader.read_value(f"{prog_id}\\CurVer", "", view)
    if curver and curver.strip().lower() != prog_id.lower():
        resolved = _resolve_prog_id(reader, curver.strip(), view, depth + 1)
        if resolved:
            return resolved
    if not prog_id.endswith(".1"):
        clsid = reader.read_value(f"{prog_id}.1\\CLSID", "", view)
        if clsid:
            return _normalise_clsid(clsid)
    return None


def _normalise_clsid(value: str) -> str:
    return "{" + value.strip().strip("{}").upper() + "}"


def _registration(
    reader: RegistryReader, module: SageModule, prog_id: str, clsid: str, view: RegistryView
) -> ComponentRegistration | None:
    base = f"CLSID\\{clsid}"
    for kind, sub in (("inproc", "InprocServer32"), ("local", "LocalServer32")):
        if not reader.key_exists(f"{base}\\{sub}", view):
            continue
        path = reader.read_value(f"{base}\\{sub}", "", view)
        path = _clean_server_path(path) if path else None
        threading_model = reader.read_value(f"{base}\\{sub}", "ThreadingModel", view)
        arch = pe_architecture(path) if path else Architecture.UNKNOWN
        return ComponentRegistration(
            module=module,
            prog_id=prog_id,
            clsid=clsid,
            view=view,
            server_kind=kind,
            server_path=path,
            threading_model=threading_model,
            architecture=arch,
        )
    return None


def _clean_server_path(path: str) -> str:
    path = os.path.expandvars(path.strip())
    if path.startswith('"'):
        end = path.find('"', 1)
        return path[1:end] if end > 0 else path.strip('"')
    return path


def _candidate_prog_ids(reader: RegistryReader, module: SageModule, exhaustive: bool) -> list[str]:
    candidates = [module.base_prog_id, module.base_prog_id + ".1"]
    if exhaustive:
        prefixes = tuple(p.lower() for p in module.extra_prog_id_prefixes)
        for view in RegistryView:
            for name in reader.subkeys("", view):
                if name.lower().startswith(prefixes) and name not in candidates:
                    candidates.append(name)
    return candidates


def discover_module(
    reader: RegistryReader, module: SageModule, *, exhaustive: bool = False
) -> ComponentInfo:
    """Discover the registrations of one module using ``reader``."""
    registrations: list[ComponentRegistration] = []
    seen: set[tuple[str, RegistryView]] = set()
    for prog_id in _candidate_prog_ids(reader, module, exhaustive):
        for view in RegistryView:
            clsid = _resolve_prog_id(reader, prog_id, view)
            if clsid is None or (clsid, view) in seen:
                continue
            seen.add((clsid, view))
            registration = _registration(reader, module, prog_id, clsid, view)
            if registration is not None:
                logger.debug("Found %s", registration)
                registrations.append(registration)
    return ComponentInfo(module=module, registrations=tuple(registrations))


def discover(reader: RegistryReader | None = None, *, exhaustive: bool = False) -> SageInstallation:
    """Inspect the registry for Sage 100 Objets Métiers components.

    Args:
        reader: Registry to inspect. Defaults to the Windows registry; results
            for the default reader are cached per process.
        exhaustive: Also enumerate every class key to find versioned ProgIDs.
            Much slower; only needed when the documented ProgIDs are missing.

    Returns:
        A :class:`SageInstallation`; it never raises because a component is
        missing. Use :meth:`SageInstallation.require` to get a usable one.

    Raises:
        SageInstallationError: Called without ``reader`` on a non-Windows platform.
    """
    if reader is None:
        return _discover_default(exhaustive)
    return _discover(reader, exhaustive)


def _discover(reader: RegistryReader, exhaustive: bool) -> SageInstallation:
    return SageInstallation(
        accounting=discover_module(reader, SageModule.ACCOUNTING, exhaustive=exhaustive),
        commercial=discover_module(reader, SageModule.COMMERCIAL, exhaustive=exhaustive),
    )


@cache
def _discover_default(exhaustive: bool) -> SageInstallation:
    try:
        reader = WinRegistryReader()
    except OSError as exc:
        raise SageInstallationError(
            "Sage discovery reads the Windows registry and only runs on Windows.",
            operation="discover",
        ) from exc
    return _discover(reader, exhaustive)


def clear_discovery_cache() -> None:
    """Forget cached discovery results (e.g. after registering Sage)."""
    _discover_default.cache_clear()


def iter_registrations(installation: SageInstallation) -> Iterable[ComponentRegistration]:
    """Yield all registrations of both modules (helper for reports)."""
    yield from installation.accounting.registrations
    yield from installation.commercial.registrations
