# OCOR-DEV-REM-0066-WORKFLOW-PREPARATION

Stato: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex, modello `gpt-6.2-astra`, effort `ultra`, fornitore OpenAI.

## Quesito

Quale testo ammette il guard dei tre workflow quando la preparazione del classificatore fallisce ma il passo può ancora pubblicare la route? Il quesito è normativo perché riguarda la lettura del punto 4 di SCOMPOSIZIONE-REM-0066 (2026-12-08). Il risultato richiesto da CI-STATO-RAPIDA (2026-11-14), punti 2–4, è la CI completa. L'opzione 1 di OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK (2026-12-07) prescrive sia la pubblicazione esplicita di quel risultato sia i byte esatti del passo. Con due errori ordinari di preparazione, quei byte interrompono il passo prima della pubblicazione.

## Misure riproducibili

Base di A `c85ebaed9b34176fb373737463c1adc517168bfc`. Sul donatore fermo a `f8147f1ae584c7377d69c3f456d92be7167c9ac4` il corpo YAML del passo con `id: classify` è identico nei tre file. Lo SHA-256 del valore decodificato di `run`, compreso il LF finale, è `bce7942d9271ecc15c2651bd7ba10762222dc17156a6380031f67ab62a441e90`. Il testo adottato si legge anche alle righe 51–79 e 92 della richiesta OCOR-DEV-REM-0066-ROUTE-ANSWER-CHECK, commit `9775a5c553c2badd1c2e651f21a830580ce28cc4`.

Per ripetere la misura, leggere con Git i tre blob del donatore, estrarre da ciascuno il valore YAML di `jobs.classify-ci-route.steps` con `id: classify` e avviare quel `run` con Bash nella radice di un checkout che contiene il commit. Impostare base e testa allo SHA intero del donatore, locale C, PATH di sistema, una directory temporanea di prova e un file di output vuoto separato. Per ogni prova ricreare file e directory. In tutti e tre i workflow si osservano questi esiti.

| Preparazione | Destinazione finale | Exit | Byte pubblicati |
|---|---|---:|---|
| Directory di lavoro presente, diff vuoto | File scrivibile | 0 | `route=full` e LF, 11 byte |
| Directory di lavoro assente | File scrivibile | 1 | 0 |
| Directory chiamata `ci-route.env` al posto della risposta precedente | File scrivibile | 1 | 0 |
| Directory di lavoro presente, diff vuoto | Directory al posto del file di output | 1 | Nessun output scrivibile |

Con `set -euo pipefail`, la redirezione dell'estrazione del classificatore e la rimozione della risposta preesistente possono entrambe far terminare Bash. Una condizione a valle diversa da `state_only` protegge dalla scelta rapida, ma il produttore dell'output di Actions nel secondo e terzo caso non ha fornito la route prevista. Non si tratta di una misura CI. I dodici risultati locali ordinati per workflow e caso hanno digest JSON `1835886968cd533018a5773c6cd2b46713e76c1ab05ded09838f2fc6ff897042`.

## Ambito comune delle opzioni

La sola prescrizione da supersedere è il testo letterale «dopo» dell'opzione 1 del 7 dicembre e la sua riproduzione nel guard, per gestire l'errore di preparazione in A. Entrambe le opzioni conservano il risultato richiesto, il confronto byte per byte, l'origine del classificatore dal commit di base e la scrittura finale unica. Si applicano soltanto ai passi `Classify pull request CI route` in `.github/workflows/ocor-rccad.yml` e `.github/workflows/ocor-delivery-activation.yml` (righe 23–52 del donatore) e `.github/workflows/ocor-validation-closure.yml` (26–55). Il guard in `reports/tests/test_kind_teardown_observation.py` aggiorna il solo letterale `REM0066_CLASSIFY_JOB` e gli offset risultanti in `REM0066_OFFSETS`, rispetto alla baseline `82b71d0db410bcdb8124e8ec8a8235631ecfa1fa`. Gli altri frammenti, conteggi, posizioni normalizzate e protezioni dei job continuano a essere verificati. Il contratto iniziale di A registra la lettura adottata.

## Opzioni

1. **Portare la preparazione nella condizione di ammissione.** Inizializzare la route a `full` prima di ogni accesso ai dati. Usare le espansioni con default vuoto per i due SHA e la directory temporanea. Ammettere il tentativo rapido solo se i due SHA hanno esattamente le quaranta cifre esadecimali minuscole previste, il temporaneo è una directory disponibile, il blob della base esiste, la sua estrazione nel temporaneo riesce e la rimozione della precedente risposta riesce. Controllare queste operazioni come condizioni Bash in ordine, con cortocircuito. Solo allora eseguire il classificatore della base e confrontare con `cmp -s` il file fresco con la riga rapida completa di LF. Promuovere la variabile locale a `state_only` soltanto con stato zero del figlio e corrispondenza esatta. La stessa istruzione finale pubblica la variabile una volta per ogni esito. Se la scrittura finale fallisce, il passo esce non zero. Il consumatore ha un solo percorso di pubblicazione e conserva la causa della scelta completa nel comportamento verificabile di ciascuna condizione.

2. **Supervisionare la preparazione in un sottoprocesso del passo.** Inizializzare la route esterna a `full`. Un sottoprocesso Bash, senza accesso in scrittura all'output Actions tramite il suo ambiente, verifica presenza degli ingressi, SHA, blob, estrazione e rimozione nell'ordine dell'opzione 1. Ogni fallimento restituisce esplicitamente uno stato non zero senza affidarsi a errexit dentro una condizione. Il sottoprocesso dà zero soltanto se il classificatore di base esce zero e la risposta fresca coincide in tutti i byte. Il passo esterno traduce esclusivamente questo stato zero in `state_only` e pubblica la riga una volta. Si prova anche che l'errore di avvio o l'interruzione del sottoprocesso dà `full` quando il genitore può ancora scrivere. Questa soluzione completa introduce un passaggio di stato in più fra produttore e consumatore.

## Accettazione, costo e raccomandazione

In entrambe le opzioni il cambio segue il contratto di A e un RED sul corpo adottato in precedenza. In `reports/tests/test_classify_pull_request_ci_route.py` il prodotto workflow × esito della preparazione × disponibilità dell'output confronta exit e byte del passo realmente estratto dal YAML. Copre temporaneo disponibile, assente e non scrivibile, estrazione fallita, risposta precedente non rimovibile, file residuo, dati evento mancanti, classificatore assente o fallito, confronto indisponibile, risposta rapida esatta e risposta diversa. I guasti di preparazione con output disponibile devono produrre una sola riga completa e nessun riuso della risposta. Una destinazione finale indisponibile fa fallire il passo. Restano le 387 combinazioni risposta/stato, le prove sui due SHA, l'uguaglianza dei tre corpi, l'unica scrittura del passo e il confronto byte per byte col guard. Seguono revisione, campagna e prove PR sul qualificante come da SCOMPOSIZIONE-REM-0066 (2026-12-08).

Raccomando l'opzione 1. Tutte le condizioni di ammissione risultano leggibili nel passo che pubblica il risultato e ogni errore raggiunge la stessa scrittura finale. L'opzione 2 soddisfa lo stesso requisito e richiede prove aggiuntive per il confine del sottoprocesso. Stima di implementazione per ciascuna: una iterazione mirata oltre alla qualifica già prevista. L'ambito bloccato è il testo definitivo del passo e del guard prima del RED relativo. Inventario, riferimenti dei consumer, catalogo schema e preparazione delle altre parti del contratto possono procedere. Le risorse richieste sono quelle già disponibili nel repository e nella CI.

## Disposition del 2026-12-08

OCOR-DEV-REM-0066-WORKFLOW-PREPARATION (2026-12-08), decisa per conto del PO, modello gpt-6.2-astra, effort ultra. Adottata l’opzione 2 del testo pubblicato al commit `37389f610107a6fe323cdaf1f92126a330da45ad`. Il passo esterno pubblica la route una volta. Delega la preparazione e il confronto a un sottoprocesso Bash privo di `GITHUB_OUTPUT` nel proprio ambiente. La mancata partenza o l’interruzione del sottoprocesso danno `full` se il canale finale è disponibile. La scrittura finale fallita rende rosso il passo. Il contratto pre-RED di A registra il frammento e gli offset dei tre workflow.
