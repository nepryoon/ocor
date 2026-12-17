"""Oracles for the per-lane memory sampler of REM-0056.

Row 161 of the OCOR-DEV-REM-0075 inventory, ``rem-0056/iter2/memsample.sh``,
and row 162, ``rem-0056/iter2/ratelimit.py``. The ``awk`` and ``cut``
expressions of the first source and the JSON line of the second are
transcribed in the oracles below; nothing outside the standard library is
imported.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0056.py"

MEMINFO = "MemTotal:       32500000 kB\nMemFree:         1000000 kB\nMemAvailable:   12345678 kB\n"
LOADAVG = "0.08 0.03 0.01 1/234 5678\n"
STAT = "anon 1048576\nfile 2097152\nshmem 4096\n"


def _source_meminfo(text: str) -> int:
    """``awk '/MemAvailable/{print $2}'`` over the text, then one integer."""
    printed = [line.split()[1] for line in text.splitlines() if "MemAvailable" in line]
    assert len(printed) == 1
    return int(printed[0])


def _source_load(text: str) -> str:
    """``cut -d' ' -f1``."""
    return text.split(" ")[0]


def _source_stat(text: str, key: str) -> int | None:
    """``awk '$1==key{print $2}'``; absent key prints nothing."""
    printed = [
        line.split()[1] for line in text.splitlines() if line.split()[:1] == [key]
    ]
    assert len(printed) <= 1
    return int(printed[0]) if printed else None


def _capture(text: str | None) -> str:
    """A command substitution: ``None`` is empty and one trailing newline goes."""
    if not text:
        return ""
    return text[:-1] if text.endswith("\n") else text


def _source_line(epoch: int, meminfo: str, loadavg: str, lanes: list[tuple[Any, ...]]) -> str:
    """The body of the sampling loop, transcribed."""
    lanes_text = ""
    for name, current, peak, stat in lanes:
        stat_text = _capture(stat)
        anon = _source_stat(stat_text, "anon") if stat_text else None
        shmem = _source_stat(stat_text, "shmem") if stat_text else None
        lanes_text += (
            f" {name}:{_capture(current)}:{_capture(peak)}"
            f":{'' if anon is None else anon}:{'' if shmem is None else shmem}"
        )
    return f"{epoch} {_source_meminfo(meminfo)} {_source_load(loadavg)}{lanes_text}"


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0056", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_mem_available_is_the_second_field_of_the_awk_line(tools: Any) -> None:
    assert tools.mem_available_kb(MEMINFO) == _source_meminfo(MEMINFO)
    assert tools.mem_available_kb("MemAvailable: 0 kB\n") == 0


def test_load_is_the_first_field_kept_literally(tools: Any) -> None:
    assert tools.load_one_minute(LOADAVG) == _source_load(LOADAVG)
    assert tools.load_one_minute("0.080 0.030 0.010 1/234 5678\n") == "0.080"
    assert tools.load_one_minute("12.5 0 0") == "12.5"


def test_memory_stat_reads_the_two_keys_like_awk(tools: Any) -> None:
    for key in ("anon", "shmem", "file", "missing"):
        assert tools.memory_stat_value(STAT, key) == _source_stat(STAT, key)


def test_lane_name_removes_every_slash(tools: Any) -> None:
    assert tools.lane_name("/ocor-poc-lane-1") == "ocor-poc-lane-1"
    assert tools.lane_name("//a/b//") == "ab"
    with pytest.raises(ValueError):
        tools.lane_name("///")


def test_lane_segment_is_the_source_segment(tools: Any) -> None:
    segment = tools.lane_segment("lane-1", "1048576\n", "2097152\n", STAT)
    assert segment == "lane-1:1048576:2097152:1048576:4096"
    assert tools.lane_segment("lane-2", None, None, None) == "lane-2::::"


def test_sample_line_is_the_source_line_with_two_lanes(tools: Any) -> None:
    lanes = [
        ("lane-1", "1048576\n", "2097152\n", STAT),
        ("lane-2", "7\n", None, "anon 3\n"),
    ]
    line = tools.sample_line(1700000000, MEMINFO, LOADAVG, lanes)
    assert line == _source_line(1700000000, MEMINFO, LOADAVG, lanes)
    assert line == (
        "1700000000 12345678 0.08 lane-1:1048576:2097152:1048576:4096"
        " lane-2:7::3:"
    )
    assert tools.sample_line(0, MEMINFO, LOADAVG, []) == "0 12345678 0.08"


@pytest.mark.parametrize(
    "meminfo",
    [
        "",
        "MemTotal: 1 kB\n",
        "MemAvailable: 1 kB\nMemAvailable: 2 kB\n",
        "MemAvailable: \n",
        "MemAvailable: x kB\n",
        "MemAvailable: -1 kB\n",
        "MemAvailable: 1.5 kB\n",
        None,
        3,
        b"MemAvailable: 1 kB\n",
    ],
)
def test_mem_available_refuses_absent_ambiguous_or_malformed(
    tools: Any, meminfo: Any
) -> None:
    with pytest.raises(ValueError):
        tools.mem_available_kb(meminfo)


@pytest.mark.parametrize(
    "loadavg",
    ["", " 0.08 0.03", "nan 0 0", "inf 0 0", "-1 0 0", "x 0 0", "1e 0 0", None, 1],
)
def test_load_refuses_malformed_or_non_finite(tools: Any, loadavg: Any) -> None:
    with pytest.raises(ValueError):
        tools.load_one_minute(loadavg)


@pytest.mark.parametrize(
    ("stat", "key"),
    [
        ("anon 1\nanon 2\n", "anon"),
        ("anon x\n", "anon"),
        ("anon -1\n", "anon"),
        (STAT, ""),
        (STAT, "a b"),
        (STAT, None),
        (STAT, True),
        (b"anon 1\n", "anon"),
        (7, "anon"),
    ],
)
def test_memory_stat_refuses_malformed(tools: Any, stat: Any, key: Any) -> None:
    with pytest.raises(ValueError):
        tools.memory_stat_value(stat, key)


@pytest.mark.parametrize("name", [None, 3, True, "", "a:b", "a b", "a\tb"])
def test_lane_name_refuses_malformed(tools: Any, name: Any) -> None:
    with pytest.raises(ValueError):
        tools.lane_name(name)


@pytest.mark.parametrize(
    ("current", "peak", "stat"),
    [
        ("x", None, None),
        ("-1", None, None),
        ("1.5", None, None),
        (True, None, None),
        (None, False, None),
        (None, None, "anon x\n"),
    ],
)
def test_lane_segment_refuses_malformed_fields(
    tools: Any, current: Any, peak: Any, stat: Any
) -> None:
    with pytest.raises(ValueError):
        tools.lane_segment("lane", current, peak, stat)


@pytest.mark.parametrize("epoch", [None, True, -1, 1.0, "1"])
def test_sample_line_refuses_a_malformed_epoch(tools: Any, epoch: Any) -> None:
    with pytest.raises(ValueError):
        tools.sample_line(epoch, MEMINFO, LOADAVG, [])


@pytest.mark.parametrize(
    "lanes",
    [
        "lane",
        b"lane",
        None,
        {"lane": 1},
        [("lane", None, None)],
        [("lane", None, None, None, None)],
        [["lane", None, None, None]],
        [("lane", "x", None, None)],
    ],
)
def test_sample_line_refuses_malformed_lanes(tools: Any, lanes: Any) -> None:
    with pytest.raises(ValueError):
        tools.sample_line(1, MEMINFO, LOADAVG, lanes)


def test_sample_line_is_deterministic_and_does_not_mutate(tools: Any) -> None:
    lanes = [("lane-1", "1\n", "2\n", STAT)]
    first = tools.sample_line(5, MEMINFO, LOADAVG, lanes)
    second = tools.sample_line(5, MEMINFO, LOADAVG, lanes)
    assert first == second
    assert lanes == [("lane-1", "1\n", "2\n", STAT)]
    assert Decimal("0.08") == Decimal(_source_load(LOADAVG))


AT = datetime(2026, 11, 7, 10, 11, 34, 215950, tzinfo=UTC)


def _source_ratelimit(at: datetime, code: int, headers: dict[str, str]) -> str:
    """The print of the source, with the clock given and the headers as HTTP."""

    def get(name: str) -> str | None:
        matched = [value for key, value in headers.items() if key.lower() == name]
        assert len(matched) <= 1
        return matched[0] if matched else None

    return json.dumps(
        {
            "at": at.isoformat(),
            "http": code,
            "limit": get("ratelimit-limit"),
            "remaining": get("ratelimit-remaining"),
        },
        sort_keys=True,
    )


def test_rate_limit_observation_is_the_source_json_line(tools: Any) -> None:
    headers = {"RateLimit-Limit": "100;w=3600", "ratelimit-remaining": "43;w=3600"}
    assert tools.rate_limit_observation(AT, 200, headers) == _source_ratelimit(
        AT, 200, headers
    )
    assert tools.rate_limit_observation(AT, 200, headers) == (
        '{"at": "2026-11-07T10:11:34.215950+00:00", "http": 200, '
        '"limit": "100;w=3600", "remaining": "43;w=3600"}'
    )
    throttled = {"ratelimit-limit": "100;w=3600", "ratelimit-remaining": "0;w=3600"}
    assert tools.rate_limit_observation(AT, 429, throttled) == _source_ratelimit(
        AT, 429, throttled
    )


def test_missing_headers_are_null_as_get_returns_them(tools: Any) -> None:
    line = tools.rate_limit_observation(AT, 200, {})
    assert line == _source_ratelimit(AT, 200, {})
    assert json.loads(line) == {
        "at": "2026-11-07T10:11:34.215950+00:00",
        "http": 200,
        "limit": None,
        "remaining": None,
    }


def test_the_time_is_rendered_by_isoformat_and_the_header_text_is_verbatim(
    tools: Any,
) -> None:
    at = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(hours=2)))
    headers = {"ratelimit-limit": "0100;w=3600", "ratelimit-remaining": "0;w=60"}
    line = tools.rate_limit_observation(at, 200, headers)
    assert line == _source_ratelimit(at, 200, headers)
    assert json.loads(line)["limit"] == "0100;w=3600"


def test_rate_limit_window_is_the_two_fields(tools: Any) -> None:
    assert tools.rate_limit_window("100;w=3600") == (100, 3600)
    assert tools.rate_limit_window("0;w=0") == (0, 0)
    with pytest.raises(ValueError):
        tools.rate_limit_window("100")


@pytest.mark.parametrize(
    "at",
    [
        None,
        "2026-11-07T10:11:34+00:00",
        datetime(2026, 11, 7, 10, 11, 34),
        1700000000,
        True,
    ],
)
def test_rate_limit_observation_refuses_a_malformed_time(
    tools: Any, at: Any
) -> None:
    with pytest.raises(ValueError):
        tools.rate_limit_observation(at, 200, {})


@pytest.mark.parametrize("http", [None, True, 99, 600, "200", 200.0])
def test_rate_limit_observation_refuses_a_malformed_status(
    tools: Any, http: Any
) -> None:
    with pytest.raises(ValueError):
        tools.rate_limit_observation(AT, http, {})


@pytest.mark.parametrize(
    "headers",
    [
        None,
        [],
        "ratelimit-limit: 100;w=3600",
        {1: "100;w=3600"},
        {"ratelimit-limit": None},
        {"ratelimit-limit": 100},
        {"ratelimit-limit": ""},
        {"ratelimit-limit": "100"},
        {"ratelimit-limit": "100;w="},
        {"ratelimit-limit": ";w=3600"},
        {"ratelimit-limit": "x;w=3600"},
        {"ratelimit-limit": "100;w=x"},
        {"ratelimit-limit": "100;w=-1"},
        {"ratelimit-limit": "100;w=1;w=2"},
        {"ratelimit-remaining": "nan;w=3600"},
        {"ratelimit-limit": "100;w=3600", "RateLimit-Limit": "100;w=3600"},
        {"ratelimit-limit": " 100;w=3600"},
    ],
)
def test_rate_limit_observation_refuses_malformed_headers(
    tools: Any, headers: Any
) -> None:
    with pytest.raises(ValueError):
        tools.rate_limit_observation(AT, 200, headers)


def test_rate_limit_observation_is_deterministic_and_does_not_mutate(
    tools: Any,
) -> None:
    headers = {"ratelimit-limit": "100;w=3600"}
    first = tools.rate_limit_observation(AT, 200, headers)
    second = tools.rate_limit_observation(AT, 200, headers)
    assert first == second
    assert headers == {"ratelimit-limit": "100;w=3600"}
