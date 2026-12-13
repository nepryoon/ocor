# OCOR-DEV-REM-0065

The [agentic risk map](../../../docs/security/OCOR_AGENTIC_RISK_MAP.md)
is an informative annex for OCOR-DEV-0069 under
FABLE52-POST-POC-PROGRAMME, point 2. All ten categories remain PARTIAL.
The map provides no evidence of conformance and changes no campaign criteria.

Grok Build (xAI, grok-4.7) wrote the original generator and tests.
Codex (OpenAI, gpt-6.3-astra per ASTRA-63) resumed the branch in loop
iteration 21, aligned it to main and updated the generator and tests.
The original red.log and green.log cover the initial ten tests.
[The implementation record](OCOR-DEV-REM-0065.json) identifies the
additional tests and retained outputs.

From the repository root, run the following commands in the frozen environment.

```sh
python scripts/generate_agentic_risk_inventory.py --check
python -m pytest -q -p no:cacheprovider --tb=short reports/tests/test_agentic_risk_inventory.py
```

Use `--write` to refresh only the two derived files in docs/security.
The generator checks the exact digest of the PO disposition before writing.
The November drift of the planning validator no longer affects the current
heads of 0005, 0050 or 0082. Historical records remain unchanged.

E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC and Production NO-GO.
