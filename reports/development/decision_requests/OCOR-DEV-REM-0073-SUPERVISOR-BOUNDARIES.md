# OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Quale perimetro autorizzare per chiudere i controlli del supervisore
sulla selezione da file, sui percorsi della CLI e sul riavvio del nodo
kind? Il passo 16 di REM-0073, ciclo 0, ha esaminato anche i consumatori
preesistenti secondo SELF-CHECK-CHECKLIST e SELF-CHECK-CLASS-COVERAGE
dell'8 novembre 2026. NCP-THROUGHPUT-RULES del 5 novembre 2026 punto 1
impone di correggere le lacune prima della revisione preventiva.

OCOR-DEV-REM-0073-INPUT-PARITY del 14 dicembre 2026, opzione 1,
riguarda le letture del profilo, dei JUnit e dello stack. Restano fuori
i programmi di consegna oltre ARG_MAX e la risoluzione iniziale degli
argomenti. La prova storica di appartenenza del nodo usa un riepilogo
privo dei contatori. Togliere questo caso speciale richiede di adeguare
il dato di prova. Il guard dei byte ammette solo gli intervalli già decisi.

## Riscontro

Sul branch `governed/ocor-dev-rem-0073-measured-weights`, commit
`1cc72bbe910b71230cc6e30bc27fa3553057a724`, il file
`scripts/run_qualifying_campaign.py` ha SHA-256
`dc35b05f17fbb2bb4bf83dcfc33cb3303d5d9beccbed2b6ecb7505ba069c31ad`.

- Righe 545–594. Le due letture dello spec ammettono una lista vuota,
  espandono una stringa in caratteri e accettano la seconda chiave
  duplicata. La prova intercetta gli argomenti prima di pytest. Il
  confronto di raccolta e il controllo del JUnit rimangono attivi, ma
  non autenticando la seconda lettura non impediscono di avviare pytest
  su una selezione cambiata dopo la raccolta.
- Righe 1183–1236. Su Python 3.12.11 un ciclo di link per la directory
  delle parti o del repository produce RuntimeError senza risposta JSON.
  Se nella directory di uscita scrivibile c'era già un riepilogo PASS,
  quel riepilogo resta. Il processo esce con errore. Con il ciclo nel
  percorso di uscita manca anche il canale di scrittura del riepilogo.
- Righe 931–960 e 989–1127. Il controllo del contatore Docker ne verifica
  il tipo, ma nel caso kind perde il valore prima del confronto dei
  servizi. Con RestartCount 1, NRestarts 0 e i servizi attivi li ammette
  entrambi. Se manca NetworkSettings, possono mancare anche OOMKilled e
  RestartCount. La fixture di `reports/tests/test_qualifying_campaign_guard.py`
  alle righe 629–654 usa proprio risposte sintetiche parziali.
  NRestarts conta i riavvii delle unità systemd, RestartCount quelli del
  container. I due segnali sono distinti.

Riproduzione dalla radice con il blocco seguente su stdin di
`ocor-runtime/.venv/bin/python -`. Le tre invocazioni della CLI usano
directory temporanee. Per le altre due prove le risposte locali isolano
i lettori. Nessun riavvio reale è attribuito a una campagna.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess, sys
from unittest.mock import patch
sys.path.insert(0,'reports/tests')
import test_qualifying_campaign_guard as t
import test_kind_teardown_observation as k
c=t.GUARD
with TemporaryDirectory() as tmp:
    p=Path(tmp)
    for case in ('aggregate','repository','output-dir'):
        source=p/case
        source.symlink_to(case)
        out=p/('out-'+case)
        out.mkdir()
        target=out/'campaign_result.json'
        target.write_text('{"status":"PASS","old":true}\n')
        cmd=[sys.executable,"scripts/run_qualifying_campaign.py","--execute","--output-dir",str(source if case=="output-dir" else out)]
        if case=="repository": cmd+=["--repository",str(source),"--expected-head","a"*40]
        if case=="aggregate": cmd+=["--aggregate",str(source),"--shard-count","11"]
        r=subprocess.run(cmd,capture_output=True,timeout=10)
        print(case,r.returncode,'stdout',bool(r.stdout),'RuntimeError:',b'RuntimeError:' in r.stderr,'summary',json.loads(target.read_bytes()) if case!='output-dir' else None)
    for cmd in (c._PART_COLLECT_LAUNCHER,c._PART_PYTEST_LAUNCHER):
        spec=p/'part-selection.json'
        for raw in ('{"selection":["a::b"]}','{"selection":[]}', '{"selection":"ab"}','{"selection":["a::b"],"selection":["c::d"]}'):
            spec.write_text(raw)
            with patch.object(sys,'argv',['-c',str(spec),str(p)]), patch('runpy.run_module') as run:
                exec(cmd,{})
                print('collect' if '--collect-only' in cmd else 'run',raw,run.called,sys.argv[5 if '--collect-only' in cmd else 6:])
for restart in [0,1,'missing']:
    node=t.observation_row(True)
    node['RestartCount']=restart
    node['NetworkSettings']['Networks']['ocor-bootstrap_ocor-bootstrap']={}
    if restart=='missing':
        for field in ('NetworkSettings','RestartCount'): del node[field]
        del node['State']['OOMKilled']
    def snapshot(*a,**kw):
        return subprocess.CompletedProcess(a,0,next(outputs),'')
    outputs=iter([node['Id'][:12]+'\n', json.dumps([node])]+['ActiveState=active\nNRestarts=0\nMainPID=1\n']*2)
    with patch.object(subprocess,'run',snapshot):
        state=c.inspect_kubernetes_runtimes()
        history={}
        c.check_kubernetes_runtimes(history,state)
        print('RestartCount',restart,'admitted',sum(v['admitted'] for v in history.values()))
src=Path(k.CAMPAIGN_PATH).read_text()
print('guard',sorted(k.current_guard_failures({})),sorted(k.current_guard_failures({k.CAMPAIGN_PATH:src.replace('args.aggregate.resolve()', 'args.aggregate.absolute()')})))
```

Uscita con LF finale, SHA-256
`27aa8fdc21af12e67db5128db579bc651993189dac348d92d474fbacb574046f`.

```text
aggregate 1 stdout False RuntimeError: True summary {'status': 'PASS', 'old': True}
repository 1 stdout False RuntimeError: True summary {'status': 'PASS', 'old': True}
output-dir 1 stdout False RuntimeError: True summary None
collect {"selection":["a::b"]} True ['a::b']
collect {"selection":[]} True []
collect {"selection":"ab"} True ['a', 'b']
collect {"selection":["a::b"],"selection":["c::d"]} True ['c::d']
run {"selection":["a::b"]} True ['a::b']
run {"selection":[]} True []
run {"selection":"ab"} True ['a', 'b']
run {"selection":["a::b"],"selection":["c::d"]} True ['c::d']
RestartCount 0 admitted 2
RestartCount 1 admitted 2
RestartCount missing admitted 2
guard [] ['bytes-82b71d0']
```

## Vincoli comuni

- Prima del RED aggiornare `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`.
  Nelle righe sopra indicate di `scripts/run_qualifying_campaign.py`
  e nei relativi punti di chiamata acquisire e verificare una sola volta
  i byte dello spec per lancio. Legare entrambe le letture al digest
  calcolato dalla selezione attesa nel padre, senza rileggerlo dal file.
  JSON UTF-8 rigoroso, sola chiave selection, lista non vuota di stringhe
  non vuote e uniche, senza surrogati, ordine e byte attesi. Rifiuto
  prima di pytest se il file è illeggibile, alterato, troncato o ambiguo.
  Conservare i comandi diretti, il criterio ARG_MAX e gli argv effettivi
  di pytest. Nessun cambio a `scripts/run_local_lane_campaign.py`.
- Portare gli errori di lettura, decodifica, risoluzione e avvio della
  CLI a un rifiuto tipizzato, exit non zero e FAIL JSON su stdout.
  Nei modi esecutivi con uscita utilizzabile sostituire ogni esito
  obsoleto con FAIL. Nessuna scrittura nel modo di solo controllo.
  Gli errori della sola osservazione restano diagnostici e separati.
- Esigere per i nodi kind su ogni lettura una identità Docker completa
  e coerente col listato, ambito e rete verificabili, Running vero,
  OOMKilled falso, RestartCount intero zero anche all'avvio. Lasciare
  invariati i controlli systemd, la fase iniziale prima del collegamento
  alla rete, le prove di rimozione v2, le cadenze, le soglie e i timeout.
  Nelle sole due fixture storiche alle righe 629–654 completare solo
  i dati Docker necessari, con confronto AST di casi e asserzioni.
- Aggiungere i positivi e negativi in
  `reports/tests/test_qualifying_campaign_guard.py` dopo la riga 2695.
  Coprire entrambe le consegne, sostituzione con altra lista valida,
  ordine cambiato, errori dei file e link ciclici, riavvio e assenza
  dei campi, con controprove sistematiche, verifica degli argv diretti
  e lunghi, CLI con e senza riepilogo precedente e positivo sullo stack
  reale. Nessun caso o asserzione esistente rimosso o indebolito.
- In `reports/tests/test_kind_teardown_observation.py` righe 1178–1243,
  1404–1434 e in coda, ammettere esclusivamente i nuovi frammenti
  verificati per posizione, molteplicità e SHA-256, invertendoli al
  digest dc35b05f riportato sopra prima di tutte le prove storiche.
  Mutanti di omissione, spostamento, duplicazione e byte interno ed
  esterno. Nessun cambiamento a partizione, selezione, workflow o gate.
- Rimisurare i due inventari all'allineamento e prima dell'integrazione.
  Dopo le correzioni applicare SUPERVISOR-INPUTS e INPUT-PARITY opzione 1
  del 14 dicembre 2026. Una sola coppia finale di regressioni integrali
  0075 e REM-0038 con ingressi misurati, supersession, zero skip,
  B2 e manifest reversibile, sostituendo solo le triple candidate
  agli stessi percorsi. Ricontrollare le altre sei alle esecuzioni e
  sul candidato. Stop su altri pin. Solo ammissioni esatte dei depositi
  del dossier in `scripts/validate_ocor_development_plan.py` dalla riga
  2524 e assestamento consueto dei due file di piano. Autocontrollo
  completo, gate locali, revisione preventiva, campagna, verifica
  indipendente e CI sull'HEAD esatto. Sigilli e claim invariati.

## Opzioni

1. **Chiudere le tre lacune insieme in REM-0073.** Applicare i vincoli comuni con commit distinti per consegna e CLI, poi per nodo kind. L'estensione al meccanismo della decisione REM-0063-CI-ARGV-LAUNCHER riguarda solo la convalida dello spec nel supervisore CI. Una sola nuova inversione complessiva o due inversioni concatenate al medesimo digest. Stima di tre iterazioni aggiuntive fino alla revisione.
2. **Separare la consegna oltre ARG_MAX.** Applicare subito i vincoli comuni a CLI e nodo. Solo per i due lettori dello spec ammettere la registrazione della lacuna aperta nell'autocontrollo di REM-0073 e differire la correzione a una remediation dedicata subito dopo il merge e prima delle campagne G6. Primo identificativo libero verificato, stessi vincoli sulla consegna, stessa prova dei byte rispetto alla nuova base, inventari e riqualifiche dei pin effettivi, ciclo completo. Il controllo successivo del JUnit rimane, ma fino alla seconda unità il file alterato può ancora cambiare gli argomenti. Stima di due iterazioni aggiuntive prima della revisione e tre per la seconda unità.

## Raccomandazione e impatto

Opzione 1. Le tre correzioni interessano lo stesso supervisore e gli
stessi due record candidati. Una sola qualifica consente di provare la
consegna e l'ammissione del nodo sullo stesso albero. Dipende dalla
scelta solo il completamento di REM-0073. REM-0074 può proseguire
dal proprio checkpoint. Nessun credito per requisito.

## OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES` (branch `governed/decision-request-rem0073-supervisor-boundaries`, commit `fa9473ed1fdb1a1333c2856c960f129d6515adc2`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES.md`, sha256 `7018a3dccba7e100a5850353bf1d4dbbc9b4c7ac49afe5b62a7b94700e56d2c1`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
