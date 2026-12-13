# OCOR-DEV-REM-0066 · State-only pull request CI

**Unit A · pre-RED contract.** Base `c85ebaed9b34176fb373737463c1adc517168bfc`, branch `governed/ocor-dev-rem-0066-fast-path`. Authority is SCOMPOSIZIONE-REM-0066 (2026-12-08) and CI-STATO-RAPIDA (2026-11-14), §§2–6. OCOR-DEV-REM-0066-WORKFLOW-PREPARATION (2026-12-08) adopts option 2 at `37389f610107a6fe323cdaf1f92126a330da45ad`.

## Acceptance matrix

Generate the applicable Cartesian products. For unreachable cells record the prerequisite and stopping point. Pair rejections with accepted neighbours. The state files in `reports/development/` are `EXECUTION_STATE.json`, `MODEL_HANDOFF.json`, `ITERATION_LOG.md` and `TERMINAL_BLOCKED_REPORT.json`.

| Entry point and input dimensions | Observation and independent oracle |
| --- | --- |
| `scripts/classify_pull_request_ci_route.py` · Base/head × linear, diverged, disjoint or ambiguous ancestry × status/modes/blobs × text/binary × name-status/raw/numstat agreement/completeness × Git fault × path set. Vary all state subsets, single/multiple/mixed requests, nesting, extension, code, tests, workflows, evidence, lookalikes, Unicode, absolute paths and traversal. | Use known trees and a unique merge-base. Only nonempty regular text A/M of state files or one such Markdown file directly in `reports/development/decision_requests/`, selects `state_only`. Compare CLI JSON and output at the PR head. Empty, malformed, contradictory or missing data, rename, copy, deletion, mode/type change, symlink, submodule or binary selects `full`. Permuting valid entries preserves the route. Adding any excluded entry forces full. |
| `Classify pull request CI route` · RCCAD, delivery, closure · Workflow × event × both SHA forms × base blob availability/version × temporary access, extraction and stale-file removal × supervisor child launch, interruption or exit × fresh answer bytes × comparator and final output availability. Include the 129 response variants × three statuses and the 16 SHA variants on either side from the 7 December decision. | Execute each actual YAML step with distinct base/head blobs. Observe exit and the entire newly written output. Only successful execution of the base classifier and the exact rapid line selects rapid. A writable final sink receives one full line on every other result, including preparation failure. A failed final write fails the step. Compare the three bodies, and normalise each complete workflow against its immutable guard baseline. |
| `scripts/run_state_only_ci_path.py` · State or single request × PR head or synthetic merge checkout × base/branch validity × command position and outcome × mechanical test collection × five script reports × snapshot, write, restore or reread failure. | Compare argv, manifests and revisions with the recorded gates. Check SDK build, all non-stack tests under `reports/tests/` (also in mixed modules), and five import-exit programmes run separately. Compare complementary collections and restore all five original JSON files byte for byte on success and failure. Any required gate failure, missing command, unexpected schema report, v12 failure or failed restoration exits nonzero. |
| `scripts/validate_decision_request_format.py` · Diff selection (none, one or several A/M, unrelated or unchanged history) × Git/blob readability × exact heading/boundary × family × numeric order × fence × byte content and line termination. | Run `LC_ALL=C grep -cE '^[A-Z]?[0-9]{1,2}\. \*\*' <file>` on the same bytes and compare counts, including rejected files, fences, non-UTF-8, NUL and missing final LF. Independently associate each counted prefix with its source position, matching heading and expected ordinal. A successful empty selection exits 0. For every selected PR-head blob require at least one match, either unlettered 1…n or uppercase-lettered 1…n per letter in encounter order. The exact heading is `## Opzioni` or `### Opzioni del quesito X` respectively. The first subsequent line beginning with `#` ends that section. Gaps, duplicates, mixed families, misplaced matches and Git/read failures exit 1 with a reason. |

**End-to-end examples.** A text edit to `ITERATION_LOG.md` yields one rapid line. Three aggregators run the rapid gates and report success on green. In an admitted request, a sole `2. **Choice**` under `## Opzioni` also takes that route. Grep counts one, but the wrong first ordinal fails the validator, runner and check.

## Workflow and runner invariants

Applicable readings from “Fast path and workflow guard” at `e0846f851dd68af28880787a8a79a961fe0d20f9`.

| Subject | Reading |
| --- | --- |
| Gates of the fast path | `scripts/run_state_only_ci_path.py` runs every command of `state_sync_local_gates.commands` of `reports/development/EXECUTION_STATE.json` that names a script of `scripts/`, with the interpreter and the base of the pull request. A test compares the two lists. A command of the workstation outside the repository is not run in CI. |
| Raw diff of the classifier | A record of `git diff --raw -z --no-abbrev` has two modes among `000000`, `100644`, `100755`, `120000` and `160000`, two object ids of 40 lowercase hexadecimal characters and a status. An addition has the mode `000000` and the null id on the left and none of them on the right. A modification has neither on either side, and its two ids or its two modes differ. Any other record gives `full` with `git_error`. |
| Git of the classifier | A Git that does not start, or does not answer within 120 seconds, is read as a Git that fails: `full` with `git_error`. |
| Object id in an answer of Git | An answer that names one commit or one tree is 40 lowercase hexadecimal characters and one line feed, and nothing else. A blank of any kind, another line end, a second line, another length and a character that is not ASCII are not that answer, and the answer is never trimmed. |
| Commands of the fast path | A gate command that does not start is a failed gate: the runner answers 1. The five scripts that end while they are imported are stopped the same way and their JSON files are restored. |
| Report of the schema script | Its lines end at a line feed. The known report is its 97 `PASS` lines, the one known `FAIL` line, the total and the results line, each a line of its own; another boundary between two of them is not the known report. |
| Answer of the classifier in the workflows | The step `Classify pull request CI route` has one text in the three workflows. It publishes `route=state_only` only when the classifier of the base commit ended with status 0 and `cmp -s` finds its file equal to the line `route=state_only` with its line feed. In every other case it publishes `route=full`: `cmp` is missing, the file was not written, is empty, has a second line, another line end or one more byte. The step writes the published line itself with `printf` and never copies the file of the classifier. The file is removed before the classifier runs. Each of the two commit ids is checked as the whole value, 40 characters of the sixteen digits `0123456789abcdef` listed one by one, so the check does not depend on the locale. The classifier does not change: it writes one line. |
| Position of the admitted delta | Each fragment the workflow guard removes stands at a fixed offset of its workflow. A fragment that moved is a difference of bytes and fails the guard. |
| Reference of the workflow test | `WorkflowInvariantTests` of `reports/tests/test_classify_pull_request_ci_route.py` compares the three workflows with their text at the baseline of the workflow guard, `82b71d0db410bcdb8124e8ec8a8235631ecfa1fa`. It never reads `origin/main`, which holds the route after the integration. |
| Probe branch of the route proofs | `REM0066_PROBE_BRANCH` of the workflow guard test is `None` in Q. On the probe base it is `governed/rem0066-ci-probe-` followed by lowercase letters, digits and dashes. With a name the guard removes the line `      - <name>` that follows `      - main` in the `pull_request` triggers of each of the three workflows, once, before it checks the offsets, which stay those of Q. Without a name, or with the line elsewhere, twice or missing, the guard fails. |

**Option 2 · decoded YAML `run` (final LF included).** An unavailable or interrupted child yields full. Only the parent publishes to Actions.

```bash
set -euo pipefail
route=full
if env -u GITHUB_OUTPUT bash --noprofile --norc -s <<'CHECK_ROUTE'
set -uo pipefail
base=${OCOR_CI_BASE_SHA:-}
head=${OCOR_CI_HEAD_SHA:-}
temp=${RUNNER_TEMP:-}
oid='^[0123456789abcdef]{40}$'
[[ $base =~ $oid && $head =~ $oid && -d $temp ]] || exit 1
source_blob="$base:scripts/classify_pull_request_ci_route.py"
classifier="$temp/classify_pull_request_ci_route.py"
answer="$temp/ci-route.env"
git cat-file -e "$source_blob" || exit 1
git --no-pager show "$source_blob" > "$classifier" || exit 1
rm -f -- "$answer" || exit 1
python3 "$classifier" --base "$base" --head "$head" --github-output "$answer" || exit 1
printf 'route=state_only\n' | cmp -s - "$answer" || exit 1
CHECK_ROUTE
then
  route=state_only
fi
printf 'route=%s\n' "$route" >> "$GITHUB_OUTPUT"
```

**Guard offsets.** After removing any authorised probe trigger, use `REM0066_OFFSETS` at `f8147f1ae584c7377d69c3f456d92be7167c9ac4` as the reference. Job offsets stay at 147 (delivery), 142 (RCCAD) and 212 (closure). Every later offset increases by 14. Counts are unchanged. SHA-256 of the three arrays keyed by path (sorted compact JSON plus LF): `ee23555b467e2e822ad5e6d8484ad959fc1f9f1d959eb17b2a3c76820a09850e`.

REM-0066-GUARD-ADMISSION (2026-11-15) fixes the normalised baseline above. Its RCCAD, delivery and closure blobs on A's base are respectively `57409fe1d5cabfafa165df04861e0247371d4c02`, `363a473f7efc412d39b7fac8cb9a75cbf7f20580` and `8b14a9dd3c6fcc23cae34426753471ea0301c05f`. Preserve the seven provisioning jobs, pinned Fuseki cache and 0049 aggregation. REM-0066-CYCLE2-NO-GO-REFORMULATION (2026-11-22) governs the three Git views. OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK (2026-12-07) governs the byte comparison. All required checks keep their names. Only live regression parts yield to the rapid checks on an eligible PR.

REM-0066-CANONICAL-R1-HUMAN-GATE (2026-11-18) and REM-0066-STATE-ONLY-IMPORT-EXIT (2026-11-21) specify the schema report (98 cases, sole historical failure `CANONICAL_COMMIT R1 senza Human Gate [ACCEPT]`) and the four v12 programmes (approval readiness, candidate, release gate, semantics). Baseline PASS counts for v12 are 18, 105, 12 and 29. REM-0066-ROUTE-TEST-TRACEABILITY (2026-11-18) adds the route and format tests together in `test_classify_pull_request_ci_route.py`, bringing the reverse index from 155 to 156 modules under `BR-003/subject_task/OCOR-DEV-0003`.

REM-0066-STATE-ONLY-REM0031-GUARD decisions REFORMULATION, RESTORE-STOP and MODULE-LEVEL (2026-11-21) protect 0043, 0044, 0058, REM-0024, REM-0027 and REM-0028 against `60afecfb0428350b552f77861455b695ebbd24f1`. Keep the identity-record checks, two permitted REM-0024 registry calls and mutation tests.

| Seeding diff (historical) | Live diff |
| --- | --- |
| `e06ea00b6b3c4c5eddecc0214a741693087cadd48e4f5dfee10c7f9c280a6a05` | `a0fb4e77e6cf36d5ef4e184e1e803321e30e8981f1ad753a2fcbb6915208b203` |

| Protected surface | Functions | Module-level statements |
| --- | --- | --- |
| `6fbd9981811bb6ecef4f20aa0c71c67ca8bce3f0cf7822f9c75e2455e92bc229` | `cb88d8700390a4b4d9ef3347ce70abfa7604d79f17fce60b4750a4372b92a56e` | `361dd3a413a94fefda4fcbe9edb491e7c4d18aff5dbd00a7b9affcbccb7c49e6` |

## Pins, qualification and record

Base inventory: 442 records, 83 heads, 75 completed tasks. All 13 pins below are residuals outside the completed set. No requalification is due. If main advances, repeat on the integration result and supersede each newly affected completed head with one regression record.

The task ID is the prefix preceding `-requalified` in each record ID. Plan validator = `scripts/validate_ocor_development_plan.py` · Closure workflow = `.github/workflows/ocor-validation-closure.yml` · Plan state = `reports/planning/OCOR_PLAN_RUN_STATE.json` · Teardown guard = `reports/tests/test_kind_teardown_observation.py` · Reverse index = `reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json`.

| Task and selected record ID | File | Pin SHA-256 |
| --- | --- | --- |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | Plan validator | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | Plan validator | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` |
| `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | Closure workflow | `eb60126c95614d02c8b67a3b9a3ddf64086dfd5869fd4f4235dc399e06ea1109` |
| `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | Plan state | `ae3fde4245d75d6e2cfb0065c326552cdc7404d406e8292fa2bc87f653e39c2c` |
| `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | Teardown guard | `a66158bb1d1f42c13abf4aed1a58a1a99191156edde328b090a15f923d6607b4` |
| `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | Plan validator | `3c0fb2aaff43a3a71916d286e59b1c3b17597cef0ed1edfde714b034fa3ba4b5` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | Teardown guard | `a5e6f45a93fd89bc65aabc09c0854d6322b83b41476ed740a50af04d6eab031f` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | Plan state | `2cbe44c0bde095c486c1ab24c1e2e21e065744cf084bf9c510b116d89c7f2952` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | Reverse index | `090e2613f9d1cce73c7a6989fcbe4f0c4e459a5e9b5781bbb2ed7f14a1a0873c` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | Plan validator | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` |

The other five existing files have zero selected pins: `.github/workflows/ocor-rccad.yml`, `.github/workflows/ocor-delivery-activation.yml`, `reports/tests/test_rem0031_consumer_registry_scope.py`, `reports/tests/test_fuseki_archive_acquisition.py` and `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md`. Historical assurance records keep their original pins.

In `OCOR-DEV-REM-0066.json` record matrix counts, differential self-check, source commits per file, execution commits, input hashes, locks, roles and independence limits. Preserve original raw bytes, size and SHA-256 (limit 2,097,152 bytes each): `artefacts/red.log`, `artefacts/green.log`, `artefacts/self-check.log`, `artefacts/pre-campaign.log`, `artefacts/full/campaign_result.json`, `artefacts/distinct/campaign_result.json`. Both campaign results include collection, lanes, JUnit union and teardown.

Final code/test HEAD: gate, preventive review, full four-lane campaign, then separate four-lane 0048/0005/0050/0082 control. Open two new probe PRs (state/code). Record base/head, runs, jobs, outcomes and durations. Recheck inputs before verification. Time the first five state PRs after integration.
