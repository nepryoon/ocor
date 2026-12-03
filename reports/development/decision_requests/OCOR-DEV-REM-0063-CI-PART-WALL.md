# OCOR-DEV-REM-0063-CI-PART-WALL

Stato: `CLOSED_WITHOUT_ADOPTED_OPTION`.
Disposition: rinviata per riformulazione, modello gpt-6.2-astra, effort ultra. Nessuna opzione è adottata. Il file pubblicato a `30533c62a9f0ed5ffd19fad6759cff7ada999e7d` resta sha256 `8758edf49c9679849fae72e037d12563defacd8ec4f77859f398f0b36ed7dfbd`. La richiesta successiva è `OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION`, commit `2076766f2e83cc3879584220e33376ec0adee2b5`, sha256 `851dfafaaa647395228a63f5b4efa32f35168963fcf811442235112fa5b48431`, branch `governed/decision-request-ocor-dev-rem-0063-ci-part-wall-reformulation`, senza pull request. Nessuna sua opzione è applicata. Non si aggiunge un commit sul branch `governed/ocor-dev-rem-0066-state-only-ci`. Non si modifica il candidato `2efbe2bbe1ce6d4598c22f58e49edd9586792fda`. Non si mergia la PR #722. Non si rilancia il run `47087639938`. Claim invariati. Questo branch non si integra.

Livello: operativo. Due quesiti, aperti perché la campagna CI sull'HEAD `ff8561a962b7f24c68d220981b9590e438fd9131` della PR #722 ha raggiunto il muro di 2700 s. Il quesito A riguarda la parte che contiene per intero `tests/tasks/test_ocor_dev_rem_0063.py`. Il quesito B riguarda la parte 3 dei workflow a quattro parti, il cui peso stimato restava sotto 1800 s e che è passata sugli altri due workflow. Ogni quesito ha una soluzione completa, attuabile e verificabile. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Non si alza alcun tetto. Non si rilancia il run `47087639938`. Non si mergia la PR #722.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un verifier.

## Contesto e perimetro

Head misurato: `ff8561a962b7f24c68d220981b9590e438fd9131`, branch `governed/ocor-dev-rem-0063-cycle10-campaign`, PR #722 aperta e non mergiata. Lettura dei check il 2026-12-03T11:47:51Z, senza rerun. La collezione è la stessa sui quattro workflow: `collected_count` 59423, `collected_sha256` `e39d130cfff3aaaff0d35bf0c390bbbdf26b00208747936bfe52763494b280b8`.

In `scripts/run_qualifying_campaign.py` a quell'HEAD: `PART_LIMIT_SECONDS` 2700, `PART_REBALANCE_SECONDS` 1800, `DEFAULT_TEST_WEIGHT` 0.1, `INDEPENDENT_MODULES` uguale al solo `tests/tasks/test_ocor_dev_0049.py`. `partition_units` tiene intero ogni altro modulo. Il risultato di fallimento misurato è `{"error":"45-minute campaign limit reached","po_decision_required":true,"status":"FAIL"}`.

`REM-0017-CI-CAMPAIGN-DURATION (2026-10-09)` fissa 45 minuti per parte in CI e, se una parte supera 30 minuti, l'aumento del numero di parti e il ribilanciamento senza una decisione nuova. Non autorizza ad alzare i due tetti. La stessa decisione non divide un modulo che `partition_units` tiene intero: la misura con cinque parti, sotto, lo conferma. `QUALIFICATION-CAMPAIGN-INFRA-RERUN (2026-10-12)` ammette la ripetizione di un run solo alle condizioni di quella decisione, e chiede una decision request se la stessa causa colpisce più run. Questa pubblicazione non ripete alcun run.

### Quesito A, misure

La parte 2 dei tre workflow a quattro parti seleziona un solo modulo, `tests/tasks/test_ocor_dev_rem_0063.py`: 53597 nodi, `selected_weight_seconds` 5359.7, `shard_count` 4, `shard_index` 2, `partition_sha256` `b53b43b4b0aa61f4d6c87804db17eb2c624ef7844f9ccf4fa1356d11882e3c3a`. Nessun caso JUnit di quelle parti è `failure`, `error` o `skipped`. Il file JUnit è parziale perché la campagna si è arrestata al muro.

- `rccad-methodology` parte 2/4, job `144187873407`, run `47087639938`, avvio 2026-12-03T10:35:58Z, fine 2026-12-03T11:33:53Z, esito failure. JUnit 11244 casi, 0 cattivi. Artefatto `15714010563`. L'aggregatore `rccad-methodology`, job `144221014537`, è failure fra 2026-12-03T11:33:56Z e 2026-12-03T11:34:17Z.
- `delivery-activation` parte 2/4, job `144187873469`, run `47087640138`, fine 2026-12-03T11:28:29Z, esito failure. JUnit 28143 casi, 0 cattivi. Artefatto `15713267813`. L'aggregatore, job `144217937569`, è failure.
- `validation-closure` parte 2/4, job `144187872880`, run `47087639707`, fine 2026-12-03T11:31:02Z, esito failure. JUnit 26986 casi, 0 cattivi. Artefatto `15713106927`. L'aggregatore di quel run non era concluso alle 11:47:51Z perché un'altra parte dello stesso run era ancora `in_progress`.

La stessa unità indivisibile resta tale con cinque parti. `conditional-infrastructure-0049` parte 2/5, job `144187873266`, run `47087639707`, fine 2026-12-03T11:34:05Z, esito failure. `shard_count` 5, `shard_index` 2, `partition_sha256` `af0d4e76df02d29d031ca0bf954ba623b1643081e1eab4a9085670a372853ce2`, stesso modulo, 53597 nodi, peso 5359.7. JUnit 10836 casi, 0 cattivi. Artefatto `15714640358`.

Sul runner che ha scritto più casi dentro la finestra di 2700 s, `delivery-activation` parte 2/4, i 28143 casi stanno in quella finestra: circa 0.096 s per caso, vicino a `DEFAULT_TEST_WEIGHT` 0.1. L'intero modulo, a quel ritmo, chiede circa 5145 s. `partition_units` non può metterlo in una parte da 2700 s. Aumentare il numero di parti non lo divide.

### Quesito B, misure

`rccad-methodology` parte 3/4, job `144187873943`, run `47087639938`, fine 2026-12-03T11:24:13Z, esito failure, stesso errore e `po_decision_required` true. `shard_index` 3, 2398 nodi, `selected_weight_seconds` 1404.9, sotto 1800. Il JUnit contiene i 2398 nodi selezionati e 0 casi `failure`, `error` o `skipped`. Artefatto `15711613495`.

La stessa parte 3, stessa collezione e stesso `partition_sha256` `b53b43b4b0aa61f4d6c87804db17eb2c624ef7844f9ccf4fa1356d11882e3c3a`, è success su `delivery-activation` parte 3/4, job `144187873993`, fine 2026-12-03T11:13:35Z, e su `validation-closure` parte 3/4, job `144187872974`, fine 2026-12-03T11:18:18Z.

Le parti 1/4 e 4/4 dei tre workflow sono success. Sono success anche `contract`, `unit`, `integration-postgresql`, `backend-compatibility-not-ba-evidence`, `evidence`, `mandatory-gates`, `supply-chain`, `type-and-lint-gate`, `tooling-policy` e `fgm-contract-readiness-not-runtime-evidence`. `conditional-infrastructure-0049` parti 1/5, 3/5 e 4/5 sono success. La parte 5/5, job `144187873332`, era ancora `in_progress` alle 2026-12-03T11:47:51Z, avviata alle 2026-12-03T11:16:00Z: il suo esito non entra in questa richiesta. Se quell'esito, quando arriva, pone un quesito che le opzioni sotto non coprono, vale la regola vigente per le decision request.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore e non apre una pull request.

Non si modificano `PART_LIMIT_SECONDS`, `PART_REBALANCE_SECONDS`, il numero di parti, la partizione, i workflow, il sigillo `7b0b90ee79bdae51b22365faca2a54159502a44f` né `scripts/run_local_lane_campaign.py`. I tre record ci-argv restano pin di `7b979f5ad76c980a3418214d793599f470ad4958f050457f809bfc2c9bfb0cd7` e non entrano in `completed_evidence_tasks`.

Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Quesito A

Come si esegue per intero `tests/tasks/test_ocor_dev_rem_0063.py`, oggi un'unica unità di partizione da 53597 nodi e 5359.7 s, dentro parti il cui peso stimato non superi 1800 s e la cui durata di campagna non superi 2700 s, senza togliere test e senza alzare i due tetti?

### Opzioni del quesito A

A1. **Rendere i nodi del modulo unità di partizione indipendenti, poi ribilanciare solo se il peso stimato supera 1800 s.** Soluzione completa del quesito A. Non si attua in questa pubblicazione.

Si tocca `scripts/run_qualifying_campaign.py` solo per aggiungere `tests/tasks/test_ocor_dev_rem_0063.py` a `INDEPENDENT_MODULES`, sullo stesso meccanismo già usato per `tests/tasks/test_ocor_dev_0049.py`. I test della partizione stanno nel modulo di test già collegato a quello script, `reports/tests/test_qualifying_campaign_guard.py`. Non si aggiungono dipendenze. Non si cambiano `PART_LIMIT_SECONDS` 2700, `PART_REBALANCE_SECONDS` 1800, `FULL_SUITE_LIMIT_SECONDS` 5400, i nomi dei check, il ruleset, l'aggregatore di unione esatta, `scripts/run_local_lane_campaign.py` né il sigillo `7b0b90ee79bdae51b22365faca2a54159502a44f`. Nessun test si cancella, si deseleziona o si marca skip.

Ordine. Prima un test RED: con il codice di oggi, `shard_count` 4 e `shard_count` 5 mettono tutti i 53597 nodi di quel modulo in una sola parte il cui `selected_weight_seconds` è 5359.7. Poi la modifica. Sulla stessa collezione di 59423 nodi, dopo la modifica, nessuna parte ha peso stimato sopra 1800 s. Se una parte resta sopra 1800 s, si aumenta il numero di parti e si ribilancia come già dispone `REM-0017-CI-CAMPAIGN-DURATION (2026-10-09)`, ancora senza alzare 2700 né 1800. L'unione delle parti resta uguale alla collezione, senza duplicati.

Se un nodo del modulo fallisce solo perché il processo pytest non contiene l'intero modulo, la causa è una dipendenza d'ordine. La stessa opzione la toglie in `tests/tasks/test_ocor_dev_rem_0063.py`, senza rimuovere casi né asserzioni, con RED prima del GREEN, e solo dopo divide la partizione. Lasciare la dipendenza farebbe fallire la divisione: fa parte di questa opzione.

La campagna successiva è un run nuovo sull'HEAD che contiene la modifica, non un rerun del run `47087639938` e non un rerun dell'HEAD `ff8561a962b7f24c68d220981b9590e438fd9131`. Criteri di accettazione: il RED è rosso sulla partizione attuale e verde dopo; nessuna parte stimata supera 1800 s, oppure il numero di parti è stato aumentato finché ciò è vero; 2700 e 1800 sono invariati; l'unione esatta passa; nessun test del modulo è stato tolto; i claim restano invariati. Costo stimato: il predicato di un modulo, i test di partizione nello stesso modulo di guardia, e la correzione della dipendenza d'ordine solo se la divisione la mostra. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

A2. **Lasciare il modulo intero e aumentare solo il numero di parti.** Non si attua in questa pubblicazione. `partition_units` non divide il modulo. La misura con `shard_count` 5 lo mette ancora tutto nella parte 2, 53597 nodi, 5359.7 s. Aumentare ancora il numero di parti non mette 5359.7 s dentro 2700 s. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

A3. **Alzare `PART_LIMIT_SECONDS` sopra 5359 s.** Non si attua in questa pubblicazione. `REM-0017-CI-CAMPAIGN-DURATION (2026-10-09)` fissa 45 minuti per parte e il ribilanciamento sopra 30 minuti. Alzare il tetto non divide l'unità e non rispetta quella regola. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

A4. **Deselezionare o escludere i 53597 test del modulo.** Non si attua in questa pubblicazione. Indebolisce la suite. L'aggregatore di unione esatta non può passare se i test raccolti non sono eseguiti. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

A5. **Rilanciare lo stesso HEAD `ff8561a962b7f24c68d220981b9590e438fd9131`.** Non si attua in questa pubblicazione. La parte 2 è già failure sui tre workflow a quattro parti e sulla parte 2/5, con lo stesso errore e zero casi JUnit cattivi. Un altro run dello stesso HEAD incontra la stessa unità da 5359.7 s. Non si rilancia il run `47087639938`. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

## Quesito B

Come si dispone il failure di `rccad-methodology` parte 3/4, il cui peso stimato è 1404.9 s, il cui JUnit contiene 2398 casi su 2398 con zero `failure`, `error` o `skipped`, e la cui stessa parte è success sugli altri due workflow, senza alzare il tetto e senza trattare quei casi come un fallimento di prodotto?

### Opzioni del quesito B

B1. **Non classificare la parte 3 come fallimento di prodotto e non alzare il tetto.** Soluzione completa del quesito B, insieme ad A1. Non si attua in questa pubblicazione.

Il JUnit della parte 3 di `rccad-methodology` contiene tutti i 2398 nodi selezionati e zero casi cattivi. La stessa selezione è success su `delivery-activation` e su `validation-closure`. Il muro di 2700 s su un solo runner, con peso stimato 1404.9 s, non è un'asserzione fallita e non autorizza a alzare `PART_LIMIT_SECONDS` né `PART_REBALANCE_SECONDS`. Non si rilancia il run `47087639938`. Non si mergia la PR #722 su questo HEAD.

Dopo A1 la campagna è un run nuovo sull'HEAD della partizione modificata. Se quel run ha una parte con peso stimato sotto 1800 s, JUnit completo e pulito, e la stessa parte supera comunque 2700 s su un workflow mentre passa sugli altri, quella parte è uno scostamento di infrastruttura. Si applicano solo le ripetizioni già ammesse da `QUALIFICATION-CAMPAIGN-INFRA-RERUN (2026-10-12)`. Al terzo fallimento infrastrutturale dello stesso run, o se la stessa causa colpisce più run, ci si ferma e si apre una richiesta nuova, come chiede la regola vigente per le decision request. Questa osservazione della parte 3 non si ripete da sola: è già il fatto che questa richiesta consegna.

Criteri di accettazione: 2700 e 1800 restano invariati; il run `47087639938` non è rilanciato; la parte 3 misurata qui non è corretta come difetto di asserzione; la campagna che qualifica la partizione è un HEAD diverso da `ff8561a962b7f24c68d220981b9590e438fd9131`; i claim restano invariati. Costo stimato: nessun file oltre a quelli di A1. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

B2. **Trattare la parte 3 come fallimento di prodotto e cambiare test o esiti attesi.** Non si attua in questa pubblicazione. I 2398 casi JUnit non hanno `failure`, `error` o `skipped`, e la stessa parte è success su due workflow. Cambiare i test per questo fatto indebolisce o falsifica la suite. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

B3. **Alzare il tetto così che il job da 48 minuti risulti verde.** Non si attua in questa pubblicazione. Contraddice `REM-0017-CI-CAMPAIGN-DURATION (2026-10-09)` e non divide l'unità da 5359.7 s del quesito A. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

B4. **Rilanciare solo la parte 3 del run `47087639938`.** Non si attua in questa pubblicazione. La parte 2 è failure su tutti i workflow di questo HEAD, quindi l'aggregato resta rosso anche se la parte 3 ripetuta passasse. Il risultato di campagna ha già `po_decision_required` true. Questa pubblicazione non autorizza il rerun. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

B5. **Mergiare la PR #722 con i check rossi.** Non si attua in questa pubblicazione. I check richiesti `rccad-methodology`, `delivery-activation` e la parte 2 di `validation-closure` e di `conditional-infrastructure-0049` sono failure. Un merge con quei check rossi aggira il ruleset. È ciò che questa opzione lascia incompleto. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`. Claim invariati.

## Raccomandazione

Adottare A1 e B1 insieme. Sono la coppia che esegue l'intero modulo sotto i tetti già fissati e che non scambia un JUnit completo e pulito per un fallimento di prodotto. La raccomandazione non dipende dalla brevità: A1 e B1 sono la soluzione completa, e le altre opzioni lasciano la causa in piedi.

A2 lascia il modulo intero: il numero di parti non lo divide, come mostra la parte 2/5. A3 e B3 alzano un tetto che la decisione del 2026-10-09 vieta di alzare, e non dividono l'unità. A4 toglie i test. A5 e B4 rilanciano un HEAD la cui parte 2 non può finire in 2700 s. B2 tratta come difetto di prodotto 2398 casi senza asserzioni fallite. B5 mergia check rossi.

Se l'opzione adottata non copre un punto di questi due quesiti, vale la regola vigente per le decision request.

## Task bloccati

Questa richiesta blocca solo l'integrazione della PR #722 al commit `ff8561a962b7f24c68d220981b9590e438fd9131`. Non si mergia quella PR e non si rilancia il run `47087639938` finché la richiesta è aperta. Nessuna opzione è applicata.
