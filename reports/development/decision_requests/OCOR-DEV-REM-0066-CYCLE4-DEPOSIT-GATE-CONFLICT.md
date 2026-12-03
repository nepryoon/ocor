# OCOR-DEV-REM-0066-CYCLE4-DEPOSIT-GATE-CONFLICT

Stato: `CLOSED_WITHOUT_ADOPTED_OPTION`.
Disposition: accantonata: nessuna opzione ammissibile. Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`. Nessuna opzione di questa richiesta è autorizzata e nessuna è applicata. Il file pubblicato a `b0e89ba367ba10d2f5641e4e6e400481894afe8d` resta sha256 `4627a43929b43f77a4c2625a6c4655f48249f9ad6b04d279242af16983fd7691`. Il lavoro che dipende da questa richiesta resta fermo. Il candidato `governed/ocor-dev-rem-0066-state-only-ci` resta `61b953fdc272f6ecdc4fee336697a701ab3acc7c`. Non si crea il commit di registrazione. Non c'è un ciclo 5. Non si avvia `OCOR-DEV-REM-0060`. Non si riapre la questione senza un'opzione nuova e ammissibile, assente dalle richieste precedenti. A1, B1 e C1 di `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2` restano adottate e non applicate. Claim invariati. Questo branch non si integra.

Livello: normativo. Tre quesiti, aperti perché l'attuazione di A1, B1 e C1 già adottate non può chiudersi senza andare oltre il testo adottato. Ogni quesito ha una soluzione completa, attuabile e verificabile. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non c'è un ciclo 5.

Decisione già adottata, non applicata. `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2 (2026-12-03) — decisione del PO, su delega completa` adotta A1, B1 e C1 della richiesta `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2`, branch `governed/decision-request-ocor-dev-rem-0066-cycle4-nogo-reformulation-2`, commit `21dca91cff2de5c167e83a43d79b703f4f6b55b8`, file `reports/development/decision_requests/OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2.md`, sha256 `687689bedf1ddcf0901adf0e8ef57a803ff35c1c107760b6fcd77476f87ee953`. Il punto 2 di quella decisione ferma l'attuazione quando essa deve andare oltre quanto le opzioni descrivono esplicitamente e chiede una richiesta nuova. Questa è quella richiesta. Non sostituisce A1, B1 e C1. Le completa nei soli punti in cui quel testo non è attuabile insieme. Il commit di registrazione resta uno, sul branch `governed/ocor-dev-rem-0066-state-only-ci`, parent `61b953fdc272f6ecdc4fee336697a701ab3acc7c`. Il `repair_cycle` resta 4.

Head di `origin/main` alla pubblicazione: `4a9187d1343dd69d1d71335a1357233f8a34034b`. Candidato, non modificato da questa pubblicazione: `61b953fdc272f6ecdc4fee336697a701ab3acc7c`. Nessun commit sopra quel parent. Non si mergia il candidato e non se ne apre la pull request. Non si scrive una richiesta di verifica. Non si avvia `OCOR-DEV-REM-0060`. I task già sospesi restano sospesi.

Implementatore dei cicli 3 e 4, delle richieste precedenti e di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. Verifier del verdetto di ciclo 4: Codex (OpenAI), modello `NOT_EXPOSED_BY_RUNTIME`, effort `xhigh`. Revisore preventivo del candidato: Cursor, modello `cursor-grok-4.6-xhigh`, fornitore xAI, di riserva. Il fornitore del verifier è diverso dal fornitore dell'implementatore e del revisore preventivo.

## Contesto e perimetro

Misura sul record `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json` all'HEAD candidato, inventariato da `OCOR-DEV-REM-0066-CYCLE4-NO-GO` alle righe 47-91. Quarantadue file citati esistono, lo sha256 pubblicato coincide, la dimensione pubblicata coincide, nessuno ha un byte nullo nei primi 4096 byte, nessuno supera 2097152 byte. I 39 blob distinti per coppia sha256 ed estensione sommano 168382 byte.

Sette di quei file sono JSON e, nel valore di una stringa, contengono `/home/` venti volte ciascuno. Sono i byte da copiare senza riformattazione in `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<sha256>.json`:

- `.full_campaign.result_path`, 9145 byte, sha256 `7c1a75f3f2d7ae78e1ebd5fd10fe3c7624d1ddb3b77fae5a51cf9f783c3cb83a`
- `.full_campaign_repair2.result_path`, 9034 byte, sha256 `8b377c40d4755e89b1699fd6a66a1887af04f2260e1b83418488403d74db554a`
- `.historical_full_campaign_before_repair1.result_path`, 9027 byte, sha256 `33c2ee680865b09fa2e190f800b91303ec34834ac90f73fb992e66dd128610f4`
- `.full_campaign_cycle3.result_path`, 9038 byte, sha256 `814b7aad13192b906a8a857e1357e0f1c7aaa26a148eb75089c6b759d3455552`
- `.distinct_check_cycle3.result_path`, 9113 byte, sha256 `4f1adbdde6b95b477ef027c6f889441f932173626bab83a50b1816c7660f040b`
- `.full_campaign_cycle4.result_path`, 9020 byte, sha256 `82eb13e4458cfc0bed9f7f050ee9e3e7596fbc591150228f63bd380e48388439`
- `.distinct_check_cycle4.result_path`, 9097 byte, sha256 `f3622bc9a9d0664a299b8142cbe9a1737cb579fbd1e8214331e9904669991021`

B1 adottata copia quei byte sotto `reports/assurance/` con estensione `json` e, nello stesso commit, fa fallire `scripts/validate_evidence_input_drift.py` per ogni JSON sotto `reports/assurance/` il cui blob differisce da `origin/main` se una stringa contiene `/home/` o `/tmp/`. Un file assente su `origin/main` è diverso e si controlla. I sette file, una volta copiati, sono JSON nuovi sotto quel percorso e contengono `/home/`. Il gate fallisce. Riscrivere i byte cambia lo sha256 e contraddice «nessuna riformattazione». Nessuna delle due frasi può cedere senza una decisione.

Due file citati non JSON contengono `/home/` nel testo grezzo e il gate, che legge solo JSON, non li vede: `.repair2_negative_red.stdout_path`, 1485 byte, sha256 `6dcec10739bd73c80b0584c4d70813c4dc1e2e1d5c1dfc85cb4b39342e75730f`, due occorrenze; `.repair3_negative_red.stdout_path`, 6961 byte, sha256 `931b118c922b5222ad8d1bbcbd2c37ed623ca8c7d59490956fcc954056254f3a`, dieci occorrenze. Si copiano invariati. Non sono un quesito.

Il record contiene anche undici token assoluti che non sono fra le 45 citazioni. B1 adottata non li copia, perché i file non citati non si copiano, e dopo il commit il record non contiene `/home/` né `/tmp/`. Il testo non dice con quale stringa si sostituiscono:

- `/home/luca/.ocor-codex/rem-0066/scans/scan_cell.py`
- `/home/luca/.ocor-codex/rem-0066/scans/scan_path.py`
- `/home/luca/.ocor-codex/rem-0066/scans/scan_roles.py`
- `/home/luca/.ocor-codex/rem-0066/campaign-749f14613569/distinct`
- `/home/luca/.ocor-codex/rem-0066/campaign-749f14613569/full`
- `/home/luca/.ocor-codex/rem-0066/campaign-77f6389a9d1b/distinct`
- `/home/luca/.ocor-codex/rem-0066/campaign-77f6389a9d1b/full`
- `/home/luca/.ocor-codex/rem-0066/campaign-b5526837cbc8/full`
- `/home/luca/.ocor-codex/rem-0066/campaign-e0dcd39bdd06/full`
- `/home/luca/.ocor-codex/rem-0066/campaign-e737df83f1c8/full`
- `/home/luca/.ocor-codex/impl-env/rem-0063/bin`

Le due citazioni di directory e la citazione dell'interprete hanno un contenuto prescritto e non una frase letterale. Le directory non si copiano e la citazione non conserva la stringa assoluta. L'interprete non si copia e la citazione nomina Python 3.12.11, lo sha256 `ccc93c55c24bb92866cc2f9eff61b124abf5d1ee6c8da0ef9b5eed4d78a21f07` e i lock `infra/toolchain.lock.json`, `infra/services.lock.json` e `ocor-runtime/uv.lock`. L'indice elenca campo, tipo, percorso del blob, estensione originale, dimensione e sha256, senza fissare le chiavi JSON. `unavailable.json` ha l'elenco delle righe vuoto se ogni file testuale coincide, senza fissare il contenitore.

Il campo `.fuseki_label_restore.iteration_log` del record è esattamente: «The hour, command and both ids are in this record and in loop_status.json. Transcription into ITERATION_LOG.md waits for the post-verify state sync: execution_state_registration says this unit does not edit that file.» Contiene, insieme, «does not edit» e `ITERATION_LOG.md`. Il controllo di C1, sui JSON di assurance diversi da `origin/main`, fallisce su quella coppia. C1 prescrive l'oggetto di `execution_state_registration` e non il testo di questo secondo campo. Sostituire solo il primo lascia il controllo rosso.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. `vf004_schema_conformance` resta `NOT_CORRECTED` e non è `PASS`.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore. Non si apre una pull request di questo file.

## Quesito A

Come si depositano i sette JSON citati, byte invariati e con lo sha256 pubblicato, sotto `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<sha256>.json`, senza far fallire il gate dei prefissi su quei byte e senza lasciare che un record di assurance successivo conservi `/home/` o `/tmp/`?

### Opzioni del quesito A

A1. **Esentare dal gate solo i JSON il cui nome è lo sha256 pubblicato.** Soluzione completa del quesito A. Non si attua in questa pubblicazione. Nello stesso commit di registrazione già adottato, parent `61b953fdc272f6ecdc4fee336697a701ab3acc7c`.

In `scripts/validate_evidence_input_drift.py` il controllo aggiunto da B1 non si applica a un file il cui percorso relativo è esattamente `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/` seguito da 64 cifre esadecimali minuscole e da `.json`. I sette file si copiano byte per byte. Lo sha256 si misura prima e dopo e deve coincidere con quello pubblicato. Nessuna riformattazione. Nessun altro JSON è esente. Restano controllati, se il blob differisce da `origin/main`, il record `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json`, `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/index.json`, `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/unavailable.json`, ogni JSON successivo e ogni JSON nella directory degli artefatti il cui nome non è esattamente 64 cifre esadecimali minuscole più `.json`. Una stringa con `/home/` o `/tmp/` in uno di questi fa fallire il drift. Un file identico a `origin/main` non si riscrive e non fa fallire il controllo. I due file `.txt` citati si copiano invariati e il controllo non li legge, perché non sono JSON.

I test stanno nello stesso modulo `reports/tests/test_evidence_input_drift.py`. Un JSON al percorso esente, con `/home/` in una stringa, non fa fallire il drift. Il record di assurance con `/home/` fallisce prima della riscrittura e passa dopo. Un secondo file fuori dal percorso esente, con `/tmp/`, fallisce. `index.json` con `/home/` fallisce. Un file identico a `origin/main` può conservare `/home/`. I cinque test già presenti restano verdi senza modifiche.

Criteri di accettazione: i sette blob hanno i byte e lo sha256 pubblicati; il drift esce 0 sull'albero del commit; un JSON non esente che contiene uno dei due prefissi fa fallire il drift; l'esenzione non copre `index.json`, `unavailable.json` né il record; claim invariati. Costo stimato: un predicato sul percorso e i test nello stesso modulo, nello stesso commit già adottato. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

A2. **Riscrivere i sette JSON togliendo `/home/` prima della copia.** Non si attua in questa pubblicazione. Lo sha256 non è più quello pubblicato. I byte citati non sono più quelli misurati. Si contraddice «nessuna riformattazione». VF-002 non chiude sui byte citati. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

A3. **Depositare i sette file fuori da `reports/assurance/` o senza estensione `json`.** Non si attua in questa pubblicazione. B1 fissa il percorso `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<sha256>.<estensione>` e l'estensione pubblicata è `json`. Un altro percorso o un'altra estensione non è il deposito adottato. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

A4. **Non copiare i sette file e segnarli in `unavailable.json`.** Non si attua in questa pubblicazione. I file esistono, lo sha256 coincide, la dimensione è sotto il tetto e i primi 4096 byte non contengono un nullo. `ABSENT`, `SHA_MISMATCH` e `OVER_CEILING` non ricorrono. Inventare un altro stato non deposita i byte. VF-002 resta aperto su quei sette file. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

A5. **Non depositare i sette file e non aggiungere il gate.** Non si attua, e non attua B1. I percorsi assoluti del record restano e un record successivo può ripeterli. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

## Quesito B

Con quale stringa si sostituiscono, nel record, le due directory, l'interprete e gli undici token non citati, e con quali chiavi si scrivono `index.json` e `unavailable.json`, così che dopo il commit il record non contenga `/home/` né `/tmp/` e i file non citati non siano copiati?

### Opzioni del quesito B

B1. **Sostituire con le frasi qui fissate e con l'indice a chiavi fissate.** Soluzione completa del quesito B. Non si attua in questa pubblicazione. Nello stesso commit del quesito A.

Si sostituisce prima il percorso più lungo. Ogni citazione di file regolare il cui sha256 coincide diventa il percorso relativo `reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/<sha256>.<estensione>`. Le due citazioni di directory diventano esattamente `directory; the tree is not copied`. La citazione dell'interprete diventa esattamente `Python 3.12.11 named by infra/toolchain.lock.json, infra/services.lock.json and ocor-runtime/uv.lock, sha256 ccc93c55c24bb92866cc2f9eff61b124abf5d1ee6c8da0ef9b5eed4d78a21f07`. I tre script `scan_cell.py`, `scan_path.py` e `scan_roles.py` diventano il solo nome del file e non si copiano. Ogni occorrenza rimasta del prefisso `/home/luca/.ocor-codex/` si cancella e resta il resto del percorso. Se dopo queste sostituzioni una stringa contiene ancora `/home/` o `/tmp/`, il commit non si crea.

`reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/index.json` è un oggetto con la sola chiave `citazioni`, il cui valore è l'elenco delle 45 citazioni nell'ordine dell'inventario. Ogni elemento ha, in quest'ordine, le chiavi `campo`, `tipo`, `percorso_del_blob`, `estensione_originale`, `dimensione`, `sha256`. `tipo` è `file`, `directory` o `interpreter`. Per una directory e per l'interprete `percorso_del_blob` è null. Per l'interprete `dimensione` è 30486544 e `sha256` è `ccc93c55c24bb92866cc2f9eff61b124abf5d1ee6c8da0ef9b5eed4d78a21f07`. Per una directory `estensione_originale`, `dimensione` e `sha256` sono null. `unavailable.json` è esattamente l'oggetto con la sola chiave `rows` e valore lista vuota, se ogni file testuale coincide. Stesso sha256 e stessa estensione: un solo blob. Stesso sha256 e due estensioni: un blob senza estensione; l'inventario pubblicato non ha questo caso.

Criteri di accettazione: il record non contiene `/home/` né `/tmp/`; i file non citati non sono nel repository; le directory non sono alberi; l'interprete non è nel repository; l'indice ha 45 elementi; `unavailable.json` ha la lista `rows` vuota; drift con uscita 0; claim invariati. Costo stimato: le sostituzioni nel record già presente e due JSON di indice, nello stesso commit. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

B2. **Cancellare ogni comando che contiene un token non citato.** Non si attua in questa pubblicazione. Il record perde i comandi già misurati. La causa dei prefissi si chiude buttando la prova, non sostituendo la stringa. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

B3. **Copiare anche i tre script di scan.** Non si attua in questa pubblicazione. B1 adottata dice che i file non citati non si copiano. Il deposito non sarebbe più di 39 blob e 168382 byte. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

B4. **Lasciare i prefissi nei token non citati.** Non si attua, e non attua il criterio di B1 per cui il record non contiene `/home/` né `/tmp/`. Il drift fallisce sul record. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

## Quesito C

Con quale testo si sostituisce `.fuseki_label_restore.iteration_log`, così che il controllo di C1 passi dopo la sostituzione di `execution_state_registration` e il campo continui a dire che la trascrizione attende il state sync successivo alla verifica?

### Opzioni del quesito C

C1. **Togliere la frase di negazione e il nome del file, e lasciare l'attesa del state sync.** Soluzione completa del quesito C. Non si attua in questa pubblicazione. Nello stesso commit dei quesiti A e B.

Il valore diventa esattamente: «The hour, command and both ids are in this record and in loop_status.json. Transcription into the iteration log waits for the post-verify state sync.» Non contiene «does not edit», «does not modify», «does not change», «non modifica» né «non cambia», e non contiene `EXECUTION_STATE.json`, `MODEL_HANDOFF.json` né `ITERATION_LOG.md`. Nessun altro campo del record si riscrive per questo controllo. `execution_state_registration` resta l'oggetto già descritto da C1 adottata, con `historical_sentence` esattamente uguale alla frase storica. Il controllo continua a ignorare solo quella frase esatta e a ricalcolare `paths` e `commits` da git.

Criteri di accettazione: il controllo di negazione fallisce sul record del parent e passa sul record del commit; la frase storica resta nel solo campo `historical_sentence`; il campo fuseki non nomina i tre file; i tre file di sviluppo non sono modificati da questo commit; claim invariati. Costo stimato: una stringa del record già presente, nello stesso commit. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

C2. **Lasciare la frase attuale.** Non si attua in questa pubblicazione. Il controllo di C1 resta rosso dopo la sostituzione di `execution_state_registration`. Il commit di registrazione non può essere verde. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

C3. **Cancellare l'oggetto `fuseki_label_restore`.** Non si attua in questa pubblicazione. Si perdono l'ora, il comando e i due identificativi già registrati in quel campo. C1 adottata non chiede di togliere l'oggetto. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Claim invariati.

## Raccomandazione

Adottare insieme A1, B1 e C1, nel commit di registrazione già descritto da A1, B1 e C1 di `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2`. A1 è la sola che deposita i sette JSON con i byte e lo sha256 pubblicati e mantiene il gate su ogni altro JSON di assurance diverso da `origin/main`. A2 cambia i byte. A3 cambia il percorso fissato. A4 non ha uno stato di indisponibilità applicabile. A5 non deposita e non chiude il gate. B1 è la sola che toglie ogni prefisso senza copiare file non citati e fissa le chiavi dell'indice. B2 cancella i comandi. B3 copia file esclusi. B4 lascia i prefissi. C1 è la sola che fa passare il controllo di negazione senza perdere il fatto che la trascrizione attende il state sync. C2 lascia il controllo rosso. C3 cancella un campo già registrato. Non si raccomandano A1, B1 e C1 perché sono le più brevi: sono le sole che rendono attuabili insieme le tre opzioni già adottate, senza un ciclo 5 e senza una riqualifica. Chi pubblica questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: `OCOR-DEV-REM-0066` sul branch `governed/ocor-dev-rem-0066-state-only-ci` all'HEAD `61b953fdc272f6ecdc4fee336697a701ab3acc7c`. Finché è aperta non si crea il commit di registrazione, non si modifica quel candidato, non si apre un ciclo 5, non si scrive una richiesta di verifica, non si mergia il candidato e non se ne apre la pull request. Non si avvia `OCOR-DEV-REM-0060`. I task già sospesi restano sospesi. Questa pubblicazione non modifica `scripts/validate_evidence_input_drift.py` né `scripts/validate_ocor_development_plan.py`.

Nessun nuovo `DEC-*`. Nessuna modifica a `inputs/`, ai record sigillati, ai gate, alle soglie, ai timeout o ai claim da questa pubblicazione. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`; questa pubblicazione non modifica quel validatore e non apre una pull request di questo file.
