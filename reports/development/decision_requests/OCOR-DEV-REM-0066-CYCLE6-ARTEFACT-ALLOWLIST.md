# OCOR-DEV-REM-0066-CYCLE6-ARTEFACT-ALLOWLIST

Stato: `DECIDED_BY_PO`.
Disposition: `OCOR-DEV-REM-0066-CYCLE6-ARTEFACT-ALLOWLIST (2026-12-05) — decisione del PO, su delega completa`. Decisa per conto del PO, modello gpt-6.2-astra, effort ultra. Opzione 1 adottata. Il file pubblicato a `417c21561d3970dec7d72c131444cfdafeb8d476` resta sha256 `1d99b713c98a8a8ce2d86137c1d709c37bf91f95ff30f7fb4ddae9cf98c1ecac`. Il commit di allowlist è `0425b40e57761b2af562f2da1ef9d44fa559009e`, parent `9fcddede2706a05eac6b7a27024ae148bf7a451f`, push fast-forward su `governed/ocor-dev-rem-0066-state-only-ci`. I commit `7e93b29cd8afc05aea95c0a0912b0bed5134a67d`, `331bfdb3d9a754dd7f838b0a82ec9c4610589023`, `066eb294c8c500d84f29ee178c27eb85dca18910`, `f692b73b3800037367b21a89973d58328c1b3d1b`, `a8b771970d9ab82a484d0d43b302389728777fcc`, `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0` e `9fcddede2706a05eac6b7a27024ae148bf7a451f` non si emendano. La prossima iterazione scrive la revisione preventiva sull'HEAD di codice S `a8b771970d9ab82a484d0d43b302389728777fcc` e non avvia la campagna. Questo branch non si integra. Claim invariati.

Livello: operativo. Un solo quesito. La soluzione completa è l'opzione 1. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non si indebolisce il controllo `authorized planning-only diff`. Non si modifica `scripts/validate_ocor_development_plan.py` in questa pubblicazione. Non si apre una pull request di questa richiesta. Non si scrive `prereview_request.json` né `verify_request.json`. Non si avvia la campagna.

Questa richiesta è nuova. Non riapre `OCOR-DEV-REM-0066-PLAN-ALLOWLIST`, già decisa da `REM-0066-AMMISSIONE-SCAN (2026-12-05)` con l'opzione 1, limitata a tre script. Non riusa e non riapre `OCOR-DEV-REM-0063-CI-PART-WALL-PLAN-ALLOWLIST (2026-12-04)`, chiusa senza opzione adottata. Il punto 4 di `REM-0066-AMMISSIONE-SCAN (2026-12-05)` dice che, se un passo successivo fallisce per una causa che quella decisione non copre, non si allarga la modifica: ci si ferma e si apre una sola richiesta. Questa è quella richiesta. L'opzione A1 di `OCOR-DEV-REM-0066-CYCLE5-VERDICT-NO-GO (2026-12-05)` resta com'è e non si riscrive.

Head di `origin/main` alla pubblicazione: `e532570fc3b827887c3fb00d4888d01113182666`.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un revisore né un verifier.

## Contesto e perimetro

Il branch dell'unità è `governed/ocor-dev-rem-0066-state-only-ci`. Il commit S è `a8b771970d9ab82a484d0d43b302389728777fcc`, parent `f692b73b3800037367b21a89973d58328c1b3d1b`, albero identico al parent. La citazione delle tre scansioni è `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0`. Il deposito del raw del gate è `9fcddede2706a05eac6b7a27024ae148bf7a451f`, parent `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0`, push fast-forward. Questi commit non si emendano.

`PRE-CAMPAIGN-GATE (2026-10-26)` sul checkout staccato di S, avvio `2026-12-05T17:18:35Z`. Base `08962c3c7eaa353f76bd452d8aecaa25a962878f`. `origin/main` letto dal gate: `e532570fc3b827887c3fb00d4888d01113182666`. Esito `PASS`, 56 passi `PASS`, 0 passi falliti, durata 511,187 s, exit del runner 0. `state-only-ci-path` è `PASS`, exit 0, durata 396,763 s, `ci_route` `full`, e non è fra i non eseguiti. Il change set di S include `scripts/run_state_only_ci_path.py`. I non eseguiti sono `mandatory-gates`, `integration-postgresql`, `qualifying-campaign-shards`, `fuseki-actions-cache`, `conditional-0049-aggregator`, `auto-merge`, `stack-provisioning` e `actions-cache-and-artifacts`. Il raw depositato ha sha256 `dc78bad9e3a38cd32a1ad173f72689f7cbe04fda64e469e413c62e10e3198833` e il nome del file è quello sha256. Un tentativo precedente sullo stesso checkout è uscito 1 su `state-only-ci-path` per un file non tracciato rimasto nel worktree: quel raw non è il deposito.

Sul commit `9fcddede2706a05eac6b7a27024ae148bf7a451f` il comando `scripts/validate_ocor_development_plan.py --base-ref 08962c3c7eaa353f76bd452d8aecaa25a962878f --authorized-extension` esce 1. Verdetto `FAIL`, conteggio 36 `PASS`, 2 `NOT_EXECUTED`, 1 `FAIL`. La seconda e la terza esecuzione restano così e lasciano i due file di piano identici fra loro: non è l'assestamento che alla seconda esecuzione diventa `PASS`. L'unico controllo `FAIL` è `authorized planning-only diff`. I percorsi non autorizzati sono esattamente:

- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/9686e512f44d42e5b9e642855e985d5f96b76c266835188a742971d1868016e0.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/dc78bad9e3a38cd32a1ad173f72689f7cbe04fda64e469e413c62e10e3198833.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/ecc4290dc3fc03a254b7162bbf5b0245834df3bfa27d1125de002d6afc7744c8.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/f564c7aba0519601bee9e2a82b8c1e3e12999221ce238c8e332798fd75bf3ecc.json`

I primi tre sono gli stdout delle scansioni già in `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0`. Il quarto è il raw del gate in `9fcddede2706a05eac6b7a27024ae148bf7a451f`. I file di piano riscritti dal comando fallito sono stati ripristinati e non sono in quel commit. Sul checkout di S, dentro il gate, lo stesso controllo è `PASS`: i quattro file non sono nell'albero di S.

Sullo stesso albero del deposito, prima del commit: `scripts/validate_evidence_input_drift.py --root .` esce 0; `scripts/validate_ocor_change_scope.py` con base `08962c3c7eaa353f76bd452d8aecaa25a962878f` esce 0 con 112 percorsi; `scripts/validate_language_policy.py` esce 0; `scripts/validate_current_evidence_head.py --root .` esce 0; `scripts/validate_rccad.py --base-ref 08962c3c7eaa353f76bd452d8aecaa25a962878f` esce 0.

Inventario letto sull'albero del deposito, con `discover_records` e `select_most_recent`, e con i 75 task di `completed_evidence_tasks` dello stato su `e532570fc3b827887c3fb00d4888d01113182666`. Task indicizzati: 83. Per ciascuno dei 75 il selettore restituisce un record. Errori: 0. Mancanti: 0. In quei 75 record la chiave `scripts/validate_ocor_development_plan.py` non ha mai come valore un digest esadecimale di 64 caratteri. Pin: 0.

`REM-0066-AMMISSIONE-SCAN (2026-12-05)` ammette solo `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py` e `scripts/rem0066_scan_roles.py`. Non ammette questi quattro artefatti. Questa pubblicazione non aggiunge voci all'allowlist.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore e non apre una pull request.

## Quesito

Come si fa passare `authorized planning-only diff` sul discendente `9fcddede2706a05eac6b7a27024ae148bf7a451f`, che contiene i quattro artefatti il cui nome è lo sha256 dei byte, senza indebolire il controllo, senza ammettere altri percorsi, senza emendare i commit già pubblicati e senza disfare il deposito che l'opzione A1 di `OCOR-DEV-REM-0066-CYCLE5-VERDICT-NO-GO (2026-12-05)` richiede?

## Opzioni

1. **Ammettere esattamente i quattro artefatti e assestare i due file di piano.** Soluzione completa del quesito. Non si attua in questa pubblicazione. Non riscrive l'opzione A1 già adottata. Non alza soglie, timeout o tetti. Non aggiunge skip. Non toglie test. Non indebolisce il controllo: ogni percorso fuori dai quattro resta non autorizzato.

Prima del commit si rilegge l'inventario come in questa richiesta. La misura di questa pubblicazione è 75 record selezionati, 83 task indicizzati, 0 mancanti, 0 errori e 0 pin. Se la rilettura non è così, ci si ferma e si apre una sola richiesta nuova. Non si riqualifica `OCOR-DEV-0005`, `OCOR-DEV-0050` né `OCOR-DEV-0082` dentro questa opzione.

Sul branch `governed/ocor-dev-rem-0066-state-only-ci`, parent `9fcddede2706a05eac6b7a27024ae148bf7a451f`, un commit in avanti, senza rebase, reset, force-push e senza merge di `origin/main`. Nel solo `scripts/validate_ocor_development_plan.py`, dentro `extension_paths`, si aggiungono esattamente questi quattro percorsi e nient'altro:

- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/9686e512f44d42e5b9e642855e985d5f96b76c266835188a742971d1868016e0.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/dc78bad9e3a38cd32a1ad173f72689f7cbe04fda64e469e413c62e10e3198833.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/ecc4290dc3fc03a254b7162bbf5b0245834df3bfa27d1125de002d6afc7744c8.json`
- `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/f564c7aba0519601bee9e2a82b8c1e3e12999221ce238c8e332798fd75bf3ecc.json`

Nessun altro elemento dell'allowlist, nessun controllo, nessuna soglia e nessun test del validatore cambia. I due file `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` si assestano eseguendo il validatore, mai scrivendo gli hash a mano. Il criterio è la seconda esecuzione: exit 0, verdetto `PASS`, 37 `PASS`, 2 `NOT_EXECUTED`, nessun percorso non autorizzato. La terza esecuzione lascia i due file di piano identici byte per byte. Se la seconda esecuzione non è così, ci si ferma e si apre una sola richiesta nuova. Non si emendano `7e93b29cd8afc05aea95c0a0912b0bed5134a67d`, `331bfdb3d9a754dd7f838b0a82ec9c4610589023`, `066eb294c8c500d84f29ee178c27eb85dca18910`, `f692b73b3800037367b21a89973d58328c1b3d1b`, `a8b771970d9ab82a484d0d43b302389728777fcc`, `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0` e `9fcddede2706a05eac6b7a27024ae148bf7a451f`.

Dopo quel commit, l'iterazione successiva scrive `prereview_request.json` sull'HEAD di codice S `a8b771970d9ab82a484d0d43b302389728777fcc`, non su `9fcddede2706a05eac6b7a27024ae148bf7a451f` e non su `331bfdb3d9a754dd7f838b0a82ec9c4610589023`, e non avvia la campagna nella stessa iterazione. L'implementatore non avvia il revisore. Claim invariati.

2. **Fermarsi senza ammettere i quattro percorsi.** Non si attua in questa pubblicazione. Il branch resta `9fcddede2706a05eac6b7a27024ae148bf7a451f`. Il controllo `authorized planning-only diff` resta `FAIL`. Non si scrive la revisione preventiva e non si avvia la campagna. La causa resta. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

3. **Togliere i quattro artefatti con un commit nuovo, senza emendarli.** Non si attua in questa pubblicazione. Un commit successivo cancellerebbe i quattro file e le citazioni che li nominano. I commit già pubblicati non si emendano. Il controllo potrebbe passare perché i percorsi non sarebbero più nel diff, ma il deposito richiesto dall'opzione A1 non resterebbe nel branch. La causa che A1 chiude resta. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

## Raccomandazione

Adottare l'opzione 1. È la sola che fa passare il controllo sul deposito già richiesto, senza indebolirlo e senza altri percorsi. L'opzione 2 lascia il `FAIL`. L'opzione 3 toglie i raw che A1 chiede di depositare. Non si raccomanda l'opzione 1 perché è la più breve: è la sola che chiude il quesito. Chi pubblica questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: `OCOR-DEV-REM-0066` sul branch `governed/ocor-dev-rem-0066-state-only-ci` all'HEAD `9fcddede2706a05eac6b7a27024ae148bf7a451f`. Finché è aperta non si scrive `prereview_request.json`, non si avvia la campagna, non si apre la pull request del candidato, non si scrive `verify_request.json` e non si apre un `repair_cycle` 7. Non si avvia `OCOR-DEV-REM-0060`. Non si mergiano le pull request #722, #860 e #861. Il push di `60509de132db03f1302466b3322d57e4e9d0f520` resta fermo. I sette finding del verdetto `OCOR-DEV-REM-0066-066eb294c8c5-4` restano aperti. `vf004_schema_conformance` resta `NOT_CORRECTED`. Claim invariati.
