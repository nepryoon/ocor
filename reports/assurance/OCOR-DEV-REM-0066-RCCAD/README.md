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

Stdout is the JSON text with an indent of 2, sorted keys and a final newline.
`errors` is sorted and holds each error once. The keys are fixed.

An error never copies a text of the self-check source into the report, also
when the status is `FAIL`. A row and a sentence are named by their position,
counted from 0, and a cited test by its position in its row: `row 3 test 1
is not path::function`, `sentence 4 is not a sentence`. A key that is not
known and a cell that is not of a kind are named by their row. A path is
named only when Git lists it, as a path of the change set or a regular file
of the tree of SHA, and a function only when the syntax tree of such a file
gives it. So a text of the source that is not a path of the repository, a
workstation path among them, never reaches stdout.

| Kind | Keys of the report |
| --- | --- |
| `cell` | `cells`, `cited_tests`, `collect_exit`, `counts` (`PASS`, `FIXED`, `N/A`), `decision`, `errors`, `kind`, `rows`, `scanned_head`, `status` |
| `path` | `absent_paths`, `change_set_files`, `commit`, `cycle_data_files`, `decision`, `errors`, `files_with_rows`, `files_without_rows`, `functions_examined`, `inputs`, `kind`, `rows`, `scanned_head`, `status` |

A source that is unreadable, or that has other keys than the four, a `base`
that is not 40 hexadecimal characters, an empty `table`, a `files_without_rows`
that is not an object of strings or an empty `searches`, is one error and stops
the scan. A row has the keys `file`, `function`, `paths`, `tests`, `checks` and
`rereads_stored_data` (a boolean). It may also have `text_form` and `oracle`.
Any other key is an error. A sentence has at least 40 characters and a full
stop. The functions of a file are its top-level functions and the methods of
its top-level classes, `async` included. The collection runs only when the
table has no error, and it writes nothing in ROOT.

| Kind | Rules |
| --- | --- |
| `cell` | Six checks per row. An N/A cell gives one sentence. A FIXED cell names the class. A row that rereads stored data has no N/A for strict decoding, types before conversions or finite numbers. Every cited test is `path::function` and is collected by `pytest --collect-only` in ROOT. |
| `path` | The change set is `git diff --name-only base SHA`. In every file that has rows, each function has a row and each row a function. Every file of the change set has rows or a sentence. The change set holds none of the three state files nor `TERMINAL_BLOCKED_REPORT.json`. The report also carries `commit` (SHA), `inputs` (sha256 at SHA of every file of the change set present at SHA, except the manifest and the archive) and `inputs_tree`. |

A FIXED cell has the form `FIXED: <class> (<members>)`. The class and the
members each hold a letter or a digit. A cited test is `path.py::function` or
`path.py::Class::function`. The class and the function are names: ASCII
letters, digits and underscores, not beginning with a digit. The case of a
parametrized test, a name with a blank and any other form are `row <n> test
<m> is not path::function`. The path is a regular file of the tree of SHA,
under the name Git lists: an absent file, a link, a directory, a path
outside ROOT and a path written another way are `row <n> test <m> is not a
file of the scanned head`, and pytest is never run on such a path. When Git
does not give the listing of the tree, in its records ended by NUL, both
scans stop with `tree of the scanned head unreadable`. pytest receives the
cited tests after `--`, so a path is never read as one of its options. A
cited test is one of the tests
`pytest --collect-only -q` lists in ROOT. A class and a module are collected
and are not a test: `cited test is not one collected test`. A parametrized
function is collected as its cases and is not one test either. An identifier
pytest does not find stops the collection of all: `pytest collect failed with
exit 4`. Identifiers that collect no test at all give `pytest collect failed
with exit 5`. What pytest collects decides, not what the syntax tree of the
file shows: a function or a method whose name it does not collect, and a
method of a class it does not collect, are not found; a test a class inherits
and a test bound by an assignment are tests.

Every path of the change set is counted once in the `path` report. `inputs`
holds the files SHA holds. `absent_paths` lists, in ascending order, the paths
SHA does not hold: the files removed since `base`. `cycle_data_files` is the
number, from 0 to 2, of the manifest and the archive that are in the change
set and that SHA holds. A file SHA holds whose bytes Git does not give is the
error `input unreadable at the scanned head`. It is never left out of the
record. A file with rows is a regular file of the tree of SHA: a row whose
file is not is `row <n> file is absent at the scanned head`, and a file the
tree lists whose bytes Git does not give is `row file unreadable at the
scanned head`.

The change set is read with `--no-renames -z`: a rename is a deletion and an
addition, and a name is never quoted. A list of Git separated by NUL is read
by `nul_names` of `scripts/rem0066_current_cycle.py`: the list is empty, or
every name ends with NUL and no name is empty. An output without the final
NUL, with an empty name or that is not UTF-8 is not the list: `change set
unreadable`. A file with rows has no sentence. A
sentence names a path of the change set. `inputs_tree` is the entry
`inputs_tree` of `inputs`: the Git tree of `inputs/` at SHA. This is the form
the input check reads.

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
| `verification` | `null` or `{verified_head, verdict_sha256, receipt_sha256}`. Written by S only, when every other step has a value. The roles scanner does not read this field. |

A step that is not `null` is an object with exactly the keys of its row. A
head is the string of 40 characters of `qualifying_commit`. A digest is a
string of 64 lowercase hexadecimal characters.

A blob is `artefacts/<sha256>.<extension>` in the checkout passed as `--root`.
The extension is `json`, `xml` or `log`. No file exceeds 2097152 bytes. A file
above that size stops the step. It is not truncated and not omitted. The blob
of a step is a `json` file. The file of an attachment has the extension of its
`name`.

Attachments of a campaign, named as `scripts/run_local_lane_campaign.py` of Q
names them: for each lane the JUnit file, the lane selection, the bootstrap
log, the service log and the teardown observations; and the campaign JUnit
file. Coverage data and coverage reports are not deposited.

| File | Name | Lane |
| --- | --- | --- |
| JUnit of a lane | `runtime_junit_post_approval.xml` | 1, 2, 3, 4 |
| Lane selection | `lane_spec.json` | 1, 2, 3, 4 |
| Bootstrap log | `bootstrap.log` | 1, 2, 3, 4 |
| Service log | `kubernetes-runtime.log` | 1, 2, 3, 4 |
| Teardown observations | `kind-teardown-observations.json` | 1, 2, 3, 4 |
| Campaign JUnit | `runtime_junit_post_approval.xml` | 0 |

`attachments` holds these 21 entries, each once, and no other.

## Transitions and projection

Between two consecutive manifests one of two transitions holds. Rebind: every
step of the new manifest is `null`; `qualifying_commit` may change. Advance:
`qualifying_commit` and `cycle_id` stay, every non-null step stays identical
and at least one `null` step receives a value. Nothing else is legal.

No transition loses a key. A key the manifest before has, the manifest after
has: a key that is left out is not a step that is `null`. A rebind may add
keys of the table above, as the first rebind of the assigned cycle added
`route_proofs` and `verification`. An advance has exactly the keys of the
manifest before it. The advance that writes `verification` writes nothing
else: the manifest before it already has every other step, so the seal S
adds the verdict to the manifest of V and to no other.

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

The check reads the working tree of the current directory. Stdout is one JSON
object with `failures` and `status`. Exit 0 is `PASS` only.

| Failure | Rule |
| --- | --- |
| `manifest unreadable`, `archive unreadable` | The file is absent or is not strict JSON. Nothing else is checked. |
| `root type` | The manifest or the archive is not an object. Nothing else is checked. |
| `archive keys` | The archive has other keys than `current` and `history`. |
| `current differs from the manifest` | |
| `history missing` | `history` is not a list of at least two elements. |
| `history item` | An element of `history`, or `current`, is not an object. |
| `photograph` | The canonical sha256 of one of the first two elements changed. |
| `manifest shape` | A manifest from the second element on has an unknown key, lacks a key of the manifest of `63ec8cdbb195dd3be38639ff612351f787aa829f`, has a step that is not `null` and not of the form of the table above, or has `verification` while another step is `null`. |
| `verification receipt` | The manifest has `verification` and the file its `receipt_sha256` cites is not the receipt of that verdict: see «Receipts and proofs». |
| `transition` | Two consecutive manifests, from the second element to `current`, are equal or are neither a rebind nor an advance. A manifest that lacks a key of the manifest before it, an advance that adds a key, and a `verification` written together with another step are not a transition. |
| `parent unreadable` | The archive of the parent commit cannot be read from Git. The text of `--parent` is resolved as a commit first: the empty text, a tree, a file of a commit and a text that begins with a dash name no commit, and such a text is never an option of Git. |
| `history prefix differs from the parent` | |
| `superseded manifest not appended` | `current` changed and the element after the history of the parent is not the `current` of the parent. |
| `history changed without a new manifest` | `current` is the `current` of the parent and `history` is not its `history`. |
| `verified head is not the parent` | The manifest has `verification`, the manifest of the parent has none, and `verified_head` is not the parent commit. S is the child of V. |

The projection check fixes the two history elements of the photograph. The
files of the artefact directory are fixed by
`reports/tests/test_evidence_input_drift.py`.

Two JSON values are equal when their canonical texts are equal. A boolean, an
integer and a real are three different values: `true` is not `1` and `1.0` is
not `1`. This holds for `current` against the manifest, for two consecutive
manifests and for the history against the parent. The form is checked on the
manifest file too, not only on its copy in the archive. In a campaign step
`attachments` is exactly the 21 entries of the table above: another lane,
another name, a missing entry and an entry listed twice are `manifest shape`.

## Consumers

`python scripts/rem0066_scan_cell.py --root ROOT --manifest REL`

`python scripts/rem0066_scan_path.py --root ROOT --manifest REL`

`python scripts/rem0066_scan_roles.py --root ROOT --manifest REL --outcome REL`

Exit 0 is `PASS` only. `NOT_READY` exits 2. `FAIL` exits 1. Stdout of the cell
and path scanners is one JSON object with `status` and `code`. Stdout of the
roles scanner also carries `kind` (`roles_scan`), `scanned_head`, `missing`
and `checked`.

Strict JSON is UTF-8 text with finite numbers, no repeated key, no lone
surrogate and at most 32 nested containers. A manifest that is not a regular
file inside ROOT, or is not a strict JSON object, is `FAIL` `CYCLE_ID_ABSENT`.
A `qualifying_commit` that is not 40 lowercase hexadecimal characters is `FAIL`
`ARTEFACT_SUBJECT_MISMATCH`.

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

A cited digest that is not 64 lowercase hexadecimal characters names no file:
`ARTEFACT_ABSENT`. A link, a directory and a file above the ceiling are not
the file: `ARTEFACT_ABSENT`. A blob that is not a strict JSON object is not of
the kind: `ARTEFACT_KIND_MISMATCH`.

| Kind | Required form | `ARTEFACT_RESULT_NOT_PASS` when |
| --- | --- | --- |
| Scan report | Exactly the keys of the producer report, with their types. `kind` and `decision` are those of the step. `absent_paths` is a list of texts in ascending order, each once. `cycle_data_files` is a count. | `status` is not `PASS`, `errors` is not empty, `collect_exit` is not 0, `inputs` lacks `inputs_tree` or a file, or the record does not add up to the change set: `cycle_data_files` is above 2, the manifest is among the `inputs`, a path is both an input and absent, or the files of `inputs`, the `absent_paths` and `cycle_data_files` together are not `change_set_files`. Also when the totals are not those of a passing scan: see below. |
| Gate raw | `head`, `status`, `failed_steps` (a list), `steps` (a non-empty list of objects with `name` and `status`). | `status` is not `PASS`, `failed_steps` is not empty, or a step is not `PASS`. |
| Review receipt | Exactly the keys of the receipt, with their types. | The reviewer provider is an implementer provider, or the excluded providers lack an implementer provider. Providers are compared without case and outer spaces. |
| Route proofs | Exactly the keys of the descriptor, with their types. | There are not two pull requests of different numbers, one observed on `state_only` and one on `full`, or a run did not conclude with `success`, or one of the rules of «Receipts and proofs» on the probe base, the changed files, the heads, the workflows and the jobs does not hold. |
| Campaign result | `head`, `status`, `mode`, `lanes_admitted`, `lanes_run`, `selection_scope`, `qualifying_scope`, `counts` (`tests`, `skipped`, `errors`, `failures`), `union` (`collected`, `executed`, `missing`, `duplicated`, `unexpected`), `teardown` (objects with `lane` and `status`). `full_campaign` asks `FULL_SUITE` and `true`. `distinct_check` asks `EXPLICIT_NON_QUALIFYING` and `false`. | `status` is not `PASS`, `mode` is not `FOUR_LANE` with four lanes admitted and run, a test is skipped, in error or failed, no test ran, the union has a missing, duplicated or unexpected test or does not equal the collection, or the teardown is not `PASS` for lanes 1 to 4. |

The totals of a passing scan. A `cell` report has at least one row, six
cells for each row, counts of `PASS`, `FIXED` and `N/A` that add up to the
cells, and at least one cited test. A `path` report has at least one file
with rows, at least as many functions as files with rows and at least as
many rows as functions; its sentences are no more than the files of the
change set, and the files with rows and the sentences together are no fewer
than those files. A report with other totals is not one the producer writes
with `PASS`: `ARTEFACT_RESULT_NOT_PASS`.

A scan report of another commit in `scanned_head` or in `commit` is
`ARTEFACT_SUBJECT_MISMATCH`. A receipt with another `head_sha`, or with a
`request_id` that lacks the first twelve characters of `qualifying_commit`, is
`ARTEFACT_SUBJECT_MISMATCH`.

Cell and path: a `null` step is `NOT_READY`. A `scanned_head` other than
`qualifying_commit` is `FAIL` `ARTEFACT_SUBJECT_MISMATCH`.

Roles. The steps are checked in the order `cell_scan`, `path_scan`,
`pre_campaign_gate`, `review`, `route_proofs`, `full_campaign`,
`distinct_check`. Every non-null step is checked first and the first error
decides: `ARTEFACT_SUBJECT_MISMATCH` for a scan head, `REVIEWED_HEAD_MISMATCH`
for any other step head that differs from `qualifying_commit`, then the byte
checks. For each step the head comes first, then the byte checks of the same
step. A step that is not an object with exactly its keys is read as a step
whose head differs. Only when no present step is in error, a `null` step among the seven
gives `NOT_READY`. Otherwise `PASS`. A missing step never hides an error that
can already be checked. `NOT_READY` is the result until the review of
`qualifying_commit` exists. A match against an older review is not `PASS`.

`--outcome` is required when `review` is not `null`. It names the receipt blob
cited by `review.receipt_sha256`. Another path or other bytes are `FAIL`
`OUTCOME_MISMATCH`.

The checks of `review`, in order: the head; the form of `outcome_sha256` and of
`receipt_sha256` (`ARTEFACT_ABSENT`); `--outcome` equal to
`reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<receipt_sha256>.json`
(`OUTCOME_MISMATCH`); the file (`ARTEFACT_ABSENT`); the sha256 of its bytes
(`OUTCOME_MISMATCH`); the kind; the subject; `outcome_sha256` of the receipt
equal to the one of the manifest (`OUTCOME_MISMATCH`); the providers.

The checks of a campaign step, in order: the head; the result; then each
attachment in the order of the list. An entry that is not an object with
`lane`, `name` and `sha256`, an entry that is not one of the 21, and an entry
listed twice are `ARTEFACT_KIND_MISMATCH`. Each file is checked for presence,
ceiling and digest. A required entry that is not listed is `ARTEFACT_ABSENT`.

`missing` lists the steps of the seven that are `null`, in order. `checked`
lists the steps verified before the result, in order. When the manifest itself
is refused, `scanned_head` is `null` and both lists are empty.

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
roles and the exception it declares. The keys are `kind`, `head_sha`,
`request_id`, `outcome_sha256`, `verdict` (`NO_BLOCKING_FINDINGS` or
`BLOCKING_FINDINGS`), `findings` (`blocking` and `advisory`),
`blocking_dispositions` (one string for each blocking finding), `reviewer`
(`agent`, `model`, `effort`, `provider`), `implementers` (objects with `agent`,
`model`, `provider`), `verifier_excluded_providers`, `roles_decision` and
`declared_exception`. The roles scanner checks that `head_sha`
is `qualifying_commit`, that `outcome_sha256` is the one in the manifest, that
`request_id` holds the first twelve characters of `qualifying_commit`, that
the reviewer provider is not an implementer provider and that the excluded
providers hold every implementer provider. Limit: the receipt is the
implementer's statement. Who may read the outcome checks its sha256 and its
`head_sha`; the command and the result go in the verification request and in
the iteration log.

The route proofs are two draft pull requests that are never merged. Their base
is Q plus one commit that adds the probe branch to the `pull_request` triggers
of the three workflows and the matching line of the workflow guard test. The
matching line is the one line `REM0066_PROBE_BRANCH` of
`reports/tests/test_kind_teardown_observation.py`: in Q it is `None`, on the
probe base it names the probe branch. No other line of that file changes. One
changes a file of the closed state-only list. One changes a code file. The
descriptor has `kind` `route_proofs`, `head` (Q), the probe base commit, the
files that distinguish it from Q, and for each pull request its number, head,
runs, jobs, conclusions, durations and the observed route. The keys are
`kind`, `head`, `probe_base`, `probe_base_files` and `pull_requests`. A pull
request has `number`, `head`, `changed_files`, `observed_route` and `runs`. A
run has `id`, `workflow`, `conclusion`, `duration_seconds` and `jobs`. A job
has `name` and `conclusion`.

The roles scanner checks the descriptor against the proof it describes. Each
rule that does not hold is `ARTEFACT_RESULT_NOT_PASS`.

| Subject | Rule |
| --- | --- |
| Probe base | `probe_base_files` is the three workflows `ocor-delivery-activation.yml`, `ocor-rccad.yml` and `ocor-validation-closure.yml` of `.github/workflows` and `reports/tests/test_kind_teardown_observation.py`, each once, in any order, and no other file. `probe_base` is not Q. |
| Heads | The heads of the two pull requests differ from each other, from Q and from `probe_base`. |
| State-only pull request | Observed on `state_only`. `changed_files` is one file, and it is one of the three state files or `TERMINAL_BLOCKED_REPORT.json`. A decision request is not used for the proof. |
| Code pull request | Observed on `full`. `changed_files` is one file whose name ends with `.py`. |
| Runs | No run id is listed twice. A pull request lists a workflow once. Each pull request has a run of each of the workflows `OCOR RCCAD methodology gates`, `OCOR autonomous delivery controls` and `OCOR governance and validation closure`. It may list runs of other workflows. |
| Jobs | Every job concluded with `success` or `skipped`, and every run has a job that concluded with `success`. In the three workflows above the job `classify-ci-route` concluded with `success`. |
| Aggregators | In each of the three workflows the required aggregator is listed once and concluded with `success`, on both routes: `rccad-methodology`, `delivery-activation` and `validation-closure`, in the order of the workflows above. |
| Jobs of the `full` route | In each of the three workflows the four regression parts `<aggregator> part 1/4` to `<aggregator> part 4/4` are listed, each once, and concluded with `success`. The closure workflow also lists `conditional-infrastructure-0049 part 1/5` to `5/5` and `conditional-infrastructure-0049`, each once, with `success`. No job whose name begins with `<aggregator> part ` or with `conditional-infrastructure-0049` was skipped. |
| Jobs of the `state_only` route | In each of the three workflows at least one job whose name begins with `<aggregator> part ` is listed, and every such job, and every job whose name begins with `conditional-infrastructure-0049`, was skipped: no regression part ran. |

The verification receipt has `kind` `verification_receipt`, `head_sha` (the
verified head), the verdict id and sha256, the verifier agent, model and
provider, the result and the number of findings by severity. The keys are
`kind`, `head_sha`, `verdict_id`, `verdict_sha256`, `verifier` (`agent`,
`model`, `provider`), `result` and `findings` (`critical`, `high`, `medium`
and `low`, each a count).

The projection check reads the receipt `verification` cites, with
`verification_refusal` of `scripts/rem0066_current_cycle.py`, and fails with
`verification receipt` when one of these does not hold, in this order: the
step has exactly its three keys and the file is there, within the ceiling
(`ARTEFACT_ABSENT`); its sha256 is `receipt_sha256`
(`ARTEFACT_DIGEST_MISMATCH`); it is a strict JSON object with exactly the keys
above and their types, and `kind` is `verification_receipt`
(`ARTEFACT_KIND_MISMATCH`); `head_sha` is `verified_head` and `verdict_id`
holds its first twelve characters (`ARTEFACT_SUBJECT_MISMATCH`);
`verdict_sha256` is the one of the manifest (`OUTCOME_MISMATCH`); `result` is
`GO_FOR_EVIDENCE_SEAL` (`ARTEFACT_RESULT_NOT_PASS`). Then the independence of
the verifier, read from the review receipt the same manifest cites in
`review`: that step has exactly its three keys and its receipt is there,
within the ceiling (`ARTEFACT_ABSENT`), with the cited sha256
(`ARTEFACT_DIGEST_MISMATCH`) and the form of a review receipt
(`ARTEFACT_KIND_MISMATCH`); the provider of the verifier is neither a
provider of an implementer nor one of `verifier_excluded_providers`
(`ARTEFACT_RESULT_NOT_PASS`), compared without case and outer spaces. The
provider of the reviewer is not barred by this rule: the decision that
assigns the roles says whether it may verify. The code is the answer of
`verification_refusal`; the projection check reports the one failure. The
verdict stays outside the repository, as the review outcome does. With
`--parent` the check also asks that `verified_head` is the parent commit when
the verification is new in that citation.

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

The rule is `artefact_refusal` of `scripts/rem0066_cycle_projection.py`. The
validator calls it through `rem0066_extension_allowed` for a path that is not
a literal entry. The refusal is the first of: `name` (the path is not this
directory, 64 lowercase hexadecimal characters, a full stop and an
alphanumeric extension), `extension`, `absent` (no regular file), `size`,
`digest`, `not cited`. A step cites `<digest>.json`. An attachment cites
`<sha256>` with the extension of its `name`. The sha256 of the original review
outcome and of the verdict cite no file. Nothing is cited when the manifest or
the archive is not strict JSON.

An attachment cites a file only in `full_campaign` and `distinct_check`, and
only when it is an object with exactly `lane`, `name` and `sha256` whose lane
and name are one of the 21 entries. An entry of another lane or name cites
nothing, so its file is `not cited`.

The validator takes the paths of its check `authorized planning-only diff`
from `listed_paths` of `scripts/rem0066_cycle_projection.py`: the paths that
differ from the base and the untracked paths, read from Git separated by NUL
and decoded as strict UTF-8. The difference is read with `--no-renames`: a
renamed file is its old path and its new path, so the path that left is
checked too and the list does not depend on the Git configuration. The base
is resolved as a commit first and is never an option of Git. When Git does
not give one of the two lists, or gives a list `nul_names` refuses, the check
is `FAIL` with the detail `path lists unreadable`.

## Perimeter between Q and V

`git diff --name-status Q V` holds the manifest and the archive as modified
and files added under `artefacts/`, and nothing else. The input check on the
`path` report passes with a positive number of inputs equal to the oracle's.
Each citation passes the projection check against its parent.

The oracle of the input record is
`ProjectionTests.test_cited_path_report_is_the_complete_input_record_of_its_commit`
of `reports/tests/test_rem0066_current_cycle_manifest.py`. It reads the base
from the self-check source of the qualifying commit, lists the tree of that
commit and recomputes every digest from Git. The cited report must hold
exactly that record: an input left out is a failure of the test.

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
digest comparison, the subject comparison, the comparison of the reviewed head
with the qualifying commit, the `--outcome` check, the path refusal, the
precedence of errors over missing steps, the photograph, the transition rule,
the citation condition of the plan admission.

The reference of the collection is pytest itself, the one fixed in the lock
of the project: `collection_reference` asks it for one cited test at a time,
never for the list the producer gives it, and composes the answers. The
producer is compared with it on every class of identifier of a generated
module, each cited alone, and on the mixtures that change the exit code.

Each command line is run on every class. The three scanners are run as
commands on every case of `class_cases`, with none left out, and a test
counts those runs against the classes: a sample of the classes fails it. The
projection check is run as a command wherever a test compares its failures
on files, with the exit code and the `status` its failures ask. Only the
answers of Git that a test replaces in memory are read through the function
and not through the command.

The test of the repository data keeps what it asserted on a cited scan report:
`status` is `PASS`, `errors` is empty and `decision` is the one of the step.

The readers written after the second preventive review have their own
references, in the two modules above and in
`reports/tests/test_classify_pull_request_ci_route.py`: `named_record_oracle`
and `replacement_oracle` for the current-head gate on its two entries,
`seal_receipt_code` for the verification receipt, `_jobs_show_the_route` for
the jobs of a route proof, `nul_list_reference` and `name_status_reference`
for the lists and the records of Git, and `_text_names_a_workstation`, the
flat JSON text, for the walk of the assurance files. Each is compared with
its reader on a generated set of inputs.

## Drift and state registration

`scripts/validate_evidence_input_drift.py` walks every `*.json` file under
`reports/assurance/`. A string that contains `/home/` or `/tmp/` in a file
that differs from `origin/main` is `FAIL`, except in a file of the artefact
directory whose 64-character name is the sha256 of its bytes. The manifest,
the archive and the self-check source hold no such string. The keys of an
object are strings of the file and are read like its values. A file that
differs from `origin/main`, is not exempt and is not strict JSON is `FAIL`
with the reason `unreadable assurance json`.

The validator reads every record strictly: UTF-8, finite numbers, no repeated
key, no lone surrogate, a JSON object at the root. It converts no field. A new
assurance file is read the same way, with any JSON value at its root.

| Input | Result |
| --- | --- |
| A record of the task that is not a strict JSON object | The selector raises `ValueError` `record unreadable`. The validator reports the finding `selection error` on the task. |
| `record_id`, `commit`, `supersedes` or `created_at` of another type than text, or an empty `record_id` or `commit` | `ValueError` `record field is not text`. A field that is there with the value `null` is of another type: only a field that is not there is absent. |
| The head, or a record that names it in `supersedes`, without a `created_at` text | `ValueError` `record field is not text`. A boolean is never read as a date. |
| Two files of the task with one identifier | `ValueError` `repeated record identifier`. The choice never depends on the order of the paths. |
| Two files that both supersede the head with a later date | `ValueError` `more than one valid successor`. |
| A JSON file of `reports/evidence` that is not a strict JSON object, or whose `task_id` is there and is not a non-empty text | Finding `evidence record unreadable`. The file names no task. A file without `task_id` is not a record and is not a finding. |
| A recorded hash that is not text, or `inputs` that is not an object | Finding `recorded input hash is not a string` or `inputs is not an object`. |
| A state file that is not a strict JSON object with a list of task names | `FAIL` with `cannot read state`. A state without `completed_evidence_tasks` has no list: it is not the empty list. |
| Git that does not start or does not answer in time | `origin/main` does not resolve: `assurance base unavailable`. Every Git command of the validator has a limit of 120 seconds. |
| A directory under `reports/assurance/` that cannot be listed, the directory itself included, or a directory there that is a link | Finding `assurance directory unreadable` on that path. It is never read as an empty directory. The files that stay visible are read as always. |
| A name under `reports/assurance/` that ends with `.json` and is not a regular file: a link, a directory, a name that cannot be inspected | Finding `unreadable assurance json`. |
| A directory under the evidence directory that cannot be listed, the directory itself included, or a directory there that is a link | Finding `evidence directory unreadable` on that path: a record that cannot be listed is never left out of the selection in silence. |
| An input file of a record whose presence cannot be inspected | Finding `file unreadable at HEAD`. |

The archived `execution_state_registration` is checked on the closed range
`08962c3c7eaa353f76bd452d8aecaa25a962878f..63ec8cdbb195dd3be38639ff612351f787aa829f`.
The value `08962c3c7eaa353f76bd452d8aecaa25a962878f..HEAD` written in the
archived object names that range. From the import commit on the candidate
carries no state: the producer refuses a change set that holds a state file.

## Current-head gate

`scripts/validate_current_evidence_head.py` reads the rows
`unsealed_candidate_disposition` of the archive, at the top level and in every
element of `history`, when it validates the heads of the working tree (entry
E1). A head whose record a row disposes as `NOT_CURRENT_HEAD` gives way to the
head `scripts/validate_evidence_input_drift.py` of the same tree names for
that task, so the two gates name one head. The archive is a presented input of
the gate and is never skipped.

The same reading holds on entry E2, `--execution-commit SHA --record PATH`:
the archive, the records and the drift validator are those of the tree of SHA,
read from Git. A record the archive of SHA disposes is not the current head.
The record the drift validator of SHA names for a disposed head is. So on one
tree E1 and E2 name one head, and no other record passes E2.

The disposition is part of the decision on the graph, not a step after it.
The gate applies one rule to every tree it can read: the working tree, the
tree of a commit, the same bytes held in memory and the explicit graph of
`select_graph`. The archive and the drift validator are inputs the tree
presents. The validator always runs on a temporary copy of the records the
gate read from that tree, and nothing else is consulted. An explicit graph
presents the two inputs as bytes under `archive` and `selector`. A graph
without `archive` is a tree without the archive. An `archive` that is not
bytes is an archive that gives no bytes. A `selector` that is not bytes names
no record. So the same bytes give the same heads on E1 and on E2 whatever
holds them, and no reader of the graph receives a disposed record as the
current head.

A head is looked up among the records of its own task. An identity is local
to a task: a record of another task with the same `record_id` is not a path
of that head. The identity of a head without a `record_id` is the one its
reconciliation assigns, and its path is disposed like any other.

| Input | Result |
| --- | --- |
| No archive in the tree | The heads of the graph. |
| Archive that is there and gives no bytes, or is not strict JSON as the gate reads it (UTF-8, finite numbers, no lone surrogate, at most 11 nested containers), or is not an object | `FAIL`, `UNREADABLE_JSON` on `UNSCOPED`, no heads. |
| `history` that is not a list of objects, a place of rows that is not a list, a row that is not an object, an `effect` that is not a string, a disposing row whose `path` is not a non-empty string | `FAIL`, `UNREADABLE_JSON` on `UNSCOPED`, no heads. |
| Disposed head whose task has no drift head: the selector does not load, stops, answers with another type or names a path outside the tree | `FAIL`, `NOT_CURRENT_HEAD` on the task, no heads. |
| Disposed head whose drift head is disposed too | `FAIL`, `NOT_CURRENT_HEAD` on the task, no heads. |
| Disposed head for which the selector chooses a file that is not a record of that task the gate read from the tree, or a record without a `record_id` | `FAIL`, `NOT_CURRENT_HEAD` on the task, no heads. An identity the graph does not hold is never published. |
| Disposed record whose `record_id` is also the identity of the head of another task | `FAIL`, `NOT_CURRENT_HEAD` on the task of the disposed record only. The other task keeps its result, whatever the order of the records is. |
| Disposed head whose identity comes from its reconciliation and not from a `record_id` | Read as every disposed head: the head of the drift validator, or `FAIL`, `NOT_CURRENT_HEAD` on the task. |
| Bytes in memory or an explicit graph that present the archive | The result of the working tree with the same bytes, on E1 and on E2. |
| Explicit graph with an `archive` that is not bytes | `FAIL`, `UNREADABLE_JSON` on `UNSCOPED`, no heads. |
| Explicit graph that disposes a head and presents no `selector`, or one that is not bytes | `FAIL`, `NOT_CURRENT_HEAD` on the task, no heads. |
| E2 on a record the archive of the commit disposes | `FAIL`, `NOT_CURRENT_HEAD` on the task. |
| E2 on the record the drift validator of the commit names for a disposed head | `PASS`, with that record as the head. |
| E2 with an archive of the commit that cannot be read as the archive | `FAIL`, `UNREADABLE_JSON` on `UNSCOPED`. |
| E2 when the drift validator of the commit cannot be read from Git or names no such record | The result of the graph stays: `FAIL`, `NOT_CURRENT_HEAD` on the task. |
| Git that does not start, fails or does not answer within 120 seconds when the gate reads a commit | The read gives no bytes and the listing is an enumeration error: the record, the archive or the directory is unreadable and the result is a finding, never `PASS`. |
| Listing of a commit that does not end with NUL or holds an empty name | An enumeration error, as a listing Git did not give: no name of a cut listing is read. |

The path of a row is compared after the lexical normalisation the gate
applies to every path it receives. The selector is consulted only for a
disposed head. The drift head is the file the selector chooses. It replaces
the disposed head only when it is a record of that task in the graph of the
gate, it is not disposed and it has a `record_id`: that `record_id` is the
head. The gate takes the identity from its own graph and never from the
chosen file, so a file outside the graph and a commit alone name no head.

## Fast path and workflow guard

Readings of `CI-STATO-RAPIDA (2026-11-14)`, of `DR-FORMATO-OPZIONI
(2026-11-12)` and of option 1 of `REM-0066-GUARD-ADMISSION (2026-11-15)` that
the code of the unit applies. Each is the more restrictive one. The row on
the answer of the classifier is option 1 of
`OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK (2026-12-07)`.

| Subject | Reading |
| --- | --- |
| Gates of the fast path | `scripts/run_state_only_ci_path.py` runs every command of `state_sync_local_gates.commands` of `reports/development/EXECUTION_STATE.json` that names a script of `scripts/`, with the interpreter and the base of the pull request. A test compares the two lists. A command of the workstation outside the repository is not run in CI. |
| Raw diff of the classifier | A record of `git diff --raw -z --no-abbrev` has two modes among `000000`, `100644`, `100755`, `120000` and `160000`, two object ids of 40 lowercase hexadecimal characters and a status. An addition has the mode `000000` and the null id on the left and none of them on the right. A modification has neither on either side, and its two ids or its two modes differ. Any other record gives `full` with `git_error`. |
| Git of the classifier and of the format check | A Git that does not start, or does not answer within 120 seconds, is read as a Git that fails: `full` with `git_error`, exit 1 with `git_error`. |
| Object id in an answer of Git | An answer that names one commit or one tree is 40 lowercase hexadecimal characters and one line feed, and nothing else. A blank of any kind, another line end, a second line, another length and a character that is not ASCII are not that answer, and the answer is never trimmed. The classifier and the format check then answer `git_error`. The projection check answers `parent unreadable`, the plan lists are unreadable, the producer reports `head is not the expected head` or `inputs tree unresolved`, and the drift validator has no base: `assurance base unavailable`. The producer reads a clean tree only from an empty answer of `git status`. |
| Commands of the fast path | A gate command that does not start is a failed gate: the runner answers 1. The five scripts that end while they are imported are stopped the same way and their JSON files are restored. |
| Report of the schema script | Its lines end at a line feed. The known report is its 97 `PASS` lines, the one known `FAIL` line, the total and the results line, each a line of its own; another boundary between two of them is not the known report. |
| Lines of a decision request | A line ends at a line feed, as for the `grep` the decision prescribes. A carriage return before the line feed is not part of the line. No other character ends a line. |
| End of the options section | `## Opzioni` ends at the next title of level 1 or 2: a line that begins, after at most three spaces, with one or two `#` not followed by a third, or a line of `=` or of `-` under a line of text. An option after that title is outside the section. The options of one question, under `### Opzioni del quesito X`, end at the next title of any level, written in the same ways. A run of `=` or of `-` under an empty line or under a fenced block is not a title. |
| Answer of the classifier in the workflows | The step `Classify pull request CI route` has one text in the three workflows. It publishes `route=state_only` only when the classifier of the base commit ended with status 0 and `cmp -s` finds its file equal to the line `route=state_only` with its line feed. In every other case it publishes `route=full`: `cmp` is missing, the file was not written, is empty, has a second line, another line end or one more byte. The step writes the published line itself with `printf` and never copies the file of the classifier. The file is removed before the classifier runs. Each of the two commit ids is checked as the whole value, 40 characters of the sixteen digits `0123456789abcdef` listed one by one, so the check does not depend on the locale. The classifier does not change: it writes one line. |
| Position of the admitted delta | Each fragment the workflow guard removes stands at a fixed offset of its workflow. A fragment that moved is a difference of bytes and fails the guard. |
| Count of a decision request | The count is the one of the prescribed `grep`: every line of the file, also inside a fenced block. A line inside a fenced block is not an option, so a counted line there makes the count differ from the number of options: exit 1 with `option_in_fence`, or with `option_only_in_fence` when the section has no other option. |
| Git record of the format check | A record of `git diff --name-status -z` with an empty name is not a record: exit 1 with `git_error`. |
| Title of an option | The title between the two `**` holds at least one letter or one digit. A title of blanks or of punctuation alone is not a title: the line is not an option, exit 1 with `plain_list`. |
| Other numbered lists of the options section | A line of the section that begins with an optional capital letter, one or more digits and `.` or `)`, followed by a blank or by the end of the line, is a numbered list entry, with any number of digits. When it is not an option in the prescribed form the result is exit 1 with `plain_list`. A label of three digits is never an option: the prescribed `grep` counts one or two. |
| Reference of the workflow test | `WorkflowInvariantTests` of `reports/tests/test_classify_pull_request_ci_route.py` compares the three workflows with their text at the baseline of the workflow guard, `82b71d0db410bcdb8124e8ec8a8235631ecfa1fa`. It never reads `origin/main`, which holds the route after the integration. |
| Probe branch of the route proofs | `REM0066_PROBE_BRANCH` of the workflow guard test is `None` in Q. On the probe base it is `governed/rem0066-ci-probe-` followed by lowercase letters, digits and dashes. With a name the guard removes the line `      - <name>` that follows `      - main` in the `pull_request` triggers of each of the three workflows, once, before it checks the offsets, which stay those of Q. Without a name, or with the line elsewhere, twice or missing, the guard fails. |

## Readings fixed before the red tests

The adopted options do not name a code or a form for every malformed input.
Where they are silent this contract takes the most restrictive reading. No
result that was `FAIL` becomes `PASS`.

| Subject | Reading |
| --- | --- |
| Malformed step object | The code of the head of that step. |
| File above the ceiling, link, directory, file outside ROOT | `ARTEFACT_ABSENT`. |
| JSON nesting | More than 32 nested containers is unreadable. The files of the unit have at most 9. |
| Bytes of the receipt that differ from `receipt_sha256` | `OUTCOME_MISMATCH`, the code the acceptance matrix gives to an outcome with other bytes. |
| Campaign result of the other scope | `ARTEFACT_KIND_MISMATCH`: the full campaign and the distinct check are two kinds. |
| Attachments | The list is exactly the 21 entries. The service log is `kubernetes-runtime.log`, the only log of the services a passing lane writes with an admitted extension. |
| Provider conflict in the receipt | `ARTEFACT_RESULT_NOT_PASS`. |
| Route proofs that do not show both routes | `ARTEFACT_RESULT_NOT_PASS`. |
| Renames in the change set | Listed as a deletion and an addition, so the change set does not depend on the Git configuration. |
| Equal consecutive manifests | Not a transition. |
| Key left out of a manifest | The adopted text writes a missing step as `null` and names two transitions. A manifest that drops a key it had is neither: the comparison never reads a key that is not there as `null`. The two manifests of `65cdb6e3e085645609c669c5b3780321fde28ec3`, written before `route_proofs` and `verification` existed, keep their nine keys, and the rebind after them adds the two. |
| Seal and the last step | The adopted text has S write `verification` when every other step has a value, and has V cite the final stdout of the roles scan. So the manifest before the seal has every other step, and a seal that also writes the roles scan is not a transition. |
| Route proofs | The state-only proof changes one of the four state files, the code proof one `.py` file. The descriptor is read against the three workflows and the guard test by name. |
| Input record | Every path of the change set is an input, an absent path or cycle data. The scanner refuses a record that does not add up. The scanner does not name the archive: that the two cycle data files are not inputs is checked by the oracle of the input record. |
| FIXED cell | The class is named before the parenthesis and its members inside it. |
| Archive in the current-head gate | The adopted text asks that both gates name one head and is silent on an archive or a drift answer that cannot be read. Each is a finding of the gate. It is never read as the head of the graph. |
| One head on E1 and E2 | The adopted text names the heads of the working tree. Entry E2 reads the same archive at its commit: the record E1 names is the only one that passes E2. This is the one result that was `FAIL` and is now `PASS`, and it is the head the adopted text already names. |
| One decision on every store | The adopted text asks that the two gates name one head and that E1, E2 and E3 are projections of one decision on the graph. The disposition is read inside that decision, so bytes in memory and an explicit graph give the result of the working tree. On those two the record E1 names passes E2 as it does on a commit: the same result as the row above, on the same head. |
| Jobs of a route proof | The adopted text asks for the jobs that ran. A descriptor shows a route only when its jobs do: the parts ran on `full` and were skipped on `state_only`, and the aggregator passed on both. |
| Verification receipt | The adopted text gives its fields. The projection check reads them against the manifest and asks for the result `GO_FOR_EVIDENCE_SEAL`. |
| Provider of the verifier | The adopted text names the excluded providers in the review receipt and the verifier in the verification receipt. The seal is refused when the two disagree: a verifier of a provider the review receipt bars does not seal. |
| Totals of a scan report | The adopted text asks six cells for each row and a cited test for each row, and lets the consumer check type, subject and result. A report whose totals the producer cannot write with `PASS` is read as a result that is not `PASS`. |
| Matching line of the guard test | One line names the probe branch. The offsets of the admitted delta are measured after the guard removed the trigger line of that branch, so they are those of Q. |
