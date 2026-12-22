"""Command-line diagnostics: ``python -m sage100 doctor``.

Prints what discovery finds (Python bitness, registered Sage COM classes,
their DLL architecture and whether this interpreter can load them) without
opening any company database.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from collections.abc import Sequence
from importlib.util import find_spec
from typing import Any, cast

from sage100._version import __version__
from sage100.discovery import SageInstallation, discover
from sage100.discovery.installation import iter_registrations
from sage100.discovery.pe import python_architecture
from sage100.exceptions import Sage100Error


def _report(installation: SageInstallation | None, error: str | None) -> dict[str, object]:
    report: dict[str, object] = {
        "sage100": __version__,
        "python": sys.version.split()[0],
        "python_architecture": python_architecture().value,
        "platform": platform.platform(),
        "pywin32": find_spec("pythoncom") is not None,
    }
    if error:
        report["error"] = error
    if installation is not None:
        py_arch = installation.python_architecture
        report["components"] = [
            {
                "module": r.module.value,
                "prog_id": r.prog_id,
                "clsid": r.clsid,
                "registry_view": r.view.value,
                "server": r.server_kind,
                "path": r.server_path,
                "architecture": r.architecture.value,
                "threading_model": r.threading_model,
                "loadable": r.loadable_by(py_arch),
            }
            for r in iter_registrations(installation)
        ]
    return report


def _print_text(report: dict[str, object]) -> None:
    print(f"sage100 {report['sage100']}")
    print(f"Python {report['python']} ({report['python_architecture']}) on {report['platform']}")
    print(f"pywin32 installed: {'yes' if report['pywin32'] else 'no'}")
    if "error" in report:
        print(f"\nDiscovery failed: {report['error']}")
        return
    components = report.get("components") or []
    if not components:
        print("\nNo Sage 100 Objets Métiers COM registration found.")
        return
    print()
    for c in cast(list[dict[str, Any]], components):
        status = "OK" if c["loadable"] else "not loadable from this Python"
        print(f"[{c['module']}] {c['prog_id']} -> {c['clsid']} ({c['registry_view']} view)")
        print(f"    {c['server']} server: {c['path']} [{c['architecture']}]")
        print(f"    threading model: {c['threading_model']}  ->  {status}")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for ``python -m sage100``."""
    parser = argparse.ArgumentParser(prog="python -m sage100", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor", help="diagnose the Sage COM installation")
    doctor.add_argument("--json", action="store_true", help="print a JSON report")
    doctor.add_argument(
        "--exhaustive", action="store_true", help="scan every registered class (slow)"
    )
    args = parser.parse_args(argv)

    installation: SageInstallation | None = None
    error: str | None = None
    try:
        installation = discover(exhaustive=args.exhaustive)
    except Sage100Error as exc:
        error = str(exc)
    report = _report(installation, error)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _print_text(report)
    return 1 if error or not report.get("components") else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
