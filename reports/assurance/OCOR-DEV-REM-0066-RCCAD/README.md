# OCOR-DEV-REM-0066 current-cycle manifest

Contract for option 2 of `OCOR-DEV-REM-0066-REDESIGN (2026-12-06)`.
The verdict count restarts at this contract. Repair cycle 6 stays closed.
This file is the contract. The red tests were published before the scanners
changed. The scanner commit binds the three scanners to this contract. The
migration commit stores the manifest and the projection. Neither commit amends
a commit named in the decision request. The historical binding scanners remain as
`scripts/rem0066_legacy_scan_cell.py`, `scripts/rem0066_legacy_scan_path.py`
and `scripts/rem0066_legacy_scan_roles.py`. They are not an entry of the
current cycle. The three current scanners do not call them.

## Sole entry

The current cycle is the file
`reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`.
That relative path is the only manifest path the three scanners accept.

`reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json` is the
controlled projection and the archive. The scanners do not open it. They are
not the projection function. A projection check compares that archive with the
manifest plus the appended history and fails on its own when they differ.

The source of `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py`
and `scripts/rem0066_scan_roles.py` contains neither the historical file name
`OCOR-DEV-REM-0066.json` nor a 40-character hexadecimal commit id. The current
cycle is data in the manifest, not a literal in the scanners.

## Manifest

One JSON object. A missing step is `null`. A missing step is never replaced by
the object of an older cycle.

| Field | Rule |
| --- | --- |
| `qualifying_commit` | 40 lowercase hexadecimal characters. Every scan, the gate, the review, the campaign and the distinct check name this commit. |
| `cycle_id` | Non-empty string supplied as data. Absent or blank is `FAIL` `CYCLE_ID_ABSENT`. The scanners do not compare it with a built-in historical label. |
| `cell_scan` | `null` or `{scanned_head, stdout_sha256}`. |
| `path_scan` | `null` or `{scanned_head, stdout_sha256}`. |
| `review` | `null` or `{reviewed_head, outcome_sha256}`. |
| `roles_scan` | `null` until a later citation records the roles scan. The roles scanner does not read this field to decide. |
| `pre_campaign_gate` | `null` or `{head}`. |
| `full_campaign` | `null` or `{head}`. |
| `distinct_check` | `null` or `{head}`. |

`stdout_sha256` and `outcome_sha256` are 64 lowercase hexadecimal characters.
The blob is `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<sha256>.json`
in the checkout passed as `--root`. The blob is a JSON object whose
`scanned_head` is the qualifying commit. A cited digest with no blob, or a
cited string that contains `/home/` or `/tmp/`, is `ARTEFACT_ABSENT`.

## Arguments and results

Cell and path:

`python scripts/rem0066_scan_cell.py --root ROOT --manifest REL`

`python scripts/rem0066_scan_path.py --root ROOT --manifest REL`

Roles:

`python scripts/rem0066_scan_roles.py --root ROOT --manifest REL --outcome REL`

`--outcome` is required only when `review` is not `null`. The outcome file is
the blob named by `review.outcome_sha256`. Its `head_sha` equals
`qualifying_commit`.

Any other relative `--manifest` value, including the historical record, is
`FAIL` `HISTORICAL_CYCLE_REJECTED`. The scanners do not read that file.

Stdout is one JSON object with `status` and `code`. Exit 0 is `PASS` only.
`NOT_READY` exits 2. `FAIL` exits 1.

## Outcomes

Cell and path read only the manifest and the cited blob.

| Input | Result |
| --- | --- |
| Manifest path is not the current-cycle file | `FAIL` `HISTORICAL_CYCLE_REJECTED` |
| `cell_scan` or `path_scan` is `null` | `NOT_READY` |
| `scanned_head` equals `qualifying_commit` and the blob subject is that commit | `PASS` |
| `scanned_head`, or the blob `scanned_head`, is a different commit | `FAIL` `ARTEFACT_SUBJECT_MISMATCH` |
| Cited digest absent, or a workstation path | `FAIL` `ARTEFACT_ABSENT` |

Roles:

| Input | Result |
| --- | --- |
| `review` is `null` | `NOT_READY` |
| `review.reviewed_head` differs from `qualifying_commit` | `FAIL` `REVIEWED_HEAD_MISMATCH` |
| Gate, campaign or distinct check is `null` | `NOT_READY` |
| One of those heads differs from `qualifying_commit` | `FAIL` `REVIEWED_HEAD_MISMATCH` |
| Review, gate, campaign and distinct check all equal `qualifying_commit`, and every cited digest matches a blob whose subject is that commit | `PASS` |
| Cited digest absent, or a workstation path | `FAIL` `ARTEFACT_ABSENT` |
| Blob `scanned_head` is a different commit | `FAIL` `ARTEFACT_SUBJECT_MISMATCH` |

`NOT_READY` is the result until the review of `qualifying_commit` exists. A
match against an older review is not `PASS`.

Order of the work after this contract: red tests, then scanners and the
manifest migration, then the cell scan and the path inventory, then the
pre-campaign gate, then the preventive review, then the roles scan, then the
campaign and the distinct check, then independent verification, seal and
integration. Cell and path scans do not read the review. The pre-campaign gate
does not read the review. Its `head` equals `qualifying_commit`.

## Oracle

`reports/tests/test_rem0066_current_cycle_manifest.py` holds the reference
selection. It uses the standard library and does not import the scanners. Each
acceptance row above is calculated by that model. Three mutation probes fail if
the model drops the `reviewed_head` comparison, the manifest-path refusal, or
the blob `scanned_head` comparison. The same probes apply to the scanner
source: removing the path refusal, reading the historical `preventive_review`
field, or dropping the `reviewed_head` comparison fails a test.

## Drift

`scripts/validate_evidence_input_drift.py` on this branch already walks every
`*.json` file under `reports/assurance/`. A new
`current_cycle.json` is inside that walk. A string that contains `/home/` or
`/tmp/` in a blob that differs from `origin/main` is `FAIL`, as required by
`OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2 (2026-12-03)` option B1. The
green commit does not remove files from that walk and does not weaken the
prefix rule. The new test shows that a manifest containing `/home/` is reported.

## Boundary of the migration commit

The migration commit adds `current_cycle.json` and turns
`OCOR-DEV-REM-0066.json` into the projection: `current` is the manifest and
`history` holds the previous record. `qualifying_commit` is the parent scanner
commit. Steps in the first manifest are `null`. Cell and path scans, the gate,
the review, the campaign and the distinct check are later commits. The plan
allowlist is not modified. Commits already on this branch stay as they are.
