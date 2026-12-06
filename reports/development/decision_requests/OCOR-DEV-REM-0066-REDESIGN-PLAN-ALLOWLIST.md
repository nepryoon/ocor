# OCOR-DEV-REM-0066-REDESIGN-PLAN-ALLOWLIST

Stato: `DECIDED_BY_PO`.
Disposition: opzione 1 di `OCOR-DEV-REM-0066-REDESIGN-PLAN-ALLOWLIST (2026-12-06)`, decisa per conto del PO, modello `claude-fable-5-2`, effort max. Il file pubblicato a `89e70ea65226bf9be9138c114e304288a745f689` resta il testo delle opzioni, sha256 `6a6a5aa938f55bcef5d401ec3bfebe4ce395d1c05ff15ab4cf8f253eba8ffcff`, salvo questa riga di stato. Questo commit registra la decisione. Il commit C1 `63ec8cdbb195dd3be38639ff612351f787aa829f`, parent `26687027284feae836224016f50b81fdf7c33438`, ammette i dieci percorsi sul branch `governed/ocor-dev-rem-0066-state-only-ci`. Il testo delle opzioni non cambia. Questo branch non si integra. Claim invariati.

Livello: operativo. Un solo quesito. La soluzione completa è l'opzione 1. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non si indebolisce il controllo `authorized planning-only diff`. Non si modifica `scripts/validate_ocor_development_plan.py` in questa pubblicazione. Non si apre una pull request di questa richiesta. Non si scrive `prereview_request.json` né `verify_request.json`. Non si avvia la campagna. Non si imposta `pre_campaign_gate`.

Questa richiesta è nuova. Non riapre `OCOR-DEV-REM-0066-PLAN-ALLOWLIST`, già decisa da `REM-0066-AMMISSIONE-SCAN (2026-12-05)` con l'opzione 1, limitata a tre script. Non riapre `OCOR-DEV-REM-0066-CYCLE6-ARTEFACT-ALLOWLIST`: l'opzione 1 è già applicata e i quattro artefatti di quel deposito non sono nel fallimento di questa richiesta. Non riusa `OCOR-DEV-REM-0063-CI-PART-WALL-PLAN-ALLOWLIST (2026-12-04)`, chiusa senza opzione adottata. Il punto 4 di `REM-0066-AMMISSIONE-SCAN (2026-12-05)` dice che, se un passo successivo fallisce per una causa che quella decisione non copre, non si allarga la modifica: ci si ferma e si apre una sola richiesta. Il punto 2 di `OCOR-DEV-REM-0066-REDESIGN (2026-12-06)` dice la stessa cosa quando l'attuazione dell'opzione 2 deve andare oltre il testo adottato. Questa è quella richiesta. L'opzione 2 già adottata resta com'è e non si riscrive. Il punto 2 di `MIGLIORIE-AUTOMATICHE-PERIMETRO (2026-11-09)` vieta a una miglioria automatica di cambiare script: l'allowlist vive in `scripts/validate_ocor_development_plan.py`, quindi questa pubblicazione non la estende.

Head di `origin/main` alla pubblicazione: `f23c835f4a00537c0ff0bc8ef31d7cdc339c07ae`.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un revisore né un verifier.

## Contesto e perimetro

Il branch dell'unità è `governed/ocor-dev-rem-0066-state-only-ci`. Il `qualifying_commit` del manifesto `reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json` è `65cdb6e3e085645609c669c5b3780321fde28ec3`, `cycle_id` `redesign-1`. `cell_scan` e `path_scan` citano quell'head. `review`, `roles_scan`, `pre_campaign_gate`, `full_campaign` e `distinct_check` sono null. Il README del record dice che `pre_campaign_gate` è `null` oppure `{head}`. Un gate che non è passato resta null.

La fetta autorizzata era solo il gate pre-campagna su quel qualifying commit, con `pre_campaign_gate.head` uguale a quel commit e con il commit di citazione discendente in avanti. I tre gate sotto sono eseguiti su checkout staccati. Base `08962c3c7eaa353f76bd452d8aecaa25a962878f`. `origin/main` letto dai gate: `f23c835f4a00537c0ff0bc8ef31d7cdc339c07ae`. I workflow di `.github/workflows` su questi head sono gli stessi di `a8b771970d9ab82a484d0d43b302389728777fcc`. I raw non entrano nell'albero: un blob nuovo sarebbe un altro percorso non autorizzato. I file di piano riscritti dal validatore sono stati salvati fuori dal repository e il worktree staccato non è stato committato.

Gate sul qualifying commit `65cdb6e3e085645609c669c5b3780321fde28ec3`, parent `a63c462c0d7a15294033bc3f96c178805dcdd583`, avvio `2026-12-06T06:05:36Z`. Esito `FAIL` al passo `mypy`, exit 1, durata del passo 4,632 s, durata dei passi 5,809 s, un passo fallito, sette passi registrati. I sei passi precedenti sono `PASS`. Errori: `scripts/rem0066_current_cycle.py:50` argomento 3 di `_scan` è `Any | None` e atteso `str`; riga 52, argomento 2 di `_roles` è `Any | None` e atteso `str`. Due errori in un file, 164 file controllati. Raw `gates.json` sha256 `ff5434cc66a32218513579801b0bbaf9040a4db70273683d4a6f2609c9ccac7f`, percorso `/home/luca/.ocor-codex/rem-0066/pregate-65cdb6e3e085/gates.json`. Quel commit non si emenda.

Commit in avanti `4080a730efda7083e32ab08dc79757dcfd668a0e`, parent `4c381223d1efb221c569cc44e3415dc0ac610c11`, non emendato. Cambia solo il tipo di ritorno di `_is_commit` in `TypeGuard[str]`. Il comportamento di runtime degli scanner non cambia. Il gate su questo head, avvio `2026-12-06T06:08:28Z`, ha `mypy` `PASS` e fallisce `drift-validator-tests`, exit 1, durata del passo 10,601 s, durata dei passi 25,030 s. L'asserzione `test_deposit_index_and_drift_are_green` legge 45 blob e il pin ancora dice 39. Raw sha256 `1acf275d7bea64b13b429a7b802d4c2f3cdd186783ca749115839b02a4519bfd`.

Commit in avanti `26687027284feae836224016f50b81fdf7c33438`, parent `4080a730efda7083e32ab08dc79757dcfd668a0e`, non emendato. Cambia solo due numeri di `test_deposit_index_and_drift_are_green`: il conteggio dei blob da 39 a 45 e la somma delle dimensioni da 168382 a 196990. Il controllo che il nome di ogni blob sia lo sha256 dei byte resta. L'asserzione che il validatore di drift esca `PASS` resta. `scripts/validate_evidence_input_drift.py --root .` su questo head esce 0. I sei blob aggiunti dopo `a8b771970d9ab82a484d0d43b302389728777fcc` sono i quattro artefatti già ammessi del repair cycle 6 e i due blob delle scansioni redesign-1. Il gate su questo head, avvio `2026-12-06T06:10:52Z`, ha 18 passi `PASS` e fallisce `plan`, exit 1, durata del passo 0,148 s, durata dei passi 27,285 s. Raw sha256 `d61f797bcce4a73888086a82f03b4b87f1e4b5d8f9ab8d43d9c3a45badb6fefa`.

Sul checkout staccato di `26687027284feae836224016f50b81fdf7c33438` il comando `scripts/validate_ocor_development_plan.py --base-ref 08962c3c7eaa353f76bd452d8aecaa25a962878f --authorized-extension` esce 1. Stdout: `{"verdict": "FAIL", "counts": {"PASS": 36, "NOT_EXECUTED": 2, "FAIL": 1}, "tasks": 84, "requirements": 285, "waves": 29, "critical_days": 161}`. Una seconda esecuzione lascia i due file di piano identici alla prima ed esce ancora 1. `OCOR_PLAN_RUN_STATE.json` sha256 `8b52273dab24b21d0053d54e956cf3634a87d43a99752db86d2bf8dede862976`. `OCOR_PLANNING_VALIDATION_REPORT.md` sha256 `22135042b07e211deafdb326ac8a4e969e054c447bb03fac6b8aecf2fad0ad1d`. Non è l'assestamento che alla seconda esecuzione diventa `PASS`. L'unico controllo `FAIL` è `authorized planning-only diff`. I percorsi non autorizzati sono esattamente:

- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/README.md`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/6423327b76b8325fc7333c2c4178849bb70b69e0c64438d4f8b92e01ca7e99d1.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/f1201c3e3942263d94062b50a92460a9fa8e6c4ae6e7401844aa171197250310.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`
- `reports/tests/test_rem0066_current_cycle_manifest.py`
- `scripts/rem0066_current_cycle.py`
- `scripts/rem0066_cycle_projection.py`
- `scripts/rem0066_legacy_scan_cell.py`
- `scripts/rem0066_legacy_scan_path.py`
- `scripts/rem0066_legacy_scan_roles.py`

Nessuno di questi dieci percorsi è in `extension_paths`. I quattro artefatti del repair cycle 6 già ammessi non sono in questo elenco. `OCOR-DEV-REM-0066.json` non è in questo elenco. `reports/tests/test_evidence_input_drift.py` non è in questo elenco.

Il qualifying commit `65cdb6e3e085645609c669c5b3780321fde28ec3` fallisce `mypy` e non contiene il `TypeGuard` né il pin 45/196990. Il discendente `26687027284feae836224016f50b81fdf7c33438` contiene quelle due correzioni e fallisce il piano. Il contratto esige `pre_campaign_gate.head` uguale al `qualifying_commit`, e `scanned_head` delle scansioni uguale al `qualifying_commit`. Registrare `{head}` su uno di questi due commit descriverebbe un gate che non è passato. `pre_campaign_gate` resta null. Il manifesto non è stato sostituito in questa fetta.

Inventario letto sull'albero di `26687027284feae836224016f50b81fdf7c33438`, con `discover_records` e `select_most_recent`, e con i 75 task di `completed_evidence_tasks` dello stato su `f23c835f4a00537c0ff0bc8ef31d7cdc339c07ae`. Task indicizzati: 83. Per ciascuno dei 75 il selettore restituisce un record. Errori: 0. Mancanti: 0. In quei 75 record la chiave `scripts/validate_ocor_development_plan.py` non ha mai come valore un digest esadecimale di 64 caratteri. Pin: 0.

`repair_cycle` 6 resta chiuso da `REM-0066-RITORNO-AL-PROGETTO (2026-12-05)`. Non si apre un `repair_cycle` 7. Non si avvia `OCOR-DEV-REM-0060`. Non si mergiano le pull request #722, #860 e #861. Il push di `60509de132db03f1302466b3322d57e4e9d0f520` resta fermo.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

Il percorso di questo file non è in `extension_paths`. Questa pubblicazione non modifica il validatore e non apre una pull request.

## Quesito

Come si ottiene un `qualifying_commit` sul quale il gate pre-campagna passi, compreso `authorized planning-only diff`, con `pre_campaign_gate.head` e `scanned_head` uguali a quel commit, senza indebolire il controllo, senza ammettere altri percorsi oltre a quelli nominati qui, senza emendare i commit già pubblicati e senza togliere dal branch i file che l'opzione 2 di `OCOR-DEV-REM-0066-REDESIGN (2026-12-06)` richiede?

## Opzioni

1. **Ammettere i dieci percorsi, rilegare il qualifying commit e rifare le due scansioni.** Soluzione completa del quesito. Non si attua in questa pubblicazione. Non riscrive l'opzione 2 già adottata. Non alza soglie, timeout o tetti. Non aggiunge skip. Non toglie test. Non indebolisce il controllo: ogni percorso fuori da quelli nominati qui resta non autorizzato. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni.

Prima del commit di allowlist si rilegge l'inventario come in questa richiesta. La misura di questa pubblicazione è 75 record selezionati, 83 task indicizzati, 0 mancanti, 0 errori e 0 pin. Se la rilettura non è così, ci si ferma e si apre una sola richiesta nuova. Non si riqualifica `OCOR-DEV-0005`, `OCOR-DEV-0050` né `OCOR-DEV-0082` dentro questa opzione.

Sul branch `governed/ocor-dev-rem-0066-state-only-ci`, parent `26687027284feae836224016f50b81fdf7c33438`, un commit C1 in avanti, senza rebase, reset, force-push e senza merge di `origin/main`. Nel solo `scripts/validate_ocor_development_plan.py`, dentro `extension_paths`, si aggiungono esattamente questi dieci percorsi e nient'altro:

- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/README.md`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/6423327b76b8325fc7333c2c4178849bb70b69e0c64438d4f8b92e01ca7e99d1.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/f1201c3e3942263d94062b50a92460a9fa8e6c4ae6e7401844aa171197250310.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`
- `reports/tests/test_rem0066_current_cycle_manifest.py`
- `scripts/rem0066_current_cycle.py`
- `scripts/rem0066_cycle_projection.py`
- `scripts/rem0066_legacy_scan_cell.py`
- `scripts/rem0066_legacy_scan_path.py`
- `scripts/rem0066_legacy_scan_roles.py`

Nessun altro elemento dell'allowlist, nessun controllo, nessuna soglia e nessun test del validatore cambia. I due file `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` si assestano eseguendo il validatore, mai scrivendo gli hash a mano. Il criterio è la seconda esecuzione: exit 0, verdetto `PASS`, 37 `PASS`, 2 `NOT_EXECUTED`, nessun percorso non autorizzato. La terza esecuzione lascia i due file di piano identici byte per byte. Se la seconda esecuzione non è così, ci si ferma e si apre una sola richiesta nuova. Non si emendano `65cdb6e3e085645609c669c5b3780321fde28ec3`, `a63c462c0d7a15294033bc3f96c178805dcdd583`, `1b91a3429b037cec00c45fcead5bf898306454c8`, `4c381223d1efb221c569cc44e3415dc0ac610c11`, `4080a730efda7083e32ab08dc79757dcfd668a0e` e `26687027284feae836224016f50b81fdf7c33438`.

L'iterazione successiva a C1, e non questa pubblicazione, rilega il ciclo. Sostituisce `current_cycle.json`: `qualifying_commit` diventa C1, `cycle_id` resta `redesign-1`, i sette passi tornano null, e il manifesto precedente, con le scansioni di `65cdb6e3e085645609c669c5b3780321fde28ec3`, è accodato in `history`. Riesegue solo le scansioni di cella e di inventario sul checkout staccato di C1. Il commit di citazione è un discendente di C1: deposita i due blob nuovi, il cui nome è lo sha256 dei byte e il cui `scanned_head` è C1, sostituisce il manifesto e accoda il manifesto con i sette passi null. Nello stesso commit di citazione, dentro `extension_paths`, aggiunge esattamente i due percorsi dei blob nuovi e nient'altro, poi riassesta i due file di piano con lo stesso criterio della seconda e della terza esecuzione. Se l'insieme non autorizzato, prima di quell'aggiunta, non è esattamente quei due blob, ci si ferma e si apre una sola richiesta nuova. In quella iterazione non si esegue il gate, la revisione, la scansione dei ruoli, la campagna, il controllo distinto, e non si scrive `prereview_request.json` né `verify_request.json`.

L'iterazione dopo la citazione delle due scansioni esegue solo il gate pre-campagna sul checkout staccato di C1. Se il gate è `PASS`, il commit di citazione successivo imposta `pre_campaign_gate` a `{head: C1}` e accoda il manifesto precedente. Non aggiunge un blob di raw: il campo del contratto è solo `{head}`. Lo sha256 di `gates.json` si registra nello state sync. Se il gate non è `PASS`, `pre_campaign_gate` resta null e si apre una sola richiesta nuova. La revisione preventiva resta l'iterazione successiva a una citazione di gate `PASS`, e non parte nella stessa iterazione del gate. Claim invariati.

2. **Fermarsi senza ammettere i dieci percorsi e senza rilegare il qualifying commit.** Non si attua in questa pubblicazione. Il branch resta `26687027284feae836224016f50b81fdf7c33438`. `qualifying_commit` resta `65cdb6e3e085645609c669c5b3780321fde28ec3`. `pre_campaign_gate` resta null. Il controllo `authorized planning-only diff` resta `FAIL` sul discendente e `mypy` resta `FAIL` sul qualifying commit. Non si scrive la revisione preventiva e non si avvia la campagna. La causa resta. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

3. **Togliere i dieci percorsi con un commit nuovo, senza emendarli.** Non si attua in questa pubblicazione. Un commit successivo cancellerebbe i dieci file e le citazioni che li nominano. I commit già pubblicati non si emendano. Il controllo potrebbe passare perché i percorsi non sarebbero più nel diff, ma README, manifesto, test, scanner e blob richiesti dall'opzione 2 non resterebbero nel branch. La causa che l'opzione 2 chiude resta. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

## Raccomandazione

Adottare l'opzione 1. È la sola che produce un qualifying commit sul quale il gate può passare, con `head` e `scanned_head` uguali a quel commit, senza indebolire il controllo e senza togliere i file dell'opzione 2. L'opzione 2 lascia il `FAIL`. L'opzione 3 toglie il record che l'opzione 2 richiede. Non si raccomanda l'opzione 1 perché è la più breve: è la sola che chiude il quesito. L'opzione 1 è completa senza risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Chi pubblica questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: `OCOR-DEV-REM-0066` sul branch `governed/ocor-dev-rem-0066-state-only-ci` all'HEAD `26687027284feae836224016f50b81fdf7c33438`. Finché è aperta non si imposta `pre_campaign_gate`, non si scrive `prereview_request.json`, non si avvia la campagna, non si apre la pull request del candidato, non si scrive `verify_request.json` e non si apre un `repair_cycle` 7. Non si avvia `OCOR-DEV-REM-0060`. Non si mergiano le pull request #722, #860 e #861. Il push di `60509de132db03f1302466b3322d57e4e9d0f520` resta fermo. I sette finding del verdetto `OCOR-DEV-REM-0066-066eb294c8c5-4` restano aperti. `vf004_schema_conformance` resta `NOT_CORRECTED`. Claim invariati.
