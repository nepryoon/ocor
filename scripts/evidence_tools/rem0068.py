"""Pure projection of the analysis points of the assigned cycle 2 of OCOR-DEV-REM-0068.

Ported from row 197 of the OCOR-DEV-REM-0075 inventory,
``rem-0068-ciclo2/record_cycle2.py``, SHA-256
``b0a71d3e95b2d5bef0d3513b6e97df8f35679a00c8874ddda7c4b2bf2bd85657``. The source
writes the cycle section of the unit record; only the projection of the
analysis points onto the record is transferred: the three fields ``point``,
``disposition`` and ``note``, in the order of the source table. The caller
supplies already acquired data. This module reads no file, runs no process and
takes no Git.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

Row = dict[str, str]

FIELDS = ("point", "disposition", "note")


def _triples(values: object, name: str) -> list[tuple[str, str, str]]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise ValueError(f"{name}: not a sequence of triples")
    out: list[tuple[str, str, str]] = []
    for item in values:
        if (
            isinstance(item, (str, bytes))
            or not isinstance(item, Sequence)
            or len(item) != 3
        ):
            raise ValueError(f"{name}: item is not a triple")
        point, disposition, note = item
        for value in (point, disposition, note):
            if type(value) is not str or not value:
                raise ValueError(f"{name}: field is not a non-empty string")
        out.append((point, disposition, note))
    return out


def analysis_points(points: object) -> list[Row]:
    """Project the POINTS triples onto the record entries.

    The source comprehension is
    ``[{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]``: the
    order is kept and the record entry carries exactly those three fields. Later
    keys of the record entry, such as ``after_the_preventive_review``, are not
    part of the projection.
    """
    return [
        {"disposition": disposition, "note": note, "point": point}
        for point, disposition, note in _triples(points, "points")
    ]


def record_points(entries: object) -> list[tuple[str, str, str]]:
    """The three fields of each record entry, in order; other keys are ignored."""
    if isinstance(entries, (str, bytes)) or not isinstance(entries, Sequence):
        raise ValueError("entries: not a sequence of mappings")
    out: list[tuple[str, str, str]] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("entry is not a mapping")
        values: list[str] = []
        for field in FIELDS:
            value = entry.get(field)
            if type(value) is not str or not value:
                raise ValueError(f"entry field {field}")
            values.append(value)
        out.append((values[0], values[1], values[2]))
    return out


def points_coincide(points: object, entries: object) -> bool:
    """Whether the record entries coincide with the analysis triples in order."""
    return _triples(points, "points") == record_points(entries)
