# OCOR-DEV-REM-0073-GENERATOR-DECODING

Status: `DECIDED_BY_PO`. Livello operativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Autorizzare la correzione della decodifica nel generatore dei pesi di REM-0073 e la ripetizione delle regressioni interessate? La decodifica UTF-8 rigida e gli errori tipizzati sono già obbligatori secondo SELF-CHECK-CHECKLIST (2026-11-08), punto 2. Il vincolo da superare è l'ultimo capoverso di «Vincoli comuni» di OCOR-DEV-REM-0073-INPUT-DRIFT (2026-12-14), opzione 1, richiesta al commit `bdf181d970c8dfd5d470eafc13e6e101ed9714a9`. Esclude modifiche aggiuntive a codice e test. Solo la prosecuzione di REM-0073 dopo il deposito delle regressioni resta sospesa, al ciclo 0 prima della revisione preventiva.

## Riscontro

Sul commit `f2eb177cb05c273351b2c1cbf288c75db1678f63` del branch `governed/ocor-dev-rem-0073-measured-weights`, in `scripts/generate_campaign_weights.py` righe 70–74, `observations` passa i byte direttamente a ElementTree. Il parser sceglie la codifica. Una codifica sconosciuta produce un LookupError che supera anche le traduzioni alle righe 339–347 e 390–392. Il punto è comune ai JUnit degli archivi e alla calibrazione locale. Riproduzione diagnostica dalla radice con Python 3.12.11 e le dipendenze di test, senza scritture del generatore. Le quattro fixture provengono da `reports/tests/test_qualifying_campaign_guard.py` riga 1500.

```bash
PYTHONPATH=scripts:reports/tests python - <<'PY'
from pathlib import Path
import tempfile,subprocess,sys,json
from test_qualifying_campaign_guard import measured_sources
with tempfile.TemporaryDirectory() as td:
 p=Path(td)
 m,a=measured_sources(p)
 f=p/'local.xml'
 test='<testsuite tests="2" failures="0" errors="0" skipped="0" time="2"><testcase classname="tests.example" name="test_a" time="1"/><testcase classname="tests.example" name="test_café" time="1"/></testsuite>'
 for label,raw in [('valid',test.encode()),('iso',('<?xml version="1.0" encoding="iso-8859-1"?>'+test).encode('latin-1')),('utf16',test.encode('utf-16')),('unknown',('<?xml version="1.0" encoding="not-a-codec"?>'+test).encode()),('malformed',test.encode()[:-2])]:
  f.write_bytes(raw)
  out=subprocess.run([sys.executable,'scripts/generate_campaign_weights.py','--metadata',*m,'--archives',*a,'--local-junit',f],capture_output=True,timeout=15)
  print(label,out.returncode,json.loads(out.stdout)['status'] if out.stdout else out.stderr.splitlines()[-1].decode())
PY
```

Uscita con SHA-256 `b760d549257d33551eb8f6f70940f21a92189aa158f6766806b181369f087117` (LF finale).

```text
valid 0 PASS
iso 0 PASS
utf16 0 PASS
unknown 1 LookupError: unknown encoding: not-a-codec
malformed 1 FAIL
```

I due PASS delle codifiche alternative sono esiti errati. Il terzo negativo esce senza JSON. Nessun credito qualificante. Nell'inventario esteso a 87 teste sul candidato solo `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0073.json` riga 416 fissa il modulo delle prove (SHA-256 `1a244e5d329b67eed9dedc4eb1f7903e335f35cad7fac2bf12807a6be1663f05`). Solo `reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0073.json` riga 419 fissa il generatore (SHA-256 `ecf8ffffa32b45464732b860c7b338caf3fc96f4eea829e024b5149460def2b2`). Entrambi i record sono candidati.

## Vincoli comuni

Superare la clausola citata solo per la correzione seguente. Aggiornare per aggiunta il contratto in `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`, poi RED e GREEN in `reports/tests/test_qualifying_campaign_guard.py` e correzione in `scripts/generate_campaign_weights.py`. JUnit da ZIP e locale in UTF-8 rigido, con o senza BOM UTF-8, senza reinterpretazione dei byte tramite dichiarazione XML. Rifiutare codifiche diverse, sconosciute, UTF-8 non valido e XML malformato. In entrambi i percorsi e per i relativi metadati coprire gli errori di decodifica e parsing, inclusi ricorsione JSON e archivi illeggibili. Rifiuto tipizzato ValueError al confine di generate, FAIL JSON ed exit non zero dalla CLI, nessuna emissione o sostituzione di pesi o proiezioni su input rifiutato. Positivi con UTF-8 non ASCII e controllo delle impronte originali. Rigenerazione sui quattro archivi originali con identità byte per byte di pesi e proiezioni.

Rimisurare i due inventari all'allineamento e prima dell'integrazione. Ripetere per intero le regressioni indicate nell'opzione, con tutti i comandi e i vincoli di OCOR-DEV-REM-0073-INPUT-DRIFT, sugli ingressi effettivi. Sostituire solo le relative triple candidate non sigillate agli stessi percorsi e le rispettive coppie nei manifest, preservando nella storia tutti i tentativi e indicando come predecessori le teste effettive di main. Fermarsi per nuove teste o ingressi fuori perimetro. Nel piano solo le ammissioni puntuali dei depositi già autorizzati del dossier e il consueto assestamento. Nessuna modifica al supervisore, ai workflow, alle soglie, alle asserzioni esistenti, ai sigilli o agli input normativi. Restano obbligatori autocontrolli, gate, revisione preventiva, campagna completa, verifica indipendente e CI sull'HEAD esatto. Claim invariati.

## Opzioni

1. **Ripetere le due regressioni con ingressi variati.** Applicare i vincoli comuni a 0075 e REM-0038 in G2. Conservare le altre sei solo dopo aver verificato gli ingressi misurati sul commit di esecuzione e sull'albero corretto, le coppie, i predecessori e l'invarianza dei comandi. Stima di una iterazione aggiuntiva.
2. **Ripetere tutte le otto regressioni.** Applicare i vincoli comuni a 0004, 0005, 0049, 0050, 0075, 0079, 0082 e REM-0038 in G0, G2, G4 e G5 anche dove le impronte non cambiano. Stima di due iterazioni aggiuntive.

## Raccomandazione

Opzione 1. Le due regressioni misurano entrambe le superfici interessate. L'identità delle altre sei è verificabile e la campagna completa sul codice finale rimane obbligatoria.

## OCOR-DEV-REM-0073-GENERATOR-DECODING (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-GENERATOR-DECODING` (branch `governed/decision-request-rem0073-generator-decoding`, commit `1f3c33020d3735621f361eb4850d15b01407dde5`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-GENERATOR-DECODING.md`, sha256 `cc77d2320bcdba162d3f154c8deaaeb08972f14875f6c8edc34a910e624aad3c`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
