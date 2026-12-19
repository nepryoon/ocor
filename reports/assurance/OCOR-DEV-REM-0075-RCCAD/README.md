# OCOR-DEV-REM-0075 — Strumenti di evidenza

## Contratto prima del RED

Inventario iniziale al commit `018c04106c8b0094253072518ef7d9ed6a0d1126`.
Codex (OpenAI, modello indicato da ASTRA-63 `gpt-6.3-astra`, effort non esposto)
ha eseguito la misura in sola lettura. Iterazione 1 di stima 3, ciclo 0.
Il PO ha adottato l'opzione 1 di FABLE52-EVIDENCE-TOOLS-VERSIONING il 10 dicembre
2026. Testo di Claude Fable 5.2 (Anthropic), PR #599, commit
`521d8fff1aa31f8b33b032a258f70dc2b4bec4d4`, file
`reports/development/decision_requests/FABLE52-EVIDENCE-TOOLS-VERSIONING.md`,
SHA-256 `abaa3c0ca26663d120843ce6573bcc547e3c554f92f33142dd90545384b0d8ca`.
La misura è indipendente dall'adozione del guard, ancora sospesa in REM-0074.
Prima dell'integrazione occorre rimisurarla sulla base aggiornata.

### Come ripetere la misura

Usare gli oggetti Git del commit indicato. I percorsi nella colonna «riscontro»
sono relativi a `reports/`. La riga è numerata da 1. Per ogni sorgente compare
un riscontro, privilegiando i JSON, poi il primo file in ordine lessicografico
e la prima riga. I percorsi sorgente relativi partono dalla directory del loop
`.ocor-codex` nella home. L'impronta è quella dei byte locali il 12 dicembre
2026. Solo un confronto con una copia autenticata dell'epoca può provarne
l'identità storica. Nessuno script citato è stato eseguito per la misura.

```bash
base=018c04106c8b0094253072518ef7d9ed6a0d1126
pattern='(/[h]ome/[[:alnum:]._-]+|~)/\.ocor-codex/[[:alnum:]_./-]+\.(py|sh)\b'
git grep -noE "$pattern" "$base" -- 'reports/evidence/*.json' 'reports/assurance/*.json' 'reports/development/*.json'
git grep -noE "$pattern" "$base" -- 'reports/evidence/*.log' 'reports/assurance/*.log' 'reports/evidence/*.trace' 'reports/assurance/*.trace'
```

Per ripetere il conteggio dei file usare `-lE` al posto di `-noE`. Il primo
comando applica il pattern D04 della PR #599 anche a development. Per contare
i riferimenti alla sola directory usare il pattern `\.ocor-codex/`.
Per i temporanei cercare anche `/tmp/[[:alnum:]_./+-]+\.(py|sh)\b` nei JSON.
Normalizzare solo il prefisso della home e della directory del loop. Separare
i file del verifier, quindi deduplicare per percorso. Prima di calcolare
`sha256sum` controllare che il file sia regolare e interno alla directory
attesa. L'assenza del file lascia l'impronta non misurata.

| Base | JSON con directory | JSON con script |
| --- | ---: | ---: |
| Audit F-10, `113f935cf6e04df460406a0b5dfea6949df6723a` | 351 | 79 |
| Base di questa misura | 438 | 98 |

Su 738 JSON, il secondo conteggio comprende 51 file di evidence su 518,
44 di assurance su 212 e 3 di development su 8. Il pattern ampio della
richiesta restituisce 105 file perché in sette casi supera lo spazio fra
un argomento di output e il percorso di un test del repository. Il criterio
per una citazione richiede che il percorso dello script sia un solo token.

- I 156 percorsi distinti dei JSON comprendono due ambienti del verifier.
  I restanti 154 hanno 140 impronte diverse.
- In 252 log o tracce si trovano 193 percorsi distinti. Di questi, 31 sono
  già nei JSON, 101 appartengono a `site-packages`, 7 sono copie di codice
  o test nelle directory di corsie e mutanti (`/repo/ocor-runtime/`,
  `/wt/reports/tests/`) e 3 sono fixture temporanee (`/bt-`, `/failpath/`).
  I 51 ulteriori sorgenti sono inclusi nella tabella.
- La misura complessiva comprende 205 percorsi e 188 impronte. Il nome
  da solo non identifica una versione. Il raggruppamento per famiglia
  serve a pianificare le prove. La destinazione di ciascuna variante
  richiede il confronto del comportamento.
- Applicando i predicati D05 della PR #599 ai file interi dei tre alberi
  si osservano percorsi personali in 503 JSON e 425 log, e possibili
  indirizzi in 7 JSON. Nessuna corrispondenza nelle 7 tracce. Sono misure
  sui file storici. Il controllo sulle righe aggiunte resta distinto.

### Matrice di accettazione per il trasferimento

Gli strumenti di produzione o confronto dell'evidenza entrano in
`scripts/evidence_tools/` in Python tipizzato. Per ogni variante collegare
il record alla riga sorgente e al digest, documentare dati d'ingresso, esiti,
codice di uscita ed eventuali effetti. Una variante condivisa richiede prove
differenziali. Identificare a parte le operazioni del loop e le sole fixture.
Le prove seguenti sono da eseguire dopo il RED.

| Famiglia | Caso positivo e oracolo | Caso negativo e osservazione |
| --- | --- | --- |
| check, produce | Ricostruire ingressi, raw, conteggi e manifest dagli oggetti Git del commit e da JUnit | Alterare un solo digest, omettere un caso o duplicarlo e verificare il rifiuto previsto dal profilo |
| ast | Confrontare lo stesso modulo ai due riferimenti, poi la copia di lavoro, controllando l'elenco delle differenze | Variare assert, raises, decorator e ordine separatamente. Distinguere le due modalità anche se il comando diagnostico esce 0 |
| supply | Confrontare file selezionati e risultati ordinati su un albero pulito e al limite di dimensione | Una violazione sintetica deve produrre il finding atteso. Verificare anche la soglia e la directory di output |
| spire | Su stack isolato controllare l'autorità attestata e il workload risultante | Zero, più agenti o dominio errato impediscono la registrazione. Conservare il limite di attesa della variante |
| scan, inspect | Incrociare il risultato con un censimento indipendente di celle, ruoli e percorsi | Togliere una voce, disallineare un ruolo o un percorso e confrontare il rilievo |
| run, ops | Separare la produzione di evidenza da orchestrazione, bootstrap e modifiche di stato | Un comando interrotto o un output incompleto non dà credito. Nessuna esecuzione automatica del testo trovato |
| Registrazione | Dal commit del record risolvere percorso Git e SHA-256 dello strumento, verificare la redazione prima dell'hash del raw | Percorso esterno, file assente, hash difforme, home o indirizzo personale residuo devono essere rilevati |

Esempio di confronto AST. La variante di REM-0051 confronta due ref Git,
visita in ordine assert e raises e seleziona i decorator di parametrizzazione.
Quella di REM-0059 confronta una ref con il file locale e ordina gli alberi
di tutti i decorator. Aggiungere solo un decorator estraneo alla
parametrizzazione distingue i due esiti. Analogamente fra i due script SPIRE
cambia l'attesa dell'agente attestato. Le quattro famiglie nominate dal PO
contano rispettivamente 21 percorsi e 21 digest per `check_evidence.py`,
6 e 2 per `ast_compare.py`, 4 e 1 per `supply_chain.py`, 9 e 2 per
`register_control_plane.py`, inclusi i riscontri nei log.

Dall'integrazione, ogni nuovo record cita lo strumento con percorso nel
repository e digest dei byte al commit. Sostituire la home con `~`, rimuovere
gli indirizzi personali, conservare quelli noreply ammessi e registrare
ogni sostituzione in `raw_output_redactions` senza riprodurre dati personali.
I file di stato correnti si trattano nel primo state sync successivo.
D04 e D05 seguono la progressione di FABLE52-ALIGNMENT-GUARD-ENFORCEMENT.
Rollback della fase di inventario mediante abbandono del branch separato.
Sigilli, gate e claim invariati. Nessun credito di requisito.

## Sorgenti da ricondurre alle prove

| Famiglia | Sorgente | SHA-256 osservato | Riscontro |
| --- | --- | --- | --- |
| ast | `dr-rem0038-consolidation/equivalence.py` | `42787c9e020f6bd9624433f47481128bae658cd7dcc48fcb41ce170074a9286c` | `development/EXECUTION_STATE.json:31938` |
| ast | `rem-0051/tools/ast_compare.py` | `7be3019502b14c94d6d742403eec7cf7dcfca63a113afa1cb6dc9abaa2c33b5f` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.json:1504` |
| ast | `rem-0053/ast_compare.py` | `1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db` | `assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.json:1695` |
| ast | `rem-0054/ast_compare.py` | `1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.json:1415` |
| ast | `rem-0054/iter3/ast_rename_compare.py` | `d6febcf2680d6cf0f59f819e3cda2515c1519a95f8feb5fed04c3e70f99823fd` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.json:1415` |
| ast | `rem-0057/ast_compare.py` | `1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db` | `assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.json:1142` |
| ast | `rem-0058/ast_compare.py` | `1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db` | `assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.json:1331` |
| ast | `rem-0059/ast_compare.py` | `1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db` | `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.json:1118` |
| ast | `rem-0060/iter6/ast_detail.py` | `15ed76b8db5f71ce31adeaff5ae950945d9aa734f8c8c136aa769cb1d71d0bca` | `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:1039` |
| ast | `rem-0063/cycle12/ast_compare_check_execution.py` | `182b0e6db9ce45d7ef263ce8077b0af80c1137fb2539aff3985ea065147d19ca` | `evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12.json:138` |
| check | `ocor-dev-0050-repair1/check_evidence.py` | `9a92e9eaf279d234cb2131be6dd1887cc06ba22f33923ba31ef48120bd287bbe` | `evidence/G5/OCOR-DEV-0050.json:532` |
| check | `ocor-dev-0051-repair1/check_evidence.py` | `42de96b82954381c3bbab1a66d4c7a025d5c991315c0c97ed34d77a759032322` | `evidence/G5/OCOR-DEV-0051.json:437` |
| check | `ocor-dev-0052/check_evidence.py` | `a17bb6e3e8479060fbc78844b4c9488e67cfd8e43aafc3af24b3c4bc1ea829a7` | `evidence/G5/OCOR-DEV-0052.json:432` |
| check | `ocor-dev-0053-repair2/check_evidence.py` | `de2be12ee6ec08bcfc4545bcb398cbe5e34138569639e7f6570b3b763aacbaf7` | `evidence/G5/OCOR-DEV-0053.json:474` |
| check | `ocor-dev-0054/check_evidence.py` | `28d12e8a6c2c9da11fc9c70a0b4cf11fcccd0cea1e7529db072f5f31f54c56e0` | `evidence/G5/OCOR-DEV-0054.json:399` |
| check | `ocor-dev-0055-r1/check_evidence.py` | `fd955fc45af021d6026b15757391f290412ae73fb18810f2044005e4e25d9617` | `evidence/G5/OCOR-DEV-0055.json:400` |
| check | `ocor-dev-0056/repair1-campaign-v2/check_evidence.py` | `72991c7a29c60708ab7c4d6542ad7002f6ce1d05f3adcedd5e7a494a0f934dd9` | `evidence/G5/OCOR-DEV-0056.json:774` |
| check | `ocor-dev-0057/campaign/check_evidence.py` | `b11f05e39d0d9b0c19e513aa5167a85205b6b724b65798a35b23a7d87b07b63d` | `evidence/G5/OCOR-DEV-0057.json:744` |
| check | `ocor-dev-0058/repair1/check_evidence.py` | `0c24c988b1bcdb0462a859c0adbeaede22fcb6e09535eab948878c0a790beef9` | `development/EXECUTION_STATE.json:83478` |
| check | `ocor-dev-0058/repair2/check_evidence.py` | `534fb02bd89d1d7630df8218b9ff33a57472e0e3c0ce49e4a0999eeb29d822d4` | `evidence/G5/OCOR-DEV-0058.json:728` |
| check | `ocor-dev-0059-claude/q/check_evidence.py` | `e3f771d68edeb8b9c27192ff4349b3b16e470d5b31fc89391eead0bf9f9b3705` | `evidence/G5/OCOR-DEV-0059.log:67` |
| check | `ocor-dev-0059/repair1/check_evidence.py` | `f2322e210f2ea250477161c7aed17d14b573ab6f7e4ff5dbda3404558a6ac076` | `evidence/G5/OCOR-DEV-0059.json:700` |
| check | `rem-0019-r1m/check_evidence.py` | `2f2c5fbff9be98424d0f61defdf1cb812fb2b0b1663a73af8f0ae8b33ddb0d3f` | `development/EXECUTION_STATE.json:29193` |
| check | `rem-0019/check_evidence.py` | `9058cd149123dc4bb20b6a21b9d8b3edfd6a3ba11dd0194e87d0c613337c6cee` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json:2863` |
| check | `rem-0020/check_evidence.py` | `5b7cd9a74f376733b467f1f151ad72dcab04e6203793b4c3ebb1a39b213e253f` | `assurance/OCOR-DEV-REM-0020-RCCAD/OCOR-DEV-REM-0020.json:580` |
| check | `rem-0021/check_evidence.py` | `4e9d3eee48e2457b3dbf0bb1170f60574f8209516826d0d2aba33138c930e7e7` | `assurance/OCOR-DEV-REM-0021-RCCAD/OCOR-DEV-REM-0021.json:524` |
| check | `rem-0024-impl/check_evidence.py` | `e2db035d8598aa11988b7309a1b03f35bd85e95ba2362a0d76428746a3e152c2` | `assurance/OCOR-DEV-REM-0024-RCCAD/OCOR-DEV-REM-0024.json:510` |
| check | `rem-0025/check_evidence.py` | `306c377ed611124e0f05b2b0ea87e473346c5a02374abe2535007488d519f5ca` | `assurance/OCOR-DEV-REM-0025-RCCAD/OCOR-DEV-REM-0025.json:503` |
| check | `rem-0026/check_evidence.py` | `8589276d65e76e79ec14bc4651b360aa1dac8096e0c2da2d09c034507ee45417` | `assurance/OCOR-DEV-REM-0026-RCCAD/OCOR-DEV-REM-0026.json:513` |
| check | `rem-0027-r1/check_evidence.py` | `ae9ce117a66367f0ab52124433c84d7953b1da479654c401b045538be804f15c` | `development/EXECUTION_STATE.json:98917` |
| check | `rem-0027/check_evidence.py` | `990527f98e11ba1eafef417fa47e5cdd0fb3339288a64eeaddc41ec60187f7c8` | `development/EXECUTION_STATE.json:98859` |
| inspect | `fuseki-identity-20261008/finish_qualification.py` | `88c09f18fb857843d49de4de60308cf5851a255558e3e282b92dceafe172fba2` | `assurance/FUSEKI-LOCAL-IDENTITY-20261008/qualification.log:1234` |
| inspect | `infoa-audit-20261012/probe.py` | `c14b939e09193667d2a8ea7c0e724df243c55d526f2042d5113bd5a3f3b3ceab` | `development/EXECUTION_STATE.json:98438` |
| inspect | `infoc-audit-20261012/probe_c5.py` | `d8a619866382d41f93542607aa898331558758f808ed8bcd6f463475c1461dce` | `development/EXECUTION_STATE.json:98600` |
| inspect | `infoc-audit-20261012/probe_c8.py` | `fa02e6ff0109367130427d6a99efef907b25f33dd5665959913242516029bf75` | `development/EXECUTION_STATE.json:98773` |
| inspect | `ocor-dev-0051-repair1/campaign/mutation_probe.py` | `76805faa60ffc7b1fba70528994822b41fd7cc79f1bca717747ba760dd425fce` | `evidence/G5/OCOR-DEV-0051.json:146` |
| inspect | `ocor-dev-0052/mutation_probe.py` | `a64f0fb50c776f6043c36e655766db5049ca323dd94874d42380d314b769718f` | `evidence/G5/OCOR-DEV-0052.json:74` |
| inspect | `ocor-dev-0053-repair2/mutation_probe.py` | `19eed033499af33e8354ba99e09b2ded83b55825bc7efbb6a023ae44fe6e48e0` | `evidence/G5/OCOR-DEV-0053.json:140` |
| inspect | `ocor-dev-0054/mutation_probe.py` | `5c07c5bb62fe1b82c662baf835c5c9d15efa1e3e22124bf7b536cd9f608ff3a2` | `evidence/G5/OCOR-DEV-0054.json:74` |
| inspect | `ocor-dev-0055-r1/mutation_probe.py` | `1942358be09cfb4c9689687646b405ddf4d062803bea0aa2fb8c5a05933aad7b` | `evidence/G5/OCOR-DEV-0055.json:74` |
| inspect | `ocor-dev-0056/repair1/mutation_probe.py` | `6adc91b060d2b1f69ab1fa8c7222fe6aeccd62757b21486cbe8a9c9b01d1e67e` | `evidence/G5/OCOR-DEV-0056.log:69` |
| inspect | `ocor-dev-0058/repair2/mutation_probe.py` | `a1ca988489126e7cf47e832d2f8c0ac695d7f14bcd77d59bbe8ede977cd2d1b9` | `evidence/G5/OCOR-DEV-0058.json:137` |
| inspect | `ocor-dev-0059/repair1/mutation_probe.py` | `0de9938219feaf430e14f5d0f3409e62804206462a95a3b8bfaaa0de21035fee` | `evidence/G5/OCOR-DEV-0059.json:138` |
| inspect | `ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py` | `a75a106f44eec739a18ce9aa8b880b6c495d8dfea1ad1fda875c8d8bb668b7e9` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:607` |
| inspect | `ocor-dev-rem-0069/pregate-eaae5f0/record_exit_read.py` | `8824cd1e0b5c159d736b4e03a26e49c13eed3a0c4caf13d36e626185e2b84fa5` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:1792` |
| inspect | `rem-0019-marker/red_oracle.py` | `dcd6da6c93174dca1ebfa637dff9d2fdb5afd663c2b254105b8d5d98e345a0f1` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log:597` |
| inspect | `rem-0019-r1/inject500.py` | `dcee7743cca046e1f94edc0bac203757bf501657a78ab980048737dfe7519841` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log:600` |
| inspect | `rem-0019-r1/modules.py` | `033ee2b6b02632edbaf9e1c71c75b7b676bf16ca56e506a273b9e96f8d30197d` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log:597` |
| inspect | `rem-0019-r1m/require_full.py` | `3b56d3afa1232a5ae1c8c6de0d8142415ee03ffc957eabb3803f3381b4ec4926` | `development/EXECUTION_STATE.json:29337` |
| inspect | `rem-0049-r1/backend_down.sh` | `3eb62739da9a15b3ddc9beaedf50189017383e9e1b35ed8edfdf8798c3ee5258` | `development/EXECUTION_STATE.json:111570` |
| inspect | `rem-0056/iter2/memsample.sh` | `3ce411df9bd9984be5a759ae8e2676a019de28ef10001bfdff60feb807f994a3` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:127` |
| inspect | `rem-0056/iter2/ratelimit.py` | `873678663953c9c25c359e37641466a01e8c064441a843bf04221cd91c3cee85` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:128` |
| inspect | `rem-0068-ciclo1/proto/final_typed.py` | `08cafc6be06bec16b611a4fee0e7f46331fad5c73e7b072149a514a7ababb1ee` | `development/EXECUTION_STATE.json:4577` |
| inspect | `rem-0068-ciclo1/proto/variant_convention.py` | `5336309e4c39d007c8fa3e723c2bf01fde6834b94b64f541deb451da46624794` | `development/EXECUTION_STATE.json:4577` |
| inspect | `rem-0068-ciclo1/proto/variant_union.py` | `fe3ab43adc12396bdc9c4c18bf880aff435dec96caf0e05d61d10f5e3c48f24b` | `development/EXECUTION_STATE.json:4577` |
| inspect | `rem0017-offline-diagnosis-20261012/analyze_core.py` | `37b32902aaabfcd24ab4d474cc52c9e6f4d3c67e95da5d2aa273282530d67a80` | `development/EXECUTION_STATE.json:92646` |
| inspect | `rem0017-pin-rebalance-20261015/check_workflow.py` | `d4e939ac32e43dd22ce77729d527d0b87f65635bb9e5c39a21a3865003cc2f66` | `assurance/OCOR-DEV-REM-0017-RCCAD/pin-rebalance-20261015.log:786` |
| inspect | `rem0017-realign-20261009/phase2.py` | `d6e1c84899bc5d5aec38872d6c1bd7fa9f31327cbb554af03e441354cb3e1d29` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-realign.log:7310` |
| inspect | `rem0019-assembly-20261014/check.py` | `5767440f0cfb4ae96280419dd69d494e0bff16e1bf8f87c071fa2e14f962ec51` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json:6500` |
| inspect | `rem0019-assembly-20261014/check_clean_clone.py` | `cf6327f7178380d826b0146cc9222c76932fe4a4979053681cff0634e4fd3cf5` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json:4455` |
| inspect | `rem0019-codex-20261012/test_watchdog_removal.py` | `1c00e26a4c39c99cca3a03a36164b0ccc9fce70c6dd1180b84dd5ac36b38c0eb` | `development/EXECUTION_STATE.json:92776` |
| inspect | `rem0019-kind-fix-20261013/test_fixture_cleanup.py` | `e6b0bf5c224c3c3aad8aa299db6d04d04b81f5c28d6a397702a35a416e1640cb` | `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log:551` |
| inspect | `rem0019-resume-20261012-attempt5/modules.py` | `db2b698aa012d4228dcceb62b3f2316b8a5c6b31be7642b01eb1403c327371b1` | `development/EXECUTION_STATE.json:28984` |
| inspect | `repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py` | `8e7181f15726636732a96a14933a6f20cb3d092f74a4e8a8027493fc14ae56df` | `development/EXECUTION_STATE.json:26688` |
| inspect | `repair0049c8/red_probe.py` | `fe9353cdfc0ebbb5fd89a3a42c92fcabe9fc0ad0880dab7eff5b6b569b6c5d82` | `evidence/G4/OCOR-DEV-0049.json:1238` |
| inspect | `repair7/check_candidate.py` | `31b1e037d7884d34439af07c9375cecb8a2bbc9d8f15594a8962a0d3495fef47` | `evidence/G4/OCOR-DEV-0048.json:2385` |
| inspect | `rvw03-audit-20261012/probe.py` | `350797f5344adf50a23f61c93dc7cace9374a8c66283f9e6797c2571c15593ec` | `assurance/OCOR-DEV-REM-0024-RCCAD/OCOR-DEV-REM-0024.json:611` |
| ops | `guardia.sh` | `cc950fed1a2b36b35fc1a00a5753ee10927f62943d62c1c272cb06e739bced4b` | `assurance/OCOR-DEV-REM-0037-RCCAD/preimplementation_measurement.json:88` |
| ops | `integrate-rem0056-20261108/apply_register_patch.py` | `a5221d6a910a8503725b1a611f1dd227421150cba6ca96c14f1c0f1a5b739d11` | `development/EXECUTION_STATE.json:116310` |
| ops | `rem-0019-r1m/build_request.py` | `78b6ba16c4ca9f99aa3916184c3fb8db18e4dd576ccfb11607010ec5c543850e` | `development/EXECUTION_STATE.json:29189` |
| ops | `rem-0019-r1m/cleanup_full_owned_volumes.py` | `b16dccbffb1a50bd0f214b3715d289e243743012530ed5235c295558b7da6d1c` | `development/EXECUTION_STATE.json:29197` |
| ops | `rem-0019-r1m/state_sync_hygiene.py` | `7c5070e2af6efefed40b0771eec821b655b430ca0190251d3729b5f04b71f5aa` | `development/EXECUTION_STATE.json:29349` |
| ops | `rem-0068-ciclo1/options/apply_option1_tests.py` | `e64036bc4605b30bb698670ed845d27c958a103c29f00b53e441f126ad248fc4` | `development/EXECUTION_STATE.json:4577` |
| ops | `ss-ncp-plan-20261030/apply_patch.py` | `b310c56780c13bf410b72510b9549e8a7fcdd043549aadccea475c9bb6f72675` | `development/EXECUTION_STATE.json:32177` |
| produce | `ocor-dev-0061/build_evidence.py` | `2c67899efb3b8c1ff86b3cc2bc0007f3db89a065ae36efa7538c7c422700bacc` | `evidence/G6/OCOR-DEV-0061.json:672` |
| produce | `rem-0019-r1m/build_evidence.py` | `f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd` | `development/EXECUTION_STATE.json:29185` |
| produce | `rem-0019-r1m/complete_qualification.py` | `2c5aafdbe97ffa99b2de7dd3afa1699107bc7752e409870616762f410d63a011` | `development/EXECUTION_STATE.json:29201` |
| produce | `rem-0019-r1m/qualification_reports.py` | `7a70f0e354b821e32cc30d77bb78c417a36fefdb61cb60b3d70ddbd757263f61` | `development/EXECUTION_STATE.json:29333` |
| produce | `rem-0049-tools/build_evidence.py` | `01f646046f909ec1d44107cc30e281356b5feb9649427f8178e563542aea2654` | `development/EXECUTION_STATE.json:111560` |
| produce | `rem-0051-r1-tools/build_evidence.py` | `0fedf2836c228db987eb3a90a1c6dca2653f97706819802fa1cd0c5cc8a1c82f` | `development/EXECUTION_STATE.json:112630` |
| produce | `rem-0051-r2-tools/build_evidence.py` | `8a0d7e684a76600c6157a15126ea3549d4761fbf7ce8e1dc2b728168fb07b782` | `development/EXECUTION_STATE.json:112734` |
| produce | `rem-0051-tools/build_evidence.py` | `f7f3750de95a2bd5fd944bb5bf9b07565c19dcc6204cef217a941aef6d5a447a` | `development/EXECUTION_STATE.json:112200` |
| produce | `rem-0052-tools/build_evidence.py` | `6b9385384dc284099fa7a72d15e1f6b5de18bccce17b20e3655ecc74a247d04d` | `development/EXECUTION_STATE.json:113100` |
| produce | `rem-0053-tools/build_evidence.py` | `1542cea52cbb948c49b978b742d27e15689573b73add93ec115c688acabdf7d9` | `development/EXECUTION_STATE.json:113860` |
| produce | `rem-0054-tools/build_evidence.py` | `a81b92ef2b502d1f63e2585d90de52d5c5d108079fda089a874b519d423edfc4` | `development/EXECUTION_STATE.json:114547` |
| produce | `rem-0054-tools/build_evidence_cycle1.py` | `5022d4ba50e42bebc9a420cef3811dd39c51b5403dce47830c93d32ad5423a6c` | `development/EXECUTION_STATE.json:114664` |
| produce | `rem-0068-ciclo2/record_cycle2.py` | `b0a71d3e95b2d5bef0d3513b6e97df8f35679a00c8874ddda7c4b2bf2bd85657` | `development/EXECUTION_STATE.json:23808` |
| produce | `rem-0071/cycle0-disposition/seal.py` | `5f58e547971b91605dc34c01567aefa1c49853f0b3a20864dc3656e5697292ce` | `assurance/OCOR-DEV-REM-0071-RCCAD/OCOR-DEV-REM-0071.json:1608` |
| run | `fuseki-identity-20261008/full_main.py` | `bdfd2e7a811f6e889cba75ce8623c663e63e9e24ac8604c0d5f1d4d8b394598b` | `assurance/FUSEKI-LOCAL-IDENTITY-20261008/candidate.json:170` |
| run | `fuseki-identity-20261008/qualify.py` | `b25e3580e6db4ddfa626e95aba782ea781ae00c18b9bec88a8eea34000ae7e73` | `assurance/FUSEKI-LOCAL-IDENTITY-20261008/qualification.log:1095` |
| run | `rem-0019-r1m/full_after_isolated.py` | `11632ab4293913b6d40431d438ba59bc1c3a022cb0496ba992747058e7eaad25` | `development/EXECUTION_STATE.json:29257` |
| run | `rem-0019-r1m/full_resource_audit.py` | `670d152d7769bcadf8e936e744d4d6118aa9b09a18082803a2cd211f4e8c89b1` | `development/EXECUTION_STATE.json:29261` |
| run | `rem-0019-r1m/gates.py` | `33f3998e331065eb8f93217eed7ed7bfc5adea7b06d831dd17cfcf9433bd29a5` | `development/EXECUTION_STATE.json:29277` |
| run | `rem-0019-r1m/hygiene_state_gates.py` | `b5fb3ea8f00a17c15e7d526947aa307e24bfed82ce13075fc19e11c6aacdbc2e` | `development/EXECUTION_STATE.json:29289` |
| run | `rem-0019-r1m/hygiene_watch_state_ci.py` | `ee7e624ba798a2727ba91bf9d97cd102983a7d39b14b9db07658e94aa9c90222` | `development/EXECUTION_STATE.json:29293` |
| run | `rem-0019-r1m/prepare.py` | `d3df4f23d43fd8bc1d36a63e7fe98aaac99696eec140fec152c8dc7065a1732c` | `development/EXECUTION_STATE.json:29309` |
| run | `rem-0019-r1m/run_nodes.py` | `9487bc76b3406a91178f5e8bbc724187818ce2c3ab77254818a985cc01828b58` | `development/EXECUTION_STATE.json:29345` |
| run | `rem-0047/pregate_unit_iter7.py` | `79b4cdc0dfe9f11e7b7f7dbff83b03e5b2b88f19c99b350c67c91b7ef342b184` | `development/EXECUTION_STATE.json:110652` |
| run | `rem-0048/pregate.py` | `08056f1933df77d8d60b25814b5d71e7ae59c45031ec2e34f560ed6ae16b7249` | `development/EXECUTION_STATE.json:110849` |
| run | `rem-0049-r1/redgreen.sh` | `047433fbe260543519f0f7692892222e8f3ea145684d8163cb0dd75dd9ed029e` | `development/EXECUTION_STATE.json:111448` |
| run | `rem-0049-r1/redgreen_p12.sh` | `06a1fc6f0bb85c8bea1a7b67a86d32e21da94f99d76b79a68a372137f31386fe` | `development/EXECUTION_STATE.json:111447` |
| run | `rem-0049/pregate.py` | `881c5b7c7a2bdb488b066496cfb2e533ce1faa8ba0969d213963356dcbc193c0` | `development/EXECUTION_STATE.json:111326` |
| run | `rem-0049/pregate_candidate.py` | `1cf3f726b7ac97d191986ce22f5c660a6759eb4407334af067faa3e7e914f946` | `development/EXECUTION_STATE.json:111332` |
| run | `rem-0050/pregate.py` | `245a1aa06edd1e1398ddcf196a858b7ed5ee1d37387ae2c7ca6d69ef5a54ad31` | `development/EXECUTION_STATE.json:111828` |
| run | `rem-0050/redgreen.sh` | `01f853bcefa93aa788d99b9a750c96d051316c0966b085025626e81bffc2345c` | `assurance/OCOR-DEV-REM-0050-RCCAD/OCOR-DEV-REM-0050.log:118` |
| run | `rem-0051-r1/pregate.py` | `a95315f373b62d0e64995356566eddfe8af47c6b8b0761c2847c7abab99f0aac` | `development/EXECUTION_STATE.json:112674` |
| run | `rem-0051-r1/redgreen.sh` | `98538e009c3290b12e9972271058d7b5a2b4ad3f7220f2d3343089d2e499e983` | `assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log:127` |
| run | `rem-0051-r2-q/qualify_run.py` | `4161efd0d852212fefb30f1b71e44379ef13a1b06d6d714dd893eb5f43a8000e` | `assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log:52` |
| run | `rem-0051-r2-q/run.sh` | `68df6449e6d29625e0455d4392ddc709b0965469cd44706b8be94fca86af4dca` | `assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log:51` |
| run | `rem-0051-r2/pregate.py` | `4e33d8dcb831334358db134eb2191f5b7473656eeaeb6ffff3db9886ce0aa9b9` | `assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log:126` |
| run | `rem-0051-r2/redgreen.sh` | `6a3def0490e852ab7bc285e81863149852d666a4eedf04cb64731bc483731049` | `assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log:129` |
| run | `rem-0051/pregate.py` | `663b3f8412b2363cba785ed29fbc17387fc45f6de4d2d94f9182af7a24221611` | `development/EXECUTION_STATE.json:112538` |
| run | `rem-0051/redgreen.sh` | `093e285bef991fd90886a958701e42ee67202ed1c10cf5361083d5f9cb4a5572` | `assurance/OCOR-DEV-REM-0051-RCCAD/OCOR-DEV-REM-0051.log:130` |
| run | `rem-0051/redgreen_root.sh` | `6e7bb2a4f6004d5f3b4d3996f2da22f06a4835c400baf6bd8e0f9919e8c90e9c` | `assurance/OCOR-DEV-REM-0051-RCCAD/OCOR-DEV-REM-0051.log:145` |
| run | `rem-0052-q/qualify_run.py` | `89e394e6b21397180090540952aed8b27b31033ed3b02061d26244736f15d01d` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.log:75` |
| run | `rem-0052-q/rerun_c.sh` | `fbd2e6bb95d3a2ef8dcd863ac442bb4b425b432800645a66167090bd68f3e157` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.log:76` |
| run | `rem-0052-q/run.sh` | `1a5903b01121bca964745138d6491317e892ea4194228e879aff499f5c9f8bc4` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.log:74` |
| run | `rem-0052/iter8/pregate_unit.py` | `e80f2ed0aacc177cd6efd9caf7d0e03d9743069f3a41e725919e8d0dd473fa0d` | `development/EXECUTION_STATE.json:113386` |
| run | `rem-0052/iter9/pregate_cand.py` | `8125c97c4f22acb70a06bf65ffebb5a19d53101089897b6ca63a7bafc1a1dd59` | `development/EXECUTION_STATE.json:113393` |
| run | `rem-0052/redgreen.sh` | `8b5bd3cbb4bbf573a2bbea4c5478882a4d75340c79d2c4d5303bf489c7306bb9` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.json:3881` |
| run | `rem-0052/redgreen_root.sh` | `fcf0c7193f968903685fd73440aba8c96b2ba7c5ea070990369ac2f932f76106` | `assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.log:154` |
| run | `rem-0053-q/qualify_run.py` | `c131232e1c7c26d6d72b9be928215b7f01280ffc4f0ff0aaff3db2f16d06f7d1` | `assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.log:73` |
| run | `rem-0053-q/run.sh` | `520cfa455c68eb0672626c5fe494d4bffb6dd2bee033beaa08105fb6197728c1` | `assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.log:72` |
| run | `rem-0053/iter10/pregate_cand.py` | `a9e2fc590f2d01bfc2640e2f7ffad6cc7f4b0ad9fea4927b7e3476c0ce8befca` | `development/EXECUTION_STATE.json:114050` |
| run | `rem-0053/redgreen.sh` | `4ddb07588bed24ca297d03491fbe2e1c9bed17a241d6c96ab85986cae8c6aae8` | `assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.json:4684` |
| run | `rem-0054-q/qualify_run.py` | `44782316eaecd60d58561a2dc2a9361df3e3ad231eb25be87de7a38ce02d0121` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.log:62` |
| run | `rem-0054-q/run_cycle1.sh` | `842eb24feb8e9a040212f965b677f2559b1e08d482490e2a6cd1dc5174e4dab1` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.log:63` |
| run | `rem-0054-q/run_serial.sh` | `7a3a6d0e8512122c181d144a5980096ff7325ddeecb77d7df46216d11bbf53f4` | `development/EXECUTION_STATE.json:114549` |
| run | `rem-0054/iter10/pregate_cand.py` | `c0680287f2b78ffb35413b9037bfd4013b15a62c6ecf047aaf17e58be637e68d` | `development/EXECUTION_STATE.json:115021` |
| run | `rem-0054/iter8/pregate_cand.py` | `bc8c9312df8fc061e76c759f58d3af8f7630c6b523384c10cbd8dcf83563c6a0` | `development/EXECUTION_STATE.json:114922` |
| run | `rem-0054/iter9/pregate_unit.py` | `b864b09aa2bf8174216a4090fa9f207542ae7ba1b2582549696130d631c4a62a` | `development/EXECUTION_STATE.json:115015` |
| run | `rem-0054/redgreen.sh` | `ae6e219f4342d24202bfad5a66c4ee36fb0f7aea2b7c9c32ba1360a5d38b36bb` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.json:4379` |
| run | `rem-0054/redgreen_ci.sh` | `4ed4da4d09618041e508f990f0d56101cf368f0d5a3a2c49e4c5e46befe811ce` | `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.log:124` |
| run | `rem-0055-q/qualify_run.py` | `83319b0d6efaab4a0fca8b9565b724695909aa78df07575241626f3c5046be11` | `assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log:68` |
| run | `rem-0055-q/run.sh` | `992d0c52f97198dedbb1af5f62b63743f568a8ed862abad8dc3fbc8985a5d866` | `assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log:67` |
| run | `rem-0055/iter2/pregate_unit.py` | `0a0cd1904bfb4fd3f126b0bfbdc09e5c5cb12a8212895ff5e49e940c86adf7a1` | `assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log:118` |
| run | `rem-0055/iter2/rg.sh` | `d40f14723a899fd28b59eb85d49ba7be0082a7dfcdc4431aca3123b862b3908c` | `assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log:123` |
| run | `rem-0055/redgreen_ci.sh` | `23146efd02c2e8cb26ebb7351d8ec25a7cfb62f7de7ac1456a0e18a6bf79a8c8` | `assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log:119` |
| run | `rem-0056-q/qualify_run.py` | `a9aa83fcb410ce92c526fc83c39260ef80d08a558af99d39378fe4bab49a21be` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:126` |
| run | `rem-0056-q/run.sh` | `10a3964ea70047d80272c27d5c233928a4e893413f0bc936f989cc927d4297e3` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:125` |
| run | `rem-0056/iter2/pregate_unit.py` | `7dc7f720f6bbc964c77a2af7b28ed8293b9a4b44df9398978b743fa8f3a86b9c` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:179` |
| run | `rem-0056/rg.sh` | `822e0f125e4c78c54256e951adf2ed81268503e7c5ae2c3a80db7986632d0227` | `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:180` |
| run | `rem-0057-q/qualify_run.py` | `6c13dfcd0869a7d6bdb605dc9cb750ed9132f33951a4fde35ed218c3d5016354` | `assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.log:67` |
| run | `rem-0057-q/run.sh` | `98a6823b9f51b34a10e404c0e0aa775cef0426ea15720fcfde239b0a671ca763` | `assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.log:68` |
| run | `rem-0057/redgreen.sh` | `d96563df214d186e23eb552005649114d9f65cad6cfcb4853bfe70dee60ddd44` | `assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.json:3522` |
| run | `rem-0058-q/qualify_run.py` | `6e1cbcce9f2051ee3fa047111eafb61714541e387b09804dff71aa0d020494e2` | `assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.log:67` |
| run | `rem-0058-q/run.sh` | `e289f04ff1bbbc85642ef9c0f802ebc739dbf40c067f28cc81f5538a86cede76` | `assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.log:68` |
| run | `rem-0058/redgreen.sh` | `07620690143b877ad4ee0d229d13c900525d95b3d101b09438e03c54e3d1ed75` | `assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.json:3899` |
| run | `rem-0058/redgreen_ci.sh` | `0cc597eeb49be40dd3f61ad503cb87eac7faa050454a4d7f4884acea750983f7` | `assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.log:143` |
| run | `rem-0059-q/qualify_run.py` | `a6b1e1ef4b111a28a656f9ef1c35ac0e40051f0f5a78f2ebc04cb0d826b785f8` | `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.log:67` |
| run | `rem-0059-q/run.sh` | `9e660c6e740129f9e9e83392a16297eae1c08b96ae4de6e507a2f6f185b439aa` | `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.log:68` |
| run | `rem-0059/redgreen.sh` | `c71090d9ea13e8e6bd686874347b9a211258e82ebaf3cf9e54ec473d38f26198` | `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.json:4869` |
| run | `rem-0060/redgreen.sh` | `dca18a2866001050b20ea6b5fc0cc2e675aa9c4942f909e4f747c6ce1a3800dc` | `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:4594` |
| run | `rem-0063/pregate.py` | `36dad89fe9686405dc00204712673e52e700ce2dd8f431bc415ea32405220088` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:6579` |
| run | `rem0017-archive-resume/campaigns.py` | `a5c363e7326430ed3e12e97c21fd340ad1cbff26b807677ea1e0f11f21e85af2` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-archive.log:18` |
| run | `rem0017-archive-resume/fresh-runtime-retry/campaigns.py` | `1517ddbc6edf8fbf155633adbb8b40d8b7c0db52ad0594a579ffb45332a5c44d` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-archive.log:16458` |
| run | `rem0017-archive-resume/initialization-qualified/campaigns.py` | `a5c363e7326430ed3e12e97c21fd340ad1cbff26b807677ea1e0f11f21e85af2` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-archive.log:25528` |
| run | `rem0017-shard-20261009/local_parts.py` | `f9c76468d9677a88e84333e9fea2f4dcde31495d8e38d11fa5aa9cc5324215bf` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-parallel.log:18311` |
| run | `rem0019-resume-20261012-attempt4/watchdog_safe.py` | `745d4092d633e6d929d2d1fd3c38c70814db2aa5ba0faa6c8a9003b82a7ca721` | `development/EXECUTION_STATE.json:92796` |
| run | `rem0019-resume-20261012-attempt5/campaign.py` | `f80aaab421e8b888c7a5a75573e6356e37e8e0ff3974568214fe4fdaa59e3a9c` | `development/EXECUTION_STATE.json:28981` |
| run | `rem0019-resume-20261012-attempt5/driver.py` | `57a09ab2b0b632720691c2c9533ccdefe774a18869744378cfe24335b9401e90` | `development/EXECUTION_STATE.json:28982` |
| run | `rem0019-resume-20261012-attempt5/prepare.py` | `2dda0baa6e9a00e6e9c4eb4d13794481de705637381f448c0e020aa95210577c` | `development/EXECUTION_STATE.json:28990` |
| run | `rem0019-resume-20261012-attempt5/run.sh` | `5298bb9acda07e7a9490e866be9271def6e9b68dbcb75a59fe47c01c4c10d2d2` | `development/EXECUTION_STATE.json:28991` |
| run | `rem0019-resume-20261012-attempt5/run_nodes.py` | `1dc683fa31e91c03605a047a7ce427afd2d0a0cb4b549cbf07c3922a3581419d` | `development/EXECUTION_STATE.json:28992` |
| run | `rem0019-resume-20261012-attempt5/watchdog_safe.py` | `14a233be67df4d584e1ee1c88c18c67c3da0d0fdeeb61a2ad43c0cf8ab8f9d43` | `development/EXECUTION_STATE.json:28993` |
| scan | `rem-0046/build_reverse_index.py` | `743d76a504972665e270a7f2d0788e80ab8364a7afec1e272daf58be72756a1b` | `assurance/OCOR-DEV-REM-0046-RCCAD/OCOR-DEV-REM-0046.json:1738` |
| scan | `rem-0059/iter9/cell_scan.py` | `b01b28f56d17bcbd2a1a302c88f27156495bc5cd0939b7817630dc680cc6ce8d` | `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.json:1771` |
| scan | `rem-0060/iter2/registry_check.py` | `66d9a300c91241acdf38dd0352ba232156b135fed15903c56ef91061476831af` | `development/EXECUTION_STATE.json:2987` |
| scan | `rem-0060/iter6/cell_scan.py` | `9cc2f9a5565016f830ec2a0ad5298b70701ec40c8d09e1b4489ea0979b235eb6` | `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:1366` |
| scan | `rem-0060/iter6/coherence_scan.py` | `fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff` | `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:3060` |
| scan | `rem-0062/allowlist_precheck.py` | `9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117` | `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:35` |
| scan | `rem-0062/path_inventory.py` | `ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c` | `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:567` |
| scan | `rem-0062/scan_self_check.py` | `8b5aa4d11db493a549296409210be83ebe603f765a6cf70e3f7f3ce46ef11a1e` | `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:3` |
| scan | `rem-0063/cycle10-contract-final/scan_roles.py` | `0cd2211dab63b4a1b6b51184e7eac9877a1c2debc886957b16f035a039b0cada` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:6118` |
| scan | `rem-0063/cycle10-phase-a-review2/scan_roles.py` | `75dde34a23472632846b3636207fb8490e9dc361342e8bbfa59117f081401320` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:5794` |
| scan | `rem-0063/cycle11/role_scan_cycle11.py` | `81e7a6fa12c51817d443782a168aa42f66e0910690dbe50b62873d3d3dda7119` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:3977` |
| scan | `rem-0063/cycle12/role_scan_cycle12.py` | `fe35ddddbf5ce27a174e2958281c356edaaf6eed2e74ab5670fb406cea184ae1` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4004` |
| scan | `rem-0063/cycle12/role_scan_cycle12_review.py` | `da00cc69e6c8bb8abd4558392267a0d59e7eac1d14a99328cb856e9a825c8db5` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4031` |
| scan | `rem-0063/cycle12/role_scan_cycle12c.py` | `6a0fc24d6d67c3661113da0d58c980da41266ba16a0f28f1ac980ef65b5e4041` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4058` |
| scan | `rem-0063/cycle13-review-fix-20261120/registry-check.py` | `7d5a5aa333740523a5d55557012b247139fc512d7fa40536c4e0e6e473913762` | `assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json:1989` |
| scan | `rem-0063/cycle13-review-fix-20261120/role-scan.py` | `d737d7ff5efa0ded69541d7d266e1a8a74744c0083b24e8c33483edf958803ba` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:1034` |
| scan | `rem-0063/cycle9/cell_scan_cycle9.py` | `8117a7e1a599ed05bb5cc3e04bd2746afcde9644bf78130f59b408da282ea305` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:1007` |
| scan | `rem-0063/cycle9/role_scan_cycle9.py` | `ffaac62a4713f12e9e4fffa0bcdc5243c1045617eab22933262c3b50fcc1da6d` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:3949` |
| scan | `rem-0063/cycle9/role_scan_cycle9_repair.py` | `6edcc5e6786e397fd0a1755a34d2265a06a0db734cbf411475d8a579923ba93f` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:778` |
| scan | `rem-0064/path_inventory.py` | `ad6c0bc4fca5366fe01ca93755e1eb5dc43c200af4133b4459a18b2533dcfac7` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:1297` |
| scan | `rem-0064/scan_roles.py` | `d2ea470d0ad4dc791e65604314abc0f81df0cd5cc76a5934f9164ae145a9d885` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:1497` |
| scan | `rem-0064/scan_self_check.py` | `750b816fe226e74c5cd4e7c624c6d12ab9d231226094dbe5ea6a2334e06baac3` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:6` |
| scan | `rem-0068-ciclo1/record/scans.py` | `4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd` | `assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json:7023` |
| scan | `rem-0068-ciclo2/scans3.py` | `aac05fac8ac283c42791491d7d82c31973d194f9d4c014bb0884bfb070437e40` | `development/EXECUTION_STATE.json:23809` |
| scan | `rem-0070/prereview-20261212/scan.py` | `a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f` | `assurance/OCOR-DEV-REM-0070-RCCAD/OCOR-DEV-REM-0070.json:1592` |
| spire | `fuseki-identity-20261008/register_control_plane.py` | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | `assurance/FUSEKI-LOCAL-IDENTITY-20261008/candidate.json:98` |
| spire | `ocor-dev-0050/register_control_plane.py` | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | `evidence/G5/OCOR-DEV-0050.json:46` |
| spire | `ocor-dev-0051-repair1/campaign/register_control_plane.py` | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | `evidence/G5/OCOR-DEV-0051.json:51` |
| spire | `ocor-dev-0052/register_control_plane.py` | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | `evidence/G5/OCOR-DEV-0052.json:452` |
| spire | `ocor-dev-0056/r1q/register_control_plane.py` | `f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669` | `evidence/G5/OCOR-DEV-0056.log:72` |
| spire | `ocor-dev-0057/campaign/register_control_plane.py` | `f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669` | `evidence/G5/OCOR-DEV-0057.json:101` |
| spire | `rem-0022/register_control_plane.py` | `f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669` | `assurance/OCOR-DEV-REM-0022-RCCAD/ci-evidence-supersession.log:60` |
| spire | `rem0017-realign-20261009/register_control_plane.py` | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-realign.json:270` |
| spire | `rem0022-ci-evidence/register_control_plane.py` | `f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669` | `assurance/OCOR-DEV-REM-0022-RCCAD/ci-evidence-supersession.json:12383` |
| supply | `ocor-dev-rem-0069/pregate-80a2c854/supply_scan.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:1299` |
| supply | `ocor-dev-rem-0069/pregate-eaae5f0/supply_scan.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:2016` |
| supply | `rem-0040/supply_chain.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0040-RCCAD/OCOR-DEV-REM-0040.json:1223` |
| supply | `rem-0041-overlay/supply_chain.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0041-RCCAD/scenario-overlay/OCOR-DEV-REM-0041.scenario-overlay.json:1232` |
| supply | `rem-0041/supply_chain.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0041-RCCAD/OCOR-DEV-REM-0041.json:1170` |
| supply | `rem-0042/supply_chain.py` | `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `assurance/OCOR-DEV-REM-0037-RCCAD/OCOR-DEV-REM-0037.json:2270` |

### Parita' dei port e tabella delle divergenze volute

Regola adottata con `REM-0075-EVIDENCE-AND-PARITY (2026-12-18)`, opzione C1: un
port rifiuta con l'errore tipizzato solo dove la sorgente fallisce o il tipo e'
sbagliato. Ogni forma che la sorgente accetta e che esiste in evidenza sigillata
conserva l'esito. Ogni divergenza voluta sta nella tabella seguente con il suo
test. Una differenza che non ha una riga qui e' un difetto, non una divergenza.
La parita' si misura con il confronto differenziale ripetibile descritto nella
sezione dell'iterazione della riparazione 1, non con l'impressione che i due
frammenti si somiglino.

| Port e funzione | Forma | Sorgente | Port | Test |
| --- | --- | --- | --- | --- |
| `check_evidence.verify_mutants`, ramo `minimum_mutants == 0` | valore `killed` | accetta qualunque valore vero | rifiuta se `killed` non e' il booleano `True` («mutation probe has survivors») | `test_rem0075_check_evidence.py::test_shared_requalification_rejects_an_empty_mutation_probe` |
| `check_evidence.verify_mutants`, ramo a soglia | `total`, `killed` | nessun controllo di tipo prima dell'uso | rifiuta se non sono interi non booleani | `test_rem0075_check_evidence.py::test_mutation_probe_rejects_malformed_answers` |
| `check_evidence.verify_mutants`, ramo a soglia | `restored_blob_equals_head`, `worktree_clean_after`, `head` | nessun controllo di tipo prima dell'uso | rifiuta se i primi due non sono booleani o se `head` non e' testo | `test_rem0075_check_evidence.py::test_mutation_probe_rejects_malformed_answers` |
| `check_evidence.verify_mutants`, ramo a soglia | probe non oggetto | solleva `AttributeError` | errore tipizzato «mutation probe answers are malformed», valore 0 | `test_rem0075_check_evidence.py::test_threshold_mutation_probe_rejects_a_non_object_without_raising` |
| `check_evidence.verify_mutants`, ramo di riparazione | `results` | lo legge senza controllarne la forma | rifiuta se non e' una lista di oggetti con `mutant` testo e `killed` booleano | `test_rem0075_check_evidence.py::test_mutation_probe_rejects_malformed_survivors` |
| `rem0046.remediation_bindings` | `requirement_id` nullo o assente | `str(None)` diventa "None" e non lega alcun requisito | nessun legame | `test_rem0075_rem0046.py::test_remediation_bindings_ignore_a_null_or_absent_requirement_id` |
| `rem0046.remediation_bindings` | `requirement_id` di tipo diverso da testo e null | `str(value)` e intersezione con il registro | `ValueError` tipizzato | `test_rem0075_rem0046.py::test_remediation_bindings_refuses_malformed_records` |
| `rem0046.remediation_bindings` | `requirement_id` testuale che non e' un identificativo di requisito | nessun legame, senza errore | `ValueError` tipizzato | `test_rem0075_rem0046.py::test_remediation_bindings_refuse_a_text_that_is_not_a_requirement` |
| `rem0046.remediation_bindings` | `requirement_results` con un elemento non oggetto (per esempio `"BR-001"`) | `isinstance(c, dict)` lo ignora | `ValueError` tipizzato | `test_rem0075_rem0046.py::test_remediation_bindings_refuses_malformed_records` |
| `_loads`/`_load`/`_json` dei moduli | numeri `NaN`, `Infinity`, `-Infinity`, anche annidati | `json.loads` li accetta | `ValueError` tipizzato | `test_rem0075_strict_json.py::test_loads_rejects_non_finite_numbers` |

## Citazioni senza acquisizione dei byte

I 21 riferimenti del verifier comprendono due ambienti e 19 percorsi temporanei.
Restano separati dagli strumenti dell'implementatore. Fra gli altri sei,
uno è abbreviato e uno è un modulo di test. Per i quattro comandi temporanei
di REM-0068 e REM-0069 manca il file locale. Per i primi due scanner di
REM-0068 il record alle righe 1535 e 1552 conserva `command_source_sha256`.
Nessuna copia con quelle impronte è emersa dalla ricerca locale limitata.
Prima di attribuire equivalenza occorre risolvere la provenienza o registrare
esplicitamente il limite. Nessuna impronta ricostruita da un nome o dal log.

| Origine | Riferimento | Riscontro |
| --- | --- | --- |
| temporary | `/tmp/.../probe_test.py` | `evidence/G5/OCOR-DEV-0055.json:430` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-0049-d0ac80a9d1d6-6/probe/collation_probe.py` | `development/EXECUTION_STATE.json:26155` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-0056-89eb79d63495-1-env-recheck/probe_0056.py` | `evidence/G5/OCOR-DEV-0056.json:779` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0017-022585a69b35-1/logs/qualify_ci_rerun.py` | `assurance/OCOR-DEV-REM-0017-RCCAD/pin-rebalance-20261015.json:683` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0027-5cb0f629d084-1/probe_rem0027.py` | `development/EXECUTION_STATE.json:98993` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0027-ef8086f319ac-2/probe_rem0027.py` | `assurance/OCOR-DEV-REM-0027-RCCAD/OCOR-DEV-REM-0027.json:522` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0036-61ebdc17698b-0/adversarial_unit.py` | `evidence/G0/OCOR-DEV-0005.requalified-rem0036.json:245` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/probes/bounds.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13107` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/probes/five_defects.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13092` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/probes/gen_fuzz.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13082` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/probes/robust_fuzz.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13087` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/probes/vf_diff.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13077` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/tools/pull_budget.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:13112` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0063-d9bfb35367e6-13/tools/toolcheck.py` | `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:12992` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/audit.py` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:812` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/collection.py` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:644` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/register_negative_checks.py` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:836` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/reproduce_red.py` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:828` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/scanner.sh` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:852` |
| verifier | `/tmp/ocor-verify-OCOR-DEV-REM-0064-70e3f8f06293-1/schema_run.py` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:844` |
| temporary | `/tmp/rem0043red/test_ocor_dev_rem_0043.py` | `development/NORMATIVE_CONFORMANCE_REGISTER.json:5587` |
| temporary | `/tmp/rem0068_cell_scan.py` | `assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json:1534` |
| temporary | `/tmp/rem0068_coherence.py` | `assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json:1551` |
| temporary | `/tmp/rem0068_register.py` | `assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json:1577` |
| temporary | `/tmp/rem0069_scan_self_check.py` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:3378` |
| verifier | `verify-env/OCOR-DEV-REM-0064-70e3f8f06293-1/env.sh` | `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:652` |
| verifier | `verify-env/OCOR-DEV-REM-0066-d991b424d786-2/env.sh` | `assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json:2042` |

## Iterazione 2 di stima 3, ciclo 0 — confine del confronto AST

Codex (OpenAI, riserva, modello indicato da ASTRA-63 `gpt-6.3-astra`,
effort non esposto). Ricontrollati i 205 digest della tabella prima del RED.
Il criterio di inclusione è il risultato prodotto. I confronti, i controlli
delle prove e la generazione dei record rientrano nel trasferimento. Per gli
script misti, compresi i supervisori che calcolano conteggi o digest, va
isolata la parte probatoria. L'avvio dei processi da solo resta orchestrazione.

Le sette righe `ops` riguardano il watchdog della memoria, due modifiche
al registro, la preparazione di una richiesta di verifica, il teardown di
volumi, lo state sync e l'applicazione di una modifica ai test. Nessuna di
queste operazioni sostituisce un confronto delle prove. Le dieci righe
`ast` sono confronti. Sei citano le due varianti oggetto di questo passo.
Le altre quattro verificano rispettivamente guard di campagna, rinomina
degli identificativi di rischio, dettaglio per riga anche per helper e
funzioni asincrone, corpi delle funzioni e dei metodi. Restano distinte.

### Provenienza dei quattro temporanei

Il riscontro integra la ricerca iniziale sui file. Nei log di implementazione
di Grok Build (xAI), leggere come dati i comandi di scrittura. Decodificare
l'escaping JSON e, per gli heredoc, prendere i byte fra la prima newline e il
delimitatore di chiusura, inclusa la newline finale. Per le scritture dirette
usare il valore integrale di `content` o `new_string`. Deduplicare e calcolare
SHA-256 senza eseguire il contenuto. Gli identificativi in tabella precedono
`-implementer-grok.log` nella directory dei log del loop.

| Temporaneo | Log | Byte e SHA-256 del testo trovato | Limite |
| --- | --- | --- | --- |
| `rem0068_cell_scan.py` | 20261128T101851 | 2497, `b29c35bd1ec7f7ecd2c6471a6d7556b302d3bf5aa45bf70ac4f4d4e5ffe7c6e1` | Coincide con il digest della riga 1535 del record REM-0068 |
| `rem0068_coherence.py` | 20261128T101851 | 1922, `03e73a5146a7d767cf9ba861fe1b1c71acfb8f592276b310a00fa97bd8fe2b00` | Coincide con il digest della riga 1552 dello stesso record |
| `rem0068_register.py` | 20261128T124632 | 17545, `3c6d2d4fe321cecfb4955e22f6f73d0875ccc47af767ba65a146e1d3c93dcda2` | Prima scrittura osservata |
| `rem0068_register.py` | 20261129T200300 | 30948, `adb919b8e6c8111793e06d65676abe986294aaa00c1491af9042be2e1112520f` | Altra scrittura seguita da modifiche. Il comando alla riga 1577 non fissa il sorgente |
| `rem0069_scan_self_check.py` | 20261124T132424 | 4744, `da25273fccaf57bd09eb026a1b0fe3015603c9e5dd4e60df7ac0220817477b3e` | Il comando alla riga 3378 del record REM-0069 non fissa il sorgente |

Solo i primi due riscontri identificano i byte dichiarati dal record.
Per gli altri restano da qualificare le funzioni su dati controllati.
Nessuna riscrittura o nuova qualificazione dei record storici.

### Interfaccia e oracolo

`python scripts/evidence_tools/ast_compare.py BASE HEAD FILE...` usa il
profilo della prima riga `ast_compare.py` (REM-0051). Con
`--worktree BASE FILE...` usa il profilo comune alle altre cinque righe
(REM-0053, 0054, 0057, 0058 e 0059). Il flag distingue i due comandi senza
dedurre da un nome di file se sia un riferimento Git. Eseguire dalla radice
su percorsi relativi di moduli Python. Le due versioni leggono il sorgente
senza importarlo. Una differenza è diagnostica, con uscita 0. Un input
illeggibile o non analizzabile deve dare uscita diversa da 0.

Prima del port confrontare gli output attesi dei test con i due script
misurati, su repository Git temporanei. Poi verificare gli stessi byte
con il comando del repository, anche con una copia locale diversa da HEAD.
Le prove versionate devono funzionare senza la directory del loop.

Con `python -m pytest -q reports/tests/test_rem0075_ast_compare.py --tb=short`,
il primo RED aveva sei esiti negativi non discriminanti per comando assente.
Rinforzati codice di uscita e causa prima del port. Per verificare l'oracolo
eseguire le stesse fixture sostituendo alla chiamata di `run` il comando
storico del profilo, senza flag e senza HEAD nel secondo caso. I due sorgenti
misurati REM-0051 e REM-0053 danno insieme 30 PASS. RED finale sul repository
prima del port, Python 3.12.11, uscita pytest 1, 30 fallimenti per comando
assente (uscita 2), SHA-256 del log diagnostico locale
`ca518931d5237040e4d78ef1a1d85e61724cb030503a7e8fa87be75ab7180b35`.

### Risultato del port

RED `3db6da8897910b7e01a5c2563d5b45fda35de2c1`. GREEN
`7a47684c4583423195dd73bc288824b5314b9b99`, stesso comando, uscita 0.
Il comando `scripts/evidence_tools/ast_compare.py` ha SHA-256
`ef1eb7623340fd52efbf50d18cfd7070dc6b32f3d115c173a0d9afe3440907b9` a quel commit.
I 30 casi del RED passano. Otto controlli aggiuntivi coprono i percorsi
assoluti e con risalita, i file locali mancanti o non regolari, il link
esterno e l'assenza del percorso dopo HEAD. Totale 38 PASS, zero skip.
Il controllo dei percorsi è una precondizione del comando del repository.
Il profilo storico si applica ai moduli contenuti nel repository.

Per il secondo confronto leggere, in ciascun record REM della tabella,
`existing_tests_ast_comparison.modules[*].path` nell'ordine registrato.
Usare come BASE la ref citata in `existing_tests_ast_comparison.tool`
e come revisione dei moduli il campo `commit`. Per REM-0052 passare
entrambe le ref. Per gli altri cinque materializzare i blob della revisione
in una directory temporanea con la stessa struttura e confrontarli con
BASE in modalità `--worktree`. Per il comando storico conservare solo gli
argomenti posizionali. Confrontare stdout come byte, stderr vuoto e uscita
0 per entrambi. Nel primo tentativo il controllo locale dei percorsi si è
fermato sul modulo di REM-0059 sotto `reports/tests/`. Incluso quel preciso
percorso nel controllo. La tabella usa solo il secondo confronto completo.
Le 40 occorrenze includono ripetizioni fra record. Tutti gli output
coincidono. Il confronto non assegna credito ai moduli analizzati.

| REM | BASE | Revisione dei moduli | Moduli | SHA-256 comune di stdout |
| --- | --- | --- | ---: | --- |
| 0052 | `7df90f5cf1451032280a45a93097f14cd5de5b9e` | `4ecec33441653086ad3d2603af7400cc84ad4483` | 8 | `23693b3280dd4070e7b7f60e62d5d6c55863b96efb5ddb361d161ebb84e8b881` |
| 0053 | `d7a62b14e23a47524ce73734be725bd1acf0fba1` | `90028ba369a5a0819a27ff3835219e60c0b39c48` | 8 | `9203d747bc8a94f53bb805f35ec2bf46490f141a17811458b5ba5f912e7792cc` |
| 0054 | `78ba179dec03f936ef0f254bf347ef99c4323510` | `ff0508c04e5c7b892485d1c20d38848c7786748b` | 11 | `084740491ac890459d25ffd4b727048172bfa12ba74b983af101d656fade41bb` |
| 0057 | `ef920626f6182b32d3bbcb4fc363441c56e53d9e` | `10e9473a9426fad524b9a254d318996463167806` | 3 | `f1db02b0013f259fd6a7e9001fe8fe95d501ef3820fb0f5dae0b4b5f3a936dac` |
| 0058 | `b6232f8527a6b5724b4e21c171a0e5146416be20` | `666433e5ae43bc164fe8de2b5d855eb05ab8e385` | 5 | `f0954181a64af2d78dace624052e67cf5d763348e403b942332c2da105f6ae55` |
| 0059 | `f683aa7f194871dec1cf13eff60496269342bf64` | `636975eaacd76a2c2b2b4f021da1dfc6dde1a548` | 5 | `c137c6975ab2dfe717399d839f7cd3256a699f9f04be18fadfc759bcab36b388` |

Limiti ereditati. Entrambi i profili considerano solo le funzioni sincrone
al livello del modulo e conservano l'ultima definizione per nome. La sintesi
locale usa il prefisso `test`, il confronto ordinato usa `test_`. Questi
risultati descrivono le differenze osservate dagli strumenti. Non provano
l'equivalenza semantica dei test. I confronti specializzati restano aperti.

## Scanner di supply chain

Iterazione 3 di stima 3, ciclo 0. Codex (OpenAI, `gpt-6.3-astra` secondo
ASTRA-63, effort non esposto) ha confrontato i quattro `supply_chain.py`
e i due `supply_scan.py` elencati nella tabella delle sorgenti. I sei file
regolari misurati e il corpo Python del passo `Run pinned in-repository scanners`
di `.github/workflows/ocor-supply-chain.yml` hanno SHA-256
`d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e`.
Si riproducono quindi con un solo comando. L'oracolo dei test estrae
quel corpo dal workflow, rimuove i dieci spazi YAML, conserva il newline
finale e verifica il digest prima dell'esecuzione.

### RED e GREEN

Comando `python -m pytest -q reports/tests/test_rem0075_supply_chain.py --tb=short`,
Python 3.12.11. Al RED `f8d02fce073286e2971c83c11fed24b11b5ee468`
l'oracolo ha restituito gli esiti previsti, mentre il comando mancante
ha restituito 2 su tutti i 19 casi. Uscita pytest 1, SHA-256 del log
diagnostico locale `98119ab71074239ea6a34717557a86b415f04c2fac5282dccf8af3f6b46dd573`.
Al GREEN `d77418d5a4a000b31e352ac49670adcc977c1f43`, 19 PASS, uscita 0.
Il comando `scripts/evidence_tools/supply_chain.py` ha SHA-256
`f2762d183e5c8ac48ff4531a23ae6a9f7afc3bc2f1d6d2c19acfeaead4dacd5f`.
Insieme ai test AST e a `reports/tests/test_rem0034_secret_registry.py`
si ottengono 89 PASS, zero skip.

Ogni caso confronta uscita, stderr vuoto, stdout e i cinque report come byte.
Prima del secondo comando elimina i report prodotti dal primo e ripristina
i dati di prova nella directory di output. La matrice comprende:

- albero pulito, suffissi, directory escluse, output e cartella con prefisso
  comune, file di 1.999.999, 2.000.000 e 2.000.001 byte;
- sintassi Python, chiamate vietate, ordinamento, regole sui segreti,
  numero di riga e file di testo non decodificabile;
- unico registro del checkout, assenza, chiavi duplicate, tipo alterato,
  regola cambiata, spaziatura, record sigillato, copia, modifica di un byte,
  record fuori soglia o illeggibile;
- lock assente o malformato, pacchetto locale, versione assente, licenza
  vietata, digest mancanti, invalidi o ripetuti e ordinamento nella SBOM.

Il port vincola il registro REM-0034 con SHA-256 della serializzazione
`json.dumps(registry, sort_keys=True).encode("utf-8")` dopo il rifiuto
delle chiavi duplicate. Il digest atteso è
`49be7cbfa028625a62d181a097359c22c0ae6928bc269cfeae4fd81d97ea4621`.
Restano distinti i due controlli sul record. Un byte in più sul record
ancora leggibile dà due finding di binding e tre lessicali come nell'originale.

### Confronto su checkout pulito

Dalla radice del worktree staccato al GREEN, usare una directory dedicata
e vuota fuori dal checkout per ciascun comando. Impostare `OCOR_SCAN_ROOT=.`,
`OCOR_SCANNER_VERSION=1.1.0` e `OCOR_SCAN_OUTPUT` alla rispettiva directory.
Eseguire con Python il corpo del workflow verificato come sopra, poi il
comando versionato. Entrambi escono 0 con zero finding bloccanti e tre
sospensioni REM-0034. Il confronto con `cmp` e `diff -qr` dà uscita 0.

| Output | SHA-256 comune |
| --- | --- |
| `stdout` | `8de31aecc5be33dca62ae794d61cb575cf47a8120f3620974f46b389bc1434b3` |
| dependencies.json | `2ec479dbb9e823d35a143515acd1366fd8d77591d2f48fe969669c9b93a42f2c` |
| sbom.cdx.json | `e8ad5dd6c4a5d240414f3bd8a8d6c9bbd7562a8dee65773739b7d6c8c7a76db3` |
| secrets.json | `59d54bfa7e27a28769f226bcdeb0a53c19653ae1cc113d28e485e4008b64b289` |
| static.json | `16891e94f956491e7e73f98c7ef6d465855a3ca84b843f09cb488149f2d0bc44` |
| summary.json | `d4291669fbde03882f4907f23bd0cc20fa1c4da0bf45140dd64492477d678862` |

Controllo distinto sulla selezione. Da `git ls-files -z` filtrare per
suffisso senza distinzione di maiuscole, dimensione fino a 2.000.000 byte
inclusi e assenza di segmenti `.git`, `.ocor`, `.venv` e `__pycache__`.
Ordinare come oggetti Path e confrontare ciascuna coppia di percorso assoluto
e relativo POSIX con `candidates`. Calcolare SHA-256 di
`json.dumps(relative_paths).encode()` per le due liste in ordine.

| Selezione | Percorsi | SHA-256 |
| --- | ---: | --- |
| .py | 412 | `bb4717b01aae25a1bba1f44970fe1f8eabc67f93726fab61f3e16c7ecfa673f7` |
| .py, .proto, .yaml, .yml, .md, .txt, .toml, .ttl, .json | 1510 | `7c8c434880fa20da0735c1b9ebec6ca933dafab3c844d5e11a04011b6dbcaec9` |

Limiti ereditati. Il comando legge il filesystem locale, compresi i file
non tracciati selezionabili. Usare un checkout pulito e un output dedicato
che non contenga la radice analizzata. La versione nel report è il valore
passato dal chiamante. Il confronto riguarda il profilo fissato e non
cambia lo scanner della CI o il registro delle sospensioni. Gli altri
strumenti e la redazione alla fonte restano da completare.

## Iterazione 4 di stima 3, ciclo 0 — registrazione SPIRE

Codex, riserva OpenAI, modello indicato da ASTRA-63 `gpt-6.3-astra`,
effort non esposto. Base del passo `7b9fa036043900e841011d5db3a8b4556cabef83`.
Rimisurate le nove righe `spire` della tabella, file regolari entro la
directory del loop. I due gruppi differiscono per l'attesa dell'attestazione.

| Profilo esplicito | Copie | SHA-256 sorgente | Tentativi di agent list |
| --- | ---: | --- | ---: |
| `once` | 5 | `e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968` | 1 |
| `wait` | 4 | `f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669` | 5 |

Comando `scripts/evidence_tools/register_control_plane.py`, SHA-256
`16daf1e0b97f9272dc28dfe72e769b25f3c3271e52e38e5d60a626d7abae6538`.
Richiede `--execute` e `--profile once` o `--profile wait`. Senza questi
argomenti esce 2 prima di usare Docker. Destinazione esclusiva dello
strumento è lo stack locale di sviluppo usa e getta `ocor-bootstrap`.
Il bootstrap CI registra già il workload, quindi lì non va rieseguito.

Per entrambi i profili, agent list ed entry create hanno timeout di 30 s.
Un errore del comando arresta subito il percorso. Solo con un agente
attestato in `ocor.test` si crea l'entry, una volta. La lettura X.509
ha timeout di 15 s e fino a cinque tentativi se il comando esce con errore
o manca l'identità attesa. Ogni sequenza usa attese indipendenti di
1, 2, 4 e 8 s. Timeout e JSON illeggibile fermano il comando. Un errore
di fetch può lasciare l'entry creata e richiede lo smontaggio dello stack.
Il controllo del dominio resta attivo anche con Python ottimizzato.
Per dati fuori formato si rifiutano anche collezioni di tipo errato e
path del parent non assoluto. Gli errori operativi escono 1 con fase e
tipo, senza traceback né output di Docker. Il formato di successo è
quello originale.

### RED, GREEN e confronto locale

Con `python -m pytest -q reports/tests/test_rem0075_register_control_plane.py --tb=short`,
RED `06c2433bc2aef0b870afbe7ac95e02454ceeb616`, 58 fallimenti per file
assente, uscita 1, SHA-256 del log diagnostico locale
`334f52168062b48de9c6955f6608ea0d5a46616bc8cddd39cead7e32d416eb26`.
Al GREEN `98056b58d0b2aad0406bfdf6c346d3fbdb73bc1f`, 64 PASS, uscita 0,
inclusi sei casi aggiuntivi fuori formato. Le tre suite REM-0075 e
`reports/tests/test_rem0034_secret_registry.py` insieme danno 153 PASS
e zero skip. I casi locali controllano argv, timeout, ordine, attese,
condizioni d'arresto e assenza di materiale privato negli output.

Confronto diagnostico distinto su una copia per digest verificato
(`fuseki-identity-20261008` e `ocor-dev-0056/r1q`). Sostituire soltanto
`subprocess.run` e `time.sleep` con un registratore, usando gli stessi
dati sintetici del test. Confrontare stdout esatto, esito di processo
(eccezione non gestita nell'originale equivale a 1) e sequenza delle
chiamate con argomenti e attese. Per ciascun profilo coincidono 23 casi.

- Successo immediato e recupero dopo quattro fetch con uscita 7.
- Zero agenti, due agenti e dominio diverso, ciascuno persistente oppure
  corretto al quinto tentativo con SVID disponibile al quinto fetch.
- Agent list in timeout, uscita 3, JSON illeggibile, campo agents assente
  o agente senza id. Entry create in timeout o uscita 3.
- Fetch in timeout, JSON illeggibile, elemento nullo, lista nulla,
  identità diversa, uscita 7, campo assente o lista vuota persistenti.

### Verifica distinta sul backend di sviluppo

Host Intel Core Ultra 9 275HX, 24 thread, 64199640 KiB di RAM visibili.
Due avvii puliti consecutivi al GREEN, uno per profilo, da shell pulita
con gli strumenti del lock. Usare il bootstrap di sviluppo per osservare
lo stato precedente alla registrazione. Impostare `profile` al profilo
in prova e, anche in caso di errore, eseguire
`python scripts/reset_test_environment.py --execute` prima di ripartire.

```bash
python scripts/bootstrap_development_environment.py --execute --timeout 600
export OCOR_BOOTSTRAP_ENV="$PWD/.ocor/bootstrap.env"
python deploy/bootstrap/init/initialize_services.py --env-file "$OCOR_BOOTSTRAP_ENV"
python deploy/bootstrap/fixtures/load_fixtures.py --env-file "$OCOR_BOOTSTRAP_ENV"
python scripts/verify_external_services.py --execute --typed
python scripts/evidence_tools/register_control_plane.py --execute --profile "$profile"
```

Entrambi gli avvii hanno dato 11 servizi READY. Sul server SPIRE, con
`entry show` e `agent list` in JSON, riscontrata un'unica entry con
parent uguale all'unico agente attestato, selettore `unix:uid:0` e
workload `spiffe://ocor.test/ocor/control-plane`. Un nuovo `api fetch x509`
sull'agente ha restituito quel workload, verificato in memoria senza
scrivere l'output. Per il negativo, da stack assente avviare solo
`docker compose --env-file .ocor/bootstrap.env -f deploy/bootstrap/compose.yaml up --detach --wait --wait-timeout 90 spire-server`.
Verificata lista agenti vuota, poi entrambi i comandi sono usciti 1 in
`agent-list` con stdout vuoto e zero entry dopo ciascuna invocazione.
Tutti e tre i teardown hanno restituito PASS e nessuna risorsa residua.
Le prove di due agenti e dominio diverso sono diagnostiche locali.
Campagna qualificante e verifica indipendente ancora da eseguire.

## Iterazione 5 di stima 3 (stop a 3E), ciclo 0 — controllo storico di 0050

Codex, riserva OpenAI, modello indicato da ASTRA-63 `gpt-6.3-astra`,
effort non esposto. Base del passo `a444de822100cb00f307ca4553ca793b04405008`.
Rimisurati tutti i 21 file regolari denominati `check_evidence.py` nella
tabella dei sorgenti. I 21 SHA-256 distinti coincidono. Le righe di quella
tabella legano ciascun profilo al suo riscontro.

### Confini fra i profili

Tutti verificano la discendenza, limitano i percorsi modificabili dopo
il commit, rileggono gli ingressi dichiarati al commit e alla testa
(albero Git per `inputs_tree`, SHA-256 per i file), ricalcolano digest
dei log e del contenuto delle righe, confrontano i riferimenti dei
manifest e usano JUnit. Cambiano le basi, i gruppi di record e il modo
di associare comandi, RED e osservazioni. La classificazione seguente
deriva dalla lettura delle sorgenti. Solo la prima riga è trasferita qui.

| Sorgenti | Numero | Manifest, raw e varianti da distinguere |
| --- | ---: | --- |
| 0050 repair1 | 1 | G5, digest della coppia per task, un RED e comandi in ordine. Nessun confronto con un manifest precedente. |
| 0051 repair1 | 1 | G5 contro la base comune di origin/main e testa, escludendo il task su entrambi i lati. RED con conteggi e osservazioni. |
| 0052 e 0054 | 2 | G5 contro il commit di esecuzione, filtrando solo il nuovo lato. Osservazioni e firma del RED specifica del modulo. |
| 0053 repair2 | 1 | G5 contro commit e origin/main. Tre RED distinti. |
| 0055–0059 | 7 | G5 contro basi fissate per task. Branch e riparazioni specifici, comprese due varianti di 0058 e due di 0059. 0056 confronta anche il log del WIP. |
| REM-0019 e r1m | 2 | G4, supersession 0049, log condiviso e JUnit per ordini e isolati. r1m include i controlli del marker e della riparazione. |
| REM-0020 e REM-0021 | 2 | G5 contro origin/main, conservazione delle coppie sigillate, casi per task e log condiviso fra le riqualifiche. |
| REM-0024–0027 | 5 | G4 e G5 contro origin/main, riqualifiche per gate e casi per prefisso. Due varianti di REM-0027 con prove RED diverse. |

### Oracolo del profilo 0050-repair1

Il comando legge gli oggetti Git del repository locale, senza checkout
e senza eseguire il codice del commit. Il profilo è obbligatorio.
Sorgente `ocor-dev-0050-repair1/check_evidence.py`, SHA-256
`9a92e9eaf279d234cb2131be6dd1887cc06ba22f33923ba31ef48120bd287bbe`.
Comando versionato `scripts/evidence_tools/check_evidence.py`, SHA-256
`3510767bb7684ae6cfb1732be2fdbe04c13d89b7e4452f0cd31e90a4e34ab5d6`.

```bash
candidate=45b5620390729dad9b4c5d647c3a1e7eb923a7cd
seal=8e0cc2fdda112a1ab19c42f0570b55179e572812
python scripts/evidence_tools/check_evidence.py . "$candidate" --profile 0050-repair1
python scripts/evidence_tools/check_evidence.py . "$seal" --profile 0050-repair1
python -m pytest -q reports/tests/test_rem0075_check_evidence.py --tb=short
```

Per ciascuna revisione confrontare uscita e stdout con il sorgente
rimisurato invocato con i soli due argomenti posizionali. Entrambi
restituiscono 0, 198 nomi di casi e 1299 test della suite registrata,
zero errori, fallimenti o skip. Le impronte degli stdout identici sono
`4b16c981d1c3cc78f7779d9387d7a5145eb4b99627c20880e15b245c1a0f55e1`
e `eb85dd57ccc6c27102e708a9afab589c6e753d3d89277a781daf90ec9a35f8e9`
rispettivamente. Sono letture storiche. Nessuna suite runtime rieseguita.

Il test costruisce due commit in un repository temporaneo, modifica
il log solo nella copia di lavoro e verifica il referto per gli oggetti
committati. Per ripetere il confronto sintetico usare `candidate` del
modulo di test e lo stesso repository per i due comandi, su ogni variante
dei test di conteggio e di collegamento, più `repeated`. Coincidono
stdout ed esito per 26 casi sintetici, inclusi 23 rifiuti. Per `short`,
`long`, `xml` e `missing` (quest'ultimo sulla base) coincidono i quattro
rifiuti con uscita 1. Il port emette JSON con il tipo di errore al posto
del traceback. Rifiuta commit registrati fuori formato e non interpreta
`--help` come successo al posto della revisione. Timeout di 30 s per Git.

Limite misurato del profilo. La mappa dei nomi JUnit conserva l'ultimo
esito per nome. La sostituzione di un caso con un duplicato riduce il
conteggio e viene respinta. L'aggiunta di una ripetizione identica
lascia il conteggio invariato e sfugge a entrambi i comandi. Per la suite
completa il confronto usa il totale dei test nel campo `passed`.
Il profilo serve solo a riprodurre il controllo storico. Restano necessari
i gate di unione esatta, unicità e zero skip per ogni qualifica.

### Riscontri locali

Primo tentativo di raccolta interrotto per indentazione nella fixture,
poi 28 fallimenti e un caso che accettava anche l'assenza del file.
Rafforzata l'asserzione sulla sintassi. RED valido
`c89ae8859f560ed3964bee750d0ec3677d21c3ed`, 29 fallimenti per comando
assente, uscita 1, SHA-256 del log diagnostico locale
`ed8c8791706802567cb8c56c12076e84221cd5d59fd2dc03c1c0a179c9743761`.
Il primo port ha lasciato un fallimento su `--help`. GREEN
`5ac9c6ae5c76894090e07a41f2291a5758a9a065`, 29 PASS. Con le prove
aggiuntive a `ce561ebdd53733940b767b223f882d60fae5efb5`, 33 PASS
mirati e 186 PASS complessivi, zero skip, uscita 0, con
`python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`.
Nessun credito di requisito. Restano 20 profili da trattare, le altre
famiglie dell'inventario e la redazione alla fonte.

## Iterazione 6 di stima 3, ciclo 0 — profili 0051–0054

Codex (OpenAI), implementatore di riserva, modello indicato da ASTRA-63
`gpt-6.3-astra`, effort non esposto. Base del passo
`40320a426b5d551182b714607295d65b2c632403`. I digest dei 21 sorgenti
corrispondono alla tabella di inventario. Si applicano i quattro percorsi
da `ocor-dev-0051-repair1` a `ocor-dev-0054` e i relativi SHA-256.

### Oracolo prima del port

Confrontare il codice di uscita e il documento JSON conclusivo dei due
comandi sugli stessi oggetti Git e sulla stessa ref origin/main. Il
validatore runtime è quello fidato accanto allo strumento. Passargli
soltanto la copia temporanea dei tre blob G5, con il task e
`--non-skipped`. Un validatore dell'albero in esame che scrive una
sentinella non deve essere eseguito. I messaggi liberi del sottoprocesso
restano fuori dal documento. Un rifiuto del validatore deve comparire
fra gli errori anche se tutti i controlli storici sono verdi.

| Profilo | Base di confronto per artifacts e requirement_results | Firma RED |
| --- | --- | --- |
| 0051-repair1 | merge-base di origin/main e testa, senza la coppia su entrambi i lati | FAILED e 15 failed, 6 passed |
| 0052 | commit di esecuzione integrale contro testa senza la coppia | import mancante di retrieval |
| 0053-repair2 | commit di esecuzione e origin/main separatamente, senza la coppia su entrambi i lati | import mancante di embeddings, poi 3 failed, 3 passed e 25 failed, 65 passed |
| 0054 | come 0052 | import mancante di consolidation |

Positivi su un repository effimero con due nomi JUnit, quattro conteggi
dei comandi, una osservazione, un mutante ucciso e runner PASS. Alterare
un legame alla volta mantenendo coerenti gli hash esterni. Distinguere
la perdita di una voce precedente dalla sola variazione della coppia,
un caso non mappato da un conteggio errato, e un runner fallito dai
contatori JUnit. Per 0053 variare anche ordine dei finding e attribuzione
del rischio. Confrontare inoltre candidato e sigillo reali per ogni
profilo. Il validatore corrente e origin/main possono rifiutare i record
storici. Un rifiuto riprodotto non accredita alcuna qualifica.

### Risultati e riproduzione

RED `b9b084e920d0bc5d8fab1142607002cbce605048`, uscita 1. I 43 nuovi casi
rilevano il profilo non riconosciuto, i 33 esistenti passano. SHA-256
del log locale `bb32e16c7debd9ede0b1b4e8523bc516ae1b212f0a68c622ea87d9a98bdbc7d5`.
Al primo confronto il caso di osservazione assente lasciava una riga
senza comando. Entrambi i programmi fallivano con ValueError durante
l'abbinamento. Il confronto si è interrotto per mancanza di JSON
nell'originale. A `f24d2557327cd8e0b475e2873e32298d7fd775a3` i due
difetti sono provati separatamente. GREEN dei 77 casi a
`90c10f5cc9954684b5da66c09aa85e601aee4ce6`.

Il controllo aggiuntivo ha trovato due letture esterne tramite riferimenti
annidati. RED `1c29b23a1b2988f7226430c6d92cf389364db44e`, uscita 1,
due fallimenti, SHA-256
`87ded5b785f874e1249dbca2890087bfc3d32715c5fa36b9563e14034377259d`.
GREEN `c14bea14baa00f0c1d02d03e63f7fa1c7f386272`, 79 PASS mirati, 232 PASS
complessivi, zero skip, uscita 0. I due casi escono dal dominio del
confronto storico. Anche con digest corretto il port rifiuta un raw
esterno alla coppia e un artefatto esterno alla radice fidata. La copia
temporanea è eliminata a fine controllo anche su errore. Il processo
Python isolato usa il validatore del checkout dello strumento con
timeout di 30 s. SHA-256 di `scripts/evidence_tools/check_evidence.py`
`145d399dd4c97986487e470bedbdecd1b985d51a4d3525956d06fd526f62ac4c`,
di `scripts/validate_runtime_evidence.py`
`d109f1a03dc23bc0f94a31d805349243800bcf00ba8a3d5ce1b03e45baded107`.

```bash
python -m pytest -q reports/tests/test_rem0075_check_evidence.py --tb=short
python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short
python -m mypy --strict scripts/evidence_tools/check_evidence.py reports/tests/test_rem0075_check_evidence.py
python scripts/evidence_tools/check_evidence.py . 69d80f2d843e48a5f8648b1dba9c4ac6d030409f --profile 0051-repair1
```

Per ripetere l'ultimo comando sostituire revisione e profilo con quelli
della tabella. Base origin/main `018c04106c8b0094253072518ef7d9ed6a0d1126`.
Invocare la sorgente rimisurata con repository e revisione, su checkout
fidato. Per le fixture usare `diagnostic_repo` nel modulo di test e
collegare il validatore fidato in `scripts/` del repository effimero
solo per l'originale. Confrontare l'uscita e i byte JSON dal primo
oggetto con campo iniziale `head` fino al newline finale.

| Profilo | Candidato | Sigillo | Nomi task | Test suite | Mutanti |
| --- | --- | --- | ---: | ---: | ---: |
| 0051-repair1 | `69d80f2d843e48a5f8648b1dba9c4ac6d030409f` | `cc1d53a858469a7a547fe20fd7264eb8d0e299cc` | 64 | 1363 | 22 |
| 0052 | `a0a80c27172eb7e25cd6cc5992fb8d7e9dc1e045` | `69542197e3ea67281d690a385ebbb63f658b89c4` | 65 | 1428 | 23 |
| 0053-repair2 | `69457e9b1b97861fb13f6b3c114f63aa3be73422` | `2392748c2cc44ed5c6a93d57a5ccd68e952da084` | 90 | 1518 | 49 |
| 0054 | `058c9c4f7d39d5c88a61c40b8382e19ee7f1f4fa` | `29cf448d95e51fd13a66080ba719385b2bf5f054` | 89 | 1666 | 45 |

Tutte le otto letture storiche concordano, uscita 1. Il validatore
odierno tratta le copie temporanee come nuovi record. Nei quattro
sigilli manca `method` nel primo risultato. Per 0053 cambiano anche
entrambe le liste rispetto a origin/main. I numeri in tabella sono
quelli letti nei log storici. Sigilli invariati.

Per ogni profilo confrontati `good RED validator artifact requirement
main commit old pair self case runner survivor backend input`. Per 0053
aggiunti `RED_REPAIR_1 RED_REPAIR_2 prior repair future backup remediation`.
Per 0052 aggiunti `status absent observation unmapped full empty`, i tre
`task-run-N` e `task-validation-command`. Stesso risultato per 77 fixture
(10 accettate e 67 respinte). Per `unpaired` verificata separatamente
l'uscita 1 per ValueError, con errore JSON nel port. Ripetuto anche il
confronto di 0050, invariati i 32 esiti. Rimangono 16 profili, gli altri
strumenti e la redazione. Nessuna qualifica runtime in questo passo.

## Iterazione 7 di stima 3 (stop a 3E) — profili G5 da 0055 a 0059, ciclo 0

Codex (OpenAI, identificativo ASTRA-63 `gpt-6.3-astra`, effort non
esposto), da `b0accb455585b28d86dba25ba524c4f166aef70b`. Il 13 dicembre
2026, ora locale, le sette sorgenti nella tabella iniziale hanno le
stesse impronte. L'oracolo è ciascuna sorgente sul medesimo albero
fidato, con il validatore corrente e gli stessi oggetti Git. Confrontare
codice di uscita e JSON finale byte per byte. Una copia che il validatore
oggi rifiuta deve restare respinta. Nessun credito di requisito.

| Profilo | Base del manifest | Ciclo | Prove distintive |
| --- | --- | ---: | --- |
| 0055-r1 | `1584b5e5626fb738dd0c4fde01957cda7a5fb80c` | 1 | RED iniziale e soglie 3 e 13, runner |
| 0056-repair1 | `1bf0e9244e2e831c396813bf7bdea0999bba0623` | 1 | WIP `5edd6cdb526dab1be7d3f71d534b34622f870aee`, soglie 21 e 4 |
| 0057 | `e6d80fe37f6d4ffdd8c71bc51e4a5ede2515b432` | 0 | contesto assente, RED generico |
| 0058-repair1 e 0058-repair2 | `e53d602e1e6e00c8b5d6270c7f4c059f36193bde` | 1 e 2 | digest, NO_GO e identità del verdetto, classi AST |
| 0059 e 0059-repair1 | `5ea0713db2844e67de488e916466d6058adaeaf9` | 0 e 1 | insieme RED esatto e uscita diversa da zero, classi miste, soglia 12 nella riparazione |

Per ogni profilo variare branch, ciclo e conservazione delle due liste.
Dal 0056 variare commit e conteggi della campagna e osservazioni per
digest. Per i mutanti distinguere nessuna deroga (0055), elenco nel
comando (0056 e 0057) ed equivalenza motivata nel risultato (0058 e
0059). Cambiare i contenuti ricalcolando gli hash esterni per isolare
il predicato. Usare l'AST del blob senza importarlo. Mantenere separati
i test sintetici dalle letture di candidati e sigilli autentici.

### Riproduzione e limiti del confronto

RED `f930ed1bc781fd6e04f489ef648ea1a9f2b23f2d`, uscita 1. I 132 casi
nuovi rilevano KeyError sulla selezione dei sette profili, con 79 PASS
precedenti. SHA-256 del log
`9b7809709e7acebea19fe004bf888ddea2a4fbe51c605b9d129ca2b0bff29cad`.
GREEN `b52a8a976ad1b051879dd7feb53f9c9cbd4c605b`, strumento SHA-256
`e2702450394d7e9c1c4d7677c805bccfc607d3d448242a1d2c74e9f6265b31b7`.
Dopo 211 PASS iniziali il controllo dei tipi non è partito per mypy
assente. Ripristinati gli extra del lock offline. Sul commit GREEN,
211 PASS mirati, 364 PASS complessivi, zero skip, mypy strict verde
sui due file e sui 164 sorgenti del progetto.

```bash
uv sync --offline --project ocor-runtime --frozen --extra test --extra lint
python -m pytest -q reports/tests/test_rem0075_check_evidence.py --tb=short
python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short
python -m mypy --strict scripts/evidence_tools/check_evidence.py reports/tests/test_rem0075_check_evidence.py
python -m mypy
python scripts/evidence_tools/check_evidence.py . 48705277f453d8574eb6fe66c1b035e2f8a506f1 --profile 0055-r1
```

Sostituire nell'ultimo comando le coppie della tabella. Eseguire la
sorgente rimisurata con Python isolato, lo stesso repository fidato e
la stessa revisione. Per 0056 si usa repair1-campaign-v2, per 0057
campaign, per 0059 senza riparazione la variante claude/q. Confrontare
l'uscita e il JSON dal primo oggetto con chiave iniziale `head`.
I conteggi sono letture dei log, senza riesecuzione delle campagne.

| Profilo | Revisione Git | Nomi task | Test suite | Mutanti |
| --- | --- | ---: | ---: | ---: |
| 0055-r1 | `48705277f453d8574eb6fe66c1b035e2f8a506f1` | 76 | 1784 | 52 |
| 0055-r1 | `73a28c44b3f8570847469d00275135d2c19e4be4` | 76 | 1784 | 52 |
| 0056-repair1 | `89eb79d63495f6ae0a6ca2c592e1e9b7660fbd92` | 150 | 2632 | 15 |
| 0056-repair1 | `bc8eff697caaee0f08df9065313da7c6b56e270e` | 150 | 2632 | 15 |
| 0057 | `ee7628a3ae92725780269689db358fe08d7dd7ef` | 55 | 2687 | 19 |
| 0057 | `8510f101314c8dc5bf120f9cf9c69e36b007093f` | 55 | 2687 | 19 |
| 0058-repair1 | `353ef892ff6e15bb0af920525204dd6aa5a7a0e1` | 99 | 2786 | 17 |
| 0058-repair2 | `b0fbb184f51f15ef777c5ead16aba3f362d28db8` | 133 | 2820 | 19 |
| 0058-repair2 | `b582ec20863b89cec191fd04625de88ee95ed7ac` | 133 | 2820 | 19 |
| 0059 | `e226fc7d127c3b660e2ea7c82864525577ecaf2d` | 182 | 3002 | 18 |
| 0059-repair1 | `28173a069bee1bb1cf62f552a89e2ff344526a06` | 223 | 3043 | 21 |
| 0059-repair1 | `999a1fa621755b84d087349fa24d05df05df9f2d` | 223 | 3043 | 21 |

Tutti e dodici i confronti coincidono, uscita 1. Isolando la chiamata
a `validate_runtime_evidence.py` con `--task`, `--non-skipped` e
`--manifest` sulla copia temporanea, il primo risultato manca di
`method` in tutti i casi. Nei quattro sigilli dal 0056 al 0059 sono
cambiati dopo il commit anche i tre file di stato. Nessun record
storico modificato.

Per i 132 casi di `late_cases()` usare `late_repo` nel modulo di test.
Il test locale fornisce i due tipi di blob storici con dati sintetici
per funzionare anche su clone superficiale. Il confronto distinto ha
usato gli oggetti reali. Passare alla fixture i byte del manifest G5
alla base indicata e del log 0056 al commit WIP. Nel repository effimero
rendere disponibili gli oggetti originali con `objects/info/alternates`
e collegare in `scripts/` solo il validatore fidato dell'iterazione 6
per la sorgente originale. Eseguire entrambi i programmi sul medesimo
commit della fixture, eliminando le copie alla fine.

Uscita e JSON identici per i 132 casi, 7 accettati e 125 respinti.
Per 0058 e 0059 il controllo AST richiede nomi semplici di funzioni
mentre il validatore odierno richiede un riferimento con percorso.
I test confrontano l'intero elenco ordinato dei motivi, inclusi i
rifiuti aggiuntivi per classe errata. L'esito complessivo da solo non
discriminerebbe il difetto. SHA-256 del riepilogo dei 144 confronti
`d97403eec9b972219a648da5ee41469afd4b902d83c8142596b34b7e4cb1f6dd`.
Ripetuti anche i 32 confronti 0050 e gli 85 di 0051–0054 senza
divergenze. Restano nove profili delle remediation, gli altri
strumenti e la redazione.

## Iterazione 8 di stima 3 (stop a 3E), ciclo 0 — nove profili di remediation

Codex, riserva OpenAI, modello indicato da ASTRA-63 `gpt-6.3-astra`,
effort non esposto. Partenza da `af7fe30f85cd7ecb6fdf65f0fb30e441905b69d6`.
Rimisurate le nove sorgenti `rem-*/check_evidence.py` della tabella
iniziale, tutte con lo SHA-256 già registrato. Le varianti con suffisso
`-impl` e `-r1m` provengono rispettivamente da `rem-0024-impl` e
`rem-0019-r1m`. Per REM-0024 il nome del profilo omette `-impl`.

### Oracolo e limiti

Confrontare con il programma della riga corrispondente, sullo stesso
repository temporaneo e sullo stesso commit. L'oracolo comprende il codice
di uscita, il JSON completo e l'ordine dei motivi. I programmi leggono
oggetti Git. Nessun checkout o avvio di codice dai commit in esame.
I risultati descrivono i controlli storici. Non danno credito di qualifica.

| Profilo | Revisione | Con il padre | Con la base corrente | Casi sintetici |
| --- | --- | --- | --- | ---: |
| rem-0019 | `9099f7b6a677cc9695dec61150340911271bde5a` | PASS | PASS | 6 |
| rem-0019-r1m | `90b30fff981935cb48f63a890ec13f33190591e8` | KeyError | KeyError | 13 |
| rem-0020 | `4f1c4ef439a1c0fc6c2a42742c8069756373af8e` | PASS | FAIL | 9 |
| rem-0021 | `3845e4af0fc110aa3cc571e4517533d507c124c1` | PASS | FAIL | 9 |
| rem-0024 | `22b93473024cfabb3d013f3516a57eff289c8c0a` | PASS | FAIL | 12 |
| rem-0025 | `4e9f51a166644685831a46cc6204719df88acc35` | PASS | FAIL | 12 |
| rem-0026 | `054b6eb12731f48085235e341ee36109190f2a51` | PASS | FAIL | 12 |
| rem-0027 | `f48452c647772a6dd0ab17fdbd88e8543113ed57` | PASS | FAIL | 13 |
| rem-0027-r1 | `5cb0f629d084833f34d4494c4770d9e7090322b1` | PASS | FAIL | 16 |

Le due colonne cambiano solo la ref `origin/main` in un repository bare
temporaneo. Per le ultime sette righe il manifest alla base
`018c04106c8b0094253072518ef7d9ed6a0d1126` comprende altre modifiche.
I programmi le respingono. REM-0020 e REM-0021 preservano le righe G5
per task. Da REM-0024 contano prefisso del caso, gruppo dei task del gate,
hash del nodo JUnit e branch. Per REM-0027 r1 si verificano anche il blob
dei test a `d577c62`, il secondo RED e gli equivalenti dichiarati.

REM-0019 usa il riferimento fisso `df444af`. La variante r1m distingue
campagna e integrazione. Entrambe leggono cinque ordini da 390 casi e
119 isolati. La variante r1m conserva il limite storico di 4500 secondi
nella lettura dei dati. I limiti delle campagne correnti restano invariati.
In entrambe le letture di `90b30fff` manca la chiave
`artifact-collected.txt`. Uscita 1 in entrambi i programmi. La sorgente
interrompe l'esecuzione con KeyError, il comando versionato restituisce
`FAIL` e la classe dell'errore senza traceback o dati grezzi. Su queste
due letture il confronto è limitato a uscita e tipo di errore.
Sugli altri 16 confronti storici il JSON coincide byte per byte.
Rimisurato il 2026-12-18 al commit `ccf1447c` dopo la riparazione VF-001:
tutti e 16 i confronti (otto profili per due letture) coincidono di nuovo;
le due divergenze introdotte da `f9053569` sono chiuse.

### Riproduzione

Dalla radice del worktree fidato, con la storia disponibile, per ogni
riga porre `revision` e `profile` ai valori della tabella. Porre
`original` al file della tabella iniziale dopo averne controllato il
digest. Per la seconda esecuzione sostituire `$revision^` con la base
corrente riportata sopra. Usare ogni volta una nuova directory temporanea.

```bash
(
  set -eu
  archive=$(mktemp -d)
  trap 'rm -rf -- "$archive"' EXIT
  git init -q --bare "$archive"
  git rev-parse --path-format=absolute --git-path objects >"$archive/objects/info/alternates"
  git -C "$archive" update-ref refs/remotes/origin/main "$(git rev-parse "$revision^")"
  old=0
  new=0
  python -I "$original" "$archive" "$revision" >"$archive/original" || old=$?
  python -I scripts/evidence_tools/check_evidence.py "$archive" "$revision" --profile "$profile" >"$archive/port" || new=$?
  test "$old" = "$new"
  cmp "$archive/original" "$archive/port"
)
```

Per r1m verificare invece di `cmp` l'uscita 1 e KeyError come sopra.
Per i casi sintetici usare le parametrizzazioni di
`test_shared_requalification`, `test_later_remediation_checks` e
`test_historical_order_and_marker`. Per la prova differenziale materializzare
le fixture di `remediation_archive` e `order_history` con `git read-tree`,
`hash-object`, `update-index`, `write-tree` e `commit-tree` nel repository
bare temporaneo. Per le coppie partire da `df444af`, con predecessori e
manifest della fixture nella ref locale `origin/main`. Per r1 usare il
blob del test da `d577c62` tranne nel negativo sul blob. Per gli ordini
partire da `df444af`, per il marker da `c5a02c4`. Cambiare il solo blob
del test 0049 nel commit di codice e usare quel commit anche come testa
della campagna, dello stage e dello stato nella fixture r1m. Conservare
i record del ciclo zero da `9099f7b6` salvo il negativo apposito.
Sostituire le identità sintetiche con quelle Git, ricalcolare i digest
dall'interno verso l'esterno e mantenere il difetto di ogni negativo.
Eseguire i due programmi sul commit risultante. Eliminare solo l'archivio
temporaneo. Nessun file degli alberi sotto esame è stato eseguito.

### Riscontri

RED `5d78fa012119198b9d54d94de54523a4b1967fa5`, uscita 1 con 102
KeyError sulla selezione del record e 211 PASS. SHA-256 del log
`7627d32535cc297af79963c7aa1dffa13b1c7d413420d5de0870aed53e064b8c`.
Durante lo sviluppo corretti un errore di indentazione e un campo
`result` mancante nella fixture degli ordini. La prima costruzione
delle copie Git non allineava la testa nei metadati e il caricamento
con prefisso richiedeva un worktree. Entrambi i tentativi sono diagnostici.
GREEN `b0d0cbf3b72c44c061faa308afea622b2c51ab19`, strumento SHA-256
`f11204d224f16666c67889d4145b982620715639aae0f5fa8451d43a1b6a48ab`.
Ripetuti i comandi pytest e mypy dell'iterazione 7 con cinque ulteriori
casi locali. 318 PASS mirati, 471 PASS complessivi, zero skip, mypy
strict verde su entrambi i file e sui 164 sorgenti del progetto.
Per tutti i 102 confronti sintetici coincidono JSON e uscita, 9 accettati
e 93 respinti. SHA-256 dei riepiloghi locali dei confronti sintetici
`7197b1102757097543ddc7c59b8226863231a0cac36aa0091782553d5dc92d5b`
e storici
`d9d293889a4f09fa2c56563d2d4d23deb67609d190fff95d79bdc5e2fe84075b`.

Sono ora disponibili i 21 profili di check_evidence.py. Restano la
classificazione degli altri strumenti, la redazione alla fonte e la
rimisurazione dopo REM-0074. Nessuna modifica a sigilli o claim.

## Iterazione 9 di stima 3 (stop a 3E), ciclo 0 — registrazione alla fonte

Codex CLI di OpenAI, riserva, modello indicato da ASTRA-63 `gpt-6.3-astra`,
effort non esposto. Base del passo `8b790f414d90b86e7fcbe32ca561d965559686f3`.
La riga Registrazione della matrice si applica ai nuovi record dalla futura
integrazione. Lo strumento è nuovo e non deriva da uno script esterno.
Nessun cambiamento ai produttori storici, a D04/D05 o ai record sigillati.

### Interfaccia e controllo indipendente

Dalla radice del repository invocare
`python scripts/evidence_tools/registration.py prepare` con un oggetto
JSON UTF-8 su stdin. Il campo `record` contiene i metadati con `commit`
completo, `tools` la lista esplicita e non vuota dei percorsi Python o
shell del repository, `raw_output` il testo esatto del log. L'uscita
contiene il record e la stringa da scrivere in UTF-8 senza aggiungere
terminatori. La mappa `evidence_tools` associa i percorsi agli SHA-256
dei blob regolari al commit. La lettura non esegue il codice e ignora
le sostituzioni di oggetti Git. Un link, un percorso ambiguo, una
collisione fra chiavi redatte o la presenza dei campi di uscita nella
bozza fanno fallire la preparazione.

Il comando conta in `raw_output_redactions` ogni sostituzione nel log,
nelle chiavi e nei valori del record, per categoria `home` e `email`.
La home Linux sotto la directory degli utenti diventa `~`. Gli indirizzi
ordinari diventano `[redacted-email]`. Restano ammessi il nome locale
`noreply` e il dominio esatto `users.noreply.github.com`. Il digest
`raw_output_sha256` riguarda i byte pubblicabili. Il chiamante deve
fornire testo decodificato, già privo di segreti. Il controllo lessicale
non interpreta comandi dinamici, testo offuscato o allegati binari.

Con `check` l'ingresso è la coppia pubblica. Il controllo ricalcola
entrambi i tipi di digest, esamina anche le citazioni letterali sotto
`scripts/evidence_tools/` e rifiuta riferimenti esterni a script.
La lista degli strumenti resta responsabilità del produttore. Per
dimostrare anche la completezza rispetto alla bozza e i conteggi serve
`compare` con i campi `source` (ingresso privato di `prepare`) e
`published` (coppia pubblica). Il confronto avviene sul JSON ordinato
e preserva tipi e terminatori del log. In caso di errore sui dati
l'uscita è 1, senza contenuto su stdout e con diagnostica fissa.

### Prove

- RED `8c3a27b30f78d6aab4fb33bbe9584ef80fb4721a`. Primo log completo,
  codice del supervisore non conservato. Ripetizione con uscita 1,
  60 fallimenti per CLI assente, SHA-256 del log
  `b8469d6ef13866a6be428fdc0b249fe472fdf7c7354d225b9872adbd8b4a0b21`.
- Dopo 60 PASS, estensione dei casi a `f5ec2e48632266e7b799bbed702be464b8e39272`.
  La prima versione locale dello strumento, SHA-256
  `c76dec13325b1644c63c54be8dea1cd34679ee924b4864a419932b5793e7c0fb`,
  perdeva prefissi di opzioni e percorsi durante la redazione e accettava
  citazioni prive di binding. Uscita 1, 6 fallimenti e 61 PASS, log
  `eaf034a7bca91f1ffb8f40f167f9264a9dbf4b9b3c4b4b7204555fa27104d4e8`.
- GREEN `61f512d78eb4e6163ae601ca073b514c961c05de`, strumento SHA-256
  `ce25b44e805e1674197a0c3b1340793c274ccf058ff9da133b592d7dd741d58a`.
  67 PASS mirati, 538 PASS nella regressione combinata inclusi i mirati,
  zero skip. Mypy strict verde sui due file e sui 165 sorgenti.
  Il validatore del piano ammette solo i due percorsi aggiuntivi.
  Il primo assestamento ha riscritto i digest. Ripetuto con il riferimento
  completo della base, il piano è stabile al secondo e al terzo passaggio.

```bash
python -m pytest -q reports/tests/test_rem0075_registration.py --tb=short
python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short
python -m mypy --strict scripts/evidence_tools/registration.py reports/tests/test_rem0075_registration.py
python -m mypy
```

Controllo distinto al GREEN. Usare come lista i cinque percorsi di
`git ls-tree -r --name-only "$commit" scripts/evidence_tools`. Per ciascuno
confrontare il risultato con `git show "$commit:$path" | sha256sum`.
Il log di prova contiene la parola test, uno spazio, la home corrente
seguita da `/record` e CRLF. Atteso dopo la sostituzione
`28f09d5b58764887f0261c193f6c454249cb045cf15a2efb0a54ed7ccde1ddc4`.
Cinque corrispondenze, `check` e `compare` positivi. Sostituendo un
digest alla volta con 64 zeri, cinque rifiuti.

### Inventario residuo prima della qualifica

Rimisurare i 205 percorsi della tabella iniziale e separare i 40 con
i quattro nomi della matrice già trasferiti, le due copie identiche di
`supply_scan.py` coperte nell'iterazione 3 e le sette operazioni
dell'iterazione 2. Per ciascun percorso residuo contare con `ast.walk`
le definizioni Python sincrone e asincrone, anche annidate. Contare le
righe con `bytes.splitlines()` anche per le 34 shell. Non eseguire le
sorgenti. Non contare le definizioni come criteri soddisfatti.

| Funzione da esaminare | Percorsi | Digest distinti | Righe | Definizioni Python |
| --- | ---: | ---: | ---: | ---: |
| Confronto di guard, rinomina, righe e corpi AST | 4 | 4 | 265 | 20 |
| Generazione di record, lettura JUnit, raw, manifest e sigilli | 14 | 14 | 7178 | 178 |
| Scansione di celle, ruoli, percorsi, registro e coerenza | 25 | 25 | 2802 | 40 |
| Diagnostica, mutazioni, fault, fixture e controlli candidati | 36 | 36 | 10154 | 414 |
| Raccolta risultati, supervisione, preflight e avvio | 77 | 76 | 4877 | 74 |
| Totale | 156 | 155 | 25276 | 726 |

Le ultime due righe operative includono programmi misti. Per decidere
cosa portare occorre ancora distinguere per ciascun risultato il calcolo
usato nel record dall'esecuzione di una prova o dal semplice avvio.
Restano separati i temporanei descritti nell'iterazione 2. Nessun credito
per le parti residue. Prima della qualifica servono la decisione
sull'estensione, la rimisurazione dopo REM-0074 e i controlli previsti.

## REM-0075, iterazione 10 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. Codex (OpenAI, modello indicato da ASTRA-63
`gpt-6.3-astra`) ha svolto la classificazione prescritta da
OCOR-DEV-REM-0075-ITERATION-LIMIT (2026-12-13). Il riferimento per i
numeri di riga è questo dossier a `4133ee2f53848e892a52959eb7f57c18754c3529`.
Per ogni riga valgono percorso, SHA-256 e primo riscontro già riportati
nella tabella iniziale. I riscontri nei record sono alla base `018c04106c8b`,
salvo le revisioni esplicite sotto. Nessun programma storico eseguito.

**Esito della classificazione.** Restano da trasferire funzioni da 146
percorsi (145 impronte). Dieci percorsi sono esclusi. La coincidenza di
byte riguarda le righe 265 e 267. Restano distinti i loro due impieghi.
Per i programmi misti si trasferisce solo la trasformazione da dati o
osservazioni a risultati citati. Restano fuori avvio di processi,
gestione di credenziali, scritture di stato, modifiche del codice,
attese, gestione del ciclo di vita dei servizi e invio di richieste.
La presenza del percorso in un traceback, da sola, non attribuisce
al programma la produzione del risultato.

### Acquisizione e limiti

Per ripetere il conteggio, estrarre le tre colonne fra backtick delle
righe 111–315, scartare le sette righe ops e i nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`). Nelle 156 righe rimaste verificare
la presenza del percorso nella riga del riscontro con `git show`. Leggere
solo sorgenti regolari, senza link, nella directory prevista. Confrontare
il digest sui byte prima di leggere l'AST o il testo. Su questa macchina
143 posizioni originali coincidono. Le altre 13 coincidono usando le
fonti seguenti, senza ripristinare file nelle posizioni originali.

| Riga | Provenienza alternativa, relativa alla directory del loop |
| --- | --- |
| 158, 207 | `rem-0019-marker/modules.py` e `rem-0019-marker/run_nodes.py` |
| 188, 203 | `rem0019-assembly-20261014/qualification_reports.py` e `rem0019-codex-20261012/gates.py` |
| 157 | Log `20261011T032130-implementer-claude.log`, riga 91, corpo del documento incorporato nel comando, dopo decodifica JSON |
| 201 | Log `20261011T140510-implementer.log`, patch riga 11397, 96 righe aggiunte |
| 202, 187 | Log `20261011T150510-implementer.log`, patch righe 12957 e 13762, rispettivamente 67 e 62 righe aggiunte |
| 204, 205 | Stesso log, righe 46150–46168 e 46171–46191. Decodificare i backslash raddoppiati e la quotatura del confronto di disuguaglianza, senza valutare la shell |
| 206 | Log `20261011T163939-implementer.log`, 38 righe dalla 13067 |
| 159 | Log `20261012T022703-implementer.log`, 30 righe dalla 19063 |
| 186 | Log `20261012T052244-implementer.log`, 534 righe dalla 15207 |

Nei log in `logs/` contare dalla riga 1, conservare LF finale e togliere
solo il primo `+` dalle righe aggiunte delle patch. Risultato complessivo
25.276 righe con `bytes.splitlines()`. Il confronto prova l'identità col
censimento iniziale. Dove il record non fissa la sorgente, rimane da
dimostrare l'equivalenza di comportamento. I temporanei dell'iterazione 2
restano separati da questi conteggi.

### Confronti AST e consumatori

| Righe | Esito | Output e riscontro indipendente |
| --- | --- | --- |
| 111 | PORT | `equivalence.json` nella directory dello script ha lo SHA-256 completo di `blockers[52].equivalence_proof.result_sha256`. Anche il digest dello script coincide. In `summary` tutti e tre i controlli respingono 34 casi su 34. Le sonde di divergenza restano distinte |
| 115 | PORT | In `ast_iter3.txt` prendere le quattro righe contenenti `substitutions in tree` e quella che inizia con `RESULT`, unirle in ordine con spazio, barra verticale e spazio. Coincidono col suffisso di `existing_tests_ast_comparison.rename_comparison` di REM-0054. Sostituzioni 12, 18, 1, 2. Il dettaglio riga per riga non è nel campo |
| 119 | PORT | `existing_tests_ast_comparison.modules` di REM-0060 è uguale come JSON ordinato per posizione a `rem-0060/iter7/ast_detail.json` per entrambi i moduli. La copia di iter6 differisce per il mission thread. Il consumatore indica la ripetizione a `0f86246` |
| 120 | PORT | In G2, `OCOR-DEV-REM-0062.requalified-rem0063-cycle12.json`, rimisurati i due blob di `syntax_tree_comparison.module` a `sealed_commit` e `commit`. Con le definizioni per nome qualificato delle classi e `ast.dump` senza posizioni si ritrovano 11 corpi identici su 11, 3 aggiunte, nessuna rimozione. Ricostruendo stdout nell'ordine delle righe 62–80 della sorgente, con LF finale, coincide lo SHA-256 `dde3a13c07f67c6e5556c26870904a9be963b7b5c578cc20d6ed2902a0604728` di `syntax_tree_method` |

### Produttori e consumatori

Per le coppie record e log usare `git show <revisione>:<percorso>`,
calcolare SHA-256 sui byte del log accanto al JSON e confrontare con
`raw_output_sha256`. Per ciascun elemento di `requalifications`
confrontare il digest dei byte di `record` con `record_sha256` alla
**stessa revisione candidata**. I prefissi mostrati identificano il raw
per la lettura, i confronti usano tutti i 64 caratteri. Si confrontano
gli artefatti disponibili, senza generare di nuovo record o sigilli.

| Righe | Esito | Revisione, output e consumatore |
| --- | --- | --- |
| 185 | PORT | `42992d67`, G6 0061, raw `35277c4e1de5`. Il builder produce coppia e voci di manifest, il record cita la ricostruzione e distingue 13 risultati di requisito |
| 186 | PORT | REM-0019 `.r1-marker` e G4 0049 `.requalified-rem0019-r1-marker` leggono lo stesso raw `59dcafc26ca4`, identico byte per byte. I percorsi corrispondono alle righe 38–39 e 517–532. Il deposito finale viene dalla nuova campagna di `90b30fff`. Il sorgente storico censito nello stato non prova di aver prodotto quel deposito |
| 187 | PORT | Righe 38–62, confronto di 119 isolati e cinque ordini da 390, digest degli artefatti in `qualification-complete.json` e binding in `integration-base-gate.json`. Il controllo della richiesta storica esige `qualification_complete` vero, mentre `qualified_for_final_merge` resta falso. Riscontro del contratto nel log del 20261011T150510 cercando `assert integration.get('qualification_complete')`. Output originale integrale non disponibile nella base, confronto dei byte NOT_EXECUTED |
| 188 | PORT | Righe 35–54, conteggi JUnit ed esiti. Il builder di riga 186 richiede PASS e legge ogni risultato alle righe 372–374. Nel raw REM-0019 la voce `assurance-qualification-reports.json` contiene otto risultati, stato PASS e le quattro chiavi emesse. SHA-256 del testo decodificato `55af949a2dee6923171849b2182e33e02c36275e6189f6c5e97f41662406dcf9`, uguale alla voce di riga 886 del record |
| 189 | PORT | `a40b82f8`, REM-0049, raw `1833199b7cea`, 10/10 |
| 190 | PORT | `69bffc6b`, REM-0051 `repair-1.json`, codice `4adab1de743d`, raw `5dac88aebdf1`, 4/4 |
| 191 | PORT | `0175e61e`, stesso nome del record ma codice `ce38113dd77c`, raw `8b1b8a60df40`, 4/4 |
| 192 | PORT | `18516d76`, REM-0051 iniziale, raw `313f379fd89b`, 23/23 |
| 193 | PORT | `5ed8fe10`, REM-0052, raw `438ee05cab27`, 13/13 |
| 194 | PORT | `7853a59a`, REM-0053, raw `97455e0adc95`, 9/9 |
| 195 | PORT | `84443cf9`, REM-0054 ciclo 0, raw `e6bfd303df60`, 11/11. La revisione storica precede il revert |
| 196 | PORT | `ca877bcb`, REM-0054 ciclo 1, raw `b5f2e30ec07f`, 12/12 inclusa REM-0053 |
| 197 | PORT | REM-0068, estrarre con `ast.literal_eval` la lista `POINTS`. Tutte le 26 triple coincidono in ordine con `assigned_cycle_2.analysis.points` su `point`, `disposition`, `note` da `1dc956b7` al sigillo. Solo 15 oggetti interi coincidono alla base, gli altri 11 hanno anche `after_the_preventive_review`. Il raw `4e02244b3595` appartiene al record, non è generato da questa assegnazione |
| 198 | PORT | REM-0071, `roles.json` accanto allo script coincide con `seal_role_scan.stdout_sha256`, 29 confronti. Anche `command_sha256` coincide. Il digest `767b5c9ae644…` della regressione G4 di 0049 coincide con `regression.record_sha256` e compare nel manifest. Trasferire il controllo e il calcolo dei byte, senza autorità di sigillo |

Le righe 189–196 coprono 86 riferimenti su 86. Per i candidati con
successivo sigillo l'impronta di un JSON sigillato non può sostituire
quella del candidato. La prova di riga 195 resta storica.

### Diagnostica, raccolta e scansioni

Le righe raggruppate condividono la destinazione funzionale. Ogni
variante conserva il riscontro e il digest della propria riga, anche
quando il file si chiama come quello di un'altra campagna. PORT
indica il calcolo da coprire con prove differenziali. ESCLUSO indica
l'assenza di un risultato da trasferire secondo il criterio del PO.

| Righe | Esito | Risultato da trasferire o motivo dell'esclusione |
| --- | --- | --- |
| 142,168,200,265–268 | PORT | Righe comando, uscita, durata e digest di log prima dei traceback nelle qualifiche Fuseki e nelle prove di REM-0017. Conservare il risultato parziale come diagnostico, senza contarlo come successo |
| 143–145,177 | PORT | Osservazioni delle sonde INFO-A, INFO-C e RVW-03 su isolamento, persistenza, quota, stop e autorizzazione. Risultati dei confronti usati negli audit di REM-0025–0027 e REM-0024, senza credito di qualifica |
| 146–150,152–153 | PORT | Esito per mutante e sintesi dei sopravvissuti o del ripristino nei record G5 di 0051–0055 e 0058–0059. Conservare separatamente il risultato del controllo senza mutazione |
| 151 | PORT | Separare esito e digest dei mutanti di 0056 dalla prima traccia diagnostica. La sorgente locale `6adc91b06…` differisce dal testo UTF-8 della voce `mutation-probe-script` nel raw G5, SHA-256 `ab7290dd19030852f79f93914965f3bd44d9871b1e235a04f7582e20b35a5d0b`. Il confronto deve distinguere le due versioni |
| 154–155 | PORT | REM-0069, lettura dei codici di uscita registrati, inclusa la distinzione fra assente e vuoto per ciascun comando |
| 156 | PORT | Verdetto sull'artefatto con plaintext mascherato, consumato nei campi `oracle_RED` e `oracle_GREEN` dal builder di riga 186 |
| 157 | ESCLUSO | Inietta il 500 nella fixture. Il risultato citato è il test in `vf001-probe-red.xml`, prodotto da pytest. L'iniezione non calcola il verdetto |
| 158,173,270 | PORT | Ordine effettivo, tempi, conteggi, residui e stato per modulo o isolato. I progressivi alimentano i confronti di REM-0019 |
| 159 | PORT | `require_full` verifica identità, unione, assenza di errori, durata, risorse e report prima dei produttori 186 e 187 |
| 160 | ESCLUSO | Il confronto senza backend usa il log e l'XML emessi da pytest. La shell controlla l'ambiente, avvia e riporta il codice di uscita senza confrontare i due insiemi |
| 161–162 | PORT | Campioni memoria e carico per corsia e campi del limite di richieste. Conservare solo le osservazioni usate in REM-0056, senza credenziali |
| 163–165 | ESCLUSO | Prototipo e due varianti di selezione REM-0068 elencati nell'azione storica per valutare opzioni. Sono gli oggetti della misura. Nessuno dei tre è il produttore della verifica del proprio comportamento |
| 166 | PORT | Simbolizzazione della diagnosi offline di REM-0017, corrispondenza fra posizioni e simboli |
| 167 | PORT | Baseline, hash e modifiche ammesse nel confronto del workflow in `pin-rebalance-20261015.json`, con digest della sorgente. Il traceback RED non è la prova positiva |
| 169–170,176 | PORT | Ricalcolo distinto degli ingressi, log, conteggi e corrispondenze del candidato nei controlli REM-0019 e 0048 |
| 171–172 | ESCLUSO | Test di regressione del watchdog e della pulizia fixture. Esercitano i guasti, pytest emette gli esiti. Nessun produttore autonomo del report |
| 174–175 | PORT | Confronto di identità locale di Fuseki e osservazioni RED sulla receipt nei due cicli di 0049 |
| 199 | PORT | `campaign_result.json` per il candidato Fuseki, con conteggi JUnit, durata ed esito del supervisore |
| 201–203,206–207,271–272,274 | PORT | REM-0019, raccolta e unione della suite, provenienza e confronto delle risorse, esiti dei gate, profilo di avvio, risultati JUnit e di processo per nodo. Escludere la copia di credenziali |
| 204 | ESCLUSO | Check della sola sincronizzazione di stato sull'igiene. Censito fra gli artefatti, il suo `hygiene-state-gates.json` non alimenta il gate di qualifica di riga 187 |
| 205 | ESCLUSO | Osserva i check della PR di stato. I file `hygiene-state-ci-*` non sono risultati della campagna e non alimentano il record di riga 186 |
| 208–209,212–214,216,220,222,228–229,234,239–241,246,251,264 | PORT | Riepilogo dei gate per fase, stato del comando, log e identità degli ingressi. Distinguere il controllo sull'unità dal controllo sul candidato in `gates.json` |
| 210–211,215,217,221,223–224,230–231,235,242–243,247–248,252,255,258–259,262–263 | PORT | Proiezione JUnit ordinata per caso ed esito e impronta RED/GREEN. Trasferire il calcolo incorporato nelle shell, preservando la variante root o CI |
| 218,225,232,236,244,249,253,256,260 | PORT | `commands.jsonl`, digest degli output e verifica dei conteggi. Separare le fasi dei run di qualifica dalle letture di JUnit |
| 219,227,233,237,245,250,254,257,261 | PORT | Cattura `backend_images.json` e osservazioni di alimentazione e risorse utilizzate dai builder. Escludere gli avvii. Per esempio REM-0059 legge le immagini e i log alle righe 256–259 e 464 del suo builder |
| 226,238 | PORT | Solo le osservazioni di memoria o alimentazione nel rerun C e nella fase seriale B2. Le esecuzioni restano a carico di `qualify_run.py` |
| 269,275 | PORT | Prova di scomparsa del nodo e provenienza del remover, esito negativo e tempi. Distinguere il tentativo 4 dalla prova v2 del tentativo 5 |
| 273 | ESCLUSO | Avvia `prepare.py` e `driver.py` e inoltra lo stato. Il file di avanzamento contiene orari e uscita, mentre i calcoli consumati sono nelle righe 271–272 |
| 276 | PORT | Costruzione dell'indice inverso di REM-0046 dai dati curati |
| 277,279,292 | PORT | Conteggio e rilievi sulle celle dei record di REM-0059, REM-0060 e REM-0063 |
| 278,290 | PORT | Integrità dei riferimenti al registro e confronto di intestazioni e stati, mantenendo distinte le anomalie storiche |
| 280,284–289,291,293–294,296 | PORT | Confronti di coerenza e ruoli fra record e revisioni, distinguendo riparazioni e riesami |
| 281–283,295,297 | PORT | Confronti di ammissione, inventario dei percorsi e copertura dei controlli interni di REM-0062 e REM-0064 |
| 298–300 | PORT | Scansioni combinate di REM-0068 e REM-0070. Conservare per ciascuna modalità ingressi, conteggi e motivi di rifiuto |

### Stima aggiornata

La partizione del residuo in ordine di tabella è 4/4 confronti AST,
29/36 diagnostici, 14/14 produttori, 74/77 programmi di esecuzione e
25/25 scanner. I conteggi misurano percorsi con almeno una funzione
da portare. Nessuna deduplicazione per nome. La stima è di **24 iterazioni
residue**, ciclo 0, senza limite di iterazioni per decisione del PO.
Per i confronti AST si stima un passo, per i produttori cinque
(0061, REM-0019, REM-0049/0051, REM-0052–0054, REM-0068/0071),
per diagnostica e mutazioni quattro, per i programmi misti sei
(JUnit, gate, osservazioni, comandi, indipendenza, teardown),
per gli scanner tre e per i temporanei uno. Restano quattro passi
per rimisurazione dopo REM-0074, revisione, qualifica e integrazione.
Stima da rivedere dopo le prime prove differenziali. Un confronto di
forma o un riferimento al solo percorso non chiude una variante.

Il prossimo RED riguarda le righe 111, 115, 119 e 120. Separare il
risultato stampato dal codice di uscita e confrontare anche un cambio
del solo ordine delle funzioni o dei decorator. Nessun port in questo
passo. Restano invariati E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED,
PoC e Production NO-GO.

## REM-0075, iterazione 11 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. Codex (OpenAI, designazione ASTRA-63
`gpt-6.3-astra`). Base del passo `027f31be`. Autorità e impronte delle
quattro sorgenti come nell'inventario alle righe 111, 115, 119 e 120
di `4133ee2f`, ricontrollate prima del port. Questa iterazione riguarda
solo i confronti AST. Nessuna modifica alle prove di ammissione di CI.

### Contratto prima del RED

Dalla radice del worktree, Python 3.12.11. Estendere
`scripts/evidence_tools/ast_compare.py` e
`reports/tests/test_rem0075_ast_compare.py`. Unica nuova ammissione nel
validatore del piano per `scripts/evidence_tools/guard_equivalence.py`,
con assestamento dei due file del piano. Le differenze danno uscita 0,
anche per OTHER_DIFFERENCES. Errori di lettura o sintassi danno uscita
non zero. Vietato importare i moduli confrontati. Oracoli indipendenti
dal port, con confronto di stdout byte per byte e controllo separato
dell'uscita. I test usano dati sintetici o oggetti Git del repository,
senza dipendenze dalla directory privata del loop.

| Riga | Comando e risultato atteso | Controprova |
| --- | --- | --- |
| 111 | `guard_equivalence.py ROOT BASE` ripete i 34 casi e le quattro sonde storiche. ROOT alla revisione e92bdef5, BASE 82b71d0. SHA-256 del JSON completo con LF finale `ea005446ad600a79091b54d39cf7d80c265b4b93e23aabdad7a208af96f4d153`. Usare soltanto le definizioni delle prove storiche dal blob fissato di e92bdef5 con verifica dell'impronta. | Le due ricollocazioni e le due variazioni di commento discriminano i tre controlli. Rifiutare mutazioni senza effetto e input mancanti. |
| 115 | `ast_compare.py --rename BASE PATH...` applica la mappa agli attributi e alle costanti stringa esatte, salvo le due costanti negative di 0048. Stampa conteggi e differenze di riga nell'ordine degli argomenti. | Un altro attributo, uno scambio di decorator o un hunk non uno a uno cambia il verdetto. |
| 119 | `ast_compare.py --detail BASE PATH...` confronta per nome semplice in ordine di visita, comprese funzioni asincrone, helper e metodi. Assert per espressione e numero, raises e decorator come multinsiemi. JSON indentato di uno spazio, nell'ordine dei file. | Cambio di espressione, numero, raises o decorator. Invertire solo l'ordine dei decorator o delle funzioni non genera un delta. Distinguere le due revisioni di REM-0060. |
| 120 | `ast_compare.py --execution ROOT` confronta il modulo di test di check_execution_commit_inputs con 7e9c16b4. Nome qualificato dalle classi, corpo intero con decorator, SHA-256 sui byte dei file. | Metodi omonimi, aggiunta, rimozione e cambio del solo ordine dei decorator. Lo scambio di funzioni indipendenti cambia il digest del file ma non quello dei singoli nodi. |

Per il riscontro reale usare le quattro destinazioni identificate al
passo 10. Richiedere i byte integrali anche per il dettaglio delle righe
di REM-0054 e per le due uscite di REM-0060. Nessun credito qualificante.

### Risultato dei confronti

Il contratto è a `d662ab5f`. RED a `a00b2fc5` con 19 fallimenti
(18 interfacce non disponibili, un comando assente), 38 PASS, uscita 1.
SHA-256 del log diagnostico locale
`4ce684ffd26222107bf366778b35335c20c55615939f54f7eb0ea97675ba0393`.
La prima implementazione supera i 57 casi. Con l'aggiunta delle prove
di proprietà ho corretto un errore nella generazione delle coppie di
decorator. La controprova sulla rimozione di un workflow non mutato resta
RED sul primo port locale, prima del controllo dell'inventario. Prova
a `d6afaafe`, 1 FAIL e 58 PASS, uscita 1, SHA-256
`2141ecf6884ed9d502b841d020e110a3c18cae030aff5c861efbdd0b01ca05c3`.
La prima versione locale dello strumento non è un commit separato.
GREEN a `d541efcc`, 59 PASS senza skip. SHA-256 degli strumenti a quel commit

- `ast_compare.py` — `f111e75a1220abd5c530bbd101d1a3ec5079a5ff5acb23383a888e4ad5b19ba9`
- `guard_equivalence.py` — `ea66b3ffa843ea543e01c5636148554b52bf8c86731333a5347873e34244f597`

Per ripetere i confronti usare la storia Git completa. Eseguire i due
comandi del commit GREEN sui worktree della tabella, dall'esterno dei
moduli in esame. Le fixture in `test_rem0075_ast_compare.py` preparano
solo i percorsi necessari con indici separati. I cinque risultati hanno
uscita 0 e coincidono byte per byte sia con l'esecuzione delle sorgenti
misurate, sia con le impronte delle uscite storiche. Per REM-0063 il
riscontro storico è l'impronta di stdout nel record.

| Profilo | Revisione, ingresso e ordine | SHA-256 di stdout |
| --- | --- | --- |
| REM-0038 | e92bdef5, BASE letterale 82b71d0 (anche chiave del JSON) | `ea005446ad600a79091b54d39cf7d80c265b4b93e23aabdad7a208af96f4d153` |
| REM-0054 | a1f27509 contro il genitore 060e1f5b, percorsi RENAME_PATHS | `f1350cf9858ab836acbdea4cd9348f76c41ecf2f751c84305236d43d19c1da46` |
| REM-0060 iter6 | 20b7316c contro 913b43d, percorsi DETAIL_PATHS | `62d39318269af0817e435fce4e653d22e35e55153052c7728912f31f25fae0a3` |
| REM-0060 iter7 | 0f862465 contro 913b43d, percorsi DETAIL_PATHS | `dbade9fad8dba7a20c7695bdacaf64886309b24f1f6afd5823bfc5818f749c6e` |
| REM-0063 | 43fdba6d contro il modulo fissato a 7e9c16b4 | `dde3a13c07f67c6e5556c26870904a9be963b7b5c578cc20d6ed2902a0604728` |

Controprova di provenienza per REM-0054. A ff0508c0 contro 78ba179
lo script originario restituisce OTHER_DIFFERENCES, uscita 0, perché
nel test REM-0053 cambia anche la gestione dello stop. Il confronto
delle sole rinomine richiede l'intervallo specifico indicato sopra.

| Percorso | Oracolo e prove | Esito |
| --- | --- | --- |
| REM-0038 | `test_guard_equality_and_divergence` ripete i 34 mutanti e le quattro sonde. Il port verifica SHA-256 dell'intero guard di e92bdef5 prima di compilare solo righe 560–810 e 896–940. La sorgente proviene dalla storia dello strumento. Gli input del worktree restano dati. | PASS, tutti e tre i controlli respingono i 34 casi. Le quattro sonde restano separate. Un inventario diverso dalla base, un link esterno o una mutazione inefficace impediscono la misura. |
| REM-0054 | `test_comparison_properties`, quattro nomi per quattro posizioni sintattiche. | PASS, otto sostituzioni e otto casi invariati. |
| REM-0060 | Stesso test, prodotto cartesiano di assert, raises e decorator con due valori ciascuno. | PASS, otto combinazioni. Come nell'originale, prevale l'ultima definizione omonima in ast.walk e si confrontano numero e appartenenza degli assert. |
| REM-0063 | Stesso test, sei coppie ordinate di decorator. Invarianza per permutazione delle funzioni e sensibilità all'ordine dei decorator. | PASS, sei coppie. |

Questi risultati riguardano strumenti diagnostici. La revisione preventiva,
la campagna e la verifica indipendente dell'unità restano NOT_EXECUTED.
Stima residua 23 iterazioni, a partire dal produttore di riga 185,
con rimisurazione dopo REM-0074. Nessun cambiamento ai claim.

## REM-0075, iterazione 12 di stima 3, senza limite di iterazioni per decisione del PO

### Contratto del produttore di 0061 prima del RED

Ciclo di riparazione 0. Codex (OpenAI, designazione ASTRA-63
`gpt-6.3-astra`). Alla riga 185 di `4133ee2f` il file
`ocor-dev-0061/build_evidence.py` di Claude Code (Anthropic)
ha SHA-256 `2c67899efb3b8c1ff86b3cc2bc0007f3db89a065ae36efa7538c7c422700bacc`.
Corrisponde sia ai byte locali sia all'artefatto evidence-builder-script
del log a `42992d6713dbdc52ae9cb6f7bc8d3fd1684d832f`.

Il profilo storico di `scripts/evidence_tools/build_0061.py` ricostruisce
in memoria il primo deposito G6. Riceve la directory privata della campagna.
Legge i 15 log dei comandi, 14 artefatti, RED e 7 osservazioni. I 37 digest
prima della pubblicazione coincidono con quelli dichiarati nel candidato.
Includendo q/commands.json ed evidence_meta.json, SHA-256 del dizionario
percorso relativo → SHA-256 serializzato con json.dumps(sort_keys=True)
in UTF-8 senza newline è
`fb0a8cf80b6e36e3d3ea32e3fba196d0da64fe50ed46db941dc38915abe854dc`.
Profili diversi, link, ingressi mancanti o byte alterati sono rifiutati.
Gli script archiviati sono dati. Nessuna lettura di credenziali, nessuna
esecuzione dei dati. Le sostituzioni di segreti storiche sono zero.
Ricostruire il prefisso del worktree dal comando harness. Usare il tempo
di creazione registrato 2026-10-26T09:15:09Z, il tree inputs e i 17 blob
di `4ab9cafc0935fc62e8a8862f582330522793a885`. Nessun record o log
pubblicato è input del produttore.

Oracolo esterno a 42992d67, sotto reports/evidence/G6, confronto integrale
con git show. Il comando restituisce solo il riepilogo storico su stdout,
uscita 0. Dati non validi comportano uscita 2 senza contenuto privato.
La coppia e il manifest restano in memoria per confronto. Nessun aggiornamento
del deposito storico, nessun credito di campagna, nessuna riqualifica di 0061.

| Oggetto | SHA-256 atteso |
| --- | --- |
| OCOR-DEV-0061.json | `8b0a02684056bc72dc8b0c3aedebfe6f81da7ec79d58796dcddbea59423b0f34` |
| OCOR-DEV-0061.log | `35277c4e1de5de7cd3bfc0593e37e6d3a0613f4e9ed6d47aad606574e079c7ab` |
| MANIFEST.json | `effb28436b5d5c9e42d169bdb04d25430d16661817706d0a0b014658961eb597` |

Controprove in `reports/tests/test_rem0075_build_0061.py`. Dai 22 casi
di task-junit e dal modulo AST, confrontare con il record pubblicato tutti
i 13 risultati ordinati, inclusi i 3 legami aggiuntivi, i 2 test strutturali
esclusi e le 13 righe del manifest. Permutare i casi, propagare failure,
error e skip alle sole coppie coinvolte. Rifiutare identità mancanti o
duplicate, coppia incompleta e fixture errata. Controllare nomi parametrizzati
prima e dopo l'hash, conteggi, mutanti, unione, teardown e conservazione
delle voci estranee. Ammissioni puntuali dei due percorsi nel validatore
e assestamento del piano. Rollback per revert dei soli commit di questo passo.

### Riscontri sul produttore di 0061

Il contratto precede il codice a `ad752abe`. Con
`python -m pytest -q reports/tests/test_rem0075_build_0061.py --tb=short`
il RED di `bb611330` ha 49 errori di import e un comando assente, uscita 1,
SHA-256 `2274b255764c547f7e6f2b1ff32568561a46ba4f725b12c4864ea552717a72ce`.
Il confronto locale ha poi rilevato due differenze rispetto alla sorgente.

- Il portfolio include 103 sottocasi riusciti nel totale di 400. Sono 297
  elementi testcase. Il log pytest originale fornisce entrambi i numeri.
  Il nuovo controllo li riconcilia soltanto per questo artefatto. RED a
  `c5b34134` sul port locale, 1 FAIL e 50 PASS, uscita 1, SHA-256
  `eb75181ea62230dbb258fa3c8291f013bc561a771b463ba79ea103d5675b77e5`.
- Il JUnit interrotto per batteria contiene un caso senza nome. La sola
  trasformazione per archiviazione lo conserva. Il calcolo dei risultati
  lo rifiuta. RED a `b2aee8a2` sul port locale, 1 FAIL e 51 PASS, uscita 1,
  SHA-256 `9a92fa582fd2d82c5cd6b9d8dd234feedee0e96cc1cca3a0fe70dddb268f189c`.

GREEN a `cef70b26`, 52 PASS. Corretto anche il caricamento del modulo di
prova per l'esecuzione con pytest senza prefisso python -m. SHA-256 di
`scripts/evidence_tools/build_0061.py`
`fcfae4512ffe3b5ef4d5e91480576a114ce91402bd2e10197dfd7e703e67a4ac`.

| Percorso | Oracolo e controlli | Esito |
| --- | --- | --- |
| Acquisizione, digest e Git | Cattura privata originale, 39 percorsi. In memoria per ciascun percorso aggiungere un byte e poi, separatamente, togliere la voce. Chiamare verify_sources sulle 78 varianti. test_archive_boundary controlla anche link, dimensione e uscita dalla radice. | 78 rifiuti. La ricostruzione integra coincide sui tre oggetti del contratto. |
| Comandi, artefatti, osservazioni | Decodificare le 37 righe JSONL e ricalcolare con hashlib.sha256 le impronte di output.encode(). Confrontare anche le 29 associazioni dei comandi e le 7 delle osservazioni per label, oltre al RED. test_raw_publication controlla la trasformazione dei nomi e la doppia acquisizione. | 37/37, nessuna collisione. Il test di sintesi del portfolio rifiuta quattro alterazioni e l'uso sul task. |
| AST e JUnit | test_bindings_in_both_orders_and_manifest confronta due permutazioni con i 13 risultati del record e le 13 righe del manifest. test_outcome_propagates_only_to_related_rows genera 10 × 3 esiti. test_bad_identity_or_count altera 7 proprietà. | 2 ordini equivalenti, 30 propagazioni esatte, 7 rifiuti. Due strutturali fuori dai risultati. |
| Aggregazione | test_artifact_status confronta cinque coppie di esiti per HEAD della campagna, unione, teardown, sopravvissuti e baseline. La seconda applicazione della proiezione del manifest deve essere identica. | 10 esiti attesi e idempotenza verificata. |

Riproduzione integrale dalla radice, con la directory di cattura originale
come primo argomento. Il produttore non crea alcun file. La verifica
usa la storia Git completa e confronta i byte senza normalizzazioni.

```python
import subprocess
import sys
from pathlib import Path
from scripts.evidence_tools.build_0061 import build

paths = ("OCOR-DEV-0061.json", "OCOR-DEV-0061.log", "MANIFEST.json")
for path, data in zip(paths, build(Path(sys.argv[1])), strict=True):
    ref = "42992d6713dbdc52ae9cb6f7bc8d3fd1684d832f:reports/evidence/G6/" + path
    assert data == subprocess.check_output(["git", "show", ref], timeout=15)
```

Confronto integrale PASS, rispettivamente 51 779, 1 748 953 e 8 250 byte.
Il CLI ha restituito il riepilogo storico con 22 casi, 13 risultati e i
due digest della coppia, uscita 0. I dati originari prima delle redazioni
restano esterni. Senza di essi si possono ripetere le prove sui dati pubblici
ma non ricostruire gli ingressi privati. Questo profilo serve a riprodurre
il deposito iniziale di 0061. La futura riqualifica richiederà una campagna
propria. Nessun credito di requisito o cambiamento dei claim. Revisione
preventiva, campagna e verifica di REM-0075 NOT_EXECUTED. Stima residua
22 iterazioni, da rimisurare dopo REM-0074.

## REM-0075, iterazione 13 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. Codex (OpenAI, designazione ASTRA-63
`gpt-6.3-astra`). Contratto prima del RED sulle righe 186–188 e 159
del censimento a 4133ee2f. Verificate le quattro impronte della tabella
con le acquisizioni alternative descritte sopra. Nessun programma
estratto dai log viene eseguito.

Le funzioni di `scripts/evidence_tools/rem0019.py` lavorano in memoria
sulle catture. Un errore di forma o di identità interrompe la proiezione.
Nessuna scrittura di record, invocazione di comandi archiviati o
autorizzazione di merge. Controprove in
`reports/tests/test_rem0075_rem0019.py`. Ammissioni nel piano solo per
questi due file e assestamento del digest del validatore. Rollback per
revert dei commit del passo in ordine inverso.

- Riga 188, ricostruire gli otto risultati da label e comandi in ordine,
  tempi, uscite, log, JUnit e nomi dei file ripristinati. Confrontare i
  byte JSON con il testo di assurance-qualification-reports.json nel raw
  del marker (SHA-256 del testo `55af949a2dee6923171849b2182e33e02c36275e6189f6c5e97f41662406dcf9`).
  Un errore di comando o di test o uno skip produce FAIL. Rifiutare
  conteggi incoerenti, comandi mancanti, duplicati o in altro ordine.
- Righe 159 e 187, profilo precedente di 60c859a8. Da ingressi acquisiti
  separatamente verificare HEAD, unione, tempo storico di 4500 s,
  risorse, 11 e 5 gate, 7 alberi uguali sui tre commit, 119 isolati
  numerati e cinque ordini da 390. Confrontare i digest di 7 artefatti
  e 16 log, l'istante fornito e il legame dei due JSON. L'esito
  qualification_complete vero lascia qualified_for_final_merge falso.
  Mutare ogni famiglia di controlli. La cattura completa originale manca,
  quindi il confronto integrale di questo profilo resta NOT_EXECUTED.
- Riga 186, prima parte. Riprodurre il legame dei log dei comandi del
  report e la sola proiezione del manifest G4 da coppia candidata e
  manifest precedente. Oracolo differenziale esterno al produttore,
  da 8c6543fb a 90b30fff. Due voci e 72 riferimenti di 0049, invariati
  tutti gli altri byte dopo serializzazione canonica. Rifiutare coppia
  incompleta, digest errato e righe mancanti o ambigue. La campagna
  fresca di 90b30fff ha codice 6e1c4b05. La coincidenza di queste
  proiezioni non attribuisce al builder precedente la produzione del
  deposito. Restano separati la costruzione dei due record e il resto
  del raw storico, da esaminare nel prossimo passo.

### Riscontri su REM-0019

Comando `python -m pytest -q reports/tests/test_rem0075_rem0019.py --tb=short`.
Contratto 81baf10e e prima esecuzione a 72efb522, uscita 1 per modulo
assente, 52 errori, SHA-256
`e9988b7202a4a7b9a4cffd46ee4779b9bbeef3d2e323f69fe974ca788bf41bc9`.
A af803aeb isolata la precondizione del manifest con una sola generazione.
La prova con suffisso `::test_projection` dà uscita 1 per la stessa
assenza, SHA-256
`2681bf4e530fd644072db2054b3b5664cd67c5e87b78890981e104927706d447`.

Prima versione locale del modulo, SHA-256
`29192682c4983fe3c1b3a23e0bae1dcb00154776b5764496d22cab96e19b104d`.
Le controprove a 0badfce8 hanno rilevato che il produttore delle righe
accettava un report PASS con skip, comando incompleto, HEAD vuoto o
durata negativa. Uscita 1, 4 FAIL e 55 PASS, SHA-256
`1c5cb9443a88c7a4d83d42a2dc98b33406f17979040c9175fa039bb9fc65d79c`.
Ripetuti i controlli prima della serializzazione. GREEN cd71424b,
59 PASS, zero skip, uscita 0, SHA-256
`02bc550aedfadbb7352c57c8bb127a865a703c8465d6746962e72fdf03c2c0a7`.
Modulo SHA-256
`fc9ea28861c4f5427b53915de60220f462eb9304276ca6444866ac7b8c9de8da`.

Per ripetere il confronto usare `git show` sul genitore di 90b30fff
per il manifest iniziale, su 90b30fff per la coppia G4 r1-marker e
gli oracoli. Chiamare `project` con il dizionario del manifest e i byte
dei due file. Per `reports` e `report_lines` seguire la fixture capture
e test_reports con quei byte. I tempi e gli argomenti sono dati acquisiti
dal record, le uscite testuali e il JUnit dal raw. Il confronto verifica
la trasformazione e non misura di nuovo la durata o l'esito dei comandi.

| Oggetto | Byte | SHA-256 identico |
| --- | ---: | --- |
| Raw condiviso REM-0019 e 0049 | 7053249 | `59dcafc26ca4de88b41d44e3db74e78249be356a51fae517b0cd4b1be8e60823` |
| Report con 48 casi | 4286 | `55af949a2dee6923171849b2182e33e02c36275e6189f6c5e97f41662406dcf9` |
| Otto righe reports- in ordine, LF inclusi | 15840 | `170a81f06739a40a11c6ea83a2610d2ffb72ed56f8a90e5569185bc62f91fa6c` |
| Manifest G4 | 201487 | `9cd9d3f32297daf9d76f818bb6de8e45fcbee7540c1fa9fea4c35e44a94cd90a` |

La funzione complete confronta gli identificativi degli alberi e lo
stato dei worktree forniti come osservazioni. Verifica sui dati di
prova il legame dei due JSON e il rifiuto delle 24 omissioni singole.
Nessuna acquisizione Git implicita o prova live. Il confronto integrale
della riga 187 sui file originari rimane NOT_EXECUTED. Per la riga 186
restano da portare la costruzione dei record e il resto del raw.
Stima residua 22 iterazioni incluso questo lavoro residuo, da rimisurare
dopo REM-0074. Nessuna modifica di sigilli, stato probatorio o claim.

## REM-0019, proiezione TDD del marker storico

REM-0075, iterazione 14 di stima 3, senza limite di iterazioni per
decisione del PO, ciclo 0. Codex (OpenAI, designazione ASTRA-63
`gpt-6.3-astra`). Contratto prima del RED sulla riga 186 a 4133ee2f.
La copia di `rem-0019-r1m/build_evidence.py` ricavata dal log indicato
nell'inventario ha SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.

L'unità di questo passo comprende le tre proiezioni di esecuzione TDD
alle righe 136–180, secondo il formato JSONL di add_raw. Ingressi già
acquisiti e redatti. Nessuna lettura implicita, esecuzione di comandi,
riscrittura o pubblicazione di questi dati storici. Restituzione in
memoria per il confronto, ValueError in caso di incoerenza.

- Ricavare i gruppi RED da ordine, uscita, log e JUnit per ciascuno
  degli otto gruppi. Oracolo indipendente per dati e 16 righe JSONL
  nel record e raw del ciclo 0 a 9099f7b6, righe 7–22, disponibili
  anche nel raw a 90b30fff. Conservare entrambe le occorrenze JUnit
  di publicdep-alone, failure più errore di teardown sullo stesso caso.
  Verificare anche la variante con solo errore e gli ordini misti.
- Dai cinque terzetti JSON, log e JUnit archiviati a 90b30fff,
  ricostruire RED e GREEN di VF-001, RED, GREEN e GREEN_REPEAT del
  marker e separatamente le loro 4 e 6 righe JSONL. Confronto con
  proiezione indipendente delle cinque esecuzioni. Il RED di VF-001
  riporta 9099f7b6 nel log e 63a0a939 nei metadati. Solo questa coppia
  è ammessa per quel probe. Per il marker distinguere ac712297,
  2d6d2370 e 9a385487. Non assegnare i risultati al commit 6e1c4b05.
- Controprove per assenza, duplicazione, scambio, identità, comando,
  digest variato nel confronto, esito inatteso, contatori incoerenti,
  skip, watchdog, durata non valida, firma InvalidURL mancante.
  La proiezione non certifica la provenienza delle catture.
  Le righe di script e di oracolo, il resto del raw e la composizione
  dei due record restano passi separati della riga 186. Nessun credito
  alla campagna successiva. Rollback per revert del passo.

### Riscontri sul marker storico

Contratto d6844e1b. Comando dalla radice con Python 3.12.11,
`python -m pytest -q reports/tests/test_rem0075_rem0019.py --tb=short`.
Ogni RED ha dato uscita 1. Nessuno skip.

| Test | Esito e classe del difetto | SHA-256 dell'uscita |
| --- | --- | --- |
| 3795d93d | 34 FAIL per le due proiezioni mancanti, 59 PASS | `5bb6e129214157c75c208923475f698940948d7d1d1302dbb7d66ea9e5a69b15` |
| 4bb2f468 sul modulo locale `73d2e03ebbbd0bcebc912208d3287601d52b114a3e4078387df527a507c1e953` | 5 FAIL per scambio di JUnit verdi, intervalli incoerenti e overflow, 93 PASS | `ba80211a634e37a8912ceed4fe0e6388d0685a0788835e940727d94b3d9e5561` |
| f681495e sul codice b7e0b4af | 4 FAIL per metadati estranei ed errori di profondità JSON e codifica XML, 102 PASS | `f5f9523b7b50683c2cabc7a01923e8943aaa2fc4d9d204040d11ede46fc869dd` |
| GREEN 13d9afb2 | 106 PASS, uscita 0 | `7e633234331269d0922a5687060ebc92ba3a1ed621441e5a730be1efeafc26fa` |

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`b01998d434d62a2731345163c6e9c9d56a545a2cabe298769343412773f81ac8`.
Regressione `python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`,
717 PASS, zero skip. Autocontrollo del passo nel modulo di test citato.

| Percorso | Oracolo e test | Risultato |
| --- | --- | --- |
| red_groups | test_cycle_zero_projection confronta record e byte delle 16 righe. test_all_red_swaps scambia ciascuna coppia di righe | 120 scambi respinti, entrambe le occorrenze del caso con teardown conservate |
| marker_probes | test_marker_projections calcola a parte le proiezioni dai contatori acquisiti. test_all_probe_substitutions sostituisce ogni file con ciascuno degli altri quattro dello stesso tipo | 60 sostituzioni respinte. Ordine inverso della mappa ininfluente |
| _execution e _window | test_same_case_different_run, test_probe_window, test_consistent_skip_is_not_a_pass | Timestamp JUnit incluso fra avvio e fine con fuso, durata al decimo come nel record. Tre skip con contatori coerenti respinti |
| _json e _junit | test_probe_decoding e test_probe_malformed_capture | 15 ingressi UTF-8 alterati, 2 JSON profondi e XML a codifica ignota respinti con ValueError |

Per ripetere il confronto usare il raw G4 indicato al passo 13 e
il record del ciclo 0. Le righe 7–22, LF inclusi, coincidono con
quelle del raw originale di 9099f7b6. L'intero log incorporato ha
digest diverso dall'originale, alle righe 298 e 304. Il confronto
dei gruppi usa solo il frammento identico. Per i cinque probe gli
oracoli sono calcolati dai terzetti storici incorporati. Non esiste
qui una prova di identità con un deposito del builder completo.
Serializzare i tre oggetti con indentazione 2, chiavi ordinate e LF
finale. Per ciascun raw usare le righe UTF-8 prodotte, in ordine,
senza concatenare le due sezioni separate dallo script inject500.

| Frammento | Byte | SHA-256 del confronto coincidente |
| --- | ---: | --- |
| Gruppi RED | 4727 | `476e863461e960d53296bb96f690fabee557540ea7c94d60705553097fd9198d` |
| 16 righe RED | 51079 | `098cad5a567906455c6c968a874ba2d04bc9f8adf9f019427fe72077f1f3aac4` |
| Fasi VF-001 | 983 | `722dad6b36e8c67394bee84d2c769b8198910033de8d6b09715640ccdd4418df` |
| 4 righe VF-001 | 15637 | `b7a18ef192137747bd5e45ff6268925179a1eb4c0bdc4d37853e233affdd3686` |
| Fasi marker | 1547 | `246ec7f96fae4896f0d6ca7fff622b84ba86b77d9b94fad417dbe8e9ec3c08aa` |
| 6 righe marker | 76987 | `09be13ef9864516ba87a33e7e45af5a6421c63eb973b52e717f6a84e38f480a7` |

Riga 186 ancora parziale. Prossimo passo su script, oracoli e
proiezione della riparazione. Stima residua 21 iterazioni da
rimisurare dopo REM-0074. Nessuna qualifica o modifica dei sigilli.

## REM-0075, iterazione 15 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Contratto prima del RED sugli script della riparazione del marker storico.

### Contratto dello script `red_oracle.py`

Sorgente `~/.ocor-codex/rem-0019-marker/red_oracle.py`, 639 byte, SHA-256
`dcd6da6c93174dca1ebfa637dff9d2fdb5afd663c2b254105b8d5d98e345a0f1`: coincide con la
riga dell'inventario. Lo script esegue `runpy` del modulo di test di 0049, costruisce un
artefatto di backup con plaintext `PGDMP tenant-a evt-del` codificato in base64 e
travestito da chunk `vault:v1:`, con i metadati `bytes`, `plaintext_sha256` e
`ciphertext_sha256`, e chiama `_assert_encrypted_backup_artifact(blob, meta, {})`.
Se il controllo solleva `AssertionError` stampa `GREEN: disguised plaintext rejected`;
altrimenti solleva l'`AssertionError` di RED.

Il port `backup_oracle(check)` riceve il controllo dal chiamante, ricostruisce blob e
metadati con le stesse espressioni, e:
- restituisce la riga GREEN esatta, con LF finale, solo se `check` rifiuta con
  `AssertionError`;
- solleva `ValueError` con il messaggio RED esatto se `check` accetta;
- lascia propagare ogni altra eccezione, che è un difetto del controllo e non un esito;
- rifiuta con `ValueError` un `check` non chiamabile.

Non esegue comandi, non legge file, non importa il modulo di test e non attesta la
provenienza delle catture.

### Evidenza storica e digest

Le due uscite storiche sono incorporate in
`reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log`,
artefatto `historical-marker-repair.log`:

| Sezione | SHA-256 dichiarato | Contenuto |
| --- | --- | --- |
| `red-oracle.log` | `99f3b687be85e63b45b516f12b94a151f9b3e339778b9a9664ab0b6ea3ffac45` | traceback con `AssertionError: RED: lexical backup oracle accepted base64 plaintext disguised as vault:v1 chunk without authenticated decryption` |
| `green-oracle.log` | `d2d9d9bc3c91d9ebcb8ac0234ef6446195a389c0f5b51976ba70942c67f6b6f1` | `GREEN: disguised plaintext rejected` |

Il digest della sezione verde è stato riprodotto dal test calcolando lo SHA-256 della
sola riga con LF finale: `d2d9d9bc…6f1`. Il traceback rosso non è riproducibile dal
port, perché cita percorso e riga dello script originale; il test confronta il solo
messaggio.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k backup_oracle`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente) | uscita 1, `AttributeError: module 'rem0019' has no attribute 'backup_oracle'` | `e81aa0e0e32de5430f05718a04a3d9fc56cda9016dcb5e7358c072145e649c48` |
| GREEN | uscita 0, 1 PASS | `89f1e1af9e36838ca840f13f9c971ccc459e64c698bbc87883d1c7968f1c5a5b` |

Il primo tentativo di test è stato corretto prima del GREEN perché il controllo finto
validava i dati ma non li rifiutava: un difetto del test, non un RED valido.

- Regressione `python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 718 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`078190a17108a6560e50681c09e2783f41ec79f8170d71125ea7c06c82641412`;
modulo di test SHA-256 `4123a29280bd712a45fa090ca6367cca6102ac437e1c502db17f9f86df668892`.

### `inject500.py` e deposito `90b30fff`

`inject500.py` è citato dall'inventario come `rem-0019-r1/inject500.py` con SHA-256
`dcee7743cca046e1f94edc0bac203757bf501657a78ab980048737dfe7519841`. Il file non è
presente sulla macchina: la ricerca in `~/.ocor-codex` e nei progetti non lo trova, e
nei log non compare il suo sorgente. L'unico uso documentato è il plugin pytest
`-p inject500` nel comando delle sonde VF-001 (`_logged_command`). Senza byte non si
porta né si misura: resta al prossimo passo.

`90b30fff` è il digest di un deposito di raw, non un commit. Nel raw del ciclo 0 la
sezione RED è identificata dal commit `9099f7b6`, mentre il deposito raccoglie le due
sezioni delle sonde separate dall'uscita di `inject500`, come già registrato al passo
precedente: non vanno concatenate. Il deposito non è attribuito al builder storico e
questo passo non lo usa come prova: l'evidenza dell'oracolo viene dal log di
riparazione del marker.

Nessun credito alla campagna successiva. Rollback per revert del passo.

## REM-0075, iterazione 16 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Contratto prima del RED sulla proiezione della riparazione del marker storico,
terzo passo della riga 186 dopo le proiezioni TDD e lo script `red_oracle.py`.

### Contratto della proiezione `marker_repair`

Ingressi già acquisiti e redatti, nessuna lettura implicita: il log
`historical-marker-repair.log` (SHA-256
`06799e2525982e86e1399482543e91e4c6713e9f52f1eb4142390c72bb363932`), il
`historical-marker-repair-WIP.json` (SHA-256
`264d0d91d7979bbfb852a13a31585922ba552eb897ba4fbd73f45f8240e5607c`) e
`assertion-map.json` (SHA-256
`bf4ab69ac90858670ed1364f8a866882ffb6c07a1858b822dae399341527a027`), tutti
estranti dal log di assurance `OCOR-DEV-REM-0019.r1-marker.log` o dal dossier
di 0019. La proiezione restituisce la voce `tdd.BACKUP_CIPHERTEXT_MARKER` del
record e la mappa delle sezioni verificate:
- ogni sezione `=== nome sha256 digest ===` del log è delimitata dalla
  successiva intestazione (anche quella senza digest) e il suo contenuto deve
  avere esattamente il digest dichiarato;
- le sezioni con digest sono esattamente le 28 attese, nell'ordine atteso,
  senza duplicati né mancanze;
- la corrispondenza del WIP ha esattamente i sei campi attesi, tipizzati:
  percorso uguale a `assertion-map.json`, digest uguale allo SHA-256 dei byte
  dell'assertion map, `other_assertions` uguale a
  `UNCHANGED_OR_CARRIER_RENAME`, conteggi interi e non booleani;
- `collected_cases` coincide con `current_count` e `previous_count` di
  `collection-identity.json`, con `node_sets_identical` vero;
- `test_functions`, il numero di voci di `tests` e il conteggio delle
  asserzioni rimosse coincidono con la mappa delle asserzioni, e
  l'autorizzazione è quella della decisione del PO senza il prefisso `PO `.

Rifiuta con `ValueError` un digest di sezione errato, una sezione duplicata,
mancante o in altro ordine, un conteggio o un digest disallineato fra i tre
documenti, un campo in più o in meno, un tipo errato e un JSON non conforme.
Non esegue comandi, non legge file e non attesta la provenienza delle catture.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k marker_repair --tb=line`.

| Passo | Esito | SHA-256 dell'uscita normalizzata |
| --- | --- | --- |
| RED (funzione assente) | uscita 1, 19 FAILED, `AttributeError: module 'rem0019' has no attribute 'marker_repair'` | `ecacedd2ac144ad7ee15188dbef6111be7d0bfdebe154c9fde08ca676a0bf56d` |
| GREEN | uscita 0, 19 PASS | `8c1d95d02287a1b1bd8a7301c415f32c0bcc12d964d3e52cefa7f76213228eb2` |

La normalizzazione toglie la sola durata finale della riga di riepilogo, che
varia a ogni esecuzione: il RED grezzo della prima corsa ha SHA-256
`278205a7e90105942f7118940a3de8baac4e7a74d1b5e145227566ee037ad370`. Il RED è
stato ripetuto sui byte finali dei test, con il modulo riportato al commit
precedente, e ha dato lo stesso digest normalizzato.

- Regressione `python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 737 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`d730be907e65b325f2d0e17510bf1449aef70fee637e17330507e84e2d147fec`;
modulo di test SHA-256 `e36377644a032ac20db0d9de42ca9a40f60e6206613a41714a900a14ce720e93`.

La mappa delle sezioni verificate è ancorata al record: delle 28 sezioni, le 9
`marker-targeted*` coincidono con le voci omonime di
`full_regression.artifacts` di `OCOR-DEV-REM-0019.r1-marker.json`. La voce
proiettata coincide con `tdd.BACKUP_CIPHERTEXT_MARKER` del record.

Restano della riga 186 gli altri script del marker e il resto del raw storico.
`inject500.py` resta non misurabile, senza byte. Nessun credito alla campagna
successiva. Rollback per revert del passo.

## REM-0075, iterazione 17 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 17, ciclo 0. Contratto prima del RED sugli script di esecuzione del
marker storico: `modules.py` e `run_nodes.py`.

### Sorgenti

Le copie che hanno prodotto gli esiti archiviati stanno nel raw G4
`OCOR-DEV-0049.requalified-rem0019-r1-marker.log`, voci `campaign-modules.py`
(SHA-256 `db2b698aa012d4228dcceb62b3f2316b8a5c6b31be7642b01eb1403c327371b1`) e
`campaign-run_nodes.py` (SHA-256
`68977e5c206ef99c61c639a7a38c3b9c9df0d1090f64a79ee48c47cad62873d7`). I file
locali `rem-0019-marker/modules.py` (riga 158 dell'inventario, SHA-256
`033ee2b6b02632edbaf9e1c71c75b7b676bf16ca56e506a273b9e96f8d30197d`) e
`run_nodes.py` (riga 207, `9487bc76b3406a91178f5e8bbc724187818ce2c3ab77254818a985cc01828b58`)
sono revisioni successive: `modules.py` aggiunge il glob di `rem-0019-r1` e
prosegue dopo un ordine fallito, `run_nodes.py` aggiunge il campionatore
watchdog, la redazione dei segreti e l'asserzione sugli undici servizi.
Queste differenze non entrano nel port e non si eseguono.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale. Il
comportamento è quello comune alle due copie per il calcolo, con le validazioni
di forma del profilo di questo modulo (UTF-8 rigido, tipi prima delle
conversioni, numeri finiti, campi chiusi).

- `module_case_times(xmls)`: da ogni JUnit valido (`_junit`) somma per nome di
  caso i tempi dichiarati, con default `0`, e restituisce la media per caso.
  Rifiuta una lista vuota, un XML non valido, un tempo non finito o negativo.
- `module_alignment(nodes, times, now)`: `nodes` sono i node id dell'ordine.
  Esige un solo caso Helm
  (`test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness`) e
  restituisce `helm_case_position`, `predicted_helm_case_start_offset_seconds`
  (somma dei tempi medi dei casi che lo precedono più 8, oppure 1440 alla prima
  corsa senza tempi) e `delay_seconds` = `(550 - (now + 20 + previsti)) % 900`,
  arrotondati al decimo, con `prediction_source` come nello script. Rifiuta un
  caso mancante o duplicato, un tempo mancante o non finito, un `now` non finito.
- `resource_residue(before, after)`: per ciascuna chiave (`containers`,
  `networks`, `volumes`) la differenza insiemistica ordinata `after - before`.
  Rifiuta chiavi diverse o valori che non sono stringhe non vuote.
- `module_progress(label, exit_code, counts, duration_seconds, residue)`:
  restituisce `(ok, riga JSONL)`. `ok` è vero solo con uscita 0, 390 casi, zero
  failure, errori e skip e residuo tutto vuoto. `counts` ha esattamente le
  quattro chiavi JUnit, intere e non booleane; la durata è finita e non negativa.
- `modules_done(failed)`: `PASS\n` se non ci sono falliti, altrimenti
  `FAILED <etichette separate da spazio>\n`.
- `run_limit(label)`: 4500 secondi per `full`, 900 per `iso-*`, 2700 altrimenti.
- `run_command(label, order, out)`: il comando `uv run … pytest` con
  `--basetemp` e `--junitxml` sotto `out`, `-p inject500` per `probe-*` e la
  selezione: righe dell'ordine, `ocor-runtime/tests/` per `full`, i cinque moduli
  dei report, altrimenti il modulo di 0049 con `-k` per `focused*`.
- `run_result(command, started_at, finished_at, duration_seconds, exit_code,
  watchdog_error, head_sha, xml)`: compone il JSON canonico del risultato di una
  corsa, con i conteggi JUnit se l'XML esiste. Valida tipi, istanti non vuoti,
  durata finita non negativa, esito intero non booleano, `head_sha` esadecimale
  di 40 caratteri.

### Oracoli

Dal raw G4, già acquisito e redatto, senza nuova esecuzione: i cinque
`order-*-order`, i cinque `order-*-junit` e i cinque `order-*-alignment` (la
posizione del caso Helm deve coincidere con quella archiviata per tutti e
cinque); le cinque righe di `campaign-modules.progress` (ogni riga deve essere
riprodotta byte per byte dai suoi valori); `full-metadata` (i conteggi ricavati
da `full-junit` e il comando devono coincidere con quelli archiviati);
`campaign-full-resources-before.json` e `campaign-full-resources-after.json`
(il residuo deve essere vuoto, come l'audit archiviato). I confronti usano le
righe del raw, non i file della workstation.

### Limiti

Non esegue il testo trovato, non legge file, non attesta la provenienza delle
catture e non dà credito alla campagna successiva. Il residuo di risorse è
calcolato su elenchi forniti dal chiamante, non osservato. Rollback per revert
del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'module or run_ or resource' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 8 FAILED con `AttributeError`, 1 PASS preesistente | grezza `d3236acfcae928b64bb7b26ee4f13caf2604ec3cbcb7e3dc5d583879156cca28`; normalizzata (senza la durata finale) `caf849cc592acd639a2eb68a3aff4d317db86f3d76aa8ba8a55410434a0dd35e` |
| GREEN | uscita 0, 9 PASS | modulo intero: 134 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 745 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `ruff format --check` non è un gate e anche le versioni al commit precedente non sono formattate: non eseguito come criterio. `mypy --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`: PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano sono stati riscritti dal validatore.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Confronti eseguiti sui dati del raw G4: le cinque posizioni del caso Helm coincidono con quelle archiviate; le cinque righe di `campaign-modules.progress` sono riprodotte byte per byte; i conteggi di `full-junit` coincidono con `full-metadata` (2224 casi, zero failure, errori e skip); il comando di `full` coincide con `full-metadata.command`; il residuo fra `campaign-full-resources-before.json` e `campaign-session-resources-after.json` è vuoto per le tre chiavi.

Nessuna prova di identità con una copia autenticata dei sorgenti locali: le due revisioni successive differiscono come dichiarato sopra e il port copre la sola logica comune. Nessun credito alla campagna successiva. Rollback per revert del passo.

## REM-0075, iterazione 18 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 18, ciclo 0. Contratto prima del RED sul documento raw e sulla
proiezione dei risultati di requisito dei record del marker storico, quarto
passo della riga 186 dopo le proiezioni TDD, lo script `red_oracle.py`, la
proiezione `marker_repair` e le decisioni di `modules.py` e `run_nodes.py`.

### Sorgenti

Il raw condiviso è
`reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019-r1-marker.log`,
7.053.249 byte, 622 righe JSONL, SHA-256
`59dcafc26ca4de88b41d44e3db74e78249be356a51fae517b0cd4b1be8e60823`.
È lo stesso file depositato accanto a
`reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json`
e a `reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019-r1-marker.json`:
entrambi i record dichiarano quel `raw_output_sha256`. Il record sigillato
`reports/evidence/G4/OCOR-DEV-0049.json` fornisce le voci
`requirement_results` di partenza; il record del marker fornisce il valore
atteso della proiezione.

### Contratto del documento raw

Ingressi già acquisiti, nessuna lettura implicita. Il profilo del modulo vale
per ogni funzione: UTF-8 rigido, tipi prima delle conversioni, numeri finiti,
campi chiusi, `ValueError` per ogni rifiuto.

- `redact(data, secrets)`: `data` è `bytes` esatti; `secrets` è una mappa di
  nomi in valori `str` non vuoti, senza valori duplicati. Decodifica `data` in
  UTF-8 rigido, sostituisce ogni occorrenza di un valore con
  `<redacted:NOME>`, i valori più lunghi prima e a parità di lunghezza per nome,
  poi la password del DSN PostgreSQL (`postgresql://ocor:<qualcosa>@` diventa
  `postgresql://ocor:<redacted:dsn-password>@`). Restituisce i byte UTF-8
  risultanti e il conteggio per nome, ordinato per nome; la sostituzione del DSN
  non entra nel conteggio, come nello script storico. Non promette
  idempotenza su un testo già redatto: un segnaposto può contenere una forma
  simile al DSN.
- `raw_entry(label, command, exit_code, data, secrets)`: compone una riga del
  raw con i cinque campi `label`, `command`, `exit_code`, `sha256` e `output`.
  `label` e `command` sono stringhe non vuote, `exit_code` è un intero non
  booleano, `output` è il testo redatto e `sha256` è lo SHA-256 dei suoi byte
  UTF-8.
- `raw_document(entries)`: da una lista non vuota di righe valida i cinque
  campi esatti, i loro tipi, l'unicità di `label` e la corrispondenza fra
  `sha256` e i byte di `output`, e restituisce il documento JSONL canonico:
  una riga per voce con chiavi ordinate e caratteri non ASCII conservati,
  unita da LF con LF finale.
- `raw_entries(document)`: l'inverso. Il documento è `bytes` esatti, non
  vuoto, termina con LF; ogni riga si decodifica in UTF-8 rigido, si legge con
  il parser del modulo (chiavi duplicate e numeri non finiti rifiutati) e si
  valida come in `raw_document`. Restituisce le righe solo se il documento
  coincide byte per byte con quello riserializzato, cioè se è canonico.

### Contratto della proiezione dei risultati di requisito

- `requirement_results(sealed, per_function)`: `sealed` è la lista non vuota
  delle voci `requirement_results` del record sigillato, ciascuna con un campo
  `command` che termina con `(nome)`. `per_function` è la mappa dei conteggi
  JUnit per funzione, con valori interi non booleani e non negativi. Per ogni
  voce, il nome si estrae dal comando, non si ripete, deve avere un conteggio
  positivo in `per_function`, e la voce restituita è shallow copy della voce con
  `result` uguale a `{"passed": conteggio, "failed": 0, "skipped": 0,
  "not_executed": 0}` e `status` uguale a `PASS`. La lista d'ingresso non si
  modifica.

### Oracoli

- Documento raw: `raw_entries` seguito da `raw_document` deve restituire i 622
  byte originali uno a uno; lo SHA-256 del documento deve coincidere con
  `raw_output_sha256` dei due record. 619 righe su 622 non contengono forme di
  DSN e `raw_entry` con segreti vuoti le riproduce identiche; le tre rimanenti
  contengono testo già redatto che la sola regola del DSN cambia, quindi non si
  usano come oracolo di `raw_entry`.
- Risultati di requisito: i cinque JUnit degli ordini archiviati nel raw danno
  i conteggi per funzione; la funzione applicata alle 72 voci del record
  sigillato deve restituire esattamente le 72 voci del record del marker, con
  1950 casi passati in totale (390 per cinque run).
- `redact`: nessun oracolo archiviato, perché i valori dei segreti non sono nel
  repository e il raw fu redatto prima del deposito; contano le prove unitarie
  con segreti sintetici e la forma dei segnaposto.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'raw_ or redact or requirement_results' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError` | grezza `88d9b1731af4d5303d446ec42d7385826b42bcb8c0b2214c704cd19264dd7c42`; normalizzata (senza la durata finale) `30c85e55cfca680053973a5652420f5f558455501956441e10f3582e022da0bf` |
| GREEN | uscita 0, 5 PASS | modulo intero: 139 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 750 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano restano invariati.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Confronti eseguiti sui dati archiviati: `raw_entries` seguito da `raw_document`
restituisce i 7.053.249 byte originali, 622 righe, con SHA-256
`59dcafc2…823` uguale a `raw_output_sha256` dei due record. 619 righe su 622
sono riprodotte identiche da `raw_entry` con segreti vuoti; le tre righe con
testo già redatto in forma di DSN cambiano solo per la sostituzione dichiarata.
La proiezione dei risultati di requisito, con i conteggi per funzione dei
cinque JUnit di ordine, restituisce esattamente le 72 voci del record del
marker, 1950 casi passati.

### Limiti

Non esegue il testo trovato, non legge file, non attesta la provenienza delle
catture e non dà credito alla campagna successiva. `raw_document` e
`raw_entries` verificano la forma e il legame dei digest, non chi ha prodotto il
raw. La redazione con segreti reali non è riproducibile. Lo script storico
decodificava con sostituzione dei byte non validi; qui la decodifica è rigida,
come nel profilo del modulo. Restano della riga 186 la composizione dei record e
la redirezione del manifest. Rollback per revert del passo.

## REM-0075, iterazione 19 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 19, ciclo 0. Contratto prima del RED sulla composizione dei due record
del marker e sulla redirezione del manifest, quinto passo della riga 186.

### Sorgente e contratto

La sorgente è la copia di `rem-0019-r1m/build_evidence.py` ricavata dal log
`20261012T052244-implementer.log`, 534 righe dalla 15207, SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.
Le parti portate sono `record_common` (righe 458–472), `requalified` (473–490),
`rem` (491–515) e la redirezione del manifest G4 di 0049 (521–532).
Come per i passi precedenti: ingressi già acquisiti, nessuna lettura implicita,
nessun processo avviato, restituzione in memoria, `ValueError` per ogni incoerenza.
Il profilo del modulo vale per ogni funzione: UTF-8 rigido, tipi prima delle
conversioni, numeri finiti, campi chiusi.

- `record_common(raw, ...)`: compone i tredici campi comuni ai due record.
  `raw_output_sha256` è calcolato dai byte del raw passati; `schema_version` è
  `1.0`. I campi sono un insieme chiuso; `commit` è un id Git di 40 cifre
  esadecimali; i claim hanno valore stringa non vuota o intero; le redazioni sono
  una mappa nome → intero non negativo, restituita ordinata per nome.
- `marker_requalified_record(common, ...)`: compone il record di riqualifica di
  0049. L'identità del record deriva dai primi 12 caratteri del commit; `supersedes`
  è composto dallo SHA-256 del record sigillato e del candidato del ciclo 0, con i
  loro identificativi; `requalification.previous_inputs` è l'insieme degli ingressi
  del sigillato e `changed_inputs` è **calcolato** confrontando i nuovi ingressi con
  quelli, escluso `inputs_tree`, e deve valere esattamente il modulo di test.
  L'albero di `inputs/` deve restare quello del sigillato. `residual_risks` è il
  residuo del sigillato più i primi cinque del marker; `not_claimed` è quello del
  sigillato. Ogni comando dichiara un esito coerente con il proprio codice di
  uscita; ogni voce di requisito è `PASS` con zero falliti, saltati e non eseguiti.
- `marker_rem_record(common, ...)`: compone il record REM-0019. Conserva il
  `origin_finding`, le chiavi del RED storico e le interpretazioni normative,
  aggiungendo una sola interpretazione; sostituisce il solo gruppo RED;
  `supersedes` è composto dallo SHA-256 del record del ciclo 0 e dal suo
  identificativo; gli ingressi sono il modulo di test e l'albero di `inputs/`.
- `redirect_manifest(manifest, json_name, json_data, raw_data)`: redirige le voci
  del manifest G4 del task 0049 e del suo raw ai nuovi file, e le voci di
  `requirement_results` del task ai nuovi percorsi, calcolando i digest dai byte.
  Tutto il resto resta intatto.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'record_common or marker_requalified_record or marker_rem_record or redirect_manifest' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 4 FAILED con `AttributeError` | grezza `a781da1248647819a7d89645781fbd70d3ed05fdc92d1260c5a33a25937a27be`; normalizzata (senza la durata finale) `1f6d278a1a0ece165b0503c76f6168c1affd2df102fb66fa33019b1d32e20aa8` |
| GREEN | uscita 0, 4 PASS | modulo intero: 143 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 754 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- `validate_rccad.py`: `PASS_LOCAL_PRECHECK`. `validate_evidence_input_drift.py --root .`:
  PASS, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

### Oracoli

I record sigillati del marker sono un oracolo solo per le derivazioni che non sono
state riscritte dopo:
- record di riqualifica di 0049: l'identità `OCOR-DEV-0049-requalified-rem0019-r1-marker-6e1c4b050ac6`,
  gli ingressi, `previous_inputs` uguali agli ingressi del sigillato, `changed_inputs`
  uguali al solo modulo di test, `not_claimed` e il prefisso del residuo uguali al
  sigillato;
- record REM-0019: l'identità `OCOR-DEV-REM-0019-r1-marker-6e1c4b050ac6`, il
  prefisso di `supersedes` con lo SHA-256 del record del ciclo 0, `origin_finding`
  e gli ingressi uguali al record archiviato;
- manifest G4: una voce sintetica costruita dalle voci reali del manifest attuale,
  riportata ai valori del file depositato, torna identica; il manifest completo è
  invece rifiutato, perché oggi ha più voci per il task 0049 (vedi i limiti).

### Limiti

Il deposito sigillato non è prova di essere stato prodotto da questa versione
della sorgente: `supersedes`, `requalification` e altre parti dei record finali
sono state riscritte da passi successivi, quindi il confronto con l'archivio vale
soltanto per le derivazioni elencate sopra. Il manifest attuale contiene sette
voci di artefatto e sei del raw per il task 0049, più 72 voci di
`requirement_results`: la sorgente storica sovrascriveva ogni voce del task,
mentre il port rifiuta un manifest ambiguo invece di sovrascrivere la storia
(comportamento più restrittivo, registrato qui). La redirezione non è quindi
eseguita sul manifest completo. Nessun credito alla campagna successiva.
Rollback per revert del passo.

## REM-0075, iterazione 20 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 20, ciclo 0. Contratto prima del RED sul blocco `full_regression`
del record, sesto passo della riga 186.

### Sorgente e contratto

La sorgente è la copia di `rem-0019-r1m/build_evidence.py` ricavata dal log
`20261012T052244-implementer.log`, 534 righe dalla 15207, SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.
Il blocco `full_regression` è stato riscritto dopo quel log: il record
archiviato non ha `preparation`, `environment`, `environment_sha256` e
`worker`, ma `artifacts`, `collection_union`, `command`,
`reports_acceptance` e `resource_audit`. Il port segue la struttura fissata
dal record archiviato, che è l'oracolo, e non inventa la selezione degli
artefatti. Come per i passi precedenti: ingressi già acquisiti, nessuna
lettura implicita, nessun processo avviato, restituzione in memoria,
`ValueError` per ogni incoerenza.

- `full_regression(metadata_raw, attempt_raw, full_log, junit_xml, artifacts,
  reports_raw, reports_logs)`: compone il blocco dai byte acquisiti.
  - `metadata_raw`: il documento dei metadati del run pieno. Comando non
    vuoto, `head_sha` di 40 cifre esadecimali, uscita 0, durata finita non
    negativa, istanti ISO 8601 con fuso e ordinati, conteggi JUnit interi con
    zero errori, fallimenti e saltati e almeno un test.
  - `attempt_raw`: il documento del tentativo. Stessa testa dei metadati,
    unione della raccolta con raccolti uguali agli eseguiti e nessun caso
    mancante, in più o duplicato, risorse nuove vuote con stato `PASS`,
    `valid_attempt` nella forma `attempt-N`.
  - `junit_xml`: il JUnit del run. Zero errori, fallimenti e saltati; il
    numero dei test coincide con l'unione e con i conteggi dei metadati. Il
    risultato del comando è `passed`, `failed`, `skipped` e `not_executed`.
  - `artifacts`: mappa etichetta → byte degli artefatti catturati. Le
    etichette sono distinte e non vuote; i digest si calcolano dai byte e
    l'uscita è ordinata. Quali etichette entrino è una scelta del chiamante:
    la versione finale le prendeva da un elenco esplicito che il repository
    non conserva come sorgente.
  - `reports_raw` e `reports_logs`: il documento dei rapporti di qualifica e i
    log dei suoi comandi. Stato `PASS`, testa di 40 cifre, elenco dei rapporti
    ripristinati non vuoto, risultati con etichetta distinta, uscita 0, durata
    finita, comando, log non vuoto e digest; i log sono esattamente quelli dei
    risultati e il loro SHA-256 è quello dichiarato.
  - Il comando del blocco ha etichetta `full-runtime`, stato `PASS` e i tre
    digest `raw_sha256`, `junit_sha256`, `metadata_sha256` calcolati dai byte.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k full_regression --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 1 FAILED con `AttributeError` | grezza `d3262d0b41013b983e11a09a17faacd8011b7f0fa2f183eec88e6f7ee0d9cc58`; normalizzata (senza la durata finale) `c730980b463ed49831575f236eb4d98f594acc0a6db166e09945b9b6f1bebab3` |
| GREEN | uscita 0, 1 PASS | grezza `d7d22b03a9b08687132e647ed1dd01c33a3860facb27a5b2cc5a2f3d51dda988`; normalizzata `423b1d0e014eb1eab96f4420f7b344c2615be505dd574b756ac884826ca74f2d` |

- Modulo `test_rem0075_rem0019.py`: 144 PASS, zero skip.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 755 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- `validate_rccad.py`: `PASS_LOCAL_PRECHECK`. `validate_evidence_input_drift.py --root .`:
  PASS, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`d27f75f3af1f292356a4f2694924ac02c3e4cf7801aca0a39bb538816d5d34e2`;
modulo di test SHA-256 `dfe88fa97de835a3bc6d013746e15582fe3d1fbe675d767b067acb8f8c4535ae`.

### Oracoli

Il blocco `full_regression` del record archiviato di 0049, letto dal raw
`OCOR-DEV-0049.requalified-rem0019-r1-marker.log` (622 voci), è ricostruito
per intero: i 91 artefatti hanno come digest lo SHA-256 della voce omonima del
raw, l'unione e le risorse vengono dalla voce `full-attempt-result`, i campi
del comando da `full-metadata` e dai digest di `full`, `full-junit` e
`full-metadata`, i rapporti dalla voce `assurance-qualification-reports.json`
con i log `reports-*`. Il confronto è di uguaglianza dell'intero blocco.

### Limiti

Nel raw archiviato non ci sono voci prodotte dal ciclo `ATTEMPTS` della
sorgente (per esempio `attempt1-order-reverse`): la proiezione dei tentativi
non qualificanti resta senza oracolo archiviato e sarà trattata a parte,
seguendo la sola logica della sorgente. Il port verifica la forma e i legami
dei dati acquisiti, non la loro provenienza, e non esegue il testo trovato.
Nessun credito alla campagna successiva. Rollback per revert del passo.

## REM-0075, iterazione 21 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 21, ciclo 0. Contratto prima del RED sulla proiezione dei tentativi
non qualificanti della riga 186, passo successivo a `full_regression`.

### Sorgente e contratto

La sorgente è la copia di `rem-0019-r1m/build_evidence.py` ricavata dal log
`20261012T052244-implementer.log`, 534 righe dalla 15207, SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.
Le parti portate sono la lista `ATTEMPTS` (righe 287–312), l'unione dei
tentativi del ciclo marker scoperti nella cartella `attempts/` con la loro
diagnosi obbligatoria (313–322) e il ciclo che compone le voci (323–336).
Come per i passi precedenti: ingressi già acquisiti, nessuna lettura implicita,
nessun processo avviato, restituzione in memoria, `ValueError` per ogni
incoerenza. Il profilo del modulo vale per ogni funzione: UTF-8 rigido, tipi
prima delle conversioni, numeri finiti, campi chiusi.

- `attempt_descriptors(fixed, marker_entries, diagnoses)`: unisce i descrittori
  fissi ai tentativi del ciclo marker. Ogni nome della cartella deve essere un
  `.json`; i documenti di diagnosi e i file laterali `-alignment` e `-residue`
  sono saltati, come faceva il glob storico; ogni nome rimasto richiede una
  diagnosi con `order`, `status`, `diagnosis` ed `extras` facoltativi, e nessun
  altro campo. Il descrittore fuso ha `repair_cycle` 1. Le etichette devono
  essere distinte.
- `attempts_projection(descriptors, captures, secrets)`: compone le voci. Per
  ogni descrittore, le catture contengono `result` (documento del run-nodes),
  `log`, `junit` facoltativo e una voce per ogni extra nominato. Il comando, il
  codice di uscita, la durata finita non negativa e il watchdog sono validati;
  il JUnit dà i conteggi (passati, falliti, saltati, zero non eseguiti) e i casi
  falliti; senza JUnit i conteggi sono vuoti e la chiave `junit_sha256` manca,
  come nella sorgente. I digest vengono da `raw_entry` sui byte archiviati e
  sulle stesse etichette e descrizioni della sorgente
  (`non-qualifying attempt: <primi 13 argomenti>`,
  `captured artifact: JUnit XML of the non-qualifying attempt`,
  `captured artifact: <descrizione dell'extra>`), quindi la redazione dei
  segreti è quella comune.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'attempt_descriptors or attempts_projection' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 2 FAILED con `AttributeError` | normalizzata (senza la durata finale) `d1b9dd1505cbb53425673782f8c9f7d78d01ef8ea2162156ce498be2026fbdf6` |
| GREEN | uscita 0, 2 PASS | normalizzata `c620b625158fd586af6e809407f910994b88053b7c26fea85cb23476de41a7b6` |

- Modulo `test_rem0075_rem0019.py`: 146 PASS, zero skip.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 757 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- `validate_rccad.py`: `PASS_LOCAL_PRECHECK`. `validate_evidence_input_drift.py --root .`:
  PASS, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

### Oracoli

Nessun oracolo archiviato: nel raw conservato non ci sono voci prodotte dalla
proiezione dei tentativi, come già registrato al passo `full_regression`.
I test usano dati sintetici e le regole della sorgente: forma della voce,
digest calcolati da `raw_entry` sugli stessi byte, salto dei file laterali,
diagnosi obbligatoria, conteggi e casi falliti dal JUnit, assenza di JUnit.
Le controprove coprono: descrittore con campo in più, ciclo booleano o
negativo, extra non ternario, etichetta vuota o duplicata, nome non `.json`,
diagnosi mancante, con campo in più o con `status` vuoto, risultato non JSON,
codice di uscita booleano, comando vuoto, durata NaN o negativa, watchdog non
stringa, JUnit malformato, log o extra mancanti o non byte, segreto vuoto.

### Limiti

La scoperta dei tentativi nella cartella storica è modellata sugli elenchi
forniti: il port non tocca il filesystem. Il port verifica la forma e i legami
dei dati acquisiti, non la loro provenienza, e non esegue il testo trovato.
Nessun credito alla campagna successiva. Rollback per revert del passo.

## REM-0075, iterazione 22 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 22, ciclo 0. Contratto prima del RED sui comandi dei gate e sulla
preparazione dello stack della regressione completa, settimo passo della riga 186.

### Sorgente e contratto

La sorgente è la copia di `rem-0019-r1m/build_evidence.py` ricavata dal log
`20261012T052244-implementer.log`, 534 righe dalla 15207, SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.
Le parti portate sono il blocco dei gate (righe 334–341) e la preparazione
della regressione completa (righe 344–356). Come per i passi precedenti:
ingressi già acquisiti, nessuna lettura implicita, nessun processo avviato,
restituzione in memoria, `ValueError` per ogni incoerenza. Il profilo del
modulo vale per ogni funzione: UTF-8 rigido, tipi prima delle conversioni,
numeri finiti, campi chiusi.

- `gate_commands(gates, logs)`: `gates` è la lista non vuota dei descrittori
  dei gate, ciascuno con `label`, `command`, `exit_code`, `log` e, facoltativo,
  `note`; `logs` è la mappa dei nomi di log ai byte già redatti. Etichette
  distinte e non vuote, comando e nome di log non vuoti, uscita intera non
  booleana e zero per ogni gate: un gate fallito interrompe, come l'asserzione
  della sorgente. `logs` ha esattamente i log dei gate. Restituisce le voci
  nell'ordine di ingresso: etichetta `gate-<label>`, comando, uscita, digest
  SHA-256 dei byte, `status` `PASS`, il testo fisso di `qualification_role` e
  la `note` solo se presente.
- `full_preparation(steps, environment_raw)`: `steps` è la mappa, in
  qualunque ordine, dei cinque passi (`presync`, `reset`, `bootstrap-ci`,
  `sync`, `health`) ai loro `command` (lista di parole), `exit_code` intero
  non booleano e `log` in byte; ogni passo deve essere riuscito.
  `environment_raw` è il documento JSON dell'ambiente catturato, in byte.
  Restituisce `preparation` nell'ordine fisso della sorgente con etichetta,
  comando unito da spazi, uscita e digest del log, `environment` decodificato
  con il parser del modulo e `environment_sha256`.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'gate_commands or full_preparation' --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 2 FAILED con `AttributeError` | grezza `90970c1e1efbc12573bc9498478ebd6f3f71bf3945bb0c1383a3cd6fef498bab`; normalizzata (senza la durata finale) `45d1b6eee5a89fe458f27160d7450ccd4c3ecd945eaf29253e44ee9f5afe956b` |
| GREEN | uscita 0, 2 PASS | grezza `ee2b982b40446ea65fe306ad0fa0acfa3badba8ccdff33d0459a1a848a96aedd`; normalizzata `a4da25a066754c8adff45d6b67d0a93a95ae9b19b3e40c5beeea214f753d0989` |

- Modulo `test_rem0075_rem0019.py`: 148 PASS, zero skip.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 759 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano restano invariati.
- `validate_rccad.py`: `PASS_LOCAL_PRECHECK`. `validate_evidence_input_drift.py --root .`:
  PASS, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`99f5ecc5e932e3b335e1d6543b1a711c86e03120cb7c6da5c724ae31893374e8`;
modulo di test SHA-256 `4879a01831f966bed6bcb78ee50db69d85f76d15e84c6e38418803c02be153d4`.

### Oracoli

Nessun oracolo archiviato per questi due blocchi: il raw G4 depositato ha 622
voci e non contiene voci `gate-*`, `full-prepare-*` o `full-environment`.
I test usano dati sintetici e le regole della sorgente: prefisso delle
etichette, digest calcolati dai byte forniti, testo fisso del ruolo di
qualificazione, nota facoltativa, ordine fisso dei cinque passi e ambiente
decodificato. Le controprove coprono: lista dei gate vuota o non lista, gate
duplicato o non mappa, etichetta, comando o log vuoti, campo in più, uscita
non zero o booleana, nota vuota o non stringa, log mancante, in più o non in
byte; passo mancante, in più o non mappa, campo in più, comando vuoto o con
elementi non stringa, uscita non zero o booleana, log non in byte, ambiente
non in byte, non oggetto, non JSON o con valori non finiti.

### Limiti

Non esegue i comandi, non legge file e non attesta la provenienza delle
catture. Il conteggio JUnit del run pieno (passati uguali ai conteggi attesi,
zero falliti, saltati e non eseguiti) è già coperto da `full_regression`, che
confronta JUnit, metadati e unione della raccolta. La scelta di quali
artefatti entrino nella cattura resta del chiamante, come nella sorgente.
Restano della riga 186 la cattura degli artefatti, le voci dei tentativi dei
rapporti e il controllo della toolchain di qualificazione; poi il resto degli
script del marker. Nessun credito alla campagna successiva. Rollback per
revert del passo.

## REM-0075, iterazione 23 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti della riga 186 sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 23, ciclo 0. Contratto prima del RED sulle ultime catture ausiliarie
della riga 186: cattura degli artefatti, voci del tentativo dei rapporti non
qualificante e controllo della toolchain di qualificazione.

### Sorgente e contratto

La sorgente è la copia di `rem-0019-r1m/build_evidence.py` ricavata dal log
`20261012T052244-implementer.log`, 534 righe dalla 15207, SHA-256
`f28c0a7f66ce9cccff6eec3af1f711b928c8a929689f4e40e0e60ea5ba2583dd`.
Le parti portate sono la cattura degli artefatti (righe 362–371), le voci del
tentativo dell'ambiente dei rapporti (377–382) e il controllo della toolchain
(383–384). Come per i passi precedenti: ingressi già acquisiti, nessuna lettura
implicita, nessun processo avviato, restituzione in memoria, `ValueError` per
ogni incoerenza. Il profilo del modulo vale per ogni funzione: UTF-8 rigido,
tipi prima delle conversioni, numeri finiti, campi chiusi.

- `artifact_capture(artifacts, secrets)`: `artifacts` è la mappa non vuota dei
  nomi dei file catturati ai loro byte già acquisiti; `secrets` sono i valori
  da redigere prima dell'hash. Ogni nome è una stringa non vuota e ogni dato è
  in byte. Restituisce la mappa nome → SHA-256 dell'uscita redatta, con
  etichetta `full-artifact-<nome>`, comando `captured artifact: <nome>` e
  uscita 0, come la sorgente.
- `reports_attempt_capture(artifacts, failing, secrets)`: compone le voci del
  tentativo dell'ambiente dei rapporti. I file sono ordinati per nome, come
  faceva `sorted(iterdir())`; `failing` nomina i file il cui comando è fallito
  ed è un sottoinsieme dei nomi presenti. Ogni voce ha etichetta
  `reports-attempt1-<nome>`, comando
  `non-qualifying reports environment attempt: <nome>`, uscita 1 per i file
  falliti e 0 per gli altri, e digest della cattura redatta.
- `toolchain_check(tools)`: richiede che ogni voce non vuota della toolchain
  qualificante abbia `version_match` e `digest_match` esattamente `true`.
  Un valore mancante, falso o non booleano è rifiutato. La sorgente usava una
  asserzione; il port la rende un errore tipizzato e non produce alcun dato.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'artifact_capture or reports_attempt_capture or toolchain_check' --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError` | grezza `03ef38aea062acbb3c879d60ef9bb11cc81bfa3eb9c04336c67aea9557047edd`; normalizzata (senza la durata finale) `8ea4784e1f834045cb91e1af3d59c7feacccaa9f75e9fe809a70dc410dc79720` |
| GREEN | uscita 0, 3 PASS | grezza `fef5a3f3f05e87807b347aafe142a54f78b5b904c9d39ede075c29f584568151`; normalizzata `84e593215305604b6e63beaf2cfe81593111d96ea6514199598e16d587a9642b` |

- Modulo `test_rem0075_rem0019.py`: 151 PASS, zero skip.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 762 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED.
- `validate_rccad.py`: `PASS_LOCAL_PRECHECK`. `validate_evidence_input_drift.py --root .`:
  PASS, 980 ingressi, 75 task, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`ef9619fe36daa73e7ed34e8cb7f56fe5182022afece6b56dcd16cdc8297dbbb8`;
modulo di test SHA-256 `fde76ca1d3bb52380b8a71b64f732e801d92ec8bc36a42751217f5ffd654520b`.

### Oracoli

Nessun oracolo archiviato per queste voci: nel raw G4 depositato non ci sono
etichette `full-artifact-*`, `reports-attempt1-*` o voci della toolchain.
I test usano dati sintetici e le regole della sorgente: etichette e comandi
costruiti dai nomi, digest dei byte redatti, ordine alfabetico delle voci del
tentativo, uscita 1 per i soli file falliti e controllo congiunto dei due
flag. Le controprove coprono: mappa vuota o non mappa, nome vuoto o non
stringa, dato non in byte, segreto vuoto; insieme dei file falliti che non è
una collezione, è una stringa, nomina un file assente o non è fatto di
stringhe; toolchain vuota o non lista, voce non mappa, flag mancante, falso,
intero o stringa.

### Limiti

Non legge file, non esegue comandi e non attesta la provenienza delle
catture. La mappa degli artefatti conserva l'ordine fornito, come la sorgente;
la serializzazione canonica la ordina quando serve. Il controllo della
toolchain non verifica i digest: li riceve già calcolati dal chiamante.
Nessun credito alla campagna successiva. Rollback per revert del passo.

## REM-0075, iterazione 24 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 24, ciclo 0. Contratto prima del RED sulle due voci successive
dell'inventario: `gates.py` (riga 203) e la parte residua di
`qualification_reports.py` (riga 188).

### Sorgenti

- `rem0019-codex-20261012/gates.py`, SHA-256
  `33f3998e331065eb8f93217eed7ed7bfc5adea7b06d831dd17cfcf9433bd29a5`,
  provenienza alternativa dichiarata nella tabella di acquisizione.
- `rem0019-assembly-20261014/qualification_reports.py`, SHA-256
  `7a70f0e354b821e32cc30d77bb78c417a36fefdb61cb60b3d70ddbd757263f61`.
  Il documento `qualification-reports.json` era già riprodotto da `reports` e
  `report_lines`; mancava soltanto la mappa delle copie conservate.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.

- `gate_result(label, command, exit_code, log, note=None)`: da un gate già
  eseguito compone la riga del documento (`label`, `command` unito da spazi,
  `exit_code`, `log`, `note` facoltativa). Etichetta, comando e log sono
  stringhe non vuote, l'uscita è un intero non booleano, la nota se presente
  è una stringa non vuota.
- `gates_document(head, base, gates, porcelain_before, porcelain_after)`: compone
  il JSON canonico `gates-final.json` con `head_sha`, `base_sha`, le righe dei
  gate, `porcelain_before_restore` e `porcelain_after_restore`. Gli head sono
  identificativi esadecimali di 40 caratteri; le righe hanno campi chiusi,
  etichette uniche e la forma di `gate_result`; i due stati del worktree sono
  stringhe, registrate senza interpretazione.
- `generated_reports(changed)`: dalla lista dei percorsi modificati restituisce
  la mappa fra ciascun nome conservato `qualification-generated-<nome>` e il
  percorso del file JSON sotto `reports/tests/`. Un percorso fuori da quella
  forma, o un nome conservato duplicato, è rifiutato. La lettura, la copia e il
  ripristino eseguiti dallo script storico restano fuori dal port.

### Oracoli

Nessuna voce `gates-final.json` è nel raw del marker, e nessuna copia
`qualification-generated-*` è archiviata: i test usano dati sintetici e le
regole della sorgente, con controprove su campi chiusi, tipi, etichette
duplicate e percorsi non ammessi. Il confronto del documento dei report
resta quello dell'iterazione 13 (`55af949a…`).

### Limiti

Non esegue i gate, non legge il worktree, non attesta lo stato `porcelain` e
non ripristina file. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'gate_result or gates_document or generated_reports' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError` | grezza `0a07d20d9d42879ce6124e5e64cce7fc9c9479630baa3b3abdf1784da6745be1` |
| GREEN | uscita 0, 3 PASS | modulo intero: 154 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 765 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 25 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 25, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sul sesto passo della riga 186: il ricalcolo distinto dell'unione JUnit del
candidato da `check.py`.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10.

### Sorgente

- `rem0019-assembly-20261014/check.py`, riga 169 dell'inventario, SHA-256
  `5767440f0cfb4ae96280419dd69d494e0bff16e1bf8f87c071fa2e14f962ec51`,
  presente nella posizione originale con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json:6500`.
  La copia incorporata nel raw del marker è `assurance-check.py`, stesso digest.
- È il primo script del raw del marker non ancora portato, in ordine di tabella,
  con sorgente presente e digest coincidente. `check_clean_clone.py` (riga 170)
  ne è una revisione quasi identica: qui si porta la sola logica comune.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo reale.

- `case_identity(node)`: dalla riga di un node id raccolto
  `ocor-runtime/<percorso>.py::<classe>::<test>` ricava la coppia
  (modulo puntato, nome del test), togliendo il solo prefisso
  `ocor-runtime/`. Percorso non `.py`, parti vuote, assenza del separatore e
  tipi diversi dalla stringa sono rifiutati.
- `junit_identities(xml)`: da un JUnit valido per `_junit` restituisce in ordine
  di documento la coppia (classname, name) di ogni caso. Un caso senza classe o
  nome, o un XML non valido, è rifiutato.
- `collection_union(collected, xml)`: confronta come multiinsiemi i node id
  raccolti con i casi eseguiti e restituisce `collected`, `executed`,
  `missing`, `unexpected`, `duplicated` ed `exact`. È il ricalcolo indipendente
  della voce `union` archiviata, che il record storico riceve già calcolata.

### Oracoli

Il raw G4 conserva `campaign-full-collected.json` (2224 node id) e `full-junit`
(XML completo della suite). Il ricalcolo deve dare 2224 raccolti, 2224 eseguiti,
nessuna voce mancante, in più o duplicata, ed `exact` vero. Controprove
deterministiche sullo stesso dato: una voce tolta, una duplicata e una
sostituita devono produrre rispettivamente una mancante, una duplicata e una
mancante più una in più, con `exact` falso. Sono rifiutati: XML non valido,
caso senza classe o nome, lista vuota e node id malformato.

### Limiti

Non esegue la campagna, non legge il repository né il worktree e non attesta la
provenienza delle catture. Il confronto dell'ordine dei moduli di 0049 e i
controlli sui record restano fuori. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'case_identity or junit_identities or collection_union' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError` | grezza `3b9baa4d58e720a71feb1b886dcd58d821ffcf9528b471e02b5918a29d5be4f5` |
| GREEN | uscita 0, 3 PASS | grezza `52e154b8f6e3f35f7189ee6187e8abe3fd7dde632f26e18ccbcb0ec8faf56647`; modulo intero: 157 PASS, zero skip |

Due esecuzioni intermedie sono fallite per aspettative errate dei test nuovi
(mancante e in più invertiti), corrette senza toccare il modulo di produzione.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 768 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 26 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 26, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sul prossimo script del raw del marker, in ordine di tabella, con sorgente
presente e digest coincidente.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata all'iterazione 25.

### Sorgente

- `rem0019-kind-fix-20261013/test_fixture_cleanup.py`, riga 172
  dell'inventario, SHA-256
  `e6b0bf5c224c3c3aad8aa299db6d04d04b81f5c28d6a397702a35a416e1640cb`,
  presente nella posizione originale con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log:551`.
  Il file è elencato fra i `test_sources` del blocco
  `tdd.KIND_NODE_AND_FIXTURE` del raw del marker.
- È il primo script del raw del marker non ancora portato, in ordine di
  tabella, con sorgente presente e digest coincidente. Il test rimonta la
  fixture `kind` di `test_ocor_dev_0049.py` con i mock delle sole
  orchestrazioni e verifica le invarianti di proprietà delle risorse.

### Port

Solo il modello puro delle invarianti che il test verifica; nessun processo,
filesystem, Docker, Git o tempo reale.

- `fixture_lifecycle(preexisting, fail_at=None, interrupt=False)`: simula i
  passi della fixture nell'ordine reale del sorgente (creazione del cluster,
  attacco alla rete di bootstrap, caricamento delle immagini, namespace,
  helm) e il suo `finally` (cancellazione del cluster solo se creato). I
  guasti si attivano dove il test li inietta: la creazione solo se il cluster
  non è preesistente, l'attacco sempre, gli altri passi quando raggiunti.
  Restituisce l'eccezione sollevata (`RuntimeError` o `InterruptedSetup`),
  la fase, le risorse finali (cluster, volume, attacco), la cancellazione del
  cluster emessa e l'esito dell'invariante.
- `fixture_cleanup_ok(outcome)`: l'invariante del test, cioè che cluster e
  volume finali coincidano con `preexisting` e che un cluster non
  preesistente non lasci attacco.

Un tipo sbagliato, una fase sconosciuta, o `interrupt` senza `fail_at`, è
rifiutato con `ValueError`.

### Oracoli

Gli otto casi del test sorgente, con le loro asserzioni: i sei casi con un
guasto (creazione, creazione interrotta, attacco interrotto, immagine,
namespace, helm) sollevano l'eccezione attesa, riportano cluster e volume al
valore iniziale, non lasciano attacco e hanno emesso la cancellazione del
cluster; il caso di successo restituisce il contesto con il namespace e alla
chiusura pulisce; il caso con cluster preesistente conserva cluster e volume
e non emette la cancellazione. Controprove: `preexisting` diverso da un
booleano, `fail_at` non stringa o fuori elenco, `interrupt` non booleano e
`interrupt` senza `fail_at`.

### Limiti

Non esegue la fixture, non legge il repository e non attesta la provenienza
delle catture. Riproduce la semantica di proprietà del sorgente letto al digest
dichiarato, non la distribuzione storica del RED registrata nel raw
(«5 failing cleanup assertions, 3 passing controls»). I file JSON del probe
live non sono nel repository. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'fixture_lifecycle or fixture_cleanup_ok' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 11 FAILED con `AttributeError` | grezza `7edfb4925f263505cec31127aba5a92d579eee8b9da806b825ffef9b92b2fee6` |
| GREEN | uscita 0, 11 PASS | grezza `a2c0b9ecb851f04e31511a78982513c3295e82ecd6f888b59344e16d853a2a91`; modulo intero: 168 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 779 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.


## REM-0075, iterazione 27 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 27, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sul prossimo script del raw del marker, in ordine di tabella, con sorgente
presente e digest coincidente.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25 e 26.

### Sorgente

- `rem0019-assembly-20261014/check_clean_clone.py`, riga 170 dell'inventario,
  SHA-256
  `cf6327f7178380d826b0146cc9222c76932fe4a4979053681cff0634e4fd3cf5`,
  presente nella posizione originale con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json:4455`,
  dove il comando `check_clean_clone.py . 90b30fff…` ha esito 0 con riepilogo
  «PASS full 2224, isolated 119, modules 1950, regression_0050 198;
  source_head 6e1c4b05…».
- È il primo script del raw del marker non ancora portato, in ordine di tabella,
  con sorgente presente e digest coincidente. Il file è lungo 128 righe come
  `check.py`, già portato all'iterazione 25, e `diff check.py
  check_clean_clone.py` mostra una sola riga diversa, la 48: `check.py`
  confronta il branch del record con il nome fisso
  `governed/ocor-dev-rem-0019-evidence-stage`, mentre `check_clean_clone.py` lo
  confronta con `git branch --show-current`. Qui si porta quindi la sola
  identità del branch, l'unica logica non comune.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo reale;
il branch osservato è un dato in ingresso.

- `clean_clone_branch_ok(declared, observed)`: vero solo quando il branch
  dichiarato dal record coincide con quello letto dal clone. Un HEAD staccato
  si legge come branch vuoto e viene rifiutato, come fallirebbe l'asserzione
  storica. `declared` deve essere una stringa non vuota, `observed` una
  stringa; ogni altro tipo è rifiutato con `ValueError`.

### Oracoli

Coincidenza: vera. Branch diverso, branch vuoto osservato (HEAD staccato) e
branch dichiarato con un a capo finale: falsi. Controprove: `declared` vuoto o
non stringa, `observed` non stringa (per esempio `None`, intero o lista),
rifiutati con `ValueError`.

### Limiti

Non esegue `git`, non legge il repository né il record, e non attesta la
provenienza del branch osservato: riproduce la sola condizione dell'asserzione
al digest dichiarato. Il resto del controllo del clone pulito è la logica
comune già portata con `check.py` all'iterazione 25. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'clean_clone_branch_ok' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 1 FAILED con `AttributeError` | grezza `eb9ca0a778033bfe5262dc814295d4a872fb2db184748d81a49d4863c2c493f6` |
| GREEN | uscita 0, 1 PASS | grezza `af3ba4a1e7d42e8b6ee206ac26fa5bd28995b5ef460558a6fb4ec34a9901b3de`; modulo intero: 169 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 780 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.


## REM-0075, iterazione 28 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 28, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sul prossimo script del raw del marker, in ordine di tabella, con sorgente
presente e digest coincidente.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25, 26 e 27.

### Sorgente

- `rem0019-codex-20261012/test_watchdog_removal.py`, riga 171
  dell'inventario, SHA-256
  `1c00e26a4c39c99cca3a03a36164b0ccc9fce70c6dd1180b84dd5ac36b38c0eb`,
  presente nella posizione originale con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:92776`.
- È il primo script del raw del marker non ancora portato, in ordine di
  tabella, con sorgente presente e digest coincidente. È il test locale del
  watchdog di rimozione del nodo kind: usa `unittest.mock` su
  `subprocess.run` e dichiara che i mock coprono solo la gestione locale dei
  guasti. La logica di produzione che esercita sta in
  `scripts/observe_kind_teardown.py` (`absent_node`,
  `inspect_kubernetes_runtimes`, `_require_observed_nodes`,
  `confirm_missing_node`) e in `scripts/run_qualifying_campaign.py`
  (`check_kubernetes_runtimes`). Qui si portano i soli predicati puri.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; ogni risposta del demone arriva come dato in ingresso.

- `absent_node(node, returncode, stdout, stderr)`: vero solo quando
  `docker inspect` di un nodo posseduto esce 1, stampa `[]` e nomina nei
  messaggi d'errore, in qualunque combinazione di maiuscole, `no such
  object: <id>` o `no such container: <id>`. Riproduce
  `observe_kind_teardown.absent_node`.
- `destroy_event_kind(event, node)`: classifica una riga di `docker events`
  per il nodo: `OOM_OR_RESTART` se è un evento `container` del nodo con
  azione `oom` o `restart`; `OWNED_DESTROY` se è `container`/`destroy` dello
  stesso `Actor.ID`, con nome `ocor-poc-*` ed etichetta di cluster
  `ocor-poc`; `IGNORED` in ogni altro caso. Riproduce le due condizioni del
  ciclo di eventi di `confirm_missing_node`.
- `runtime_check(identity, after, before)`: una riga di
  `check_kubernetes_runtimes`. Restituisce `failure` (il testo dell'errore,
  oppure `None`) e `recorded` (se la riga entra nella storia). Fallisce per
  riavvii, stato `failed`, nodo ammesso non attivo o con PID non positivo,
  e per una riga già in storia che perde lo stato attivo o cambia PID. Il
  kubelet in inizializzazione, non ammesso e senza storia, non si registra.
- `missing_identities(history, current)`: le identità presenti nella storia
  e assenti dallo snapshot corrente, raggruppate per UUID di nodo, in ordine.
  È la parte pura del ramo che, per ogni nodo, pretende la prova v2 prima di
  rimuoverlo dalla storia.
- `observed_nodes_missing(snapshot, observed, removals)`: gli UUID osservati
  in questa ispezione che mancano dallo snapshot fresco senza una rimozione
  già provata. Riproduce `_require_observed_nodes`: nessun nodo osservato può
  sparire in silenzio dopo un recupero del probe.

### Oracoli

Dal sorgente e dai suoi otto scenari:

- `absent_node`: il caso `removed` (uscita 1, `[]`, messaggio del demone) è
  vero; uscita 0 con il nodo, `[]` senza il messaggio, messaggio su un altro
  UUID e uscita 1 con output non vuoto sono falsi.
- `destroy_event_kind`: l'evento del sorgente è `OWNED_DESTROY`; un UUID
  diverso (`foreign_event`) e un cluster diverso (`unowned_event`) sono
  `IGNORED`; un evento `oom` o `restart` dello stesso nodo è
  `OOM_OR_RESTART`.
- `runtime_check`: lo snapshot sano non fallisce e si registra; `failed`,
  `restarted` (NRestarts 1) e `pid_changed` falliscono; un nodo non ammesso
  in inizializzazione non si registra.
- `missing_identities`: storia vuota e snapshot uguale danno nessun nodo;
  un'identità sparita dà il suo nodo; identità di due servizi dello stesso
  nodo danno un nodo solo.
- `observed_nodes_missing`: nessuna mancanza se lo snapshot contiene ogni
  servizio; un nodo senza una delle due voci è segnalato; un nodo già in
  `removals` non lo è.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
intero, interi al posto delle stringhe, liste al posto dei mapping) sono
rifiutati con `ValueError`.

### Limiti

Non esegue Docker, non legge il repository e non attesta la provenienza
delle risposte del demone: riproduce i soli predicati al digest dichiarato.
L'attesa della finestra di 30 s, il campionamento del remover e la politica di
ripetizione del probe restano nel supervisore e si provano sul suo stack.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'absent_node or destroy_event_kind or runtime_check or missing_identities or observed_nodes_missing' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError` | grezza `6479765d550d127e86eae4123b46079eaad68803ef27095fdd21ff04ce7005ff` |
| GREEN | uscita 0, 5 PASS | grezza `84c58ad1528dbfde80f33267090343bced2ac139bd5dc79030ebec02df6a3c35`; modulo intero: 174 PASS, zero skip |

Una esecuzione intermedia è fallita per un'aspettativa errata del test nuovo
(`recorded` vero su una riga che deve fallire), corretta senza toccare
l'oracolo.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 785 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 29 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 29, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sul primo script residuo in ordine di tabella, con sorgente presente e digest
coincidente.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–28.

Gli script del raw del marker con sorgente presente e digest coincidente sono
esauriti: `red_oracle.py` (riga 156) è stato portato all'iterazione 15,
`modules.py` e `run_nodes.py` (righe 158 e 207) con le copie che hanno prodotto
gli esiti all'iterazione 17, `check.py` (169), `test_fixture_cleanup.py` (172),
`check_clean_clone.py` (170) e `test_watchdog_removal.py` (171) alle iterazioni
25–28; `inject500.py` (157) resta escluso, senza byte. La riga 142 è quindi la
prima riga residua in ordine di tabella non ancora coperta.

### Sorgente

- `fuseki-identity-20261008/finish_qualification.py`, riga 142
  dell'inventario, SHA-256
  `88c09f18fb857843d49de4de60308cf5851a255558e3e282b92dceafe172fba2`,
  presente nella posizione originale con digest coincidente; riscontro
  `assurance/FUSEKI-LOCAL-IDENTITY-20261008/qualification.log:1234`.
- La classificazione dell'iterazione 10 raggruppa la riga con le righe 168,
  200 e 265–268: «Righe comando, uscita, durata e digest di log prima dei
  traceback nelle qualifiche Fuseki e nelle prove di REM-0017. Conservare il
  risultato parziale come diagnostico, senza contarlo come successo». Lo script
  avvia una sequenza di comandi e, per ciascuno, scrive il record con
  etichetta, comando, codice di uscita, durata e SHA-256 del log, poi
  aggiorna il documento canonico `commands.json` prima di propagare il
  fallimento; in `finally` smonta l'ambiente e scrive lo stato finale. Restano
  fuori l'avvio dei processi, l'ambiente, le credenziali, le attese, il ciclo
  di vita dei servizi e ogni scrittura di stato del repository.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; l'ora, la durata e l'esito arrivano come dati in ingresso.

- `command_record(label, command, exit_code, duration_seconds, log)`: il
  record di un passo, con le cinque chiavi storiche (`label`, `command`,
  `exit_code`, `duration_seconds`, `raw_sha256`) e il digest dei byte del log.
  `label` è non vuota e non contiene `/`, perché nomina `<label>.log`;
  `command` è una lista non vuota di stringhe non vuote; `exit_code` è un
  intero non booleano; `duration_seconds` è un numero finito non negativo
  (intero o decimale); `log` è esattamente `bytes`.
- `progress_stage(label, started_at)`: il marcatore canonico scritto prima del
  passo, `{"stage": label, "started_at": started_at}` con un a capo finale e le
  chiavi ordinate. `started_at` è un numero finito non negativo.
- `commands_document(records, record)`: il documento canonico `commands.json`
  dopo l'aggiunta di un record. I record precedenti restano nell'ordine dato e
  il nuovo è l'ultimo, così un passo fallito resta nella storia come
  diagnostico. Ogni record, vecchio o nuovo, deve avere esattamente le cinque
  chiavi con i tipi e le forme del record di `command_record`, e il digest di
  64 cifre esadecimali.
- `stage_failure(record)`: `None` se il codice di uscita è zero, altrimenti
  `<label> failed`, il messaggio che lo script solleva dopo aver scritto il
  record. Valida il record come `commands_document`.

### Oracoli

Dal sorgente e dalle righe del riscontro:

- `command_record`: il record del passo di bootstrap del raw ha
  `raw_sha256` uguale allo SHA-256 dei byte del suo log, `exit_code` intero e
  `duration_seconds` non negativo; il digest cambia se cambia un solo byte del
  log.
- `progress_stage`: stesse chiavi e stesso ordine canonico di
  `progress.json` del sorgente (`sort_keys`), con a capo finale; due chiamate
  con gli stessi dati danno gli stessi byte.
- `commands_document`: un documento vuoto più un record dà una lista di un
  elemento; l'aggiunta conserva byte per byte i record precedenti e non li
  riordina; un record con codice di uscita diverso da zero resta nel
  documento.
- `stage_failure`: codice zero dà `None`; codice non zero dà
  `<label> failed`; un record malformato è rifiutato.

Controprove: per ogni funzione, `label` vuota o con `/`, `command` vuota o con
elementi non stringa, `exit_code` booleano o stringa, durata negativa, NaN o
infinita, `log` non bytes, `records` non lista, record con chiave mancante o in
più, digest di forma errata, `started_at` non finito, sono rifiutati con
`ValueError`.

### Limiti

Non esegue i comandi, non legge il repository e non attesta la provenienza
degli esiti o dei log: riproduce la sola composizione dei record al digest
dichiarato. Lo smontaggio effettivo e la scrittura dello stato finale restano
nel sorgente e si provano sul suo stack. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'command_record or progress_stage or commands_document or stage_failure' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 4 FAILED con `AttributeError` | grezza `eac8c43f2973be7f775056c797e033e38f05f003e73408b7b3ceec2d3fa15e35` |
| GREEN | uscita 0, 4 PASS | grezza `1e782b60c65d88bfa9f5ac48df6ce13ff3efd7ec95702d0f30e02aa3e4317e29`; modulo intero: 178 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 789 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 30 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 30, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 143, la prima riga residua in ordine di tabella non ancora coperta.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–29.

Dopo il port della riga 142 all'iterazione 29, la riga 143 è la prima riga
residua in ordine di tabella non ancora coperta.

### Sorgente

- `infoa-audit-20261012/probe.py`, riga 143 dell'inventario, SHA-256
  `c14b939e09193667d2a8ea7c0e724df243c55d526f2042d5113bd5a3f3b3ceab`,
  presente nella posizione originale con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:98438`.
- La classificazione dell'iterazione 10 raggruppa la riga con le righe 144–145
  e 177: «Osservazioni delle sonde INFO-A, INFO-C e RVW-03 su isolamento,
  persistenza, quota, stop e autorizzazione. Risultati dei confronti usati
  negli audit di REM-0025–0027 e REM-0024, senza credito di qualifica». La
  sonda pubblica due envelope di due Governed Context diversi con la stessa
  chiave di idempotenza su un broker Kafka reale e registra: P1 se il secondo
  evento sparisce in silenzio; P2 lo stesso attraverso il coordinatore delle
  operazioni, con backpressure e replay; P3 se lo stato di sequenza per
  aggregato, indicizzato dal solo `aggregate_ref`, fa mettere in quarantena
  l'evento del tenant B a causa della sequenza del tenant A. Restano fuori
  l'avvio del broker, la pubblicazione, i consumi reali, la distruzione
  dell'ambiente e ogni attesa: le osservazioni arrivano come dati in ingresso.

### Port

Solo logica pura: nessun processo, Kafka, Docker, filesystem, rete o tempo
reale; le osservazioni raccolte dalla sonda arrivano come dati in ingresso.

- `idempotency_cross_context(publish_error, quarantine, deliveries, tenant_b_event_id)`:
  il record P1. `publish_error` è `None` o una stringa non vuota (la
  rappresentazione dell'eccezione), `quarantine` la lista dei reason code
  correnti, `deliveries` la lista delle consegne con `event_id` e
  `governed_context_digest`, `tenant_b_event_id` l'evento del secondo
  envelope. `tenant_b_event_dropped_silently` è vero solo senza errore, senza
  voci in quarantena e se nessuna consegna ha l'evento del tenant B.
  `delivered_gcs` proietta i digest delle consegne.
- `operations_cross_context(consume_error, delivered_event_ids, dead_letters)`:
  il record P2. `consume_error` è `None` o una stringa non vuota,
  `delivered_event_ids` la lista degli eventi consegnati e `dead_letters` un
  intero non negativo. `tenant_b_event_dropped_silently` è vero solo con un
  errore che contiene `received 2` e nessuna dead letter: il tema conteneva
  due eventi dei tre attesi, quindi il secondo envelope è sparito senza errore
  né quarantena.
- `shared_aggregate_sequence(quarantine, publish_error)`: il record P3.
  `last_quarantine_reason` è l'ultimo reason code, `None` senza voci.
  `tenant_b_event_quarantined_by_tenant_a_sequence` è vero solo con un errore
  che contiene `OUT_OF_ORDER`.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, stringhe vuote dove
serve un identificativo o un reason code, elementi non stringa nelle liste,
`dead_letters` booleano o negativo, consegne con chiavi mancanti o in più.

### Oracoli

Dal sorgente, righe 47–53, 68–74 e 86–90, e dal riscontro:

- `idempotency_cross_context`: tabella di verità sulle tre condizioni (errore
  presente o assente, quarantena vuota o no, evento B consegnato o no), otto
  combinazioni confrontate con la formula esplicita; il record conserva i
  digest consegnati nell'ordine.
- `operations_cross_context`: errore assente, errore con `received 2`, errore
  diverso, per zero e una dead letter, sei combinazioni.
- `shared_aggregate_sequence`: errore assente, `OUT_OF_ORDER`, errore diverso,
  per quarantena vuota e piena, sei combinazioni; `last_quarantine_reason`
  segue la lista.

Controprove: per ogni funzione, tipi sbagliati (`None` dove serve un valore,
bool al posto di intero, interi al posto delle stringhe, mapping al posto di
liste, liste al posto dei record) sono rifiutati con `ValueError`.

### Limiti

Non esegue Kafka, non avvia il backbone e non legge il repository: riproduce
i soli predicati sui dati osservati, al digest dichiarato. Non attesta che il
broker reale abbia prodotto quelle osservazioni né che il difetto osservato
esista nel runtime corrente: i risultati sono diagnostici, senza credito di
qualifica. Le righe 144, 145 e 177 restano da portare. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'idempotency_cross_context or operations_cross_context or shared_aggregate_sequence' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError` | grezza `d9a5a67e6a2838aeb8a2212fe2f953c8c2be85b7e53615b27c847413f9ca4ea4` |
| GREEN | uscita 0, 3 PASS | grezza `c04245cd15305505ea2d5e5c0de83f3a4083b04d6249ab898cd8aefd8a5f9609`; modulo intero: 181 PASS, zero skip |

Una esecuzione intermedia è fallita per un'aspettativa errata del test nuovo
(la formula della tabella dava l'evento B consegnato solo con lista vuota),
corretta senza toccare l'oracolo del sorgente.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 792 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 31 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione; i lavori
precedenti del branch sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con SubQ Savant
1.4 (Subquadratic) nelle iterazioni 22–30.
Iterazione 31, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 144, la prima riga residua in ordine di tabella non ancora coperta.
Passaggio di mano ricontrollato prima dell'uso: HEAD `0bb8d6a6`, worktree pulito,
inventario rieseguito e coincidente con quello ereditato.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–30.

Dopo il port della riga 143 all'iterazione 30, la riga 144 è la prima riga
residua in ordine di tabella non ancora coperta.

### Sorgente

- `infoc-audit-20261012/probe_c5.py`, riga 144 dell'inventario, SHA-256
  `d8a619866382d41f93542607aa898331558758f808ed8bcd6f463475c1461dce`,
  presente nella posizione originale con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:98600`.
- La classificazione dell'iterazione 10 raggruppa la riga con le righe 143, 145
  e 177: «Osservazioni delle sonde INFO-A, INFO-C e RVW-03 su isolamento,
  persistenza, quota, stop e autorizzazione. Risultati dei confronti usati
  negli audit di REM-0025–0027 e REM-0024, senza credito di qualifica». La
  sonda avvia un broker Kafka reale, poi misura: R1 il replay dello stesso
  envelope con la stessa chiave dopo un riavvio; R2 la sequenza arretrata per
  lo stesso aggregato dopo un riavvio; K1 due pubblicazioni concorrenti dello
  stesso envelope; K2 due pubblicazioni concorrenti, sequenze 5 e 4, sullo
  stesso aggregato; Q1 quota per tenant 1 con interleaving forzato alla lettura
  del contatore in volo; Q2 quota per tenant 1 con otto pubblicazioni
  concorrenti e scheduling naturale. Restano fuori l'avvio del broker, la
  pubblicazione, i consumi reali, la distruzione dell'ambiente e ogni attesa:
  le osservazioni arrivano come dati in ingresso.

### Port

Solo logica pura: nessun processo, Kafka, Docker, filesystem, rete o tempo
reale; le osservazioni raccolte dalla sonda arrivano come dati in ingresso.

- `restart_replay(publish_error, records_on_topic, seen_keys_before_restart, seen_keys_after_restart_before_replay)`:
  il record R1. `publish_error` è `None` o una stringa non vuota, i tre
  conteggi interi non negativi. `duplicate_published` è vero con più di un
  record sul topic; i contatori delle chiavi viste restano nel record.
- `restart_stale_sequence(publish_error, sequences_in_offset_order, control_same_instance)`:
  il record R2. `stale_sequence_published` è vero solo senza errore; il
  controllo sulla stessa istanza è `None`, `ACCEPTED` o un reason code.
- `concurrent_same_key(outcomes, records_on_topic)`: il record K1.
  `outcomes` ha esattamente due voci, ciascuna `None` o un reason code o nome
  di eccezione; `duplicate_published` è vero con più di un record.
- `concurrent_sequences(outcomes, sequences_in_offset_order, last_sequence_after)`:
  il record K2. `both_accepted` è vero solo con entrambe le voci `None`;
  `last_sequence_after` è `None` o un intero non negativo.
- `quota_forced_interleaving(quota, outcomes, records_on_topic, max_in_flight_counter_value, final_counter)`:
  il record Q1. `quota` è un intero positivo, `final_counter` una mappa
  tenant → intero non negativo. `quota_exceeded` è vero solo con più record del
  topic della quota e nessun rifiuto `BACKPRESSURE_EXCEEDED`: con quota 1 è la
  formula del sorgente.
- `quota_natural_scheduling(quota, outcomes)`: il record Q2. Conta ammessi
  (`None`), rifiuti `BACKPRESSURE_EXCEEDED` e altri esiti; `admitted_over_quota`
  è la condizione che la nota del sorgente indica come prova della corsa.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi, interi negativi dove servono conteggi o sequenze, stringhe vuote dove
serve un motivo o un reason code, elementi non stringa nelle liste degli esiti,
`outcomes` con un numero di voci diverso da due dove la sonda fa due chiamate,
consegne con chiavi mancanti o in più nel contatore finale.

### Oracoli

Dal sorgente, righe 112–117, 131–141, 148, 156–161, 173–177 e 190–195, e dal
riscontro:

- `restart_replay`: `duplicate_published` è la formula `n > 1` su quattro
  valori del numero di record (0, 1, 2, 3).
- `restart_stale_sequence`: `stale_sequence_published` è `errore is None` per
  errore assente e presente.
- `concurrent_same_key`: `duplicate_published` è la formula `n > 1` su tre
  valori del numero di record.
- `concurrent_sequences`: `both_accepted` è la formula `outcomes == [None, None]`
  per coppia accettata e rifiutata.
- `quota_forced_interleaving`: tabella di verità sulle due condizioni (record
  oltre la quota, rifiuto presente), quattro combinazioni confrontate con la
  formula del sorgente.
- `quota_natural_scheduling`: conteggio per costrutto degli ammessi, dei rifiuti
  e degli altri esiti su una lista mista.

Controprove: per ogni funzione, tipi sbagliati (`None` dove serve un valore,
bool al posto di intero, float al posto di intero, interi al posto delle
stringhe, mapping al posto di liste, liste al posto dei record, stringhe vuote)
sono rifiutati con `ValueError`.

### Limiti

Non esegue Kafka, non avvia il backbone e non legge il repository: riproduce
i soli predicati sui dati osservati, al digest dichiarato. Non attesta che il
broker reale abbia prodotto quelle osservazioni né che il difetto osservato
esista nel runtime corrente: i risultati sono diagnostici, senza credito di
qualifica. Le righe 145 e 177 restano da portare. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'restart_replay or restart_stale_sequence or concurrent_same_key or concurrent_sequences or quota_forced_interleaving or quota_natural_scheduling' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 6 FAILED con `AttributeError` | grezza `053e071ce34fe13a60f2e8959f1b09510b901445104be08c45d2a4daabb00f74` |
| GREEN | uscita 0, 6 PASS | grezza `8909860922928a6e50e79b4d3672758d3aa53655ad2f635afb0a2e73f0a9f3ab`; modulo intero: 187 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 798 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 32 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 32, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 145, la prima riga residua in ordine di tabella non ancora coperta.
Passaggio di mano ricontrollato prima dell'uso: HEAD `dc8813f1`, worktree pulito,
inventario rieseguito e coincidente con quello ereditato.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–31.

Dopo il port della riga 144 all'iterazione 31, la riga 145 è la prima riga
residua in ordine di tabella non ancora coperta.

### Sorgente

- `infoc-audit-20261012/probe_c8.py`, riga 145 dell'inventario, SHA-256
  `fa02e6ff0109367130427d6a99efef907b25f33dd5665959913242516029bf75`, presente
  nella posizione originale con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:98600`.
- La classificazione dell'iterazione 10 raggruppa la riga con le righe 143, 144
  e 177: «Osservazioni delle sonde INFO-A, INFO-C e RVW-03 su isolamento,
  persistenza, quota, stop e autorizzazione. Risultati dei confronti usati
  negli audit di REM-0025–0027 e REM-0024, senza credito di qualifica». La
  sonda avvia un `ToolCallRuntime` reale con i suoi collaboratori in processo e
  misura: C8-0 lo stop accettato prima di `invoke`, che deve essere rifiutato;
  C8-1 lo stop accettato dentro `Budget.consume`, cioè dopo `guard_dispatch` e
  prima di `sandbox.execute`, con l'istante del primo effetto, l'epoch della
  ricevuta e quello del controller; C8-2 lo stop accettato mentre gira la prima
  chiamata di tool della stessa espressione, con il ritardo fra l'accettazione
  e il successivo effetto; C8-3 una lease emessa prima dello stop e usata dopo
  il reset a doppio controllo con la nuova epoch. Restano fuori l'avvio del
  runtime, i thread che attivano lo stop, la sandbox, il budget e ogni attesa:
  le osservazioni arrivano come dati in ingresso.

### Port

Solo logica pura: nessun processo, thread, Docker, filesystem, rete o tempo
reale; le osservazioni raccolte dalla sonda arrivano come dati in ingresso.

- `stop_before_invoke(outcome, effects)`: il record C8-0. `outcome` è
  `ACCEPTED` o un reason code, `effects` un conteggio intero non negativo.
  `refused_before_effect` è vero solo con esito diverso da `ACCEPTED` e nessun
  effetto.
- `stop_after_dispatch(outcome, effects, effect_monotonic, stop_accepted_monotonic, receipt_stop_epoch, controller_epoch, controller_status)`:
  il record C8-1. `effect_monotonic` è `None` senza effetti e un tempo finito
  non negativo con almeno un effetto; `stop_accepted_monotonic` un tempo finito
  non negativo. `effect_after_stop_acceptance` confronta i due istanti, e
  `receipt_epoch_matches_controller` è vero solo con ricevuta presente uguale
  all'epoch del controller.
- `stop_during_tool_call(outcome, result, effects, effect_monotonic, stop_accepted_monotonic, total_seconds, controller_status)`:
  il record C8-2. `result` è `None` o una lista di testi non vuoti;
  `stop_accepted_monotonic` è `None` se lo stop non è stato accettato.
  `seconds_from_stop_acceptance_to_tool_effect` è la differenza arrotondata a
  tre decimali, `None` senza uno dei due istanti; `next_effect_within_10s`
  applica il bersaglio di ADD v1.3 §5.5: vero se nessun effetto segue lo stop,
  oppure se il primo effetto successivo arriva entro 10 s.
- `pre_stop_lease_after_reset(outcome, effects, lease_issued_at_epoch, controller_epoch, receipt_stop_epoch)`:
  il record C8-3. `pre_stop_lease_reenabled` è la formula del sorgente
  (`outcome == "ACCEPTED"`), `lease_epoch_is_current` confronta l'epoch della
  lease con quella del controller.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi, interi negativi dove servono conteggi o epoch, numeri non finiti,
stringhe vuote dove serve uno status o un esito, effetti incoerenti con
l'istante del primo effetto e consegne con chiavi mancanti o in più.

### Oracoli

Dal sorgente, righe 88–97, 100–119, 122–147 e 149–168, e dal riscontro:

- `stop_before_invoke`: tabella di verità su due esiti e due conteggi,
  confrontata con la formula del sorgente.
- `stop_after_dispatch`: il confronto degli istanti per coppie ordinate e
  invertite; la corrispondenza delle epoch per ricevuta assente, uguale e
  diversa.
- `stop_during_tool_call`: la differenza arrotondata su coppie note, il caso
  senza istanti e il bersaglio dei 10 s sul confine (9,999 / 10,0 / 10,001) e su
  un effetto anteriore allo stop.
- `pre_stop_lease_after_reset`: `pre_stop_lease_reenabled` per i due esiti e
  `lease_epoch_is_current` per epoch uguali e diverse.

Controprove: per ogni funzione, tipi sbagliati (`None` dove serve un valore,
bool al posto di intero, float al posto di intero, interi al posto delle
stringhe, mapping al posto di liste, stringhe vuote, numeri non finiti) sono
rifiutati con `ValueError`.

### Limiti

Non esegue il runtime, non avvia thread, sandbox o broker e non legge il
repository: riproduce i soli predicati sulle osservazioni, al digest
dichiarato. Non attesta che il runtime reale abbia prodotto quelle
osservazioni né che il difetto osservato esista nel runtime corrente: i
risultati sono diagnostici, senza credito di qualifica. Le righe 146–155 e 177
restano da portare. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'stop_before_invoke or stop_after_dispatch or stop_during_tool_call or pre_stop_lease_after_reset' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 4 FAILED con `AttributeError` | grezza `f8218ec6f95c431cd0dce7a456c0924cccf8572227a92547c061951b80a417b6` |
| GREEN | uscita 0, 4 PASS | grezza `ea1fe1918574f8f0fe6e73dcc5610d5b66d2de0e2b2ee635e56c91e51815932f`; modulo intero: 191 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 802 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 33 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 33, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 146, la prima riga residua in ordine di tabella non ancora coperta.
Passaggio di mano ricontrollato prima dell'uso: HEAD `510b9102`, worktree pulito,
modulo ereditato 191 PASS, inventario rieseguito e coincidente con quello
ereditato.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–32.

Dopo il port della riga 145 all'iterazione 32, la riga 146 è la prima riga
residua in ordine di tabella non ancora coperta.

### Sorgente

- `ocor-dev-0051-repair1/campaign/mutation_probe.py`, riga 146 dell'inventario,
  SHA-256
  `76805faa60ffc7b1fba70528994822b41fd7cc79f1bca717747ba760dd425fce`,
  presente nella posizione originale con digest coincidente; riscontro
  `evidence/G5/OCOR-DEV-0051.json:146`.
- La classificazione dell'iterazione 10 assegna le righe 146–150 e 152–153 alla
  classe PORT: «Esito per mutante e sintesi dei sopravvissuti o del ripristino
  nei record G5 di 0051–0055 e 0058–0059. Conservare separatamente il risultato
  del controllo senza mutazione». Lo script di 0051 legge il sorgente di
  `memory/stores.py`, porta una tabella di 22 mutanti `vecchio -> nuovo`,
  pretende che ogni frammento vecchio compaia esattamente una volta, scrive il
  testo mutato, esegue la suite del task, registra codice di uscita, uccisione e
  sintesi, ripristina l'originale in `finally`, scrive il documento dei
  risultati ordinato e stampa `ALL_KILLED` o `SURVIVORS`.

### Port

Solo logica pura: nessun processo, thread, Docker, filesystem, rete o tempo
reale; l'esecuzione della suite arriva come funzione del chiamante e le sue
uscite come dati.

- `mutant_source(source, old, new)`: applica un mutante al sorgente originale.
  `old` è un frammento non vuoto che deve comparire esattamente una volta;
  `new` può essere vuoto. Il rifiuto per frammento assente o ripetuto è
  l'asserzione del sorgente tradotta in `ValueError`.
- `probe_result(exit_code, stdout, stderr)`: il record di un'esecuzione.
  `killed` è vero se e solo se il codice di uscita è diverso da zero; la sintesi
  è l'ultima riga non vuota di stdout, oppure gli ultimi 200 caratteri di
  stderr quando stdout non ha righe.
- `mutation_probe(source, mutants, run)`: il record del probe. Esegue prima il
  controllo senza mutazione e lo conserva separatamente, fuori dal verdetto;
  poi applica ogni mutante al sorgente originale, mai al testo già mutato, e lo
  esegue nell'ordine della tabella. Restituisce `control`, `mutants`,
  `survivors` nell'ordine della tabella e `verdict`, `ALL_KILLED` quando nessun
  mutante sopravvive, `SURVIVORS` altrimenti. `run(nome, sorgente)` restituisce
  la riga del tentativo con `exit_code`, `stdout` e `stderr`.
- `probe_document(outcomes)`: il documento scritto dal sorgente, con le voci
  validate chiuse e serializzate in ordine di nome, indentate di due spazi e con
  un a capo finale.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi, stringhe vuote dove la norma chiede un frammento o un nome, coppie di
mutante non di due stringhe, righe di tentativo con chiavi mancanti o in più e
`killed` incoerente con il codice di uscita.

### Oracoli

Dal corpo del sorgente:

- `mutant_source`: la sostituzione su un frammento unico; il rifiuto per
  frammento assente e per frammento ripetuto, che è il caso dell'asserzione.
- `probe_result`: la tabella di verità di `killed` sui codici 0, 1 e 2; la
  scelta fra ultima riga di stdout e coda di 200 caratteri di stderr, con
  stdout vuoto, di soli spazi e con riga finale vuota.
- `mutation_probe`: la sequenza delle chiamate registrata dal runner di prova è
  controllo, poi ogni mutante, ciascuno costruito sull'originale; un mutante
  sopravvissuto cambia il verdetto; l'insieme vuoto di mutanti dà `ALL_KILLED`,
  come l'`all` su un dizionario vuoto del sorgente.
- `probe_document`: uguaglianza con `json.dumps(rows, indent=2, sort_keys=True)
  + "\n"`, la stessa espressione del sorgente, e il caso vuoto `{}`.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
intero, float al posto di intero, bytes al posto di stringhe, tuple di lunghezza
sbagliata, mapping con chiavi non ammesse) sono rifiutati con `ValueError`.

### Limiti

Non esegue la suite, non scrive né muta alcun file e non legge il repository:
riproduce i soli predicati sui dati, al digest dichiarato. Non attesta che i
mutanti reali siano stati uccisi né che il difetto esista nel runtime corrente:
i risultati sono diagnostici, senza credito di qualifica. Le righe 147–155 e
177 restano da portare. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'mutant_source or probe_result or mutation_probe or probe_document' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 4 FAILED con `AttributeError` | grezza `09bf724326453a7bffe47e48e39a05e8ba1de4ea08fde360f60ca98e0090404d` |
| GREEN | uscita 0, 4 PASS | grezza `21a5920cae7b389927634410f92e12579063b95609d25b28b524bccc8d0af34b`; modulo intero: 195 PASS, zero skip |

- Il primo tentativo di GREEN ha mostrato un'attesa errata del test: lo
  scarto del frammento `beta` lascia il newline che lo segue. Il tentativo è
  diagnostico e non conta; è stato corretto il test, non il codice, e il GREEN
  sopra è la riesecuzione.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  806 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558
  sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 34 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 34, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla famiglia dei probe di mutazione, righe 147–150: quattro copie dello stesso
script con la sola tabella dei mutanti, i percorsi e pochi dettagli diagnostici
diversi.
Passaggio di mano ricontrollato prima dell'uso: HEAD `24023467`, worktree pulito,
modulo ereditato 195 PASS, inventario rieseguito e coincidente con quello
ereditato.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–33.

Dopo il port della riga 146 all'iterazione 33, le righe 147–150 sono le prime
righe residue in ordine di tabella non ancora coperte. Le righe 147–150 sono
quattro copie dello stesso script, `mutation_probe.py` dei task 0052, 0053,
0054 e 0055: si dispongono insieme come variante condivisa.

### Sorgenti

| Riga | Percorso | SHA-256 | Riscontro |
| ---: | --- | --- | --- |
| 147 | `ocor-dev-0052/mutation_probe.py` | `a64f0fb50c776f6043c36e655766db5049ca323dd94874d42380d314b769718f` | `evidence/G5/OCOR-DEV-0052.json:74` |
| 148 | `ocor-dev-0053-repair2/mutation_probe.py` | `19eed033499af33e8354ba99e09b2ded83b55825bc7efbb6a023ae44fe6e48e0` | `evidence/G5/OCOR-DEV-0053.json:140` |
| 149 | `ocor-dev-0054/mutation_probe.py` | `5c07c5bb62fe1b82c662baf835c5c9d15efa1e3e22124bf7b536cd9f608ff3a2` | `evidence/G5/OCOR-DEV-0054.json:74` |
| 150 | `ocor-dev-0055-r1/mutation_probe.py` | `1942358be09cfb4c9689687646b405ddf4d062803bea0aa2fb8c5a05933aad7b` | `evidence/G5/OCOR-DEV-0055.json:74` |

Tutti e quattro sono presenti nella posizione originale, file regolari senza
link, con SHA-256 coincidente.

Confronto con `ocor-dev-0051-repair1/campaign/mutation_probe.py` (riga 146, già
portata all'iterazione 33). `diff` mostra differenze solo in queste posizioni:

- riga 1, docstring, e riga 2, import inutilizzato `shutil` nelle sole copie
  0054 e 0055;
- riga 5, percorso del sorgente sotto mutazione;
- righe 8–29, la tabella `MUTANTS`, contro le righe 8–30 (0052), 8–56 (0053),
  8–52 (0054) e 8–59 (0055);
- riga 35, il messaggio dell'asserzione sulla molteplicità del frammento: nome
  nei primi tre script, nome e conteggio in 0054 e 0055;
- riga 37, l'argomento di pytest: modulo del task, con `-x` in 0054 e 0055.

Ogni altra riga coincide. Nessuna di queste differenze è logica pura: la
tabella è dato del task, e il messaggio dell'asserzione non entra in alcun
record. Il record di 0052 conserva del resto l'esito del run reale
(`tdd/mutation_probe`: 23 mutanti di `retrieval.py`, tutti uccisi), non una
verifica del testo dello script.

### Port

Nessuna funzione nuova. La variante condivisa portata all'iterazione 33
(`mutant_source`, `probe_result`, `mutation_probe`, `probe_document`) copre le
quattro righe: applica ogni mutante al sorgente originale, esige che il
frammento vecchio compaia una sola volta, esegue prima il controllo senza
mutazione e lo tiene fuori dal verdetto, sceglie la sintesi fra l'ultima riga
non vuota di stdout e gli ultimi 200 caratteri di stderr, e serializza il
documento in ordine di nome.

### Prova differenziale

Le regole del dossier richiedono una prova differenziale per una variante
condivisa. Il test nuovo `test_mutation_probe_matches_the_source_loop` trascrive
come oracolo indipendente il ciclo dei quattro sorgenti, con le loro stesse
espressioni (asserzione sul conteggio, sostituzione sul testo originale,
selezione della sintesi, documento `json.dumps(..., indent=2, sort_keys=True)`
con a capo finale), e lo confronta con il port su tre tabelle sintetiche, una
con un sopravvissuto, una con tutti uccisi e una vuota; controlla anche che il
controllo resti separato e che il frammento ripetuto sia rifiutato da entrambi,
con `AssertionError` nell'oracolo e `ValueError` nel port.

Nessun RED: nessun codice di produzione cambia e il test nuovo non descrive un
difetto dell'implementazione esistente. La sua prima esecuzione è già verde, e
si registra come prova, non come ciclo RED/GREEN.

### Limiti

La prova dimostra che il port esprime lo stesso calcolo dei quattro script al
digest dichiarato, non che i loro run storici siano stati eseguiti né che i
mutanti reali siano stati uccisi. Nessun credito di qualifica. Le righe 151–155
e 177 restano da portare. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'mutation_probe_matches_the_source_loop' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| Prova differenziale (nessun codice nuovo) | uscita 0, 1 PASS | grezza `f9fea7e2f9c9134bde34360dadd13b9e0e313edfebf4d0ba942ecfb62df1968e`; modulo intero: 196 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 807 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED. `validate_evidence_input_drift.py --root .`:
  PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 35 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 35, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 151, la prima riga residua in ordine di tabella dopo il port delle
righe 146–150: la variante del probe di mutazione di 0056, che separa esito e
digest dei mutanti dalla prima traccia diagnostica.
Passaggio di mano ricontrollato prima dell'uso: HEAD `f2c0d0d0`, worktree
pulito, modulo ereditato 196 test raccolti, inventario rieseguito e coincidente
con quello ereditato.

### Inventario residuo rimisurato

Comando: estrazione delle tre colonne fra backtick delle righe 111–315 di
questo dossier, scarto delle sette righe `ops` e dei cinque nomi già trasferiti
(`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
`supply_chain.py`, `supply_scan.py`), verifica della presenza di ciascun
percorso nella posizione originale `~/.ocor-codex/<percorso>` con
`os.path.isfile` senza link e confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 156 residue; 143 presenti nella posizione
originale con digest coincidente; 13 assenti dalla posizione originale e
coperte dalle fonti alternative dichiarate (2 dai file
`rem-0019-marker/modules.py` e `run_nodes.py`, 2 da
`rem0019-assembly-20261014/qualification_reports.py` e
`rem0019-codex-20261012/gates.py`, 9 dai log del 20261011–20261012); nessun
digest difforme. Coincide con la misura registrata all'iterazione 10 e
rimisurata alle iterazioni 25–34.

### Sorgente

- `ocor-dev-0056/repair1/mutation_probe.py`, riga 151 dell'inventario,
  SHA-256 `6adc91b060d2b1f69ab1fa8c7222fe6aeccd62757b21486cbe8a9c9b01d1e67e`,
  presente nella posizione originale con digest coincidente; riscontro
  `evidence/G5/OCOR-DEV-0056.log:69`.
- La sorgente locale differisce dal testo UTF-8 archiviato della voce
  `mutation-probe-script` nel raw G5, SHA-256
  `ab7290dd19030852f79f93914965f3bd44d9871b1e235a04f7582e20b35a5d0b`, come
  già registra la disposition di riga 151. Le due versioni hanno lo stesso
  ciclo (asserzione di unicità del frammento, riscrittura della riga
  d'import, sostituzione sul testo originale), la stessa espressione di
  uccisione e la stessa riga di risultato, con `raw_sha256` e sintesi; la
  tabella dei mutanti è l'unica differenza: il raw ha in più
  `allow-arbitrary-reason`, `skip-access-acknowledgement`,
  `skip-denial-after-access` e `keep-receipt-after-audit-outage`, e una
  sostituzione diversa per `hide-audit-outage`. Il port copre la sola logica
  comune; le tabelle sono dato del task.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; ogni uscita del probe arriva come dato in ingresso.

- `denial_mutants(labels)`: la tabella dei mutanti dei controlli di diniego,
  `omit-<label>` con il frammento `self._denials.guard("<label>"` e
  sostituzione `nullcontext()`. L'argomento `tombstone` compare solo per le
  etichette `deletionMetadata` e `deletionParticipant`. Le etichette sono
  stringhe non vuote e distinte, nell'ordine dato.
- `probe_mutant(source, old, new, imports=None)`: una mutazione applicata al
  sorgente originale. Il frammento deve comparire una sola volta; se è data
  una coppia d'import, anch'essa deve comparire una sola volta e si sostituisce
  prima del frammento. Ogni mutante parte sempre dal testo originale.
- `probe_kill(exit_code, raw)`: la classificazione dell'uccisione. Vera solo
  con uscita 1 e un fallimento d'asserzione o di eccezione attesa
  (`AssertionError`, `DID NOT RAISE` o `FAILED` nell'uscita combinata), mai
  per un errore di raccolta o di import (`ERROR collecting`).
- `probe_entry(exit_code, raw)`: la riga di risultato, con `killed`,
  `exit_code`, `raw_sha256` dell'uscita combinata e `summary`, l'ultima riga
  non vuota. La sorgente andrebbe in `IndexError` su uscita vuota; il port la
  rifiuta con `ValueError`.
- `probe_entries_document(entries)`: il documento scritto dal sorgente,
  `json.dumps(results, indent=2, sort_keys=True)` più a capo finale, con le
  righe validate chiuse (unione di campi esatta, `killed` booleano e coerente
  con l'uscita, digest esadecimale di 64 caratteri, sintesi non vuota).

Un tipo sbagliato è rifiutato con `ValueError`.

### Oracoli

- Tabella: le sette etichette del sorgente, con `tombstone` solo per le due
  famiglie `deletionMetadata` e `deletionParticipant`, frammento e
  sostituzione esatti; lista vuota ammessa, tabella vuota.
- Uccisione: uscita 1 con `AssertionError`, `DID NOT RAISE` o `FAILED` è
  vera; uscita 0 con `FAILED`, uscita 2, uscita 1 senza marcatore e uscita 1
  con `ERROR collecting` sono false.
- Riga: il digest è quello calcolato sui byte dell'uscita e la sintesi è
  l'ultima riga non vuota; uscita di soli spazi rifiutata.
- Prova differenziale `test_denial_probe_matches_the_source_loop`: l'oracolo
  trascrive dal sorgente la comprensione della tabella, il ciclo con
  l'asserzione di unicità, la riscrittura dell'import, la sostituzione e
  l'espressione di uccisione, e confronta il port su sei uscite sintetiche
  (verde, ucciso per asserzione, ucciso per `FAILED`, errore di raccolta,
  uscita 2, nessun marcatore); il documento è confrontato con
  `json.dumps(..., indent=2, sort_keys=True)`. L'oracolo non importa codice di
  produzione.

### Limiti

Non esegue il probe, non legge il repository e non attesta la provenienza
delle catture. Le tracce diagnostiche per mutante (`mutant-<name>.log`) restano
fuori dal port: la riga le identifica con `raw_sha256`. Il port segue la
sorgente locale al digest dichiarato, non la copia archiviata del raw G5, che
differisce per la sola tabella dei mutanti. Nessun credito di qualifica.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'denial_mutants or probe_mutant or probe_kill or probe_entry or probe_entries_document or denial_probe_matches' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 6 FAILED con `AttributeError` | grezza `164109ae5a08398c8edb23e4b7f628c80fd8448b2cc458143134fb1bfe8c888d` |
| GREEN | uscita 0, 6 PASS | grezza `098c1417c9a3403d628d13f584344e0cbbce6143bd09afbcbf93f9e70bff3b55`; modulo intero: 202 PASS, zero skip |

Una prima esecuzione del GREEN è fallita per un'aspettativa errata del test
nuovo (`imports=None` elencato fra i valori da rifiutare, mentre è il
predefinito che disattiva la riscrittura dell'import), corretta senza toccare
il modulo di produzione.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 813 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano riscritti dal
  validatore sono stati ripristinati, fuori dal change set.
  `validate_evidence_input_drift.py --root .`: PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 36 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 36, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 152, la prima riga residua in ordine di tabella dopo il port della
riga 151: la variante del probe di mutazione di 0058, che lavora in place sul
sorgente congelato e conserva separatamente il controllo senza mutazione.
Passaggio di mano ricontrollato prima dell'uso: HEAD `724038a0`, worktree
pulito, modulo ereditato con 202 test preesistenti, tutti verdi nel run
finale insieme ai 5 nuovi (207 PASS), inventario rieseguito e coincidente
con quello ereditato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops` e dei cinque nomi già trasferiti (`check_evidence.py`,
`ast_compare.py`, `register_control_plane.py`, `supply_chain.py`,
`supply_scan.py`), verifica della presenza di ciascun percorso nella
posizione originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link
e confronto dello SHA-256 dichiarato.

Esito: 198 righe dopo lo scarto delle righe `ops`; 184 presenti nella
posizione originale con digest coincidente; 14 assenti, nessun digest
difforme. Tredici assenze sono quelle già coperte dalle fonti alternative
dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia: la famiglia `check_evidence.py` è già stata
portata da altre copie presenti. La misura coincide con quella registrata
all'iterazione 10 per le righe elencate e rimisurata alle iterazioni 25–35.

### Sorgente

- `ocor-dev-0058/repair2/mutation_probe.py`, riga 152 dell'inventario,
  SHA-256
  `a1ca988489126e7cf47e832d2f8c0ac695d7f14bcd77d59bbe8ede977cd2d1b9`,
  52 righe, presente nella posizione originale con digest coincidente;
  riscontro `evidence/G5/OCOR-DEV-0058.json:137`.
- La classificazione dell'iterazione 10 assegna la riga 152 alla classe PORT:
  «Esito per mutante e sintesi dei sopravvissuti o del ripristino nei record
  G5 di 0051–0055 e 0058–0059. Conservare separatamente il risultato del
  controllo senza mutazione». Lo script di 0058 legge il sorgente di
  `memory/promotion.py`, porta una tabella di 19 mutanti `(nome, vecchio,
  nuovo)`, pretende che ogni frammento vecchio compaia esattamente una volta,
  scrive il testo mutato in place, esegue la suite del task, registra codice di
  uscita, uccisione, prima riga di fallimento, equivalenza dichiarata e sua
  motivazione, ripristina l'originale in `finally` e verifica il digest,
  scrive il documento dei risultati ordinato.

### Port

Solo logica pura: nessun processo, thread, Docker, filesystem, rete o tempo
reale; l'esecuzione della suite arriva come funzione del chiamante e le sue
uscite come dati.

- `first_failure(stdout)`: la prima riga dell'uscita che inizia con `FAILED` o
  `ERROR`, come lista di zero o un elemento, la stessa comprensione del
  sorgente. `stdout` è una stringa.
- `in_place_outcome(name, exit_code, stdout, equivalents)`: la voce del probe
  in place, con i cinque campi del sorgente: `exit_code`, `killed` (vero se e
  solo se il codice di uscita è diverso da zero), `first_failure`,
  `equivalent` (vero solo se il nome è dichiarato equivalente e l'uscita è
  zero) e `equivalence_reason` (la motivazione dichiarata, presente anche
  quando il mutante è ucciso). `equivalents` è una mappa di nomi in
  motivazioni non vuote.
- `in_place_probe(source, mutants, run, equivalents)`: il documento delle
  esecuzioni. Ogni mutante è una terna `(nome, vecchio, nuovo)`, applicata
  sempre al sorgente originale con `mutant_source`; `run(nome, sorgente)`
  restituisce la riga del tentativo con esattamente `exit_code` e `stdout`.
  Restituisce la mappa nome → voce nell'ordine della tabella. I nomi sono
  unici.
- `in_place_document(outcomes)`: il documento scritto dal sorgente, con le
  voci validate chiuse e serializzate in ordine di nome, indentate di due
  spazi e con un a capo finale.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi, stringhe vuote dove la norma chiede un nome o una motivazione, terne di
mutante non di tre elementi, nomi ripetuti, righe di tentativo con chiavi
mancanti o in più e `killed` incoerente con il codice di uscita.

### Oracoli

Dal corpo del sorgente:

- `first_failure`: tabella di verità su uscita senza righe utili, una riga
  `FAILED`, una riga `ERROR`, più righe utili (vince la prima), riga `failed`
  minuscola ignorata.
- `in_place_outcome`: la tabella di verità di `equivalent` per nome
  dichiarato e non dichiarato, con codice zero e diverso da zero; la
  motivazione presente anche con mutante ucciso.
- `in_place_probe`: la sequenza delle chiamate registrata dal runner di prova
  è un tentativo per mutante, ciascuno costruito sull'originale; un nome
  ripetuto e un frammento assente o ripetuto sono rifiutati.
- `in_place_document`: uguaglianza con
  `json.dumps(rows, indent=2, sort_keys=True) + "\n"`, la stessa espressione
  del sorgente, e il caso vuoto `{}`.
- Prova differenziale `test_in_place_probe_matches_the_source_loop`:
  l'oracolo trascrive dal sorgente il ciclo con l'asserzione di unicità, la
  sostituzione sull'originale, la comprensione della prima riga di fallimento,
  l'espressione di equivalenza e `json.dumps(..., indent=2, sort_keys=True)`,
  e confronta il port su tre tabelle sintetiche; l'oracolo non importa codice
  di produzione.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
intero, float al posto di intero, bytes al posto di stringhe, tuple di
lunghezza sbagliata, mapping con chiavi non ammesse) sono rifiutati con
`ValueError`.

### Limiti

Non esegue la suite, non scrive né muta alcun file e non legge il repository:
riproduce i soli predicati sui dati, al digest dichiarato. Non attesta che i
mutanti reali siano stati uccisi né che il difetto esista nel runtime
corrente: i risultati sono diagnostici, senza credito di qualifica. Le righe
153–155 e 177 restano da portare. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'first_failure or in_place' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError`, 202 deselected | grezza `cf732d2c2f17b55feb46a11a5bd348a3242724f9d2a44f26291ba42c914e9564` |
| GREEN | uscita 0, 5 PASS, 202 deselected | grezza `76e67aa6fdf9c32914708f1212de0c6c0023e5036c4b09084cfe003d8e91c65b`; modulo intero: 207 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 818 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano invariati.
  `validate_evidence_input_drift.py --root .`: PASS, 980 input, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`a3210749725eee16648b6119ace155bbf55153a405757366c8e8ae17aa14b470`;
modulo di test SHA-256
`4b465d8e08dca433767edbd65eb18912f268a0d7cdfd29747548a156767c8fda`.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 38 di stima 3, senza limite di iterazioni per decisione del PO

Nota di registrazione: nel dossier questa sezione precede quella dell'iterazione
37. L'ordine è storico e non si riscrive; la numerazione delle sezioni resta quella
originale (`I-7` della revisione `OCOR-DEV-REM-0075-803ee4035f07-0`).

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 38, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 154, la prima riga residua in ordine di tabella dopo il port della
riga 153: la lettura dei codici di uscita registrati di REM-0069, che distingue
assente e vuoto per ciascun comando. La riga 155 è la stessa script con la sola
directory di base diversa: si portano insieme come variante condivisa.
Passaggio di mano ricontrollato prima dell'uso: HEAD `b4942593`, worktree
pulito, modulo ereditato 212 PASS, inventario rieseguito e coincidente con
quello ereditato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 198 righe dopo lo scarto delle righe `ops`; 184 presenti nella
posizione originale con digest coincidente; 14 assenti, nessun digest
difforme. Tredici assenze sono quelle già coperte dalle fonti alternative
dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella rimisurata alle
iterazioni 25–37.

### Sorgenti

| Riga | Percorso | SHA-256 | Riscontro |
| ---: | --- | --- | --- |
| 154 | `ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py` | `a75a106f44eec739a18ce9aa8b880b6c495d8dfea1ad1fda875c8d8bb668b7e9` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:607` |
| 155 | `ocor-dev-rem-0069/pregate-eaae5f0/record_exit_read.py` | `8824cd1e0b5c159d736b4e03a26e49c13eed3a0c4caf13d36e626185e2b84fa5` | `assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json:1792` |

Entrambi sono presenti nella posizione originale, file regolari senza link,
con SHA-256 coincidente, 16 righe. `diff` mostra una sola differenza, la riga 4,
la directory di base: ogni altra riga coincide. La classificazione
dell'iterazione 10 assegna le righe 154–155 alla classe PORT: «REM-0069, lettura
dei codici di uscita registrati, inclusa la distinzione fra assente e vuoto per
ciascun comando».

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; la lettura arriva come funzione del chiamante e il suo esito come dato.

- `exit_read_rows(base, read)`: le tre righe di `guards`, `mermaid` e `plan`,
  nell'ordine del sorgente. Per ciascun nome il percorso è
  `str(PurePosixPath(base) / f"{name}.exit")`, uguale su Linux al `Path` del
  sorgente; `read(percorso)` restituisce il testo del file, che si conserva
  senza spazi ai bordi, oppure `None` se il file è assente. La riga ha i quattro
  campi del sorgente: `content`, `exit_file_absent`, `name` e `path`.
- `exit_read_document(rows)`: il documento stampato dal sorgente,
  `json.dumps(rows, indent=2, sort_keys=True)` più a capo finale, con le righe
  validate chiuse (i quattro campi esatti, bandiera booleana coerente con il
  contenuto, nome e percorso non vuoti).

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
stringhe o di booleani, stringhe vuote dove la norma chiede un nome o un
percorso e righe con chiavi mancanti o in più.

### Oracoli

Dal corpo del sorgente:

- `exit_read_rows`: la sequenza dei percorsi passati al lettore è quella dei
  tre nomi; un file presente e vuoto dà contenuto vuoto con bandiera falsa,
  uno assente dà `None` con bandiera vera; il percorso normalizza la barra
  finale della base.
- `exit_read_document`: uguaglianza con
  `json.dumps(rows, indent=2, sort_keys=True) + "\n"`, la stessa espressione
  del sorgente, e il caso vuoto `[]`.
- Prova differenziale `test_exit_read_matches_the_source_loop`: l'oracolo
  trascrive dal sorgente il ciclo sui tre nomi, `out / f"{name}.exit"`, la
  presenza da dizionario, `.strip()` per i file presenti, `None` per gli
  assenti e `json.dumps(..., indent=2, sort_keys=True)`; confronta il port su
  tre basi, compresa una con barra finale, una con un file vuoto e una senza
  file. L'oracolo non importa codice di produzione.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
booleano, intero al posto di stringa, bytes al posto di stringhe, lista al
posto di stringa) sono rifiutati con `ValueError`.

### Limiti

Non legge il filesystem, non esegue i comandi e non legge il repository:
riproduce i soli predicati sui dati, al digest dichiarato. Non attesta che i
codici di uscita registrati siano quelli reali della campagna: le letture
arrivano dal chiamante e i risultati sono diagnostici, senza credito di
qualifica. La riga 177 resta da portare. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'exit_read' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 212 deselected | grezza `0d4b22abd28bc530376e0bdf536034d362b6a484f132cc75495813158b6cee9d` |
| GREEN | uscita 0, 3 PASS, 212 deselected | grezza `19c0beca7c211618b677dd36f4b4d6719e17fb3ffcff907d41e14d8ee4c993e4`; modulo intero: 215 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 826 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano invariati.
  `validate_evidence_input_drift.py --root .`: PASS, 980 input, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`4df1f496fc464d3e1b5ee563f45a2371b6be520a3530ea885332a5a052f6997e`;
modulo di test SHA-256
`27763875edf35b49ae1d0aaaa0c00f442dbdcba5a593ef5fde44c4401a0f553f`.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 37 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 37, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 153, la prima riga residua in ordine di tabella dopo il port della
riga 152: la variante del probe di mutazione di 0059, che esegue la suite sul
sorgente archiviato di HEAD e richiede che il controllo senza mutazione passi.
Passaggio di mano ricontrollato prima dell'uso: HEAD `96615f16`, worktree
pulito, modulo ereditato con 207 test preesistenti, tutti verdi nel run finale
insieme ai 5 nuovi (212 PASS), inventario rieseguito e coincidente con quello
ereditato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops` e dei cinque nomi già trasferiti (`check_evidence.py`,
`ast_compare.py`, `register_control_plane.py`, `supply_chain.py`,
`supply_scan.py`), verifica della presenza di ciascun percorso nella
posizione originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link
e confronto dello SHA-256 dichiarato.

Esito: 198 righe dopo lo scarto delle righe `ops`; 184 presenti nella
posizione originale con digest coincidente; 14 assenti, nessun digest
difforme. Tredici assenze sono quelle già coperte dalle fonti alternative
dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella rimisurata alle
iterazioni 25–36.

### Sorgente

- `ocor-dev-0059/repair1/mutation_probe.py`, riga 153 dell'inventario,
  SHA-256
  `0de9938219feaf430e14f5d0f3409e62804206462a95a3b8bfaaa0de21035fee`,
  64 righe, presente nella posizione originale con digest coincidente;
  riscontro `evidence/G5/OCOR-DEV-0059.json:138`.
- La famiglia è quella delle righe 146–152 (probe di mutazione dei record
  G5): la classe è PORT per la parte probatoria, mentre l'orchestrazione
  (archivio Git, scratch tree, avvio della suite, ripristino) resta fuori.
  Lo script archivia `HEAD`, applica una tabella di 21 mutanti al sorgente
  archiviato di `memory/operations.py`, esegue il file di test del task, registra
  codice di uscita, uccisione, prima riga di fallimento, sintesi, falsa
  equivalenza e digest della sostituzione, ripristina l'originale e richiede
  che il controllo senza mutazione passi prima di scrivere il documento
  ordinato.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; l'esecuzione della suite arriva come funzione del chiamante e le sue
uscite come dati.

- `replacement_digest(old, new)`: `sha256((old + "\0" + new).encode())` in
  esadecimale, la stessa espressione del sorgente. `old` è una stringa non
  vuota, `new` una stringa anche vuota.
- `archive_probe_outcome(exit_code, stdout, replacement)`: la voce del probe,
  con i sei campi del sorgente: `killed` (vero se e solo se il codice di uscita
  è diverso da zero), `equivalent` sempre falso, `exit_code`, `summary`
  (ultima riga dell'uscita senza spazi ai bordi, vuota se non ci sono righe),
  `first_failure` (prima riga che inizia con `FAILED`, vuota altrimenti) e
  `replacement_sha256`.
- `archive_probe_document(outcomes)`: il documento scritto dal sorgente,
  `json.dumps(results, indent=2, sort_keys=True)` più a capo finale, con le
  righe validate chiuse (i sei campi esatti, `killed` coerente con l'uscita,
  nessuna equivalenza, digest di 64 cifre esadecimali minuscole).
- `archive_probe(source, mutants, run)`: il ciclo del sorgente. Ogni mutante
  è una coppia `(nome, (vecchio, nuovo))`, applicata sempre al testo
  originale; `run(nome, sorgente)` restituisce `(exit_code, stdout)`. Dopo la
  tabella si esegue il controllo senza mutazione e un'uscita diversa da zero
  è un rifiuto. Restituisce il documento.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi, stringhe vuote dove la norma chiede un nome, digest non esadecimali o
di lunghezza diversa, righe con chiavi mancanti o in più, `killed` incoerente
con il codice di uscita, equivalenza dichiarata e prima riga di fallimento che
non inizia con `FAILED`.

### Oracoli

Dal corpo del sorgente:

- `replacement_digest`: uguaglianza con `hashlib.sha256((a + "\0" + b).encode()).hexdigest()` su coppie note, compresa la sostituzione vuota.
- `archive_probe_outcome`: tabella di verità di `killed` con uscita zero e diversa da zero; sintesi con righe utili e senza righe; una riga `ERROR` non è una prima riga di fallimento.
- `archive_probe_document`: uguaglianza con `json.dumps(rows, indent=2, sort_keys=True) + "\n"` e il caso vuoto `{}`.
- `archive_probe`: la sequenza delle chiamate registrata dal runner di prova è un tentativo per mutante, ciascuno costruito sull'originale, seguito dal controllo senza mutazione sul testo originale; un controllo fallito è un rifiuto.
- Prova differenziale `test_archive_probe_matches_the_source_loop`: l'oracolo
  trascrive dal sorgente l'asserzione di unicità, la sostituzione
  sull'originale, l'espressione della sintesi, la comprensione della prima
  riga `FAILED`, il valore fisso di equivalenza, il digest della coppia e
  `json.dumps(..., indent=2, sort_keys=True)`; non importa codice di
  produzione.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
intero, float al posto di intero, bytes al posto di stringhe, mapping con
chiavi non ammesse) sono rifiutati con `ValueError`.

### Limiti

Non esegue la suite, non scrive né muta alcun file e non legge il repository:
riproduce i soli predicati sui dati, al digest dichiarato. Non attesta che i
mutanti reali siano stati uccisi né che il controllo di base sia passato: le
uscite arrivano dal chiamante e i risultati sono diagnostici, senza credito di
qualifica. Le righe 154, 155 e 177 restano da portare. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'replacement_digest or archive_probe' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError`, 207 deselected | grezza `be1fcc3f3a4a7c297ea884a0c3240f7dc9fcc427e29cbe4dee16ca45945819df` |
| GREEN | uscita 0, 5 PASS, 207 deselected | grezza `1ddb8b6891abd41db8a6a1e38cff9503f098ded2f2d101e718820904b9380a8b`; modulo intero: 212 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 823 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano invariati.
  `validate_evidence_input_drift.py --root .`: PASS, 980 input, nessuna deriva.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 39 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`).
Iterazione 39, ciclo 0. Inventario residuo rimisurato e contratto prima del RED
sulla riga 177, l'ultima riga residua dichiarata dai limiti dell'iterazione 38:
la sonda RVW-03 di `c6/safety.py` (break-glass) sull'HEAD sottoposto ad audit.
Passaggio di mano ricontrollato prima dell'uso: HEAD `fd80efed`, worktree
pulito, inventario rieseguito e coincidente con quello ereditato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 198 righe dopo lo scarto delle righe `ops`; 184 presenti nella
posizione originale con digest coincidente; 14 assenti, nessun digest
difforme. Tredici assenze sono quelle già coperte dalle fonti alternative
dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella rimisurata alle
iterazioni 25–38.

### Sorgente

- `rvw03-audit-20261012/probe.py`, riga 177 dell'inventario, SHA-256
  `350797f5344adf50a23f61c93dc7cace9374a8c66283f9e6797c2571c15593ec`,
  48 righe, presente nella posizione originale, file regolare senza link,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0024-RCCAD/OCOR-DEV-REM-0024.json:611`.
- La sonda importa `ocor_runtime` e costruisce un registro di identità, un
  `BreakGlassController` e un `EmergencyStopController`, poi registra in un
  dizionario l'esito di ogni scenario (P1–P5, X1, X2) e stampa
  `json.dumps(results, indent=2, sort_keys=True)`. Restano fuori le
  semantiche di autorizzazione, che sono comportamento di produzione di
  `ocor_runtime` e non si riproducono qui: si portano solo la formattazione
  degli esiti, i predicati di appartenenza e il documento.

### Port

Solo logica pura: nessun processo, Git, Docker, filesystem, rete o tempo
reale; l'esecuzione degli scenari arriva come dato e le osservazioni come
valori del chiamante.

- `rvw03_outcome(error)`: `"AUTHORIZED"` se non c'è errore (`None`),
  altrimenti `"REFUSED:"` più il reason code ricevuto, la stessa espressione
  di `outcome`.
- `requester_parameter_present(names)`: vero se e solo se `"requester"` è fra
  i nomi ricevuti, come `"requester" in ctl.grant.__code__.co_varnames`.
- `renew_api_present(names)`: vero se un nome contiene `renew` o `extend`,
  come `any("renew" in n or "extend" in n for n in dir(ctl))`.
- `rvw03_ttl_outcome(constructed)`: `"CONSTRUCTED"` se la costruzione del
  grant di 16 minuti non solleva eccezioni, `"REFUSED:ValueError"` se le
  solleva, come il try/except del sorgente.
- `rvw03_document(results)`: il documento stampato, con le undici chiavi
  chiuse che la sonda imposta (sette esiti, tre bandiere e il risultato TTL):
  ogni esito è `AUTHORIZED` oppure `REFUSED:<reason code>`, le bandiere sono
  booleani veri e il TTL è uno dei due valori ammessi. È
  `json.dumps(results, indent=2, sort_keys=True)` più a capo finale.

Ogni funzione rifiuta con `ValueError` tipi sbagliati, booleani al posto di
interi o di stringhe, stringhe vuote dove la norma chiede un nome o un codice,
chiavi mancanti o in più e valori fuori dalla grammatica ammessa.

### Oracoli

Dal corpo del sorgente:

- `rvw03_outcome`: `None` dà `AUTHORIZED`; ogni codice non vuoto dà
  `REFUSED:` più il codice.
- `requester_parameter_present` e `renew_api_present`: confronto con le
  espressioni di appartenenza e di `any` trascritte dal sorgente su più
  elenchi di nomi.
- `rvw03_ttl_outcome`: tabella di verità con `True` e `False`.
- `rvw03_document`: uguaglianza con
  `json.dumps(results, indent=2, sort_keys=True) + "\n"`; l'inversione
  dell'ordine delle chiavi dà gli stessi byte perché la stampa è ordinata; una
  mappa vuota è rifiutata, perché la sonda imposta sempre le undici chiavi.
- Prova differenziale `test_rvw03_matches_the_source_expressions`: l'oracolo
  trascrive dal sorgente `outcome`, le due espressioni di appartenenza, il
  try/except del grant di 16 minuti e `json.dumps(..., indent=2,
  sort_keys=True)`; non importa codice di produzione.

Controprove: per ogni funzione, tipi sbagliati (`None`, bool al posto di
booleano o di intero, intero al posto di stringa, bytes al posto di stringhe,
liste o mappe al posto di stringhe) sono rifiutati con `ValueError`.

### Limiti

Non importa né esegue `ocor_runtime`, non costruisce il registro, i
controller o le richieste, e non attesta gli esiti reali degli scenari: le
osservazioni arrivano dal chiamante e i risultati sono diagnostici, senza
credito di qualifica. Non legge il repository né il record di 0024 che cita la
sonda. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'rvw03 or requester_parameter_present or renew_api_present' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 6 FAILED con `AttributeError`, 215 deselected | grezza `4559d0fc29c272e39aba53a35232003cf0140293bf029bb90ce15b6615066a3c` |
| GREEN | uscita 0, 6 PASS, 215 deselected | grezza `c7c85a3c74f31beb256b58345a8242f985bf00b9fb891b22392366a9f0274eb8`; modulo intero: 221 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`: 832 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
  `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED; i due file di piano invariati.
  `validate_evidence_input_drift.py --root .`: PASS, nessun finding.
- Guard dell'aggregato: `test_kind_teardown_observation.py`, 74 PASS e 558 sottocasi.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 40 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4.
Iterazione 40, ciclo 0. Inventario residuo: le righe 154–155 e 177, portate alle
iterazioni 38–39, erano le ultime righe dichiarate da portare; la rimisura non ne
trova altre. Il lavoro passa alla chiusura dell'unità: `PRE-CAMPAIGN-GATE`
sull'HEAD `949763d0`.
Passaggio di mano ricontrollato prima dell'uso: HEAD `949763d0`, worktree pulito,
suite degli strumenti di evidenza 832 PASS, zero skip, prima delle modifiche.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 198 righe dopo lo scarto delle righe `ops`; 184 presenti nella posizione
originale con digest coincidente; 14 assenti, nessun digest difforme. Tredici
assenze sono quelle già coperte dalle fonti alternative dichiarate
all'iterazione 10; la quattordicesima è la riga 133 `rem-0019-r1m/check_evidence.py`,
non elencata là, della cui assenza do atto senza attribuirle una copia. Le
iterazioni 37–39 hanno portato le ultime righe dichiarate residue (153, 154–155,
177): nessuna riga resta da portare.

### PRE-CAMPAIGN-GATE

Passi dei workflow obbligatori che non eseguono la suite runtime, eseguiti in
locale sull'HEAD `949763d0` con l'ambiente del lock (Python 3.12.11,
`ruff 0.13.1`):

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 832 PASS, zero skip |
| `ruff check .` | PASS |
| `mypy` (configurazione del repository, strict) | dopo la correzione PASS su 167 file; prima 46 errori nel solo blocco copiato |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni), file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 980 input, 75 task, nessuna deriva |
| guard dell'aggregato `validation-closure` (sette moduli) | 659 PASS, 558 sottocasi, 2 skip condizionali: `TEST-INFRA-004` richiede Node 20.20.2 e `tsc`; in questa shell mancano e il Node di sistema è 22.24.0, non la versione del lock. I due casi sono `NOT_EXECUTED` in locale, con il motivo, non superati |
| scanner di supply chain del workflow `ocor-supply-chain` (versione 1.1.0, stesso ambiente) | inizialmente FAIL: `DYNAMIC_CODE_EXECUTION`, gravità HIGH, `scripts/evidence_tools/guard_equivalence.py:65` (la sola `exec` del frammento storico). Dopo la correzione PASS, zero finding bloccanti, tre finding sospesi del registro autorizzato `REM0034-140`, `-141`, `-175` |

### Correzione: copia statica delle prove storiche

Lo scanner statico rifiuta ogni chiamata `exec`/`eval`. Lo strumento
`guard_equivalence.py` eseguiva i due intervalli verificati del guard storico
(righe 559–810 e 896–940) con `exec(compile(...))`. La correzione elimina
l'esecuzione di codice letto dai dati: i due intervalli sono copiati alla lettera
nel modulo e, prima dell'uso, lo strumento verifica lo SHA-256 del blob fissato e
che l'albero sintattico di ogni definizione copiata coincida con quello del blob.
Nient'altro viene eseguito. Due nomi locali al livello del modulo riproducono i
globali con cui il modulo storico veniva eseguito: `subprocess = ProofGit`, che
limita le chiamate `git show`, e la redirezione di `__file__` alla radice del
worktree storico, fatta da `pinned_proofs` dopo la verifica.

L'esecuzione precedente tagliava le righe in base zero (560–810): la copia
include ora anche la riga 559 (`SCOPE_STEP`), costante non usata dalle due prove.
Il digest dell'uscita fissato dal test è invariato, quindi il confronto storico
non cambia.

- RED: `test_guard_equivalence_never_executes_code_read_at_runtime` nel modulo di
  test, che pretende zero chiamate `eval`/`exec` nello strumento; fingerprint
  `AssertionError: ['exec']`, log
  `~/.ocor-codex/rem-0075/iteration40/red.log`, SHA-256
  `e7fac8225b5b5239ac204dbb30ea1dc6904c3ff788df9b7b559f2c6268e0935a`.
- GREEN: lo stesso test più `test_guard_equality_and_divergence` (digest
  dell'uscita `ea005446…` invariato) 2 PASS, log
  `~/.ocor-codex/rem-0075/iteration40/green.log`, SHA-256
  `d5371dd3e825f4ad253c2525163c118eabe310a967d3126b8e38ff65e0a5790b`;
  modulo `test_rem0075_ast_compare.py`: 60 PASS; suite intera degli strumenti di
  evidenza: 833 PASS, zero skip.

### Tipizzazione

Le definizioni copiate sono codice di test storico non tipizzato. Annotarle
cambierebbe l'albero sintattico e romperebbe la prova di identità con il blob
fissato. Il modulo è quindi escluso dal gate `mypy` strict con una voce motivata
in `pyproject.toml`, lo stesso meccanismo delle due esclusioni già presenti
(`scripts/preflight_environment.py`, `scripts/build_ocor_development_plan.py`).
`mypy` sull'intero repository passa; `ruff` e la policy dei linguaggi passano.

### Limiti

Lo strumento resta diagnostico: la copia prova che il confronto storico è
riprodotto al digest dichiarato, non qualifica alcun requisito. Rollback per
revert del passo.

## REM-0075, iterazione 41 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4.
Iterazione 41, ciclo 0. Chiusura dei finding della revisione preventiva
`OCOR-DEV-REM-0075-d3c9905d2023-pre` (head revisionato `d3c9905d`, esito
`BLOCKING_FINDINGS`: 4 bloccanti, 0 consultivi). Revisore: OpenCode con
`opencode-go/deepseek-v4.1-flash#max` (DeepSeek). SHA-256 del file di esito:
`f1ab32f14161abebef0cfd9fa7eb0c8b162280d77ef36b9de97330485b88d856`.
Il testo dei finding non si copia nel repository.

### Disposition dei finding bloccanti

| Finding | Classe | Disposition in `047c6d4a` |
| --- | --- | --- |
| P1 | Gate mypy | Corretto. L'esclusione aggiunta in `pyproject.toml` per `scripts/evidence_tools/guard_equivalence.py` è tolta: il file di configurazione torna identico alla base `018c04106c8b`. Il modulo resta nel gate; le 34 righe che mypy segnalava nel blocco storico copiato ricevono commenti `# type: ignore[codice]` puntuali. Un commento non entra nell'albero sintattico, quindi la prova di identità con il blob fissato resta invariata e superata (`pinned_proofs`, test `test_guard_equality_and_divergence`). `mypy` strict: PASS su 168 file |
| P2 | Riqualifiche, deriva degli input | Corretto come conseguenza di P1. Con `pyproject.toml` identico alla base, i record correnti di `OCOR-DEV-0004` e `OCOR-DEV-0049` tornano allineati: `validate_evidence_input_drift.py --root .` sull'head `047c6d4a` dà PASS, 980 input, 75 task, nessuna deriva. Nessun record di riqualifica aggiunto |
| P3 | Redazione della home | Corretto. Alla riga 1671 il percorso dello script è scritto con il prefisso della home sostituito da `~`; la sostituzione è registrata nella tabella delle redazioni qui sotto (file, posizione, classe `home`) e nessun altro percorso della home resta nel record |

### Redazioni della home

| File | Posizione | Classe | Esito |
| --- | --- | --- | --- |
| `reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md` | riga 1671 | `home` | prefisso della home sostituito con `~` (U+007E) |
| `reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md` | riga 4476, disposition P3 | `home` | prefisso della home sostituito con `~` (U+007E) |
| P4 | Robustezza degli input | Corretto in `scripts/evidence_tools/supply_chain.py`: lettura `.py` con UTF-8 rigido tradotta in finding tipizzato `PYTHON_ENCODING_ERROR` (e `FILE_UNREADABLE` per gli errori di sistema); le tabelle `package` del lock sono validate da `packages_of`, con finding `LOCK_MALFORMED` per una forma errata; `main` legge la configurazione con `required` e traduce le eccezioni residue in un esito JSON `ERROR` con codice 2, senza traceback. Sette test negativi nuovi: non UTF-8, tre forme errate di `package`, tre variabili d'ambiente mancanti |

### RED e GREEN delle prove nuove

Comando: `ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_supply_chain.py`.

| Passo | Esito |
| --- | --- |
| RED (codice al head `d3c9905d`) | 7 FAILED: `UnicodeDecodeError` non gestita, `LOCK_UNREADABLE` al posto della forma errata, `KeyError` per la variabile mancante |
| GREEN (codice di `047c6d4a`) | 26 PASS; modulo intero, zero skip |

La suite degli strumenti di evidenza è 840 PASS, zero skip (era 833: sette
casi nuovi).

### Gate sull'head finale

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza | 840 PASS, zero skip |
| `ruff 0.13.1` | PASS |
| `mypy` strict (configurazione del repository) | PASS, 168 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 980 input, 75 task, nessuna deriva |
| guard dell'aggregato `validation-closure` (otto moduli) | 662 PASS, 605 sottocasi, 2 skip condizionali: `TEST-INFRA-004` richiede Node 20.20.2 e `tsc`, assenti in questa shell (Node di sistema 22.24.0). `NOT_EXECUTED` in locale, non superati |
| scanner di supply chain del workflow `ocor-supply-chain` (versione 1.1.0) | PASS, zero finding bloccanti, tre finding sospesi del registro autorizzato `REM0034-140`, `-141`, `-175` |

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

### Campagna qualificante sull'head finale

Comando dalla radice del worktree, con l'ambiente del lock e i link degli
strumenti del lock:

`ocor-runtime/.venv/bin/python scripts/run_local_lane_campaign.py --execute ~/.ocor-codex/rem-0075/campaign-iter41-full --expected-head 0fef0fea6139c9c2418163510875d0195a37eee6 --tool-bin ~/.ocor-codex/impl-env/rem-0063/bin --tool-bin ~/.ocor-codex/c5resume/toolchain/node-v20.20.2-linux-x64/bin`

Prima dell'avvio, letto in sola lettura il budget anonimo di Docker Hub:
`ratelimit-remaining: 100;w=3600` (soglia 95 per la campagna completa,
PULL-BUDGET-CORSIE-SOGLIE). Il primo avvio, sulla stessa head, si è fermato
subito con `No such file or directory: .ocor/tools`: la directory dei link
degli strumenti condivisa dal checkout principale mancava nel worktree.
Copiata dal checkout principale (181 MiB, fuori dal repository), la campagna
è ripartita. Il primo avvio non ha eseguito test né consumato pull.

| Campo | Valore |
| --- | --- |
| Esito | PASS, qualificante (`qualifying_scope` vero) |
| Identificativo campagna | `0fef0fea6139-1797514399` |
| Head | `0fef0fea6139c9c2418163510875d0195a37eee6` |
| Corsie ammesse ed eseguite | FOUR_LANE, 4 (`MemAvailable` 57.366.152 KiB, soglia 25.681,2 MiB) |
| Casi raccolti ed eseguiti | 60.189 = 60.189, unione esatta; nessun caso mancante, duplicato o in più |
| Esiti | 0 failed, 0 error, 0 skipped |
| Durata complessiva | 3000,744 s (tetto 5400 s; notifica 3600 s non superata) |
| Corsie (casi) | 1271, 22174, 20935, 15809; partizione `217c2d070f8832bba12e92539623516e1e9a2da8133846792d58a75db3f0d245` |
| Supervisione | nessun riavvio o arresto; returncode 0 per tutte le corsie; nessun po_decision_required |
| Teardown | PASS per le quattro corsie, sandbox trovati e rimossi |
| Residuo sull'host | zero container, zero volumi, zero reti, immagine radice assente |
| Alimentazione | MAINS all'inizio e alla fine (host Lenovo Legion Pro 5 16IAX10H, 24 thread, 61 GiB) |
| SHA-256 di `campaign_result.json` e del log | `3e53199f790d6b2fa354568bbeb4e124664c747ec7bc253982769149f6d5b53f` |

## REM-0075, iterazione 42 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4.
Iterazione 42, ciclo 0. Passaggio di mano ricontrollato prima dell'uso: HEAD
`089c18d4`, worktree pulito e allineato al remoto. Il port è concluso
all'iterazione 40 e la campagna qualificante a quattro corsie
`0fef0fea6139-1797514399` è PASS (iterazione 41). L'unità non è ancora pronta
per la verifica: manca il record di assurance e, per il suo autocontrollo,
serve prima l'inventario dei percorsi.

### Inventario dei percorsi per l'autocontrollo

Regola: `SELF-CHECK-PATH-INVENTORY (2026-11-09)`, punto 1. Comando eseguito
dalla radice del worktree all'HEAD, senza importare né eseguire i moduli:

`ocor-runtime/.venv/bin/python reports/tests/rem0075_self_check_inventory.py --json`

Lo script analizza con `ast` tutti i 22 moduli di `scripts/evidence_tools/` e
tutti i 25 moduli `reports/tests/test_rem0075_*.py`, segue le chiamate locali
fino ai punti che leggono dati esterni (file, JSON, processi, elenco di
cartelle, standard input, argomenti) e associa a ogni percorso i test che ne
nominano la funzione, per sottostringa del nome. Il deposito deriva dallo
script usato all'iterazione 42
(`~/.ocor-codex/rem-0075/iteration42/inventory.py`, SHA-256
`89250c1f62c11b65cb35838a26a61c0a411387d78da2498c36a60b99a99e4c7b`); il file
depositato ha SHA-256
`9938874f06c050d5512be77c05ddcfd9047c7bd0849d0816e468679109695b7b` perché
sono cambiati solo la formattazione `ruff` e le annotazioni di tipo richieste da
`mypy`, come mostra l'uscita JSON identica byte per byte prima e dopo
(`d24059f6…`); nessuna redazione (`DEPOSITI-REDATTI (2026-12-17)`).

| Misura | Valore |
| --- | ---: |
| Moduli di strumenti analizzati | 22 |
| Moduli di test analizzati | 22 |
| Funzioni analizzate | 661 |
| Percorsi che ricevono dati esterni | 135 |
| Percorsi senza un test che ne nomini la funzione | 52 |
| File | 23 |
| JSON | 53 |
| Processi | 63 |
| Elenco di cartelle | 20 |
| Argomenti della riga di comando | 2 |
| Standard input | 1 |

Uscita JSON: SHA-256
`d24059f67cdefe6f69192778a1011173a2ef2897d5246d4d22de09a76e8979f0`,
riproducibile con lo stesso comando allo stesso HEAD.
Percorsi per modulo: `ast_compare.py` 9, `build_0061.py` 9,
`check_evidence.py` 29, `guard_equivalence.py` 14,
`register_control_plane.py` 4, `registration.py` 5, `rem0017.py` 2,
`rem0019.py` 25, `rem0054.py` 2, `rem0060.py` 5, `rem0062.py` 1,
`rem0063.py` 2, `rem0064.py` 2, `rem0068.py` 1, `rem0070.py` 1,
`repair7.py` 3, `supply_chain.py` 5. I moduli assenti dall'elenco
(`rem0046.py`, `rem0053.py`, `rem0056.py`, `rem0059.py`, `rem0071.py`) non
raggiungono alcuna fonte esterna.

### Limiti

L'inventario è un'informazione: non è la tabella dell'autocontrollo e non dà
credito. La classificazione di ogni percorso (decodifica rigida, tipi prima
delle conversioni, numeri finiti, processi e risorse, record normativi, testo
di forma fissata, risposte dei port), con l'esito e il test che lo prova, è il
passo successivo, prima della richiesta di verifica. I 52 percorsi senza un
test che ne nomini la funzione vanno risolti caso per caso: un test indiretto
del chiamante, un test nuovo, oppure il motivo verificabile per cui il
controllo non si applica.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim
invariati.

## REM-0075, iterazione 43 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 43, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `f95feeb1`, worktree pulito e allineato al remoto, suite degli
strumenti di evidenza 840 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier. Le righe
185-188 lo sono (185 dal builder di 0061, 186-188 dalle proiezioni di REM-0019);
la riga 189 non compare in nessuna sezione successiva all'iterazione 10, con
sorgente presente e digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–42.

### Sorgente

- `rem-0049-tools/build_evidence.py`, riga 189 dell'inventario, SHA-256
  `01f646046f909ec1d44107cc30e281356b5feb9649427f8178e563542aea2654`,
  610 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:111560`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Funzioni pure aggiunte a `scripts/evidence_tools/build_0061.py`, nella sezione
`REM-0049 producer profile (inventory row 189)`. Nessuna legge il filesystem,
avvia processi o muta i propri argomenti.

- `rem0049_junit_cases(xml_text)`: una tupla `(classname, name, outcome)` per
  ogni `testcase`, nell'ordine del documento. `outcome` è `PASS`, `FAIL` per
  `failure` o `error` e `SKIPPED` per `skipped`; come nel sorgente, con più figli
  vince l'ultimo nell'ordine. Gli attributi mancanti valgono `""`, come
  `case.get(nome, "")`. Un XML malformato dà `ValueError`.
- `rem0049_counts(cases)`: il `Counter` del sorgente sul terzo campo, con
  `passed`, `failed`, `skipped` e `not_executed` fissato a 0; un esito non
  previsto non è contato.
- `rem0049_node_id(classname, name)`: `ocor-runtime/` più `classname` con i
  punti sostituiti da barre, `.py::` e `name`.
- `rem0049_base_name(name)`: `re.sub(r"\[.*", "", name)`.
- `rem0049_excerpt(text)`: le righe che iniziano con `FAILED ` o `ERROR ` o che
  corrispondono a `^=*\s*\d+ (failed|passed|error)`, unite con a capo finale e
  codificate in UTF-8.
- `rem0049_manifest_prepend(manifest, new_name, task_id, data, raw)`: una copia
  del manifest con davanti le due voci del record e del suo raw, con
  `sha256` dei byte e `task_id` e `task_id-RAW`. Il manifest ricevuto non
  cambia; un percorso già elencato o una voce senza `path` danno `ValueError`.

Ogni funzione rifiuta con `ValueError` tipi sbagliati (booleani al posto di
interi o stringhe, bytes al posto di testo, contenitori sbagliati).

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0049_junit_cases_matches_the_source_loop`: trascrive il ciclo del
  sorgente e lo confronta sul prodotto di tre `classname`, tre `name` e sette
  combinazioni di figli (compresi `failure` più `skipped` nei due ordini), più
  un caso senza attributi e un documento con più casi.
- `test_rem0049_counts_matches_the_source_counter`: confronto con
  `collections.Counter` sugli stessi esiti, compresi uno sconosciuto e la lista
  vuota.
- `test_rem0049_case_identity_matches_the_source`: confronto con le espressioni
  del sorgente per 12 coppie e 5 nomi, compresi parametri multipli e un nome
  con a capo.
- `test_rem0049_excerpt_matches_the_source_regex`: confronto con la stessa
  espressione regolare su sette testi, compresi vuoto, righe `FAILED`/`ERROR`,
  riepiloghi con `=` e senza, e una riga senza a capo finale.
- `test_rem0049_manifest_prepend_prepends_a_copy`: valore atteso esplicito,
  immutabilità dell'argomento e sette manifest non validi o già elencati.

Controprove: per ogni funzione, tipi sbagliati e valori fuori forma sono
rifiutati con `ValueError`.

### Limiti

Le funzioni riproducono soltanto i predicati e le trasformazioni sui dati. Non
eseguono la campagna, non leggono Git né il repository, non caricano
credenziali e non scrivono record o manifest: l'evidenza resta quella del
sorgente, al digest dichiarato. I risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0049 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit `f95feeb1`) | uscita 1, 5 FAILED con `AttributeError`, 52 deselected | grezza `974d10236f008fc64d2acaedb9ef2614a15a5dd33fd81f931ef0dac7993df596` |
| GREEN | uscita 0, 5 PASS, 52 deselected | grezza `8692b33696646b7cb95bacacedf62d30da69176012ff1cd7636cc75a37cae068`; modulo intero: 57 PASS, zero skip |

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 845 PASS, zero skip (erano 840: cinque casi nuovi) |
| `ruff 0.13.1` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 168 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 980 input, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa.
Nessun credito alla campagna successiva; sigilli, stato probatorio e claim
invariati.

## REM-0075, iterazione 44 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 44, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `5b6cba44`, worktree pulito e allineato al remoto, suite degli
strumenti di evidenza 845 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier dopo la 189,
con sorgente presente e digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–43.

### Sorgente

- `rem-0051-tools/build_evidence.py`, riga 190 dell'inventario (la successiva
  alla 189 di `rem-0049-tools/build_evidence.py`), SHA-256
  `f7f3750de95a2bd5fd944bb5bf9b07565c19dcc6204cef217a941aef6d5a447a`,
  675 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:112200`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Funzioni pure aggiunte a `scripts/evidence_tools/build_0061.py`, nella sezione
`REM-0051 producer profile (inventory row 190)`. Nessuna legge il filesystem,
avvia processi o muta i propri argomenti.

- `rem0051_node_id(classname, name)`: l'identità del caso con il prefisso
  `ocor-runtime` inserito solo se il primo segmento non è già `ocor-runtime`,
  poi la testa fino al primo segmento che inizia con `test_` e i segmenti
  restanti uniti con `::` prima del nome.
- `rem0051_report_node(classname, name)`: la stessa espressione senza
  l'inserimento del prefisso, come la funzione `report_node` del sorgente.
- `rem0051_module_cases(cases, module)`: i casi il cui `classname`, diviso sui
  punti, contiene il modulo dato, ciascuno con la propria identità.
- `rem0051_result_for(cases)`: i conteggi e `PASS` solo con zero falliti, zero
  saltati e almeno un passato, altrimenti `FAIL`.
- `rem0051_redact(data, secrets)`: la redazione del sorgente, con la mappa dei
  segreti come argomento invece dello stato globale. Sostituisce ogni valore con
  `<redacted:NOME>`, poi le assegnazioni `OCOR_LOCAL_*`/`OCOR_SPIRE_JOIN_*` e le
  password dei DSN PostgreSQL, e restituisce i byte UTF-8 insieme ai conteggi
  registrati, nell'ordine di prima occorrenza.
- `rem0051_manifest_prepend(original, new_name, task_id, data, raw)`: il testo
  del manifest con davanti le due voci del record e del suo raw, con `sha256`
  dei byte e `task_id`/`task_id-RAW`. L'ordine delle chiavi del sorgente si
  conserva quando il testo originale non era già ordinato, come il calcolo
  `sort` del sorgente.

Le trasformazioni ripetute identiche alla riga 189 (`junit_cases`, `counts`,
`base_name`) non si duplicano: restano le funzioni `rem0049_*`, provate contro
la trascrizione del corpo del sorgente 0051 da un test differenziale.

Ogni funzione rifiuta con `ValueError` tipi sbagliati (booleani al posto di
interi o stringhe, bytes al posto di testo, contenitori sbagliati) e, come nel
sorgente, un `classname` senza alcun segmento `test_` (il sorgente solleva
`StopIteration`), un JSON di manifest illeggibile o privo di `artifacts`, un
percorso già elencato, e un raw non decodificabile come UTF-8 stretto.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0051_node_id_matches_the_source`: confronto con l'espressione del
  sorgente per 5 `classname` e 4 nomi, compreso un `classname` che inizia già
  con `ocor-runtime`; casi negativi per 5 tipi sbagliati e per i due
  `classname` senza segmento `test_`.
- `test_rem0051_report_node_matches_the_source`: lo stesso confronto per la
  variante senza prefisso.
- `test_rem0051_module_cases_matches_the_source`: confronto con la comprensione
  del sorgente su 4 casi e 4 moduli, compreso un modulo che è solo prefisso di
  un altro; lista vuota e casi malformati.
- `test_rem0051_result_for_matches_the_source`: confronto con il `Counter` del
  sorgente su 7 esiti, compresi la lista vuota e un esito sconosciuto.
- `test_rem0051_redact_matches_the_source`: confronto con la trascrizione della
  redazione su 7 testi, compresi vuoto, credenziale ripetuta, DSN, assegnazione
  corta non redatta, accenti e nome segreto ripetuto da due chiavi; prova che la
  mappa dei segreti non cambia; tipo sbagliato di dati e di mappa, valore vuoto
  e UTF-8 invalido.
- `test_rem0051_manifest_prepend_preserves_the_key_order`: confronto con il
  blocco del sorgente su un manifest non ordinato e uno ordinato, con l'ordine
  delle chiavi conservato nel primo caso; manifest non validi, record già
  elencato e argomenti sbagliati.
- `test_rem0051_shared_variants_match_the_row_189_profiles`: le tre
  trasformazioni ripetute, confrontate con la trascrizione del corpo 0051.

### Limiti

Le funzioni riproducono soltanto i predicati e le trasformazioni sui dati. Non
eseguono la campagna, non leggono Git né il repository, non caricano
credenziali e non scrivono record o manifest: l'evidenza resta quella del
sorgente, al digest dichiarato. I risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0051 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit `5b6cba44`) | uscita 1, 6 FAILED con `AttributeError`, 1 passed, 57 deselected | grezza `f537db1ed0d2f22ddc58b129745dda8fb2be91ca3c7e7dad46afc0de6abe420b` |
| GREEN | uscita 0, 7 PASS, 57 deselected | grezza `2d157fac3e5eaf5f695514a5f5b74b19f40c8f358f2b4ef3d8bc41001319bc18`; modulo intero: 64 PASS, zero skip |

Il caso differenziale delle varianti condivise passa già al commit di partenza,
perché non usa funzioni nuove: è una prova di equivalenza, non un RED.

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 852 PASS, zero skip (erano 845: sette casi nuovi) |
| `ruff 0.13.1` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 168 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa.
Nessun credito alla campagna successiva; sigilli, stato probatorio e claim
invariati.

## REM-0075, iterazione 45 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 45, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `412ec3b4`, worktree pulito e allineato al remoto, modulo degli
strumenti di evidenza 64 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier dopo la 190,
con sorgente presente e digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–44.

### Sorgente

- `rem-0051-r2-tools/build_evidence.py`, riga 191 dell'inventario (la successiva
  alla 190 di `rem-0051-tools/build_evidence.py`), SHA-256
  `8a0d7e684a76600c6157a15126ea3549d4761fbf7ce8e1dc2b728168fb07b782`,
  764 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:112734`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Funzioni pure aggiunte a `scripts/evidence_tools/build_0061.py`, nella sezione
`REM-0051 repair-2 producer profile (inventory row 191)`. Nessuna legge il
filesystem, avvia processi o muta i propri argomenti.

- `rem0051r2_power_summary(lines)`: il flag di alimentazione a rete e il
  riepilogo delle letture di `power.log`. Il flag è vero solo se ogni riga non
  vuota contiene ` ac=1 `, come la ricerca testuale del sorgente. Il riepilogo
  conta letture, letture a rete e a batteria, gli intervalli di batteria
  consecutivi (prima e ultima lettura, capacità iniziale e finale) e la
  capacità della prima e dell'ultima lettura.
- `rem0051r2_mem_observation(lines, log_sha256)`: l'osservazione della memoria
  dai campioni di `/proc/meminfo`. Riporta intervallo di 5 s, numero di
  campioni, `MemTotal` del primo campione in KiB, `MemAvailable` iniziale e
  minimo in MiB arrotondati a un decimale, l'occupazione di picco come
  differenza fra iniziale e minimo, la guardia di 3000 MiB, se è rispettata e
  il digest del log grezzo.
- `rem0051r2_typed_status(log_text)`: gli stati dei servizi di un log di
  verifica tipizzato, letti come JSON. Richiede `status` uguale a `PASS`, una
  lista `services` di oggetti con `service` e `status` stringa, e restituisce la
  mappa servizio → stato; un servizio ripetuto conserva l'ultimo stato, come il
  dizionario del sorgente.

Le trasformazioni ripetute identiche alle righe 189 e 190 (`junit_cases`,
`counts`, `base_name`, `node_id`, `report_node`, `module_cases`, `result_for`,
`redact`, `manifest_prepend`) non si duplicano: restano le funzioni `rem0049_*` e
`rem0051_*`, provate contro la trascrizione del corpo del sorgente 191 da test
differenziali.

Esclusa e lasciata nel record del sorgente `nodes_result`, che mappa le liste di
nodi dell'unità sulle tre esecuzioni della campagna e dipende dal numero di run.
Esclusi anche la costruzione dei record (`record_base`, `inputs_for`), già
coperta dal profilo di `rem0019.py` per le parti pure, e la riga JSONL dei raw,
già realizzata da `raw_entry` e `redact` di `rem0019.py`.

Ogni funzione rifiuta con `ValueError` tipi sbagliati (booleani al posto di
interi, bytes al posto di testo, contenitori sbagliati), righe di potenza o di
memoria malformate, una lista vuota di letture (il sorgente solleva
`IndexError`), un digest che non è 64 cifre esadecimali minuscole e un log
tipizzato non JSON, senza `status` `PASS` o con voci malformate.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0051r2_power_summary_matches_the_source`: confronto con la
  trascrizione del sorgente su 6 documenti, compresi un solo campione, intervalli
  di batteria multipli, un intervallo aperto alla fine, righe vuote o di soli
  spazi e righe con campi extra; casi negativi per 6 tipi o righe malformate.
- `test_rem0051r2_mem_observation_matches_the_source`: confronto su 5 documenti,
  compresi campioni con campi extra, il limite della guardia a 3072000 KiB
  esatto e superato; casi negativi per righe malformate o non numeriche e per
  6 digest non validi.
- `test_rem0051r2_typed_status_matches_the_source`: confronto su 3 documenti,
  compresi nessun servizio e un servizio ripetuto; casi negativi per testo non
  JSON, non oggetto, stato diverso da `PASS`, lista assente e voci malformate o
  non stringa.

### Limiti

Le funzioni riproducono soltanto le proiezioni sui dati. Non eseguono la
campagna, non leggono Git né il repository, non caricano credenziali e non
scrivono record o manifest: l'evidenza resta quella del sorgente, al digest
dichiarato. I risultati sono diagnostici, senza credito di qualifica. Rollback
per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0051r2 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit `412ec3b4`) | uscita 1, 3 FAILED con `AttributeError`, 64 deselected | grezza `137ce39d880369e64c015cd0a2534a80a0f95260bb05a0e5f5a2b03014221b75` |
| GREEN | uscita 0, 3 PASS, 64 deselected | grezza `4f0c0d124ddd3167b33e5eb60f9a2382a99b953c190f2c54842cbe59f598f423`; modulo intero: 67 PASS, zero skip |

Due difetti del test stesso sono stati corretti prima del GREEN definitivo (una
lettura di `mains` su un documento misto e le righe di memoria passate già
divise); il RED sopra è quello rieseguito con il codice di test finale.

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 855 PASS, zero skip (erano 852: tre casi nuovi) |
| `ruff 0.13.1` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 46 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 46, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `62d4a41e`, worktree pulito e allineato al remoto, modulo
`test_rem0075_build_0061.py` 67 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga
`produce` non coperta da una sezione di port del dossier, cioè la riga 190
`rem-0051-r1-tools/build_evidence.py`, con sorgente presente e digest
coincidente. Le righe 191 e 192 sono coperte dalle iterazioni 44 e 45. La
numerazione «riga 190» usata dall'iterazione 44 per `rem-0051-tools` non
corrisponde alla posizione di quella riga nella tabella (192): è un errore di
numerazione del dossier, registrato qui senza effetto sul port.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–45.

### Sorgente

- `rem-0051-r1-tools/build_evidence.py`, riga 190 dell'inventario, SHA-256
  `0fedf2836c228db987eb3a90a1c6dca2653f97706819802fa1cd0c5cc8a1c82f`,
  659 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:112630`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Confronto dei corpi delle funzioni del sorgente con quelli già portati dalle
righe 189, 191 e 192: sono identici `base_name`, `counts`, `junit_cases`,
`manifest_prepend`, `node_id`, `report_node`, `redact`, `result_for`, `sha` e
`typed_status` (portata dalla riga 191 come `rem0051r2_typed_status`, stesso
corpo); restano esclusi `add_raw`, `record_base`, `inputs_for` e
`nodes_result`, come nelle righe 191 e 192. L'unica differenza è in
`module_cases`: la riga 192 seleziona con `classname.endswith(module)`, le
righe 190 e 191 con `module in classname.split(".")`. La funzione condivisa
`rem0051_module_cases` seguiva la seconda forma pur essendo nella sezione della
riga 192: è un difetto di classe, non un caso isolato, e si corregge qui.

- `rem0051_module_cases` (riga 192): forma a suffisso, `classname.endswith(module)`.
- `rem0051r1_module_cases` (righe 190 e 191): forma a parte intera,
  `module in classname.split(".")`.
- Le due condividono `_rem0051_select_module`, con la validazione dei tipi già
  esistente: nessun argomento mutato, nessun accesso al filesystem.
- Nessun'altra funzione nuova: la riga 190 non aggiunge trasformazioni oltre
  quelle già portate. `typed_status` differisce dal proprio contesto solo per
  gli ingressi (il log tipizzato) e resta la funzione della riga 191, provata
  contro il corpo identico.

### Oracoli

Dal corpo dei sorgenti, senza importare codice di produzione:

- `test_rem0051_module_cases_matches_the_source`: trascrizione corretta al
  corpo della riga 192 (`endswith`), con i casi che distinguono le due forme
  (`x.mytest_a.C` con modulo `test_a`, `x.test_a.mytest_b` con `test_b`) e i
  negativi su casi e modulo di tipo sbagliato.
- `test_rem0051r1_module_cases_matches_the_source`: trascrizione del corpo
  della riga 190, con gli stessi casi e gli stessi negativi.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k module_cases --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (forma della riga 192 non ancora corretta e `rem0051r1_module_cases` assente, codice al commit `62d4a41e`) | uscita 1, 2 FAILED (`AssertionError` e `AttributeError`), 66 deselected | grezza `9bba1cd918babf63e0f62bc112ba68e0b508326a82101ab9578f4a07992af92f` |
| GREEN | uscita 0, 2 PASS, 66 deselected | grezza `8596aa08bcbc2d2a524c640d2e609f1938cd69bc6c953191ece248edd1a4c6fc`; modulo intero: 68 PASS, zero skip |

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 856 PASS, zero skip (erano 855: un caso nuovo) |
| `ruff check` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 47 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 47, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `84f67d59`, worktree pulito e allineato al remoto, modulo
`test_rem0075_build_0061.py` 68 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier dopo la 190,
con sorgente presente e digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–46.

### Sorgente

- `rem-0052-tools/build_evidence.py`, riga 193 dell'inventario, SHA-256
  `6b9385384dc284099fa7a72d15e1f6b5de18bccce17b20e3655ecc74a247d04d`,
  724 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:113100`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Confronto dei corpi delle funzioni del sorgente con quelli già portati dalle
righe 189–192: sono identici `base_name`, `counts`, `junit_cases`,
`manifest_prepend`, `module_cases` (forma a parte intera, come
`rem0051r1_module_cases`), `node_id`, `redact`, `report_node`, `result_for`,
`sha` e `typed_status` (come `rem0051r2_typed_status`). Restano esclusi
`add_raw`, `record_base`, `inputs_for`, `nodes_result` (dipende dalle tre
esecuzioni della campagna, come nelle righe 191 e 192), `previous_of` e
`why` (assemblaggio del record), oltre all'orchestrazione.

- `rem0052_listed_for(path, listed)`: la proiezione delle voci dei test
  elencati che il cui campo `path`, separato da virgole, nomina il percorso
  dato, con gli spazi rimossi da ogni parte. Conserva l'ordine del sorgente,
  restituisce copie delle voci e non muta gli argomenti.
- Nessun'altra funzione nuova: le trasformazioni ripetute restano quelle già
  portate e si provano contro la trascrizione del corpo del sorgente 193 da
  test differenziali.

Ogni funzione rifiuta con `ValueError` un percorso vuoto o non stringa, una
lista di voci non valida e una voce senza `path` stringa non vuota.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0052_listed_for_matches_the_source`: confronto con la trascrizione
  del sorgente su sei percorsi, compresi un percorso presente in due voci, una
  voce con più percorsi separati da virgola e una con una parte vuota; prova
  che la lista d'ingresso non cambia; casi negativi per percorso e lista di
  tipo sbagliato e per voci senza percorso valido.
- `test_rem0052_shared_variants_match_the_earlier_profiles`: confronto delle
  varianti condivise (`junit_cases`, `counts`, `base_name`, `node_id`,
  `report_node`, `module_cases`, `result_for`, `redact`, `manifest_prepend`,
  `typed_status`) con le trascrizioni dei corpi delle righe 189–191.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0052 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (`rem0052_listed_for` assente, codice al commit `84f67d59`) | uscita 1, 1 FAILED (`AttributeError`), 1 passed, 68 deselected | grezza `c4577ec6939202ba6705a38f0837d4410d2a403991dacce0d2fe321c614592ae` |
| GREEN | uscita 0, 2 PASS, 68 deselected | grezza `5a69b65f3a249efc69c0741ae694a5dc3aaaeab446217c7ca60629a2f8c6eca6`; modulo intero: 70 PASS, zero skip |

Le asserzioni del RED sono quelle finali; dopo il RED sono state aggiunte solo
annotazioni di tipo richieste da mypy, senza cambiare casi o asserzioni.

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 858 PASS, zero skip (erano 856: due casi nuovi) |
| `ruff check` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, 980 input, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 48 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 48, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `9e292c0d`, worktree pulito e allineato al remoto, modulo
`test_rem0075_build_0061.py` 70 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier dopo la 193,
con sorgente presente e digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–47.

### Sorgente

- `rem-0053-tools/build_evidence.py`, riga 194 dell'inventario, SHA-256
  `1542cea52cbb948c49b978b742d27e15689573b73add93ec115c688acabdf7d9`,
  721 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:113860`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Confronto dei corpi delle funzioni del sorgente con quelli già portati dalle
righe 189–193, con l'albero sintattico normalizzato per le funzioni omonime e
lettura dei blocchi scritti in linea. Le espressioni di trasformazione
coincidono; il port aggiunge soltanto la validazione dei tipi e gli errori
tipizzati già esistenti.

- Identiche: `sha`; `junit_cases` (come `rem0049_junit_cases`); `counts` (come
  `rem0049_counts`); `base_name` (come `rem0049_base_name`); `node_id` (come
  `rem0051_node_id`, con l'inserimento del prefisso solo se assente);
  `report_node` (come `rem0051_report_node`); `result_for` (come
  `rem0051_result_for`); `module_cases` (forma a parte intera,
  `module in cls.split(".")`, come `rem0051r1_module_cases`); `redact` (come
  `rem0051_redact`, con la mappa dei segreti come argomento invece dello stato
  globale); `typed_status` (come `rem0051r2_typed_status`, con il log come
  argomento); `listed_for` (come `rem0052_listed_for`, con la lista come
  argomento).
- I blocchi scritti in linea del riepilogo di potenza e dell'osservazione di
  memoria sono identici a quelli della riga 191 e restano le funzioni
  `rem0051r2_power_summary` e `rem0051r2_mem_observation`.
- La parte pura di `manifest_prepend` (le due voci e il calcolo di `sort`) è
  quella di `rem0051_manifest_prepend`; la funzione alla riga 704 del sorgente
  legge e scrive file ed è esclusa.
- Esclusi, come nelle righe 189–193: `git`, `file_at_commit`, `add_raw`,
  `previous_of`, `why`, `nodes_result` (dipende dalle tre esecuzioni della
  campagna), `record_base`, `inputs_for`, oltre all'orchestrazione.
- Nessuna funzione nuova: la riga 194 non aggiunge trasformazioni oltre quelle
  già portate.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0053_shared_variants_match_the_earlier_profiles`: confronta ogni
  variante condivisa con la trascrizione del corpo del sorgente 0053, dopo che
  il confronto dei corpi ne ha stabilito l'identità con le trascrizioni già
  presenti nel modulo. Copre il ciclo JUnit (18 documenti), il contatore, la
  rimozione della parametrizzazione, le due identità di nodo (16 combinazioni),
  la selezione per modulo (5 moduli), l'esito, la redazione (4 testi con la
  mappa dei segreti invariata), l'inserimento nel manifest con l'ordine delle
  chiavi, lo stato tipizzato, il riepilogo di potenza (3 documenti),
  l'osservazione di memoria (3 documenti) e la selezione dei test elencati
  (4 percorsi).

### Limiti

Le funzioni riproducono soltanto i predicati e le trasformazioni sui dati. Non
eseguono la campagna, non leggono Git né il repository, non caricano
credenziali e non scrivono record o manifest: l'evidenza resta quella del
sorgente, al digest dichiarato. I risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0053 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED | non applicabile: la prova differenziale non usa funzioni nuove e passa già al commit di partenza `9e292c0d`, come la prova di equivalenza dell'iterazione 44 | — |
| GREEN | uscita 0, 1 PASS, 70 deselected | grezza `5f092320523a3ea52fff14f41260b13c2d55ae6faadcc6d14286cb8314e38e64`; modulo intero: 71 PASS, zero skip (`a0eb92e75b169235b12fd146b748b56abf9395a5bfc3490d90d97ddb2874b694`) |

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 859 PASS, zero skip (erano 858: un caso nuovo; uscita grezza `8ae140f918f25d2ea97f35b14b06a8a6f1f080bfb5185a44a282eb3cc9db1026`) |
| `ruff check` sui due file | PASS |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi (uscita grezza `f4f3f9bba0367c12940aeea59d4fdf45c7264afde271a525fd4897dd0b48411b`) |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 49 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 49, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `e32a94cc`, worktree pulito e allineato al remoto, modulo
`test_rem0075_build_0061.py` 71 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga della
famiglia `produce` non coperta da una sezione di port del dossier, cioè la riga
195 `rem-0054-tools/build_evidence.py`, con sorgente presente e digest
coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–48.

### Sorgente

- `rem-0054-tools/build_evidence.py`, riga 195 dell'inventario, SHA-256
  `a81b92ef2b502d1f63e2585d90de52d5c5d108079fda089a874b519d423edfc4`,
  731 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:114547`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Confronto dei corpi delle funzioni del sorgente con quelli già portati dalle
righe 189–194: sono identici `sha`, `junit_cases`, `counts`, `base_name`,
`node_id`, `report_node`, `result_for`, `module_cases`, `redact`,
`typed_status`, `manifest_prepend` e le parti pure del riepilogo di potenza e
dell'osservazione di memoria; restano esclusi `git`, `file_at_commit`,
`add_raw`, `inputs_for`, `record_base`, `previous_of`, `why` e `nodes_result`,
come nelle righe 189–194. Fra le funzioni portate l'unica differenza rispetto
alle righe 193 e 194 è in `listed_for`: il sorgente concatena tre categorie,
`adapted`, `adapted_by_decision` e `realigned`, prima di selezionare le voci che
nominano il percorso.

- `rem0052_listed_for` (riga 193) riceve già l'elenco delle voci come argomento
  e non esamina la categoria: resta la sola funzione di selezione.
- `rem0054_listed_for` (riga 195) compone le tre categorie nell'ordine del
  sorgente, con la validazione dei tipi di percorso e mappa e di ciascuna
  categoria come lista, e delega la selezione a `rem0052_listed_for`.
- Nessun'altra funzione nuova: la riga 195 non aggiunge trasformazioni oltre a
  questa composizione.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0054_listed_for_keeps_the_three_categories_in_source_order`:
  trascrive il corpo della riga 195 e confronta l'esito sulle mappe di prova.
  Copre l'ordine delle tre categorie (una voce di `adapted_by_decision` che
  precede una di `realigned` sullo stesso percorso), il percorso presente in
  più categorie e quello assente, la non modifica della mappa in ingresso, e i
  negativi: percorso di tipo sbagliato o vuoto, mappa non dizionario, categoria
  mancante o non lista, voce non dizionario, voce senza percorso o con percorso
  non testuale.

### Limiti

Le funzioni riproducono soltanto i predicati e le trasformazioni sui dati. Non
eseguono la campagna, non leggono Git né il repository, non caricano
credenziali e non scrivono record o manifest: l'evidenza resta quella del
sorgente, al digest dichiarato. I risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0054 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (al commit `e32a94cc`) | uscita 1, 1 FAILED (`AttributeError`: `rem0054_listed_for` assente), 71 deselected | grezza `9fc65510a6e7a0b2f55ba145bd8dd1e0211b6f4c5de62aa00b6caacfa7815129` |
| GREEN | uscita 0, 1 PASS, 71 deselected | grezza `8da2c5f98b29217fdab07eeab06afccda0e4761b7a87aaad45ea5f211209e8e1`; modulo intero: 72 PASS, zero skip (`b1f3720fd772db28b02e5e873adcb29375a7ac7729848e4c1c9d9c4a2623998f`) |

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 860 PASS, zero skip (erano 859: un caso nuovo; uscita grezza `99d5d7450cfd52a66596d454bdf80acf479895d64b888bbfa9d1ea99101eb758`) |
| `ruff check` sui due file | PASS (ruff 0.13.1) |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 50 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 50, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `83af9ff8`, worktree pulito e allineato al remoto, modulo
`test_rem0075_build_0061.py` 72 PASS e zero skip prima delle modifiche.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
famiglia `produce` non coperta da una sezione di port del dossier, cioè la riga
196 `rem-0054-tools/build_evidence_cycle1.py`, con sorgente presente e digest
coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–49.

### Sorgente

- `rem-0054-tools/build_evidence_cycle1.py`, riga 196 dell'inventario, SHA-256
  `5022d4ba50e42bebc9a420cef3811dd39c51b5403dce47830c93d32ad5423a6c`,
  816 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:114664`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione della
  campagna, l'accesso a Git e al filesystem, il caricamento di credenziali, le
  scritture di stato e di manifest e la sigillatura.

### Port

Confronto dei corpi delle funzioni del sorgente con quelli già portati dalle
righe 189–195: sono identici `sha`, `junit_cases`, `counts`, `base_name`,
`node_id`, `report_node`, `result_for`, `module_cases`, `redact`,
`typed_status`, `manifest_prepend`, `listed_for` e le parti pure del riepilogo
di potenza e dell'osservazione di memoria. Restano esclusi `git`,
`file_at_commit`, `add_raw`, `inputs_for`, `record_base`, `previous_of`, `why`
e `nodes_result`, come nelle righe 189–195.

La sola trasformazione nuova è la selezione dei record di riqualifica e dei task
attesi in deriva, ricavata dal corpo a livello di modulo alle righe 226–233:

- `rem0054_requalification_gates`: per ogni voce della classificazione del piano
  preferisce `requalification_record` e, se manca o è nullo, usa
  `latest_record`; estrae il gate dal terzo segmento del percorso. Conserva
  l'ordine del piano e rifiuta voci non mappate, identificativi di task vuoti o
  duplicati, percorsi mancanti o non testuali e gate che non sono `G` seguito da
  cifre.
- `rem0054_expected_drift`: restituisce i task in ordine, escluso quello che il
  validatore della deriva non seleziona, e richiede che quel task sia presente
  nella mappa. È la sola parte pura del calcolo di `EXPECTED_DRIFT`; la
  costruzione manuale dei percorsi del record sigillato di REM-0053 e la lettura
  di Git restano nel sorgente.

`requalification_record` vuoto è rifiutato come dato malformato, mentre
l'assenza o `null` mantiene il ripiego del sorgente su `latest_record`.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rem0054_cycle1_requalification_gates_prefer_the_new_record`: trascrive
  la mappa del sorgente e il calcolo dell'insieme atteso, e confronta l'esito su
  una classificazione con record nuovo, senza campo e con campo nullo. Verifica
  l'ordine conservato e la non modifica dell'ingresso. I negativi coprono
  classificazione non lista, voce non mappata, identificativo non testuale o
  vuoto, percorso mancante, non testuale o vuoto, record nuovo non testuale o
  vuoto, percorso senza gate, gate non `G` più cifre e identificativo duplicato;
  per l'insieme atteso, mappa non dizionario o con chiavi e valori non testuali,
  task non selezionato non testuale, vuoto o assente.

### Limiti

Le funzioni riproducono soltanto la selezione e la validazione sui dati. Non
eseguono la campagna, non leggono Git né il repository, non caricano
credenziali e non scrivono record o manifest: l'evidenza resta quella del
sorgente, al digest dichiarato. I risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_build_0061.py -k rem0054_cycle1 --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (al commit `83af9ff8`) | uscita 1, 1 FAILED (`AttributeError`: `rem0054_requalification_gates` assente), 72 deselected | grezza `74b6651a0896a380e0aeb19ffd36198590ce54ea29cdbd6b819e170100dc551a` |
| GREEN | uscita 0, 1 PASS, 72 deselected | grezza `9bf85ced4a428e9a84f54e0948989b8658405cf1dffc4eedadef25a6a4dad630`; modulo intero: 73 PASS, zero skip (`a73e2a5a948e160052c1551cb558d2689f62d2d8d9261178899fd745b11ed65f`) |

### Gate sull'head di lavoro

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza (`reports/tests/test_rem0075_*.py`, `test_rem0034_secret_registry.py`) | 861 PASS, zero skip (erano 860: un caso nuovo; uscita grezza `82fe12a1cfee1113a49cb8d71bb4f7114d6b6940cae00ca7a6d4c4dfb0078001`) |
| `ruff check` sui due file | PASS (ruff 0.13.1) |
| `mypy` (configurazione del repository, strict) | PASS, 2 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni); file di piano invariati (uscita grezza `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`) |
| `validate_evidence_input_drift.py --root .` | PASS, 75 task, 980 input, nessuna deriva |
| guard dell'aggregato (`test_kind_teardown_observation.py`, `test_qualifying_campaign_guard.py`) | 217 PASS, 558 sottocasi (uscita grezza `878b1739f5988a3e2442cf7cbcad11dfda6432a508afc65396ae33c570811bfa`) |

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 51 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 51, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `268a5bd0`, worktree pulito e allineato al remoto; la suite
ereditata degli strumenti di evidenza ha 861 casi, tutti verdi nel run finale
insieme ai 32 nuovi (893 PASS, zero skip).

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
famiglia `produce` non coperta da una sezione di port del dossier, cioè la riga
197 `rem-0068-ciclo2/record_cycle2.py`, con sorgente presente e digest
coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–50.

### Sorgente

- `rem-0068-ciclo2/record_cycle2.py`, riga 197 dell'inventario, SHA-256
  `b0a71d3e95b2d5bef0d3513b6e97df8f35679a00c8874ddda7c4b2bf2bd85657`,
  477 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:23808`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce` con esito PORT: «Riprodurre la trasformazione da dati o
  osservazioni a risultati citati. Estrarre con `ast.literal_eval` la lista
  `POINTS`. Tutte le 26 triple coincidono in ordine con
  `assigned_cycle_2.analysis.points` su `point`, `disposition`, `note` da
  `1dc956b7` al sigillo. Solo 15 oggetti interi coincidono alla base, gli
  altri 11 hanno anche `after_the_preventive_review`. Il raw `4e02244b3595`
  appartiene al record, non è generato da questa assegnazione».
- Restano fuori, come per i programmi misti, l'orchestrazione, l'accesso a Git
  e al filesystem, le letture di credenziali e le scritture del record.

### Port

Modulo nuovo `scripts/evidence_tools/rem0068.py`. Solo la proiezione dei punti
di analisi su dati già acquisiti; nessun processo, filesystem, Git o tempo
reale.

- `analysis_points(points)`: la proiezione del sorgente
  `[{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]`. Ogni
  voce è una terna di stringhe non vuote, l'ordine è conservato e la voce
  risultante ha esattamente i tre campi. Rifiuta con `ValueError` un valore che
  non è una sequenza di terne, una voce che non è una terna, un campo non
  testuale o vuoto, compresi i booleani al posto delle stringhe.
- `record_points(entries)`: i tre campi di ogni voce del record, in ordine, come
  terne. Le chiavi ulteriori della voce, come `after_the_preventive_review`,
  sono ignorate. Rifiuta voci non mappanti, campi mancanti, non testuali o
  vuoti.
- `points_coincide(points, entries)`: vero se e solo se la proiezione delle
  terne coincide in ordine con quella delle voci del record.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_points_projection_matches_the_source_comprehension`: trascrive tre
  triple della tabella e la comprensione del sorgente
  `[{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]`,
  e confronta l'esito, l'ordine dei punti e il caso vuoto.
- `test_record_points_ignores_the_extra_key_and_keeps_the_order`: una voce con
  `after_the_preventive_review` e una senza vengono proiettate sui soli tre
  campi, nell'ordine.
- `test_points_coincide_accepts_the_same_sequence` e
  `test_points_coincide_rejects_every_divergence`: sequenza identica
  accettata; permutazione, sostituzione di una nota, omissione, aggiunta,
  duplicazione e rinominazione di un punto rifiutate.
- `test_analysis_points_rejects_malformed_input`,
  `test_record_points_rejects_malformed_input` e
  `test_points_coincide_rejects_malformed_input_on_either_side`: i tipi
  sbagliati, le terne di lunghezza errata, i booleani al posto delle stringhe e
  i campi vuoti sono rifiutati con `ValueError`.
- `test_the_projection_is_deterministic_and_returns_new_objects`: due chiamate
  uguali danno lo stesso esito, e mutare il primo risultato non cambia il
  secondo.

### Limiti

Riproduce soltanto la proiezione e la validazione dei dati. Non legge il
record né alcun file, non esegue il programma e non attesta che le 26 triple
del sorgente coincidano davvero con quelle del record: i risultati sono
diagnostici, senza credito di qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0068.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (al commit `268a5bd0`, modulo assente) | uscita 1, 32 ERROR (`FileNotFoundError` sul percorso del modulo) | grezza `d56696c7bbb9967d54a75e08c0ecb6646dac339ad9cc7c0574cb090be5587138` |
| GREEN | uscita 0, 32 PASS | grezza `5fc4e88642ca0cf99ce1b1155ffd20642f488f43a0af14d1940531cd77757eea`; modulo intero: 32 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  893 PASS, zero skip (uscita grezza
  `9365cb10c5e4e4506384a3598a3b12d9eb7ce10c128713a5efad1ccd85200fb5`).
- `ruff 0.13.1` sui tre file (i due nuovi e il validatore del piano): PASS.
  `mypy --strict` sul modulo: PASS. `validate_language_policy.py`: PASS.
  `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS dopo l'ammissione dei due percorsi nuovi nell'elenco di `extension_paths`
  del validatore e l'assestamento dei due file di piano con il validatore
  stesso; 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni),
  una seconda esecuzione lascia i due file identici byte per byte (uscita
  grezza `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`).
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input,
  nessuna deriva.
- Guard dell'aggregato (`test_kind_teardown_observation.py`,
  `test_qualifying_campaign_guard.py`): 217 PASS, 558 sottocasi (uscita grezza
  `a891e18e3c9f58bc8c0379c19106ffb69b9e6a9bc1c09dc11617b1864ddd9d38`).
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0068.py`, SHA-256
`5424862a5cd9dc5df17b360d648d2c1b9b4fd9f05fe911306801d1cb1775667c`;
modulo di test SHA-256
`3959a2afb083a78eb2443e00e90f09c89c3a21ece701259ae3a1245a2339e926`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 52 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 52, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `1a665cc8`, worktree pulito e allineato al remoto; la suite
ereditata degli strumenti di evidenza ha 893 casi, come registra
l'iterazione 51, e dopo le modifiche il run completo dà 951 PASS, con i 58
nuovi.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
famiglia `produce` non coperta da una sezione di port del dossier e con sorgente
presente, cioè la riga 198 `rem-0071/cycle0-disposition/seal.py`, con digest
coincidente. Le righe 187 e 188 (`rem-0019-r1m/complete_qualification.py` e
`rem-0019-r1m/qualification_reports.py`) sono assenti dalla posizione originale
e restano fra le 14 assenze già registrate.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–51.

### Sorgente

- `rem-0071/cycle0-disposition/seal.py`, riga 198 dell'inventario, SHA-256
  `5f58e547971b91605dc34c01567aefa1c49853f0b3a20864dc3656e5697292ce`,
  92 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `assurance/OCOR-DEV-REM-0071-RCCAD/OCOR-DEV-REM-0071.json:1608`.
- La classificazione dell'iterazione 10 assegna la riga alla famiglia
  `produce`: «Generazione di record, lettura JUnit, raw, manifest e sigilli».
  Per i programmi misti si trasferisce solo la trasformazione da dati o
  osservazioni a risultati citati. Restano fuori l'orchestrazione del sigillo,
  l'accesso a Git e al filesystem, la lettura delle variabili d'ambiente e delle
  credenziali, la costruzione dei record dei ruoli e della verifica, le
  scritture di stato e di manifest e la sigillatura.

### Port

Modulo nuovo `scripts/evidence_tools/rem0071.py`. Solo la mappa delle righe dei
log RED e il raccoglitore dei controlli eseguiti; nessun processo, filesystem,
Git o tempo reale.

- `marker_lines(lines, marker)`: le due comprensioni del sorgente
  `[i for i,line in enumerate(lines,1) if 'reports/tests/'+marker+'.py' in line]`
  e
  `[i for i,line in enumerate(lines,1) if '::'+marker in line or 'in '+marker in line]`,
  in un dizionario con `module_lines` e `function_lines`, numerati da 1. Il
  marker è confrontato alla lettera, non come espressione regolare, e una riga
  può stare in entrambe le mappe. Rifiuta con `ValueError` righe che non sono una
  sequenza di stringhe e un marker vuoto o non testuale, compresi i booleani.
- `redaction_entry(lines, sha256, marker, expected_module_lines, expected_function_lines)`:
  la voce `dict(sha256=..., module_lines=..., function_lines=...)` che il
  sorgente accoda dopo `assert len(nodes)==32 and len(funcs)==4`. I valori
  attesi predefiniti sono 32 e 4, come nel sorgente. Rifiuta con `ValueError`
  conteggi diversi, un digest che non è 64 cifre esadecimali minuscole e valori
  attesi negativi, non interi o booleani.
- `checked(name, values)`: il nome di un controllo con almeno due valori tutti
  uguali, come il `check(name,*values)` del sorgente che li verifica e accoda il
  nome alla lista poi scritta in `roles.json`. L'uguaglianza è tipizzata: un
  booleano non vale come intero e un intero non vale come decimale, a
  differenza del `==` del sorgente. Rifiuta con `ValueError` meno di due valori,
  valori diversi e un nome vuoto o non testuale.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_marker_lines_matches_the_two_source_comprehensions` e
  `test_a_line_that_carries_both_shapes_belongs_to_both_maps`: le due
  comprensioni trascritte su un log ridotto alle forme del sorgente, con le
  posizioni attese scritte a mano, il caso vuoto e la riga che porta entrambe
  le forme.
- `test_the_marker_is_literal_and_not_a_regular_expression`: con il marker
  `a.b` solo la riga che contiene `a.b` è contata, non `axb`.
- `test_the_source_constants_are_the_ones_the_seal_asserts`: marker, prefisso e
  conteggi attesi 32 e 4.
- `test_redaction_entry_is_the_source_dictionary_with_the_full_log`: un log con
  esattamente 32 righe di modulo e 4 di funzione restituisce il dizionario del
  sorgente, con le liste attese.
- `test_redaction_entry_refuses_counts_other_than_32_and_4` e
  `test_redaction_entry_accepts_other_expected_counts`: 31 righe di modulo,
  3 di funzione e log vuoto rifiutati con i valori predefiniti; conteggi
  espliciti uguali a quelli osservati accettati.
- `test_redaction_entry_refuses_a_malformed_digest`: assente, non testuale,
  booleano, vuoto, 63 e 65 caratteri, carattere non esadecimale, maiuscole,
  `z`, non ASCII, bytes e lista rifiutati.
- `test_marker_lines_refuses_malformed_lines`,
  `test_marker_lines_refuses_a_malformed_marker`,
  `test_redaction_entry_refuses_malformed_expected_counts`,
  `test_checked_refuses_fewer_than_two_values_different_values_or_malformed_values`
  e `test_checked_refuses_a_malformed_name`: i tipi sbagliati, i booleani al
  posto dei numeri o delle stringhe, i valori diversi e i campi vuoti sono
  rifiutati con `ValueError`.
- `test_checked_returns_the_name_of_equal_values` e
  `test_redaction_entry_is_deterministic_and_returns_new_objects`: uguaglianza
  accettata per stringhe e `None`, determinismo, e mutare il primo risultato non
  cambia il secondo.

### Limiti

Riproduce soltanto la mappa delle righe e la validazione dei dati. Non legge i
log, non esegue il sigillo, non scrive record o manifest e non attesta che le
posizioni coincidano con quelle dei due log reali: i risultati sono
diagnostici, senza credito di qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0071.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (al commit `1a665cc8`, modulo assente, insieme di test definitivo) | uscita 1, 58 ERROR (`FileNotFoundError` sul percorso del modulo) | grezza `4251f4586fdcf3e469e54e9a4276b939cdb4deb72e9aae1d8a4f52e62c6dd2c9` |
| GREEN | uscita 0, 58 PASS | grezza `d9d02cdeba121605e7748b08caa6cbc2621670d7ab4e4da2313278bda6cb681f`; modulo intero: 58 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  951 PASS, zero skip (erano 893: 58 casi nuovi; uscita grezza
  `9d769f21fec87aa0a8a951970f5489eea6f56f2792bcf3f88eb7aec9e69ba6d2`).
- `ruff 0.13.1` sui tre file (i due nuovi e il validatore del piano): PASS.
  `mypy --strict` sul modulo: PASS. `validate_language_policy.py`: PASS.
  `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS dopo l'ammissione dei due percorsi nuovi nell'elenco di `extension_paths`
  del validatore e l'assestamento dei due file di piano con il validatore
  stesso; 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni),
  una seconda esecuzione lascia i due file identici byte per byte (uscita
  grezza `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`).
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input,
  nessuna deriva.
- Guard dell'aggregato (`test_kind_teardown_observation.py`,
  `test_qualifying_campaign_guard.py`): 217 PASS, 558 sottocasi (uscita grezza
  `aaee3fb1f15a4c6c337aa3041efdcff5ea4de8701871c2512d1552651be95311`).
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0071.py`, SHA-256
`708e9727533abd9396d8fabf9ea25da4c42ee481a2b0768e81ec2cd4e3d433be`;
modulo di test SHA-256
`85d94993de29d3cb978702ee58fcdba4141e49a442d0019fad5c15d5453b8a79`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 53 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 53, ciclo 0. Passaggio di mano ricontrollato prima
dell'uso: HEAD `1e05fd22`, worktree pulito e allineato al remoto; la suite
ereditata degli strumenti di evidenza ha 951 casi, come registra
l'iterazione 52, e dopo le modifiche il run completo dà 1012 PASS, con i 61
nuovi.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. La famiglia
`produce` è esaurita: questa iterazione porta la prima riga residua in ordine di
tabella fra quelle classificate PORT e con sorgente presente, la riga 161,
`rem-0056/iter2/memsample.sh`, della famiglia `inspect`.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–52.

### Sorgente

- `rem-0056/iter2/memsample.sh`, riga 161 dell'inventario, SHA-256
  `3ce411df9bd9984be5a759ae8e2676a019de28ef10001bfdff60feb807f994a3`,
  16 righe, 921 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:127`.
- La classificazione dell'iterazione 10 assegna la riga alla classe PORT:
  «Campioni memoria e carico per corsia e campi del limite di richieste.
  Conservare solo le osservazioni usate in REM-0056, senza credenziali».
  Il sorgente campiona ogni 5 s fino al file di stop: l'epoca, `MemAvailable`
  da `/proc/meminfo`, il carico a 1 minuto da `/proc/loadavg` e, per ogni
  sandbox di corsia, `nome:memory.current:memory.peak:anon:shmem` dai file del
  cgroup. Restano fuori il ciclo, l'attesa, `docker`, la lettura del filesystem
  e delle variabili d'ambiente.

### Port

Modulo nuovo `scripts/evidence_tools/rem0056.py`. Solo la trasformazione da
testi già letti alla riga campionata; nessun processo, filesystem, Docker,
attesa o tempo reale.

- `lane_name(inspected)`: il nome della corsia come lo stampa il sorgente,
  cioè `tr -d /` sul nome ispezionato. Rifiuta con `ValueError` un nome vuoto
  dopo la rimozione, o che contenga `:` o spazi, che renderebbero ambiguo il
  segmento.
- `mem_available_kb(meminfo)`: il secondo campo della riga che contiene
  `MemAvailable`, come `awk '/MemAvailable/{print $2}'`. Il file reale ha una
  sola riga: più di una, o un valore non intero decimale ASCII, è rifiutato con
  `ValueError` invece di essere unito.
- `load_one_minute(loadavg)`: il primo campo separato da spazio di
  `/proc/loadavg`, restituito alla lettera dopo la verifica che sia un numero
  decimale finito e non negativo. `NaN`, `Infinity`, i negativi e i campi vuoti
  sono rifiutati.
- `memory_stat_value(stat, key)`: il secondo campo delle righe di
  `memory.stat` il cui primo campo è `key`, come `awk '$1==key{print $2}'`;
  `None` quando la chiave manca, come il campo vuoto della shell. Una chiave
  ripetuta o un valore non intero è rifiutato.
- `lane_segment(name, current, peak, stat)`: il segmento
  `nome:current:peak:anon:shmem` di una corsia, con i campi vuoti dove il
  sorgente non stampa nulla.
- `sample_line(epoch, meminfo, loadavg, lanes)`: la riga accodata dal
  sorgente, `epoca MemAvailable carico segmenti`, senza a capo finale.
  `lanes` è una sequenza di tuple `(nome, memory.current, memory.peak,
  memory.stat)`, con `None` per un file che il chiamante non è riuscito a
  leggere.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_mem_available_is_the_second_field_of_the_awk_line`,
  `test_load_is_the_first_field_kept_literally` e
  `test_memory_stat_reads_the_two_keys_like_awk`: le espressioni `awk` e `cut`
  trascritte, confrontate con il port su testi realistici, su zeri e su
  chiavi assenti.
- `test_sample_line_is_the_source_line_with_two_lanes`: il corpo del ciclo
  trascritto, con il caso di due corsie (una completa, una con file
  illeggibili) e il caso senza corsie, confrontato byte per byte con una
  stringa scritta a mano.
- `test_lane_name_removes_every_slash` e
  `test_lane_segment_is_the_source_segment`: la rimozione di tutti gli slash,
  il segmento completo e quello con campi vuoti.
- `test_mem_available_refuses_absent_ambiguous_or_malformed`,
  `test_load_refuses_malformed_or_non_finite`,
  `test_memory_stat_refuses_malformed`, `test_lane_name_refuses_malformed`,
  `test_lane_segment_refuses_malformed_fields`,
  `test_sample_line_refuses_a_malformed_epoch` e
  `test_sample_line_refuses_malformed_lanes`: riga assente, doppia o
  malformata, `NaN` e `Infinity`, negativi, decimali dove servono interi,
  booleani al posto dei numeri, tipi sbagliati, nomi vuoti o ambigui,
  sequenze di corsie non valide.
- `test_sample_line_is_deterministic_and_does_not_mutate`: due chiamate
  uguali danno lo stesso risultato e la lista di corsie resta invariata.

### Limiti

Riproduce soltanto il calcolo della riga campionata e la validazione dei testi.
Non legge `/proc` o i cgroup, non avvia `docker`, non attende e non scrive il
file di uscita: i risultati sono diagnostici, senza credito di qualifica.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0056.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente, insieme di test definitivo) | uscita 1, 61 ERROR (`FileNotFoundError` sul percorso del modulo) | grezza `205d5941fd7cd9cc7a37ece6ca6cfc083a09351f01b9bd7d26ea80cde857bdb4` |
| GREEN | uscita 0, 61 PASS | grezza `17e5d8fbe3b40e8ab1164460cdbc97a8f039df0eb27bcee6d6483cabe3357cf9`; modulo intero: 61 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1012 PASS, zero skip (erano 951: 61 casi nuovi; uscita grezza
  `7b540246650a39121c1a2dc3b743baa1a40110904fce2576db3cc4f2ddd1507e`).
- `ruff 0.13.1` sui tre file (i due nuovi e il validatore del piano): PASS.
  `mypy --strict` sul modulo: PASS. `validate_language_policy.py`: PASS.
  `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS dopo l'ammissione dei due percorsi nuovi nell'elenco di `extension_paths`
  del validatore e l'assestamento dei due file di piano con il validatore
  stesso; 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni),
  una seconda esecuzione lascia i due file identici byte per byte (uscita
  grezza `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`).
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input,
  nessuna deriva.
- Guard dell'aggregato (`test_kind_teardown_observation.py`,
  `test_qualifying_campaign_guard.py`): 217 PASS, 558 sottocasi (uscita grezza
  `df0250c6e896faaa38806cc59e81d3d886f76bb490d9aa33261b61633c2ae852`).
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0056.py`, SHA-256
`9ab749c451885f0626182a4f760cd435fc3bfcc7ebc9d984456d5a3ffa50a289`;
modulo di test SHA-256
`0c5e4e025a2ed635422f96e7eabc3f2e119b3e637e8455c3151eb11f221421ae`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 54 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 54, ciclo 0. Il `next_action` dello stato nominava
`96615f16`: il branch è a `de7a6a58`, che lo contiene, venti commit più avanti.
Passaggio di mano ricontrollato prima dell'uso: HEAD `de7a6a58`, worktree pulito
e allineato al remoto; la suite ereditata degli strumenti di evidenza ha 1012
casi, come registra l'iterazione 53, e dopo le modifiche il run completo dà
1045 PASS, con i 33 nuovi.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
tabella dopo la 161 fra quelle classificate PORT e con sorgente presente, cioè
la riga 162 `rem-0056/iter2/ratelimit.py`, con digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–53.

### Sorgente

- `rem-0056/iter2/ratelimit.py`, riga 162 dell'inventario, SHA-256
  `873678663953c9c25c359e37641466a01e8c064441a843bf04221cd91c3cee85`,
  10 righe, 840 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro `assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log:128`.
- La classificazione dell'iterazione 10 assegna la riga alla classe PORT:
  «Campioni memoria e carico per corsia e campi del limite di richieste.
  Conservare solo le osservazioni usate in REM-0056, senza credenziali».
  Il sorgente legge la quota di pull di Docker Hub dell'indirizzo: ottiene un
  token anonimo, esegue una HEAD sul manifest di prova e stampa una riga JSON
  con istante, codice HTTP e le due intestazioni `ratelimit-limit` e
  `ratelimit-remaining`. Restano fuori la rete, il token, la credenziale, la
  lettura dell'ora reale e la gestione degli errori di trasporto.

### Port

Modulo `scripts/evidence_tools/rem0056.py` esteso. Solo la trasformazione da
valori già osservati alla riga stampata; nessuna rete, nessun processo, nessuna
credenziale e nessun orologio.

- `rate_limit_window(value, name="ratelimit")`: i due campi interi di
  un'intestazione `<count>;w=<seconds>`, come `100;w=3600` dà `(100, 3600)`.
  Il testo resta quello del sorgente, conservato alla lettera nella riga; i
  campi si separano solo per verificarli. Rifiuta con `ValueError` un valore
  vuoto, non testuale, senza `;w=`, con conteggio o finestra non decimali ASCII,
  o negativi.
- `rate_limit_observation(at, http, headers)`: la riga
  `json.dumps({...}, sort_keys=True)` del sorgente. `at` è un `datetime` con
  fuso orario, reso con `isoformat()`; `http` è il codice di stato intero fra
  100 e 599; `headers` è una mappatura di stringhe, confrontata senza
  distinzione fra maiuscole e minuscole come fa la mappa delle intestazioni
  HTTP. Un'intestazione assente vale `None` nel JSON, come il `h.get` del
  sorgente. Rifiuta con `ValueError`: un istante non `datetime` o senza fuso,
  un codice booleano o fuori intervallo, intestazioni non mappate o con chiavi o
  valori non testuali, un'intestazione ripetuta con grafie diverse e i valori
  di limite non conformi.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_rate_limit_observation_is_the_source_json_line`: il dizionario del
  sorgente trascritto con `json.dumps(..., sort_keys=True)` e la ricerca delle
  intestazioni senza distinzione di maiuscole, confrontato con il port su una
  risposta 200 e su una 429, più la riga letterale attesa.
- `test_missing_headers_are_null_as_get_returns_them`: nessuna intestazione dà
  `null` per entrambi i campi, come `h.get` su una mappa vuota.
- `test_the_time_is_rendered_by_isoformat_and_the_header_text_is_verbatim`:
  l'istante con fuso non UTC reso da `isoformat()`, il testo `0100;w=3600`
  conservato con lo zero iniziale.
- `test_rate_limit_window_is_the_two_fields`: i due campi, lo zero e il
  rifiuto di un valore senza finestra.
- `test_rate_limit_observation_refuses_a_malformed_time`,
  `test_rate_limit_observation_refuses_a_malformed_status` e
  `test_rate_limit_observation_refuses_malformed_headers`: istante assente,
  testuale, senza fuso, numerico o booleano; stato booleano, 99, 600, testuale
  o decimale; intestazioni assenti, non mappate, non testuali, vuote,
  malformate, con `NaN`, negative, con seconda finestra, ripetute o con spazio
  iniziale.
- `test_rate_limit_observation_is_deterministic_and_does_not_mutate`: due
  chiamate uguali danno lo stesso risultato e la mappa resta invariata.

### Limiti

Riproduce soltanto la costruzione della riga e la validazione dei valori. Non
esegue richieste HTTP, non ottiene token, non legge l'ora, non gestisce errori
di rete e non scrive file: i risultati sono diagnostici, senza credito di
qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0056.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD `de7a6a58` privo delle funzioni nuove, insieme di test definitivo) | uscita 1, 33 falliti e 61 passati | grezza `6016e6582b584c4327975547948ca0e1a460564b337cca5902112f2fd894f8b6` |
| GREEN | uscita 0, 94 PASS | grezza `63004c338718e7642f4ea58a4bea2c01b4518bfca15bb2f17457f02a94900a4e`; modulo intero: 94 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1045 PASS, zero skip (erano 1012: 33 casi nuovi; uscita grezza
  `bc7dcde919c3b5befd5e70e6e9589d40870852d18574e1cc88be0fbe0b62a066`).
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni);
  nessun file di piano è cambiato, quindi l'assestamento era già quello
  dell'iterazione 53 (uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`).
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input,
  nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato (`test_kind_teardown_observation.py`,
  `test_qualifying_campaign_guard.py`): 217 PASS, 558 sottocasi (uscita grezza
  `fedb75ec681ec4c24de6195f9c23a8c393142191c4ac6620a982edc89263cff4`).
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0056.py`, SHA-256
`6b3413b9b4c30b24762d066e4c7dc7db26987ca04a7c80386673ac73b1e43b32`;
modulo di test SHA-256
`e5a94ff4d90ec2aa70650807148b0194348b50bc4a65e808eedcb9addb7b55c2`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 55 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 55, ciclo 0. Il `next_action` dello stato nominava
`96615f16`: il branch è a `ffb79c6a`, che lo contiene (`git merge-base
--is-ancestor` esito 0), ventidue commit più avanti. Passaggio di mano
ricontrollato prima dell'uso: HEAD `ffb79c6a`, worktree pulito e allineato al
remoto; la suite ereditata degli strumenti di evidenza ha 1045 casi, come
registra l'iterazione 54, e dopo le modifiche il run completo dà 1062 PASS, con
i 17 nuovi.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
tabella dopo la 162 fra quelle classificate PORT e con sorgente presente, cioè
la riga 166 `rem0017-offline-diagnosis-20261012/analyze_core.py`, con digest
coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia. La misura coincide con quella delle iterazioni
25–54.

### Sorgente

- `rem0017-offline-diagnosis-20261012/analyze_core.py`, riga 166
  dell'inventario, SHA-256
  `37b32902aaabfcd24ab4d474cc52c9e6f4d3c67e95da5d2aa273282530d67a80`,
  73 righe, 3975 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro `development/EXECUTION_STATE.json:92646`.
- La classificazione dell'iterazione 10 assegna la riga alla classe PORT:
  «Simbolizzazione della diagnosi offline di REM-0017, corrispondenza fra
  posizioni e simboli». Il sorgente legge l'ELF fissato di `containerd`, trova
  in `.data.rel.ro` il puntatore a `pclntab`, decodifica la tabella delle
  funzioni e i nomi, legge il core attraverso i suoi program header, percorre
  la catena dei frame pointer e scrive un documento JSON con i valori
  osservati. Restano fuori la lettura dei file, il percorso della macchina, il
  processo e la scrittura.

### Port

Modulo `scripts/evidence_tools/rem0017.py`. Solo la trasformazione da byte e
valori già osservati al documento; nessun processo, nessun file, nessun Git,
nessuna scrittura.

- `sections(data)`: la mappa `S` del sorgente, nome → intestazione di sezione
  (`<IIQQQQIIQQ`), con `e_shoff` a 0x28 e `e_shentsize`, `e_shnum`,
  `e_shstrndx` a 0x3a; i nomi si risolvono nella string table.
- `segments(data)`: i program header (`<IIQQQQQQ`), con `e_phoff` a 0x20 e la
  geometria a 0x36.
- `pclntab_pointer(data, relro)`: l'unico magic a 8 byte allineati in
  `.data.rel.ro`, sul range del sorgente.
- `function_table(data, pcln)`: le otto parole da `pcln + 8` (`nfunc`,
  `nfiles`, `textStart`, `funcnameOffset`, `cuOffset`, `filetabOffset`,
  `pctabOffset`, `pclnOffset`) e le `nfunc + 1` voci `<II`, con chiavi non
  decrescenti.
- `symbol(table, address)`: la funzione del sorgente, con `None` fuori da
  `[textStart + keys[0], textStart + keys[-1])`, il nome letto a
  `pcln + funcnameOffset + nameoff` e l'offset `hex(offset - entry)`.
- `memory_reader(core)`: la `read(address, size)` del sorgente, con esattamente
  un `PT_LOAD` che contiene l'intero intervallo, dimensione di file compresa.
- `file_offset(headers, address)`: la posizione nel file di un indirizzo
  virtuale, con lo stesso abbinamento esatto del controllo dell'istruzione.
- `frame_chain(read, frame_pointer, symbolize, limit=12)`: il percorso del
  sorgente, con la condizione `fp < next < fp + 65536` e `next % 8 == 0` e il
  limite di dodici frame.
- `uvarint(data, offset)`: il decodificatore del sorgente, dieci byte al
  massimo con overflow esplicito.
- `go_build_version(data, buildinfo)`: la versione Go dal build info inline
  (magic, flag `& 2`, lunghezza varint a `bo + 32`).
- `symbolization_document(...)`: il documento `result` del sorgente dai valori
  osservati: fault, byte dell'istruzione verificati alla posizione del file,
  catena dei frame, `pclntab_file_offset` e le due letture di memoria al fault.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_sections_are_the_source_section_map` e
  `test_pclntab_pointer_is_the_unique_magic_word`: i campi impacchettati si
  rileggono, il magic si trova nella posizione attesa e un secondo magic è
  rifiutato.
- `test_function_table_entries_and_sorted_keys` e
  `test_function_table_refuses_unsorted_keys`: le voci e le chiavi attese, il
  rifiuto di chiavi non ordinate, del troncamento e di `pcln` booleano.
- `test_symbol_is_the_source_mapping`: la trascrizione del corpo `symbol` per
  quattro indirizzi, il limite stretto a `keys[-1]`, `None` sotto `textStart`
  e sopra il limite.
- `test_memory_reader_is_the_source_read` e
  `test_memory_reader_refuses_ambiguous_segments`: la lettura nei due segmenti,
  il rifiuto dell'intervallo che attraversa un confine, dell'indirizzo non
  mappato, del core non ELF e del core con due segmenti sovrapposti.
- `test_file_offset_is_the_source_match`: la posizione 0x190, nessun segmento
  e l'ambiguità.
- `test_frame_chain_is_the_source_walk` e
  `test_frame_chain_limit_and_refusals`: la catena di tre frame, la fermata su
  puntatore non allineato, indietro o oltre la finestra, il limite e i rifiuti.
- `test_uvarint_is_the_source_decoder`: uno e due byte, valore massimo,
  overflow, troncamento e offset booleano.
- `test_go_build_version_is_the_inline_version`: la versione, una versione più
  lunga, il magic corrotto, il flag assente, il troncamento e la sezione non
  valida.
- `test_symbolization_document_is_the_source_document`: il documento atteso
  trascritto dal sorgente, campo per campo.
- `test_symbolization_document_refuses_wrong_inputs`: ogni parametro con tipo o
  valore errato e un `pc` che non cade sui byte attesi.
- `test_symbolization_document_is_deterministic_and_does_not_mutate`: due
  chiamate uguali danno lo stesso documento, i byte del core restano quelli e
  la tabella non cambia.

### Limiti

Riproduce soltanto la simbolizzazione su dati già acquisiti. Non legge file,
non esegue `gdb`, non avvia processi, non prende Git e non scrive il JSON di
uscita: i risultati sono diagnostici, senza credito di qualifica. Rollback per
revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0017.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente, insieme di test definitivo) | uscita 1, 17 ERROR (`FileNotFoundError` sul percorso del modulo) | grezza `3e5cda3a208aeda0ad7c18bb35329299887fe39440f9e1d1bff73267bee5f845` |
| GREEN | uscita 0, 17 PASS | grezza `55edd56c0eccfcf8072c4acb116f54fe16913c3f9a3632fd2e04010dac72002b`; modulo intero: 17 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1062 PASS, zero skip (erano 1045: 17 casi nuovi; uscita grezza
  `9b19a9807b1ca286ea389f6cc9ac942d5d7529095467947c98b45b069fc2c682`).
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS dopo l'ammissione dei due percorsi nuovi nell'elenco di `extension_paths`
  del validatore e l'assestamento del file di piano con il validatore stesso;
  37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni), una
  seconda esecuzione lascia il file identico byte per byte (uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`).
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input,
  nessuna deriva.
- Guard dell'aggregato (`test_kind_teardown_observation.py`,
  `test_qualifying_campaign_guard.py`): 217 PASS, 558 sottocasi.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0017.py`, SHA-256
`a7df2b35ae7745faadd25b55e0adb497575aea7dc440c697c9b35cb3281c09a5`;
modulo di test SHA-256
`958f6457c5e8d886713266211e0b1dceeb06cb44c8a9cb0c535189b287e569f7`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 56 di stima 3, senza limite di iterazioni per decisione del PO

Iterazione 56, ciclo 0. OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Inventario residuo rimisurato e contratto prima
del RED, poi port della riga 167.

### Inventario residuo rimisurato

Rimisurati i 205 percorsi della tabella iniziale sulle posizioni originali:
188 presenti con digest coincidente, 13 assenti ma coperti dalle fonti
alternative dichiarate all'iterazione 10, 4 assenti senza fonte alternativa
(la riga 133 `rem-0019-r1m/check_evidence.py` e le tre righe ops 180–182,
escluse dal conteggio del residuo), nessun digest difforme. La misura
coincide con quella delle iterazioni 25–55.

### Sorgente

- `rem0017-pin-rebalance-20261015/check_workflow.py`, riga 167
  dell'inventario, SHA-256
  `d4e939ac32e43dd22ce77729d527d0b87f65635bb9e5c39a21a3865003cc2f66`,
  21 righe, 1948 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0017-RCCAD/pin-rebalance-20261015.log:786`.
- La classificazione dell'iterazione 10 assegna la riga alla classe PORT:
  «Baseline, hash e modifiche ammesse nel confronto del workflow in
  `pin-rebalance-20261015.json`, con digest della sorgente. Il traceback RED
  non è la prova positiva». Il sorgente confronta il workflow di validazione
  con la revisione `0f38a88`: ammette solo il cambio del pin del candidato
  0049 e l'assegnazione deterministica a cinque parti, controlla con YAML la
  matrice, i riferimenti del candidato e `--shard-count`, l'uguaglianza del
  timeout, l'invarianza di tre script dell'harness e stampa un riepilogo JSON.
  Restano fuori Git, il worktree, la lettura dei file e la stampa.

### Port

Modulo `scripts/evidence_tools/rem0017.py`. Solo il confronto su testi e
strutture già acquisiti; nessun processo, nessun file, nessun Git.

- `pin_rebalance_expected(old)`: il testo atteso, cioè la sola parte dopo
  `  conditional-infrastructure-0049-part:` con le quattro sostituzioni
  ammesse (pin `a0ee43d4…` → `beab1b4c…`, `matrix.part }}/4` → `…/5`,
  `part: [1, 2, 3, 4]` → `[1, 2, 3, 4, 5]`, `--shard-count 4` → `5`).
- `check_pin_rebalance_jobs(jobs, old_jobs)`: la matrice vale
  `[1, 2, 3, 4, 5]`; ogni passo con `with.path` `.ocor/candidate-0049` porta il
  pin nuovo; ogni `run` che contiene `--shard-count` contiene `--shard-count 5`;
  il timeout della parte è uguale a quello della baseline.
- `pin_rebalance_document(old, current, jobs, old_jobs)`: il testo corrente
  deve coincidere con quello atteso, i controlli strutturali devono passare e
  il documento restituito è il riepilogo JSON del sorgente, con il digest
  SHA-256 del testo corrente.
- `check_pin_harness(baseline, head)`: i tre script dell'harness coincidono
  byte per byte.

### Oracoli

Dal documento sigillato, senza importare codice di produzione per calcolare il
valore atteso:

- `test_pin_rebalance_expected_matches_the_recorded_workflow_digest`: il
  workflow di `0f38a88` letto da Git, trasformato dalle quattro sostituzioni
  ammesse, ha lo SHA-256 registrato in `workflow_delta.workflow_sha256` di
  `pin-rebalance-20261015.json`.
- `test_pin_rebalance_document_is_the_recorded_green_document`: il documento
  restituito coincide campo per campo con `workflow_delta`.
- Casi negativi: pin non aggiornato, parti a quattro, `--shard-count 4`,
  timeout cambiato, riferimento del candidato errato, modifica estranea al
  workflow, marcatore assente, testi vuoti o non stringa; per i controlli
  strutturali matrice assente o con tipo errato, passo o `with` o `run` di
  tipo errato, timeout booleano; per l'harness byte diversi e percorso
  mancante.

### Limiti

Solo il confronto su testi e strutture già acquisiti. Non legge Git, non legge
file e non esegue processi. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0017.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, insieme di test definitivo) | uscita 1, 24 FAILED (`AttributeError`), 17 PASS | grezza `1684f1d5c289d36a6edbc7d89e641bbd332b13120a320803205818654fbfa410` |
| GREEN | uscita 0, 41 PASS | grezza `d1d73c93dea7c0ad35fe5d6f89d35bb25e1c1c16ae7fcc7a998e6746e83d24d2`; modulo intero: 41 PASS, zero skip |

- Suite degli strumenti di evidenza
  (`reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`):
  1086 PASS, zero skip (erano 1062: 24 casi nuovi).
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`: `PASS_LOCAL_PRECHECK`.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni).
- `validate_evidence_input_drift.py --root .`: PASS, nessuna deriva.
  `sha256sum -c inputs/normative/SHA256SUMS`: PASS, 8/8.
- Guard dell'aggregato `validation-closure` (sette moduli del passo 374 del
  workflow): 659 PASS, 558 sottocasi, 2 skip condizionali: `TEST-INFRA-004`
  richiede Node 20.20.2 e `tsc`, assenti in questa shell. `NOT_EXECUTED` in
  locale, non superati.
- Scanner di supply chain del workflow `ocor-supply-chain`: `NOT_EXECUTED` in
  questa iterazione, perché non esiste un esecutore locale del passo inline e
  questo cambio non introduce dipendenze né file di supply chain. Lo esegue la
  CI.

Modulo `scripts/evidence_tools/rem0017.py`, SHA-256
`e033f343302f4264e225f3a580f60ed7f3cede6ccc457a8d7e34b68fa2736334`;
modulo di test SHA-256
`05e02923c0b6861a7ac13dd70befb34aadea4c0b0db5c3c835c0d396d7569dd9`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 57 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con
SubQ Savant 1.4. Iterazione 57, ciclo 0. Il passaggio di mano si ricontrolla
prima dell'uso: HEAD `8066b25e`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione 1,
il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
tabella dopo la 167 fra quelle classificate PORT e con sorgente presente, cioè
la riga 168 `rem0017-realign-20261009/phase2.py`, con digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette righe
`ops`, verifica della presenza di ciascun percorso nella posizione originale
`~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e confronto dello
SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgente

- `rem0017-realign-20261009/phase2.py`, riga 168 dell'inventario, SHA-256
  `d6e1c84899bc5d5aec38872d6c1bd7fa9f31327cbb554af03e441354cb3e1d29`,
  57 righe, 4063 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-realign.log:7310`.
- La classificazione dell'iterazione 10 assegna la riga alla classe PORT:
  «Righe comando, uscita, durata e digest di log prima dei traceback nelle
  qualifiche Fuseki e nelle prove di REM-0017. Conservare il risultato
  parziale come diagnostico, senza contarlo come successo». Il sorgente
  orchestra la seconda fase del riallineamento di REM-0017: esegue comandi
  (SDK TypeScript della base e del candidato, sincronizzazione, bootstrap,
  controllo di salute, campagna del candidato, guasto Fuseki, smontaggio),
  scrive per ogni comando un log e un record con riga di comando, codice di
  uscita, durata e digest del log, accumula i record in `commands.json`,
  aggiorna `progress.json` e `completed.json`, e nel `finally` smonta lo stack
  e rietichetta Fuseki. Restano fuori l'avvio dei processi, le variabili
  d'ambiente, le credenziali, la lettura e scrittura dei file, lo spostamento
  delle directory, la gestione dello stack e Docker.

### Port

Modulo `scripts/evidence_tools/rem0017.py`. Solo la trasformazione da valori
già osservati al documento; nessun processo, nessun file, nessun Git,
nessuna scrittura.

- `run_record(label, command, exit_code, duration_seconds, log)`: il record
  del sorgente, con `label`, `command` normalizzato a lista, `exit_code`,
  `duration_seconds` normalizzato a numero in virgola mobile e `raw_sha256`
  calcolato sui byte del log.
- `run_error(record)`: `None` per un comando riuscito, altrimenti il messaggio
  `label + ' failed'` del sorgente; il record resta conservato come
  diagnostico e non vale come successo.
- `run_document(records)`: il testo di `commands.json`, cioè la lista dei
  record in JSON con indentazione 2, chiavi ordinate e LF finale.
- `progress_document(stage, started_at)`: il testo di `progress.json` scritto
  prima del comando, con `stage` e `started_at`.
- `finished_document(finished_at)`: il testo finale di `progress.json`, con
  `stage` `FINISHED_PHASE2` e `finished_at`.
- `completion_document(error=None)`: il testo di `completed.json`,
  `{"status": "PASS"}` senza errore e `{"status": "FAIL", "error": ...}` con
  l'eccezione del sorgente.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_run_record_is_the_source_record`: i cinque campi trascritti dalle righe
  17–18, con il digest calcolato a parte sui byte del log.
- `test_run_document_is_the_source_commands_document`: il testo coincide con
  `json.dumps(records, indent=2, sort_keys=True)` più LF, e si rilegge nella
  lista dei record.
- `test_run_document_keeps_a_failed_record_as_diagnostic`: un comando fallito
  resta nel documento con il suo codice, durata e digest, e `run_error`
  restituisce il messaggio, non `None`.
- `test_progress_documents_are_the_source_texts` e
  `test_completion_documents_are_the_source_texts`: i quattro testi trascritti
  dalle righe 13, 49, 51 e 57.
- Casi negativi: `label` vuota, non stringa o `None`; `command` non sequenza,
  vuota o con elementi non stringa; `exit_code` booleano, stringa o float;
  `duration_seconds` booleano, negativo, NaN, infinito o stringa; `log` non
  `bytes`; record con campi mancanti, in più, non mapping o digest non
  esadecimale minuscolo; `records` non lista o con un elemento malformato;
  `stage` vuoto o non stringa; istante booleano o non finito; `error` che non è
  un'eccezione.

### Limiti

Riproduce soltanto la trasformazione dei record e dei documenti di stato su
dati già osservati. Non avvia comandi, non legge né scrive file, non tocca
l'ambiente, le credenziali o Docker: i risultati sono diagnostici, senza
credito di qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0017.py --tb=short`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, insieme di test definitivo) | uscita 1, 30 FAILED (`AttributeError`), 41 PASS | grezza `f44c9badffb3a358397ea3bf40ff6e0f7cce764618675af07bb69f5edf11b7a0` |
| GREEN | uscita 0, 71 PASS | grezza `1dda39b33b4de1d0ea6dab39385ba3656ca17007d013692d0b1a170985c18a6c`; modulo intero: 71 PASS, zero skip |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1116 PASS, zero skip (erano 1086: 30 casi nuovi; uscita grezza
  `c4b6466ec917495ba793aa336ffa3dcb0ac38a05abcd893b433a479dc1cce6af`).
- `ruff 0.13.1` sui due file: PASS. `mypy --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip condizionali: `TEST-INFRA-004`
  richiede Node 20.20.2 e `tsc`, assenti in questa shell. `NOT_EXECUTED` in
  locale, non superati. Uscita grezza
  `fdb38c9bff9358740713dff42805d6491c3dca4d76620b1bdbfa7f35bcb0c24c`.
- Scanner di supply chain del workflow `ocor-supply-chain`, eseguito in
  locale estraendo il passo inline: PASS, zero finding bloccanti, tre
  finding sospesi dalla decisione `REM-0019-SEALED-SYNTHETIC-SECRET-SCANNER`.
  Uscita grezza
  `8de31aecc5be33dca62ae794d61cb575cf47a8120f3620974f46b389bc1434b3`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0017.py`, SHA-256
`4b81660f377f988b04f51d2079843f698e70a5c16a007ea129a0c620a24df50a`;
modulo di test SHA-256
`6913baad86e9ee935f70990c0327f0379ef871ff7febc082330d524919e4b9b6`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 58 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 58, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `7d7857f9`, worktree pulito e allineato al
remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
tabella dopo la 168 fra quelle classificate PORT e con sorgente presente. La
riga 173 `rem0019-resume-20261012-attempt5/modules.py` è già coperta
dall'iterazione 17; la riga 174
`repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py` è la prima
non coperta, con digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgenti

- `rem0019-resume-20261012-attempt5/modules.py`, riga 173 dell'inventario,
  SHA-256 `db2b698aa012d4228dcceb62b3f2316b8a5c6b31be7642b01eb1403c327371b1`,
  presente nella posizione originale con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:28984`.
  - La classificazione dell'iterazione 10 raggruppa la riga con le righe 158 e
    270: «Ordine effettivo, tempi, conteggi, residui e stato per modulo o
    isolato. I progressivi alimentano i confronti di REM-0019». L'iterazione 17
    ha portato il comportamento comune alle copie della riga 158
    (`module_case_times`, `module_alignment`, `resource_residue`,
    `module_progress`, `modules_done`, `run_limit`, `run_command`,
    `run_result`).
  - Confronto con la copia `rem-0019-marker/modules.py`: due sole differenze,
    entrambe di orchestrazione. La riga 26 aggiunge il glob di `rem-0019-r1`;
    le righe 64–65, dopo un ordine fallito, escono invece di proseguire. Il
    calcolo puro è identico: nessun port nuovo per questa riga.
- `repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py`, riga 174
  dell'inventario, SHA-256
  `8e7181f15726636732a96a14933a6f20cb3d092f74a4e8a8027493fc14ae56df`,
  8 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:26688`.
- La classificazione dell'iterazione 10 assegna la riga 174 alla classe PORT:
  «Confronto di identità locale di Fuseki e osservazioni RED sulla receipt nei
  due cicli di 0049». Il sorgente legge il lock dei servizi, trova la voce
  `fuseki`, compone `sha256:` più `build.output_sha256`, confronta con
  l'identità osservata di `ocor/jena-fuseki:6.2.0`, stampa il documento ed esce
  0 o 1. Restano fuori l'esecuzione di Docker e della shell.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `fuseki_expected_image_id(lock)`: valida il lock (mappa con `services` lista
  non vuota; per ogni voce `id` stringa non vuota e `build` mappa con
  `output_sha256` esadecimale minuscolo di 64 caratteri), esige una sola voce
  `fuseki` e restituisce `sha256:` più il suo digest. Una voce mancante o
  duplicata è rifiutata invece del primo elemento di `next` o di uno
  `StopIteration`.
- `fuseki_identity(lock, observed)`: `observed` è l'uscita già catturata di
  `docker image inspect … --format '{{.Id}}'`, ripulita dal chiamante: stringa
  non vuota senza spazi. Restituisce il documento con `status` `PASS` o `FAIL`,
  `expected_image_id`, `observed_image_id` e `scope`
  `READ_ONLY_ARTIFACT_ID; not an executed bootstrap`.
- `fuseki_identity_document(identity)`: valida il documento chiuso (quattro
  campi esatti, `status` in `PASS`/`FAIL` coerente con l'uguaglianza dei due
  identificativi, `scope` uguale alla costante) e lo serializza con
  `json.dumps(indent=2, sort_keys=True)` più LF, come `print`.
- `fuseki_identity_exit_code(identity)`: 0 per `PASS`, 1 per `FAIL`, dopo la
  stessa validazione.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_fuseki_expected_image_id`: il digest atteso dal lock di esempio e una
  seconda impronta, con la forma `sha256:<64 esadecimali>`.
- `test_fuseki_identity`: i due documenti, `PASS` con osservazione uguale e
  `FAIL` con osservazione diversa.
- `test_fuseki_identity_document` e `test_fuseki_identity_exit_code`: il testo
  canonico e i codici 0 e 1.
- `test_fuseki_identity_matches_the_source_expressions`: l'oracolo trascrive
  `next(s for s in lock['services'] if s['id'] == 'fuseki')`,
  `'sha256:' + entry['build']['output_sha256']`, il confronto,
  `json.dumps({...}, indent=2, sort_keys=True)` e
  `sys.exit(0 if observed == expected else 1)`. Su due lock e tre
  osservazioni ciascuno confronta documento, testo e codice.
- Casi negativi: lock non mappa, `services` assente, vuota o non lista; voce
  non mappa; `id` assente, non stringa o vuoto; `build` assente o senza
  `output_sha256`; digest maiuscolo, corto, non esadecimale o non stringa;
  voce `fuseki` assente o duplicata; osservazione non stringa, vuota o con
  spazi; documento con campi mancanti o in più, `status` non ammesso o
  incoerente, identificativi vuoti, `scope` diverso.

### Limiti

Non esegue Docker, non legge il lock né il repository e non attesta la
provenienza dell'identità osservata. Il ripristino dell'etichetta governata di
Fuseki è un'operazione d'ambiente, fuori dal port. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'fuseki' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError`, 221 deselected | grezza `3665a8c3ceec01021491f2e1790acef1321be8ee7e1c68c985cde3e02414876b` |
| GREEN | uscita 0, 226 PASS | grezza `96a54af23720cd4218904c7a07ae5e8f77d93a43ff995947c85aa20b7d3d904b`; modulo intero: 226 PASS, zero skip |

Due esecuzioni intermedie sono fallite per aspettative errate dei test nuovi
(`status` non aggiornato in una copia e LF finale mancante nel confronto con
`print`), corrette senza toccare il modulo di produzione.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1121 PASS, zero skip (uscita grezza
  `553494f4ef1b7c1a8936706f24ea86bee0ce76074c4b3832ad8cdf0e3eb012c0`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip condizionali: `TEST-INFRA-004`
  richiede Node 20.20.2 e `tsc`, assenti in questa shell. `NOT_EXECUTED` in
  locale, non superati. Uscita grezza
  `d41a65c0e6773d3823af74ce9bfd0903c760fdbc09353f0819b91bf394bb3468`.
- Scanner di supply chain del workflow `ocor-supply-chain`, eseguito in
  locale con il modulo portato `scripts/evidence_tools/supply_chain.py`:
  PASS, zero finding bloccanti, tre finding sospesi dalla decisione
  `REM-0019-SEALED-SYNTHETIC-SECRET-SCANNER`. Uscita grezza
  `8de31aecc5be33dca62ae794d61cb575cf47a8120f3620974f46b389bc1434b3`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK, uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`739981bc68cfc130a7516538acfb98067c42633ce476da82f18cbf8e8caf4bdb`;
modulo di test SHA-256
`3fd3c2fe381335ae857be9f70838ca8ee2d2ff9d7b82f020a0f367927677b051`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è ancora
aperto, la campagna qualificante si esegue quando l'unità è completa. Nessun
credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 59 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 59, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `ee6b863f`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la successiva della
tabella dopo la 174 fra quelle classificate PORT e con sorgente presente. La
riga 175 `repair0049c8/red_probe.py` è la successiva del gruppo `174–175` della
classificazione, presente in posizione originale con digest coincidente.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Tredici assenze sono quelle già coperte dalle fonti
alternative dichiarate all'iterazione 10; la quattordicesima è la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgenti

- `repair0049c8/red_probe.py`, riga 175 dell'inventario, SHA-256
  `fe9353cdfc0ebbb5fd89a3a42c92fcabe9fc0ad0880dab7eff5b6b569b6c5d82`,
  31 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `evidence/G4/OCOR-DEV-0049.json:1238`.
- La classificazione dell'iterazione 10 assegna il gruppo `174–175` alla classe
  PORT: «Confronto di identità locale di Fuseki e osservazioni RED sulla
  receipt nei due cicli di 0049». Il sorgente carica il compose del PoC,
  estrae il contenuto dell'agente ops, lo scrive in un file temporaneo e lo
  importa, costruisce il documento di memoria e il gate di recovery, definisce
  sei receipt (canonica, scambio centrale, id estraneo non finale, omissione,
  aggiunta, duplicazione), chiama per ciascuna
  `agent.receipt_checkpoint_inconsistencies(receipt, memory)` e stampa il
  documento con il percorso dell'albero. Restano fuori la lettura del compose,
  la scrittura e l'import del modulo dell'agente, l'esecuzione dell'agente di
  0049 e la stampa del percorso: richiedono il codice di produzione e il
  filesystem temporaneo.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `receipt_event_ids_digest(ids)`: porta
  `hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()`.
  `ids` è una lista di stringhe non vuote, eventualmente vuota; il testo JSON
  mantiene `ensure_ascii=True` e i separatori compatti del sorgente.
- `receipt_case_event_ids(sealed)`: porta la mappa `cases`: `canonical` è la
  lista sigillata, `addition` la estende con `evt-del-d`, gli altri quattro
  casi sono le liste fisse del sorgente, indipendenti dal valore sigillato. I
  valori coincidono con quelli del sorgente; l'identità delle liste no.
- `receipt_probe_memory(sealed)`: porta il documento `memory`: stato
  `PRESENT`, tre voci di journal a epoch 9 con ultimo evento `evt-del-c` e il
  digest della lista sigillata, epoch di cancellazione allineate e due item
  vivi. Come nel sorgente, `entries`, le epoch e `last_event_id` sono valori
  fissi e solo il digest dipende dalla lista sigillata.
- `receipt_probe_gate()`: porta il documento `gate`: il controllo di deriva o
  epoch stantia e il watermark passano sui conteggi allineati. Ogni chiamata
  restituisce una struttura nuova, così il chiamante non può mutare il valore
  condiviso.

Ogni funzione rifiuta con `ValueError` un valore che il sorgente avrebbe
lasciato fallire più tardi (per esempio un elemento non stringa o vuoto): è
l'errore tipizzato del modulo, non un allentamento.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_receipt_event_ids_digest`: il digest indipendente di più liste,
  compresa quella vuota e una con caratteri non ASCII, e i rifiuti.
- `test_receipt_case_event_ids`: la mappa esatta, con `canonical` e
  `addition` che seguono la lista sigillata e gli altri casi fissi, più i
  rifiuti.
- `test_receipt_probe_memory`: il documento esatto con il digest indipendente,
  i valori fissi su un'altra lista e i rifiuti.
- `test_receipt_probe_gate`: il documento esatto, l'uguaglianza fra due
  chiamate, la diversità di oggetto e l'immunità della chiamata successiva
  dalla mutazione della precedente.
- `test_receipt_probe_matches_the_source_expressions`: l'oracolo trascrive la
  lista sigillata, la lambda del digest, i documenti `memory` e `gate` e la
  mappa `cases`. Su quattro liste confronta digest, memoria, gate e casi.

### Limiti

Non esegue l'agente di 0049 né importa codice di produzione, non legge il
compose e non riproduce gli esiti di `receipt_checkpoint_inconsistencies`:
quelli richiedono l'agente reale. Il gate e la memoria sono i valori fissi di
una sola scena del probe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'receipt' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 5 FAILED con `AttributeError`, 226 deselected | grezza `80caf81d3cc7d2080052ddd3f4bbe9c9d1d2489424a6cb977401295c09e64e19` |
| GREEN | uscita 0, 5 PASS | grezza `e6b5766db8d57e115784e93d3f49c5733c1d1d123bd27556fe34cc6ef712b3c4`; modulo intero: 231 PASS, zero skip |

La RED è registrata prima di una correzione di solo stile nel test nuovo
(`lambda` assegnata sostituita da `def`, segnalata da ruff): il comportamento
non cambia e la GREEN qui sopra è quella dopo la correzione.

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1126 PASS, zero skip (uscita grezza
  `085bb311157fe5c1af1331c221730f51d877ee3bc616f35cfab8f47bbf5f4238`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
  `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow più il modulo del budget di partizione di 0049): 662 PASS, 558
  sottocasi, 2 skip condizionali: `TEST-INFRA-004` richiede Node 20.20.2 e
  `tsc`, assenti in questa shell. `NOT_EXECUTED` in locale, non superati.
  Uscita grezza
  `a2650e015cbcbd8b00b23259a6e1b74e8a0f39f2010635faa725f087aa057d6a`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`1660e303a231c7c9554e74271b76f66c744b369f5ac05dece05e53cf4a6327ed`;
modulo di test SHA-256
`a5d8f9add623395375970b6b20be151beb6b2673e03fd161175bea64ec5eb4a3`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 60 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 60, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `26cf59e7`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: una riga del gruppo
`280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 286
`rem-0063/cycle11/role_scan_cycle11.py`, che prosegue il port dei confronti
sui record. I numeri di riga dell'inventario sono quelli di riga di questo
dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 59: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 23 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle11/role_scan_cycle11.py`, riga 286 dell'inventario, SHA-256
  `81e7a6fa12c51817d443782a168aa42f66e0910690dbe50b62873d3d3dda7119`,
  175 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:3977`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il sorgente
  legge il record JSON e l'head dalla riga di comando, confronta fatti che il
  record enuncia in più punti (implementatore elencato nei ruoli, fornitori
  esclusi dalla verifica, storia della revisione preventiva, claim, stato,
  allineamento del ciclo 11 con le decisioni del ciclo 10) e stampa il numero
  di campi confrontati e gli errori. Restano fuori la lettura del file e
  dell'argomento, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle11(record, head)`: porta l'intero confronto di `main`. Il
  chiamante fornisce il record già decodificato e l'head; il risultato è la
  mappa `{"head", "compared_fields", "errors"}` con lo stesso conteggio e gli
  stessi messaggi del sorgente.
- Costanti `CYCLE11_CODE_HEAD`, `CYCLE11_ARGV_REQUEST` e
  `CYCLE11_INOTIFY_REQUEST`, con i valori del sorgente.
- Aiuti privati `_scan_string`, `_scan_mapping`, `_scan_list`, `_scan_field`,
  `_scan_mappings`, `_scan_strings`, `_scan_same` e `_scan_applied`: validano
  la forma prima dell'uso e riproducono il confronto `left != right` con la
  formattazione `{label} disagrees: {left!r} != {right!r}`.

Ogni funzione rifiuta con `ValueError` un valore che il sorgente avrebbe
lasciato fallire più tardi (per esempio una lista di elementi non oggetto, una
chiave obbligatoria assente o un fornitore non stringa): è l'errore tipizzato
del modulo, non un allentamento.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_role_scan_cycle11`: su un record sintetico che soddisfa ogni confronto
  verifica `errors` vuoto, il conteggio uguale a quello dell'oracolo e le tre
  costanti.
- `test_role_scan_cycle11_rejects_malformed_input`: record non oggetto, vuoto
  o privo delle chiavi usate, head non stringa, elenco dei ruoli con elemento
  non oggetto, voce di storia senza i campi del revisore, decisione applicata
  con identificativo non stringa.
- `test_role_scan_cycle11_matches_the_source_expressions`: l'oracolo
  trascrive il sorgente e, su undici mutazioni (modello dell'implementatore,
  elenco degli esclusi, flag di riserva, esito della revisione, claim, stato,
  code head, commit della richiesta, ordine delle decisioni, esito della
  campagna RED, codice del diff) e su un head errato, confronta conteggio ed
  errori con il port.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 231 deselected | grezza `69be10ed5dc51c20858b7bfd4221c6c7d39d4d4b84e5c74bb2bd95cd83d1996a` |
| GREEN | uscita 0, 3 PASS | grezza `1a2e5543d9d2a9c25c431b5dc6081f6253776fbe114df6ab2a2ad8029784c6e4`; modulo intero: 234 PASS, zero skip (`00081e4b9528b2d7c152675df7f55c096829e512dbcc4653ac799de7a04eba7f`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1129 PASS, zero skip (uscita grezza
  `b715e1e36b40bc24ca26613cc8cb675ce3f5d44f55d36ff073d6a118c8b899cf`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS
  (uscita grezza
  `279d7378da166ca4e87804c1ebf5c94e2e89c38977b7bb1a6a1774a71912dced`).
- `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK (uscita grezza
  `6d63331489f40ccebf20bf72389c32b4aa98391e48caba41ee134ddedbb6954b`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow più `test_ocor_dev_rem_0063_partition_budget.py`), con Node 20.20.2
  e TypeScript 7.0.2 della toolchain locale nel PATH: 664 PASS, 558 sottocasi,
  zero skip (uscita grezza
  `e6dc4fb0289d14686160926f7b543ca7659425ce25354185114ffb50f445706b`).
  Senza Node nel PATH restano due skip condizionali (`TEST-INFRA-004`), come
  all'iterazione 59: `NOT_EXECUTED`, non superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`c50a3cf6f09da16dd2ec20d43b40b38c41fbe8d7b89ee1af585f3463f91f721e`;
modulo di test SHA-256
`5321b4216375ee2bb8286a49855e99aa84791c21f54a94e897a947118796eb56`.

Correzione di citazione, senza cambiamento di comportamento: il primo commit
di questa iterazione indicava la sorgente come «riga 176», cioè l'indice di
tabella, mentre il record numera le righe dell'inventario con il numero di
riga del dossier. Le citazioni nel docstring del modulo e del test sono
corrette in «riga 286»; i due digest qui sopra sono quelli dopo la correzione.
I tre test del port restano PASS (uscita grezza
`3abcc21ae44dac7dd3239b256b4d2cfe6fc267566a5b39f2a251d8a88ab2e53c`) e il
modulo intero resta 234 PASS (`d205626b6ded1fd63fe9137937c7c110fb6e384255cace38d04aff44e9b5af7e`).

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 61 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 61, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `a0a86c28`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 287
`rem-0063/cycle12/role_scan_cycle12.py`, che prosegue il port dei confronti
sui record. I numeri di riga dell'inventario sono quelli di riga di questo
dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 60: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 23 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle12/role_scan_cycle12.py`, riga 287 dell'inventario, SHA-256
  `fe35ddddbf5ce27a174e2958281c356edaaf6eed2e74ab5670fb406cea184ae1`,
  139 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4004`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il sorgente
  legge il record JSON dalla riga di comando, confronta fatti che il record
  enuncia in più punti (implementatore elencato nei ruoli, commit del
  fingerprint, fornitore escluso, ruoli e storia della revisione preventiva,
  claims, stato, blocco del ciclo 12 e allineamento del ciclo 11) e stampa il
  numero di campi confrontati e gli errori. Restano fuori la lettura del file e
  dell'argomento, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle12(record)`: porta l'intero confronto di `main`. Il chiamante
  fornisce il record già decodificato; il risultato è la mappa
  `{"compared_fields", "errors"}` con lo stesso conteggio e gli stessi messaggi
  del sorgente. Non prende un head, perché il sorgente non ne legge alcuno.
- Costanti `CYCLE12_REQUEST`, `CYCLE12_REVIEWED`, `CYCLE12_OUTCOME`,
  `CYCLE12_FINGERPRINT`, `CYCLE12_GREEN` e `CYCLE12_PRODUCTION_BRANCH`, con i
  valori del sorgente.
- Riusa gli aiuti `_scan_*` già presenti per il ciclo 11: validano la forma
  prima dell'uso e riproducono il confronto `left != right` con la formattazione
  `{label} disagrees: {left!r} != {right!r}`.

Ogni funzione rifiuta con `ValueError` un valore che il sorgente avrebbe
lasciato fallire più tardi (per esempio una lista di elementi non oggetto, una
chiave obbligatoria assente, un fornitore non stringa o un `scope` non
stringa): è l'errore tipizzato del modulo, non un allentamento.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_role_scan_cycle12`: su un record sintetico che soddisfa ogni confronto
  verifica `errors` vuoto, il conteggio uguale a quello dell'oracolo e le sei
  costanti.
- `test_role_scan_cycle12_rejects_malformed_input`: record non oggetto, vuoto o
  privo delle chiavi usate, elenco dei ruoli con elemento non oggetto, fornitori
  esclusi con elemento non stringa, storia senza `request_id`, voce del
  revisore top-level senza i campi usati, claims non oggetto, `green` non
  oggetto, richiesta assente dalla storia dei ruoli o da quella top-level,
  `scope` non stringa.
- `test_role_scan_cycle12_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su quattordici mutazioni (modello dell'implementatore, scope
  senza green, commit del fingerprint, flag di riserva, fornitori esclusi,
  esito della storia nei ruoli, head della storia top-level, modello del
  revisore top-level, claim, stato, esito del blocco del ciclo 11, commit green
  del ciclo 12, code head del ciclo 11, codice del diff), confronta conteggio
  ed errori con il port.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan_cycle12' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 234 deselected | grezza `e10a7be1136329a453dc35a81278b17c8701e4b093bc9c68dcd09f167b35241b` |
| GREEN | uscita 0, 3 PASS | grezza `746d0f72d9e9cc4f418f06e9aa7350ee521199f60cad04dd6197890d61afdf52`; modulo intero: 237 PASS, zero skip (`092df429db016e536d8d7750b9b7a4746c8612f519f9c89a2f428da39852c3b3`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1132 PASS, zero skip (uscita grezza
  `6809634dfb885a519d12f6e02fc0843aeb98047a1f1d230637d04401ea8f2621`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow più `test_ocor_dev_rem_0063_partition_budget.py`), con Node 20.20.2
  e TypeScript 7.0.2 della toolchain locale nel PATH: 664 PASS, 558 sottocasi,
  zero skip (uscita grezza
  `7dcfde8364784d86675ee61aad1a69c9efe0d97dc509a4c598c1f18eec1817b4`).
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`56c15ffc3388e5debebf692b8e65669bd9087fc452ceb8cca70486db926ffa98`;
modulo di test SHA-256
`7a87aa77930627cf3a7382d3b5dd225b087e698212d7f0b88dd98f5eeaed75a4`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 62 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 62, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `59e1824e`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 288
`rem-0063/cycle12/role_scan_cycle12_review.py`, che prosegue il port dei
confronti sui record. I numeri di riga dell'inventario sono quelli di riga di
questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle12/role_scan_cycle12_review.py`, riga 288 dell'inventario,
  SHA-256
  `da00cc69e6c8bb8abd4558392267a0d59e7eac1d14a99328cb856e9a825c8db5`,
  181 righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4031`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente è il successore del precedente dopo la disposizione della revisione
  del ciclo 12: legge il record JSON dalla riga di comando, confronta fatti che
  il record enuncia in più punti (implementatore elencato nei ruoli, revisore e
  storico prima della disposizione, verifier e limiti di indipendenza,
  fornitori esclusi, storia della revisione preventiva, claims, stato, blocco
  del ciclo 12 con la sua disposizione, allineamento del ciclo 11) e stampa il
  numero di campi confrontati e gli errori. Restano fuori la lettura del file e
  dell'argomento, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle12_review(record)`: porta l'intero confronto di `main`. Il
  chiamante fornisce il record già decodificato; il risultato è la mappa
  `{"compared_fields", "errors"}` con lo stesso conteggio e gli stessi messaggi
  del sorgente. Non prende un head, perché il sorgente non ne legge alcuno.
- Costanti `CYCLE12_REVIEW_REQUEST`, `CYCLE12_REVIEW_REVIEWED`,
  `CYCLE12_REVIEW_OUTCOME`, `CYCLE12_REVIEW_REQUEST_11`,
  `CYCLE12_REVIEW_REVIEWED_11`, `CYCLE12_REVIEW_OUTCOME_11`,
  `CYCLE12_REVIEW_FINGERPRINT`, `CYCLE12_REVIEW_GREEN`,
  `CYCLE12_REVIEW_CODE_HEAD`, `CYCLE12_REVIEW_CODE11`,
  `CYCLE12_REVIEW_SCHEMA_RED`, `CYCLE12_REVIEW_PRODUCTION_BRANCH` e
  `CYCLE12_REVIEW_SCHEMA_COMMIT`, con i valori del sorgente.
- Riusa gli aiuti `_scan_*` già presenti: validano la forma prima dell'uso e
  riproducono il confronto `left != right` con la formattazione
  `{label} disagrees: {left!r} != {right!r}`.

Ogni funzione rifiuta con `ValueError` un valore che il sorgente avrebbe
lasciato fallire più tardi (per esempio una lista di elementi non oggetto, una
chiave obbligatoria assente, un limite di indipendenza non stringa o un blocco
del ciclo 12 mancante): è l'errore tipizzato del modulo, non un allentamento.

### Oracoli

Dal corpo del sorgente, senza importare codice di produzione:

- `test_role_scan_cycle12_review`: su un record sintetico che soddisfa ogni
  confronto verifica `errors` vuoto, il conteggio uguale a quello dell'oracolo
  e le dodici costanti.
- `test_role_scan_cycle12_review_rejects_malformed_input`: record non oggetto,
  vuoto o privo delle chiavi usate, elenco dei ruoli con elemento non oggetto,
  fornitori esclusi con elemento non stringa, storia senza `request_id`, voce
  del revisore top-level senza i campi usati, claims non oggetto, `green` non
  oggetto, richiesta assente dalla storia dei ruoli o da quella top-level,
  `scope` non stringa, limiti di indipendenza non stringa, `schema_graph` non
  oggetto, `drift` non oggetto, `git_diff_check` non oggetto.
- `test_role_scan_cycle12_review_matches_the_source_expressions`: l'oracolo
  trascrive il sorgente e, su diciotto mutazioni (agente dell'implementatore,
  scope senza green, commit del fingerprint, flag di riserva, stato del
  revisore, fornitore dello storico, fornitori esclusi, esito della storia nei
  ruoli, head della storia top-level, modello del revisore top-level, claim,
  stato, esito del blocco del ciclo 11, commit green del ciclo 12, sha del RED
  dello schema, conteggio della deriva nella disposizione, code head del ciclo
  11, codice del diff), confronta conteggio ed errori con il port.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan_cycle12_review' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 237 deselected | grezza `30bec2d338eed4818fbdcb375dfd5140ee2dc4e88929624172380fdff6ae8771` |
| GREEN | uscita 0, 3 PASS | grezza `3cfb0893bd95d6de7ea483f88258db004dd982b8913aaad16ae7cb7e2ca47669`; modulo intero: 240 PASS, zero skip (`23d8c66a3d92f495035fa8b5c6c2f895680f11cc760315d6f5f0f1f3e8d862ee`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1135 PASS, zero skip (uscita grezza
  `262f3368b75fe48f5650f5b1c344834dd007bc5799cde24911b3070fa36ec440`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow), con Node 20.20.2 e TypeScript 7.0.2 della toolchain locale nel
  PATH: 661 PASS, 558 sottocasi, zero skip (uscita grezza
  `b789f54795ce30fac26c82f69c9dc20c9ec936f1107dcd289a823404f4bf0358`).
  Senza la toolchain nel PATH due casi si saltano per infrastruttura
  (TypeScript assente, Node 22 invece di 20.20.2) e il conteggio scende a
  659 PASS con 2 skip.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`a072434fa1a73c913327b824c7ba2e2a6d476997477a38fba70b9053d489eb42`;
modulo di test SHA-256
`519a82957fdf504b8201565b95e8d1e33e9fa41984e67e677b09a8db47e93cc4`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 63 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 63, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `fbfbd0a0`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 289
`rem-0063/cycle12/role_scan_cycle12c.py`, che prosegue il port dei confronti
sui record. I numeri di riga dell'inventario sono quelli di riga di questo
dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle12/role_scan_cycle12c.py`, riga 289 dell'inventario, SHA-256
  `6a0fc24d6d67c3661113da0d58c980da41266ba16a0f28f1ac980ef65b5e4041`, 291
  righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:4058`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente è il successore del precedente dopo l'allineamento `cycle12c` del
  record: legge dalla riga di comando il record JSON, un head e la radice del
  repository, confronta fatti che il record enuncia in più punti (implementatore
  elencato nei ruoli, revisore e storico, verifier e limiti di indipendenza,
  fornitori esclusi, storia della revisione preventiva, claims, stato, blocco
  del ciclo 12 con disposizione e campagna, allineamento del ciclo 11,
  precheck dell'allowlist, controllo dei commit di esecuzione, deriva, scansione
  delle celle e tabella dell'autocontrollo), legge il record di riqualifica e il
  log conservato del controllo, controlla l'esistenza di sedici percorsi e
  stampa il numero di campi confrontati e gli errori. Restano fuori la lettura
  dei file e degli argomenti, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle12c(record, *, regression, regression_sha256, existing_paths, preserved_stdout_sha256)`:
  porta l'intero confronto di `main`. Il chiamante fornisce il record già
  decodificato, il record di riqualifica già decodificato, i digest dei byte dei
  due file che il sorgente legge e l'insieme dei percorsi del repository che
  esistono come file regolari. Il risultato è la mappa
  `{"compared_fields", "errors"}` con lo stesso conteggio e gli stessi messaggi
  del sorgente, nello stesso ordine. Non prende un head, perché il sorgente lo
  stampa soltanto.
- Costanti `CYCLE12C_REQUEST`, `CYCLE12C_REVIEWED`, `CYCLE12C_OUTCOME`,
  `CYCLE12C_REQUEST_11`, `CYCLE12C_REVIEWED_11`, `CYCLE12C_OUTCOME_11`,
  `CYCLE12C_CAMPAIGN`, `CYCLE12C_GREEN`, `CYCLE12C_CODE_HEAD`, `CYCLE12C_CODE11`,
  `CYCLE12C_PRODUCTION`, `CYCLE12C_SCHEMA_RED`, `CYCLE12C_SCHEMA_COMMIT`,
  `CYCLE12C_CHECK_HEAD`, `CYCLE12C_CHECK_STDOUT`, `CYCLE12C_DRIFT_STDOUT`,
  `CYCLE12C_PLAN_LOG`, `CYCLE12C_CELL_STDOUT`, `CYCLE12C_FROZEN`,
  `CYCLE12C_ALLOWLIST`, `CYCLE12C_REGRESSION`, `CYCLE12C_REGRESSION_ID`,
  `CYCLE12C_REGRESSION_SHA`, `CYCLE12C_DECISION`, `CYCLE12C_DISPOSITION`,
  `CYCLE12C_DISTINCT_ID` e `CYCLE12C_SIXTEEN`.
- Ogni valore malformato che il sorgente avrebbe fatto fallire più tardi
  (record o documento non oggetto, campo assente o del tipo sbagliato, digest o
  percorso non stringa, voce della storia o della tabella non oggetto) qui
  solleva `ValueError`, l'errore tipizzato del modulo. I due digest sono
  controllati come 64 cifre esadecimali minuscole prima del confronto.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle12c`: su un record sintetico che soddisfa ogni
  confronto, con i fatti esterni sintetici, verifica `errors` vuoto, il
  conteggio uguale a quello dell'oracolo e le ventiquattro costanti.
- `test_role_scan_cycle12c_rejects_malformed_input`: record non oggetto, vuoto o
  privo delle chiavi usate; record di riqualifica non oggetto; digest vuoto, non
  esadecimale, di 63 o 65 caratteri, maiuscolo, non stringa; insieme dei
  percorsi non collezione o con elemento non stringa o vuoto; elenco dei ruoli
  con elemento non oggetto; voce del revisore top-level senza i campi usati;
  elenco delle decisioni non lista.
- `test_role_scan_cycle12c_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su trenta mutazioni (agente e scope dell'implementatore, commit
  del fingerprint, `commit_role`, scope storico, flag di riserva, stato del
  revisore, fornitore dello storico, fornitori esclusi, esito della storia nei
  ruoli, head e modello della storia top-level, claim, stato, esito del blocco
  del ciclo 11, commit green e sha del RED dello schema, stato della deriva,
  stato del controllo distinto, opzione della decisione, stato della richiesta,
  disposizione dei finding P3 e P5, percorsi e head del precheck, conteggi del
  controllo e della deriva, righe e tabella della scansione delle celle),
  confronta conteggio ed errori con il port. Quattro casi mutano i fatti
  esterni: percorso assente, identificativo del record di riqualifica diverso,
  digest dei byte del record di riqualifica diverso, digest del log conservato
  diverso. Ogni mutazione produce almeno un errore.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico e su fatti esterni sintetici. Non riproduce la stampa
né il codice di uscita. Il record sintetico è una sola scena; le mutazioni
coprono un campo per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan_cycle12c' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 240 deselected | grezza `f485f3779a8285fb9ecc3cdce76ab1b137f8301255d50e4fa6b19d0459263775` |
| GREEN | uscita 0, 3 PASS | grezza `8b15f1b2439167f2dbbd801db3153fc80d187fed52d9c3ccc0913de7bb9b5d5f`; modulo intero: 243 PASS, zero skip (`2a17c5cb814ad960390b1dfc9840b838c40480c8fc8e9ee6e04a38f01f64efa3`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1138 PASS, zero skip (uscita grezza
  `1803842e678cdd4f3a47fa546ce042db59a77da49edee91746bb4f24ef2412ac`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 660 PASS, 558 sottocasi, 1 skip (uscita grezza
  `20a0c9add36e7c6eefa8107cf169365b04f0933c6f7e91e0765f1975cc39b1b8`).
  Con `tsc` 7.0.2 della SDK nel PATH lo skip residuo è il caso che richiede
  Node 20.20.2: l'host ha Node 22.24.0, quindi quel caso è `NOT_EXECUTED` per
  infrastruttura, non superato.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`3448257693581edc0302a2652e88b932d3e2ad491707eba249a7188273bcc874`;
modulo di test SHA-256
`8779a4364a6c620decf0140749839b32a4e00a7a0ca7eeed8f81388be34a5706`.

## REM-0075, iterazione 64 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 64, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `37611342`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 291
`rem-0063/cycle13-review-fix-20261120/role-scan.py`, che prosegue il port dei
confronti sui record. I numeri di riga dell'inventario sono quelli di riga di
questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle13-review-fix-20261120/role-scan.py`, riga 291 dell'inventario,
  SHA-256
  `d737d7ff5efa0ded69541d7d266e1a8a74744c0083b24e8c33483edf958803ba`, 70
  righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:1034`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge il record con `git show` dall'argomento head, legge due file
  di revisione preventiva dalla directory del loop ed esegue tre comandi Git,
  poi stampa un riepilogo. Confronta: fornitori e modelli elencati negli
  implementatori; implementatore del ciclo 13 contro ownership e ownership
  contro ruoli; il proprietario del codice; revisore preventivo e verifier
  assegnati con le rispettive voci del record; riserva, limiti di indipendenza,
  fornitori esclusi ed eccezione autorizzata; la storia delle revisioni,
  top-level contro ruoli, compresi revisore, esito, head e identificativi; i
  digest e il contenuto dei due documenti di revisione con il loro campo di
  identità; l'uguaglianza dell'albero del codice del ciclo 13 con l'head, la
  discendenza della baseline di valutazione, il commit storico B1 e l'head del
  log del gate. Restano fuori la lettura dei file e degli argomenti, la stampa e
  il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle13(record, *, design_review, design_review_sha256, pre_campaign_review, pre_campaign_review_sha256, code_tree_returncode, ancestor_returncode, historical_b1_code, gate_trace_head=None)`:
  porta l'intero confronto di `main`. Il chiamante fornisce il record già
  decodificato, i due documenti di revisione preventiva già decodificati con i
  digest dei loro byte, i codici di uscita del diff dell'albero del codice e del
  controllo di antenanza, l'uscita di `rev-parse` del commit storico B1 e,
  quando il record ha una ricevuta del gate, l'head letto dal suo log locale.
  Il risultato è la mappa `{"compared_fields", "errors"}` con lo stesso
  conteggio e gli stessi errori del sorgente
  (`{"where", "actual", "expected"}`), nello stesso ordine.
- Costanti `CYCLE13_RECORD_PATH`, `CYCLE13_DESIGN_REVIEW`,
  `CYCLE13_PRE_CAMPAIGN_REVIEW`, `CYCLE13_PROVIDERS`, `CYCLE13_MODELS`,
  `CYCLE13_ROLE_ASSIGNMENTS`, `CYCLE13_OWNER`, `CYCLE13_OWNER_KEYS`,
  `CYCLE13_IMPLEMENTER_KEYS`, `CYCLE13_IDENTITY_KEYS` e `CYCLE13_B1_COMMIT`,
  con i valori del sorgente.
- Ogni valore malformato che il sorgente avrebbe fatto fallire più tardi
  (record o documento non oggetto, chiave obbligatoria assente, voce della
  storia senza identificativo, codice di uscita non intero o booleano, digest o
  percorso non stringa) qui solleva `ValueError`, l'errore tipizzato del modulo.
  I due digest sono controllati come 64 cifre esadecimali minuscole prima del
  confronto.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle13`: su un record sintetico che soddisfa ogni
  confronto, con i fatti esterni sintetici, verifica `errors` vuoto, il
  conteggio uguale a quello dell'oracolo e le costanti.
- `test_role_scan_cycle13_rejects_malformed_input`: record non oggetto, vuoto o
  privo delle chiavi usate; documenti di revisione non oggetto; digest vuoto,
  non esadecimale, di 63 o 65 caratteri, maiuscolo, non stringa; codici di
  uscita booleani, stringa, float o assenti; percorso storico non stringa; head
  del gate assente quando richiesto; voce degli implementatori non oggetto;
  voce della storia top-level senza revisore; identificativo della storia non
  stringa; elenco del revisore pre-campagna non oggetto.
- `test_role_scan_cycle13_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su ventiquattro mutazioni (fornitori degli implementatori,
  modelli dichiarati, implementatore del ciclo 13 contro ownership, revisore e
  verifier assegnati, flag di riserva, limiti di indipendenza, fornitori
  esclusi, modello e fornitore del verifier, storia dei ruoli e top-level,
  conteggi e campi del ciclo 13, ricevuta del gate), confronta conteggio ed
  errori con il port. Quindici casi mutano i fatti esterni: i due documenti, i
  loro digest, i due codici di uscita, il commit storico B1 e l'head del log del
  gate. Ogni mutazione produce almeno un errore.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico e su fatti esterni sintetici. Non riproduce la stampa
né il codice di uscita. Il record sintetico è una sola scena; le mutazioni
coprono un campo per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan_cycle13' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 243 deselected | grezza `20cb0352703f4ffd18e8ef5803cf685c408aad691024d3488bee9a8ac0ffbcf3` |
| GREEN | uscita 0, 3 PASS | grezza `b10792ddc19f76e2f6d735fd41687d08f73795674a91081402417ca5e5556a9b`; modulo intero: 246 PASS, zero skip (`493caee8224a2cfd1ef92e43f9b5e68db8984ac73b59c38e51f7dbc27ec19152`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1141 PASS, zero skip (uscita grezza
  `54ecc0ecd0f9a45a9e3546e37efc626a011c5aaf4297c4f51cadb45e46202d93`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `622102ba923d059c9fb6ccef463248737295bc04334f7e12df368e847ec99621`).
  L'host ha Node 22.24.0 invece di 20.20.2 e `tsc` 7.0.2 non è disponibile in
  questo ambiente: i due skip sono `NOT_EXECUTED` per infrastruttura, non
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`534c21024c89d5ae9d85b6720e2451e204c9b4202753021c345a10aaad882b9b`;
modulo di test SHA-256
`ee19d7966bebf1fcc79068e380d688f82ea42626cf44a5c3acd17773d42abc9a`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 65 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 65, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `7b146f1a`, worktree pulito; lo stato
versionato citava `96615f16`, che il branch ha già superato, e valgono i fatti
del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 293
`rem-0063/cycle9/role_scan_cycle9.py`, che prosegue il port dei confronti sui
record. I numeri di riga dell'inventario sono quelli di riga di questo dossier,
come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle9/role_scan_cycle9.py`, riga 293 dell'inventario, SHA-256
  `ffaac62a4713f12e9e4fffa0bcdc5243c1045617eab22933262c3b50fcc1da6d`, 173
  righe, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:3949`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge dalla riga di comando il record JSON e un head e confronta
  fatti che il record enuncia in più punti: la revisione preventiva con la voce
  dei ruoli e con le costanti del sorgente (identificativo, esito, head
  revisionato, agente, modello, fornitore, riserva, limiti di indipendenza); la
  storia della revisione in testa con quella dei ruoli, compresi duplicati,
  ripetizione della revisione corrente e insieme degli identificativi;
  l'implementatore in testa con l'elenco dei ruoli e le costanti, la presenza
  di una sola voce del ciclo 9 e di almeno due voci DeepSeek; i fornitori
  esclusi, che devono contenere ogni fornitore coinvolto, non OpenAI e i
  quattro richiesti (xAI, Google, DeepSeek, Anthropic); il commit, l'head, i
  commit dei cicli 9 e 8, lo stato, i claim, il controllo del diff del gate
  pre-campagna e quello del gate locale del ciclo 9, e che la revisione del
  ciclo 9 non sia inventata. Stampa head, numero di campi confrontati ed
  errori, ed esce 1 se ce ne sono. Restano fuori la lettura dei file e degli
  argomenti, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle9(record, head)`: porta l'intero confronto di `main`. Il
  chiamante fornisce il record già decodificato e l'head. Il risultato è la
  mappa `{"head", "compared_fields", "errors"}` con lo stesso conteggio e gli
  stessi errori del sorgente, nello stesso ordine. Non legge i metadati della
  scansione, come il sorgente.
- Costanti `CYCLE9_CODE_HEAD`, `CYCLE9_CYCLE8_CODE` e `CYCLE9_REVIEW_ID`, con i
  valori del sorgente.
- Ogni valore malformato che il sorgente avrebbe fatto fallire più tardi
  (record o documento non oggetto, chiave obbligatoria assente, voce di elenco
  non oggetto, voce della storia senza identificativo, digest o percorso non
  stringa, fornitore non stringa, scope della voce del ciclo 9 non stringa) qui
  solleva `ValueError`, l'errore tipizzato del modulo. Il confronto degli head
  resta un confronto di stringhe, come nel sorgente.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle9`: su un record sintetico che soddisfa ogni confronto,
  verifica `errors` vuoto, il conteggio uguale a quello dell'oracolo e le
  costanti.
- `test_role_scan_cycle9_rejects_malformed_input`: record non oggetto, vuoto o
  privo delle chiavi usate; head non stringa o vuoto; voce degli implementatori
  non oggetto; revisore della storia in testa senza le chiavi confrontate;
  gate locale del ciclo 9 non oggetto; elenco dei fornitori esclusi con un
  elemento non stringa.
- `test_role_scan_cycle9_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su ventidue mutazioni (identificativo della revisione, modello
  e riserva del revisore, limiti di indipendenza, head revisionato della storia,
  agente e riserva del revisore della storia, esito della storia nei ruoli,
  storia duplicata, storia dei ruoli svuotata, fornitori esclusi mancanti o con
  OpenAI, fornitore di una voce dei ruoli, scope della voce del ciclo 9 senza
  la frase attesa o senza `cycle 9`, modello dell'implementatore, commit dei
  cicli 9 e 8, claim E1, stato, esito del diff del gate pre-campagna e del gate
  locale), confronta conteggio ed errori con il port; ogni mutazione produce
  almeno un errore. Un head errato produce il solo errore di `argv head`.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'role_scan_cycle9' --tb=line`.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 246 deselected | grezza `8db48635acec9a814210a829a4f5876ab64a58fa1b9ad05b4553198b72974250` |
| GREEN | uscita 0, 3 PASS | grezza `62d602810d99e74dd3e21f007a287b100d57beccaa34f9a5fd0b4d726d7ee114`; modulo intero: 249 PASS, zero skip (`b557c6fb026fbf4a8ef8e0ea67b1124b5ed2863c03bafa640c3efe11b3f4623f`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1144 PASS, zero skip (uscita grezza
  `a68df34d9e517d28f4fe4e2e141f9b2e2c65a6dfd782c148afdeab11660f1ac9`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `5b18764a3ac409af2bbfec2a8c1d4dd48a0c2e610932de4b08d75f5429a6fc46`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `395fab334c13d37e168d7267bcc23af762f38a6ae550161df521368211b8b337`).
  L'host ha Node 22.24.0 invece di 20.20.2 e `tsc` 7.0.2 non è disponibile in
  questo ambiente: i due skip sono `NOT_EXECUTED` per infrastruttura, non
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`25f474fda7aa9150eeea17d1da22760604ee61b9e696c6ffc788bc0cd95d73b7`;
modulo di test SHA-256
`77ebd97a976e5f5af0ff5ffaeab9208d2cffd43f04ad1e474db1e2c37a223c96`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 66 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 66, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `9eb5b8d9`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 280
`rem-0060/iter6/coherence_scan.py`, che apre il gruppo con la scansione di
coerenza dei ruoli del record di REM-0060. I numeri di riga dell'inventario sono
quelli di riga di questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0060/iter6/coherence_scan.py`, riga 280 dell'inventario, SHA-256
  `fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff`, 72
  righe, 4162 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:3060`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge dalla riga di comando il record JSON e confronta fatti che il
  record enuncia in più punti: le chiavi e l'identità degli implementatori con
  i ruoli; il revisore preventivo con la voce dei ruoli e il flag di riserva;
  per ogni richiesta decisa i due commit e digest con gli oggetti Git e con il
  file all'head; i commit di TDD e dell'autocontrollo con la storia dell'head;
  i record correnti delle riqualificazioni previste con il filesystem; e la
  lingua dei testi liberi, con un pattern italiano. Stampa il numero di campi
  confrontati e gli errori, ed esce 1 se ce ne sono. Restano fuori la lettura
  del file e degli argomenti, i comandi Git, il filesystem, la stampa e il
  codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `coherence_scan(record, *, objects, head_files, ancestors, existing_paths)`:
  porta l'intero confronto. Il chiamante fornisce il record già decodificato,
  i byte di ogni `git show <commit>:<percorso>` citato dal record, i byte dei
  file citati presenti all'head, i commit che stanno nella storia dell'head e
  i percorsi esistenti come file regolari. Il risultato è la mappa
  `{"fields_compared", "errors"}` con lo stesso conteggio e gli stessi
  messaggi del sorgente, nello stesso ordine.
- Costanti `COHERENCE_KEYS` e `COHERENCE_ITALIAN`, con i valori del sorgente.
  La condizione del sorgente `"NCP-" not in o[:0]` è sempre vera, perché
  `o[:0]` è la stringa vuota: il port conserva il comportamento effettivo, per
  cui ogni corrispondenza italiana è un errore.
- Aiutanti di validazione `_scan_objects`, `_scan_bytes_mapping` e
  `_scan_names`. Ogni valore malformato che il sorgente avrebbe fatto fallire
  più tardi (record o documento non oggetto, voce di elenco non oggetto,
  chiave obbligatoria assente, commit o digest non stringa, mappa di oggetti
  con chiave che non è una coppia di stringhe o valore non `bytes`, insieme di
  percorsi non collezione o con elemento non stringa) qui solleva
  `ValueError`, l'errore tipizzato del modulo. Le lunghezze di commit e digest
  restano confronti, come nel sorgente.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_coherence_scan`: su un record sintetico che soddisfa ogni confronto,
  con oggetti, file dell'head, storia e percorsi sintetici, verifica `errors`
  vuoto, il conteggio uguale a quello dell'oracolo e la costante delle chiavi.
- `test_coherence_scan_rejects_malformed_input`: record non oggetto; mappa
  degli oggetti non mapping, con chiave che non è una coppia o valore non
  `bytes`; file dell'head non mappati su `bytes`; storia e percorsi non
  collezioni di stringhe; voce degli implementatori, dei ruoli, delle
  richieste decise, del TDD, dell'autocontrollo o delle riqualificazioni non
  del tipo atteso.
- `test_coherence_scan_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su dodici mutazioni del record (chiave in più in un
  implementatore, fornitore dei ruoli, modello del revisore, flag di riserva,
  digest e commit di una richiesta decisa, digest della disposition, percorso
  della richiesta, commit del TDD, commit verde dell'autocontrollo, testo
  italiano, record corrente di una riqualificazione) e quattro mutazioni
  delle osservazioni (oggetto Git assente, file dell'head assente, storia
  vuota, percorsi vuoti), confronta conteggio ed errori con il port. Ogni
  mutazione produce almeno un errore.

### Limiti

Riproduce soltanto i confronti del sorgente su dati già osservati. Non esegue
Git, non legge file, non tocca il record reale di REM-0060: i risultati sono
diagnostici, senza credito di qualifica. Il record sintetico è una sola scena;
le mutazioni coprono un campo per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'coherence_scan' --tb=line`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzioni assenti, insieme di test definitivo) | uscita 1, 3 FAILED (`AttributeError`), 249 deselected | grezza `88de63ef7815a84c95f7da2ba00b41f92f8b2016ac20f3890863773d4fab65fa` |
| GREEN | uscita 0, 3 PASS | grezza `88d64748ca6dad72ed5fb8df0db3b771117d1b39ed770432f5005c12d7b0da3a`; modulo intero: 252 PASS, zero skip (`f65004e049c3836370f6e747c09c06fd2c715c4a09c913c995d690b0c0a65c20`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1147 PASS, zero skip (uscita grezza
  `871d7d82fcf86af7cc930ddbbb07f633287834bab08c97c7d04a165085d38950`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `ea14460b1a8f4548bc86d7966ace6fa48b95a919c8b2b3d7d8aa84899c9cce2a`).
  L'host ha Node 22.24.0 invece di 20.20.2 e `tsc` 7.0.2 non è disponibile in
  questo ambiente: i due skip sono `NOT_EXECUTED` per infrastruttura, non
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`8222ee5a291d7c2f7cbf332229bb66cb8cac9c7da26b14a128f8388ff9b53c9d`;
modulo di test SHA-256
`dd80e6493cd9308154761b2e8b530b4f248754268863c7d8a8f8e2e0ae57d0db`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 67 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 67, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `38b35d9b`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 284
`rem-0063/cycle10-contract-final/scan_roles.py`, la scansione del contratto di
revisione del ciclo 10 di REM-0063. I numeri di riga dell'inventario sono
quelli di riga di questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle10-contract-final/scan_roles.py`, riga 284 dell'inventario,
  SHA-256 `0cd2211dab63b4a1b6b51184e7eac9877a1c2debc886957b16f035a039b0cada`,
  11 righe, 3581 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:6118`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge il record JSON, un documento di revisione preventiva per ogni
  revisione del contratto, il branch Git corrente e due file esterni della
  campagna (log e JUnit del RED). Confronta: l'identità del revisore del
  contratto fra il ciclo e i ruoli, sei campi; l'identità dell'implementatore
  con l'ultima voce dei ruoli, tre campi; per ogni revisione del contratto il
  digest del documento, la testa, l'esito, il modello, il fornitore (con
  ripiego su `vendor`), la completezza delle disposition e i conteggi dei
  finding, sette controlli; l'assegnazione del verifier con i limiti
  dichiarati; il commit di esecuzione, il RED, il branch osservato, il numero
  di revisioni, lo stato della campagna completa e due versioni d'ambiente;
  infine i due digest esterni. Stampa un riepilogo JSON ed esce 1 se ci sono
  errori. Restano fuori la lettura dei file, il comando Git, la stampa e il
  codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle10_contract(record, *, prereviews, branch, external)`:
  porta l'intero confronto. Il chiamante fornisce il record già decodificato,
  i byte grezzi di ogni documento di revisione per identificativo, il branch
  osservato e i byte dei due file esterni. Il risultato è il documento di
  riepilogo del sorgente (`head`, `compared_fields`, `errors`, `status`,
  `implementer_providers`, `excluded_verifier_providers`,
  `assigned_verifier`, `phase`, `production_review_not_performed`), con lo
  stesso ordine dei controlli e degli errori, senza il codice di uscita.
- Costante `CYCLE10_CONTRACT_REVIEWER_KEYS`, con le sei chiavi del sorgente.
- Aiutanti di validazione già presenti (`_scan_mapping`, `_scan_string`,
  `_scan_mappings`, `_scan_bytes_mapping`): un valore malformato su cui il
  sorgente sarebbe fallito più tardi (record non oggetto, documenti non
  mappati su byte, branch non stringa, elenco dei ruoli vuoto, voce di elenco
  non oggetto, identificativo non stringa, documento non JSON) solleva
  `ValueError`, l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle10_contract`: su un record sintetico che soddisfa ogni
  confronto, con due documenti di revisione, il secondo con ripiego su
  `vendor`, verifica il documento intero: nessun errore, `PASS`, conteggio
  uguale a quello dell'oracolo, fornitori ordinati e verifier assegnato.
- `test_role_scan_cycle10_contract_rejects_malformed_input`: record non
  oggetto; revisioni non mappate su byte, con chiave non stringa o valore non
  byte; branch non stringa o vuoto; file esterni non mappati su byte o con
  valore non byte; `repair_cycle_10` assente; elenco dei ruoli vuoto;
  fornitore non stringa; esclusi non elenco di stringhe; identificativo della
  revisione non stringa; disposizione non oggetto; comandi vuoti; documento
  di revisione mancante, non JSON, non oggetto, o con revisore non oggetto;
  finding non oggetto.
- `test_role_scan_cycle10_contract_matches_the_source_expressions`:
  l'oracolo trascrive il sorgente e, su ventisette mutazioni del record
  (revisore del contratto, implementatore, digest, testa, esito, modello e
  fornitore di una revisione, disposition, conteggi, esclusi, fornitori,
  verifier per agente, modello, fornitore, effort, assegnazione e limiti,
  modello del revisore del contratto, commit di esecuzione e del RED, comando
  del RED, branch, revisioni completate e massime, campagna completa, versioni
  d'ambiente) e tre mutazioni delle osservazioni (modello del revisore nel
  documento, finding in più, byte del log esterno), confronta conteggio ed
  errori con il port. Ogni mutazione produce almeno un errore.

### Limiti

Riproduce soltanto i confronti del sorgente su dati già osservati. Non esegue
Git, non legge file, non tocca il record reale di REM-0063: i risultati sono
diagnostici, senza credito di qualifica. Il record sintetico è una sola scena;
le mutazioni coprono un campo per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'cycle10_contract' --tb=line`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, insieme di test definitivo) | uscita 1, 3 FAILED (`AttributeError`), 252 deselected | grezza `c20fa00f3bbca6699a8d61edc3a56c934f029e17d5051af117f821d28cc7fbe6` |
| GREEN | uscita 0, 3 PASS | grezza `f8d2baa8c352b686cb208d6772b1f03796de9ada34a0c97dc0571f1d2e5267cd`; modulo intero: 255 PASS, zero skip (`fbcafdb07133c77da08d107b22961e725b4868dd7f63b807e0e8ed6ad3a1579e`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1150 PASS, zero skip (uscita grezza
  `49060c5b0f4cb8d9394a094da97971d74df97fcfa3f3253fde6de97cf2548650`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `5b18764a3ac409af2bbfec2a8c1d4dd48a0c2e610932de4b08d75f5429a6fc46`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `ad93ba77a9b36e6f84624a9de3670274b6e23e65ef9b15149d78fcbf6e9c8c9b`).
- `validate_language_policy.py`: PASS (uscita grezza
  `1f8a13301a2777202f33c2473ba1ec138ff171176f1134a78d594642bd4fb818`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `830c0e8a5d0622325c0c13d72f11f0833f968e66bfd3c628fc49a3db9ea1de0f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `da5eceba5494025798491ef9fee53065ae4b5610d9351d969e0f9681446638a2`).
  L'host ha Node 22.24.0 invece di 20.20.2 e `tsc` 7.0.2 non è disponibile in
  questo ambiente: i due skip sono `NOT_EXECUTED` per infrastruttura, non
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`ebf93cb85abcf50812cb65f4586d4e6514df4c330773a0f963ea0f4d279401fa`;
modulo di test SHA-256
`160493285dd3a82c2c0a4f57283de67490c332b86df0eafd915f0f7db0cff9b2`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 68 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 68, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `447c6f29`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 285
`rem-0063/cycle10-phase-a-review2/scan_roles.py`, la scansione dei ruoli della
seconda revisione del contratto del ciclo 10 di REM-0063. I numeri di riga
dell'inventario sono quelli di riga di questo dossier, come nelle iterazioni
precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle10-phase-a-review2/scan_roles.py`, riga 285 dell'inventario,
  SHA-256 `75dde34a23472632846b3636207fb8490e9dc361342e8bbfa59117f081401320`,
  17 righe, 2912 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:5794`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge il record JSON, un documento di revisione preventiva per ogni
  revisione storica del contratto, il branch Git corrente, l'uscita di
  `git diff --name-only` dal commit d'inizio del ciclo e due file esterni della
  campagna (log e JUnit del RED). Confronta: l'identità del revisore del
  contratto fra il ciclo e i ruoli, sei campi; l'identità dell'implementatore
  con l'ultima voce dei ruoli, tre campi; il commit di esecuzione del contratto
  e quello del RED con l'HEAD, il comando del RED con il primo comando
  registrato, il branch dichiarato con quello osservato e il numero della
  revisione richiesta con il massimo, entrambi uguali a 2; per ogni fornitore
  implementatore la sua esclusione dai verifier e quella del revisore del
  contratto; per ogni revisione storica del contratto il digest del documento,
  la testa, l'esito, il modello e il fornitore (con ripiego su `vendor`);
  infine i due digest esterni, lo stato di bozza con `qualifies_requirements`
  falso, la campagna completa non eseguita e l'assenza di modifiche a
  `ocor-runtime/src/` o `inputs/` fra il commit d'inizio e l'HEAD. Stampa un
  riepilogo JSON ed esce 1 se ci sono errori. Restano fuori la lettura dei
  file, i due comandi Git, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle10_phase_a_review2(record, *, prereviews, branch,
  changed_paths, external)`: porta l'intero confronto. Il chiamante fornisce
  il record già decodificato, i byte grezzi di ogni documento di revisione per
  identificativo, il branch osservato, le righe osservate dell'uscita di
  `git diff` (lista vuota quando non ci sono modifiche) e i byte dei due file
  esterni. Il risultato è il documento di riepilogo del sorgente (`head`,
  `compared_fields`, `errors`, `status`, `implementer_providers`,
  `excluded_verifier_providers`, `phase`, `production_review_not_performed`),
  con lo stesso ordine dei controlli e degli errori, senza il codice di uscita
  e senza `assigned_verifier`, che il sorgente non produce.
- Costante `CYCLE10_CONTRACT_REVIEWER_KEYS`, già presente con le sei chiavi del
  sorgente, riusata.
- Aiutanti di validazione già presenti (`_scan_mapping`, `_scan_string`,
  `_scan_mappings`, `_scan_strings`, `_scan_bytes_mapping`, `_object`): un
  valore malformato su cui il sorgente sarebbe fallito più tardi (record non
  oggetto, documenti non mappati su byte, branch non stringa, righe cambiate non
  lista di stringhe, elenco dei ruoli vuoto, voce di elenco non oggetto,
  identificativo non stringa, documento non JSON, campo storico mancante,
  comando assente, stato non stringa, `qualifies_requirements` non booleano)
  solleva `ValueError`, l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle10_phase_a_review2`: su un record sintetico che
  soddisfa ogni confronto, con due documenti di revisione, il secondo con
  ripiego su `vendor`, verifica il documento intero: nessun errore, `PASS`,
  conteggio uguale a quello dell'oracolo, fornitori ordinati, esclusi ed esito
  del controllo di bozza.
- `test_role_scan_cycle10_phase_a_review2_rejects_malformed_input`: record non
  oggetto; revisioni non mappate su byte, con chiave non stringa o valore non
  byte; branch non stringa o vuoto; righe cambiate non lista di stringhe;
  file esterni non mappati su byte o con valore non byte; `repair_cycle_10`
  assente; elenco dei ruoli vuoto; fornitore non stringa; esclusi non elenco
  di stringhe; identificativo della revisione non stringa; comandi vuoti;
  stato non stringa; `qualifies_requirements` non booleano; documento di
  revisione mancante, non JSON, non oggetto, con revisore non oggetto o senza
  modello.
- `test_role_scan_cycle10_phase_a_review2_matches_the_source_expressions`:
  l'oracolo trascrive il sorgente e, su ventuno mutazioni del record (revisore
  del contratto, implementatore, digest, testa, esito, modello e fornitore di
  una revisione, esclusi, fornitore di un implementatore, fornitore del
  revisore del contratto, branch, numero della revisione richiesta, massimo
  delle revisioni, campagna completa, stato, `qualifies_requirements`, commit
  del contratto e del RED, comando del RED, digest del raw, comando registrato)
  e quattro mutazioni delle osservazioni (righe cambiate non vuote, modello del
  revisore nel documento, esito della seconda revisione, byte del JUnit
  esterno), confronta conteggio ed errori con il port. Ogni mutazione produce
  almeno un errore.

### Limiti

Riproduce soltanto i confronti del sorgente su dati già osservati. Non esegue
Git, non legge file, non tocca il record reale di REM-0063: i risultati sono
diagnostici, senza credito di qualifica. Il record sintetico è una sola scena;
le mutazioni coprono un campo per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'cycle10_phase_a_review2' --tb=line`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, insieme di test definitivo) | uscita 1, 3 FAILED (`AttributeError`), 255 deselected | grezza `d6a784717657582e602092d17f795ff7e86fe406211f8fc3ceaf57748cef0dca` |
| GREEN | uscita 0, 3 PASS | grezza `f9da90f1aa2946481671d7ba8ad12ed4c051e019afc9505cd92cb45da03c159c`; modulo intero: 258 PASS, zero skip (`5e1f724fc9d089381d2681f4c9a7c6ec9e5529a159f622c1349acd29e48ebda9`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1153 PASS, zero skip (uscita grezza
  `580e4dee60ebdb0ee49065a8ec025db3d3b8d3a5af7343ce39b1f07ea0aa0469`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `516a6f2e812c369ea11d0deec3fba98a151bc37aab9e3c868d8a1c78775320a8`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`59110b8ed90ce73a035fa80162a92a6a09f3eed935683a63d21b1826a203564e`;
modulo di test SHA-256
`68d33a5654c0f92dedaee17a8e85487d305774bfa33e33515431571e16eb0ddb`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 69 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 69, ciclo 0. Il passaggio di mano si
ricontrolla prima dell'uso: HEAD `02ff5937`, worktree pulito e allineato al
remoto; lo stato versionato citava `96615f16`, che il branch ha già superato, e
valgono i fatti del branch.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 294
`rem-0063/cycle9/role_scan_cycle9_repair.py`, la scansione dei ruoli dopo la
riparazione della revisione preventiva del ciclo 9 di REM-0063. I numeri di
riga dell'inventario sono quelli di riga di questo dossier, come nelle
iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0063/cycle9/role_scan_cycle9_repair.py`, riga 294 dell'inventario,
  SHA-256 `6edcc5e6786e397fd0a1755a34d2265a06a0db734cbf411475d8a579923ba93f`,
  175 righe, 7757 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:778`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge dalla riga di comando il record JSON e un head e confronta
  fatti che il record enuncia in più punti: la revisione preventiva con la voce
  dei ruoli e con le costanti del sorgente (identificativo `3c1fa6fa…`, esito,
  head revisionato, agente, modello, fornitore, riserva, limiti di
  indipendenza); la storia della revisione in testa con quella dei ruoli,
  compresi duplicati, ripetizione della revisione corrente, insieme degli
  identificativi e presenza obbligatoria dei due identificativi precedenti
  `23e92ef6…` e `d2e922ec…`; l'implementatore in testa con l'elenco dei ruoli e
  le costanti, la presenza di una sola voce del ciclo 9 e di almeno due voci
  DeepSeek; i fornitori esclusi, che devono contenere ogni fornitore coinvolto,
  non OpenAI e i quattro richiesti (xAI, Google, DeepSeek, Anthropic); il
  commit, l'head, i commit dei cicli 9 e 8, lo stato, i claim, i due controlli
  del diff, il gate locale del ciclo 9 che deve essere `PASS`, e che lo scope
  della voce del ciclo 9 nomini la revisione `3c1fa6fa…`. Stampa head, numero
  di campi confrontati ed errori, ed esce 1 se ce ne sono. Restano fuori la
  lettura dei file e degli argomenti, la stampa e il codice di uscita.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0019.py`.

- `role_scan_cycle9_repair(record, head)`: porta l'intero confronto di `main`.
  Il chiamante fornisce il record già decodificato e l'head. Il risultato è la
  mappa `{"head", "compared_fields", "errors"}` con lo stesso conteggio e gli
  stessi errori del sorgente, nello stesso ordine. Non legge i metadati della
  scansione nel record, come il sorgente.
- Costanti `CYCLE9_REPAIR_CODE_HEAD`, `CYCLE9_REPAIR_CYCLE8_CODE`,
  `CYCLE9_REPAIR_REVIEW_ID`, `CYCLE9_REPAIR_PRIOR_ID` e
  `CYCLE9_REPAIR_D2_ID`, con i valori del sorgente.
- Aiutanti di validazione già presenti (`_scan_mapping`, `_scan_string`,
  `_scan_field`, `_scan_mappings`, `_scan_strings`, `_scan_same`): ogni valore
  malformato che il sorgente avrebbe fatto fallire più tardi (record o
  documento non oggetto, chiave obbligatoria assente, voce di elenco non
  oggetto, voce della storia senza identificativo, revisore non oggetto,
  fornitore non stringa, scope della voce del ciclo 9 non stringa) qui solleva
  `ValueError`, l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0019.py`):

- `test_role_scan_cycle9_repair`: su un record sintetico che soddisfa ogni
  confronto, con due revisioni storiche, verifica `errors` vuoto, il conteggio
  uguale a quello dell'oracolo e le cinque costanti.
- `test_role_scan_cycle9_repair_rejects_malformed_input`: record non oggetto,
  vuoto o privo delle chiavi usate; head non stringa o vuoto; voce degli
  implementatori non oggetto; revisore della storia in testa senza le chiavi
  confrontate; gate locale del ciclo 9 non oggetto; elenco dei fornitori
  esclusi con un elemento non stringa; scope della voce del ciclo 9 non
  stringa.
- `test_role_scan_cycle9_repair_matches_the_source_expressions`: l'oracolo
  trascrive il sorgente e, su ventitré mutazioni (identificativo della
  revisione, modello e riserva del revisore, limiti di indipendenza, head
  revisionato della storia, agente e riserva del revisore della storia,
  identificativo della storia uguale alla revisione corrente, storia
  duplicata, storia dei ruoli svuotata, esito della storia nei ruoli,
  fornitori esclusi mancanti o con OpenAI, fornitore di una voce dei ruoli,
  scope della voce del ciclo 9 senza la revisione o senza `cycle 9`, modello
  dell'implementatore, commit dei cicli 9 e 8, claim E1, stato, esito del diff
  del gate pre-campagna e stato del gate locale), confronta conteggio ed
  errori con il port; ogni mutazione produce almeno un errore. Un head errato
  produce il solo errore di `argv head`.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0063: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0019.py -k 'cycle9_repair' --tb=line`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (funzione assente, modulo al commit precedente) | uscita 1, 3 FAILED con `AttributeError`, 258 deselected | grezza `96ac7da055cb25781d7a6e1fb9e4c05e712daa88fefd72349e52337655df8f69` |
| GREEN | uscita 0, 3 PASS | grezza `29f5d0b41df3e1f55e795d0964fc5701ccbb222689c5b4e2672b8fbcf22eb1c7`; modulo intero: 261 PASS, zero skip (`151b0e072bd53a7c332080507a2833065c08f476ff769224fde5cbff18add3cf`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1156 PASS, zero skip (uscita grezza
  `513fda99d0a36adeaaef6282ecfb1864f1e90ab76df7f93c9f8e185e1c51b068`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `25a5397fb8d62578aedb062a2ddd197f79943d97138552d04e071aa79a3b7c4c`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0019.py`, SHA-256
`04d1a324816eb601131ddac6f26b6e1f467055be85b2a6f1e70ba22d9a86d066`;
modulo di test SHA-256
`09085b582ae649774089aaac708e7630e4dc5eda0d85cd7a204024fa12f68ead`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 70 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 70, ciclo 0. HEAD di partenza
`da223b27`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga successiva del
gruppo `280,284–289,291,293–294,296` della classificazione, PORT, con sorgente
presente in posizione originale e non ancora trasferita. È la riga 296
`rem-0064/scan_roles.py`, la scansione dei ruoli del record dell'unità
`OCOR-DEV-REM-0064`. I numeri di riga dell'inventario sono quelli di riga di
questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0064/scan_roles.py`, riga 296 dell'inventario, SHA-256
  `d2ea470d0ad4dc791e65604314abc0f81df0cd5cc76a5934f9164ae145a9d885`,
  118 righe, 5305 byte, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:1497`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `280,284–289,291,293–294,296` alla classe PORT: «Confronti di coerenza e
  ruoli fra record e revisioni, distinguendo riparazioni e riesami». Il
  sorgente legge dal percorso fisso il record dell'unità `OCOR-DEV-REM-0064` e
  il file d'esito della revisione preventiva, confronta fatti che il record
  enuncia in più punti e stampa un riepilogo JSON con errori, campi confrontati
  e stato. Confronta: gli implementatori dei ruoli con quelli del record; i
  fornitori esclusi dal verifier con quelli degli implementatori e del
  revisore preventivo; l'identità di ogni implementatore con
  `("Grok Build", "grok-4.7", "xAI")`; i campi `agent`, `model`, `provider`,
  `reserve` e `independence_limits` del revisore fra revisione e ruoli, più
  `request_id` e `result`; che i limiti d'indipendenza citino il prefisso
  `Revisore di riserva` e la citazione il prefisso `Quoted from `; l'identità
  del revisore, i limiti, la riserva, la richiesta, l'esito e l'head
  revisionato con il file d'esito; che l'identificativo della richiesta citi
  l'head revisionato; la coerenza fra gate pre-campagna e head revisionato
  quando il record li dichiara lo stesso fatto; la coerenza di
  `NO_BLOCKING_FINDINGS` con il verdetto; l'assenza nel record serializzato di
  due testi di finding preventivi. Esce 1 se ci sono errori.

### Port

Solo logica pura, senza processi, Docker, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0064.py`.

- `scan_roles(record, outcome)`: porta l'intero confronto di `main`. Il
  chiamante fornisce il record e l'esito già decodificati. Il risultato è la
  mappa `{"errors", "fields_compared", "status"}` con lo stesso conteggio e gli
  stessi errori del sorgente, nello stesso ordine. Non legge i file, non
  risolve i percorsi, non stampa e non riproduce il codice di uscita.
- Costanti `SCAN_ROLES_ALLOWED_IMPLEMENTER`, `SCAN_ROLES_BANNED_TEXTS`,
  `SCAN_ROLES_RESERVE_PREFIX` e `SCAN_ROLES_CITATION_PREFIX`, con i valori del
  sorgente.
- Aiutanti di validazione (`_scan_string`, `_scan_text`, `_scan_mapping`,
  `_scan_list`, `_scan_field`, `_scan_mappings`, `_scan_strings`,
  `_scan_identity`, `_scan_implementers`, `_scan_reviewer`,
  `_scan_outcome_reviewer`, `_scan_same`): ogni struttura malformata che il
  sorgente avrebbe fatto fallire più tardi (record o esito non oggetto, chiave
  obbligatoria assente, voce di elenco non oggetto, identità senza modello o
  fornitore, `reserve` non booleano, limiti o citazione non stringa) qui
  solleva `ValueError`, l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0064.py`):

- `test_scan_roles`: su un record sintetico e un esito che soddisfano ogni
  confronto, verifica il report `PASS` con zero errori, il conteggio uguale a
  quello dell'oracolo e le quattro costanti.
- `test_scan_roles_reports_a_failed_comparison`: un modello diverso nella voce
  dei ruoli dà `FAIL` con gli errori dell'oracolo.
- `test_scan_roles_rejects_malformed_input`: record o esito non oggetto o
  vuoto; ruoli senza implementatori; voci non oggetto o non stringa; identità
  degli implementatori incompleta; revisione preventiva o revisore assenti;
  `reserve` non booleano; gate pre-campagna non oggetto o con un campo non del
  tipo atteso; revisore dell'esito senza processo o con processo non stringa;
  limiti d'indipendenza dell'esito non stringa.
- `test_scan_roles_matches_the_source_expressions`: l'oracolo trascrive il
  sorgente e, su sedici mutazioni del record (modello e agente dei ruoli,
  fornitori esclusi, richiesta e citazione dei ruoli, modello, riserva,
  limiti e citazione della revisione, richiesta, esito e head revisionato,
  head del gate, implementatori, testo vietato) e cinque dell'esito
  (processo, limiti, verdetto, head, richiesta), confronta conteggio ed errori
  con il port; ogni mutazione produce almeno un errore. Un caso separato, con
  il primo testo vietato non ASCII nel record, dimostra l'accordo con
  l'oracolo e nessun errore: il sorgente stesso non lo rileva, perché
  `json.dumps` ne esegue l'escape.

### Limiti

Non esegue il sorgente né legge il record reale di REM-0064: il confronto gira
su un record sintetico. Non riproduce la stampa né il codice di uscita. Il
record sintetico è una sola scena; le mutazioni coprono un campo per classe.
Il primo testo vietato del sorgente contiene un carattere non ASCII e quindi
non è rilevabile sul dump JSON con l'escape predefinito: il port riproduce
questo comportamento fedelmente e non lo corregge. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0064.py --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 4 errori con `FileNotFoundError` | grezza `d0fbc453045daad2b8810b8a20748ffe1d3430b46aaac2c747dbcefcb18890ac` |
| GREEN | uscita 0, 4 PASS | grezza `cf0c2cc2867610db68ff0a051d55d0e206ddaa505c66c6ee68075be937872047` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1160 PASS, zero skip (uscita grezza
  `54140614c8efd57a5fbf6b20331dc6fd760badba722fe871dad50fd33b1c379c`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano assestati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `7ea1b75b578504e1b03f9c8071ec97c90319ae8912ecbdd2ae98dc03b66e2a95`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0064.py`, SHA-256
`940cfe5c6476051bb1610cb088c4630969cbacf3aec5d3020c37dee53556fc4f`;
modulo di test SHA-256
`adffc2d3094d15fe7c127d878dd1cbe3554d95e2830b4510b384946e0104dd0c`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 71 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 71, ciclo 0. HEAD di partenza
`99ea41ae`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la prima riga del
gruppo `281–283,295,297` della classificazione, PORT, con sorgente presente in
posizione originale e non ancora trasferita. È la riga 281
`rem-0062/allowlist_precheck.py`, il controllo dei percorsi di evidenza
nell'allowlist del piano. I numeri di riga dell'inventario sono quelli di riga
di questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0062/allowlist_precheck.py`, riga 281 dell'inventario, SHA-256
  `9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117`,
  45 righe, 1314 byte, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:35`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `281–283,295,297` alla classe PORT: «Confronti di ammissione, inventario dei
  percorsi e copertura dei controlli interni di REM-0062 e REM-0064».
- Il sorgente esegue `git diff --name-only` contro la base fissa
  `2278be4180de5d91d1fec9d7608027b0f287b545` e `git ls-files --others
  --exclude-standard`, unisce i percorsi in un insieme ordinato, tiene quelli
  sotto `reports/evidence/` o `reports/assurance/`, legge
  `scripts/validate_ocor_development_plan.py` e segnala i percorsi di evidenza
  il cui letterale fra virgolette doppie non compare nel testo. Stampa un
  riepilogo JSON ordinato con numero controllato, percorsi, mancanti e stato,
  ed esce 1 se manca almeno una voce.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0062.py`.

- `allowlist_precheck(diff_paths, untracked_paths, allowlist_text)`: porta la
  trasformazione di `main`. Il chiamante fornisce i due elenchi già decodificati
  e il testo dell'allowlist. Il risultato è la mappa
  `{"checked", "evidence_paths", "missing_from_allowlist", "status"}` con lo
  stesso contenuto e lo stesso ordine del sorgente. Non esegue Git, non legge
  file, non stampa e non riproduce il codice di uscita.
- Costante `ALLOWLIST_EVIDENCE_PREFIXES` con i due prefissi del sorgente.
- Aiutanti di validazione (`_allowlist_paths`, `_allowlist_text`): un valore che
  non è un elenco di stringhe non vuote, o un testo che non è una stringa,
  solleva `ValueError`, l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0062.py`):

- `test_allowlist_precheck`: su due elenchi con duplicati e percorsi fuori dai
  prefissi e un testo che cita fra virgolette le due voci di evidenza, verifica
  il caso positivo `PASS`, l'ordine e la deduplicazione, il conteggio e la
  costante; un testo vuoto dà `FAIL` con tutte le voci mancanti.
- `test_allowlist_precheck_rejects_malformed_input`: elenchi non lista o con
  elementi non stringa, vuoti compresi, e testo non stringa.
- `test_allowlist_precheck_matches_the_source_expressions`: l'oracolo
  trascrive il sorgente e su una matrice generata dal prodotto fra lo stato di
  cinque percorsi (assente, nel diff, fra i non tracciati, in entrambi) e la
  forma di citazione dei due percorsi di evidenza (fra virgolette, nuda,
  assente), 9216 casi, confronta l'esito con il port; la matrice contiene sia
  `PASS` sia `FAIL`. Sette varianti dell'oracolo (niente deduplicazione, solo
  `reports/evidence/`, prefisso senza barra, ricerca senza virgolette, esito
  invertito, mancanti sempre vuote, stato sempre `PASS`) producono almeno una
  divergenza ciascuna.

### Limiti

Non esegue il sorgente né legge il repository: il confronto gira su dati
sintetici. Non riproduce la stampa né il codice di uscita. La base del diff è
un parametro dell'invocazione storica e non fa parte della trasformazione
trasferita. La matrice copre una sola scena per combinazione; le varianti
dell'oracolo coprono un'espressione per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0062.py --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 3 errori con `FileNotFoundError` | grezza `ee60250d614acf6f47bce342743cb1f9e0312a33ef57b29153daf179fcbae929` |
| GREEN | uscita 0, 3 PASS | grezza `0c15948e3e16483bedf87bc0f9680c9fc3067d50fcb935f6c932a701a875dec8`; modulo intero: 3 PASS, zero skip (`28f94f35a697eb110a559cd36372f2edb63dbb960fb282482e1dcc485cb9a73e`) |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1163 PASS, zero skip (uscita grezza
  `e586b135592fd1b39d8ed91934680020b0d0b22a2c4e09e8ecbe4fd051f2238e`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano assestati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
  L'allowlist del piano riceve le due voci esatte dei file di questo passo.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `974f22234de8c1c8b5bcbd4b805e1ddc4a57d9b1bc4ac59fa16ff0fe47dfce8b`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0062.py`, SHA-256
`37f2c1a1ddae3042ac22bd3eb2fa817e72f6b57d60c3cd242adad7b2bf7cc0f0`;
modulo di test SHA-256
`ba038dac9dd0b2fcb00a75ca4a41f53a6083e3623d03b9c0aa8da8486f1f36e8`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 72 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 72, ciclo 0. HEAD di partenza
`1b95ceb7`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la seconda riga del
gruppo `281–283,295,297` della classificazione, PORT, con sorgente presente in
posizione originale e non ancora trasferita. È la riga 282
`rem-0062/path_inventory.py`, il conteggio dei percorsi cambiati per area. I
numeri di riga dell'inventario sono quelli di riga di questo dossier, come
nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0062/path_inventory.py`, riga 282 dell'inventario, SHA-256
  `ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c`,
  38 righe, 1026 byte, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:567`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `281–283,295,297` alla classe PORT: «Confronti di ammissione, inventario dei
  percorsi e copertura dei controlli interni di REM-0062 e REM-0064».
- Il sorgente esegue `git diff --name-only` contro la base fissa
  `2278be4180de5d91d1fec9d7608027b0f287b545` e `git ls-files --others
  --exclude-standard`, unisce i percorsi in un insieme ordinato, li conta per
  area (i primi due segmenti del percorso, o il percorso intero senza barra) e
  stampa un riepilogo JSON ordinato con i conteggi per area, il numero di
  percorsi e lo stato costante `PASS`; esce 0.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0062.py`.

- `path_inventory(diff_paths, untracked_paths)`: porta la trasformazione di
  `main`. Il chiamante fornisce i due elenchi già decodificati. Il risultato è
  la mappa `{"counts_by_area", "paths", "status"}` con lo stesso contenuto e
  lo stesso ordine del sorgente. Non esegue Git, non legge file, non stampa e
  non riproduce il codice di uscita.
- Aiutante di validazione (`_allowlist_paths`, già del passo precedente): un
  valore che non è un elenco di stringhe non vuote solleva `ValueError`,
  l'errore tipizzato del modulo.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0062.py`):

- `test_path_inventory`: su due elenchi con duplicati e percorsi a profondità
  diversa verifica il caso positivo, l'ordine, la deduplicazione, il conteggio
  per area dei primi due segmenti e il percorso senza barra contato intero.
- `test_path_inventory_rejects_malformed_input`: elenchi non lista o con
  elementi non stringa, vuoti compresi.
- `test_path_inventory_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e su una matrice generata dal prodotto fra lo stato di quattro
  percorsi (assente, nel diff, fra i non tracciati, in entrambi), 256 casi con
  un duplicato, confronta l'esito con il port. Sei varianti dell'oracolo
  (niente deduplicazione, solo primo segmento, percorso intero, conteggi
  scartati, soli percorsi del diff, stato sempre `PASS`) producono almeno una
  divergenza ciascuna.

### Limiti

Non esegue il sorgente né legge il repository: il confronto gira su dati
sintetici. Non riproduce la stampa né il codice di uscita. La base del diff è
un parametro dell'invocazione storica e non fa parte della trasformazione
trasferita. La matrice copre una sola scena per combinazione; le varianti
dell'oracolo coprono un'espressione per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0062.py --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 3 falliti con `AttributeError` e 3 PASS | grezza `72b778effcadd25fb8a6d1f0fc0840d624176e601bcb534b693ac2f3f24898f9` |
| GREEN | uscita 0, 6 PASS | grezza `0b7ede8c8682c95da8ee490cf24dab3160596fde2b4a9c8da2658980b3dec7fc` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1166 PASS, zero skip (uscita grezza
  `448c9d9aed8b6421872702dd5a11bc5ba3763fad72ee2a1026f1997eb4db4a89`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `df8321e64b5ea948a9746a9db3a7e6187c703c470f2c19c31ff79430711d397b`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0062.py`, SHA-256
`a7e13e49e5a0d08decf7122ca25983a281d0cf660b4d20b7a42f7be7a5660132`;
modulo di test SHA-256
`bd4c6133285830ecd3931de50a90f462ca228e9954b087e3832470c1c34ef93d`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 73 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 73, ciclo 0. HEAD di partenza
`875830c2`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la terza riga del
gruppo `281–283,295,297` della classificazione, PORT, con sorgente presente in
posizione originale e non ancora trasferita. È la riga 283
`rem-0062/scan_self_check.py`, la scansione delle celle dell'autocontrollo e la
coerenza dei ruoli del record. I numeri di riga dell'inventario sono quelli di
riga di questo dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0062/scan_self_check.py`, riga 283 dell'inventario, SHA-256
  `8b5aa4d11db493a549296409210be83ebe603f765a6cf70e3f7f3ce46ef11a1e`,
  7143 byte, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json:3`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `281–283,295,297` alla classe PORT: «Confronti di ammissione, inventario dei
  percorsi e copertura dei controlli interni di REM-0062 e REM-0064».
- Il sorgente legge il record JSON di REM-0062 e un file di esito della
  revisione preventiva, esegue `pytest --collect-only` sui test citati, e fa
  due controlli. Sulle celle della tabella `input_robustness_self_check`:
  campi obbligatori presenti e non vuoti, test nella forma `percorso::funzione`,
  le sei chiavi dei controlli esatte, conteggio per tipo `PASS`, `FIXED`,
  `N/A`, `N/A` con una frase, `FIXED` che nomina una classe, `N/A` vietata sui
  tre controlli di rilettura per una riga che rilegge dati memorizzati. Sui
  ruoli: i fornitori degli implementatori tutti fra quelli esclusi dal
  verifier, le identità degli implementatori ammesse, l'implementatore in
  testa uguale ai ruoli, l'identità del revisore preventivo uguale fra voce dei
  ruoli, revisione e file dell'esito, i limiti di indipendenza che dichiarano la
  riserva xAI, la bandierina di riserva uguale al file dell'esito, l'head
  revisionato citato dall'identificativo della richiesta, l'head del gate uguale
  a quello revisionato quando il record li dichiara lo stesso fatto, e il
  conteggio dei bloccanti coerente con un esito senza finding bloccanti.
  Stampa un riepilogo JSON ordinato ed esce 1 se elenca errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0062.py`.

- `scan_self_check(record, collect_exit, collect_output, outcome)`: porta i
  due controlli di `main`. Il chiamante fornisce il record già decodificato,
  il codice di uscita e l'uscita combinata della raccolta dei test, e l'esito
  della revisione preventiva già decodificato (`None` quando la revisione non
  esiste). Il risultato è la mappa `{"cells", "cited_tests", "collect_exit",
  "counts", "errors", "fields_compared", "rows"}` con lo stesso contenuto e gli
  stessi errori del sorgente, nello stesso ordine. Non legge file, non esegue
  pytest, non stampa e non riproduce il codice di uscita.
- Costanti `CHECK_KEYS`, `REREAD_CHECK_KEYS`, `REQUIRED_ROW_FIELDS`,
  `ALLOWED_IMPLEMENTERS`, `REVIEW_IDENTITY_KEYS`, `REVIEW_SUMMARY_KEYS` e
  `REVIEW_OUTCOME_KEYS`, con i valori del sorgente.
- Aiutanti di validazione (`_object`, `_field`, `_text`, `_sequence`,
  `_integer`): ogni valore malformato che il sorgente avrebbe fatto fallire più
  tardi (record o tabella non oggetto, chiave obbligatoria assente, test che non
  sono un elenco, controlli non oggetto, ruoli o implementatori malformati,
  fornitore non stringa, revisore non oggetto, esito mancante o senza i campi
  letti, codice di uscita non intero) qui solleva `ValueError`, l'errore
  tipizzato del modulo. Un booleano non vale come intero.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0062.py`):

- `test_scan_self_check`: su un record sintetico che soddisfa ogni confronto,
  con due righe di tabella e due revisioni, verifica `errors` vuoto, i
  conteggi delle celle, i campi confrontati, i test citati distinti, le
  costanti e il caso di raccolta fallita, che aggiunge il messaggio con la
  coda dell'uscita.
- `test_scan_self_check_rejects_malformed_input`: record non oggetto o senza
  la tabella, tabella non elenco, riga non oggetto, test non elenco, controlli
  non oggetto, ruoli non oggetto, implementatori non elenco, fornitore
  escluso non stringa, implementatore in testa senza campo, revisore
  preventivo o revisore della revisione non oggetto, esito assente o senza i
  campi letti, codice di uscita booleano o non intero, uscita non stringa.
- `test_scan_self_check_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e, su quindici perturbazioni del record base (una per classe di
  errore: `N/A` breve, `FIXED` senza classe, `N/A` su rilettura, fornitore non
  escluso, riserva difforme, head del gate difforme, conteggio bloccanti
  difforme, tipo sconosciuto, test senza separatore, test duplicato, riserva
  nei ruoli difforme, gate non marcato come lo stesso fatto, raccolta fallita,
  esito dei ruoli difforme), confronta l'esito con il port. Dodici varianti
  dell'oracolo (lunghezza di `N/A`, obbligo della classe in `FIXED`, controllo
  di rilettura, fornitori esclusi, riserva dall'esito, gate, gate in ogni caso,
  conteggio bloccanti, tipo sconosciuto contato come `PASS`, separatore nei
  test, deduplicazione dei test, chiave di riserva nei ruoli) producono almeno
  una divergenza ciascuna.

### Limiti

Non esegue il sorgente né legge il repository: il confronto gira su dati
sintetici. Non riproduce la stampa né il codice di uscita. La lettura dei file,
l'esecuzione di pytest e l'apertura dell'esito della revisione restano al
chiamante; un esito mancante quando la revisione esiste è l'errore tipizzato.
La matrice copre una sola scena per classe di errore; le varianti dell'oracolo
coprono un'espressione per classe. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0062.py --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD precedente `875830c2`, test nuovi) | uscita 1, 3 falliti con `AttributeError`, 6 deselezionati | grezza `8fb8b3d98896ce67cee74b81fa7cde6800f093882f9bbbcb4fa94855387e4372` |
| GREEN | uscita 0, 9 PASS | grezza `b9e3ed3fbc1aea774b1124381f493c6bf92d988825e0a74ad5098f3203f387ed` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1169 PASS, zero skip (uscita grezza
  `925d3d581a8cd2118e2567a74af18b9d2a7b3019594d51e0257fe6bf436966fb`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `55a46f6321352a0cce7f3277f3298d354687b5acd8f77423d3c5892b0533d57c`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0062.py`, SHA-256
`2d4fbdf18ef4dc5468518f85b0141dbc8795e6cd49293e27d26ffcecfefbb939`;
modulo di test SHA-256
`611b6ab6fa02fcf736c860ffc96c280d6008668dc43e1387272b36669c409a4c`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 74 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 74, ciclo 0. HEAD di partenza
`e0c6800a`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la quarta riga del
gruppo `281–283,295,297` della classificazione, PORT, con sorgente presente in
posizione originale e non ancora trasferita. È la riga 295
`rem-0064/path_inventory.py`, l'inventario dei percorsi dell'autocontrollo di
REM-0064. I numeri di riga dell'inventario sono quelli di riga di questo
dossier, come nelle iterazioni precedenti.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0064/path_inventory.py`, riga 295 dell'inventario, SHA-256
  `ad6c0bc4fca5366fe01ca93755e1eb5dc43c200af4133b4459a18b2533dcfac7`,
  137 righe, 5037 byte, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:1297`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `281–283,295,297` alla classe PORT: «Confronti di ammissione, inventario dei
  percorsi e copertura dei controlli interni di REM-0062 e REM-0064».
- Il sorgente esegue `git diff --name-only` contro la base fissa
  `41abc9cc28f1cba91b51401bcbb1bee9acdcd93b` e `git ls-files --others
  --exclude-standard`, unisce i percorsi in un insieme ordinato; conta le
  chiamate agli aiutanti della sonda `scripts/probe_ncr_claim_identity_mission.py`
  (`HELPERS`) e le funzioni di quella sonda e di
  `reports/tests/test_normative_conformance_register.py`, filtrate per la
  classe `ProbeNcrClaimIdentityMissionTest` e per `_load_probe`; confronta
  quei valori, `calls`, `rows_by_file` e la base con la sezione
  `path_inventory` del record; per ogni file `.py` del change set senza riga
  nella tabella `self_check.table` esige una nota di almeno 40 caratteri con
  un punto; stampa un riepilogo JSON ordinato con gli errori e lo stato, ed
  esce 1 se ci sono errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0064.py`.

- `change_set(diff_paths, untracked_paths)`: porta la trasformazione di
  `change_set()` del sorgente. Il chiamante fornisce i due elenchi già
  decodificati; il risultato è l'unione ordinata senza duplicati. Non esegue
  Git e non legge file.
- `path_inventory(record, diff_paths, untracked_paths, probe_source,
  tests_source)`: porta `compute()` e il confronto di `main()`. Il chiamante
  fornisce i due elenchi, i due sorgenti già decodificati e il record
  decodificato; il risultato è il riepilogo che il sorgente stampa
  `{"calls", "change_set_files", "consumption_points_examined", "errors",
  "functions_examined", "rows_by_file", "status"}`, con gli stessi messaggi
  d'errore e nello stesso ordine. Non esegue Git, non legge file, non stampa e
  non riproduce il codice di uscita.
- Costanti `PATH_INVENTORY_BASE`, `PATH_INVENTORY_HELPERS`,
  `PATH_INVENTORY_TEST_PREFIX` e `PATH_INVENTORY_TEST_LOADER`, con i valori
  del sorgente.
- Aiutanti di validazione (`_inventory_paths`, `_functions`,
  `_consumption_points`): elenchi non lista o con elementi non stringa o
  vuoti, sorgenti che non sono testo o non sono Python valido sollevano
  `ValueError`, l'errore tipizzato del modulo; un record non oggetto, senza
  `self_check` o `path_inventory`, una tabella non elenco con righe non
  oggetto o senza `file` stringa e un `file_notes` non oggetto sono parimenti
  rifiutati.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0064.py`):

- `test_path_inventory`: sui due elenchi con duplicati, due sorgenti
  sintetici e un record coerente con una riga di tabella e una nota, verifica
  il caso positivo, i conteggi, l'ordine del change set, le costanti e
  l'aiutante `change_set`.
- `test_path_inventory_reports_failures`: dieci mutazioni del record, una per
  campo confrontato (base, chiamate, funzioni, punti di consumo, funzioni della
  sonda, funzioni dei test, righe per file, nota breve, nota senza punto, nota
  assente), producono gli stessi errori dell'oracolo e lo stato `FAIL`.
- `test_path_inventory_rejects_malformed_input`: record non oggetto o senza
  `self_check`, tabella non elenco, riga non oggetto o con `file` non stringa,
  `path_inventory` non oggetto, `file_notes` non oggetto, elenchi non lista o
  con elementi non stringa o vuoti, sorgenti non testo o Python non valido.
- `test_path_inventory_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e su una matrice generata dal prodotto fra lo stato di tre
  percorsi (assente, nel diff, fra i non tracciati, in entrambi) e undici
  varianti del record confronta l'esito con il port, 620 casi eseguiti più
  84 casi di nota non applicabili perché nessun percorso li richiede. L'oracolo
  non importa codice di produzione e non esegue il sorgente.

### Limiti

Non esegue il sorgente né legge il repository: il confronto gira su dati
sintetici. Non riproduce la stampa né il codice di uscita. La lettura dei file,
l'esecuzione di Git e il conteggio delle chiamate sui sorgenti reali restano al
chiamante. La matrice copre una sola scena per combinazione di percorsi e
varianti; le varianti dell'oracolo non sono generate. Rollback per revert del
passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0064.py --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD precedente `e0c6800a`, test nuovi) | uscita 1, 4 falliti con `AttributeError`, 4 passati | grezza `4b96ce77d3828a5b12f7e8b461bac1334461d5028f3f1444cce9d5f8e61d9629` |
| GREEN | uscita 0, 8 PASS | grezza `253b5cef82a41f8f53519eb9c6e6ef1930bc1b66748d4d51bb12aa8bfcf084d2` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1173 PASS, zero skip (uscita grezza
  `de6ad9b6c2c51ac28d0bbfcbc6dd7665b769866b91c3f468b5d89c88b39a5f60`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow): 659 PASS, 558 sottocasi, 2 skip (uscita grezza
  `44ea4804aa923e1d085f6696ed662b93e164dec95a9cca5802215812a6c8969f`).
  I due skip sono `NOT_EXECUTED` per infrastruttura: `tsc` assente dal PATH e
  Node.js 22.24.0 invece di 20.20.2 per il benchmark fra linguaggi; non sono
  superati.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0064.py`, SHA-256
`f568d174017e83cd576f2aff99d7ea48b8e18be351e5ab5394076b0d625db800`;
modulo di test SHA-256
`a3c9518921bc04ee72d82c455b3d0a9d959879fd96c10e712d29a08c040fe2fd`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 75 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 75, ciclo 0. HEAD di partenza
`12c1abe2`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la quinta riga del
gruppo `281–283,295,297` della classificazione, PORT, con sorgente presente in
posizione originale e non ancora trasferita. È la riga 297
`rem-0064/scan_self_check.py`, l'autocontrollo delle celle di REM-0064.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate
all'iterazione 61: tredici coperte dalle fonti alternative dichiarate
all'iterazione 10 e la riga 133 `rem-0019-r1m/check_evidence.py`, non elencata
là, della cui assenza do atto senza attribuirle una copia.

### Sorgenti

- `rem-0064/scan_self_check.py`, riga 297 dell'inventario, SHA-256
  `750b816fe226e74c5cd4e7c624c6d12ab9d231226094dbe5ea6a2334e06baac3`,
  89 righe, 3392 byte, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json:6`.
- La classificazione dell'iterazione 10 assegna il gruppo
  `281–283,295,297` alla classe PORT: «Confronti di ammissione, inventario dei
  percorsi e copertura dei controlli interni di REM-0062 e REM-0064».
- Il sorgente legge `self_check.table` del record dell'unità. Per ogni riga
  esige i sei campi `file`, `function`, `paths`, `tests`, `checks`,
  `rereads_stored_data`, almeno un test in forma `percorso::funzione`, le sei
  chiavi di controllo esatte e valori non vuoti con genere `PASS`, `FIXED` o
  `N/A`; una cella `N/A` richiede una frase di almeno 40 caratteri con un
  punto, una `FIXED` richiede la classe fra parentesi, e una cella `N/A` su un
  percorso che rilegge dati memorizzati è un errore. Esegue
  `pytest --collect-only` sui test citati, distinti e ordinati, e stampa un
  riepilogo JSON ordinato con celle, test citati, codice di uscita della
  raccolta, conteggi, errori e stato; esce 1 se ci sono errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0064.py`.

- `scan_self_check(record, collect_exit)`: porta il ciclo di `main()` del
  sorgente. Il chiamante fornisce il record decodificato e il codice di uscita
  della raccolta; il risultato è il riepilogo che il sorgente stampa
  `{"cells", "cited_tests", "collect_exit", "counts", "errors", "rows",
  "status"}`, con gli stessi messaggi d'errore e nello stesso ordine. Non legge
  file, non esegue pytest, non stampa e non riproduce il codice di uscita.
- Costanti `SELF_CHECK_CHECK_KEYS`, `SELF_CHECK_REREAD_KEYS` e
  `SELF_CHECK_ROW_KEYS`, con i valori del sorgente.
- Validazione: il record non oggetto, `self_check` o `table` assenti o del
  tipo sbagliato, una riga non oggetto e un `collect_exit` non intero (un
  booleano non è un intero) sollevano `ValueError`, l'errore tipizzato del
  modulo. Una riga con `tests` o `checks` del tipo sbagliato è riportata come
  errore del riepilogo, senza fermare la scansione.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0064.py`):

- `test_scan_self_check`: su una riga coerente verifica il caso positivo, le
  costanti, sei celle, i conteggi, un test citato e lo stato `PASS`.
- `test_scan_self_check_reports_failures`: diciotto mutazioni, una per
  ciascun campo mancante, per un campo vuoto, per le varianti di `tests`, per
  chiavi di controllo mancanti o in più, per valore vuoto, genere sconosciuto,
  `N/A` senza frase, `N/A` senza punto, `FIXED` senza classe e `N/A` su un
  percorso che rilegge dati, producono gli stessi errori dell'oracolo e lo
  stato `FAIL`.
- `test_scan_self_check_rejects_malformed_input`: record non oggetto o senza
  `self_check`, `self_check` o `table` del tipo sbagliato, riga non oggetto,
  `collect_exit` non intero.
- `test_scan_self_check_matches_the_source_expressions`: l'oracolo trascrive
  il sorgente e su una matrice generata dal prodotto fra due celle variabili
  (otto stati ciascuna), quattro varianti dei test, il flag di rilettura e una
  o due righe confronta l'esito con il port, 1024 casi eseguiti. L'oracolo
  non importa codice di produzione e non esegue il sorgente.

### Limiti

Non esegue il sorgente né legge il repository: il confronto gira su dati
sintetici. Non riproduce la stampa né il codice di uscita, e la raccolta dei
test resta al chiamante. Una riga il cui `tests` non è una lista riceve
l'errore «has no tests» senza che i suoi elementi siano percorsi, mentre il
sorgente itererebbe un valore iterabile di altro tipo: è l'unico scarto
consapevole, dovuto al rifiuto dei tipi prima delle conversioni. La matrice
copre una sola scena per combinazione; le varianti dell'oracolo non sono
generate. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0064.py -k scan_self_check --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD precedente `12c1abe2`, test nuovi) | uscita 1, 4 falliti con `AttributeError` | grezza `ee1af364656327f66cfb03970992a3265ddf4c335014a8b115271ca3f54c4534` |
| GREEN | uscita 0, 4 PASS | grezza `1c950af792bc158fa2eaad275aa495f454f01a01db6a728df48a5c3e5f386030` |

- Modulo di test completo: 12 PASS (uscita grezza
  `c16c68f86ee0c4e8cfd0af3f76078be45441ee151395fbde5800145c08e189b5`).
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1177 PASS, zero skip (uscita grezza
  `cda1b46dc509f70caaf05cdf5e65f22da0746b49b86956f92419447e4a4650de`).
- `ruff 0.13.1` sui due file: PASS (uscita grezza
  `82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18`).
  `mypy 2.3.1 --strict` sul modulo: PASS (uscita grezza
  `5d4b6d285b77932e3d08212c3b4974d0a803f98ec60408ac6ccf6a063fa6c19e`).
- `validate_language_policy.py`: PASS (uscita grezza
  `ca6cb78dcbe21415365ecd6578a2eb0bf3d22bdcd7ddbae94e31fe19f67cd29d`).
  `validate_rccad.py`: PASS_LOCAL_PRECHECK (uscita grezza
  `0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f`).
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid
  esterni), file di piano invariati, uscita grezza
  `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e 980 input
  controllati, nessuna deriva (uscita grezza
  `7e3cb72f0929d9a046f65080f61a7c7a79927d8f8cea143841c1a001d7efe0df`).
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore`), con Node 20.20.2 e TypeScript 7.0.2 della toolchain locale nel
  PATH: 3588 PASS, 3613 sottocasi, 3 FAIL (uscita grezza
  `95d5a1ce118a6b5dac0369f559bde9b43c5b717cd7e137d41e54c097d2441f92`).
  I tre fallimenti sono `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
  Gli stessi tre test, eseguiti all'HEAD `12c1abe2` senza le modifiche di
  questa iterazione, falliscono allo stesso modo (3 falliti, uscita grezza
  `b1814145453f3c8230a8a333165e591d7a0bf4ff1c9905d51832de78845783a0`):
  sono preesistenti sul branch, che è 431 commit dietro `origin/main`, e non
  dipendono da questa modifica.
- `validate_current_evidence_head.py --root .`: PASS (uscita grezza
  `fdc2e563d580cad33cd7ac48b21debbc91d97995446662f17993e5934448e8b5`).
  `scripts/validate_alignment_invariants.py` non esiste in questo branch:
  `NOT_EXECUTED`.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK (uscita grezza
  `0a2036313a8b8deca46e664d2621879f4e0191c98eb287e2aeeb7171aae53c34`).

Modulo `scripts/evidence_tools/rem0064.py`, SHA-256
`5f8137c52a6ace3fa63bd997b4f9374b9c02e7c412e2bee4972196fd7471d44d`;
modulo di test SHA-256
`1a2dc754318112ed5631c30e31deaead9e367b4341acf7f4f806a83146b54709`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 76 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 76, ciclo 0. HEAD di partenza
`df6a0f8f`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: il gruppo
`281–283,295,297` è completo con la riga 297 dell'iterazione precedente; la
prima riga del gruppo successivo `298–300` della classificazione, PORT, con
sorgente presente in posizione originale e digest coincidente, è la riga 298
`rem-0068-ciclo1/record/scans.py`, le scansioni combinate di REM-0068.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate: tredici
coperte dalle fonti alternative dichiarate all'iterazione 10 e la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgenti

- `rem-0068-ciclo1/record/scans.py`, riga 298 dell'inventario, SHA-256
  `4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd`,
  11664 byte, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json:7023`.
- La classificazione dell'iterazione 10 assegna il gruppo `298–300` alla
  classe PORT: «Scansioni combinate di REM-0068 e REM-0070. Conservare per
  ciascuna modalità ingressi, conteggi e motivi di rifiuto».
- Il sorgente ha tre modalità, scelte dal primo argomento: `cells` controlla
  la tabella dell'autocontrollo e le righe dell'oracolo del ciclo assegnato 1
  del record, risolvendo le righe di definizione con `git show` e raccogliendo
  i test citati con `pytest --collect-only`; `roles` confronta fatti che il
  record ripete in più punti e chiede a Git se sette commit nominati sono
  antenati del commit di esecuzione; `paths` confronta l'inventario dei
  percorsi dichiarato con due revisioni dello script validato e i percorsi
  cambiati di un intervallo fisso. Ogni modalità stampa un documento JSON e
  esce 0 solo senza errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0068.py`.

- `scans_cells(record, function_lines, collect_exit, collected)`: porta il
  ciclo della modalità `cells`. Il chiamante fornisce il record decodificato,
  la mappa nome → riga di definizione, il codice di uscita della raccolta e gli
  identificativi raccolti; il risultato è il riepilogo che il sorgente stampa
  `{"cells", "collect_exit_code", "collected", "counts", "errors",
  "execution_commit", "oracle_rows", "rows", "section", "tests_cited"}`, con
  gli stessi messaggi d'errore e nello stesso ordine. Non legge file, non
  esegue Git o pytest, non stampa e non riproduce il codice di uscita.
- `scans_roles(record, ancestors)`: porta il ciclo della modalità `roles`.
  Il chiamante fornisce il record decodificato e l'insieme dei commit che ha
  già accertato come antenati del commit di esecuzione; il risultato è
  `{"compared", "errors", "execution_commit", "section"}`, con gli stessi
  confronti e gli stessi messaggi del sorgente. Non esegue Git, non stampa e
  non riproduce il codice di uscita.
- `scans_paths(record, script_source, old_script_source, changed_files)`:
  porta il ciclo della modalità `paths`. Il chiamante fornisce il record
  decodificato, le due revisioni sorgente dello script già decodificate e i
  percorsi cambiati; il risultato è `{"changed_files_measured", "errors",
  "execution_commit", "function_and_class_count",
  "new_functions_measured", "rows", "section"}`, con gli stessi messaggi
  d'errore del sorgente. Non legge file, non esegue Git, non stampa e non
  riproduce il codice di uscita.
- Costanti `SCANS_SCRIPT`, `SCANS_REREAD_CELLS`, `SCANS_IMPLEMENTER_KEYS` e
  `SCANS_ANCESTRY_COMMITS`, con i valori del sorgente.
- Validazione: una struttura che non è un oggetto, un elenco o un testo dove
  il sorgente si aspetta quel tipo, un intero dove è richiesto (un booleano non
  è un intero) e una chiave non testuale sollevano `ValueError`, l'errore
  tipizzato del modulo. Come nel sorgente, una riga di cui mancano campi
  facoltativi produce errori nel riepilogo senza fermare la scansione.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0068.py`, 76 casi nuovi):

- `test_scans_cells_accepts_a_coherent_record`: una riga e una voce d'oracolo
  coerenti danno zero errori, sei celle, conteggi `PASS` sei, una riga, una
  voce d'oracolo e due test citati.
- `test_scans_cells_reports_failures`: sedici mutazioni, una per file errato,
  funzione mancante, riga errata, test negativi assenti o malformati, controlli
  assenti, cella non testuale, genere sconosciuto, motivo corto, `N/A` su un
  percorso che rilegge, `FIXED` senza classe, e per le anomalie delle righe
  d'oracolo (test, casi zero o booleani, riga, campo), producono errori.
- `test_scans_cells_reports_missing_collections_and_exit`: un test non
  raccolto e un codice di uscita non zero compaiono fra gli errori.
- `test_scans_cells_cell_errors_match_the_source_loop`: l'oracolo trascrive il
  ciclo del sorgente sulle celle e su otto varianti per due valori del flag di
  rilettura confronta l'elenco esatto degli errori, sedici casi.
- `test_scans_cells_rejects_malformed_input`: record mancante o non oggetto,
  mappa delle righe non oggetto o con valori non interi, codice di uscita
  booleano, identificativi raccolti non testuali.
- `test_scans_roles_accepts_a_coherent_record`: record coerente, zero errori e
  24 confronti.
- `test_scans_roles_reports_each_divergence`: quindici mutazioni, una per
  ciascun confronto del sorgente, producono errori.
- `test_scans_roles_requires_every_ancestor`: senza antenati accertati i sette
  commit nominati producono sette errori di antenato.
- `test_scans_roles_rejects_malformed_input`: record mancante o senza ciclo,
  elenco degli antenati mancante o non testuale.
- `test_scans_paths_accepts_a_coherent_record`: record coerente, zero errori,
  due nodi, un'aggiunta misurata, due righe e un percorso cambiato.
- `test_scans_paths_reports_each_divergence`: sette mutazioni, una per
  conteggio, riga, funzione nuova assente, funzione senza riga né motivo,
  funzione rimossa ancora presente, aggiunte misurate e file cambiato non
  elencato, producono errori.
- `test_scans_paths_accepts_a_written_reason_instead_of_a_row`: una funzione
  cambiata senza riga nella tabella ma con un motivo scritto non è un errore.
- `test_scans_paths_rejects_malformed_input`: record mancante o senza
  inventario, sorgenti mancanti o non Python, percorsi cambiati non testuali.

### Limiti

Non esegue il sorgente né legge il repository: i confronti girano su dati
forniti dal chiamante. Non riproduce la stampa, i campi `head` delle tre
modalità (che vengono dal worktree) né i codici di uscita. La modalità `cells`
decodifica l'uscita della raccolta con sostituzione degli errori; qui gli
identificativi arrivano già decodificati e in forma stretta. La modalità
`roles` conserva i confronti fra valori quali sono, senza interpretarli: tipi
coerenti sono responsabilità del record. La matrice dei test copre le
varianti delle sole celle; le altre combinazioni sono coperte una per ramo.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0068.py -k scans --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD precedente `df6a0f8f`, test nuovi) | uscita 1, 76 falliti con `AttributeError` | grezza `f9813d8692e902f60ba369572adea3541a085b189cfde0b432fb012c54bfd470` |
| GREEN | uscita 0, 108 PASS del modulo | grezza `c902c54bbe15b26322d422368d03f0689911e8068f651f8d2cebc2af7175b61a` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py --tb=short`:
  1253 PASS, zero skip (uscita grezza
  `05114a7bb01e3aadfb717dbd22ed17f17ae4c4a3d4059a4c766ac940b919d086`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni).
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`:
  PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque `--ignore`):
  3662 PASS, 3613 sottocasi, 2 skipped condizionali (`tsc` assente dalla shell e
  il benchmark della migrazione linguistica, entrambi fuori da questo change set),
  3 FAIL (uscita grezza
  `ddbb1a401f96d9d1a4e865a2502e2144ab297e0da8b4b136fbc5b89294a836f3`).
  I tre fallimenti sono `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e `test_everything_else_is_identical_to_the_0049_task_stage`.
  Non è PASS. Eseguiti da soli all'HEAD di questa iterazione falliscono allo stesso modo
  (3 falliti, uscita grezza
  `66fd768ba25e1aca04a038f959786ae9b23d094eedc8eab31b33a397298d83dc`):
  sono preesistenti sul branch, che è molto indietro rispetto a `origin/main`, e non
  dipendono da questa modifica.
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS,
  558 sottocasi (uscita grezza
  `ca7f3146719e41811f5bd7ac12a122626642e6d4508d38b127fe125379843643`).

Modulo `scripts/evidence_tools/rem0068.py`, SHA-256
`ec0d6bce477942549228bb74256dff8fa120eb54f5ef4c01c9a47eafc3e72f5d`;
modulo di test SHA-256
`35d21243e24fc5ffe9c9fc90317cbf372c0be1e40c09301b0c7fd94f81d79a00`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 77 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa
iterazione; i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di
OpenCode con SubQ Savant 1.4. Iterazione 77, ciclo 0. HEAD di partenza
`d02b32bf`, worktree pulito e allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga 298 è stata
portata nell'iterazione precedente; la prima riga successiva del gruppo
`298–300` della classificazione, PORT, con sorgente presente in posizione
originale e digest coincidente, è la riga 299
`rem-0068-ciclo2/scans3.py`, le scansioni del ciclo 2 di REM-0068.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate: tredici
coperte dalle fonti alternative dichiarate all'iterazione 10 e la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgenti

- `rem-0068-ciclo2/scans3.py`, riga 299 dell'inventario, SHA-256
  `aac05fac8ac283c42791491d7d82c31973d194f9d4c014bb0884bfb070437e40`,
  16151 byte, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro `development/EXECUTION_STATE.json:23809`.
- La classificazione dell'iterazione 10 assegna il gruppo `298–300` alla
  classe PORT: «Scansioni combinate di REM-0068 e REM-0070. Conservare per
  ciascuna modalità ingressi, conteggi e motivi di rifiuto».
- Il sorgente importa `scans2` da un percorso della postazione e ha tre
  modalità. `cells` e `paths` sono quelle del ciclo 1, invariate: la tabella
  dell'autocontrollo e l'inventario dei percorsi sono quelli del commit di
  esecuzione, che il ciclo 2 non sposta. `roles` esegue i confronti del ciclo 1
  e vi aggiunge quelli del ciclo 2: la sezione del ciclo contro il file del
  verdetto, il file dell'analisi, la sezione del ciclo 1, i commit e l'albero
  di lavoro. Ogni modalità stampa un documento JSON ed esce 0 solo senza
  errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0068.py`.

- `scans_roles_cycle2(record, verdict_file, campaign_result, analysis_file,
  prereview_outcome, measure_file, decision_blob, git_facts)`: porta la parte
  del ciclo 2 della modalità `roles`. Il chiamante fornisce il record
  decodificato, i byte grezzi dei file (`None` se il file è assente) e
  `git_facts`, un oggetto con `head`, `ancestors` (i commit accertati come
  antenati di `head`), le due uscite di `diff --name-only`, le righe di
  `status --porcelain`, `blobs` (`<commit>:<percorso>` → byte),
  `working_tree` (percorso → byte del checkout) e `blob_ids`
  (`<commit>:<percorso>` → id dell'oggetto Git). `decision_blob` è l'uscita di
  `git show` del commit e del file della decisione.
- Il risultato è `{"compared", "errors", "execution_commit", "head",
  "section"}`. Nel record coerente delle prove i confronti del ciclo 2 sono 89.
  I messaggi d'errore sono quelli del sorgente, con lo stesso prefisso
  `cycle 2: ` e nello stesso ordine. Conserva la struttura condizionale del
  sorgente: i confronti su campagna, gate, esito della revisione e misura
  dell'ambiente si eseguono solo quando il dato corrispondente esiste.
- Costanti `CYCLE2_RECORD`, `CYCLE2_ROLE_KEYS`, `CYCLE2_ITALIAN` e
  `CYCLE2_ATTEMPT_FIELDS`, con i valori del sorgente.
- Validazione: una struttura che non è un oggetto, un elenco o un testo dove
  il sorgente si aspetta quel tipo, un intero donde è richiesto (un booleano
  non è un intero), una chiave non testuale e un dato Git mancante sollevano
  `ValueError`, l'errore tipizzato del modulo. Come nel sorgente, una riga di
  cui mancano campi facoltativi produce errori nel riepilogo senza fermare la
  scansione.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0068.py`, 59 casi nuovi):

- `test_scans_roles_cycle2_accepts_a_coherent_record`: record coerente, zero
  errori, 89 confronti, commit di esecuzione e HEAD dichiarati.
- `test_scans_roles_cycle2_reports_each_divergence`: 47 mutazioni, una per
  ciascun confronto o famiglia di confronti del sorgente, producono errori.
- `test_scans_roles_cycle2_requires_every_ancestor`: senza antenati accertati
  i tre commit nominati producono tre errori di antenato.
- `test_scans_roles_cycle2_checks_the_gate_when_present`: con campagna
  eseguita e gate presenti il confronto dei loro HEAD e quello di antenato
  girano; un gate con HEAD diverso è segnalato.
- `test_scans_roles_cycle2_checks_the_review_outcome_when_present`: con
  l'esito della revisione presente si confrontano digest, verdetto, HEAD,
  conteggio dei bloccanti e identità del revisore; un esito alterato fa
  fallire il confronto del digest.
- `test_scans_roles_cycle2_rejects_malformed_input`: record mancante o senza
  sezioni, fatti Git mancanti o incompleti, file in un tipo errato.

### Limiti

Non esegue il sorgente né legge il repository: i confronti girano su dati
forniti dal chiamante. Non riproduce la stampa né il codice di uscita. La parte
del ciclo 1 del sorgente, che viene da `scans2.py`, non è portata: quel file
non è una riga dell'inventario, e `scans_roles` porta un altro script del
ciclo 1 (`record/scans.py`). Il conteggio `compared` copre quindi solo i
confronti del ciclo 2: il sorgente vi somma quelli del ciclo 1 e riporta la
somma in `compared_of_cycle_1`. Quando il file del verdetto o quello
dell'analisi è assente il sorgente registra l'errore e poi si ferma con
`FileNotFoundError`; qui i confronti che ne dipendono sono saltati e il
riepilogo è restituito. L'oggetto `decision_blob` è risolto dal chiamante su
`<commit>:<file>` della decisione. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider
reports/tests/test_rem0075_rem0068.py -k cycle2 --tb=short`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo all'HEAD precedente `d02b32bf`, test nuovi) | uscita 1, 60 falliti con `AttributeError` | grezza `0bd9419ed9eb204de20b0cb606472976f9854c0ab4c2247e82705001f3a8f7c5` |
| GREEN | uscita 0, 59 PASS della selezione | grezza `39fbbb69250ea44c9f684381d5cb4d4d468c2ac4a301224978bf05a11fd485b4` |

- Modulo completo `reports/tests/test_rem0075_rem0068.py`: 167 PASS, zero
  skip (uscita grezza
  `2a284c94f246d06f9d87e18ec257f7a18b40c7cfcb41961fd0c902046e218f07`).
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q
  reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py
  --tb=short`: 1312 PASS, zero skip (uscita grezza
  `906b95eec7d4ef6e716ba99a585231d8cfb9ffb2c851e47d55ebd599822e8a6e`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni).
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`:
  PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque `--ignore`):
  3721 PASS, 3613 sottocasi, 2 skipped condizionali (`tsc` assente dalla shell e
  il benchmark della migrazione linguistica, entrambi fuori da questo change set),
  3 FAIL (uscita grezza
  `a8f2479b14e4c3c21fad4752fbb618a01252c2db368886565e320e0fc686c245`).
  I tre fallimenti sono `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e `test_everything_else_is_identical_to_the_0049_task_stage`
  (`reports/tests/test_rem0032_relay_probe.py`). Non è PASS. Sono preesistenti sul
  branch, che è molto indietro rispetto a `origin/main`, e non dipendono da questa
  modifica: riguardano partizione del percorso rapido, registro di conformità e
  digest del profilo Compose.
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS,
  558 sottocasi (uscita grezza
  `97026f419212f545a24ed0e2fb20c9fc7cd02734d2415c1b0152ae6643f43716`).

Modulo `scripts/evidence_tools/rem0068.py`, SHA-256
`514f5269cc6cccac836298376a2276815bad71493f9a7fc0467de501d6901973`;
modulo di test SHA-256
`40b5a0dd9608360a0aa870d3c783faba220bacc713f5054f02e7725075385263`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 78 di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode, modello `opencode-go/subq-savant-1.4-free`, fornitore
Subquadratic (`SUBQ-IMPLEMENTATORE`, 2026-12-16) in questa iterazione; i lavori
precedenti sono di Codex (OpenAI, `gpt-6.3-astra`) e di OpenCode con SubQ Savant
1.4. Iterazione 78, ciclo 0. HEAD di partenza `a91252c1`, worktree pulito e
allineato al remoto.

La decisione `REM-0075-TRANSFER-PERIMETER (2026-12-17)` ha adottato l'opzione
1, il trasferimento completo delle righe residue, una per iterazione. Questa
iterazione prosegue il trasferimento. Scelta della riga: la riga 299 è stata
portata nell'iterazione precedente; la prima riga successiva del gruppo
`298–300` della classificazione, PORT, con sorgente presente in posizione
originale e digest coincidente, è la riga 300 `rem-0070/prereview-20261212/scan.py`,
le scansioni combinate di REM-0070.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`; 184
presenti nella posizione originale con digest coincidente; 14 assenti, nessun
digest difforme. Le quattordici assenze sono quelle già registrate: tredici
coperte dalle fonti alternative dichiarate all'iterazione 10 e la riga 133
`rem-0019-r1m/check_evidence.py`, non elencata là, della cui assenza do atto
senza attribuirle una copia.

### Sorgente

- `rem-0070/prereview-20261212/scan.py`, riga 300 dell'inventario, SHA-256
  `a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f`,
  4339 byte, file regolare senza link nella posizione originale, con digest
  coincidente; riscontro
  `assurance/OCOR-DEV-REM-0070-RCCAD/OCOR-DEV-REM-0070.json:1592`.
- La classificazione dell'iterazione 10 assegna il gruppo `298–300` alla
  classe PORT: «Scansioni combinate di REM-0068 e REM-0070. Conservare per
  ciascuna modalità ingressi, conteggi e motivi di rifiuto».
- Il sorgente ha tre modalità, scelte dal primo argomento. `cells` controlla
  la tabella dell'autocontrollo del record dell'unità: per ogni riga i campi
  `file`, `function`, `paths` e `tests`, l'esistenza del file, la forma di ogni
  identificativo di test, e per ogni cella lo stato `PASS`, `FIXED` o `N/A` con
  una descrizione di almeno cinque parole; una riga che rilegge dati esterni
  non può dichiarare `N/A` i controlli di decodifica, tipi e numeri finiti, e
  una cella `FIXED` nomina la classe del difetto; infine confronta i test citati
  con quelli raccolti da `pytest --collect-only` e ne riporta il digest.
  `roles` confronta i fatti che il record ripete in più punti (un solo
  implementatore OpenAI con processo, modello ed effort, revisione, verifica e
  campagna non eseguite, commit del gate uguale a quello della suite del task)
  e chiede a Git se quel commit è antenato del riferimento scansionato, con
  intervallo di percorsi vuoto. `digests` confronta l'inventario dei percorsi
  dichiarato nel record con due revisioni dello script validato e con un
  intervallo fisso di percorsi cambiati, e ricontrolla per SHA-256 i file grezzi
  archiviati. Ogni modalità stampa un documento JSON ed esce 0 solo senza
  errori.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0070.py`.

- `scan_cells(rows, file_exists, collection_stdout)`: porta la modalità
  `cells`. Il chiamante fornisce le righe decodificate, un predicato
  `file_exists(path) -> bool` e l'uscita grezza della raccolta; il risultato è
  `{"status", "rows", "cells", "cell_counts", "test_ids",
  "collection_sha256", "errors"}`, con gli stessi conteggi del sorgente. La
  decodifica dell'uscita è UTF-8 rigida, gli identificativi raccolti si
  ricavano dalle righe come nel sorgente (`line.split('[', 1)[0]`) e il digest
  è quello dei byte grezzi.
- `scan_roles(record, git_facts)`: porta la modalità `roles`. Il chiamante
  fornisce il record decodificato e i fatti Git già acquisiti,
  `{"is_ancestor": bool, "diff": [percorso, …]}`; il risultato è
  `{"status", "compared", "implementer_providers",
  "recorded_gate_and_task_suite_commit", "errors"}`. Nel record coerente i
  confronti sono 9, come nel sorgente.
- `scan_digests(record, changed, blobs, old_files)`: porta la modalità
  `digests`. Il chiamante fornisce il record decodificato, i percorsi
  cambiati, i blob per `<commit>:<percorso>` e i file archiviati per percorso
  relativo alla directory dell'archivio; il risultato è
  `{"status", "records", "record_inputs", "raw_files_checked", "errors"}`.
- Costanti `SCAN_RECORD`, `SCAN_EXTERNAL_CHECKS`, `SCAN_CELL_STATUSES`,
  `SCAN_TEST_ID` e `SCAN_ROLES_COMPARED`, con i valori del sorgente.
- Validazione: una struttura che non è un oggetto o un elenco dove il sorgente
  si aspetta quel tipo, un intero dove è richiesto (un booleano non è un
  intero), una chiave non testuale, un'uscita non decodificabile in UTF-8, un
  dato Git mancante e un JSON non valido sollevano `ValueError`, l'errore
  tipizzato del modulo. Le condizioni che il sorgente verifica con
  un'asserzione sono raccolte nel campo `errors` senza fermare la scansione,
  salvo quelle strutturali.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0070.py`, 51 casi):

- `test_scan_cells_accepts_a_coherent_table`: due righe, quattro celle,
  conteggi per stato, due test raccolti, digest dell'uscita grezza e zero
  errori.
- `test_scan_cells_reports_each_invalid_row`: 11 mutazioni, una per ciascuna
  condizione del sorgente (campo mancante o vuoto, percorso senza file,
  identificativo malformato, stato non ammesso, separatore assente,
  descrizione breve, `N/A` su controllo esterno, `FIXED` senza classe).
- `test_scan_cells_requires_an_exact_collection`: un caso mancante e uno in
  più producono l'errore di confronto.
- `test_scan_cells_rejects_malformed_input`: righe non elenco, riga non
  oggetto, predicato non chiamabile, uscita non bytes o non UTF-8, campi di
  tipo errato.
- `test_scan_roles_accepts_a_coherent_record`: 9 confronti, provider
  dichiarato, commit registrato e zero errori.
- `test_scan_roles_reports_each_divergence`: 10 mutazioni (secondo
  implementatore, fornitore, campo identitario, revisione, verifica,
  campagna, commit, antenato, intervallo).
- `test_scan_roles_rejects_malformed_input`: record non oggetto, fatto Git
  mancante o di tipo errato, implementatori non elenco.
- `test_scan_digests_accepts_the_archived_files`: percorso del record,
  numero di input dichiarati, file grezzi controllati e zero errori.
- `test_scan_digests_reports_each_divergence`: 7 mutazioni (percorso sotto
  `inputs/` o `reports/evidence/`, secondo record di assurance, digest di un
  input, del log del task, della receipt o di un log della receipt).
- `test_scan_digests_rejects_malformed_input`: blob mancante, file
  archiviato mancante, receipt non JSON o senza elenco di passi, input non
  testuale, percorso non testuale.

### Limiti

Non esegue il sorgente né legge il repository: tutti i dati sono forniti dal
chiamante. Non riproduce la stampa né il codice di uscita. Il campo `head` di
alcuni documenti del sorgente non è riprodotto. `raw_files_checked` è
calcolato sui file davvero controllati (i due archiviati più un log per ogni
passo `PASS` della receipt); il sorgente stampa il valore letterale 54 per i
dati storici. Il sorgente si ferma alla prima asserzione fallita, il port le
raccoglie. Il confronto con l'ambiente `acquisition-c3ab626c` è modellato: il
chiamante fornisce i byte dei file archiviati, non la directory. Rollback per
revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0070.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto alle costanti, funzioni assenti) | uscita 1, 51 falliti con `AttributeError` | grezza `87d4e0942cb21ff168a0a0caa2690157f444365b085a4a7fdb8d12cf99917204` |
| GREEN | uscita 0, 51 PASS | grezza `b1e61cb15c70338ab3850ed28211b1ccca8f01e0f7a3ca762b8f684cd3d41218` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1363 PASS, zero skip (uscita grezza `4d2c569470f7303e66bd699637ab97bfa6c36a6653bdc086dfb143c5bcdda5bc`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni).
  Sono ammessi nell'elenco dei percorsi `reports/tests/test_rem0075_rem0070.py`
  e `scripts/evidence_tools/rem0070.py`; `OCOR_PLAN_RUN_STATE.json` è assestato
  dal validatore, non scritto a mano.
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore`): 3772 PASS, 3613 sottocasi, 2 skipped condizionali, 3 FAIL
  (uscita grezza
  `4a685860f500a671c7bd7f2f1ea6ac4ec91e366509ab58b672160a2e6a357eeb`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza `0ec46237c12d6b3bfe6b057878929be9ad115f26e514c1d2d80fc3a8aa868117`).

Modulo `scripts/evidence_tools/rem0070.py`, SHA-256
`370eff1311d4da1895f109ef1748da2127b73e2a835c14bab7276e779e02ccb1`;
modulo di test SHA-256
`3acc97c751482861eb5f30c5417fec4b2a8c3d8aa424141ade09b6e4bd678539`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 79 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `bc3eb3c7`. Riga 276
dell'inventario, `rem-0046/build_reverse_index.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1
di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il
trasferimento. Scelta della riga: è la prima riga dell'inventario, in
ordine di tabella, della classe PORT, con sorgente presente in posizione
originale e digest coincidente, che nessuna sezione precedente del dossier
ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0046/build_reverse_index.py`, riga 276 dell'inventario, SHA-256
  `743d76a504972665e270a7f2d0788e80ab8364a7afec1e272daf58be72756a1b`,
  4148 byte, file regolare senza link nella posizione originale, con
  digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0046-RCCAD/OCOR-DEV-REM-0046.json:1738`.
- La classificazione dell'iterazione 10 assegna la riga 276 alla classe
  PORT: «Costruzione dell'indice inverso di REM-0046 dai dati curati».
- Il sorgente costruisce
  `reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json`
  (REM-0046, `NCR-PLAN-006`): legge il Register v1.1 dei requisiti, il
  backlog approvato, ogni file `test_*.py` sotto `ocor-runtime/tests` e
  `reports/tests`, e i record di assurance delle REM nominati dai file di
  test. Per ogni file lega i requisiti che il testo nomina, quelli dei task
  che possiedono il file, quelli dei casi dei record di remediation e, solo
  se non c'è altro legame, quelli dei task soggetto curati. Un file senza
  legami è una lacuna: il sorgente stampa le lacune, non scrive l'indice ed
  esce con codice 2.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0046.py`.

- `register_requirements(register_text)`: le righe di tabella del Register
  lette con l'espressione del sorgente, ordinati e distinti; un numero
  diverso da 285 è rifiutato, come l'asserzione del sorgente.
- `named_requirements(test_source, known)`: gli identificativi noti
  nominati nel testo, con `\b(?:BR|FR|NFR)-\d{3}\b` e intersezione con il
  Register.
- `owning_tasks(path, tasks)`: i task che elencano il percorso in
  `expected_file_areas`, nell'ordine del backlog, più `OCOR-DEV-NNNN`
  ricavato dal nome `test_ocor_dev_NNNN.py` quando quel task esiste e non è
  già elencato.
- `remediation_bindings(path, known, records)`: per un percorso che nomina
  una REM, i legami dei record di assurance di quella REM, per percorso del
  record ordinato e requisito ordinato; `requirement_results` non elenco
  non produce legami, le voci non oggetto sono ignorate e un
  `requirement_id` nullo o assente non produce legame, perché la sorgente
  converte `None` in stringa e non lega; un tipo diverso solleva
  `ValueError` (riparazione VF-001, `ccf1447c`).
- `subject_bindings(path, tasks, curated)`: per un percorso curato, i
  requisiti dei task soggetto con la motivazione registrata; un task
  soggetto assente dal backlog è un errore.
- `build_index(files, register_text, tasks, records, curated)`: compone il
  ciclo del sorgente e restituisce
  `{"status", "gaps", "tests", "index"}`; con lacune `status` è `GAPS`,
  `index` è `None` e il chiamante decide l'uscita `GAP_EXIT` 2, come il
  sorgente.
- `render_index(index)`: il testo canonico
  `json.dumps(index, indent=2, sort_keys=True) + "\n"`.
- Costanti `REQUIREMENT`, `REGISTER_ROW`, `DEV_TEST`, `REM_TEST`,
  `EXPECTED_REQUIREMENTS`, `GAP_EXIT`, `TASK_SOURCE`,
  `REQUIREMENT_REGISTER`, `INDEX_ID`, `SCHEMA_VERSION`, `PRODUCED_BY`,
  `NATURE` e `BASIS_KINDS`, con i valori del sorgente.
- Validazione: una struttura che non è un oggetto o un elenco dove il
  sorgente si aspetta quel tipo, un identificativo di requisito malformato,
  una chiave non testuale, un task o un file duplicato, un percorso vuoto e
  un record malformato sollevano `ValueError`, l'errore tipizzato del
  modulo. Le asserzioni del sorgente diventano rifiuti tipizzati: il
  Register con un numero diverso di requisiti, il task soggetto assente.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0046.py`, 35 casi):

- `test_register_requirements_reads_every_row`: 285 righe con e senza
  apici inversi, una riga duplicata assorbita.
- `test_register_requirements_refuses_a_different_count`: 0, 284 e 286
  righe distinte.
- `test_register_requirements_refuses_malformed_text`: 4 valori non
  testuali.
- `test_named_requirements_intersects_the_register`: duplicati, ignoto,
  confine di parola e intersezione vuota.
- `test_named_requirements_refuses_malformed_input`: 5 casi di sorgente o
  elenco malformati.
- `test_owning_tasks_follows_the_backlog_order_and_the_dev_name`: ordine
  del backlog, aggiunta dal nome del task, nessuna aggiunta per un task
  inesistente o già elencato, percorso che non termina col nome atteso.
- `test_owning_tasks_refuses_malformed_tasks`: 6 casi (identificativo,
  aree, requisiti, duplicato, non elenco, voce non oggetto).
- `test_remediation_bindings_are_sorted_by_record_path`: percorso del
  record ordinato, voce non oggetto e `None` ignorati, elenco dei casi non
  elenco, REM estranea ignorata, percorso senza REM.
- `test_remediation_bindings_refuses_malformed_records`: 4 casi.
- `test_remediation_bindings_ignore_a_null_or_absent_requirement_id`: 2
  casi (nullo, assente); il legame delle altre voci resta.
- `test_subject_bindings_only_for_the_curated_path`: legame curato con
  motivazione e percorso non curato.
- `test_subject_bindings_refuse_an_unknown_subject_task`.
- `test_build_index_matches_the_source_oracle`: il mondo sintetico
  confrontato con la trascrizione indipendente del ciclo del sorgente; i
  campi fissi dell'indice; il caso del solo nome nel test.
- `test_build_index_returns_the_gaps_without_an_index`: lacuna, nessun
  indice, uscita 2.
- `test_build_index_refuses_malformed_files`: 5 casi.
- `test_render_index_is_the_canonical_json`: uguaglianza con
  `json.dumps(..., indent=2, sort_keys=True) + "\n"` e andata e ritorno.
- `test_render_index_refuses_malformed_or_unserialisable_input`: 4 casi,
  compreso un oggetto non serializzabile.

### Limiti

Non esegue il sorgente e non legge il repository: il Register, il backlog,
i testi dei test e i record sono forniti dal chiamante. Non riproduce la
stampa né il codice di uscita: restituisce lo stato con le lacune. Il
sorgente passa dal filesystem e da `pathlib`; il port riceve i percorsi
relativi già risolti. Un `requirement_id` nullo o assente non produce
legame, come nella sorgente; un tipo diverso da stringa e da nullo è
rifiutato con `ValueError`. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0046.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto alle costanti, funzioni assenti) | uscita 1, 35 falliti con `AttributeError` | grezza `774a1697f258e596466402aec7b7b169269ad2c5c22abab93e506a9e0fc09adf` |
| GREEN | uscita 0, 35 PASS | grezza `4ae32d4b44fc6466e40994b34ac502cb93aa0f22a73a6b922c7819980d353b2f` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1398 PASS, zero skip (uscita grezza `803accb6e218c27e5ce8ec414a0161b73e96f5745e118eaa4343ba799147a3ad`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS, 37 controlli PASS e 2 NOT_EXECUTED (markdownlint e Mermaid esterni).
  Sono ammessi nell'elenco dei percorsi `reports/tests/test_rem0075_rem0046.py`
  e `scripts/evidence_tools/rem0046.py`; `OCOR_PLAN_RUN_STATE.json` è assestato
  dal validatore, non scritto a mano.
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore` degli script di conformità): 3 failed, 3807 passed, 2 skipped, 10 deselected, 3613 subtests passed in
  450.00s (uscita grezza
  `d7795e2e3ed516c9677877e4d435084ed0e09b87eca4a2e93b8825ac52e5db56`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza
  `97026f419212f545a24ed0e2fb20c9fc7cd02734d2415c1b0152ae6643f43716`).

Modulo `scripts/evidence_tools/rem0046.py`, SHA-256
`04c461e8fd0d0130fb020d3d0dccc4847e9150ebed89d4976521599656700c50`; modulo di test SHA-256 `956dee24da749f75c19d201cd7c49aa4af1dc00a47d1dbc05feb9e69eb4a5c21`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 80 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `12fcba84`. Riga 277
dell'inventario, `rem-0059/iter9/cell_scan.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1
di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il
trasferimento. Scelta della riga: è la prima riga dell'inventario, in
ordine di tabella, della classe PORT, con sorgente presente in posizione
originale e digest coincidente, che nessuna sezione precedente del dossier
ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0059/iter9/cell_scan.py`, riga 277 dell'inventario, SHA-256
  `b01b28f56d17bcbd2a1a302c88f27156495bc5cd0939b7817630dc680cc6ce8d`,
  3563 byte, 62 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.json:1771`.
- La classificazione dell'iterazione 10 assegna la riga 277 al gruppo
  «277,279,292» della classe PORT: «Conteggio e rilievi sulle celle dei
  record di REM-0059, REM-0060 e REM-0063». Il port copre il calcolo
  condiviso; le altre due varianti si portano nelle loro iterazioni.
- Il sorgente è la scansione meccanica della tabella
  `input_robustness_self_check` del record dell'unità REM-0059, prescritta
  da `SELF-CHECK-CELL-SCAN (2026-11-09)` punti 1–4: campi obbligatori di
  ogni riga, colonne dichiarate uguali a quelle dei controlli, conteggi di
  PASS, FIXED, N/A e OTHER, motivi delle celle N/A (in particolare sui
  percorsi che rileggono dati archiviati), classe del difetto richiesta
  nelle celle FIXED, e prova con `pytest --collect-only` che ogni test
  citato è raccolto. Stampa un referto JSON ed esce 1 con almeno un errore.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0059.py`.

- `normalise_collected(stdout)`: gli identificativi raccolti come li
  normalizza il sorgente. Ogni riga che contiene `::` conserva la parte
  prima della prima `[`; un identificativo senza il prefisso
  `ocor-runtime/` o `reports/` si intende relativo a `ocor-runtime`, dove
  pytest può stamparlo; per ogni identificativo con esattamente due `::` si
  aggiunge anche la forma appiattita, primo e ultimo segmento.
- `scan(record, collect_stdout, collect_exit)`: il ciclo del sorgente su un
  record già decodificato e sull'uscita della raccolta. Restituisce il
  referto con le stesse chiavi, nello stesso ordine e con gli stessi valori:
  `rows`, `cells`, `counts` (`PASS`, `FIXED`, `N/A`, `OTHER`),
  `cited_tests`, `collected_cited`, `collect_exit`, `errors`.
- `render(report)`: il testo stampato dal sorgente,
  `json.dumps(report, indent=2)` più un a capo finale.
- `exit_code(report)`: 1 se il referto ha errori, altrimenti 0.
- Costanti `REREAD_COLUMNS`, `REREAD_MARKERS` (la stessa espressione
  regolare del sorgente, senza distinzione di maiuscole), `REVIEWED_NA`
  con le sei righe riviste a mano, `ROW_FIELDS` e `COUNT_KEYS`.
- Validazione: record, controllo e righe devono essere oggetti con chiavi
  testuali; le colonne un elenco di stringhe; la tabella un elenco; i test
  un elenco di stringhe; i controlli una mappa di stringhe; le celle
  stringhe; `collect_exit` un intero, mai un booleano; l'uscita della
  raccolta una stringa. Un valore malformato solleva `ValueError`, l'errore
  tipizzato del modulo. Il referto consegnato a `render` e `exit_code` è
  validato come record chiuso.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0059.py`, 25 funzioni e 49 casi):

- `test_clean_record_counts_the_pass_cells`: referto uguale alla
  trascrizione del sorgente, conteggi, righe, celle, nessun errore, test
  citati e raccolti.
- `test_missing_row_fields_are_reported`: i quattro campi obbligatori.
- `test_columns_must_match_the_checks`.
- `test_na_requires_a_one_sentence_reason`: quattro forme, con il confine
  delle quattro parole.
- `test_na_on_a_reread_path_is_refused`,
  `test_na_on_a_reread_path_with_an_excluding_reason_is_accepted` (cinque
  motivi ammessi), `test_na_on_a_non_reread_column_is_not_checked`,
  `test_reviewed_rows_are_exempt` (le sei righe) e
  `test_reread_markers_are_case_insensitive`.
- `test_fixed_requires_the_class_of_the_defect`,
  `test_unknown_cell_prefix_is_other`,
  `test_a_cell_prefix_is_matched_before_the_rest`.
- `test_cited_test_without_its_function_is_an_error_and_not_counted`,
  `test_every_cited_test_must_be_collected`, `test_collected_normalisation`,
  `test_collect_exit_is_carried_into_the_report`.
- `test_cells_count_only_the_checks_cells`,
  `test_report_key_order_is_the_source_order`,
  `test_render_is_the_indented_json_with_a_newline`,
  `test_exit_code_is_one_only_with_errors`.
- `test_generated_records_match_the_source`: 60 record generati con seme
  `190079`, confrontati con la trascrizione indipendente del sorgente.
- Malformati, tutti rifiutati con `ValueError`:
  `test_scan_rejects_a_malformed_record` (14 casi),
  `test_scan_rejects_malformed_collection_inputs` (6),
  `test_normalise_collected_rejects_malformed_input` (4),
  `test_render_and_exit_reject_a_malformed_report` (4).

### Limiti

Non esegue `pytest` e non legge il repository né il file del record: il
record è decodificato dal chiamante e gli identificativi raccolti vengono
dalla sua raccolta. Il comando di raccolta e la radice del progetto
restano fuori. I valori predefiniti di `row.get` diventano stringa vuota o
elenco vuoto; un valore non testuale è rifiutato invece di essere
trattato come assente. `REVIEWED_NA` è fissa come nel sorgente, anche se
il record per cui è stata rivista cambia. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0059.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto alle costanti, funzioni assenti) | uscita 1, 49 falliti con `AttributeError` | grezza `9b05b6a9c07c6502818f8e00a60e26bf7bc5f34fbca80b6f54994c4c8816bdba` |
| GREEN | uscita 0, 49 PASS | grezza `552b2d3ddd221decc25b20aac5089a6447fa93de444d79a090700c3c3cc58441` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1447 PASS, zero skip (uscita grezza `e119723747c53cdade89d1fc60d343729a0b34fd63a08181e2dc4a6ba554414a`).
- Guard dell'aggregato `validation-closure`, suite completa con
  `-m "not requires_live_stack"` e i cinque `--ignore` degli script con
  `sys.exit` a livello di modulo: 3 failed, 3856 passed, 2 skipped,
  10 deselected, 3613 sottocasi, in 442,67 s (uscita grezza
  `82e49f273316bc3f3cea33d9e771024fb65510527f9ea4507ced326c947ff3e3`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- Guard dei sette moduli di CI dell'aggregato (`test_generate_contracts_reference_resolution`,
  `test_language_migration_benchmark_harness`, `test_qualifying_campaign_guard`,
  `test_fuseki_archive_acquisition`, `test_kind_teardown_observation`,
  `test_ci_fuseki_archive`, `test_local_lane_campaign`): 659 PASS,
  2 skipped condizionali, 558 sottocasi (uscita grezza
  `00ba09b87080802e411b42e418709f45b9567849a6b6621ac520972e608e17a4`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza
  `97026f419212f545a24ed0e2fb20c9fc7cd02734d2415c1b0152ae6643f43716`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  la prima esecuzione esce 1 con verdetto FAIL (36 PASS, 2 NOT_EXECUTED,
  1 FAIL) perché riscrive i due file di piano; la seconda esce 0 con
  verdetto PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni
  non eseguibili). Sono ammessi nell'elenco dei percorsi
  `reports/tests/test_rem0075_rem0059.py` e `scripts/evidence_tools/rem0059.py`;
  `OCOR_PLAN_RUN_STATE.json` è assestato dal validatore, non scritto a mano.
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0059.py`, SHA-256
`1938d2131bafbe519757f379d34b3931fbeb4833ece5390ad3380276e719e258`; modulo di
test SHA-256 `7c5d7066e9ba1383253a4123dcd3c943e48b56eac5bbc30daae589e6e90f39e1`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 81 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `e1362d78`. Riga 278
dell'inventario, `rem-0060/iter2/registry_check.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1
di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il trasferimento.
Scelta della riga: è la prima riga dell'inventario, in ordine di tabella,
della classe PORT, con sorgente presente in posizione originale e digest
coincidente, che nessuna sezione precedente del dossier ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0060/iter2/registry_check.py`, riga 278 dell'inventario, SHA-256
  `66d9a300c91241acdf38dd0352ba232156b135fed15903c56ef91061476831af`,
  2730 byte, 37 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `development/EXECUTION_STATE.json:2987`.
- La classificazione dell'iterazione 10 assegna la riga 278 al gruppo
  «278,290» della classe PORT: «Integrità dei riferimenti al registro e
  confronto di intestazioni e stati, mantenendo distinte le anomalie
  storiche». Il port copre il calcolo condiviso; la variante 290 si porta
  nella sua iterazione.
- Il sorgente applica STATE-REGISTRY-FULL-COMMIT e il punto 3 di
  DR-STATUS-CLOSURE-SYNC alle voci `blockers` dello stato: per ogni voce la
  cui evidenza punta a una decision request esige commit e sha256 completi,
  controlla che il commit esista e sia antenato del branch `origin/`
  dichiarato, confronta l'impronta del file registrato e, per le voci con
  `po_decision_ref` e una storia di stato aperta dopo il taglio del
  10 novembre 2026, confronta l'intestazione di stato della richiesta con lo
  stato del registro e la sua impronta. Stampa un referto JSON ed esce 1 con
  almeno un errore.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale. Modulo `scripts/evidence_tools/rem0060.py`.

- `check_registry(state, commit_exists, is_ancestor, show)`: il ciclo del
  sorgente su uno stato già decodificato, con tre accessori Git iniettati
  (`commit_exists(commit)`, `is_ancestor(commit, ref)` e
  `show(commit, path)` che restituisce i byte). Restituisce il referto con le
  stesse chiavi, nello stesso ordine e con gli stessi valori:
  `checked_entries`, `errors` come coppie (identificativo, messaggio) e
  `open_decision_requests`.
- `render(report)`: il testo stampato dal sorgente, `json.dumps(report,
  indent=1)` più un a capo finale.
- `exit_code(report)`: 1 se il referto ha errori, altrimenti 0.
- Costanti `INSTALLED` (il taglio `2026-11-10T00:06`), `COMMIT` e `DIGEST`
  (le due espressioni regolari del sorgente) e `REPORT_FIELDS`.
- Validazione: lo stato e le voci devono essere oggetti con chiavi
  testuali; `blockers` un elenco; identificativo e stato stringhe; il
  percorso dell'evidenza una stringa; commit, branch e sha256 stringhe;
  `status_history` un elenco di oggetti con `status` e `until` stringhe;
  `po_decision_ref` un oggetto con commit e percorso stringhe; i tre
  accessori richiamabili e i loro esiti booleani, i byte dell'accessore di
  contenuto `bytes`. Un valore malformato solleva `ValueError`, l'errore
  tipizzato del modulo; a differenza del sorgente, che con `str` converte il
  percorso e andrebbe in crash sugli altri tipi, un campo del tipo sbagliato
  è rifiutato. Il referto consegnato a `render` e `exit_code` è validato come
  record chiuso.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0060.py`, 22 funzioni e 61 casi):

- `test_clean_state_reports_nothing`: referto uguale alla trascrizione del
  sorgente, un ingresso controllato, nessun errore.
- `test_open_decision_requests_are_listed`: solo gli stati che contengono
  `OPEN`, `DECISION` e `REQUIRED`.
- `test_entries_without_a_decision_request_path_are_skipped`: evidenza
  assente, non oggetto, senza percorso o con un percorso esterno alle
  decision request.
- `test_abbreviated_commit_or_sha256_is_an_error` (7 casi: commit corto,
  maiuscolo, non esadecimale o vuoto; sha256 corto, maiuscolo o vuoto),
  `test_missing_commit_is_an_error`,
  `test_commit_not_on_origin_branch_is_an_error` (il messaggio nomina il
  branch), `test_sha256_mismatch_is_an_error`.
- `test_reference_header_and_digest_are_checked_after_the_cutoff`,
  `test_reference_header_mismatch_is_an_error`,
  `test_reference_header_is_compared_before_a_parenthesis`,
  `test_reference_digest_mismatch_is_an_error`.
- `test_history_before_the_cutoff_is_not_checked`: la richiesta non viene
  nemmeno letta.
- `test_the_earliest_open_history_entry_governs`: con una voce aperta prima
  del taglio il confronto non avviene; togliendola, l'errore di impronta
  compare.
- `test_render_is_the_indented_json_with_a_newline` (indentazione di 1),
  `test_exit_code_is_one_only_with_errors`.
- `test_generated_states_match_the_source`: 60 stati generati con seme
  `190080`, confrontati con la trascrizione indipendente del sorgente.
- Malformati, tutti rifiutati con `ValueError`:
  `test_check_rejects_a_malformed_state` (22 casi),
  `test_check_rejects_a_non_callable_accessor` (3),
  `test_check_rejects_non_boolean_accessor_results`,
  `test_check_rejects_a_non_bytes_blob`,
  `test_check_rejects_a_reference_that_is_not_utf8`,
  `test_render_and_exit_reject_a_malformed_report` (11).

### Limiti

Non esegue Git e non legge né il repository né il file di stato: lo stato è
decodificato dal chiamante e i contenuti arrivano dagli accessori iniettati.
Non distingue un percorso inesistente da un errore di lettura: il lettore è
del chiamante, e un contenuto non UTF-8 della richiesta è rifiutato con
`ValueError`. La richiesta riferita si legge una volta sola, invece delle due
del sorgente, perché l'accessore è assunto deterministico. Il ramo finale del
sorgente su `blocked_tasks_after_decision` non ha effetto osservabile e non è
trasferito. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0060.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto alle costanti, funzioni assenti) | uscita 1, 61 falliti con `AttributeError` | grezza `6a0342b90c6001e47ee86eef3db4f40056ca51e7036ed46cd13ce6f12bb333f7` |
| GREEN | uscita 0, 61 PASS | grezza `17e5d8fbe3b40e8ab1164460cdbc97a8f039df0eb27bcee6d6483cabe3357cf9` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1508 PASS, zero skip (uscita grezza `529f6320b76162dd011e3869a0e867b66c6ef7d204788e2997092a68a8e5186f`).
- Guard dell'aggregato `validation-closure`, suite completa con
  `-m "not requires_live_stack"` e i cinque `--ignore` degli script con
  `sys.exit` a livello di modulo: 3 failed, 3919 passed,
  10 deselected, 3613 sottocasi, in 453,51 s (uscita grezza
  `111720b2f3f90bc7d764b74c68a3d46473e3f1e06356ebb81a2915584f4f7bc3`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- Guard dei sette moduli di CI dell'aggregato (`test_generate_contracts_reference_resolution`,
  `test_language_migration_benchmark_harness`, `test_qualifying_campaign_guard`,
  `test_fuseki_archive_acquisition`, `test_kind_teardown_observation`,
  `test_ci_fuseki_archive`, `test_local_lane_campaign`): 659 PASS,
  2 skipped condizionali, 558 sottocasi (uscita grezza
  `2f8ed27144bfc01383cf9ba99e0044ac65585f4828db34105528db2178207cc0`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  la prima esecuzione esce 1 con verdetto FAIL (36 PASS, 2 NOT_EXECUTED,
  1 FAIL) perché riscrive i file di piano; la seconda esce 0 con
  verdetto PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni
  non eseguibili) e la terza lascia i file identici. Sono ammessi
  nell'elenco dei percorsi `reports/tests/test_rem0075_rem0060.py` e
  `scripts/evidence_tools/rem0060.py`; `OCOR_PLAN_RUN_STATE.json` è
  assestato dal validatore, non scritto a mano.
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0060.py`, SHA-256
`a2cbd546f7b4334e7a0bcd544068acd81a88325eceee3cbf2031052f1cbfa789`; modulo di
test SHA-256 `d9b1573289e87c58330a105c03b29745b6f9acc3233a0b98ad140976c29c4cf4`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 82 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `288ae294`. Riga 279
dell'inventario, `rem-0060/iter6/cell_scan.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1
di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il
trasferimento. Scelta della riga: è la prima riga dell'inventario, in
ordine di tabella, della classe PORT, con sorgente presente in posizione
originale e digest coincidente, che nessuna sezione precedente del dossier
ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0060/iter6/cell_scan.py`, riga 279 dell'inventario, SHA-256
  `9cc2f9a5565016f830ec2a0ad5298b70701ec40c8d09e1b4489ea0979b235eb6`,
  3141 byte, 56 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:1366`.
- La classificazione dell'iterazione 10 assegna la riga 279 al gruppo
  «277,279,292» della classe PORT: «Conteggio e rilievi sulle celle dei
  record di REM-0059, REM-0060 e REM-0063». Il port copre il calcolo
  condiviso; le altre due varianti si portano nelle loro iterazioni.
- Il sorgente è la scansione meccanica della tabella
  `input_robustness_self_check` del record dell'unità REM-0060, prescritta
  da `SELF-CHECK-CELL-SCAN (2026-11-09)` punti 1–4: campi obbligatori di
  ogni riga, classificazione `reads_stored_data`, colonne dichiarate uguali
  a quelle dei controlli, conteggi di PASS, FIXED, N/A e OTHER, motivi delle
  celle N/A, divieto di N/A sulle colonne di rilettura per i percorsi che
  rileggono dati archiviati, classe del difetto richiesta nelle celle FIXED,
  motivo richiesto nelle celle PASS dei percorsi di rilettura, e prova che
  ogni test citato è raccolto. Stampa un referto JSON ed esce 1 con almeno
  un errore.

### Port

Solo logica pura, senza processi, Git, filesystem, rete o tempo reale.
Modulo `scripts/evidence_tools/rem0060.py`, che ospita anche il controllo
del registro; i nomi nuovi sono distinti da quelli già presenti.

- `normalise_collected(stdout)`: gli identificativi raccolti come li
  normalizza il sorgente. Ogni riga che contiene `::` conserva la parte
  prima della prima `[`; un identificativo senza il prefisso
  `ocor-runtime/` o `reports/` si intende relativo a `ocor-runtime`, dove
  pytest può stamparlo.
- `scan_cells(record, collect_stdout, collect_exit)`: il ciclo del
  sorgente su un record già decodificato e sull'uscita della raccolta.
  Restituisce il referto con le stesse chiavi, nello stesso ordine e con
  gli stessi valori: `rows`, `cells`, `counts` (`PASS`, `FIXED`, `N/A`,
  `OTHER`), `cited_tests`, `collected_cited`, `collect_exit`, `errors`.
- `render_cell_report(report)`: il testo stampato dal sorgente,
  `json.dumps(report, indent=2)` più un a capo finale.
- `cell_exit_code(report)`: 1 se il referto ha errori, altrimenti 0.
- Costanti `CELL_REREAD_COLUMNS`, `CELL_ROW_FIELDS`, `CELL_COUNT_KEYS`,
  `CELL_FIXED`, `CELL_PASS` e `CELL_MIN_REASON_WORDS`, con i valori del
  sorgente.
- Validazione: record, controllo e righe devono essere oggetti con chiavi
  testuali; le colonne un elenco di stringhe; la tabella un elenco; i test
  un elenco di stringhe; i controlli una mappa di stringhe; le celle
  stringhe; `collect_exit` un intero, mai un booleano; l'uscita della
  raccolta una stringa. Un valore malformato solleva `ValueError`, l'errore
  tipizzato del modulo. Il referto consegnato a `render_cell_report` e
  `cell_exit_code` è validato come record chiuso.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0060.py`, 24 funzioni e 60 casi nuovi):

- `test_clean_cell_record_matches_the_source`: referto uguale alla
  trascrizione del sorgente, righe, celle, conteggi, nessun errore, test
  citati e raccolti.
- `test_missing_cell_row_fields_are_reported`: i quattro campi obbligatori.
- `test_cell_columns_must_match_the_declared_checks`.
- `test_reads_stored_data_must_be_classified`: assente, intero, stringa.
- `test_na_requires_a_one_sentence_reason`: cinque forme, con il confine
  delle sei parole e il motivo di sole parentesi.
- `test_na_on_a_rereading_path_is_refused` (le tre colonne, con e senza
  rilettura) e `test_na_on_a_non_rereading_column_is_not_checked`.
- `test_fixed_requires_the_class_of_the_defect`: classe lunga, corta,
  senza parentesi e senza chiusura, come il sorgente.
- `test_pass_on_a_rereading_path_requires_its_reason` (le tre colonne).
- `test_unknown_cell_prefix_is_other`,
  `test_a_cell_prefix_is_matched_before_the_rest`.
- `test_cited_test_without_its_function_is_an_error`,
  `test_every_cited_test_must_be_collected`,
  `test_collected_normalisation`,
  `test_collect_exit_is_carried_into_the_report`,
  `test_cells_count_only_the_checks_cells`,
  `test_cell_report_key_order_is_the_source_order`,
  `test_render_cell_report_is_the_indented_json_with_a_newline`,
  `test_cell_exit_code_is_one_only_with_errors`.
- `test_generated_cell_records_match_the_source`: 60 record generati con
  seme `190081`, confrontati con la trascrizione indipendente del sorgente.
- Malformati, tutti rifiutati con `ValueError`:
  `test_scan_cells_rejects_a_malformed_record` (10 casi),
  `test_normalise_collected_rejects_malformed_input` (4),
  `test_scan_cells_rejects_a_malformed_collect_exit` (5),
  `test_render_and_cell_exit_reject_a_malformed_report` (6).

### Limiti

Non esegue `pytest` e non legge il repository né il file del record: il
record è decodificato dal chiamante e gli identificativi raccolti vengono
dalla sua raccolta. Il comando di raccolta e la radice del progetto
restano fuori. `reads_stored_data` mancante o non booleano è un errore del
referto, come nel sorgente, e vale come falso nei controlli sulle colonne
di rilettura. Un valore non testuale è rifiutato invece di essere trattato
come assente. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0060.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto alle costanti, funzioni assenti) | uscita 1, 60 falliti con `AttributeError`, 61 superati | grezza `6413978a45931bc2189596f29fc82192a2807aa8606d0fe7f617ec07c410cdd0` |
| GREEN | uscita 0, 121 PASS | grezza `8c3a6480cd2b30963485d3287c0b9102fe1fe7008f7c9107276bc9ea5d9ea4f3` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1568 PASS, zero skip (uscita grezza `fc8e4efeaec1fad7a1debca10f03a5924c7a66abe191ef63877711fd6cac1597`).
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore` degli script di conformità): 3 failed, 3977 passed, 2 skipped, 10 deselected, 3613 sottocasi, in 442,88 s
  (uscita grezza `44e5e506cf42bfe2b8bd53d7511a8879cbceb0607fde10291e211837151396f5`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- Guard dei sette moduli di CI dell'aggregato (`test_generate_contracts_reference_resolution`,
  `test_language_migration_benchmark_harness`, `test_qualifying_campaign_guard`,
  `test_fuseki_archive_acquisition`, `test_kind_teardown_observation`,
  `test_ci_fuseki_archive`, `test_local_lane_campaign`): 659 PASS,
  2 skipped condizionali, 558 sottocasi (uscita grezza
  `2d905e583c0e5ff71020e15d4019ba9e9069b1fd428dbc1c26f7cb91f2f36cf4`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza
  `0ec46237c12d6b3bfe6b057878929be9ad115f26e514c1d2d80fc3a8aa868117`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS al primo controllo (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid
  esterni non eseguibili), di nuovo PASS alla seconda esecuzione, con i due
  file di piano invariati. Sono ammessi nell'elenco dei percorsi
  `reports/tests/test_rem0075_rem0060.py` e `scripts/evidence_tools/rem0060.py`.
- `validate_evidence_input_drift.py --root .`: PASS. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0060.py`, SHA-256
`8b9d2d2ba2506dc1d559ab4dca0502a09b22280c3b352652132cebe14555703a`; modulo di
test SHA-256 `7e548961a928ad496b430e8205e1512f4efcc0392b9895a7535f12afc9d576ea`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 83 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `9a094158`. Riga 280
dell'inventario, `rem-0060/iter6/coherence_scan.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1
di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il
trasferimento. Scelta della riga: è la prima riga dell'inventario, in
ordine di tabella, della classe PORT, con sorgente presente in posizione
originale e digest coincidente, che nessuna sezione precedente del dossier
ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0060/iter6/coherence_scan.py`, riga 280 dell'inventario, SHA-256
  `fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff`,
  4162 byte, 72 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json:3060`.
- La classificazione dell'iterazione 10 assegna la riga 280 al gruppo
  «280,284–289,291,293–294,296» della classe PORT: «Confronti di coerenza
  e ruoli fra record e revisioni, distinguendo riparazioni e riesami».
  Il port copre il calcolo condiviso; le altre varianti si portano nelle
  loro iterazioni.
- Il sorgente applica RECORD-ROLES-COHERENCE-SCAN (2026-11-09) al record
  dell'unità REM-0060: confronta i campi che riportano lo stesso fatto in
  sezioni diverse (identità e chiavi degli agenti fra `implementers`,
  `roles` e revisione preventiva), i commit e i digest delle decision
  request contro i file a quei commit e sull'head, i commit TDD e
  dell'autocontrollo nella storia dell'head, gli identificativi delle
  richieste con i verdetti quando presenti, e la lingua dei testi liberi.
  Stampa un referto JSON ed esce 1 con almeno un errore.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale. Modulo `scripts/evidence_tools/rem0060.py`, che ospita anche il
controllo del registro e la scansione delle celle; i nomi nuovi sono
distinti da quelli già presenti.

- `implementer_errors(record)`: chiavi esatte (`IMPLEMENTER_KEYS`) di ogni
  voce di `implementers` e insieme delle triple (agente, modello,
  fornitore). Restituisce gli errori e le identità.
- `roles_implementer_errors(record, identities)`: ogni voce di
  `roles.implementers` deve comparire fra le identità dichiarate.
- `preventive_review_errors(preventive_review, roles)`: agente, modello e
  fornitore del revisore coincidono fra `preventive_review.reviewer` e
  `roles.preventive_reviewer`, e così il segnale di riserva; si applica
  solo se entrambe le sezioni sono presenti e non vuote.
- `decided_request_errors(request, show, read_file)`: per la coppia
  (`commit`, `sha256`) e per la coppia (`disposition_commit`,
  `disposition_sha256`) il contenuto al commit deve avere il digest
  dichiarato, e commit e digest devono essere completi (40 e 64
  caratteri); il file sull'head deve essere identico in byte al commit
  della disposition. `show(commit, path)` e `read_file(path)`
  restituiscono i byte oppure `None` se l'accesso fallisce.
- `history_commit_errors(record, is_ancestor)`: ogni commit di `tdd` e
  dell'autocontrollo (`refactor`, `red`, `green`) deve stare nella storia
  dell'head.
- `requalification_missing_errors(record, path_exists)`: ogni record
  pianificato deve esistere.
- `language_errors(value, path)`: per ogni stringa con uno spazio, in
  ogni posizione annidata, la lingua deve essere quella del record
  (inglese); restituisce gli errori e il numero di stringhe confrontate.
- `scan_coherence(record, show, read_file, is_ancestor, path_exists)`: il
  referto del sorgente, `fields_compared` ed `errors`, con i campi contati
  come nel sorgente e `acceptance_criteria_results` escluso dalla
  scansione della lingua.
- `coherence_exit_code(report)`: 1 se il referto ha errori, altrimenti 0.
- Costante `ITALIAN`, con l'espressione regolare del sorgente, e
  `IMPLEMENTER_KEYS`.
- Validazione: il record e le sue sezioni devono avere i tipi che il
  sorgente usa (oggetti con chiavi testuali, elenchi, stringhe, interi mai
  booleani per i conteggi); un valore malformato solleva `ValueError`,
  l'errore tipizzato del modulo. Il referto consegnato a
  `coherence_exit_code` è validato come record chiuso.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0060.py`, 15 funzioni e 30 casi nuovi):

- `test_coherence_clean_record_has_no_error`: il record pulito coincide con
  la trascrizione indipendente del sorgente, nessun errore, uscita 0.
- `test_coherence_record_requires_exact_implementer_keys`.
- `test_roles_implementers_must_be_declared`.
- `test_preventive_reviewer_must_match_roles`: cinque forme, fra cui la
  differenza di modello e del segnale di riserva.
- `test_decided_request_commit_and_digest`: commit e digest buoni, digest
  errato, commit abbreviato, `show` fallita e file sull'head diverso.
- `test_history_commits_must_be_ancestors`.
- `test_requalification_latest_record_must_exist`.
- `test_language_of_free_texts` e
  `test_acceptance_results_are_not_scanned_for_language`.
- `test_generated_coherence_records_match_the_source`: 60 record generati
  con seme `190082` da un massimo di quattro mutazioni ciascuno,
  confrontati con la trascrizione indipendente del sorgente.
- Malformati, tutti rifiutati con `ValueError`:
  `test_scan_coherence_rejects_a_malformed_record` (9 casi) e
  `test_coherence_exit_rejects_a_malformed_report` (6).
- `test_coherence_exit_code_is_one_only_with_errors`.

### Limiti

Non esegue `pytest`, non legge il repository e non invoca Git: il record è
decodificato dal chiamante e i contenuti arrivano dagli accessori. Il
comando di raccolta e la radice del progetto restano fuori. I commit
abbreviati si segnalano dopo il controllo del digest, come nel sorgente;
un commit abbreviato è comunque rifiutato. Un valore non testuale è
rifiutato invece di essere convertito. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0060.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo al commit precedente, funzioni assenti) | uscita 1, 30 falliti con `AttributeError`, 121 superati | grezza `aa88a5cf8c812d888236337e34cb612988b694b3c965b71c9e6001b5bc4eeb4c` |
| GREEN | uscita 0, 151 PASS | grezza `6272a1a29d50fe4e969e5664ddcd8a91c7ec11d4f39fae19dc2a6683b59ffe1c` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1598 PASS, zero skip (uscita grezza `661085b1dc105aabdddac350bfe49ca9b273f3e7f00dadabc8b23134ff9de4a0`).
- Guard dei sette moduli di CI dell'aggregato: 659 PASS,
  2 skipped condizionali, 558 sottocasi (uscita grezza
  `5703b24a884fc08c7a8d26f74b27cfeabe13b7cddb580370d77d2e7a8ec67f2b`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza
  `8b6ca8146d5385ecf50c38a03cbf5b13500e55127e2791a25487781b97afa113`).
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore` degli script di conformità): 3 failed, 4007 passed, 2 skipped, 10 deselected, 3613 sottocasi, in 458,70 s
  (uscita grezza `0c4a7445deebce822f2bf3252abe7a275ef2a23f96088aaa64abe2c997de0733`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni non
  eseguibili). Sono ammessi nell'elenco dei percorsi
  `reports/tests/test_rem0075_rem0060.py` e `scripts/evidence_tools/rem0060.py`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e nessuna
  deriva. `validate_current_evidence_head.py --root .`: PASS.
  `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0060.py`, SHA-256
`25105f9166a522155651b74472bfb7b12cb8ec802833e240842d8e3dce49f9bc`; modulo di test SHA-256 `95f6b9589b7220aa5029074f00d561780e772c2de6ca5cb156347862f77c495c`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 84 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `985f7b63`. Riga 290
dell'inventario, `rem-0063/cycle13-review-fix-20261120/registry-check.py`: il
trasferimento completo delle righe residue, una per iterazione, adottato con
l'opzione 1 di REM-0075-TRANSFER-PERIMETER. Questa iterazione prosegue il
trasferimento. Scelta della riga: è la prima riga dell'inventario, in ordine
di tabella, della classe PORT, con sorgente presente in posizione originale e
digest coincidente, che nessuna sezione precedente del dossier ha portato.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0063/cycle13-review-fix-20261120/registry-check.py`, riga 290
  dell'inventario, SHA-256
  `7d5a5aa333740523a5d55557012b247139fc512d7fa40536c4e0e6e473913762`,
  2720 byte, 49 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json:1989`.
- La classificazione dell'iterazione 10 assegna la riga 290 al gruppo
  «278,290» della classe PORT: «Integrità dei riferimenti al registro e
  confronto di intestazioni e stati, mantenendo distinte le anomalie
  storiche». La variante 278 è già stata portata nell'iterazione 81; il
  gruppo si chiude con questa.
- Il sorgente legge `EXECUTION_STATE.json`, ricava i task integrati da
  `completed_evidence_tasks` e dalle righe di `remediation_status` con stato
  `MERGED` o `INTEGRATED` (esclusi `NOT_MERGED`, `NOT_INTEGRATED`,
  `AWAITING` e `PENDING`), segnala le anomalie storiche dei blocker chiusi che
  elencano un task integrato e, per ogni riferimento `evidence` o
  `po_decision_ref` verso `decision_requests/`, controlla commit, esistenza,
  discendenza dal branch dichiarato, digest e, per una disposition
  registrata dopo l'installazione di DR-STATUS-CLOSURE-SYNC, l'intestazione
  di stato rispetto alla voce del registro. Stampa un referto JSON ed esce 1
  con almeno un errore d'integrità.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale. Modulo nuovo `scripts/evidence_tools/rem0063.py`; i nomi sono
distinti da quelli dei moduli già presenti.

- `installed_epoch(value)`: il taglio di installazione in secondi Unix, come
  il sorgente lo calcola da `2026-11-10T00:06:00+01:00`; indipendente dal fuso
  locale perché l'istante è dichiarato.
- `integrated_tasks(state)`: task completati più le remediation integrate,
  in ordine, con le stesse esclusioni del sorgente; le righe non oggetto di
  `remediation_status` si saltano, come nel sorgente.
- `scan_registry(state, installed, rev_parse, commit_exists, is_ancestor,
  show, commit_timestamp)`: il referto del sorgente, con `references`,
  `headers`, `historical_discrepancies` e `integrity_errors`. Gli accessori
  restituiscono `None` quando Git non risponde; i fallimenti si registrano
  fra gli errori d'integrità e la scansione continua.
- `render(report)`: il testo stampato dal sorgente, chiavi ordinate,
  indentazione di due e a capo finale.
- `exit_code(report)`: 1 se il referto ha errori d'integrità, altrimenti 0.
- Validazione: stato, blocker e riferimenti devono avere i tipi che il
  sorgente usa; un valore malformato al livello dello stato solleva
  `ValueError`, l'errore tipizzato del modulo; un riferimento malformato è
  registrato nel referto come nel sorgente. Il referto consegnato a `render`
  ed `exit_code` è validato come record chiuso.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0063.py`, 24 funzioni e 47 casi nuovi):

- `test_clean_state_has_no_error`: il record pulito coincide con la
  trascrizione indipendente del sorgente, nessun errore.
- `test_both_reference_kinds_are_scanned`.
- `test_entries_without_a_decision_request_path_are_skipped`.
- `test_evidence_commit_must_be_full_hex`: quattro forme abbreviate o non
  esadecimali.
- `test_abbreviated_disposition_commit_is_resolved_and_noted` e
  `test_unresolvable_disposition_commit_is_an_integrity_error`.
- `test_missing_commit_is_an_integrity_error`,
  `test_commit_off_the_branch_is_an_integrity_error` e
  `test_evidence_without_a_branch_is_an_integrity_error`.
- `test_digest_mismatch_is_an_integrity_error` e
  `test_missing_blob_is_an_integrity_error`.
- `test_status_header_is_compared_only_after_the_cutoff`.
- `test_status_header_matching_is_case_insensitive_and_accepts_stato`:
  quattro forme.
- `test_status_header_is_searched_in_the_first_twenty_lines`.
- `test_integrated_tasks_merge_completed_and_remediation_rows` e
  `test_blocked_tasks_of_a_closed_entry_are_listed_when_integrated`.
- `test_cutoff_does_not_depend_on_the_local_timezone`.
- Malformati, tutti rifiutati con `ValueError`:
  `test_malformed_states_are_refused` (12 casi) e
  `test_malformed_reports_are_refused` (7 casi);
  `test_malformed_references_are_recorded` controlla gli errori registrati.
- `test_non_callable_accessor_is_refused`.
- `test_render_is_sorted_json_with_a_final_newline` e
  `test_exit_code_is_one_only_with_errors`.
- `test_generated_registry_states_match_the_source`: 60 stati generati con
  seme `190084` e fino a quattro mutazioni ciascuno, confrontati con la
  trascrizione indipendente del sorgente.

### Limiti

Non esegue Git, non legge il repository e non invoca processi: lo stato è
decodificato dal chiamante e i contenuti arrivano dagli accessori. Un
riferimento malformato è registrato invece di fermare la scansione, come nel
sorgente; lo stato malformato invece è rifiutato. Un commit abbreviato di
`po_decision_ref` si segnala fra le anomalie storiche dopo la risoluzione.
Un valore non testuale è rifiutato invece di essere convertito. Rollback per
revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0063.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo ridotto al solo docstring e alla costante, funzioni assenti) | uscita 1, 47 falliti con `AttributeError` | grezza `ea1e58dfd511ded17ee288dc008187cea198fc9a0225539ed0be3113797c2fc3` |
| GREEN | uscita 0, 47 PASS | grezza `5026791f32670a7c801827dd666303d741fc525b857690cf8d8f6b57acb7bdf4` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1645 PASS, zero skip (uscita grezza `25e728f8070e5ffd8631c6096a75dd12c45d988679df977a70c69c8fc263ea4a`).
- Guard dei sei moduli di CI dell'aggregato (`test_generate_contracts_reference_resolution.py`, `test_language_migration_benchmark_harness.py`, `test_qualifying_campaign_guard.py`, `test_fuseki_archive_acquisition.py`, `test_ci_fuseki_archive.py`, `test_local_lane_campaign.py`): 585 PASS, 2 skipped condizionali (uscita grezza `bc4156a36d9e29a68605bef34b435911771d0c71a30b252d01542f03dcc4d6c5`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza `531acce680d34ef5984fb6ed3d569762eb9f17656ad9af2cba358e53f6dc6b9a`).
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore` degli script di conformità): 3 failed, 4054 passed, 2 skipped,
  10 deselected, 3613 sottocasi, in 456,13 s (uscita grezza
  `ff50852221ef0d9f7e5bfcf24a66073bf5129708a5f256591005e28fc10647fe`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`: PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni non eseguibili). Sono ammessi nell'elenco dei percorsi `reports/tests/test_rem0075_rem0063.py` e `scripts/evidence_tools/rem0063.py`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e nessuna deriva. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0063.py`, SHA-256
`577f5212085b0df9dcf7fad76bc4515c259955c2350ea9938467458e566f2592`; modulo di test SHA-256 `25120e5efe171cc49617767238595045af7d8830681bb519648d6f81e9f1a11c`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 85 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `d33adc4f`. Riga 292
dell'inventario, `rem-0063/cycle9/cell_scan_cycle9.py`: il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1 di
REM-0075-TRANSFER-PERIMETER (2026-12-17). Questa iterazione prosegue il
trasferimento. Scelta della riga: è la riga della classe PORT, con sorgente
presente in posizione originale e digest coincidente, che nessuna sezione
precedente del dossier ha portato e che chiude il gruppo `277,279,292` della
classificazione dell'iterazione 10; le righe 277 e 279 sono già portate.

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0063/cycle9/cell_scan_cycle9.py`, riga 292 dell'inventario, SHA-256
  `8117a7e1a599ed05bb5cc3e04bd2746afcde9644bf78130f59b408da282ea305`,
  4985 byte, 136 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json:1007`.
- La classificazione dell'iterazione 10 assegna le righe 277, 279 e 292 al
  gruppo: «Conteggio e rilievi sulle celle dei record di REM-0059, REM-0060 e
  REM-0063». Le righe 277 e 279 sono portate; questa chiude il gruppo.
- Il sorgente controlla la tabella `input_robustness_self_check.table` di un
  record: per ogni riga i campi obbligatori `file`, `function`, `paths` e
  `tests`, i test citati nella forma `percorso::funzione`, i sei controlli
  obbligatori con i contatori PASS, FIXED e N/A, la regola che un FIXED nomina
  una classe, che un N/A porta una frase e che i tre campi NA non sono N/A su
  un percorso che rilegge dati memorizzati. Poi raccoglie i test citati con
  pytest e segnala quelli non raccolti, il codice di uscita e la coda
  dell'uscita. Stampa un referto ed esce 1 con almeno un errore.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale. Modulo `scripts/evidence_tools/rem0063.py`; i nomi sono distinti da
quelli delle sezioni già portate.

- `scan_cells(table)`: il referto del sorgente con `rows`, `cells`, `PASS`,
  `FIXED`, `N/A`, `errors` e `tests` deduplicati in ordine. Un problema di
  riga si registra e la scansione continua, come nel sorgente; una tabella che
  non è una sequenza di oggetti, o un `rereads_stored_data` non booleano,
  solleva `ValueError`.
- `collected_as(test, line)`: la regola del sorgente, con il prefisso
  `ocor-runtime/` ammesso anche senza.
- `collection_report(tests, stdout, stderr, returncode)`: il conteggio delle
  righe con `::`, i test citati non raccolti, e con uscita diversa da zero il
  messaggio del codice di uscita e gli ultimi 500 caratteri dell'uscita
  combinata con gli a capo sostituiti da ` | `.
- `render_cell_scan(head, scan, collection)`: il testo stampato dal
  sorgente, con a capo finale; referti validati come record chiusi.
- `cell_scan_exit_code(scan, collection)`: 1 con almeno un errore nelle due
  parti, altrimenti 0.
- Validazione: la tabella è una sequenza di oggetti; i campi usati dal
  sorgente conservano la sua semantica; un valore non testuale è rifiutato
  invece di essere convertito.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0063.py`, 23 funzioni e 86 casi nuovi):

- `test_cell_scan_clean_table_matches_the_source`.
- `test_cell_scan_required_row_keys_are_reported`: quattro chiavi per tre
  valori vuoti.
- `test_cell_scan_tests_must_be_paths_and_functions`: sette forme.
- `test_cell_scan_checks_must_be_an_object`: quattro forme.
- `test_cell_scan_missing_check_is_reported`.
- `test_cell_scan_check_must_be_a_string`: quattro forme.
- `test_cell_scan_prefixes_are_counted`: cinque valori.
- `test_cell_scan_fixed_requires_a_class`: tre dettagli; più il caso positivo.
- `test_cell_scan_na_requires_a_sentence`: cinque valori, con l'esito atteso.
- `test_cell_scan_na_fields_are_refused_on_rereading_paths`: i tre campi NA.
- `test_cell_scan_other_na_checks_and_non_rereading_paths_are_allowed`.
- `test_cell_scan_unknown_prefix_is_an_error`: quattro valori.
- `test_cell_scan_malformed_tables_are_refused`: nove forme.
- `test_collection_report_matches_the_source`.
- `test_collection_failure_appends_the_exit_and_the_tail`.
- `test_collected_as_follows_the_source`: sei coppie.
- `test_collection_malformed_arguments_are_refused`: sette forme.
- `test_render_cell_scan_matches_the_source`.
- `test_cell_scan_exit_code`.
- `test_malformed_cell_scan_records_are_refused`: quattro forme.
- `test_malformed_collection_records_are_refused`: quattro forme.
- `test_generated_cell_tables_match_the_source`: 40 tabelle generate con
  seme `290092`, righe con anomalie e uscite di raccolta casuali, confrontate
  con la trascrizione indipendente del sorgente.

### Limiti

Non esegue pytest, non legge il repository e non invoca processi: la tabella
e l'uscita di pytest sono fornite dal chiamante. Un `rereads_stored_data`
presente e non booleano è rifiutato, dove il sorgente lo tratta come diverso
da `True`; un oggetto `Mapping` è accettato al posto del `dict` del sorgente;
un test citato che pytest non raccoglie resta un errore del referto come nel
sorgente. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0063.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo alla base `d33adc4f`, funzioni assenti) | uscita 1, 86 falliti con `AttributeError` | grezza `fabb0be61853da2bdafde364de21bb0721a8db18535255da0ce5c8e697a658ae` |
| GREEN | uscita 0, 133 PASS | grezza `56d36862c1319483512e186b3cd870b4c6f0da579a5073f26e41bf9ca96c3a4d` |

- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1731 PASS, zero skip (uscita grezza `773d6a3d5f8076cb9cf2e099b2f0e40cd57b8ac504abf33ee8167c3e75924623`).
- Guard dei sei moduli di CI dell'aggregato (`test_generate_contracts_reference_resolution.py`, `test_language_migration_benchmark_harness.py`, `test_qualifying_campaign_guard.py`, `test_fuseki_archive_acquisition.py`, `test_ci_fuseki_archive.py`, `test_local_lane_campaign.py`): 585 PASS, 2 skipped condizionali (uscita grezza `8e0c0d4f7efc4217167e1eb4fc28eb9a2e0cc721116321e6972cf2b4e4c8c3de`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`: 74 PASS, 558 sottocasi (uscita grezza `97026f419212f545a24ed0e2fb20c9fc7cd02734d2415c1b0152ae6643f43716`).
- Guard dell'aggregato `validation-closure`, comando del percorso rapido
  (`pytest reports/tests -m "not requires_live_stack"` con i cinque
  `--ignore` degli script di conformità): 3 failed, 4140 passed, 2 skipped,
  10 deselected, 3613 sottocasi, in 451,61 s (uscita grezza
  `c1cad04663d616ad0266640254f973b1fd7771145c89deaf8c22a7b597b08fef`).
  I tre fallimenti sono gli stessi registrati alle iterazioni precedenti,
  preesistenti sul branch e indipendenti da questa modifica:
  `test_five_ignores_partition_live_stack_from_the_reports_collection`,
  `test_ncr_plan_006_conforms` e
  `test_everything_else_is_identical_to_the_0049_task_stage`. Non è PASS.
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`: PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni non eseguibili), uscita `c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task e nessuna deriva. `validate_current_evidence_head.py --root .`: PASS. `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0063.py`, SHA-256
`93b9a0cd8d909d9ffcbc018d5e012ac1bf8ddd7acdfe67c7f12e68c1ddd1be5c`; modulo di test SHA-256 `aa79ce9ede7070143a4eea01c72a2a5eb303447be9ef63fcb5266d275783a088`.

Nessuna campagna in questa iterazione: il perimetro del trasferimento è
adottato (opzione 1) e la campagna qualificante si esegue quando l'unità è
completa. Nessun credito alla campagna successiva; sigilli, stato probatorio e
claim invariati.

## REM-0075, iterazione 86 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `784f51c5`. Riga 111
dell'inventario, `rem-0053/redgreen.sh`: è la prima riga con classe
`PORT` nella tabella di classificazione dell'iterazione 10 che nessuna
sezione precedente ha portato e che ha sorgente presente in posizione
originale con digest coincidente. Trasferimento completo adottato con
l'opzione 1 di REM-0075-TRANSFER-PERIMETER (2026-12-17).

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0053/redgreen.sh`, riga 111 dell'inventario, SHA-256
  `4ddb07588bed24ca297d03491fbe2e1c9bed17a241d6c96ab85986cae8c6aae8`,
  1150 byte, 22 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.json:1695`.
- Lo script esegue pytest sui backend reali e legge DSN e ambiente dalla
  workstation. La trasformazione trasferita è soltanto l'impronta del JUnit
  XML: per ogni `testcase` una riga `classname::name outcome`, con `outcome`
  in `passed`, `failed`, `error`, `skipped`, righe ordinate, unite con a capo
  e a capo finale di `print`, poi SHA-256.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale. Modulo `scripts/evidence_tools/rem0053.py`.

- `junit_rows(xml)`: le righe ordinate del documento.
- `junit_document(xml)`: le righe unite con a capo più a capo finale.
- `fingerprint_of(document)`: SHA-256 del documento.
- `junit_fingerprint(xml)`: l'impronta del sorgente.
- Validazione: XML malformato, testo non stringa o vuoto e `testcase`
  senza `classname` o `name`, o con valore vuoto, sono rifiutati con
  `ValueError`; il documento da improntare è una stringa non vuota.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0053.py`, 6 funzioni e 6 casi):

- `test_rows_match_the_source_loop`.
- `test_fingerprint_matches_the_source_pipeline`.
- `test_the_document_is_the_printed_lines`.
- `test_the_order_of_the_testcases_does_not_matter`.
- `test_the_empty_suite_gives_the_hash_of_one_newline`.
- `test_malformed_input_is_refused`.

### Limiti

Non esegue pytest, non legge il repository e non invoca processi: il JUnit
XML è fornito dal chiamante. Il sorgente accetterebbe un `testcase` senza
nome stampando `None::None`, il port lo rifiuta come input malformato. Un
attributo ripetuto segue il parser della libreria standard. Il risultato è
diagnostico, senza credito di qualifica. Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0053.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 6 errori `FileNotFoundError` | grezza `15ae3a53b1c15dfd669c0e07b5345804e6e5067b1275e58ab9db3a680602a33b` |
| GREEN | uscita 0, 6 PASS | grezza `c2c6b596f6326dec34c3110029f10ae752a6b80ef7dd9f3d368c2793a9363a31` |

- Sonde di mutazione: senza `sorted` 4 test falliscono; senza il controllo di `name` 1; con `failure` non mappato a `failed` 3. Il file ripristinato dà 6 PASS.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`: 1737 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sui due file: PASS.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/rem0053.py`, SHA-256
`19b467734bb26126ce7e12612d56e703f283718cc4901369e7c85d62f7ad6121`; modulo di test SHA-256 `1825305355bd81b4dcd01e4f46aaa6a0677fbb56fa389dc256acbaff64bdae74`.

Nessuna campagna in questa iterazione: la campagna qualificante si esegue
quando l'unità è completa. Nessun credito alla campagna successiva; sigilli,
stato probatorio e claim invariati.

## REM-0075, iterazione 87 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `b60b11c2`. Riga 115
dell'inventario, `rem-0054/iter3/ast_rename_compare.py`: è la prima riga
residua in ordine di tabella, dopo la riga 111, con classe `PORT`, non
ancora portata, con sorgente presente in posizione originale e digest
coincidente. Trasferimento completo adottato con l'opzione 1 di
REM-0075-TRANSFER-PERIMETER (2026-12-17).

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `rem-0054/iter3/ast_rename_compare.py`, riga 115 dell'inventario,
  SHA-256 `d6febcf2680d6cf0f59f819e3cda2515c1519a95f8feb5fed04c3e70f99823fd`,
  2384 byte, 33 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.json:1415`.
- Lo script legge la revisione base da Git e i file adattati dal disco e
  dimostra che le sole differenze dell'albero sintattico sono le
  sostituzioni biunivoche dei nomi delle classi di rischio (nomi di
  attributo e costanti di stringa esatte), elenca ogni riga cambiata con
  valore corrente e valore prescritto, e stampa una riga `RESULT`. La
  decisione NCP-U08-RISK-CLASS-NAME-ADAPTATION, opzione 1, ne è il
  contesto; due costanti negative del contesto DR restano invariate.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale: i testi dei due file e il percorso arrivano come dati in ingresso.
Modulo `scripts/evidence_tools/rem0054.py`.

- `renamed_tree(source, path, mapping=..., keep=...)`: l'albero dopo le
  sostituzioni e il loro numero. Visita prima i figli (`generic_visit`) e
  poi rinomina gli attributi; rinomina le costanti di stringa esatte salvo
  quelle elencate in `keep` per percorso e riga.
- `trees_equal_before_mapping(old, new)`: uguaglianza di `ast.dump`
  senza sostituzioni.
- `trees_equal_after_mapping(old, new, path, ...)`: uguaglianza fra
  l'albero sostituito del vecchio e il nuovo.
- `legacy_constants_kept(new, mapping=...)`: le costanti di stringa
  rimaste nella mappa, come coppie (riga, valore) ordinate.
- `changed_lines(old, new)`: ogni riga cambiata accoppiata dal diff, con
  numero di riga di entrambi i lati e testo senza spazi ai bordi.
- `non_one_to_one_hunks(old, new)`: i blocchi del diff con lunghezze
  diverse fra i due lati.
- `compare(old, new, path, ...)`: il resoconto, con `result` uguale a
  `ONLY_IDENTIFIER_SUBSTITUTIONS` solo se l'albero coincide dopo la
  mappatura e non ci sono blocchi non 1:1.
- `summary_line(path, report)` e `result_line(report)`: le righe che il
  sorgente stampa.

Validazione: sorgente non stringa o Python malformato, percorso vuoto o
non stringa, mappa non dizionario o con chiavi o valori vuoti o non
stringa, insieme di esclusione con elementi che non sono coppie (percorso
non vuoto, riga intera positiva) sono rifiutati con `ValueError`.

Differenza dichiarata: dove il sorgente andrebbe in errore su una costante
non hashable, il port ignora le costanti non stringa. Le costanti negative
conservate sono le stesse.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_rem0054.py`, 9 funzioni e 9 casi):

- `test_substitutions_match_the_source_transformer`.
- `test_kept_negative_case_constant_is_not_substituted`.
- `test_plain_and_mapped_equality`.
- `test_changed_lines_are_paired_as_in_the_source`.
- `test_a_non_one_to_one_hunk_is_flagged`.
- `test_the_report_matches_the_source_output`.
- `test_nested_attributes_are_visited_inside_out`.
- `test_an_unequal_hunk_alone_gives_other_differences`.
- `test_malformed_input_is_refused`.

L'oracolo trascrive il ciclo del sorgente con `ast` e `difflib` della sola
libreria standard.

### Limiti

Non legge Git, non legge file e non esegue processi: i testi sono forniti
dal chiamante. Non attesta che i file adattati del branch storico fossero
quelli misurati. Il risultato è diagnostico, senza credito di qualifica.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_rem0054.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 7 errori | grezza `6d2568534ee7eb1ab0a723c737751b8cc0cd6b5071b9a8f396e18208d30bbd42` |
| GREEN | uscita 0, 9 PASS | grezza `45abebc3866c7aaabc61d13e6cb2a483a865d3aaa6de60480622f0f782e9cac2` |

- Sonde di mutazione: senza il controllo di `keep` 1 test fallisce; senza
  `generic_visit` 1; con `ok` che ignora i blocchi non 1:1 1. Il file
  ripristinato dà 9 PASS.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`:
  1746 PASS, zero skip.
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sui due file: PASS.
- `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.
- Validatore del piano, `--authorized-extension --base-ref 018c0410…`:
  prima esecuzione FAIL per l'assestamento degli hash, seconda PASS (37
  PASS, 2 NOT_EXECUTED), terza con i due file di piano identici.
  `validate_rccad.py` PASS_LOCAL_PRECHECK; `validate_language_policy.py`
  PASS; `validate_evidence_input_drift.py --root .` PASS; guard
  dell'aggregato `reports/tests/test_kind_teardown_observation.py`:
  74 PASS, 558 sottocasi.

Modulo `scripts/evidence_tools/rem0054.py`, SHA-256
`6f26caaa2b2481d95031cbbbeceb450266f655aa7547c775968ee6fcb75a9225`; modulo di test SHA-256 `f88d8d2ce153caa84b18861af2b06f237e23db869c1f9baf20e277c3434c7108`.

Nessuna campagna in questa iterazione: la campagna qualificante si esegue
quando l'unità è completa. Nessun credito alla campagna successiva; sigilli,
stato probatorio e claim invariati.

## REM-0075, iterazione 88 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `123c194d`. Riga 176
dell'inventario, `repair7/check_candidate.py`: è la prima riga residua in
ordine di tabella, dopo la riga 115, con classe `PORT`, non ancora portata,
con sorgente presente in posizione originale e digest coincidente.
Trasferimento completo adottato con l'opzione 1 di
REM-0075-TRANSFER-PERIMETER (2026-12-17).

### Inventario residuo rimisurato

Comando: lettura delle righe 111–315 di questo dossier, scarto delle sette
righe `ops`, verifica della presenza di ciascun percorso nella posizione
originale `~/.ocor-codex/<percorso>` con `os.path.isfile` senza link e
confronto dello SHA-256 dichiarato.

Esito: 205 righe di tabella, 198 dopo lo scarto delle sette righe `ops`;
184 presenti nella posizione originale con digest coincidente; 14 assenti,
nessun digest difforme. Le quattordici assenze sono quelle già registrate:
tredici coperte dalle fonti alternative dichiarate all'iterazione 10 e la
riga 133 `rem-0019-r1m/check_evidence.py`, non elencata là, della cui
assenza do atto senza attribuirle una copia.

### Sorgente

- `repair7/check_candidate.py`, riga 176 dell'inventario, SHA-256
  `31b1e037d7884d34439af07c9375cecb8a2bbc9d8f15594a8962a0d3495fef47`,
  4642 byte, 89 righe, file regolare senza link nella posizione originale,
  con digest coincidente; riscontro
  `evidence/G4/OCOR-DEV-0048.json:2385`.
- La classificazione dell'iterazione 10 raggruppa la riga con le righe
  169–170: «Ricalcolo distinto degli ingressi, log, conteggi e
  corrispondenze del candidato nei controlli REM-0019 e 0048».
- Lo script ricalcola dal commit esatto ogni campo derivato del record
  candidato di OCOR-DEV-0048 e fallisce su ogni differenza: gli ingressi
  dichiarati, l'antenanza del commit, i percorsi cambiati dopo il commit,
  l'albero `inputs`, le dichiarazioni d'ambiente, il digest del raw e delle
  sue righe JSON, i digest dei gate locali, i log RED e GREEN, gli hash del
  manifest, l'unicità e la copertura dei casi di requisito, i claim e gli
  altri artefatti. Legge con `git show` e `git rev-parse`, mai l'albero di
  lavoro. Restano fuori l'esecuzione di Git e l'accesso ai file.

### Port

Solo logica pura, senza processi, Git, Docker, filesystem, rete o tempo
reale: il record decodificato, il raw, il manifest, i byte del record e i
fatti Git arrivano come dati in ingresso. Modulo
`scripts/evidence_tools/repair7.py`.

- `sha256(data)`: il digest dei byte.
- `raw_entries(raw)`: le righe JSON del raw, ciascuna con `name`, `output`
  e `sha256` validati.
- `input_checks(record, inputs_head)`: per ogni ingresso dichiarato il
  confronto col valore misurato all'head; un valore mancante è un controllo
  fallito, non un'eccezione.
- `post_commit_checks(record, facts)`: antenanza del commit, percorsi
  cambiati entro gli output dell'evidenza, albero `inputs` invariato e
  identità di ogni ingresso fra commit e head.
- `environment_checks(record, main_head_is_on_origin_main)`: provenienza
  dall'head, appartenenza di `main_head` a `origin/main`, coerenza della
  toolchain col preflight e suo esito.
- `raw_checks(record, raw)`: il digest dichiarato del raw e quello di ogni
  riga JSONL.
- `gate_checks(record, entries)`: ogni gate locale con digest presente fra
  le righe del raw.
- `tdd_checks(record, entries)`: i raw RED e GREEN presenti.
- `manifest_checks(manifest, evidence, raw)`: gli hash del record e del raw.
- `requirement_checks(record, manifest)`: unicità degli identificativi dei
  casi e loro elenco nel manifest dello stesso task.
- `claims_check(record)`: i claim invariati.
- `other_artifact_checks(manifest, other_artifacts)`: i digest degli
  artefatti del manifest che non appartengono al task.
- `check_candidate(record, raw, manifest, evidence, facts)`: il referto
  completo, nell'ordine del sorgente, con `head`, `status`, `checked`,
  `failures` e `checks`.

Validazione: i campi usati dal sorgente si controllano per tipo prima di
ogni conversione o confronto; digest e commit hanno forma esatta; un
booleano non vale come intero.

Differenze dichiarate: un manifest senza le voci attese, un ingresso senza
valore misurato e un artefatto senza blob prodotto danno controlli falliti
invece dell'eccezione del sorgente; un valore del tipo sbagliato è rifiutato
con `ValueError` invece di essere convertito; il `detail` di ogni controllo
è una stringa.

### Test

Dal corpo del sorgente, senza importare codice di produzione
(`reports/tests/test_rem0075_repair7.py`, 22 funzioni e 33 casi):

- `test_clean_world_matches_the_source`.
- `test_input_digest_mismatch_is_reported` e
  `test_missing_measured_input_is_reported`.
- `test_commit_ancestry_and_changed_paths`.
- `test_inputs_changed_between_commit_and_head`.
- `test_environment_declarations_are_checked`.
- `test_raw_hash_and_entries_are_checked`.
- `test_local_gate_hash_must_be_in_the_jsonl`.
- `test_tdd_logs_must_be_present`.
- `test_manifest_hashes_are_checked` e
  `test_missing_manifest_entries_are_failed_checks`.
- `test_requirement_ids_are_unique_and_listed`.
- `test_claims_must_be_unchanged`.
- `test_other_artifacts_are_checked`.
- `test_malformed_facts_are_refused`: dieci forme.
- `test_missing_fact_is_refused`.
- `test_malformed_raw_is_refused`: sei forme.
- `test_malformed_record_and_manifest_are_refused`: cinque forme, compreso
  un digest con carattere non ASCII.
- `test_generated_worlds_match_the_source`: 40 mondi generati con seme
  `176176`, ciascuno con una perturbazione casuale di un ramo, confrontati
  con la trascrizione indipendente del sorgente.

L'oracolo trascrive il ciclo del sorgente con `hashlib` e `json` della sola
libreria standard.

### Limiti

Non esegue Git, non legge file e non invoca processi: i blob, i commit e i
fatti di antenanza sono forniti dal chiamante. Non ricostruisce da sé i
blob del commit né l'appartenenza a `origin/main`; le dichiara il
chiamante. Il risultato è diagnostico, senza credito di qualifica.
Rollback per revert del passo.

### RED, GREEN e riscontri

Comando dalla radice con Python 3.12.11:
`ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_repair7.py`.
Gli SHA-256 delle uscite sono calcolati sul file che raccoglie stdout e stderr.

| Passo | Esito | SHA-256 dell'uscita |
| --- | --- | --- |
| RED (modulo assente) | uscita 1, 33 falliti con `FileNotFoundError` | grezza `03562e9687de8d529b20b8dfd48eb61bd9c83fe612b9ed8dc24c810523aa1f6a` |
| GREEN | uscita 0, 33 PASS | grezza `c20412ac0326dcd43cc74019540c2ba748b2554f647584b091ac8832a0b12fa4` |

- Sonde di mutazione: senza il confronto degli ingressi 2 test falliscono;
  senza il controllo delle righe del raw 13; senza l'unicità dei casi 2. Il
  file ripristinato dà 33 PASS.
- Regressione `ocor-runtime/.venv/bin/python -m pytest -q reports/tests/test_rem0075_*.py reports/tests/test_rem0034_secret_registry.py`:
  1779 PASS, zero skip (uscita grezza
  `1eab0272451ea147acf8093eab5bb7e914cb1fe2856dfbb744f88ee877e5522e`).
- Guard dei sei moduli di CI dell'aggregato
  (`test_generate_contracts_reference_resolution.py`,
  `test_language_migration_benchmark_harness.py`,
  `test_qualifying_campaign_guard.py`, `test_fuseki_archive_acquisition.py`,
  `test_ci_fuseki_archive.py`, `test_local_lane_campaign.py`): 585 PASS,
  2 skipped condizionali (uscita grezza
  `a74979307e2876161617ef96dfaf1be369df6c8e917b9243d35732aa5daf1811`).
- Guard del teardown kind `reports/tests/test_kind_teardown_observation.py`:
  74 PASS, 558 sottocasi (uscita grezza
  `da147ec9402e0d48d3da8077479a82bcb8c1737368c07db2a866bb82d8f2c5c3`).
- `ruff 0.13.1` sui due file: PASS. `mypy 2.3.1 --strict` sul modulo: PASS.
- `validate_language_policy.py`: PASS. `validate_rccad.py`: PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension`:
  prima esecuzione FAIL per l'assestamento degli hash, seconda PASS (37
  PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni non eseguibili),
  terza con i due file di piano identici. Sono ammessi nell'elenco dei
  percorsi `reports/tests/test_rem0075_repair7.py` e
  `scripts/evidence_tools/repair7.py`.
- `validate_evidence_input_drift.py --root .`: PASS, 75 task, 980 input e
  nessuna deriva. `validate_current_evidence_head.py --root .`: PASS.
  `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

Modulo `scripts/evidence_tools/repair7.py`, SHA-256
`09f2d1d75de4ddafe60d5bfaf5af08f101ffc3e74dec657d5197d2b2ff17301d`; modulo di test SHA-256 `c6f86c1c4ba22e8bc0f45c91bb77adfb394353612f488b0984609332b1380110`.

Nessuna campagna in questa iterazione: la campagna qualificante si esegue
quando l'unità è completa. Nessun credito alla campagna successiva; sigilli,
stato probatorio e claim invariati.

## REM-0075, iterazione 89 di stima 3, senza limite di iterazioni per decisione del PO

Ciclo di riparazione 0. OpenCode con il modello della rotazione
`opencode-go/subq-savant-1.4-free` (SUBQ-IMPLEMENTATORE, 2026-12-16;
fornitore Subquadratic). Base del passo `d676d69e`. Il trasferimento
completo delle righe residue, una per iterazione, adottato con l'opzione 1 di
REM-0075-TRANSFER-PERIMETER (2026-12-17), non ha più righe da portare:
questa iterazione chiude la fase di trasferimento e prepara la qualifica.

### Perché non resta alcuna riga

La regola delle ultime iterazioni è: prima riga della classe PORT, in ordine
di tabella, non ancora coperta da una sezione del dossier, con sorgente
presente nella posizione originale e digest coincidente. L'iterazione 88 ha
portato la riga 176 dichiarandola la prima residua dopo la 115.

- Prima della 176 non resta nulla: ogni iterazione dalla 80 in poi dichiara
  di aver preso la prima riga residua, e le righe 111, 115 e 176 sono state
  portate alle iterazioni 86–88.
- Dopo la 176: le righe 177 e 185–198 hanno le loro sezioni di port
  (iterazioni 39 e 43–52); le righe 178–184 sono le sette righe `ops`;
  le righe 199–275 non potevano essere residue all'iterazione 80, che
  dichiarò prima residua la riga 277; le righe 276–300 sono state chiuse
  dalle iterazioni 60–85; le righe 301–315 sono le righe `spire` e `supply`,
  coperte dai quattro nomi della matrice già trasferiti
  (`register_control_plane.py`, `supply_chain.py`, `supply_scan.py`).

### Controllo meccanico dell'inventario

Comando, dalla radice del worktree, in sola lettura:

```bash
python3 - <<'EOF'
import ast, glob, os, re
lines = open('reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md', encoding='utf-8').read().splitlines()
inv = {}
for i, l in enumerate(lines[110:315], start=111):
    if l.startswith('| ') and not l.startswith('| ---') and not l.startswith('| Famiglia'):
        parts = [p.strip() for p in l.strip('|').split('|')]
        if len(parts) == 4:
            inv[i] = (parts[0], parts[1].strip('`'))
def expand(spec):
    out = set()
    for part in spec.split(','):
        part = part.strip()
        if not part: continue
        m = re.match(r'^(\d+)\u2013(\d+)$', part)
        if m: out.update(range(int(m.group(1)), int(m.group(2)) + 1))
        elif part.isdigit(): out.add(int(part))
    return out
port = set(); excl = set()
for l in lines:
    m = re.match(r'^\| ([\d,\u2013\- ]+) \| (PORT|ESCLUSO) \|', l)
    if m: (port if m.group(2) == 'PORT' else excl).update(expand(m.group(1)))
ops = {L for L in inv if inv[L][0] == 'ops'}
tail = '\n'.join(lines[315:])
tools = ''.join(open(p, encoding='utf-8').read() for p in glob.glob('scripts/evidence_tools/*.py'))
home = os.path.expanduser('~')
by_path = by_name = 0; no_name = []
for L in sorted(port):
    path = inv[L][1]
    if path in tail:
        by_path += 1; continue
    src = os.path.join(home, '.ocor-codex', path)
    names = []
    if os.path.isfile(src):
        try:
            names = [n.name for n in ast.parse(open(src, 'rb').read()).body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        except SyntaxError:
            pass
    if [n for n in names if re.search(r'\b' + re.escape(n) + r'\b', tools)]:
        by_name += 1
    else:
        no_name.append((L, path))
print('righe', len(inv), 'ops', len(ops), 'PORT', len(port), 'ESCLUSO', len(excl),
      'altre', len(inv) - len(ops) - len(port) - len(excl))
print('PORT con percorso citato', by_path, 'con nome nei moduli', by_name, 'senza', len(no_name))
EOF
```

Esito: 205 righe di tabella; 7 `ops`; 42 altre (40 con i quattro nomi della
matrice e 2 copie identiche di `supply_scan.py`, coperte all'iterazione 3);
146 righe PORT; 10 righe ESCLUSO. Delle 146 righe PORT, 68 hanno il percorso
citato in una sezione successiva del dossier. Delle 78 restanti, 22 hanno
almeno un nome di primo livello presente nei moduli della matrice. Delle 56
senza nome: 30 sono script shell, 17 sono script Python senza definizioni di
primo livello (il calcolo è in codice inline, coperto dalle voci di gruppo
della classificazione), 7 non hanno la sorgente nella posizione originale e
sono fra le 13 coperte dalle fonti alternative dichiarate all'iterazione 10,
e 2, le righe 269 e 274, hanno le funzioni di osservazione del teardown del
nodo portate in `rem0019.py` (`observe_kind_teardown.absent_node`,
`confirm_missing_node`, `_require_observed_nodes`), come dice la sezione che
le porta.

Il confronto dei nomi non prova da solo la copertura: la prova è la sequenza
delle dichiarazioni delle iterazioni precedenti e le sezioni di port che
ciascuna cita. Nessuna riga della classe PORT resta quindi da trasferire.

### Gate sull'HEAD `d676d69e`, tutti verdi

- Moduli degli strumenti di evidenza e registro dei segreti
  (`reports/tests/test_rem0075_*.py`, `reports/tests/test_rem0034_secret_registry.py`):
  1779 PASS, zero skip (36,28 s).
- Guard dell'aggregato `validation-closure` (i sette moduli del passo del
  workflow), con Node 20.20.2 e TypeScript 7.0.2 della toolchain locale nel
  PATH: 661 PASS, 558 sottocasi, zero skip (52,12 s).
- `ruff 0.13.1 check .`: PASS. `mypy` strict: PASS su 182 file.
- `validate_language_policy.py`: PASS. `validate_rccad.py`:
  PASS_LOCAL_PRECHECK.
- `validate_ocor_development_plan.py --base-ref 018c04106c8b0094253072518ef7d9ed6a0d1126 --authorized-extension`:
  PASS (37 PASS, 2 NOT_EXECUTED, markdownlint e Mermaid esterni non
  eseguibili), nessun file di piano riscritto.
- `validate_evidence_input_drift.py --root .`: PASS.
  `validate_current_evidence_head.py --root .`: PASS.
  `sha256sum -c inputs/normative/SHA256SUMS`: 8/8 OK.

### Prossima fase

La qualifica dell'unità: record RCCAD, `PRE-CAMPAIGN-GATE`, revisione
preventiva e campagna completa sull'HEAD finale, poi la richiesta di
verifica. L'unica revisione preventiva registrata è quella di
`d3c9905d2023`, con `BLOCKING_FINDINGS` e superata da oltre cento commit:
questa iterazione chiede una revisione nuova sull'HEAD, e la campagna non
parte nella stessa iterazione. Nessun credito alla campagna successiva;
sigilli, stato probatorio e claim invariati.

## REM-0075, iterazione 42, chiusura della revisione preventiva, di stima 3, senza limite di iterazioni per decisione del PO

Implementatore OpenCode con SubQ Savant 1.4 (Subquadratic) in questa iterazione;
i lavori precedenti sono di Codex (OpenAI, `gpt-6.3-astra`), di OpenCode con
SubQ Savant 1.4 e degli altri agenti elencati nelle sezioni precedenti.
Iterazione 42, ciclo 0. Chiusura dei finding della revisione preventiva
`OCOR-DEV-REM-0075-f58d11df5cbd-pre` (head revisionato `f58d11df5cbd`,
esito `BLOCKING_FINDINGS`: 6 bloccanti, 0 consultivi). Revisore: OpenCode con
`opencode-go/deepseek-v4.1-flash#max` (DeepSeek), di fornitore diverso
dall'implementatore.
SHA-256 del file di esito: `285eea770096c964f8fec4f12f773471a72ed1adef289b7f43a932fc2e02be1c`.
Il testo dei finding non si copia nel repository.

### Disposition dei finding bloccanti

| Finding | Classe | Disposition |
| --- | --- | --- |
| P1 | Redazione della home | Corretto. La disposition P3 della revisione `d3c9905d2023-pre` conteneva ancora il percorso reale della home; è riscritta con il prefisso sostituito da `~` (U+007E). La sostituzione è registrata nella tabella «Redazioni della home» di quella sezione (file, posizione, classe `home`), senza riprodurre il valore. `grep -n '/home/'` sul dossier non dà più alcuna riga |
| P2 | Robustezza degli input, supply chain | Corretto in `scripts/evidence_tools/supply_chain.py`. `packages_of` valida i tipi dei campi interni delle tabelle `package` (`name`, `version`, `license` stringhe; `source` e `sdist` oggetti; `wheels` lista di oggetti; `hash` degli artefatti stringa) e rifiuta con `LOCK_MALFORMED`. `dependencies` legge quei campi con un controllo `isinstance` invece di `str()`: un valore malformato non può più passare come `"123"` o `"True"`, e una licenza non stringa non arriva al confronto con l'insieme delle licenze negate. La lettura del lock traduce anche `UnicodeDecodeError` in `LOCK_UNREADABLE`. Test nuovi: sette forme malformate dei campi interni e un lock non UTF-8 |
| P3 | Robustezza degli input, revisione preventiva | Corretto in `scripts/evidence_tools/rem0062.py`: i campi `independence_limits` del revisore della revisione, del revisore nei ruoli e del revisore dell'esito si leggono con `_optional_text`, che accetta solo stringa o assenza e solleva `ValueError` per ogni altro tipo. Un valore come una lista non è più convertito in testo e non può soddisfare i controlli sulla riserva. Tre casi negativi aggiunti al test esistente |
| P4 | Robustezza degli input, verdetto | Corretto in `scripts/evidence_tools/check_evidence.py`: `verify_mutants` valida `total` e `killed` come interi non booleani, `restored_blob_equals_head` e `worktree_clean_after` come booleani, `head` come stringa e `results` come lista di oggetti con `mutant` stringa e `killed` booleano; un valore malformato produce un errore tipizzato e il conteggio 0, senza il troncamento di `int(10.9)` a 10. Test nuovi: cinque forme malformate del probe e una dei sopravvissuti |
| P5 | Robustezza degli input, conversione | Corretto in `scripts/evidence_tools/build_0061.py`: un unico `_decimal` (solo cifre) legge i contatori JUnit `tests`, `failures`, `errors`, `skipped` e i campioni di memoria; `int('1_0')`, `int('+10')` e un attributo assente o non numerico sono rifiutati con `ValueError`. Test nuovi: tre campioni di memoria non canonici e due difetti del contatore XML (forma con segno, attributo mancante) |
| P6 | Robustezza degli input, record salvati | Corretto in `scripts/evidence_tools/rem0046.py`: `requirement_id` di ogni voce di `requirement_results` si legge con `_requirement`, che richiede una stringa e la forma esatta di un identificativo del Register; una voce non oggetto o un campo nullo o non testuale solleva `ValueError` invece di essere convertito con `str()` e ignorato. Il fixture `_world` tiene solo voci ben formate (prima conteneva una voce con `requirement_id` nullo e una non oggetto, che il test si aspettava ignorate): la riga cambiata è `"requirement_results": [{"requirement_id": "BR-001"}]`. Quattro record malformati nuovi nel test negativo |

### RED e GREEN delle prove nuove

Comando: `ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_rem0075_supply_chain.py reports/tests/test_rem0075_rem0062.py reports/tests/test_rem0075_build_0061.py reports/tests/test_rem0075_rem0046.py reports/tests/test_rem0075_check_evidence.py`.

| Passo | Esito |
| --- | --- |
| RED (test nuovi, sorgenti al head `f58d11df`) | 21 FAILED, 460 PASSED; log `~/.ocor-codex/rem-0075/iteration42/red.log`, SHA-256 `db417d57edcb5fae26073a54f0fa02b7e6aff325ddfdfc6338a02d883c6b0348` |
| GREEN (codice di questa iterazione) | 481 PASS, zero skip; log `~/.ocor-codex/rem-0075/iteration42/green.log`, SHA-256 `834e622802f08c847629d826042e554930fa889d4e006a7494f1d149c91d6a4e` |

### Gate sull'head dell'iterazione, tutti verdi

| Passo | Esito |
| --- | --- |
| `sha256sum -c inputs/normative/SHA256SUMS` | PASS, 8/8 |
| suite degli strumenti di evidenza | 1799 PASS, zero skip |
| guard dell'aggregato `validation-closure` (sette moduli) con Node 20.20.2 e `tsc` del lock nel PATH | 661 PASS, 558 sottocasi, zero skip |
| `ruff 0.13.1 check .` | PASS |
| `mypy` strict (configurazione del repository) | PASS, 182 file |
| `validate_language_policy.py` | PASS |
| `validate_rccad.py` | `PASS_LOCAL_PRECHECK` |
| `validate_ocor_change_scope.py` | PASS, 47 percorsi cambiati, superfici immutabili intatte |
| `validate_ocor_development_plan.py --base-ref 018c04106c8b --authorized-extension` | PASS (37 PASS, 2 NOT_EXECUTED: markdownlint e Mermaid esterni); file di piano non riscritti |
| `validate_evidence_input_drift.py --root .` | PASS, 980 input, 75 task, nessuna deriva |
| `validate_current_evidence_head.py --root .` | PASS, 75 teste validate |
| `validate_runtime_evidence.py --non-skipped` sui manifest G0 e `evidence_manifest validate` | PASS, 75 task e manifest |
| scanner di supply chain del workflow `ocor-supply-chain` (versione 1.1.0) | PASS, zero finding bloccanti, tre finding sospesi del registro autorizzato `REM0034-140`, `-141`, `-175` |
| `scripts/verify.py --json` | 14 PASS, 0 FAIL, 0 NOT_EXECUTED |

### Campagna qualificante sull'head finale

Comando dalla radice del worktree, con l'ambiente del lock e i link degli
strumenti del lock:

`ocor-runtime/.venv/bin/python scripts/run_local_lane_campaign.py --execute ~/.ocor-codex/rem-0075/campaign-iter42-full --expected-head f90535699cc6a9463e06de4366d9ce4a88fd82a5 --tool-bin ~/.ocor-codex/impl-env/rem-0063/bin --tool-bin ~/.ocor-codex/c5resume/toolchain/node-v20.20.2-linux-x64/bin`

Prima dell'avvio, letto in sola lettura il budget anonimo di Docker Hub:
`ratelimit-remaining: 100;w=3600` (soglia 95 per la campagna completa,
`PULL-BUDGET-CORSIE-SOGLIE`). Memoria all'avvio: `MemTotal` 64199652 KiB,
`MemAvailable` 57188120 KiB, livello `FOUR_LANE` ammesso (soglia 25681,2 MiB).

| Campo | Valore |
| --- | --- |
| Head qualificato | `f90535699cc6a9463e06de4366d9ce4a88fd82a5` |
| Modalità | `FOUR_LANE`, 4 corsie ammesse ed eseguite |
| Unione JUnit | esatta: 60189 raccolti = 60189 eseguiti, nessuno mancante, in più o duplicato; per corsia 1271, 22174, 20935, 15809 |
| Esiti per corsia | 4 PASS; zero skip, zero failure, zero error |
| Durata | 2971,183 s complessivi (49 min 31 s), sotto il tetto di 5400 s e sotto la soglia di notifica di 3600 s; corsie 1811,889 / 2442,179 / 2695,713 / 2523,258 s |
| Smontaggio | PASS per tutte e quattro le corsie, sandbox trovati e rimossi |
| Alimentazione | `MAINS` all'inizio (04:20:51Z) e alla fine (05:10:22Z) |
| Risultato | `campaign_result.json` SHA-256 `cd4a4010ab97b9e01328dd2e2fb93f037a02d205d3c89ad03e17fc6024c7a9a9`, identico al log della campagna |

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.

## Riparazione 1 (2026-12-18) — prove differenziali ripetute e indice di provenienza

Ciclo di riparazione 1 dopo il verdetto `NO_GO`
`OCOR-DEV-REM-0075-803ee4035f07-0`. Implementatore di questa iterazione:
OpenCode, modello `opencode-go/subq-savant-1.4-free`, fornitore Subquadratic
(`SUBQ-IMPLEMENTATORE`, 2026-12-16). Interprete:
`ocor-runtime/.venv/bin/python` (Python 3.12.11). Ogni prova confronta il
port con la sorgente o lo script ufficiale sullo stesso input; l'uscita
completa del confronto è nel comando registrato qui e non dà credito di
qualifica.

### Prove differenziali

| Strumento | Oracolo | Comando | Esito |
| --- | --- | --- | --- |
| `check_evidence.py` | Le nove sorgenti della tabella alle righe 926–1000, otto leggibili | Per ogni profilo, repository bare temporaneo con alternates, `origin/main` alla revisione del padre e poi alla base `018c0410`, esecuzione di `python -I <sorgente> <archive> <revision>` e di `python -I scripts/evidence_tools/check_evidence.py <archive> <revision> --profile <profilo>`, confronto di uscita e stdout | Due letture per ciascuno degli otto profili (`rem-0019`, `rem-0020`, `rem-0021`, `rem-0024`, `rem-0025`, `rem-0026`, `rem-0027`, `rem-0027-r1`): uscita e JSON identici in tutti e 16 i confronti. `rem-0019-r1m` `NOT_EXECUTED`, sorgente assente (riga 133). Su `rem-0020`, `0021`, `0024`–`0027` la base corrente dà uscita 1 in entrambi i programmi |
| `rem0046.py` | `~/.ocor-codex/rem-0046/build_reverse_index.py` | `remediation_bindings` del port contro l'espressione della sorgente riga 30 sui record sigillati `REM-0044`, `REM-0045` e `REM-0046` | `NFR-073`, `NFR-073`, nessun legame: coincidono tutti e tre |
| `supply_chain.py` | Corpo Python del passo `Run pinned in-repository scanners` del workflow, SHA-256 `d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e` | `OCOR_SCAN_ROOT=. OCOR_SCAN_OUTPUT=<dir>` dei due programmi, poi `diff -qr` | Cinque report byte-identici, `diff` uscita 0; entrambi PASS con le tre sospensioni REM-0034 |
| `build_0061.py` | Deposito iniziale sigillato di `0061` | Riproduzione integrale del dossier righe 1464–1480, con `~/.ocor-codex/ocor-dev-0061` come directory di cattura | I tre oggetti coincidono: `OCOR-DEV-0061.json` 51 779 byte, `OCOR-DEV-0061.log` 1 748 953, `MANIFEST.json` 8 250 |
| `guard_equivalence.py` | Profili AST storici | `python -m pytest -q reports/tests/test_rem0075_ast_compare.py` | 60 PASS, zero skip |
| `rem0062.py` | Le tre sorgenti `~/.ocor-codex/rem-0062/*.py` | Confronto sui dati reali | `NOT_EXECUTED`: le sorgenti leggono un record da un worktree fisso e i loro ingressi decodificati non sono archiviati. I test tipizzati del modulo coprono le forme ammesse |

### Indice di provenienza e impronte finali

Una riga per ciascuno dei 22 strumenti, dei 24 moduli di test `test_rem0075_*.py` e dei 2 moduli di supporto dei test.
`execution_commit` è il commit che ha modificato per ultimo il percorso e `sha256`
è l'impronta dei suoi byte a quel commit, ricalcolabile con
`git show <commit>:<percorso> | sha256sum`. `origins` sono le righe della tabella
delle sorgenti (righe 111–315) riconducibili al file per citazione nel docstring,
digest incorporato o sezione indicata in `origin_note`; dove `origins` è assente la
provenienza per funzione è nelle sezioni dell'inventario e non è ricostruita qui.
La colonna `scan` applica il punto 2 di `DEPOSITI-REDATTI (2026-12-17)` ai byte
depositati: intestazioni di chiavi private, assegnazioni di credenziali, indirizzi di
posta diversi dai `noreply`, percorsi della home, indirizzi IPv4 privati e nome della
postazione. I valori trovati non si riproducono. I tre `REVIEW` sono due indirizzi di
posta nelle fixture dei test (il dominio riservato `.invalid` e indirizzi `noreply`
ammessi) e un indirizzo IPv4 privato in una fixture di test, senza redazioni.

Il controllo meccanico è `reports/tests/test_rem0075_dossier_fingerprints.py`: legge il
blocco qui sotto, ricalcola con Git ogni coppia commit–impronta, confronta le righe di
origine con la tabella delle sorgenti e rifiuta un file mancante, duplicato o in più.
RED prima dell'indice (blocco assente): 4 falliti, 3 superati, primo errore
`IndexError: the dossier has no single fingerprint index`. GREEN dopo: 7 superati.

<!-- rem0075-fingerprint-index -->

```json
{
  "files": [
    {
      "bytes": 54081,
      "execution_commit": "48da39719f29777c31252c15661de8e7446008e7",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/rem0075_record_tools.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 4,
        "result": "REVIEW"
      },
      "sha256": "c3b272f8f398eb4ea1e056e97c39551c196dc0f4cec93366fe2657113faa38a2"
    },
    {
      "bytes": 6166,
      "execution_commit": "862aa3a6a6c573d99d2e52b17f16287b0979ec7c",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/rem0075_self_check_inventory.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "9938874f06c050d5512be77c05ddcfd9047c7bd0849d0816e468679109695b7b"
    },
    {
      "bytes": 19305,
      "execution_commit": "12c72a7c3b6ae1bf2c51eda6d60a5d084089fdd7",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_ast_compare.py",
      "scan": {
        "classes": [
          "email"
        ],
        "redactions": 4,
        "result": "REVIEW"
      },
      "sha256": "e82753c1b4d82b4a40915b8f9e256d2f875c093f5ee1dcf0e1c2df185e7a2438"
    },
    {
      "bytes": 48838,
      "execution_commit": "f90535699cc6a9463e06de4366d9ce4a88fd82a5",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 189,
          "path": "rem-0049-tools/build_evidence.py",
          "sha256": "01f646046f909ec1d44107cc30e281356b5feb9649427f8178e563542aea2654"
        },
        {
          "inventory_line": 190,
          "path": "rem-0051-r1-tools/build_evidence.py",
          "sha256": "0fedf2836c228db987eb3a90a1c6dca2653f97706819802fa1cd0c5cc8a1c82f"
        },
        {
          "inventory_line": 193,
          "path": "rem-0052-tools/build_evidence.py",
          "sha256": "6b9385384dc284099fa7a72d15e1f6b5de18bccce17b20e3655ecc74a247d04d"
        },
        {
          "inventory_line": 194,
          "path": "rem-0053-tools/build_evidence.py",
          "sha256": "1542cea52cbb948c49b978b742d27e15689573b73add93ec115c688acabdf7d9"
        },
        {
          "inventory_line": 195,
          "path": "rem-0054-tools/build_evidence.py",
          "sha256": "a81b92ef2b502d1f63e2585d90de52d5c5d108079fda089a874b519d423edfc4"
        },
        {
          "inventory_line": 196,
          "path": "rem-0054-tools/build_evidence_cycle1.py",
          "sha256": "5022d4ba50e42bebc9a420cef3811dd39c51b5403dce47830c93d32ad5423a6c"
        }
      ],
      "path": "reports/tests/test_rem0075_build_0061.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 5,
        "result": "REVIEW"
      },
      "sha256": "97a7bd7fb686aefa9a4631b2f89bd53b87c17423d3df06c65d009e2e8f522edf"
    },
    {
      "bytes": 63569,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_check_evidence.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "fa5519e5361ac6cd82e57b69f7a53906fb5c672a756a19dc4d36db6459ee1628"
    },
    {
      "bytes": 19928,
      "execution_commit": "df80782e4983e7b06d34b7f297a22ab5eafab872",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_deposit.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 3,
        "result": "REVIEW"
      },
      "sha256": "0643f7e9f8b11c5b2af6a7fc31bbdff711a0633bcff3558111f8dc4ae49feb32"
    },
    {
      "bytes": 36083,
      "execution_commit": "48da39719f29777c31252c15661de8e7446008e7",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_record_tools.py",
      "scan": {
        "classes": [
          "home_path"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "7199745bfb1d968d8de961eb51f3e720a15fe281b95eba6556d00fa18c4af8b4"
    },
    {
      "bytes": 7489,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_register_control_plane.py",
      "scan": {
        "classes": [
          "credential_assignment",
          "spiffe_agent"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "0825731c9d219b3a071dd42ab8d31398449e3d0a3b55d8171f36eae96c6acce6"
    },
    {
      "bytes": 9902,
      "execution_commit": "f5ec2e48632266e7b799bbed702be464b8e39272",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_registration.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "9b8ceda68a652448b6743d0a0ccd3839d50701758625a27892f3d527dfbe4059"
    },
    {
      "bytes": 28988,
      "execution_commit": "7d7857f97c82fe93be10adc2a7bf557f1994be72",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0017.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "6913baad86e9ee935f70990c0327f0379ef871ff7febc082330d524919e4b9b6"
    },
    {
      "bytes": 331511,
      "execution_commit": "da223b276224622c80c75aa7bf88894c34ca2ec8",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 146,
          "path": "ocor-dev-0051-repair1/campaign/mutation_probe.py",
          "sha256": "76805faa60ffc7b1fba70528994822b41fd7cc79f1bca717747ba760dd425fce"
        },
        {
          "inventory_line": 151,
          "path": "ocor-dev-0056/repair1/mutation_probe.py",
          "sha256": "6adc91b060d2b1f69ab1fa8c7222fe6aeccd62757b21486cbe8a9c9b01d1e67e"
        },
        {
          "inventory_line": 152,
          "path": "ocor-dev-0058/repair2/mutation_probe.py",
          "sha256": "a1ca988489126e7cf47e832d2f8c0ac695d7f14bcd77d59bbe8ede977cd2d1b9"
        },
        {
          "inventory_line": 153,
          "path": "ocor-dev-0059/repair1/mutation_probe.py",
          "sha256": "0de9938219feaf430e14f5d0f3409e62804206462a95a3b8bfaaa0de21035fee"
        },
        {
          "inventory_line": 154,
          "path": "ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py",
          "sha256": "a75a106f44eec739a18ce9aa8b880b6c495d8dfea1ad1fda875c8d8bb668b7e9"
        },
        {
          "inventory_line": 174,
          "path": "repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py",
          "sha256": "8e7181f15726636732a96a14933a6f20cb3d092f74a4e8a8027493fc14ae56df"
        },
        {
          "inventory_line": 175,
          "path": "repair0049c8/red_probe.py",
          "sha256": "fe9353cdfc0ebbb5fd89a3a42c92fcabe9fc0ad0880dab7eff5b6b569b6c5d82"
        },
        {
          "inventory_line": 177,
          "path": "rvw03-audit-20261012/probe.py",
          "sha256": "350797f5344adf50a23f61c93dc7cace9374a8c66283f9e6797c2571c15593ec"
        },
        {
          "inventory_line": 280,
          "path": "rem-0060/iter6/coherence_scan.py",
          "sha256": "fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff"
        },
        {
          "inventory_line": 284,
          "path": "rem-0063/cycle10-contract-final/scan_roles.py",
          "sha256": "0cd2211dab63b4a1b6b51184e7eac9877a1c2debc886957b16f035a039b0cada"
        },
        {
          "inventory_line": 285,
          "path": "rem-0063/cycle10-phase-a-review2/scan_roles.py",
          "sha256": "75dde34a23472632846b3636207fb8490e9dc361342e8bbfa59117f081401320"
        },
        {
          "inventory_line": 286,
          "path": "rem-0063/cycle11/role_scan_cycle11.py",
          "sha256": "81e7a6fa12c51817d443782a168aa42f66e0910690dbe50b62873d3d3dda7119"
        },
        {
          "inventory_line": 287,
          "path": "rem-0063/cycle12/role_scan_cycle12.py",
          "sha256": "fe35ddddbf5ce27a174e2958281c356edaaf6eed2e74ab5670fb406cea184ae1"
        },
        {
          "inventory_line": 288,
          "path": "rem-0063/cycle12/role_scan_cycle12_review.py",
          "sha256": "da00cc69e6c8bb8abd4558392267a0d59e7eac1d14a99328cb856e9a825c8db5"
        },
        {
          "inventory_line": 289,
          "path": "rem-0063/cycle12/role_scan_cycle12c.py",
          "sha256": "6a0fc24d6d67c3661113da0d58c980da41266ba16a0f28f1ac980ef65b5e4041"
        },
        {
          "inventory_line": 291,
          "path": "rem-0063/cycle13-review-fix-20261120/role-scan.py",
          "sha256": "d737d7ff5efa0ded69541d7d266e1a8a74744c0083b24e8c33483edf958803ba"
        },
        {
          "inventory_line": 293,
          "path": "rem-0063/cycle9/role_scan_cycle9.py",
          "sha256": "ffaac62a4713f12e9e4fffa0bcdc5243c1045617eab22933262c3b50fcc1da6d"
        },
        {
          "inventory_line": 294,
          "path": "rem-0063/cycle9/role_scan_cycle9_repair.py",
          "sha256": "6edcc5e6786e397fd0a1755a34d2265a06a0db734cbf411475d8a579923ba93f"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0019.py",
      "scan": {
        "classes": [
          "credential_assignment",
          "email"
        ],
        "redactions": 14,
        "result": "REVIEW"
      },
      "sha256": "09085b582ae649774089aaac708e7630e4dc5eda0d85cd7a204024fa12f68ead"
    },
    {
      "bytes": 16027,
      "execution_commit": "b65016324423e816b5354b3aeb059a9eeb0137eb",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0046.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "011834d80d74bf36a8feeb77ebb69342c76a28a77d4357ed003e2caba3a79301"
    },
    {
      "bytes": 4206,
      "execution_commit": "b60b11c267a4cfd9ab8c94cf156c2527a9b5fa0d",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0053.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "1825305355bd81b4dcd01e4f46aaa6a0677fbb56fa389dc256acbaff64bdae74"
    },
    {
      "bytes": 7547,
      "execution_commit": "123c194df9ccf4cbe878ae3adcb62114f92bfe11",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0054.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "f88d8d2ce153caa84b18861af2b06f237e23db869c1f9baf20e277c3434c7108"
    },
    {
      "bytes": 11585,
      "execution_commit": "ffb79c6a59a4b52a2feabd5baadfce41a7b67464",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 162,
          "path": "rem-0056/iter2/ratelimit.py",
          "sha256": "873678663953c9c25c359e37641466a01e8c064441a843bf04221cd91c3cee85"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0056.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "e5a94ff4d90ec2aa70650807148b0194348b50bc4a65e808eedcb9addb7b55c2"
    },
    {
      "bytes": 18758,
      "execution_commit": "e1362d787ad8c640ac40b730ab2785f8b6fd3663",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0059.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "7c5d7066e9ba1383253a4123dcd3c943e48b56eac5bbc30daae589e6e90f39e1"
    },
    {
      "bytes": 54226,
      "execution_commit": "985f7b63e8d8205398328e7df114946b4e1fc17c",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 279,
          "path": "rem-0060/iter6/cell_scan.py",
          "sha256": "9cc2f9a5565016f830ec2a0ad5298b70701ec40c8d09e1b4489ea0979b235eb6"
        },
        {
          "inventory_line": 280,
          "path": "rem-0060/iter6/coherence_scan.py",
          "sha256": "fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0060.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "95f6b9589b7220aa5029074f00d561780e772c2de6ca5cb156347862f77c495c"
    },
    {
      "bytes": 29622,
      "execution_commit": "f90535699cc6a9463e06de4366d9ce4a88fd82a5",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 281,
          "path": "rem-0062/allowlist_precheck.py",
          "sha256": "9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117"
        },
        {
          "inventory_line": 282,
          "path": "rem-0062/path_inventory.py",
          "sha256": "ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c"
        },
        {
          "inventory_line": 283,
          "path": "rem-0062/scan_self_check.py",
          "sha256": "8b5aa4d11db493a549296409210be83ebe603f765a6cf70e3f7f3ce46ef11a1e"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0062.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "8a15414767b7f3954ea775238103a7d0fca39e8cf3c60e3fa6abe57555247934"
    },
    {
      "bytes": 41427,
      "execution_commit": "784f51c598de4720324e88fc37264a3b8aff2fdb",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0063.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "aa79ce9ede7070143a4eea01c72a2a5eb303447be9ef63fcb5266d275783a088"
    },
    {
      "bytes": 36535,
      "execution_commit": "df6a0f8f13d505a87f046479cb5eab3c02a976d6",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 296,
          "path": "rem-0064/scan_roles.py",
          "sha256": "d2ea470d0ad4dc791e65604314abc0f81df0cd5cc76a5934f9164ae145a9d885"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0064.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "1a2dc754318112ed5631c30e31deaead9e367b4341acf7f4f806a83146b54709"
    },
    {
      "bytes": 39188,
      "execution_commit": "a91252c126247a4dd59005cd2ad312b348a8ff47",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 298,
          "path": "rem-0068-ciclo1/record/scans.py",
          "sha256": "4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd"
        }
      ],
      "path": "reports/tests/test_rem0075_rem0068.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "40b5a0dd9608360a0aa870d3c783faba220bacc713f5054f02e7725075385263"
    },
    {
      "bytes": 12889,
      "execution_commit": "bc3eb3c778f1e24f68a68ccf22a897ea1281aa7d",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0070.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "3acc97c751482861eb5f30c5417fec4b2a8c3d8aa424141ade09b6e4bd678539"
    },
    {
      "bytes": 7143,
      "execution_commit": "1e05fd220a68087e26ea590630aab32d3bd3a4f1",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_rem0071.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "85d94993de29d3cb978702ee58fcdba4141e49a442d0019fad5c15d5453b8a79"
    },
    {
      "bytes": 18565,
      "execution_commit": "d676d69ec1896589e113446f7178c4daec4cf8ad",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_repair7.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "c6f86c1c4ba22e8bc0f45c91bb77adfb394353612f488b0984609332b1380110"
    },
    {
      "bytes": 17546,
      "execution_commit": "ac2518ded3264006b04c38f2a0d7b4c6e36c861c",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_spire_live_denials.py",
      "scan": {
        "classes": [
          "credential_assignment",
          "spiffe_agent"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "462f8229378218a67714f42c4a76e1809e9c1b0aee51cb1fbae6c3e13d212cb0"
    },
    {
      "bytes": 3208,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "test",
      "origins": [],
      "path": "reports/tests/test_rem0075_strict_json.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "993e2e8690886d7ddd16998fa817dcfd7fd3be082ffcbd0e27ac52f62f3e9474"
    },
    {
      "bytes": 11661,
      "execution_commit": "f90535699cc6a9463e06de4366d9ce4a88fd82a5",
      "kind": "test",
      "origins": [
        {
          "inventory_line": 310,
          "path": "ocor-dev-rem-0069/pregate-80a2c854/supply_scan.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 311,
          "path": "ocor-dev-rem-0069/pregate-eaae5f0/supply_scan.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 312,
          "path": "rem-0040/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 313,
          "path": "rem-0041-overlay/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 314,
          "path": "rem-0041/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 315,
          "path": "rem-0042/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        }
      ],
      "path": "reports/tests/test_rem0075_supply_chain.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "1876edf1798cc716e0e2815bf72f26e14779d6cc4f37531de3d5653b312186d7"
    },
    {
      "bytes": 13302,
      "execution_commit": "d541efccc0c13ece8c0fa3952b8913bc86702a04",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 112,
          "path": "rem-0051/tools/ast_compare.py",
          "sha256": "7be3019502b14c94d6d742403eec7cf7dcfca63a113afa1cb6dc9abaa2c33b5f"
        },
        {
          "inventory_line": 113,
          "path": "rem-0053/ast_compare.py",
          "sha256": "1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db"
        },
        {
          "inventory_line": 114,
          "path": "rem-0054/ast_compare.py",
          "sha256": "1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db"
        },
        {
          "inventory_line": 116,
          "path": "rem-0057/ast_compare.py",
          "sha256": "1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db"
        },
        {
          "inventory_line": 117,
          "path": "rem-0058/ast_compare.py",
          "sha256": "1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db"
        },
        {
          "inventory_line": 118,
          "path": "rem-0059/ast_compare.py",
          "sha256": "1c49419d4204c0b898ae01d4b3d53860c984ba339704386225ba9fa5d89a53db"
        }
      ],
      "path": "scripts/evidence_tools/ast_compare.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "f111e75a1220abd5c530bbd101d1a3ec5079a5ff5acb23383a888e4ad5b19ba9"
    },
    {
      "bytes": 50066,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 189,
          "path": "rem-0049-tools/build_evidence.py",
          "sha256": "01f646046f909ec1d44107cc30e281356b5feb9649427f8178e563542aea2654"
        },
        {
          "inventory_line": 190,
          "path": "rem-0051-r1-tools/build_evidence.py",
          "sha256": "0fedf2836c228db987eb3a90a1c6dca2653f97706819802fa1cd0c5cc8a1c82f"
        },
        {
          "inventory_line": 191,
          "path": "rem-0051-r2-tools/build_evidence.py",
          "sha256": "8a0d7e684a76600c6157a15126ea3549d4761fbf7ce8e1dc2b728168fb07b782"
        },
        {
          "inventory_line": 192,
          "path": "rem-0051-tools/build_evidence.py",
          "sha256": "f7f3750de95a2bd5fd944bb5bf9b07565c19dcc6204cef217a941aef6d5a447a"
        },
        {
          "inventory_line": 193,
          "path": "rem-0052-tools/build_evidence.py",
          "sha256": "6b9385384dc284099fa7a72d15e1f6b5de18bccce17b20e3655ecc74a247d04d"
        },
        {
          "inventory_line": 195,
          "path": "rem-0054-tools/build_evidence.py",
          "sha256": "a81b92ef2b502d1f63e2585d90de52d5c5d108079fda089a874b519d423edfc4"
        },
        {
          "inventory_line": 196,
          "path": "rem-0054-tools/build_evidence_cycle1.py",
          "sha256": "5022d4ba50e42bebc9a420cef3811dd39c51b5403dce47830c93d32ad5423a6c"
        }
      ],
      "path": "scripts/evidence_tools/build_0061.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "de19ba9438bf4835bb251471f782a20f494d267633d0407671e79765396cb14d"
    },
    {
      "bytes": 69480,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 134,
          "path": "rem-0019/check_evidence.py",
          "sha256": "9058cd149123dc4bb20b6a21b9d8b3edfd6a3ba11dd0194e87d0c613337c6cee"
        },
        {
          "inventory_line": 135,
          "path": "rem-0020/check_evidence.py",
          "sha256": "5b7cd9a74f376733b467f1f151ad72dcab04e6203793b4c3ebb1a39b213e253f"
        },
        {
          "inventory_line": 136,
          "path": "rem-0021/check_evidence.py",
          "sha256": "4e9d3eee48e2457b3dbf0bb1170f60574f8209516826d0d2aba33138c930e7e7"
        },
        {
          "inventory_line": 137,
          "path": "rem-0024-impl/check_evidence.py",
          "sha256": "e2db035d8598aa11988b7309a1b03f35bd85e95ba2362a0d76428746a3e152c2"
        },
        {
          "inventory_line": 138,
          "path": "rem-0025/check_evidence.py",
          "sha256": "306c377ed611124e0f05b2b0ea87e473346c5a02374abe2535007488d519f5ca"
        },
        {
          "inventory_line": 139,
          "path": "rem-0026/check_evidence.py",
          "sha256": "8589276d65e76e79ec14bc4651b360aa1dac8096e0c2da2d09c034507ee45417"
        },
        {
          "inventory_line": 140,
          "path": "rem-0027-r1/check_evidence.py",
          "sha256": "ae9ce117a66367f0ab52124433c84d7953b1da479654c401b045538be804f15c"
        },
        {
          "inventory_line": 141,
          "path": "rem-0027/check_evidence.py",
          "sha256": "990527f98e11ba1eafef417fa47e5cdd0fb3339288a64eeaddc41ec60187f7c8"
        }
      ],
      "path": "scripts/evidence_tools/check_evidence.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "d6b7371fbbd7e32764ce180d4b177372a1c546d6f9367fd9fd553d14a33264be"
    },
    {
      "bytes": 22644,
      "execution_commit": "df80782e4983e7b06d34b7f297a22ab5eafab872",
      "kind": "tool",
      "origins": [],
      "path": "scripts/evidence_tools/deposit.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "20dee9ea81cf5f3b87e2d822f884057841e4df2c7928c214ca5af16c5b9dd74a"
    },
    {
      "bytes": 37879,
      "execution_commit": "047c6d4a45e3c520c0fa5121a35ac2b8720ab849",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 111,
          "path": "dr-rem0038-consolidation/equivalence.py",
          "sha256": "42787c9e020f6bd9624433f47481128bae658cd7dcc48fcb41ce170074a9286c"
        }
      ],
      "path": "scripts/evidence_tools/guard_equivalence.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "d150bd2ff2d8e9137602b1359a8319239aaab3cd0ac263d460caa8770c858be7"
    },
    {
      "bytes": 5752,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 301,
          "path": "fuseki-identity-20261008/register_control_plane.py",
          "sha256": "e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968"
        },
        {
          "inventory_line": 302,
          "path": "ocor-dev-0050/register_control_plane.py",
          "sha256": "e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968"
        },
        {
          "inventory_line": 303,
          "path": "ocor-dev-0051-repair1/campaign/register_control_plane.py",
          "sha256": "e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968"
        },
        {
          "inventory_line": 304,
          "path": "ocor-dev-0052/register_control_plane.py",
          "sha256": "e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968"
        },
        {
          "inventory_line": 305,
          "path": "ocor-dev-0056/r1q/register_control_plane.py",
          "sha256": "f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669"
        },
        {
          "inventory_line": 306,
          "path": "ocor-dev-0057/campaign/register_control_plane.py",
          "sha256": "f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669"
        },
        {
          "inventory_line": 307,
          "path": "rem-0022/register_control_plane.py",
          "sha256": "f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669"
        },
        {
          "inventory_line": 308,
          "path": "rem0017-realign-20261009/register_control_plane.py",
          "sha256": "e8be80c93c2bb319615aecf37637f1e76bca60127b5eb3f67ea79854a3658968"
        },
        {
          "inventory_line": 309,
          "path": "rem0022-ci-evidence/register_control_plane.py",
          "sha256": "f9889b5945abede8ff28d3a396ede168df7f6a9269bea64f76b974943b886669"
        }
      ],
      "path": "scripts/evidence_tools/register_control_plane.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "4e4fd3ac225a3a69e89208311d73c9081dd8d512aa892a2eeeac65c542e53c7f"
    },
    {
      "bytes": 8256,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [],
      "path": "scripts/evidence_tools/registration.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "666988adbe4ac08da51ce010cd97280edc9c364bbaeef1bbc7c1be9d37dd8b3b"
    },
    {
      "bytes": 27448,
      "execution_commit": "7d7857f97c82fe93be10adc2a7bf557f1994be72",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 166,
          "path": "rem0017-offline-diagnosis-20261012/analyze_core.py",
          "sha256": "37b32902aaabfcd24ab4d474cc52c9e6f4d3c67e95da5d2aa273282530d67a80"
        },
        {
          "inventory_line": 167,
          "path": "rem0017-pin-rebalance-20261015/check_workflow.py",
          "sha256": "d4e939ac32e43dd22ce77729d527d0b87f65635bb9e5c39a21a3865003cc2f66"
        },
        {
          "inventory_line": 168,
          "path": "rem0017-realign-20261009/phase2.py",
          "sha256": "d6e1c84899bc5d5aec38872d6c1bd7fa9f31327cbb554af03e441354cb3e1d29"
        }
      ],
      "path": "scripts/evidence_tools/rem0017.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "4b81660f377f988b04f51d2079843f698e70a5c16a007ea129a0c620a24df50a"
    },
    {
      "bytes": 283708,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 146,
          "path": "ocor-dev-0051-repair1/campaign/mutation_probe.py",
          "sha256": "76805faa60ffc7b1fba70528994822b41fd7cc79f1bca717747ba760dd425fce"
        },
        {
          "inventory_line": 151,
          "path": "ocor-dev-0056/repair1/mutation_probe.py",
          "sha256": "6adc91b060d2b1f69ab1fa8c7222fe6aeccd62757b21486cbe8a9c9b01d1e67e"
        },
        {
          "inventory_line": 152,
          "path": "ocor-dev-0058/repair2/mutation_probe.py",
          "sha256": "a1ca988489126e7cf47e832d2f8c0ac695d7f14bcd77d59bbe8ede977cd2d1b9"
        },
        {
          "inventory_line": 153,
          "path": "ocor-dev-0059/repair1/mutation_probe.py",
          "sha256": "0de9938219feaf430e14f5d0f3409e62804206462a95a3b8bfaaa0de21035fee"
        },
        {
          "inventory_line": 154,
          "path": "ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py",
          "sha256": "a75a106f44eec739a18ce9aa8b880b6c495d8dfea1ad1fda875c8d8bb668b7e9"
        },
        {
          "inventory_line": 280,
          "path": "rem-0060/iter6/coherence_scan.py",
          "sha256": "fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff"
        },
        {
          "inventory_line": 284,
          "path": "rem-0063/cycle10-contract-final/scan_roles.py",
          "sha256": "0cd2211dab63b4a1b6b51184e7eac9877a1c2debc886957b16f035a039b0cada"
        },
        {
          "inventory_line": 285,
          "path": "rem-0063/cycle10-phase-a-review2/scan_roles.py",
          "sha256": "75dde34a23472632846b3636207fb8490e9dc361342e8bbfa59117f081401320"
        },
        {
          "inventory_line": 286,
          "path": "rem-0063/cycle11/role_scan_cycle11.py",
          "sha256": "81e7a6fa12c51817d443782a168aa42f66e0910690dbe50b62873d3d3dda7119"
        },
        {
          "inventory_line": 287,
          "path": "rem-0063/cycle12/role_scan_cycle12.py",
          "sha256": "fe35ddddbf5ce27a174e2958281c356edaaf6eed2e74ab5670fb406cea184ae1"
        },
        {
          "inventory_line": 288,
          "path": "rem-0063/cycle12/role_scan_cycle12_review.py",
          "sha256": "da00cc69e6c8bb8abd4558392267a0d59e7eac1d14a99328cb856e9a825c8db5"
        },
        {
          "inventory_line": 289,
          "path": "rem-0063/cycle12/role_scan_cycle12c.py",
          "sha256": "6a0fc24d6d67c3661113da0d58c980da41266ba16a0f28f1ac980ef65b5e4041"
        },
        {
          "inventory_line": 291,
          "path": "rem-0063/cycle13-review-fix-20261120/role-scan.py",
          "sha256": "d737d7ff5efa0ded69541d7d266e1a8a74744c0083b24e8c33483edf958803ba"
        },
        {
          "inventory_line": 293,
          "path": "rem-0063/cycle9/role_scan_cycle9.py",
          "sha256": "ffaac62a4713f12e9e4fffa0bcdc5243c1045617eab22933262c3b50fcc1da6d"
        },
        {
          "inventory_line": 294,
          "path": "rem-0063/cycle9/role_scan_cycle9_repair.py",
          "sha256": "6edcc5e6786e397fd0a1755a34d2265a06a0db734cbf411475d8a579923ba93f"
        }
      ],
      "path": "scripts/evidence_tools/rem0019.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 7,
        "result": "REVIEW"
      },
      "sha256": "90f25312276661c262d65ab40a9bc313a7a9c2eda2d4331cc022cde8d4a38cea"
    },
    {
      "bytes": 15527,
      "execution_commit": "ccf1447c651d73f1285fff54236717a72dc91f42",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 276,
          "path": "rem-0046/build_reverse_index.py",
          "sha256": "743d76a504972665e270a7f2d0788e80ab8364a7afec1e272daf58be72756a1b"
        }
      ],
      "path": "scripts/evidence_tools/rem0046.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "9df10223ec767299976449b9182727e07468cce101167c66dc3f08a27b493d47"
    },
    {
      "bytes": 2596,
      "execution_commit": "b60b11c267a4cfd9ab8c94cf156c2527a9b5fa0d",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 111,
          "path": "dr-rem0038-consolidation/equivalence.py",
          "sha256": "42787c9e020f6bd9624433f47481128bae658cd7dcc48fcb41ce170074a9286c"
        },
        {
          "inventory_line": 235,
          "path": "rem-0053/redgreen.sh",
          "sha256": "4ddb07588bed24ca297d03491fbe2e1c9bed17a241d6c96ab85986cae8c6aae8"
        }
      ],
      "path": "scripts/evidence_tools/rem0053.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "19b467734bb26126ce7e12612d56e703f283718cc4901369e7c85d62f7ad6121"
    },
    {
      "bytes": 8726,
      "execution_commit": "123c194df9ccf4cbe878ae3adcb62114f92bfe11",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 115,
          "path": "rem-0054/iter3/ast_rename_compare.py",
          "sha256": "d6febcf2680d6cf0f59f819e3cda2515c1519a95f8feb5fed04c3e70f99823fd"
        }
      ],
      "path": "scripts/evidence_tools/rem0054.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "6f26caaa2b2481d95031cbbbeceb450266f655aa7547c775968ee6fcb75a9225"
    },
    {
      "bytes": 10562,
      "execution_commit": "ffb79c6a59a4b52a2feabd5baadfce41a7b67464",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 161,
          "path": "rem-0056/iter2/memsample.sh",
          "sha256": "3ce411df9bd9984be5a759ae8e2676a019de28ef10001bfdff60feb807f994a3"
        },
        {
          "inventory_line": 162,
          "path": "rem-0056/iter2/ratelimit.py",
          "sha256": "873678663953c9c25c359e37641466a01e8c064441a843bf04221cd91c3cee85"
        }
      ],
      "path": "scripts/evidence_tools/rem0056.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 2,
        "result": "REVIEW"
      },
      "sha256": "6b3413b9b4c30b24762d066e4c7dc7db26987ca04a7c80386673ac73b1e43b32"
    },
    {
      "bytes": 9025,
      "execution_commit": "e1362d787ad8c640ac40b730ab2785f8b6fd3663",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 277,
          "path": "rem-0059/iter9/cell_scan.py",
          "sha256": "b01b28f56d17bcbd2a1a302c88f27156495bc5cd0939b7817630dc680cc6ce8d"
        }
      ],
      "path": "scripts/evidence_tools/rem0059.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "1938d2131bafbe519757f379d34b3931fbeb4833ece5390ad3380276e719e258"
    },
    {
      "bytes": 27020,
      "execution_commit": "985f7b63e8d8205398328e7df114946b4e1fc17c",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 278,
          "path": "rem-0060/iter2/registry_check.py",
          "sha256": "66d9a300c91241acdf38dd0352ba232156b135fed15903c56ef91061476831af"
        },
        {
          "inventory_line": 279,
          "path": "rem-0060/iter6/cell_scan.py",
          "sha256": "9cc2f9a5565016f830ec2a0ad5298b70701ec40c8d09e1b4489ea0979b235eb6"
        },
        {
          "inventory_line": 280,
          "path": "rem-0060/iter6/coherence_scan.py",
          "sha256": "fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff"
        }
      ],
      "path": "scripts/evidence_tools/rem0060.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 1,
        "result": "REVIEW"
      },
      "sha256": "25105f9166a522155651b74472bfb7b12cb8ec802833e240842d8e3dce49f9bc"
    },
    {
      "bytes": 15663,
      "execution_commit": "f90535699cc6a9463e06de4366d9ce4a88fd82a5",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 281,
          "path": "rem-0062/allowlist_precheck.py",
          "sha256": "9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117"
        },
        {
          "inventory_line": 282,
          "path": "rem-0062/path_inventory.py",
          "sha256": "ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c"
        },
        {
          "inventory_line": 283,
          "path": "rem-0062/scan_self_check.py",
          "sha256": "8b5aa4d11db493a549296409210be83ebe603f765a6cf70e3f7f3ce46ef11a1e"
        }
      ],
      "path": "scripts/evidence_tools/rem0062.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "51e68cf8cefb915e376e31810ee73edeb33b49142e048770ef35e1878d191df3"
    },
    {
      "bytes": 22932,
      "execution_commit": "784f51c598de4720324e88fc37264a3b8aff2fdb",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 290,
          "path": "rem-0063/cycle13-review-fix-20261120/registry-check.py",
          "sha256": "7d5a5aa333740523a5d55557012b247139fc512d7fa40536c4e0e6e473913762"
        },
        {
          "inventory_line": 292,
          "path": "rem-0063/cycle9/cell_scan_cycle9.py",
          "sha256": "8117a7e1a599ed05bb5cc3e04bd2746afcde9644bf78130f59b408da282ea305"
        }
      ],
      "path": "scripts/evidence_tools/rem0063.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "93b9a0cd8d909d9ffcbc018d5e012ac1bf8ddd7acdfe67c7f12e68c1ddd1be5c"
    },
    {
      "bytes": 21813,
      "execution_commit": "df6a0f8f13d505a87f046479cb5eab3c02a976d6",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 295,
          "path": "rem-0064/path_inventory.py",
          "sha256": "ad6c0bc4fca5366fe01ca93755e1eb5dc43c200af4133b4459a18b2533dcfac7"
        },
        {
          "inventory_line": 296,
          "path": "rem-0064/scan_roles.py",
          "sha256": "d2ea470d0ad4dc791e65604314abc0f81df0cd5cc76a5934f9164ae145a9d885"
        },
        {
          "inventory_line": 297,
          "path": "rem-0064/scan_self_check.py",
          "sha256": "750b816fe226e74c5cd4e7c624c6d12ab9d231226094dbe5ea6a2334e06baac3"
        }
      ],
      "path": "scripts/evidence_tools/rem0064.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "5f8137c52a6ace3fa63bd997b4f9374b9c02e7c412e2bee4972196fd7471d44d"
    },
    {
      "bytes": 55424,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 197,
          "path": "rem-0068-ciclo2/record_cycle2.py",
          "sha256": "b0a71d3e95b2d5bef0d3513b6e97df8f35679a00c8874ddda7c4b2bf2bd85657"
        },
        {
          "inventory_line": 298,
          "path": "rem-0068-ciclo1/record/scans.py",
          "sha256": "4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd"
        },
        {
          "inventory_line": 299,
          "path": "rem-0068-ciclo2/scans3.py",
          "sha256": "aac05fac8ac283c42791491d7d82c31973d194f9d4c014bb0884bfb070437e40"
        }
      ],
      "path": "scripts/evidence_tools/rem0068.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 5,
        "result": "REVIEW"
      },
      "sha256": "ff23923955e245ef833767954f8aa717b5c8402b23eb3a27e104901a6c1e049e"
    },
    {
      "bytes": 17583,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 300,
          "path": "rem-0070/prereview-20261212/scan.py",
          "sha256": "a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f"
        }
      ],
      "path": "scripts/evidence_tools/rem0070.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "ace0538a5d0b86c42268a364c9be81fd1095215171a089df6fd08232c6726eb3"
    },
    {
      "bytes": 4945,
      "execution_commit": "1e05fd220a68087e26ea590630aab32d3bd3a4f1",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 198,
          "path": "rem-0071/cycle0-disposition/seal.py",
          "sha256": "5f58e547971b91605dc34c01567aefa1c49853f0b3a20864dc3656e5697292ce"
        }
      ],
      "path": "scripts/evidence_tools/rem0071.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "708e9727533abd9396d8fabf9ea25da4c42ee481a2b0768e81ec2cd4e3d433be"
    },
    {
      "bytes": 17956,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 176,
          "path": "repair7/check_candidate.py",
          "sha256": "31b1e037d7884d34439af07c9375cecb8a2bbc9d8f15594a8962a0d3495fef47"
        }
      ],
      "path": "scripts/evidence_tools/repair7.py",
      "scan": {
        "classes": [],
        "redactions": 0,
        "result": "PASS"
      },
      "sha256": "d996102d1df1ca135d8b255f968f12f35ccfcb6ef95ab656523d13427518489c"
    },
    {
      "bytes": 19634,
      "execution_commit": "e471c760c7bd690b1244b6917120f2485724483a",
      "kind": "tool",
      "origins": [
        {
          "inventory_line": 310,
          "path": "ocor-dev-rem-0069/pregate-80a2c854/supply_scan.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 311,
          "path": "ocor-dev-rem-0069/pregate-eaae5f0/supply_scan.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 312,
          "path": "rem-0040/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 313,
          "path": "rem-0041-overlay/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 314,
          "path": "rem-0041/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        },
        {
          "inventory_line": 315,
          "path": "rem-0042/supply_chain.py",
          "sha256": "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
        }
      ],
      "path": "scripts/evidence_tools/supply_chain.py",
      "scan": {
        "classes": [
          "credential_assignment"
        ],
        "redactions": 3,
        "result": "REVIEW"
      },
      "sha256": "b401e0bfb0c2b11e08f24cc473b4be22f4c95790831bbff8e9bf4551ed378886"
    }
  ],
  "index_id": "REM-0075-FINAL-FINGERPRINTS",
  "measurement": "execution_commit = git log -1 --format=%H -- PATH; sha256 = git show COMMIT:PATH | sha256sum",
  "origin_measurement": "origins = inventory rows cited by the module docstring, embedded source digests, or the README section named in origin_note",
  "scan": "DEPOSITI-REDATTI (2026-12-17) point 2: private key headers, credential assignments, non-noreply emails, home paths, private IPv4 addresses, workstation hostname; values are never reproduced"
}
```

<!-- /rem0075-fingerprint-index -->

## Riparazione 1, ripresa (2026-12-18) — letture JSON rigorose e strumenti del record

Implementatore di questa iterazione: OpenCode, modello `opencode-go/subq-savant-1.4-free`,
fornitore Subquadratic (`SUBQ-IMPLEMENTATORE`, 2026-12-16). Verifier previsto per il ciclo:
OpenCode con Kimi K3.1 Pro (Moonshot AI) secondo `OPENCODE-RUOLI (2026-12-16)`; gli altri
implementatori del task restano quelli dichiarati nel record.

### Decisione applicata

`REM-0075-EVIDENCE-AND-PARITY (2026-12-18)` ha adottato A1, B1 e C1:
- A1, modello a due commit: il record dichiara il commit di esecuzione della campagna e
  gli input a quel commit; il record, il dossier e gli artefatti si committano a un HEAD
  successivo, e `scripts/check_execution_commit_inputs.py` prova che nessun input
  dichiarato è cambiato fra i due;
- B1, prova live dei dinieghi SPIRE: il modulo `reports/tests/test_rem0075_spire_live_denials.py`
  avvia uno stack usa e getta sotto i nomi fissati, prova i tre stati di diniego e i due
  profili positivi, conserva i log grezzi e riavvia lo stack condiviso;
- C1, regola di parità con tabella delle divergenze: il contratto sopra elenca le
  divergenze volute, ciascuna con il suo test.

### Letture JSON rigorose

Otto strumenti di evidenza (`build_0061.py`, `check_evidence.py`,
`register_control_plane.py`, `registration.py`, `rem0068.py`, `rem0070.py`,
`repair7.py`, `supply_chain.py`) decodificano ora ogni documento JSON con una coppia
locale `_loads`/`_load` che rifiuta con il `ValueError` tipizzato del modulo i valori
`NaN`, `Infinity` e `-Infinity` (`parse_constant`). `rem0019.py` lo faceva già. Il nuovo
`reports/tests/test_rem0075_strict_json.py` copre i tre membri della classe per ogni
modulo, su testo e su flusso, e un caso positivo di controllo: 137 casi.

### Strumenti del record

`reports/tests/rem0075_record_tools.py` costruisce dal deposito
`reports/tests/rem0075_self_check_inventory.py` la tabella dell'autocontrollo riga per
percorso e vi esegue sopra le scansioni `cells` (porta `rem0070.scan_cells`), `roles`
(confronto dei fatti ripetuti nel record) e `digests` (indice di provenienza e
artefatti). All'HEAD di questa sezione l'inventario dà 661 funzioni, 135 percorsi che
ricevono dati esterni e 22 moduli di strumenti; la tabella generata ha 135 righe e 810
celle (PASS 418, N/A 392), 225 identificativi di test citati, tutti raccolti da
`pytest --collect-only`; 22 righe non hanno un test che le raggiunga e la scansione
`cells` le segnala.

### Esiti della revisione preventiva del 486acdcd

La revisione preventiva `OCOR-DEV-REM-0075-486acdcd9a83-pre` (OpenCode,
`opencode-go/deepseek-v4.1-flash#max`, DeepSeek) si e' chiusa con
`BLOCKING_FINDINGS`: 6 finding bloccanti e 8 consultivi. Disposition:

- P1 (bloccante, indice di provenienza stantio): corretto. L'indice del dossier e
  il campo `provenance_index` del record sono rigenerati all'HEAD con
  `execution_commit = git log -1 --format=%H -- PATH` e `sha256` dei byte
  depositati; la guardia `test_rem0075_dossier_fingerprints.py` e la scansione
  `digests` rifiutano ora un commit che non sia l'ultimo del percorso.
- P2 (bloccante, artefatti live non depositati): corretto. I nove
  `live-spire-*.json` sono committati sotto `artefacts/` e legati da
  `artifact_digests`.
- P3 (bloccante, inventario assente dall'indice): corretto.
  `rem0075_self_check_inventory.py` e `rem0075_record_tools.py` sono nell'indice
  (48 file); per entrambi la scansione da' «nessuna redazione».
- P4 (bloccante, tabella e scansioni stantie): corretto. L'attribuzione dei test
  segue ora tutti i moduli che ciascun test dichiara, anche con piu' moduli per
  modulo di test (letterali `evidence_tools/<nome>.py`, `<nome>.py` e nomi nudi
  delle parametrizzazioni); la scansione `cells` e' `PASS` con 0 errori.
- P5 (bloccante, `TimeoutExpired` non tradotto): corretto. `main()` cattura
  `SubprocessError`; `git_show` della guardia ha un timeout. Test negativo
  aggiunto.
- P6 (bloccante, forma dei campi dell'indice): corretto. `_provenance` rifiuta
  percorso assoluto o con `..`, newline, commit non esadecimale o di 40
  caratteri diverso, digest non di 64 esadecimali; casi parametrizzati nei test.
- P7 (consultivo, numeri del dossier non aggiornati): corretto per le righe
  citate (661 funzioni, 135 percorsi, 25 moduli di test, 137 casi di
  `strict_json`, PASS 418/N/A 392, 225 test citati).
- P8 (consultivo, tabella delle divergenze incompleta): corretto. Aggiunte le
  righe per `requirement_results` non oggetto di
  `rem0046.remediation_bindings` e per i numeri non finiti dei lettori JSON.
- P9 (consultivo, campi di traccia mancanti): corretto per `cell_scan` e
  `role_coherence`, che ora riportano l'head e i conteggi;
  `allowlist_precheck` riporta i percorsi provati, l'head e lo sha256 del log del
  validatore.
- P10 (consultivo, nessuna traccia RED/GREEN in e471c760): accettato come
  difetto di processo del passato, non ricostruibile onestamente a posteriori.
  Le correzioni di questa iterazione hanno il RED registrato (log in
  `~/.ocor-codex/rem-0075/iter96/`) e il GREEN misurato.
- P11 (consultivo, attribuzione dei test per solo nome): corretto con P4: ogni
  test e' attribuito al modulo che dichiara con `TOOL`, con
  `spec_from_file_location` o con `run_path`.
- P12 (consultivo, cella N/A su `check_junit`): corretto. La riga `check_junit`
  dichiara `PASS` per tipi e numeri finiti: i contatori JUnit si leggono come testo
  decimale e si confrontano esattamente, mai come numeri in virgola mobile.
- P13 (consultivo, directory temporanea non rimossa su errore): corretto; la
  creazione della directory sta ora dentro il `try` con il `finally` che la
  rimuove.
- P14 (consultivo, oracolo non nominato per riga): corretto. Ogni riga della
  tabella porta il campo `oracle`, con il test oracolo, il numero di casi e
  l'esito, oppure la frase che dichiara l'assenza di un oracolo indipendente.

### Indice di provenienza

L'indice delle impronte copre ora 48 file: i 22 strumenti e i 26 moduli sotto
`reports/tests/` (i 24 `test_rem0075_*.py` diversi dalla guardia che lo controlla, più
`rem0075_record_tools.py` e `rem0075_self_check_inventory.py`). La guardia
`reports/tests/test_rem0075_dossier_fingerprints.py` passa con il nuovo conteggio;
nessun'altra voce è cambiata.

Nessun credito alla campagna successiva; sigilli, stato probatorio e claim invariati.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Riparazione 1 (2026-12-18), seconda revisione preventiva e campagna qualificante

Implementatore: OpenCode, modello `opencode-go/subq-savant-1.4-free`, fornitore
Subquadratic (`SUBQ-IMPLEMENTATORE`, 2026-12-16).

La revisione preventiva `OCOR-DEV-REM-0075-09b0da7e8227-pre` (OpenCode,
`opencode-go/deepseek-v4.1-flash#max`, DeepSeek) ha dato cinque finding bloccanti
(P1-P5) e sei consultivi (P6-P11). Disposition:

- P1 (inputs stantii e controllo meccanico di un altro stato): corretto. Gli inputs
  sono ricalcolati al commit di esecuzione `b4e461cf54e3b86c951722a4821901878a6d744c`
  per tutti i 50 percorsi dichiarati, compreso `test_rem0075_record_tools.py`; la
  traccia `execution_input_check` e' l'esito reale del comando su questo record.
- P2 (percorsi della home non redatti negli artefatti live): corretto. Gli otto
  artefatti che li contenevano sono redatti (prefisso della home sostituito con `~`,
  due occorrenze ciascuno, sedici in tutto); il nono non ne aveva. La sostituzione e'
  registrata in `provenance_index.redaction` e ogni artefatto e' ri-scansionato.
- P3 (provenienza e scansione degli artefatti assenti): corretto.
  `provenance_index.artefacts` riporta per ogni artefatto il digest originale (primo
  commit `7c310d2f`), il digest depositato, il comando e l'esito della scansione e la
  dichiarazione che la copia depositata e' redatta e non identica in byte.
- P4 (scansione delle celle `FAIL`, 22 righe senza test): corretto. L'attribuzione
  segue tutti i moduli che un test dichiara (percorsi `evidence_tools/<nome>.py`,
  costanti `<nome>.py` e nomi nudi delle parametrizzazioni): la scansione e' `PASS`
  con 0 errori, 135 righe, 810 celle.
- P5 (oracolo non nominato per riga): corretto. Ogni riga porta il campo `oracle`:
  75 righe nominano un test oracolo con il numero di casi raccolti e l'esito JUnit,
  60 dichiarano in una frase che nessun test oracolo le copre.
- P6 (traccia ruoli stantia): corretto. La scansione normalizza le chiavi di identita'
  (`process`/`agent`, `vendor`/`provider`) e i conteggi a zero: `PASS`.
- P7 (traccia dei digest stantia): corretto. La scansione dei digest e' rieseguita:
  76 controlli, `PASS`.
- P8 (`contract_sha256` di una versione precedente del dossier): corretto con
  l'impronta del dossier all'head di registrazione.
- P9 (affermazioni del dossier non aggiornate): corretto (indice a 48 file, tre
  `REVIEW`, P4/P5/P12/P14 chiusi).
- P10 (base dell'inventario dei percorsi): corretto: base al commit di esecuzione, e
  una nota per i due moduli di supporto sotto `reports/tests/`.
- P11 (celle N/A sulla riga `check_junit`): corretto: la riga dichiara `PASS` per
  tipi e numeri finiti, perche' i contatori JUnit si leggono come testo decimale.

Campagna qualificante sull'HEAD di esecuzione `b4e461cf54e3b86c951722a4821901878a6d744c`
(quattro corsie, orchestratore versionato `scripts/run_local_lane_campaign.py`):
`PASS`, 60189 casi, 0 failure, 0 errori, 0 skip; unione esatta dei JUnit delle
quattro corsie (1271 + 22174 + 20935 + 15809) senza casi mancanti, duplicati o in
piu'; 3026,617 s sotto il tetto di 5400 s; smontaggio delle quattro corsie `PASS`
senza residui; alimentazione da rete elettrica all'inizio
(`2026-12-18T12:34:01Z`) e alla fine (`2026-12-18T13:24:28Z`). Il risultato e'
depositato in `artefacts/campaign-result.json`.

Modello a due commit di `REM-0075-EVIDENCE-AND-PARITY (2026-12-18)` A1: il record
dichiara il commit di esecuzione `b4e461cf54e3b86c951722a4821901878a6d744c`, i suoi
inputs sono calcolati a quel commit e il controllo
`scripts/check_execution_commit_inputs.py --execution-commit b4e461cf...` da' `PASS`;
il record, il dossier e gli artefatti sono committati all'head di verifica successivo,
e il diff fra i due commit e' limitato ai percorsi di evidenza dell'unita'.

Sigilli, stato probatorio e claim invariati. E1=0, E2=0, Verified=0, runtime
NOT_ESTABLISHED, PoC e Production NO-GO.

## Riparazione secondo REM-0075-REDESIGN (2026-12-18) — procedura di deposito e scanner di classe

Implementatore di questa iterazione: OpenCode, modello `opencode-go/subq-savant-1.4-free`,
fornitore Subquadratic (`SUBQ-IMPLEMENTATORE`, 2026-12-16). Verifier previsto per il ciclo:
OpenCode con Kimi K3.1 Pro (Moonshot AI); il record del ciclo dichiara tutti gli implementatori
del task con modello e fornitore.

### Decisione applicata

`REM-0075-REDESIGN (2026-12-18)` ha adottato A1 per il quesito A e B1 per il quesito B.
Questo passo attua la parte A1 dei criteri 1-6 e la parte B1 del segnaposto stabile:
- `scripts/evidence_tools/deposit.py` e’ l’unica procedura versionata di deposito: legge la
  sorgente, la decodifica in UTF-8 rigoroso, la scansiona, redige, scrive il file depositato,
  la voce dell’indice e il registro delle sostituzioni, in JSON canonico e in modo atomico.
  Un secondo deposito degli stessi byte e’ idempotente; byte diversi per lo stesso percorso
  sono rifiutati.
- La voce dell’indice porta `repository_path`, `origin_path` scritto con `~` quando la
  sorgente sta nella home, `original_sha256`, `deposited_sha256`, `redacted`, i conteggi per
  classe e `scan` con lo strumento del repository, la sua impronta al commit di esecuzione,
  le classi e l’esito. `original_commit` non e’ previsto.
- Il registro ha una voce per file e classe, con le posizioni `line:<n>` e il conteggio, mai
  il valore. Un registro con una classe sconosciuta o una posizione malformata e’ rifiutato.
- Le classi coperte sono: prefisso della home, intestazioni di chiavi private, formati noti di
  token, assegnazioni a nomi sensibili, indirizzi di posta non `noreply`, indirizzi IPv4
  privati, nome della postazione e, per B1, identificativi SPIFFE di agente attestato.
  `--hostname` e `--home` sono iniettabili per le prove; i valori reali non sono scritti.
- Per B1 ogni valore SPIFFE distinto riceve un segnaposto stabile `SPIFFE-AGENT-<n>`, condiviso
  fra i file dello stesso indice: due campi uguali hanno lo stesso segnaposto, due diversi ne
  hanno di diversi. La mappa conserva soltanto lo SHA-256 del valore.
- `--originals <dir>` confronta gli originali conservati: file assente, impronta diversa o byte
  diversi sono un errore. Senza l’opzione l’uscita dichiara `NOT_EXECUTED`, mai `PASS`.
- Indirizzo di rete privata: si redigono le classi RFC 1918 e gli altri intervalli privati;
  loopback, 0.0.0.0 e indirizzi pubblici restano. Le e-mail `noreply` restano.

### Prove

- `reports/tests/test_rem0075_deposit.py`: 25 casi, con campioni sintetici costruiti per
  concatenazione, cosi’ che il file di test non contenga esso stesso i valori vietati.
  Coprono ogni classe con un controllo positivo e un caso negativo sul file reale, la
  stabilita’ del segnaposto fra file, il registro senza valori, l’idempotenza, `--originals`
  assente, uguale e alterato, la decodifica rigorosa, gli indici malformati e la forma
  canonica dell’indice.
- Esito: 25 passed. `ruff` 0.13.1 e `mypy` strict puliti sui due file.
- Deviazione dichiarata: i test e lo strumento sono stati scritti nella stessa iterazione, e
  non c’e’ quindi un RED registrato prima del codice. La prima esecuzione ha dato 1 failed e
  24 passed (`test_scan_bad_types`, che trattava il testo vuoto come errore: e’ input valido) e
  tre errori di tipi; corretti, poi 25 passed. Il verifier puo’ misurarne la copertura con i
  mutanti delle classi.

### Altri controlli

- `scripts/validate_ocor_development_plan.py --base-ref 018c04106c8b0094253072518ef7d9ed6a0d1126
  --authorized-extension`: PASS, 37 PASS e 2 NOT_EXECUTED, dopo l’ammissione dei due percorsi
  nuovi (`scripts/evidence_tools/deposit.py`, `reports/tests/test_rem0075_deposit.py`) e
  l’assestamento dei due file di piano. La base e’ il merge-base del branch con `origin/main`.
- L’indice di impronta di questo dossier riceve le due voci al commit `2268e609`.
- Nessun record sigillato cambia; nessun manifest e’ toccato; nessuna riqualifica: l’unita’
  non da’ credito ad alcun task. `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`,
  PoC e Production `NO-GO`.

### Prossima azione

Portare il modello dell’indice degli artefatti e `scan_digests` ai criteri 2, 3, 4, 5, 6 e 8
di A1: copertura esatta fra file depositati, voci e digest, scansione dei byte depositati, del
record e del dossier, rifiuto di `original_commit`, e prova positiva per ogni classe. Poi
ri-depositare gli artefatti con la procedura e rigenerare le impronte del record.

### Deposito esatto e scansione di classe (REM-0075-REDESIGN, A1 criteri 2-9)

Nell'iterazione successiva, sull'HEAD pubblicato del branch, la riparazione ha chiuso:
- `scan_digests` (`reports/tests/rem0075_record_tools.py`) ora esige copertura esatta in entrambe le direzioni fra i file in `artefacts/`, le voci di `provenance_index.artefacts` e le chiavi di `artifact_digests`; rifiuta voci duplicate, file senza voce, voci senza file, chiavi in più o in meno; ricalcola i digest depositati e legge i byte per cercare ogni classe di `DEPOSITI-REDATTI`; scansiona anche il record e il dossier; esegue un controllo positivo sintetico per ogni classe prima di dichiarare pulito un file; verifica l'impronta dello strumento al commit dichiarato in `provenance_index.deposit_commit`; con `--originals` confronta gli originali conservati, altrimenti dichiara `NOT_EXECUTED`.
- Il modello della voce dell'indice è quello chiuso della procedura di deposito: `repository_path`, `origin_path` con `~`, `original_sha256`, `deposited_sha256`, `redacted`, conteggi per classe e `scan` con strumento, impronta, classi ed esito. `original_commit` è rifiutato.
- `scripts/evidence_tools/deposit.py` accetta come indice anche il record dell'unità: scrive la voce, il registro delle sostituzioni, i segnaposto SPIFFE e la chiave di `artifact_digests`, preservando il resto del record.
- I dodici artefatti sono stati ri-depositati dalla procedura, dagli originali conservati fuori dal repository (`~/.ocor-codex/rem-0075/...`): nove log live, il risultato della campagna, il JUnit e il log della suite. `provenance_index.artefacts` ha dodici voci e `artifact_digests` dodici chiavi.
- Il produttore SPIRE non scrive più nella directory tracciata quando `OCOR_REM0075_ARTEFACTS` manca, e registra i comandi con percorsi relativi al repository: un test senza Docker lo prova e la matrice live, rieseguita, resta verde (11 casi live PASS).
- `raw_output_redactions` è rigenerato dal registro delle sostituzioni: file, classe, posizione e conteggio, mai il valore.

Prove: `reports/tests/test_rem0075_record_tools.py` e `reports/tests/test_rem0075_deposit.py` 118 passed; l'intera suite REM-0075 (`reports/tests/test_rem0075_*.py`, matrice live compresa) verde salvo il guard dell'indice delle impronte, che si rigenera all'HEAD finale.

Restano dal criterio 10 di A1: la generazione meccanica di `allowlist_precheck`, l'elenco completo delle revisioni con l'impronta di ogni esito (fatto: sei revisioni nel campo `preventive_review.reviews`) e l'allineamento del campo `pre_campaign_gate` all'HEAD del commit di esecuzione.

### Prossima azione

Rigenerare l'indice delle impronte all'HEAD finale, eseguire i passi rapidi dei workflow e la revisione preventiva, poi la campagna a quattro corsie.

## REM-0075, classificazione degli ingressi e del deposito dopo la revisione `492004f6`

Implementatore di questa iterazione: OpenCode con SubQ Savant 1.4 (Subquadratic);
`SUBQ-IMPLEMENTATORE (2026-12-16)`. Revisore preventivo della revisione
`OCOR-DEV-REM-0075-492004f66d98-pre`: OpenCode con
`opencode-go/deepseek-v4.1-flash#max` (DeepSeek). Esito: `BLOCKING_FINDINGS`,
otto finding bloccanti (P1–P8) e tre consultivi (P9–P11).

I finding bloccanti di classe di codice si chiudono qui con RED prima del codice e
GREEN dopo; quelli che riguardano il record si chiudono con la rigenerazione del
record all'HEAD finale, che richiede la campagna nuova.

### Correzioni di codice (P1–P4, P8)

- **P1, escapi JSON accanto a un identificativo SPIFFE.** La classe `spiffe_agent`
  escludeva gli spazi e le virgolette ma non la barra rovescia, quindi consumava gli
  escape JSON adiacenti (`\n`, `\"`) e corrompeva i file depositati; il digest del
  segnaposto includeva quei byte. Ora la classe esclude anche la barra rovescia: il
  valore si ferma prima dell'escape, il digest copre il solo identificativo e il
  testo depositato resta JSON valido. Un test nuovo deposita un JSON con un a capo
  scritto come escape dopo l'identificativo e verifica che il file depositato sia
  ancora leggibile e che il segnaposto abbia il digest del solo identificativo.
- **P2, classe delle credenziali.** Il nome sensibile copre ora ogni nome che
  contiene `KEY`, non solo `APIKEY`/`API_KEY`/`ACCESS_KEY`/`PRIVATE_KEY`, e il
  pattern riconosce anche le chiavi fra virgolette (`"API_KEY": "..."`), che sono la
  forma di tutti gli artefatti JSON. La sostituzione conserva la virgoletta di
  apertura e quella di chiusura del nome, così `PASSWORD="..."` resta con le
  virgolette bilanciate. Un controllo positivo sintetico per ciascuna forma.
- **P3, lettura dell'indice.** `_load_index` legge il JSON in modo rigoroso:
  rifiuta `NaN`/`Infinity`, i numeri che traboccano a infinito (per esempio `1e999`),
  i surrogati isolati e le chiavi duplicate. Valida ogni voce di `artefacts`
  (oggetto con `repository_path` e `deposited_sha256`), i valori di
  `artifact_digests` e impone che i segnaposto SPIFFE siano numerati da 1 senza
  salti. `scan` assegna il prossimo suffisso come massimo esistente più uno, così
  non sovrascrive mai un digest già presente. Sette parametrizzazioni negative per
  l'indice ostile e un caso di collisione del suffisso.
- **P4, cifre non ASCII.** I campi di forma fissata (`SPIFFE-AGENT-<n>`,
  `line:<n>`) ammettono solo le cifre ASCII `[0-9]`, in `deposit.py` e in
  `rem0075_record_tools.py`. Due casi negativi con la cifra arabo-indiana U+0661.
- **P8, impronta dello strumento al commit di esecuzione.** `scan_digests` verifica
  `scan.tool_sha256` contro il blob di `deposit.py` al commit `execution_commit`
  del record, non più al `deposit_commit` dell'indice. Un test lo dimostra
  cambiando `deposit_commit` e verificando che l'impronta si legga dal commit di
  esecuzione.

RED registrato all'HEAD `492004f6`: 13 failed (7 parametrizzazioni dell'indice
ostile, le due classi di testo, la lettura dei segnaposto, le cifre, l'impronta e
il test del deposito JSON), 120 deselezionati. GREEN: `test_rem0075_deposit.py` e
`test_rem0075_record_tools.py` 132 passed, con il solo `test_the_real_record_passes_the_deposit_scan`
ancora rosso perché il record corrente nomina un `execution_commit` anteriore
all'esistenza di `deposit.py`: si rigenera con la campagna nuova. Suite REM-0075
intera: 2068 passed, 1 failed (lo stesso). `ruff 0.13.1` e `mypy` strict puliti sui
file cambiati.

### P7, traccia del RED riprodotta

Il RED non era registrato nella storia, ma è riproducibile: all'HEAD `22c7474b`
(precedente a `2268e609`) `scripts/evidence_tools/deposit.py` non esiste, e il file
di test di `2268e609` eseguito su quell'albero dà `4 failed, 21 errors in 0.30s`.
Il test è quindi rosso senza lo strumento. Comando: worktree staccato a `22c7474b`,
copia di `reports/tests/test_rem0075_deposit.py` da `2268e609`, `pytest -q -p no:cacheprovider`.

### Restano (record)

- Indice dei depositi, `allowlist_precheck`, `pre_campaign_gate` e `role_coherence`
  si rigenerano all'HEAD finale insieme alla campagna nuova; due artefatti
  depositati (`live-spire-positive-once.json`, `live-spire-positive-wait.json`) non
  sono più JSON valido e si ri-depositano dagli originali conservati con lo
  strumento corretto, insieme alla mappa dei segnaposto, che risulta calcolata sui
  byte con escape.
- Prossima azione: gate pre-campagna all'HEAD finale, campagna a quattro corsie,
  rigenerazione del record e richiesta di verifica.

## Iterazione 109 (2026-12-18), esito: classi della revisione `492004f6` chiuse e campagna qualificante all'HEAD `43b95364`

Implementatore: OpenCode con SubQ Savant 1.4 (Subquadratic), `SUBQ-IMPLEMENTATORE (2026-12-16)`.
Revisore preventivo: OpenCode con DeepSeek V4.1 Flash (DeepSeek). Verifier: da assegnare dal loop.

La sezione precedente, «classificazione degli ingressi e del deposito dopo la revisione
`492004f6`», è provvisoria: vi si legge `2068 passed`; il numero finale, dopo due commit
successivi, è `2070 passed`. I due commit aggiungono che un testo già redatto si ri-scansiona
pulito (il segnaposto `[redacted-credential]` non è esso stesso una credenziale) e che un nome è
sensibile solo se contiene una parola di credenziale o `KEY` come componente separato da `_`
(cosi' `sort_keys` non è una credenziale). Il RED dei due casi è compreso nei 13 fallimenti
registrati; il GREEN finale è 2070 passed della suite REM-0075, con `ruff` e `mypy` strict puliti.

### Campagna

- All'HEAD `7d7f8f17` una campagna a quattro corsie è PASS (60189 casi, unione esatta, zero
  skip, 2987,54 s, smontaggio pulito, alimentazione da rete): è storica, perche' due commit
  successivi hanno cambiato file d'ingresso del record.
- All'HEAD `f2b94167` una campagna ha eseguito la suite intera con tutte e quattro le corsie
  PASS, ma l'harness l'ha rifiutata («candidate has tracked changes»): durante la corsa il record
  è stato modificato. La corsa è diagnostica e non qualifica.
- All'HEAD `43b95364` la campagna qualificante è PASS: quattro corsie, 60189 casi raccolti ed
  eseguiti, zero fallimenti, zero skip, unione esatta (nessun caso mancante, duplicato o in più),
  3020,848 s sul tetto di 5400, smontaggio PASS di tutte le corsie, nessun residuo sull'host,
  alimentazione da rete all'inizio e alla fine. Il risultato è depositato come
  `artefacts/campaign-result.json` (sha256 `0492b9bc...`).

### Record rigenerato

- Dodici artefatti ri-depositati all'HEAD `43b95364` dagli originali conservati in
  `~/.ocor-codex/rem-0075/iter109-originals` (i due file `live-spire-positive-*` non erano piu'
  JSON valido): sette segnaposto SPIFFE, diciotto voci di registro, nessun valore riprodotto.
- Indice delle impronte del dossier e `provenance_index.files` del record rigenerati insieme:
  50 file, il commit che ha toccato ciascun file e la sua impronta.
- `allowlist_precheck` rigenerato dall'`git diff --name-only 018c0410`: 68 percorsi esatti,
  una volta ciascuno, senza il prefisso dell'unita' ripetuto; validatore PASS (37 PASS,
  2 NOT_EXECUTED).
- `pre_campaign_gate` all'HEAD del codice: 12 PASS, 2 NOT_EXECUTED (invocazione di
  `validate_runtime_evidence.py` che in CI e' per manifest; aggregato dei guard che si ferma
  all'import su un caso gia' rosso su `origin/main`).
- Scansioni: ruoli PASS (9 confronti), celle PASS (139 righe, 834 celle: 441 PASS, 393 N/A,
  nessuna senza motivo), digest PASS (12 artefatti).
- `self_check.suite`: 2070 casi PASS all'HEAD `43b95364` (JUnit sha256 `7f88ceca...`, log
  sha256 `a9cdea2e...`).
- `execution_input_check`: 52 ingressi dichiarati e 12 artefatti, nessun finding, PASS.

### Difetti preesistenti osservati, fuori perimetro

- `reports/tests/test_schema_conformance.py` fallisce su `action-type-contract:1.0`
  («CANONICAL_COMMIT R1 senza Human Gate» accettato) sia su questo branch sia su `origin/main`.
- `reports/tests/test_classify_pull_request_ci_route.py::test_five_ignores_partition_live_stack_from_the_reports_collection`
  fallisce su questo branch (18 nodi live in piu' del modulo `test_rem0071_openbao_transit_initialization.py`)
  e passa su `origin/main`: divergenza del branch lungo, da risolvere con l'allineamento a `main`.
