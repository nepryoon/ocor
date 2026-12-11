# OCOR-DEV-REM-0070-CURRENT-HEAD-SELECTION

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI, modello ed effort non esposti dal runtime, OpenAI.

## Quesito

Quale contratto deve far scegliere la stessa testa corrente al gate strutturale e al gate di deriva, quali controlli comuni del prototipo conservare e quali lasciare a un change set separato?

## Analisi

Riferimento `2891ebb85308176693986e6c391bc816a0b1d6d8` di `origin/main`. Le integrazioni di REM-0060, REM-0063 e dell'unità A di REM-0066 sono antenate di questo commit. `RUOLI-REM-0070 (2026-12-10)` soddisfa la condizione sui ruoli. L'analisi attua il primo passo di `SCOMPOSIZIONE-REM-0066 (2026-12-08)`, punto 10. Gli unici sorgenti del branch archiviato consultati sono i due gate, a `f8147f1ae584c7377d69c3f456d92be7167c9ac4`.

- Il contratto integrato di REM-0068, `reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md:20–71`, assegna la scelta a una funzione pura su un grafo esplicito, con riconciliazioni e identità canoniche. Le proiezioni strutturali E1 (intero albero), E2 (record in un commit) ed E3 (ammissione di un manifest) hanno differenti ingressi e compiti. E3 non sceglie una testa. `scripts/validate_current_evidence_head.py:2048–2173,2857–2879` contiene la decisione e l'ingresso puro. `OCOR-DEV-REM-0068-CURRENT-HEAD-READING (2026-11-24)` ha richiesto la parità con la selezione di deriva sulla base della migrazione e ha lasciato lo script di deriva invariato in REM-0068.
- Il gate di deriva di `main` (`scripts/validate_evidence_input_drift.py:32–78,118–176`) scopre le evidenze sul filesystem, confronta `supersedes` con `record_id`, `commit` o percorso e, fra più candidati, ordina per `created_at`. Riapre il record selezionato per i conteggi e per gli hash. La parità sulla base di migrazione non dimostra l'equivalenza delle due regole. In particolare, la data è un metadato e non certifica un arco di supersession.
- Il prototipo archiviato aggiunge un elenco di teste iniziali a `scripts/validate_evidence_input_drift.py:43–128` e segue l'unico successore con data maggiore (`:354–400`). A `f8147f1a`, `scripts/validate_current_evidence_head.py:2186,2259–2285,2443–2544` legge una disposizione dal solo record REM-0066 e, per la testa disposta, carica ed esegue il modulo di deriva presentato dall'albero su una copia temporanea dei record. Una risposta coerente per quelle sole teste non impone una stessa funzione sui grafi ordinari. Il risultato dipende da codice eseguibile e da un registro di un ciclo archiviato. `REM-0066-APPARATO-CHIUSO (2026-12-08)`, punti 1–3, esclude il recupero di quel registro e dell'apparato per REM-0070.
- Il prototipo contiene controlli separabili dal meccanismo di scelta. L'inventario accoppia record ed errori di lettura e di enumerazione in un'unica acquisizione (`scripts/validate_evidence_input_drift.py:196–292` a `f8147f1a`). L'ingresso JSON distingue tipi, coppie duplicate, numeri non finiti ed errori di lettura (`:136–193,295–326,558–571`). Il confronto degli input segnala errori di forma, assenza e I/O (`:407–453`). Sull'altro gate restano pertinenti risposta Git completa, NUL terminale delle liste non vuote e gestione tipizzata dei timeout di lettura (`scripts/validate_current_evidence_head.py`, classe `Store`, a `f8147f1a`). Questi controlli sono candidati a essere condivisi o a restare negli adattatori che acquisiscono i dati, con parità degli esiti sigillati dimostrata. Lo scanner di percorsi nei nuovi JSON di assurance (`scripts/validate_evidence_input_drift.py:456–547` a `f8147f1a`) riguarda la conservazione B2, non la scelta della testa. Il suo confronto con `origin/main` e l'esenzione dal nome del file introducono un'altra autorità da decidere per un'eventuale unità separata.

## Misura riproducibile

Sul commit di riferimento, `python scripts/validate_current_evidence_head.py --root .` e `python scripts/validate_evidence_input_drift.py --root .` risultano `PASS`. Il secondo conta 75 task e 730 ingressi. Il seguente confronto usa gli ingressi pubblici dei due moduli e la riconciliazione già presente solo per tradurre l'identità storica del record selezionato:

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from scripts import validate_current_evidence_head as canonical
from scripts import validate_evidence_input_drift as legacy
root = Path.cwd()
status, findings, heads = canonical.evaluate(canonical.Store(root, None), 'E1', None, None)
paths_by_task = legacy.discover_records(root / 'reports/evidence')
compared = []
for task, wanted in sorted(heads.items()):
    path = legacy.select_most_recent(paths_by_task[task])
    body = json.loads(path.read_bytes())
    relative = path.relative_to(root).as_posix()
    name = body.get('record_id')
    if not name:
        recon = root / 'reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation' / f'{task}.json'
        name = json.loads(recon.read_bytes())['reconciles'].get(relative)
    compared.append((task, name, wanted))
assert status == 'PASS' and not findings and len(compared) == 75
with TemporaryDirectory() as work:
    task = 'OCOR-DEV-9999'
    left = 'reports/evidence/G0/left.json'
    right = 'reports/evidence/G0/right.json'
    records = {left: {'task_id': task, 'record_id': 'left', 'created_at': '2026-01-01'},
               right: {'task_id': task, 'record_id': 'right', 'created_at': '2026-01-02'}}
    for rel, data in records.items():
        target = Path(work) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data), encoding='utf-8')
    graph = {'completed': [task], 'records': [{'path': rel, 'raw': json.dumps(data).encode()} for rel, data in records.items()]}
    result = canonical.select_graph(graph)['entries']['E2'][right]
    chosen = legacy.select_most_recent([Path(work) / rel for rel in records]).name
    assert chosen == 'right.json' and result['status'] == 'FAIL'
    assert 'MULTIPLE_HEADS' in {row['code'] for row in result['findings']}
    print(json.dumps({'actual_completed': len(compared), 'actual_differences': [row for row in compared if row[1] != row[2]], 'synthetic_two_independent_heads': {'drift_selector': chosen, 'canonical_selector': result}}, indent=2, sort_keys=True))
```

Eseguito dalla radice con Python 3.12.11, uscita 0, stdout SHA-256 `c12c9961d42c1cdda84123eb5ac952e787f93269d7f9ede4bdeeffa864b15a98`. Zero divergenze sui 75 task del repository. Nel grafo sintetico con due teste indipendenti il selettore di deriva sceglie `right.json`, mentre E2 del gate strutturale emette `MULTIPLE_HEADS` senza testa. I file temporanei sono due record dimostrativi, senza dati o codice del prototipo eseguito.

## Opzioni

1. **Adottare la decisione pura di REM-0068 in entrambi i gate.** Estrarre dai confini già approvati di `scripts/validate_current_evidence_head.py` l'API interna che, per task, consegna insieme identità canonica, percorso, byte già acquisiti o finding. Farla consumare anche a `scripts/validate_evidence_input_drift.py`, che applica il solo controllo degli hash degli ingressi sul record consegnato. Il CLI di deriva preso isolatamente deve fallire se la selezione non è valida, anche se il predecessore passerebbe gli hash. I due comandi conservano gli schemi d'uscita e le proiezioni E1/E2/E3. Nessun programma dal grafo, copia temporanea, mappa di teste fissata nel sorgente, criterio per data o ricaduta dopo un errore. Mantiene `discover_records` come inventario storico. Gli usi documentati di `select_most_recent` come misura storica restano individuabili e separati dall'esecuzione dei gate. L'opzione sostituisce esplicitamente, per la nuova esecuzione del gate di deriva, la prescrizione di byte identici di `OCOR-DEV-REM-0068-CURRENT-HEAD-READING (2026-11-24)` e la nota «Later units» del contratto integrato. La selezione resta quella di REM-0068. Integra i controlli comuni di acquisizione, tipi e I/O elencati sopra previa prova sui record reali; l'assenza di prove su un nuovo controllo richiede una disposition esplicita, senza allentare un gate vigente. Lo scanner assurance resta fuori e non vede cambiare gli obblighi B2. File di comportamento ammessi: i due gate e i loro test; percorsi ordinari di contratto ed evidenza con inventario dei pin e riqualifiche sui soli ingressi effettivi. RED e GREEN per matrice e oracolo, verifica indipendente e CI esatta. Stima: quattro iterazioni.
2. **Migrare con un confronto di transizione e rimuovere il doppio selettore prima del merge.** Stesso contratto finale, stesse salvaguardie e stessa supersessione dell'opzione 1, con un adattatore di confronto nel solo test. Sul primo commit RED l'adattatore calcola su dati espliciti le scelte storiche per il corpus reale e le confronta con il risultato puro, includendo i casi controfattuali di fork, successori fuori ordine di data e alias storici. Usa la versione integrata del selettore storico come baseline per il confronto reale e un oracolo standard-library per i grafi generati. Nessuna esecuzione o importazione di codice dall'albero in esame. Una divergenza reale ferma la migrazione prima del cambio di autorità e si registra con task e percorso. I test di migrazione restano rieseguibili sulla revisione di base, mentre dopo GREEN entrambi i gate chiamano lo stesso percorso di selezione. File ammessi come nell'opzione 1. La prova in due fasi aggiunge un checkpoint verificato e nessuna modalità di fallback in CI. Stima: cinque iterazioni.

## Contratto di accettazione per entrambe le opzioni

| Ingresso | Classe | Esito |
| --- | --- | --- |
| Gate strutturale E1 e gate di deriva | Record unico, catena lineare, permutazioni di nomi e voci, identità storica esplicita | Stessi task, identità e percorsi delle teste, hash verificati dalla deriva, E1 ammette i manifest |
| Gate strutturale E1 e gate di deriva | Forcella, teste disgiunte, autoarco, ciclo, identità doppia, riferimento assente o riconciliazione incoerente | Finding tipizzato, nessuna testa alternativa per il task e nessun PASS della deriva |
| Gate strutturale E1 e gate di deriva | Stato, directory, JSON o file illeggibile; dati non conformi al contratto; acquisizione fallita | Finding, causa osservabile, acquisto dei dati una sola volta e nessun passaggio implicito a un'altra fonte |
| Gate strutturale E1 e gate di deriva | Testa selezionata integra; un input manca, cambia o è illeggibile | Stessa testa strutturale, deriva `FAIL` sul preciso input. Gli hash del predecessore non influenzano il risultato |
| E2 su blob Git, E3 su un manifest | Nome, selezione o ammissione validi e invalidi | E2 legge il commit richiesto e conferma solo la testa di quel task. E3 resta limitato all'ammissione del manifest e non legge lo stato o altri gate |
| Tutti gli ingressi pertinenti | Stessi dati acquisiti, permutazioni, forma di archivio diversa, errori I/O iniettati negli adattatori | Stesso esito di selezione dove si seleziona, nessuna nuova eccezione non tipizzata, nessuna esecuzione di codice dall'albero analizzato |

Esempio positivo. Il produttore aggiunge un record con `record_id` `r2` e `supersedes` `r1`, elenca il nuovo record e deposita un input con il digest dichiarato. Il gate strutturale nomina `r2`; il gate di deriva verifica solo gli ingressi di `r2` e passa. Esempio negativo. Un secondo record elencato `r3` supera anch'esso `r1`: entrambi i gate rifiutano con la classe della forcella, anche se `r3` ha data maggiore e tutti gli hash di `r2` e `r3` coincidono. Oracolo: modello astratto del grafo con libreria standard, indipendente dal codice di produzione, su classi complete, coppie e permutazioni con seme fisso. Per i backend di acquisizione si confrontano gli stessi blob Git e gli stessi file acquisiti. Una sonda di mutazione prova ogni nuovo controllo applicabile.

## Raccomandazione

Opzione 1. Fornisce una sola autorità con l'identità già approvata, distingue selezione e controllo dei contenuti e chiude le divergenze anche sui grafi non rappresentati dal repository. La misura all'head dà già una parità di base completa. L'opzione 2 aggiunge una tappa utile se emergono riconciliazioni reali da riesaminare; l'autorità finale resta identica.

## Impatto

Questa richiesta riguarda l'unità REM-0070. Il lettore storico `ocor-runtime/tools/evidence_manifest.py` resta nel quesito già aperto `OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION`. La decisione su quel lettore resta necessaria per il suo lavoro: l'API interna proposta qui può servirlo se la sua decisione lo autorizza. Nessun codice di REM-0070 parte prima della decisione. Nessuna modifica a workflow, soglie, record sigillati o `inputs/`. Claim invariati.

## Disposition del Product Owner

`OCOR-DEV-REM-0070-CURRENT-HEAD-SELECTION (2026-12-11)`, opzione 1. Decisione normativa del PO presa di persona.

I due gate condividono la decisione pura di REM-0068 tramite l'interfaccia interna introdotta da REM-0072. Il gate di deriva fallisce quando la selezione è invalida. Il codice di REM-0070 può partire dopo l'integrazione della correzione e dello state sync di REM-0063.
