# OCOR-DEV-REM-0067 — CI Fuseki label contract

Design contract for the unit required by FUSEKI-ETICHETTA-CI (2026-11-21), points 2–8, with the identifier rule of FUSEKI-ETICHETTA-CI-ORDINE (2026-11-21). This file is that contract. The first publication was the one design review. A later commit on this branch may correct the contract after that review. It does not change production behaviour.

## Identifier

The identifier is `OCOR-DEV-REM-` plus the highest four-digit `OCOR-DEV-REM-NNNN` on `origin/main` and in remote branch names (case-insensitive), plus one. Gaps are not filled.

Measured on `origin/main` `618e72c00f994e8ea8899914548cc38743aa4569`:

- `git grep -h -o -E 'OCOR-DEV-REM-[0-9]{4}' origin/main | sort -u | tail -n 1` prints `OCOR-DEV-REM-0066`.
- `git branch -r | grep -oE -i 'ocor-dev-rem-[0-9]{4}' | tr '[:lower:]' '[:upper:]' | sort -u | tail -n 1` prints `OCOR-DEV-REM-0066`.

No `OCOR-DEV-REM-0067` is present on `origin/main` or in remote branch names. The next identifier is `OCOR-DEV-REM-0067`.

## Property

After every run of the CI bootstrap on a machine, `docker image inspect ocor/jena-fuseki:6.2.0` has the same outcome as before that run: the same id, or absent if it was absent.

The CI bootstrap builds and qualifies Fuseki on its own label, distinct from `build.output_image`, and starts the CI stack on that label. `scripts/verify_external_services.py` expects the CI label only for the stack started by the CI bootstrap. The development bootstrap is unchanged. Nothing the CI leaves under `.ocor/` changes the image the development bootstrap uses.

`build.output_image` in `infra/services.lock.json` stays `ocor/jena-fuseki:6.2.0`. The CI label is the constant `ocor/jena-fuseki:ci-6.2.0`. It is distinct from `build.output_image`, from `ocor/jena-fuseki:preserve-f5a11814`, and from `ocor/jena-fuseki:ci` (the optional tag of `build_ci_image` in `scripts/acquire_fuseki_archive.py`, which this unit does not change). `infra/services.lock.json`, `infra/fuseki/local_identity.lock.json`, the Dockerfile, gates, thresholds, and claims stay unchanged. The lock id compared by the development bootstrap remains `sha256:` plus `build.output_sha256` (`f5a11814be3a91bccb54a38afc1e0bfceeb9bacd6071a3d06741aae5ff8940c1` at this base).

## Mechanism

`ci_resources()` already writes `.ocor/ci-resources.yaml` and the CI bootstrap already passes it as a second Compose file after `deploy/bootstrap/compose.yaml`. Compose replaces a scalar `image` from the later file. The overlay therefore gains `services.fuseki.image` set to `ocor/jena-fuseki:ci-6.2.0`, beside the existing `JVM_ARGS`. `deploy/bootstrap/compose.yaml` stays `image: ocor/jena-fuseki:6.2.0` plus `build: {context: ../../infra/fuseki}`, with no `pull_policy`. An environment variable is not used, because this overlay can carry the label.

The overlay sets `image` and does not remove `build`. The merged Fuseki service still has `build.context` `../../infra/fuseki`. On Docker Compose v5.8.0, a throwaway project that is not `ocor-bootstrap` and does not use the name `ocor/jena-fuseki` shows the policy this file binds to a flag, not to a future Compose default:

- `image` absent, `up` without `--no-build`: Compose builds and names that `image`.
- `image` present, build context changed, `up` without `--build`: the id is unchanged.
- `image` absent, `up --no-build`: the image is not created.
- an overlay that only replaces `image`, that name absent, `up` without `--no-build`: Compose builds the overlay name and does not create the base name.
- the same overlay with `up --no-build` and the overlay name absent: neither name is created.

`provision()` builds with `-t ocor/jena-fuseki:ci-6.2.0` and inspects that label. It never builds, tags, or removes `ocor/jena-fuseki:6.2.0`. Every `docker compose up` in the CI bootstrap that includes the Fuseki service keeps `--no-build`. At this base that is the complete-stack `up` in `scripts/bootstrap_ci_environment.py`. The `spire-server` `up` does not name Fuseki, and `spire-server` does not depend on Fuseki, so that command does not build Fuseki and stays as it is. A later change that makes that `up` include Fuseki must pass `--no-build` too. The CI image id may differ from `build.output_sha256`; the CI bootstrap does not gain a new identity gate. The development bootstrap keeps its own gate: it rebuilds onto `ocor/jena-fuseki:6.2.0` with `--no-cache` only when that label is absent or its id is not the lock id, then fail-closes if the built id is still not the lock id.

The typed check gains an optional `--expected-fuseki-image`. Omitted, the expected image stays `build.output_image`. The CI bootstrap passes `--expected-fuseki-image ocor/jena-fuseki:ci-6.2.0` only on the typed-check command inside `provision()`. The flag is not read from the environment and not from `.ocor/ci-resources.yaml`. When the running `Config.Image` differs, the development path (flag omitted) keeps the current sentence `fuseki running image differs from the exact services.lock.json entry`. At this base that sentence occurs only in `scripts/verify_external_services.py`. The CI path adds a separate sentence that names `ocor/jena-fuseki:ci-6.2.0`. Status values stay `READY`, `DEGRADED`, `UNREACHABLE`, and `NOT_PROVISIONED`. The enum is not reduced. After the container has already matched, a ping that raises `OSError` or `URLError` stays `UNREACHABLE`, and a ping status other than 200 stays `DEGRADED`.

Teardown does not `docker rmi`, `docker tag`, build, or prune either label. `ocor/jena-fuseki:preserve-f5a11814` is not created, moved, or removed by this unit.

## Consumers of the Fuseki image name

Producers that can write a Fuseki tag, at this base:

| Producer | Tag it writes | This unit |
|---|---|---|
| `scripts/bootstrap_ci_environment.py` `provision()` `docker build --pull -t` `build.output_image` | `ocor/jena-fuseki:6.2.0` | Retarget to `ocor/jena-fuseki:ci-6.2.0` |
| `scripts/bootstrap_development_environment.py` `docker build --no-cache -t`, only when the id mismatches or the label is absent | `ocor/jena-fuseki:6.2.0` | Unchanged |
| `scripts/acquire_fuseki_archive.py` `build_ci_image` (`--build-ci-image` only) | `ocor/jena-fuseki:ci` | Unchanged; not the CI bootstrap |

Readers that do not build:

- `deploy/bootstrap/compose.yaml` hardcodes `ocor/jena-fuseki:6.2.0`. Development compose and a bare `docker compose -f deploy/bootstrap/compose.yaml` do not pass the CI overlay.
- `scripts/verify_external_services.py` `check_fuseki` compares `Config.Image` with `build.output_image`. Only the CI bootstrap’s typed check will pass the CI label.
- `infra/services.lock.json` and `infra/fuseki/local_identity.lock.json` name `output_image`. Neither file changes.
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0052.py` asserts the compose image string. It stays true because the compose file stays.
- Workflows `.github/workflows/ocor-rccad.yml`, `ocor-delivery-activation.yml`, and `ocor-validation-closure.yml` call `scripts/bootstrap_ci_environment.py --execute` and `--teardown --execute`. They move the governed label today only through `provision()`.
- `scripts/run_local_lane_campaign.py` runs those two commands inside a private `dockerd` (`--data-root /var/lib/docker`), not on the workstation engine.
- `scripts/capture_environment_evidence.py` calls `typed_health_checks(..., execute=False)` and does not pass `--expected-fuseki-image`, so it stays on the development expectation. This unit does not change that file.
- `ocor-runtime/tests/tasks/test_ocor_dev_0079.py` asserts the closed status set `READY`, `DEGRADED`, `UNREACHABLE`, `NOT_PROVISIONED`. The set stays. This unit does not change that test.
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0038.py` loads `scripts/verify_external_services.py` and does not assert the Fuseki tag. Unchanged.
- `scripts/ocor_bootstrap_lib.py` requires `build.output_image` on a lock entry that uses `build`. It does not read the CI label. Unchanged.
- `infra/services.lock.schema.json` patterns `output_image`. Unchanged.

The five readers above do not execute `docker build` or `docker tag`. No other file under `scripts/`, `deploy/`, `infra/`, `.github/`, or `ocor-runtime/` executes `docker build` or `docker tag` onto `ocor/jena-fuseki:6.2.0`.

## Matrix

Seven entry points: E1 CI bootstrap `--execute`; E2 CI bootstrap `--teardown --execute`; E3 development bootstrap `--execute`; E4 `docker compose` of `deploy/bootstrap/compose.yaml` alone; E5 typed check of the CI stack (flag set); E6 typed check of the development stack (flag omitted); E7 local campaign lanes.

Twenty-four states: governed image `LOCK_ID` (the lock `output_sha256`), `OTHER_ID`, or `ABSENT` (3); CI label present or absent (2); build cache warm or cleared (2); `.ocor/ci-resources.yaml` present or absent (2). Cell count: 7 × 24 = 168. The credential guard is not an extra axis: if `.ocor/bootstrap.env` exists, E1 still fail-closes before any build, as today.

Cache warmth never selects the tag. It only affects layer reuse of a build that the entry point already performs. The residue file is overwritten by E1 and is not an input of E3, E4, or E6.

Outcome function:

- E1, every state: governed id unchanged, including absent staying absent. The explicit build tag is `ocor/jena-fuseki:ci-6.2.0` and never `ocor/jena-fuseki:6.2.0`. Every Fuseki-including `up` passes `--no-build`, so Compose does not apply the build policy to either label. On success the Fuseki container `Config.Image` is `ocor/jena-fuseki:ci-6.2.0`. A pre-existing CI label may move to the new id of that explicit build. E1 does not read the residue to choose the tag. The `spire-server` `up` does not include Fuseki.
- E2, every state: no build and no tag change of either label. The CI label stays present if it was present and absent if it was absent.
- E3, governed id already `LOCK_ID`, every other state: no Fuseki build, and compose is started from `deploy/bootstrap/compose.yaml` only. CI label and residue do not cause a rebuild and do not change the image. The development compose `up` does not pass `--no-build`; with the governed image already present it does not rebuild that image.
- E3, governed `OTHER_ID` or `ABSENT`: unchanged mismatch path. It may `docker build --no-cache -t ocor/jena-fuseki:6.2.0` and fail-closes unless the result is `LOCK_ID`. CI label and residue do not enter that decision. That path is outside this unit because the development bootstrap stays unchanged.
- E4 is a bare `docker compose -f deploy/bootstrap/compose.yaml` with no CI overlay, no `--build`, and no `--no-build`. It is not the CI bootstrap.
- E4, governed image present (`LOCK_ID` or `OTHER_ID`), every other state: no build and no tag change. The service image stays the compose file’s `ocor/jena-fuseki:6.2.0`.
- E4, governed image `ABSENT`, every other state: Compose applies the unchanged build policy and can create `ocor/jena-fuseki:6.2.0`. This unit does not close that path. The CI-bootstrap property does not say that a bare compose up leaves an absent governed label absent.
- E5, every state: the expected image is only the CLI argument `ocor/jena-fuseki:ci-6.2.0`. Container absent: `NOT_PROVISIONED`. Any other `Config.Image`, or a present container that is not running, is paused, or is not healthy: `DEGRADED` with the CI sentence. Image match and a ping `OSError` or `URLError`: `UNREACHABLE`. Image match and a ping status other than 200: `DEGRADED`. Image match and ping 200: `READY`.
- E6, every state: the expected image is only `build.output_image`. A container on the CI label is `DEGRADED` with the existing lock sentence. Residue cannot switch E6 onto the CI label. Container absent: `NOT_PROVISIONED`. Image match and a ping `OSError` or `URLError`: `UNREACHABLE`. Image match and a ping status other than 200: `DEGRADED`. Image match and ping 200: `READY`.
- E7: E2 then E1 on the lane’s private engine. The workstation labels `ocor/jena-fuseki:6.2.0` and `ocor/jena-fuseki:preserve-f5a11814` are not arguments of the lane. Inside the sandbox, E1 and E2 apply.

## Examples

Positive, producer to consumer. Producer: E1 with governed `LOCK_ID`, CI label absent, cache cleared, residue absent. Consumer: `docker image inspect ocor/jena-fuseki:6.2.0` before and after reports the same id, and `docker inspect ocor-bootstrap-fuseki-1` reports `Config.Image` `ocor/jena-fuseki:ci-6.2.0`.

Negative, producer to consumer. Producer: E6 against a running container whose `Config.Image` is `ocor/jena-fuseki:ci-6.2.0`, with `.ocor/ci-resources.yaml` present. Consumer: status `DEGRADED` and the sentence `fuseki running image differs from the exact services.lock.json entry`. The residue is not consulted.

Residual path, not an E1 failure. E4 with the governed label absent can create `ocor/jena-fuseki:6.2.0`. That is the unchanged Compose build policy. Proofs of E1 still require the governed inspect outcome to be unchanged, and they run where that label is not the workstation image.

## Oracle and proofs

The oracle is `docker image inspect` before and after, on real Docker. Mocks are only for local fault handling (a failed subprocess or a missing engine in a unit test). They are not the image-id oracle.

No proof, campaign, or command of this unit creates, moves, or removes `ocor/jena-fuseki:6.2.0` or `ocor/jena-fuseki:preserve-f5a11814` on the workstation Docker. Proofs that put a governed-labelled image at risk run in a lane sandbox, on a probe image labelled as the governed image inside that private engine.

RED comes before the production change, in a later iteration. It includes a real-Docker sandbox proof that today’s `docker build --pull -t ocor/jena-fuseki:6.2.0` moves that probe label when the cache is cleared. GREEN shows the same sandbox leaving the probe id unchanged and the CI container on `ocor/jena-fuseki:ci-6.2.0`. No existing test is removed or weakened. A changed test records the line before, the line after, and the reason.

## Design review disposition

One design review, request `OCOR-DEV-REM-0067-88d526421d77-pre`, head `88d526421d77cbe8db4f1a1546b41dcb929a7156`, base `618e72c00f994e8ea8899914548cc38743aa4569`. Outcome file sha256 `2486b876a4de96061d0eca5bdfa39120af580c1cb14edea1cea72b66cd9a89a5`. Reviewer Cursor, model `cursor-grok-4.6-xhigh`, vendor xAI. The implementer of the contract is Grok Build, grok-4.7, xAI. The reviewer is a reserve reviewer: same vendor, different model. The planned verifier of the later code is Codex (OpenAI). The outcome has one blocking finding and three advisory findings. This correction does not request a second design review.

The blocking finding is closed here. The previous E4 row said that a bare compose up does not create `ocor/jena-fuseki:6.2.0` when that label is absent. That claim is false for the unchanged compose file. The corrected E4-absent row states the residual path. E1 is bound to the CI tag and to `--no-build` on every Fuseki-including up, so the CI bootstrap does not take that path.

The three advisory findings are accepted. The overlay does not remove `build`, and `--no-build` is now an E1 bound. The status set keeps `UNREACHABLE`; a failed ping stays `UNREACHABLE`. The reader list adds the five files named above. None of those files change in this unit. The cell count stays 7 × 24 = 168.

## Later code, not this commit

Authorised production files, only after this review and only after `FUSEKI-ARCHIVE-COPY-20261123` is on `origin/main`: `scripts/bootstrap_ci_environment.py` and, for the expected Fuseki image alone, `scripts/verify_external_services.py`. `deploy/bootstrap/compose.yaml` stays unchanged. Another production file, a lock, a schema, or an approved contract stops the code and opens one decision request.

Sealed records that name a file this unit changes are requalified later as regression only. `select_most_recent` on `origin/main` chooses the head named by `supersedes`. No sealed record is rewritten. Head counts do not increase. This commit does not requalify them.

This commit adds exactly one allowlist entry, `reports/assurance/OCOR-DEV-REM-0067-RCCAD/README.md`, to `extension_paths` in `scripts/validate_ocor_development_plan.py`, and updates that script’s pinned sha256 in `reports/planning/OCOR_PLAN_RUN_STATE.json`. Both of those paths are already planning paths. The admission does not change validator behaviour beyond accepting this contract path. Records that pin the validator are not rewritten here; their regression requalification is part of the later code phase above.

Claims stay `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC and Production `NO-GO`.

## Code branch and current pin inventory

The code branch starts at `e9690c0954be9407b8c263a9fe932bf5b8a26f3b` (`origin/main`). The two prerequisite
merges are `3ecef4448c94aafe257c7e0069cbf50cb195838d` (governed local identity)
and `d7c4522618efcb29bd96e846446771f23d58b12b` (governed archive copy).
The design above is copied from `1ac9d2846624b55b5472d4d91d10104098ef3f99`.
The contract branch is retained as review history.

The RED/GREEN controls are appended to `reports/tests/test_ci_fuseki_archive.py`,
which CI already runs. Their Compose oracle reads the effective image from
`docker compose config`. The separate live check runs the actual CI bootstrap
and teardown in a fresh private Docker daemon, obtains the before/after image
IDs from that daemon, and reads the actual container `Config.Image`. A `FROM
scratch` probe marks the starting tag without relying on a particular previous
Fuseki build. The private daemon has a fresh build cache. Tests and live proof
logs remain distinct from the full campaign. The final unit record and retained
textual artefacts will live with this contract, and new regression records
will use the selected predecessors and the measured-input rules in force.

Read-only inventory on this base uses `discover_records(Path("reports/evidence"))`
and `select_most_recent(records)` for every task, then filters each selected
record's `inputs` by the two production paths, the test module, the validator
and planning outputs, and the G2, G4 and G5 manifests. The completed-task flag
comes from `EXECUTION_STATE.json` and does not filter the result. The three
completed-task pins all name the typed verifier. The other pins are recorded
here so their disposition can be checked before the final qualification.

| Task | Selected record | Input | Recorded SHA-256 | Completed task |
|---|---|---|---|---|
| `OCOR-DEV-0073` | `OCOR-DEV-0073-requalified-fuseki-20261121-dd0467f18816` | `scripts/verify_external_services.py` | `6bdb95c4b9ebc55c25ce5c1324469263cf885b24fd686a5dc9fa483aa7699b30` | Yes |
| `OCOR-DEV-0075` | `OCOR-DEV-0075-requalified-fuseki-20261121-dd0467f18816` | `scripts/verify_external_services.py` | `6bdb95c4b9ebc55c25ce5c1324469263cf885b24fd686a5dc9fa483aa7699b30` | Yes |
| `OCOR-DEV-0079` | `OCOR-DEV-0079-requalified-fuseki-20261121-dd0467f18816` | `scripts/verify_external_services.py` | `6bdb95c4b9ebc55c25ce5c1324469263cf885b24fd686a5dc9fa483aa7699b30` | Yes |
| `OCOR-DEV-REM-0018` | `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | `scripts/validate_ocor_development_plan.py` | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` | No |
| `OCOR-DEV-REM-0022` | `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | `scripts/validate_ocor_development_plan.py` | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` | No |
| `OCOR-DEV-REM-0023` | `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | `scripts/validate_ocor_development_plan.py` | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` | No |
| `OCOR-DEV-REM-0036` | `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | `scripts/validate_ocor_development_plan.py` | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` | No |
| `OCOR-DEV-REM-0037` | `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | `reports/planning/OCOR_PLAN_RUN_STATE.json` | `ae3fde4245d75d6e2cfb0065c326552cdc7404d406e8292fa2bc87f653e39c2c` | No |
| `OCOR-DEV-REM-0037` | `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3` | `scripts/validate_ocor_development_plan.py` | `3c0fb2aaff43a3a71916d286e59b1c3b17597cef0ed1edfde714b034fa3ba4b5` | No |
| `OCOR-DEV-REM-0038` | `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | `scripts/validate_ocor_development_plan.py` | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` | No |
| `OCOR-DEV-REM-0038` | `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | `scripts/verify_external_services.py` | `6bdb95c4b9ebc55c25ce5c1324469263cf885b24fd686a5dc9fa483aa7699b30` | No |
| `OCOR-DEV-REM-0053` | `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | `reports/planning/OCOR_PLAN_RUN_STATE.json` | `2cbe44c0bde095c486c1ab24c1e2e21e065744cf084bf9c510b116d89c7f2952` | No |
| `OCOR-DEV-REM-0053` | `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | `scripts/validate_ocor_development_plan.py` | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` | No |
