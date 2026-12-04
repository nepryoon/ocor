# OCOR-DEV-REM-0063-CI-PART-WALL-PLAN-ALLOWLIST

Stato: `CLOSED_WITHOUT_ADOPTED_OPTION`.
Disposition: accantonata: nessuna opzione ammissibile. Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`. Nessuna opzione di questa richiesta è autorizzata e nessuna è applicata. Il file pubblicato a `7a1d9061fa1264bb8962c25444a4b693ae85871c` resta sha256 `dec800033dd42a448673602676a6b07efb4a53ba7ae7c98fda328eb4cb34b73c`. Il lavoro che dipende da questa richiesta resta fermo. Il branch `governed/ocor-dev-rem-0063-ci-part-wall` resta non pushato a `60509de132db03f1302466b3322d57e4e9d0f520`. Non si attua nessuna opzione. Non si riapre la questione senza un'opzione nuova e ammissibile, assente dalle richieste precedenti. Claim invariati. Questo branch non si integra.

Livello: operativo. Un solo quesito. La soluzione completa è l'opzione 1. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non si alza alcun tetto. Non si indebolisce il controllo `authorized planning-only diff`. Non si pusha `governed/ocor-dev-rem-0063-ci-part-wall`. Non si apre una pull request di questa richiesta.

Decisione già applicata e non rifatta: `OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2 (2026-12-03)`, A1 e B1, branch `governed/decision-request-ocor-dev-rem-0063-ci-part-wall-reformulation-2`, commit `67b1c57a0ca95c07940a2cc950bff8bf60a6ba5c`, file `reports/development/decision_requests/OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2.md`, sha256 `025d9188434beb1f189fdfe2e39ae0e211958a2f867cbcc3ccbacd9da774f835`. A1 dice: «Si tocca soltanto l'albero dei test di `OCOR-DEV-REM-0063` sotto `ocor-runtime/tests/tasks/`.» A1 dice anche che, se al momento dell'adozione un percorso toccato è un input di evidenza, oppure l'inventario non è più i tre task dello script di campagna, oppure compare `OCOR-DEV-0049` o `OCOR-DEV-0050`, ci si ferma e si apre una sola richiesta nuova. Questa pubblicazione è quella richiesta. A1 e B1 non si rifanno e non si disfano.

Head di `origin/main` alla pubblicazione: `19f6ed484e76bd33a45916ec280fc3f05f38dfe2`.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un verifier.

## Contesto e perimetro

`PRE-CAMPAIGN-GATE (2026-10-26)` è stato eseguito sull'HEAD `60509de132db03f1302466b3322d57e4e9d0f520`, parent `938e4e32cd4a6e1b41d3b6e7746f98ac8c6ac041`, branch `governed/ocor-dev-rem-0063-ci-part-wall`, base `19f6ed484e76bd33a45916ec280fc3f05f38dfe2`. Avvio `2026-12-04T01:38:49Z`. `gates.json` sha256 `53b64a2a94cf1eed6d0cba737684ff17bc667a939c1389a6ee4669d43ac69661`. 46 passi eseguiti, durata 89,237 s. Esito `FAIL`. Due passi `FAIL`: `a1-ceilings` e `plan`. Il branch non è stato pushato. La suite dei 53597 casi non è stata avviata. `prereview_request.json` e `verify_request.json` non sono stati scritti.

Passi `NOT_EXECUTED`, con il motivo del gate: `auto-merge`, `mandatory-gates`, `reject-missing-parts`, `integration-postgresql`, `qualifying-campaign-shards`, `fuseki-actions-cache`, `stack-provisioning`, `actions-cache-and-artifacts`. Lo smontaggio assente è `PASS`. Lo stack non è stato provisionato da questo gate.

Il passo `plan` è il fallimento di prodotto. Comando sul worktree dell'HEAD: `scripts/validate_ocor_development_plan.py --authorized-extension --base-ref 19f6ed484e76bd33a45916ec280fc3f05f38dfe2`. Verdetto `{"verdict": "FAIL", "counts": {"PASS": 36, "NOT_EXECUTED": 2, "FAIL": 1}, "tasks": 84, "requirements": 285, "waves": 29, "critical_days": 161}`. L'unico controllo `FAIL` è `authorized planning-only diff`. I percorsi non autorizzati sono esattamente:

- `ocor-runtime/tests/tasks/rem0063_helpers.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_2.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_3.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py`

Sull'HEAD `60509de132db03f1302466b3322d57e4e9d0f520` l'allowlist contiene già `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063.py` e non contiene i quattro percorsi. Il file `test_ocor_dev_rem_0063.py` esiste ancora accanto ai quattro file nuovi. `origin/main` `19f6ed484e76bd33a45916ec280fc3f05f38dfe2` ha un altro blob del validatore, `7e327b7e89126252c6b5d4b78f977d9d9e4edd15`, sha256 `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d`, e quella copia non contiene la riga `test_ocor_dev_rem_0063.py`. Il blob del validatore sull'HEAD del gate è `e288a7f7074a1fb383fa8017d01c9efe3d13ab14`, sha256 `ce62ce4ef0556d33a13c4bca48459d3e5b38d4b7ec493c4341ba1325c9b6865a`. Il fallimento non dipende dal fatto che `origin/main` sia più nuovo: i quattro percorsi sono nuovi sul branch e assenti dall'allowlist di quello stesso HEAD.

Il passo `a1-ceilings` è un fallimento dell'harness, non del prodotto. L'harness ha confrontato lo sha256 dei byte del file `scripts/run_qualifying_campaign.py` (`14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c`) con il blob git `41078d6862a56b02dfcefcddadec75f167f273d7`. Il blob git di quel path sull'HEAD è ancora `41078d6862a56b02dfcefcddadec75f167f273d7`. Nel sorgente, `PART_LIMIT_SECONDS` è `2700`, `PART_REBALANCE_SECONDS` è `1800`, `DEFAULT_TEST_WEIGHT` è `0.1`, `INDEPENDENT_MODULES` è `frozenset({"tests/tasks/test_ocor_dev_0049.py"})`. I workflow `ocor-delivery-activation.yml`, `ocor-rccad.yml` e `ocor-validation-closure.yml` contengono `--shard-count 6`. Questa richiesta non modifica lo script di campagna e non tratta `a1-ceilings` come difetto del candidato.

`scripts/validate_evidence_input_drift.py` sull'HEAD del gate è `PASS`: 75 task in `completed_evidence_tasks`, 627 input, 0 drift. I task il cui record più recente elenca il validatore non sono in quei 75, quindi il drift verde non dice che i pin coincidono con il file.

Inventario letto sull'HEAD `60509de132db03f1302466b3322d57e4e9d0f520` con `discover_records` e `select_most_recent`. 87 task indicizzati. 11 record più recenti elencano `scripts/validate_ocor_development_plan.py` fra gli `inputs`. Nessuno dei pin è `ce62ce4ef0556d33a13c4bca48459d3e5b38d4b7ec493c4341ba1325c9b6865a`. `OCOR-DEV-0049` e `OCOR-DEV-0050` non sono fra gli 11. Ogni record ha un fratello `.log`.

- `OCOR-DEV-REM-0018`, `PASS`, `reports/evidence/G2/OCOR-DEV-REM-0018.requalified-rem0063-ci-argv.json`, record `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80`, pin `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d`, creato `2026-12-03T07:50:30Z`.
- `OCOR-DEV-REM-0022`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0022.requalified-fuseki-20261121.json`, record `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816`, pin `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827`, creato `2026-11-21T07:44:26Z`.
- `OCOR-DEV-REM-0023`, `PASS`, `reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0063-ci-argv.json`, record `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80`, pin `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d`, creato `2026-12-03T07:50:30Z`.
- `OCOR-DEV-REM-0036`, `SEALED`, `reports/evidence/G5/OCOR-DEV-REM-0036.requalified-rem0059.json`, record `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7`, pin `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b`, creato `2026-11-09T19:26:08Z`.
- `OCOR-DEV-REM-0037`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12d.json`, record `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80`, pin `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806`, creato `2026-11-20T15:31:35.850347Z`.
- `OCOR-DEV-REM-0038`, `PASS`, `reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0063-ci-argv.json`, record `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80`, pin `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d`, creato `2026-12-03T07:50:30Z`.
- `OCOR-DEV-REM-0047`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12d.json`, record `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80`, pin `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806`, creato `2026-11-20T15:31:43.447431Z`.
- `OCOR-DEV-REM-0053`, `SEALED`, `reports/evidence/G4/OCOR-DEV-REM-0053.requalified-rem0054.json`, record `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c`, pin `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1`, creato `2026-11-06T22:15:56Z`.
- `OCOR-DEV-REM-0056`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12d.json`, record `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80`, pin `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806`, creato `2026-11-20T15:31:44.920872Z`.
- `OCOR-DEV-REM-0062`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12d.json`, record `OCOR-DEV-REM-0062-requalified-rem0063-cycle12d-049a64961b80`, pin `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806`, creato `2026-11-20T15:31:45.583884Z`.
- `OCOR-DEV-REM-0064`, `SEALED`, `reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12d.json`, record `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80`, pin `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806`, creato `2026-11-20T15:31:50.649386Z`.

Lo stesso selettore su `origin/main` `19f6ed484e76bd33a45916ec280fc3f05f38dfe2` indicizza 83 task e trova 7 record. Il validatore di quel commit è `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d`. I tre `PASS` `OCOR-DEV-REM-0018`, `OCOR-DEV-REM-0023` e `OCOR-DEV-REM-0038` fissano quel hash. `OCOR-DEV-REM-0022` è `SEALED` con pin `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827`. `OCOR-DEV-REM-0036` è `SEALED` con pin `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b`. `OCOR-DEV-REM-0037` è `SEALED` sul file `OCOR-DEV-REM-0037.requalified-rem0056.json`, record `OCOR-DEV-REM-0037-requalified-rem0056-de79d986d7f3`, pin `3c0fb2aaff43a3a71916d286e59b1c3b17597cef0ed1edfde714b034fa3ba4b5`. `OCOR-DEV-REM-0053` è `SEALED` con pin `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1`. L'attuazione non usa questo elenco di 7 al posto degli 11 dell'HEAD `60509de`. I due alberi non hanno lo stesso validatore.

I record `SEALED` non si riscrivono. Lo script di campagna non è fra i file del fallimento di piano. Il suo blob resta `41078d6862a56b02dfcefcddadec75f167f273d7`. I tre record il cui input è quello script non ricevono un record nuovo da questa richiesta.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore e non apre una pull request.

## Quesito

Come si ammettono, nel controllo `authorized planning-only diff` eseguito sull'HEAD `60509de132db03f1302466b3322d57e4e9d0f520`, i quattro percorsi non autorizzati, così che il passo `plan` passi, senza disfare la divisione in moduli di A1, senza alzare `PART_LIMIT_SECONDS` 2700 né `PART_REBALANCE_SECONDS` 1800, e senza lasciare il validatore come input di evidenza fuori dal perimetro che questa richiesta enumera?

### Opzioni

1. **Ammettere esattamente i quattro percorsi e riqualificare, in sola regressione, gli undici record dell'HEAD.** Soluzione completa del quesito. Non si attua in questa pubblicazione. Questa opzione chiede di modificare soltanto due frasi di A1 di `OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2 (2026-12-03)`. La prima è «Si tocca soltanto l'albero dei test di `OCOR-DEV-REM-0063` sotto `ocor-runtime/tests/tasks/`.»: oltre a quell'albero, l'attuazione può toccare soltanto il delta di allowlist descritto qui e il settle dei due file di piano prodotto dal validatore. La seconda è la frase di stop per cui un percorso toccato che sia input di evidenza, un inventario diverso dai tre task dello script di campagna, o la comparsa di `OCOR-DEV-0049` o `OCOR-DEV-0050`, impone una richiesta nuova: questa richiesta è quello stop, e l'eccezione autorizzata è solo l'inventario degli undici task letto su `60509de132db03f1302466b3322d57e4e9d0f520` insieme al delta enumerato. Ogni altra frase di A1 e di B1 resta. Non si chiede di modificare `REM-0017-CI-CAMPAIGN-DURATION (2026-10-09)`, `REM-0017-CI-0049-REMAINDER-CAP (2026-10-10)`, `QUALIFICATION-CAMPAIGN-INFRA-RERUN (2026-10-12)` né `CI-0048-REAL-BACKEND (2026-10-05)`. Non si alzano i tetti. Non si aggiungono moduli a `INDEPENDENT_MODULES`. Non si toglie un test, non si cambia un'asserzione, non si marca uno skip e non si allenta un gate. Il controllo `authorized planning-only diff` resta fail-closed: ogni percorso fuori dall'elenco di questa opzione resta non autorizzato.

Che cosa cambia, quando l'opzione è adottata. Sul branch `governed/ocor-dev-rem-0063-ci-part-wall`, a partire da `60509de132db03f1302466b3322d57e4e9d0f520`, senza rebase, reset, force-push e senza merge di `origin/main`. Prima si rilegge l'inventario con lo stesso selettore. Se non è esattamente gli undici record e gli undici `record_id` elencati sopra, ci si ferma e si apre una sola richiesta nuova. Non si applica un inventario diverso. Non si riqualifica `OCOR-DEV-0049` né `OCOR-DEV-0050`: non sono fra gli undici. Se la rilettura li mostra, ci si ferma e si apre una sola richiesta nuova.

Nel solo `scripts/validate_ocor_development_plan.py`, dentro `extension_paths`, accanto alla riga già presente `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063.py`, si aggiungono esattamente questi quattro percorsi:

- `ocor-runtime/tests/tasks/rem0063_helpers.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_2.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_3.py`
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py`

Nello stesso insieme si aggiungono esattamente i ventidue percorsi dei record nuovi, e nient'altro: per ciascuno degli undici task, `reports/evidence/<stesso G>/<task>.requalified-rem0063-plan-allowlist.json` e il `.log` fratello. Non si aggiunge un `.trace`. Non si cambia nessun altro elemento dell'allowlist, nessun controllo, nessuna soglia, nessun test del validatore.

Due commit, senza che il secondo cambi il validatore. Il primo contiene il validatore già con i ventisei percorsi nuovi e il settle di `reports/planning/OCOR_PLAN_RUN_STATE.json` e di `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` ottenuto eseguendo il validatore, non editando gli hash a mano. Il secondo contiene solo i ventidue file di record. Ogni record fissa lo sha256 del validatore di quel secondo commit, che è identico al primo. I byte dei record `SEALED` restano identici. Ogni record nuovo ha `supersedes` uguale al `record_id` elencato sopra, `requalification_kind` di sola regressione, e `full_campaign.executed` false. Non è una campagna qualificante nuova.

Comandi di regressione, gli stessi percorsi di test già registrati, directory di lavoro la radice del branch. Per `OCOR-DEV-REM-0018`, `OCOR-DEV-REM-0022`, `OCOR-DEV-REM-0023` e `OCOR-DEV-REM-0038` si rieseguono i quattro comandi del record, con il nome del task nel pytest:

- `ocor-runtime/.venv/bin/python scripts/bootstrap_development_environment.py --execute --timeout 600`
- `ocor-runtime/.venv/bin/python scripts/verify_external_services.py --manifest-only`
- `ocor-runtime/.venv/bin/python scripts/verify_external_services.py --execute --typed`
- `ocor-runtime/.venv/bin/python -m pytest -p no:cacheprovider -q -rfEs --tb=line ocor-runtime/tests/tasks/test_ocor_dev_rem_00NN.py` dove `00NN` è `0018`, `0022`, `0023` o `0038`.

Per `OCOR-DEV-REM-0037` e `OCOR-DEV-REM-0056`: `ocor-runtime/.venv/bin/python -m pytest -p no:cacheprovider -q -rfEs --tb=line reports/tests/test_local_lane_campaign.py`.

Per `OCOR-DEV-REM-0047`: `ocor-runtime/.venv/bin/python -m pytest -p no:cacheprovider -q -rfEs --tb=line ocor-runtime/tests/tasks/test_ocor_dev_rem_0047.py`.

Per `OCOR-DEV-REM-0062`: `ocor-runtime/.venv/bin/python -m pytest -p no:cacheprovider -q -rfEs --tb=line reports/tests/test_check_execution_commit_inputs.py reports/tests/test_validate_post_poc_plan.py`.

Per `OCOR-DEV-REM-0064`: `ocor-runtime/.venv/bin/python -m pytest -p no:cacheprovider -q -rfEs --tb=line ocor-runtime/tests/tasks/test_ocor_dev_0005.py ocor-runtime/tests/tasks/test_ocor_dev_0050.py ocor-runtime/tests/tasks/test_ocor_dev_0082.py`.

Per `OCOR-DEV-REM-0036` si riesegue solo il comando etichettato `regression`: gli stessi tre moduli `test_ocor_dev_0005.py`, `test_ocor_dev_0050.py` e `test_ocor_dev_0082.py`, con `-p no:cacheprovider -q -rfEs --tb=short`. Per `OCOR-DEV-REM-0053` si riesegue solo il comando etichettato `regression`: gli stessi cinque moduli `test_ocor_dev_0005.py`, `test_ocor_dev_0009.py`, `test_ocor_dev_0014.py`, `test_ocor_dev_0050.py` e `test_ocor_dev_0082.py`, con gli stessi flag. In entrambi, `--junitxml` punta a una directory nuova di questa esecuzione e non sostituisce il file storico. Non si rieseguono `four-lane-full`, `full`, le iniezioni di fault né i comandi `qualify-*` di quei due record. Eseguire `test_ocor_dev_0050.py` dentro questi due comandi già registrati non crea un record di `OCOR-DEV-0050` e non crea un record di `OCOR-DEV-0049`.

Se un comando di questo elenco fallisce per un'asserzione, la causa si corregge solo dentro i file che questa opzione autorizza già. Se la correzione chiede un altro percorso, ci si ferma e si apre una sola richiesta nuova. Non si toglie un caso per far passare il comando.

Dopo i due commit si esegue un `PRE-CAMPAIGN-GATE` nuovo sull'HEAD nuovo, leggendo i workflow di quell'HEAD. Il gate di `60509de132db03f1302466b3322d57e4e9d0f520` non si riusa. `60509de132db03f1302466b3322d57e4e9d0f520` non si pusha. L'HEAD nuovo non si pusha finché il passo `plan` di quel gate nuovo è `PASS`. La suite dei 53597 casi non fa parte di questo gate. Lo script di campagna resta il blob `41078d6862a56b02dfcefcddadec75f167f273d7`.

Criteri di accettazione: il validatore con `--authorized-extension` esce 0 sull'HEAD nuovo e l'elenco non autorizzato è vuoto; i quattro percorsi e i ventidue percorsi dei record sono nell'allowlist e ogni altro percorso nuovo resta non autorizzato; i tetti 2700 e 1800 e `INDEPENDENT_MODULES` sono invariati; il blob dello script di campagna è invariato; i record `SEALED` sono byte-identici; i record nuovi supersedono gli undici `record_id` e fissano lo sha256 del validatore dello stesso HEAD; `OCOR-DEV-0049` e `OCOR-DEV-0050` non hanno un record nuovo; il drift dei 75 task completati resta `PASS`; i claim restano invariati. Costo stimato: un delta di allowlist, il settle dei due file di piano, undici riqualifiche di sola regressione di cui quattro includono il bootstrap locale già registrato, e un gate nuovo. Più iterazioni. Non è la stima più breve. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, cambiamenti degli strumenti della postazione, né modifiche della configurazione del ciclo o dei file di istruzione. Le due frasi di A1 cambiano solo nella decisione che adotta questa opzione. Claim invariati.

2. **Lasciare l'allowlist invariata.** Non si attua in questa pubblicazione. Questa opzione non chiede di modificare alcuna decisione vigente. Non alza i tetti. Non indebolisce test, limiti, timeout, soglie, gate o il controllo `authorized planning-only diff`. Il passo `plan` resta `FAIL`. Il branch `governed/ocor-dev-rem-0063-ci-part-wall` resta non pushato. È ciò che questa opzione lascia incompleto: i quattro percorsi restano non autorizzati e la causa del fallimento resta. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

3. **Rimettere i quattro moduli dentro `test_ocor_dev_rem_0063.py`.** Non si attua in questa pubblicazione. Questa opzione chiede di modificare la divisione in moduli di A1, così che i quattro percorsi non esistano più e l'unica unità torni a essere `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063.py`, già presente nell'allowlist dell'HEAD. Ripristina il modulo da 53597 nodi e il muro di parte che A1 ha diviso. È ciò che questa opzione lascia incompleto: il peso non torna sotto 1800 s. Non alza i tetti. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

## Raccomandazione

Adottare l'opzione 1. È la soluzione che fa passare il controllo di piano sull'HEAD della divisione già applicata e chiude l'input di evidenza con supersessione, senza disfare A1 e senza rendere autorizzato alcun percorso fuori dall'elenco. La raccomandazione non dipende dalla brevità. L'opzione 2 è più breve e non indebolisce nulla, ma lascia i quattro percorsi non autorizzati. L'opzione 3 chiede di disfare la divisione e ripristina il muro di 5359,7 s. L'opzione 1 non è la più breve: il costo è il delta enumerato, le undici regressioni e un gate nuovo.

Se l'opzione adottata non copre un punto di questo quesito, vale la regola vigente per le decision request.

## Task bloccati

Questa richiesta blocca il push di `governed/ocor-dev-rem-0063-ci-part-wall` a `60509de132db03f1302466b3322d57e4e9d0f520` e blocca ogni push di un discendente di quell'HEAD finché il passo `plan` non è `PASS` su un HEAD che attua l'opzione adottata. Non si mergia la PR #722. Non si rilancia il run `47087639938`. Non si avvia la suite dei 53597 casi. Non si scrive `prereview_request.json` né `verify_request.json`. Non si avvia `OCOR-DEV-REM-0060`. Nessuna opzione è applicata.
