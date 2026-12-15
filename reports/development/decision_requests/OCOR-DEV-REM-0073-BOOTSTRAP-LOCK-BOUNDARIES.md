# OCOR-DEV-REM-0073-BOOTSTRAP-LOCK-BOUNDARIES

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

In quale unità completare il controllo dei due lock all'ingresso del
bootstrap CI, sia nella sola verifica sia prima del provisioning?
A 5635833ca313aa70aebe9e6f18a7b7fe4093d810 la CLI di sola verifica
accetta entrambi gli inventari vuoti, identificativi numerici e valori
non finiti. Per alcuni errori di lettura esce con un traceback senza
produrre il risultato JSON.

SELF-CHECK-CHECKLIST dell'8 novembre 2026, punti 1 e 2, richiede il
controllo del modulo completo. OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES
del 15 dicembre 2026, opzione 1, primo vincolo comune a 51a4aacb,
copre le risposte durante il provisioning e la traduzione degli errori
correlati. Lascia fuori la validazione iniziale in CHECK_ONLY e il
contratto degli inventari. OCOR-DEV-REM-0073-REDACTION-INPUTS dello
stesso giorno, opzione 1, primo vincolo a 9ba7363b, esclude modifiche
al bootstrap. Il passo 26 ha verificato la ricetta e i campi usati dopo
l'ammissione del lock. Il passo 29 confronta per la prima volta i due
ingressi della CLI a monte della ricetta.

## Confine e riscontro

- In `scripts/bootstrap_ci_environment.py`, main alle righe 902–925
  usa validate_locks fuori dalla traduzione degli errori. In modalità
  esecutiva provision e _provision alle righe 785–824 gestiscono gli
  errori e richiamano lo stesso validatore. Solo successivamente
  _recipe alle righe 679–709 rilegge servizi e Dockerfile. La prova
  seguente misura CHECK_ONLY. Un suo PASS indebito non dimostra che
  il provisioning abbia avviato lo stack con quei dati.
- In `scripts/ocor_bootstrap_lib.py` alle righe 29–40 e 70–186 il
  controllo canonico ammette valori speciali della libreria JSON,
  alcune verifiche convertono in stringa prima del controllo e le
  liste non sono confrontate con l'inventario atteso. Gli altri
  consumatori diretti sono `scripts/bootstrap_development_environment.py`
  riga 93, `scripts/preflight_environment.py` riga 75 e
  `scripts/verify_external_services.py` riga 477. Il quesito riguarda
  il solo consumatore CI. La libreria comune è fissata anche dalle
  teste di 0073, 0079 e 0082 oltre a 0075 e REM-0038.
- Alla base 6dfc2caf7e9f211ba1013bcbc9df4124b7283992 la prova sui
  lock originali restituisce PASS. Nel worktree isolato del candidato
  il bootstrap CI reale con i lock invariati ha riportato undici servizi
  READY e teardown senza residui. Nessun credito di qualifica.

## Riproduzione

Dalla radice del commit indicato, con `ocor-runtime/.venv/bin/python -`
e Python 3.12.11. Ogni prova usa la CLI reale senza --execute.
Le sole scritture avvengono nella directory temporanea. La copia
iniziale di ciascun lock coincide byte per byte con l'originale.

```python
import json, subprocess, sys, tempfile
from pathlib import Path
src = Path.cwd()
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    subprocess.run(["git","init","-q"], cwd=root, check=True, timeout=10)
    (root/"infra/fuseki").mkdir(parents=True)
    recipe = Path("infra/fuseki/Dockerfile")
    (root/recipe).write_bytes(recipe.read_bytes())
    for name in ("toolchain","services"):
        f = Path("infra", name+".lock.json")
        other = Path("infra", ("services" if name=="toolchain" else "toolchain")+".lock.json")
        (root/other).write_bytes(other.read_bytes())
        key = "tools" if name == "toolchain" else "services"
        for variant in ("original","missing","utf8","syntax","root","empty","id","excess","duplicate","surrogate","nan","infinity","negative-infinity"):
            data = json.loads(f.read_bytes())
            if variant=="empty": data[key]=[]
            if variant=="id": data[key][0]["id"]=42
            if variant=="excess": data["extra"]=1
            if variant=="duplicate": data[key].append(data[key][0])
            if variant=="surrogate": data[key][0]["license"]="\ud800"
            if variant in ("nan","infinity","negative-infinity"):
                field="version_pattern" if name=="toolchain" else "build"
                target=data[key][0]
                if field=="build": target=target[field]; field="output_image"
                target[field]=float(variant.replace("negative-", "-"))
            raw = (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
            if variant=="original": assert raw==f.read_bytes()
            p=root/f
            if variant=="missing": p.unlink()
            else: p.write_bytes({"utf8":b"\xff", "syntax":b"{", "root":b"[]\n"}.get(variant,raw))
            result=subprocess.run([sys.executable,src/"scripts/bootstrap_ci_environment.py"],cwd=root,capture_output=True,timeout=10)
            status=json.loads(result.stdout)["status"] if result.stdout else "NO_JSON"
            print(name,variant,result.returncode,status,"TRACEBACK" if b"Traceback" in result.stderr else "-")
```

Per ciascun lock `original` dà 0 PASS, `excess` e `duplicate` danno 1 FAIL.
Missing, utf8, syntax e root danno 1 NO_JSON TRACEBACK. Empty, id,
surrogate, nan, infinity e negative-infinity danno 0 PASS.
In totale 2 controlli positivi, 4 rifiuti strutturati, 8 errori senza
JSON e 12 accettazioni improprie. SHA-256 dello stdout con LF finale
`ac85514389ff3810ea67f58c304b90115ecd0b3a378d53e625d3771e58e040ee`.

## Vincoli comuni

- Contratto, inventario dei consumatori e matrice prima del RED.
  In `scripts/bootstrap_ci_environment.py` limitare la correzione
  ai due punti di ingresso dei lock, alla traduzione degli errori di
  main e agli aiuti locali strettamente necessari. Conservare
  validate_locks e tutti i suoi rifiuti. Una convalida locale comune
  richiede entrambi i file regolari, contenuto canonico UTF-8 rigoroso,
  chiavi uniche, scalari Unicode, numeri finiti, tipi e forme del lock
  prima di qualsiasi conversione, identificativi unici e insieme esatto
  dei 9 strumenti e 14 servizi della base sopra indicata. Ordine libero
  per gli elenchi. Mantenere i formati per provider, immagini e ricetta.
  Verificare che i dati riletti e usati coincidano con quelli ammessi.
  Per CHECK_ONLY verificare anche la stessa coerenza di ricetta con
  il Dockerfile richiesta in esecuzione, senza invocare Docker.
- In caso di guasto di acquisizione, struttura, convalida o difformità
  rifiutare con BootstrapError tipizzato ed exit non zero con JSON FAIL,
  senza contenuto grezzo, traceback o avvio dello stack. Distinguere
  l'errore del lock dai guasti successivi. Non cambiare forma dei
  successi, ordine dei comandi validi, tempi, budget, retry o smontaggio.
  Mantenere la precedenza della deadline già scaduta nella prova di
  `reports/tests/test_fuseki_archive_acquisition.py` righe 326–333,
  con lo stesso orologio e senza cambiare quella prova.
- Solo aggiunte in coda a `reports/tests/test_qualifying_campaign_guard.py`.
  RED e GREEN sulle varianti riprodotte, entrambe le modalità, dati
  annidati, duplicati, variazione fra letture, indisponibilità e guasti
  combinati. Oracolo indipendente sulle identità della base, omissioni,
  sostituzioni e permutazioni. CLI su copie locali, controllo di assenza
  di mutazioni e test positivo sullo stack effimero con undici servizi
  READY e teardown senza residui. Nessun credito da simulazioni.
- Non modificare la libreria comune, gli altri consumatori, i lock,
  le immagini, i workflow, la selezione, i test preesistenti, i limiti,
  i sigilli, gli input normativi o i claim. Ricontrollare le 75 teste
  accettate e le 87 estese al riallineamento e prima dell'integrazione.
  Fra le riqualifiche previste il guard è fissato da 0075 e il bootstrap
  da REM-0038. Applicare OCOR-DEV-REM-0073-INPUT-DRIFT del 14 dicembre
  2026, opzione 1, inclusa la disposizione sui predecessori. Stop su
  ulteriori pin. Autocontrollo completo, regressioni integrali con
  ingressi misurati, supersession, manifest reversibile, B2 e zero
  skip, gate, revisione preventiva, campagna, verifica indipendente e CI
  sull'HEAD esatto. In `scripts/validate_ocor_development_plan.py` sole
  ammissioni puntuali dei depositi con assestamento consueto.

## Opzioni

1. **Completare i due ingressi in REM-0073.** Applicare i vincoli comuni al candidato riallineato. Estendere il contratto di `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md` e i relativi depositi testuali. Superare le restrizioni citate soltanto per questi due ingressi. Ripetere una sola volta le due regressioni finali di 0075 e REM-0038 agli stessi percorsi dopo l'autocontrollo e riscontrare i 943 legami delle altre sei triple. Stima di due ulteriori iterazioni prima della revisione.
2. **Integrare prima una remediation dedicata.** Usare il primo identificativo libero verificato su main, i medesimi vincoli comuni e un dossier proprio. Nella nuova unità verificare la ricetta con gli stessi criteri del candidato senza anticipare altri cambi di REM-0073. Riqualificare le teste interessate con nuovi percorsi propri. Dopo il merge riallineare REM-0073 conservando entrambi i controlli, rimisurare i pin, ripetere le regressioni rispetto ai nuovi predecessori e ricontrollare le altre sei triple. Stima di almeno quattro iterazioni fra la nuova unità e la ripresa.

## Raccomandazione e impatto

Raccomando l'opzione 1. I due punti d'ingresso appartengono allo stesso
modulo del candidato e possono condividere il controllo della ricetta.
Una correzione separata imporrebbe di provare due volte la compatibilità
con la ricetta e i predecessori. Restano sospese solo la chiusura
dell'autocontrollo, le regressioni finali e le fasi successive di REM-0073.
Ciclo di riparazione 0. Le unità indipendenti possono proseguire.

## OCOR-DEV-REM-0073-BOOTSTRAP-LOCK-BOUNDARIES (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-BOOTSTRAP-LOCK-BOUNDARIES` (branch `governed/decision-request-rem0073-bootstrap-lock-boundaries`, commit `979dc3124aafa4d603cc2b6d1bb5147d54f2846a`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-BOOTSTRAP-LOCK-BOUNDARIES.md`, sha256 `421beb12e114ae189807a0371d2f12420620952daf0ffbe9cdec09dad82fedc4`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
