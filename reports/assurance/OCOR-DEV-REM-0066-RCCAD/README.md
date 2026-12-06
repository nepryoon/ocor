# OCOR-DEV-REM-0066 current-cycle manifest and qualifying protocol

Contract for option 2 of `OCOR-DEV-REM-0066-REDESIGN (2026-12-06)` as changed by
options A1, B1, C1, D1, E1, F1 and G1 of
`OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06)`. The verdict count
restarted at the redesign. Repair cycle 6 stays closed. This file is the
contract. It is published before the tests, and the red tests are published
before the code changes. The historical binding scanners remain as
`scripts/rem0066_legacy_scan_cell.py`, `scripts/rem0066_legacy_scan_path.py`
and `scripts/rem0066_legacy_scan_roles.py`. They are not an entry of the
current cycle and they do not change.

## Commits

| Name | Meaning |
| --- | --- |
| Qualifying commit, Q | The commit of the unit branch that holds code, tests, workflows, validators, this contract and the self-check source in their final form. It is read from Git after it exists. No file of Q names Q. |
| Citation | A descendant of Q that changes cycle data only. |
| V | The citation presented for verification. |
| S | The seal commit after `GO_FOR_EVIDENCE_SEAL`. It cites the verdict of V. |

Cycle data are `current_cycle.json`, `OCOR-DEV-REM-0066.json` and new files
`artefacts/<sha256>.<extension>` in this directory. The name of such a file is
the sha256 of its bytes. A change of any other file after Q makes a new Q, and
the scans, the gate and the preventive review are repeated for it.

## Sole entry

The current cycle is the file
`reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`. That relative
path is the only manifest path the three scanners accept. They do not open
`OCOR-DEV-REM-0066.json`, the projection and archive. Their source contains
neither that file name nor a 40-character hexadecimal commit id.

## Self-check source and producer

`scan_source.json` in this directory is versioned in Q. It holds `base`, the
`origin/main` commit imported before Q, the self-check `table`,
`files_without_rows` (path to one sentence) and `searches`. It does not name
the commit that holds it.

`python scripts/rem0066_scan_produce.py --kind cell|path --root ROOT --expected-head SHA`

The producer exits 1 without a `PASS` report when the head of ROOT is not SHA,
when the tree has changes or untracked files, or when `base` is not an ancestor
of SHA. Stdout is one deterministic JSON object: `kind` (`cell_scan` or
`path_scan`), `scanned_head`, `status`, `errors`, the counts and `decision`.
It holds no time and no workstation path. Two runs on the same checkout give
the same bytes.

| Kind | Rules |
| --- | --- |
| `cell` | Six checks per row. An N/A cell gives one sentence. A FIXED cell names the class. A row that rereads stored data has no N/A for strict decoding, types before conversions or finite numbers. Every cited test is `path::function` and is collected by `pytest --collect-only` in ROOT. |
| `path` | The change set is `git diff --name-only base SHA`. In every file that has rows, each function has a row and each row a function. Every file of the change set has rows or a sentence. The change set holds none of the three state files nor `TERMINAL_BLOCKED_REPORT.json`. The report also carries `commit` (SHA), `inputs` (sha256 at SHA of every file of the change set present at SHA, except the manifest and the archive) and `inputs_tree`. |

The `path` report is the input record of Q for
`scripts/check_execution_commit_inputs.py --execution-commit Q --record <blob>`.

## Manifest

One JSON object. A missing step is `null`. A failed step is not cited.

| Field | Rule |
| --- | --- |
| `qualifying_commit` | 40 lowercase hexadecimal characters. Every step names this commit. |
| `cycle_id` | Non-empty string supplied as data. `assigned-cycle-<n>` for assigned cycle n. |
| `cell_scan`, `path_scan` | `null` or `{scanned_head, stdout_sha256}`. The blob is the producer stdout, byte for byte. |
| `pre_campaign_gate` | `null` or `{head, raw_sha256}`. The blob is the gate raw, byte for byte. Its native field `head` is the subject. |
| `review` | `null` or `{reviewed_head, outcome_sha256, receipt_sha256}`. |
| `route_proofs` | `null` or `{head, proof_sha256}`. |
| `full_campaign`, `distinct_check` | `null` or `{head, result_sha256, attachments}`. `attachments` is a list of `{lane, name, sha256}`; `lane` is 0 for a campaign-level file. |
| `roles_scan` | `null` or `{scanned_head, stdout_sha256}`. The roles scanner does not read this field. |
| `verification` | `null` or `{verified_head, verdict_sha256, receipt_sha256}`. Written by S only. The roles scanner does not read this field. |

A blob is `artefacts/<sha256>.<extension>` in the checkout passed as `--root`.
The extension is `json`, `xml` or `log`. No file exceeds 2097152 bytes. A file
above that size stops the step. It is not truncated and not omitted.

Attachments of a campaign, named as `scripts/run_local_lane_campaign.py` of Q
names them: for each lane the JUnit file, the lane selection, the bootstrap
log, the service log and the teardown observations; and the campaign JUnit
file. Coverage data and coverage reports are not deposited.

## Transitions and projection

Between two consecutive manifests one of two transitions holds. Rebind: every
step of the new manifest is `null`; `qualifying_commit` may change. Advance:
`qualifying_commit` and `cycle_id` stay, every non-null step stays identical
and at least one `null` step receives a value. Nothing else is legal.

`OCOR-DEV-REM-0066.json` has the keys `current` and `history`. `current` is
the manifest. Every citation appends the manifests it supersedes, in order.
The history of a citation starts with the history of its parent.

The first citation after Q rebinds the manifest: `qualifying_commit` is Q and
`cycle_id` is `assigned-cycle-1`. It appends, in this order, the manifest of
`65cdb6e3e085645609c669c5b3780321fde28ec3` and the manifest of Q with every
step `null`. A later qualifying commit of the same assigned cycle keeps the
`cycle_id`.

The photograph of `63ec8cdbb195dd3be38639ff612351f787aa829f` is fixed. The
first two elements of `history` have the canonical sha256 (`indent=2`, sorted
keys, final newline)
`c6d3d8e1a7ac6b92a5a2d4ec22d492d409f8a78a0c49b75327cb35a3b4aae53b` and
`4c5a9b17e9add4dacaa30404b691ed42ef69f699d54bb45f858f05f2dbf7f756`. The
artefact directory holds the 45 hexadecimal-named files of that commit,
196990 bytes in all; the sha256 of the sorted list of their names is
`631ce15a7da5fd975a4b9a73f37e664fa9b4717ff9fc58c8ac65fa9662cbb05f`.
`artefacts/index.json` has sha256
`d76855b36bd0b06e18dea8bec2c1249befa23d8fa82bcb0a7fb90159ef95a1e9` and 45
rows. `artefacts/unavailable.json` has sha256
`fb2989323b717f2e869a06272d8ee4b35b4e516d6a555f4ce3d19f9ee3606ff0`. Every
other hexadecimal-named file is cited by the cycle.

`python scripts/rem0066_cycle_projection.py [--parent SHA]`

The check fails on its own when `current` differs from the manifest, when the
photograph changed, when a transition is not legal, and with `--parent` when
the history prefix differs from the parent commit.

## Consumers

`python scripts/rem0066_scan_cell.py --root ROOT --manifest REL`

`python scripts/rem0066_scan_path.py --root ROOT --manifest REL`

`python scripts/rem0066_scan_roles.py --root ROOT --manifest REL --outcome REL`

Exit 0 is `PASS` only. `NOT_READY` exits 2. `FAIL` exits 1. Stdout of the cell
and path scanners is one JSON object with `status` and `code`. Stdout of the
roles scanner also carries `kind` (`roles_scan`), `scanned_head`, `missing`
and `checked`.

For every cited digest a scanner reads the bytes once and checks, in this
order, on those bytes:

| Check | Result when it fails |
| --- | --- |
| The manifest path is the current-cycle file | `FAIL` `HISTORICAL_CYCLE_REJECTED` |
| `cycle_id` is a non-empty string | `FAIL` `CYCLE_ID_ABSENT` |
| The file exists, is regular, is inside ROOT, and the cited string holds no `/home/` or `/tmp/` | `FAIL` `ARTEFACT_ABSENT` |
| The sha256 of the bytes is the cited digest | `FAIL` `ARTEFACT_DIGEST_MISMATCH` |
| The blob is of the kind the step asks, with its required fields | `FAIL` `ARTEFACT_KIND_MISMATCH` |
| The subject of the blob is `qualifying_commit` | `FAIL` `ARTEFACT_SUBJECT_MISMATCH` |
| A report has `status` `PASS` and no `errors` | `FAIL` `ARTEFACT_RESULT_NOT_PASS` |

The subject is the native field of the kind: `scanned_head` for a scan
report, `head` for the gate raw, a campaign result and the route proofs,
`head_sha` for a receipt.

Cell and path: a `null` step is `NOT_READY`. A `scanned_head` other than
`qualifying_commit` is `FAIL` `ARTEFACT_SUBJECT_MISMATCH`.

Roles. The steps are checked in the order `cell_scan`, `path_scan`,
`pre_campaign_gate`, `review`, `route_proofs`, `full_campaign`,
`distinct_check`. Every non-null step is checked first and the first error
decides: `ARTEFACT_SUBJECT_MISMATCH` for a scan head, `REVIEWED_HEAD_MISMATCH`
for any other step head that differs from `qualifying_commit`, then the byte
checks. Only when no present step is in error, a `null` step among the seven
gives `NOT_READY`. Otherwise `PASS`. A missing step never hides an error that
can already be checked. `NOT_READY` is the result until the review of
`qualifying_commit` exists. A match against an older review is not `PASS`.

`--outcome` is required when `review` is not `null`. It names the receipt blob
cited by `review.receipt_sha256`. Another path or other bytes are `FAIL`
`OUTCOME_MISMATCH`.

The roles scan has two moments. Before the campaign, on the checkout of the
review citation, it must exit 2 with `missing` equal to `full_campaign` and
`distinct_check`, with or without `route_proofs`. Any other result stops the
campaign. After the distinct check and the route proofs it must exit 0. That
stdout, byte for byte, is the blob `roles_scan` cites.

## Receipts and proofs

The review outcome stays outside the repository. `review.outcome_sha256` is
the sha256 of that file. The receipt is written by the implementer after
reading it: `kind` `review_receipt`, `head_sha`, `request_id`,
`outcome_sha256`, `verdict`, the number of findings by severity, one short
disposition for each blocking finding without its text, `reviewer`,
`implementers`, `verifier_excluded_providers`, the decision that assigns the
roles and the exception it declares. The roles scanner checks that `head_sha`
is `qualifying_commit`, that `outcome_sha256` is the one in the manifest, that
`request_id` holds the first twelve characters of `qualifying_commit`, that
the reviewer provider is not an implementer provider and that the excluded
providers hold every implementer provider. Limit: the receipt is the
implementer's statement. Who may read the outcome checks its sha256 and its
`head_sha`; the command and the result go in the verification request and in
the iteration log.

The route proofs are two draft pull requests that are never merged. Their base
is Q plus one commit that adds the probe branch to the `pull_request` triggers
of the three workflows and the matching line of the workflow guard test. One
changes a file of the closed state-only list. One changes a code file. The
descriptor has `kind` `route_proofs`, `head` (Q), the probe base commit, the
files that distinguish it from Q, and for each pull request its number, head,
runs, jobs, conclusions, durations and the observed route.

The verification receipt has `kind` `verification_receipt`, `head_sha` (the
verified head), the verdict id and sha256, the verifier agent, model and
provider, the result and the number of findings by severity.

## Plan admission

`scripts/validate_ocor_development_plan.py` keeps every literal entry and
adds the literal entries `scan_source.json` of this directory and
`scripts/rem0066_scan_produce.py`. A path
`artefacts/<64 hexadecimal characters>.<extension>` of this directory that is
not a literal entry is admitted only when the extension is `json`, `xml` or
`log`, the size is within the ceiling, the sha256 of the bytes is the name, and
the digest is cited by the manifest or by a manifest of the history after its
first two elements, directly or as a listed attachment. A hexadecimal-named
file that is not cited is not authorised. No path is admitted by directory.
After Q the validator and the two plan files do not change.

## Perimeter between Q and V

`git diff --name-status Q V` holds the manifest and the archive as modified
and files added under `artefacts/`, and nothing else. The input check on the
`path` report passes with a positive number of inputs equal to the oracle's.
Each citation passes the projection check against its parent.

## Order

Import of `origin/main`. This contract. Red tests. Green in slices up to Q.
Citation of the two scans with the rebind. Pre-campaign gate on Q and its
citation. Preventive review of Q and its citation. First moment of the roles
scan. Route proofs. Campaign and distinct check on Q, each with its citation.
Second moment of the roles scan and its citation, V. Perimeter check.
Verification. Seal S, integration.

## Oracle

`reports/tests/test_rem0066_current_cycle_manifest.py` and
`reports/tests/test_evidence_input_drift.py` hold the reference selection. It
uses the standard library and imports neither the producer, the scanners, the
projection check nor the plan validator. It computes digests, cited sets and
transitions itself. Mutation probes fail when one of these is removed: the
digest comparison, the subject comparison, the `--outcome` check, the path
refusal, the precedence of errors over missing steps, the photograph, the
transition rule, the citation condition of the plan admission.

## Drift and state registration

`scripts/validate_evidence_input_drift.py` walks every `*.json` file under
`reports/assurance/`. A string that contains `/home/` or `/tmp/` in a file
that differs from `origin/main` is `FAIL`, except in a file of the artefact
directory whose 64-character name is the sha256 of its bytes. The manifest,
the archive and the self-check source hold no such string.

The archived `execution_state_registration` is checked on the closed range
`08962c3c7eaa353f76bd452d8aecaa25a962878f..63ec8cdbb195dd3be38639ff612351f787aa829f`.
The value `08962c3c7eaa353f76bd452d8aecaa25a962878f..HEAD` written in the
archived object names that range. From the import commit on the candidate
carries no state: the producer refuses a change set that holds a state file.
