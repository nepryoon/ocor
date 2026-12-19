"""Symbolization of the offline core diagnosis of REM-0017.

Ported from row 166 of the OCOR-DEV-REM-0075 inventory,
``rem0017-offline-diagnosis-20261012/analyze_core.py``, SHA-256
``37b32902aaabfcd24ab4d474cc52c9e6f4d3c67e95da5d2aa273282530d67a80``. The
source symbolizes a Go core dump: it reads the section headers of the pinned
``containerd`` ELF, finds the ``pclntab`` pointer in ``.data.rel.ro``, decodes
the function table and the function names, reads the core through its program
headers, walks the frame-pointer chain and stamps the observed values into a
JSON document. Only that transformation is transferred: the caller supplies
the bytes of the binary and of the core, and the observed constants. This
module runs no process, reads no file, takes no Git and writes nothing: the
results are diagnostic, without qualification credit.

The source asserts its way through malformed data (``assert`` and
``struct.error``). The port keeps the same accepted domain and refuses every
other input with ``ValueError``.

It also carries the pure part of the 0049 pin rebalance check (row 167,
``rem0017-pin-rebalance-20261015/check_workflow.py``, SHA-256
``d4e939ac32e43dd22ce77729d527d0b87f65635bb9e5c39a21a3865003cc2f66``):
given the workflow text at the baseline and at the head, it requires that the
only difference is the candidate pin and the deterministic five-part
assignment, checks the parsed matrix, candidate references, shard count and
timeout, and returns the JSON summary recorded in the evidence. Git, file
reads and the worktree stay outside.

It also carries the run records of the second realignment phase (row 168,
``rem0017-realign-20261009/phase2.py``, SHA-256
``d6e1c84899bc5d5aec38872d6c1bd7fa9f31327cbb554af03e441354cb3e1d29``):
the record of a command with its exit code, duration and log digest, the
accumulated commands document, the progress and completion documents, and the
diagnostic outcome of a failed command. Process launch, environment,
credentials, files, the worktree and Docker stay outside.
"""

from __future__ import annotations

import bisect
import hashlib
import json
import math
import struct
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

SECTION_HEADER = struct.Struct("<IIQQQQIIQQ")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")
EIGHT_WORDS = struct.Struct("<8Q")
FUNCTAB_ENTRY = struct.Struct("<II")
SIGNED_WORD = struct.Struct("<i")
TWO_WORDS = struct.Struct("<QQ")

ELF64_HEADER_MINIMUM = 0x40
PCLN_MAGIC = bytes.fromhex("f1ffffff00000108")
PCLN_HEADER_BYTES = 72
CORE_MAGIC = b"\x7fELF\x02"
PT_LOAD = 1
GO_BUILDINFO_MAGIC = b"\xff Go buildinf:"
GO_BUILDINFO_FLAG_INLINE = 2
UVARINT_MAX_BYTES = 10
FRAME_LIMIT = 12
FRAME_WINDOW = 65536
FRAME_ALIGNMENT = 8
EXPECTED_INSTRUCTION = bytes.fromhex("8406")
INSTRUCTION_SOURCE = (
    "Same-hash ELF: core omits file-backed instruction mapping; "
    "not an independent core-byte comparison"
)
ORDINARY_GDB_BACKTRACE = "INCOMPLETE: stripped ELF; frame0 and zero frame only"
FRAME_CHAIN_LIMIT = (
    "Manual frame-pointer candidates; no full Go goroutine unwind or "
    "causal attribution."
)
SIGINFO = "GDB NT_SIGINFO: si_signo=11 si_code=1 si_addr=0"
INSTRUCTION = "test %al,(%rsi)"
RSI = 0


@dataclass(frozen=True)
class Section:
    """One decoded 64-bit ELF section header."""

    name_offset: int
    type: int
    flags: int
    address: int
    offset: int
    size: int
    link: int
    info: int
    align: int
    entry_size: int


@dataclass(frozen=True)
class Segment:
    """One decoded 64-bit ELF program header."""

    type: int
    flags: int
    offset: int
    address: int
    physical: int
    file_size: int
    memory_size: int
    align: int


@dataclass(frozen=True)
class FunctionTable:
    """The decoded Go ``pclntab`` header and function table of one ELF."""

    data: bytes
    pcln: int
    functab: int
    text_start: int
    func_name_offset: int
    entries: tuple[tuple[int, int], ...]
    keys: tuple[int, ...]


def _bytes(value: object, name: str) -> bytes:
    if type(value) is not bytes or not value:
        raise ValueError(f"{name}: not a non-empty bytes value")
    return value


def _integer(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name}: not a non-negative integer")
    return value


def _positive(value: object, name: str) -> int:
    number = _integer(value, name)
    if number == 0:
        raise ValueError(f"{name}: not positive")
    return number


def _section(value: object) -> Section:
    if not isinstance(value, Section):
        raise ValueError("section: not a Section")
    return value


def _text(value: object, name: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{name}: not a non-empty string")
    return value


def sections(data: object) -> dict[str, Section]:
    """Section headers by name, as the source builds ``S``.

    Reads ``e_shoff`` at 0x28 and ``e_shentsize``, ``e_shnum``, ``e_shstrndx``
    as three half words at 0x3a, decodes every header with
    ``<IIQQQQIIQQ`` and resolves each name in the string table.
    """
    raw = _bytes(data, "data")
    if len(raw) < ELF64_HEADER_MINIMUM:
        raise ValueError("data: shorter than the ELF64 header")
    shoff = struct.unpack_from("<Q", raw, 0x28)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", raw, 0x3A)
    if shentsize < SECTION_HEADER.size or shnum == 0:
        raise ValueError("data: malformed section header geometry")
    headers: list[Section] = []
    for index in range(shnum):
        try:
            fields = SECTION_HEADER.unpack_from(raw, shoff + index * shentsize)
        except struct.error as error:
            raise ValueError(f"data: section header {index} out of range") from error
        headers.append(Section(*fields))
    if shstrndx >= len(headers):
        raise ValueError("data: string table index out of range")
    string_table = headers[shstrndx].offset
    names: dict[str, Section] = {}
    for header in headers:
        start = string_table + header.name_offset
        if start >= len(raw):
            raise ValueError("data: section name out of range")
        end = raw.find(b"\0", start)
        if end < 0:
            raise ValueError("data: unterminated section name")
        name = raw[start:end].decode("utf-8")
        if name in names:
            raise ValueError(f"data: duplicate section name {name!r}")
        names[name] = header
    return names


def segments(data: object) -> tuple[Segment, ...]:
    """Program headers, with ``e_phoff`` at 0x20 and the geometry at 0x36."""
    raw = _bytes(data, "data")
    if len(raw) < ELF64_HEADER_MINIMUM:
        raise ValueError("data: shorter than the ELF64 header")
    phoff = struct.unpack_from("<Q", raw, 0x20)[0]
    phentsize, phnum = struct.unpack_from("<HH", raw, 0x36)
    if phentsize < PROGRAM_HEADER.size:
        raise ValueError("data: malformed program header geometry")
    decoded: list[Segment] = []
    for index in range(phnum):
        try:
            fields = PROGRAM_HEADER.unpack_from(raw, phoff + index * phentsize)
        except struct.error as error:
            raise ValueError(f"data: program header {index} out of range") from error
        decoded.append(Segment(*fields))
    return tuple(decoded)


def pclntab_pointer(data: object, relro: object) -> int:
    """The unique 8-aligned magic word in ``.data.rel.ro``.

    The source scans ``range(relro.offset, relro.offset + relro.size - 72, 8)``
    and asserts exactly one candidate.
    """
    raw = _bytes(data, "data")
    header = _section(relro)
    candidates = [
        position
        for position in range(header.offset, header.offset + header.size - PCLN_HEADER_BYTES, 8)
        if raw[position : position + 8] == PCLN_MAGIC
    ]
    if len(candidates) != 1:
        raise ValueError(f"data: {len(candidates)} pclntab candidates, expected one")
    return candidates[0]


def function_table(data: object, pcln: object) -> FunctionTable:
    """Decode the ``pcHeader`` and the ``functab`` of the Go runtime.

    Eight quad words from ``pcln + 8`` give ``nfunc``, ``nfiles``,
    ``textStart``, ``funcnameOffset``, ``cuOffset``, ``filetabOffset``,
    ``pctabOffset`` and ``pclnOffset``; the ``nfunc + 1`` ``<II`` entries at
    ``pcln + pclnOffset`` must have non-decreasing keys.
    """
    raw = _bytes(data, "data")
    at = _integer(pcln, "pcln")
    try:
        (
            nfunc,
            _nfiles,
            text_start,
            func_name_offset,
            _cuoffset,
            _filetab,
            _pctab,
            pcln_offset,
        ) = EIGHT_WORDS.unpack_from(raw, at + 8)
    except struct.error as error:
        raise ValueError("data: pcHeader out of range") from error
    if nfunc == 0:
        raise ValueError("data: empty function table")
    table = at + pcln_offset
    if table + FUNCTAB_ENTRY.size * (nfunc + 1) > len(raw):
        raise ValueError("data: functab out of range")
    entries: list[tuple[int, int]] = []
    for index in range(nfunc + 1):
        entry = FUNCTAB_ENTRY.unpack_from(raw, table + FUNCTAB_ENTRY.size * index)
        entries.append((entry[0], entry[1]))
    keys = tuple(entry[0] for entry in entries)
    if list(keys) != sorted(keys):
        raise ValueError("data: function table keys are not sorted")
    return FunctionTable(
        data=raw,
        pcln=at,
        functab=table,
        text_start=text_start,
        func_name_offset=func_name_offset,
        entries=tuple(entries),
        keys=keys,
    )


def symbol(table: object, address: object) -> dict[str, str] | None:
    """The source ``symbol(address)``: address, name and offset from the entry.

    ``None`` outside ``textStart + keys[0] <= address < textStart + keys[-1]``;
    the name is read at ``pcln + funcnameOffset + nameoff`` and the offset is
    ``hex(offset - entries[i][0])``.
    """
    if not isinstance(table, FunctionTable):
        raise ValueError("table: not a FunctionTable")
    target = _integer(address, "address")
    offset = target - table.text_start
    if not table.keys[0] <= offset < table.keys[-1]:
        return None
    index = bisect.bisect_right(table.keys, offset) - 1
    function_offset = table.functab + table.entries[index][1]
    try:
        name_offset = SIGNED_WORD.unpack_from(table.data, function_offset + 4)[0]
    except struct.error as error:
        raise ValueError("data: function entry out of range") from error
    start = table.pcln + table.func_name_offset + name_offset
    if start < 0 or start >= len(table.data):
        raise ValueError("data: function name out of range")
    end = table.data.find(b"\0", start)
    if end < 0:
        raise ValueError("data: unterminated function name")
    return {
        "address": hex(target),
        "name": table.data[start:end].decode("utf-8"),
        "offset": hex(offset - table.entries[index][0]),
    }


def memory_reader(core: object) -> Callable[[int, int], bytes]:
    """The source ``read(address, size)`` over the core program headers.

    Exactly one ``PT_LOAD`` segment must contain the whole range, file size
    included; the returned bytes start at ``segment.offset + address -
    segment.address``.
    """
    raw = _bytes(core, "core")
    if raw[: len(CORE_MAGIC)] != CORE_MAGIC:
        raise ValueError("core: not an ELF64 image")
    headers = segments(raw)

    def read(address: object, size: object) -> bytes:
        start = _integer(address, "address")
        length = _integer(size, "size")
        matches = [
            header
            for header in headers
            if header.type == PT_LOAD
            and header.address <= start
            and start + length <= header.address + header.file_size
        ]
        if len(matches) != 1:
            raise ValueError(
                f"address {hex(start)} size {length}: {len(matches)} segments, expected one"
            )
        header = matches[0]
        begin = header.offset + start - header.address
        return raw[begin : begin + length]

    return read


def file_offset(headers: Sequence[Segment], address: object) -> int:
    """File position of a virtual address, as the source matches it for ``pc``."""
    target = _integer(address, "address")
    if isinstance(headers, (str, bytes)) or not isinstance(headers, Sequence):
        raise ValueError("headers: not a sequence of segments")
    decoded: list[Segment] = []
    for header in headers:
        if not isinstance(header, Segment):
            raise ValueError("headers: an element is not a Segment")
        decoded.append(header)
    matches = [
        header
        for header in decoded
        if header.type == PT_LOAD and header.address <= target < header.address + header.file_size
    ]
    if len(matches) != 1:
        raise ValueError(f"address {hex(target)}: {len(matches)} segments, expected one")
    header = matches[0]
    return header.offset + target - header.address


def frame_chain(
    read: object,
    frame_pointer: object,
    symbolize: object,
    limit: object = FRAME_LIMIT,
) -> list[dict[str, Any]]:
    """The frame-pointer walk of the source, with its break condition.

    Stops after a frame whose next pointer is not ``fp < next < fp + 65536``
    with a multiple of 8, or when ``limit`` frames are reached.
    """
    if not callable(read):
        raise ValueError("read: not callable")
    if not callable(symbolize):
        raise ValueError("symbolize: not callable")
    current = _integer(frame_pointer, "frame_pointer")
    maximum = _positive(limit, "limit")
    frames: list[dict[str, Any]] = []
    for _ in range(maximum):
        block = read(current, TWO_WORDS.size)
        if type(block) is not bytes or len(block) != TWO_WORDS.size:
            raise ValueError("read: not 16 bytes")
        next_pointer, return_address = TWO_WORDS.unpack(block)
        frames.append(
            {
                "frame_pointer": hex(current),
                "next_frame_pointer": hex(next_pointer),
                "return_address": hex(return_address),
                "symbol": symbolize(return_address),
            }
        )
        if not (
            current < next_pointer < current + FRAME_WINDOW
            and next_pointer % FRAME_ALIGNMENT == 0
        ):
            break
        current = next_pointer
    return frames


def uvarint(data: object, offset: object) -> tuple[int, int]:
    """The source ``uvarint``: value and next position, ten bytes at most."""
    raw = _bytes(data, "data")
    at = _integer(offset, "offset")
    value = 0
    for index in range(UVARINT_MAX_BYTES):
        if at + index >= len(raw):
            raise ValueError("data: uvarint out of range")
        byte = raw[at + index]
        value |= (byte & 127) << (7 * index)
        if byte < 128:
            return value, at + index + 1
    raise ValueError("data: uvarint overflow")


def go_build_version(data: object, buildinfo: object) -> str:
    """The Go version from the inline build info of ``.go.buildinfo``.

    The source asserts the magic ``\\xff Go buildinf:``, the inline flag
    ``b[bo+15] & 2`` and reads a uvarint length at ``bo + 32``.
    """
    raw = _bytes(data, "data")
    header = _section(buildinfo)
    start = header.offset
    if len(raw) < start + 16:
        raise ValueError("data: build info out of range")
    if raw[start : start + len(GO_BUILDINFO_MAGIC)] != GO_BUILDINFO_MAGIC:
        raise ValueError("data: build info magic differs")
    if not raw[start + 15] & GO_BUILDINFO_FLAG_INLINE:
        raise ValueError("data: build info is not inline")
    length, position = uvarint(raw, start + 32)
    end = position + length
    if end > len(raw):
        raise ValueError("data: Go version out of range")
    return raw[position:end].decode("utf-8")


def symbolization_document(
    *,
    table: object,
    read: object,
    pc: object,
    load_base: object,
    frame_pointer: object,
    go_version: object,
    m_pointer: object,
    p_field_offset: object,
    mcache0_global_address: object,
    instruction: object = INSTRUCTION,
    siginfo: object = SIGINFO,
) -> dict[str, Any]:
    """The source ``result`` document, from the observed values.

    Every field is the one the source writes: the fault symbol at
    ``pc - base``, the instruction bytes checked at the file position of
    ``pc - base``, the frame chain symbolized at ``return - base - 1``, and
    the two memory reads at the fault.
    """
    if not isinstance(table, FunctionTable):
        raise ValueError("table: not a FunctionTable")
    if not callable(read):
        raise ValueError("read: not callable")
    program_counter = _integer(pc, "pc")
    base = _integer(load_base, "load_base")
    pointer = _integer(frame_pointer, "frame_pointer")
    version = _text(go_version, "go_version")
    memory_pointer = _integer(m_pointer, "m_pointer")
    field_offset = _integer(p_field_offset, "p_field_offset")
    cache_address = _integer(mcache0_global_address, "mcache0_global_address")
    instruction_text = _text(instruction, "instruction")
    siginfo_text = _text(siginfo, "siginfo")
    position = file_offset(segments(table.data), program_counter - base)
    observed = table.data[position : position + len(EXPECTED_INSTRUCTION)]
    if observed != EXPECTED_INSTRUCTION:
        raise ValueError("data: instruction bytes differ")
    block = read(memory_pointer + field_offset, 8)
    if type(block) is not bytes or len(block) != 8:
        raise ValueError("read: not 8 bytes")
    p_pointer = struct.unpack("<Q", block)[0]
    cache = read(cache_address, 8)
    if type(cache) is not bytes or len(cache) != 8:
        raise ValueError("read: not 8 bytes")
    return {
        "status": "DIAGNOSTIC_NONQUALIFYING",
        "go_build_version": version,
        "pc": hex(program_counter),
        "load_base": hex(base),
        "fault": symbol(table, program_counter - base),
        "instruction_bytes": observed.hex(" "),
        "instruction_source": INSTRUCTION_SOURCE,
        "instruction": instruction_text,
        "rsi": RSI,
        "siginfo": siginfo_text,
        "frame_pointer_chain": frame_chain(
            read, pointer, lambda address: symbol(table, address - base - 1)
        ),
        "pclntab_file_offset": hex(table.pcln),
        "memory_at_fault": {
            "m_pointer": hex(memory_pointer),
            "p_field_offset": hex(field_offset),
            "p_pointer": hex(p_pointer),
            "mcache0_global_address": hex(cache_address),
            "mcache0_value": hex(struct.unpack("<Q", cache)[0]),
        },
        "ordinary_gdb_backtrace": ORDINARY_GDB_BACKTRACE,
        "frame_chain_limit": FRAME_CHAIN_LIMIT,
    }


PIN_BASELINE = "0f38a88"
PIN_CANDIDATE_OLD = "a0ee43d4e502f3589cd857cfec4238eab13fe8e7"
PIN_CANDIDATE_NEW = "beab1b4cc16d0678ce5554fcebd6495b328f5342"
PIN_PART_MARKER = "  conditional-infrastructure-0049-part:"
PIN_CANDIDATE_PATH = ".ocor/candidate-0049"
PIN_PART_JOB = "conditional-infrastructure-0049-part"
PIN_FULL_JOB = "conditional-infrastructure-0049"
PIN_PARTS = (1, 2, 3, 4, 5)
PIN_REPLACEMENTS = (
    (PIN_CANDIDATE_OLD, PIN_CANDIDATE_NEW),
    ("matrix.part }}/4", "matrix.part }}/5"),
    ("part: [1, 2, 3, 4]", "part: [1, 2, 3, 4, 5]"),
    ("--shard-count 4", "--shard-count 5"),
)
PIN_PERMITTED_CHANGES = (
    "0049 pin a0ee43d -> beab1b4",
    "0049 deterministic parts 4 ->5",
)
PIN_UNCHANGED = (
    "harness",
    "part/fulls timer and thresholds",
    "exact-union gate",
    "all other jobs and workflow steps",
    "readiness",
    "runtime/tests",
    "kind observer",
)
PIN_HARNESS_PATHS = (
    "scripts/run_qualifying_campaign.py",
    "scripts/observe_kind_teardown.py",
    "scripts/bootstrap_ci_environment.py",
)


def _mapping(value: object, name: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping) or not all(type(key) is str for key in value):
        raise ValueError(f"{name}: not a string-keyed mapping")
    return value


def pin_rebalance_expected(old: object) -> str:
    text = _text(old, "old workflow")
    parts = text.split(PIN_PART_MARKER, 1)
    if len(parts) != 2:
        raise ValueError("old workflow: marker missing")
    pre, suffix = parts
    for before, after in PIN_REPLACEMENTS:
        suffix = suffix.replace(before, after)
    return pre + PIN_PART_MARKER + suffix


def _pin_jobs(value: object, name: str) -> Mapping[str, object]:
    jobs = _mapping(value, name)
    for key in (PIN_PART_JOB, PIN_FULL_JOB):
        if key not in jobs:
            raise ValueError(f"{name}: {key} missing")
    return jobs


def check_pin_rebalance_jobs(jobs: object, old_jobs: object) -> None:
    current = _pin_jobs(jobs, "jobs")
    previous = _pin_jobs(old_jobs, "old jobs")
    part = _mapping(current[PIN_PART_JOB], PIN_PART_JOB)
    strategy = _mapping(part.get("strategy"), "strategy")
    matrix = _mapping(strategy.get("matrix"), "matrix")
    parts = matrix.get("part")
    if (
        type(parts) is not list
        or any(type(number) is not int for number in parts)
        or tuple(parts) != PIN_PARTS
    ):
        raise ValueError("matrix part: not [1, 2, 3, 4, 5]")
    for key in (PIN_PART_JOB, PIN_FULL_JOB):
        job = _mapping(current[key], key)
        steps = job.get("steps")
        if type(steps) is not list:
            raise ValueError(f"{key}: steps is not a list")
        for raw in steps:
            step = _mapping(raw, f"{key} step")
            observed_with = step.get("with", {})
            with_ = _mapping({} if observed_with is None else observed_with, f"{key} with")
            if (
                with_.get("path") == PIN_CANDIDATE_PATH
                and with_.get("ref") != PIN_CANDIDATE_NEW
            ):
                raise ValueError(f"{key}: candidate ref is not the new pin")
            run = step.get("run", "")
            if type(run) is not str:
                raise ValueError(f"{key}: run is not a string")
            if "--shard-count" in run and "--shard-count 5" not in run:
                raise ValueError(f"{key}: shard count is not five")
    old_part = _mapping(previous[PIN_PART_JOB], f"old {PIN_PART_JOB}")
    timeout = part.get("timeout-minutes")
    old_timeout = old_part.get("timeout-minutes")
    if (
        type(timeout) is not int
        or type(old_timeout) is not int
        or timeout != old_timeout
    ):
        raise ValueError("timeout: changed or not an integer")


def pin_rebalance_document(
    old: object, current: object, jobs: object, old_jobs: object
) -> dict[str, object]:
    previous = _text(old, "old workflow")
    present = _text(current, "current workflow")
    if present != pin_rebalance_expected(previous):
        raise ValueError(
            "only candidate pin and deterministic N=5 assignment may change"
        )
    check_pin_rebalance_jobs(jobs, old_jobs)
    return {
        "baseline": PIN_BASELINE,
        "permitted_changes": list(PIN_PERMITTED_CHANGES),
        "status": "PASS",
        "unchanged": list(PIN_UNCHANGED),
        "workflow_sha256": hashlib.sha256(present.encode()).hexdigest(),
    }


def check_pin_harness(baseline: object, head: object) -> None:
    before = _mapping(baseline, "baseline harness")
    after = _mapping(head, "head harness")
    for path in PIN_HARNESS_PATHS:
        original = before.get(path)
        current = after.get(path)
        if type(original) is not bytes or type(current) is not bytes:
            raise ValueError(f"harness: {path}: not bytes")
        if original != current:
            raise ValueError(f"harness: {path}: changed")


RUN_RECORD_FIELDS = frozenset(
    {"command", "label", "exit_code", "duration_seconds", "raw_sha256"}
)
HEXADECIMAL = frozenset("0123456789abcdef")


def _seconds(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: not a number")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{name}: not a finite non-negative number")
    return number


def _command(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError("command: not a non-empty sequence")
    if any(type(item) is not str for item in value):
        raise ValueError("command: not a sequence of strings")
    return list(value)


def _log(value: object) -> bytes:
    if type(value) is not bytes:
        raise ValueError("log: not bytes")
    return value


def _run_entry(value: object) -> dict[str, object]:
    record = _mapping(value, "record")
    if set(record) != RUN_RECORD_FIELDS:
        raise ValueError("record: unexpected fields")
    digest = _text(record["raw_sha256"], "raw sha256")
    if len(digest) != 64 or any(char not in HEXADECIMAL for char in digest):
        raise ValueError("raw sha256: not 64 lowercase hexadecimal characters")
    return {
        "command": _command(record["command"]),
        "label": _text(record["label"], "label"),
        "exit_code": _integer(record["exit_code"], "exit code"),
        "duration_seconds": _seconds(record["duration_seconds"], "duration seconds"),
        "raw_sha256": digest,
    }


def _json_document(payload: object, *, sort_keys: bool) -> str:
    try:
        text = json.dumps(payload, indent=2, sort_keys=sort_keys, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"document: not canonical JSON: {exc}") from exc
    return text + "\n"


def run_record(
    label: object,
    command: object,
    exit_code: object,
    duration_seconds: object,
    log: object,
) -> dict[str, object]:
    name = _text(label, "label")
    argv = _command(command)
    code = _integer(exit_code, "exit code")
    duration = _seconds(duration_seconds, "duration seconds")
    digest = hashlib.sha256(_log(log)).hexdigest()
    return {
        "command": argv,
        "label": name,
        "exit_code": code,
        "duration_seconds": duration,
        "raw_sha256": digest,
    }


def run_error(record: object) -> str | None:
    entry = _run_entry(record)
    label = _text(entry["label"], "label")
    code = _integer(entry["exit_code"], "exit code")
    return None if code == 0 else label + " failed"


def run_document(records: object) -> str:
    if not isinstance(records, (list, tuple)):
        raise ValueError("records: not a list")
    return _json_document([_run_entry(item) for item in records], sort_keys=True)


def progress_document(stage: object, started_at: object) -> str:
    return _json_document(
        {
            "stage": _text(stage, "stage"),
            "started_at": _seconds(started_at, "started at"),
        },
        sort_keys=False,
    )


def finished_document(finished_at: object) -> str:
    return _json_document(
        {
            "stage": "FINISHED_PHASE2",
            "finished_at": _seconds(finished_at, "finished at"),
        },
        sort_keys=False,
    )


def completion_document(error: object = None) -> str:
    if error is None:
        payload: dict[str, object] = {"status": "PASS"}
    elif isinstance(error, BaseException):
        payload = {"status": "FAIL", "error": str(error)}
    else:
        raise ValueError("error: not an exception")
    return _json_document(payload, sort_keys=False)
