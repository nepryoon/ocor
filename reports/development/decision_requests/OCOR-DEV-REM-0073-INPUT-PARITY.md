# OCOR-DEV-REM-0073-INPUT-PARITY

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Quale estensione autorizzare per correggere insieme le incongruenze fra
produttori e lettori di REM-0073 e trattare i difetti preesistenti dello
stesso supervisore? Iterazione 13 di stima 4, ciclo 0. Solo REM-0073
attende la decisione, prima della revisione preventiva.

NCP-THROUGHPUT-RULES del 5 novembre 2026, punto 1, richiede la
correzione delle lacune prima della richiesta di revisione. SELF-CHECK-CHECKLIST
dell'8 novembre, punti 1 e 2, include tutto il modulo. I vincoli comuni di
OCOR-DEV-REM-0073-GENERATOR-DECODING, SUPERVISOR-INPUTS e GUARD-SUBTESTS
del 14 dicembre 2026 coprono rispettivamente codifiche e parsing,
lettori di parti e misura dei sottocasi. L'ultimo limita la modifica
al lettore dei guard e vieta di cambiare il generatore. SUPERVISOR-INPUTS
mantiene la diagnostica dello stack. Inoltre l'ammissione del guard dei
byte è puntuale per OCOR-DEV-REM-0073-PARTITION-ADMISSION del 13 dicembre,
punto 5. Una nuova modifica non passa l'inversione vigente.

## Riproduzione

Branch `governed/ocor-dev-rem-0073-measured-weights`, commit
`2e976caeb361ad473f17b25e8638152feb655a5d`. Dalla radice, con Python
3.12.11 e pytest 9.1.1, eseguire il blocco con lo standard input di
`ocor-runtime/.venv/bin/python -`. Le fixture servono solo a diagnosticare
il contratto locale. Il segnale è simulato e nessun processo viene fermato.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys, json, subprocess
sys.path.insert(0,'reports/tests')
import test_qualifying_campaign_guard as t
import test_kind_teardown_observation as k
import generate_campaign_weights as g
c = t.GUARD
def result(f,*a):
    try:
        f(*a)
        return 'ACCEPT'
    except Exception as e:
        return type(e).__name__
with TemporaryDirectory() as d:
    p=Path(d)
    m,a=t.measured_sources(p)
    local=p/'local.xml'
    valid=t.timing_xml([('test_a','0.004'),('test_added','0.5')])
    for name,raw in [
        ('control',valid),
        ('wrapper',b'<testsuites tests="1" failures="1">'+valid+b'</testsuites>'),
        ('nested',valid.replace(b'/>',b'><properties><testsuite failures="1"/></properties></testcase>',1)),
        ('key',valid.replace(b'tests.example" name="test_added',b'tests.bad[" name="test_added')),
    ]:
        local.write_bytes(raw)
        w,_=g.generate(m,a,local)
        print(name,result(c.check_junit,local),'generated',result(c.WeightProfile,w))
    w,_=g.generate(m,a)
    for name,raw in [
        ('surrogate',w.replace(b'tests.example::test_a',br'tests.example::test_a\ud800')),
        ('negative',w.replace(b'"mean":0.002',b'"mean":-1e-9999')),
    ]:
        assert raw!=w
        print(name,result(c.WeightProfile,raw))
    c.__file__=str(p/'scripts/run_qualifying_campaign.py')
    xml=p/'reports/tests/guards_junit.xml'
    xml.parent.mkdir(parents=True)
    xml.symlink_to(xml.name)
    print('guard-loop',result(c.check_junit,xml))
for case,state in [('running',t.state(running='false')),('restart',t.state(restarts=False)),('oom',t.state(oom=None)),('shape',dict(t.state(),State=[]))]:
    print(case,result(c.check_stack,{'s':t.state()},{'s':state}))
print('decode',ascii(c.health_command([sys.executable,'-c','import os;os.write(1,bytes([255]))'])['output']))
with patch.object(c.os,'killpg',side_effect=ProcessLookupError):
    from unittest.mock import Mock
    process=Mock(pid=object())
    process.poll.return_value=None
    print('stop',result(c.stop,process),'wait',process.wait.call_count)
src=Path(k.CAMPAIGN_PATH).read_text()
print('guard',sorted(k.current_guard_failures({})),sorted(k.current_guard_failures({k.CAMPAIGN_PATH:src.replace('not after["State"]["Running"]','after["State"]["Running"] is not True')})))
```

Uscita con LF finale e SHA-256
`b2417ef8e341b4d8e7d5ba754b5ccc8768ff10d23cc1add2994971e7c02020aa`.
ACCEPT indica che la chiamata è tornata senza eccezione.

```text
control ACCEPT generated ACCEPT
wrapper CampaignError generated ACCEPT
nested CampaignError generated ACCEPT
key ACCEPT generated ValueError
surrogate ACCEPT
negative ACCEPT
guard-loop RuntimeError
running ACCEPT
restart ACCEPT
oom ACCEPT
shape AttributeError
decode '\ufffd'
stop ProcessLookupError wait 0
guard [] ['bytes-82b71d0']
```

## Impatto sul contratto

- In `scripts/generate_campaign_weights.py` righe 74–158 e 341–363
  il JUnit di calibrazione può dichiarare un fallimento nel contenitore
  o una suite annidata. Il generatore usa comunque i tempi. Il lettore
  locale di `scripts/run_qualifying_campaign.py` righe 703–759 li rifiuta.
  Una classe con parentesi quadra aperta produce un profilo illeggibile
  da WeightProfile (righe 333–378). Il problema riguarda la chiusura
  dell'insieme dei risultati ammessi, anche con UTF-8 valido.
- In `scripts/generate_campaign_weights.py` righe 58–62 il decoder
  accetta un surrogato isolato espresso come escape e converte un numero
  negativo non nullo in zero con segno. Il lettore alle righe 333–399
  di `scripts/run_qualifying_campaign.py` accetta entrambi. Nel secondo
  caso il minimo di 0,1 nasconde il segno. Inoltre alle righe 664–674
  e 703–759 un ciclo di link esce dal contratto CampaignError.
- In `scripts/run_qualifying_campaign.py` righe 876–885, 900–935 e
  1085–1107 un valore testuale di Running può far ammettere un dato
  invalido e False si confronta uguale al conteggio zero. Un oggetto
  State di forma errata genera un errore non gestito. Alle righe 988–998
  la scomparsa durante il segnale evita l'attesa. Alle righe 78–115
  un byte non decodificabile viene sostituito nella sola diagnostica.
  Questi ultimi percorsi sono preesistenti. Non si afferma che Docker
  abbia emesso risposte malformate durante le campagne.
- In `reports/tests/test_kind_teardown_observation.py` righe 1178–1247
  anche la sola correzione in memoria di Running è respinta dal guard.
  SHA-256 del supervisore prima di qualsiasi nuova inversione
  `78207e7439e221a423fc45e84309c900e2d46631263fd0dc82c42fbb57fd644a`.

Le quattro sorgenti CI reali riproducono i quattro depositi e il profilo
`scripts/campaign_test_weights.json` byte per byte, SHA-256 del profilo
`65a2e28fe98172b290b9d4185da295e838e468ce63bb16573ce8e6d2bead2d38`.
Le prove qui sopra riguardano il rifiuto di dati non validi.

## Vincoli comuni

Estendere soltanto per questi difetti le ammissioni indicate sopra.

- Aggiornare prima del RED `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md`.
  In `reports/tests/test_qualifying_campaign_guard.py` dalla riga 1490
  aggiungere positivi e negativi generati per la classe intera, compresi
  archivio e calibrazione, CLI e lettori, controllo locale, parte,
  aggregazione e prova dei guard. Conservare casi e asserzioni storici.
- In `scripts/generate_campaign_weights.py` righe 58–158, 234–274 e
  292–383 e `scripts/run_qualifying_campaign.py` righe 333–399 e 654–759
  allineare gli ingressi. Totali del contenitore se presenti coerenti,
  nessun esito non passante né suite o caso nascosto, tempi validi su
  tutti i livelli, identità generabili sempre leggibili. Conservare
  le differenze esplicite per i campi locali facoltativi e i sottocasi.
  Rifiutare i surrogati isolati anche nelle chiavi e i numeri JSON non
  finiti o non nulli ridotti a zero dalla conversione. Tradurre anche
  gli errori di risoluzione dei link. ValueError dal generatore,
  CampaignError dal supervisore e FAIL strutturato dalle rispettive
  CLI, senza pubblicare risultati accettati. Controprove sulle due
  direzioni e sui file illeggibili. Stessi byte per i quattro depositi
  e i pesi reali, nessuna modifica alle misure o alla partizione.
- Per lo stack, in `scripts/run_qualifying_campaign.py` righe 55–321,
  876–885 e 891–1169 trattare le risposte Docker e systemctl, i dati
  dell'osservatore, le attese e il rilascio dei processi. Verifica
  stretta di UTF-8, struttura, tipi, finitezza, identità uniche e campi
  necessari prima dell'uso. Errori dei controlli obbligatori con esito
  tipizzato e chiuso, diagnostica separata sempre non qualificante e
  non bloccante con errore esplicito e redazione preservata. Garantire
  pulizia anche se falliscono segnale, attesa o lettura. Prove mirate
  alle righe 18–228 e dalla riga 541 del modulo dei test del supervisore
  sopra indicato, con fault locali e positivi sullo stack reale.
- In `reports/tests/test_kind_teardown_observation.py` righe 1200–1243,
  1336–1495 e dalla 2286 ammettere solo i nuovi frammenti esatti per
  posizione, molteplicità e SHA-256, con inversione al digest del
  supervisore indicato sopra prima di tutte le prove storiche. Mutanti
  per omissione, spostamento, duplicazione e byte dentro e fuori.
- Rimisurare entrambi gli inventari a ogni allineamento e prima
  dell'integrazione. Sul candidato solo 0075 misura i due test e solo
  REM-0038 misura generatore e supervisore. Ripetere le due regressioni
  G2 integrali con gli ingressi misurati come in SUPERVISOR-INPUTS
  opzione 1, supersession, zero skip, deposito B2 e manifest reversibile.
  Sostituire solo le triple candidate ai percorsi attuali. Conservare
  le altre sei dopo verifica di comandi, predecessori, coppie e ingressi
  alle esecuzioni e sul candidato. Stop su altri pin. Ammissioni puntuali
  dei depositi del dossier in `scripts/validate_ocor_development_plan.py`
  dalla riga 2524 e assestamento consueto dei due file di piano.
- Restano invariati tutti i gate, workflow, timeout, limiti, cadenza,
  conferma di teardown, criteri di selezione e isolamento, sigilli,
  input normativi e claim. Autocontrollo completo e tutte le fasi
  ordinarie, inclusa verifica di altro fornitore e CI sull'HEAD esatto.

## Opzioni

1. **Correzione coordinata nella stessa unità.** Applicare tutti i vincoli comuni in REM-0073, separando i commit per dati di campagna e osservazione dello stack. Una sola coppia di riqualifiche sul risultato finale. Stima di tre iterazioni aggiuntive, con più superfici da esaminare insieme.
2. **Separare il lavoro preesistente sullo stack.** Applicare in REM-0073 i vincoli comuni solo a generatore, profilo, JUnit e prova dei guard con relativi test, inversione e riqualifiche. Per i soli percorsi preesistenti dello stack ammettere la registrazione delle lacune nell'autocontrollo senza dichiararle superate e differire la loro correzione a una remediation dedicata subito dopo REM-0073 e prima delle campagne G6. Primo identificativo libero verificato, stessi vincoli comuni, ciclo completo, nuova inversione sul supervisore integrato e riqualifiche dei pin effettivi. Stima di due iterazioni aggiuntive per REM-0073 e tre per la nuova unità.

## Raccomandazione

Opzione 1. Le modifiche insistono sullo stesso supervisore e sulle
stesse due riqualifiche. La correzione coordinata conserva l'obbligo
di chiudere ogni lacuna prima della revisione. REM-0074 può proseguire
dal proprio checkpoint. Nessun credito per requisito.

## OCOR-DEV-REM-0073-INPUT-PARITY (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-INPUT-PARITY` (branch `governed/decision-request-rem0073-input-parity`, commit `40a11efbe6009d3d2887ab526d0d1f492c30a2b4`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-INPUT-PARITY.md`, sha256 `ebd832c635d444f84178739c12d75183134236334f6ba6c07a4b806b15fe834d`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
