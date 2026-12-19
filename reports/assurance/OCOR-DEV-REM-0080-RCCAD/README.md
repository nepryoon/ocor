# OCOR-DEV-REM-0080 · Contratto del percorso rapido

Il PO ha adottato l’opzione 1 di OCOR-DEV-REM-0071-STATE-SYNC-LIVE-INVENTORY il 13 dicembre 2026.
La richiesta a `2cb50c8bd260b5df0c7db0573976f19cb9cc78ba` ha SHA-256
`6805fc7b74b6cb3a2f14af56e839820ce7255a3ced67cb5d263b975281c36bd9`.
Implementatore di riserva Codex (OpenAI, profilo ASTRA-63 `gpt-6.3-astra`).
La base `2395f6d315900c9d9a511805526601ba421ae4a4` contiene la PR #974.
Il RED deve riprodurre separatamente i due errori sul merge
`018c04106c8b0094253072518ef7d9ed6a0d1126` e distinguere i log originali dai nuovi.

## Inventario precedente al RED

Su questa base, select_current_heads(Store(Path.cwd(), None)) in
scripts/validate_current_evidence_head.py restituisce 75 teste senza errori.
L’intersezione delle chiavi inputs dei record selezionati (980 ingressi di file)
con i cinque percorsi seguenti è vuota per ciascuna testa.

- reports/tests/test_classify_pull_request_ci_route.py
- reports/tests/test_rem0032_relay_probe.py
- scripts/validate_ocor_development_plan.py
- reports/planning/OCOR_PLAN_RUN_STATE.json
- reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md

Il validatore ammette già i due test. Le sole nuove ammissioni riguardano
questo README, OCOR-DEV-REM-0080.json e i depositi puntuali sotto artefacts
nella stessa directory. Si assestano i file di piano col validatore.
Nessuna riqualifica di un record storico. Nessuna modifica ad agente,
profilo Compose, marcatori, esclusioni, workflow, runner o casi live.

## Matrice di accettazione

| Prova | Positivo indipendente | Negativi deterministici |
| --- | --- | --- |
| test_five_ignores_partition_live_stack_from_the_reports_collection | Tre relay e sette Transit nell’ordine della richiesta, SHA-256 degli ID con LF finale e066e4c80c2a11a22cc1f7511726acd83b28db70b7cf947f8cd32a93a5b284b3. Tutti i 16 ID complementari di Transit nella raccolta rapida. Unione esatta senza duplicati. | Aggiunta, rimozione, spostamento, duplicazione e sovrapposizione. La perdita di un complementare fallisce anche se manca dalla raccolta totale. |
| test_everything_else_is_identical_to_the_0049_task_stage | Digest corrente e SHA-256 delle righe decodificate 539–608 inclusi i terminatori. Ripristino su copia dei soli byte storici 539–555 da 772e222a, con SHA-256 fissato. Digest storico integrale. Se disponibile, confronto dei configs e del probe con a0ee43d4. | Con e senza riferimento Git, mutare un byte prima, dentro e dopo il blocco, nel profilo e in un servizio diverso dai relay. Eliminare, spostare e duplicare il blocco. Rifiutare anche un riferimento disponibile incoerente. |
| scripts/run_state_only_ci_path.py | Merge di prova del candidato con governed/state-sync-rem0071-cycle0-20261212. Applicare i controlli del runner senza alterarne la selezione. | Ogni uscita diversa da zero impedisce di dichiarare superata la prova. |

Gli oracoli sono gli identificativi fissati dal PO e il contenuto storico,
indipendenti dalla logica dei marcatori e dal codice dell’agente. I digest
riguardano il documento decodificato con le sole eccezioni storiche dei relay.
La verifica statica non qualifica i backend. Seguono gate, revisione preventiva,
campagna, verifica indipendente e CI. Rollback mediante revert del change set,
senza riscritture. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.
