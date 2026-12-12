
# CI-CAMPAIGN-MEASURED-WEIGHTS

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: testo di Claude Opus 5.5 (Anthropic), preparato per il PO e pubblicato senza modifiche.

## Quesito

La partizione delle campagne di qualifica deve usare pesi misurati sui JUnit della CI, versionati con la loro provenienza, e rifiutare la campagna prima dei test quando il tempo previsto di una parte supera il margine sul limite di 2700 s?

## Misure

Supervisore `scripts/run_qualifying_campaign.py` al commit `62f59a8e4d6b0f12769368a2eb681a3783ab4d4f`, blob `41078d6862a56b02dfcefcddadec75f167f273d7`.

Pesi attuali:
- `DEFAULT_TEST_WEIGHT = 0.1` (riga 320);
- `MEASURED_WEIGHTS` (riga 327): 48 funzioni da almeno 3 s per caso, misurate sul candidato `df444af`.

Il limite per parte è `PART_LIMIT_SECONDS = 2700` (riga 38). `rebalance_required` (righe 660 e 922) segnala oltre 1800 s solo dopo l'esecuzione.

Il prodotto costoso di REM-0063 ha mediane da 0,602 a 1,057 s per caso contro il peso di 0,1. Due campagne consecutive sono finite contro il muro:
- parte 4 su `9c08cda6`;
- parti 6 e 7 su `62f59a8e`, in tutti e quattro i gruppi.

Le richieste sulle parti dal 3 dicembre sono otto. L'ultima, `OCOR-DEV-REM-0063-CI-COSTLY-GROUP-ISOLATION`, è decisa con l'opzione 1: undici parti e un vincolo di isolamento per quattro moduli.

Misura sui JUnit delle esecuzioni 48734191007, 48734191030 e 48734191120 (HEAD `62f59a8e`):
- 60.189 casi, 59.351 con tempo nel JUnit;
- partizione a sette parti riprodotta con digest `f6bd51ba4e24`, uguale a quella della CI.

| Parti | Parte più lunga prevista con i pesi attuali (s) | Con pesi misurati (s) |
| ---: | ---: | ---: |
| 7 | 3666 | 2394 |
| 8 | 3788 | 2064 |
| 9 | 2804 | 1704 |
| 10 | 2594 | 1490 |
| 11 | 1766 | 1386 |
| 12 | 1825 | 1386 |

Per singola parte il rapporto fra tempo osservato e previsto arriva a 1,39 (parte 5 di `rccad-methodology`: 2435 s contro 1756). Con undici parti e pesi attuali il caso peggiore è quindi circa 2450 s, con un margine di circa il 9%.

Due funzioni fuori dai quattro moduli sono sottopesate:
- `test_cycle10_generated_relative_root_behaviour_classes`, circa 830 s per gruppo;
- `test_cycle10_generated_cartesian_standalone_oracle`, circa 360 s per gruppo.

Limite: l'ordine della raccolta è ricostruito e il digest a undici parti non coincide con quello della richiesta precedente. Dentro una parte l'ordine non cambia i tempi.

## Opzioni

1. **Pesi misurati versionati e controllo prima dei test.**
   - **Generatore deterministico** (`scripts/generate_campaign_weights.py`). Ingresso: i JUnit uniti dei quattro gruppi dell'ultima campagna con aggregazione `PASS`; alla prima adozione, la campagna a undici parti di REM-0063. Scrive `scripts/campaign_test_weights.json` con:
     - per ogni funzione: media dei secondi per caso, numero di casi, massimo;
     - provenienza: HEAD, identificativi delle esecuzioni, sha256 di ogni JUnit, versione del generatore;
     - il peso dei casi non misurati.
   - **Calibrazione delle funzioni nuove.** Il generatore accetta anche il JUnit del gate locale dell'unità, per le sole funzioni assenti dalla CI, scalato con la mediana del rapporto fra CI e locale sulle funzioni comuni.
   - **Supervisore.**
     - Il file sostituisce `MEASURED_WEIGHTS`.
     - Peso di una funzione misurata: il massimo fra la media e 0,1.
     - Peso di una funzione non misurata: quello dichiarato nel file, proposta 1,0 s per caso, cioè il costo più alto osservato.
     - Helm conserva il caso peggiore di 1200 s come minimo.
     - File assente, malformato, con valori negativi o non finiti, o senza provenienza: errore della campagna.
     - `partition.json` e il riepilogo dell'aggregazione portano lo sha256 del file.
   - **Controllo prima dei test**, nella parte stessa, subito dopo il calcolo della partizione e prima di pytest:
     - se la parte più lunga prevista per 1,4 supera 0,9 × 2700 = 2430 s, la campagna fallisce in pochi secondi;
     - il messaggio dà il previsto, il minimo numero di parti che passa e la quota di casi non misurati.

     Il fattore 1,4 copre lo scarto per parte osservato (1,39). Il 10% copre raccolta e copertura, che non stanno nei tempi dei casi.

     La stessa verifica gira nel gate locale.
   - **Riepilogo dell'aggregazione.** Registra previsto e osservato per parte. Segnala `weights_refresh_required` se il rapporto di una parte supera 1,4 o se i casi non misurati superano il 5% della raccolta. È un segnale; niente si aggiorna da solo.
   - **Numero di parti:** resta undici; i workflow non cambiano. Con pesi misurati la parte più lunga prevista a undici parti è quella di Helm, 1386 s; per 1,4 fa circa 1940 s.
   - **Test RED prima del codice.** Riproducono, con i pesi attuali, la parte prevista oltre 2430 s sulla raccolta di `62f59a8e`. Si generano dal prodotto della matrice:
     - punti d'ingresso: generatore, partizione nella parte, controllo preventivo, aggregazione;
     - classi di ingresso: file valido, assente, malformato, valori non finiti, provenienza mancante, funzione non misurata, misura sotto 0,1, Helm, nuovo modulo parametrico, previsto oltre soglia;
     - esiti: `PASS` con partizione e sha256 registrati, oppure errore fail-closed con il messaggio prescritto.
   - **Esempio positivo.** Dai JUnit della campagna a undici parti il generatore scrive il file. Ogni parte calcola la stessa partizione e la verifica passa. L'aggregazione ricalcola la stessa partizione sullo stesso HEAD, trova l'unione esatta e registra previsto e osservato.
   - **Esempio negativo.** Un'unità aggiunge un modulo parametrico di 1152 casi assente dal file. Il peso è 1,0 s per caso. Se la parte che lo riceve supera 2430 s previsti per 1,4, tutte le parti falliscono prima di pytest e indicano il numero minimo di parti; la campagna non arriva al muro.
   - **Oracolo:** le funzioni pure del supervisore sulla raccolta dell'HEAD e sul file; per i tempi, i JUnit della CI.
   - **Invariati:** selezione, unione esatta, `PART_LIMIT_SECONDS`, `PART_REBALANCE_SECONDS`, vincolo di isolamento dell'opzione 1 di `CI-COSTLY-GROUP-ISOLATION`, check richiesti.
   - **Prima del codice:** inventario dei pin del supervisore e del nuovo file come ingresso delle campagne. Ci si ferma se emerge una riqualifica fuori perimetro.
   - **Stima:** quattro iterazioni fino alla richiesta di verifica.
2. **Estendere il dizionario esistente.**
   - Si abbassa a 0,3 s per caso la soglia di inclusione in `MEASURED_WEIGHTS`, con valori dai JUnit di `62f59a8e`.
   - Nessun controllo prima dei test; numero di parti dalla simulazione.
   - Due o tre iterazioni.
   - Il peso dei casi nuovi resta 0,1. Il prossimo prodotto costoso si vede solo al muro, dopo 45 minuti.
3. **Nessun cambiamento al supervisore.** Per ogni nuovo modulo costoso, un vincolo di isolamento come nell'opzione 1 di `CI-COSTLY-GROUP-ISOLATION`, con la sua richiesta e una nuova campagna. È la pratica di oggi, con otto richieste dal 3 dicembre.

## Raccomandazione

Opzione 1.

Pesi presi dalla misura e un controllo fail-closed prima dei test trasformano un timeout di 45 minuti in un rifiuto di pochi secondi con l'indicazione del rimedio. Non cambiano né la selezione né i limiti.

Base nella letteratura con revisione paritaria:
- timeout ricavati da media e varianza dei tempi misurati riducono dell'80% i fallimenti per timeout rispetto ai valori scelti a mano (doi:10.1145/3639477.3639741);
- nei timeout della CI la storia delle build spiega circa il 70% del modello predittivo, e i timeout si ripetono a grappolo (doi:10.1109/TSE.2024.3387840);
- il numero di macchine conviene sceglierlo dai dati storici (doi:10.1145/3611643.3616255);
- le risorse del runner cambiano l'esito di quasi metà dei test instabili studiati (doi:10.1109/TSE.2024.3462251), per cui serve un margine;
- la previsione dei tempi dal solo codice non si trasferisce fra progetti (doi:10.1007/978-3-031-21388-5_32).

Nessuno di questi studi valuta la partizione di una suite in parti con un limite per parte. Il meccanismo specifico è un giudizio ingegneristico, messo alla prova dall'esperimento qui sotto.

L'opzione 2 lascia il difetto per i casi nuovi. L'opzione 3 lo paga con una richiesta e una campagna per ogni occorrenza.

## Impatto

Produttori:
- il supervisore e il nuovo generatore;
- le unità che aggiungono test costosi, che forniscono il JUnit del gate locale per calibrarli.

Consumatori:
- i quattro workflow, che restano a undici parti;
- l'aggregatore;
- i record che fissano il supervisore.

Il nuovo file diventa un ingresso delle campagne. Il suo aggiornamento segue la stessa regola di una modifica al supervisore e la regola sulla testa corrente che `OCOR-DEV-REM-0070` deve stabilire.

Ordine: dopo l'integrazione di `OCOR-DEV-REM-0063`. Non blocca `OCOR-DEV-REM-0070`.

Esperimento: nelle tre campagne successive, zero timeout di parte e zero richieste sulle parti. Inoltre il rapporto fra osservato e previsto per ogni parte, per confermare o rivedere il fattore 1,4 con una nuova decisione.

Livello: introduce una nuova soglia fail-closed nel supervisore delle campagne di qualifica. Se serva un nuovo DEC lo stabilisce il decisore.

`E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`, senza cambiamenti.


## Disposition del Product Owner — 2026-12-12

`CI-CAMPAIGN-MEASURED-WEIGHTS (2026-12-12)` adotta l'opzione 1 nel testo pubblicato a `33fda16c47a4d8a7fb3578e172181e9945b05f99`, SHA-256 `618631dcc8a9058a15360bb4db6ecc22198fda8a5fc45028b7480c8ec1ef3cd3`. Decisa per conto del PO, modello `claude-opus-5-5`, effort `max`.

L'attuazione è un'unità successiva a `OCOR-DEV-REM-0070`. La richiesta non blocca altri task.
