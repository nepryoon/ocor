# OCOR-DEV-REM-0073-SUPERVISOR-INPUTS

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Quale perimetro autorizzare per correggere la lettura delle parti nel supervisore e provare che il tempo osservato si riferisce ai casi previsti per quella parte?

La scelta riguarda solo REM-0073, ciclo 0. La decisione normativa OCOR-DEV-REM-0073-PARTITION-ADMISSION del 13 dicembre 2026, punti 3 e 5, mantiene l’unione esatta e limita l’ammissione dei frammenti nel controllo dei byte. OCOR-DEV-REM-0073-INPUT-DRIFT del 14 dicembre, opzione 1, ultimo vincolo comune, vieta altre modifiche a codice e test. OCOR-DEV-REM-0073-GENERATOR-DECODING dello stesso giorno limita l’eccezione al generatore ed esclude il supervisore. La prova precedente riguardava gli archivi già aggregati. Il riscontro qui sotto riguarda la costruzione dell’aggregato dai file delle singole parti, prima che quegli archivi esistano.

## Riscontro

Alla revisione `b04ef371b3dc376cc64a49e8bb248ac8f0fa162b` di `governed/ocor-dev-rem-0073-measured-weights`, base `1cae5698d77d3e2204c43eccea88e0d5dc4ca961`, in `scripts/run_qualifying_campaign.py`:

- Le righe 654–663, 721–749 e 783–795 leggono fino a tre volte lo stesso JUnit. Il parser sceglie la codifica. Una codifica sconosciuta sfugge alla traduzione in `CampaignError`. Le righe 689, 714, 765–769 e 947–957 lasciano sfuggire anche `RecursionError` sui due JSON. Nei tre casi manca il riepilogo di fallimento. XML troncato e durata booleana sono invece già rifiutati correttamente.
- Le righe 705–735 controllano metadati e unione globale. Lo scambio di due XML conserva l’unione ma attribuisce alla parte Helm 43 esecuzioni anziché una. L’aggregazione accetta anche il totale dichiarato 99 per un solo caso. Il riepilogo dichiara 75 test mentre il file unito ne dichiara 173. Questo rende inattendibile il confronto per parte delle righe 752–764. La parte verifica la propria selezione all’origine (1020–1026), prima del trasferimento dei file.
- Il generatore in `scripts/generate_campaign_weights.py` righe 73–145 e 237–279 controlla codifica e totali a valle. Non ripara l’esito già pubblicato dall’aggregatore. Anche `scripts/run_local_lane_campaign.py` righe 231, 1035–1036 e 1217 usa i lettori comuni. Il suo codice resta fuori perimetro.

## Riproduzione

Dalla radice della revisione indicata, Python 3.12.11. Diagnostica locale sulle fixture di `reports/tests/test_qualifying_campaign_guard.py` righe 715–723 e 874–927. Raccolta e combinazione della copertura sono sostituite dalla fixture, il codice di aggregazione e i lettori sono reali. Nessun credito di qualifica.

```bash
PYTHONPATH=reports/tests:. python - <<'PY'
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from pytest import MonkeyPatch
import test_qualifying_campaign_guard as t
import test_kind_teardown_observation as k

c = t.GUARD
for case in ('control','utf16','latin1','unknown','broken','totals','swap',
             'partition.json','campaign_result.json','bad-duration'):
    with TemporaryDirectory() as d, MonkeyPatch.context() as mp:
        p = Path(d)
        parts, out = t.stub_aggregation(p, mp)
        t.write_parts(parts, t.NODEIDS, 3)
        a,b,_ = sorted(parts.rglob('runtime_junit_post_approval.xml'))
        raw = a.read_bytes()
        if case == 'utf16':
            a.write_bytes(raw.decode().encode('utf-16'))
        if case in ('latin1','unknown'):
            codec = 'iso-8859-1' if case == 'latin1' else 'no-such-codec'
            a.write_bytes(('<?xml version="1.0" encoding="'+codec+'"?>').encode() +
                          raw.replace(b'name="pytest"', b'name="caf\xe9"'))
        if case == 'broken':
            a.write_bytes(raw[:-2])
        if case == 'totals':
            assert b'tests="1"' in raw
            a.write_bytes(raw.replace(b'tests="1"',b'tests="99"'))
        if case == 'swap':
            a.write_bytes(b.read_bytes())
            b.write_bytes(raw)
        if case.endswith('.json'):
            a.with_name(case).write_text('{"k":'+'['*20000+'0'+']'*20000+'}')
        if case == 'bad-duration':
            f = a.with_name('campaign_result.json')
            obj = json.loads(f.read_bytes())
            obj['duration_seconds'] = True
            f.write_text(json.dumps(obj))
        try:
            r = c.aggregate(parts,p,3,out,required_modules=['test_ocor_dev_0048','test_ocor_dev_0049'])
            print(case,r['status'],r['parts'][0]['tests'],r['counts']['tests'],
                  c.check_junit(out/'runtime_junit_post_approval.xml')['tests'])
        except Exception as exc:
            print(case,type(exc).__name__,type(exc.__cause__).__name__,(out/'campaign_result.json').exists())
src = Path(k.CAMPAIGN_PATH).read_text()
print('guard',sorted(k.current_guard_failures({})),
      sorted(k.current_guard_failures({k.CAMPAIGN_PATH:src.replace('ET.parse(path)','ET.parse(str(path))')})))
PY
```

Per gli esiti accettati le ultime tre colonne riportano i test della prima parte, il totale nel riepilogo e quello del JUnit unito. Per le eccezioni riportano tipo, causa e presenza del riepilogo. SHA-256 dello stdout con LF finale `4676e58587db5b8d70087c67ca41456695ded2c1602cbec82bb1b9862dc85ca1`.

```text
control PASS 1 75 75
utf16 PASS 1 75 75
latin1 PASS 1 75 75
unknown LookupError NoneType False
broken CampaignError ParseError True
totals PASS 1 75 173
swap PASS 43 75 75
partition.json RecursionError NoneType False
campaign_result.json RecursionError NoneType False
bad-duration CampaignError ValueError True
guard [] ['bytes-82b71d0']
```

## Vincoli comuni

Autorizzare nel solo change set REM-0073 la seguente estensione puntuale dei vincoli citati.

- Aggiornare prima del RED il contratto in `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`. Aggiungere in `reports/tests/test_qualifying_campaign_guard.py` i casi riprodotti, UTF-8 non ASCII con e senza BOM, BOM doppio, byte non validi, XML malformato, errori di lettura, conteggi mancanti dove obbligatori, negativi o discordanti, risultati non passanti, tempi non finiti, duplicati e JSON non validi. Prove differenziali con tutte le permutazioni di tre parti e un oracolo indipendente per identità e totali. Conservare casi, asserzioni e motivi di errore storici.
- In `scripts/run_qualifying_campaign.py`, nei lettori e punti di consumo citati, acquisire ogni XML una sola volta per operazione e usare lo stesso albero verificato per casi, conteggi e fusione. Esigere UTF-8 rigido con le regole del generatore, totali coerenti e zero errori, fallimenti e skip. Preservare i campi facoltativi dei JUnit locali validi. Tradurre errori di lettura, decodifica, parsing e ricorsione dei due JSON e degli XML in `CampaignError`, con FAIL strutturato ed exit non zero dalla CLI. Conservare le diagnosi dell’unione globale e, prima della fusione, verificare anche la corrispondenza esatta delle identità per parte con la partizione ricalcolata. Conservare la selezione, i pesi, l’ordine, i limiti, la diagnostica dello stack, le undici parti, i workflow e le altre regole vigenti.
- In `reports/tests/test_kind_teardown_observation.py` righe 1200–1243 e 1336–1387 ammettere solo i nuovi frammenti esatti prima dell’inversione già presente, per posizione, molteplicità e SHA-256. Esigere il ritorno al supervisore di questa revisione, SHA-256 `36c316f033c67fb607d69c94ccef74bdc7bdd4c4168777eeda44223e2dc5eb6f`, poi tutte le impronte storiche. Controprove per omissione, duplicazione, spostamento e singolo byte alterato dentro e fuori dai frammenti. Il controllo esistente respinge già la sostituzione in memoria mostrata sopra.
- Rimisurare i due inventari all’allineamento e prima dell’integrazione. Applicare OCOR-DEV-REM-0073-INPUT-DRIFT, opzione 1, con i comandi integrali dei predecessori, ingressi misurati, supersession, zero skip, deposito B2 e manifest reversibili. Sostituire soltanto triple candidate non sigillate agli stessi percorsi e relative coppie nei manifest. Fermarsi per nuove teste o ingressi fuori perimetro. Nel piano ammettere solo i depositi puntuali del dossier in `scripts/validate_ocor_development_plan.py` dalla riga 2524, con assestamento dei due file di piano. Restano obbligatori autocontrollo completo, gate locali, revisione preventiva, campagna, verifica indipendente e CI sull’HEAD esatto. Nessun cambiamento a generatore, profilo, sigilli, input normativi o claim.

## Opzioni

1. **Ripetere le due regressioni interessate.** Applicare i vincoli comuni. Ripetere 0075 che misura entrambi i moduli di test e REM-0038 che misura il supervisore. Conservare 0004, 0005, 0049, 0050, 0079 e 0082 solo se risultano invariati comandi, predecessori, coppie e tutti gli ingressi al commit di esecuzione e sull’albero corretto. Stima di due iterazioni aggiuntive per correzione e riqualifica.
2. **Ripetere tutte le otto regressioni.** Applicare gli stessi vincoli comuni rieseguendo anche le altre sei regressioni G0, G2, G4 e G5. Rinnovare tutte le triple sulla stessa revisione. Maggiore uso dello stack, compresa l’intera suite di 0049. Stima di tre iterazioni aggiuntive per correzione e riqualifica.

## Raccomandazione

Opzione 1. I tre file coinvolti sono misurati solo dalle due regressioni G2 indicate. La ripetizione mirata conserva le prove riproducibili sugli ingressi invariati. Solo la prosecuzione di REM-0073 verso la revisione e la qualifica dipende dalla decisione. REM-0074 può proseguire.

## OCOR-DEV-REM-0073-SUPERVISOR-INPUTS (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-SUPERVISOR-INPUTS` (branch `governed/decision-request-rem0073-supervisor-inputs`, commit `51a8bc875c3a109be53f9de380ab110ded04bbc1`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-SUPERVISOR-INPUTS.md`, sha256 `492bff59107a44ebc745ca7478a4e4a444eba01c6d4be0115e5cded4c3690e18`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
