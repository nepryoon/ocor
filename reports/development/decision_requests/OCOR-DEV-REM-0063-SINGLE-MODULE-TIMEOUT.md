# OCOR-DEV-REM-0063-SINGLE-MODULE-TIMEOUT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI, modello ed effort non esposti alla sessione, OpenAI.

## Contesto

La campagna nuova della PR #722 all'HEAD `9c08cda6df48850fba88d7117660cf4e63c8a514` ha raggiunto il tetto di 2700 s nella parte 4 su 7 in tutti e quattro i job. I quattro artifact hanno lo stesso `partition.json`, SHA-256 `a4e02e2e3f2067b4ae5298dd5d8e2ee85f03985f270a8d979f2742e8c17ecc81`. Il `campaign_result.json` comune, SHA-256 `d469b6a502a0557d3c1ab74b9674504cdb44e8cd37cfb029fb3ab5c14709075d`, riporta `45-minute campaign limit reached`, `FAIL` e `po_decision_required: true`.

| Run e job | Casi nel JUnit su 17.597 | Durata JUnit (s) | SHA-256 JUnit |
|---|---:|---:|---|
| `48703743879/149709653968`, RCCAD | 11.184 | 2700,140 | `0fc5d55e408715b038154156c4b115447a0ebd1eb36e1a37731a18156b54bf75` |
| `48703743784/149709693292`, delivery | 11.807 | 2703,361 | `957ee18a01cf3c2897924d7be367126051ac81673b576ab1abb0c8f82d9b2aa6` |
| `48703743783/149709704431`, closure | 13.977 | 2704,281 | `2dd81dc1d0e24d2bac357b0aab12f9e3707a1a5137c667b01ef6d3474f706d08` |
| `48703743783/149709705171`, candidato 0049 | 14.352 | 2701,671 | `ab4ebf7f41e1bd23464e5a7521d16e55110643e4fa06f5b467c21cc145658718` |

I JUnit sono parziali, con zero fallimenti, errori e skip fra i casi registrati. I run restano FAIL. La parte è una sola unità di `partition_units`, `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_3.py`, dal peso stimato di 1759,7 s. Aumentare il numero di parti non divide il modulo. Nella stessa parte `test_cycle10_generated_two_level_exact_closure` ha consumato da sola 2152,7 s per 1.968 casi nel job RCCAD e 2376,1 s per tutti i 4.608 casi nel job closure, sommando gli attributi JUnit `time` delle righe con quel nome di funzione. Il prodotto più numeroso, `test_cycle10_two_level_resource_product_output_schema`, ha eseguito tutti i suoi 9.216 casi in 339,2 s nel job RCCAD e 151,5 s in closure. La stima uniforme di 0,1 s per caso non riflette questa differenza.

Il punto 4 di `REM-0063-AMMISSIONE-PARTI (2026-12-10)` ammette una parte sopra 1200 s se contiene una sola unità. Il punto 7 impone una fermata con richiesta per le parti giunte al tetto con JUnit completo e pulito. Qui il JUnit è incompleto in tutte le corsie. L'opzione A1 di `OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2 (2026-12-03)` autorizza a dividere una funzione oltre 18.000 nodi, mentre questa ne ha 4.608. I nuovi moduli e i loro riferimenti sono oltre i quattro percorsi nominati al punto 2 della decisione di ammissione. Il ritardo non è un'asserzione di prodotto e i dati non dimostrano una causa infrastrutturale ammessa a rerun. Il fallimento distinto della parte 6 è trattato nella PR #946.

La collezione locale sull'HEAD esatto raccoglie 60.165 casi e riproduce gli SHA-256 CI di collezione `685e51056395517c40252a0ccd25a79fd78b2f492496cb5ef504f98273976318` e partizione `ce9b1673ba1d686581f3f9d004f752b5e37e1c85754034ecd61704b5489cbd8e`. Un calcolo sui node ID, che sostituisce solo il nome del modulo in memoria secondo i due criteri e richiama `partition`, restituisce sette parti per entrambe le opzioni e un massimo stimato di 1.160,9 s per le parti con più unità. Conserva 60.165 identità una volta applicata la mappa inversa. SHA-256 del calcolo `2619952cf7e80014aa4e78a43ce651cb203ff33c7c26297d6b7f7fb0b618c40c`. È una misura di collezione e non contiene tempi di esecuzione.

## Quesito

Quale suddivisione si autorizza per i 4.608 casi costosi, e quali percorsi si ammettono per qualificare una nuova campagna di REM-0063 senza alzare il tetto? In entrambe le opzioni si chiede una deroga limitata alle frasi di A1 sulla divisione di funzioni sotto 18.000 nodi e al perimetro del punto 2 di `REM-0063-AMMISSIONE-PARTI (2026-12-10)`.

## Opzioni

1. **Separare il prodotto costoso per campo e isolare il prodotto da 9.216 casi.** Sul ramo della PR #722, spostare da `test_ocor_dev_rem_0063_part_3.py` le 2.304 righe per `inputSchema` in `test_ocor_dev_rem_0063_part_4.py` e le 2.304 per `outputSchema` in `test_ocor_dev_rem_0063_part_5.py`. Spostare intera la funzione da 9.216 casi in `test_ocor_dev_rem_0063_part_6.py`. Le altre funzioni restano nel modulo esistente. Ammettere solo i tre percorsi nuovi nell'allowlist del piano e nelle voci di tracciabilità inversa, con gli stessi legami del modulo d'origine. Consentire i due file di piano rigenerati e, solo se la collezione lo richiede, i quattro numeri di parti nei tre workflow e nelle corrispondenti posizioni esatte già autorizzate dei due guard. Inventario dei pin prima dell'atto, fermata per ingressi sigillati che richiedono riqualifiche oltre il perimetro. Prova RED della concentrazione su una sola parte, confronto normalizzato di ogni tupla e del corpo e delle asserzioni di ogni funzione, nuovi moduli eseguibili singolarmente, unione esatta senza duplicati. Nuova CI sull'HEAD finale dopo gate e revisione preventiva, con i giudizi già vigenti per le parti raggiunte dal tetto. Verifica e sigillo ordinari. Stima: tre iterazioni con la qualifica.
2. **Dividere il prodotto costoso in quattro gruppi di 1.152 casi.** Applicare i medesimi confini dell'opzione 1, ammettendo anche `test_ocor_dev_rem_0063_part_7.py` e `test_ocor_dev_rem_0063_part_8.py` nella sola allowlist di piano e tracciabilità inversa. Nei due gruppi di campo usare la parità dell'indice nella sequenza deterministica delle tuple già prodotta dal generatore, prima di ogni filtro, con una prova che i due sottoinsiemi per campo siano disgiunti, esauriscano le 2.304 righe e mantengano le stesse asserzioni. Conservare il prodotto da 9.216 casi nel modulo proprio dell'opzione 1 e gli altri casi nel modulo esistente. Eseguire i medesimi controlli di collezione e campagna, verificando che la partizione scelta dal supervisore distribuisca i gruppi costosi. Stima: quattro iterazioni con le prove aggiuntive per i due gruppi ulteriori.

## Raccomandazione

Opzione 2. Nei quattro job un gruppo con la funzione costosa ha esaurito fra 2.152,7 e 2.376,1 s prima del resto. I due job interrotti dentro la funzione hanno eseguito 1.968 e 2.591 dei 4.608 casi. Gruppi da 1.152 riducono la concentrazione per singola unità e offrono più margine se i runner mantengono le durate osservate. La misura di collezione e la nuova campagna decidono se la partizione soddisfa i limiti.

## Impatto

La PR #722 resta FAIL all'HEAD osservato. Nessun rerun su quell'HEAD. REM-0063 e il lavoro che ne dipende, incluso REM-0070, restano in attesa. REM-0067 conserva il proprio checkpoint. Nessuna opzione cambia casi, asserzioni, limiti 2700 e 1800 s, criterio dei 1200 s, pesi, partizionatore, timeout, aggregazione, regole sui rerun, contratti, `inputs/`, risorse o claim. I due blocchi della PR sono risolvibili separatamente. La nuova campagna si avvia dopo la correzione di entrambi.

## Disposition del 2026-12-11

Il PO adotta l'opzione 2 di `OCOR-DEV-REM-0063-SINGLE-MODULE-TIMEOUT (2026-12-11)` sul testo pubblicato al commit `43abe65ecfab94d9d2ed83591c5ec97165ba8435`, SHA-256 `a956b1344d8d0f6325cc78165d3620451239da6795d43e1130de2d0133c8e766`. Decisione presa per conto del PO da Claude Opus 5.5, effort `max`. Il prodotto costoso si divide in quattro gruppi da 1.152 casi, con verifica dell'unione esatta. La nuova campagna di PR #722 segue entrambe le correzioni autorizzate.
