# REM-0074-INTEGRATION-FORK

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`

Implementatore di questa pubblicazione: OpenCode, modello
`opencode-go/subq-savant-1.4-free`, fornitore Subquadratic.

Livello: normativo. Riguarda la selezione della testa corrente di un task di
evidenza completato e i dati di riconciliazione che la governano. Unità
`OCOR-DEV-REM-0074` (adozione del pacchetto di Claude Fable 5.2), in
allineamento su `origin/main` prima della nuova campagna. Claim invariati:
`E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC `NO-GO`,
Production `NO-GO`.

## Contesto

`OCOR-DEV-REM-0074` ha ricevuto `GO_FOR_EVIDENCE_SEAL` sul commit
`a378918827d43e44257a3169125dd5320a7f9681`; la pull request #1043 è aperta e
non integrata. Poiché `origin/main` è avanzato oltre la base del candidato, il
branch è stato allineato con un merge non distruttivo di `origin/main`
(`c9cb3c344fa6cfcd9d395cc5871b2c977ddf66b2`), che non si può considerare di
soli metadati: cambia 165 percorsi. Sul risultato del merge
(`8be92501f0a7c1fb5d43e2f9da2f2ca6b26a5c31`, locale) il gate delle teste
correnti rifiuta `OCOR-DEV-0075` con `TWO_SUCCESSORS`.

Fatti misurati sul risultato del merge:

- Due record correnti di `OCOR-DEV-0075` nominano lo stesso predecessore
  `OCOR-DEV-0075-requalified-rem0082-5364b354be5d` in `supersedes`:
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0073.json`
  (`OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7`, `created_at`
  `2026-12-16T18:29:28Z`, su `origin/main`) e
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json`
  (`OCOR-DEV-0075-requalified-rem0074-2688f0320a08`, `created_at`
  `2026-12-15T08:56:06Z`, sul candidato). Il record del candidato è stato
  scritto quando la testa corrente era quella del 2026-12-15, prima che il
  merge di `OCOR-DEV-REM-0073` su `main` aggiungesse il record del 16 dicembre.
- Su `origin/main` il numero di task con una biforcazione è zero; sul
  risultato del merge è uno (`OCOR-DEV-0075`), quindi il conteggio aumenta
  rispetto a `origin/main`, come vieta la regola delle riqualifiche.
- `select_most_recent` di `scripts/validate_evidence_input_drift.py`, applicata
  ai record del task sul branch di codice, seleziona
  `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7`, il più recente per
  `created_at`.
- La riconciliazione
  `reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0075.json`
  dichiara `remaining_head` `OCOR-DEV-0075-requalified-fuseki-20261121-dd0467f18816`
  e `supersedes` con la sola `OCOR-DEV-0075-archive-requalified-c3357b439cd1`;
  non nomina né il record di `main` del 16 dicembre né quello del candidato.
- Conseguenze nel gate del candidato: `ocor-runtime/tools/evidence_manifest.py
  validate --task OCOR-DEV-0004 --non-skipped --manifest
  reports/evidence/G0/MANIFEST.json` esce con stato 1 e
  `FAIL: OCOR-DEV-0004: current evidence selection rejected: TWO_SUCCESSORS`
  (il codice è globale all'acquisizione, non del solo task nominato); cinque
  casi di `reports/tests/test_evidence_manifest_regression_class.py`
  falliscono di conseguenza, fra cui i quattro
  `test_repository_walk_reaches_the_latest_non_regression_record[...]`; il
  gate della deriva degli input riporta
  `{"task_id": "OCOR-DEV-0075", "reason": "TWO_SUCCESSORS"}`.
- Il record sigillato di `OCOR-DEV-REM-0074` cita
  `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json` in
  `requalification.record` e in `evidence_paths_precheck.paths[10]`; la voce
  corrispondente di `reports/evidence/G2/MANIFEST.json` ne fissa lo sha256
  `04575127c5d66205dca344e62b82f140fdd21125adf7cbd5d47b90d71ec3e2f8`.
- Il file di riconciliazione non è citato da alcun record di evidenza o di
  assurance, e non è nella voce del registro delle evidenze sigillate.
  `scripts/validate_ocor_development_plan.py` però non ammette la sua modifica:
  il percorso non è fra quelli autorizzati del suo elenco.

## Opzioni

1. **Aggiornare la riconciliazione.** Nel solo
   `reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0075.json`
   portare `remaining_head` a `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7`
   (cioè ciò che `select_most_recent` seleziona sul branch di codice) e
   aggiungere `OCOR-DEV-0075-requalified-rem0074-2688f0320a08` all'elenco
   `supersedes`, che già contiene `OCOR-DEV-0075-archive-requalified-c3357b439cd1`,
   lasciando invariati `selection_proof` e `reconciles`. Aggiungere quel solo
   percorso all'elenco autorizzato di `scripts/validate_ocor_development_plan.py`
   e fare assestare `reports/planning/OCOR_PLAN_RUN_STATE.json` e
   `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` eseguendo il validatore.
   Nessun record di evidenza cambia; la prova della scelta è la lettura di
   `select_most_recent`. Dopo la correzione il gate delle teste correnti e
   quello della deriva tornano `PASS` e la campagna può partire.
2. **Rigenerare il record del candidato.** Riscrivere
   `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json` perché
   `supersedes` (e il campo `previous_record`) nominino
   `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7`, aggiornare la voce del
   manifest con il nuovo sha256 e il record dell'unità con gli hash degli input
   nuovi, e rigenerare il record dell'unità dopo la campagna. La riconciliazione
   resta invariata. Il record del 16 dicembre di `main` non è più un secondo
   successore. Costo: cambia un file citato dal record sigillato dell'unità e
   una voce esistente del manifest.
3. **Ritirare il record del candidato.** Togliere
   `OCOR-DEV-0075.requalified-rem0074.json` e il suo log dal branch e dal
   manifest e rigenerare il record dell'unità senza quel percorso. La
   biforcazione sparisce perché resta il solo record di `main`. Costo: si
   perde la registrazione della regressione di `OCOR-DEV-0075` eseguita da
   questa unità, che resta solo nella storia del branch.

## Raccomandazione

L'opzione 1. Non tocca alcun record sigillato né alcuna voce esistente di un
manifest, ed è il meccanismo che il contratto di `OCOR-DEV-REM-0068` prevede:
dopo una riconciliazione sufficiente la sola testa corrente è quella
dichiarata. L'opzione 2 modifica un file citato dal record sigillato e
richiede la rigenerazione di una voce di manifest; l'opzione 3 riduce
l'evidenza dell'unità.

## Impatto

- Fino alla decisione, l'integrazione di `OCOR-DEV-REM-0074` (pull request
  #1043) resta ferma: il candidato allineato non supera il gate e non si
  pubblica.
- Le altre unità non dipendono da questa richiesta e proseguono.
- `inputs/`, i record sigillati, i manifest esistenti, i limiti, i timeout, le
  soglie e i gate non cambiano. Claim invariati.
