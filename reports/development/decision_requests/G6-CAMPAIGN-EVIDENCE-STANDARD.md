# G6-CAMPAIGN-EVIDENCE-STANDARD

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-14. Riservata al PO: la decide il PO di persona.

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

C1. **Chiave di evidenza in OpenBao Transit.** Una chiave di firma dedicata e non esportabile, in un'istanza OpenBao persistente sulla macchina delle campagne, separata dallo stack che ogni campagna crea e smonta, con l'immagine fissata in `infra/services.lock.json` (la stessa qualificata da BA-08). La crea il PO, fuori dal loop. Il loop riceve solo un token la cui policy permette di firmare con quella chiave, senza gestirla né esportarla; il log di audit di OpenBao registra ogni richiesta di firma. Si firma il digest RFC 8785 + SHA-256 di ogni caso. `signer` è l'identità del token di firma delle campagne, owner il PO, con il ruolo del registro dove esiste. La chiave pubblica è fissata nel repository e il validatore verifica la firma, anche offline (NFR-044, NFR-059). La firma attesta l'integrità dopo la firma e il passaggio dal servizio di firma registrato nel log, non la correttezza né un'approvazione.

C2. **Chiave personale del PO sulla workstation** (SSH o OpenPGP), usata dagli strumenti delle campagne.

C3. **Campi testuali senza verifica**, firma dichiarata `NOT_EXECUTED`. NFR-093 non può passare.

Raccomandazione: **C1**. Usa un componente già fissato e qualificato, funziona senza rete come richiede l'air-gap di OCOR-DEV-0066, e separa la chiave delle automazioni dalla persona del PO. C2 mescola le due identità; una firma senza chiave con servizi pubblici richiede la rete.

Correzione del 2026-12-14. La prima versione di C1 (commit `6a8b4836`) metteva la chiave «nello OpenBao già qualificato da BA-08». Lo OpenBao dello stack delle campagne è effimero: ogni campagna verifica che lo stack sia assente, lo crea e lo smonta (comandi `stack-absent-initial`, `bootstrap`, `teardown-after-a` e `stack-absent-after-a` in `reports/evidence/G6/OCOR-DEV-0061.requalified-rem0059.json`). Una chiave creata lì cambierebbe a ogni campagna e la sua chiave pubblica non si potrebbe fissare. Per questo C1 ora prevede un'istanza persistente separata, creata dal PO. Limite che resta: sulla workstation gli agenti del loop e le campagne usano lo stesso utente, quindi chi ha il token può chiedere una firma; il log di audit rende visibile ogni richiesta.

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

Revisione completa della letteratura, 2026-12-14, autore Claude. Le fonti alimentano la decisione; non la sostituiscono e non cambiano la baseline. Livelli: L1 revisione sistematica o almeno due studi indipendenti concordi; L2 studio controllato o benchmark replicabile; L3 singolo studio empirico; L4 risultato formale; L5 proposta senza valutazione. Soglia per una scelta «da integrare»: una L1 o L2, oppure una L4 su una proprietà di correttezza, oppure due L3 indipendenti.

### Protocollo

- Domande:
  - A. Le soglie di prestazione e di tempo vanno ricavate da misure sull'ambiente di qualifica e fissate in un piano completo prima dei dati di accettazione?
  - B. Il verdetto di un modello basta come evidenza di un'ispezione o di una dimostrazione? Quanto aggiunge un valutatore di un terzo fornitore?
  - C. Come si rende verificabile la firma di un'evidenza prodotta da un'automazione: dove sta la chiave, chi firma, chi verifica?
  - D è una questione di registrazione: nessuna ricerca.
- Basi: motore di ricerca web per individuare i lavori. Metadati da Crossref, OpenAlex o pagina dell'editore (proceedings.neurips.cc, proceedings.mlr.press, aclanthology.org, usenix.org, ndss-symposium.org). arXiv e copie degli autori solo per trovare la versione di record o leggere l'abstract.
- Ricerche: 32, su questi temi:
  - variabilità delle misure e stato stazionario dei benchmark; configurazioni di misura in CI;
  - preregistrazione, registered report e piani di analisi; test statistici dei canali temporali;
  - LLM come giudici: preferenza per sé, bias di posizione e di superficie, errori correlati fra modelli; LLM per annotazione e revisione del codice; liste di controllo nella revisione;
  - firma del software, firma basata sull'identità; sicurezza dei workflow di CI; fiducia nelle forge Git; tassonomie degli attacchi alla supply chain.
- Inclusione: sedi con revisione paritaria pubblicate dal 2021-12-14; studi empirici, risultati formali o sistematizzazioni sui temi delle domande.
- Esclusione: preprint senza versione di record trovata, tesi, documentazione di prodotto, blog, white paper, lavori fuori tema, lavori di cui non si è potuto leggere almeno l'abstract.
- Snowballing: un giro in avanti su OpenAlex da una fonte per domanda:
  - A, da LA-03: 25 articoli citanti, 1 incluso (LA-05);
  - B, da LB-05: 206 citanti, filtrati per titolo (bias, self-preference, reliability, agreement) a 7, 2 inclusi (LB-07, LB-08);
  - C, da LC-01: 32 citanti, 2 nuovi inclusi (LC-05, LC-06); LC-02, LC-03 e LC-10 compaiono fra i citanti ma erano già stati trovati con la ricerca.

### Conteggi

- Circa 320 risultati per titolo nelle ricerche (dieci per ricerca, con duplicati), più 64 dallo snowballing.
- Esclusi sul titolo: documentazione di prodotto, blog e pagine di fornitori; nello snowballing 12 preprint (B 4, C 8) e i lavori fuori tema.
- 32 candidati valutati sull'abstract: 29 inclusi (A 9, B 10, C 10), di cui 6 già nel registro delle evidenze del Project, e 3 esclusi:
  - «Hunter», ICPE 2023: tema diverso (rilevazione di regressioni fra versioni, non taratura di una soglia di accettazione);
  - Merrill et al., «Speranza», CCS 2023: tema diverso (riservatezza dell'identità del firmatario);
  - uno studio di CCS 2026 sulla firma dei commit Git (doi:10.1145/3830454.3846532): metadati non letti, per il limite del servizio di lettura su Crossref e OpenAlex.
- Non esaminati oltre il titolo, quindi non contati:
  - la rassegna sugli attacchi alla supply chain del Journal of Information Security and Applications 2025 (doi:10.1016/j.jisa.2025.104324);
  - «Experimental Evaluation Methodology for the Era of No Steady Performance», PACMPL 2026 (doi:10.1145/3839448);
  - la rassegna di Badampudi et al. sulla code review, TOSEM 2023.

### Fonti del quesito A

| Id | Citazione | Versione di record | Livello | Che cosa sostiene | Applicabilità a OCOR |
|---|---|---|---|---|---|
| LA-01 | Brodeur, Cook, Hartley, Heyes, Journal of Political Economy Microeconomics 2(3), 2024, pp. 527–561 | doi:10.1086/730455 | L3 | Su 15.992 statistiche di test di esperimenti randomizzati: la sola preregistrazione non riduce p-hacking e bias di pubblicazione; un piano di analisi completo sì | Media, altro dominio: il manifest di A1 deve essere un piano completo (grandezze, metodo, regola di decisione), non un elenco di intenti |
| LA-02 | Ernst, Baldassarre, Empirical Software Engineering 28(2):55, 2023 | doi:10.1007/s10664-022-10277-5 | L5 | Registered report nell'ingegneria del software: protocollo approvato prima dei risultati; adozione dal 2020 in tre conferenze e due riviste | Bassa–media: descrittivo, senza misura di efficacia |
| LA-03 | Traini, Cortellessa, Di Pompeo, Tucci, Empirical Software Engineering 28(1):13, 2023 | doi:10.1007/s10664-022-10247-x | L3 | Una parte considerevole dei microbenchmark Java non raggiunge lo stato stazionario; il warm-up scelto dagli sviluppatori è spesso sbagliato, a volte di molto; la riconfigurazione dinamica migliora ma resta subottimale | Media: warm/cold e ripetizioni si ricavano dalle misure e si scrivono nel manifest. Java, microbenchmark |
| LA-04 | Henning, Vogel, Perez-Wohlfeil, Ertl, Rabiser, FSE 2025 Companion (industry track) | doi:10.1145/3696630.3728563 | L3 | 2.366 esecuzioni in oltre tre mesi su AWS: coefficiente di variazione sotto il 3,7%, cicli giornalieri e settimanali sotto il 2,5%; per differenze del 5% o più l'ora dell'esecuzione conta poco | Media: una caratterizzazione unica regge se ambiente e configurazione restano gli stessi e la soglia ha margine sul rumore misurato. Cloud, stream processing |
| LA-05 | Stanojević, Jovanović, Vujošević Janičić, ACM TOSEM, 2026 | doi:10.1145/3838807 (metadati da OpenAlex) | L3 | Due configurazioni di hardware, sistema e runtime per misure di tempo in CI, provate su cinque ambienti: deviazione mediana relativa media sotto 0,55% (single-thread) e sotto 2% (multi-thread) | Alta per il manifest: la configurazione di misura fa parte della soglia |
| LA-06 | Dunsche et al., USENIX Security 2024, pp. 6687–6704 | usenix.org; artefatto con badge Available, Functional, Reproduced | L2 | Regola di decisione con errore di tipo I limitato qualunque sia il rumore; si sceglie fra falsi positivi e dimensione minima della fuga da rilevare | Media (TLS, non un gateway): sostiene la forma della soglia sul tempo come canale in 0064 e 0062 |
| LA-07 | Geimer et al., CCS 2023, pp. 1690–1704 | doi:10.1145/3576915.3623112 | L3 | Gli strumenti statistici dinamici danno garanzie solo sui campioni misurati e possono mancare una fuga che non vi compare | Bassa (librerie crittografiche): il criterio sul tempo dichiara il proprio limite nel record |
| LA-08 | Berndt, Baltes, Bach, ICSE-SEIP 2024 | doi:10.1145/3639477.3639741 | L3 | Limiti di tempo ricavati da media e varianza misurate: −80% di fallimenti per timeout; i tempi variano fra macchine e nel tempo | Alta per il principio: soglie dalla distribuzione misurata sull'ambiente di qualifica |
| LA-09 | Silva, Gruber, Gokhale et al., IEEE TSE 2024 | doi:10.1109/TSE.2024.3462251 | L3 | Il 46,5% dei test instabili dipende dalle risorse disponibili (52 progetti, 27 configurazioni) | Media: l'ambiente di qualifica fa parte del manifest |

### Fonti del quesito B

| Id | Citazione | Versione di record | Livello | Che cosa sostiene | Applicabilità a OCOR |
|---|---|---|---|---|---|
| LB-01 | Panickssery, Bowman, Feng, NeurIPS 37, 2024 | proceedings.neurips.cc | L2 | I modelli riconoscono le proprie generazioni e le preferiscono; il legame fra riconoscimento e preferenza è sperimentalmente causale | Già regola del loop: verifier di fornitore diverso dall'autore. Testi, non codice |
| LB-02 | Zheng et al. (13 autori), NeurIPS 36, 2023, Datasets and Benchmarks | proceedings.neurips.cc | L2 | Giudici forti concordano con le persone in oltre l'80% dei casi; bias di posizione, verbosità e autovalorizzazione | Con LB-01, L1 sul fenomeno generale |
| LB-03 | Wang P. et al., ACL 2024 (Long Papers), pp. 9440–9450 | doi:10.18653/v1/2024.acl-long.511 | L2 | Cambiando l'ordine delle risposte cambia la valutazione del giudice; una calibrazione riduce il bias | Media: un confronto fatto da un modello va controllato per l'ordine. Testi |
| LB-04 | Kim, Garg, Peng, Garg, ICML 2025, PMLR 267, pp. 30038–30066 | proceedings.mlr.press | L2 | Quando due modelli sbagliano, danno la stessa risposta sbagliata in circa il 60% dei casi; gli errori sono più correlati a parità di fornitore o architettura, e molto correlati anche fra fornitori diversi per i modelli più accurati | Alta per B2: un terzo fornitore aggiunge un'indipendenza limitata |
| LB-05 | Wang R., Guo, Gao, Fan, Chong, Xia, ISSTA 2025, PACMSE 2(ISSTA), pp. 1955–1977 | doi:10.1145/3728963 | L2 | Giudici LLM su compiti di ingegneria del software: correlazione con le persone circa 0,81 nella traduzione e 0,69 nella generazione di codice; sostituibili solo per alcuni compiti | Media: il giudizio di un modello vale su compiti definiti, non come prova generale |
| LB-06 | Ahmed, Devanbu, Treude, Pradel, MSR 2025, pp. 526–538 | doi:10.1109/MSR66628.2025.00086 | L3 | In alcuni dei dieci compiti l'accordo fra LLM e persone si avvicina o arriva a quello fra persone; un basso accordo fra modelli segnala compiti non adatti | Alta: un disaccordo fra implementatore e verifier su un caso è un segnale, non una media da fare |
| LB-07 | Moon et al., Findings of EACL 2026, pp. 1364–1389 | doi:10.18653/v1/2026.findings-eacl.70 | L2 | Tutti i giudici esaminati alterano il giudizio di correttezza di codice equivalente per nomi, commenti o formattazione, in cinque linguaggi; generare test prima di giudicare non elimina il bias | Alta: l'esito di un'ispezione si ancora a riferimenti verificabili e, dove possibile, a un'esecuzione |
| LB-08 | Amorim, Fortunato, Vale, Figueiredo, PROMISE 2026, pp. 31–40 | doi:10.1145/3803846.3807463 | L3 | Su 146 refactoring Java i modelli concordano con i revisori umani nel 91,8% e nell'82,9% dei casi, ma ragionano in superficie (stile, nomi) e mancano il contesto (stato condiviso, incapsulamento) | Alta: un accordo alto non prova un'ispezione corretta. Abstract letto dalla copia degli autori |
| LB-09 | Wurzel Gonçalves, Fregnan, Baum, Schneider, Bacchelli, Empirical Software Engineering 27(4):99, 2022 | doi:10.1007/s10664-022-10123-8 | L2 | Esperimento controllato, nato come registered report: la lista di controllo sostiene efficacia ed efficienza nel compito complesso; nessun legame forte fra guida e prestazione complessiva | Bassa–media (revisori umani poco esperti): sostiene debolmente la lista di controllo di B1 |
| LB-10 | Cihan et al., ICSE-SEIP 2025 | doi:10.1109/ICSE-SEIP66354.2025.00043 | L3 | Revisione automatica con LLM in azienda: 73,8% dei commenti risolti; tempo medio di chiusura delle pull request da 5 h 52 min a 8 h 20 min; revisioni errate o irrilevanti | Media: un passo di revisione in più costa tempo e porta falsi positivi (B2) |

### Fonti del quesito C

| Id | Citazione | Versione di record | Livello | Che cosa sostiene | Applicabilità a OCOR |
|---|---|---|---|---|---|
| LC-01 | Schorlemmer et al., IEEE S&P 2024 | doi:10.1109/SP54263.2024.00215 | L3 | In quattro registri l'obbligo fa crescere la quantità di firme, gli strumenti dedicati la qualità; la politica del registro conta più degli eventi esterni | Alta: una firma serve solo se lo strumento la produce e il validatore la impone (contro C3) |
| LC-02 | Kalu, Singla, Okafor, Torres-Arias, Davis, USENIX Security 2025, pp. 81–100 | usenix.org | L3 | 18 interviste in 13 organizzazioni: ostacoli tecnici, organizzativi e umani alla firma; esperti in disaccordo sulla sua importanza | Media: contesto |
| LC-03 | Kalu, Okorafor, Singla, Chen, Torres-Arias, Davis, USENIX Security 2026, pp. 5433–5452 | usenix.org | L3 | 17 interviste su Sigstore: componenti a maturità diversa, flessibilità d'integrazione come difficoltà comune. Le premesse dello studio richiamano problemi d'uso e rischi della gestione di chiavi e identità negli strumenti a chiave gestita dall'utente (OpenPGP) | Media, contro C2. Stesso gruppo di LC-02: non indipendente |
| LC-04 | Newman, Meyers, Torres-Arias, CCS 2022, pp. 2353–2367 | doi:10.1145/3548606.3560596 | L3 | La gestione delle chiavi è onerosa e rischiosa e frena la firma; la firma legata a identità OIDC usa chiavi effimere e log di trasparenza; oltre 2,2 milioni di firme | Media: conferma il problema; la soluzione richiede servizi in rete, esclusi dall'air-gap di OCOR-DEV-0066 |
| LC-05 | Okafor, Davis, Torres-Arias, ASE 2026, pp. 29–41 | doi:10.1145/3832783.3834333 | L4 (L3 per i costi) | Una firma basata sull'identità dice chi ha firmato, non in quali condizioni: con credenziali o fornitore d'identità compromessi passa la verifica. Politiche di verifica su identità, ambiente attestato e chiave, con analisi formale di correttezza; costo sotto 400 ms | Alta: il contenuto firmato lega identità del token di firma, commit, campagna e ambiente, e il validatore applica una politica. Abstract letto da arXiv 2406.15596 |
| LC-06 | Yelgundhalli, Zielinski, Curtmola, Cappos, NDSS 2025 | doi:10.14722/ndss.2025.241008 | L3 | La forge Git è una terza parte fidata non verificabile; gittuf distribuisce politiche e verifica a ogni sviluppatore, con meno del 4% di spazio e meno di 0,59 s per push | Media: la verifica non deve dipendere da GitHub |
| LC-07 | Koishybayev et al., USENIX Security 2022, pp. 2747–2763 | usenix.org | L3 | Su 447.238 workflow di CI: 99,8% con permessi eccessivi, 23,7% attivabili da una pull request con codice del repository, 97% con Action di autori non verificati | Alta: dove gira codice non fidato (qui gli agenti del loop) la chiave non deve stare; chi può chiedere firme le ottiene, quindi la firma attesta l'origine, non la correttezza, e le richieste vanno registrate |
| LC-08 | Ladisa, Plate, Martinez, Barais, IEEE S&P 2023, pp. 1509–1526 | doi:10.1109/SP46215.2023.10179304 | L3 | 107 vettori d'attacco, 94 incidenti, 33 contromisure, validati con 17 esperti e 134 sviluppatori | Generale: inquadra il rischio, non sceglie fra le opzioni |
| LC-09 | Okafor, Schorlemmer, Torres-Arias, Davis, SCORED 2022, pp. 15–24 | doi:10.1145/3560835.3564556 | L5 | Proprietà di progetto della supply chain: trasparenza, validità, separazione | Bassa: la separazione sostiene una chiave delle automazioni distinta dalla persona del PO |
| LC-10 | Abu Ishgair, Gomez, Melara, Cardenas, Torres-Arias, EuroS&P 2026 | doi:10.1109/EuroSP68448.2026.00059 | L5 | Sistematizzazione di 76 lavori: obiettivi di sicurezza e schemi di difesa della supply chain | Generale. Abstract letto da arXiv 2405.14993 |

### Sintesi

A.
- Principio «soglie ricavate da misure sull'ambiente di qualifica, con la configurazione di misura dichiarata»: una L2 (LA-06) e cinque L3 indipendenti (LA-03, LA-04, LA-05, LA-08, LA-09). Sopra la soglia.
- Principio «piano completo prima dei dati di accettazione»: una L3 di altro dominio (LA-01) e una L5 (LA-02), sotto la soglia come letteratura. È però già norma: `DEC-170` e ASM-010.
- Vuoto: nessuno studio confronta una caratterizzazione unica (A1) con una per campagna (A2). La scelta è giudizio ingegneristico. LA-04 e LA-05 indicano che una caratterizzazione regge finché ambiente e configurazione restano gli stessi; LA-08 e LA-09 che non regge se cambiano.
- Tempo come canale (0064, come 0062): LA-06 e LA-07 indicano una soglia espressa come errore di tipo I e dimensione minima della differenza, con il limite dichiarato.
- La raccomandazione A1 non cambia.

B.
- Principio «verifier di fornitore diverso dall'autore»: L1 complessiva (LB-01, LB-02). È già regola del loop.
- Principio «il verdetto di un modello non basta come evidenza di un'ispezione»: due L2 (LB-07, LB-03) e due L3 indipendenti (LB-06, LB-08); LB-05 delimita i compiti in cui il giudizio di un modello regge. Sopra la soglia.
- Principio «un terzo fornitore aggiunge un'indipendenza limitata»: una L2 (LB-04), con LB-10 sul costo di un passo di revisione in più. Sopra la soglia.
- La raccomandazione B1 non cambia; B2 perde forza.

C.
- Principio «firma verificata contro una chiave fissata, chiave fuori dalla macchina che esegue il codice, contenuto firmato che lega identità e ambiente»: una L4 su una proprietà di correttezza (LC-05) e tre L3 indipendenti (LC-01, LC-06, LC-07). Sopra la soglia.
- Contro C2: LC-03 e LC-04 (chiavi gestite da persone come ostacolo e rischio), LC-09 (separazione). Contro C3: LC-01 e LC-05.
- Vuoto: nessuno studio ammesso valuta un servizio di firma con chiave non esportabile (Transit o HSM) usato da una pipeline di CI. È giudizio ingegneristico, messo alla prova dall'esperimento della precisazione 6.
- La raccomandazione C1 non cambia.

### Precisazioni suggerite dalle evidenze

Sono di Claude, non sono nelle opzioni e restano da confermare. Il PO può adottarle con la decisione o lasciarle ai contratti delle unità.

1. A1: il manifest preregistrato fissa anche la configurazione di misura (hardware, impostazioni di sistema e di runtime, warm-up, ripetizioni) e una regola di decisione per ogni grandezza (LA-01, LA-03, LA-05). Un cambio di ambiente o di configurazione richiede una nuova caratterizzazione prima di qualificare (LA-08, LA-09).
2. A1, criterio sul tempo come canale: errore di tipo I massimo e dimensione minima della differenza da rilevare, con il limite dichiarato nel record (LA-06, LA-07).
3. A1, esperimento: nelle campagne di G6 nessuna richiesta di soglia aperta da una campagna; una grandezza per campagna rimisurata, con scarto entro la tolleranza fissata.
4. B1: il verifier ripete i controlli dell'ispezione sui riferimenti citati e registra le proprie osservazioni, non solo l'accordo con l'esito (LB-07, LB-08). Un disaccordo fra l'esito dell'implementatore e quello del verifier su un caso non produce `GO` e va al PO (LB-06).
5. C1: il contenuto firmato comprende identità del token di firma, SHA del commit, identificativo della campagna e digest dell'ambiente; il validatore controlla questi campi con una politica, oltre alla firma (LC-05). La chiave non esce da OpenBao e la macchina delle campagne non ne riceve copia (LC-07). Ogni firma dei record corrisponde a una richiesta nel log di audit di OpenBao, e ogni richiesta del log a un record.
6. C1, esperimento: il validatore respinge, anche senza rete, un record alterato dopo la firma e un record firmato con un'altra chiave; una firma nel log senza record, o un record senza la sua richiesta nel log, è un finding.

### Scostamenti dal protocollo

- Il protocollo è stato scritto dopo le prime otto ricerche, non prima.
- I metadati sono stati verificati fonte per fonte durante la selezione (Crossref, OpenAlex o editore), non in un passaggio separato.
- Per LB-08, LC-05 e LC-10 l'abstract è stato letto da una copia degli autori o da arXiv, perché la pagina dell'editore non lo riporta o non era leggibile.
- Tre lavori pertinenti non sono stati esaminati oltre il titolo; sono elencati nei conteggi.

## Limiti dell'analisi

Non esaminati: il codice di ogni requisito, i contratti dei singoli casi, OCOR-DEV-0067–0069, la presenza nella storia di `main` delle teste dei record sigillati (si sono usati gli stati registrati). Nessun validatore è stato eseguito.

## Disposition del Product Owner

### G6-CAMPAIGN-EVIDENCE-STANDARD (2026-12-14) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-14.
- **Richiesta decisa.** `G6-CAMPAIGN-EVIDENCE-STANDARD`: branch `governed/decision-request-g6-campaign-evidence-standard`, commit `96ca37c677427f67d5f794fd413e620a53a700a5`, file `reports/development/decision_requests/G6-CAMPAIGN-EVIDENCE-STANDARD.md`, sha256 `de77fdd8bc35e26f49f4ea38f9451c643684f14407b132af6dee7952385df8dc`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch e il PO l'ha riservata a sé. La decide ora, prima della prima campagna di G6, perché le unità che apre entrino nell'ordine del lavoro.
- **Scelta.** Il PO adotta **A1**, **B1**, **C1** e **D1**, come scritte nel file, con le sei precisazioni della sua sezione «Precisazioni suggerite dalle evidenze» e con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13, l'ordine di `PERCORSO-G6 (2026-12-10)` e quello delle unità aperte dalle decisioni del PO del 2026-12-13 su `OCOR-DEV-0062` (deposito, audit, compartimenti). Dopo queste vengono, in quest'ordine, la remediation di B1 e C1 e l'unità di caratterizzazione di A1; tutte precedono ogni campagna della lettera h. Lo state sync di D1 non aspetta: si fa con la registrazione. Se tutte le unità b–g non ancora integrate sono ferme su una richiesta, la remediation di B1 e C1 può partire prima, come prevede l'eccezione del punto 3 di `PERCORSO-G6 (2026-12-10)`; la misura di A1 no, perché richiede il codice finale delle unità che la precedono.
2. **A1, una sola caratterizzazione.** Un'unità con il primo identificativo `OCOR-DEV-REM-*` libero, senza modifiche al runtime. Il suo contratto è il workload manifest preregistrato (NFR-075, NFR-080), committato prima di ogni misura e non cambiato dopo: le grandezze della tabella del quesito A, dataset e seed separati da quelli delle qualifiche, ambiente, topologia, concorrenza, cache, warm/cold, nominal/degraded, la configurazione di misura (hardware, impostazioni di sistema e di runtime, warm-up, ripetizioni) e una regola di decisione per ogni grandezza. Misuri sull'ambiente di qualifica, senza usare misure di un'accettazione. Poi apri una sola decision request con i dati e, per ogni grandezza, una soglia motivata da budget d'errore, numerosità e potenza. Nessuna campagna di G6 qualifica un requisito della tabella prima della decisione del PO su quella richiesta: fino ad allora il controllo corrispondente non dà `PASS`. Se dopo la decisione cambiano ambiente o configurazione di misura, prima di qualificare serve una nuova caratterizzazione.
3. **Tempo come canale.** Per FGM-16 in `OCOR-DEV-0062` e per il criterio negativo di `OCOR-DEV-0064` la soglia si esprime come errore di tipo I massimo e dimensione minima della differenza da rilevare, con numerosità e potenza; il record dichiara che il test non esclude differenze più piccole. La caratterizzazione e la decision request del punto 3 di `OCOR-DEV-0062-EVIDENCE-AND-TIMING (2026-12-13)` sono quelle dell'unità di A1: per questa sola parte questa decisione supera quel punto, che per il resto resta in vigore (dataset e seed separati, nessuna misura dell'accettazione, nessun `PASS` prima della decisione, parità esatta degli altri osservabili).
4. **A1, controllo nelle campagne.** Ogni campagna di G6 rimisura almeno una grandezza della tabella e registra lo scarto rispetto alla caratterizzazione. Uno scarto oltre la tolleranza decisa dal PO vale come cambio d'ambiente del punto 2. Nessuna campagna apre una richiesta di soglia propria.
5. **B1, metodi diversi dal test.** Ogni elemento di `method_evidence` segue lo schema chiuso del file: metodo del registro, criterio citato con riga, procedura, esecutore, relazione con l'autore, osservazioni con file e righe o log, esito, firma. La dimostrazione è un'esecuzione con script, registrata e ripetibile; l'ispezione è una lista di controllo contro il criterio, con riferimenti verificabili. Il verifier indipendente ripete i controlli sui riferimenti citati, o riesegue la dimostrazione, e registra per ogni caso osservazioni ed esito propri, non solo l'accordo. Se il suo esito e quello dell'implementatore non coincidono su un caso, la campagna non riceve `GO` e si apre una decision request per il PO. Il validatore controlla lo schema e la presenza dell'esito del verifier. Le dimostrazioni dei requisiti BR entrano anche nel pacchetto del candidato PoC-GO.
6. **C1, firma delle evidenze.** Chiave Transit di firma dedicata e non esportabile, in un'istanza OpenBao persistente separata dallo stack che ogni campagna crea e smonta, con l'immagine fissata in `infra/services.lock.json`. Istanza, chiave, policy e token li crea il PO, fuori dal loop: il loop non li crea e non li modifica. Il token del loop permette solo di firmare con quella chiave; il log di audit di OpenBao registra ogni richiesta. Si firma il digest RFC 8785 + SHA-256 di ogni caso; il contenuto firmato comprende identità del token di firma, SHA del commit, identificativo della campagna e digest dell'ambiente. La chiave pubblica è fissata nel repository; il validatore verifica la firma anche senza rete e controlla quei campi con una politica. `signer` è l'identità del token, owner il PO, con il ruolo del registro dove esiste. La firma attesta l'integrità e il passaggio dal servizio di firma, non la correttezza né un'approvazione.
7. **Remediation di B1 e C1.** Una sola remediation con il primo identificativo `OCOR-DEV-REM-*` libero, contratto prima del codice, ciclo completo, coordinata con `OCOR-DEV-REM-0075` come scrive la richiesta. Il contratto fissa nome e tipo della chiave, policy del token e indirizzo dell'istanza. I test usano una chiave di prova creata nello stack effimero; fra i casi negativi, un record alterato dopo la firma e uno firmato con un'altra chiave, respinti senza rete. Quando il contratto è integrato, registra nel record e in `next_executable_action` che serve la creazione di istanza e chiave da parte del PO. Fino alla chiave vera e alla sua chiave pubblica fissata nel repository, la verifica della firma resta `NOT_EXECUTED`, NFR-093 non passa e nessuna campagna della lettera h parte. Se serve cambiare un contratto pubblico o uno schema approvato, ti fermi prima della modifica e apri una decision request.
8. **D1, allineamento delle registrazioni.** Nel primo state sync che passa dopo l'installazione, insieme alla registrazione: le voci `IN_REMEDIATION` che compaiono in `resolved_register_entries` di un record sigillato (81 alla base della richiesta) passano allo stato di voce risolta del registro, con il riferimento a quel record; gli elenchi `g6_g7_proposals.tasks.*.blocking_register_entries` si allineano alle voci che nominano il task in `blocks`; `OCOR-DEV-0060-BA-SELECTED-COMPONENTS` e `REM-0038-CAMPAIGN-GUARD-ADMISSION` si chiudono con il riferimento alle unità integrate che le attuano. Nessuna voce cambia contenuto e il test d'integrità del registro passa. Se un controllo del repository non ammette queste modifiche in un change set di solo stato, non registrarle e apri una sola decision request con il controllo e il suo esito; il resto prosegue.
9. **Invariati.** Input normativi, ADD v1.3, LLD v1.1, backlog approvato, sigilli, timeout, controlli obbligatori, soglie già fissate nel registro.
10. **Registrazione.** Nel primo state sync che passa dopo l'installazione: il file della richiesta, al commit indicato, entra in `main` con la disposition secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-14»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
