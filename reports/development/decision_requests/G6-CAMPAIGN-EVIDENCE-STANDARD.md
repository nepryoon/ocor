# G6-CAMPAIGN-EVIDENCE-STANDARD

Stato `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo, 2026-12-14. Riservata al PO: la decide il PO di persona.

Autore della richiesta: Claude (Anthropic), sessione del Claude Project del PO, mandato del PO del 2026-12-14 limitato a questo file. Non è implementatore né verifier di record del loop. Analisi in sola lettura sulla base `87278e7cf8a9d5e0d9346c979ab909493f25570c`.

Questa richiesta non cambia codice, test, soglie, backlog, registri o claim. Raccoglie in un solo quesito per tema le questioni normative che fermerebbero le campagne di G6 ancora da eseguire (OCOR-DEV-0060, 0063, 0064, 0065, 0066), come le tre richieste di OCOR-DEV-0062 del 2026-12-13 hanno fermato quella campagna.

## Decisioni richieste prima della prima campagna di G6

A. Come e quando fissare le soglie numeriche e le tolleranze del PoC che oggi non hanno valore?

B. Che cosa deve contenere, e da chi è eseguita, l'evidenza dei metodi del registro diversi dal test (ispezione, dimostrazione, benchmark, analisi, audit)?

C. Con quale chiave, firmatario e verifica si firma il pacchetto di evidenza, e chi ne è owner?

D. Come allineare le registrazioni che oggi non riflettono lo stato delle remediation integrate?

## A. Soglie e tolleranze non fissate

Regola applicabile:

- `DEC-170` (`ocor-runtime/docs/governance_dossier/registers/OCOR_Decision_Register_v1.3_APPROVED.md` riga 198): «le soglie PoC saranno fissate dopo il benchmark di caratterizzazione e prima della prova di accettazione» (ASM-010).
- `DEC-047` (stesso file, riga 75): le soglie numeriche si fissano in IRB-14/IRB-17 con owner e metodo.
- ADD v1.3 riga 3716: restano aperti `OI-008` (soglie numeriche) e `OI-016`–`OI-019` (budget, quota, staleness, revoca).

Nel repository non c'è un benchmark di caratterizzazione pianificato né un workload manifest preregistrato. L'unica caratterizzazione decisa è quella di `OCOR-DEV-0062-EVIDENCE-AND-TIMING` (B2), limitata ai tempi di FGM-16.

Requisiti senza valore fissato (Requirement Register v1.1, `ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`, riga del requisito):

| Campagna | Requisiti | Che cosa manca |
|---|---|---|
| 0060 | NFR-009 (r. 68), NFR-007 (r. 61), NFR-054, FR-092, NFR-072 | soglie del workload manifest preregistrato; tolleranze preregistrate; SLO del percorso Action/Policy |
| 0063 | NFR-009, NFR-054, NFR-091 | soglie del manifest; tolleranza numerica; matrice di misura |
| 0064 | criterio negativo «observable cross-compartment difference fails», NFR-026 | criterio sul tempo come canale (LLD v1.1 §7.2, FGM-16: «zero leakage … timing»), stessa classe di 0062 |
| 0065 | NFR-035 (r. 262), NFR-036 (r. 271), NFR-071 (r. 366), FR-094 (r. 235), NFR-015, NFR-090, FR-092, NFR-007 | soglia IRB-14 della propagazione della revoca e del kill switch (OI-018, OI-019); condizioni del profilo per p95<50 ms; tolleranze |
| 0066 | NFR-080 (r. 408) | SLO preregistrato con run warm/cold e nominal/degraded firmati |

Le soglie già fissate nel registro (p95<50 ms di NFR-071 come obiettivo, 30 s di NFR-072, 60 s di NFR-068, RTO≤4 h e RPO≤15 min di NFR-065) non sono oggetto di questa richiesta.

### Opzioni del quesito A

A1. **Una sola caratterizzazione preregistrata, poi una sola decisione.** Un'unità con il primo identificativo `OCOR-DEV-REM-*` libero scrive nel repository il workload manifest preregistrato (NFR-075, NFR-080): grandezze, dataset e seed separati da quelli delle qualifiche, ambiente, topologia, concorrenza, cache, warm/cold, nominal/degraded. Misura, sull'ambiente di qualifica e dopo le unità b–g di PERCORSO-G6, tutte le grandezze della tabella. Apre poi una decision request con i dati e una soglia motivata, con budget d'errore, per ciascuna. La B2 di `OCOR-DEV-0062-EVIDENCE-AND-TIMING` entra in questa unità. Nessuna campagna di G6 qualifica un requisito della tabella prima di quella decisione.

A2. **Una caratterizzazione per campagna.** Ogni campagna caratterizza le proprie grandezze e apre la propria richiesta, come la B2 di 0062. Una decisione del PO e una fermata per campagna.

A3. **Soglie fissate ora, senza caratterizzazione.** Il PO fissa i valori per giudizio. Contrasta con `DEC-170` e ASM-010 e richiede una decisione che li superi in modo esplicito.

Raccomandazione: **A1**. È l'applicazione di `DEC-170`. Toglie quattro o cinque fermate future e una decisione per campagna. Il manifest preregistrato può essere scritto mentre il loop lavora sulle unità b–g; la misura richiede il codice finale.

Conseguenze. Produttore: una nuova unità senza modifiche al runtime. Consumatori: le cinque campagne e OCOR-DEV-0069, che legge le soglie dal manifest preregistrato (`G7-REVIEW-AND-CANDIDATE-CRITERIA (2026-11-07)`).

## B. Evidenza dei metodi diversi dal test

Nelle cinque campagne il backlog assegna 35 casi a un metodo senza test e 81 a un metodo misto (`docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`, campo `method_kind` dei `requirement_cases`): 0060 3 e 18, 0063 7 e 22, 0064 5 e 4, 0065 18 e 36, 0066 2 e 1. NCR-PLAN-005 e NCP-S08 stabiliscono che il metodo del registro è normativo.

`scripts/validate_runtime_evidence.py` righe 351–354 richiede per questi casi una `method_evidence` e controlla soltanto che i file citati esistano. Nessuna norma del repository fissa contenuto, esecutore, indipendenza dall'autore ed esito di un'ispezione o di una dimostrazione. Nessun record di G6 contiene oggi una `method_evidence`.

### Opzioni del quesito B

B1. **Evidenza strutturata dell'implementatore, ripetuta dal verifier.** Uno schema chiuso per ogni elemento di `method_evidence`: metodo del registro, criterio citato con riga, procedura, esecutore, relazione con l'autore, osservazioni con file e righe o log, esito, firma (quesito C). La dimostrazione è un'esecuzione con script, registrata e ripetibile; l'ispezione è una lista di controllo contro il criterio con riferimenti verificabili. Il verifier indipendente la ripete, o riesegue la dimostrazione, e registra il proprio esito per caso nel verdetto. Il validatore controlla lo schema e la presenza dell'esito del verifier. Le dimostrazioni dei requisiti BR entrano anche nel pacchetto del candidato PoC-GO.

B2. **Ispettore distinto dal verifier.** Un modello di un terzo fornitore, diverso da implementatore e verifier, esegue ispezioni e dimostrazioni e firma l'evidenza. Aggiunge un passo e una quota per campagna.

B3. **Esecuzione del PO.** Il PO assiste alle dimostrazioni e firma le ispezioni, per tutti i 116 casi o almeno per i requisiti BR.

Raccomandazione: **B1**. Usa l'indipendenza già richiesta fra implementatore e verifier di fornitori diversi, senza un ruolo nuovo, e lascia al PO la decisione sul candidato PoC-GO, dove le dimostrazioni BR confluiscono.

Conseguenze. Produttore: validatore delle evidenze e istruzioni del verifier, da cambiare a un confine fra unità. Consumatori: tutte le campagne di G6 e OCOR-DEV-0068.

## C. Firma e owner del pacchetto di evidenza

LLD v1.1 §7.3 (`docs/OCOR_LLD_v1.1.md` riga 411) richiede nel pacchetto «owner e firma». NFR-093 (registro, riga 433) richiede un pacchetto firmato e verificabile. LLD v1.1 riga 37: ogni oggetto firmato usa JSON RFC 8785 e SHA-256.

`scripts/validate_runtime_evidence.py` righe 29–42 e 303–305 richiede in ogni caso `signature` con `scheme`, `signer` e `value`, ma controlla solo che siano testi non vuoti e non verifica alcuna firma. Nessun record in `reports/evidence/G*/` contiene oggi una firma. Il registro nomina un solo owner di ruolo, `Simulation Verification Lead` (NFR-007), senza un Principal corrispondente.

### Opzioni del quesito C

C1. **Chiave di evidenza in OpenBao Transit.** Una chiave dedicata, non esportabile, nello OpenBao già qualificato da BA-08, usabile per firmare solo dall'identità del runner delle campagne. Si firma il digest RFC 8785 + SHA-256 di ogni caso. `signer` è l'identità del runner, owner il PO, con il ruolo del registro dove esiste. La chiave pubblica è fissata nel repository e il validatore verifica la firma, anche offline (NFR-044, NFR-059). La firma attesta origine e integrità, non approvazione.

C2. **Chiave personale del PO sulla workstation** (SSH o OpenPGP), usata dagli strumenti delle campagne.

C3. **Campi testuali senza verifica**, firma dichiarata `NOT_EXECUTED`. NFR-093 non può passare.

Raccomandazione: **C1**. Usa un componente già nello stack e qualificato, funziona senza rete come richiede l'air-gap di OCOR-DEV-0066, e separa la chiave delle automazioni dalla persona del PO. C2 mescola le due identità; una firma senza chiave con servizi pubblici richiede la rete.

Conseguenze. Produttore: strumenti di evidenza e validatore, coordinati con OCOR-DEV-REM-0075. Consumatori: ogni record di G6 e G7 e il pacchetto del candidato PoC-GO.

## D. Registrazioni non allineate

- 81 voci del registro di conformità sono `IN_REMEDIATION` (`reports/development/NORMATIVE_CONFORMANCE_REGISTER.json`), ma compaiono tutte in `resolved_register_entries` dei record sigillati di OCOR-DEV-REM-0046–0060, unità `RESOLVED_VERIFIED_SEALED_MERGED`. Per la definizione del programma sono risolte; le condizioni di partenza registrate in `EXECUTION_STATE.json` la applicano già.
- Gli elenchi `g6_g7_proposals.tasks.*.blocking_register_entries` non contengono voci che nominano il task in `blocks`. Mancano per 0060 NCR-C2-013, C4-002, C4-003, C4-004, C4-005, C7-008, C7-009, C8-008. Mancano per 0063 NCR-C6-015…019, C8-008. Mancano per 0064 NCR-C2-013, C2-014, C4-005, C5-004, C8-008, C8-009. Mancano per 0065 NCR-C2-014, C5-004, C7-008, C7-009, C8-009. Manca per 0069 NCR-PLAN-002. Il criterio del backlog cita l'elenco; la condizione di rilascio della decisione `NORMATIVE-CONFORMANCE-PLAN` (punto 11) cita `blocks`.
- `OCOR-DEV-0060-BA-SELECTED-COMPONENTS` e `REM-0038-CAMPAIGN-GUARD-ADMISSION` restano `RESOLVED_PO_NORMATIVE_DECISION_IMPLEMENTATION_REQUIRED`, ma le unità che le attuano (OCOR-DEV-REM-0038–0041 e OCOR-DEV-REM-0045) sono integrate.

### Opzioni del quesito D

D1. **Uno state sync governato** porta le 81 voci a uno stato risolto con il riferimento al record sigillato, allinea gli elenchi `blocking_register_entries` alle voci che nominano il task in `blocks` e chiude i due stati già attuati. Nessuna voce cambia contenuto.

D2. **Nessun allineamento.** Le condizioni di partenza restano calcolate in `EXECUTION_STATE.json`; il campo `status` del registro e gli elenchi restano disallineati.

Raccomandazione: **D1**, prima della prima campagna di G6.

## Ordine

La decisione precede la prima campagna di G6. L'unità di A1 e le modifiche di B1 e C1 seguono le unità b–g di PERCORSO-G6 insieme alle tre unità di OCOR-DEV-0062 e non cambiano l'ordine delle unità già decise. Anticiparle richiederebbe una decisione su PERCORSO-G6.

## Evidenze

La revisione della letteratura prevista per le decisioni normative non è ancora allegata: le raccomandazioni sono giudizio ingegneristico. Sarà aggiunta su questo branch prima della decisione. Per B1 è già verificata nel Project una fonte L2: Panickssery, Bowman, Feng, «LLM Evaluators Recognize and Favor Their Own Generations», NeurIPS 2024, sulla preferenza di un valutatore per le proprie generazioni.

## Limiti dell'analisi

Non esaminati: il codice di ogni requisito, i contratti dei singoli casi, OCOR-DEV-0067–0069, la presenza nella storia di `main` delle teste dei record sigillati (si sono usati gli stati registrati). Nessun validatore è stato eseguito.
