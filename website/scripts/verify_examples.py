"""Verify every Python snippet in the website content against the real library.

What it checks, for each ```python block in ``content/**/*.mdx`` and each
script in the library's ``examples/`` folder:

1. it compiles;
2. every ``from sage100... import X`` resolves to a real name;
3. unless marked ``norun``, it **executes** against a simulated Sage company
   whose objects are generated from the library's own field declarations
   (built on the project's ``tests/fakes.py`` FakeBackend). Wrappers are the
   real ones, so a misspelt attribute, a wrong argument count or a method
   that does not exist fails here;
4. for ``norun`` blocks, every attribute name used must exist in the public
   API or in the standard library types the snippet manipulates.

This proves the examples match the *Python API*. It does **not** prove Sage
behaves as the simulation does: only the library's integration tests on a
real installation can do that.

Code-fence meta understood (after the language):

* ``context="cpta"`` / ``context="cial"``: run with an open accounting /
  commercial connection bound to that name (for fragments);
* ``norun``: compile and check names only (threads, real registry, etc.);
* ``raises="SageConnectionError"``: the snippet must raise that exception.

Usage (from ``website``; Python 3.11+, no Sage or pywin32 needed)::

    python scripts/verify_examples.py [path/to/sage100-objets-metier]
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import csv
import datetime as dt
import io
import json
import logging
import os
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WEBSITE = Path(__file__).resolve().parent.parent

def default_library_path() -> Path:
    """The library checkout: $SAGE100_LIBRARY_PATH, else the parent folder when
    the website lives inside the library repository (``<repo>/website``), else
    a sibling ``sage100-objets-metier`` folder."""
    env = os.environ.get("SAGE100_LIBRARY_PATH")
    if env:
        return Path(env).resolve()
    if (WEBSITE.parent / "src" / "__init__.py").is_file() and (WEBSITE.parent / "tests").is_dir():
        return WEBSITE.parent
    return WEBSITE.parent / "sage100-objets-metier"

FENCE_RE = re.compile(r"^(?P<indent>[ \t]*)```python(?P<meta>[^\n]*)\n(?P<code>.*?)^(?P=indent)```", re.S | re.M)


@dataclass
class Snippet:
    source: str
    line: int
    code: str
    meta: str

    def opt(self, key: str) -> str | None:
        m = re.search(rf'{key}="([^"]*)"', self.meta)
        return m.group(1) if m else None

    @property
    def norun(self) -> bool:
        return bool(re.search(r"(^|\s)norun(\s|$)", self.meta))

    @property
    def label(self) -> str:
        return f"{self.source}:{self.line}"


def collect_snippets(library: Path) -> list[Snippet]:
    out: list[Snippet] = []
    for path in sorted((WEBSITE / "content").rglob("*.mdx")):
        text = path.read_text(encoding="utf-8")
        for m in FENCE_RE.finditer(text):
            code = "\n".join(line[len(m.group("indent")):] for line in m.group("code").splitlines())
            out.append(Snippet(path.relative_to(WEBSITE).as_posix(), text[: m.start()].count("\n") + 1, code, m.group("meta")))
    for path in sorted((library / "examples").rglob("*.py")):
        out.append(Snippet(path.relative_to(library.parent).as_posix(), 1, path.read_text(encoding="utf-8"), 'example="1"'))
    return out


# ------------------------------------------------------------ simulation
class Simulation:
    """A Sage-like company generated from the wrappers' declarations."""

    CPTA_PROGIDS = ("Objets100c.Cpta.Stream", "Objets100c.Cpta.Stream.1")
    CIAL_PROGIDS = ("Objets100c.Cial.Stream", "Objets100c.Cial.Stream.1")

    # Sage methods called through ``_call_as``; return type by member name.
    METHOD_TYPES: dict[str, str] = {
        "NextEC_Piece": "str", "CT_Stat": "str", "AR_Stat": "str", "FA_Stat": "str",
        "DerniereFacture": "date", "DernierReglement": "date",
    }

    def __init__(self) -> None:
        import fakes  # from the library's tests folder

        import sage100.client as client
        from sage100.com.typelib import TypeLibEnum
        from sage100.objects import ComWrapper

        self.fakes = fakes
        self._serial = 0
        self.backend = fakes.FakeBackend()
        self.ComWrapper = ComWrapper
        enums: dict[str, dict[str, int]] = {}
        number = 100
        import sage100.modules.accounting.enums as acc_enums
        import sage100.modules.commercial.enums as cial_enums

        for module in (acc_enums, cial_enums):
            for obj in vars(module).values():
                if isinstance(obj, type) and issubclass(obj, TypeLibEnum) and obj is not TypeLibEnum:
                    enums[obj.typelib_name()] = {}
                    for member in obj:
                        enums[obj.typelib_name()][member.value] = number
                        number += 1
        self.backend.enums["{LIB-OBJETS100C}"] = enums
        self.enum_tables = enums
        # application property -> factory class, read from client.py's source
        source = Path(client.__file__).read_text(encoding="utf-8")
        self.factory_props = dict(re.findall(r'self\._factory\("(\w+)", (\w+)\)', source))
        self.client = client
        for clsid in (fakes.CPTA_CLSID, *self.CPTA_PROGIDS):
            self.backend.register(clsid, lambda: self.application("BSCPTAApplication100c"))
        for clsid in (fakes.CIAL_CLSID, *self.CIAL_PROGIDS):
            self.backend.register(clsid, lambda: self.application("BSCIALApplication100c"))

    # -- values
    def value_for(self, field: Any, key: str | None = None) -> Any:
        from sage100.objects import fields as f

        if isinstance(field, f.StrField):
            return key if key is not None else f"{field.sage_name}-value"
        if isinstance(field, f.BoolField):
            return False
        if isinstance(field, f.IntField):
            return 1
        if isinstance(field, f.FloatField):
            return 1250.5
        if isinstance(field, f.DateField):
            return dt.datetime(2024, 1, 15)
        if isinstance(field, f.EnumField):
            return next(iter(self.enum_tables[field.enum_cls.typelib_name()].values()))
        if isinstance(field, f.RefField):
            target = field.target
            return lambda: self.record(target)
        raise TypeError(f"no simulated value for {type(field).__name__}")

    def record(self, cls: type, key: str | None = None) -> Any:
        rec = self.fakes.make_record(cls.sage_interface())
        # Unique IID: ComDispatch caches DISPIDs per interface, and auto-created
        # fake members exist per object, so objects must not share an interface key.
        self._serial += 1
        rec.iid = f"{{IID-{cls.sage_interface()}-{self._serial}}}"
        key_field = getattr(cls, "__sage_key__", None)
        for name, field in cls.sage_fields().items():
            value = self.value_for(field, key if name == key_field else None)
            if callable(value):
                rec.method(field.sage_name, value)
            else:
                rec.prop(field.sage_name, value)

        def auto(member: str, *args: Any) -> Any:
            kind = self.METHOD_TYPES.get(member, "float")
            if kind == "str":
                return f"{member}-{'-'.join(map(str, args))}" if args else member
            if kind == "date":
                return dt.datetime(2024, 6, 30)
            return 1250.5

        rec.auto = auto
        return rec

    def factory(self, cls: type) -> Any:
        item = cls.item_type
        self._serial += 1
        fac = self.fakes.FakeDispatch(type_name=cls.sage_interface(), iid=f"{{IID-{cls.sage_interface()}-{self._serial}}}")

        def auto(member: str, *args: Any) -> Any:
            if member.startswith("Exist"):
                return True
            if member.startswith("Read"):
                key = next((a for a in args if isinstance(a, str)), None)
                return self.record(item, key)
            if member.startswith(("List", "Query")):
                return self.fakes.make_collection([self.record(item, f"KEY{i}") for i in range(1, 4)])
            raise AssertionError(f"unexpected factory member {member}")

        fac.auto = auto
        return fac

    def application(self, type_name: str) -> Any:
        app = self.fakes.make_application(type_name)
        cls = self.client.AccountingApplication if "CPTA" in type_name else self.client.CommercialApplication
        for prop, factory_name in self.factory_props.items():
            if hasattr(cls, _python_name(cls, prop)):
                factory_cls = _find_factory(factory_name)
                app.method(prop, lambda factory_cls=factory_cls: self.factory(factory_cls))
        return app

    # -- patching
    @contextlib.contextmanager
    def installed(self):  # type: ignore[no-untyped-def]
        import sage100
        import sage100.com.runtime as runtime
        import sage100.discovery.installation as installation

        sim = self

        class _Reg:
            def __init__(self, clsid: str) -> None:
                self.clsid = clsid

        class _Installation:
            def require(self, module: Any) -> _Reg:
                return _Reg(sim.fakes.CPTA_CLSID if module.value == "accounting" else sim.fakes.CIAL_CLSID)

        saved = (runtime.default_backend, self.client.discover)
        runtime.default_backend = lambda: sim.backend  # type: ignore[assignment]
        self.client.discover = lambda *a, **k: _Installation()  # type: ignore[assignment]
        try:
            yield
        finally:
            runtime.default_backend, self.client.discover = saved
        del sage100, installation


def _python_name(cls: type, prop: str) -> str:
    for name, value in vars(cls).items():
        if isinstance(value, property) and value.fget and prop in (value.fget.__doc__ or ""):
            return name
    return prop


def _find_factory(name: str) -> type:
    import sage100.modules.accounting as a
    import sage100.modules.commercial as c

    return getattr(a, name, None) or getattr(c, name)


# ----------------------------------------------------------- name checks
def api_names(api: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for m in api["modules"]:
        names.update(m["name"].split("."))
        names.update(m.get("all") or [])
        for c in m["classes"]:
            names.add(c["name"])
            for key in ("fields", "properties", "methods", "classAttributes", "enumMembers"):
                names.update(x["name"] for x in c[key])
        names.update(f["name"] for f in m["functions"])
        names.update(k["name"] for k in m["constants"])
    return names


def stdlib_names() -> set[str]:
    names: set[str] = set()
    import enum

    names.update(dir(enum.Enum), dir(enum.StrEnum), {"name", "value"})  # enum member attributes
    for obj in (str, list, dict, set, tuple, int, float, bytes, dt.date, dt.datetime, os, os.path, sys, threading,
                threading.Thread, logging, logging.Logger, csv, json, pathlib.Path, io.StringIO, builtins):
        names.update(dir(obj))
    names.update(dir(csv.writer(io.StringIO())))
    names.update(dir(csv.DictWriter(io.StringIO(), fieldnames=[])))
    import concurrent.futures as cf
    import decimal

    names.update(dir(cf), dir(cf.ThreadPoolExecutor), dir(decimal.Decimal), dir(decimal))
    return names


def check_names(snippet: Snippet, known: set[str]) -> list[str]:
    tree = ast.parse(snippet.code)
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr not in known:
            problems.append(f"unknown attribute .{node.attr} (line {node.lineno})")
    return problems


def check_imports(snippet: Snippet) -> list[str]:
    import importlib

    problems = []
    for node in ast.walk(ast.parse(snippet.code)):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "sage100":
            try:
                module = importlib.import_module(node.module)
            except ImportError as exc:
                problems.append(f"cannot import {node.module}: {exc}")
                continue
            for alias in node.names:
                if not hasattr(module, alias.name):
                    problems.append(f"{node.module} has no {alias.name}")
    return problems


# ---------------------------------------------------------------- runner
def run(snippet: Snippet, sim: Simulation) -> str | None:
    import sage100

    env = {
        "SAGE100_MAE": r"C:\Sage\Data\BIJOU.mae", "SAGE100_GCM": r"C:\Sage\Data\BIJOU.gcm",
        "SAGE100_USER": "<Administrateur>", "SAGE100_PASSWORD": "",
    }
    expected = snippet.opt("raises")
    context = snippet.opt("context")
    namespace: dict[str, Any] = {"__name__": "__main__"}
    old_env = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    old_argv = sys.argv
    sys.argv = ["example.py", "BIJOUX"]
    from sage100.com import clear_dispid_cache

    clear_dispid_cache()  # fake members are per object; never reuse DISPIDs across snippets
    out = io.StringIO()
    old_cwd = os.getcwd()
    workdir = tempfile.mkdtemp(prefix="sage100-snippet-")
    os.chdir(workdir)  # snippets that write files (CSV exports) stay out of the repo
    try:
        with sim.installed(), contextlib.redirect_stdout(out):
            code = compile(snippet.code, snippet.label, "exec")
            if context == "cpta":
                with sage100.open_accounting(env["SAGE100_MAE"]) as cpta:
                    namespace["cpta"] = cpta
                    exec(code, namespace)
            elif context == "cial":
                with sage100.open_commercial(env["SAGE100_GCM"], accounting_path=env["SAGE100_MAE"]) as cial:
                    namespace["cial"] = cial
                    exec(code, namespace)
            else:
                exec(code, namespace)
        if expected:
            return f"expected {expected} but nothing was raised"
        return None
    except SystemExit as exc:
        if exc.code in (None, 0):
            return None
        return f"exited with {exc.code!r}"
    except BaseException as exc:  # noqa: BLE001
        if expected and type(exc).__name__ == expected:
            return None
        tb = traceback.format_exception(exc)
        return f"{type(exc).__name__}: {exc}\n" + "".join(tb[-3:])
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(workdir, ignore_errors=True)
        sys.argv = old_argv
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def main() -> int:
    library = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else default_library_path()
    tmp = Path(tempfile.mkdtemp(prefix="sage100-verify-"))
    shutil.copytree(library / "src", tmp / "sage100")
    sys.path[:0] = [str(tmp), str(library / "tests")]
    logging.disable(logging.CRITICAL)
    try:
        api = json.loads((WEBSITE / "src" / "generated" / "api.json").read_text(encoding="utf-8"))
        known = api_names(api) | stdlib_names()
        sim = Simulation()
        snippets = collect_snippets(library)
        failures = 0
        executed = checked = 0
        for snippet in snippets:
            problems: list[str] = []
            try:
                compile(snippet.code, snippet.label, "exec")
            except SyntaxError as exc:
                problems.append(f"syntax error: {exc}")
            if not problems:
                problems += check_imports(snippet)
                if snippet.norun:
                    problems += check_names(snippet, known)
                    checked += 1
                else:
                    error = run(snippet, sim)
                    executed += 1
                    if error:
                        problems.append(error)
            status = "FAIL" if problems else ("check" if snippet.norun else "ran ")
            print(f"[{status}] {snippet.label}")
            for p in problems:
                failures += 1
                print("        " + p.replace("\n", "\n        "))
        print(f"\n{len(snippets)} snippets: {executed} executed, {checked} name-checked, {failures} problem(s)")
        return 1 if failures else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
