# OCOR-DEV-REM-0073-PARTITION-ADMISSION

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale divisione autorizzare per i due moduli indivisibili che impediscono il rispetto di `CI-CAMPAIGN-MEASURED-WEIGHTS` del 12 dicembre 2026, con i relativi controlli, riqualifiche e conservazione delle misure? È bloccata solo `OCOR-DEV-REM-0073`, prima del RED. Nessun cambiamento è stato applicato al supervisore o ai test.

## Misura riproducibile

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`. Il contratto e l’inventario completo sono in `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`, commit `78c24ad7f67482cf66a81544705b5a2916be43d1` sul branch `governed/ocor-dev-rem-0073-measured-weights`. L’opzione 1 approvata a partire dalla richiesta `33fda16c47a4d8a7fb3578e172181e9945b05f99` prevede undici parti e stima 1.386 s per la più lunga. La prima adozione richiede i quattro JUnit aggregati verdi a undici parti della PR #722, HEAD `9e6a124a58d0a43af3470e120d8c3e205411c8f4`.

| Run | Artefatto Actions | Byte XML | SHA-256 di runtime_junit_post_approval.xml |
| --- | --- | --- | --- |
| 48776534160 | 16522291672 | 11642946 | `a7825f12c133eff2f8c8c9e741c5cb9f5f9765f2fea2beaf3926e09117ef8a08` |
| 48776534117 | 16522075868 | 11642941 | `de63a965f79beb5d51b4ba198d10d8a8f25b5a3d174523b9328ccf789681f2b7` |
| 48776534099 | 16521689050 | 11642953 | `15741f6dd2660248642d4655c50ae470f81499c0bc09efaf88abd6baca45712d` |
| 48776534099 | 16521793333 | 11642948 | `ad95251594f1d3e800826575ef7253a22e48252da2c0cfed40afb60f08899aa3` |

Verificare il digest di ogni ZIP contro i metadati di Actions. Leggere il solo XML indicato e il suo `campaign_result.json`. Ogni aggregato ha 60.189 casi, zero errori, fallimenti o skip. Alla base, `collect_nodeids` di `scripts/run_qualifying_campaign.py` righe 441–449, su `ocor-runtime` e `["tests/"]`, dà lo stesso digest dei quattro gruppi, `069cd0951e594217766383e7900bb4ec26a83a462eac2f64223f4f9d8819b24b`. Il multinsieme delle coppie `junit_identity` coincide con ciascun XML. Con i pesi storici la partizione a sette riproduce `f6bd51ba4e24d35b0475288ecbd35a8e6041cb04cfa697ed270b916b08d3ab30` e quella a undici riproduce `6072916d115c07c0744ec9baa82bc0b0a072a0f6a36322415a802285de1cfc85`.

Per ogni coppia di classname e nome prima della prima parentesi quadra, prendere la media di tutti i tempi dei casi dei quattro XML. Applicare il massimo fra media e 0,1 s alle 2.763 funzioni, con minimo 1.200 s per Helm. Rieseguire in memoria `partition` alle righe 536–565 con questi pesi. Totale 16.047,5155 s. Le righe 527–534 tengono indivisibili i moduli seguenti, entrambi di 18.000 casi sotto `ocor-runtime/tests/tasks/`.

| Modulo | Peso in secondi | Peso × 1,4 |
| --- | ---: | ---: |
| `test_ocor_dev_rem_0063.py` | 1800 | 2520 |
| `test_ocor_dev_rem_0063_part_2.py` | 2370,50025 | 3318,70035 |

Il primo supera 2.430 s anche solo per il minimo di 0,1 s. Nel secondo i 1.152 casi di `test_cycle10_generated_relative_root_behaviour_classes` costano in media 0,59523 s. Nessun numero di parti consente di ammettere queste due unità intere. La diagnosi deve poter dire che il minimo non esiste.

## Vincoli comuni alle due opzioni

- Conservare l’opzione 1 sui pesi, inclusi generatore `scripts/generate_campaign_weights.py`, file `scripts/campaign_test_weights.json`, soglie, provenienza, calibrazione, controllo locale e nelle parti, unione esatta e segnale di aggiornamento. In `scripts/run_qualifying_campaign.py` (320–394, 406–421, 527–566, 592–669, 870–889) autorizzare anche il raggruppamento specifico scelto sotto, soltanto nella partizione CI e nel suo calcolo locale. Lasciare intatto `partition_units` consumato da `scripts/run_local_lane_campaign.py` riga 196. Lasciare intatti Helm, gli altri moduli, selezione, ordinamento dentro la parte, diagnostica dei guasti, quattro matrici da undici, workflow, tetti e check. Minimo cercato fra i conteggi ammissibili da due al numero di unità incluse le riserve, verificando budget e isolamento. Se impossibile, rifiuto con previsto, quota non misurata, minimo assente e unità impeditiva se identificabile. Nessun aumento automatico.
- `reports/tests/test_kind_teardown_observation.py` righe 1178–1230 e 1336–1410 confronta i byte con `82b71d0db410bcdb8124e8ec8a8235631ecfa1fa`. Alla base `current_guard_failures({})` è vuoto. Con un commento dopo l’apertura di `MEASURED_WEIGHTS` oppure una chiave aggiuntiva a fianco di `partition_sha256` nella parte, il risultato è `bytes-82b71d0`. Autorizzare la sola normalizzazione inversa esatta dei frammenti di questa unità prima di quella di REM-0063, ciascuno presente una volta, con restituzione del supervisore SHA-256 `14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c`. Conservare tutte le prove storiche. Mutanti negativi per omissione, duplicazione, spostamento, commento, peso, timer, comando, gate e workflow. In `reports/tests/test_qualifying_campaign_guard.py` righe 727–775, 885–1044 e seguenti, autorizzare i nuovi casi della matrice, l’adeguamento dei soli dati delle fixture al digest e ai pesi, più le prove delle sole due eccezioni alla granularità, conservando tutti i casi e i negativi. Provare l’indipendenza dei gruppi con esecuzioni separate e confronto degli ID e degli esiti.
- `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py` righe 57–162 fissa il tetto per modulo e il PASS a sei parti. Sei parti da 1.800 s contengono al massimo 10.800 s. Autorizzare la riesecuzione integrale dei tre casi storici con gli stessi assert sui pesi e raggruppamenti congelati della base, riproducibili anche senza storia Git. Negli stessi casi aggiungere sul percorso misurato la verifica per unità, il rifiuto a sei e il PASS a undici parti, l’isolamento dei moduli 4, 5, 7 e 8 con al massimo 1.152 casi costosi per parte, la bijezione e l’ordine. Preservare i 53.597 casi originari, il loro digest e gli ID della raccolta. Nessuna modifica ai moduli che producono i casi.
- Tra le 75 teste ammesse, solo il test di budget è fissato, con SHA-256 `5cce1cfb33c975fdc67140ebfeeef112539e57a3c93b2e7aaa42cc475e806bd0` da `OCOR-DEV-0004-requalified-rem0072-f3bde98b8fe4` e `OCOR-DEV-0049-requalified-rem0071-786baeec93df`. Autorizzare entrambe le riqualifiche di sola regressione con i comandi del backlog, ingressi rimisurati, supersession delle teste effettive e nuovi record, log e tracce `OCOR-DEV-0004.requalified-rem0073.{json,log,trace}` in `reports/evidence/G0/` e `OCOR-DEV-0049.requalified-rem0073.{json,log,trace}` in `reports/evidence/G4/`. Aggiunte reversibili delle sole coppie nei due `MANIFEST.json`. Rimisurare al merge e fermarsi su altre teste. I pin fuori dall’insieme completato restano dichiarati nel contratto, i record di assurance restano storici.
- I quattro XML superano singolarmente 2.097.152 byte. Per questi ingressi e solo per essi autorizzare come deposito B2 la proiezione deterministica per funzione e gruppo (numero, somma esatta, massimo, digest del multinsieme delle identità, SHA-256 degli XML e degli ZIP, provenienza e risultati degli aggregati), verificata contro gli originali prima del sigillo. Nessun XML troncato o identificativo parametrico in chiaro. Rigenerazione indipendente dagli XML obbligatoria prima del GO. Se non più disponibili o se la proiezione supera il tetto, fermarsi. In `scripts/validate_ocor_development_plan.py` dentro `extension_paths` ammettere soltanto i percorsi nuovi indicati e quelli esatti del dossier `reports/assurance/OCOR-DEV-REM-0073-RCCAD/` (README, record, log e depositi testuali per digest in `artefacts/`). Assestare `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` col validatore. Nessun ampliamento per pattern.
- Contratto aggiornato prima del RED. Matrice completa, controlli per i due limiti inclusa l’uguaglianza, negativi sugli hash, tempo non finito, copertura e provenienza, gate locale, revisione preventiva, campagna completa, CI e verifica indipendente. Nessun credito qualificante per queste simulazioni.

## Opzioni

1. **Raggruppare per funzione nei due moduli.** Adottare i vincoli comuni. Per i soli due percorsi sopra, usare come unità tutti i casi con il medesimo prefisso del node ID prima della prima parentesi quadra. Nessuna funzione divisa. Con l’algoritmo di ordinamento e assegnazione esistente la simulazione dà 1.484,814495 s a undici parti, 2.078,740293 s dopo il fattore, e al massimo 1.152 casi costosi per parte. Minimo dieci parti su questa raccolta, undici in CI. Stima di quattro iterazioni ulteriori fino alla verifica.
2. **Usare blocchi consecutivi nei due moduli.** Adottare i vincoli comuni. Per i soli due percorsi sopra usare blocchi di 9.000 node ID consecutivi in ordine di raccolta, ultimo blocco eventualmente più corto. A undici parti il massimo è 1.484,787196 s, cioè 2.078,702074 s corretti. Anche qui al massimo 1.152 casi costosi per parte. A dieci il limite di tempo è rispettato ma due moduli costosi ricadono nella stessa parte, quindi il minimo è undici. Verificare anche la separazione fra due parametri della stessa funzione. Stima di cinque iterazioni ulteriori.

## Raccomandazione e impatto

Opzione 1. Il margine previsto è praticamente identico. Il raggruppamento per funzione conserva insieme tutte le parametrizzazioni e rimane stabile se cambia la posizione di un caso. La decisione riguarda solo questa unità. Nessuna modifica a requisiti, contratti del prodotto, record sigillati, `inputs/`, soglie di ammissione o claim. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.
