# OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Quale perimetro autorizzare per la chiusura del registratore di proprietà
e la protezione dei file quando la redazione fallisce? È una sola scelta
sulla finalizzazione di una parte. Riguarda anche le uscite per errore.

OCOR-DEV-REM-0073-INPUT-PARITY del 14 dicembre 2026, opzione 1,
righe 163–178 della richiesta a 40a11efb, impone il rilascio dopo
errori di segnale, attesa e lettura nel supervisore. Al passo 20
il chiamante tenta tutti i rilasci e produce un solo esito. Le 16
controprove sono passate da RED a GREEN. Il problema residuo riguarda
l'interno di un altro modulo e il luogo in cui pytest scrive i dati
prima della redazione. Il mandato non comprende modifiche a
`scripts/bootstrap_ci_environment.py`. OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES
del 14 dicembre, opzione 1, prescrive gli argv effettivi invariati.
Una soluzione che sposti il JUnit durante l'esecuzione deve quindi
essere autorizzata esplicitamente. La precedente richiesta sulle
letture della selezione precede la prova delle uscite combinate
introdotta a cf53a0ab. Qui si decide solo ciò che resta dopo quella
prova e dopo la correzione del chiamante.

## Riscontro

Branch `governed/ocor-dev-rem-0073-measured-weights`, commit
`f9061f5d7cf62ed2c03827469bbfe2d477fd781c`.
Supervisore SHA-256 `1c86f58e332029c8af9d72e10bfc20b64026ddbca640789d9b23eb8c58e416bb`.
Bootstrap SHA-256 `2dac86f65ffdbbd2755e0d35df1dc5082974f71703b8c2911c6f1382ab5f1839`.

Eseguire il blocco dalla radice con `ocor-runtime/.venv/bin/python -`,
Python 3.12.11, pytest 9.1.1. Sono controprove locali con dati sintetici
in directory temporanee. Nessun segnale raggiunge un processo reale.
Le colonne della prima prova sono guasto, exit, stati su stdout,
stato nel file, chiamate al rilascio del campionatore e del registratore,
assenza del marcatore di redazione nel log. Per la seconda sono guasto,
esito, numero di wait, numero di join ed esistenza del ledger.

```python
import sys,contextlib,io,tempfile,json
from pathlib import Path
from unittest.mock import Mock
import pytest
sys.path.insert(0,'reports/tests')
from test_qualifying_campaign_guard import GUARD as g, stub_completed_campaign
for fault in ('control','stop','sampler','write','read','recorder'):
 with tempfile.TemporaryDirectory() as tmp,pytest.MonkeyPatch.context() as m:
  out,_=stub_completed_campaign(Path(tmp),m,seconds=1)
  recorder=Mock()
  m.setattr(g,'SessionRecorder',lambda *_:recorder)
  m.setattr(g.kind_observer,'start_sampler',lambda *_:object())
  sampler=Mock()
  m.setattr(g.kind_observer,'stop_sampler',sampler)
  if fault=='stop':m.setattr(g,'stop',Mock(side_effect=g.CampaignError('could not reap pytest process')))
  if fault=='sampler':sampler.side_effect=RuntimeError('join')
  if fault=='write':(out/'kind-teardown-observations.json').mkdir(parents=True)
  if fault=='read':(Path(tmp)/'.ocor/bootstrap.env').write_bytes(b'\xff')
  if fault=='recorder':recorder.finish.side_effect=OSError('finish')
  with contextlib.redirect_stdout(io.StringIO()) as buf:
   rc=g.main()
  print(fault,rc,[json.loads(row)['status'] for row in buf.getvalue().splitlines()],json.loads((out/'campaign_result.json').read_text())['status'],sampler.call_count,recorder.finish.call_count,'[REDACTED]' not in (out/'post_remediation_runtime.log').read_text())
from pathlib import Path
from unittest.mock import Mock
from tempfile import TemporaryDirectory
import sys,subprocess
sys.path.insert(0,'scripts')
from bootstrap_ci_environment import SessionRecorder
for fault in ('control','terminate','wait'):
 with TemporaryDirectory() as tmp:
  r=SessionRecorder.__new__(SessionRecorder)
  r.repository=Path(tmp)
  r.path=r.repository/'record.json'
  r.events=[];r.errors=[];r.before={'containers':{},'networks':{},'volumes':[]}
  r.thread=Mock();r.thread.is_alive.side_effect=[True,False]
  r.process=Mock();r.process.poll.return_value=None
  if fault=='terminate':r.process.terminate.side_effect=ProcessLookupError()
  if fault=='wait':r.process.wait.side_effect=subprocess.TimeoutExpired('fixture',10)
  outcome='ok'
  try:r.finish()
  except (OSError,subprocess.SubprocessError) as e:outcome=type(e).__name__
  print(fault,outcome,r.process.wait.call_count,r.thread.join.call_count,r.path.exists())
```

Uscita attesa sulla revisione in esame, con LF finale.

```text
control 0 ['PASS'] PASS 1 1 False
stop 1 ['FAIL'] FAIL 1 1 False
sampler 1 ['FAIL'] FAIL 1 1 False
write 1 ['FAIL'] FAIL 1 1 False
read 1 ['FAIL'] FAIL 1 1 True
recorder 1 ['FAIL'] FAIL 1 1 False
control ok 1 1 True
terminate ProcessLookupError 0 0 False
wait TimeoutExpired 1 0 False
```

In `scripts/bootstrap_ci_environment.py` righe 34–39 la lettura
illeggibile interrompe la redazione prima della riscrittura. In
`scripts/run_qualifying_campaign.py` righe 1321–1324 e 1409–1415 il log
è già sotto la directory di uscita. Il caso read dà FAIL ma lascia il
marcatore. La stessa disposizione dei file riguarda il JUnit e la
diagnostica Kubernetes. Il workflow `.github/workflows/ocor-validation-closure.yml`
righe 186–196 e 640–650 raccoglie la directory anche dopo un insuccesso.
Non è stata osservata una divulgazione di credenziali reali.

In `scripts/bootstrap_ci_environment.py` righe 159–216 un errore in
terminate impedisce wait, join e deposito. Un timeout in wait impedisce
join e deposito. Alle righe 219–223 l'assenza del ledger dà un elenco
vuoto. Il caso di controllo sullo stack reale ha chiuso correttamente
entrambi i processi e il teardown ha misurato zero residui. Le prove
di guasto non dimostrano l'esistenza di risorse residue reali.

## Vincoli comuni

- Contratto prima del RED. In `scripts/bootstrap_ci_environment.py`
  limitarsi alle righe 34–59 e 159–223 e agli aiuti strettamente
  necessari per queste due proprietà. Conservare attribuzione per
  sessione, identità e ambito. Distinguere il mancato avvio da una
  cattura interrotta. Rendere esplicita la cattura incompleta prima
  dell'avvio e fino al deposito atomico del ledger finale. Tentare
  sempre la chiusura delle pipe e la raccolta del figlio e del thread,
  anche dopo guasto parziale di avvio, segnale, lettura o attesa.
  Nessun successo per acquisizione incompleta. Nessuna cancellazione
  per differenza globale o in mancanza di proprietà dimostrata.
- In `scripts/run_qualifying_campaign.py` limitarsi alla produzione,
  redazione e pubblicazione di log, JUnit e diagnostica nelle funzioni
  interessate. File grezzi privati fuori dai percorsi pubblicati.
  Pubblicare solo copie redatte, con sostituzione atomica. Se una
  redazione obbligatoria fallisce, un solo FAIL esplicito, niente
  contenuto sensibile in file pubblicabili o messaggi, nessun credito
  parziale. Conservare la diagnostica sanitaria separata e non bloccante.
  Dati reali e log diagnostici non entrano in Git senza redazione.
- Sola deroga agli argv per i percorsi temporanei di JUnit necessari
  alla protezione, simmetrica fra esecuzione diretta e launcher lungo.
  Stessi percorsi finali, argomenti di raccolta, criteri ARG_MAX,
  selezione ordinata, durata, partizione, budget, prova v2 e unione.
  In `reports/tests/test_qualifying_campaign_guard.py` mantenere casi
  e asserzioni esistenti, ammettendo solo l'adattamento dei percorsi
  temporanei nelle fixture e nei confronti di argv, con prova AST
  dell'inversione e confronto dei percorsi finali. Aggiungere prove
  in coda, incluse matrici di errori singoli e combinati, controllo
  dei file effettivamente pubblicabili, processi reali locali e stack
  effimero con recorder e teardown. Zero skip.
- In `reports/tests/test_kind_teardown_observation.py` aggiungere
  l'inversione dei soli nuovi intervalli prima di normalize_finalization,
  per posizione, molteplicità e SHA-256 al digest di partenza.
  Provare sul testo corrente omissione, spostamento, duplicazione e
  byte cambiato dentro e fuori. Conservare tutte le prove storiche.
  Workflow e timeout invariati. Nessun altro modulo operativo.
- Rimisurare i due inventari all'allineamento e prima dell'integrazione.
  Alla base 28b68c64, tra 75 teste accettate e 87 estese, solo
  REM-0038 fissa anche il bootstrap. Rifare integralmente le regressioni
  0075 e REM-0038 con ingressi misurati, supersession, zero skip,
  B2 e manifest reversibile, solo le due triple candidate agli stessi
  percorsi. Ricontrollare le sei restanti. Stop su altri pin. Ammissioni
  puntuali dei depositi del dossier nel validatore del piano e consueto
  assestamento. Nessun sigillo storico modificato. Autocontrollo completo,
  gate, revisione preventiva, campagna, verifica indipendente e CI
  sull'HEAD esatto. Nessuna modifica a input normativi o claim.

## Opzioni

1. **Chiudere le due proprietà in REM-0073.** Applicare i vincoli comuni con due commit di correzione distinti per registratore e pubblicazione, ognuno dopo i propri RED. Una sola coppia finale di regressioni sul risultato. Stima di tre passi aggiuntivi prima della revisione.
2. **Separare il registratore.** In REM-0073 applicare subito la parte sui file e la redazione. Consentire esplicitamente di registrare il residuo interno a SessionRecorder senza dichiararlo superato. Aprire una remediation con il primo ID libero verificato, da integrare subito dopo REM-0073 e prima delle campagne G6, per le righe 159–223 e le relative prove secondo i medesimi vincoli. Rimisurare i pin nelle due unità, ripetere tutte le riqualifiche interessate con supersession alla rispettiva base e applicare il ciclo completo in entrambe. Stima di due passi prima della prima revisione e almeno tre per la seconda unità.

## Raccomandazione e impatto

Raccomando l'opzione 1. La stessa regressione di REM-0038 misura già
entrambi i moduli. Il registratore e la protezione dei file possono
così essere provati nella stessa uscita per guasto. Resta sospesa
la sola REM-0073 prima della revisione preventiva. Ciclo di riparazione
0, nessun incremento dello stato probatorio.

## OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES` (branch `governed/decision-request-rem0073-finalization-boundaries`, commit `95a9cd01c9607dae9fa1ddecad063de152952885`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-FINALIZATION-BOUNDARIES.md`, sha256 `b6f02643c2878b07d855055764402fb712b87816805b8b999c3fb2b9b300032b`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
