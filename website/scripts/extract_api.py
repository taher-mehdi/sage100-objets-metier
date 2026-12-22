"""Extract the public API of the ``sage100`` package into JSON for the website.

The website never imports the library: it renders ``src/generated/api.json``,
produced by this script from the Python *source* with :mod:`ast`. Nothing is
executed, so it runs on any OS without pywin32 or Sage.

Usage (from the ``website`` folder)::

    python scripts/extract_api.py [path/to/sage100-objets-metier]

The default library path is ``$SAGE100_LIBRARY_PATH``, else the repository
root when this folder is ``<repo>/website``, else ``../sage100-objets-metier``. Re-run it whenever
the library changes and commit the regenerated JSON files.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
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

OUT = WEBSITE / "src" / "generated"

FIELD_TYPES = {
    "StrField": "str",
    "BoolField": "bool",
    "IntField": "int",
    "FloatField": "float",
    "DateField": "datetime | None",
    "EnumField": "enum",
    "RefField": "ref",
}

SECTION_RE = re.compile(
    r"^(Args|Arguments|Returns|Raises|Attributes|Yields|Example|Examples|Note|Notes)"
    r"(\s*\([^)]*\))?:\s*$"
)


# --------------------------------------------------------------- docstrings
def clean_inline(text: str) -> str:
    """Turn reST inline markup into the Markdown subset the site renders."""
    text = re.sub(r":(?:class|func|meth|attr|data|mod|exc):`~?([^`]+)`", r"``\1``", text)
    text = re.sub(r"``([^`]+)``", r"`\1`", text)
    # :class:`~sage100.X` keeps only the last component after the tilde form.
    text = re.sub(r"`~?sage100\.(?:[a-z_]+\.)*([A-Za-z_][A-Za-z0-9_]*)`", r"`\1`", text)
    return text


def parse_docstring(doc: str | None) -> dict[str, Any]:
    """Split a Google-style docstring into summary, body and sections."""
    if not doc:
        return {"summary": "", "body": [], "sections": []}
    lines = doc.expandtabs().splitlines()
    blocks: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    para: list[str] = []
    code: list[str] | None = None
    code_indent = 0

    def flush_para() -> None:
        if para:
            target = current["blocks"] if current else blocks
            target.append({"type": "p", "text": clean_inline(" ".join(s.strip() for s in para))})
            para.clear()

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if code is not None:
            if stripped and indent < code_indent:
                target = current["blocks"] if current else blocks
                target.append({"type": "code", "text": "\n".join(code).rstrip()})
                code = None
                continue
            code.append(line[code_indent:] if len(line) >= code_indent else "")
            i += 1
            continue
        m = SECTION_RE.match(stripped)
        if m and indent <= 4:
            flush_para()
            current = {"title": m.group(1), "note": (m.group(2) or "").strip(" ()"), "blocks": [], "items": []}
            sections.append(current)
            i += 1
            continue
        if stripped.startswith(">>>"):
            flush_para()
            snippet = []
            base = indent
            while i < len(lines) and lines[i].strip() and (lines[i].strip().startswith((">>>", "...")) or len(lines[i]) - len(lines[i].lstrip()) >= base):
                s = lines[i].strip()
                if s.startswith((">>> ", "... ")):
                    snippet.append(re.sub(r"\s+# doctest:.*$", "", s[4:]))
                elif s in (">>>", "..."):
                    snippet.append("")
                else:
                    snippet.append("# -> " + s)
                i += 1
            target = current["blocks"] if current else blocks
            target.append({"type": "code", "text": "\n".join(snippet)})
            continue
        if stripped.endswith("::") and not stripped.startswith(".."):
            text = stripped[:-1] if not stripped == "::" else ""
            para.append(text.rstrip(":") + (":" if text else ""))
            flush_para()
            # literal block follows, indented more than this line
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                code_indent = len(lines[j]) - len(lines[j].lstrip())
                code = []
            i = j
            continue
        if current and current["title"] in ("Args", "Arguments", "Raises", "Attributes") and stripped:
            item = re.match(r"^([A-Za-z_][\w\.\*]*)(\s*\([^)]*\))?:\s*(.*)$", stripped)
            if item and indent <= 8 and (not current["items"] or indent <= current.get("_indent", indent)):
                current["_indent"] = indent
                current["items"].append({"name": item.group(1), "text": item.group(3)})
            elif current["items"]:
                current["items"][-1]["text"] += " " + stripped
            else:
                para.append(stripped)
            i += 1
            continue
        if not stripped:
            flush_para()
        else:
            if re.match(r"^=+(\s+=+)+$", stripped):  # reST simple table: keep verbatim
                flush_para()
                table = []
                while i < len(lines) and lines[i].strip():
                    table.append(lines[i].strip())
                    i += 1
                while i < len(lines) and (lines[i].strip() == "" and i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^=+(\s+=+)+$", table[-1])):
                    break
                target = current["blocks"] if current else blocks
                target.append({"type": "code", "text": "\n".join(table)})
                continue
            para.append(stripped)
        i += 1
    flush_para()
    if code is not None:
        target = current["blocks"] if current else blocks
        target.append({"type": "code", "text": "\n".join(code).rstrip()})
    for s in sections:
        s.pop("_indent", None)
        for item in s["items"]:
            item["text"] = clean_inline(item["text"])
    summary = ""
    if blocks and blocks[0]["type"] == "p":
        summary = blocks.pop(0)["text"]
    return {"summary": summary, "body": blocks, "sections": sections}


# ------------------------------------------------------------------ helpers
def unparse(node: ast.AST | None) -> str | None:
    return None if node is None else ast.unparse(node)


def signature(fn: ast.FunctionDef, drop_first: bool) -> str:
    args = fn.args
    parts: list[str] = []
    positional = args.posonlyargs + args.args
    defaults = [None] * (len(positional) - len(args.defaults)) + list(args.defaults)
    for idx, (arg, default) in enumerate(zip(positional, defaults, strict=True)):
        if drop_first and idx == 0:
            continue
        text = arg.arg + (f": {unparse(arg.annotation)}" if arg.annotation else "")
        if default is not None:
            text += (" = " if arg.annotation else "=") + unparse(default)  # type: ignore[operator]
        parts.append(text)
        if args.posonlyargs and arg is args.posonlyargs[-1]:
            parts.append("/")
    if args.vararg:
        parts.append("*" + args.vararg.arg + (f": {unparse(args.vararg.annotation)}" if args.vararg.annotation else ""))
    elif args.kwonlyargs:
        parts.append("*")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        text = arg.arg + (f": {unparse(arg.annotation)}" if arg.annotation else "")
        if default is not None:
            text += (" = " if arg.annotation else "=") + unparse(default)  # type: ignore[operator]
        parts.append(text)
    if args.kwarg:
        parts.append("**" + args.kwarg.arg)
    return "(" + ", ".join(parts) + ")"


def decorators(fn: ast.FunctionDef) -> list[str]:
    return [unparse(d) or "" for d in fn.decorator_list]


def doc_comment(source_lines: list[str], lineno: int) -> str:
    """Return a Sphinx ``#:`` comment directly above line ``lineno`` (1-based)."""
    out: list[str] = []
    k = lineno - 2
    while k >= 0 and source_lines[k].strip().startswith("#:"):
        out.insert(0, source_lines[k].strip()[2:].strip())
        k -= 1
    return clean_inline(" ".join(out))


class ModuleInfo:
    def __init__(self, name: str, path: Path) -> None:
        self.name = name
        self.path = path
        self.source = path.read_text(encoding="utf-8")
        self.lines = self.source.splitlines()
        self.tree = ast.parse(self.source)
        self.helpers: dict[str, str] = {}  # function name -> class returned (type[X])
        for node in self.tree.body:
            if isinstance(node, ast.FunctionDef) and node.returns is not None:
                m = re.fullmatch(r"type\[(\w+)\]", unparse(node.returns) or "")
                if m:
                    self.helpers[node.name] = m.group(1)

    @property
    def all(self) -> list[str] | None:
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
                return [ast.literal_eval(e) for e in node.value.elts]  # type: ignore[attr-defined]
        return None


def resolve_target(mod: ModuleInfo, node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return mod.helpers.get(node.id, node.id)
    if isinstance(node, ast.Lambda) and isinstance(node.body, ast.Name):
        return node.body.id
    return unparse(node)


def field_from_call(mod: ModuleInfo, name: str, call: ast.Call, lineno: int) -> dict[str, Any] | None:
    kind = unparse(call.func)
    if kind not in FIELD_TYPES:
        return None
    args = list(call.args)
    sage_name = ast.literal_eval(args[0]) if args else name
    extra = None
    doc_index = 1
    if kind in ("EnumField", "RefField") and len(args) > 1:
        extra = resolve_target(mod, args[1])
        doc_index = 2
    doc = ast.literal_eval(args[doc_index]) if len(args) > doc_index else ""
    writable = any(k.arg == "writable" and isinstance(k.value, ast.Constant) and k.value.value for k in call.keywords)
    if kind == "EnumField":
        python_type = f"{extra} | int"
    elif kind == "RefField":
        python_type = f"{extra} | None"
    else:
        python_type = FIELD_TYPES[kind]
    return {
        "name": name,
        "sageName": sage_name,
        "kind": kind,
        "pythonType": python_type,
        "target": extra,
        "doc": clean_inline(doc),
        "documentedWritable": writable,
        "line": lineno,
    }


def class_info(mod: ModuleInfo, node: ast.ClassDef) -> dict[str, Any]:
    info: dict[str, Any] = {
        "name": node.name,
        "module": mod.name,
        "bases": [unparse(b) for b in node.bases],
        "doc": parse_docstring(ast.get_docstring(node)),
        "sageInterface": None,
        "sageKey": None,
        "itemType": None,
        "fields": [],
        "properties": [],
        "methods": [],
        "classAttributes": [],
        "enumMembers": [],
        "line": node.lineno,
    }
    for stmt in node.body:
        if isinstance(stmt, ast.AnnAssign) and stmt.value is None and isinstance(stmt.target, ast.Name):
            # dataclass / NamedTuple style field without a default
            if not stmt.target.id.startswith("_"):
                info["classAttributes"].append({
                    "name": stmt.target.id,
                    "annotation": unparse(stmt.annotation),
                    "value": None,
                    "doc": doc_comment(mod.lines, stmt.lineno),
                })
            continue
        if isinstance(stmt, ast.Assign | ast.AnnAssign):
            target = stmt.targets[0] if isinstance(stmt, ast.Assign) else stmt.target
            if not isinstance(target, ast.Name) or stmt.value is None:
                continue
            tname = target.id
            if tname == "__sage_interface__":
                info["sageInterface"] = ast.literal_eval(stmt.value)
            elif tname == "__sage_key__":
                info["sageKey"] = ast.literal_eval(stmt.value)
            elif tname == "item_type":
                info["itemType"] = unparse(stmt.value)
            elif tname.startswith("_"):
                continue
            elif isinstance(stmt.value, ast.Call) and (f := field_from_call(mod, tname, stmt.value, stmt.lineno)):
                info["fields"].append(f)
            elif isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
                info["enumMembers"].append({"name": tname, "value": stmt.value.value, "doc": doc_comment(mod.lines, stmt.lineno)})
            elif isinstance(stmt, ast.AnnAssign) or isinstance(stmt.value, ast.Constant):
                info["classAttributes"].append({
                    "name": tname,
                    "annotation": unparse(stmt.annotation) if isinstance(stmt, ast.AnnAssign) else None,
                    "value": unparse(stmt.value),
                    "doc": doc_comment(mod.lines, stmt.lineno),
                })
        elif isinstance(stmt, ast.FunctionDef):
            decs = decorators(stmt)
            public = not stmt.name.startswith("_") or stmt.name in ("__enter__", "__exit__")
            if not public:
                continue
            doc = parse_docstring(ast.get_docstring(stmt))
            if "property" in decs:
                info["properties"].append({"name": stmt.name, "returns": unparse(stmt.returns), "doc": doc, "line": stmt.lineno})
            else:
                kind = "classmethod" if "classmethod" in decs else "staticmethod" if "staticmethod" in decs else "method"
                info["methods"].append({
                    "name": stmt.name,
                    "kind": kind,
                    "signature": signature(stmt, drop_first=kind != "staticmethod"),
                    "returns": unparse(stmt.returns),
                    "doc": doc,
                    "line": stmt.lineno,
                })
    return info


def function_info(node: ast.FunctionDef) -> dict[str, Any]:
    return {
        "name": node.name,
        "signature": signature(node, drop_first=False),
        "returns": unparse(node.returns),
        "doc": parse_docstring(ast.get_docstring(node)),
        "line": node.lineno,
    }


def module_info(mod: ModuleInfo, root: Path) -> dict[str, Any]:
    exported = mod.all
    classes, functions, constants = [], [], []
    for node in mod.tree.body:
        if isinstance(node, ast.ClassDef):
            if exported is not None and node.name not in exported:
                continue
            if node.name.startswith("_"):
                continue
            classes.append(class_info(mod, node))
        elif isinstance(node, ast.FunctionDef):
            if exported is not None and node.name not in exported:
                continue
            if node.name.startswith("_"):
                continue
            functions.append(function_info(node))
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if not isinstance(target, ast.Name) or target.id.startswith("_") or node.value is None:
                continue
            if exported is None or target.id not in exported:
                continue
            constants.append({
                "name": target.id,
                "value": unparse(node.value),
                "doc": doc_comment(mod.lines, node.lineno),
                "line": node.lineno,
            })
    return {
        "name": mod.name,
        "path": mod.path.relative_to(root).as_posix(),
        "doc": parse_docstring(ast.get_docstring(mod.tree)),
        "all": exported,
        "classes": classes,
        "functions": functions,
        "constants": constants,
    }


def resolve_inheritance(modules: list[dict[str, Any]]) -> None:
    """Attach inherited fields/methods/properties to each class (within the package)."""
    by_name: dict[str, dict[str, Any]] = {}
    for m in modules:
        for c in m["classes"]:
            by_name.setdefault(c["name"], c)

    def base_name(base: str) -> str:
        return re.sub(r"\[.*\]$", "", base).split(".")[-1]

    def chain(cls: dict[str, Any]) -> list[dict[str, Any]]:
        out = []
        for b in cls["bases"]:
            parent = by_name.get(base_name(b))
            if parent is not None:
                out.append(parent)
                out.extend(chain(parent))
        return out

    for c in by_name.values():
        ancestors = chain(c)
        c["mro"] = [a["name"] for a in ancestors]
        own = {f["name"] for f in c["fields"]} | {p["name"] for p in c["properties"]} | {m["name"] for m in c["methods"]}
        inherited: dict[str, list[dict[str, Any]]] = {"fields": [], "properties": [], "methods": []}
        for a in ancestors:
            for key in inherited:
                for member in a[key]:
                    if member["name"] in own:
                        continue
                    own.add(member["name"])
                    inherited[key].append({**member, "inheritedFrom": a["name"]})
        c["inherited"] = inherited


def collect(root: Path) -> dict[str, Any]:
    src = root / "src"
    modules = []
    for path in sorted(src.rglob("*.py")):
        rel = path.relative_to(src).with_suffix("")
        parts = list(rel.parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        name = ".".join(["sage100", *parts])
        modules.append(module_info(ModuleInfo(name, path), root))
    resolve_inheritance(modules)
    version_src = (src / "_version.py").read_text(encoding="utf-8")
    version = re.search(r'__version__\s*=\s*"([^"]+)"', version_src)
    return {
        "package": "sage100",
        "distribution": "sage100-objets-metier",
        "version": version.group(1) if version else "unknown",
        "source": "sage100-objets-metier/src",
        "modules": modules,
    }


def collect_examples(root: Path) -> list[dict[str, Any]]:
    out = []
    for path in sorted((root / "examples").rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        doc = ast.get_docstring(ast.parse(source)) or ""
        title, _, rest = doc.partition("\n")
        out.append({
            "path": path.relative_to(root).as_posix(),
            "slug": path.relative_to(root / "examples").with_suffix("").as_posix().replace("/", "-"),
            "title": title.strip().rstrip("."),
            "description": rest.strip(),
            "code": source,
        })
    return out


def collect_cli(root: Path) -> dict[str, Any]:
    """Read the argparse definition of ``python -m sage100`` from its source."""
    tree = ast.parse((root / "src" / "__main__.py").read_text(encoding="utf-8"))
    commands: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "add_parser" and node.args:
                help_kw = next((k for k in node.keywords if k.arg == "help"), None)
                commands.append({"name": ast.literal_eval(node.args[0]), "help": ast.literal_eval(help_kw.value) if help_kw else "", "options": []})
            elif node.func.attr == "add_argument" and node.args and commands:
                help_kw = next((k for k in node.keywords if k.arg == "help"), None)
                commands[-1]["options"].append({"flag": ast.literal_eval(node.args[0]), "help": ast.literal_eval(help_kw.value) if help_kw else ""})
    return {"program": "python -m sage100", "commands": commands}


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else default_library_path()
    if not (root / "src" / "__init__.py").exists():
        print(f"Library not found at {root}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    api = collect(root)
    api["cli"] = collect_cli(root)
    (OUT / "api.json").write_text(json.dumps(api, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    examples = collect_examples(root)
    meta = {"package": api["package"], "distribution": api["distribution"], "version": api["version"]}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    (OUT / "examples.json").write_text(json.dumps(examples, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n_cls = sum(len(m["classes"]) for m in api["modules"])
    n_fn = sum(len(m["functions"]) for m in api["modules"])
    n_fields = sum(len(c["fields"]) for m in api["modules"] for c in m["classes"])
    print(f"api.json: {len(api['modules'])} modules, {n_cls} classes, {n_fn} functions, {n_fields} fields (version {api['version']})")
    print(f"examples.json: {len(examples)} examples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
