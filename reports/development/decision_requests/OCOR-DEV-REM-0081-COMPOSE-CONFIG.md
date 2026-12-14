# OCOR-DEV-REM-0081-COMPOSE-CONFIG

Status: `DECIDED_BY_PO`. Livello operativo.

Implementatore di questa pubblicazione: Codex, gpt-6.3-astra, OpenAI.

## Quesito

Quale correzione autorizzare per la prova di selezione dell’immagine Fuseki nella PR #975? Il test di REM-0067 è già sigillato. Le decisioni sulla scoperta del pod Helm e sulla deriva di 0075 non autorizzano a cambiarlo. Restano ferme solo le integrazioni di OCOR-DEV-REM-0067 e OCOR-DEV-REM-0081. Il lavoro indipendente prosegue.

## Riscontro del 14 dicembre 2026

Base `784318ec3836e1356986cfc989960135b437e582`, testa `8ffaf2455063083e4093aabdf24a1d1a538262ff` del branch `governed/ocor-dev-rem-0067-fuseki-ci-label`. Il sigillo `eb17808d197989c8bfefb1a6e4bd96945077db3e` conserva il GO sul candidato `5c1ac0b556516fbe4d6b762c3d720325e84088fc`. Check obbligatori verdi 12 su 13. Nel [job validation-closure](https://github.com/nepryoon/ocor/actions/runs/49185372711/job/151322703634), l’unione delle 11 parti coincide con i 60.189 casi raccolti, inclusa la prova Helm. Nessun errore, fallimento o skip nella suite runtime. Il passo successivo delle guardie in `.github/workflows/ocor-validation-closure.yml`, righe 370–381, ha un fallimento, 670 casi e 558 sottocasi passati. Nessun rerun su questa testa.

Artefatto Actions 16707473195, SHA-256 dello ZIP dichiarato da Actions `c68e93342d710f64a2ad4715bc1889686f200d9ca6b975e22a8b35c27f856c34`, di `guards_junit.xml` scaricato `f112608b2610e23d2e962a8a27f665cd30c779be543fe38f653148c8e859d313`. In `reports/tests/test_ci_fuseki_archive.py` righe 178–199, `test_compose_uses_the_ci_image_only_when_the_profile_is_selected` si interrompe alla riga 193. Il primo comando, `docker compose -f deploy/bootstrap/compose.yaml config --no-interpolate --format json`, esce 1 prima dell’overlay e di entrambe le asserzioni. Il processo cattura stderr ma il traceback e il JUnit non lo riportano. L’immagine runner è ubuntu24/20261129.29. La versione effettiva del plugin e la causa precisa restano indeterminate.

Sul medesimo albero il test passa con Compose v5.8.1. Controprova locale con ambiente minimo, senza credenziali reali o avvio dei servizi. Per ciascuno dei due scenari delle righe 188–191, il comando attuale passa. Togliendo solo `--no-interpolate` il comando rifiuta l’assenza delle variabili obbligatorie. Fornendo al solo processo gli otto valori sintetici del controllo già presente in `.github/workflows/ocor-tooling-bootstrap.yml` righe 99–107, con directory temporanea esistente per SPIRE, il rendering interpolato passa. Confermati i due tag distinti e il percorso assoluto di `infra/fuseki`. È una prova della fattibilità della configurazione esplicita. Non dimostra quale errore abbia restituito il runner.

## Opzioni

1. **Verificare il rendering effettivo con valori di prova espliciti.** In quel solo test sostituire la modalità senza interpolazione con `config --format json`, limitando al sottoprocesso gli otto valori sintetici del controllo citato, con directory SPIRE temporanea e ambiente isolato da credenziali e file di ambiente impliciti. Usare il vero Compose e il profilo generato da `ci_resources`. Stima di tre iterazioni. Esercita anche la risoluzione dei valori obbligatori e conserva le asserzioni sui due profili. Una variabile richiesta aggiuntiva dovrà avere una fixture esplicita.

2. **Caricare una fixture temporanea esplicita di Compose.** Nello stesso test scrivere gli stessi otto valori sintetici in un file temporaneo privato e passarlo con `--env-file` a entrambi i rendering interpolati, isolando il processo dai valori ereditati. Controllare anche precedenza e rimozione del file in caso di errore. Stima di quattro iterazioni. Riproduce il canale di caricamento del bootstrap, con maggior costo di gestione e verifica del file.

## Vincoli comuni

Nuova remediation con primo identificativo libero verificato, branch governato discendente da `8ffaf2455063083e4093aabdf24a1d1a538262ff`. Contratto e misura dei pin prima del RED. Conservare il caso, l’ordine dei due scenari, i due confronti esatti, il limite di 15 s e il rifiuto di ogni errore. Aggiungere nel medesimo modulo le controprove per configurazione priva di un valore obbligatorio, immagine base o CI scambiata e contesto diverso. Registrare versione Compose, exit code e causa diagnostica limitata e redatta, senza stampare configurazioni o valori sensibili. RED deterministico sul contratto di invocazione e di errore, GREEN e rendering reale dei due profili, senza affidare la prova a simulazioni. Se l’errore persiste in CI raccogliere il nuovo stderr e fermarsi per la diagnosi. Non cambiare workflow, bootstrap, script di prodotto, Compose, soglie, altri test esistenti, immagini, lock o etichette Docker.

Con `select_current_heads` di `scripts/validate_current_evidence_head.py`, fra le 75 teste nessuna fissa il test sulla base. Sulla testa della PR lo fissa solo `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0081.json`, SHA-256 del test `5a38b334b0c67557a76abf22a6b91a9ac15d1ca22a1a22713c3a45e66d218cfb`. Rimisurare dopo riallineamento alla base effettiva. Riqualificare 0075 per sola regressione, ingressi misurati sullo stack reale senza spostare i tag governati, con nuovo record, log e traccia in `reports/evidence/G2/`, supersession della testa di REM-0081 e sola aggiunta della nuova coppia in `reports/evidence/G2/MANIFEST.json` (coppia precedente da riga 1929). Dossier nuovo in `reports/assurance/`, sole ammissioni puntuali dei depositi in `scripts/validate_ocor_development_plan.py` presso la riga 2850, assestamento di `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md`. Ogni altro pin o conflitto richiede una decisione.

Seguire il ciclo completo con gate locali, revisione preventiva, campagna nuova, verifica indipendente sul delta combinato, sigillo distinto e avanzamento della stessa PR senza force-push. Zero skip, nessun credito dai tentativi falliti. Merge soltanto dopo i tredici check verdi sulla testa esatta. Storia, sigilli, requisiti, input normativi e claim invariati.

## Raccomandazione

Opzione 1. Verifica sia la configurazione risolta sia la scelta del tag con lo stesso modello già usato dal gate tooling. Evita un secondo file di configurazione da proteggere e rimuovere.

## Disposition del Product Owner

### OCOR-DEV-REM-0081-COMPOSE-CONFIG (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0081-COMPOSE-CONFIG` (branch `governed/decision-request-rem0081-compose-config`, commit `226848a1eca8c60c37e93a4518be68b439320da4`, file `reports/development/decision_requests/OCOR-DEV-REM-0081-COMPOSE-CONFIG.md`, sha256 `2c0c119c191d630369c5ee8fac66c0ffb6040730f5fc493ac4fb3348d13a4064`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.
