"""Regenerate the tables of docs/architecture/feature-parity.md.

Usage::

    python scripts/parity_inventory.py RUST_SRC_DIR SAGE_REFERENCE.md > tables.md

``RUST_SRC_DIR`` is the ``src`` folder of objets_metier_rs. ``SAGE_REFERENCE.md``
is a Markdown export of Sage's "Sage 100 Objets Métiers" reference (not
redistributed with this project; maintainers use their own licensed copy).

For every wrapper file, the script lists the COM member names the Rust code
invokes and checks each name (and, for methods, its argument count) against the
signatures found in the reference. The check is heuristic: the reference does
not document every field property, so "not in reference" for a field such as
``CT_Intitule`` means "needs runtime verification", not "wrong".
"""

from __future__ import annotations

import html
import re
import sys
from collections import defaultdict
from pathlib import Path

CALL = re.compile(
    r"\.(call_method_by_name|call_property_put|get_property_by_name|set_property_by_name)"
    r"\(\s*\"([^\"]+)\"\s*,?\s*(&\[(.*?)\])?",
    re.S,
)
FIELD = re.compile(r"^[A-Za-z]{1,3}_\w+$")
SIG = re.compile(r"^<td>\s*([A-Za-z_]\w*)\s*(\((.*?)\))?\s*(As\s*[\w\.]+)?\s*</td>")


def count_args(params: str | None) -> int:
    if not params or not params.strip():
        return 0
    depth, n = 0, 1
    for ch in params:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            n += 1
    return n - 1 if params.strip().endswith(",") else n


def spec_arity(reference: Path) -> dict[str, set[int]]:
    """Map member name -> argument counts found in reference table cells.

    Cells may span several lines (``<br>``), so whole ``<td>`` elements are
    parsed rather than single lines.
    """
    names: dict[str, set[int]] = defaultdict(set)
    text = reference.read_text(encoding="utf-8")
    first = next((m.start() for m in re.finditer(r"(?m)^#+\s.*\bIB[A-Z]\w*", text)), 0)
    for raw_cell in re.findall(r"<td[^>]*>(.*?)</td>", text[first:], re.S):
        cell = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw_cell))).strip()
        m = SIG.match(f"<td>{cell}</td>")
        if m:
            params = m.group(3)
            n = len([p for p in params.split(",") if p.strip()]) if params else 0
            names[m.group(1)].add(n)
    return names


def classify(kind: str, name: str, nargs: int, spec: dict[str, set[int]]) -> str:
    if name.startswith("Set") and FIELD.match(name[3:]):
        return "invented"  # COM properties are assigned, not called as SetXxx methods
    if name in spec:
        if (
            kind == "call_method_by_name"
            and nargs not in spec[name]
            and not (nargs == 0 and 0 in spec[name])
        ):
            return "arity"
        return "spec"
    if FIELD.match(name) or name.startswith(("_", "cb")):
        return "field"
    return "absent"


def main() -> None:
    src, reference = Path(sys.argv[1]), Path(sys.argv[2])
    spec = spec_arity(reference)
    print(
        "| Rust file | Members | In reference | Field, needs runtime check | Wrong arity | Not in reference | Invented `SetXxx` |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|")
    details: list[str] = []
    totals: dict[str, int] = defaultdict(int)
    for path in sorted(src.rglob("*.rs")):
        calls = {(k, n, count_args(p)) for k, n, _, p in CALL.findall(path.read_text("utf-8"))}
        if not calls:
            continue
        buckets: dict[str, set[str]] = defaultdict(set)
        for kind, name, nargs in calls:
            status = classify(kind, name, nargs, spec)
            label = f"{name}({nargs})" if status == "arity" else name
            buckets[status].add(label)
        members = {n for _, n, _ in calls}
        for key in ("spec", "field", "arity", "absent", "invented"):
            totals[key] += len(buckets[key])
        totals["members"] += len(members)
        rel = path.relative_to(src).as_posix()
        print(
            f"| `{rel}` | {len(members)} | {len(buckets['spec'])} | {len(buckets['field'])} | "
            f"{len(buckets['arity'])} | {len(buckets['absent'])} | {len(buckets['invented'])} |"
        )
        flagged = sorted(buckets["arity"]) + sorted(buckets["absent"])
        if flagged:
            details.append(f"| `{rel}` | {', '.join(f'`{x}`' for x in flagged)} |")
    print(
        f"| **Total** | **{totals['members']}** | **{totals['spec']}** | **{totals['field']}** | "
        f"**{totals['arity']}** | **{totals['absent']}** | **{totals['invented']}** |"
    )
    print(
        "\n| Rust file | Methods with wrong arity `Name(args passed)` or absent from the reference |"
    )
    print("|---|---|")
    print("\n".join(details))


if __name__ == "__main__":
    main()
