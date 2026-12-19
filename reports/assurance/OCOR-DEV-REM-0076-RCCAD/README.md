# OCOR-DEV-REM-0076 - Pin the GitHub Actions and runners reported by S05

Authority: `FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10)` point 4,
`OCOR-DEV-REM-0076-S05-GUARD-ADMISSION (2026-12-13)` option 1, `PERCORSO-G6 (2026-12-10)`,
`CONTINUITA-OPERATIVA (2026-11-13)`.

Base of this contract: `origin/main` `a90ad387a584996df75580ea61c553d5817c790e`.
Implementers of the unit, to declare in the record and in every request: Codex CLI
`gpt-6.3-astra` (OpenAI), iteration 1, read-only inventory; OpenCode
`subq-savant-1.4-free` (Subquadratic), from iteration 2.

## Property

After this unit every action reference in the five workflows named below is a full
40-hex commit and every runner reference is a fixed image tag. At the same time both
guard modules still prove byte identity of every workflow and of the campaign
supervisor against baseline `82b71d0`, and the historical proofs against `9b4d3be`,
`7cd5f7a` and `80a97ba` still pass. They do so by restoring the pre-pin view only inside
those comparisons, and only after checking the pins on the actual file.

## Exact delta

26 substitutions in 5 files: 24 action references and 2 runner references. Only the
value to the right of `uses:` or `runs-on:` changes. Indentation, comments, line
terminators and every other byte stay identical. The proposed values reuse the pins
already present in this repository for the same actions.

| File | Lines (base) | Substitutions | Count each | sha256 before | sha256 after |
| --- | --- | --- | --- | --- | --- |
| `.github/workflows/ocor-auto-merge.yml` | 27 | `ubuntu-latest` -> `ubuntu-24.04` | 1 | `c3d90ec2b956ce0e859ec8fec61e9d1cf0458b9c6d6977aefc741b2b36b20b06` | `508229518e6a3589fcc5f931e6ed05ec36919f1506ff571399a4d0cb950247ed` |
| `.github/workflows/ocor-lld-add-alignment.yml` | 27, 30, 37 | `ubuntu-latest` -> `ubuntu-24.04`; `actions/checkout@v4` -> `actions/checkout@11d5960a326750d5838078e36cf38b85af677262`; `actions/upload-artifact@v4` -> `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` | 1, 1, 1 | `c9adf5ac14aefb944e33c6948cf2238b1f6355d4fb744a1fc23ac26ade44e6dc` | `e834348cb4be92e7908a18799775330da534d8a872d92eeb074d4498cafda7bd` |
| `.github/workflows/ocor-poc-ci.yml` | 22, 42, 78, 98, 118, 138; 23, 43, 79, 99, 119, 139; 26, 46, 82, 102, 122, 142 | `actions/checkout@v4` -> `actions/checkout@11d5960a326750d5838078e36cf38b85af677262`; `actions/setup-python@v5` -> `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065`; `astral-sh/setup-uv@v6` -> `astral-sh/setup-uv@d0cc045d04ccac9d8b7881df0226f9e82c39688e` | 6, 6, 6 | `9b209460e757a91f809aa1f68064191a5dfa9f5f730a14b574076b64fd27e553` | `d976be5042156fe0647918b4186d5cd4bdc820b24188744d0442c3b719c3fca8` |
| `.github/workflows/ocor-supply-chain.yml` | 24, 26, 319 | `actions/checkout@v4` -> `actions/checkout@11d5960a326750d5838078e36cf38b85af677262`; `actions/setup-python@v5` -> `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065`; `actions/upload-artifact@v4` -> `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` | 1, 1, 1 | `aab635eafb71a3ad705329b8a44d3eba8c06da5688206bd83bb75d2bef34d30d` | `38d3c9790ec6566f75d3f756963aacd17d8c6a70898b2368be931439194ac46a` |
| `.github/workflows/ocor-tooling-bootstrap.yml` | 28 | `actions/setup-node@v4` -> `actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020` | 1 | `82569251c77873e58fe8e2aa7636ff66cad00e8923bcc15bf6bbf5d3edb5369c` | `4d7544d62fd8c95d1956b08eb43217bd36b5543d7c8e68d108bd3b5d5aac34d9` |

The two `astral-sh/setup-uv` occurrences already pinned in
`ocor-tooling-bootstrap.yml` (lines 26 and 69, `d0d8abe699bfb85fec6de9f7adb5ae17292296ff`)
stay unchanged. All ten before/after digests above were reproduced in memory from the
base blobs and this table with `hashlib.sha256`; all match the decision request.

A local reproduction of the S05 rule (action references without a 40-hex commit,
runners ending in `-latest`) at the base finds exactly these 5 files and 26
occurrences, and no other workflow. After the delta it must find none.

## Shared restoration function

`restore_rem0076_pins(path, text) -> str` lives in
`reports/tests/test_kind_teardown_observation.py`; `reports/tests/test_rem0034_secret_registry.py`
imports it (that module already imports `normalize_rem0034_secret_scanner` from the first).

- A path outside `REM0076_PATHS` is returned unchanged.
- For an admitted path: (1) `sha256(text)` must equal `REM0076_PINNED[path]`; (2) for each
  `(new, old, count)` of `REM0076_SUBSTITUTIONS[path]`, in the declared order,
  `text.count(new)` must equal `count`, then every occurrence is replaced by `old`;
  (3) `sha256(text)` must equal `REM0076_ORIGINAL[path]`; (4) return `text`.
- Any mismatch raises `AssertionError('REM-0076 pin drift: ' + path)` and returns
  nothing. A partial restore is never accepted.
- The two digests per path are the authority fixed above. Position is bound by both
  digests; value and count are checked explicitly for every substitution.
- The function never writes files and never calls Git.

Consumers:
- `current_baseline_proof`: for each workflow path, restore before the existing
  normalisation chain (REM-0066 route, REM-0068 tooling, campaign supervisor).
- `assert_governed_workflow` / `observation_only_proof`: restore the working-tree side
  only; the historical side is read from the fixed revision.
- `test_rem0034_secret_registry`: in every historical YAML or textual comparison the
  current file is first restored, and only the restored view is compared with
  `80a97ba`; the pins are checked on the actual file before the comparison.

## Acceptance matrix

Entry points: E1 `restore_rem0076_pins`; E2 `current_baseline_proof`; E3
`observation_only_proof` / `assert_governed_workflow`; E4 the REM-0034 historical
comparisons; E5 `scripts/validate_ocor_development_plan.py --authorized-extension`.

Input classes: C1 exact pinned file; C2 one substitution value altered; C3 one
occurrence missing; C4 one occurrence duplicated; C5 an admitted fragment relocated;
C6 file absent or unreadable; C7 original unpinned file; C8 unrelated byte altered.

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | ACCEPT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| E2 | ACCEPT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| E3 | ACCEPT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| E4 | ACCEPT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| E5 | ACCEPT | N/A | N/A | N/A | N/A | N/A | N/A | N/A |

32 content cells (4 x 8), all applicable, plus 2 path cells for E5 (an enumerated new
path is admitted, any other path is rejected), for 34 applicable cells. E5 does not
read workflow content, so C2-C8 are N/A for it: they are handled by E1-E4 on the same
bytes. Every REJECT is an `AssertionError`, with the existing message of the consumer
where one exists, and never a PASS.

## Positive and negative example

Producer: the delta table above. Consumer: `current_baseline_proof`.
Positive: apply all 26 substitutions to the five files at the base; the five digests
are those in the table; restore them; the existing chain reduces them to `82b71d0` and
the proof passes.
Negative: change the last character of one pinned checkout commit; the per-path digest
check fails before any replacement, and the proof reports the byte drift for that path.

## Oracle

- Restoration: a test recomputes the ten digests from the base blobs and the
  substitution table with `hashlib`, without importing the production helper, and
  compares them with the constants. The constants are data of the decision request.
- Historical proofs keep their existing oracles: the bytes of `82b71d0`, the AST
  against `7cd5f7a`, the YAML and text against `80a97ba`.

## Pin inventory at the base and requalifications

Measured at `origin/main` `a90ad387` with `select_current_heads(Store(Path.cwd(), "origin/main"))`:
75 tasks, 0 findings. Heads that fix a file this unit changes:

| File | Current head |
| --- | --- |
| `.github/workflows/ocor-poc-ci.yml` | `OCOR-DEV-0003-requalified-rem0051-f2f40d030a3a` (`reports/evidence/G0/OCOR-DEV-0003.requalified-rem0051.json`) |
| `.github/workflows/ocor-supply-chain.yml` | `OCOR-DEV-0005-requalified-rem0073-3227399c5404` (`reports/evidence/G0/OCOR-DEV-0005.requalified-rem0073.json`) |
| `reports/tests/test_kind_teardown_observation.py`, `reports/tests/test_rem0034_secret_registry.py` | `OCOR-DEV-0075-requalified-rem0075-c-3955c68754a8` (`reports/evidence/G2/OCOR-DEV-0075.requalified-rem0075-c.json`) |

No current head fixes the other three workflows or the plan validator. Requalify
`OCOR-DEV-0003`, `OCOR-DEV-0005` and `OCOR-DEV-0075` as regression-only, per
`NCP-UNBINDABLE-REQUALIFICATIONS (2026-11-02)`: each new record names in `supersedes`
the head selected on `origin/main`, uses inputs measured at the execution commit
(`EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`, option A1), and declares no qualifying
requirement unless its realigned tests exercise a bindable requirement in full. If
`origin/main` moves before the merge, remeasure.

## Enumerated paths for the plan validator

Admitted with exact entries, no patterns:

- `.github/workflows/ocor-lld-add-alignment.yml`;
- `reports/assurance/OCOR-DEV-REM-0076-RCCAD/README.md`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/OCOR-DEV-REM-0076.json`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/campaign-result.json`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/distinct.log`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/precheck.json`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/precheck.log`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/suite-rem0076.junit.xml`,
  `reports/assurance/OCOR-DEV-REM-0076-RCCAD/artefacts/suite-rem0076.log`;
- `reports/evidence/G0/OCOR-DEV-0003.requalified-rem0076.json`,
  `reports/evidence/G0/OCOR-DEV-0003.requalified-rem0076.log`,
  `reports/evidence/G0/OCOR-DEV-0003.requalified-rem0076.trace`,
  `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0076.json`,
  `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0076.log`,
  `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0076.trace`,
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0076.json`,
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0076.log`,
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0076.trace`,
  `reports/evidence/G0/MANIFEST.json`, `reports/evidence/G2/MANIFEST.json`;
- the two plan files, settled by the validator only:
  `reports/planning/OCOR_PLAN_RUN_STATE.json`,
  `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md`.

Any other path stops the unit: open one decision request.

## Stop conditions

- Any of the five preimages differs from the digests measured in the delta table:
  stop and open one decision request (PO decision of 2026-12-13, point "Preimmagini").
- A needed path is outside the list above, or a requalification needs another exact
  file name: stop and open one decision request.
- The guard module cannot keep every existing assertion and case: stop.
- The S05 scanner is not on `origin/main` at the base, so the official S05 re-scan is
  `NOT_EXECUTED` in this unit until the alignment guard is integrated. The local
  reproduction of its rule is recorded as such and is never called S05.
