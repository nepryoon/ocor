# OCOR-DEV-REM-0081-0075-INPUT-DRIFT

Status: `DECIDED_BY_PO`. Livello operativo.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Autorizzare la riqualifica aggiuntiva di sola regressione di OCOR-DEV-0075 sul discendente del sigillo della PR #975? Le condizioni comuni di OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY (2026-12-13), opzione 1, richiedono una decisione per pin ulteriori rispetto alle sette teste elencate. La richiesta blocca la qualifica di OCOR-DEV-REM-0081 e l’integrazione di OCOR-DEV-REM-0067. Il lavoro indipendente prosegue.

## Riproduzione

Eseguire `python3 scripts/validate_evidence_input_drift.py` in worktree puliti ai commit indicati. Confrontare lo SHA-256 dello stdout, inclusa la nuova riga finale.

| Commit | Esito su 75 teste | SHA-256 |
|---|---|---|
| a21250b5bc84043cb1d46de8eafab384a9bdfe24, main | PASS, 980 input | 7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df |
| ec6492d54c2b89ef7560a07aae76e6f611bcfa16, sigillo | PASS, 1696 input | 7a0d3e33fb9bdc9d058e3c8e2ccb890836ed39525ebe68f002bcfb2b9f52459d |
| e8318f65fc64404f9247c897d1505904d1d60425, merge prima della modifica Helm | FAIL, 2 su 1696, solo 0075 | b22167a5526a981ebb0d0e11556df63a7c0a14479a7055864a2d0e40bf55e2c1 |
| 2cc157303ffc225e6df28f6078ec3599b125d53b, correzione Helm | FAIL, 8 su 1696, 0075 e i sei task previsti | 050eeb3907516278ae87f23a76991be2b6fb464b9c816c55a1c9ff0de4d896c9 |

Il checkpoint di sola documentazione delle prove è `43cfc4e8916b5f3fd6fc6b49cc4ae33542b0ee5a`. Il branch è `governed/ocor-dev-rem-0081-helm-ops-pod-discovery`. Il merge conserva i byte di `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0067.json` del sigillo. In `inputs` il record fissa due file che REM-0080 ha cambiato su main con 91c24241b61c6a9fea6e95c7876f9bb3d3157f38. Confrontare con `git diff ec6492d5 e8318f65 -- reports/tests/test_classify_pull_request_ci_route.py reports/tests/test_rem0032_relay_probe.py`.

| File in reports/tests | SHA-256 registrato | SHA-256 al merge |
|---|---|---|
| test_classify_pull_request_ci_route.py | 6d85d7583430d7fa8a9c9f88771b73d7bc5ebbdbd8863e98ef62af1951111860 | 8e14f933aa0b9f9ca40fff6460866c8e5d0d62e68dda8811476e386d3798b1cc |
| test_rem0032_relay_probe.py | d6e4baab5109444bf55775494f4065c7c05ecbc2885e0dab7b1e6419e3405b0a | 3f05ae08893c3eed0152c12041342a728515e8e3dfe0f3a90d6a55287c15162a |

Il settimo pin già autorizzato sul test di 0049 è quello di REM-0038, esterno alle 75 teste. I sei task sono 0004, 0005, 0049, 0050, 0079 e 0082. Il controllo del piano sul WIP segnala le cinque ammissioni esatte sotto elencate.

## Opzioni

1. **Riqualificare anche 0075 dentro REM-0081.** Aggiungere una sola testa alle sette autorizzate. Sul discendente riallineato ripetere i comandi di 0075 dal record di REM-0067 (bootstrap di sviluppo, manifest, verifica tipizzata, test di identità Fuseki) con gli strumenti fissati e la stessa misura degli ingressi, e i controlli del backlog. Depositare in G2 `OCOR-DEV-0075.requalified-rem0081.json`, `OCOR-DEV-0075.requalified-rem0081.log` e `OCOR-DEV-0075.requalified-rem0081.trace` con supersession di `OCOR-DEV-0075-requalified-rem0067-8a2f3a35811a`, aggiunte in coda a `reports/evidence/G2/MANIFEST.json` e ammissioni puntuali di questi tre file. Verificare che il selettore ammetta una sola testa di 0075, che il gate di deriva passi e che la modifica di un ingresso misurato sia rifiutata. Stima di un passo di riqualifica aggiuntivo nella stessa unità.

2. **Separare la riqualifica di 0075.** Aprire una nuova remediation governata sul discendente riallineato, prima della qualifica di REM-0081. Stessi comandi e prove dell’opzione 1, con il suffisso del nuovo identificativo libero verificato. Contratto, revisione preventiva, campagna, verifica e sigillo propri. Riunire le due linee senza riscrivere il sigillo e rimisurare prima della qualifica complessiva della PR #975. Stima di tre iterazioni aggiuntive.

## Vincoli comuni

Per REM-0081 confermare nel validatore del piano le sole ammissioni puntuali di `ocor-runtime/tests/tasks/test_ocor_dev_0049.py`, `reports/tests/test_rem0081_helm_ops_pod_discovery.py`, `reports/tests/rem0081_kind_probe.py`, `reports/assurance/OCOR-DEV-REM-0081-RCCAD/README.md` e `reports/assurance/OCOR-DEV-REM-0081-RCCAD/artefacts/pins.log`, i sei log di diagnosi nella stessa directory (`red.log`, `green.log`, `kind.log`, `scope.log`, `drift-align.log`, `drift-work.log`), oltre ai singoli depositi del dossier e delle riqualifiche già autorizzati, con assestamento dei due file di piano. Ulteriori pin o conflitti richiedono una decisione. Nessuna modifica a selezione, soglie, test di REM-0080, record o raw storici, input normativi o claim. Nessun credito per requisito. Restano obbligatori i gate locali, la revisione preventiva, la campagna completa, la verifica indipendente sul delta complessivo e i tredici check sull’HEAD esatto. Nessun rerun della CI del sigillo.

## Raccomandazione

Opzione 1. Il disallineamento nasce al merge delle due linee e si può misurare sugli stessi byte da qualificare per la PR #975. Separare le campagne richiederebbe una seconda misura senza cambiare la proprietà da provare.

## Addendum prima della registrazione

Il controllo `python scripts/validate_test_reverse_traceability.py` a 43cfc4e8 restituisce exit 1 e un solo `ORPHAN_DESIGN` per il nuovo modulo di controprove. Serve quindi anche l’ammissione della modifica all’indice. In entrambe le opzioni, dentro REM-0081, autorizzare l’aggiunta di una sola voce in `reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json` per `reports/tests/test_rem0081_helm_ops_pod_discovery.py`. Base `subject_task` verso OCOR-DEV-0049, FR-156, con motivazione limitata alla scoperta iniziale del pod nel test che verifica la readiness del backup prima della riapertura. Nessun credito di requisito. Il percorso dell’indice è già ammesso nel validatore del piano. Restano obbligatori esito verde del controllo e identità delle voci pregresse.

Nessuna delle 75 teste ammesse da `select_current_heads` fissa l’indice. Fuori da `completed_evidence_tasks`, in `reports/evidence`, lo fissano anche i record di REM-0047 (ultimo suffisso `requalified-rem0063-cycle12d`) e REM-0053 (`requalified-rem0054`). Per il solo indice, proporre lo stesso trattamento del punto 6 di SCOMPOSIZIONE-REM-0066 (2026-12-08). Rimisurare l’inventario, elencare entrambi come residui con impronte nel dossier, lasciare storiche le assurance e non riqualificare questi due record. Resta espressamente dovuta REM-0038 per il pin sul test di 0049. Ulteriori pin o conflitti richiedono una decisione.

## Disposition del Product Owner

### OCOR-DEV-REM-0081-0075-INPUT-DRIFT (2026-12-13) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0081-0075-INPUT-DRIFT` (branch `governed/decision-request-rem0081-0075-input-drift`, commit `c31491b78fd2266b918cc9393593ad28afd350cb`, file `reports/development/decision_requests/OCOR-DEV-REM-0081-0075-INPUT-DRIFT.md`, sha256 `2d638315602742747d9629f0881ba12c056a99081ac99f9f457118d34f646786`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.
