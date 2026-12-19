"""Oracles for the offline core symbolization of REM-0017.

Row 166 of the OCOR-DEV-REM-0075 inventory,
``rem0017-offline-diagnosis-20261012/analyze_core.py``. The oracles
transcribe the source: section and program header decoding, the Go
``pclntab`` scan and function table, the symbol mapping, the core memory
reader, the frame-pointer walk and the result document. Nothing outside the
standard library is imported and no production module is used to compute an
expected value.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0017.py"

PCLN = 0x1F8
TEXT_START = 0x1000
FUNC_NAME_OFFSET = 0x1C8
FUNCTAB = PCLN + 0x80
LOAD_BASE = 0x800000
PC = 0x801010
CORE_BASE = 0x5000


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0017", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["rem0017"] = module
    spec.loader.exec_module(module)
    return module


def _binary() -> bytes:
    """A synthetic ELF with .data.rel.ro, a pclntab and a shstrtab."""
    data = bytearray(0x500)
    names = b"\0.data.rel.ro\0.shstrtab\0"
    data[0x380 : 0x380 + len(names)] = names
    struct.pack_into("<Q", data, 0x20, 0x40)
    struct.pack_into("<HH", data, 0x36, 56, 1)
    struct.pack_into(
        "<IIQQQQQQ", data, 0x40, 1, 5, 0x180, 0x1000, 0, 0x100, 0x100, 0x1000
    )
    struct.pack_into("<Q", data, 0x28, 0x100)
    struct.pack_into("<HHH", data, 0x3A, 64, 3, 2)
    struct.pack_into(
        "<IIQQQQIIQQ", data, 0x100 + 64, 1, 1, 2, 0, 0x180, 0x100, 0, 0, 8, 0
    )
    struct.pack_into(
        "<IIQQQQIIQQ",
        data,
        0x100 + 128,
        14,
        3,
        0,
        0,
        0x380,
        len(names),
        0,
        0,
        1,
        0,
    )
    data[0x190:0x192] = b"\x84\x06"
    data[PCLN : PCLN + 8] = bytes.fromhex("f1ffffff00000108")
    struct.pack_into(
        "<8Q",
        data,
        PCLN + 8,
        2,
        1,
        TEXT_START,
        FUNC_NAME_OFFSET,
        0,
        0,
        0,
        0x80,
    )
    struct.pack_into("<II", data, FUNCTAB, 0, 0x18)
    struct.pack_into("<II", data, FUNCTAB + 8, 0x20, 0x20)
    struct.pack_into("<II", data, FUNCTAB + 16, 0x100, 0x28)
    struct.pack_into("<i", data, FUNCTAB + 0x1C, 0)
    struct.pack_into("<i", data, FUNCTAB + 0x24, 6)
    struct.pack_into("<i", data, FUNCTAB + 0x2C, 11)
    data[0x3C0:0x3CC] = b"alpha\0beta\0gamma\0"
    return bytes(data)


def _core() -> bytes:
    data = bytearray(0x300)
    data[:5] = b"\x7fELF\x02"
    struct.pack_into("<Q", data, 0x20, 0x40)
    struct.pack_into("<HH", data, 0x36, 56, 2)
    struct.pack_into(
        "<IIQQQQQQ", data, 0x40, 1, 6, 0x100, CORE_BASE, 0, 0x100, 0x100, 0x1000
    )
    struct.pack_into(
        "<IIQQQQQQ", data, 0x40 + 56, 1, 6, 0x200, 0x6000, 0, 0x100, 0x100, 0x1000
    )
    struct.pack_into("<QQ", data, 0x100, 0x5010, 0x801021)
    struct.pack_into("<QQ", data, 0x110, 0x5020, 0x801051)
    struct.pack_into("<QQ", data, 0x120, 0, 0x801001)
    data[0x140:0x148] = b"filler01"
    struct.pack_into("<Q", data, 0x148, 0xC0001111)
    struct.pack_into("<Q", data, 0x150, 0x9988)
    return bytes(data)


def _buildinfo(version: bytes = b"go1.23.4", flag: int = 2) -> tuple[bytes, tuple[int, int]]:
    data = bytearray(0x60)
    start = 0x10
    data[start : start + 14] = b"\xff Go buildinf:"
    data[start + 14] = 8
    data[start + 15] = flag
    data[start + 32] = len(version)
    data[start + 33 : start + 33 + len(version)] = version
    section = (start, len(version) + 40)
    return bytes(data), section


def _source_symbol(data: bytes, entries: list[tuple[int, int]], address: int) -> Any:
    """The source ``symbol`` body, over the packed header fields."""
    import bisect

    keys = [entry[0] for entry in entries]
    offset = address - TEXT_START
    if not keys[0] <= offset < keys[-1]:
        return None
    index = bisect.bisect_right(keys, offset) - 1
    function = FUNCTAB + entries[index][1]
    name_offset = struct.unpack_from("<i", data, function + 4)[0]
    start = PCLN + FUNC_NAME_OFFSET + name_offset
    return {
        "address": hex(address),
        "name": data[start : data.index(b"\0", start)].decode(),
        "offset": hex(offset - entries[index][0]),
    }


def test_sections_are_the_source_section_map(tools: Any) -> None:
    data = _binary()
    found = tools.sections(data)
    assert set(found) == {"", ".data.rel.ro", ".shstrtab"}
    relro = found[".data.rel.ro"]
    assert (relro.type, relro.offset, relro.size, relro.align) == (1, 0x180, 0x100, 8)
    assert found[".shstrtab"].offset == 0x380


def test_sections_refuse_truncated_or_non_bytes(tools: Any) -> None:
    for value in (b"", "text", bytearray(0x40), None):
        with pytest.raises(ValueError):
            tools.sections(value)
    with pytest.raises(ValueError):
        tools.sections(_binary()[:0x30])
    short = bytearray(_binary())
    struct.pack_into("<HHH", short, 0x3A, 64, 99, 2)
    with pytest.raises(ValueError):
        tools.sections(bytes(short))


def test_pclntab_pointer_is_the_unique_magic_word(tools: Any) -> None:
    data = _binary()
    relro = tools.sections(data)[".data.rel.ro"]
    assert tools.pclntab_pointer(data, relro) == PCLN
    doubled = bytearray(data)
    doubled[PCLN - 8 : PCLN] = bytes.fromhex("f1ffffff00000108")
    with pytest.raises(ValueError):
        tools.pclntab_pointer(bytes(doubled), relro)
    with pytest.raises(ValueError):
        tools.pclntab_pointer(data, None)


def test_function_table_entries_and_sorted_keys(tools: Any) -> None:
    table = tools.function_table(_binary(), PCLN)
    assert table.text_start == TEXT_START
    assert table.func_name_offset == FUNC_NAME_OFFSET
    assert table.entries == ((0, 0x18), (0x20, 0x20), (0x100, 0x28))
    assert table.keys == (0, 0x20, 0x100)


def test_function_table_refuses_unsorted_keys(tools: Any) -> None:
    data = bytearray(_binary())
    struct.pack_into("<II", data, FUNCTAB + 8, 0x150, 8)
    with pytest.raises(ValueError):
        tools.function_table(bytes(data), PCLN)
    with pytest.raises(ValueError):
        tools.function_table(_binary()[:0x220], PCLN)
    with pytest.raises(ValueError):
        tools.function_table(_binary(), True)


def test_symbol_is_the_source_mapping(tools: Any) -> None:
    data = _binary()
    table = tools.function_table(data, PCLN)
    entries = [(0, 0x18), (0x20, 0x20), (0x100, 0x28)]
    for address in (0x1000, 0x1010, 0x1020, 0x103F, 0x1050):
        assert tools.symbol(table, address) == _source_symbol(data, entries, address)
    assert tools.symbol(table, 0x1100) is None
    assert tools.symbol(table, 0xFFF) is None
    assert tools.symbol(table, 0x103F) == {
        "address": "0x103f",
        "name": "beta",
        "offset": "0x1f",
    }
    assert tools.symbol(table, 0x1050) == {
        "address": "0x1050",
        "name": "beta",
        "offset": "0x30",
    }


def test_symbol_refuses_bad_inputs(tools: Any) -> None:
    table = tools.function_table(_binary(), PCLN)
    with pytest.raises(ValueError):
        tools.symbol(None, 0x1000)
    with pytest.raises(ValueError):
        tools.symbol(table, True)
    with pytest.raises(ValueError):
        tools.symbol(table, -1)


def test_memory_reader_is_the_source_read(tools: Any) -> None:
    core = _core()
    read = tools.memory_reader(core)
    assert read(CORE_BASE, 16) == core[0x100:0x110]
    assert read(0x60F0, 16) == core[0x2F0:0x300]
    with pytest.raises(ValueError):
        read(0x50F8, 16)
    with pytest.raises(ValueError):
        read(0x7000, 8)
    with pytest.raises(ValueError):
        tools.memory_reader(b"\x7fELF\x02" + bytes(0x40))
    with pytest.raises(ValueError):
        tools.memory_reader(b"not an elf")
    with pytest.raises(ValueError):
        read(True, 8)


def test_memory_reader_refuses_ambiguous_segments(tools: Any) -> None:
    data = bytearray(_core())
    struct.pack_into("<HH", data, 0x36, 56, 3)
    struct.pack_into(
        "<IIQQQQQQ", data, 0x40 + 112, 1, 6, 0x200, CORE_BASE, 0, 0x100, 0x100, 0x1000
    )
    with pytest.raises(ValueError):
        tools.memory_reader(bytes(data))(CORE_BASE + 8, 8)


def test_file_offset_is_the_source_match(tools: Any) -> None:
    headers = tools.segments(_binary())
    assert tools.file_offset(headers, PC - LOAD_BASE) == 0x190
    with pytest.raises(ValueError):
        tools.file_offset(headers, 0x900000 - LOAD_BASE)
    with pytest.raises(ValueError):
        tools.file_offset((), PC)
    with pytest.raises(ValueError):
        tools.file_offset([1], PC)


def _reader(memory: dict[int, bytes]) -> Any:
    def read(address: int, size: int) -> bytes:
        if address not in memory or len(memory[address]) != size:
            raise ValueError("unmapped")
        return memory[address]

    return read


def test_frame_chain_is_the_source_walk(tools: Any) -> None:
    memory = {
        0x1000: struct.pack("<QQ", 0x1008, 0x20),
        0x1008: struct.pack("<QQ", 0x1010, 0x30),
        0x1010: struct.pack("<QQ", 0, 0x40),
    }
    frames = tools.frame_chain(_reader(memory), 0x1000, lambda address: hex(address))
    assert [frame["frame_pointer"] for frame in frames] == [
        "0x1000",
        "0x1008",
        "0x1010",
    ]
    assert frames[0] == {
        "frame_pointer": "0x1000",
        "next_frame_pointer": "0x1008",
        "return_address": "0x20",
        "symbol": "0x20",
    }
    misaligned = {0x1000: struct.pack("<QQ", 0x1001, 0)}
    assert len(tools.frame_chain(_reader(misaligned), 0x1000, hex)) == 1
    backward = {0x1000: struct.pack("<QQ", 0xFF8, 0)}
    assert len(tools.frame_chain(_reader(backward), 0x1000, hex)) == 1
    far = {0x1000: struct.pack("<QQ", 0x1000 + 65536, 0)}
    assert len(tools.frame_chain(_reader(far), 0x1000, hex)) == 1


def test_frame_chain_limit_and_refusals(tools: Any) -> None:
    memory = {0x1000 + 8 * index: struct.pack("<QQ", 0x1000 + 8 * (index + 1), 0) for index in range(20)}
    assert len(tools.frame_chain(_reader(memory), 0x1000, hex)) == 12
    assert len(tools.frame_chain(_reader(memory), 0x1000, hex, limit=3)) == 3
    with pytest.raises(ValueError):
        tools.frame_chain(_reader(memory), 0x1000, hex, limit=0)
    with pytest.raises(ValueError):
        tools.frame_chain(_reader({0x1000: bytes(8)}), 0x1000, hex)
    with pytest.raises(ValueError):
        tools.frame_chain(_reader(memory), 0x1000, None)
    with pytest.raises(ValueError):
        tools.frame_chain(None, 0x1000, hex)


def test_uvarint_is_the_source_decoder(tools: Any) -> None:
    assert tools.uvarint(b"\x00", 0) == (0, 1)
    assert tools.uvarint(b"\xac\x02", 0) == (300, 2)
    assert tools.uvarint(b"x\x01\x02", 1) == (1, 2)
    assert tools.uvarint(b"\x80\x80\x80\x80\x80\x80\x80\x80\x80\x01", 0)[0] == 1 << 63
    with pytest.raises(ValueError):
        tools.uvarint(b"\x80" * 10, 0)
    with pytest.raises(ValueError):
        tools.uvarint(b"\x80", 0)
    with pytest.raises(ValueError):
        tools.uvarint(b"\x01", 2)
    with pytest.raises(ValueError):
        tools.uvarint(b"\x01", True)


def test_go_build_version_is_the_inline_version(tools: Any) -> None:
    data, place = _buildinfo()
    section = tools.Section(0, 0, 0, 0, place[0], place[1], 0, 0, 1, 0)
    assert tools.go_build_version(data, section) == "go1.23.4"
    long_version = b"go1.24.0-rc.1"
    data, place = _buildinfo(long_version)
    section = tools.Section(0, 0, 0, 0, place[0], place[1], 0, 0, 1, 0)
    assert tools.go_build_version(data, section) == long_version.decode()
    wrong, place = _buildinfo()
    section = tools.Section(0, 0, 0, 0, place[0], place[1], 0, 0, 1, 0)
    corrupt = bytearray(wrong)
    corrupt[place[0]] = ord("x")
    with pytest.raises(ValueError):
        tools.go_build_version(bytes(corrupt), section)
    flagged, place = _buildinfo(flag=0)
    section = tools.Section(0, 0, 0, 0, place[0], place[1], 0, 0, 1, 0)
    with pytest.raises(ValueError):
        tools.go_build_version(flagged, section)
    with pytest.raises(ValueError):
        tools.go_build_version(wrong[:20], section)
    with pytest.raises(ValueError):
        tools.go_build_version(wrong, None)


def test_symbolization_document_is_the_source_document(tools: Any) -> None:
    binary = _binary()
    core = _core()
    table = tools.function_table(binary, PCLN)
    document = tools.symbolization_document(
        table=table,
        read=tools.memory_reader(core),
        pc=PC,
        load_base=LOAD_BASE,
        frame_pointer=CORE_BASE,
        go_version="go1.23.4",
        m_pointer=0x5040,
        p_field_offset=8,
        mcache0_global_address=0x5050,
    )
    assert document == {
        "status": "DIAGNOSTIC_NONQUALIFYING",
        "go_build_version": "go1.23.4",
        "pc": hex(PC),
        "load_base": hex(LOAD_BASE),
        "fault": {"address": "0x1010", "name": "alpha", "offset": "0x10"},
        "instruction_bytes": "84 06",
        "instruction_source": (
            "Same-hash ELF: core omits file-backed instruction mapping; "
            "not an independent core-byte comparison"
        ),
        "instruction": "test %al,(%rsi)",
        "rsi": 0,
        "siginfo": "GDB NT_SIGINFO: si_signo=11 si_code=1 si_addr=0",
        "frame_pointer_chain": [
            {
                "frame_pointer": "0x5000",
                "next_frame_pointer": "0x5010",
                "return_address": "0x801021",
                "symbol": {"address": "0x1020", "name": "beta", "offset": "0x0"},
            },
            {
                "frame_pointer": "0x5010",
                "next_frame_pointer": "0x5020",
                "return_address": "0x801051",
                "symbol": {
                    "address": "0x1050",
                    "name": "beta",
                    "offset": "0x30",
                },
            },
            {
                "frame_pointer": "0x5020",
                "next_frame_pointer": "0x0",
                "return_address": "0x801001",
                "symbol": {
                    "address": "0x1000",
                    "name": "alpha",
                    "offset": "0x0",
                },
            },
        ],
        "pclntab_file_offset": hex(PCLN),
        "memory_at_fault": {
            "m_pointer": "0x5040",
            "p_field_offset": "0x8",
            "p_pointer": "0xc0001111",
            "mcache0_global_address": "0x5050",
            "mcache0_value": "0x9988",
        },
        "ordinary_gdb_backtrace": "INCOMPLETE: stripped ELF; frame0 and zero frame only",
        "frame_chain_limit": (
            "Manual frame-pointer candidates; no full Go goroutine unwind or "
            "causal attribution."
        ),
    }


def test_symbolization_document_refuses_wrong_inputs(tools: Any) -> None:
    binary = _binary()
    table = tools.function_table(binary, PCLN)
    read = tools.memory_reader(_core())
    arguments: dict[str, Any] = {
        "table": table,
        "read": read,
        "pc": PC,
        "load_base": LOAD_BASE,
        "frame_pointer": CORE_BASE,
        "go_version": "go1.23.4",
        "m_pointer": 0x5020,
        "p_field_offset": 8,
        "mcache0_global_address": 0x5030,
    }
    for name, value in (
        ("table", None),
        ("read", None),
        ("pc", True),
        ("load_base", -1),
        ("frame_pointer", "x"),
        ("go_version", ""),
        ("m_pointer", False),
        ("p_field_offset", -8),
        ("mcache0_global_address", "0x5030"),
        ("instruction", ""),
        ("siginfo", None),
    ):
        broken = dict(arguments)
        broken[name] = value
        with pytest.raises(ValueError):
            tools.symbolization_document(**broken)
    wrong_pc = dict(arguments)
    wrong_pc["pc"] = PC + 2
    with pytest.raises(ValueError):
        tools.symbolization_document(**wrong_pc)


def test_symbolization_document_is_deterministic_and_does_not_mutate(
    tools: Any,
) -> None:
    core = _core()
    table = tools.function_table(_binary(), PCLN)
    arguments: dict[str, Any] = {
        "table": table,
        "read": tools.memory_reader(core),
        "pc": PC,
        "load_base": LOAD_BASE,
        "frame_pointer": CORE_BASE,
        "go_version": "go1.23.4",
        "m_pointer": 0x5020,
        "p_field_offset": 8,
        "mcache0_global_address": 0x5030,
    }
    first = tools.symbolization_document(**arguments)
    second = tools.symbolization_document(**arguments)
    assert first == second
    assert core == _core()
    assert table.entries == ((0, 0x18), (0x20, 0x20), (0x100, 0x28))


PIN_BASELINE = "0f38a88"
PIN_WORKFLOW = ".github/workflows/ocor-validation-closure.yml"
PIN_OLD_CANDIDATE = "a0ee43d4e502f3589cd857cfec4238eab13fe8e7"
PIN_NEW_CANDIDATE = "beab1b4cc16d0678ce5554fcebd6495b328f5342"
PIN_PART_MARKER = "  conditional-infrastructure-0049-part:"
PIN_RECORDED_SHA256 = (
    "1d6e3f8d937efd0eff02b6ccba42e5a86b0408a3920e72d30d4ad13291f1d0d9"
)
PIN_RECORDED_DOCUMENT: dict[str, Any] = {
    "baseline": PIN_BASELINE,
    "permitted_changes": [
        "0049 pin a0ee43d -> beab1b4",
        "0049 deterministic parts 4 ->5",
    ],
    "status": "PASS",
    "unchanged": [
        "harness",
        "part/fulls timer and thresholds",
        "exact-union gate",
        "all other jobs and workflow steps",
        "readiness",
        "runtime/tests",
        "kind observer",
    ],
    "workflow_sha256": PIN_RECORDED_SHA256,
}


def _pin_old() -> str:
    """The validation-closure workflow at the recorded baseline, from Git."""
    completed = subprocess.run(
        ["git", "show", f"{PIN_BASELINE}:{PIN_WORKFLOW}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout


def _pin_source_expected(old: str) -> str:
    """A transcription of the source: the four permitted substitutions."""
    pre, suffix = old.split(PIN_PART_MARKER, 1)
    suffix = suffix.replace(PIN_OLD_CANDIDATE, PIN_NEW_CANDIDATE)
    suffix = suffix.replace("matrix.part }}/4", "matrix.part }}/5")
    suffix = suffix.replace("part: [1, 2, 3, 4]", "part: [1, 2, 3, 4, 5]")
    suffix = suffix.replace("--shard-count 4", "--shard-count 5")
    return pre + PIN_PART_MARKER + suffix


def _pin_jobs(text: str) -> dict[str, Any]:
    return yaml.safe_load(text)["jobs"]


PIN_PART_JOB = "conditional-infrastructure-0049-part"
PIN_FULL_JOB = "conditional-infrastructure-0049"


def _pin_copy(jobs: dict[str, Any]) -> dict[str, Any]:
    return {key: dict(value) for key, value in jobs.items()}


def _pin_part(jobs: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    copy = _pin_copy(jobs)
    copy[PIN_PART_JOB][key] = value
    return copy


def _pin_mutate(jobs: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    copy = _pin_copy(jobs)
    copy[PIN_PART_JOB]["strategy"]["matrix"][key] = value
    return copy


def _pin_steps(jobs: dict[str, Any], job: str, value: Any) -> dict[str, Any]:
    copy = _pin_copy(jobs)
    copy[job]["steps"] = value
    return copy


def test_pin_rebalance_expected_matches_the_recorded_workflow_digest(
    tools: Any,
) -> None:
    expected = tools.pin_rebalance_expected(_pin_old())
    assert expected == _pin_source_expected(_pin_old())
    assert hashlib.sha256(expected.encode()).hexdigest() == PIN_RECORDED_SHA256


def test_pin_rebalance_document_is_the_recorded_green_document(tools: Any) -> None:
    old = _pin_old()
    current = _pin_source_expected(old)
    document = tools.pin_rebalance_document(
        old, current, _pin_jobs(current), _pin_jobs(old)
    )
    assert document == PIN_RECORDED_DOCUMENT


def test_pin_rebalance_refuses_other_workflow_changes(tools: Any) -> None:
    old = _pin_old()
    current = _pin_source_expected(old) + "\n# an extra line\n"
    with pytest.raises(ValueError, match="only candidate pin"):
        tools.pin_rebalance_document(old, current, _pin_jobs(current), _pin_jobs(old))


def test_pin_rebalance_requires_the_marker(tools: Any) -> None:
    old = _pin_old().replace(PIN_PART_MARKER, "  another-marker:", 1)
    with pytest.raises(ValueError, match="marker"):
        tools.pin_rebalance_expected(old)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (PIN_OLD_CANDIDATE, PIN_NEW_CANDIDATE),
        ("matrix.part }}/4", "matrix.part }}/5"),
        ("part: [1, 2, 3, 4]", "part: [1, 2, 3, 4, 5]"),
        ("--shard-count 4", "--shard-count 5"),
    ],
)
def test_pin_rebalance_requires_each_substitution(
    tools: Any, before: str, after: str
) -> None:
    old = _pin_old()
    # Undo one substitution in the expected text: the exact comparison refuses it.
    current = _pin_source_expected(old).replace(after, before, 1)
    with pytest.raises(ValueError, match="only candidate pin"):
        tools.pin_rebalance_document(old, current, _pin_jobs(current), _pin_jobs(old))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda jobs: _pin_mutate(jobs, "part", [1, 2, 3, 4]), "matrix part"),
        (lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", [{"with": {"path": ".ocor/candidate-0049", "ref": PIN_OLD_CANDIDATE}}]), "ref"),
        (lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", [{"run": "python x --shard-count 4"}]), "shard"),
        (lambda jobs: _pin_part(jobs, "timeout-minutes", 74), "timeout"),
    ],
)
def test_pin_rebalance_checks_the_jobs_structure(
    tools: Any, mutate: Any, message: str
) -> None:
    old = _pin_old()
    current = _pin_source_expected(old)
    jobs = mutate(_pin_jobs(current))
    with pytest.raises(ValueError, match=message):
        tools.check_pin_rebalance_jobs(jobs, _pin_jobs(old))


@pytest.mark.parametrize(
    "mutate",
    [
        lambda jobs: "not a mapping",
        lambda jobs: {k: v for k, v in jobs.items() if k != PIN_PART_JOB},
        lambda jobs: _pin_part(jobs, "strategy", None),
        lambda jobs: _pin_part(jobs, "strategy", {"matrix": {"part": "1,2,3,4,5"}}),
        lambda jobs: _pin_mutate(jobs, "part", [1, 2, 3, 4, True]),
        lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", "not a list"),
        lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", ["not a mapping"]),
        lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", [{"with": ["path", ".ocor/candidate-0049"]}]),
        lambda jobs: _pin_steps(jobs, "conditional-infrastructure-0049", [{"run": 5}]),
        lambda jobs: _pin_part(jobs, "timeout-minutes", True),
    ],
)
def test_pin_rebalance_refuses_malformed_jobs(tools: Any, mutate: Any) -> None:
    old = _pin_old()
    current = _pin_source_expected(old)
    jobs = mutate(_pin_jobs(current))
    with pytest.raises(ValueError):
        tools.check_pin_rebalance_jobs(jobs, _pin_jobs(old))


def test_pin_rebalance_refuses_empty_or_non_text(tools: Any) -> None:
    old = _pin_old()
    for value in ("", 5, None, b"text"):
        with pytest.raises(ValueError, match="workflow"):
            tools.pin_rebalance_expected(value)
    with pytest.raises(ValueError, match="workflow"):
        tools.pin_rebalance_document(old, "", _pin_jobs(old), _pin_jobs(old))


def test_pin_harness_requires_identical_bytes(tools: Any) -> None:
    baseline = {
        path: b"same bytes"
        for path in (
            "scripts/run_qualifying_campaign.py",
            "scripts/observe_kind_teardown.py",
            "scripts/bootstrap_ci_environment.py",
        )
    }
    tools.check_pin_harness(baseline, dict(baseline))
    changed = dict(baseline)
    changed["scripts/observe_kind_teardown.py"] = b"same byteS"
    with pytest.raises(ValueError, match="observe_kind_teardown"):
        tools.check_pin_harness(baseline, changed)
    missing = dict(baseline)
    del missing["scripts/bootstrap_ci_environment.py"]
    with pytest.raises(ValueError, match="bootstrap_ci_environment"):
        tools.check_pin_harness(baseline, missing)
    with pytest.raises(ValueError, match="harness"):
        tools.check_pin_harness(baseline, {"scripts/run_qualifying_campaign.py": "text"})


# Row 168: the run records of rem0017-realign-20261009/phase2.py.

PHASE2_COMMAND = ["python", "scripts/run_qualifying_campaign.py", "--execute"]
PHASE2_LOG = b"part 1: PASS\nTraceback (most recent call last):\nRuntimeError: failed\n"


def _phase2_record(**overrides: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "command": list(PHASE2_COMMAND),
        "label": "candidate-full",
        "exit_code": 0,
        "duration_seconds": 12.5,
        "raw_sha256": hashlib.sha256(PHASE2_LOG).hexdigest(),
    }
    record.update(overrides)
    return record


def test_run_record_is_the_source_record(tools: Any) -> None:
    record = tools.run_record("candidate-full", PHASE2_COMMAND, 0, 12.5, PHASE2_LOG)
    assert record == _phase2_record()


def test_run_document_is_the_source_commands_document(tools: Any) -> None:
    first = _phase2_record()
    second = _phase2_record(label="candidate-teardown", exit_code=1)
    document = tools.run_document([first, second])
    assert document == json.dumps([first, second], indent=2, sort_keys=True) + "\n"
    assert json.loads(document) == [first, second]


def test_run_document_keeps_a_failed_record_as_diagnostic(tools: Any) -> None:
    record = _phase2_record(exit_code=1)
    document = tools.run_document([record])
    assert json.loads(document) == [record]
    assert tools.run_error(record) == "candidate-full failed"
    assert tools.run_error(_phase2_record()) is None


def test_progress_documents_are_the_source_texts(tools: Any) -> None:
    assert tools.progress_document("candidate-full", 1700000000.25) == (
        json.dumps({"stage": "candidate-full", "started_at": 1700000000.25}, indent=2)
        + "\n"
    )
    assert tools.finished_document(1700000001.5) == (
        json.dumps({"stage": "FINISHED_PHASE2", "finished_at": 1700000001.5}, indent=2)
        + "\n"
    )


def test_completion_documents_are_the_source_texts(tools: Any) -> None:
    assert tools.completion_document() == json.dumps({"status": "PASS"}, indent=2) + "\n"
    error = RuntimeError("candidate-full failed")
    assert tools.completion_document(error) == (
        json.dumps({"status": "FAIL", "error": str(error)}, indent=2) + "\n"
    )


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("", PHASE2_COMMAND, 0, 1.0, PHASE2_LOG), "label"),
        ((5, PHASE2_COMMAND, 0, 1.0, PHASE2_LOG), "label"),
        (("run", "python", 0, 1.0, PHASE2_LOG), "command"),
        (("run", [], 0, 1.0, PHASE2_LOG), "command"),
        (("run", ["python", 5], 0, 1.0, PHASE2_LOG), "command"),
        (("run", PHASE2_COMMAND, True, 1.0, PHASE2_LOG), "exit code"),
        (("run", PHASE2_COMMAND, "0", 1.0, PHASE2_LOG), "exit code"),
        (("run", PHASE2_COMMAND, 0, True, PHASE2_LOG), "duration"),
        (("run", PHASE2_COMMAND, 0, -1.0, PHASE2_LOG), "duration"),
        (("run", PHASE2_COMMAND, 0, float("nan"), PHASE2_LOG), "duration"),
        (("run", PHASE2_COMMAND, 0, float("inf"), PHASE2_LOG), "duration"),
        (("run", PHASE2_COMMAND, 0, "1.0", PHASE2_LOG), "duration"),
        (("run", PHASE2_COMMAND, 0, 1.0, "log text"), "log"),
        (("run", PHASE2_COMMAND, 0, 1.0, bytearray(b"x")), "log"),
    ],
)
def test_run_record_refuses_wrong_inputs(
    tools: Any, arguments: Any, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        tools.run_record(*arguments)


@pytest.mark.parametrize(
    "records",
    [
        "not a list",
        [None],
        [_phase2_record(exit_code=True)],
        [{key: value for key, value in _phase2_record().items() if key != "label"}],
        {**_phase2_record(), "extra": 1},
        [_phase2_record(raw_sha256="0" * 63)],
        [_phase2_record(raw_sha256="A" * 64)],
        [_phase2_record(duration_seconds=float("nan"))],
        [_phase2_record(command=[1, 2])],
        [_phase2_record(command=("python", 5))],
    ],
)
def test_run_document_refuses_malformed_records(tools: Any, records: Any) -> None:
    with pytest.raises(ValueError):
        tools.run_document(records)


def test_progress_and_completion_refuse_wrong_inputs(tools: Any) -> None:
    for stage in ("", 5, None):
        with pytest.raises(ValueError, match="stage"):
            tools.progress_document(stage, 1.0)
    for moment in (True, -1.0, float("nan"), float("inf"), "now"):
        with pytest.raises(ValueError):
            tools.progress_document("run", moment)
        with pytest.raises(ValueError):
            tools.finished_document(moment)
    with pytest.raises(ValueError, match="error"):
        tools.completion_document("failed")
