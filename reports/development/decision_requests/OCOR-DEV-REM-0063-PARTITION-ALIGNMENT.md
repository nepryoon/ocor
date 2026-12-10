# OCOR-DEV-REM-0063-PARTITION-ALIGNMENT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI 0.170.0, modello ed effort non esposti alla sessione, OpenAI.

## Contesto

`REM-0063-AMMISSIONE-PARTI (2026-12-10)`, punto 3, consente di risolvere nel merge soltanto i conflitti dell’allowlist e dei due file di piano. Il checkpoint locale `governed/ocor-dev-rem-0063-ci-part-wall` è avanzato da `60509de132db03f1302466b3322d57e4e9d0f520` a `7343d962ac62828feed3159c4d319c49e5e0eb19` con le quattro voci autorizzate e i due file di piano assestati. Il piano ha dato `FAIL`, `PASS`, `PASS` come previsto. Alla seconda e alla terza esecuzione i due file avevano gli stessi digest. Lo stdout della seconda esecuzione ha SHA-256 `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.

`git merge-tree --write-tree 7343d962ac62828feed3159c4d319c49e5e0eb19 bbd9cf9567cbda2ec8d299f65ab935290c18c1d7` esce 1. Lo stdout ha SHA-256 `75a5446384611b5c8168cf074a3039b55d3b9768caa10e2a228e05b1752a7d7c`. Oltre a `reports/planning/OCOR_PLAN_RUN_STATE.json`, i conflitti riguardano:

- `.github/workflows/ocor-delivery-activation.yml` e `.github/workflows/ocor-rccad.yml`, nei blocchi `strategy.matrix` a partire dalla riga 61 di `main`. I due lati portano rispettivamente il nuovo percorso rapido REM-0066 e le modifiche al numero delle parti.
- `reports/tests/test_kind_teardown_observation.py`, in `current_baseline_proof` (riga 1177 su `main`) e nei blocchi che ammettono le differenze esatte dei workflow. `normalize_rem0066_workflow` (riga 1655) verifica anche gli offset delle sostituzioni. Nel merge va controllato anche `.github/workflows/ocor-validation-closure.yml`, che Git unisce senza conflitto ma ha sia la rotta REM-0066 sia i conteggi delle due matrici.
- `reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json`, in cui NCP-U12 e il sigillo REM-0063 aggiungono voci alla stessa lista. La verifica di `scripts/validate_test_reverse_traceability.py` (righe 93–126) richiede inoltre una voce per ciascuno dei tre nuovi moduli di test raccolti (`_part_2`, `_part_3`, `_partition_budget`).

Il blob dello script di campagna nell’albero restituito da `merge-tree` è `41078d6862a56b02dfcefcddadec75f167f273d7`, come richiesto. `discover_records` e `select_most_recent` su `reports/evidence` a `bbd9cf95` non trovano pin dei file interessati nelle teste di `completed_evidence_tasks`. Fuori da quell’insieme risultano pin di `OCOR-DEV-REM-0018`, `0022`, `0023`, `0036`, `0037`, `0038` e `0053`. In particolare, `0037` e `0038` fissano il guard, `0037` fissa il workflow di chiusura e `0053` fissa l’indice. Nessun record viene modificato da questa pubblicazione.

## Quesito

Quale perimetro di risoluzione si autorizza affinché la stessa PR #722 conservi la rotta rapida di `main` ed esegua tutti i casi REM-0063 nella CI completa sul nuovo HEAD?

## Opzioni

1. **Risolvere i conflitti nel merge della PR #722 con una prova di composizione.** Integrare `origin/main` senza riscrivere il checkpoint. Derogare al punto 3 di `REM-0063-AMMISSIONE-PARTI (2026-12-10)` per i soli quattro percorsi in conflitto elencati sopra, e al suo perimetro per le sole aggiunte all’indice inverso e la prova esatta nel guard. Conservare da `main` ogni passaggio, guardia e dipendenza della rotta rapida nei tre workflow. Applicare nei quattro calcoli esclusivamente i conteggi minimi misurati con `partition`, tetto stimato 1200 s ed eccezione della parte con una sola unità, come da punto 4. Nel guard ammettere soltanto la rimozione esatta e contata dei quattro delta di conteggio, nelle rispettive sezioni, prima della verifica degli offset REM-0066. Per l’argv ammettere esattamente il blob già richiesto, composte le due correzioni circoscritte dei launcher con la normalizzazione esistente. Provare che un cambio di rotta, offset, timer, conteggio fuori misura, argv, matrice o aggregazione non ammesso resta respinto. Conservare nell’indice tutte le voci di entrambi i lati e aggiungere i tre moduli raccolti con legami `subject_task` a `OCOR-DEV-0065` per i pertinenti FR-047, FR-169 e NFR-022, motivati come legami di progetto ai test di profilo e al loro controllo di esecuzione. Rimisurare i pin sul merge. Trattare i pin fuori da `completed_evidence_tasks` come residui dichiarati, autorizzando espressamente la prosecuzione per quei soli residui rispetto alla fermata di A1. Qualunque pin corrente di un task completato da riqualificare ferma la pubblicazione. Esempio positivo: la PR #722 prende la rotta completa, i conteggi misurati alimentano le matrici e gli aggregatori, il guard torna alla baseline e l’unione JUnit è esatta. Esempio negativo: spostare un frammento di rotta o cambiare un argomento del launcher al di là del blob previsto fallisce il guard. Rieseguire gate locali, revisione preventiva, un run CI nuovo e verifica indipendente prima del sigillo. Stima: tre iterazioni per riallineamento, qualifica e integrazione.
2. **Qualificare prima la composizione in un prerequisito governato.** Autorizzare un change set da `origin/main` limitato al guard, ai suoi test e alla correzione esatta dei due argv del blob `41078d6862a56b02dfcefcddadec75f167f273d7`. Il prerequisito prova con workflow di fixture che la futura normalizzazione dei quattro conteggi dichiarati può precedere il controllo degli offset REM-0066 e che ogni altro delta fallisce. In questo change set si applicano inventario, eventuali riqualifiche e ciclo completo prima del merge. Una volta integrato, autorizzare sulla PR #722 la stessa unione degli indici, le stesse aggiunte di tracciabilità e il solo ricalcolo dei quattro conteggi dell’opzione 1, con i medesimi gate e trattamento dei pin. Esempio positivo: i workflow di `main` passano con i conteggi attuali dopo il prerequisito e la PR #722 passa con quelli misurati dopo il riallineamento. Esempio negativo: una modifica al numero di parti fuori dalla sezione esatta dichiarata resta un finding in entrambe le PR. Stima: cinque iterazioni, con due campagne e due verifiche.

## Raccomandazione

Opzione 1. Verifica insieme il comportamento che sarà effettivamente consumato dai quattro aggregatori e conserva le garanzie di rotta e baseline di REM-0066. L’opzione 2 prova preliminarmente la composizione su fixture, ma lascia l’interazione con la partizione e i test effettivi alla PR successiva.

## Impatto

Bloccata l’integrazione di `OCOR-DEV-REM-0063`. `OCOR-DEV-REM-0070` resta in coda per `RUOLI-REM-0070 (2026-12-10)`, punto 2. Gli altri lavori restano soggetti alle rispettive dipendenze. La PR #722 resta a `ff8561a962b7f24c68d220981b9590e438fd9131`. I tetti di 2700 e 1800 s e la soglia operativa stimata di 1200 s restano invariati. Entrambe le opzioni conservano baseline dei guard, nomi dei check, condizioni di errore, input normativi e record sigillati, senza richiedere nuove risorse o credenziali. Claim invariati.

## Disposition

Opzione 1 adottata in `OCOR-DEV-REM-0063-PARTITION-ALIGNMENT (2026-12-10)`, decisa per conto del PO, modello `claude-opus-5-5`, effort `max`. Il tentativo di composizione si è fermato alla prima deriva di un ingresso di un task completato, come prevede l’opzione. La richiesta `OCOR-DEV-REM-0063-0031-INPUT-DRIFT` riguarda il nuovo perimetro di riqualifica.
