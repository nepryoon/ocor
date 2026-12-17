"""Pure observations of the per-lane memory sampler of REM-0056.

Ported from row 161 of the OCOR-DEV-REM-0075 inventory,
``rem-0056/iter2/memsample.sh``, SHA-256
``3ce411df9bd9984be5a759ae8e2676a019de28ef10001bfdff60feb807f994a3``. The
source samples every five seconds until a stop file exists::

    while [ ! -e "$STOP" ]; do
      t=$(date +%s); m=$(awk '/MemAvailable/{print $2}' /proc/meminfo); l=$(cut -d' ' -f1 /proc/loadavg)
      lanes=""
      for c in $(docker ps -q --filter label=org.ocor.local-lane 2>/dev/null); do
        n=$(docker inspect -f '{{.Name}}' $c | tr -d /); id=$(docker inspect -f '{{.Id}}' $c)
        f=/sys/fs/cgroup/system.slice/docker-$id.scope
        cur=$(cat $f/memory.current 2>/dev/null); pk=$(cat $f/memory.peak 2>/dev/null)
        an=$(awk '$1=="anon"{print $2}' $f/memory.stat 2>/dev/null); sh=$(awk '$1=="shmem"{print $2}' $f/memory.stat 2>/dev/null)
        lanes="$lanes $n:$cur:$pk:$an:$sh"
      done
      echo "$t $m $l$lanes" >> "$OUT"
      sleep 5
    done

Only the transformation from already read texts to the sampled line is
transferred. The caller reads ``/proc/meminfo``, ``/proc/loadavg``, the cgroup
files and the lane names; this module reads no file, runs no process, waits for
nothing and takes no Docker. Where the shell silently writes an empty field for
an unreadable file, the caller passes ``None``; malformed content is refused
with ``ValueError`` instead of being copied into the line.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal, InvalidOperation


def _text(value: object, name: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{name}: not a non-empty string")
    return value


def _command_output(value: object, name: str) -> str:
    """The text a command substitution captures: ``None`` reads as empty.

    A single trailing newline is stripped, as the shell does.
    """
    if value is None:
        return ""
    text = _text(value, name)
    return text[:-1] if text.endswith("\n") else text


def _digits(value: object, name: str) -> int | None:
    text = _command_output(value, name)
    if text == "":
        return None
    if not text.isascii() or not text.isdigit():
        raise ValueError(f"{name}: not an ASCII decimal integer")
    return int(text, 10)


def _label(value: object) -> str:
    text = _text(value, "name")
    if ":" in text or any(character.isspace() for character in text):
        raise ValueError("name: a colon or a space would make the segment ambiguous")
    return text


def lane_name(inspected: object) -> str:
    """The lane name the source prints: ``tr -d /`` on the inspected name."""
    text = _text(inspected, "inspected")
    name = text.replace("/", "")
    if not name:
        raise ValueError("inspected: empty after removing the slashes")
    return _label(name)


def mem_available_kb(meminfo: object) -> int:
    """Second field of the ``MemAvailable`` line, as ``awk`` prints it.

    The source would emit every matching line; the real file has exactly one,
    so more than one is refused instead of being joined.
    """
    text = _text(meminfo, "meminfo")
    found: list[str] = []
    for line in text.splitlines():
        fields = line.split()
        if "MemAvailable" in line:
            found.append(fields[1] if len(fields) > 1 else "")
    if len(found) != 1:
        raise ValueError("meminfo: expected exactly one MemAvailable line")
    value = found[0]
    if not value.isascii() or not value.isdigit():
        raise ValueError("meminfo: MemAvailable is not an ASCII decimal integer")
    return int(value, 10)


def load_one_minute(loadavg: object) -> str:
    """First space-separated field of ``/proc/loadavg``, validated.

    The source keeps the token literally with ``cut -d' ' -f1``; the token is
    returned unchanged, never reformatted, after checking that it is a finite
    non-negative decimal number.
    """
    text = _text(loadavg, "loadavg")
    token = text.split(" ")[0]
    if not token:
        raise ValueError("loadavg: empty first field")
    try:
        value = Decimal(token)
    except InvalidOperation:
        raise ValueError("loadavg: the first field is not a decimal number") from None
    if not value.is_finite() or value < 0:
        raise ValueError("loadavg: the first field is not a finite non-negative number")
    return token


def memory_stat_value(stat: object, key: object) -> int | None:
    """Second field of the ``memory.stat`` lines whose first field is ``key``.

    ``None`` when the key is absent, as the shell writes an empty field. A
    repeated key is refused: ``awk`` would print several lines.
    """
    text = _command_output(stat, "stat")
    name = _text(key, "key")
    if any(character.isspace() for character in name):
        raise ValueError("key: contains whitespace")
    found: list[str] = []
    for line in text.splitlines():
        fields = line.split()
        if fields and fields[0] == name:
            found.append(fields[1] if len(fields) > 1 else "")
    if not found:
        return None
    if len(found) != 1:
        raise ValueError("stat: the key appears more than once")
    value = found[0]
    if not value.isascii() or not value.isdigit():
        raise ValueError("stat: the value is not an ASCII decimal integer")
    return int(value, 10)


def lane_segment(
    name: object, current: object, peak: object, stat: object
) -> str:
    """The ``name:current:peak:anon:shmem`` segment of one lane."""
    label = _label(name)
    values = [
        _digits(current, "current"),
        _digits(peak, "peak"),
        memory_stat_value(stat, "anon"),
        memory_stat_value(stat, "shmem"),
    ]
    return label + ":" + ":".join("" if value is None else str(value) for value in values)


def sample_line(
    epoch: object, meminfo: object, loadavg: object, lanes: object
) -> str:
    """The line the source appends: epoch, available memory, load, lanes.

    ``lanes`` is a sequence of ``(name, memory.current, memory.peak,
    memory.stat)`` texts, or ``None`` for a file the caller could not read. No
    trailing newline: the caller appends it.
    """
    if type(epoch) is not int or epoch < 0:
        raise ValueError("epoch: not a non-negative integer")
    available = mem_available_kb(meminfo)
    load = load_one_minute(loadavg)
    if isinstance(lanes, (str, bytes)) or not isinstance(lanes, Sequence):
        raise ValueError("lanes: not a sequence")
    segments: list[str] = []
    for lane in lanes:
        if not isinstance(lane, tuple) or len(lane) != 4:
            raise ValueError("lane: not a four-element tuple")
        segments.append(lane_segment(*lane))
    return f"{epoch} {available} {load}" + "".join(
        " " + segment for segment in segments
    )
