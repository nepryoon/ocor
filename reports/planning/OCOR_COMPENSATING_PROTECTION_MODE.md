# OCOR Compensating Protection Mode

## Disposition

`main` is protected server-side by ruleset `23412233` ("Require status checks to
pass before merging", target `branch`, enforcement `active`, zero bypass actors,
conditions including `~DEFAULT_BRANCH`). The compensating mode is therefore
resolved: `compensating_protection.enabled` is `false` and its `status` is
`RESOLVED_SERVER_SIDE`. Every other field of that object is unchanged, including
`server_side_equivalent: false`, `inputs_tree_sha` and
`coordinator_branch_pattern`: this document is not a substitute for the server-side
control and claims no equivalence.

- Ruleset: `23412233`, active since 2026-09-15.
- Source: `gh api repos/nepryoon/ocor/rulesets/23412233`.
- Head checked: `origin/main` `a05c3a4f6e38266f4bf882e3baec726b48431f4e`, checked on
  2026-12-19.

## Mandatory contexts

The ruleset requires these thirteen contexts, in this order:

1. `contract`
2. `unit`
3. `integration-postgresql`
4. `backend-compatibility-not-ba-evidence`
5. `evidence`
6. `mandatory-gates`
7. `rccad-methodology`
8. `delivery-activation`
9. `validation-closure`
10. `supply-chain`
11. `type-and-lint-gate`
12. `tooling-policy`
13. `fgm-contract-readiness-not-runtime-evidence`

They are exactly `latest_ci_evidence.required_checks` of
`reports/development/EXECUTION_STATE.json`, without duplicates, and exactly
`mandatory_check_contexts` of `docs/development_plan/OCOR_DELIVERY_RUNNER_CONFIG.json`.
The runner requires branch protection for every merge
(`require_branch_protection_for_merge: true`).

## Residual risk

The ruleset is the server-side control; no residual platform gap is claimed here.
This document does not change the evidence fence: `E1=0`, `E2=0`, `Verified=0`,
runtime `NOT_ESTABLISHED`, PoC and Production `NO-GO`.
