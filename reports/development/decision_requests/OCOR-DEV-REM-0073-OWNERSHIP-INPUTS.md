# OCOR-DEV-REM-0073-OWNERSHIP-INPUTS

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

In quale unità completare la validazione della proprietà delle risorse
prima dello smontaggio? Un registro ambiguo può portare a richiedere
la rimozione di un container preesistente. La prova seguente intercetta
ogni richiesta di rimozione. Non ha cancellato alcuna risorsa.

La decisione OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES del 15 dicembre
2026, opzione 1, primo e ultimo vincolo comune a 95a9cd01, limita
`scripts/bootstrap_ci_environment.py` alle righe 34–59 e 159–223
della base 28b68c64 e agli aiuti necessari alle due proprietà. Impone
di conservare attribuzione e ambito. L'uscita completa del registratore
introdotta a 72a0835e permette ora di distinguere una sessione nuova
da un vecchio registro senza campo capture. Il controllo della presenza
del marcatore e il deposito atomico già provati coprono l'interruzione
del produttore. Resta da decidere la validità dei dati letti prima e
dopo quel deposito, inclusa la compatibilità dei registri storici.

La correzione completa richiede di cambiare anche l'inventario iniziale
e le fasi di rimozione oltre la riga 223. Non basta validare le chiavi
nel nuovo produttore. Il consumatore rilegge il file da disco e legge
altre quattro volte lo stato esterno. Il caso del registro nuovo con
capture duplicato non esisteva alla base della decisione precedente.
Questa richiesta comprende anche le lacune preesistenti dello stesso
percorso, rilevate nel controllo congiunto di scrittura e rilettura.

## Riscontro

Commit `641fbcd30ef1f00e6f3bd17b59fe689d79e3765e` su
`governed/ocor-dev-rem-0073-measured-weights`, passo 23, ciclo 0.
In `scripts/bootstrap_ci_environment.py`:

- Righe 126–130 e 188. Una riga JSON nulla o vuota scompare. Due
  identità uguali si sovrascrivono. L'identità booleana viene usata
  come chiave. Il registro iniziale può quindi essere incompleto.
- Righe 235–264 e 301–326. Il produttore controlla le chiavi duplicate
  negli eventi e scrive lo stato della cattura, gli inventari iniziali
  e le risorse attribuite. I due chiamanti sono
  `scripts/run_qualifying_campaign.py` riga 1365 e
  `scripts/run_local_lane_campaign.py` riga 1012.
- Righe 330–389. La lettura accetta l'ultimo valore di chiavi duplicate
  e tratta l'assenza di before_containers come lista vuota anche per
  una cattura nuova. Una forma invalida dei volumi può emergere dopo
  la prima richiesta di rimozione. Un dizionario vuoto come errors
  passa. AttributeError e TypeError sfuggono al trattamento degli errori
  del teardown alle righe 391–412.
- In `reports/tests/test_qualifying_campaign_guard.py`, righe 491–529 e
  3076–3276, si provano fra l'altro l'ordine degli eventi, i volumi
  preesistenti dei registri storici e il deposito interrotto. Nessuno
  di questi casi richiede che la validazione dell'intero registro
  preceda la prima mutazione.

Dalla radice del commit indicato, con Python 3.12.11 e gli extra test
e lint congelati, eseguire il blocco con `PYTHONPATH=scripts python -`.
Sono dati sintetici per la sola diagnosi del trattamento locale degli
errori. Nel controllo positivo c è già presente all'avvio. Nella variante
late-invalid c è nuovo ma l'elenco dei volumi è illeggibile come lista.

```python
from pathlib import Path
import contextlib, io, json, tempfile
from unittest.mock import patch
import bootstrap_ci_environment as ci

for name, row in [('control','{"ID":"c","Names":"ocor-poc-demo"}'),
                  ('null','null'), ('empty','{}'), ('bool','{"ID":true,"Names":"x"}'),
                  ('duplicate','{"ID":"c","ID":"d","Names":"x"}'),
                  ('collision','{"ID":"c","Names":"x"}\n{"ID":"c","Names":"y"}')]:
    with patch.object(ci,'execute',side_effect=[row,'','']):
        print('inventory',name,ci.session_inventory(Path('.'))['containers'])

with tempfile.TemporaryDirectory() as work:
    root=Path(work).resolve()
    ledger=root/'.ocor/campaign-resources.json'
    ledger.parent.mkdir()
    for name in ('control','duplicate','no-before','late-invalid','invalid-errors','invalid-resource','ambiguous-state'):
        state=dict(repository=str(root),capture='COMPLETE',before_containers=['c'],
                   before_volumes=[],before_networks=[],errors=[],
                   resources=dict(containers={'c':'ocor-poc-demo'},volumes=[],networks={}))
        if name=='no-before': del state['before_containers']
        if name=='late-invalid':
            state['before_containers']=[]
            state['resources']['volumes']=None
        if name=='invalid-errors': state['errors']={}
        if name=='invalid-resource': state['resources']['containers']=[]
        text=json.dumps(state)
        if name=='duplicate':text=text.replace('"before_containers": ["c"]','"before_containers": ["c"],"before_containers":[]')
        if name=='ambiguous-state':text=text.replace('"capture": "COMPLETE"','"capture":"INTERRUPTED","capture":"COMPLETE"')
        ledger.write_text(text)
        calls=[]
        def inventory(repo):
            return dict(containers={} if calls else {'c':'ocor-poc-demo'},networks={},volumes=[])
        def command(repo,cmd,*args):
            calls.append(cmd)
            return ''
        with patch.object(ci,'session_inventory',inventory), patch.object(ci,'execute',command), contextlib.redirect_stdout(io.StringIO()):
            try:
                ci.cleanup_session_resources(root)
                result='returned'
            except Exception as exc:
                result=type(exc).__name__
        print('ledger',name,result,'removal requests',len(calls))
```

Uscita UTF-8 con LF finale, SHA-256
`c04fc197034fedcb5547bef08ac39b80cb2034620b4213719a9b19faccf5f308`.

```text
inventory control {'c': 'ocor-poc-demo'}
inventory null {}
inventory empty {}
inventory bool {True: 'x'}
inventory duplicate {'d': 'x'}
inventory collision {'c': 'y'}
ledger control returned removal requests 0
ledger duplicate returned removal requests 1
ledger no-before returned removal requests 1
ledger late-invalid TypeError removal requests 1
ledger invalid-errors returned removal requests 0
ledger invalid-resource AttributeError removal requests 0
ledger ambiguous-state returned removal requests 0
```

Nel controllo diagnostico sullo stack effimero con
`python scripts/bootstrap_ci_environment.py --execute --timeout 600`,
11 servizi READY, 15 container stabili, inventari prima e dopo
coincidenti con quello registrato, cattura COMPLETE senza risorse
attribuite e smontaggio con lo stesso comando e `--teardown` senza
residui. Non è stato osservato un incidente sullo stack reale.

## Vincoli comuni

- Contratto con matrice prima del RED. In
  `scripts/bootstrap_ci_environment.py` limitare la modifica alle
  righe 126–412 del commit indicato e agli aiuti
  locali indispensabili al percorso di proprietà. Coprire acquisizione,
  attribuzione, deposito e consumo. Nessun cambio a provisioning,
  credenziali, rete, immagini, profilo, timeout o altri moduli operativi.
- UTF-8 rigoroso, rifiuto di chiavi duplicate, numeri non finiti anche
  annidati, tipi o forme incompatibili, campi obbligatori assenti o
  vuoti, identificativi ambigui e collisioni. Distinguere le righe
  informative Docker dai campi di identità obbligatori. Conservare
  le estensioni Docker innocue senza depositare dati non necessari.
  Gli eventi ripetuti coerenti restano idempotenti. Attribuzione
  invariata anche per montaggio anticipato, rete kind e risorse
  preesistenti. Rifiuto tipizzato BootstrapError senza dati grezzi.
- Validare l'intero registro e il primo inventario prima della prima
  rimozione di sessione. Ogni nuova osservazione deve essere valida
  prima di usarla. Se fallisce, fermare le ulteriori rimozioni che
  ne dipendono e preservare la diagnosi e l'esito negativo anche
  durante lo smontaggio generale. Nessuna rimozione basata sulla sola
  differenza di inventario. Mantenere il controllo di repository,
  marcatore, file regolare e identità corrente. Nessuna nuova autorità
  di rimozione. Conservare l'assenza lecita prima della sessione.
- Registro corrente con campi esatti del produttore, stati e lista di
  errori coerenti. NOT_STARTED senza risorse, INTERRUPTED sempre con
  esito negativo e sola pulizia delle risorse di proprietà dimostrata.
  Per i registri senza capture ammettere solo le forme storiche
  documentate dal produttore precedente e dalle due prove dei volumi.
  L'assenza di un inventario iniziale non autorizza la rimozione di
  risorse di quella categoria. Zero mutazioni su dati ambigui.
- In `reports/tests/test_qualifying_campaign_guard.py` aggiungere
  in coda positivi e negativi sistematici per tutti i confini, inclusi
  i casi sopra, guasti intermedi, registri storici, variazione fra
  osservazioni e verifica dei comandi intercettati. Controllo sullo
  stack effimero con risorse di prova attribuite, verifica di salute
  e zero residui. Casi e asserzioni esistenti invariati. Nessun
  credito di qualifica dalle prove sintetiche.
- Ripetere i due inventari all'allineamento e prima dell'integrazione.
  Fra le 75 teste accettate e 87 estese a 6349b44d il bootstrap è
  fissato solo da REM-0038 e il modulo dei test da 0075. Per ciascuna
  unità che li cambia, regressioni integrali di 0075 e REM-0038
  secondo OCOR-DEV-REM-0073-INPUT-DRIFT del 14 dicembre 2026,
  ingressi misurati, supersession, B2, zero skip e manifest reversibile.
  In REM-0073 una sola coppia finale agli stessi percorsi e verifica
  delle altre sei triple. Stop su altri pin. Sole ammissioni puntuali
  dei depositi di dossier e riqualifica in
  `scripts/validate_ocor_development_plan.py` e assestamento consueto
  del piano. Autocontrollo completo, gate, revisione preventiva,
  campagna, verifica indipendente e CI sull'HEAD esatto. Invariati
  workflow, selezione, soglie, sigilli, input normativi e claim.

## Opzioni

1. **Completare il controllo in REM-0073.** Applicare i vincoli comuni sul candidato allineato prima delle due regressioni finali. Aggiungere contratto, inventario, prove e risultati al dossier `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md` e ai suoi depositi testuali. Nessun secondo passaggio di riqualifica per gli stessi due ingressi. Stima di due ulteriori iterazioni prima della revisione.
2. **Separare la correzione prima delle campagne.** Aprire una remediation con il primo identificativo libero a partire da main e applicare lì i vincoli comuni, inclusi dossier e triple nuove con il suffisso della remediation. Integrare prima di riprendere REM-0073. Nel riallineamento di REM-0073 conservare la validazione introdotta, adattarla allo stato capture e al marcatore con le stesse prove, ricontrollare i pin, ripetere le regressioni contro i nuovi predecessori e mantenere la storia dei tentativi. Stima di almeno quattro iterazioni per la nuova unità più due per il riallineamento e la regressione di REM-0073.

## Raccomandazione e impatto

Raccomando l'opzione 1. Consente di provare il produttore e il consumatore
dello stesso formato sullo stesso commit ed evita di integrare due volte
le modifiche al medesimo blocco di lettura. Restano sospese solo la
chiusura dell'autocontrollo, le regressioni finali, la revisione e le
fasi successive di REM-0073. Nessun ciclo di riparazione consumato.

## OCOR-DEV-REM-0073-OWNERSHIP-INPUTS (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-OWNERSHIP-INPUTS` (branch `governed/decision-request-rem0073-ownership-inputs`, commit `7140b4b70823a4f5f0bb1c7e0729da9d8ef7ef01`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-OWNERSHIP-INPUTS.md`, sha256 `a64ee385d91770da49429902565d6c20972055b42bef3cd97fc733bc48591af7`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
