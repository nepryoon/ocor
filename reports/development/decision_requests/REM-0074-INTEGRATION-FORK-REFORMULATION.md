# REM-0074-INTEGRATION-FORK-REFORMULATION

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`

Implementatore di questa pubblicazione: OpenCode, modello
`opencode-go/subq-savant-1.4-free`, fornitore Subquadratic.

Livello: normativo. Riguarda la selezione della testa corrente di un task di
evidenza completato quando la base di integrazione contiene, per lo stesso
task, una riqualifica successiva a quella del candidato, e i dati di
riconciliazione che la governano. Sostituisce, con identificativo diverso, la
richiesta `REM-0074-INTEGRATION-FORK`, chiusa il 2026-12-17 senza opzione
adottata perché fra le opzioni mancava la soluzione completa. Unità
`OCOR-DEV-REM-0074` (adozione del pacchetto di Claude Fable 5.2), in
allineamento su `origin/main` prima della nuova campagna. Claim invariati:
`E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC `NO-GO`,
Production `NO-GO`.

## Contesto

`OCOR-DEV-REM-0074` ha ricevuto `GO_FOR_EVIDENCE_SEAL` sul commit
`a378918827d43e44257a3169125dd5320a7f9681`; la pull request #1043 è aperta e
non integrata. `origin/main` è avanzato e contiene ora, per `OCOR-DEV-0075`,
una riqualifica successiva a quella scritta dal candidato:

- `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0073.json`,
  `record_id` `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7` (riga 475),
  `created_at` `2026-12-16T18:29:28.220694+00:00` (riga 80), su `origin/main`;
- `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json`,
  `record_id` `OCOR-DEV-0075-requalified-rem0074-2688f0320a08` (riga 476),
  `created_at` `2026-12-15T08:56:06.506729+00:00` (riga 80), sul candidato.

Entrambi nominano in `supersedes` lo stesso predecessore
`OCOR-DEV-0075-requalified-rem0082-5364b354be5d` (righe 461 e 462).

## Misure eseguite

Le misure sono state eseguite sul repository il 2026-12-17. Sono un punto di
partenza verificabile, non una prova di conformità.

- **Fusione locale.** In una worktree staccata su `a3789188`, comando
   `git merge origin/main` con `origin/main` `34a59a185b54c0d3ee5b89adba41d95ad14bd2b7`:
   un solo conflitto, `CONFLICT (content): Merge conflict in
   reports/planning/OCOR_PLAN_RUN_STATE.json`; gli altri file si fondono
   automaticamente, fra cui `reports/evidence/G2/MANIFEST.json`,
   `reports/tests/test_kind_teardown_observation.py` e
   `scripts/validate_ocor_development_plan.py`. Il conflitto è stato risolto
   prendendo il contenuto di `origin/main` (i digest del piano si ricalcolano
   comunque con il validatore del piano). Risultato della fusione,
   `ae18c6f429b32e15e48d9ab03ed772656267f136`: 165 file cambiati rispetto al
   candidato.
- **Gate delle teste correnti.** Comando
   `ocor-runtime/.venv/bin/python scripts/validate_current_evidence_head.py --root .`
   sulla fusione: uscita 1, `status` `FAIL`, finding
   `{"code": "TWO_SUCCESSORS", "entry": "E1", "task_id": "OCOR-DEV-0075"}`,
   `validated_heads` vuoto.
- **Gate della deriva degli input.** Comando
   `ocor-runtime/.venv/bin/python scripts/validate_evidence_input_drift.py --root .`
   sulla stessa fusione: uscita 1, `status` `FAIL`, finding
   `{"path": null, "reason": "TWO_SUCCESSORS", "task_id": "OCOR-DEV-0075"}`.
- **Percorso di riconciliazione già ammesso.** Il file
   `reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0075.json`
   è già fra i percorsi autorizzati di
   `scripts/validate_ocor_development_plan.py`, riga 2341.
- **Cambio di `remaining_head` senza `selection_proof`.**
   `remaining_head` (riga 15) portato a
   `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7` e `selection_proof`
   (riga 16) tolto: gate delle teste correnti `FAIL` con
   `MULTIPLE_HEADS`, `RECONCILIATION_ABSENT` e `TWO_SUCCESSORS`.
- **Aggiunta del solo record del candidato a `supersedes`** (riga 28),
   lasciando invariato il resto: gate delle teste correnti `PASS`, con
   `OCOR-DEV-0075` selezionato su
   `OCOR-DEV-0075-requalified-rem0073-7cde79b7b1c7`; gate della deriva
   `FAIL` con `input hash mismatch` su
   `reports/tests/test_kind_teardown_observation.py` per `OCOR-DEV-0075`,
   sha256 registrato `0f368e458d342dd782c22cd4ade01a09b6e592de4660c09b207878b3f78e20b2`,
   sha256 all'HEAD `4b96f5da00e667e4a5495e219417b6e98146280c54ef75a6508df0d91c670753`.
   È il file che entrambe le parti hanno cambiato.
- **Opzione 1 come proposta dalla richiesta precedente**
   (`remaining_head` cambiato, record del candidato in `supersedes`,
   `selection_proof` invariato): gate delle teste correnti `FAIL` con
   `RECONCILIATION_UNLISTED`, perché `selection_proof.selected_identity`
   (riga 23) nomina ancora la testa precedente.
- **La stessa variante con `selection_proof.selected_identity` e
   `selected_path` rigenerati sulla testa selezionata**: gate delle teste
   correnti `PASS`; gate della deriva `FAIL` con lo stesso finding del punto 6.
- **Manifest.** `reports/evidence/G2/MANIFEST.json`, righe 1999–2000, fissa
   per `OCOR-DEV-0075.requalified-rem0074.json` lo sha256
   `04575127c5d66205dca344e62b82f140fdd21125adf7cbd5d47b90d71ec3e2f8`.

La causa comune: la riconciliazione non conosce la testa di `main` del
16 dicembre né il record del candidato, e il record selezionato su `main`
fissa `reports/tests/test_kind_teardown_observation.py` a una versione che la
fusione cambia. Aggiornare la sola riconciliazione toglie la biforcazione ma
non la deriva dell'input.

## Opzioni

1. **Regola generale per ogni integrazione con una riqualifica successiva sulla base, con riqualificazione sull'HEAD allineato.** È la soluzione completa. Contratto:
   - nel branch del candidato, la riconciliazione del task si aggiorna con la lista del contratto di `OCOR-DEV-REM-0068`: `remaining_head` diventa la testa che `select_most_recent` seleziona su `origin/main` al momento della fusione; `supersedes` elenca i record superati, compreso quello del candidato; `selection_proof` si rigenera sulla testa scelta. Nessun record di evidenza sigillato e nessuna voce esistente di manifest si riscrive.
   - la fusione di `origin/main` nel candidato conserva le modifiche di entrambe le parti: nessun file si riporta alla versione di una parte sola.
   - dopo la fusione, la regressione del task si riesegue sull'HEAD allineato e produce un record di riqualifica nuovo, con gli input misurati a quell'HEAD, che nomina in `supersedes` la testa selezionata su `origin/main`. Al manifest si aggiunge solo la voce nuova.
   - prima della campagna, i gate delle teste correnti e della deriva degli input sono verdi sull'HEAD finale; campagna e verifica si eseguono su quell'HEAD.
   - la regola vale per questa unità e per le successive senza una richiesta per ciascuna, finché non cambiano sigilli, voci di manifest, gate o validatori.

   Criteri di accettazione:

   | Proprietà | Controllo | Atteso |
   | --- | --- | --- |
   | Una sola testa corrente per task | `validate_current_evidence_head.py --root .` | `PASS`, nessun `TWO_SUCCESSORS` |
   | Nessuna deriva degli input | `validate_evidence_input_drift.py --root .` | `PASS`, nessun finding |
   | Nessuna voce di manifest esistente riscritta | `git diff origin/main -- reports/evidence/G2/MANIFEST.json` | solo righe aggiunte |
   | Nessun record sigillato modificato | `git diff origin/main --name-only -- reports/evidence`, poi esclusi i percorsi `requalified-rem0074` | vuoto |

   Esempio dal produttore al consumatore: il produttore (l'unità `OCOR-DEV-REM-0074`) scrive nel branch la riconciliazione aggiornata e il record di riqualifica nuovo; il consumatore (`evidence_manifest.py validate` e i due gate) seleziona il record nuovo, non trova biforcazioni né hash difformi, e la campagna parte.

   Costo stimato: 2 iterazioni (1 per riconciliazione, fusione e record; 1 per gate, campagna e verifica).

2. **Sola riconciliazione con prova rigenerata, deriva accettata come nota.** Aggiornare `remaining_head`, `supersedes` e `selection_proof` come nel punto 8, integrare senza record nuovo e registrare il finding di deriva su `reports/tests/test_kind_teardown_observation.py` come nota accettata. Conseguenza: il gate della deriva resta `FAIL` sull'HEAD della fusione, quindi la campagna non può partire finché un validatore non accetta la nota; il difetto alla radice resta.

3. **Rigenerare il record del candidato sull'HEAD allineato.** Riscrivere `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json` perché `supersedes` e `previous_record` nominino la testa di `main`, aggiornare la voce esistente del manifest (riga 1999) e il record dell'unità. Conseguenza: cambia un file citato dal record sigillato dell'unità e una voce esistente di manifest.

4. **Ritirare il record del candidato.** Togliere `OCOR-DEV-0075.requalified-rem0074.json` e il suo log dal branch e dal manifest e rigenerare il record dell'unità. Conseguenza: si perde la registrazione della regressione eseguita da questa unità, che resta solo nella storia del branch.

5. **Nessun cambiamento.** La pull request #1043 resta aperta e `OCOR-DEV-REM-0074` resta bloccata. Conseguenza: nessuna delle due unità progredisce.

## Raccomandazione

L'opzione 1. È l'unica che rende verdi entrambi i gate sull'HEAD finale senza riscrivere record sigillati o voci esistenti di manifest, elimina la causa (biforcazione e input non aggiornato) e vale per le integrazioni successive senza una richiesta nuova per ciascuna. L'opzione 2 lascia la deriva aperta; la 3 tocca un file citato da un record sigillato e una voce di manifest; la 4 riduce l'evidenza.

## Impatto

- Fino alla decisione, l'integrazione di `OCOR-DEV-REM-0074` (pull request #1043) resta ferma e il candidato allineato non si pubblica.
- Le altre unità non dipendono da questa richiesta e proseguono.
- `inputs/`, i record sigillati, i manifest esistenti, i limiti, i timeout, le soglie e i gate non cambiano. Claim invariati.
