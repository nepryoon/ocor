# OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK

Stato: `DECIDED_BY_PO`.
Disposition: opzione 1 di `OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK (2026-12-07)`, decisa per conto del PO, modello `gpt-6.2-astra`, effort ultra. Il file pubblicato a `9775a5c553c2badd1c2e651f21a830580ce28cc4` resta il testo delle opzioni, sha256 `b6dd667bc67263fee8b80190b785a458457bfa18ea88fa8d82a4197fdb291d29`, salvo questa riga di stato. Questo commit registra la decisione. Il testo delle opzioni non cambia. Questo branch non si integra. Claim invariati.

Livello: normativo, perché riguarda che cosa il punto 2 di `CI-STATO-RAPIDA (2026-11-14)` chiede al passo dei workflow che legge la risposta del classificatore, e perché l'attuazione cambia un frammento che il guard dei workflow ammette byte per byte secondo l'opzione 1 di `REM-0066-GUARD-ADMISSION (2026-11-15)`. Un solo quesito. Nessuna opzione si attua in questa pubblicazione. Nessun nuovo `DEC-*`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

Head di `origin/main` alla pubblicazione: `77a60506575be7e2314130eef573bfa9f8e045cf`.

Implementatore di questa pubblicazione: Claude Code, modello `claude-fable-5-2`, effort `xhigh`, fornitore Anthropic, implementatore del ciclo assegnato 1 secondo `CICLO-REM-0066 (2026-12-06)`. Gli implementatori precedenti dell'unità sono Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un revisore né un verifier.

## Contesto

Il branch `governed/ocor-dev-rem-0066-state-only-ci` è all'HEAD `9469a71639144d35d6478c58d4c72a6f35225c90`. Il commit qualificante è `26583d492fe95748179dab10e6e2968cce304f22`, il terzo del ciclo assegnato 1, con base `c69e6a49ebcb324cc833ee0ef8b631127366dbd6`. Lo seguono due citazioni di soli dati di ciclo.

La revisione preventiva `OCOR-DEV-REM-0066-26583d492fe9-pre` di quel commit ha l'esito `BLOCKING_FINDINGS`: 12 finding bloccanti e 2 consultivi. Lo sha256 del file di esito è `7df4642e8a5ece14f8c7acbea67732d6acf7dbc0248d1daec2c095507f43a21a`. Revisore: Codex, modello `gpt-6.2-astra`, effort `ultra`, fornitore OpenAI. Undici bloccanti e i due consultivi si correggono con test rossi e verdi senza toccare nulla di ciò che il punto 6 di `CICLO-REM-0066 (2026-12-06)` riserva a una decisione: valgono il punto 7 di quella decisione e le letture più restrittive già scritte nel contratto dell'unità. Il dodicesimo riguarda il passo `Classify pull request CI route` dei tre workflow. La sua correzione cambia i byte di un frammento che il guard dei workflow ammette in una posizione fissa: è un cambiamento dell'elenco di ciò che un gate ammette, e il punto 6 lo riserva a una decisione.

Questa richiesta raccoglie le questioni collegate che l'attuazione di ciascuna opzione fa emergere: il controllo dei due identificativi di commit nello stesso passo, che ha la stessa forma del controllo della risposta; gli offset degli altri frammenti del guard, che si spostano quando cambia la lunghezza del passo; la frase dell'autocontrollo sui tre workflow; le prove di route. Non ne restano altre note.

## Fatti

Misure del 2026-12-07 su un checkout staccato e pulito di `9469a71639144d35d6478c58d4c72a6f35225c90`, con l'interprete Python 3.12.11 dell'ambiente fissato da `ocor-runtime/uv.lock`. Il prototipo è una copia di lavoro non committata e non pubblicata. Non è un'opzione applicata.

- Fatto 1, il passo. Il passo `Classify pull request CI route` del job `classify-ci-route` ha lo stesso testo in `.github/workflows/ocor-delivery-activation.yml` (riga 22), `.github/workflows/ocor-rccad.yml` (riga 22) e `.github/workflows/ocor-validation-closure.yml` (riga 25). Scrive `route=full` in un file, esegue il classificatore letto dal commit di base con `--github-output` su quel file, riscrive `route=full` quando lo stato d'uscita non è 0 oppure `grep -Eq '^route=(full|state_only)$'` non trova una riga, e alla fine copia tutto il file nell'output del passo con `cat`.
- Fatto 2, la risposta. `grep -Eq` chiede una riga che corrisponde; poi il file è copiato intero. Misura: il passo eseguito con `bash` su un repository temporaneo il cui classificatore di base termina con stato 0 e lascia nel file una risposta scelta. Per le due righe `route=full` e `route=state_only` l'output del passo riceve entrambe le righe. Per `route=state_only` seguita dalla riga `extra=1` riceve entrambe le righe. Per `route=state_only` senza fine riga riceve quei byte. Per `route=full` seguita da un byte NUL riceve quei byte. Su 129 risposte generate e tre stati d'uscita, 387 casi, il passo si scosta in 52 casi dal riferimento «`route=state_only` soltanto con stato 0 e file uguale byte per byte alla riga `route=state_only` con il suo LF; `route=full` in ogni altro caso». I 52 casi hanno tutti stato 0 e in tutti il passo pubblica i byte della risposta così come sono; in 30 il testo pubblicato contiene `route=state_only`.
- Fatto 3, i due identificativi. Lo stesso passo controlla ciascun identificativo con `printf '%s' "$X" | grep -Eq '^[0-9a-f]{40}$'`: basta una riga che corrisponde. Misura con un classificatore di base che risponde sempre `route=state_only`, 16 valori per ciascuno dei due lati: il passo pubblica `route=state_only` in 4 casi su 32, tutti sul lato dell'head. I quattro valori sono l'identificativo seguito da una seconda riga, preceduto da una riga, seguito da un LF, e quaranta cifre a larghezza piena. Il classificatore vero risolve di nuovo l'head e risponde `full`; il passo da solo non controlla il valore intero.
- Fatto 4, il produttore. Il classificatore dell'unità scrive una sola riga, `route=` seguito dalla route e da un LF: lo prova `GitClassifierTests.test_missing_arguments_are_full_and_github_output_is_one_field` di `reports/tests/test_classify_pull_request_ci_route.py`. Nessuna risposta del classificatore di oggi cade nei casi del fatto 2. La fonte dell'autocontrollo del commit qualificante dichiara, per i tre workflow, che il passo ammette il file della route soltanto quando contiene una delle due route letterali: il passo non garantisce questa proprietà sulla risposta intera.
- Fatto 5, il guard. In `reports/tests/test_kind_teardown_observation.py` il letterale `REM0066_CLASSIFY_JOB` contiene il testo del job e `REM0066_OFFSETS` contiene gli offset di ogni frammento ammesso nei tre workflow. Il contratto dell'unità, `reports/assurance/OCOR-DEV-REM-0066-RCCAD/README.md`, sezione «Fast path and workflow guard», riga «Position of the admitted delta», dice che ogni frammento sta a un offset fisso e che un frammento spostato è una differenza di byte. Misura: con il solo testo del passo cambiato nei tre workflow e il guard invariato, 19 test di quel modulo falliscono, fra cui `Rem0066GuardAdmission.test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_bytes` e `Rem0066GuardPosition.test_every_fragment_stands_at_its_declared_offsets`.
- Fatto 6, il prototipo. Con il testo «dopo» della sezione seguente i 387 casi e i 32 valori danno l'esito del riferimento. In ogni workflow cambiano 13 righe del passo, 7 aggiunte e 6 tolte, e il file ha 9 caratteri in meno. Con il letterale del job uguale al testo nuovo e con gli offset misurati sui workflow nuovi passano `reports/tests/test_kind_teardown_observation.py`, `reports/tests/test_classify_pull_request_ci_route.py` e `reports/tests/test_fuseki_archive_acquisition.py`. `scripts/validate_evidence_input_drift.py --root .` dà `PASS` con 75 task, 627 input e nessuna deriva: nessuna testa corrente elenca i tre workflow fra i suoi input. `scripts/validate_current_evidence_head.py --root .` dà `PASS` con 75 teste.
- Fatto 7, ciò che non esiste ancora. Le prove di route di questo ciclo non sono state fatte: si fanno sul commit qualificante, dopo la revisione. Nessun record sigillato cita il testo del passo.

## Testo del passo

Il testo è lo stesso nei tre workflow. Prima, dalla riga `route_file=` alla fine del passo:

```
          route_file="$RUNNER_TEMP/ci-route.env"
          classifier="$RUNNER_TEMP/classify_pull_request_ci_route.py"
          echo "route=full" > "$route_file"
          if printf '%s' "$OCOR_CI_BASE_SHA" | grep -Eq '^[0-9a-f]{40}$' \
            && printf '%s' "$OCOR_CI_HEAD_SHA" | grep -Eq '^[0-9a-f]{40}$' \
            && git cat-file -e "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py"; then
            git --no-pager show "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py" > "$classifier"
            set +e
            python3 "$classifier" \
              --base "$OCOR_CI_BASE_SHA" \
              --head "$OCOR_CI_HEAD_SHA" \
              --github-output "$route_file"
            status=$?
            set -e
            if [ "$status" -ne 0 ] || ! grep -Eq '^route=(full|state_only)$' "$route_file"; then
              echo "route=full" > "$route_file"
            fi
          fi
          cat "$route_file" >> "$GITHUB_OUTPUT"
```

Dopo, nell'opzione 1:

```
          route_file="$RUNNER_TEMP/ci-route.env"
          classifier="$RUNNER_TEMP/classify_pull_request_ci_route.py"
          route=full
          if [[ "$OCOR_CI_BASE_SHA" =~ ^[0123456789abcdef]{40}$ ]] \
            && [[ "$OCOR_CI_HEAD_SHA" =~ ^[0123456789abcdef]{40}$ ]] \
            && git cat-file -e "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py"; then
            git --no-pager show "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py" > "$classifier"
            rm -f "$route_file"
            set +e
            python3 "$classifier" \
              --base "$OCOR_CI_BASE_SHA" \
              --head "$OCOR_CI_HEAD_SHA" \
              --github-output "$route_file"
            status=$?
            set -e
            if [ "$status" -eq 0 ] && printf 'route=state_only\n' | cmp -s - "$route_file"; then
              route=state_only
            fi
          fi
          printf 'route=%s\n' "$route" >> "$GITHUB_OUTPUT"
```

Nell'opzione 2 cambia soltanto la riga del predicato, che diventa:

```
            if [ "$status" -ne 0 ] || ! { printf 'route=full\n' | cmp -s - "$route_file" || printf 'route=state_only\n' | cmp -s - "$route_file"; }; then
```

Le righe prima di `route_file=`, cioè il nome del passo, `id`, `env` e `set -euo pipefail`, non cambiano in nessuna opzione.

## Opzioni

1. **Risposta intera, e riga pubblicata scritta dal passo.** Soluzione completa. Nei tre workflow il passo prende il testo «dopo» della sezione precedente, byte per byte e uguale nei tre. Il consumatore, cioè il passo, pubblica `route=state_only` soltanto quando il classificatore del commit di base è terminato con stato 0 e `cmp -s` trova il suo file uguale alla riga `route=state_only` con il suo LF; in ogni altro caso pubblica `route=full`, anche quando `cmp` manca, il file non è stato scritto, è vuoto, ha una seconda riga, un altro fine riga o un byte in più. La riga pubblicata la scrive il passo con `printf`: il file del classificatore non viene mai copiato nell'output. I due identificativi di commit sono controllati come valore intero con l'elenco esplicito delle sedici cifre, che non dipende dalla localizzazione. Il file della risposta viene tolto prima di eseguire il classificatore. Il produttore, cioè il classificatore, non cambia: continua a scrivere una riga. In `reports/tests/test_kind_teardown_observation.py` il letterale `REM0066_CLASSIFY_JOB` prende lo stesso testo e `REM0066_OFFSETS` prende gli offset misurati sui workflow nuovi; nessun altro frammento, conteggio, sostituzione o asserzione del guard cambia, la baseline `82b71d0db410bcdb8124e8ec8a8235631ecfa1fa` non si sposta e ogni altra differenza di byte continua a fallire. Test rossi prima della modifica, in `reports/tests/test_classify_pull_request_ci_route.py`: le 129 risposte per i tre stati d'uscita contro il riferimento del fatto 2; i 16 valori per i due lati del fatto 3, con esito `route=state_only` soltanto per l'identificativo intero; un test che i tre passi sono uguali, scrivono l'output una volta sola con quel `printf` e non contengono né `cat` né `grep`. I test esistenti del passo restano con la stessa attesa. La frase dell'autocontrollo sui tre workflow dichiara la proprietà nuova e nomina quei test, e il contratto dell'unità riceve, nella sezione «Fast path and workflow guard», una riga con questa lettura. La modifica produce un commit qualificante nuovo: fonte dell'autocontrollo, due scansioni, gate pre-campagna e revisione preventiva si ripetono per quel commit, come dice il contratto dell'unità. Le prove di route si fanno su quel commit. Non cambiano nome, `id`, `env` e posizione del passo, il job, i suoi `needs`, le condizioni `if`, i timer, i tetti, le partizioni, la selezione dei casi, i nomi dei job richiesti né alcun altro workflow. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione o configurazione esterna. È la raccomandazione.

2. **Solo il predicato della risposta.** Soluzione parziale. Nei tre workflow cambia la sola riga del predicato, con il testo indicato nella sezione precedente: il file è ammesso soltanto quando è uguale byte per byte a una delle due righe valide, altrimenti il passo riscrive `route=full`. Il passo continua a copiare il file con `cat` e a controllare i due identificativi con `grep -Eq`: i quattro casi del fatto 3 restano. Il letterale `REM0066_CLASSIFY_JOB` e gli offset del guard si aggiornano allo stesso modo dell'opzione 1, e così i test rossi sulle 387 risposte; il test sui 16 valori non si aggiunge. Produttore invariato. Anche questa modifica produce un commit qualificante nuovo.

3. **Nessuna modifica dei workflow.** I tre workflow e il guard restano byte per byte quelli del commit `26583d492fe95748179dab10e6e2968cce304f22`. La proprietà resta garantita soltanto dal produttore: il classificatore del commit di base scrive una riga, come prova il test del fatto 4. La frase dell'autocontrollo sui tre workflow si corregge per dire ciò che il passo controlla davvero, cioè la presenza di una riga valida, e che la riga unica viene dal classificatore. Il finding della revisione preventiva resta contestato con la misura del fatto 4 e torna alla revisione successiva. Il commit qualificante nuovo serve comunque per le altre correzioni. Il consumatore continua ad accettare i 52 casi del fatto 2.

## Raccomandazione

Opzione 1. Il punto 2 di `CI-STATO-RAPIDA (2026-11-14)` manda alla CI completa ogni errore dello script e ogni dato mancante. Una risposta che non è l'unica riga attesa è un dato malformato del produttore, e il consumatore la deve leggere come errore senza fidarsi di chi l'ha scritta. L'opzione 1 chiude la classe intera nel consumatore: confronta tutti i byte, non copia mai la risposta e legge con la stessa regola i due identificativi. L'opzione 2 chiude i 52 casi misurati ma lascia la copia del file e i quattro casi del fatto 3, quindi la stessa forma di controllo resta in due punti dello stesso passo. L'opzione 3 non cambia il passo e lascia aperto un finding bloccante. Il costo dell'opzione 1 è quello già dovuto: il commit qualificante nuovo serve in ogni caso per le altre undici correzioni.

## Impatto e task bloccati

Finché la richiesta è aperta, sul branch `governed/ocor-dev-rem-0066-state-only-ci` non si modificano i tre workflow, il letterale `REM0066_CLASSIFY_JOB` né `REM0066_OFFSETS`. Le altre correzioni della revisione preventiva proseguono sullo stesso branch con test rossi e verdi. Il commit qualificante nuovo non si fa prima della decisione, perché deve contenere i workflow nella forma finale: fino ad allora non si eseguono scansioni, gate pre-campagna, richiesta di revisione preventiva, prove di route, campagna, controllo distinto né richiesta di verifica per `OCOR-DEV-REM-0066`. È bloccata soltanto `OCOR-DEV-REM-0066`, e soltanto per questi passi. `OCOR-DEV-REM-0060` non parte. Nessun'altra unità dipende da questa richiesta. Nessuna modifica a `inputs/`. Nessun record sigillato cambia. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
