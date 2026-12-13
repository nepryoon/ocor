# OCOR-DEV-REM-0079-FGM-TRACEABILITY

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-13.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale campagna deve verificare FR-113, FR-115, FR-131 e NFR-075 dopo la
riqualifica di 0061? Le quattro righe sono P0 PoC. Nessun task G6 le
dichiara nel backlog. Il riallineamento dei soli legami FGM e delle
righe del CSV autorizzato da NORMATIVE-CONFORMANCE-PLAN §3 lascia
questi quattro P0 senza un produttore di evidenza accettabile.

## Prova e confine

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`. Il contratto
`reports/assurance/OCOR-DEV-REM-0079-RCCAD/README.md` del commit
`be3be6fca92efce8accf770c51360302b750fdfa` contiene la matrice e la
sonda completa. Per riprodurre la differenza su tutte le 285 righe,
dalla radice della base eseguire il blocco seguente.

~~~bash
python3 - <<'PY'
import csv, json
from pathlib import Path
plan = Path("docs/development_plan")
tasks = json.loads((plan / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
with (plan / "OCOR_TRACEABILITY_PLAN.csv").open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({r["requirement_id"] for r in rows}) == 285
for row in rows:
    r = row["requirement_id"]
    owners = [t["id"] for t in tasks if t["delivery_gate"] == "G6" and r in t["requirement_ids"]]
    if row["campaign_profile"] == "PoC" and not owners:
        print(r, row["verification_task"], row["method_kind"])
PY
~~~

Attese quattro righe assegnate a 0061, le prime tre AUTOMATED_TEST e
l'ultima NON_TEST_METHOD. Le fonti sono il CSV alle righe 132, 134, 150,
268 e il Register v1.1 approvato alle righe 261, 264, 298, 400.
NFR-075 richiede ispezione e benchmark ripetibile. L'uguaglianza del
manifest di un singolo test di retrieval non basta.

- `ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py` righe 94–145
  e 996–1011 confronta l'unione dei legami con le righe di 0061.
  La mappa attuale soddisfa l'uguaglianza. Solo due coppie coincidono
  con le dodici prescritte dalle righe 267–268 del Register per FGM-01–10.
- `scripts/validate_runtime_evidence.py` righe 199–224 e 304–361
  richiede l'appartenenza al task oltre al metodo e alle dichiarazioni
  delle singole funzioni. Il backlog di 0061 contiene solo BR-003,
  FR-118 e FR-119. Il controllo aggregato del CSV non risolve il vincolo.
- `reports/tests/test_ocor_dev_rem_0046.py` righe 188–218 e 271–303
  confronta 0060 e 0062–0067 con le proposte approvate e congela le
  righe di 0061 e FR-118 fino alla supersession. Lasciare un requisito
  nel CSV sotto un altro task che non lo dichiara viola anche il test.
  La parità col generatore è verificata da
  `reports/tests/test_backlog_generator_reality_parity.py`.

## Condizioni comuni alle opzioni

Nel change set di REM-0079, mantenere la copertura di tutte le righe.
Nel CSV assegnare FR-053 a 0060, che ha già il caso di riga 72, con test
e ispezione. Assegnare FR-118 e FR-119 a 0061, mantenendo entrambi
anche nei casi di 0062 del backlog. Spostare FR-135, NFR-025 e NFR-033
a 0067, G7, fuori dal profilo PoC e senza prova qualificante. Conservare
tutte le funzioni FGM, gli input, le asserzioni e i controlli accessori.
Vincolare CAMPAIGN alle dodici coppie e verificare sia le singole funzioni
positive e negative sia l'uguaglianza con le righe FGM del piano.
Autorizzare le dichiarazioni puntuali nei docstring delle funzioni,
senza credito generico a livello di modulo.

Allineare contestualmente solo le righe interessate del CSV, il backlog,
`scripts/build_ocor_development_plan.py` e gli artefatti derivati del
piano strettamente necessari alla parità. Nessuna esecuzione del
generatore da riga di comando. In `test_ocor_dev_rem_0046.py` rimuovere
l'eccezione temporanea per 0061 e FR-118, controllare il metodo di ogni
riga e ammettere 0061 tra le assegnazioni G6 solo per le righe decise.
Aggiungere un controllo esaustivo di appartenenza al task assegnato
per ogni requisito PoC, con negativi per omissione, assegnazione
estranea, duplicato, release errata, metodo mancante e scambio di due
legami FGM a unione invariata. Adeguare soltanto i riferimenti effettivi
dell'indice inverso, l'allowlist dei percorsi esatti e gli hash di piano
tramite il validatore. Nessun cambiamento del Register, di ADD, LLD,
dei record sigillati o del criterio di ammissione dell'evidenza.

## Opzioni

1. **Assegnare i quattro P0 alle campagne trasversali pertinenti.**
   FR-113, FR-115 e FR-131 a 0064, con casi di sicurezza su stack reale
   per elevazione tramite contenuto, scambio fuori dal kernel e perdita
   di marking su derivati. NFR-075 a 0065 con ispezione del manifest
   versionato e benchmark ripetibile del mission thread, incluse tutte
   le dimensioni e le metriche della riga 400. Aggiungere solo questi
   quattro requisiti a requirement_ids, requirement_cases e criteri dei
   due task, con riga del Register, release, metodo, backend, prove
   attese e criterio negativo. Adeguare i conteggi di metodo interessati.
   Nel test di riga 188 confrontare con l'unione esatta fra proposte
   storiche e queste quattro aggiunte esplicite, senza modificare le
   proposte storiche né rilassare il controllo sulle altre voci.
   Le nuove prove si eseguono nelle rispettive campagne, quando ammesse.
   Stima di tre iterazioni per il riallineamento oltre alla qualifica,
   con il costo delle prove trasversali nelle campagne di destinazione.

2. **Mantenere i quattro P0 su 0061 con prove distinte dai casi FGM.**
   Estendere requirement_ids, criteri e casi specifici di 0061 per
   questi soli quattro requisiti. Distinguere nel CSV i casi FGM dalle
   prove complementari con il campo qualifying_test. Verificare anche
   la partizione esatta e disgiunta delle due classi e la copertura
   complessiva delle righe di 0061. Aggiungere nel modulo di 0061
   test positivi e negativi di integrazione reale del kernel con C8,
   C6 e le proiezioni per i tre requisiti di sicurezza dell'opzione 1,
   oltre a ispezione e benchmark ripetibile di riga 400 sullo scenario
   completo, con log e artefatti separati di metodo. Le prove sono
   obbligatorie nella riqualifica stessa. Nessun cambio a 0064 e 0065
   o alle proposte storiche. Stima di sei iterazioni oltre alla qualifica
   per l'estensione delle fixture e le misure.

## Raccomandazione e impatto

Opzione 1. I tre controlli attraversano più componenti e la misura
di NFR-075 richiede anche compilazione, deploy e recovery. Le campagne
trasversali consentono di osservare questi percorsi e conservano
il perimetro di 0061 sulla memoria. La scelta blocca il riallineamento
atomico di REM-0079 e quindi il credito di 0061 per 0067.

Per entrambe le opzioni, RED prima del codice, confronto AST con le sole
differenze ammesse, inventario dei pin aggiornato, riqualifica di 0061
con supersession e riqualifiche di sola regressione per eventuali altre
teste effettivamente coinvolte. Parità del piano, gate di testa e deriva,
controllo dei metodi e dei log, ciclo completo e verifica indipendente.
Nessuno skip o indebolimento di gate. E1=0, E2=0, Verified=0, runtime
NOT_ESTABLISHED, PoC e Production NO-GO.

## Disposition del Product Owner

### OCOR-DEV-REM-0079-FGM-TRACEABILITY (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13. Cambia il backlog approvato per quattro requisiti, nei limiti dei punti che seguono.
- **Richiesta decisa.** `OCOR-DEV-REM-0079-FGM-TRACEABILITY`: branch `governed/decision-request-rem0079-fgm-traceability`, commit `d8334ce82231b1625add04d240876ba67112c2aa`, file `reports/development/decision_requests/OCOR-DEV-REM-0079-FGM-TRACEABILITY.md`, sha256 `4f22802efacf44c1668f7ec20aeee378ae4cc26eeec6d318335a202126fd213a`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta l'**opzione 1** (i quattro P0 alle campagne trasversali), con le condizioni comuni della richiesta come scritte nel file e con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`.
2. **Assegnazioni.** FR-113, FR-115 e FR-131 vanno a `OCOR-DEV-0064`, con casi di sicurezza su stack reale per elevazione tramite contenuto, scambio fuori dal kernel e perdita di marking sui derivati. NFR-075 va a `OCOR-DEV-0065`, con ispezione del manifest versionato e benchmark ripetibile del mission thread, con tutte le dimensioni e le metriche della riga del Register. Ogni requisito entra in `requirement_ids`, `requirement_cases` e criteri del task con riga del Register, release, metodo, backend, prove attese e criterio negativo. Le prove si eseguono nelle campagne di quei task, che non sono ancora partite: nessun task completato si riqualifica per queste aggiunte.
3. **Controllo esaustivo.** Ogni requisito PoC appartiene al task che lo verifica; il test delle proposte confronta con l'unione esatta fra proposte storiche e queste quattro aggiunte esplicite, senza cambiare le proposte storiche né rilassare il controllo sulle altre voci.
4. **Invariati.** Register, ADD, LLD, record sigillati, criterio di ammissione dell'evidenza; nessuna rigenerazione del piano da riga di comando.
5. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
