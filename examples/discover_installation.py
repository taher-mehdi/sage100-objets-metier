"""Show which Sage 100 Objets Métiers COM components this Python can load.

Run on the Windows machine where Sage is installed:

    py -3.12-32 examples/discover_installation.py

Equivalent to ``python -m sage100 doctor``. Opens no company database.
"""

from sage100 import SageInstallationError, SageModule, discover

installation = discover()
print(f"Python architecture: {installation.python_architecture.value}")

for module in SageModule:
    info = installation.component(module)
    print(f"\n{module.class_name}")
    if not info.installed:
        print("  not registered")
        continue
    for reg in info.registrations:
        loadable = reg.loadable_by(installation.python_architecture)
        print(f"  {reg.prog_id} -> {reg.clsid} [{reg.view.value} view]")
        print(f"    {reg.server_kind}: {reg.server_path} ({reg.architecture.value})")
        print(f"    loadable from this Python: {loadable}")
    try:
        installation.require(module)
    except SageInstallationError as exc:
        print(f"  !! {exc}")
