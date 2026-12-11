# REM-0072 — Select the canonical head when validating evidence manifests

## Authority and boundary

Base `2891ebb85308176693986e6c391bc816a0b1d6d8`. The Product Owner adopted
option 1 of `OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION (2026-12-11)`.
The selector defined by REM-0068 determines the current head of a completed task.
The historical manifest validator starts its walk at that head and applies the
checks of `NCP-U06-0004-REGRESSION-MANIFEST-VALIDATION (2026-11-04)`, option 1.
A manifest outside the repository continues to use its local file contract.
`OCOR-DEV-REM-0070-CURRENT-HEAD-SELECTION (2026-12-11)` identifies a future
consumer of the same interface. Drift migration is outside this change set.

The repository consumer obtains the canonical identity, task, record path and
bytes, and raw path, bytes and digest from one acquisition. The selector exposes
its existing decision from those data, or returns a finding. The consumer checks
that the requested manifest contains the selected record and the matching raw
entry exactly once under the respective task IDs. Both entries must match the
acquired bytes and the record must name that raw digest. A selection error or
pair mismatch raises `ManifestError`. Repository mode remains in force when a
repository manifest cannot be opened, or its path does not identify a valid
manifest in the repository. Neither enumeration order nor an unrelated raw
artifact can choose the starting point. The selector's CLI results and graph
rules remain as in REM-0068.

After head validation, the historical walk keeps its digest, task identity,
cycle and supersession checks and reaches the first non-regression record. The
qualifying case and ledger checks then run as before. Expected rejection of a
historical qualifying record remains observable through its original diagnostic.

## Acceptance matrix

| Entry | Input classes | Expected outcome |
|---|---|---|
| Selector and repository manifest validator | Direct qualifying head and exact raw pair | The same canonical identity and path as REM-0068. The qualifying checks run and an intact ledger passes. |
| Selector and repository manifest validator | Regression chain. Manifest in original, reversed or permuted order. Historical entry precedes the head. | Identical canonical head, raw pair, predecessor sequence and outcome for each order. |
| Selector and repository manifest validator | No head, competing heads, head assigned to a different task or requested manifest | Finding from the selector or manifest mismatch, as applicable. `ManifestError` at the consumer, before walking history. |
| Repository manifest validator | Missing record or raw, raw from another task or record, duplicate raw member, wrong manifest hash or wrong declared raw hash | `ManifestError` before walking history. |
| Repository manifest validator | Absent or modified predecessor record or raw pair | `ManifestError` at the failing link. No success on an earlier ancestor. |
| Repository manifest validator | Real manifests for 0005, 0050 and 0082 at the base with the late orphan pairs | Start from the A1 head. End at the designated historical qualifying record with `executed command/result cardinality mismatch`. |
| Repository manifest validator | Real manifest for 0004 | Walk to `OCOR-DEV-0004.requalified-rem0039.json`, whose qualifying checks pass. |
| Manifest outside the repository | Existing positive and negative local-file fixtures | Same results and diagnostics as the existing tests. |
| State-only workflow | Merge of the candidate with `governed/state-sync-rem0063-seal-20261211` on a disposable branch | The unmodified fast path passes. Record its command, commit and result before the verification request. |

RED retains the existing four repository cases and adds coverage for permutations,
missing or conflicting selection, raw mismatches and tampered predecessors.
Generated cases compare outcomes under manifest permutations. The oracle is an
explicit expected identity on an independently constructed graph: start at the
fixture's designated head and follow same-task identities in a map constructed
by the test. Compute byte digests with `hashlib`. For the real manifests use the
record identities and qualifying endpoints measured at the adopted request's
base, including 0004's passing endpoint. Compare the public selector result and
the consumer trace to those expectations. Use the existing local-file fixtures
as the compatibility suite. Add tests only. A regression in a prior case is a
failure of the candidate.

Positive producer-to-consumer example: the admitted A1 JSON and raw for 0005
remain the pair selected by REM-0068 even when a historical pair precedes them.
The walk reaches `OCOR-DEV-0005.requalified-rem0039.json`, and the consumer
reports the historical cardinality error. Negative example: keep the selected
JSON but offer only a raw pair from another record. Even if that log matches its
own manifest digest, the consumer raises `ManifestError` before following any
link.

## Inventory and deposit boundary

At the base, `discover_records(Path("reports/evidence"))` and `select_most_recent`
examined 87 task heads without filtering on `completed_evidence_tasks`. The
paths checked were the three behaviour files, the plan validator, the two plan
outputs and `reports/evidence/G0/MANIFEST.json`. The sole completed task with a
pin is `OCOR-DEV-0004`. Its selected record
`OCOR-DEV-0004-requalified-rem0051-r1-ce38113dd77c` pins
`ocor-runtime/tools/evidence_manifest.py` to
`f3bd7a84495ba5ea383374df1b1dc8fdd2745037133d496214d1285f4a8cc0af`.
The remaining 16 pins belong to eleven tasks outside `completed_evidence_tasks`
and cover only the plan validator and plan state. No pin targets the G0 manifest.
The sorted TSV from this inventory has SHA-256 `dcd4473a3542a3c95760de14faac33ffd3ea42722d239104a8d93b29653e6dd6`.
Remeasure on the execution base and on the prospective integration tree.

The Product Owner adopted option 1 of `OCOR-DEV-REM-0072-0004-MANIFEST-ADMISSION
(2026-12-11)` (PR #960). The decision admits only the two appended entries
required for E3 to admit the new head:

- Append the two new members in `reports/evidence/G0/MANIFEST.json`. Removing the
  insertion must recover the base bytes exactly, including the ledger and all
  existing entries. `OCOR-DEV-0004.requalified-rem0072.json` supersedes the
  selected 0004 head, is non-qualifying, and binds no requirement or case. Its
  companions are `OCOR-DEV-0004.requalified-rem0072.log` and
  `OCOR-DEV-0004.requalified-rem0072.trace` in the same directory.
- Run the backlog's 0004 validation with measured inputs and retained text
  evidence under `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`. The oracles for the
  deposit are the byte-reversibility check, E1, E3 and drift, with the new head
  appearing once in E1.
- The three code and test paths are already admitted. The proposed new exact
  paths for the plan are the three G0 files above and `README.md` and
  `OCOR-DEV-REM-0072.json` in this directory. The corresponding plan state and
  report settle through the validator. Before RED, check that the exact list covers every required evidence path.
  An additional path requires authority under the adopted scope. Store RED, GREEN
  and the acceptance-probe results in the unit record with commands, commit,
  exit codes and digests. The measured task raw output and trace use the two
  named companion paths. Run the manifest validator as the deposit check on
  the resulting tree, after measuring the test command that produces the record.

Record the exact RED and GREEN results, the scope and pin checks, the fast-path
merge test, and the qualifying CI and independent verdict for their exact heads.
The two pre-existing selectors and sealed evidence are the baseline for this
unit's rollback. Verify a revert against that baseline in an isolated worktree.
Codex CLI (OpenAI) prepared this contract as the reserve implementer. The model
and effort were not exposed to this session.
