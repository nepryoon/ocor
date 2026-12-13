# OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY

Status: `DECIDED_BY_PO`. Livello operativo.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale correzione autorizzare nel test Helm di OCOR-DEV-0049 affinché l’attesa iniziale tolleri una lista valida temporaneamente vuota senza accettare errori di Kubernetes? La modifica esce dal perimetro di FUSEKI-ETICHETTA-CI (2026-11-21). Blocca l’integrazione della PR #975, non il lavoro indipendente.

## Riproduzione e perimetro

La PR #975 ha base `018c04106c8b0094253072518ef7d9ed6a0d1126`, candidato verificato `9e0a17f489da263dc5737886bea53e81c3b92c11` e sigillo `ec6492d54c2b89ef7560a07aae76e6f611bcfa16`. La [parte 1/11 di delivery-activation](https://github.com/nepryoon/ocor/actions/runs/49025636492/job/150797490449) ha fallito il solo caso della parte, `test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness`. Il JUnit in `activation-part-1/runtime_junit_post_approval.xml` registra un test, un fallimento, zero errori e zero skip. Artefatto Actions 16639116736, SHA-256 dello ZIP `fd7f1acd2340a81e7acb1fcad5ba920865eed7ba22cce6e2e96e86d82f14aef6`. Bootstrap riuscito e teardown senza residui. È un’asserzione fallita. Nessun rerun su questo HEAD e nessun credito per il tentativo.

Il blob di `ocor-runtime/tests/tasks/test_ocor_dev_0049.py` è `fb41d0a1802183a118841b254c9a69fdadd737c3` sia alla base sia al sigillo. Dopo l’installazione Helm (righe 3152–3156), alla riga 3322 il predicato di `wait_for` (1413–1421) chiama `pod_name` (3188–3190). La selezione per namespace e label restituisce una lista vuota. La proiezione `jsonpath={.items[0].metadata.name}` esce 1 con `array index out of bounds: index 0, length 0`. L’assert di `kubectl` (3080–3085) interrompe il predicato prima del secondo tentativo. Il log non stabilisce se il pod sarebbe comparso entro 120 secondi.

Diagnosi locale non qualificante con il binario 1.33.1 di `infra/qualification_tools.lock.json`, SHA-256 `5de4e9f2266738fd112b721265a0c1cd7f4e5208b670f811861f699474a100a3`. Su risposte locali PodList valide con zero, uno e due elementi eseguire `kubectl -n ocor-poc-diagnostic get pod -l app.kubernetes.io/component=ops` con la proiezione sopra e con `-o json`. Osservati rispettivamente exit 1, 0, 0 e 0, 0, 0. La proiezione restituisce il primo nome anche se i pod sono due. Il secondo uso di `pod_name` (3381) richiede subito un nome, senza passare per l’attesa. Il controllo di readiness (3193–3196) ha un altro contratto. Nessuno dei due va reso permissivo.

## Opzioni

1. **Distinguere esplicitamente la lista vuota nel produttore del nome.** Nel solo file di test citato estendere `pod_name` alle righe 3188–3190 con un parametro keyword facoltativo di default falso, attivato soltanto nel predicato della riga 3322. Conservare namespace, selettore e controllo stretto dell’exit code. Leggere con `-o json` e validare oggetto, lista e nome del primo pod. Soltanto una lista valida con zero elementi e parametro attivo restituisce la stringa vuota per riprovare. Con uno o più elementi usare il primo nome valido nell’ordine restituito, come oggi. Errori del comando, documento invalido, lista assente o mal tipizzata, primo elemento senza nome valido e lista vuota fuori dal predicato falliscono subito. Stima di tre iterazioni per contratto e prove, qualifica e integrazione.

2. **Isolare la scoperta iniziale dal chiamante sincrono.** Nello stesso modulo accanto alla riga 3188 aggiungere una funzione usata soltanto nel predicato della riga 3322. Stessa lettura JSON controllata dell’opzione 1 e stessa matrice di esiti. Lasciare intatto `pod_name` per l’uso sincrono della riga 3381. Limita la modifica al percorso iniziale ma duplica selettore ed estrazione del nome, che vanno controllati in parallelo. Stima di tre iterazioni, con controprova di parità dei due percorsi per liste non vuote.

## Condizioni comuni e impatto

Autorizzare un change set governato dedicato discendente dal sigillo di #975, su branch separato, con il primo identificativo libero verificato. Prima del codice, contratto e inventario dei pin a entrambe le teste. RED deterministico per la sequenza lista vuota, poi nome valido. GREEN sulla stessa sequenza, lista sempre vuota respinta alla scadenza, due nomi in ordine, errori e dati malformati respinti, uso sincrono con lista vuota respinto. Controprove in `reports/tests/`. Conservare l’assert di riga 3084, 120 s e 2 s alla riga 3322, gli altri tempi e tutte le asserzioni e i 390 casi di 0049. Nessuna modifica a deploy, chart, immagini, runtime, workflow, partizione, altri helper, guard o soglie. Verificare che il diff del test sia circoscritto. Prova reale su kind con pod inizialmente assente e poi presente, e assenza persistente. Eseguire il caso Helm completo, il modulo 0049, i comandi delle riqualifiche e la campagna completa sui backend fissati, senza skip.

Su 75 teste ammesse da `scripts/validate_current_evidence_head.py` fissano il file 0004, 0005, 0049, 0050 e 0082 alla base, anche 0079 al sigillo. Il record di REM-0038 in `reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0067.json` lo fissa anch’esso. Autorizzare la riqualifica di sola regressione di queste sette teste sul discendente, con ingressi misurati, nuovi record, log e tracce nei rispettivi gruppi G0, G2, G4 e G5, supersession esplicita, sole aggiunte ai manifest, dossier in `reports/assurance/` e sole ammissioni puntuali in `scripts/validate_ocor_development_plan.py` con assestamento dei due file di piano. Per ulteriori pin o conflitti con altri controlli fermarsi e richiedere una decisione. Nessuna riscrittura dei record sigillati.

Gate locali, revisione preventiva, qualifica e verifica indipendente sul delta complessivo rispetto alla base di #975, sigillo distinto della correzione e avanzamento della stessa PR senza force-push. Se la base cambia, riallineare prima della qualifica e rimisurare gli ingressi. Solo una CI nuova con i tredici check verdi sulla testa esatta consente il merge. Nessuna modifica a `inputs/`, contratti o claim.

## Raccomandazione

Opzione 1. Una sola funzione conserva la stessa regola di scelta per entrambi i chiamanti e distingue il solo stato che l’attesa può riprovare. L’opzione 2 richiede di mantenere coerenti due implementazioni.

## Disposition del Product Owner

### OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY (2026-12-13) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY` (branch `governed/decision-request-rem0067-helm-ops-pod-discovery`, commit `a81a4b6dc49d3ec64d6ddbe85729fc45bb2e25e0`, file `reports/development/decision_requests/OCOR-DEV-REM-0067-HELM-OPS-POD-DISCOVERY.md`, sha256 `0f90811cc0a94e461f2452232095ca655c720b92b6825300e11ca6e295540b31`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.
