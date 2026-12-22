from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

from sage100.discovery import (
    Architecture,
    DictRegistry,
    RegistryView,
    SageModule,
    discover,
    discover_module,
    pe_architecture,
)
from sage100.discovery.installation import SageInstallation, clear_discovery_cache
from sage100.exceptions import SageInstallationError

CPTA = "{309DE0FB-9FB8-4F4E-8295-CC60C60DAA33}"
CIAL = "{ED0EC116-16B8-44CC-A68A-41BF6E15EB3F}"


def pe_bytes(machine: int) -> bytes:
    head = bytearray(512)
    head[0:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, 0x80)
    head[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", head, 0x84, machine)
    return bytes(head)


@pytest.fixture
def dll_x86(tmp_path: Path) -> str:
    path = tmp_path / "Objets100c.dll"
    path.write_bytes(pe_bytes(0x014C))
    return str(path)


def sage_keys(dll: str, *, curver: bool = True) -> dict[str, dict[str, str]]:
    keys: dict[str, dict[str, str]] = {
        "Objets100c.Cpta.Stream.1\\CLSID": {"": CPTA},
        f"CLSID\\{CPTA}\\InprocServer32": {"": dll, "ThreadingModel": "Apartment"},
        "Objets100c.Cial.Stream.1\\CLSID": {"": CIAL},
        f"CLSID\\{CIAL}\\InprocServer32": {"": f'"{dll}"', "ThreadingModel": "Apartment"},
    }
    if curver:
        keys["Objets100c.Cpta.Stream\\CurVer"] = {"": "Objets100c.Cpta.Stream.1"}
    return keys


# ------------------------------------------------------------------ PE
@pytest.mark.parametrize(
    ("machine", "arch"),
    [(0x014C, Architecture.X86), (0x8664, Architecture.X64), (0xAA64, Architecture.ARM64)],
)
def test_pe_architecture(tmp_path: Path, machine: int, arch: Architecture) -> None:
    path = tmp_path / "a.dll"
    path.write_bytes(pe_bytes(machine))
    assert pe_architecture(path) is arch
    assert arch.bits in (32, 64)


def test_pe_architecture_invalid(tmp_path: Path) -> None:
    bad = tmp_path / "bad.dll"
    bad.write_bytes(b"not a PE file" * 10)
    assert pe_architecture(bad) is Architecture.UNKNOWN
    assert pe_architecture(tmp_path / "missing.dll") is Architecture.UNKNOWN
    truncated = tmp_path / "t.dll"
    truncated.write_bytes(pe_bytes(0x014C)[:0x82])
    assert pe_architecture(truncated) is Architecture.UNKNOWN
    assert Architecture.UNKNOWN.bits is None


# ------------------------------------------------------------ discovery
def test_native_32bit_registration_is_usable_from_32bit_python(dll_x86: str) -> None:
    reg = DictRegistry({RegistryView.WOW64_32: sage_keys(dll_x86)})
    info = discover_module(reg, SageModule.ACCOUNTING)
    native = [r for r in info.registrations if r.view is RegistryView.NATIVE]
    assert len(native) == 1
    r = native[0]
    assert r.clsid == CPTA
    assert r.prog_id == "Objets100c.Cpta.Stream"  # resolved through CurVer
    assert r.server_kind == "inproc"
    assert r.architecture is Architecture.X86
    assert r.threading_model == "Apartment"
    assert info.usable_for(Architecture.X86) is r
    assert info.usable_for(Architecture.X64) is None


def test_quoted_server_path_and_dot_one_fallback(dll_x86: str) -> None:
    reg = DictRegistry({RegistryView.WOW64_32: sage_keys(dll_x86)})
    info = discover_module(reg, SageModule.COMMERCIAL)
    usable = info.usable_for(Architecture.X86)
    assert usable is not None
    assert usable.clsid == CIAL
    assert usable.server_path == dll_x86
    assert usable.prog_id == "Objets100c.Cial.Stream"  # found via the ".1" convention


def test_64bit_python_gets_actionable_error(dll_x86: str) -> None:
    # On 64-bit Windows a 32-bit server lives only in the 32-bit view.
    reg = DictRegistry(
        {RegistryView.WOW64_32: sage_keys(dll_x86), RegistryView.NATIVE: {}},
    )
    installation = SageInstallation(
        accounting=discover_module(reg, SageModule.ACCOUNTING),
        commercial=discover_module(reg, SageModule.COMMERCIAL),
        python_architecture=Architecture.X64,
    )
    assert installation.accounting.installed
    with pytest.raises(SageInstallationError) as info:
        installation.require(SageModule.ACCOUNTING)
    message = str(info.value)
    assert "32-bit" in message
    assert "cannot be loaded" in message


def test_wrong_bitness_in_native_view(tmp_path: Path) -> None:
    dll = tmp_path / "x64.dll"
    dll.write_bytes(pe_bytes(0x8664))
    reg = DictRegistry({RegistryView.WOW64_32: sage_keys(str(dll))})
    info = discover_module(reg, SageModule.ACCOUNTING)
    assert info.usable_for(Architecture.X86) is None
    assert info.usable_for(Architecture.X64) is not None


def test_local_server_is_loadable_from_any_bitness() -> None:
    reg = DictRegistry(
        {
            RegistryView.WOW64_32: {
                "Objets100c.Cpta.Stream\\CLSID": {"": CPTA},
                f"CLSID\\{CPTA}\\LocalServer32": {"": r"C:\Sage\server.exe /automation"},
            }
        }
    )
    info = discover_module(reg, SageModule.ACCOUNTING)
    assert info.usable_for(Architecture.X64) is not None
    assert info.registrations[0].server_kind == "local"


def test_prog_id_without_server_is_ignored() -> None:
    reg = DictRegistry({RegistryView.WOW64_32: {"Objets100c.Cpta.Stream\\CLSID": {"": CPTA}}})
    assert not discover_module(reg, SageModule.ACCOUNTING).installed


def test_curver_loop_is_bounded() -> None:
    reg = DictRegistry(
        {
            RegistryView.WOW64_32: {
                "Objets100c.Cpta.Stream\\CurVer": {"": "A"},
                "A\\CurVer": {"": "B"},
                "B\\CurVer": {"": "A"},
            }
        }
    )
    assert not discover_module(reg, SageModule.ACCOUNTING).installed


def test_not_installed_error() -> None:
    reg = DictRegistry({RegistryView.WOW64_32: {}})
    installation = discover(reg)
    assert not installation.commercial.installed
    with pytest.raises(SageInstallationError, match="No BSCIALApplication100c"):
        installation.require(SageModule.COMMERCIAL)


def test_exhaustive_finds_versioned_prog_ids(dll_x86: str) -> None:
    keys = {
        "Sage.BSCpta.Application.110\\CLSID": {"": CPTA.lower().strip("{}")},
        f"CLSID\\{CPTA}\\InprocServer32": {"": dll_x86},
        "Unrelated.Thing\\CLSID": {"": "{11111111-1111-1111-1111-111111111111}"},
    }
    reg = DictRegistry({RegistryView.WOW64_32: keys})
    assert not discover_module(reg, SageModule.ACCOUNTING).installed
    info = discover_module(reg, SageModule.ACCOUNTING, exhaustive=True)
    assert {r.prog_id for r in info.registrations} == {"Sage.BSCpta.Application.110"}
    assert info.registrations[0].clsid == CPTA  # normalised


def test_module_metadata() -> None:
    assert SageModule.ACCOUNTING.class_name == "BSCPTAApplication100c"
    assert SageModule.COMMERCIAL.base_prog_id == "Objets100c.Cial.Stream"


@pytest.mark.skipif(sys.platform == "win32", reason="non-Windows behaviour")
def test_default_discovery_requires_windows() -> None:
    clear_discovery_cache()
    with pytest.raises(SageInstallationError, match="Windows"):
        discover()


def test_dict_registry_subkeys() -> None:
    reg = DictRegistry({RegistryView.WOW64_64: {"A\\B": {}, "A\\C\\D": {}, "E": {}}})
    assert sorted(reg.subkeys("", RegistryView.WOW64_64)) == ["A", "E"]
    assert sorted(reg.subkeys("a", RegistryView.WOW64_64)) == ["B", "C"]
    assert reg.key_exists("A\\C", RegistryView.WOW64_64)
    assert not reg.key_exists("Z", RegistryView.WOW64_64)
