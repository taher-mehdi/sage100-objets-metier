"""Print the Markdown inventory of Sage members exposed by the typed wrappers.

Usage::

    python scripts/python_members.py > members.md

The output is pasted into docs/architecture/feature-parity.md (section 5).
Every member listed comes from the Sage Objets Métiers v12 reference; its
runtime status is tracked separately in docs/compatibility.md.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import re

import sage100.modules
from sage100.objects import ComWrapper, Factory

CALL = re.compile(r'(?:_exists|_read|_collection)\(\s*"(\w+)"|(?:Field|_stock)\(\s*"(\w+)"\)')


def wrappers() -> list[type[ComWrapper]]:
    found: dict[str, type[ComWrapper]] = {}
    for info in pkgutil.walk_packages(sage100.modules.__path__, "sage100.modules."):
        module = importlib.import_module(info.name)
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, ComWrapper) and cls.__module__ == module.__name__:
                found[cls.__name__] = cls
    return sorted(found.values(), key=lambda c: (c.__module__, c.__name__))


def methods(cls: type[ComWrapper]) -> list[tuple[str, str]]:
    module = importlib.import_module(cls.__module__)
    rows = []
    for name, fn in vars(cls).items():
        if name.startswith("_") or not inspect.isfunction(fn):
            continue
        source = inspect.getsource(fn)
        m = CALL.search(source)
        if m:
            member = next(g for g in m.groups() if g)
        else:
            const = re.search(r"_call_as\((_[A-Z_]+)", source)
            field = getattr(module, const.group(1)) if const else None
            member = field.sage_name if field is not None else "?"
        rows.append((name, member))
    return rows


def main() -> None:
    print(
        "| Python | Sage interface | Kind | Python member | Sage member | Type / writable in Sage |"
    )
    print("|---|---|---|---|---|---|")
    for cls in wrappers():
        kind = "factory" if issubclass(cls, Factory) else "object"
        own = {k: v for k, v in vars(cls).items() if k in cls.sage_fields()}
        for attr, field in own.items():
            rw = "R/W" if field.writable else "R"
            print(
                f"| `{cls.__name__}` | `{cls.__sage_interface__}` | field | `{attr}` | "
                f"`{field.sage_name}` | {type(field).__name__.removesuffix('Field')}, {rw} |"
            )
        for name, member in methods(cls):
            print(
                f"| `{cls.__name__}` | `{cls.__sage_interface__}` | {kind} method | "
                f"`{name}()` | `{member}` | |"
            )


if __name__ == "__main__":
    main()
