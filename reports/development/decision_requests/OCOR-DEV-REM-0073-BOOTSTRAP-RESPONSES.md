# OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

In quale unità correggere la validazione delle risposte di provisioning
prima di considerare concluso l'autocontrollo di REM-0073? Il caso
determinante è il rapporto di salute. Con exit code zero e stato esplicito
FAIL del rapporto, il comando di bootstrap può dichiarare PASS.

La decisione OCOR-DEV-REM-0073-OWNERSHIP-INPUTS del 15 dicembre 2026,
opzione 1, primo vincolo comune a 7140b4b7, esclude il provisioning e
limita la correzione alle righe 126–412 della base 641fbcd3 e agli aiuti
necessari alla proprietà. L'autocontrollo richiesto dall'ultimo vincolo,
da SELF-CHECK-CHECKLIST dell'8 novembre 2026, punto 1, e da
NCP-THROUGHPUT-RULES del 5 novembre 2026, punto 1, riguarda il modulo
completo e richiede correzioni prima della revisione. Il quesito
riguarda le risposte che autorizzano l'avvio, indipendenti dal registro
di proprietà. La decisione su attribuzione e rimozione resta applicabile
per intero.

## Riscontro al passo 25, ciclo 0

Su `governed/ocor-dev-rem-0073-measured-weights` a
`a73e149abed4383a044f2a8bd927cfbd18d7670e`, in
`scripts/bootstrap_ci_environment.py`, dal primo byte di
`def provision(` a fine file, SHA-256
`ac0243edc8a2a64c19276420bf36e42f76f5a562854092d475fe2d66a3485f01`,
identico a main `a5d292839ddc22206ac4df5a11e3ec75007d7e34`.
Il difetto precede REM-0073.

- Righe 668–672. Il produttore in `scripts/verify_external_services.py`
  righe 423–438 e 487–489 costruisce undici risposte e accoppia lo stato
  all'exit code. Il consumatore controlla l'exit code in `execute` e
  decodifica il JSON. Non rivalida stato, copertura e unicità alla
  ricezione. L'iniezione discrimina il difetto del consumatore da
  un guasto del produttore. Non è stato osservato un rapporto
  contraddittorio sullo stack reale.
- Righe 625, 639–642 e 656–664. Identità immagine vuota e path booleano
  proseguono, una riga di agente nulla, una voce SVID nulla e una
  risposta senza valore dopo il delimitatore del token sollevano
  rispettivamente TypeError, AttributeError e IndexError fuori dalla
  gestione di main alle righe 675 e seguenti. Questi punti richiedono
  lo stesso confine di lettura. I dati della prova sono sintetici.
- Prova reale separata sul commit del passo, da shell pulita con
  `python scripts/bootstrap_ci_environment.py --execute --timeout 600`.
  Riscontrati undici nomi distinti attesi, tutti READY, 15 container
  stabili e zero residui dopo lo stesso comando con --teardown.
  Nessun credito di qualifica da questo controllo.

## Riproduzione diagnostica

Dalla radice di ciascuno dei due commit usare Python 3.12.11 con
`PYTHONPATH=scripts python -` e il blocco seguente su stdin.
Sono intercettate tutte le operazioni esterne. La coppia di controllo
è il rapporto completo con la lista attesa e la sostituzione di ogni
riga con sé stessa. L'oracolo sulle sostituzioni richiede PASS solo
sulla diagonale. Le altre sostituzioni duplicano un'identità e ne
perdono un'altra. Gli altri casi errati devono produrre BootstrapError.

```python
from contextlib import ExitStack, nullcontext, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import io, json
import bootstrap_ci_environment as b

names = "terminusdb typedb fuseki opa-keycloak openbao spiffe-spire postgresql kafka qdrant temporal seaweedfs".split()
rows = [dict(service=k, status="READY", detail={}) for k in names]
health = json.dumps(dict(status="PASS", services=rows))
agent = '{"agents":[{"id":{"trust_domain":"ocor.test","path":"/agent"}}]}'
svid = '{"svids":[{"spiffe_id":"spiffe://ocor.test/ocor/control-plane"}]}'
cases = [
    ("control", {}), ("null", dict(report="null")),
    ("negative", dict(report='{"status":"FAIL","services":[]}')),
    ("duplicate", dict(report=json.dumps(dict(status="PASS", services=rows[:-1]+rows[:1])))),
    ("degraded", dict(report=health.replace("READY", "DEGRADED",1))),
    ("nonfinite", dict(report=health.replace('{}', '{"n":1e999}',1))),
    ("agent-shape", dict(agents='{"agents":[null]}')),
    ("agent-path", dict(agents=agent.replace('"/agent"', 'true'))),
    ("svid-shape", dict(material='{"svids":[null]}')),
    ("token", dict(token="Token:")),
    ("identity", dict(image=""))]
for i in range(len(rows)):
    for status in ("DEGRADED","UNREACHABLE","NOT_PROVISIONED"):
        alt=rows.copy()
        alt[i]=dict(rows[i],status=status)
        cases.append((f"status-{i}-{status}",dict(report=json.dumps(dict(status="PASS",services=alt)))))
    for j in range(len(rows)):
        alt=rows.copy()
        alt[i]=rows[j]
        cases.append((f"replace-{i}-{j}",dict(report=json.dumps(dict(status="PASS",services=alt)))))
    cases.append((f"omit-{i}",dict(report=json.dumps(dict(status="PASS",services=rows[:i]+rows[i+1:])))))
for label, change in cases:
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        root=Path(tmp)
        ca=root/".ocor/spire"
        ca.mkdir(parents=True)
        for key in ["ca.key","ca.crt"]: (ca/key).touch()
        (root/"Dockerfile").write_text("FROM local\nhash\n")
        outputs={"single stack guard":"", "Fuseki identity capture":change.get("image","sha256:"+"a"*64),
            "SPIRE image UID":"1000:1000","SPIRE token":change.get("token","Token: example"),
            "Fuseki running JVM arguments":"1 java -Xms128m -Xmx1G",
            "Fuseki JVM heap flag probe":"MaxHeapSize = 1073741824",
            "SPIRE attested agent":change.get("agents",agent),"typed service health":change.get("report",health)}
        services=[dict(id="fuseki",build=dict(base_image="local",dockerfile="Dockerfile",
            source_sha512="hash", output_sha256="x")),dict(id="spire-server",image="local")]
        for key,value in dict(validate_locks=[],load_json=dict(services=services),
                acquire=(None,{}),build_context=nullcontext(root),execute_logged=None,
                write_secret_file=root/".ocor/bootstrap.env",prepare_ca=None,replace_env=None,
                run=SimpleNamespace(returncode=0,stdout=change.get("material",svid))).items():
            stack.enter_context(patch.object(b,key,return_value=value))
        stack.enter_context(patch.object(b,"execute",side_effect=lambda r,c,l,t:outputs.get(l,"")))
        try:
            with redirect_stdout(io.StringIO()):
                result=b.provision(root,600)["status"]
        except Exception as exc:
            result=type(exc).__name__
        print(label,result)
```

Stdout identico sui due commit, 176 righe UTF-8 con LF finale,
SHA-256 `bbc4328776237941ab471f96cfac8472348db0c1b559e3507417905311ab90c5`.
I 12 controlli positivi passano. Passano erroneamente 110 sostituzioni
fuori diagonale, 11 omissioni, 33 cambi di stato e sette negativi
singoli. Tre negativi escono con eccezioni non tradotte. Nessun caso
sintetico misura la disponibilità di un servizio.

## Vincoli comuni

- Contratto con matrice e inventario dei consumatori prima del RED.
  Limitare la correzione a `scripts/bootstrap_ci_environment.py`,
  convalida delle risposte di provisioning nelle righe 586–672,
  traduzione degli errori in main e aiuti locali strettamente necessari
  alla loro acquisizione e alla diagnosi. Prima di ogni uso rifiutare
  risposte incoerenti. Validare anche le letture correlate dello stesso
  percorso (lock già validati, ricetta, profilo, UID, CA, heap JVM,
  output dei comandi e diagnostica in caso di guasto). Conservare la
  prova integrale in byte del log di build e la redazione delle
  credenziali. Nessuna modifica alle ricette, alla generazione o ai
  privilegi delle credenziali, a retry, timeout, limiti, ordine dei
  comandi validi, identità attese, immagini o policy. Nessuna modifica
  a produttori esterni, registratore, attribuzione o smontaggio.
- Esigere UTF-8 rigoroso sui dati interpretati, chiavi JSON univoche,
  numeri finiti anche annidati, tipi e forme espliciti prima delle
  conversioni. Risposte CLI con campi indispensabili presenti, univoci e
  non vuoti. ID immagine locale sha256 con 64 cifre esadecimali,
  agente unico del dominio previsto con path valido, risposta SVID
  validata integralmente con identità attesa presente. Preservare
  le estensioni documentate dei produttori. Esigere insieme exit zero,
  rapporto PASS, lista completa con esattamente i nomi del produttore
  una volta ciascuno, ogni riga READY e detail oggetto. Validare secondo
  la forma di ServiceHealth.to_json, senza imporre un nuovo ordine.
  Per i guasti di acquisizione, parsing, tipo o rilascio, BootstrapError
  con diagnosi priva di dati grezzi, FAIL ed exit non zero. Conservare
  l'errore primario anche se fallisce la diagnostica.
- Solo aggiunte in coda a
  `reports/tests/test_qualifying_campaign_guard.py`. RED prima del codice
  e GREEN per tutti i casi qui sopra, incluse le trasformazioni generate,
  ordine permutato, chiavi duplicate, valori annidati illeggibili o non
  finiti, righe extra, avvio e attesa falliti, guasto della diagnostica
  e assenza di dati sensibili. Nessuna operazione dipendente dopo il
  rifiuto. Prova di parità dei comandi su input validi. Prova reale su
  stack effimero con tutti gli undici servizi, heap, identità e teardown
  verificati. Nessun credito dai casi sintetici.
- Ripetere gli inventari alla base effettiva e prima dell'integrazione.
  Fra le 75 teste accettate e le 87 estese a a5d29283 il bootstrap è
  fissato da REM-0038 e il modulo dei test da 0075. Stop su altri pin.
  Per ciascuna unità che li modifica eseguire le due regressioni integrali
  secondo OCOR-DEV-REM-0073-INPUT-DRIFT del 14 dicembre 2026 con ingressi
  misurati, supersession, manifest reversibile, depositi B2 e zero skip.
  In REM-0073 una sola coppia finale agli stessi percorsi e verifica dei
  943 legami delle sei triple conservate. Sole ammissioni puntuali di
  dossier e depositi nel validatore del piano con assestamento consueto.
  Autocontrollo, gate, revisione preventiva, campagna, verifica indipendente
  e CI sull'HEAD esatto. Workflow, casi e asserzioni preesistenti, soglie,
  sigilli, input normativi e claim invariati.

## Opzioni

1. **Correggere il consumatore in REM-0073.** Applicare i vincoli comuni al candidato riallineato. Estendere il contratto in `reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md` e i relativi depositi testuali. Superare il primo vincolo di OWNERSHIP-INPUTS solo per le letture e i rifiuti sopra elencati. Chiudere l'autocontrollo prima della coppia finale di regressioni. Stima di tre iterazioni ulteriori prima della revisione.
2. **Separare la correzione su main.** Prima delle regressioni aprire una remediation con il primo identificativo libero verificato, con i vincoli comuni, dossier proprio e suffisso delle due triple corrispondente alla nuova unità. Integrare dopo verifica indipendente, poi riallineare REM-0073 mantenendo entrambe le convalide, ripetere gli inventari e le prove rispetto ai nuovi predecessori. Stima di almeno cinque iterazioni fra la nuova unità e la ripresa.

## Raccomandazione e impatto

Raccomando l'opzione 1. I due file sono già nel delta da riqualificare.
La correzione protegge l'ammissione della campagna prima che questa
produca risultati, con un solo ciclo di regressioni finali per i due
ingressi. La sospensione riguarda il completamento dell'autocontrollo,
le regressioni finali e le fasi successive di REM-0073. Le altre unità
indipendenti restano eseguibili. Nessun ciclo di riparazione consumato.

## OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES` (branch `governed/decision-request-rem0073-bootstrap-responses`, commit `51a4aacb826664bd14642bbef02f3440c283f22c`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-BOOTSTRAP-RESPONSES.md`, sha256 `a4c853ce10b49ab11645f5a956aaae131746a38a5dc6567d6951015db8881aaf`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
