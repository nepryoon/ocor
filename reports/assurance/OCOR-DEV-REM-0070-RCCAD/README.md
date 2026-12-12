# REM-0070 — Use the canonical evidence head in both gates

## Authority and scope

Base `f1501d3aa654c447c9459df8d16cbcfb468ffa56`. REM-0072 and the REM-0063
state sync are ancestors of this base. Apply option 1 of
`OCOR-DEV-REM-0070-CURRENT-HEAD-SELECTION (2026-12-11)`. The source request is
`0a8b2b721c17033a0c363a077d9b9a5a108f3a98:reports/development/decision_requests/OCOR-DEV-REM-0070-CURRENT-HEAD-SELECTION.md`,
SHA-256 `cd93ca96aff78902a8643ca55d85b22d5583651e0e4b74ebd934e3b68188394d`.
The historical analysis and disposition remain traceable from the execution
state. Only the two gates and their tests change behaviour. The REM-0072
manifest consumer keeps its contract, including the selected raw pair and the
local-file behaviour for manifests outside the repository.

## Selection and acquisition

Expose the existing E1 decision through the REM-0072 interface for a whole
snapshot so drift can obtain the validated task-to-head mapping in one call.
Each head carries the canonical identity, record path and already acquired
record bytes. The single-task manifest consumer uses the same decision to
materialise the companion raw pair under the REM-0072 checks. A rejected
selection makes drift fail with the task and structural reason in its existing
finding schema. A failed selection has no usable heads. Drift checks per-file
input hashes from the selected bytes and preserves its treatment of
`inputs_tree`, counters and JSON output shape. Missing, unreadable and changed
inputs are findings on the selected task and path.

The selector is the REM-0068 pure decision over the once-acquired snapshot.
E1 keeps its full admission checks. E2 reads the requested Git revision and
keeps its record projection. E3 admits a manifest and its members without
selecting a head or reading execution state. Existing explicit drift state and
evidence-directory arguments identify the sole acquisition sources when
supplied. An error in either source fails closed. Preserve
`discover_records` and `select_most_recent` for explicitly historical
inventories. Neither CLI uses the historical selector for acceptance. No
date tiebreaker, hard-coded heads, copy of the input tree, executable code
from the analysed tree or fallback after rejection.

Port only acquisition and I/O checks compatible with the adopted contract:
enumeration and read failures, strict JSON and type checks, invalid per-file
hash declarations, Git failure/timeout and incomplete listing detection.
Measure each check against the actual records and both gate outputs before
adopting it. Give an explicit disposition for any proposed check without that
proof. A conflict with the sealed corpus or existing gate contract requires a
decision. The assurance path scanner and retention policy are outside scope.
Keep existing tests and assertions. Where an old drift fixture is missing the
admitted manifest or canonical identity required by E1, complete its setup and
show that the original hash or missing-record assertion remains intact.

## Acceptance matrix

| Entry | Input classes | Expected outcome |
|---|---|---|
| E1 and drift | Single head, linear chain, historical alias with reconciliation, reversed dates, permuted filenames and manifest order | Same canonical identity and path. Drift checks the surviving record's hashes. |
| E1 and drift | Fork with a newer sibling and matching hashes, disconnected heads, self-edge, cycle, identity collision, unknown target, missing or inconsistent reconciliation | Structural finding for the task. Drift fails even if the historical predecessor's inputs match. |
| E1 and drift | State, manifest, directory or record absent where required, unreadable, malformed or wrongly typed. Listing or read fails. | Existing structural rejection, translated into drift's finding shape. No alternative source or selected record. |
| E1 and drift | Structurally valid head. Input hash matches, differs, is missing, is invalid or cannot be read. Predecessor hash matches. | E1 keeps the same head. Drift passes only for matching valid inputs and identifies each failing input. |
| E2 and E3 | Valid and invalid commit/record focus and manifest membership, including path aliases and file/Git acquisition faults | Preserve the integrated projection, scope, output and findings. An E3 operation never reads state. |
| Shared acquisition and REM-0072 consumer | Same bytes in file/Git stores, a response that changes on a second read, missing or invalid raw pair | Same selection from the original acquired bytes. Consumers preserve their existing raw-pair obligations. |

Generate applicable class pairs and ordering permutations with a fixed seed.
The graph oracle uses the standard library only. Its input is an explicit
abstract task graph with canonical IDs, resolved aliases and edge endpoints.
It computes the set of vertices without a successor and rejects inconsistent
graphs before choosing. Fixtures render that graph into admitted manifest,
record and reconciliation inputs. The oracle never imports either gate. Hash
expectations come directly from the fixture bytes using `hashlib`. Git cases
compare a real committed fixture with its equivalent filesystem input and
check malformed or failed acquisition at the adapter. Keep all existing E1,
E2, E3 and manifest-consumer assertions. For each new guard, remove it in an
isolated mutation probe and require at least one test to fail.

Positive example. A producer deposits an admitted `r2` that supersedes `r1`.
The E1 selector reports `r2` and drift verifies the input bytes pinned by
`r2`, even if `r1` has the later timestamp. Negative example. The producer
also deposits `r3` superseding `r1`, with a later timestamp and the same
valid input hashes as `r2`. Both gates reject the fork. The drift command
invoked on its own exits 1.

## Pin inventory and evidence

At the base, compare the E1 identity map with historical
`discover_records`/`select_most_recent`, resolving any name-less historical
head through its committed REM-0068 reconciliation. E1 and the historical
selector agree for all 75 completed tasks. Drift passes on 854 input pins.
Inventory all 87 discovered task heads, including non-completed tasks, and
intersect the selected records' `inputs` with these existing paths:

- `scripts/validate_current_evidence_head.py` and
  `scripts/validate_evidence_input_drift.py`
- `reports/tests/test_validate_current_evidence_head.py` and
  `reports/tests/test_evidence_input_drift.py`
- `scripts/validate_ocor_development_plan.py`,
  `reports/planning/OCOR_PLAN_RUN_STATE.json` and
  `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md`

Zero completed heads pin these files. All 16 pins below belong to heads
outside `completed_evidence_tasks`. Declare them as residual historical pins
and leave their records in place. Remeasure on the integration tree if main
advances. Any completed task found to pin a changed file needs measured-input
regression treatment under `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`.

| Task and selected record ID | File | SHA-256 |
|---|---|---|
| `OCOR-DEV-REM-0018`, `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0022`, `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | Plan validator | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` |
| `OCOR-DEV-REM-0023`, `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0036`, `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | Plan validator | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` |
| `OCOR-DEV-REM-0037`, `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | Plan state | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0037`, `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | Plan validator | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0038`, `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | Plan validator | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0047`, `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | Plan state | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0047`, `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | Plan validator | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0053`, `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | Plan state | `2cbe44c0bde095c486c1ab24c1e2e21e065744cf084bf9c510b116d89c7f2952` |
| `OCOR-DEV-REM-0053`, `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | Plan validator | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` |
| `OCOR-DEV-REM-0056`, `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | Plan state | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0056`, `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | Plan validator | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0062`, `OCOR-DEV-REM-0062-requalified-rem0063-cycle12d-049a64961b80` | Plan validator | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0064`, `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | Plan state | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0064`, `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | Plan validator | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |

Inventory output SHA-256
`1b27f477d0440f18dd36d7f9c5abde7c8a66a088349b4699d29b92b0a1bec002`.
Remeasurement on `c645bf6f3a59c7f2593bd8d040d27c71c2976df4` and
`2bc0e6794b35dc9b557a611e82e24683f8ca13a3` found the same 16 historical
pins, zero completed-task pins and the same 75 head identities, paths and
record bytes. The base checkpoint had understated the table count by one.

The inventory is a planning check. No requalification is planned at this
base. The only new dossier paths planned for admission are this `README.md`,
`OCOR-DEV-REM-0070.json` and `validation.log` in this directory. The plan
validator already admits the four code and test paths. Add exact admissions
for the dossier and any measured evidence deposits under the applicable
authority, settle the two generated plan files and test those paths before
campaigning. Record the RED fingerprint, GREEN, mutation checks, comparison on
the actual 75-task corpus, local gates, qualifying campaign, CI and independent
verdict at their actual execution commits. The rollback check compares a
revert of the candidate to its base in an isolated worktree.

Codex CLI (OpenAI), acting as reserve implementer, prepared this contract and
inventory. The session did not expose a model or effort. The current gates
include earlier Anthropic and OpenAI work. No implementation was copied from
the archived xAI/OpenAI branch in this checkpoint. Declare any adapted code
with its original commit and provider before review and verification.
