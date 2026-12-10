# PERCORSO-G6-REGISTRAZIONE-GOVERNATA

Status `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex, modello non esposto dal runtime, OpenAI.

## Contesto

`MISSION-THREAD-VIEW (2026-12-10)`, punto 6, e `PERCORSO-G6 (2026-12-10)`, punto 4, prescrivono la registrazione dopo l’integrazione di `OCOR-DEV-REM-0060`. La seconda decisione richiede una nuova richiesta se un controllo del repository impedisce la registrazione in un change set di solo stato. La coda di `OCOR-DEV-REM-0063` e `OCOR-DEV-REM-0070` può proseguire.

## Controlli

Sul commit di base `43c92285caf5a1f298cce4a91606debab2c9216b`, `scripts/classify_pull_request_ci_route.py`, funzione `classify_entries`, restituisce `full` con motivo `outside_closed_list` sulla modifica a `reports/development/NORMATIVE_CONFORMANCE_REGISTER.json` e sulle due aggiunte Markdown. La stessa funzione esclude il percorso rapido per l’aggiunta congiunta di più di una decision request o la combinazione di stato e richiesta. Il controllo `authorized planning-only diff` di `scripts/validate_ocor_development_plan.py` ammette il registro e rifiuta i due nomi nuovi `reports/development/decision_requests/MISSION-THREAD-VIEW.md` e `reports/development/decision_requests/PERCORSO-G6.md`. SHA-256 della misura `b2341bea96fab958f40962a648cda80a03db7950efa438a8b8a4cde0a02590f8`.

La registrazione richiesta porta insieme le due disposition, i rispettivi riferimenti, le modifiche a `NCR-PLAN-007` e `NCP-U16`, i due riepiloghi di `OCOR-DEV-0067` e le condizioni di avvio in `reports/development/EXECUTION_STATE.json`. Serve un ordine di pubblicazione ammesso che renda tutti questi riferimenti verificabili.

## Opzioni

1. **Registrazione atomica in un change set governato con CI completa.** Sostituire il solo vincolo di collocazione nella prima sincronizzazione di stato dei punti citati con la prima unità di registrazione governata utile, dopo `OCOR-DEV-REM-0060`. Ammettere esclusivamente le due righe esatte in `extension_paths` di `scripts/validate_ocor_development_plan.py` e rigenerare `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` con il validatore. Nel medesimo change set depositare le due disposition `DECIDED_BY_PO`, applicare tutte le modifiche di registro e stato già prescritte e registrare la pubblicazione nell’iteration log e nell’handoff. Inventariare prima i pin correnti e, se necessario, applicare le regole A1 e B2 vigenti. La registrazione richiede la verifica del digest di `po_decision_ref` sul blob, il test d’integrità del registro, il `PASS` del piano alla seconda esecuzione e byte stabili alla terza, i gate di evidenza e i tredici check verdi sull’HEAD esatto. La registrazione è atomica. Stima di due iterazioni, inclusa l’integrazione.
2. **Ammissione esatta seguita dalla registrazione governata.** Sostituire lo stesso vincolo di collocazione con due change set consecutivi. Il primo aggiunge soltanto i due percorsi esatti al validatore del piano, assesta gli stessi due file di piano, inventaria i pin con A1/B2 se applicabili e integra con la CI completa. Il secondo deposita le due disposition e la registrazione di conformità e di stato già prescritta, con i medesimi controlli di digest, integrità e CI. Il primo change set non cambia stato, registro o criteri. Stima di tre iterazioni. I destinatari vedono l’ammissione dei percorsi prima della registrazione e nessuna condizione di avvio cambia fra i due merge.

## Raccomandazione

Opzione 1. Mantiene i riferimenti e i dati che ne dipendono nello stesso merge e conserva l’esecuzione di tutti i controlli prescritti. L’opzione 2 aggiunge un passaggio intermedio in cui i percorsi sono ammessi mentre le decisioni e i relativi aggiornamenti restano da registrare.

## Impatto

La questione blocca la registrazione formale delle due decisioni. Contratti approvati, backlog, piano di tracciabilità, record sigillati, classificatore, soglie e condizioni delle campagne restano come stabiliti. Non si apre una campagna G6 a seguito di questa richiesta. Il lavoro già autorizzato di `OCOR-DEV-REM-0063` e `OCOR-DEV-REM-0070` prosegue. Claim invariati.

## Disposition

Decisione del PO, presa di persona il 2026-12-10 (`DECISIONI-AL-PO (2026-11-16)`). Il PO risolve la decision request `PERCORSO-G6-REGISTRAZIONE-GOVERNATA` (branch `governed/decision-request-percorso-g6-registrazione-governata`, commit `caf8e341530ce8e8b87c20692dbf752a69461db9`, file `reports/development/decision_requests/PERCORSO-G6-REGISTRAZIONE-GOVERNATA.md`, sha256 `12ef9bc00812aa979612aa784530759f08dacf625360afc73348e5292198d369`) adottando l'**opzione 1**.

1. Applica le opzioni scelte esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni scelte descrivono esplicitamente, fermati e apri una decision request.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa dal PO di persona») e nell'`ITERATION_LOG.md`, come per le altre decisioni del PO.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni scelte cambiano esplicitamente.
