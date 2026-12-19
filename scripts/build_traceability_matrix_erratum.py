#!/usr/bin/env python3
"""Deterministic erratum generator for the IRB-ADD-LLD traceability matrix.

Reads the approved Requirement Register v1.1 by column name, table by table,
and rewrites in ``reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json`` and
``.md`` only the fields the Register defines: title, type, normative statement,
rationale, source authority, priority, release, acceptance criterion,
verification method and dependencies. Every other matrix field and the reverse
traceability section stay byte for byte as they are.

For the requirements whose Register priority is expressed per release (for
example ``P0/P1`` or ``P1 PoC; P0 MVP``), the scalar matrix cell is the first
applicable release priority in PoC, MVP, Production, Future order, and the
errata file carries the full per-release table. Rule adopted by the Product
Owner in FABLE52-PLAN-STATE-DOC-REFRESH (2026-12-10), point C1.

Authority: MATRIX-ERRATUM-NCP-U14 (2026-11-07). The Requirement Register v1.1
is the authority for these cells (DEC-208, DEC-209); this erratum changes no
requirement.

Usage::

    python scripts/build_traceability_matrix_erratum.py          # rewrite
    python scripts/build_traceability_matrix_erratum.py --check  # verify only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md"
MATRIX = ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json"
MATRIX_MD = MATRIX.with_suffix(".md")
ERRATA = MATRIX.with_name(MATRIX.stem + "_ERRATA.md")

DECISION = "MATRIX-ERRATUM-NCP-U14 (2026-11-07)"
AUTHORITY_NOTE = (
    "; cells derive from the Requirement Register v1.1 (DEC-208, DEC-209); "
    "corrections are listed in " + ERRATA.name
)
RELEASES = ("PoC", "MVP", "Production", "Future")
ROW = re.compile(r"^\| `?(BR|N?FR)-\d{3}`? \|")
FIELDS = {
    "title": "Titolo",
    "type": "Tipo",
    "normative_statement": "Testo normativo",
    "rationale": "Razionale",
    "source_authority": "Fonte",
    "priority": "Priorità",
    "release": "Release",
    "acceptance_criterion": "Criteri",
    "verification_method": "Metodo",
    "dependencies": "Dipendenze",
}
# Order of the matrix row object, used for the Markdown projection.
MD_FIELDS = (
    "priority",
    "release",
    "verification_method",
)


class ErratumError(RuntimeError):
    """The Register or the matrix is not in the expected shape."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def read_register() -> dict[str, dict[str, str]]:
    """Map each requirement id to its Register cells, read by column name."""
    rows: dict[str, dict[str, str]] = {}
    lines = REGISTER.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if not ROW.match(line):
            continue
        separator = next(
            (i for i in range(index - 1, 0, -1) if lines[i].startswith("|---")),
            None,
        )
        if separator is None:
            raise ErratumError(f"no table separator above Register line {index + 1}")
        labels = cells(lines[separator - 1])
        values = cells(line)
        if len(values) != len(labels):
            raise ErratumError(f"Register line {index + 1}: {len(values)} cells for {len(labels)} columns")
        row: dict[str, str] = {}
        for field, prefix in FIELDS.items():
            positions = [i for i, label in enumerate(labels) if label.startswith(prefix)]
            if len(positions) != 1:
                raise ErratumError(
                    f"Register line {index + 1}: column {prefix!r} matches {len(positions)} columns"
                )
            value = values[positions[0]]
            if not value:
                raise ErratumError(f"Register line {index + 1}: empty {prefix!r} cell")
            row[field] = value
        row["register_line"] = str(index + 1)
        requirement_id = values[0].strip("`")
        if requirement_id in rows:
            raise ErratumError(f"duplicate Register row {requirement_id}")
        rows[requirement_id] = row
    if len(rows) != 285:
        raise ErratumError(f"expected 285 Register rows, found {len(rows)}")
    return rows


def release_names(cell: str) -> list[str]:
    names: list[str] = []
    for part in re.split(r"[;,]", cell):
        text = part.strip().lower()
        if not text:
            continue
        if text.startswith("poc") or "thin slice" in text:
            name = "PoC"
        elif "mvp" in text:
            name = "MVP"
        elif text.startswith("production"):
            name = "Production"
        elif text.startswith("future") or "deferred" in text:
            name = "Future"
        else:
            continue
        if name not in names:
            names.append(name)
    return names


def priority_profile(priority: str, release: str) -> dict[str, str]:
    """Per-release priorities, following the C1 rule of the PO decision."""
    profile = {name: "—" for name in RELEASES}
    text = priority.strip()
    if text.startswith("P1, thin slice"):
        profile["PoC"] = "P0"
        profile["MVP"] = "P1"
        return profile
    names = release_names(release)
    for token in (part.strip() for part in text.split(";")):
        named = re.fullmatch(r"(P[0-3])\s+(PoC|MVP|Production|Future)", token)
        if named:
            profile[named.group(2)] = named.group(1)
            continue
        pair = re.fullmatch(r"(P[0-3])/(P[0-3]|Deferred)", token)
        if pair:
            first, second = pair.group(1), pair.group(2)
            if second == "Deferred":
                for name in names or ["Future"]:
                    profile[name] = first
            elif len(names) >= 2:
                profile[names[0]] = first
                profile[names[1]] = second
            else:
                profile[names[0] if names else "PoC"] = min(first, second)
            continue
        raise ErratumError(f"unhandled priority {priority!r} for release {release!r}")
    return profile


def scalar_priority(profile: dict[str, str]) -> str:
    return next(value for name in RELEASES if (value := profile[name]) != "—")


def blob(ref: str, path: Path) -> bytes:
    """Bytes of a tracked file at a git revision, for the sealed baseline."""
    return subprocess.check_output(
        ["git", "show", f"{ref}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
    )


def rebuild_markdown(rows: list[dict[str, object]], old_md: str) -> str:
    lines = old_md.splitlines()
    citation = f" Le correzioni dei campi derivati dal Register sono elencate in `{ERRATA.name}`."
    for index, line in enumerate(lines):
        if line.startswith("> "):
            lines[index] = line + citation
            break
    else:
        raise ErratumError("no introduction line in the matrix Markdown")
    table = next(i for i, line in enumerate(lines) if line.startswith("| IRB |"))
    projected = []
    for row in rows:
        projected.append(
            "| "
            + " | ".join(
                [
                    f"`{row['requirement_id']}` — {row['title']}",
                    str(row["priority"]),
                    str(row["release"]),
                    f"`{row['add_obligation_id']}`; {row['add_anchor']}",
                    str(row["lld_anchor"]),
                    ", ".join(row["contracts"]),  # type: ignore[arg-type]
                    str(row["verification_method"]),
                    str(row["future_evidence_campaign"]),
                    str(row["design_disposition"]),
                    str(row["evidence_status"]),
                ]
            )
            + " |"
        )
    first = table + 2
    last = first + len(rows)
    return "\n".join(lines[:first] + projected + lines[last:]) + "\n"


def errata_text(
    old_json: bytes,
    new_json: bytes,
    old_md: bytes,
    new_md: bytes,
    corrections: list[tuple[str, str, object, object, str]],
    profiles: dict[str, dict[str, str]],
) -> str:
    out = [
        "# OCOR — Errata della matrice autoritativa IRB → ADD v1.3 → LLD v1.1",
        "",
        f"Decisione: {DECISION}. Ogni cella corretta è copiata dal Requirement Register v1.1",
        "(`ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`),",
        "letto per nome di colonna tabella per tabella. L'autorità della matrice deriva dal Register",
        "(`DEC-208`, `DEC-209`): questo erratum non cambia alcun requisito, priorità, release o metodo.",
        "",
        "## Digest",
        "",
        f"- `{MATRIX.name}`: prima `{digest(old_json)}`; dopo `{digest(new_json)}`",
        f"- `{MATRIX_MD.name}`: prima `{digest(old_md)}`; dopo `{digest(new_md)}`",
        "",
        "## Priorità per release (C1 di FABLE52-PLAN-STATE-DOC-REFRESH)",
        "",
        "La cella scalare della matrice è la prima release applicabile, nell'ordine",
        "PoC, MVP, Production, Future. Valori letterali del Register e priorità per release",
        "restano qui; la cella scalare non dà credito e nessun controllo la usa come soglia.",
        "",
        "| Requisito | PoC | MVP | Production | Future |",
        "| --- | --- | --- | --- | --- |",
    ]
    for requirement_id in sorted(profiles):
        cells_row = [profiles[requirement_id][name] for name in RELEASES]
        out.append(f"| `{requirement_id}` | " + " | ".join(cells_row) + " |")
    out += [
        "",
        "## Correzioni campo per campo",
        "",
        "Per ogni campo, valore precedente → valore corretto e riga del Register.",
        "",
    ]
    if corrections:
        for requirement_id, field, before, after, line in corrections:
            out.append(
                f"- `{requirement_id}` · `{field}`: "
                f"{json.dumps(before, ensure_ascii=False)} → {json.dumps(after, ensure_ascii=False)}"
                f" · Register riga {line}"
            )
    else:
        out.append("- Nessuna: la matrice coincide già con il Register.")
    out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without writing")
    parser.add_argument(
        "--base-ref",
        default="origin/main",
        help="git revision of the sealed baseline (default: origin/main)",
    )
    arguments = parser.parse_args(argv)

    register = read_register()
    old_json = blob(arguments.base_ref, MATRIX)
    old_md = blob(arguments.base_ref, MATRIX_MD).decode("utf-8")
    baseline = {row["requirement_id"]: row for row in json.loads(old_json)["rows"]}
    matrix = json.loads(MATRIX.read_bytes())
    rows = matrix["rows"]
    matrix_ids = [str(row["requirement_id"]) for row in rows]
    if len(set(matrix_ids)) != len(matrix_ids) or set(matrix_ids) != set(register):
        raise ErratumError("matrix rows and Register rows differ")

    profiles: dict[str, dict[str, str]] = {}
    corrections: list[tuple[str, str, object, object, str]] = []
    for row in rows:
        source = register[str(row["requirement_id"])]
        priority = source["priority"]
        if not re.fullmatch(r"P[0-3]", priority):
            profile = priority_profile(priority, source["release"])
            profiles[str(row["requirement_id"])] = profile
            source["priority"] = scalar_priority(profile)
        for field in FIELDS:
            before, after = baseline[str(row["requirement_id"])][field], source[field]
            if before != after:
                corrections.append((str(row["requirement_id"]), field, before, after, source["register_line"]))
            row[field] = after

    matrix["authority"] = (
        str(matrix["authority"]).split("; cells derive from the Requirement Register")[0] + AUTHORITY_NOTE
    )
    new_json = (json.dumps(matrix, indent=2, ensure_ascii=False) + "\n").encode()
    new_md = rebuild_markdown(rows, old_md)
    errata = errata_text(
        old_json, new_json, old_md.encode(), new_md.encode(), corrections, profiles
    )

    if arguments.check:
        current = ERRATA.read_text(encoding="utf-8") if ERRATA.exists() else None
        if MATRIX.read_bytes() == new_json and MATRIX_MD.read_text(encoding="utf-8") == new_md and current == errata:
            return 0
        print("matrix erratum is stale: run without --check to rewrite", file=sys.stderr)
        return 1

    MATRIX.write_bytes(new_json)
    MATRIX_MD.write_text(new_md, encoding="utf-8")
    ERRATA.write_text(errata, encoding="utf-8")
    print(
        f"rewrote {len(corrections)} cells across {len({c[0] for c in corrections})} requirements; "
        f"{len(profiles)} per-release profiles"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
