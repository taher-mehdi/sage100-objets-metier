from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

import sage100.__main__ as cli
from sage100.discovery import DictRegistry, RegistryView, discover
from sage100.discovery.installation import SageInstallation
from sage100.exceptions import SageInstallationError

CPTA = "{309DE0FB-9FB8-4F4E-8295-CC60C60DAA33}"


def _installation(tmp_path: Path) -> SageInstallation:
    dll = tmp_path / "Objets100c.dll"
    head = bytearray(256)
    head[0:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, 0x80)
    head[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", head, 0x84, 0x014C)
    dll.write_bytes(bytes(head))
    reg = DictRegistry(
        {
            RegistryView.WOW64_32: {
                "Objets100c.Cpta.Stream\\CLSID": {"": CPTA},
                f"CLSID\\{CPTA}\\InprocServer32": {"": str(dll), "ThreadingModel": "Apartment"},
            }
        }
    )
    return discover(reg)


def test_doctor_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installation = _installation(tmp_path)
    monkeypatch.setattr(cli, "discover", lambda exhaustive=False: installation)
    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "Objets100c.Cpta.Stream" in out
    assert "x86" in out
    assert "Apartment" in out


def test_doctor_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installation = _installation(tmp_path)
    monkeypatch.setattr(cli, "discover", lambda exhaustive=False: installation)
    assert cli.main(["doctor", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["components"][0]["clsid"] == CPTA
    assert report["components"][0]["architecture"] == "x86"


def test_doctor_reports_errors(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(exhaustive: bool = False) -> SageInstallation:
        raise SageInstallationError("no registry here")

    monkeypatch.setattr(cli, "discover", fail)
    assert cli.main(["doctor"]) == 1
    assert "no registry here" in capsys.readouterr().out


def test_doctor_nothing_found(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    empty = discover(DictRegistry({RegistryView.WOW64_32: {}}))
    monkeypatch.setattr(cli, "discover", lambda exhaustive=False: empty)
    assert cli.main(["doctor"]) == 1
    assert "No Sage 100" in capsys.readouterr().out
