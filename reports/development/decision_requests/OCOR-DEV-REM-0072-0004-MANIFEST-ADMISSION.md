# OCOR-DEV-REM-0072-0004-MANIFEST-ADMISSION

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI (OpenAI), modello ed effort non esposti dal runtime.

## Contesto

`OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION (2026-12-11)` autorizza l'interfaccia
della testa corrente e la sua adozione nel validatore storico. Il punto 5 impone
l'inventario dei pin prima del codice e una richiesta se la riqualifica esce dal
perimetro. La stessa decisione vieta ogni modifica ai byte e all'ordine dei manifest.
La correzione è assegnata a `OCOR-DEV-REM-0072`, verificato libero, dalla base
`2891ebb85308176693986e6c391bc816a0b1d6d8`.

## Fatti e criterio

- Alla base, `scripts/validate_current_evidence_head.py --root .` seleziona
  `OCOR-DEV-0004-requalified-rem0051-r1-ce38113dd77c`, che coincide con
  `select_most_recent(discover_records(Path("reports/evidence"))["OCOR-DEV-0004"])`.
  È una testa sigillata di un task in `completed_evidence_tasks`. Il suo record
  `reports/evidence/G0/OCOR-DEV-0004.requalified-rem0051-r1.json` fissa
  `ocor-runtime/tools/evidence_manifest.py` a
  `f3bd7a84495ba5ea383374df1b1dc8fdd2745037133d496214d1285f4a8cc0af`.
  La coppia corrente è elencata in `reports/evidence/G0/MANIFEST.json:202–212`.
- Su 87 teste esaminate, `OCOR-DEV-0004` è il solo task completato che fissa
  uno dei file esistenti previsti, contando anche il validatore del piano e i due
  file di assestamento. Le altre teste trovate fissano file di piano e sono fuori
  da `completed_evidence_tasks`. Nessuna fissa
  `scripts/validate_current_evidence_head.py` o
  `reports/tests/test_evidence_manifest_regression_class.py`.
- `scripts/validate_current_evidence_head.py:1124–1180` rifiuta con
  `MANIFEST_UNLISTED` un record nuovo non ammesso dal manifest della sua directory.
  `ocor-runtime/tools/evidence_manifest.py:273–331` richiede che il predecessore
  e la sua coppia raw siano nello stesso manifest. In un grafo diagnostico in
  memoria con il manifest G0 reale, E3 passa alla base, rifiuta la nuova voce
  non elencata e passa dopo l'aggiunta della coppia nuova. SHA-256 dell'uscita
  `876a00dcecb551ff98c2c936b817e529228a26513401fefdeb37e796110a72a0`.
  Una pubblicazione in un altro manifest non può conservare il percorso di
  supersession esistente senza cambiare la sua regola.
- Il test esistente
  `reports/tests/test_evidence_manifest_regression_class.py::test_repository_walk_reaches_the_latest_non_regression_record`
  dà 3 FAIL, 1 PASS, zero skip sulla base. Il log ha SHA-256
  `732e02c10e8cb0eed27c60d2f5c6007500b1fdab67c3b1cef7a6f80ec8fd47c0`.
  Il gate rapido di #959 ha già fallito nella CI su
  `da98c867f9bfaeb0789c257f56994ce39121d90e`.
- I percorsi di codice della correzione sono già ammessi nel validatore del piano.
  Il nuovo record di riqualifica, il suo raw, la traccia e il dossier della nuova
  unità richiedono voci puntuali per l'output, secondo il controllo
  `authorized planning-only diff` di
  `scripts/validate_ocor_development_plan.py:2365–2369`.

## Quesito

Quale perimetro di deposito consente alla correzione di mantenere sia il gate
delle teste sia il gate di deriva, rispettando la storia del manifest G0?

## Opzioni

1. **Ammettere la sola coppia nuova di OCOR-DEV-0004 nel manifest G0.** Superare espressamente la clausola «nessun byte» di `OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION (2026-12-11)` e la stessa clausola della sua opzione 1 esclusivamente per l'inserimento in coda, in `reports/evidence/G0/MANIFEST.json` dentro `artifacts`, delle due voci per `OCOR-DEV-0004.requalified-rem0072.json` e `OCOR-DEV-0004.requalified-rem0072.log`. Il diff rimuove o altera zero byte preesistenti e la rimozione meccanica della sola inserzione restituisce i byte della base. Il ledger conserva byte e ordine; i record e i raw preesistenti restano identici. La riqualifica di sola regressione usa il comando del backlog, gli ingressi misurati e i depositi testuali previsti da `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`. Punta alla testa di `0004` rimisurata su `origin/main`, senza alcun esito qualificante per requisito. Ammettere nello script del piano le sole voci esatte per dossier, record, log e traccia elencate nel contratto prima del RED, con assestamento dei due file di piano tramite il validatore. Applicare la correzione già decisa a selettore, consumatore e test. Oracolo del deposito: diff reversibile per sola cancellazione dell'inserzione, E1 ed E3 verdi, testa nuova unica in E1 e drift verde. La coppia, pur appesa dopo i record storici, è usata come testa dal consumer; se il raw manca o ha un hash diverso, il consumer rifiuta. Restano obbligatori i controlli storici, il percorso rapido sul merge di prova con lo state sync di REM-0063 e il ciclo RCCAD già deciso. Stima: tre iterazioni per la correzione, inclusa la riqualifica, più lo state sync.
2. **Conservare il vincolo sui byte del manifest.** Sospendere la correzione dei manifest e il relativo state sync fino a una decisione su un diverso contratto di ammissione che preservi il percorso di supersession e passi entrambi i gate. Non autorizza un record non elencato, una deroga agli hash o un cambiamento dei gate. Il blocco del percorso rapido resta aperto. Stima: zero iterazioni d'implementazione per questa opzione.

## Raccomandazione

Opzione 1. Consente alla nuova testa di essere una coppia ammessa nel suo manifest
senza riscrivere alcuna voce storica e conserva la selezione indipendente
dall'ordine. L'opzione 2 lascia il percorso rapido bloccato.

## Impatto

La decisione sblocca REM-0072; da essa dipendono lo state sync di REM-0063,
REM-0070 e il lavoro restante di REM-0067 secondo la priorità del 2026-12-11.
REM-0071 attende il ripristino del percorso rapido e il nuovo controllo dei pin
al merge. Nessun nuovo `DEC-*`. Nessuna modifica a `inputs/`, soglie o claim.

## Disposition del Product Owner

`OCOR-DEV-REM-0072-0004-MANIFEST-ADMISSION (2026-12-11)`, opzione 1. Decisione normativa del PO presa di persona.

Ammessa la sola aggiunta in coda delle due voci per il record e il raw della riqualifica di sola regressione di 0004. Rimozione reversibile, E1, E3, drift, ingressi misurati e prova del percorso rapido restano obbligatori.
