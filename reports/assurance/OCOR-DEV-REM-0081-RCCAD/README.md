# OCOR-DEV-REM-0081 — Helm ops pod discovery

## Contract before RED

OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY (13 December 2026), option 1,
decision source a81a4b6dc49d3ec64d6ddbe85729fc45bb2e25e0, SHA-256
`0f90811cc0a94e461f2452232095ca655c720b92b6825300e11ca6e295540b31`.
The previous state sync registered the disposition. The failed run
49025636492 of PR #975 remains diagnostic. No rerun on its seal.

Iteration 1 of 3 estimated, repair cycle 0. Codex (OpenAI, PO designation
gpt-6.3-astra). Fresh identifier after 0080 on a21250b5 and 0079 in
remote OCOR-DEV-REM branch names. Branch
`governed/ocor-dev-rem-0081-helm-ops-pod-discovery` starts at the seal.
Merge e8318f65 takes main a21250b5, combines exact plan admissions and
regenerates the two derived planning files. No evidence change in the merge.

### Independent oracle

OCOR-DEV-0049, Helm installation and readiness (ADD v1.3 I §6 and II
§2.13, LLD v1.1 §5). Only the initial ops discovery can retry absence.
Observe the real predicate and wait loop. The synchronous caller after
restore must fail immediately on absence. Keep the namespace and component
selector, strict kubectl exit check, first result order and readiness gate.

| kubectl result | Initial wait | Synchronous |
|---|---|---|
| empty items then valid name | two queries, one 2 s pause, return name | fail on first |
| always empty | timeout at 120 s, 60 polls with a zero-cost deterministic clock | fail immediately |
| one or two valid names | first, without sorting | same |
| nonzero exit, invalid JSON, wrong shape or invalid first name | fail on first, even with a later valid name | same |

Validate a JSON object with an items array. Require the first metadata.name
to be a Kubernetes DNS subdomain. Reject ambiguous duplicate keys and
non-standard constants. The deterministic diagnostic uses command responses
and a controlled clock. Separately exercise both absence paths against a
disposable pinned kind cluster, then run the full Helm case and 0049.
Compare the original and new 390 ordered case IDs and compare the source
outside pod_name and the single initial call byte for byte.

### Inputs and scope

[Inventory](artefacts/pins.log) records the original PR base, seal, current
main and aligned merge. For each commit use
`select_current_heads(Store(Path.cwd(), commit))` from
`scripts/validate_current_evidence_head.py`, require 75 heads and no
findings, then inspect the keys of inputs in each selected record.
Also inspect the remediation records under reports/evidence. The only
matching remediation on the aligned tree is REM-0038 requalified by
REM-0067. The plan validator and both planning files add no pins.

Authorised changes are the two sites in
`ocor-runtime/tests/tasks/test_ocor_dev_0049.py`, counterexamples in
`reports/tests/test_rem0081_helm_ops_pod_discovery.py` and
`reports/tests/rem0081_kind_probe.py`, this dossier, exact plan admissions
and derived plan files. Regression-only successors with explicit supersession
and measured inputs use the suffix `.requalified-rem0081` with json, log
and trace in G0 (0004, 0005), G2 (0079, 0082, REM-0038), G4 (0049) and
G5 (0050). Append to the respective manifests. Stop on additional pins
or guard conflicts. Keep the seal and existing evidence intact.

Before qualification recheck main, inputs and pins. Require local gates,
preventive review, full real campaign without skips, independent verification
of the combined delta against the base of #975, separate seal and thirteen
green checks at the exact new PR head. Roll back by reverting only this
unit's delta on a governed branch. No runtime or data migration.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC and Production NO-GO.

## Step 1 results

Codex (OpenAI, gpt-6.3-astra per ASTRA-63) performed this step. The
underlying REM-0067 line includes Grok Build (xAI) and Codex (OpenAI).
The GO at 9e0a17f4 applied to that earlier candidate only.

| Diagnostic | SHA-256 of stored stdout and stderr, or inventory |
|---|---|
| [red](artefacts/red.log) | `c59f047bcb90fbd9f1a984d9c5af9d75078aeb35ed9de6510441b3235bacfc30` |
| [green](artefacts/green.log) | `2620395d375099cf0d8ccef952cbf61fd0d1562facaccecc7bd7ad6a4514713c` |
| [scope](artefacts/scope.log) | `2ef56bb902a62429d62e3e9c65d907799f36b5b18fd9096776f8158de170df24` |
| [kind](artefacts/kind.log) | `1f1916c58f2a1089e4e9680645e127abd8678c2cd8e1dc4f3422c412f791e55e` |
| [drift-align](artefacts/drift-align.log) | `b22167a5526a981ebb0d0e11556df63a7c0a14479a7055864a2d0e40bf55e2c1` |
| [drift-work](artefacts/drift-work.log) | `050eeb3907516278ae87f23a76991be2b6fb464b9c816c55a1c9ff0de4d896c9` |

At d73ed238d292e76dd33ad4100760c8a99595e049 the initial discovery case
failed with exit 1 at the strict command assertion (0049 line 3084).
At 2cc157303ffc225e6df28f6078ec3599b125d53b all 57 cases passed,
exit 0, zero skips. The diagnostic command for RED and the full GREEN
module respectively were

```bash
python -m pytest -q --tb=short reports/tests/test_rem0081_helm_ops_pod_discovery.py::test_empty_then_present
python -m pytest -q --tb=short reports/tests/test_rem0081_helm_ops_pod_discovery.py
```

The inverse source comparison restored the seal's pod_name definition
and removed the single allow_empty keyword at the initial call. The rest
matched exactly. Before and after the edit, the 390 lines containing
`::` from `python -m pytest -q --collect-only ocor-runtime/tests/tasks/test_ocor_dev_0049.py`
had SHA-256 `a6fa45ffdb0fb93e49d952534257c3a95ae4972494ab23c7134214f349ef4a2c`.

Live diagnostic at 2cc15730 in a clean shell, Python 3.12.11, locked
kind and kubectl, Intel Core Ultra 9 275HX, 24 threads, 64199636 KiB MemTotal.
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`
returned 11 READY. `python reports/tests/rem0081_kind_probe.py --execute`
returned 0. First absent, then ops-probe, then synchronous lookup
successful. After deletion the synchronous call failed immediately and
persistent absence reached the 120 s deadline at 121.928 s. The pod had
a scheduling gate to exercise discovery alone. The node was removed.
`python scripts/bootstrap_ci_environment.py --teardown --execute --timeout 300`
reported zero residual containers, networks or volumes. raw_output_redactions for kind.log: removed the single trailing space on line 6 for git diff --check. Original SHA-256 `e0eb0edd72ee41718fd905c1b235f76a3ec4e85a40298decf05c5f3ee269b345`.

### Qualification paused

`python scripts/validate_evidence_input_drift.py` (exit 1) at e8318f65
already reports the two REM-0080 changes pinned by 0075. The pre-RED
inventory checked files planned for editing, so it did not identify this
merge-only drift. At 2cc15730 the six expected 0049 references also
fail. The plan gate awaits exact admissions. See
OCOR-DEV-REM-0081-0075-INPUT-DRIFT. Full Helm, execution of 390 cases,
regression successors, preventive review, full campaign, verifier and
candidate CI are NOT_EXECUTED. No claim changes.

## Step 2 contract extension and inventory

OCOR-DEV-REM-0081-0075-INPUT-DRIFT, option 1, including the addendum,
13 December 2026. Source c31491b78fd2266b918cc9393593ad28afd350cb,
SHA-256 `2d638315602742747d9629f0881ba12c056a99081ac99f9f457118d34f646786`.
Codex CLI 0.177.3 (OpenAI, PO designation gpt-6.3-astra), repair cycle 0.
The combined delta includes the previous xAI and OpenAI work on REM-0067.

Merge ccc52cb8015cf52f2c4ee1e662ec60f1adc6eb6b took only the three
state files from main 8708eb1dfadcf760f417add3b1b0e0adc0c0ed2d.
Repeating the Step 1 query at the merge gives 75 admitted heads, with
0004, 0005, 0049, 0050, 0079 and 0082 pinning the Helm test, plus
REM-0038 outside the 75. None of the 75 pins the reverse index.
Removing the new FR-156 subject_task entry must restore the exact
index (SHA-256 `ca74ac093e6a214ee0f77967b2ad5436416fb31df7b03bc41a330c6f9ccccd1a`).
Two historical references remain outside the 75 under the addendum.
Neither receives regression credit or changes its assurance.

| Historical record suffix | Record SHA-256 | Pinned index SHA-256 |
|---|---|---|
| REM-0047.requalified-rem0063-cycle12d | eddcc0ce31ea7d4f62e0f1b162df436684d98f8669e9c8118a525e642210501c | efaedb5495e35bf5e292f3c10c4b0acdcd05314d46519778b77820472f396b3e |
| REM-0053.requalified-rem0054 | 4f9575c2821e8fde83c21fcc7f471b2390efe69647666582b2b0c3c2b2060ba8 | 090e2613f9d1cce73c7a6989fcbe4f0c4e459a5e9b5781bbb2ed7f14a1a0873c |

Extend the G2 deposit above with 0075, superseding
`OCOR-DEV-0075-requalified-rem0067-8a2f3a35811a`. Repeat the
predecessor development bootstrap, manifest, typed check and individual
test commands in one isolated lane at the execution commit. Require
11 READY, 14 identity tests, 17 tests for 0079 and 22 for REM-0038,
no skips, measured reads and static import checks. Verify hashes at
that commit, append only to G2 and require one selected successor per
task. A one-byte change to a measured input must produce a mismatch.
Overall drift stays blocking until all eight regressions are complete.

### Measured G2 regressions

Execution commit `aa781e2faa643e8d6702c82bd86c5155ab4ae446`, cycle 0.
The three candidates share the bootstrap, manifest and typed command
outputs. Count those commands only once. Each record lists its own
measured files, command hashes, raw output, trace and predecessor.
The task suites are distinct. All three are regression only.

| Task | Tests passed | Skipped | File inputs | Record in reports/evidence/G2 |
|---|---:|---:|---:|---|
| 0075 | 14 | 0 | 313 | OCOR-DEV-0075.requalified-rem0081.json |
| 0079 | 17 | 0 | 271 | OCOR-DEV-0079.requalified-rem0081.json |
| REM-0038 | 22 | 0 | 278 | OCOR-DEV-REM-0038.requalified-rem0081.json |

1. Diagnostic bootstrap, 17:11:51 UTC anonymous budget 100, no wait.
   Exit 1 before pytest, no credit. The last event of the Compose
   trace was `1410  --- stopped by SIGURG ---`. The complete error
   was `strace: ptrace(PTRACE_LISTEN,pid:1410,sig:0): Input/output error`
   (SHA-256 `b72986ee832679d7a3a584c05429ac9e7b4b55470804e6f82decd0fc10399675`).
   Reset returned 0 with no owned resources. The private daemon was
   removed and host labels were unchanged.
2. Fresh lane with identical commit and commands, 17:14:10 UTC
   anonymous budget 89, no wait. Bootstrap took 104.622 s. All 11
   typed services were READY. Reset returned 0, with no remaining
   containers, networks or volumes. Neither host label changed.

For each suffix, run `python scripts/check_execution_commit_inputs.py`
with `--execution-commit aa781e2faa643e8d6702c82bd86c5155ab4ae446` and
`--record` pointing to the G2 record. All three passed, as did static
import coverage and checks of each stored log section. Removing the
six appended artifacts from G2 and serialising canonically recovered
the exact execution manifest (1,141 bytes added). Trace hashes are
bound by the records. E1 selection returned a single 0075 successor
and a single 0079 successor. E3 passed for G2. On copies of the 313
measured files, `_input_findings` from the drift validator returned
no findings for the selected 0075 head. XOR of the first byte of
`reports/tests/test_fuseki_local_identity.py` with 1 produced exactly
one `input hash mismatch` at that path.

The backlog manifest and non-skipped runtime evidence checks passed
for 0075 and 0079. An additional diagnostic, calling
`ocor-runtime/tools/evidence_manifest.py validate` for those tasks
on G2, failed with `executed command/result cardinality mismatch`
both here and on ec6492d5. The walk reaches the unchanged
`.requalified-rem0038.json` record for each, 47 commands and one
result. On main 8708eb1d the same diagnostic stops earlier at
`regression requalification record binds a case to a requirement`.
The workflow uses that tool for 0004 only. No qualifying history,
gate or ledger was changed to address this diagnostic.

Global drift still fails on five 0049 file pins (0004, 0005, 0049,
0050, 0082). The remaining regressions, preventive review, full
campaign, independent verification and new PR CI are NOT_EXECUTED.

## Step 3 — measured regressions and 0049 deadline

Iteration 3 of 3 estimated, repair cycle 0. Codex CLI 0.177.3 (OpenAI,
PO designation gpt-6.3-astra). REM-0067 also involved Grok Build (xAI).
The merge af25fda52b9a5b6d982f95e8f6b9bb20b6bed96f brought only the
three state files from 1eedcd0316375249c3e1f0c9694aea3650eeb0d2.
The Step 1 inventory found 75 canonical heads. Five still pinned the old
0049 module. The three Step 2 records at aa781e2f passed the execution
commit input check against the merge (313, 271 and 278 files respectively).

Each row below supersedes its own head at the merge for regression only.
The execution commit is af25fda5. The record contains the exact commands,
environment, ordered case digests, measured input hashes and trace digest.
Compare the JUnit multiset with the collection using junit_identity in
scripts/run_qualifying_campaign.py. The 224 cases passed without skips,
failures or errors. For 0082 the separate manifest-only command also
passed (14 declared services). Its trace contributes to the same union.

| Task | Cases | Files | Record |
|---|---:|---:|---|
| 0004 | 10 | 128 | [G0](../../evidence/G0/OCOR-DEV-0004.requalified-rem0081.json) |
| 0005 | 6 | 129 | [G0](../../evidence/G0/OCOR-DEV-0005.requalified-rem0081.json) |
| 0050 | 198 | 144 | [G5](../../evidence/G5/OCOR-DEV-0050.requalified-rem0081.json) |
| 0082 | 10 | 133 | [G2](../../evidence/G2/OCOR-DEV-0082.requalified-rem0081.json) |

The backlog validator reads the first task and raw entries. Inserting the
new pairs at the start of artifacts preserves all previous entries in
order. Removing the inserted bytes (750 in G0, 375 each in G2 and G5)
restores the execution manifests exactly. No G4 entry was added.

### 0049 attempt 1 — NOT_COMPLETED

[Diagnosis](artefacts/285c0df144f7a12214a01f2cc3e02b09d7a5fa0d4627d6def763c9d25c0ea716.json)
and [pytest output](artefacts/7b8e6f4f157b7621e69f26b76212851d8a91c6c253dc9baf7ad6fb5897c8f535.log).
The diagnostic hashes identify the interrupted attempt only. The stored
output replaces the local home directory with a tilde. No partial credit.

After reset and a clean CI bootstrap with 11 READY services, the traced
backlog command started at 17:51:58 UTC. The supervisor enforced 2700 s.
The 2755.14 s reported by pytest include interruption and cleanup.
The 389 named results match the first 389 of 390 collected cases. The
first 386 took 1503.956 s in JUnit. The Helm case took 956.562 s including
the scheduled backup and the first tied-epoch case took 153.200 s.
The second tied-epoch case, parameter 9-7, has no named result. No
assertion failure or infrastructure fault was established. Teardown
and reset returned zero with no owned resources left. Both governed
Fuseki tags retained the locked local image identity.

Start the next standalone measurement from a clean stack, targeting
pytest startup two minutes past a UTC quarter hour to reduce the wait
at the scheduled backup. Keep all 390 cases, their order, the clock,
the schedule, assertions, tracing and the 2700 s limit unchanged.
Global drift remains open for 0049. Preventive review, full campaign,
independent verification and new candidate CI remain NOT_EXECUTED.

## Step 4 — JSON counterexamples and eight fresh measurements

Iteration 4 of 3 estimated, repair cycle 0. Codex CLI 0.177.3 (OpenAI,
PO designation gpt-6.3-astra). The [record](OCOR-DEV-REM-0081.json)
also lists the contributors to REM-0067, including Grok Build (xAI).
Merge 0614aba0 brought only the three state files from 993046e5.
All seven earlier regression candidates passed input checks at their
execution commits before the additional counterexamples.

### PodList validation

At 6a1ba1ec the parser accepted isolated surrogate escapes in JSON keys
and values and numeric overflow to infinity outside the first pod name.
Twelve of 76 cases failed. The RED log digest is
`3d775ad6d8a5aa7f80b37ef0161199be712f823bc070dff3fa8daf0bdf52714d`.
The parser now checks the entire decoded document before using an empty
list or selecting a name. Valid surrogate pairs remain accepted.
A separate character-based oracle checks 263 names in both modes.
The 78 tests passed on the execution commit. The record identifies the
command and individual logs. Reversing the pod_name replacement and
the single keyword argument recovers the original test module exactly.

### Regression scope

The seven unsealed records at 50ed4cac each measured at least one of
the changed test files. Their results remain historical at that commit.
The execution commit `cb34750a3c450e69f37310ded298c72c2916ce7c`
restored the manifests preceding those measurements. The table gives
the fresh executions at this commit. No earlier count transfers.

| Group | Task | Passed | Files measured |
|---|---|---:|---:|
| G0 | 0004 | 10 | 128 |
| G0 | 0005 | 6 | 129 |
| G2 | REM-0038 | 22 | 278 |
| G2 | 0075 | 14 | 313 |
| G2 | 0079 | 17 | 271 |
| G2 | 0082 | 10 | 133 |
| G4 | 0049 | 390 | 137 |
| G5 | 0050 | 198 | 144 |

All 667 cases passed with zero skips. G2 used the predecessor commands
and the private daemon described in Step 2. The 0075 counterexample
again detected exactly the altered byte's file. The backlog and input
checks passed for each applicable record. Removing just the new pairs
recovers the original manifest bytes in G0, G2, G4 and G5. In G2 the
0082 pair precedes the original entries and the other three follow them.

### Standalone 0049

After reset and clean CI bootstrap, all 11 services were READY. The
backlog command started at 19:17:03 UTC on 13 December 2026. The 390
ordered case IDs retained the digest from Step 1 and matched JUnit in
order. Helm took 357.001 seconds. The supervised run took 2230.616
seconds against the unchanged 2700 second limit. The earlier timeout
remains diagnostic. The observer classified two ops events as expected
readiness gates. A third ops event at 19:46:14 UTC remains UNCLASSIFIED.
The health log reported HTTP 503 and the application logged DEPENDENCY_DOWN.
These observations do not establish the cause. No relay event was seen.
The supervisor confirmed the owned kind remover and destroy event.
Teardown and reset left no owned resources. The separate discovery
probe repeated the absence, appearance and deadline checks on a new
kind cluster and removed it. No qualification credit for requirements.

### Checks before review

The JSON record lists the source inventory, the tests for each PodList
consumer and the earlier CI label checks. The first local scan incorrectly
stripped parameter suffixes from six explicitly cited cases. The corrected
scan compares explicit case IDs exactly and expands function selectors
through pytest collection. It checks each control cell and compares the
agent lists, providers, pending review roles and execution commits.
The full campaign, independent verification and new candidate CI are
NOT_EXECUTED at this checkpoint. The existing seal of #975 was not retried.

## Step 5. Review and qualification

Codex (OpenAI, PO designation gpt-6.3-astra) checked the original eight
regression outputs and all their measured inputs after the state merge.
The unit record includes the original per-record results, the combined
check and the pre-review gate outcomes. Its role list preserves the
contributions of Grok Build (xAI) and Codex to REM-0067. The preventive
review was performed by Antigravity CLI (Google). All three providers
are excluded from independent verification.

### UTF-8 diagnostic

Run this block as `LANG=C.UTF-8 python -` from the repository root.
Only the executable path is replaced. A real child writes a PodList
with a known first name and controlled bytes in an unrelated field.
Both modes must return the name for UTF-8 and reject either malformed
sequence during decoding, before JSON parsing. The temporary directory
is removed on exit. This is a local diagnostic. The real kind and Helm
tests remain separate.

```python
import runpy
import tempfile
from pathlib import Path

pod = runpy.run_path("ocor-runtime/tests/tasks/test_ocor_dev_0049.py")["pod_name"]
with tempfile.TemporaryDirectory() as work:
    child = Path(work) / "kubectl"
    pod.__globals__["tool"] = {"kubectl": str(child)}.__getitem__
    for byte in (b"\xc3\xa9", b"\xff", b"\xc3"):
        data = b'{"annotation":"' + byte + b'","items":[{"metadata":{"name":"ops-1"}}]}'
        child.write_text("#!/usr/bin/env python3\nimport os\nos.write(1, " + repr(data) + ")\n")
        child.chmod(0o700)
        for retry in (False, True):
            try:
                name = pod("ocor-poc-discovery", "ops", allow_empty=retry)
            except UnicodeDecodeError as error:
                assert error.encoding == "utf-8" and error.object == data
                assert error.start == data.index(byte) and byte != b"\xc3\xa9"
                print(byte.hex(), retry, "UnicodeDecodeError", error.start)
            else:
                assert byte == b"\xc3\xa9" and name == "ops-1"
                print(byte.hex(), retry, name)
```
