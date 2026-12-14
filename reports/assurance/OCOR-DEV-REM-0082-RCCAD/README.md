# OCOR-DEV-REM-0082 — Fuseki Compose rendering

## Contract before RED

Iteration 1 of 3 estimated, repair cycle 0. Codex (OpenAI, PO designation
gpt-6.3-astra). Decision OCOR-DEV-REM-0081-COMPOSE-CONFIG, option 1,
14 December 2026. Checked the request at
`226848a1eca8c60c37e93a4518be68b439320da4` against SHA-256
`2c0c119c191d630369c5ee8fac66c0ffb6040730f5fc493ac4fb3348d13a4064`.
PR #975 failed in the first Compose call on 8ffaf245. Its stderr and
plugin version are unknown. No rerun or credit from that failure.
The original case passes locally with Compose 5.8.1.

The [inventory](artefacts/pins.log) compares main, the PR head and
their aligned merge. For each commit use
`select_current_heads(Store(Path.cwd(), commit))` from
`scripts/validate_current_evidence_head.py`. Require 75 heads and no
findings. Compare the input keys with the test module, plan validator,
both derived plan files and G2 manifest. Only the test is pinned on
the aligned merge, by 0075. The merge takes only the three state files
from main. Stop on any new pin or conflict.

## Oracle and cases

Keep the original test ID in `reports/tests/test_ci_fuseki_archive.py`.
Use the real Docker Compose CLI on the repository file, then the same
file with the overlay produced by `bootstrap_ci_environment.ci_resources`.
Both calls run `config --format json` from the root, with a 15 s timeout,
captured streams, an isolated environment and implicit dotenv disabled.
Pass only the eight OCOR settings in lines 99–106 of the tooling workflow,
using an existing private temporary directory for SPIRE. Never read a
credential file or pass the parent's Docker configuration or OCOR values.

| Input | Independent expected outcome |
|---|---|
| Base, then overlay | Exact image ocor/jena-fuseki:6.2.0 then ocor/jena-fuseki:ci-6.2.0, both contexts equal to the absolute infra/fuseki directory |
| Parent OCOR and Compose overrides | Neither rendering inherits them |
| Each required variable omitted | Interpolation fails even with a parent value |
| Base and CI labels swapped, or wrong context in either profile | Reject each mismatch independently |
| Nonzero exit, timeout, invocation error or malformed output | Immediate failure, no fallback or configuration dump |

Observe actual subprocess calls, preserving both profile comparisons.
Use real Compose for positive and missing-variable cases. Exercise the
image and context predicates against altered results. Only local error
handling may use simulated failures. Report the plugin version and status,
with bounded diagnostics restricted to safe categories and known names.
A new CI failure requires diagnosis before further attempts.

## Scope and completion

Only this dossier, the test above, exact admissions in
`scripts/validate_ocor_development_plan.py`, derived
`reports/planning/OCOR_PLAN_RUN_STATE.json` and
`reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md`, and the following
G2 deposits are in scope. Supersede the 0075 REM-0081 head for regression
only with `OCOR-DEV-0075.requalified-rem0082.json`, its .log and .trace
using measured inputs on the real stack. Append the JSON and log entries
to `reports/evidence/G2/MANIFEST.json`. Preserve the previous bytes and
both governed image tags. Revert this unit separately if necessary.

Require local gates, preventive review, a fresh campaign without skips,
independent verification of the combined delta, separate seal and all
thirteen required checks on the exact new PR head. No change to workflows,
bootstrap, limits, contracts, sealed evidence or claims. E1=0, E2=0,
Verified=0, runtime NOT_ESTABLISHED, PoC and Production NO-GO.

## Rendering checks

The original scenario order and expressions at lines 188–199 survive.
The command now interpolates explicit synthetic values. The workflow
already uses these values to check its Compose manifest. Capturing the
version and a filtered cause makes an early command failure observable.
Only the fixed cause vocabulary and known variable names can leave stderr.

| Commit | Module command after python -m pytest | Outcome |
|---|---|---|
| 7d004f03 | -q --tb=short reports/tests/test_ci_fuseki_archive.py | 17 failed, 27 passed |
| 235a7079 | -q --tb=short reports/tests/test_ci_fuseki_archive.py | 50 passed including six more process error paths |
| 6b8eeb69 | -q --tb=line reports/tests/test_ci_fuseki_archive.py | 8 failed, 49 passed |
| 59412454 | -q -s --tb=short reports/tests/test_ci_fuseki_archive.py | 57 passed, zero skips |

The first RED includes four mutations where the old assertions already
reject the wrong value but do not identify the field. The other failures
cover missing process isolation and error handling. The second RED covers
strict decoding, process faults, duplicate keys, non-finite numbers and
decoder recursion. At 5ba85fc7 the 1,200-level fixture did not actually
trigger decoder recursion. The first hardening attempt failed that case
(56 passed). The 10,000-level fixture triggers RecursionError on this
interpreter. No production limit changed.

See [RED](artefacts/red.log), [second RED](artefacts/red-strict.log)
and [GREEN](artefacts/green.log). Redactions replace the home directory
with a tilde, the pytest temporary root with a placeholder and a repeated
local test marker with its repetition count. The first guard run lacked
the TypeScript dependencies and compiled oracle (one failure, one skip).
After the locked SDK build the seven modules from validation-closure
passed on 59412454 with 701 tests and 558 subtests. The JUnit validator
reported zero failures, errors or skips. Earlier attempts give no credit.

Docker Hub returned 100 downloads at 03:18:07 UTC on 14 December before
the diagnostic run on 235a7079, and 89 at 03:21:26 before the fresh run
on 59412454. Each exceeded the short-run minimum of 50 without waiting.
The first run's 14 cases do not count towards the second.

The 0075 regression on 59412454 ran four measured commands in a
disposable Docker daemon. All eleven typed services were READY. All
fourteen identity checks passed, with no skips. Both host labels retained
their original ID and teardown left no resources. The trace covers 313
tracked files. Removing the two appended manifest entries restores the
original bytes. A one-byte mutation of the test in a disposable copy
produced exactly one input hash mismatch. No requirement credit.

## Unicode follow-up before preventive review

The check of decoded strings found that JSON escapes can survive strict
transport decoding as isolated surrogates. At f716a84d six negative cases
failed and six controls passed. At 180693f3 all 69 module cases passed
with zero skips. The decoder now checks UTF-8 encodability of the entire
decoded tree. The new cases cover nested keys and values, valid pairs,
and empty, non-ASCII and malformed CLI version text.

The 0075 candidate at 1adb4ef7 remains diagnostic in Git. Its execution
predates this change. A new measurement on 180693f3 used the same four
commands, with 79 downloads available at 03:25:31 UTC and no wait.
All eleven services were READY, all fourteen identity cases passed and
teardown reported no residual resources or host label changes. The new
candidate supersedes only the sealed REM-0081 head of 0075.

## Preventive review follow-up contract

The version check recognises a display token, not SemVer precedence.
After trimming outer whitespace it accepts an optional lowercase v,
three nonempty ASCII decimal components separated by dots, and an
optional suffix. The suffix starts with + or - and contains at least
one additional ASCII letter, digit, dot, plus or minus. Compare the
existing expression with a character scanner, varying every component,
prefix, separator and suffix, including non-ASCII and control characters.

At both renderings replace each required member with null, empty
containers, boolean, number or an incompatible string, or omit it.
Expect the exact stage and invalid-rendering without a configuration
dump. Empty input and invalid UTF-8 bytes from a child process must
stop the first affected stage. A copy without the field-type check
must fail the new tests. No change to the accepted Compose language,
the real profile checks or their limits.

## Results after preventive review

On 56b57ecf, pytest printed the synthetic operand for an unexpected
string in each field and profile (four failures, 156 passed). Explicit
AssertionError messages preserve both comparisons and identify only
the affected stage and field. On 5364b354, the same 160 cases passed,
including 84 shape mutations, six subprocess byte probes and one
differential test of 4,551 tokens. A disposable mutation of the type
guard and the first numeric component failed ten shape cases and the
grammar test. That run supplies no qualification counts.

The [record](OCOR-DEV-REM-0082.json) contains the PRE-CAMPAIGN-GATE
trace at 078e35ab with 59 PASS and seven justified NOT_EXECUTED steps.
It also records the new 0075 regression on 5364b354. Fourteen tests
passed with eleven services READY and 313 measured inputs. No host
label changed and teardown left no resources. The candidate
is pending independent verification. No earlier counts carry over.
