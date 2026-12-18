"""REM-0075: the strict JSON readers reject non-finite numbers.

``SELF-CHECK-CLASS-COVERAGE``: a cell that names the non-finite class must
cover every member the path can receive. NaN, Infinity and -Infinity are not
JSON numbers; the module readers reject them with the module's typed ValueError
instead of letting a float into comparisons or arithmetic. A valid document is
still accepted, and the rejection keeps the rest of the decoder behaviour.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULES = (
    "build_0061",
    "check_evidence",
    "register_control_plane",
    "registration",
    "rem0068",
    "rem0070",
    "repair7",
    "supply_chain",
)


def _module(name: str) -> ModuleType:
    path = ROOT / "scripts/evidence_tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"rem0075_strict_{name}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", MODULES)
@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_loads_rejects_non_finite_numbers(name: str, token: str) -> None:
    module = _module(name)
    with pytest.raises(ValueError):
        module._loads('{"value": ' + token + "}")


@pytest.mark.parametrize("name", MODULES)
@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_load_rejects_non_finite_numbers(name: str, token: str) -> None:
    module = _module(name)
    with pytest.raises(ValueError):
        module._load(io.StringIO('{"value": ' + token + "}"))


@pytest.mark.parametrize("name", MODULES)
def test_loads_still_accepts_a_valid_document(name: str) -> None:
    module = _module(name)
    document: Any = module._loads('{"value": 1, "text": "ok"}')
    assert document == {"value": 1, "text": "ok"}
    assert json.loads('{"value": 1, "text": "ok"}') == document
