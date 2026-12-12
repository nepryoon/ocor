# OCOR-DEV-REM-0075-ITERATION-LIMIT

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo per il limite di questa sola unità.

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
