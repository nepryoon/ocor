# OCOR-DEV-REM-0071 — Concurrent OpenBao Transit initialisation

Base `2891ebb85308176693986e6c391bc816a0b1d6d8`. Authority is option 1 of
`OCOR-DEV-REM-0067-HELM-OPENBAO-MOUNT (2026-12-11)` at
`f213169fe672fe9ea29c591c5f5b1be8d7fd88b6`, SHA-256
`3cdc82e8ee8ec19418931bbcfbf5a1647070a0f15244c304d39fbab8ba07e90c`.
This remediation precedes the resumed qualification of REM-0067.

Helm and Compose consume the same operations program from
`deploy/helm/ocor-poc/compose.profiles.yaml`. The production scope is
`Transit.call` and `Transit.ensure_keys`. The existing Helm backup and
restore test remains the end-to-end consumer check. The recovery objectives and
key-custody constraints come from Requirement Register v1.1 line 355 and
ADD v1.3 line 3142.

| Boundary | Scenario | Observable outcome |
|---|---|---|
| Mount discovery | Exact mount already has type `transit` | Proceed to key confirmation |
| Mount creation | Mount absent and creation succeeds | Confirm exact mount type before creating keys |
| Mount creation | Two readers find the mount absent and one creation returns HTTP 400 | Both initialisers complete if OpenBao confirms the exact mount as `transit` |
| Mount confirmation | Missing, wrong type, denied, unavailable or invalid response | Fail before creating keys or reporting readiness |
| Key confirmation | New and existing encryption and signing keys, including concurrent creation | OpenBao reports the expected key names, algorithms and capabilities before readiness |
| Key confirmation | Either key is missing after creation, incompatible or unreadable | Fail before reporting readiness |
| Request and decode | Denied, unavailable or invalid response | Fail closed without logging authentication headers or response contents |

The positive producer-to-consumer example is two backup jobs observing the same
absent mount. One creates it. The other receives HTTP 400 and confirms its type
with a new read. Both confirm their keys and can each encrypt and sign.
The negative example is a mount already assigned to a different engine. The
initialiser fails before attempting key creation, so the backup cannot seal.
The oracle is the digest-pinned OpenBao API. The concurrency test coordinates
real initial reads without replacing the backend. Malformed transport responses
are separate local tests.

The base inventory selects
`OCOR-DEV-0049-requalified-rem0032-04b9dcb8cc77` for the only completed
task pinning the deployment file. Recheck the inventory for the final file list
and integration base. Run the existing 0049 suite against the real stack and
create a new superseding 0049 record with measured inputs. Preserve historical
records and run the complete campaign and independent verification before
integration. Record any affected tasks discovered by the final inventory.

Rollback is a revert of this change set. Abort qualification on a failed check.
Keep `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, and PoC
and Production `NO-GO`.
