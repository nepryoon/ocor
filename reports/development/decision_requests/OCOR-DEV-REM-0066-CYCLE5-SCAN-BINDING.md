# OCOR-DEV-REM-0066-CYCLE5-SCAN-BINDING

Stato: `OPEN_PO_DECISION_REQUIRED`.

Livello: normativo. Un quesito. La soluzione completa realizza per intero la prova di A1 ed elimina la causa. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non si torna indietro sui commit di B1 già presenti sul candidato.

Decisione che impone la fermata. `OCOR-DEV-REM-0066-CYCLE4-VERDICT-NO-GO (2026-12-03)` adotta A1 e B1 della richiesta omonima, commit `da72868e47dd961abc1637939300e5b4e8719bee`, file `reports/development/decision_requests/OCOR-DEV-REM-0066-CYCLE4-VERDICT-NO-GO.md`, sha256 `5a1c4cb63da71922c9bf0fdb6e64ba87c16e033233cfc9170ac5e0374e883854`. Il punto 2 di quella decisione dice di fermarsi e di aprire una richiesta quando l'attuazione deve andare oltre il testo adottato. Questa è quella richiesta. B1 è già applicata e non è un quesito qui. A1, per la sola prova che esegue le tre scansioni, non è applicata: il testo non dice come eseguirle su un checkout che non è il worktree fisso, e il job che esegue l'intero modulo non ha quei programmi.

B1 applicata, non da questa pubblicazione. Branch `governed/ocor-dev-rem-0066-state-only-ci`. Rosso `a6afd65ca9122fe79f6e50cdf5127d38de249c5c`, parent `2efbe2bbe1ce6d4598c22f58e49edd9586792fda`: i controcasi falliscono con `('list', [])`. Verde `0eb87bb9e3af7d3c143b5e7f6a7317019b94e53f`: `assurance_tree_control_failures` chiama `document_control_failures` sulla radice oggetto, `negation_failures_in_value` sulla radice array o stringa, e aggiunge `root type` su numero, booleano e null. Il diff dei due commit è solo `reports/tests/test_evidence_input_drift.py`. `scripts/validate_evidence_input_drift.py` non ha `isinstance(document, dict)` e non è modificato. `test_hex_name_that_is_not_content_sha256_fails` resta. Il caso oggetto alle righe precedenti del modulo resta. Nessun test è tolto, saltato o indebolito. Claim invariati.

A1 non applicata oltre quei commit. Non esiste il commit S. Non è aperta la pull request del candidato. Non è scritta una richiesta di verifica. Non è avviata la campagna. Non sono riscritti `61611896af6078982070b10cef5338ad26aee8d8` né `2efbe2bbe1ce6d4598c22f58e49edd9586792fda`.

## Contesto e perimetro

Programmi misurati, fuori dal repository, byte letti il 2026-12-03. `scan_cell.py` sha256 `24f088fb720a18a01a51fcd8c147efc3a9d37ffb8ed09399f925d928b4469100`, 3327 byte, riga 11 `ROOT` assoluto sul worktree `rem-0066`, e `PY` ricavato da quel `ROOT`. `scan_path.py` sha256 `0df82e6692e57cfb5bccc625ca4ff797d1e4ea44e53cbab21700dd4d52f2b832`, 3006 byte, stesso `ROOT`, e cinque percorsi di sorgente fissi nel codice. `scan_roles.py` sha256 `3dc3bd6943a77cd67679f56acd333049d0dff1d2a611d166f85f062ef2e71453`, 4272 byte, `RECORD` assoluto sullo stesso worktree, e lettura di `Path.home() / ".ocor-codex/prereviews" / request_id`. Nessuno dei tre accetta il checkout come argomento. Nessuno è un file di questo repository.

Il job `type-and-lint-gate` di `.github/workflows/ocor-tooling-bootstrap.yml` esegue `pytest -q reports/tests/test_evidence_input_drift.py` su `ubuntu-24.04`, checkout `fetch-depth: 0`. Quel runner non contiene i tre programmi. Una prova nello stesso modulo che li apre fallisce il job. Uno skip nello stesso modulo indebolisce il gate. Il testo adottato di A1 non autorizza a modificare i tre programmi, ad aggiungere uno skip, né a cambiare il workflow.

La campagna a quattro corsie da 5826 test e il controllo distinto da 410 test non raccolgono questo modulo. I loro selettori non si toccano. `PART_LIMIT_SECONDS` 2700, `PART_REBALANCE_SECONDS` 1800, la PR #722, il commit `7b0b90ee79bdae51b22365faca2a54159502a44f` e `scripts/run_local_lane_campaign.py` non si toccano.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore e non apre una pull request.

Head di `origin/main` alla pubblicazione: `509b1050a77e12e4ebd3ce3888b702b004a55bbe`.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un verifier. Non aggiunge altri commit sul branch del candidato oltre i due già citati. Non si avvia `OCOR-DEV-REM-0060`. I task già sospesi restano sospesi.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Quesito A

Come si esegue, in `reports/tests/test_evidence_input_drift.py`, la prova descritta da A1 — repository Git temporaneo, commit S, tre scansioni di celle, inventario e ruoli su un checkout di S prima di ogni campagna, byte degli stdout depositati, fallimento se il commit successivo cambia `scanned_head` o il numero di righe o di celle rispetto a `git show` di S, se uno stdout depositato non ha l'hash citato, o se la citazione sta dentro S — dato che i tre programmi misurati fissano un checkout assoluto fuori dal repository e il job `type-and-lint-gate` esegue l'intero modulo su un runner che non ha quei programmi?

### Opzioni del quesito A

A1. **Mettere nel repository tre scansioni con il checkout come argomento, e farle eseguire dalla prova.** Soluzione completa del quesito A. Non si attua in questa pubblicazione. Questa opzione non chiede di modificare alcuna decisione vigente oltre quanto A1 e B1 già adottate cambiano. Non alza soglie, timeout o tetti. Non aggiunge skip. Non toglie test. Non modifica i tre programmi fuori dal repository: i loro sha256 restano quelli misurati sopra.

Che cosa cambia, quando l'opzione è adottata. Si aggiungono solo `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py` e `scripts/rem0066_scan_roles.py`, più la prova in `reports/tests/test_evidence_input_drift.py`. Ogni script parte dai byte misurati del programma omonimo. Le sole differenze sono queste. `--root` è obbligatorio ed è il checkout: `ROOT` e `RECORD` si calcolano da quello, non da un percorso assoluto fisso. `scan_cell` lancia la raccolta pytest con `sys.executable`, non con un virtualenv sotto il checkout. `scan_roles` riceve `--outcome` obbligatorio e legge quel file; non legge la home directory. Controlli, chiavi del rapporto, frasi di errore e stato `PASS`/`FAIL` restano quelli dei byte misurati. Non si cancella un controllo.

La prova è rossa prima di questi script e del controllo che legge il commit successivo, verde dopo. Costruisce un commit S in un repository Git temporaneo. S contiene la tabella che si scandisce e non contiene la citazione nuova. Esegue i tre script del repository su un checkout di S, prima di ogni campagna, e deposita i byte degli stdout. Un commit successivo, diverso da S, registra `scanned_head` uguale a S per celle, inventario e ruoli, gli sha256 di quegli stdout e il numero di righe di `self_check.table` letto con `git show` di S. La prova fallisce se quel commit cambia `scanned_head` o il numero di righe o di celle rispetto a `git show` di S, se uno stdout depositato non ha l'hash citato, o se la citazione sta dentro S. Sul branch, il commit S reale viene dopo questa prova verde e contiene questi script. Le scansioni reali prima della campagna usano questi tre script con `--root` uguale al checkout di S. Le citazioni storiche dentro `61611896af6078982070b10cef5338ad26aee8d8` e `2efbe2bbe1ce6d4598c22f58e49edd9586792fda` restano. I commit di B1 restano e precedono S. Il job `type-and-lint-gate` esegue il modulo senza un percorso fuori dal repository. I selettori da 5826 e da 410 test non cambiano. Non si apre la pull request del candidato in questa opzione prima del `GO_FOR_EVIDENCE_SEAL` già previsto. Non si scrive la richiesta di verifica in questa opzione: resta il passo successivo alla campagna, non avviato dall'implementatore.

Criteri di accettazione: la prova è rossa prima e verde dopo; `git show` di S mostra la tabella e non la citazione nuova; i tre `scanned_head` del commit successivo sono S; gli sha256 degli stdout coincidono con i byte depositati; il numero di righe citato è quello di `git show` di S; i tre programmi fuori dal repository restano ai sha256 misurati; il job che esegue l'intero modulo è verde senza skip; i commit `61611896af6078982070b10cef5338ad26aee8d8`, `2efbe2bbe1ce6d4598c22f58e49edd9586792fda`, `a6afd65ca9122fe79f6e50cdf5127d38de249c5c` e `0eb87bb9e3af7d3c143b5e7f6a7317019b94e53f` restano; claim invariati. Costo stimato: i tre script, la prova rossa e verde, poi il commit S, il gate e la richiesta di revisione preventiva, poi la campagna, il controllo distinto e il commit di evidenza, come già stima A1. Non è la stima più breve. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, cambiamenti degli strumenti della postazione, né modifiche della configurazione del ciclo o dei file di istruzione. Claim invariati.

A2. **Non aggiungere la prova.** Non si attua in questa pubblicazione. Il candidato resta a `0eb87bb9e3af7d3c143b5e7f6a7317019b94e53f`. VF-001 resta non corretto. La causa resta. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

A3. **Chiamare i programmi fuori dal repository e saltare la prova se il percorso manca.** Non si attua in questa pubblicazione. Aggiunge uno skip nel modulo che `type-and-lint-gate` esegue per intero. Indebolisce il gate. Sul runner la prova non gira, quindi non lega le scansioni a S. VF-001 resta non provato. È ciò che questa opzione lascia incompleto. Claim invariati.

A4. **Modificare i tre programmi fuori dal repository perché accettino un checkout.** Non si attua in questa pubblicazione. Richiede di cambiare strumenti della postazione. Il punto 4 di `DECISIONI-ASTRA-FABLE (2026-11-28)` non adotta un'opzione che lo richiede. Il runner non ha comunque quei file, quindi il job resta rosso se la prova li apre. È ciò che questa opzione lascia incompleto. Claim invariati.

## Raccomandazione

Adottare A1. Non perché è la più breve: è la sola che esegue le tre scansioni su un checkout di S nel repository temporaneo, deposita gli stdout, mantiene i tre fallimenti descritti da A1 e lascia verde il job che esegue l'intero modulo, senza skip e senza modificare i programmi fuori dal repository. A2 lascia VF-001 aperto. A3 indebolisce il gate e non esegue la prova sul runner. A4 non è ammissibile e lascia il job rosso. Chi pubblica questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta, per la sola prova di A1 e per i passi che A1 mette dopo quella prova: il commit S, il gate pre-campagna, la richiesta di revisione preventiva, la campagna e la richiesta di verifica. B1 resta applicata ai commit citati. Non si avvia `OCOR-DEV-REM-0060`. Non si tocca la PR #722. I task già sospesi restano sospesi. Questa pubblicazione non modifica `reports/tests/test_evidence_input_drift.py`.
