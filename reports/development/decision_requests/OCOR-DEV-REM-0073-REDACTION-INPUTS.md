# OCOR-DEV-REM-0073-REDACTION-INPUTS

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

In quale unità autorizzare il controllo completo degli ingressi della
redazione e il corrispondente adattamento della fixture positiva?
L'autocontrollo di REM-0073 si ferma su un caso in cui il supervisore
pubblica un marcatore sintetico e restituisce PASS. La decisione
OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES del 15 dicembre 2026 a
`95a9cd01c9607dae9fa1ddecad063de152952885`, terzo vincolo comune,
ammette nelle fixture esistenti solo l'adattamento dei percorsi temporanei.
OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES dello stesso giorno a
`51a4aacb826664bd14642bbef02f3440c283f22c` ammette solo nuove prove in coda.

## Riscontro

Candidato `governed/ocor-dev-rem-0073-measured-weights` a
`56ca0570de8529b40b15a902a4da2a5500284405`, base
`1954965c5d3096a020137c7a8e175389d5d1514c`. Solo dati sintetici e
guasti locali. Nessuna esposizione di credenziali reali osservata.

- La CI esporta il percorso e il DSN dopo il bootstrap e pubblica la
  directory dei risultati anche in caso di errore
  (`.github/workflows/ocor-rccad.yml`, righe 145–191).
  Se il file perde una riga prima della prima lettura del supervisore,
  i produttori possono ancora conoscere il valore omesso.
- `scripts/bootstrap_ci_environment.py`, righe 725–737, rifiuta il file
  parziale. In `scripts/run_qualifying_campaign.py`, righe 1301–1321,
  1339 e 1461–1479, basta un valore non vuoto. Il confronto successivo
  accetta due letture della stessa lista parziale. Sul file completo
  nessun marcatore rimane. Togliendo a turno ciascuna delle sette righe
  sensibili, in sette casi su sette il comando restituisce 0, il rapporto
  indica PASS e il solo marcatore omesso resta nel log pubblicato.
- Lo stesso modulo, righe 277–286 e 305–333, avvia la raccolta sanitaria
  anche senza file o con file incompleto. Il marcatore di un log Docker
  sintetico rimane nel journal in entrambi i casi. Con file completo
  compare la redazione. Il journal è un artefatto diagnostico.
- `reports/tests/test_qualifying_campaign_guard.py`, righe 531–536,
  fornisce solo la riga PostgreSQL a 12 chiamanti di
  `stub_completed_campaign`. La prova finale applica in memoria il
  controllo del produttore con permessi già corretti. Il comando esce
  con 1, incompatibile ad esempio con il positivo delle righe 160–171.
  Riconoscere la forma ridotta come eccezione accetterebbe il guasto.

## Riproduzione diagnostica

Dalla radice del candidato con `ocor-runtime/.venv/bin/python -`
e il blocco seguente su stdin. SHA-256 dello stdout con LF finale
`51867327ab4987c16fd11bf9fbf709e7c5dad25b49cc2c27eb63a873e79944a8`.
La prima serie stampa omissione, ammissione dal bootstrap, exit,
stato, numero di marcatori visibili e corrispondenza con l'omissione.
Seguono presenza del marcatore e della redazione nel journal e
l'esito della fixture con il controllo del bootstrap.

```python
from pathlib import Path
import contextlib, io, runpy, tempfile
import pytest
t = runpy.run_path("reports/tests/test_qualifying_campaign_guard.py")
g = t["GUARD"]
import bootstrap_ci_environment as ci
keys = (*ci.GENERATED_SECRET_KEYS, "OCOR_SPIRE_JOIN_TOKEN")
pg = keys[2]
assert pg.endswith("POSTGRES_PASSWORD")
markers = {k: "synthetic-case-" + str(i) + "-end" for i,k in enumerate(keys)}
markers[pg] = "unit-private-value"
for omitted in (None, *keys):
    with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
        root = Path(tmp)
        output, json = t["stub_completed_campaign"](root, mp, seconds=1)
        env = root / ".ocor/bootstrap.env"
        values = {**markers, "OCOR_SPIRE_BOOTSTRAP_DIR":str(root/".ocor/spire")}
        mp.setenv("OCOR_BOOTSTRAP_ENV", str(env))
        mp.setenv("OCOR_LIVE_POSTGRES_DSN", "postgresql:" + "//ocor:" + markers[pg] + "@127.0.0.1:55433/ocor")
        def write(skip):
            env.write_text("".join(f"{k}={v}\n" for k,v in values.items() if k != skip))
            env.chmod(0o600)
        write(None)
        assert ci._credentials(root,env) == values
        write(omitted)
        try:
            ci._credentials(root,env)
            accepted = True
        except ci.BootstrapError:
            accepted = False
        launch = g.subprocess.Popen
        def producer(*args, **kwargs):
            result = launch(*args, **kwargs)
            kwargs["stdout"].write(" ".join(markers.values()))
            return result
        mp.setattr(g.subprocess, "Popen", producer)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = g.main()
        status = json.loads((output/"campaign_result.json").read_bytes())["status"]
        log = output/"post_remediation_runtime.log"
        text = log.read_text() if log.exists() else ""
        visible = [k for k,v in markers.items() if v in text]
        print(omitted, accepted, rc, status, len(visible), visible == [omitted])
for mode in ("full","partial","absent"):
    with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
        root = Path(tmp)
        mp.setattr(g, "__file__", str(root/"scripts/campaign.py"))
        env = root / ".ocor/bootstrap.env"
        env.parent.mkdir()
        if mode != "absent":
            values = {**markers, "OCOR_SPIRE_BOOTSTRAP_DIR":str(root/".ocor/spire")}
            env.write_text("".join(f"{k}={v}\n" for k,v in values.items()
                                   if mode == "full" or k != pg))
            env.chmod(0o600)
        class Done:
            def __init__(self,*args,**kwargs):
                pass
            def start(self):
                pass
            def join(self,timeout):
                pass
        def diagnostic(argv, **kwargs):
            payload = markers[pg] if argv[1] == "logs" else ""
            return dict(output=payload, exit_code=0, truncated=False)
        def once(argv,**kwargs):
            event = t["health_event"]()
            g.observe_health_event(event, journal[0])
            raise OSError("end")
        journal = []
        original = g.HealthJournal
        def capture(*args):
            journal.append(original(*args))
            return journal[0]
        mp.setattr(g, "HealthJournal", capture)
        mp.setattr(g.threading, "Thread", Done)
        mp.setattr(g.signal, "signal", lambda *args: None)
        mp.setattr(g.subprocess, "Popen", once)
        mp.setattr(g, "health_command", diagnostic)
        output = root / "health"
        g.run_health_observer(output, 5, 1)
        log = (output/"health-observer.jsonl").read_text()
        print("observer", mode, markers[pg] in log, "[REDACTED]" in log)
with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
    root = Path(tmp)
    output, json = t["stub_completed_campaign"](root, mp, seconds=1)
    env = root/".ocor/bootstrap.env"
    env.chmod(0o600)
    def strict(repository):
        values = ci._credentials(repository,env)
        return [values[k] for k in keys]
    mp.setattr(g, "_campaign_secrets", strict)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = g.main()
    print("fixture", rc, json.loads((output/"campaign_result.json").read_bytes())["status"])
```

## Vincoli comuni

- Contratto e inventario dei consumatori prima del RED. In
  `scripts/run_qualifying_campaign.py` limitarsi all'acquisizione e al
  confronto degli ingressi di redazione, alle funzioni che pubblicano
  i rapporti e alla protezione dei dati dell'osservatore sanitario.
  Usare il controllo già presente in `scripts/bootstrap_ci_environment.py`
  per la forma completa del file CI. Nessuna modifica al bootstrap,
  alla generazione, ai privilegi o agli altri consumatori. Mantenere
  privati i file grezzi. Nessun segreto o sua impronta in argv, esiti o log.
- Prima della produzione obbligatoria esigere il file locale previsto,
  regolare, privato, integro nella forma, UTF-8 rigoroso, con chiavi
  univoche, valori non vuoti e percorso SPIRE atteso. Verificare anche la
  coerenza del percorso e del DSN esportati dalla CI quando presenti.
  Vincolare le riletture alla mappa iniziale completa anche durante
  la pubblicazione. Un errore obbligatorio dà un solo FAIL esplicito,
  nessun credito e nessun dato sensibile pubblicato. Il processo
  diagnostico deve avere la stessa protezione prima di leggere i log.
  Se non può garantirla, registra solo l'indisponibilità senza contenuti
  grezzi e resta non bloccante. Nessun nuovo canale persistente.
- In `reports/tests/test_qualifying_campaign_guard.py` adattare solo
  la costruzione del file di prova e del relativo ambiente in
  `stub_completed_campaign` alla forma del produttore, conservando il
  marcatore PostgreSQL. Prova di inversione AST, stessi chiamanti,
  parametrizzazioni, asserzioni e casi. Tutte le nuove prove in coda.
  In `reports/tests/test_kind_teardown_observation.py` ammettere
  esclusivamente l'inversione puntuale dei nuovi intervalli prima
  della normalizzazione di pubblicazione, con impronte prima e dopo,
  posizione, molteplicità e controprove di omissione, spostamento,
  duplicazione e byte alterati dentro e fuori. Prove storiche invariate.
- RED e GREEN sull'intera classe, compresi i casi sopra, variazione
  fra letture, valori scambiati, chiavi duplicate o estranee, file
  illeggibile o collegato, UTF-8 errato, profilo o DSN incoerente.
  Controllare i byte pubblicabili e gli errori anche con guasti
  combinati. Prova positiva e negativa su stack effimero con
  marcatori sintetici, smontaggio verificato, nessun credito da mock.
  Nessun cambiamento a workflow, comandi pytest, timer, selezione,
  partizione, budget, attribuzione, criteri o sigilli.
- Rimisurare i pin alla base effettiva e prima dell'integrazione.
  Fra le 75 teste accettate e le 87 estese, 0075 fissa i due file
  di test e REM-0038 il supervisore fra le riqualifiche previste
  da OCOR-DEV-REM-0073-INPUT-DRIFT del 14 dicembre 2026.
  Applicare la stessa disposizione ai predecessori storici. Stop su
  ulteriori pin da riqualificare. Per ogni unità interessata regressioni
  integrali con ingressi misurati, supersession, manifest reversibile,
  B2 e zero skip. Autocontrollo, gate, revisione preventiva, campagna,
  verifica indipendente e CI sull'HEAD esatto. Nel validatore del piano
  solo ammissioni puntuali dei depositi con assestamento consueto.
  Input normativi e claim invariati.

## Opzioni

1. **Validare localmente e confrontare con il padre.** Nel supervisore passare al solo processo sanitario, tramite il suo ambiente privato, l’impronta della mappa canonica verificata dal padre. Il figlio controlla la propria acquisizione completa contro tale impronta prima della raccolta. Nessuna registrazione dell’impronta. Applicare i vincoli comuni al candidato riallineato. Estendere il contratto nel dossier REM-0073-RCCAD e i depositi testuali. Superare le restrizioni sulle fixture delle due decisioni citate solo per la costruzione descritta. Concludere l'autocontrollo prima della coppia finale di regressioni di 0075 e REM-0038 agli stessi percorsi. Ricontrollare i 943 legami delle sei triple conservate. Stima di tre ulteriori iterazioni prima della revisione.
2. **Trasferire la mappa in memoria.** Stessa unità, contratto, deroga alla sola fixture, prove, inversioni e regressioni dell’opzione 1. Invece dell’impronta, trasmettere all’osservatore la mappa verificata tramite pipe anonima dedicata con dimensione limitata. Verificare anche la corrispondenza col file prima della raccolta. Limitare l’eredità del descrittore al figlio, provare chiusura e assenza di stalli su successo, avvio parziale, scrittura o lettura interrotta e arresto anticipato, entro i timer esistenti. Stima di quattro ulteriori iterazioni prima della revisione.

## Raccomandazione e impatto

Raccomando l'opzione 1. Permette di rilevare un cambiamento fra
processi senza trasferire una seconda copia dei valori sensibili e
senza aggiungere la gestione di una pipe. Restano sospesi solo
l'autocontrollo finale e le fasi successive di REM-0073, ciclo 0.

## OCOR-DEV-REM-0073-REDACTION-INPUTS (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-REDACTION-INPUTS` (branch `governed/decision-request-rem0073-redaction-inputs`, commit `9ba7363b13e06786d59cc041e37cb9e02c37f0e1`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-REDACTION-INPUTS.md`, sha256 `0c46586fdbf64a29af2748c536f8b2d4e44fee3c9567826ea6b5c337b36aba8d`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
