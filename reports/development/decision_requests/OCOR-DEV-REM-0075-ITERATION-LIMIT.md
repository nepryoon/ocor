# OCOR-DEV-REM-0075-ITERATION-LIMIT

Status: `DECIDED_BY_PO`. Livello normativo per il limite di questa sola unità.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale estensione autorizzare per completare `OCOR-DEV-REM-0075` oltre
l'iterazione 9 di stima 3, ciclo 0? La stima viene dal punto 1 di
`FABLE52-EVIDENCE-TOOLS-VERSIONING (2026-12-10)`. Si applica in via
prudenziale il limite a 3E di `NCP-THROUGHPUT-RULES (2026-11-05)`, punto 2,
come registrato nei checkpoint. Il limite riguarda la durata dell'unità.
Non si chiede un nuovo ciclo di riparazione.

## Stato riproducibile

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, branch
`governed/ocor-dev-rem-0075-evidence-tools`, WIP
`4133ee2f53848e892a52959eb7f57c18754c3529`. Nel dossier
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md` a quel commit
le righe 69–105 fissano la matrice, 107–315 l'inventario iniziale,
376–397 la provenienza dei temporanei e 1118–1142 la misura residua.
Il checkpoint precedente sul branch `governed/state-sync-rem0067-remeasure-20261212`,
commit `71a210018914b11cb383185085910e0e9577759b`, file
`reports/development/EXECUTION_STATE.json`, righe 127815–128000,
registra l'iterazione 8.

Le famiglie nominate dal PO coprono 42 percorsi su 205, incluse due
copie dello scanner con un altro nome. Sette ulteriori percorsi sono
operazioni di gestione. Sui 156 residui si misurano 155 digest distinti,
25.276 righe e 726 definizioni Python, incluse le funzioni annidate.
Il numero dei percorsi non misura il numero di strumenti da trasferire.
In particolare i 36 diagnostici e i 77 programmi di esecuzione richiedono
di separare per risultato le funzioni probatorie da fixture e orchestrazione.
Restano inoltre 14 produttori, 25 scanner e 4 confronti AST.

Le ultime due iterazioni hanno prodotto GREEN distinti, `b0d0cbf3b72c44c061faa308afea622b2c51ab19`
e `61f512d78eb4e6163ae601ca073b514c961c05de`. La seconda aggiunge
`scripts/evidence_tools/registration.py`, righe 1–191. Al WIP
`python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`
ha 538 PASS, zero skip. Mancano ancora la rimisurazione dopo REM-0074,
la qualifica completa, la verifica indipendente e l'integrazione.

## Opzioni

1. **Estendere fino all'iterazione 27 compresa.** Altre 18 iterazioni per la sola REM-0075 sul branch indicato, con stima originaria 3. Prevedere due passi di classificazione per risultato e provenienza, fino a dieci per le famiglie residue con RED/GREEN e confronto differenziale, fino a sei per riallineamento dopo REM-0074, revisione preventiva, qualifica, controllo distinto, verifica, eventuali riparazioni entro il budget e integrazione. La ripartizione è indicativa, il tetto complessivo è vincolante. Il primo passo confronta gli output dei 14 produttori e dei 4 confronti AST con i consumatori. Nessun credito per una variante senza prova.
2. **Estendere fino all'iterazione 12 compresa per il solo inventario.** Tre passi per completare la classificazione dei risultati e documentare le fonti non riproducibili, senza altri port né integrazione. Al termine presentare una richiesta unica con una proposta di scomposizione per famiglia, dipendenze, prove e stime misurate. Riduce l'incertezza sulla durata ma aggiunge un passaggio decisionale prima delle prove mancanti.

## Raccomandazione e impatto

Si raccomanda l'opzione 1. Le famiglie condividono la registrazione e
gli oracoli, e la stessa coppia record e raw deve reggere tutti i passaggi.
Un solo candidato consente una prova congiunta. Entrambe le opzioni
mantengono lo stop dopo due iterazioni consecutive senza avanzamento,
la richiesta al raggiungimento del nuovo limite se il lavoro resta
incompleto, i due cicli di riparazione, la rimisurazione dopo REM-0074,
i controlli e i limiti delle campagne. Nessun ampliamento dei file ammessi
o del mandato, nessuna modifica a sigilli, gate o claim. La richiesta
blocca solo REM-0075. Le attività indipendenti proseguono.

## Disposition del Product Owner

### OCOR-DEV-REM-0075-ITERATION-LIMIT (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13. Riguarda soltanto `OCOR-DEV-REM-0075`. Non cambia semantica, contratti, schemi, registri, test, soglie, gate, file ammessi, ruoli, prove richieste, condizioni di integrazione né claim.
- **Richiesta decisa.** `OCOR-DEV-REM-0075-ITERATION-LIMIT`: branch `governed/decision-request-rem0075-iteration-limit`, commit `6c52a8a5d9a20c4bfe9a6917cc656e538fe7bf8d`, file `reports/development/decision_requests/OCOR-DEV-REM-0075-ITERATION-LIMIT.md`, sha256 `077586e40e0b9378e164d96ec06e5ead419cf2560dd961a89791088c994495ba`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta la sequenza dell'**opzione 1**, senza il tetto numerico all'iterazione 27: come per `REM-0060-FINO-ALL-INTEGRAZIONE (2026-12-10)`, l'unità prosegue fino all'integrazione e si ferma per l'esito, non per il numero di iterazioni.
- **Supera soltanto, e solo per `OCOR-DEV-REM-0075`:** lo stop con decision request quando le iterazioni superano tre volte la stima, del punto 2 di `NCP-THROUGHPUT-RULES (2026-11-05)`; la stima di 3 iterazioni del punto 1 di `FABLE52-EVIDENCE-TOOLS-VERSIONING (2026-12-10)` come limite.
- **Restano invariati:** lo stop anticipato del punto 2 di `NCP-THROUGHPUT-RULES (2026-11-05)` dopo due iterazioni consecutive senza avanzamento; le regole vigenti sui cicli di riparazione; la rimisurazione dopo l'adozione del pacchetto; ogni altra decisione e regola vigente.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`.
2. **Nessun limite sul numero di iterazioni.** Lavora su `OCOR-DEV-REM-0075` fino all'integrazione su `main`. Non aprire decision request per il solo numero di iterazioni.
3. **Primo passo: classificazione.** Prima di altri port, classifica per risultato e provenienza i 156 percorsi residui dell'inventario, con il criterio del punto 1 di `FABLE52-EVIDENCE-TOOLS-VERSIONING (2026-12-10)`: entrano in `scripts/evidence_tools/` gli script, o le loro funzioni, che producono o confrontano evidenza citata dai record. Per ogni percorso escluso il dossier dà il motivo, per esempio diagnostica o orchestrazione che nessun record cita come produttore. Confronta gli output dei 14 produttori e dei 4 confronti AST con i loro consumatori. Nessun record sigillato cambia.
4. **Stima misurata.** Dopo la classificazione, il dossier e lo state sync registrano il numero di percorsi da portare e la stima delle iterazioni restanti. È un'informazione, non un limite.
5. **Fermate che restano.** Ti fermi e apri una decision request soltanto: (a) dopo due iterazioni consecutive dell'unità senza avanzamento; (b) a un `NO_GO` per cui le regole vigenti sui cicli di riparazione la chiedono; (c) se un percorso classificato dentro il criterio richiede file o ammissioni fuori dal perimetro dell'unità.
6. **Conteggio.** Negli state sync e nel record dell'unità scrivi «iterazione N di stima 3, senza limite di iterazioni per decisione del PO» e il numero del ciclo di riparazione in corso.
7. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
