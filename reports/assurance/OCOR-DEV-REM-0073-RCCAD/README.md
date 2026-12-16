# OCOR-DEV-REM-0073 — Measured CI campaign weights

Contract revised before RED, iteration 2, repair cycle 0. Codex CLI (OpenAI, gpt-6.3-astra)
prepared the inventory and feasibility study. No preventive review, qualification
or independent verdict is claimed.

## Authority and boundary

`CI-CAMPAIGN-MEASURED-WEIGHTS` (12 December 2026), option 1, refers to
`reports/development/decision_requests/CI-CAMPAIGN-MEASURED-WEIGHTS.md` at
`33fda16c47a4d8a7fb3578e172181e9945b05f99`, SHA-256
`618631dcc8a9058a15360bb4db6ecc22198fda8a5fc45028b7480c8ec1ef3cd3`.
Base `018c04106c8b0094253072518ef7d9ed6a0d1126` includes REM-0070 and REM-0071.
The four CI matrices stay at eleven. Preserve test identities, order within
each part, exact union, Helm isolation, isolation of the four costly REM-0063
modules, all workflows, checks, the 1,800 s rebalance and 2,700 s hard limits.
Local lane assignment and serial execution stay separate from CI estimation.

## Acceptance matrix

Generate the cross product of the rows below and the four entry points. Use
each input at its producer and inject the corresponding artefact or collection
at every consumer. G is generation, P is part assignment, B is the pre-test
budget check (also local), A is aggregation. Reject means nonzero exit,
diagnostic and no accepted output. A failed B must prevent case execution on
**all** parts, including light ones. Collection itself remains mandatory.

| Input | G | P | B | A |
| --- | --- | --- | --- | --- |
| Four valid groups | Stable bytes | Same assignments and file digest | Accept within budget | Verify digest, union and durations |
| Missing file | Reject missing group | Reject | Reject | Reject |
| Malformed data | Reject | Reject | Reject | Reject |
| Negative or non-finite times | Reject | Reject | Reject | Reject |
| Missing provenance | Reject | Reject | Reject | Reject |
| Unseen function | Record default | 1.0 s per case | Include in share | Signal above 5% |
| Mean below 0.1 s | Keep raw mean | Use 0.1 s | Include floor | Recompute |
| Helm | Keep raw mean | Reserve, floor 1,200 s | Include floor | Verify singleton |
| New parameterised module | Calibrate only new functions if supplied | Charge every case | Check global maximum | Verify exact multiplicities |
| Over budget | Retain measurements | Compute maximum | Reject with remedy | No acceptable campaign |

Use merged runtime JUnit suites from the same head and four distinct successful
groups. Check unique and identical case populations and clean totals. Group
by JUnit classname and function name before the parameter suffix. Retain
observation count, mean, maximum, head, run IDs, JUnit SHA-256 values, generator
version and default in `scripts/campaign_test_weights.json`. Check deterministic
output of `scripts/generate_campaign_weights.py` under input permutation.
Optional local calibration uses the median CI/local ratio of common functions
with defined ratios. Reject unusable calibration and never replace CI values.

In `scripts/run_qualifying_campaign.py`, use one acquired file per invocation.
Record its SHA-256 in each `partition.json` and the aggregate. Reject missing,
mismatched and stale part digests, even when assignment is unchanged.
Check 1.4 times the largest predicted part against 2,430 s with equality
accepted. Report prediction, smallest passing count and unmeasured share.
No automatic change of part count. When no count works, report no minimum and the blocking unit when identifiable. Record predicted and observed seconds per part. Signal
`weights_refresh_required` for any ratio above 1.4 or unmeasured fraction above
0.05. Test equality and both sides of each boundary. Never update weights
during aggregation. Track ratios, timeouts and partition requests over the
next three campaigns.

Positive path after admission: reproduce the four groups below, check every
part's common digest before execution and rederive the exact union at the same
head. Negative path: add 1,152 unmeasured cases to a module that breaks the
budget. Even the Helm runner must reject before running cases. Also reject a
duplicate, omission, unexpected case, failing case or skip at aggregation.
The oracle uses the collected IDs, the supervisor's pure functions and the
CI JUnit times. Cross-check predictions by summing measured function weights
independently. Rollback restores the prior supervisor and its guards together
through a reviewed revert. No sealed record changes.

## Reproduction on the base

PR #722 head `9e6a124a58d0a43af3470e120d8c3e205411c8f4`. Verify each Actions
archive digest first. Use only its merged `runtime_junit_post_approval.xml`
and sibling `campaign_result.json`. All four aggregates passed at eleven parts.

| Group | Run | Archive | JUnit SHA-256 |
| --- | --- | --- | --- |
| RCCAD | 48776534160 | 16522291672 | `a7825f12c133eff2f8c8c9e741c5cb9f5f9765f2fea2beaf3926e09117ef8a08` |
| Activation | 48776534117 | 16522075868 | `de63a965f79beb5d51b4ba198d10d8a8f25b5a3d174523b9328ccf789681f2b7` |
| Closure | 48776534099 | 16521689050 | `15741f6dd2660248642d4655c50ae470f81499c0bc09efaf88abd6baca45712d` |
| Candidate 0049 | 48776534099 | 16521793333 | `ad95251594f1d3e800826575ef7253a22e48252da2c0cfed40afb60f08899aa3` |

`collect_nodeids(Path("ocor-runtime").resolve(), ["tests/"])` returned
60,189 IDs, SHA-256 `069cd0951e594217766383e7900bb4ec26a83a462eac2f64223f4f9d8819b24b`.
All four JUnit identity multisets matched this collection. The original
seven-part digest is `f6bd51ba4e24d35b0475288ecbd35a8e6041cb04cfa697ed270b916b08d3ab30`.
The original eleven-part digest matches all four results at
`6072916d115c07c0744ec9baa82bc0b0a072a0f6a36322415a802285de1cfc85`.

Diagnostic only. Pool the four times per case across 2,763 functions and
apply the floors in memory. The two 18,000-case modules weigh 1,800 and
2,370.50025 s. Even one per part cannot meet 2,430 / 1.4 s. The total is
16,047.5155 s. Six parts at 1,800 s cannot hold it. Replaying the existing
assignment with whole functions as units only for those two modules would
give 1,484.814495 s at eleven parts, with at most 1,152 costly cases per
part. The PO approved this option on 13 December.

## Pin inventory

Use `select_current_heads(Store(Path.cwd(), None))` on the base. None of the
75 accepted heads pins the supervisor, generator, weights, plan validator,
generated plan files or two guard modules. The budget test alone is pinned
by 0004 and 0049. Any change to that test requires explicit permission and
measured regression supersessions. Neither G0 nor G4 manifest is pinned.
Inventory all 87 tasks separately with `discover_records` and
`select_most_recent` in `scripts/validate_evidence_input_drift.py`. Below,
B is `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py`,
S is `scripts/run_qualifying_campaign.py`, V is `scripts/validate_ocor_development_plan.py`,
P is `reports/planning/OCOR_PLAN_RUN_STATE.json` and K is
`reports/tests/test_kind_teardown_observation.py`. The two B entries are
current. The other entries are declared residuals outside the completed set.
Historical assurance records, including REM-0070 and REM-0071, stay sealed.
Repeat both inventories after alignment and stop on additional scope.

| Record ID (task prefix before “-requalified”) | File | SHA-256 |
| --- | --- | --- |
| `OCOR-DEV-0004-requalified-rem0072-f3bde98b8fe4` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` |
| `OCOR-DEV-0049-requalified-rem0071-786baeec93df` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | S | `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | V | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | S | `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | V | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | K | `a66158bb1d1f42c13abf4aed1a58a1a99191156edde328b090a15f923d6607b4` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | S | `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | K | `a5e6f45a93fd89bc65aabc09c0854d6322b83b41476ed740a50af04d6eab031f` |
| `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | V | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | P | `2cbe44c0bde095c486c1ab24c1e2e21e065744cf084bf9c510b116d89c7f2952` |
| `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0062-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |


## Admission and refreshed inventory, 13 December 2026

The PO adopted option 1 of `OCOR-DEV-REM-0073-PARTITION-ADMISSION` at
`f9bb2d9136e0aeafe3cf22594a549a6cc5e9fd64`, SHA-256
`3f6a49a94a7ae3731e6683988982fa31c85ac51575b3b1af33dfc1f3f4d125c1`.
Merge `d217389dde2aa1c251395f27d4b32f730f0deb94` inherits main
`5f0bf9f6e79b1de04d83b42dc652a49b4cda4d6d`. Both inventories above
match byte for byte. Drift is zero across 980 measured inputs. Recheck
before integration. Codex (OpenAI, PO profile gpt-6.3-astra) continues the work.

Only the CI partition and its local prediction split
`tests/tasks/test_ocor_dev_rem_0063.py` and
`tests/tasks/test_ocor_dev_rem_0063_part_2.py` by the entire node ID
prefix before the first opening bracket. Preserve all parameters together.
Keep `partition_units` unchanged for local lanes. Check all feasible counts
from two through the unit count including Helm for the minimum, enforcing
both isolation and time. Never adjust the count automatically. At eleven,
require separate parts for modules 4, 5, 7 and 8 with at most 1,152 costly
cases each. Check order, bijection and independent executions across groups.
Retain the three original budget tests with frozen historical weights and
units without Git, including all 53,597 IDs. Add measured unit bounds,
rejection at six and acceptance at eleven in those cases. Preserve the guard
by inverting only unique, exact new fragments before REM-0063 normalisation.
Require restored supervisor SHA-256
`14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c`.
Reject omissions, repetitions, moves, comments and changes to weights,
timers, commands, gates or workflows.

### Generator boundary and independent checks

Use Actions metadata and four ZIPs with the aggregate and merged JUnit as
siblings. Verify archive hashes, repository, head and run binding, distinct
groups, aggregate status, partition and collection agreement, suite and
part counts, and unique identical JUnit populations. Compare the initial
collection and XML hashes independently with the table above. Reject invalid
XML, missing fields, malformed or duplicate JSON keys, inconsistent totals,
failed or skipped cases, negative or non-finite times and invalid provenance.
Use decimal seconds as emitted by pytest (up to nine decimal places),
integer nanoseconds for exact sums and rational means until JSON conversion.
Use the median of positive defined CI/local mean ratios, one vote per
common function. Reject an empty calibration. Local data only supply new
functions. Check all input permutations and compare to an independent sum.

For each group deposit canonical text keyed by SHA-256 under `artefacts/`
with per-function count, exact sum, maximum, SHA-256 of sorted JSON identity
pairs (compact, ASCII), source hashes and aggregate results. No parameter
strings. Verify independently against originals before GO. Stop if unavailable
or any deposit exceeds 2,097,152 bytes. Emit the weights file only after all
checks. Simulations receive no qualification credit.

Only exact generator, weights and dossier paths enter the plan validator.
The budget test change requires regression-only supersession of 0004 and
0049 with measured inputs, new `.requalified-rem0073.json`, `.log` and
`.trace` files under their respective G0 and G4 evidence directories and
reversible additions of the record/log pairs to those manifests. Leave all
previous seals intact. Settle the two planning reports with the validator.

## Generator checkpoint, iteration 2

Codex (OpenAI, PO profile gpt-6.3-astra), repair cycle 0. The independent
verifier must come from another provider. This is a partial implementation.

Use the three Actions metadata listings named by run ID and the four ZIPs
named by archive ID in a single directory. From the repository root run

```bash
python scripts/generate_campaign_weights.py --metadata "$dir"/487*.json --archives "$dir"/165*.zip
```

Add `--execute` to write the profile and projections. Dry run and write both
returned `65a2e28fe98172b290b9d4185da295e838e468ce63bb16573ce8e6d2bead2d38`.
Each identity digest includes the final LF of the canonical ASCII JSON array.
A separate decimal calculation from the original archives agreed on 240,756
observations, every group sum, maximum, count and identity digest, and all
2,763 pooled means. Independent verifier regeneration is still required.

| Step | Revision | Result | Log in artefacts (SHA-256 prefix) |
| --- | --- | --- | --- |
| Replay of the collected IDs and the measured whole-module assignment | 47d35569 | RED at 3,318.70035 s. Historical weights reached 2,520 s | 5cf8072aa77e |
| Generator cases before implementation | afd8d107 | RED, 31 failures on missing generator | 102cbe4589d6 |
| Extra malformed inputs on initial implementation | working tree after afd8d107 | RED, floating repository ID and unexpected suite child accepted | e546faf33b0c |
| Full supervisor guard module | 43b6b9a1 | GREEN, 177 passed with zero skips | 12fe7bc24b35 |
| Generator run and independent arithmetic cross-check | 43b6b9a1 | PASS | 77c6b34972ce, 26f2b1002cf3 |

Run `python -m pytest -q reports/tests/test_qualifying_campaign_guard.py`.
The generator tests cover all 24 archive orders and 33 rejection cases.
The replay traceback replaces the home directory with a tilde. No
qualification credit. The supervisor still uses its original weights.
The partition RED remains open pending consumer integration.

## CI consumers, iteration 3 of 4 estimated, repair cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) implemented this step and
the preceding two. Independent review and qualification remain pending.
Merge c8a75a2a takes the three state files from 0e5bfe1c. The inventory
of 87 tasks and 75 active heads still matches the previous checkpoint.

The profile is read once per plan, through the generator's strict JSON
reader. The same allocation supplies the global estimate and each shard.
Only the two authorised modules split by function. The eleven-part replay
of the 60,189 collected cases has maximum 1,484.814495 s, or 2,078.740293 s
with margin. Six parts are refused. The smallest admissible count is ten.
The CI matrices remain at eleven. The independent sum uses JUnit-style
keys formed from the parameter-free path and qualified name. The local
check uses the runtime Python environment at the repository root.

```bash
PYTHONPATH=scripts python - <<'PY'
from pathlib import Path
import run_qualifying_campaign as c
nodes = c.collect_nodeids(Path('ocor-runtime').resolve(), ['tests/'])
plan = c.check_partition_budget(nodes, 11)
print(len(nodes), c.collection_digest(nodes), c.partition_digest(plan['parts']))
print(plan['predicted_seconds'], plan['weights_sha256'], plan['unmeasured_fraction'])
PY
```

The inverse guard checks each replacement by position, multiplicity and
SHA-256, reconstructs the base from 82b71d0 and the frozen argv fragments
and checks its full digest before applying the previous inverse. All 20
original budget assertions remain. The three historical cases use the
frozen control and check measured behaviour as well. The overflow fixture
uses longer names to trigger the same E2BIG with a unit below the CI budget.

RED with `python -m pytest -q --tb=line` on
`reports/tests/test_qualifying_campaign_guard.py` and
`reports/tests/test_kind_teardown_observation.py` at 9c6c5b48 returned 1
(110 failures including the missing profile API in the fixture). At
19ce97ea the same command on the REM-0063 partition budget module alone
returned 1 on all three new checks. A further diagnostic at 77e60580
with the tests of 07c79849 selected by
`-k 'exact_decimal_boundary or invalid_numeric_inputs or isolation_can_raise'`
in the supervisor guard returned 1. Five failures exposed rounding at 4.2
versus 3 × 1.4, overflow and metadata gaps. These are diagnostic runs.

At 28177bcb the first run of all seven guards from the validation-closure
aggregate plus the budget module failed with TS2688 and one skip from the
missing built SDK oracle. That run remains diagnostic. After
`npm ci --offline --no-audit --no-fund && npm run build` in
`ocor-runtime/sdk/typescript`, the complete command passed with 798 tests
and 558 subtests. The supervisor verified the JUnit totals, zero skips,
errors and failures.

```bash
python -m pytest -q --tb=line --junitxml="$out/guards.xml" \
  reports/tests/test_generate_contracts_reference_resolution.py \
  reports/tests/test_language_migration_benchmark_harness.py \
  reports/tests/test_qualifying_campaign_guard.py \
  reports/tests/test_fuseki_archive_acquisition.py \
  reports/tests/test_kind_teardown_observation.py \
  reports/tests/test_ci_fuseki_archive.py reports/tests/test_local_lane_campaign.py \
  ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py
```

For independence, from `ocor-runtime`, collect and execute the two
authorised modules in sorted order together, then each of the eight
prefixes before the first bracket in a fresh process, in first occurrence
order. Use `python -m pytest -q -p no:cacheprovider --tb=short --junitxml=FILE SELECTION`.
Each ordered JUnit identity list equalled the corresponding collection.
All 36,000 outcomes agreed. The independence run started at 77e60580.
Only supervisor numeric validation and its report tests changed during
the run. Neither task module nor runtime changed. This is diagnostic only.

### Text deposits

Log files under `artefacts/` are named by SHA-256. Redactions replace the
home directory with a tilde and strip trailing whitespace. No case payloads
or XML files are needed to repeat these diagnostic runs.

| Step | SHA-256 |
| --- | --- |
| red | `c6fa12ff0edd2fa7bc7ac104d8548580a63a10ed25b905a37f13d6325875b775` |
| budget-red | `df9bec798915a57b8e546fc31250a95a2c45b21bddca7cc7d257448b9c83baef` |
| numeric-red | `2e2779b7a1319b5ab82e3bfe43a69ac83709857a5133b14a86e877fc9b4ebb50` |
| green | `9e34d46bedceae80de686527fe07df31731947ca7cb8f6b5a0468fe5a0436e76` |
| guards | `6563e1cd4cdf6c5d617fee34d5d88be08cbd98e25b2de4fac673f14cb8660626` |
| predict | `3faf710713e2727df90a61cdc37c203442c9631891693d7ff8cf37c3c6dfaee2` |
| independence | `7b07190c0d96d4e640019f681b45c3732b094be7002853d748ed1fbbfee955d5` |
| invariants | `8a774b32d48878ac42eb90e4f3a49ec7d9dc880dfd5b5f25d75e199c22063f4a` |
| drift | `7edbf5afc115365c72c3fe7fd5852e135533052e9776ee27f519cf9bcb961904` |

The WIP still has two expected input mismatches on the budget test
(`python scripts/validate_evidence_input_drift.py`). Recheck pins after
alignment, then requalify 0004 and 0049 before presenting a candidate.
No existing seal, qualification result, gate or claim changes here.

## Regression checkpoint, iteration 4 of estimate 4, repair cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) aligned the branch to
`f4dff08141b9d3402b3cf9c86b90f8b9091c868b`. Only the three state files
changed in merge `7fec7cea216289447efd22e638f9a90691cd1da8`. Repeating
both inventories at the merge found the same two affected current heads
among 75, with 87 tasks in the historical inventory.

The backlog regression of 0004 recorded 10/10 cases with exact JUnit
membership and 128 tracked inputs. The measured record, log and trace are
`reports/evidence/G0/OCOR-DEV-0004.requalified-rem0073.{json,log,trace}`.
Removing the first two new entries (375 bytes before the original first
object) restores the original G0 manifest byte for byte. This candidate
supersedes the previous regression only. It grants no requirement credit.

The separate 0049 regression reached the 2,700 s deadline in the last
tied-epoch case. The supervisor stopped the suite and returned failure.
The interrupted JUnit contained 389 named results and one unnamed element.
No partial results count. The first 386 cases took 1,508.894 s in total.
Helm took 898.554 s including the wait for the next scheduled backup.
The elapsed time reported by pytest includes interruption and cleanup.
The reset after teardown found no owned containers, networks or volumes.
The diagnostic log replaces the home path with a tilde. Both deposits
are under `artefacts/`.

- `a80863226cee47c956e551807292800755a840a08715098b1d5ca3ad85095f77.json`
- `3dc094485791e2d826eee56a2bbc3cc2e0d1d354c81ff5cfc394d4fe2f23572f.log`

0049 remains NOT_COMPLETED. No 0049 record or G4 manifest change was
made. The full local gate, preventive review and campaign remain pending.

## Regression checkpoint, iteration 5 of estimate 4, repair cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) merged main
`90dda2f7e2daa0d2890b9cd0c948d2f578084555` into the work branch.
Only the three state files changed. The 75 current heads on main still
pin the budget test in 0004 and 0049 only. The 128 measured inputs of
the existing 0004 candidate all match. Its original run stands.

The fresh 0049 run on `d290ce7c3c2a1118b1dc609084022e31eec816bb`
started at 02:02:10 UTC on 14 December 2026. Starting shortly after the
quarter hour allowed the Helm case to observe the scheduled backup.
The schedule, test order, limits and commands stayed unchanged. The
previous interrupted attempt contributes no results.

- `uv run pytest -q ocor-runtime/tests/tasks/test_ocor_dev_0049.py`
  passed 390 cases in 2,216.06 seconds. Every JUnit identity matched
  collection in order. There were no skips, errors or failures.
- The supervisor measured 2,219.987 seconds against the 2,700 second
  limit. The Helm case took 340.397 seconds. Both unhealthy events were
  the expected readiness denial. The observer confirmed removal of the
  owned kind node. Reset found no residual containers, networks or volumes.
- The measured trace contains 137 files and seven directory listings.
  All static imports were observed. The record, output and trace share
  the stem `reports/evidence/G4/OCOR-DEV-0049.requalified-rem0073`.
  Only the regression of `OCOR-DEV-0049-requalified-rem0071-786baeec93df`
  is superseded. No requirement credit is claimed. Removing the 375 bytes
  inserted before the first original object restores the G4 manifest.

The 0049 backlog validation (`validate_runtime_evidence.py --non-skipped`)
passed. The current-head and drift checks passed across 75 tasks and
980 inputs. One additional diagnostic failed on both main and this branch.
Running `ocor-runtime/tools/evidence_manifest.py validate` with
`--task OCOR-DEV-0049 --non-skipped --manifest reports/evidence/G4/MANIFEST.json`
reported `executed command/result cardinality mismatch`. The chain through
REM-0071 reaches the unchanged REM-0032 record with 33 commands and 72
cases. The mandatory workflow runs this check on 0004. The diagnostic
remains a failure. No sealed record or validation rule was changed.

## Regression contract after PR #975, iteration 7 of estimate 4, cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) applied option 1 of
`OCOR-DEV-REM-0073-INPUT-DRIFT` of 14 December 2026. The request at
`bdf181d970c8dfd5d470eafc13e6e101ed9714a9` has SHA-256
`f9e5b696a7623aa286193ceb887bab9e97cbbaa0399087135bd415c680fcdc10`.
Merge `f244fa76cbe165ee416af3e272610b39f5e5918f` retained the manifests
and plan state from `440e9e5bce950ffb3dc049224a8bdc8ab46074b4`.
It retired only the two unsigned triples from `180f2607`. The two
predecessors and the 0049 test input changed. No counts carry forward.
The interrupted 0049 run and the additional diagnostic failure stay on record.

Both inventories in the original contract were repeated at alignment
over the actual diff plus the planned deposits. Of 75 accepted heads,
seven need a regression. The extended inventory covers 87 tasks and
adds REM-0038. Q denotes `reports/tests/test_qualifying_campaign_guard.py`.
The other letters retain their original definitions. Repeat both inventories
before integration and stop for additional heads or inputs outside scope.

| Predecessor | File | Recorded SHA-256 | Action |
| --- | --- | --- | --- |
| `OCOR-DEV-0004-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-0005-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-0049-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-0050-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-0075-requalified-rem0082-5364b354be5d` | K | `a60f5176de8cd723c802a50858a845a71ec09e443e04f5a77d2b89b3eb180c68` | Repeat |
| `OCOR-DEV-0075-requalified-rem0082-5364b354be5d` | Q | `31287f60bb75c515c2a61429e64b9fe072c0c21c4903611d01939fc1a4fc2377` | Repeat |
| `OCOR-DEV-0079-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-0082-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | S | `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` | Residual |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` | Residual |
| `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | V | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` | Residual |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | S | `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` | Residual |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` | Residual |
| `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | V | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` | Residual |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | K | `a66158bb1d1f42c13abf4aed1a58a1a99191156edde328b090a15f923d6607b4` | Residual |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` | Residual |
| `OCOR-DEV-REM-0038-requalified-rem0081-cb34750a3c45` | B | `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` | Repeat |
| `OCOR-DEV-REM-0038-requalified-rem0081-cb34750a3c45` | S | `14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c` | Repeat |
| `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` | Residual |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | V | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` | Residual |
| `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` | Residual |
| `OCOR-DEV-REM-0062-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` | Residual |
| `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` | Residual |

Run the predecessor commands and backlog validations on the aligned
sources. For 0004, 0005, 0049, 0050 and 0082 run the matching task
module, including the service manifest for 0082. For 0075, 0079 and
REM-0038 repeat the development bootstrap, manifest and typed live
checks, then run respectively the Fuseki identity, 0079 and REM-0038
test modules. Retain the CI bootstrap for the 0049 supervisor. Require
exact collection and JUnit agreement with no skips, failures or errors.
Trace subprocesses and static imports, bind hashes to the execution commit
and retain textual deposits up to 2,097,152 bytes per file.

For each Repeat row use its predecessor directory and task ID with
the exact suffixes `.requalified-rem0073.json`, `.requalified-rem0073.log`
and `.requalified-rem0073.trace`. Supersede only that regression. Insert
only record and log pairs into G0, G2, G4 and G5. Removing those insertions
must restore main byte for byte. Check unique selection including extended
selection for REM-0038, raw integrity and zero drift. Require rejection of
missing raw, altered raw and mutated input in isolated copies. Leave the
residuals and historical assurance untouched. Revert the candidate on
rollback. Local gates, preventive review, full campaign, independent
verification and all required CI checks remain mandatory. No requirement
credit or change to claims.

## Seven regression deposits, iteration 7 of estimate 4, cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) executed the regressions on
`3227399c5404c9dadf145837ea78147d9a84ccc5`. Each row has an exact match
between collected and executed JUnit identities, zero skips, zero failures
and zero errors. The record in the listed directory contains the commands,
predecessor, case digests, pull observation and trace digest.

| Task | Directory | Cases | Measured files |
| --- | --- | ---: | ---: |
| 0004 | G0 | 10 | 128 |
| 0005 | G0 | 6 | 129 |
| 0050 | G5 | 198 | 144 |
| 0082 | G2 | 10 | 133 |
| 0075 | G2 | 14 | 313 |
| 0079 | G2 | 17 | 271 |
| REM-0038 | G2 | 22 | 279 |

The last three rows share a single traced development bootstrap and the
manifest and live checks in a disposable lane. All 11 services were READY.
The host Fuseki labels stayed unchanged. Teardown left no owned resources.
The four other task modules ran from the aligned worktree. The static-only
import exception of 0004 is documented in its record.

On `f5b90ae87bc6eed148d9e88a7b37db6899e45930` a detached worktree
reproduced selection and pair validation for all seven records. For each
pair, calling `check_task_record` after removing the log raised
`FileNotFoundError`. Appending one byte to the original instead produced
`raw manifest digest mismatch`. The unmodified pair passed on both sides
of each experiment. With one space appended to B and K in the same copy,
`check_records` rejected seven input mismatches after accepting all 1,397
file bindings on the original. Removing 750, 1,516 and 375 bytes starting
at the first indented object in G0, G2 and G5 respectively restored the
corresponding main manifest exactly.

This is a checkpoint. Only 0049 still has drift on B. Its replacement
requires a new full module run before review. No historical run contributes
counts to the new records. No sealed entries or requirement claims changed.

## G4 regression, iteration 8 of estimate 4, cycle 0

Codex (OpenAI, PO designation gpt-6.3-astra) aligned with #996 at
`f2eb177cb05c273351b2c1cbf288c75db1678f63`. Only the three state files
changed. The inventories of 75 accepted heads and 87 tasks yielded the
same eight regression targets. All 28 intersections match the tables,
including five P residuals in the original inventory. The seven earlier
predecessors and 1,397 bindings still match their execution commit and
the aligned files.

The CI bootstrap in a clean shell reported 11 READY. The Docker Hub
probe during bootstrap, before collection, returned 89 remaining at
10:39:08 UTC on 14 December 2026. No wait or local lanes were needed.
The ordered JUnit list matched the 390 distinct collected cases, with
zero skips, failures or errors. The supervisor measured 2,676.889 s
against 2,700 s, including 797.799 s for Helm. It confirmed the owned
kind removal. Teardown and reset left no owned containers, networks or
volumes. The observer saw two expected readiness gates and one
UNCLASSIFIED event on ocor-ops with three consecutive HTTP 503 responses.
The latter remains an open observation. No relay went unhealthy.
The observer log SHA-256 is
`914272b657d00d4bc2345bd56c6db5cebd801da29c858a1410e46361450fe408`.

The G4 candidate at `d4153d4508d05992e93bd4e3efc4328ce211e0ba` supersedes
only `OCOR-DEV-0049-requalified-rem0081-cb34750a3c45` for regression.
Removing the 375 inserted bytes at the first indented object restores the
base manifest. In a detached checkout, the original pair passed on both
sides of missing and altered log trials, which failed as required.
Appending one space to B caused one input mismatch. Output SHA-256
`5c1d6de493b27decd21b5f6f6d6f78d2b3a506019deedeb40f81302699533d56`.

```bash
python scripts/check_execution_commit_inputs.py \
  --execution-commit f2eb177cb05c273351b2c1cbf288c75db1678f63 \
  --record reports/evidence/G4/OCOR-DEV-0049.requalified-rem0073.json
```

At the record commit the command passed on 137 files, output SHA-256
`fd2c105a3ced6306110cd1c54ca3044797ddd33da2a9f3a16891355a0fc6a0ed`.
The backlog validator, current head selection and G4 admission passed.
Drift was zero for 1,697 inputs. The separate 0049 manifest diagnostic
of iteration 5 still fails on both #996 and the record commit, with
identical output SHA-256
`c5bbe77ffc9e83aedaf2fdad32b8ac57893be70b669cc6a3c40a5e86b1d39edf`.

### Generator self-check before review

The CLI accepted ISO-8859-1 and UTF-16 JUnit and leaked a LookupError for
an unknown encoding. The UTF-8 control passed and malformed XML returned
a structured failure. The reproducer and options are in
`reports/development/decision_requests/OCOR-DEV-REM-0073-GENERATOR-DECODING.md`
at `1f3c33020d3735621f361eb4850d15b01407dde5`. The current restriction
on additional code and test edits requires a decision before correction.
0075 measures the test module and REM-0038 measures the generator. Neither
is an input of this G4 record. Self-check remains incomplete. No review,
full campaign, verification, seal or requirement credit is claimed.

## Decoding contract, iteration 9 of estimate 4, cycle 0

OCOR-DEV-REM-0073-GENERATOR-DECODING (14 December 2026), option 1,
authorises this addition to the input drift contract. The source at
`1f3c33020d3735621f361eb4850d15b01407dde5` has SHA-256
`cc77d2320bcdba162d3f154c8deaaeb08972f14875f6c8edc34a910e624aad3c`.
Codex (OpenAI, PO designation gpt-6.3-astra) aligned to #998 at
`9797b9e39b5ccd10872f38b515358a6df8454d36`. Only the three state
files changed. The 75 accepted heads, 87 extended heads, 28 intersections
and eight predecessors above reproduced. All 1,537 candidate bindings
matched, including three Git tree IDs.

| Boundary | Positive oracle | Required rejection |
| --- | --- | --- |
| Local and zipped JUnit | UTF-8 with optional single BOM, with or without a UTF-8 declaration, preserves café and original byte digests | Invalid UTF-8, UTF-16 including NULs, another or unknown declared encoding even on ASCII, malformed XML |
| Actions and aggregate JSON | Original sources and four exact projection bytes | Invalid UTF-8, malformed syntax, excessive nesting |
| ZIP | Original four archives reproduce the versioned weights | Unreadable structure, corrupt or unsupported member |

Every rejected input raises ValueError from generate. An isolated CLI
copy with --execute must exit nonzero with JSON FAIL, without changing
existing weights or adding any deposit. The oracle uses fixture bytes,
literal names and independent SHA-256 calculations. Restore by reverting
the change in a new commit and keeping qualification blocked.

Repeat all four measured commands of 0075 and REM-0038 against the
corrected sources. Replace only their unsigned G2 triples and manifest
pairs. For each of the other six require byte identity of the pair,
trace and commands, the same main predecessor and matching input digests
at execution and on the corrected tree. Recheck both inventories before
integration. No additional paths or requirement credit.

### Decoding results and measured G2 regressions

Contract `564800f1` preceded RED `dff63ee0`. Run from the repository root
with the frozen Python 3.12.11 environment.

```bash
python -m pytest -q -p no:cacheprovider reports/tests/test_qualifying_campaign_guard.py -k 'weight_input_rejection or weight_utf8_identity' --tb=short
python -m pytest -q -p no:cacheprovider reports/tests/test_qualifying_campaign_guard.py --tb=short
```

The first command failed ten of the 27 new cases. Six invalid JUnit
documents reached successful writes in temporary copies. Two unknown
encodings and two unreadable ZIP members escaped the CLI error boundary.
The unredacted failure fingerprint is
`c3e3e5c4245e1f9beae6946a987029e90c98083324d31ef2939b8a82ae48f19e`.
At `3f538037f7abdf6ed40968617c3a96711ff35c68` the second command
passed all 303 cases with zero skips. Repeating the generation in
iteration 2 and comparing the bytes returned by generate with the
checked-in weight file and each projection gave five exact matches.
The following logs are under `artefacts/<sha256>.log`.
`raw_output_redactions` replaces the home directory with a tilde and
strips trailing whitespace in the diagnostic logs.

| Observation | SHA-256 |
| --- | --- |
| red | `468f84b8ada8df1733deede016d4dc1696642f4dad0b49c68ed7f0fa45b173e1` |
| green | `12506867ef5eafb74dcdfd5ec3b34a5fe841684e803532833b9db13e7ec483bc` |
| reproduced | `a58337ae1796247ddcf3cbae9a8090a14879cf357fb58fbb0bb7bf38831a13fd` |
| counter.log | `cf187b19437033bb7955d71c179ed0750a80e8b47034830d57f77435c43ec21c` |
| check.log | `b35ab661ab6eb520d06ab10ed4813567a071d8906201109e206ee06e96e79750` |

Record commit `67d512c7983bf5fd19775c3d2bfa87547d8dea34` refreshes
the two G2 regressions. The four commands per record use the development
bootstrap in one private lane, with the original governed Fuseki image.
The pull budget was 100. All 11 services reached READY. The 14 identity
cases and 22 REM-0038 cases matched the respective collections exactly
without skips. Teardown left no owned resources or changes to host labels.
Only the guard test hash in 0075 and the generator hash in REM-0038
changed among 592 measured files. Both trace files reproduced exactly.

In a detached copy, select_current_heads and the extended selector agreed
on accepted heads. check_task_record accepted both pairs and rejected
each missing or altered raw log. check_records rejected a space appended
to each changed input. Removing the 1,516 inserted G2 manifest bytes
restored the base. The other six triples, predecessors and command lists
matched exactly, including all 943 inputs at execution and on the
corrected tree. Drift on the 75 accepted heads was zero.

This closes the decoding check only. The module-wide review inventory,
independent review, full campaign, verification and candidate CI remain
pending. The eight regressions carry no requirement credit.

## Supervisor inputs contract before RED, iteration 11 of estimate 4, cycle 0

Codex (OpenAI, designation gpt-6.3-astra under ASTRA-63) applies option 1 of
OCOR-DEV-REM-0073-SUPERVISOR-INPUTS, 14 December 2026. The request at
`51a8bc875c3a109be53f9de380ab110ded04bbc1` has SHA-256
`492bff59107a44ebc745ca7478a4e4a444eba01c6d4be0115e5cded4c3690e18`.
Alignment `d2fdad753892512b994b5badd21f29b15d993101` brings only state from
`ba3547a7916550497f2b8560ba8de5adfb6402b5`. The two inventories above still
give 75 completed and 87 extended heads, 28 matches and 1537 candidate
inputs. Only Q, K and S change. Repeat 0075 and REM-0038 with their full
predecessor commands and fresh measured inputs. Before retaining the six
other triples check commands, predecessors, pairs and inputs at execution
and on the corrected tree. Repeat both inventories before integration.

| Boundary | Positive oracle | Rejection oracle |
| --- | --- | --- |
| Local reader and CI shard | One immutable acquisition per XML per operation, exact suite case count, local optional attributes preserved | I/O, encoding and parse errors, false or absent tests, non-passing or hidden cases, invalid times, duplicates |
| Transferred part | One pytest suite, explicit clean counters, nonempty identities and case times. Suite time optional as in existing fixtures | Missing required fields, negative or inconsistent counts, invalid content |
| Both JSON inputs | One UTF-8 object with unique keys and finite values | Read, decode, recursion, malformed object, duplicate key, invalid duration or shard |
| Aggregator | Independently derive case tuples from the fixture node IDs and compare all six permutations with the original assignment. Only identity succeeds | Keep global missing, duplicated and unexpected diagnoses first. Reject any per-part disagreement before merging or combining coverage |
| CLI | UTF-8 with non-ASCII and at most one BOM, exact merged identities and totals from the checked trees | CampaignError, structured FAIL and nonzero exit. No accepted aggregate |
| Byte proof | Invert only exact, unique and position-bound replacement spans to SHA-256 36c316f033c67fb607d69c94ccef74bdc7bdd4c4168777eeda44223e2dc5eb6f, then apply every historical check | Omission, duplication, move or single byte inside or outside |

Tests in the two authorised reports modules use synthetic inputs for reader
diagnostics only. No generator, lane launcher, selection, timing, workflow,
stack diagnostics or claim changes. Roll back by reverting this delta and
its matching candidate deposits together before integration.

### Supervisor results and per-part counterexamples

Contract `f7091006` precedes RED `875f0b13`. The request reproducer at
`b04ef371` returned the same fingerprint on the aligned supervisor.
Exchanging two XML files attributed 43 cases to Helm. An incorrect
counter produced a merged total of 173 for 75 actual cases. Both are now
rejected before writing the merged file. In the six-way permutation
test only the original mapping passed. Changing the backing files after
acquisition did not change the snapshots used for the merge.

```bash
python -m pytest -q -p no:cacheprovider reports/tests/test_qualifying_campaign_guard.py -k 'test_supervisor_' --tb=short
python -m pytest -q -p no:cacheprovider reports/tests/test_qualifying_campaign_guard.py reports/tests/test_local_lane_campaign.py reports/tests/test_kind_teardown_observation.py ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py --tb=short
```

The first command gave 29 failures and 25 passes before repair, raw
SHA-256 `3ae51a373f49d91182cdb869ee64b15cede3e88f65eaea5d33b8d3f7f7ebb9fc`.
After repair all 54 passed. The second passed 760 tests and 594 subtests
with no skips. Diagnostic outputs are in `artefacts/<sha256>.log`.
`raw_output_redactions` normalises the home prefix to a tilde where
present and removes trailing whitespace from diagnostic lines.

| Observation | SHA-256 |
| --- | --- |
| before | `4676e58587db5b8d70087c67ca41456695ded2c1602cbec82bb1b9862dc85ca1` |
| red | `bfc1b4c86bc16479ccddc7bc93e30213cd2501c94e94ce6c8280e9b07a7d4093` |
| green | `6c4082031334483a3eec2b573b4463f3bc7b1107c6dbcb60e14637fde15e5b59` |
| task-results | `1514cb3015f06d0d057adc41032bc29832a4699d5f975f5d4bf4945315f1156f` |
| assembly | `b61a6626fbfb58773ef9afecdc75b6935cd7681e4e8a2406caa76230e64cc845` |
| counter.log | `13290c89f7b6bd57d33fa1b632cbc073e6e1357889c42b6e7468e6bbabbb8245` |
| check.log | `cdc8706a56c4ee654be9575661c67a78eb325e069cbebd4dfed2e066bbc79bc2` |

Execution commit `694795b318aa3b853f27a05bf4b2b78053382d64`, deposit
`95edebef`. The private daemon ran all four predecessor commands per
record using the development bootstrap and the locked Fuseki image.
Pull budget 100. All eleven services reached READY. The 14 identity
cases and 22 REM-0038 cases matched the collections with no skips.
No residual resources or changed host labels. Both traces reproduced
exactly. Among 592 files, only K and Q for 0075 and S for REM-0038
changed. The other six triples, predecessor digests, commands and 943
inputs matched at execution and on the repaired tree. No drift on the
75 completed tasks. In a detached checkout both selectors agreed, both
pairs passed, missing and modified raw logs were refused, and appending
a byte to K, Q and S produced three findings. Removing the 1516-byte
insertion restored the original G2 manifest.

These are diagnostic and regression results only. The final self-check,
preventive review, full campaign, verification and candidate CI remain
pending. No requirement credit.

## Guard subtest contract before RED

OCOR-DEV-REM-0073-GUARD-SUBTESTS (14 December 2026), option 1,
source b5cb612efea05b59beba37a1b341f6b64a8e3746, SHA-256
`12def36f0945eec32c5ef0c905f4b10fa763235a8e9f80176d6717a63f36e37e`.
Iteration 12 of estimate 4, cycle 0. Codex (OpenAI, PO designation
gpt-6.3-astra). Alignment c93b2c2c on a40f4066 changes only state.
Both inventories return 75 completed and 87 extended heads, 29 matches.
C denotes `reports/tests/conftest.py`. The additional match is

| Record | File | SHA-256 | Action |
| --- | --- | --- | --- |
| `OCOR-DEV-0075-requalified-rem0082-5364b354be5d` | C | `aa70b60467004f7bb899106c2a62112a657a2dbe5cdb91e3d96fdf4d2ba24b94` | Repeat |

Repeat both G2 regressions (C, K, Q and S) under the preceding contract.
Recheck all six remaining triples. Stop on any further head. No other
admission except exact diagnostic deposits under this dossier.

Only `check_junit` for the checkout's `reports/tests/guards_junit.xml`
requires a producer receipt, even with zero subtests. The pytest observer
invalidates the old receipt on startup. It counts passing reports between
setup and teardown for each collected identity, with exactly one ordinary
call. After a successful, complete, unfiltered session and XML finalisation,
atomically publish `.ocor/guards_junit.proof.json` outside Git. Its closed
canonical JSON binds the ordered identities, calls and subtest counts to
the final XML SHA-256 with a checksum over the payload. This detects
corruption and cross-run substitution, assuming a trusted local producer.
It does not authenticate a writer who can replace both files.

The reader checks regular unlinked files, exact schema, ordered identities
and totals from a single snapshot. Return the number of cases. The suite
counter must equal cases plus proven subtests. All other readers and
parts still use strict equality. Real pinned pytest fixtures with zero and
multiple subtests supply the positive oracle. Reject failed, skipped or
interrupted runs, missing, ambiguous, malformed, altered or unrelated
proofs, altered XML, wrong identities or counts, links and cross-part
reuse. Invert only exact new supervisor spans to the previous bytes before
the historical checks and mutate each span. Repeat the complete seven
module validation-closure step. Roll back by reverting the unit together
with its candidate deposits. No workflow, selection or claim changes.

## Guard producer results, cycle 0

Contract 6378cb9e, RED 23f0e5ef, GREEN ae9dd3d4. The six cases in
`test_qualifying_campaign_guard.py` selected with `-k guard_producer`
all failed before the change. The multiple-subtest case reproduced
the incorrect suite error. The unredacted diagnostic SHA-256 was
`49f264e72efe5d5039a59d4660e63d83e058a2e86627a9b5bf33e003d3bf6b4c`.
All six passed after the repair. Focused diagnostics give no credit.
The full validation-closure step at lines 373–381 passed under Python
3.12.11 and pytest 9.1.1. The independent XML and receipt comparison
found 1027 ordered cases, 1027 calls, 618 subtests and a total of 1645.
The four linked modules (guard, lane, teardown and partition budget)
passed 767 cases with 618 subtests. No skip. The historical inversion
starts from SHA-256
`314043f5e6479b94aba31369e396bde827c95032025411e5e51aae799f90e849`
after reversing all new spans. No proof file is tracked.

B2 diagnostic extracts are in `artefacts/<sha256>.log`.
`raw_output_redactions` replaces the home prefix with a tilde and
strips trailing whitespace. The proof extract contains counts and
digests only. The result extract contains the final two lines.

| Observation | SHA-256 |
| --- | --- |
| proof | `659fa46f09486b565ed5ab800304d6316856eef2fff54e1300db2f249dfe1f37` |
| result | `b500e4813b78169c60d29c1d4fc8f469e47dc5bf9ce31006f08d16956515bd8d` |
| red | `27c080e116326d34bd6caa9cda036c5dd5cad67566bdec5b248d29ac8ec6b6a6` |
| green | `19f0988e42f60539e3c326fa7629a3f514d8277a11eb3cdeb795b0f7280958fe` |
| task-results | `b24996a6d8584cbe3be7d67af45762e466a45a3b63b929a90b70732eb66362d2` |
| assembly | `b61a6626fbfb58773ef9afecdc75b6935cd7681e4e8a2406caa76230e64cc845` |
| counter.log | `962bf4e1f23d42c050e9674bb74e3dd35fd2fbbf3d426a0cca4f8687fc46f401` |
| check.log | `198e183e09d17db6f9cadb7acf03d450286804e5019034e1d33652710167f49a` |

G2 deposit 27540891 records fresh measurements from execution commit
`ae9dd3d40739fccabe9a3ea2c9311f9231185266`. The two predecessor
command sets used a private daemon with the locked image. Pull budget
100, eleven typed services READY, 14 and 22 cases matched exactly with
zero skips, no residual resources or changed host labels. Both traces
reproduced. Of 592 files, only C, K, Q and S changed. Both missing and
altered logs and each mutated input were rejected in a detached tree.
Removing 1516 bytes restored the G2 manifest. All six other triples,
commands, predecessors and 943 input bindings matched the previous
candidate and their execution trees. The completed-head drift check
found zero differences in 1697 inputs.

No requirement credit. Pending work includes the full path and cell
self-check, preventive review, qualification campaign, independent
verification and candidate CI. A decision is required for iteration 13.

## Campaign input parity contract, cycle 0, iteration 14

OCOR-DEV-REM-0073-INPUT-PARITY, option 1, 2026-12-14.
The SHA-256 of the decision request at 40a11efb is
`ebd832c635d444f84178739c12d75183134236334f6ba6c07a4b806b15fe834d`.
Codex (OpenAI, PO designation gpt-6.3-astra) aligned 2e976cae with
4dcc75fd at 167c5935. Only the three state files changed. The inventory
again found 75 selected heads, 87 task families and 29 intersections.
All 1537 candidate input bindings and eight predecessors matched.
Only the 0075 candidate measures the two guard tests. Only the REM-0038
candidate measures the generator and supervisor. Repeat both inventories
before integration and stop on additional pins.

| Entry | Positive oracle | Required rejection |
| --- | --- | --- |
| Actions archive and calibration | Direct suites and cases, consistent optional wrapper counts, nanosecond times, distinct parameterised identities | Wrong totals, invalid times at any level, hidden containers, suites, cases or outcomes, ambiguous function key |
| Local reader, part and aggregate | Same tree and identities, local optional attributes retained, measured guard subtests require the existing receipt | Same structural mutations and unreadable input, including a link cycle in either guard file |
| JSON from listings, results, profiles and part files | Unicode scalar round trip and finite binary64 conversion with zero preserved, including signed zero | Isolated surrogates in keys or values, non-finite numbers, nonzero mantissa converted to zero |
| Generator and supervisor CLI | Generated profiles load, four real projections and weight file reproduce exactly | Typed rejection and structured FAIL before accepted publication |
| Historical byte guard | Reverse unique exact spans to supervisor SHA-256 `78207e7439e221a423fc45e84309c900e2d46631263fd0dc82c42fbb57fd644a` | Missing, moved, duplicated, changed span or unrelated byte |

Use generated trees and paired reader checks, decimal arithmetic for the
numeric oracle and fresh disposable CLI outputs. Generator errors are
ValueError and supervisor boundary errors are CampaignError. Keep the
low-level profile constructor's ValueError contract. Preserve all existing
cases, timings, selection, isolation, provenance, CLI options and gates.
Roll back the data changes and admission together by revert.

Stack observation follows in a separate commit. Validate Docker, systemctl
and observer data before use, including UTF-8, shape, types, finite values,
unique identities and required fields. Test process release after signal,
read and wait faults. Required failures remain fatal and diagnostics remain
redacted, explicit and non-blocking. Retain the teardown proof and exercise
positive paths on the real stack. Apply the same exact inversion to these
changes. Perform one final pair of full G2 regression requalifications with
B2 deposits and reversible insertion after both steps, and recheck the six
other triples against their execution trees. No qualification credit here.

### Data-reader results

Contract c1c1ed3a, RED 933a810c, GREEN d1a97178. Python 3.12.11,
pytest 9.1.1. The diagnostic command
`python -m pytest -q reports/tests/test_qualifying_campaign_guard.py -k test_parity_`
returned 1 with 25 failures and 30 passes. The original output SHA-256 was
`3c194ed3fb6de35ed09fc11cc90aaee0eba1699749e054fe662be558038f88bf`.
It returned 0 with 55 passes after the repair and 61 with additional
profile and receipt probes. Before admission, the existing
`GuardReportAdmission` test rejected the changed supervisor. Five exact
spans now invert to 167c5935. Each span has four negative mutations.

The full seven-module validation-closure command at lines 373–381 passed
1089 cases and 638 subtests with zero skips. The receipt and XML agree on
all ordered identities and 1727 total reports. The separate partition
budget module passed all three cases. Regeneration from the four Actions
archives reproduced all four projection files and the original profile
byte for byte. The supervisor read all 2763 function keys.

The following files are stored under `artefacts/<sha256>.log`.
`raw_output_redactions` replaces the home prefix with a tilde and
removes trailing whitespace. The guard summary contains the final
pytest line, reader counts and independent XML and receipt hashes.

| Diagnostic | SHA-256 |
| --- | --- |
| red | `7b8dfb872c742f8784e486340cfe1b303118d04811f008d5d7850217ee7cbd52` |
| guard-red | `4346b48a0dc033d3ba0842d19ce4763c16d1669374f7a077c82e6775c8782c35` |
| green | `f34fc07dd1622e9d239d4abf5d95e9f4f76a0fb803f569948976105ad4e30eef` |
| focused | `7cc3e511320605462bef0cff4ebd2111eb0f133f35624112ed268de4be169ae6` |
| real | `912a091a05fa4186c7391db1f9c197788fe925e0b96a947d974c23403ceb0197` |
| check.log | `4ee646aa5e0f876e768b2484e50907e994a62066cc4a348aef326414f634e35f` |
| budget.log | `46a7acae1858f79ad5fadd6872660ec16e70a9c61e378f865a8acc3c4ba36fc4` |

This checkpoint cannot qualify the candidate. The two test inputs of
0075 and the two script inputs of REM-0038 differ from their candidate
records at ae9dd3d4. Both regressions remain pending until the separate
stack step. The other six candidate input sets still match. No external
review or qualification campaign has been requested for this checkpoint.

### Stack observation contract before RED

Iteration 15, cycle 0, Codex (OpenAI, PO designation gpt-6.3-astra).
On a5892a92 the two inventories against adbd731b give 75 accepted and
87 total heads, 29 intersections. Of 1,537 candidate bindings only the
two tests for 0075 and the generator and supervisor for REM-0038 differ.
The remaining six triples stay subject to the final execution-tree check.

| Boundary | Positive oracle | Fault oracle |
| --- | --- | --- |
| Docker inventory | Each requested ID matches one row, distinct names and IDs, owned labels, typed counters, live running state and unchanged start | CampaignError before use on duplicate, missing, foreign, ambiguous, malformed, non-finite or invalid UTF-8 data |
| kind and systemctl | Two service snapshots per owned node, three distinct named properties, nonnegative ASCII integers, unchanged v2 recovery | Reject invalid properties, types, ownership or runtime history before updating it |
| Health observer | Redacted, bounded, strictly decoded records, valid HTTP 503 and DENY pair only | Diagnostic error or UNCLASSIFIED on broken stream, invalid measurement, truncated or malformed input, no effect on gate |
| Release | SIGINT and optional resume followed by wait, bounded escalation, closed diagnostic pipes | Attempt remaining cleanup after signal, read or wait failure, preserve mandatory failure |
| Guard | Restore d1a97178 SHA-256 100c2c573340c336580ab12316a1566a4b7c7dc1ea2c4742fecc8e1a42a01f6d before data inversion | Reject omission, movement, duplication, edits inside and outside |

Local faults exercise error handling only. Check real stack inventory
twice and read the diagnostic stream on disposable resources. Revert
supervisor, guard admission and tests together for rollback. No change
to cadence, limits, qualification, teardown proof or claims.

### Stack observation results

Codex (OpenAI, PO designation gpt-6.3-astra) is the sole implementer
since the last GO. This is diagnostic work under INPUT-PARITY option 1.
Contract 6f07abf1 precedes RED c229460e. With Python 3.12.11, pytest
9.1.1 and the command below, 76 cases failed and six passed (exit 1).
The SHA-256 before redaction was
`0427d9da93e462872b3b465369b6d9e85a05adedac10e00457a72b9d4b97ccaf`.

`python -m pytest -q reports/tests/test_qualifying_campaign_guard.py -k test_observation_`

On the intermediate repair, supplementary tests from 59ec4664 exposed
loss of the primary error during shutdown (one failure, 90 passes with
`--tb=short`). The first combined run had a syntax error. After that
correction, the byte guard still rejected the changes as expected.
On 1a600e07 the focused run passed 91 cases, exit 0. The guard reverses
25 exact spans to d1a97178. Its four mutations per span and the unrelated
byte rejection ran with all seven validation-closure modules. The JUnit
and receipt matched on 1,181 ordered identities and 738 subtests, zero
failures, errors or skips. All three partition budget tests passed.
Fault injection exercises local error handling only.

Live check on a fresh worktree at 1a600e07, clean shell, with
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
The pinned kind v0.29.0 binary created a disposable ocor-poc cluster
using the v1.33.4 digest from test_ocor_dev_0049.py on a dedicated
Docker network. After attachment to ocor-bootstrap_ocor-bootstrap,
two samples five seconds apart checked inspect_stack and check_stack
against the same initial inventory and inspect_kubernetes_runtimes and
check_kubernetes_runtimes against the same history. Both services were
active and admitted with unchanged PIDs and zero restarts. Two runner
samples were captured and the observer returned zero. The node and
dedicated network were removed, then the CI bootstrap ran with
`--teardown --execute`. No residual resources. This check gives no
credit for a full campaign, the independent review or a requirement.

The files below are in `artefacts/<sha256>.log`. The field
`raw_output_redactions` covers home prefix replacement with a tilde
and trimming trailing whitespace. The two summaries retain only the
final counts and hashes or the live sample records and teardown result.

| Diagnostic | SHA-256 |
| --- | --- |
| red | `bf8fc4c18406f438da80031627429c4680536bb4747212f2afa474cfddbca04f` |
| more | `2994769ebe90c74d4cb74848754e4081ef992afae1a6fb6ed11fab1f5880b1d6` |
| guard-red | `77ac362e2832393c61c690c3a1001099d70d4ef32b105545cec5e32033042eca` |
| focused3 | `6ff8f06f899d471de856697729f2294c9648b984f4fac02fac299d1421d4b2f2` |
| summary | `619816cb279d74fa914c03bba709f7e82c7588b8b5374c2315899c30a590f8d3` |
| budget.log | `fbd0c07dac63f03318e2b6399504502d714be60bb57c0f095198e4f145f3c248` |
| live-summary | `e7e8ece3caec61a4acf9a1a7457253d71b16b15509fc5c66df4511bd7de41c98` |

### Supervisor boundaries contract, 15 December 2026

OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES, option 1, source fa9473ed,
SHA-256 `7018a3dccba7e100a5850353bf1d4dbbc9b4c7ac49afe5b62a7b94700e56d2c1`.
Codex (OpenAI, PO designation gpt-6.3-astra), iteration 17, repair cycle 0.
Alignment b9e21177 with 391166eb changed only the three state files.
The inventories across 75 accepted and 87 extended heads reproduced
29 intersections and the same eight records. Six still match on all
943 bindings at both commits. Only 0075 and REM-0038 need their final
measured regressions after both repairs. Recheck before integration.

| Boundary | Positive oracle | Rejection oracle |
| --- | --- | --- |
| Collection and execution beyond ARG_MAX | The parent hashes its exact ordered JSON bytes. Each child reads once. Its pytest argv equals the direct tail, including non-ASCII and escapes. | Neither child enters pytest on substituted or reordered valid IDs, changed bytes, truncation, unreadable file, malformed UTF-8, surrogate, duplicate key or ID, extra key, empty or mistyped member. Exercise schema faults with matching digests too. |
| CLI | Check-only produces one JSON result and writes nothing. Existing successful shard, aggregate and full commands retain their arguments. | Path cycles, I/O, decoding and launch errors give nonzero exit and JSON FAIL. Replace stale success where execution has a usable output. Observation alone cannot overwrite campaign results. |
| Node in the separate follow-up commit | Listed Docker ID matches full ID, owned name and label, valid networks, running, no OOM and integer zero restarts. Confirm bootstrap and attached phases and a live sample. | Reject incomplete snapshots, foreign or mismatched identities and a Docker restart even when both systemd counters are zero. Compare fixture AST and assertions. |
| Source guard | Invert only single, position-bound, hashed spans to `dc35b05f17fbb2bb4bf83dcfc33cb3303d5d9beccbed2b6ecb7505ba069c31ad` before historical proofs. | Omission, movement, duplication, internal and external edits fail. Record any historical assertion that reads the raw span outside the authorised lines. |

Revert each supervisor change with its tests and guard spans for rollback.
No change to the local lane launcher, selection, partition, deadlines,
systemd probes, teardown proof, workflow, existing evidence or claims.

### Selection and CLI checkpoint

Contract 4b4875ff, RED c4137fe5, implementation 457d0330.
The command `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_boundary_`
returned 1 with 58 failures and two passes on RED, then 0 with 61
passes including the additional check-only success case. SHA-256 of
the original outputs, in order, was
`36b88192b9051ae804246307576d28ca708e260d5a11255aac25eeac71294eae`
and `4059c6adf29d5a639ae5702eae7a1d60e64e4bca3c02a73734f458bfaa40a383`.
These are local diagnostics with intercepted dispatch and injected
file and process faults. They give no campaign or requirement credit.

Running both complete modules with
`python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py reports/tests/test_kind_teardown_observation.py`
returned 1 with 655 passes, 760 passing subtests, zero skips and
one failure. SHA-256 of the output was
`5f2ad3642f730ea03c78825a7a2245c5b6e3a116e48132fa420084743e31928b`.
The actual ARG_MAX case passed. The eight checked spans restore the
exact old supervisor, including the 4,141-byte launcher block. The
raw-source assertion at line 1659 requires that old block even before
inversion. OCOR-DEV-REM-0073-BOUNDARY-ORACLES covers this assertion and
the expected Docker ID in the historical fixture. No change to either
assertion. The node repair, final two regressions and campaign are pending.

The static scanner on 9b18adb2 rejected both in-process executions in
the new diagnostic. The revised test launches the short Python command
as a child, observes file opens with a Python audit hook and records the
pytest entry point and arguments with the existing probe. Rejection
requires a nonzero exit, the expected message and absence of both probe
outputs. Scanner policy and supervisor bytes remain unchanged.

### Boundary oracles and kind admission

OCOR-DEV-REM-0073-BOUNDARY-ORACLES, A1 and B1, 2026-12-15.
Source 26b42cc3f5468dbd697841373a5f1d44d8c4727e, SHA-256
`b6ac0a9dd659a182c56e96d9777c2a845b03c450b9f81dc3937366a67a3b9f6d`.
Codex (OpenAI, PO designation gpt-6.3-astra), iteration 18 of estimate 4,
no numerical limit by PO decision, repair cycle 0. Alignment 1952ac26
contains only state from 8561a207. The two inventories again find 29
intersections across 75 accepted and 87 extended heads. The six other
records still match all 943 bindings at both commits.

1. The launcher appears once in the restored dc35b05f source. Check the
   unique first and last lines, exact offset, length, digest and single
   occurrence in the current source. Check acceptance before moving that
   current block to the end and running all historical mutations.
2. Keep the two inventory cases and their decorators. Restore only the
   owned ID literal in the assertion for the AST comparison. List 12
   characters, inspect 64 and require two service probes to the full ID.
   Exercise both phases, before and after the network connection. Reject
   foreign or inconsistent identity, absent or invalid network evidence,
   invalid state or any Docker restart before entering that container.
3. Invert the node edits by unique checked spans before the historical
   proofs. Exercise deletion, displacement, duplication and changes
   inside and outside the spans. Check both phases against an owned
   pinned kind node on the disposable stack. Fault injections are local
   diagnostics only. Rollback reverts the node change and its guard
   together, then the launcher test. Existing campaign limits still apply.

### Results of A1 and B1 at 181e87756b805eade3a114203211e2774f7bad63

All commands use the runtime environment and the prefix
`python -m pytest -q --tb=short`. Q and K denote the files
`reports/tests/test_qualifying_campaign_guard.py` and
`reports/tests/test_kind_teardown_observation.py` respectively.
The hashes below cover the captured pytest output.

| Revision | Arguments | Exit and observations | SHA-256 |
| --- | --- | --- | --- |
| 1952ac26 | K::Rem0063CiArgvLauncherGuardAdmission::test_every_other_difference_still_fails | 1, count zero instead of one | dce60f9daa4459ce7997327db4c2a577d4b4b072d7a761b72d8220c1c93cce8e |
| 81880df1 | K::Rem0063CiArgvLauncherGuardAdmission | 0, 2 passed and 10 subtests | 7e460687f56af8928078097f45c09d22718832b8e32b0155fd618320c7e5ca82 |
| d2d271fb | Q -k 'boundary_kind_admission or kubernetes_runtime_inventory' | 1, 14 failed and 30 passed | 2df56797f251a7180db9b70bb927f00216b4fb68a9fb2383009e6c5131d36708 |
| 181e8775 | Q -k 'boundary_kind_admission or kubernetes_runtime_inventory' | 0, 44 passed | ac7ae53736b41d67c1d8ae9b3b1edad9a39e6ef507e8a21af5558b215286ef9c |
| 181e8775 | Q K | 0, 698 passed, 790 subtests passed, zero skips | 4e050dbb80517353f539f21c2457a4f09c968d429214fbc3caf3a8d7d4e393ab |

The launcher occupies [25392, 30629) in the live file. The guard checks
13 disjoint spans before restoring dc35b05f. The original source of Q
at b6a70767 has SHA-256
`b2020e7a66ee0b6246dcca33ff44a81854f3275a6af175037a41982370af7ab9`.
Before the appended test only lines 635, 637, 642, 649 and 651 differ.
Parse both files with Python 3.12.11, select top-level test functions
in order and compare names and decorator dumps for the 137 originals.
For each function in order traverse ast.walk, retaining Assert and
calls to attributes raises or fail. Only in this list replace the one
64-a constant at line 642 with node-id. The 349 ast.dump strings joined
with LF without a final newline give the same SHA-256 on both sides,
`5f538ab9b21e502ff565a68ac2af90d08f769c70970fa9bd00605b9f1c29991f`.
Before inversion they differ. The new cases check exact full-ID probes
for containerd and kubelet, and zero probes on every rejection.

The initial CI bootstrap refused an existing local credential file.
After teardown, a fresh detached checkout at 181e8775 ran
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`
in a clean shell. All 11 services were READY. Using kind v0.29.0 and
KIND_NODE_IMAGE from test_ocor_dev_0049.py, create ocor-poc with an
isolated bridge ocor-poc-rem0073-181e8775. The pre-attachment check
requires the standard kind bridge or an OCOR test bridge when the
bootstrap network is absent. This prevents an unrelated network alone
from granting bootstrap grace. inspect_kubernetes_runtimes returned
both services with admitted false. After connecting the control plane
to ocor-bootstrap_ocor-bootstrap two samples five seconds apart showed
admission, active services with positive PIDs and zero restarts,
and 15 stable containers. Live log SHA-256
`7897066612e13dd90eb50e4538f1d2fc9e0980784db594ae64bd2fafc96216db`.
The observer exited zero. The owned cluster and bridge were removed.
Bootstrap teardown reported no residual containers, networks or volumes.
The two measured G2 regressions remain pending. No campaign credit.

### Archive opening contract before RED, 15 December 2026

Iteration 19 of estimate 4, no numerical limit by PO decision, repair
cycle 0. Codex (OpenAI, PO designation gpt-6.3-astra). The state-only
alignment f8d90198 preserves all six unaffected triples and 943 bindings.
The inventory still has 29 intersections on 75 accepted and 87 extended
heads. Only the two G2 regressions remain to be measured.

OCOR-DEV-REM-0073-GENERATOR-DECODING, option 1, requires a ValueError
at generate and a JSON FAIL at the CLI for unreadable archives. The
member reader already translates unsupported compression. Opening
the central directory can independently reject an unsupported minimum
extractor version before either member is read.

Use Python 3.12.11 zipfile as the oracle on stored members. Preserve
the archive digest binding and test the supported maximum and the
first and last unsupported byte values for each member. For every
unsupported version the API must reject with ValueError. Exercise the
CLI on both sides of the boundary, including --execute in a disposable
tree. Rejection must preserve the previous weights and emit no deposits.
Reproduce all four original projections and weights exactly. Revert
the generator change with its added test for rollback. No changes to
the supervisor, test selection, campaign limits or historical cases.

### Archive opening results and generator inventory

Codex (OpenAI, PO designation gpt-6.3-astra), repair cycle 0. Contract
3d4a4d9a preceded the failing test at ccb5a12b. Under Python 3.12.11,
run `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py::test_weight_archive_extractor_version`.
Both cases exposed NotImplementedError before member access. Original
RED SHA-256 `a118dfe0fb1fb006eb2fff26b8745f1fef21697eb3adfbc3517ea2bbdfe6dfd8`.
At 78f53859 both passed. The two full guard modules Q and K above
passed 700 cases and 790 subtests, zero skips. At 74b3efb8
both focused cases also exercised repeated writes and damaged existing
projections. Across both members, 386 extraction version checks matched
zipfile. Unsupported versions 64 and 255 also returned JSON FAIL from
the CLI. The four original projections and the profile reproduced
exactly using the iteration 2 inputs.

SELF-CHECK-PATH-INVENTORY (2026-11-09). Enumerate definitions and call
sites with ast.parse on the seven Python files from git diff --name-only
origin/main HEAD. For the generator select JSON, UTF-8, XML, ZIP, path
reads and resolution, and calls to sources, aggregate_inputs,
checked_samples, document and observations. The generator covers 18
functions and 22 sites. The table references the negative cases with
full pytest selectors. Counts for shared inputs are not additive.
Table under `artefacts/451acf656db2e016a6fbea26e03cb5cd9b6f733a7492d8f1ea1e4f5d36541ac3.json`.
The other modules and final cell scan are pending. This checkpoint
does not qualify the campaign or any requirement.

The logs under `artefacts/<sha256>.log` use the home and trailing
whitespace redactions above.

| Step | SHA-256 |
| --- | --- |
| red | `2bafdd99e490eed7b9d6e2e5cf0b100240a0fd51c54136d49a3ebd847e77b3c4` |
| green | `648f61b28a6ca4eb85ba2122b740c102b9a1ab7253ec32bb3c23bf9e19d5ad8c` |
| qk | `4ec211a0d0d99ae53093d632811b5dd6ba68a9fde0cb48b464665f6e6b16cebe` |
| writer | `3f0757e9439b62915b44675c18703deb8095dfc44e346d7a86d724b0131ff452` |
| real | `a58337ae1796247ddcf3cbae9a8090a14879cf357fb58fbb0bb7bf38831a13fd` |

### Supervisor finalisation contract before RED

Iteration 20 of estimate 4, no numerical limit by PO decision, repair
cycle 0. Codex (OpenAI, PO designation gpt-6.3-astra). The merge at
3b8b0964 changed the three state files only. The two inventories still
identify 75 accepted heads, 87 extended heads and 29 intersections.
All 943 bindings in the six unaffected triples match. The four pending
input differences concern 0075 and REM-0038 only.

INPUT-PARITY option 1, common stack controls, lines 891–1169 at 2e976cae,
requires cleanup even after signal, wait or read errors. The last wait
and sampler export currently precede recorder closure and redaction.
Exercise the supervisor with the existing local failure fixture. Compare
each run to an ordered list of cleanup calls independent of their
success. Cross completion within and beyond the deadline with a failed
stop, sampler join, observation write, recorder finish, either redaction,
combined failures and the intact control. A cleanup error must leave
one FAIL on stdout and in the result, preserve the original rejection
and attempt every remaining release and redaction exactly once. No
intermediate successful result. Health observation stays diagnostic.
Check a real stack separately. Roll back the supervisor together with
its exact byte inversion and the new counterexamples. Keep all earlier
mutants and controls.

This step covers the supervisor's obligations as caller. It cannot
certify that an unsuccessful redaction removed sensitive content or
that a failing recorder released its internal subprocess. Those
boundaries require separate disposition before qualification. No
change to resource ownership, pytest arguments, stack implementation,
workflow, signals, timeouts, admission or sealed evidence.

### Supervisor finalisation results

Contract 23ba4720, tests cf53a0ab, implementation f9061f5d. Codex
(OpenAI, PO designation gpt-6.3-astra), repair cycle 0. With Python
3.12.11 run `python -m pytest -q --tb=short` with
`reports/tests/test_qualifying_campaign_guard.py::test_finalization_attempts_every_release_before_publication`.
All 16 failed before the change (exit 1, raw SHA-256
`7152af97a6813ecfc6cba3167b710852b94663ee6c7a89793dfe72f78e82539d`).
All 16 passed afterwards. The two complete guard modules Q and K ran
717 tests and 802 subtests with zero skips. The first detached test
run inherited ignored SIGINT. The suspended-child test checked the
final process state only. It does not prove prompt signal delivery.
The new guard reverses three finalisation spans to SHA-256
`2e48e2fdf6eb61895a05dbe37126d30397ba2f2143b0e0afce40db726f482fdd`
before the 13 boundary spans. Each new span has four negative mutations
plus a shared external byte change.

Diagnostic control at f9061f5d, clean shell, frozen test and lint extras,
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
All 11 services READY. Use inspect_stack and check_stack before and
after five seconds of SessionRecorder and start_health_observer, then
finish_health_observer and recorder.finish. All 15 containers stable,
observer exited zero, no recorder thread left alive and no ledger
errors. Teardown with the same command plus --teardown left no owned
resources. This is separate from the local failure fixtures.

SELF-CHECK-PATH-INVENTORY (2026-11-09). The updated AST search at
f9061f5d covers 473 definitions and 583 candidate calls across seven
files. The supervisor table under
`artefacts/d6d0931ecf6e5ee536068a2c22e8e157242be25beddb3a07833f9f0e512c745a.json`
maps 66 definitions, 91 call sites, two embedded selection readers and
six explicit finalisation calls. Its 64 distinct test selectors were
checked against collection. OBSERVED describes the cited cases only.
OPEN and REVIEW require follow-up, including direct coverage and
diagnostic failures. A failed recorder termination can prevent its
internal wait. A failed redaction can leave raw output under a directory
uploaded even after failure. The supervisor returns FAIL in those
cases. No claim that these residual risks are closed. No G2 refresh,
final cell scan, review or campaign credit at this checkpoint.

Text deposits under `artefacts/<sha256>.log` use the same home and
trailing whitespace redactions as above.

| Step | SHA-256 |
| --- | --- |
| red | f2f85feeb7d39e5827a3f6e6064dd1242831519fa79f6fd71ca2db15039f6aba |
| green | 21326f9afa0de598f626c77f483f8c4cc4132aaf3a74ec11b1d929e98e85bbc3 |
| qk | d1e426dfcbed359ee33f3bbf2a7ac165e22600d36d70631dbf2c249c88a6767b |
| live/events | addbf48e3d6247f0a000a6d8fa554ae348fc5b9fad20062e68aa4bd4f4f8bda2 |

### Contratto del registratore prima del RED

REM-0073, passo 21 di stima 4, ciclo 0. Implementatore Codex (OpenAI,
designazione gpt-6.3-astra). FINALIZATION-BOUNDARIES del 15 dicembre 2026,
opzione 1, testo 95a9cd01c9607dae9fa1ddecad063de152952885, SHA-256
b6f02643c2878b07d855055764402fb712b87816805b8b999c3fb2b9b300032b.
Merge a1063c388fb720c9f94a583f92d85cd651b02d59 con f36b1c16.
Ripetuti entrambi gli inventari della sezione Pin inventory sulla base
e sul merge, includendo il bootstrap. Fra 75 teste accettate e 87 estese
il solo nuovo percorso, scripts/bootstrap_ci_environment.py, è fissato
dalla sola REM-0038 estesa. Confermate le sei triple senza deriva.
Ripetere 0075 e REM-0038 una sola volta dopo il secondo intervento.

Oracolo indipendente in reports/tests/test_qualifying_campaign_guard.py.
Confrontare le operazioni osservate, il processo, il thread, le pipe e
i file leggibili dal teardown. Nessun test ricava gli esiti attesi dalla
funzione in prova.

| Confine | Esito richiesto |
| --- | --- |
| Nessuna sessione | Nessuna risorsa, nessuna mutazione |
| Prima dell'inventario e fino al deposito | Marcatore esclusivo di cattura incompleta. Il teardown rifiuta anche un ledger precedente. Vietata la sovrapposizione |
| Inventario o Popen falliti | Nessun avvio, errore persistente distinguibile dal guasto dopo la creazione del figlio |
| Costruzione o avvio parziale del thread | Raccogliere il figlio, tentare join se avviato e chiudere entrambe le pipe |
| Stream valido e chiusura ordinaria | Ledger atomico dei soli identificativi attribuiti, senza dati arbitrari. Nessuna risorsa esterna |
| Evento malformato, lettura interrotta o EOF anticipato | Cattura fallita, nessun dato grezzo nella diagnosi |
| Poll, segnale, wait, kill, join o chiusura falliti anche insieme | Tentare le altre operazioni indipendenti, recupero limitato dopo timeout, conservare ogni errore, nessun PASS |
| Scrittura o sostituzione fallita | Nessun ledger parziale consumabile. Il marcatore continua a impedire un falso successo |

I due chiamanti sono main del supervisore e il worker di
run_local_lane_campaign.py. Conservare il formato dei campi di
attribuzione e il riconoscimento dei ledger storici. Controllare anche
un figlio Python locale, Docker events sullo stack effimero e il teardown.
Solo la prova reale riguarda lo stack. Il secondo intervento sulla
pubblicazione dei file richiederà un contratto e un RED propri.

### Risultati del registratore al passo 21

Contratto e232d8c0, prove 14089f7f, 99fe4d4e e 76766481, correzione
72a0835eb7f7a1191fe0d65262d082f568cf2875. Interprete Python 3.12.11,
pytest 9.1.1. Eseguire dalla radice con gli extra test e lint congelati.

- `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_recorder_`
  ha dato 22 fallimenti alla prima esecuzione (exit 1, impronta grezza
  602322498a64ed689977948dc5b14e2ab7170f163806f679b08238636c304c87).
  Due prove incrementali sul codice in lavorazione hanno mostrato
  3 fallimenti su 32 (riuso del registratore e chiavi duplicate) e
  1 su 37 (uscita 143). I due passaggi intermedi non sono commit
  di esecuzione. Dopo la correzione 37 PASS, zero skip.
- `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py reports/tests/test_kind_teardown_observation.py reports/tests/test_local_lane_campaign.py`
  ha dato `1078 passed, 802 subtests passed in 125.93s (0:02:05)`. Il lancio staccato può ereditare SIGINT
  ignorato. Il caso del processo sospeso controlla lo stato finale.
- Prova diagnostica con alimentazione esterna e shell pulita su worktree
  isolato. Eseguire `python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
  Con 11 servizi READY, verificare i 15 container con inspect_stack
  e check_stack prima e dopo cinque secondi di SessionRecorder e
  start_health_observer. Chiamare finish_health_observer e finish.
  Il client Docker 29.7.2 ha restituito 143 dopo il SIGTERM richiesto,
  come nella prova preliminare che ha motivato il terzo RED.
  Uscita già osservata prima del segnale, errore di segnale, 1 e 137
  restano rifiutati. Pipe chiuse, thread terminato, ledger COMPLETE
  senza errori, marcatore rimosso. Ripetere il comando con --teardown.
  Zero container, volumi o reti residui attribuiti.
- La pubblicazione dei file redatti e la coppia di riqualifiche restano
  da eseguire. Nessun credito di campagna, revisione o requisito.

Depositi testuali in `artefacts/<sha256>.log` con home sostituita da
`~` e spazi finali rimossi. I guasti usano solo valori sintetici.

| Passaggio | SHA-256 |
| --- | --- |
| red | fad0a78459986ddc4897b7d46e9788a82700916af01604806023a0b4060b4dc3 |
| red2 | f506378241dc409493b2322cb2d485f929b7ef0c54d6c59fbf7d326b2ce99b3e |
| red3 | bc99a1b4573c60ffdd45c7f39a0aec011c7d930c8db005b2554ebc2d528c8944 |
| green-final | 14ebbd2bb55cadfdd7c87dde7a2a49c8a78d21719b96be97a29daf0e4209debe |
| qk | aed446fab22e50a49bed17738c76aadcc493ef13bd497e70459e8044476b5db4 |
| live/events | 7bf9e973296c859c219ec188d9c1e4972248bb60cf20150288616cc4c28f4682 |
| live/teardown | 46f9cf0720690ac47cfc0e0702ed7d9abc8826721fb08aff552d7c960446501b |

### Contratto di pubblicazione, passo 22 di stima 4, senza limite di iterazioni per decisione del PO, ciclo 0

OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES, opzione 1 del 15 dicembre
2026, seconda correzione. Base f4121c6b dopo il merge di 57060a66.
Codex (OpenAI, designazione gpt-6.3-astra). Inventari di 75 e 87
teste, stessi pin della fase precedente. Restano da rimisurare solo
0075 e REM-0038. Nessun credito prima delle regressioni finali.

L'oracolo osserva argv, descrittori e file, anche prima della fine del
figlio. Usa marcatori sintetici e attese indipendenti dalla redazione.

| Condizione | Esito osservabile |
| --- | --- |
| Comando diretto e launcher oltre ARG_MAX | Stessi argomenti effettivi salvo JUnit temporaneo. Coverage, selezione, raccolta e nomi finali identici |
| Figlio attivo o terminato con scrittore tardivo | Grezzi in directory privata esterna all'output. Nessun descrittore del produttore può alterare la copia pubblicata |
| Esito positivo | Sostituzione atomica dei soli byte redatti. JUnit presente, con identità e conteggi preservati |
| Fallimento pytest, timeout o errore di chiusura | Un solo FAIL. Redazione anche della diagnostica Kubernetes e Docker, nessun marcatore nei messaggi |
| Ambiente assente o illeggibile, lettura, redazione, scrittura o sostituzione fallita, anche con errori di rilascio | Nessun PASS o credito parziale. Nessun grezzo o file parziale pubblicabile. Rilasci indipendenti e cancellazione dei temporanei |
| Osservatore sanitario | Diagnostica separata e non bloccante |
| Deriva del supervisore o delle prove storiche | Inversione esatta degli intervalli prima di normalize_finalization e confronto AST delle sole variazioni autorizzate nelle fixture e negli argv. Rifiuto di blocchi assenti, duplicati, spostati, alterati e di modifiche esterne |

Eseguire le prove di pubblicazione in test_qualifying_campaign_guard.py
prima e dopo, poi i guard storici e le lane, con processi locali reali.
Verificare il registratore, i log e il teardown sullo stack effimero.
Conservare nel dossier gli esiti redatti per digest. Rollback con revert
coordinato di questa modifica, dei test e dei depositi candidati prima
di ogni nuova qualifica. Invariati timer, workflow, gate, sigilli e claim.

### Risultati della pubblicazione al passo 22

Contratto 0a41cb5e. Python 3.12.11, pytest 9.1.1. Codex (OpenAI,
designazione gpt-6.3-astra). Eseguire dalla radice con gli extra test
e lint congelati. I test di guasto usano dati sintetici.

- A fde233ec il comando
  `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_publication_`
  ha dato 20 fallimenti, exit 1, SHA-256 grezzo 744250fd58012c9b6b2ff672a0bdbba616f4a51ffbdda347cdaadac2cbbe0770.
  Diciotto hanno osservato percorsi non privati, due hanno rilevato
  l'assenza del parametro per il JUnit temporaneo. A b194a9ce sono
  cambiati i percorsi nelle fixture e il valore atteso di argv[0] della
  nuova prova diretta. A f69a0537 la prova distingue UTF-8 illecito,
  ambiente vuoto e ambiente variato. Sulla prima modifica in lavorazione
  sono fallite le quattro prove di ambiente vuoto o variato. La copia
  ora verifica anche la stabilità dei valori da oscurare.
- Dopo il primo intervento, 40 casi di pubblicazione e chiusura
  superati. Il comando
  `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py reports/tests/test_kind_teardown_observation.py reports/tests/test_local_lane_campaign.py`
  a d3393590 ha dato 13 fallimenti per perdita della motivazione degli
  errori di aggregazione. Il messaggio generico ora è limitato agli
  errori esterni della parte e della suite intera. A
  19351e441a5838c47fd35cfcd109ef61bdb715ad la stessa suite ha dato
  `1103 passed, 866 subtests passed in 129.02s (0:02:09)`, zero skip. La selezione mirata
  `-k 'test_publication_ or test_finalization_ or test_supervisor_per_part_identities or test_supervisor_unreadable or test_parity_profile_key'`
  sul primo modulo ha dato 54 PASS.
- Il guard inverte 16 intervalli sul testo corrente, con posizione,
  molteplicità e SHA-256. La prova storica degli offset 25392 e 30629
  e del blocco a 808ee7cc opera dopo questa sola inversione. La prova
  di spostamento usa invece il blocco corrente. Sono invariati gli
  altri controlli, incluse tutte le precedenti inversioni.
- La prova AST seguente ricostruisce le fixture e i confronti del
  primo modulo alla base. Oltre all'AST coincidono i byte salvo
  spazi bianchi finali. Le nuove prove richiedono i nomi finali
  esatti e i flag di entrambi i comandi su processi reali locali.

```python
import ast,hashlib,subprocess
from pathlib import Path
base='f4121c6b1df92decedfefef3923ef703dfff4ba5'
p=Path('reports/tests/test_qualifying_campaign_guard.py')
def tree(t):
 return ast.dump(ast.parse(t)).encode()
old=subprocess.check_output(['git','show',base+':'+str(p)])
current=p.read_text().split('@pytest.mark.parametrize("fail_pytest", [False, True])')
assert len(current)==2
text=current[0]
for new,original,count in (
 ('(Path(stdout.name).parent / "runtime_junit_post_approval.xml")','(output / "runtime_junit_post_approval.xml")',1),
 ("(Path(stdout.name).parent / 'runtime_junit_post_approval.xml').write_text(junit_xml(selected))","(output / 'runtime_junit_post_approval.xml').write_text(junit_xml(selected))",2),
 ("(Path(stdout.name).parent / 'runtime_junit_post_approval.xml').write_text(junit_xml(chosen))","(long_output / 'runtime_junit_post_approval.xml').write_text(junit_xml(chosen))",1),
 ('def _direct_pytest_command(output, selection, raw=None):','def _direct_pytest_command(output, selection):',1),
 ('(raw or output) / "runtime_junit_post_approval.xml"','output / "runtime_junit_post_approval.xml"',1),
 ('    raw_dirs = []\n','',1),
 ('        raw_dirs.append(Path(stdout.name).parent)\n','',2),
 ('selected, raw_dirs[0])','selected)',1),
 ('chosen, raw_dirs[1])','chosen)',1)):
 assert text.count(new)==count,new
 text=text.replace(new,original)
assert tree(old)==tree(text) and old.rstrip()==text.rstrip().encode()
print('baseline',base,'restored AST SHA256',hashlib.sha256(tree(old)).hexdigest())
print('historical bytes without trailing whitespace',hashlib.sha256(old.rstrip()).hexdigest())
```

Prova diagnostica in shell pulita con
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
Prima prova a d3393590 con smontaggio riuscito. Al cambio di commit
il riuso della stessa directory è stato rifiutato prima del provisioning
per la presenza del file di credenziali precedente. Nessun credito
per questo tentativo. Ripetizione in checkout nuovo a 19351e441a5838c47fd35cfcd109ef61bdb715ad.
11 READY, 15 container stabili. Con SessionRecorder e osservatore
sanitario attivi, raccogliere le diagnostiche Docker e Kubernetes
in una directory privata e creare un log di prova. Per ciascun file,
con il descrittore in append aperto, aggiungere il primo valore di
_campaign_secrets, fare flush, invocare _publish_report e aggiungere
ancora lo stesso valore al descrittore originario. Verificare che ogni
copia contenga il marcatore di redazione e nessuno dei valori generati.
Dopo cinque secondi ricontrollare lo stack, chiudere osservatore e
registratore. Ledger completo, zero errori e pipe chiuse. Stesso comando
con --teardown, nessun residuo. I file grezzi privati non sono depositi.

Depositi testuali in `artefacts/<sha256>.log` con home sostituita da
`~` e spazi finali rimossi. I risultati intermedi restano diagnostici.
La coppia di regressioni misurate, il controllo complessivo dei percorsi,
la revisione e le campagne restano aperti. Nessun credito per requisito.

| Passaggio | SHA-256 |
| --- | --- |
| red | 744250fd58012c9b6b2ff672a0bdbba616f4a51ffbdda347cdaadac2cbbe0770 |
| red2 | 872d844ac5e5d85681790c8ba78fab2d5a445f9fcf8427071bd02b1fa2e66be7 |
| green-final | 9fee77d066b299d7786e3ede3c9aabdd4d130dc177abde4ba754cd11c218d5e6 |
| admit | 5dd18ecbe78aed98a794c404c403dc2540cdf8b91f420beb1203f8d3bbd890e2 |
| qk-first | 89b802b26970b8e66312cf82ef892c9d79ea50255aed13c7fd7fa76cd6551a26 |
| focused | 4a590e94f2c4cb9d2e56911e8c9d2225b2b9383af534bf6d098d8cef064d2a22 |
| qk | 6d4f423e275c3c55c2a123f81498c3ebee44d46d9655d22db404ca585b09a762 |
| ast | 2402cc8107640c8c9242e690c33170cd53f8c32cc7576469acc5bfab9dd08b21 |
| live-precondition/bootstrap | 9e0267b4e17ec03d77cd515fef730cd672f6df6ed4bb13e1cf3ef94db7f8d8f9 |
| live/events | 16404e93fb7f4fe7cdc11b69ce739d75f864e17ce91415b49d9fa5f0b69cd457 |
| live/teardown | 46f9cf0720690ac47cfc0e0702ed7d9abc8826721fb08aff552d7c960446501b |

### Contratto di proprietà prima dello smontaggio, passo 24

Iterazione 24 di stima 4, senza limite di iterazioni per decisione del PO,
ciclo 0. Implementazione Codex (OpenAI, designazione gpt-6.3-astra).
OCOR-DEV-REM-0073-OWNERSHIP-INPUTS, opzione 1 del 15 dicembre 2026,
testo 7140b4b70823a4f5f0bb1c7e0729da9d8ef7ef01, SHA-256
a64ee385d91770da49429902565d6c20972055b42bef3cd97fc733bc48591af7.
Allineamento 12a70c64f6949811d60b42d871c77e83ed750633 da 641fbcd3
con 56aa9078, solo tre file di stato. Inventario per intersezione dei
percorsi modificati con inputs delle teste, prima tramite select_current_heads
e poi discover_records e select_most_recent. Fra 75 e 87 teste i due file
di questa correzione sono fissati solo da 0075 (test) e REM-0038 (bootstrap).
Verificati 943 legami delle altre sei triple. Ripetere prima dell'integrazione.
Le due regressioni complete, con deposito B2 e supersession, restano
da eseguire una volta sul codice finale.

Oracolo indipendente dal parser. Sul registro di prova con c, v e n,
è eleggibile solo l'identità attribuita, presente, con nome identico,
assente all'avvio. Il test intercetta e confronta l'intera sequenza di
comandi. Niente rimozione implicita di volumi col container. Su ciascuna
osservazione successiva il prefisso già eseguito è irreversibile.
Un ingresso invalido interrompe il percorso con BootstrapError redatto.
Nessun dato letto estende l'autorità. Il ripristino avviene per revert
del delta e verifica manuale dei registri interrotti prima di una nuova sessione.

| Confine | Positivo | Negativo ed esito atteso |
| --- | --- | --- |
| Inventario iniziale e successivi | output vuoto o righe Docker con estensioni | riga nulla o vuota, campo mancante, collisione, errore di lettura, tipo errato, identità ambigua. Nessuna rimozione dipendente |
| Decodifica | UTF-8 e JSON univoco | byte invalidi, doppioni, costanti o esponente non finiti anche annidati. Rifiuto prima dell'uso |
| Attribuzione e deposito | mount anticipato, ripetizioni, rete kind col control plane | associazioni discordi, ID non validi, evento mutilato. Nessuna attribuzione ambigua |
| Registro corrente | COMPLETE senza errori, INTERRUPTED con errori e pulizia limitata, NOT_STARTED con errore senza risorse | campi mancanti o extra, stato incoerente, forme errate anche tardive. Zero comandi |
| Compatibilità | produttore a 28b68c64 senza capture e forma ridotta dei due test storici | registro parziale o risorse senza inventario iniziale. Zero comandi |
| Rilettura | protezione di risorse preesistenti, assenti e non attribuite | altro repository, marcatore, link, nome variato, errore intermedio, residuo. Fallimento conservato anche nel teardown generale |
| Stack effimero | 11 servizi READY, prova su risorse create e attribuite, salute stabile e zero residui | nessun credito da fixture sintetiche o da un avvio fallito |

Perimetro operativo limitato alle righe 126–412 del bootstrap a 641fbcd3
e ai relativi aiuti, con nuovi casi in coda al guard. Restano invariati
i limiti e i controlli di campagna, i workflow, la selezione e i claim.

### Risultati del controllo di proprietà al passo 24

Contratto 096387850a4ad855c6ae199b068ecad20a09c1e2. Unico implementatore dal GO precedente
Codex (OpenAI, designazione gpt-6.3-astra), CLI 0.177.3. Con Python
3.12.11, extra test e lint congelati, dalla radice eseguire
`python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_ownership_`.

- RED a 72fa28471c4a0ac4bcd5a2ffd8e71c3a5d726572, exit 1, 112 fallimenti e 8 PASS.
  SHA-256 grezzo 0f759d68787295158ec702ab43d6107d999b736c51ed85d169d31a002003fc53.
  Righe nulle accettate, collisioni ignorate, rimozioni iniziate
  prima del controllo completo e diagnostica non protetta.
  A 1c938fd7fe4aa47ca97ca076b0cd9d02e82fada0, exit 0 e 120 PASS.
- Secondo RED a a383e89856bc2c77ffff5a93d123f749000a0f51, exit 1, 3 fallimenti e
  123 PASS. SHA-256 grezzo dc7909d08b7a95756e296506df7ac81bf7fabc8b4a406c50bac13e7e93fa574b.
  Due stati impossibili prima dell'avvio e una perdita della diagnosi
  iniziale per guasti concomitanti.
- GREEN a ad5af7dcc4e7a5b3891646582e303aa65a8fbf51, exit 0, 126 PASS.
  Sullo stesso commit, col comando precedente senza filtro e con
  `reports/tests/test_kind_teardown_observation.py` e
  `reports/tests/test_local_lane_campaign.py` in aggiunta,
  1229 PASS e 866 sottocasi PASS, zero skip.
- A 8ecfabcb89f120abcb598adaf2162a27832ac7b7 due controprove sistematiche ulteriori.
  Totale mirato 128 PASS, zero skip. I 697 casi fuori dal filtro
  mirato restano nel guard integrale. L'originale del guard è un
  prefisso identico. Nel bootstrap il prefisso fino alla riga 125
  e il suffisso dalla riga 413 di 641fbcd3 sono identici.

| Percorso | Oracolo indipendente | Prova in test_qualifying_campaign_guard.py | Esito |
| --- | --- | --- | --- |
| Attribuzione | Invarianza delle permutazioni con raddoppio e rimozione dell'owner | test_ownership_permutation_and_duplicate_oracle, 120 ordini con e senza owner | PASS |
| Categorie di risorse | Tabella di verità su 9 bit, sola combinazione 011 ammessa per categoria | test_ownership_removal_intersection_oracle, 512 configurazioni | PASS |
| Letture successive | Prefisso dei tre comandi per fase e classe di guasto | test_ownership_observation_stops_at_fault, 12 casi | PASS |
| Inventario JSON | Stessi 20 errori nei due tipi di riga | test_ownership_inventory_rows, 40 casi | PASS |
| Registro e primo inventario | Nessuna mutazione al primo errore anche nell'ultima categoria | test_ownership_invalid_before_any_removal, 44 casi | PASS |

Sul commit GREEN, da checkout nuovo e shell pulita, eseguire
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
11 servizi READY. Confrontare lo stato dei 15 container con inspect_stack
e check_stack prima e dopo la prova. Creare un volume di controllo prima
di SessionRecorder. Creare quindi una rete interna, un volume dati e un
container con nome ocor-poc-rem0073 seguito da suffisso univoco e con
l'immagine PostgreSQL del lock, nessuna porta pubblicata, entrypoint
/bin/sleep 100, i due volumi montati. Attendere cinque secondi e
chiamare finish. Verificare COMPLETE, identità esatte ed elenco iniziale.
cleanup_session_resources ha rimosso solo i tre oggetti nuovi. Eliminato
il volume di controllo nel finally della prova, inventario identico a
quello iniziale. Ripetuto il comando con --teardown, nessun residuo.
Il volume preesistente viene protetto anche separando la rimozione del
container da quella esplicita dei volumi attribuiti. Le osservazioni
distinte non offrono una transazione Docker contro sostituzioni concorrenti
fra lettura e comando. Rimane il vincolo di una sola sessione di prova.

Depositi diagnostici in `artefacts/<sha256>.log` con home sostituita da
`~` e spazi finali rimossi. Nessun credito qualificante. L'autocontrollo
complessivo e le due regressioni misurate restano aperti.

| Passaggio | SHA-256 |
| --- | --- |
| pins | 44d72140888950f574db7b50669aa7afba4e6bff599851409812a2beb430fec8 |
| six | 5077e48536124f611fc852d32ff6fc109a183c17cdc2a1faba9b960383191445 |
| scope | 93d0e12e4a227531c0a27f5cbaea20ca87864a24b219747fa4c7de5df999cc33 |
| red | 3947753c1687988f776d0352078e3a1a879bbac6b622dd58612f9ce1777c725c |
| green | c956caf1dca18a91cf1d18870f620cc958246dfafebd403fd7d831925b6b26c4 |
| red2 | dc7909d08b7a95756e296506df7ac81bf7fabc8b4a406c50bac13e7e93fa574b |
| green-final | 69a6fe571691978051632cf50f042ee78ec96588db9a8d1843192d4d8f9338b3 |
| qk | a9e6b32f6f095676a3a3469ee7129e82697ef61218f97d1358e8e15623c472a7 |
| focused | 3c6f67b1653e481902b91713b024096ebc4d8fbea1fc7bc72173cf81087501f3 |
| live/proof | 4bfab707d64db533e8e4b9eeb61abfa7cb6f6d778a414cc41d410375d9ca31ac |
| live/teardown | 46f9cf0720690ac47cfc0e0702ed7d9abc8826721fb08aff552d7c960446501b |

## Passo 26 · Contratto delle risposte di provisioning

Iterazione 26 di stima 4, senza limite di iterazioni per decisione del PO,
ciclo 0. Unico implementatore finora Codex (OpenAI, designazione
gpt-6.3-astra secondo ASTRA-63). Decisione
OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES del 15 dicembre 2026, opzione 1,
testo a 51a4aacb826664bd14642bbef02f3440c283f22c, SHA-256
a4c853ce10b49ab11645f5a956aaae131746a38a5dc6567d6951015db8881aaf.
Base 7c81490f4f6c88801b22d40190d244fdfb7670a3, merge di solo stato
8a4fc089f9e4e9cebed457330406f8902e652999. Prima del RED, selezione
con select_current_heads su 75 teste e discover_records con
select_most_recent su 87 alla base. Intersezione di inputs con il delta
identica al passo 25. Sul bootstrap solo REM-0038, sul guard solo 0075.
Ricontrollati tutti i 943 legami delle altre sei triple al merge.
Ripetere prima dell'integrazione. Le due regressioni finali restano
subordinate alla chiusura dell'autocontrollo.

### Consumatori alla base del RED

Inventario con `git grep -n bootstrap_ci_environment -- '*.py' '*.yml'`.
In scripts/bootstrap_ci_environment.py, provision consuma le risposte
alle righe 586–672. main emette l'oggetto finale e l'exit code.
I workflow ocor-delivery-activation (150, 314), ocor-rccad (148, 302)
e ocor-validation-closure (151, 304, 601) acquisiscono log ed esito.
scripts/run_local_lane_campaign.py usa LANE_BOOTSTRAP e bootstrap_summary
(599) per stato, servizi e durata. reports/tests/rem0067_fuseki_probe.py
esegue la CLI. test_fuseki_archive_acquisition.py chiama provision per la
deadline. test_ci_fuseki_archive.py, test_qualifying_campaign_guard.py
e test_local_lane_campaign.py verificano aiuti, comandi e composizione.
run_qualifying_campaign.py usa registratore e diagnostica, mentre
observe_kind_teardown.py importa redact e validate_ocor_development_plan.py
ammette il percorso. Queste interfacce restano compatibili. Il produttore
verify_external_services.py (89–95, 423–438, 484–489) definisce nomi,
righe e stato. Nessuna modifica ai produttori o al teardown.

### Matrice e criteri di arresto

| Ingresso | Positivo e oracolo | Controprove e limite degli effetti |
| --- | --- | --- |
| Lock e ricetta | Lock validati, campi usati tipizzati, identità uniche, FROM e ARG coerenti con il lock | Duplicati, tipi confusi, sorgente diversa, file illeggibile. Nessun uso del valore rifiutato |
| Acquisizione e build | SHA-512 e provenienza coerenti, ricetta copiata identica, log byte per byte anche con UTF-8 invalido | Errore di avvio, attesa, rilascio, copia alterata. Nessuna identità acquisita dopo errore |
| Immagini e CA | Un solo sha256 locale esadecimale a 64 cifre, UID 1000:1000, file locali regolari, profilo scritto identico | Riga duplicata, valore incompleto, alias o scrittura incompleta. Nessun uso a valle |
| Token e JVM | Un campo Token non vuoto, processo Java unico con i due limiti, MaxHeapSize unico a 1073741824 | Campi mancanti, ripetuti o confusi con altri, heap frazionario. Nessuna registrazione dopo errore |
| SPIRE | Un agente ocor.test con percorso SPIFFE valido e lista SVID con identità di controllo. Estensioni valide conservate | Path ambiguo, righe malformate anche dopo la voce attesa, identità assente. Nessun caricamento delle fixture |
| Risposte JSON | UTF-8 scalare, oggetti a chiavi uniche, numeri finiti, anche nelle estensioni | Unicode isolato, overflow, chiavi ripetute a ogni livello, tipi errati. Nessun PASS |
| Salute | Exit zero e PASS, undici righe ServiceHealth esatte e READY con detail oggetto. Invarianza per permutazione | Matrice 11×11 delle sostituzioni, sole diagonali accettate. Undici omissioni, aggiunte e tre stati negativi per nome. Nessun PASS parziale |
| Processo ed errori | Parità della sequenza dei comandi validi con il merge, timeout e tentativi invariati | Errori di lettura, tipo, attesa e diagnostica. BootstrapError privo di dati grezzi, FAIL ed exit non zero. Conservare il motivo primario |

Test sintetici aggiunti soltanto in coda al guard, per il rifiuto locale.
Controllare il prefisso dei comandi fino al guasto. Sulla prova reale
usare checkout isolato, shell pulita, bootstrap_ci_environment.py con
--execute --timeout 600, controllare undici servizi, heap, identità e
stabilità dei container, poi --teardown --execute senza residui.
Rollback con revert dei soli commit di questa correzione prima del
deposito definitivo. Nessuna variazione di soglie, privilegi, ricette,
workflow, sigilli o claim. Nessun credito dai test sintetici.

### Rapporti intermedi e diagnostica · precisazione prima delle controprove

Nel ciclo sui due script alla riga 666 della base, gli stdout sono JSON
secondo initialize_services.py (StepOutcome, run e main) e
load_fixtures.py (FixtureOutcome, run e main). Anche con exit zero
l'insieme dei cinque step e dei due target deve corrispondere al produttore,
senza duplicati e in ogni ordine, con stato PASS ed esiti CREATED oppure
ALREADY_INITIALIZED. Oracolo indipendente per sostituzioni di una riga,
forma dei dettagli, conteggio intero non negativo e digest esadecimali.
Nessun passaggio alla fase successiva in caso di rifiuto.
La diagnostica di errore verifica esito e identità prima di consumare
ps, stats e logs, redige entrambi i flussi prima della scrittura e non
può coprire la causa iniziale. Il log della build rimane una sequenza
di byte. Controllare il round trip di tutti i valori di un byte.

### Risultati del passo 26

Contratti a11e03dc71848bbe5c96686869166353dbd68291 e ee4513e617d09b20a59bbdc6a672bea01b9884e8.
Codex CLI 0.177.3 (OpenAI, designazione gpt-6.3-astra), Python 3.12.11,
extra test e lint congelati. Comando mirato dalla radice
`python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_provision_response`.
Gli altri 825 casi del modulo restano nella regressione integrale.

| Fase | Commit | Exit | Esito |
| --- | --- | --- | --- |
| RED | 5772edc249d497afb6dc3e4da9e7beb46398e49b | 1 | 245 FAIL, 23 PASS |
| GREEN | 843fca434145bccad723ae6ddf215c7cebcd6d4f | 0 | 268 PASS |
| RED rapporti intermedi e diagnostica | b2a33fefef67406515824f8b3702dd046c657f23 | 1 | 26 FAIL, 269 PASS |
| GREEN complessivo | 40d9d5d651d2dea26c1086e7490e1d53790832e4 | 0 | 295 PASS |

SHA-256 dei due stdout con stderr unito, in ordine,
20b926527bdf6a0cb4a7390b7c662fb82f9cc2006fb1ef9bcd22854725c00331 e
44bfc4fc0e8c4bfe4fe70ecab1e05b188e2d8a630364c412b3e14dad656910a3. I due depositi RED riportano le impronte delle
righe di fallimento e il conteggio. Le identità dei casi con valori
sintetici restano fuori dai depositi.

| Lettura | Oracolo nel guard | Risultato sul commit GREEN complessivo |
| --- | --- | --- |
| Rapporto finale | test_provision_response_matrix, 121 sostituzioni con sole 11 diagonali ammesse, 22 aggiunte e omissioni, 33 cambi di stato | 176 PASS |
| Ordine e comandi | test_provision_response_parity, ordine inverso e digest di argv e timeout a tempo fisso prima del RED, escluso chown condizionale dell'host | PASS |
| JSON di salute, agente, SVID | test_provision_response_json, 13 varianti per risposta | 39 PASS |
| Inizializzazione | test_provision_response_intermediate_oracle, 25 sostituzioni | 5 accettate e 20 respinte |
| Fixture | test_provision_response_intermediate_oracle, 4 sostituzioni | 2 accettate e 2 respinte |
| Diagnostica Docker | test_provision_response_diagnostic_reads e test_provision_response_diagnostics | 7 PASS |
| Log build | test_provision_response_binary_recipe_roundtrip | 256 valori ricostruiti |

Sul commit 40d9d5d651d2dea26c1086e7490e1d53790832e4, comando integrale
`python -m pytest -q --tb=short reports/tests/{test_qualifying_campaign_guard,test_kind_teardown_observation,test_local_lane_campaign,test_ci_fuseki_archive,test_fuseki_archive_acquisition}.py` in Bash,
1765 PASS, 866 sottocasi PASS, zero skip. Guard preesistente identico
come prefisso rispetto al merge. In checkout effimeri separati,
da shell pulita, lo stesso comando di bootstrap del contratto ha
restituito gli undici servizi READY e lo SVID atteso, con heap
1073741824, 15 container stabili e zero residui dopo teardown.
Il deposito observations distingue merge, primo GREEN e GREEN finale.
Sono osservazioni diagnostiche. Autocontrollo del delta complessivo,
regressioni finali, revisione e qualifica restano aperti.

Depositi testuali in `artefacts/<sha256>.log`.

| Controllo | SHA-256 |
| --- | --- |
| six | b1688fe71413f7c85756faf4ab94dd53f370fda4c2faefd6a2899b9363737ab0 |
| pins | 00b6a8807575b5e1b4a32bd6275b0a048de8582d5c471ce2264383af32f00cff |
| red.projection | e3f104300c5e5102c44120af2d0f9bf3dd9b9bc0034112f4ae54f8d66b769de7 |
| red2.projection | 660e6e4665709c8c05658b7a8354ead5f9834e4e39b8981a23955dd381949dc6 |
| green | c87998ac82c5576185281a85ef04223f2789eaba1b19a4b36d7c9965b90b6cfb |
| green2 | b8ece4f4607716fcf851151267d2d5f4c5ecbb22da9e9d1595124fc1bb7f307b |
| qk2 | 334fc92a74d85b6ed669a4c67b1736c8d03a08f0c3597cb962b676b779f22f94 |
| observations | 36124cec5b728c31241a7ec4ffed5f74bca9621ab25d33c338b68e42959df669 |
| green2final/live/proof | 32ceb8f2bebad7eb38571db555d2730f3bd32cb0c7e933991d395262c5c516e3 |
| green2final/live/teardown | 46f9cf0720690ac47cfc0e0702ed7d9abc8826721fb08aff552d7c960446501b |

## Passo 28 di stima 4, senza limite di iterazioni per decisione del PO, ciclo 0

Contratto prima del RED, OCOR-DEV-REM-0073-REDACTION-INPUTS del
15 dicembre 2026, opzione 1. Testo a 9ba7363b13e06786d59cc041e37cb9e02c37f0e1,
SHA-256 0c46586fdbf64a29af2748c536f8b2d4e44fee3c9567826ea6b5c337b36aba8d.
Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).
Base 9d977828d2446ab0a123b9206eb5fb62c7492907, merge di solo stato
a5eff8ac3c8eea4c75851a50209c70a97baf0d6b. Le intersezioni dei percorsi
del delta con gli inputs delle 75 teste accettate e 87 estese coincidono
con il passo 27. Per questa modifica si ripetono a fine autocontrollo
0075 per i due test e REM-0038 per il supervisore. Predecessori come
da INPUT-DRIFT. Le sei triple conservate hanno ancora 943 legami validi.

### Inventario e oracoli della redazione

I workflow ocor-rccad, ocor-delivery-activation e ocor-validation-closure
esportano il percorso assoluto locale e il DSN di loopback sulla porta
55433. In scripts/run_qualifying_campaign.py la via FULL e quella SHARD
condividono _run_tests. CHECK_ONLY e AGGREGATE non producono questi log.
Il bootstrap è l'autorità per le sei chiavi generate, la chiave di join,
il percorso SPIRE e la forma del file. Il supervisore lega ogni pubblicazione
alla mappa completa iniziale, compresi nomi e associazioni. Nessuna modifica
a bootstrap, comandi, workflow, tempi, selezione o partizione.

| Consumatore | Positivo | Negativo e osservabile |
| --- | --- | --- |
| _run_tests prima dei produttori | file CI completo privato, esportazioni assenti o esatte | ciascuna omissione, valore vuoto, duplicato, estraneo, percorso, accesso, link, codifica, permessi, DSN o SPIRE errato impediscono la produzione, un FAIL senza conteggi |
| _publish_report per log, JUnit, diagnostica Docker e Kubernetes, osservazioni kind e risultato finale | ordine delle righe irrilevante, sette marcatori oscurati | scambio a parità di lista, sostituzione durante la pubblicazione, errore combinato di processo e cleanup, nessun marcatore negli artefatti o nei flussi |
| start_health_observer, anche con due argomenti da run_local_lane_campaign dopo lane_service_environment | impronta SHA-256 del JSON ordinato compatto della mappa, solo ambiente privato del figlio | nessuna impronta in argv, ambiente globale, output, errori o processi successivi |
| run_health_observer prima del campionatore e di Docker | acquisizione locale completa coincidente, journal oscurato | ambiente assente, difforme o file non valido producono solo indisponibilità diagnostica, zero letture Docker, nessun veto sulla campagna |

Oracolo indipendente su marcatori sintetici e tutti i byte pubblicabili.
Prova su stack effimero con bootstrap CI da shell pulita, timeout 600 s,
teardown verificato. I guasti locali non danno credito di conformità.
Nel guard di campagna solo costruzione della fixture e ambiente
in stub_completed_campaign, inversione AST alle 238 istruzioni di modulo
e ai 12 chiamanti originari. Nuove prove in coda. Nel guard kind inversione
puntuale prima di normalize_publication, impronte, conteggi, posizioni
e mutazioni interne ed esterne. Preimmagine SHA-256 del supervisore
482910bd80be00f2dd73c6a1e32fa17498341cac992c89acb551b659a0cb2311.
Rollback per revert del delta e dei suoi test insieme. Depositi testuali
in artefacts per digest, ammissioni esatte nel piano. Claim invariati.

### Risultati della redazione al passo 28

Contratto 1b6ff4fa. Con Python 3.12.11, extra test e lint congelati,
il comando `python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py -k test_redaction_`
a 1072b6e6 ha dato 24 FAIL e 12 PASS. In tutti e sette i casi di
omissione il controllo dei byte ha rilevato il marcatore sintetico.
Primo GREEN d5a5fd88. Il controllo dei tipi ha poi segnalato un nome
non esportato. Ora i valori provengono dalla mappa chiusa già convalidata,
escluso il solo percorso SPIRE. A 00304c13 con lo stesso comando e
`-k test_redaction_observer_change_after_start` due FAIL su due.
Il controllo in apertura lasciava scoperto il cambio fra due letture.
Sul commit b15120cd26340c3e04eb5e07c2df23b5fbf0d877 l'osservatore
verifica la mappa prima delle interrogazioni e delle scritture, e al
primo errore sospende la raccolta dei contenuti. La perdita del canale
diagnostico resta separata dall'esito dei test. La prova copre le
riletture, senza ipotizzare un blocco atomico del filesystem fra esse.

Sul commit cd36575ac898100c8aa0e64584e69926c9249d66 il primo comando
ha dato 39 PASS. L'oracolo test_redaction_binding_oracle confronta la
serializzazione JSON canonica di tutte le 40320 permutazioni con una
sola impronta calcolata in memoria, distingue le 28 trasposizioni di
valori e confronta i 256 sottoinsiemi con la validazione del bootstrap.
La fixture ripristinata per AST coincide con quella iniziale nel modulo
storico. Il guard kind inverte solo gli intervalli autorizzati.
In Bash, `python -m pytest -q --tb=short reports/tests/{test_qualifying_campaign_guard,test_kind_teardown_observation,test_local_lane_campaign,test_ci_fuseki_archive,test_fuseki_archive_acquisition}.py`
ha dato 1802 PASS al primo GREEN, 1804 PASS al secondo e
1805 passed, 950 subtests passed in 83.27s (0:01:23) all'aggiunta dell'oracolo.
Nessuno skip. Nessuna somma fra esecuzioni.

Prova operativa a d5a5fd88 e b15120cd su checkout nuovi con umask 022
e credenziali effimere, da shell pulita. Comandi
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`
e `python scripts/bootstrap_ci_environment.py --teardown --execute`.
Undici servizi READY e 15 container nello stack. Verificati su disco
i due ingressi esportati come in CI. In un secondo checkout identico,
profilo sintetico privato con sette marcatori distinti e percorso SPIRE
locale. _publish_report oscura i sette valori e respinge ognuna delle
sette omissioni senza pubblicazione. Il processo start_health_observer
riceve un evento unhealthy reale da un container di prova ocor-poc-rem0073
isolato senza rete con l'immagine Python fissata in compose.profiles.yaml,
healthcheck false ogni secondo e un tentativo. I sette marcatori del log
Docker risultano oscurati nel journal. Un figlio con file incompleto e
uno con chiavi scambiate terminano senza journal, con sola indisponibilità.
Container rimosso e teardown senza residui. Nessun dato di autenticazione
o impronta della mappa conservati. Nessun credito qualificante.

Depositi in `artefacts/<sha256>.log`. I RED conservano digest grezzo,
exit code, nomi delle funzioni senza parametri e conteggi. Restano da
completare autocontrollo trasversale e riqualifiche 0075 e REM-0038
prima della revisione preventiva.

| Passaggio | SHA-256 |
| --- | --- |
| pins | 00b6a8807575b5e1b4a32bd6275b0a048de8582d5c471ce2264383af32f00cff |
| final-six | 83adfa96d7c1ca84ddc9afe86f528ef05cd8038dad616abaa0a658da4f5793ca |
| red.projection | ff6230c18058a07236ce6d0b35ea20a2b2f09ff159a7fb17f3f1b0d197a75758 |
| red2.projection | 76d4bd9c3f9e21aed139c96d2e399d5d4623a2a0f046b1a63e8d7a5749509dc7 |
| green | 3f8b4d9e2d7d94ed500afc62b8ad6f67588a30842c0655063abd04ad8ba8cd4b |
| final | 125872e0e81613a2f9db709dd5365855cd8344a3211248c9218b2850c1962ce1 |
| oracle | 9f4039c592078c1d67d4c50deb091c235e1b3867624fce7411ce043508c952cb |
| complete | 11460b99a77fa989b3b0f17667f9ed11edc61e7356663430d27a72e57e14048c |
| livefinal/proof | 4f31d2d850a391c6fa2bfc3399f6a6f444452c8c5179eb9611ca905486cfd7a2 |
| livefinal/teardown | ad016c68db4b29d6fcb3b5ed48d61165937639f5a25ceaa6a6c05bdcc295fb3a |

## Step 30 · Lock admission contract, 16 December 2026

Iteration 30 of estimate 4, without a numerical iteration limit by PO decision,
repair cycle 0. Implementer: OpenCode, model `opencode-go/deepseek-v4.1-flash#max`,
provider DeepSeek. This iteration takes over the unit from Codex (OpenAI,
`gpt-6.3-astra`), which implemented iterations 1–29, under `OPENCODE-RUOLI`
(2026-12-16). The handover rechecked the published branch HEAD, the decision
text and digest, the merge result, both normative checksum and harness results,
the two pin inventories, the preserved bindings and the inherited working tree
before writing anything. No earlier implementer or provider is removed from the
unit declarations.

Authority: `OCOR-DEV-REM-0073-BOOTSTRAP-LOCK-BOUNDARIES` (15 December 2026),
option 1, text at
`979dc3124aafa4d603cc2b6d1bb5147d54f2846a` (SHA-256
`421beb12e114ae189807a0371d2f12420620952daf0ffbe9cdec09dad82fedc4`); the
disposition is recorded on branch
`governed/decision-request-rem0073-bootstrap-lock-boundaries` at
`67b17f63c5a53af6a6ac72fd41529777c713d2c2` (status `DECIDED_BY_PO`). The
decision adopts option 1 and its common constraints. Option 1 extends this
unit only for the two lock entry points in `scripts/bootstrap_ci_environment.py`
and supersedes the earlier exclusions of `BOOTSTRAP-RESPONSES` and
`REDACTION-INPUTS` for those entry points only.

### Handover checks and realignment

- Published candidate head before this iteration: `5635833ca313aa70aebe9e6f18a7b7fe4093d810`.
  Non-destructive merge of `origin/main` `6aa6d6d2f5b3a5c0ec3554927349331c7128ddbb`
  gives `688971a3b3e084c306e24615ba2c350316d206a7`; it changes only the three
  state files (`EXECUTION_STATE.json`, `MODEL_HANDOFF.json`, `ITERATION_LOG.md`).
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK. In a detached worktree at
  the merged head, `scripts/verify.py --json` with the frozen runtime extra:
  14 PASS, 0 FAIL, 0 NOT_EXECUTED; the generated report was restored.
- Pin inventory at `688971a3` with `select_current_heads` over 75 accepted heads
  and `discover_records` plus `select_most_recent` over 87 extended heads,
  intersected with the paths this step can change
  (`scripts/bootstrap_ci_environment.py`,
  `reports/tests/test_qualifying_campaign_guard.py`,
  `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`): accepted 1
  (`OCOR-DEV-0075` fixes the guard test); extended 2 (adds `OCOR-DEV-REM-0038`
  for the bootstrap script). No other pin, no new pin. Inventory stdout
  SHA-256 `ef59a169a7ea65738435f6708caa07f94d94e9d2046b34b02675b37691d6a4d7`.
- Preserved triples at `688971a3` (`step28/six.py`): the six unaffected
  requalification triples still match all 943 input bindings. Stdout SHA-256
  `56d270927b82aec4fc40e2e5c5088b43854ef547e9a88fccf5ab3f7a0d160029`.
  Only `OCOR-DEV-0075` and `OCOR-DEV-REM-0038` still require their single final
  measured regressions after the self-check.

### Consumer inventory before RED

`git grep -n bootstrap_ci_environment -- '*.py' '*.yml'` and the module's
definition scan identify these consumers. This step changes only the two lock
entry points, the `main` error translation and local helpers in
`scripts/bootstrap_ci_environment.py`.

| Consumer | Uses | Effect of this step |
| --- | --- | --- |
| `main` CHECK_ONLY (`--execute` absent) | `validate_locks(repository)` then prints `{mode, status, errors}` | Now admits locks and recipe with the shared strict local validation; failures emit JSON `FAIL` and exit 1 without traceback or raw content |
| `_provision` before provisioning (execute mode) | `validate_locks(repository)`, later `_recipe(repository)` | Now admits locks and recipe before any Docker command; expired deadline keeps precedence; reread lock bytes must equal admitted bytes |
| `_recipe` | rereads `infra/services.lock.json` and `infra/fuseki/Dockerfile` | Optional admitted services bytes; rejects changed bytes before use; unchanged return shape |
| `main` execute error path | catches `BootstrapError`, `OSError`, `ValueError`, `SubprocessError` and runs diagnostics | A `_LockRejected` lock/recipe admission failure prints JSON `FAIL` and exits 1 without diagnostics or Docker calls; other failures unchanged |
| `ocor_bootstrap_lib.validate_locks` | shared library, unchanged | Still called with all its refusals; never modified |
| `bootstrap_development_environment.py` (line 93), `preflight_environment.py` (line 75), `verify_external_services.py` (line 477) | other direct consumers of `validate_locks` | Unchanged |
| `run_local_lane_campaign.py`, `rem0067_fuseki_probe.py`, workflows, `test_fuseki_archive_acquisition.py`, `test_ci_fuseki_archive.py`, `test_local_lane_campaign.py`, `test_qualifying_campaign_guard.py`, `test_bootstrap_lock_validation.py` | depend on CLI output shape, command sequence, timeouts and typed errors | Success shape, valid command order, budgets, retry and teardown unchanged; new tests append only to the tail of the guard |

### Lock admission contract and acceptance matrix

The strict local admission runs on raw bytes before any conversion. Both lock
files must be regular non-symlink files with link count 1. Each must decode as
strict UTF-8 and equal the canonical JSON bytes (`indent=2`, sorted keys,
trailing LF). Parsing rejects duplicate object keys at every depth, non-finite
numbers (`NaN`, `Infinity`, `-Infinity`, overflow), and any lone surrogate; valid
Unicode scalar pairs are accepted. Before any field use, types and closed shapes
are checked with exact JSON types (a boolean is never accepted as an integer or
as `official_source`): root keys, schema version `"1.0"`, host architecture,
acquisition timestamp, provider-specific tool fields, image/build modes,
patterns for ids, sources, images, digests, version arguments and patterns, and
build recipe fields. The exact identity sets are the nine tools and fourteen
services of base `6dfc2caf7e9f211ba1013bcbc9df4124b7283992`:
tools `docker, git, github-cli, java, node, python, ruff, typescript, uv`;
services `fuseki, kafka, keycloak, opa, openbao, postgresql, qdrant, seaweedfs,
spire-agent, spire-server, temporal, temporal-admin-tools, terminusdb, typedb`.
List order is free; missing, extra, duplicate, substituted or mistyped
identities are rejected. `validate_locks` is then called and every non-empty
refusal is rejected. After that, both lock files are reread and compared byte for
byte with the admitted bytes. `_recipe` checks the Fuseki recipe (regular
Dockerfile, exact `FROM` base image and `ARG FUSEKI_SHA512` lines, locked build
formats) without invoking Docker; when passed admitted services bytes it
compares its reread services lock against them. In provisioning, `_recipe` is
validated before the first Docker command and the copied build-context Dockerfile
is still compared with the admitted recipe bytes. Lock and recipe admission
errors use the typed `_LockRejected` subclass of `BootstrapError`; success
shapes, valid command sequence, deadlines, retry budget and teardown are
unchanged. `budget()` is checked before lock admission so an already expired
deadline keeps the precedence required by
`reports/tests/test_fuseki_archive_acquisition.py` lines 326–333.

| Entry point | Positive oracle | Rejection oracle and limits |
| --- | --- | --- |
| CHECK_ONLY CLI | Base locks and recipe (any order of the two item lists) give exit 0, `{mode: "CHECK_ONLY", status: "PASS", errors: []}`, no mutation, no Docker call | Missing, unreadable, non-regular, symlink, hardlink, directory, invalid UTF-8, syntax, non-canonical bytes, root/type/shape errors, duplicate keys at any depth, lone surrogate, non-finite numbers, empty/extra/duplicate/substituted identities, invalid recipe: exit 1, JSON `status: FAIL`, no traceback, no raw content, files unchanged |
| Provisioning admission | Valid admitted inputs reach the existing command sequence and hash parity; expired deadline keeps its error; recipe bytes and admitted services bytes are used | Same malformed matrix in execute mode gives typed `BootstrapError` / JSON `FAIL` and no Docker command before rejection; change between admission reads, reread services mismatch, recipe mismatch or change of build-context Dockerfile rejects before use; combined faults keep typed failure |
| Independent oracle | Literal base identity tuples; reverse, rotations and deterministic random permutations accepted; valid Unicode scalar pair accepted | Every single omission and identity substitution rejected, plus duplicate entries and duplicate ids; identity sets never derived from production helpers |
| CLI local copies | Real script on local git-initialized copies, both valid and invalid inputs, snapshot equality before/after | Every reproduced variant of the decision request (2 locks × 13 variants) yields the expected exit and JSON; none yields traceback or improper PASS |
| Live disposable stack | Clean shell, isolated checkout, `bootstrap_ci_environment.py --execute --timeout 600`, 11 services READY, 15 containers stable, then `--teardown --execute`, zero residual resources | Diagnostic only; no requirement or campaign credit |

Tests are appended only at the tail of
`reports/tests/test_qualifying_campaign_guard.py` with full pytest selectors.
The independent oracle for identities and permutations is built inside the tests
from literal tuples and the two lock copies. Planned test functions:
`test_lock_cli_entry_matrix`, `test_lock_execute_rejects_before_any_command`,
`test_lock_strict_document_mutations`, `test_lock_nested_json_and_canonical_failures`,
`test_lock_identity_oracle`, `test_lock_variation_between_reads`,
`test_lock_unavailable_inputs`, `test_lock_combined_faults`,
`test_lock_recipe_consistency_both_modes` and `test_lock_reproduction_digest`.
Rollback reverts the bootstrap helper/entry-point edits, the appended guard tail,
the README/artefact deposits and the exact plan allowlist admissions together.
No change to `ocor_bootstrap_lib.py`, other consumers, locks, images, workflows,
selection, existing tests, thresholds, sealed evidence or claims.

### Step 30 results: RED, GREEN, CLI and disposable stack

Contract `a484d4ca`, RED tests `caec23ba`, GREEN implementation `3b01c88e`,
followed by a non-destructive alignment merge `cc08db96` of `origin/main`
`3ddc1e81` (state files only). Implementer: OpenCode, model
`opencode-go/deepseek-v4.1-flash#max`, provider DeepSeek. `OPENCODE-RUOLI`
(2026-12-16): the previous implementer of this unit was Codex (OpenAI,
`gpt-6.3-astra`, iterations 1–29); both providers remain declared. The
decision request disposition is on branch
`governed/decision-request-rem0073-bootstrap-lock-boundaries` at `67b17f63`;
the interrupted state sync PR #1038 that registered it was integrated as
`3ddc1e81`.

RED used the frozen runtime `ocor-runtime/.venv/bin/python` (Python 3.12.11):
`python -m pytest -q --tb=line -p no:cacheprovider reports/tests/test_qualifying_campaign_guard.py -k 'test_lock_'`
on `caec23ba` with the old bootstrap script: exit 1, 98 failed, 120 passed,
1159 deselected in 1.05s. Raw output SHA-256
`de938cd9de75fcbb62b8103b183a819ea3b2f9d7d2e924da896f5e1bd0a30ad7`.
The failure classes were the eight tracebacks without JSON (missing, invalid
UTF-8, syntax and non-object root for both locks), twelve improper PASSes
(empty list, numeric id, lone surrogate and the three non-finite numbers for
both locks), unchecked recipe in CHECK_ONLY, missing lock error translation in
execute mode, and absent or incorrect read-consistency rejections.

GREEN on `3b01c88e` with the same command: 218 passed, 0 failed, 0 skipped in
3.35s. Related regression with
`reports/tests/{test_qualifying_campaign_guard,test_bootstrap_lock_validation,test_fuseki_archive_acquisition,test_ci_fuseki_archive,test_local_lane_campaign,test_kind_teardown_observation}.py`:
2032 passed, 952 subtests passed, zero skips in 88.03s. `ruff check` on the
changed script and test module and `mypy` on `scripts/bootstrap_ci_environment.py`
both exited 0. The reproduced decision-request matrix (26 cases) is deterministic
across two runs and gives 2 PASS, 24 FAIL, zero NO_JSON and zero tracebacks.

Disposable stack diagnostic, clean shell, detached worktree of `3b01c88e`,
`umask 022`, frozen runtime synced offline, archive copy SHA-512
`ba65f5867d2d4741b2ed9e2af5a0d4fbb447909894ab2a0c6bc4dac8997f4fe339c87b13c48d45d054977769f0f8bf763ea346b1f7792d5cdc458041bd43a132`
checked before use. `scripts/bootstrap_ci_environment.py` CHECK_ONLY returned
exit 0 with `{"mode": "CHECK_ONLY", "status": "PASS", "errors": []}`.
`scripts/bootstrap_ci_environment.py --execute --timeout 600` returned exit 0
with 11 services READY and 15 containers. `scripts/bootstrap_ci_environment.py
--teardown --execute` returned exit 0 with zero residual containers, volumes
and networks. The governed `ocor/jena-fuseki:6.2.0` image ID was unchanged
before and after (`sha256:f5a11814be3a91bccb54a38afc1e0bfceeb9bacd6071a3d06741aae5ff8940c1`).
This is diagnostic only: no qualification, requirement or campaign credit.

Self-check rows for the step 30 delta (SELF-CHECK-CHECKLIST, CLASS-COVERAGE,
TEXT-FORM-AND-PORT-ANSWER-CLASSES, SELF-CHECK-ORACOLO):

| Path | Reads and checks | Negative tests covering the class | Oracle / residual |
| --- | --- | --- | --- |
| `scripts/bootstrap_ci_environment.py::_lock_strict_json` | Lock files as bytes: strict UTF-8, unique keys at any depth, finite numbers, Unicode scalars, canonical bytes | `test_lock_nested_json_and_canonical_failures` (28 cases), `test_lock_accepts_valid_unicode_scalar` (2), `test_lock_reproduction_digest` | Independent test generation with Python `json` and literal canonical oracle; invalid UTF-8, duplicate keys, `NaN`/`Infinity`/overflow, lone surrogate and control characters rejected; valid surrogate pair accepted |
| `scripts/bootstrap_ci_environment.py::_lock_root`, `_lock_ids`, `_lock_tools`, `_lock_services` | Closed root/tool/service shapes, exact JSON types before conversion, formats, unique identities, exact base sets of 9 tools and 14 services | `test_lock_strict_document_mutations` (96 cases), `test_lock_identity_oracle` | Independent oracle on literal identity tuples; every single omission, substitution, duplicate and cross-set replacement rejected; reverse, rotations and seeded random permutations accepted |
| `scripts/bootstrap_ci_environment.py::_admit_locks`, `_verify_admitted`, `_admit_recipe`, `_recipe`, `_check_bootstrap_locks` | Reread equality of admitted lock bytes, preserved `validate_locks` refusals, recipe consistency without Docker, typed `_LockRejected` | `test_lock_variation_between_reads` (7), `test_lock_unavailable_inputs` (9), `test_lock_combined_faults` (5), `test_lock_execute_rejects_before_any_command` (24), `test_lock_recipe_consistency_both_modes` (16), `test_lock_recipe_consistency_valid_check_only` (2) | Independent fixtures from local lock copies; x7 read variation, 23×23 unavailable/symlink/hardlink/link errors, combined faults, no mutation and no Docker call before rejection |
| `scripts/bootstrap_ci_environment.py::main`, `_provision`, `_admit_recipe` error translation | CHECK_ONLY and execute JSON `FAIL`/`PASS`, exit codes, no traceback or raw payload, expired-deadline precedence, no diagnostics on lock failure | `test_lock_cli_entry_matrix` (26), `test_lock_reproduction_digest`, `test_lock_cli_repository_unavailable`, `test_lock_execute_rejects_before_any_command`, `test_lock_combined_faults` | Real CLI on local git copies and in-process modes; 2 PASS/24 FAIL deterministic; expired deadline test unchanged and passing |

Deposits, content-addressed under `artefacts/<sha256>.log`; `raw_output_redactions`
home prefix replaced by `~` and trailing whitespace removed in live logs, none
needed in the other logs:

| Passaggio | SHA-256 |
| --- | --- |
| red.projection | cc4b17d7e221c12a31546f9ca3006a9b51540bac02d47b25c1a07de966fac52a |
| green | 7f6fc8871512d0070541bfa318092bf6c864436457fddec5bca3bcd5a640c381 |
| related | f0ddad38fec9f916c7f6b88175ba8fbd17538472391a10ac94edbe4e1700a75a |
| inventory | ef59a169a7ea65738435f6708caa07f94d94e9d2046b34b02675b37691d6a4d7 |
| six | 56d270927b82aec4fc40e2e5c5088b43854ef547e9a88fccf5ab3f7a0d160029 |
| live.check | 46223f65be4a0cb79fdb8491f58e30108f153f448961718054a262b4acd74311 |
| live.bootstrap | fc033a1790304b7a8017cfb6701bcbf5c15cb901f455a483ce2eb8b37f59b249 |
| live.teardown | ad016c68db4b29d6fcb3b5ed48d61165937639f5a25ceaa6a6c05bdcc295fb3a |

Remaining before preventive review: complete the full cross-delta self-check
table and mechanical cell scan, then the single final measured regressions of
`OCOR-DEV-0075` and `OCOR-DEV-REM-0038` (expected after this fix: 0075 fixes
`reports/tests/test_kind_teardown_observation.py` and
`reports/tests/test_qualifying_campaign_guard.py`; REM-0038 fixes
`scripts/bootstrap_ci_environment.py` and possibly the two requalification
scripts only if their measured inputs changed), recheck the 943 bindings and
run the local pre-campaign gate before requesting the preventive review.

## Step 31 · Cross-delta self-check table and final measured G2 regressions

Iteration 31 of estimate 4, without a numerical iteration limit by PO decision,
repair cycle 0. Implementer: OpenCode, model `opencode-go/deepseek-v4.1-flash#max`,
provider DeepSeek, under `OPENCODE-RUOLI` (2026-12-16). Previous implementers
remain declared: Codex (OpenAI, `gpt-6.3-astra`, iterations 1–29) and OpenCode
(DeepSeek, iteration 30). The branch was realigned with `origin/main` `824a7648`
non-destructively: the merge at `7cde79b7` changes only the three state files.
The candidate does not carry state.

### Full cross-delta self-check table and mechanical scan

The inventory was repeated on the aligned code with
`python ~/.ocor-codex/rem-0073/step31/extend.py`: 8 changed Python files,
670 definitions, 1,149 candidate data-consumer calls, and 385 table rows; the
inventory output SHA-256 is
`0fb3472038bb9fb894e0fe038cf31f3190bb52382d338ed4fa48908dabc21aa4`.
The complete table is the content-addressed artifact
`reports/assurance/OCOR-DEV-REM-0073-RCCAD/artefacts/4f0e3674a5984883ded50afe4ea8deab0f5b5bdea16b4bb23f1185827a135581.json`
(SHA-256 `4f0e3674a5984883ded50afe4ea8deab0f5b5bdea16b4bb23f1185827a135581`),
committed at `cc1164cb83dd9fb147a49931f3915711fc0df9a6`. It covers the eight
files `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py`,
`reports/tests/conftest.py`, `reports/tests/test_kind_teardown_observation.py`,
`reports/tests/test_qualifying_campaign_guard.py`,
`scripts/bootstrap_ci_environment.py`, `scripts/generate_campaign_weights.py`,
`scripts/run_qualifying_campaign.py` and `scripts/validate_ocor_development_plan.py`.
The two earlier partial generator and supervisor checkpoints remain historical;
this table is the full unit table (SELF-CHECK-CHECKLIST, CLASS-COVERAGE,
PATH-INVENTORY, ORACOLO, TEXT-FORM-AND-PORT-ANSWER-CLASSES).

The mechanical cell scan
`python3 ~/.ocor-codex/rem-0073/step31/scan.py reports/assurance/OCOR-DEV-REM-0073-RCCAD/artefacts/4f0e3674a5984883ded50afe4ea8deab0f5b5bdea16b4bb23f1185827a135581.json`
ran on head `cc1164cb83dd9fb147a49931f3915711fc0df9a6`, exited 0 and
collected all 276 cited pytest selectors with `pytest --collect-only -q`.
Result: 385 rows, 1,925 cells, PASS 1,540, N/A 385 (all with a reason and only
for normative records outside the kernel), FIXED 0, errors empty, status PASS.
Output SHA-256 `c9e14c4ae62c05afab324dbcc1a2b6bab840ff9e2eac8117b016510c06ef7b14`.
Every row declares file, function, paths, observed controls, tests and oracle or
explains why no dedicated differential oracle exists; stored-data paths never use
N/A for decoding, types or finite numbers.

### Final measured regressions of OCOR-DEV-0075 and OCOR-DEV-REM-0038

Both regressions ran once in the same clean-shell private Docker daemon on
execution head `7cde79b7b1c75c58f2b38176fa1dc82b0491e26d`, with detached
checkout, the governed Fuseki image ID unchanged
(`sha256:f5a11814be3a91bccb54a38afc1e0bfceeb9bacd6071a3d06741aae5ff8940c1`),
all 11 services READY and zero residual containers, networks or volumes after
teardown. The pull budget probe before execution read 100 remaining at
`2026-12-16T18:26:22.853185+00:00`. The measured-input trace reduction is the
A1 rule of `EVIDENCE-INPUTS-AND-RETENTION` (2026-12-02): 314 input entries for
0075 (313 files plus `inputs_tree`) and 280 for REM-0038 (279 files plus
`inputs_tree`), with the same trace digests as the predecessor records for the
unchanged executed file population. The commands are exactly the predecessor
commands, include the development bootstrap, manifest and typed live checks,
and passed with zero skips, failures or errors.

| Task | Record ID | Supersedes | Cases | Raw log SHA-256 | Trace SHA-256 | Changed inputs vs previous candidate |
| --- | --- | --- | ---: | --- | --- | --- |
| OCOR-DEV-0075 | `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7` | `OCOR-DEV-0075-requalified-rem0082-5364b354be5d` | 14 | `f0234f4e0d18efadac6d12c921eb09944bfa2008044646655409d6115f4e270b` | `b232f126c0a0e24b05c273ed3485e433745443866b5e7cb6c49b37a64cfff531` | `reports/tests/test_kind_teardown_observation.py`, `reports/tests/test_qualifying_campaign_guard.py` |
| OCOR-DEV-REM-0038 | `OCOR-DEV-REM-0038-requalified-rem0073-7cde79b7b1c7` | `OCOR-DEV-REM-0038-requalified-rem0081-cb34750a3c45` | 22 | `4a69792acf9fff1653b14bdde1a2c5a60ca386a667abdcd67c2f983e4ba56b10` | `7b8ddc20209ac16005b01842627668ee1d2aff365bf3218d63efa9a6c62c76c7` | `scripts/bootstrap_ci_environment.py`, `scripts/generate_campaign_weights.py`, `scripts/run_qualifying_campaign.py` |

Both records are regression-only (`qualifies_requirements: false`), carry the
declared implementers and the excluded verifier providers `DeepSeek` and
`OpenAI`, and are inserted by reversible record/log pairs in
`reports/evidence/G2/MANIFEST.json`. The other six requalification triples
still match all 943 input bindings at the execution head; the check
`python3 ~/.ocor-codex/rem-0073/step31/six.py` exited 0 with stdout SHA-256
`6886f13b9655474b8b5c06a381216c2b8895edbc6ea718a4b6d31ebda3ba24ce`.
The current-head selector, input drift validator and runtime evidence validator
for both tasks pass on the new records.

Remaining before preventive review and qualification: run the local
PRE-CAMPAIGN-GATE, then request the preventive review of the final head. The
campaign, independent verification, candidate CI and seal are still
`NOT_EXECUTED` at this checkpoint.

## Step 31 qualification · 16 December 2026

Iteration 32 of estimate 4, without a numerical iteration limit by PO decision,
repair cycle 0. Implementer: OpenCode, model `opencode-go/deepseek-v4.1-flash#max`,
provider DeepSeek, under `OPENCODE-RUOLI` (2026-12-16). The previous implementers
remain declared: Codex (OpenAI, `gpt-6.3-astra`, iterations 1–29) and OpenCode
(DeepSeek, iterations 30–31). Preventive review `OCOR-DEV-REM-0073-4394cebcaf1a-pre` on head
`4394cebcaf1a8dd42e50e2bf9e8f0bbc44907c8f` returned `SKIPPED`: nessun revisore disponibile: né di fornitore diverso dagli implementatori (codex (openai),deepseek (deepseek)) e dal verifier previsto (kimi), né di riserva (Cursor con cursor-grok-4.6-xhigh)
Outcome SHA-256 `10210ea74230d6ea76743397db5181622dda56db898936eaee8304949484210c`. No blocking or advisory finding was raised;
the reason is recorded and the work proceeded as required by `PRE-CAMPAIGN-REVIEW`.

The planned evidence paths were admitted to the plan allowlist in `72b1250523e6`
(the six paths in the record; the plan self-hash was updated to the validator
SHA-256). The allowlist precheck on `72b1250523e6` passed with the authorized
planning-only diff `PASS`, exit 0, validator stdout SHA-256 `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
`PRE-CAMPAIGN-GATE` on `72b1250523e6` (base `824a7648`) reported 72 PASS, 0 FAIL
and 7 NOT_EXECUTED (stack/GitHub-only steps, with reasons in the record);
`gates.json` SHA-256 `16bec016b3c7ed8f8c4333a1bf3df9a6ccdc15a3586b46f72539bc1396196c84`.

The qualifying four-lane local campaign ran on execution head `72b1250523e6748f50dad772adf9236dcfe5949e` from a
clean shell with four isolated Docker daemons, each using the versioned
`scripts/bootstrap_ci_environment.py --execute --timeout 600` and teardown; no
credentials were sourced from outside the lanes. Admission was `FOUR_LANE`
(memory mode `FOUR_LANE`, thresholds 25681.2 / 14340.6 MiB with
guard 3000 MiB; MemAvailable at start 57397860 KiB).
The pull-budget probe before launch read 100 remaining
at `2026-12-16T19:14:12+00:00` (threshold 95; no wait); the host reset reported zero
owned resources. Result: PASS, 60189 cases, zero failures, errors or
skips, exact JUnit union with collection (`069cd0951e594217766383e7900bb4ec26a83a462eac2f64223f4f9d8819b24b`),
lanes [1271, 22174, 20935, 15809] in 2962.943 s of the 5400 s cap
(margin 2437.057 s), power MAINS at start and
MAINS at end. All four lane teardowns passed with no
host residue; both governed Fuseki tags keep `sha256:f5a11814be3a91bccb54a38afc1e0bfceeb9bacd6071a3d06741aae5ff8940c1`.

The distinct check on the same execution head ran 1463 tests of the
three changed test modules with zero skips in 143.23 s (cap 2700 s;
pull-budget probe 100 at `2026-12-16T20:04:51+00:00`, threshold 50).
The record `reports/assurance/OCOR-DEV-REM-0073-RCCAD/OCOR-DEV-REM-0073.json` and
the cleaned textual artefacts (campaign result, distinct log, pull observations,
precheck files) are deposited with this contract update; the candidate awaits
independent verification on the deposit HEAD. No requirement credit is claimed.

