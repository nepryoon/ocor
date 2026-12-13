# OCOR-DEV-0062-COMPARTMENT-METADATA

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-13.

Pubblicazione di Codex CLI (OpenAI, designazione gpt-6.3-astra). Su
OCOR-DEV-0062 hanno lavorato anche implementatori di Anthropic.

## Quali metadati può osservare un lettore del solo compartimento alpha?

La base è `2395f6d315900c9d9a511805526601ba421ae4a4`. Il Register v1.1
`ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`
(riga 50, NFR-006, P0, DEC-036) vieta la divulgazione anche inferenziale
di esistenza fra compartimenti. Ogni eccezione esplicita richiede policy e
audit. Il piano `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv` riga 199
richiede test e analisi. Le due osservazioni seguenti riguardano il confine
dei metadati visibili, distinto dal protocollo di misura dei tempi.

## A. Candidati esclusi e redazioni dei risultati

In `ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md`
(righe 1126–1141, 1184–1190, 1256–1277) il campo facoltativo
`ServedContext.redaction_count` dichiara le redazioni dei risultati.
In `docs/OCOR_LLD_v1.1.md` righe 119–126 e 397 il filtro precede la
risposta e vale la non interferenza. Quali esclusioni devono contribuire
al contatore quando gli oggetti autorizzati non hanno link?

In `ocor-runtime/src/ocor_runtime/c2/gateway.py` righe 625–666, 672–689,
`_page` accumula gli oggetti non autorizzati e li conta appena incontra
un altro oggetto da restituire. `_answer` (597–606) pubblica la cardinalità
dell'insieme. `ocor-runtime/src/ocor_runtime/c2/problem.py` righe 95–96
omette il campo a zero. La redazione di un link del risultato è un caso
diverso (gateway, righe 571–579). In
`ocor-runtime/tests/tasks/test_ocor_dev_rem_0049.py` righe 349–360,
778–816 il risultato V1 ha un link verso V2. L'asserzione di una redazione
resta necessaria. Alle righe 1022–1060 si controllano pagine e cursori
senza confrontare i metadati prima e dopo la pubblicazione.

### Prova sullo stack reale

Nel worktree del commit `a947e5cf5361799f6d1b5f66e72ee8cb1bbbea72`,
dopo il bootstrap CI standard su stack pulito, il comando
`python -m pytest -q ocor-runtime/tests/conformance/fgm/test_fgm_11_20.py --tb=short --junitxml=junit.xml`
esegue 61 casi. Esito diagnostico del 13 dicembre 2026 con 11 servizi READY,
60 PASS, un FAIL, zero errori o skip, corrispondenza esatta con la raccolta.
SHA-256 del JUnit `c013510a7b322eac1e6f9c0a68839aa933c31e5709518c673e657fd732b7bb09`.
Il solo FAIL è `test_pages_of_foreign_memory_match_absence`, righe 1883–1973.

La fixture proietta esplicitamente le versioni ammesse su TypeDB e Fuseki.
Il lettore alpha vede b e d. A parità di classificazione SECRET, watermark
TypeDB e richiesta, si aggiungono a, c ed e di bravo. Gli oggetti non hanno
link. Tutti e cinque corrispondono alla ricerca. Per entrambe le operazioni
ordine, identificativi, cursore, assenza del cursore finale e provenienza
restano quelli attesi. Gli score lessicali di Search sono 1 e 2.
Il confronto integrale delle risposte fallisce su sei pagine su otto.

| Pagina per ciascuna operazione | Prima, zero se campo assente | Dopo |
| --- | ---: | ---: |
| Prima, solo b | 0 | 1 |
| Seconda, solo d | 0 | 1 |
| Oltre d, vuota | 0 | 0 |
| Intera, b e d | 0 | 2 |

Il numero di oggetti esclusi prima di un risultato è osservabile senza
eccezione di policy documentata. Il suffisso e non ha un successore visibile.
La prova usa autorità e policy di contesto della fixture. Non misura il tempo.

### Opzioni del quesito A

A1. **Contare solo le redazioni del risultato autorizzato.** In una remediation dedicata modificare solo `_page` nel gateway C2 citato. Filtrare i candidati prima di comporre la pagina, senza aggiungere le righe escluse al conteggio. Conservare il controllo dei marking, il riempimento, il lookahead autorizzato, gli score e la dichiarazione delle redazioni dei link dell'oggetto restituito. Il costo è locale al gateway. Il lavoro di scansione e il tempo restano da qualificare separatamente.
A2. **Selezionare solo candidati autorizzati al port di lettura.** Stessa regola pubblica di A1. Nella remediation estendere anche il port interno in `ocor-runtime/src/ocor_runtime/c2/gateway.py` righe 292–300 e l'adapter `ocor-runtime/src/ocor_runtime/c4/object_projection.py` righe 188–208 per applicare lo stesso filtro di lettura prima del limite, mantenendo la rivalidazione al gateway. Richiede inventario dei consumer, prove di equivalenza del filtro e gestione fail-closed di decisioni mancanti o variate.

## B. Watermark dell'export

Il test `test_json_ld_export_of_foreign_memory_matches_absence` nello stesso
modulo (1976–2039) controlla anche un export del solo oggetto alpha.
Il documento resta identico, ma dopo la pubblicazione bravo l'attributo
`canonical_commit` dell'oggetto Python `JenaExport` contiene il commit bravo.
In `ocor-runtime/src/ocor_runtime/c4/jena_adapter.py` righe 304–309,
538–557, 652–673 la conferma riguarda la proiezione intera. Il controllo
di coerenza di LLD riga 148 deve rimanere attivo. Alla base,
`git grep -nE '\.export\(|JenaExport' -- ocor-runtime/src/ocor_runtime`
trova solo definizione e costruzione in questo adapter. La misura riguarda
l'oggetto interno, senza prova di esposizione al client del solo alpha.
Qual è il confine di divulgazione da verificare?

### Opzioni del quesito B

B1. **Watermark globale riservato al controllo interno.** Mantenere invariato il checkpoint confermato. Considerare JenaExport un risultato interno per consumer fidati. Prima di attribuire credito, dimostrare con inventario dei consumer e prova negativa che nessun lettore limitato ad alpha riceve il checkpoint globale. Verificare anche la variazione di un solo commit bravo a parità di contenuto alpha. Se occorre introdurre un confine pubblico o manca una prova realizzabile, sospendere quel credito e sottoporre il contratto prima del codice.
B2. **Lettore di export considerato esterno.** Richiedere una remediation distinta prima della qualifica per separare il checkpoint interno dalla vista autorizzata del lettore. Prima del codice presentare per approvazione il contratto della vista con watermark per contesto, consistenza, revoca e indisponibilità. Conservare il confronto con il ledger e il rifiuto se la proiezione cambia durante la lettura. Costo maggiore per stato, migrazione e riqualifiche.

## Raccomandazione e impatto

Raccomando A1 e B1. La prima scelta protegge il dato osservabile con una
modifica circoscritta e conserva la redazione dei link. La seconda distingue
l'export JSON-LD dal controllo interno di consistenza. Non autorizza a
divulgare il commit di un compartimento estraneo.

Per A, prima della qualifica, usare il primo identificativo di remediation
libero verificato, con contratto, inventario dei pin, RED e GREEN sui backend
reali, test dedicati sotto `reports/tests/`, regressione del modulo REM-0049
e ripetizione del caso 0062. Verificare anche pagine vuote, più righe
intercalate, link redatti e risultati senza link. Conservare i contratti
pubblici e tutti i test esistenti. Autorizzare soltanto le riqualifiche dei
pin effettivi con supersession, le voci esatte dei nuovi percorsi nel
validatore di piano e l'assestamento dei due file di piano. Ciclo completo
con revisione preventiva e verifica indipendente.

Il backlog `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`
(righe 12487–12573) delimita 0062 al modulo di test e ai suoi output.
Nessuna correzione del runtime in 0062. Restano sospesi il credito NFR-006
e la chiusura di OCOR-DEV-0062. Proseguono le prove indipendenti.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Disposition del Product Owner

### OCOR-DEV-0062-COMPARTMENT-METADATA (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-0062-COMPARTMENT-METADATA`: branch `governed/decision-request-0062-compartment-metadata`, commit `b8d096109f0a25f29fb439c26b767db33a123a11`, file `reports/development/decision_requests/OCOR-DEV-0062-COMPARTMENT-METADATA.md`, sha256 `1c4210089b1e0a32b1d5d30b0c2ce38e11e68c92374df950bd79267bb8623692`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta **A2** per il quesito A e **B1** per il quesito B, come scritte nel file, con i punti che seguono. Per A sceglie A2 invece di A1, raccomandata dall'autore: con A1 il gateway continua a leggere dalla proiezione gli oggetti di un altro compartimento, e il numero di letture cambia con loro; A2 li esclude prima del limite e toglie anche questo lavoro, che il controllo del tempo osservabile dovrà misurare.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`. Le unità che le tre decisioni del PO del 2026-12-13 su `OCOR-DEV-0062` aprono (il change set del deposito delle evidenze, l'audit delle tool call, i metadati dei compartimenti) sono codice e strumenti: vengono dopo le unità delle lettere b–g del punto 2 di `PERCORSO-G6 (2026-12-10)` e prima di ogni campagna della lettera h, compresa `OCOR-DEV-0060`, che condivide FR-038. Se tutte le unità b–g non ancora integrate sono ferme su una richiesta, possono partire prima, come prevede l'eccezione del suo punto 3. Fra loro l'ordine è: deposito, audit, compartimenti.
2. **Regola pubblica.** `ServedContext.redaction_count` conta solo le redazioni dei risultati restituiti, come dichiarano ADD v1.3 e il contratto del gateway; gli oggetti esclusi non entrano nel conteggio (LLD v1.1, FGM-16: nessuna divulgazione nemmeno come conteggio). Restano il controllo dei marking, il riempimento, il lookahead autorizzato, gli score e la redazione dei link dell'oggetto restituito.
3. **A2, una remediation dedicata.** Primo identificativo `OCOR-DEV-REM-*` libero, contratto prima del codice, ciclo completo. Il port di lettura in `ocor-runtime/src/ocor_runtime/c2/gateway.py` e l'adapter `ocor-runtime/src/ocor_runtime/c4/object_projection.py` applicano lo stesso filtro di lettura prima del limite; il gateway rivalida sempre. Inventario dei consumer, prove di equivalenza del filtro, rifiuto chiuso con decisioni mancanti o variate. Prova deterministica: a parità di richiesta, il numero di letture della proiezione e le righe restituite dal port non cambiano aggiungendo oggetti di un altro compartimento. Nei port di prova dei test esistenti solo gli adattamenti di firma e di inoltro, con confronto AST; ogni altro cambiamento a un test esistente richiede una decision request. Se il filtro non si può applicare in modo equivalente, ti fermi e apri una decision request.
4. **B1, checkpoint globale interno.** Il checkpoint confermato di `JenaExport` resta invariato e interno. Prima di ogni credito, l'inventario dei consumer diventa un test che fallisce se un nuovo consumer porta il checkpoint globale a un lettore limitato a un compartimento; prova negativa con la variazione di un solo commit di un altro compartimento a parità di contenuto. Se serve un confine pubblico, ti fermi e sottoponi il contratto prima del codice.
5. **Invariati.** Contratti pubblici, criterio di ammissione dell'evidenza; nessuna divulgazione del commit di un compartimento estraneo.
6. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
