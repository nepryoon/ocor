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
