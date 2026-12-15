"""Generate CI timing weights from verified Actions archives, without extracting files.

Metadata files are Actions artifact listings named <run_id>.json. Archives
are named <artifact_id>.zip. Only --execute writes the checked outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import lzma
import math
import re
import statistics
import struct
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import defaultdict
from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

VERSION = 1
GROUPS = {"rccad-full", "activation-full", "validation-closure", "conditional-0049"}
MAX_DEPOSIT = 2_097_152
SECOND = 1_000_000_000
REPOSITORY_ID = 1351356740
Identity = tuple[str, str]
Samples = dict[Identity, int]
Document = dict[str, Any]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(data: object) -> bytes:
    return (
        json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()


def unique(pairs: list[tuple[str, Any]]) -> Document:
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def _finite_float(token: str) -> float:
    value = float(token)
    mantissa = token.lower().partition("e")[0]
    require(math.isfinite(value), "non-finite JSON number")
    require(value != 0 or not re.search("[1-9]", mantissa), "JSON number underflow")
    return value


def document(raw: bytes) -> Document:
    data = json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique, parse_float=_finite_float
    )
    require(isinstance(data, dict), "expected a JSON object")
    # UTF-8 round trip checks escaped surrogates in both keys and values.
    json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return dict(data)


def nanoseconds(value: str) -> int:
    require(
        bool(re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,9})?", value)), "invalid JUnit time"
    )
    whole, _, fraction = value.partition(".")
    return int(whole) * SECOND + int(fraction.ljust(9, "0"))


def function_key(classname: str, name: str) -> str:
    function = name.partition("[")[0]
    require(
        bool(classname.strip() and function.strip())
        and "[" not in classname
        and "::" not in classname
        and "::" not in function
        and not classname.endswith(":")
        and not function.startswith(":"),
        "ambiguous function identity",
    )
    return f"{classname}::{function}"


def check_junit_tree(root: ET.Element, suites: int, cases: int) -> None:
    """Check optional totals and account for all structural nodes, even in metadata."""
    wrapped = root.tag == "testsuites"
    if wrapped:
        totals = dict(tests=cases, errors=0, failures=0, skipped=0)
        require(
            all(root.get(k, str(n)) == str(n) for k, n in totals.items()),
            "incorrect wrapper totals",
        )
    expected = {"testsuites": int(wrapped), "testsuite": suites, "testcase": cases}
    for node in root.iter():
        tag = node.tag.rpartition("}")[2]
        require(tag not in {"failure", "error", "skipped"}, "non-passing result")
        if tag in expected:
            expected[tag] -= 1
            if "time" in node.attrib:
                nanoseconds(node.attrib["time"])
    require(not any(expected.values()), "nested suite or case")


def observations(xml: bytes, parts: list[Document] | None = None) -> Samples:
    try:
        # Decode once. Even with str input Expat can sniff a NUL-padded
        # byte stream as UTF-16. Neither that nor a second BOM is XML here.
        text = xml.decode("utf-8-sig")
        require(
            "\x00" not in text and not text.startswith("\ufeff"),
            "invalid JUnit encoding",
        )
        declaration = re.match(r"<\?xml[ \t\r\n]+([^?]*)\?>", text)
        if declaration:
            encoding = re.search(
                r"""\bencoding\s*=\s*['"]([^'"]*)['"]""", declaration[1]
            )
            require(
                encoding is None or encoding[1].lower() == "utf-8",
                "expected UTF-8 JUnit XML",
            )
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("invalid JUnit XML") from exc
    suites = list(root) if root.tag == "testsuites" else [root]
    require(
        bool(suites) and (parts is None or len(suites) == len(parts)),
        "wrong suite count",
    )
    result: Samples = {}
    for index, suite in enumerate(suites):
        cases = suite.findall("testcase")
        require(suite.tag == "testsuite" and bool(cases), "expected a nonempty suite")
        require(
            all(
                c.tag in {"testcase", "properties", "system-out", "system-err"}
                for c in suite
            ),
            "unexpected suite child",
        )
        require(
            all(suite.get(field) == "0" for field in ("errors", "failures", "skipped")),
            "unclean totals",
        )
        require(suite.get("tests") == str(len(cases)), "incorrect test count")
        nanoseconds(suite.get("time", ""))
        if parts is not None:
            part = parts[index]
            require(
                suite.get("name", "").endswith(f"-part-{index + 1}")
                and type(part["tests"]) is int
                and part["tests"] == len(cases),
                "JUnit part mismatch",
            )
        for case in cases:
            key = case.get("classname", ""), case.get("name", "")
            require(
                all(item.strip() for item in key) and key not in result,
                "invalid or duplicate case",
            )
            require(
                all(
                    child.tag in {"properties", "system-out", "system-err"}
                    for child in case
                ),
                "non-passing case",
            )
            result[key] = nanoseconds(case.get("time", ""))
    check_junit_tree(root, len(suites), len(result))
    return result


def group_by_function(samples: Samples) -> dict[str, list[Identity]]:
    grouped: dict[str, list[Identity]] = defaultdict(list)
    for classname, name in samples:
        grouped[function_key(classname, name)].append((classname, name))
    return grouped


def projection(samples: Samples) -> Document:
    output = {}
    for key, ids in group_by_function(samples).items():
        times = [samples[item] for item in ids]
        output[key] = dict(
            count=len(ids),
            sum_ns=sum(times),
            maximum_ns=max(times),
            identities_sha256=digest(encode(sorted(ids))),
        )
    return output


def sources(metadata: Sequence[Path], archives: Sequence[Path]) -> dict[str, Document]:
    require(len(archives) == len(GROUPS), "expected four Actions archives")
    selected = {path.stem for path in archives}
    records: dict[str, Document] = {}
    for path in metadata:
        for record in document(path.read_bytes())["artifacts"]:
            key = str(record["id"])
            if key not in selected:
                continue
            run = record["workflow_run"]
            require(
                type(record["id"]) is int and record["id"] > 0 and key not in records,
                "invalid or duplicate archive ID",
            )
            require(
                type(run["id"]) is int
                and run["id"] > 0
                and str(run["id"]) == path.stem
                and type(run["repository_id"]) is int
                and type(run["head_repository_id"]) is int
                and run["repository_id"] == run["head_repository_id"] == REPOSITORY_ID,
                "invalid run provenance",
            )
            require(bool(re.fullmatch("[0-9a-f]{40}", run["head_sha"])), "invalid head")
            records[key] = record
    require(len(records) == len(GROUPS), "missing archive metadata")
    return records


def aggregate_inputs(path: Path, record: Document) -> tuple[Document, bytes, Document]:
    archive = path.read_bytes()
    require(record["digest"] == "sha256:" + digest(archive), "Actions digest mismatch")
    match = re.fullmatch(r"ocor-(.+)-([0-9a-f]{40})", record["name"])
    if not match or match[1] not in GROUPS:
        raise ValueError("unknown CI group")
    try:
        bundle = zipfile.ZipFile(io.BytesIO(archive))
    except NotImplementedError as exc:
        # The central directory can require a newer extractor before read().
        raise ValueError("unsupported campaign archive version") from exc
    with bundle:
        names = bundle.namelist()
        (summary,) = [name for name in names if name.endswith("/campaign_result.json")]
        (junit,) = [
            name for name in names if name.endswith("/runtime_junit_post_approval.xml")
        ]
        require(
            Path(summary).parent == Path(junit).parent, "mismatched XML and aggregate"
        )
        try:
            xml = bundle.read(junit)
            raw = bundle.read(summary)
        except RuntimeError as exc:
            # Encrypted entries and unsupported compression methods.
            raise ValueError("unreadable campaign archive member") from exc
    run = record["workflow_run"]
    source = dict(
        group=match[1],
        merge_sha=match[2],
        head=run["head_sha"],
        run_id=run["id"],
        artifact_id=record["id"],
        zip_sha256=digest(archive),
        junit_sha256=digest(xml),
        result_sha256=digest(raw),
    )
    return source, xml, document(raw)


def checked_samples(result: Document, xml: bytes) -> Samples:
    parts = result["parts"]
    require(
        result["status"] == "PASS"
        and result["mode"] == "AGGREGATE"
        and isinstance(parts, list)
        and type(result["shard_count"]) is int
        and result["shard_count"] == len(parts) == 11,
        "a passing eleven-part aggregate is required",
    )
    for field in ("collected_sha256", "partition_sha256"):
        require(
            bool(re.fullmatch("[0-9a-f]{64}", result[field])),
            "invalid aggregate digest",
        )
    for index, part in enumerate(parts, 1):
        seconds = part["duration_seconds"]
        require(
            type(part["shard_index"]) is int
            and part["shard_index"] == index
            and bool(re.fullmatch("[0-9a-f]{64}", part["selected_sha256"]))
            and type(seconds) in (float, int)
            and math.isfinite(seconds)
            and 0 <= seconds <= 2700,
            "invalid part record",
        )
    require(
        type(result["longest_part_seconds"]) in (int, float)
        and result["longest_part_seconds"] == max(p["duration_seconds"] for p in parts),
        "inconsistent longest part",
    )
    samples = observations(xml, parts)
    n = len(samples)
    require(
        encode(result["counts"])
        == encode(dict(tests=n, failures=0, errors=0, skipped=0))
        and encode(result["union"])
        == encode(
            dict(collected=n, executed=n, missing=[], unexpected=[], duplicated=[])
        ),
        "inconsistent aggregate totals or union",
    )
    return samples


def statistics_by_function(
    groups: list[Samples],
) -> dict[str, tuple[int, Fraction, int]]:
    values: dict[str, list[int]] = defaultdict(list)
    for samples in groups:
        for key, ids in group_by_function(samples).items():
            values[key].extend(samples[item] for item in ids)
    return {k: (len(v), Fraction(sum(v), len(v)), max(v)) for k, v in values.items()}


def generate(
    metadata: Sequence[Path], archives: Sequence[Path], local: Path | None = None
) -> tuple[bytes, dict[str, bytes]]:
    """Return canonical weights and the four content-addressed B2 projections."""
    try:
        records = sources(metadata, archives)
        groups: dict[str, Document] = {}
        deposits: dict[str, bytes] = {}
        samples: list[Samples] = []
        reference = None
        for path in archives:
            source, xml, result = aggregate_inputs(path, records[path.stem])
            current = checked_samples(result, xml)
            group = source["group"]
            identity = (
                source["head"],
                source["merge_sha"],
                result["collected_sha256"],
                result["partition_sha256"],
                [part["selected_sha256"] for part in result["parts"]],
            )
            if reference is None:
                reference = identity
            require(
                group not in groups
                and identity == reference
                and (not samples or current.keys() == samples[0].keys()),
                "different campaigns or case populations",
            )
            samples.append(current)
            blob = encode(
                dict(source=source, aggregate=result, functions=projection(current))
            )
            require(len(blob) <= MAX_DEPOSIT, "oversize B2 projection")
            deposits[digest(blob)] = blob
            groups[group] = dict(source, projection_sha256=digest(blob))
        require(set(groups) == GROUPS, "incomplete CI groups")
        ci = statistics_by_function(samples)
        functions = {
            k: dict(count=n, mean=float(mean / SECOND), maximum=peak / SECOND)
            for k, (n, mean, peak) in ci.items()
        }
        weights: Document = dict(
            generator_version=VERSION,
            head=groups["rccad-full"]["head"],
            unmeasured_seconds=1.0,
            groups=groups,
            functions=functions,
        )
        if local is not None:
            raw = local.read_bytes()
            measurements = statistics_by_function([observations(raw)])
            ratios = [
                ci[k][1] / mean
                for k, (_, mean, _) in measurements.items()
                if k in ci and mean > 0 and ci[k][1] > 0
            ]
            require(bool(ratios), "no positive common calibration ratios")
            scale = statistics.median(ratios)
            weights["local"] = dict(
                junit_sha256=digest(raw), scale=float(scale), common=len(ratios)
            )
            for key, (n, mean, peak) in measurements.items():
                if key not in ci:
                    functions[key] = dict(
                        count=n,
                        mean=float(mean * scale / SECOND),
                        maximum=float(peak * scale / SECOND),
                    )
        return encode(weights), deposits
    except (
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        OverflowError,
        RecursionError,
        EOFError,
        struct.error,
        zlib.error,
        lzma.LZMAError,
        zipfile.BadZipFile,
    ) as exc:
        raise ValueError("unreadable or invalid campaign input") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", nargs="+", type=Path, required=True)
    parser.add_argument("--archives", nargs=4, type=Path, required=True)
    parser.add_argument("--local-junit", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        raw, deposits = generate(args.metadata, args.archives, args.local_junit)
        if args.execute:
            scripts = Path(__file__).resolve().parent
            directory = (
                scripts.parent / "reports/assurance/OCOR-DEV-REM-0073-RCCAD/artefacts"
            )
            directory.mkdir(parents=True, exist_ok=True)
            for key, data in deposits.items():
                path = directory / f"{key}.json"
                if path.exists():
                    require(
                        path.read_bytes() == data,
                        "existing deposit differs from its address",
                    )
                else:
                    with path.open("xb") as stream:
                        stream.write(data)
            with tempfile.TemporaryDirectory(dir=scripts) as staging:
                temporary = Path(staging) / "campaign_test_weights.json"
                temporary.write_bytes(raw)
                temporary.replace(scripts / temporary.name)
        print(
            json.dumps(
                dict(
                    status="PASS",
                    written=args.execute,
                    sha256=digest(raw),
                    deposits=sorted(deposits),
                )
            )
        )
        return 0
    except (ValueError, OSError) as exc:
        print(json.dumps(dict(status="FAIL", error=str(exc))))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
