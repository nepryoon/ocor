"""Independent Register oracle for MATRIX-ERRATUM-NCP-U14 and C1."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASE = "e80d8e87f836a77bdce922f25006fda9000b1f5c"
REGISTER = ROOT / "ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md"
MATRIX = ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json"
ERRATA = MATRIX.with_name(MATRIX.stem + "_ERRATA.md")
COLUMNS = {
    "title": "Titolo", "type": "Tipo", "normative_statement": "Testo normativo",
    "rationale": "Razionale", "source_authority": "Fonte", "priority": "Priorità",
    "release": "Release", "acceptance_criterion": "Criteri", "verification_method": "Metodo",
    "dependencies": "Dipendenze",
}
# FABLE52-PLAN-STATE-DOC-REFRESH C1, in PoC, MVP, Production, Future order.
PROFILES = {
    "FR-032": ("P0", "P1", "—", "—"),
    "FR-035": ("P0", "P1", "—", "—"),
    "FR-036": ("P0", "—", "—", "—"),
    "FR-037": ("P0", "P1", "—", "—"),
    "FR-038": ("P0", "P1", "—", "—"),
    "FR-048": ("—", "—", "—", "P2"),
    "NFR-082": ("P1", "P0", "—", "—"),
    "NFR-083": ("—", "P1", "P0", "—"),
    "NFR-087": ("—", "P1", "P0", "—"),
}


def original(path: Path) -> bytes:
    return subprocess.check_output(["git", "show", f"{BASE}:{path.relative_to(ROOT)}"], cwd=ROOT)


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def expected_rows() -> dict[str, dict[str, str]]:
    """Read the approved cells directly, without invoking the generator."""
    rows: dict[str, dict[str, str]] = {}
    layouts = set()
    lines = REGISTER.read_text().splitlines()
    for index, line in enumerate(lines):
        if not re.match(r"^\| `?(BR|N?FR)-\d{3}`? \|", line):
            continue
        separator = next(i for i in range(index - 1, 0, -1) if lines[i].startswith("|---"))
        labels = cells(lines[separator - 1])
        layouts.add(tuple(labels))
        values = cells(line)
        assert len(values) == len(labels) == len(set(labels))
        rid = values[0].strip("`")
        assert rid not in rows
        row = {}
        for field, prefix in COLUMNS.items():
            pos, = [i for i, key in enumerate(labels) if key.startswith(prefix)]
            assert values[pos]
            row[field] = values[pos]
        if rid in PROFILES:
            # Scalar projection is the first applicable release. The other
            # releases are checked separately against the published table.
            row["priority"] = next(p for p in PROFILES[rid] if p != "—")
        assert re.fullmatch("P[0-3]", row["priority"]), rid
        rows[rid] = row
    assert len(rows) == 285 and len(layouts) == 6
    assert rows["FR-022"]["verification_method"] == "Ispezione automatizzata"
    return rows


@pytest.mark.parametrize("field", COLUMNS)
def test_register_field(field: str) -> None:
    expected = expected_rows()
    rows = json.loads(MATRIX.read_bytes())["rows"]
    assert len(rows) == 285
    assert {r["requirement_id"]: r[field] for r in rows} == {k: v[field] for k, v in expected.items()}


def test_only_register_cells_and_authority_change() -> None:
    before = original(MATRIX)
    assert hashlib.sha256(before).hexdigest() == "3e321c3fd8f0b7e85c35d888e5273f5f26fae86494b67e3db3876a0eaf09eaeb"
    old = json.loads(before)
    new = json.loads(MATRIX.read_bytes())
    for row, prior in zip(new["rows"], old["rows"], strict=True):
        assert row["requirement_id"] == prior["requirement_id"]
        for field in COLUMNS:
            prior[field] = row[field]
    old["authority"] = new["authority"]
    assert (json.dumps(old, indent=2, ensure_ascii=False) + "\n").encode() == MATRIX.read_bytes()


def test_markdown_matches_each_projected_row() -> None:
    rows = json.loads(MATRIX.read_bytes())["rows"]
    md = MATRIX.with_suffix(".md")
    lines = [cells(line) for line in md.read_text().splitlines() if line.startswith("| `")]
    assert len(lines) == len(rows) == 285
    for data, row in zip(lines, rows, strict=True):
        assert data == [
            f"`{row['requirement_id']}` — {row['title']}", row["priority"], row["release"],
            f"`{row['add_obligation_id']}`; {row['add_anchor']}", row["lld_anchor"],
            ", ".join(row["contracts"]), row["verification_method"], row["future_evidence_campaign"],
            row["design_disposition"], row["evidence_status"],
        ]


def test_errata_digests_and_release_table() -> None:
    md = MATRIX.with_suffix(".md")
    assert hashlib.sha256(original(md)).hexdigest() == "66f476c3f72fc4a1bc01133dd114058c02c30faa1eca8bf3397c947ecdc6ddeb"
    assert ERRATA.name in json.loads(MATRIX.read_bytes())["authority"]
    assert ERRATA.name in md.read_text().split("|", 1)[0]
    text = ERRATA.read_text()
    for path in (MATRIX, md):
        for data in (original(path), path.read_bytes()):
            assert hashlib.sha256(data).hexdigest() in text
    table = [cells(line) for line in text.splitlines() if line.startswith("|") and len(cells(line)) == 5]
    assert table[0] == ["Requisito", "PoC", "MVP", "Production", "Future"]
    assert len(table[2:]) == len(PROFILES)
    assert {r[0].strip("`"): tuple(r[1:]) for r in table[2:]} == PROFILES
