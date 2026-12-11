# OCOR-DEV-REM-0063-PARTITION-CACHE-GUARD

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI 0.170.0, modello ed effort non esposti alla sessione, OpenAI.

## Contesto

`REM-0063-AMMISSIONE-PARTI (2026-12-10)`, punto 4, richiede il numero minimo di parti con peso stimato non superiore a 1.200 s, salvo le parti con una sola unità. `OCOR-DEV-REM-0063-PARTITION-ALIGNMENT (2026-12-10)`, opzione 1, ammette la composizione dei tre workflow, dell'indice inverso e del guard `reports/tests/test_kind_teardown_observation.py`. `OCOR-DEV-REM-0063-0031-INPUT-DRIFT (2026-12-11)`, opzione 1, autorizza la riqualifica con ingressi misurati di `OCOR-DEV-0031`. Nessuna delle due opzioni include il secondo guard, `reports/tests/test_fuseki_archive_acquisition.py`.

Nel merge locale di `f953b0cd0cc50ed4434a92c6b5c98dc9085e4d73` nel checkpoint `7343d962ac62828feed3159c4d319c49e5e0eb19`, `collect_nodeids` da `scripts/run_qualifying_campaign.py` ha raccolto 60.165 casi. Digest della raccolta `685e51056395517c40252a0ccd25a79fd78b2f492496cb5ef504f98273976318`. `partition` restituisce, con sei parti, due parti con più unità da 1.442,0 e 1.441,9 s. Con sette, le tre parti con più unità pesano al massimo 961,3 s. Il peso massimo complessivo è 1.800,0 s, per parti con una sola unità. Il calcolo è lo stesso per i quattro job, incluso `conditional-infrastructure-0049`; digest della partizione a sette `ce9b1673ba1d686581f3f9d004f752b5e37e1c85754034ecd61704b5489cbd8e`. Il blob del supervisore è `41078d6862a56b02dfcefcddadec75f167f273d7`.

`reports/tests/test_fuseki_archive_acquisition.py:244-246` esige `[1, 2, 3, 4, 5]` e restituisce `0049 parts` per ogni altro valore. La sua prova diretta è a riga 281–283. Il workflow `.github/workflows/ocor-validation-closure.yml:370-374` esegue il modulo nella rotta completa, mentre la matrice del produttore è a riga 510. Prova di sola lettura: eseguire `route_cache_guard_failures` caricando con `yaml.safe_load` i tre workflow di `origin/main`, poi rieseguirla su una copia con i soli quattro array `strategy.matrix.part` sostituiti da `list(range(1, 8))`. Esito `origin/main: []`, copia `['0049 parts']`. SHA-256 dello stdout `97a1ab34fd3b54bb281834c3d163dd2532dc1524fd2fa8fc8011542cd84c1823`. `discover_records` e `select_most_recent` su `reports/evidence` della base non trovano alcuna testa che fissi il modulo Fuseki. Il merge di prova è stato annullato e la PR #722 resta a `ff8561a962b7f24c68d220981b9590e438fd9131`.

## Quesito

Si autorizza l'allineamento puntuale dell'oracolo della matrice 0049 nel secondo guard alla partizione già richiesta?

## Opzioni

1. **Allineare l'oracolo al conteggio misurato nel change set della PR #722.** Estendere `OCOR-DEV-REM-0063-PARTITION-ALIGNMENT (2026-12-10)`, opzione 1, al solo `reports/tests/test_fuseki_archive_acquisition.py:244-246`, per sostituire l'array esatto di cinque interi con quello esatto di sette. Rimisurare prima sull'HEAD di esecuzione. Se la misura non conferma sette, fermarsi prima di modificare il file. Conservare tutti i casi esistenti, i controlli su pin, chiave, ordine della cache, provisioning, checkout, percorso rapido e aggregazione. Provare nella composizione autorizzata del guard che cinque e sei parti, parti mancanti o duplicate, ordine mutato e un ottavo elemento restano respinti, e che il dato ammesso coincide con quello della matrice misurata. Ricalcolare l'inventario dei pin con il metodo già adottato. Se la misura rileva un altro task completato da riqualificare, resta la fermata già in vigore. Seguono riqualifica misurata di 0031, gate, revisione, nuovo run CI e verifica già autorizzati. Stima: lo stesso ciclo di riallineamento, con una prova mirata aggiuntiva.
2. **Parametrizzare il secondo guard con un conteggio esplicito fissato nel test.** Estendere la stessa opzione allo stesso file, per rendere esplicito un valore atteso `EXPECTED_0049_PART_COUNT = 7` nel modulo di test e confrontare la matrice con la sequenza esatta derivata da quel valore. Il valore viene dalla misura del supervisore, senza leggerlo dal workflow sotto test. Aggiungere nel modulo una prova diretta che percorra i casi di matrice dell'opzione 1 e respinga anche tipi diversi dagli interi. Tutti gli altri criteri, gate, inventario e passi dell'opzione 1 si applicano. Stima: un passaggio aggiuntivo per RED e GREEN della parametrizzazione e dei casi tipizzati.

## Esempi e criteri

| Produttore | Consumatore | Esito |
|---|---|---|
| `partition` richiede sette parti e il job 0049 espone gli interi 1–7 nell'ordine | `route_cache_guard_failures` e guard della composizione | Zero finding. La CI verifica ancora l'unione JUnit sull'HEAD esatto. |
| Il job 0049 espone sei parti, omette 3 o duplica 4 | Gli stessi guard | `0049 parts` o rifiuto della composizione. |
| La matrice ha sette parti e il passo di ripristino della cache è spostato | Lo stesso guard Fuseki | Rifiuto del passo di cache spostato. |

## Raccomandazione

Opzione 1. Mantiene un oracolo esatto indipendente dal dato sotto test e corregge il disaccordo fra i due guard. L'opzione 2 realizza la stessa proprietà con test locali aggiuntivi e un perimetro di modifica più ampio nel modulo.

## Impatto

Bloccata la pubblicazione di `OCOR-DEV-REM-0063` sulla PR #722. `OCOR-DEV-REM-0070` resta successiva secondo `RUOLI-REM-0070 (2026-12-10)`, punto 2. Il checkpoint RED/GREEN di `OCOR-DEV-REM-0067` è indipendente da questa scelta. Nessun aggiornamento di `inputs/`, record sigillati, tetti, timer, ruleset o claim.

## Disposition del PO del 2026-12-11

`OCOR-DEV-REM-0063-PARTITION-CACHE-GUARD (2026-12-11)`, opzione 2. Decisa per conto del PO, modello `claude-opus-5-5`, effort `max`. Il riferimento è il testo al commit `91290c5c9a267dbe666ab89d5a788f7231644aba`, SHA-256 `d9dd42e73a229c4948b598c58fa2d18b5679bca97b4afa733b5aa2dbc5a8a238`.

La decisione autorizza il conteggio atteso esplicito nel guard Fuseki e le prove dei tipi e delle matrici. L'attuazione riprende dalla testa locale registrata per la PR #722 e parte dalla nuova misura delle partizioni. Resta richiesta la riqualifica con ingressi misurati di `OCOR-DEV-0031`.
