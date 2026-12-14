# OCOR-DEV-REM-0073-INPUT-DRIFT

Status: `DECIDED_BY_PO`. Livello operativo.

Implementatore di questa pubblicazione: Codex, gpt-6.3-astra (designazione ASTRA-63), OpenAI.

## Quesito

Quali riqualifiche di sola regressione ammettere in REM-0073 dopo la PR #975? L’opzione 1 di `OCOR-DEV-REM-0073-PARTITION-ADMISSION` del 13 dicembre 2026, commit `f9bb2d9136e0aeafe3cf22594a549a6cc5e9fd64`, autorizza solo 0004 e 0049 e prescrive di fermarsi su altre teste. L’inventario prima del merge trova cinque task aggiuntivi e un nuovo predecessore di REM-0038 fuori dai 75 completati. È sospesa solo REM-0073, ciclo 0, prima della revisione preventiva.

## Riproduzione

Base di main dopo #993 e candidato pubblicato su `governed/ocor-dev-rem-0073-measured-weights` nel frammento seguente. Eseguire dalla radice di un worktree pulito della base con entrambi i commit disponibili. Il controllo `python3 scripts/validate_evidence_input_drift.py` passa separatamente sui due alberi (1.697 ingressi sulla base, 980 sul candidato). Il confronto seguente misura l’intersezione con il delta candidato, senza integrare i due alberi. Usa `scripts/validate_current_evidence_head.py` riga 2259 e `scripts/validate_evidence_input_drift.py` righe 41 e 59.

```python
from pathlib import Path
from hashlib import sha256
import json, subprocess
from scripts.validate_current_evidence_head import select_current_heads,Store
from scripts.validate_evidence_input_drift import discover_records,select_most_recent
base='08d677f48d625009a88b9dadbf84becb8eef1948'
wip='180f26071dd94b267242fee21d30d273879de16d'
def git(*a):return subprocess.check_output(['git',*a])
assert git('rev-parse','HEAD').decode().strip()==base
paths=set(git('diff','--name-only',base+'...'+wip).decode().splitlines())
h,bad=select_current_heads(Store(Path.cwd(),None))
assert not bad and len(h)==75
records=discover_records(Path('reports/evidence'))
print('counts',len(h),len(records),len(paths))
for t,files in sorted(records.items()):
 p=select_most_recent(files)
 if t in h:
  assert p==Path(h[t].record.path)
 x=json.loads(p.read_bytes())
 for k,v in sorted(x.get('inputs',{}).items()):
  if k in paths:
   print('current' if t in h else 'outside',t,x.get('record_id'),k,v,sha256(git('show',wip+':'+k)).hexdigest())
for name in ['0004','0049']:
 p=next(x for x in paths if x.endswith(name+'.requalified-rem0073.json'))
 x=json.loads(git('show',wip+':'+p))
 drifts=[k for k,v in x['inputs'].items() if k not in paths and sha256(Path(k).read_bytes()).hexdigest()!=v]
 print('stale',name,len(x['inputs']),drifts)
```

SHA-256 dello stdout UTF-8 con LF finale `33c974670391eca054956692e40653c7f5fd0b247a5ac05ae56913d7986bc073`. Su 39 percorsi candidati, otto incroci interessano sette delle 75 teste. L’inventario esteso a 87 task dà anche 20 incroci in 11 REM. Nessun input delle 87 teste fissa i manifest di evidenza. Le sigle nella tabella indicano i seguenti file.

- B è `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py`.
- K è `reports/tests/test_kind_teardown_observation.py`.
- Q è `reports/tests/test_qualifying_campaign_guard.py`.
- S è `scripts/run_qualifying_campaign.py`.

| Predecessore su main | Righe in inputs | File |
| --- | --- | --- |
| `reports/evidence/G0/OCOR-DEV-0004.requalified-rem0081.json` | 215 | B |
| `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0081.json` | 211 | B |
| `reports/evidence/G4/OCOR-DEV-0049.requalified-rem0081.json` | 239 | B |
| `reports/evidence/G5/OCOR-DEV-0050.requalified-rem0081.json` | 240 | B |
| `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0082.json` | 441, 447 | K, Q |
| `reports/evidence/G2/OCOR-DEV-0079.requalified-rem0081.json` | 431 | B |
| `reports/evidence/G2/OCOR-DEV-0082.requalified-rem0081.json` | 231 | B |
| `reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0081.json` | 435, 444 | B, S |

I due record provvisori di REM-0073 fissano entrambi `ocor-runtime/tests/tasks/test_ocor_dev_0049.py` a `5491416d619f7ba92c6a031305941f85cf64a4dbd4a885a35ab9c61c3ae65e35`. Su main è `5f95f8ce685b953334902feeda4d4fc08df3dfe94c8c460deb58ed1ad05dc3d5`. Sono cambiati anche entrambi i predecessori. Il confronto `git merge-tree --write-tree 180f2607 08d677f4` segnala conflitti nei manifest G0 e G4 e nello stato del piano. Le due regressioni precedenti non sono trasferibili.

## Vincoli comuni

- Riprendere da `180f26071dd94b267242fee21d30d273879de16d`, unire main senza riscrivere la storia. Nei conflitti conservare integralmente i manifest e lo stato del piano di main. Ritirare dal nuovo albero solo le due triple candidate non sigillate di REM-0073 in G0 e G4. Lasciarle nella storia con tutti i tentativi e il FAIL diagnostico aggiuntivo 0049. Aggiornare prima delle prove il contratto in `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`, righe 99–157 e 329–396, per aggiunta. Ripetere i due inventari all’allineamento e prima dell’integrazione. Fermarsi per ulteriori teste, ingressi fuori perimetro o conflitti diversi.
- Rieseguire sulle stesse revisioni di codice e test da qualificare le regressioni dei primi sette task della tabella, inclusi 0004 e 0049, con tutti i comandi dei rispettivi predecessori e del backlog `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`. Conservare i controlli reali di bootstrap e dei servizi, la misura degli ingressi, l’unione esatta dei casi, zero skip e i limiti vigenti. Record, log, tracce e depositi testuali secondo EVIDENCE-INPUTS-AND-RETENTION del 2 dicembre 2026, entro 2.097.152 byte ciascuno, con supersession esplicita del record_id effettivo della tabella. Nessun riuso di conteggi o aggiornamento dei soli hash.
- Per ciascuna riga ammessa, nella stessa directory del predecessore, sostituire nel nome il solo suffisso `.requalified-rem0081.json` o `.requalified-rem0082.json` con i tre suffissi esatti `.requalified-rem0073.json`, `.requalified-rem0073.log`, `.requalified-rem0073.trace`. Inserire le sole coppie record e log in `reports/evidence/G0/MANIFEST.json`, `reports/evidence/G2/MANIFEST.json`, `reports/evidence/G4/MANIFEST.json`, `reports/evidence/G5/MANIFEST.json` in modo che la rimozione delle sole aggiunte restituisca i byte di main. Nessun altro manifest. Nel blocco di `scripts/validate_ocor_development_plan.py` dalla riga 2524 del candidato, sole ammissioni puntuali di queste triple e dei depositi già autorizzati del dossier, senza pattern. Assestare `reports/planning/OCOR_PLAN_RUN_STATE.json` e `reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md` col validatore.
- Confermare l’unicità di ogni nuova testa con il selettore applicabile, l’integrità di ogni coppia e la deriva nulla. Controprove di rifiuto con raw mancante o alterato e ingresso misurato mutato. Dichiarare gli altri pin esterni con record e impronte nel dossier come nel contratto, lasciando intatte le assurance storiche. Restano obbligatori i gate locali, la revisione preventiva, la campagna completa, la verifica indipendente e i tredici check sull’HEAD esatto. Nessuna modifica aggiuntiva a codice, test, workflow, soglie, criteri, record sigillati o `inputs/`. Nessun credito per requisito. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Opzioni

1. **Riqualificare anche REM-0038 nella stessa unità.** Applicare i vincoli comuni alle otto righe. Per l’ottava ripetere tutti e quattro i comandi del predecessore, inclusi il bootstrap, i due controlli dei servizi e `ocor-runtime/tests/tasks/test_ocor_dev_rem_0038.py`. Verificare anche la selezione estesa del successore di `OCOR-DEV-REM-0038-requalified-rem0081-cb34750a3c45`. Si coprono entrambi i pin B e S ora corrispondenti alla base. Stima di due iterazioni per le regressioni.

2. **Limitare la riqualifica alle sette teste completate.** Applicare i vincoli comuni alle prime sette righe. Per REM-0038 registrare entrambi i pin B e S come residui espliciti esterni ai completati, senza depositare un successore né attribuirle un esito sulla nuova revisione. Restano scoperti gli effetti sul suo controllo di bootstrap. Stima di una o due iterazioni per le regressioni.

## Raccomandazione

Opzione 1. La riqualifica di REM-0038 della PR #975 ha misurato insieme il supervisore e il test di budget. Entrambi cambiano nel candidato. Ripetere la prova consente di controllare l’effetto congiunto sui servizi reali nello stesso albero delle altre regressioni.

## Disposition del Product Owner

### OCOR-DEV-REM-0073-INPUT-DRIFT (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-INPUT-DRIFT` (branch `governed/decision-request-rem0073-input-drift`, commit `bdf181d970c8dfd5d470eafc13e6e101ed9714a9`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-INPUT-DRIFT.md`, sha256 `f9e5b696a7623aa286193ceb887bab9e97cbbaa0399087135bd415c680fcdc10`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.
