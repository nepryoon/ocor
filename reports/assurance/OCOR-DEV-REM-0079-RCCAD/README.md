# OCOR-DEV-REM-0079 — Riqualifica di OCOR-DEV-0061 con supersession

Contratto prima del RED, ciclo 0, iterazione 1. Base
`018c04106c8b0094253072518ef7d9ed6a0d1126`. Codex di riserva (OpenAI,
identificativo `gpt-6.3-astra` secondo ASTRA-63, effort non esposto).
NORMATIVE-CONFORMANCE-PLAN §3 e §5, PERCORSO-G6 §2g e §3.
NCP-U11 e NCP-U13 sono integrate con `9123a402` e `a20d3028`.
Le sette dipendenze del backlog hanno evidenza accettata. L'inventario
usa solo la base. Il lavoro non avvia le campagne di G6.

## Oracolo e casi

La fonte per i legami è
`ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`,
righe 267–268. Le righe 382–391 di `docs/OCOR_LLD_v1.1.md` fissano
gli scenari, ADD v1.3 righe 3866–3873 distingue i due requisiti e
richiede la campagna completa. Per ogni riga conservare la funzione
positiva e quella negativa, su PostgreSQL, Qdrant e OpenBao reali.
Verificare ciascun legame su entrambe le funzioni. L'ultima colonna
descrive la base, senza attribuire credito ai requisiti elencati.

| FGM | Legami prescritti | Positivo | Negativo | CAMPAIGN alla base |
| --- | --- | --- | --- | --- |
| 01 | FR-118 | Versione tipizzata, provenance e audit per ogni coppia valida | Coppia vietata, marking o owner mancante, nessuna persistenza | FR-131, FR-135 |
| 02 | FR-118 | Ammissione entro i limiti | Campo invalido, classe vietata, scadenza o quota, nessuna scrittura | NFR-025, NFR-033 |
| 03 | FR-118 | Consolidamento con sorgenti immutate e collegate | Scrittura derivata diretta rifiutata | FR-053 |
| 04 | FR-118 | Versione esatta fra run con traccia di influenza | Nessun recupero senza binding autorizzato | FR-115 |
| 05 | FR-119 | Autorità esplicita per progetto o federazione | Nessuna influenza oltre il confine autorizzato | FR-119 |
| 06 | FR-118 | Quattro modalità con policy, rappresentazione e ranking fissati | Rappresentazione non costruita o priva di pin rifiutata | NFR-075 |
| 07 | FR-118 | Ricostruzione deterministica su versione parallela | Versioni miste o marking incompatibili rifiutati | FR-131 |
| 08 | FR-118, FR-119 | Contenuto inerte e taint conservato | Nessuna elevazione o influenza del contenuto in quarantena | FR-113 |
| 09 | FR-118 | Correzione immutabile e replay esatto | Nessuna riscrittura o salto di versione | FR-053 |
| 10 | FR-118, FR-119 | Esclusione da risultato, rank, conteggi, cache e spiegazione | Nessuna riapertura di elementi revocati o dimenticati | FR-119, FR-135 |

**Esempio fino al consumatore.** Per FGM-08 il produttore emette i due
legami, il test dichiara entrambi in ciascuna polarità e il record collega
le due funzioni ai due esiti con i digest dei log. Se manca FR-119
nella sola funzione negativa, rifiutare anche quando l'unione dei requisiti
del modulo è corretta. Provare anche scambio fra righe, duplicazione,
caso mancante, riferimento generico a BR-003, metodo o release errati,
raw assente o alterato, servizio indisponibile e skip. L'oracolo espande
gli intervalli del Register indipendentemente da CAMPAIGN e dal generatore.
Nessuna dichiarazione cumulativa nel docstring del modulo.

## Inventario dei vincoli

- `ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py` righe 94–145
  e 988–1011. Dei 13 legami attuali solo due coincidono con i 12
  prescritti. Mancano nove coppie per FR-118 e FGM-08 per FR-119.
  Il controllo strutturale confronta gli insiemi aggregati con il CSV.
  Mantenere sia il confronto col piano sia il controllo dei nomi e
  delle fixture, aggiungendo l'oracolo per riga e per polarità.
- `scripts/validate_runtime_evidence.py` righe 199–224 e 304–361.
  Soltanto FGM-10 negativo dichiara già il requisito atteso FR-119
  secondo il lettore delle funzioni. Una voce di CAMPAIGN o dell'indice
  inverso non basta. Aggiungere i riferimenti puntuali alle funzioni
  preservando le asserzioni e controllare il diff AST. Conservare le
  verifiche complementari anche quando cambia il credito attribuito.
- `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv` righe 137–138.
  Assegnare FR-118 e FR-119 a 0061 per questa tranche, preservando
  i casi 11–20 di 0062 nel backlog. Righe 154, 218, 226, rispettivamente
  FR-135 (Production), NFR-025 e NFR-033 (MVP), da destinare al ledger
  0067, G7, «fuori dal profilo PoC», senza evidenza qualificante.
  Righe 72, 132, 134, 150 e 268 da risolvere prima del riallineamento
  atomico. FR-053 ha già il caso di 0060. FR-113, FR-115, FR-131 e
  NFR-075 sono gli unici requisiti del profilo PoC senza assegnazione
  nel backlog G6. NFR-075 richiede ispezione e benchmark ripetibile.
- La selezione canonica delle 75 teste trova il modulo solo negli
  ingressi di `OCOR-DEV-0061-requalified-rem0059-636975eaacd7`.
  Nessun pin corrente sugli altri nove percorsi della sonda. Rimisurare
  sul diff effettivo dopo l'allineamento. Il nuovo record deve puntare
  a quella testa se confermata, conservando record e raw storici.
  Inserire nel manifest soltanto i nuovi artefatti. Verificare unicità,
  deriva nulla, E3 e deposito riproducibile, incluso il controllo
  distinto. Il rollback ripristina la base mediante un nuovo commit
  e ricontrolla selezione e manifest.

## Riproduzione diagnostica

Dalla radice alla base, con Python del runtime, eseguire il blocco
seguente. L'esito descrive lo scarto iniziale, senza qualificare i casi.

~~~bash
ocor-runtime/.venv/bin/python - <<'PY'
import ast, json, subprocess
from pathlib import Path
from reports.tests import test_ocor_dev_rem_0046 as oracle
from scripts.validate_runtime_evidence import _declared_requirements
from scripts.validate_current_evidence_head import Store, select_current_heads

root = Path.cwd()
base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
module = "ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py"
tree = ast.parse(Path(module).read_bytes())
rows = oracle.plan_rows()
tasks = oracle.backlog_tasks()
task = "OCOR-DEV-0061"
campaign, = [ast.literal_eval(n.value) for n in tree.body
             if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", None) == "CAMPAIGN"]
functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
pairs = lambda m: {(k, r) for k, ids in m.items() for r in ids}
actual = pairs({k: v[2] for k, v in campaign.items()})
expected = {(k, r) for r in ("FR-118", "FR-119")
            for k in oracle.expand_fgm(oracle.REG[r]["acceptance"]) if k <= "FGM-10"}
assert expected == pairs({c["fgm"]: c["requirement_ids"] for c in tasks[task]["fgm_cases"]})
assert len(rows) == 285 and len(campaign) == 10
print("attuali, prescritte, comuni, mancanti, ulteriori", len(actual),len(expected),
      len(actual & expected),len(expected-actual),len(actual-expected))
declared = []
for k,r in sorted(expected):
    for polarity in ("positive", "negative"):
        fn, = [n for n in functions if n.startswith(f"test_fgm_{k[-2:]}_{polarity}_")]
        if r in _declared_requirements(root, module+"::"+fn):
            declared.append((k,polarity,r))
print("dichiarazioni per funzione",len(declared),declared)
for r,row in rows.items():
    if row["verification_task"] != task and r != "FR-118":
        continue
    assert row["register_release"] == oracle.REG[r]["release"]
    assert row["register_method"] == oracle.REG[r]["method"]
    owners = sorted(t for t,v in tasks.items() if v["delivery_gate"] == "G6"
                    and r in v["requirement_ids"])
    print(r,row["register_release"],row["method_kind"],owners)
heads, errors = select_current_heads(Store(root,base))
assert not errors
print(len(heads),heads[task].identity)
for f in (module,oracle.TRACE_PLAN,oracle.BACKLOG,oracle.REVERSE_INDEX,
          "scripts/build_ocor_development_plan.py","scripts/validate_ocor_development_plan.py",
          "reports/tests/test_ocor_dev_rem_0046.py","reports/evidence/G6/MANIFEST.json",
          "reports/planning/OCOR_PLAN_RUN_STATE.json","reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md"):
    print(f,sorted(t for t,h in heads.items() if f in json.loads(
        Path(h.record.path).read_bytes()).get("inputs",{})))
PY
~~~

## Condizioni di chiusura

Il ciclo completo comprende RED e GREEN, parità con il generatore,
prova dei rifiuti, gate locale, revisione preventiva, campagna completa,
verifica indipendente sull'HEAD esatto, sigillo e CI obbligatoria.
Ogni esito per requisito conserva i campi LLD §7.3 riga 411, il metodo
del Register e il log verificabile. Nessun credito per 0067 prima
dell'integrazione. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED,
PoC e Production NO-GO.
