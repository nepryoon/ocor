# OCOR-DEV-0062-TOOL-AUDIT-BOUNDARY

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-13.

Pubblicazione di Codex CLI (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).
Al task hanno lavorato Claude Code (Anthropic) e Codex (OpenAI).

## Quesito

Quale componente deve garantire un Audit Record durevole per ogni tentativo di
tool call C8, inclusi i dinieghi prima del dispatch, e come deve comportarsi
quando l'audit diventa indisponibile prima o dopo un effetto?

Questa lacuna riguarda il comportamento del prodotto. È distinta dal deposito
delle prove G6 e dalla metrica temporale di FGM-16 trattati in
`OCOR-DEV-0062-EVIDENCE-AND-TIMING`. L'inventario odierno segue il percorso
dalla chiamata al consumatore della receipt, compresi i casi senza receipt.

## Base e osservazioni riproducibili

Base `2395f6d315900c9d9a511805526601ba421ae4a4`. Nel Register
`ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`,
FR-038 (128) richiede l'audit di ogni tool call, NFR-048 (314) quello di ogni
tentativo avversariale, FR-134 (302) fissa i campi del catalogo e FR-163 (407)
tratta l'esito ambiguo. ADD v1.3
`ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md`
(340, 1988–1992, 3140) lega gli eventi governati all'Audit Record e richiede
rifiuto e audit anche per binding mancante o condiviso. LLD v1.1
`docs/OCOR_LLD_v1.1.md` (183, 411) distingue ToolInvocation e prova per requisito.

- In `ocor-runtime/src/ocor_runtime/c8/tool_runtime.py` (314–322,
  1066–1083, 1104–1151, 1241–1246), HUMAN_GATE e DUAL_CONTROL senza Approval
  generano APPROVAL_REQUIRED prima dell'effetto. Il rifiuto solleva
  ToolRuntimeError. Il successo restituisce ToolCallReceipt. Nessuno dei due
  percorsi scrive un AuditEvent. Il caso EXECUTION_UNKNOWN ha già un percorso
  distinto verso il riconciliatore (1466–1500) e la catena firmata in
  `ocor-runtime/src/ocor_runtime/c6/safety.py` (1289–1310).
- In `ocor-runtime/src/ocor_runtime/c8/orchestrator.py` (1787–1833) una chiamata
  ulteriore del titolare registra TOOL_INVOKED nel Run Ledger. Richiede già la
  receipt di successo. L'append di audit a riga 1546 riguarda l'handoff respinto.
  Alla base, `git grep -n 'record_tool_invocation(' -- ocor-runtime/src`
  restituisce la sola definizione. Per ripetere l'inventario mirato usare
  `git grep -nE 'audit\.append|mark_ambiguous|ToolCallReceipt\(|_require_no_approval\(' -- ocor-runtime/src/ocor_runtime/c8`.
- Sul WIP `ba5b769eda90b2354a6b960b12b2d602d2d069ea` eseguire sullo stack CI
  `python -m pytest -q ocor-runtime/tests/conformance/fgm/test_fgm_11_20.py`.
  Dei 34 casi diagnostici passati, senza skip, i nuovi casi alle righe 1449 e
  1514 mostrano i dinieghi sui due ingressi e la persistenza esplicita sul
  PostgreSQL del solo titolare. Il secondo caso usa identità e policy di fixture.
  Queste prove non attestano la copertura della catena firmata.

## Opzioni

1. **Audit obbligatorio nel runtime C8.** Autorizzare una remediation dedicata prima della qualifica, con il primo ID libero verificato. In `ocor-runtime/src/ocor_runtime/c8/tool_runtime.py` richiedere l'AuditPort firmato esistente di `ocor-runtime/src/ocor_runtime/audit/__init__.py` (56–85, 196). Correlare tentativo ed esito per invoke, dispatch annidati e authorize_effect, anche nei dinieghi iniziali e nei rifiuti dell'adapter. Conservare il Run Ledger come proiezione esplicita. Il costo è una scrittura obbligatoria sul percorso della chiamata e l'adeguamento dei costruttori.
2. **Audit obbligatorio nel kernel di coordinamento.** Autorizzare una remediation dedicata con il primo ID libero verificato nei due file C8 citati. Il kernel registra tentativo ed esito sull'AuditPort esistente. Rendere obbligatorio il passaggio dal kernel anche per chiamate annidate ed effetti diretti, con rifiuto verificabile di ogni ingresso privo di tale mediazione. Il costo comprende l'integrazione dei chiamanti diretti con il kernel e la gestione delle chiamate prive di task assegnato.

## Vincoli comuni e impatto

In entrambe le opzioni, contratto prima del codice. Coprire actor e catena,
purpose, release, capability e autorità, policy quando valutata, digest di
input/output disponibili, esito, motivo e correlazione. Distinguere le identità
non verificate e i dati assenti senza attribuire autorità o conservare payload
sensibili. Prima dell'effetto, audit indisponibile implica rifiuto chiuso.
Dopo un possibile effetto, nessuna receipt di successo senza audit finale,
riconciliazione dell'esito indeterminato senza retry automatico e senza
duplicare FR-163. Conservare i reason code esistenti. Se occorre estendere un
contratto pubblico, fermarsi prima della modifica.

Inventariare i costruttori, compresi
`ocor-runtime/tests/tasks/c8_tool_runtime_fixture.py` (166),
`ocor-runtime/tests/tasks/test_ocor_dev_rem_0027.py` (869) e
`ocor-runtime/tests/tasks/test_ocor_dev_rem_0058.py` (609, 1279–1308, 2098).
Autorizzare solo adattamenti di costruzione necessari con confronto AST,
test nuovi dedicati e riqualifiche dei pin effettivi con supersession.
Verificare RED/GREEN sul PostgreSQL reale, firme e rilettura da un secondo
processo, diniego, successo, effetto ambiguo, audit indisponibile e ripresa.
Ciclo completo con revisione preventiva e verifica indipendente.

Raccomando l'opzione 1 perché copre anche le chiamate dirette senza imporre
un task di coordinamento a ogni tool. Restano sospesi il credito per l'audit
di FR-038 e NFR-048 e la chiusura di OCOR-DEV-0062. Le prove indipendenti
proseguono. Il backlog `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`
(12489–12520, 12678–12691, 12794–12800) limita il task al suo modulo di test.
Nessuna modifica al runtime in questo task. E1=0, E2=0, Verified=0, runtime
NOT_ESTABLISHED, PoC e Production NO-GO.

## Disposition del Product Owner

### OCOR-DEV-0062-TOOL-AUDIT-BOUNDARY (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-0062-TOOL-AUDIT-BOUNDARY`: branch `governed/decision-request-0062-tool-audit-boundary`, commit `09fa2c5af5d3a140fa7ad7669ca098ca9955c774`, file `reports/development/decision_requests/OCOR-DEV-0062-TOOL-AUDIT-BOUNDARY.md`, sha256 `aa611fb95e92d91953305d0c96eeddd6d903fcdd0ab57a5185b57f60b9e33a37`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta l'**opzione 1** (audit obbligatorio nel runtime C8), con i vincoli comuni della richiesta come scritti nel file e con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`. Le unità che le tre decisioni del PO del 2026-12-13 su `OCOR-DEV-0062` aprono (il change set del deposito delle evidenze, l'audit delle tool call, i metadati dei compartimenti) sono codice e strumenti: vengono dopo le unità delle lettere b–g del punto 2 di `PERCORSO-G6 (2026-12-10)` e prima di ogni campagna della lettera h, compresa `OCOR-DEV-0060`, che condivide FR-038. Se tutte le unità b–g non ancora integrate sono ferme su una richiesta, possono partire prima, come prevede l'eccezione del suo punto 3. Fra loro l'ordine è: deposito, audit, compartimenti.
2. **Remediation.** Una remediation dedicata con il primo identificativo `OCOR-DEV-REM-*` libero, contratto prima del codice e ciclo completo. In `ocor-runtime/src/ocor_runtime/c8/tool_runtime.py` il runtime richiede l'AuditPort firmato esistente e registra tentativo ed esito, correlati, per `invoke`, per i dispatch annidati e per `authorize_effect`, compresi i dinieghi iniziali e i rifiuti dell'adapter. Il Run Ledger resta una proiezione esplicita.
3. **Audit indisponibile.** Prima dell'effetto: rifiuto chiuso. Dopo un possibile effetto: nessuna receipt di successo senza audit finale; l'esito indeterminato va alla riconciliazione esistente, senza retry automatico e senza duplicare FR-163.
4. **Contenuto.** Actor e catena, purpose, release, capability e autorità, policy quando valutata, digest di input e output disponibili, esito, motivo e correlazione. Le identità non verificate e i dati assenti si distinguono senza attribuire autorità; nessun payload sensibile nell'audit. I reason code esistenti restano.
5. **Limiti.** Se serve estendere un contratto pubblico, ti fermi prima della modifica e apri una decision request. Nei test esistenti solo gli adattamenti di costruzione necessari, con confronto AST; riqualifiche solo dei pin effettivi, con supersession.
6. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
