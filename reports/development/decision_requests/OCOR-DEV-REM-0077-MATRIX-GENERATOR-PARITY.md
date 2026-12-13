# OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY

Stato `DECIDED_BY_PO`. Livello normativo.
2026-12-13. Pubblicazione di Codex CLI (OpenAI, gpt-6.3-astra).

## Quesito A. Parità delle assegnazioni

Come mantenere invariati gli 84 task quando la rettifica delle celle
`acceptance_criterion` modifica la classificazione di 16 requisiti?

`MATRIX-ERRATUM-NCP-U14 (2026-11-07)` §2, «Hash e consumatori», prescrive
la fermata se per la parità serve altro oltre agli adeguamenti previsti.
`G7-REVIEW-AND-CANDIDATE-CRITERIA (2026-11-07)` §6 riguarda 0068 e 0069.
`FABLE52-PLAN-STATE-DOC-REFRESH (2026-12-10)` §1 (A1) autorizza il
riallineamento del generatore per riprodurre gli artefatti ma supera
esplicitamente solo la clausola del §6. Qui serve decidere anche come
vincolare l'assegnazione ai task storici, fuori da 0068 e 0069.

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, branch
`governed/ocor-dev-rem-0077-g7-criteria-matrix`, RED
`40318d057a51580223435d6d2e7d83a7b3a610e6`, deposito
`53c50b51f030c0bf066a207999e0c28af7bfbfdf`.
In `scripts/build_ocor_development_plan.py` righe 430–450 e 603–652
sia la scelta del workstream sia quella del task leggono parole del criterio.
Le regole specifiche alle righe 641–652, 666–672 e 740–746 si applicano
dopo la classificazione. La correzione di FR-048 da sola mostra perché
fissare il solo workstream non basta. Resta WS-09 ma il task passa da
0046 a 0047.

## Prova riproducibile

Alla revisione del deposito, dalla radice, il comando
`python -m pytest -q --tb=short reports/tests/test_traceability_matrix_register_parity.py`
produce 9 fallimenti e 4 successi sulla matrice di partenza.
Il test alle righe 41–82 legge per nome le colonne delle sei varianti
di tabella di `ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`.
La proiezione diagnostica usa B1 per il solo confronto. I campi
della matrice su disco restano quelli della base.

La seguente prova usa solo funzioni in memoria. L'output ha SHA-256
`d272b87a52e930292daffce97e0d1cd2da0d562a94f972b41bdbab84d9f7d0c1`.
Il dettaglio è in `reports/assurance/OCOR-DEV-REM-0077-RCCAD/artefacts/matrix-red.json`,
righe 10–145.

```bash
python - <<'PY'
import csv
import json
import runpy
from collections import Counter
from scripts import build_ocor_development_plan as plan

oracle = runpy.run_path("reports/tests/test_traceability_matrix_register_parity.py")
matrix = json.loads(oracle["MATRIX"].read_bytes())["rows"]
register = oracle["expected_rows"]()
backlog = json.loads((plan.PLAN_DIR / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
with (plan.PLAN_DIR / "OCOR_TRACEABILITY_PLAN.csv").open() as source:
    owners = {r["requirement_id"]: r["implementation_task"] for r in csv.DictReader(source)}

def difference(rows):
    changed = {}
    for before, after in zip(backlog, plan.build_tasks(rows), strict=True):
        if before == after:
            continue
        assert {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)} == {"requirement_ids"}
        old, new = (set(t["requirement_ids"]) for t in (before, after))
        changed[before["id"]] = dict(lost=sorted(old-new), added=sorted(new-old))
    return changed

def project(fields):
    return [r | {f: register[r["requirement_id"]][f] for f in fields} for r in matrix]

fields = set(oracle["COLUMNS"])
after = project(fields)
criterion = {"acceptance_criterion"}
changes = difference(after)
assert not difference(matrix)
assert changes == difference(project(criterion))
assert not difference(project(fields - criterion))
affected = sorted({rid for delta in changes.values() for identifiers in delta.values() for rid in identifiers})
for rid in affected:
    assert [t["id"] for t in backlog if t["delivery_gate"] not in {"G6", "G7"} and rid in t["requirement_ids"]] == [owners[rid]]
assert len(affected) == 16 and len(changes) == 14
print(json.dumps(dict(
    changed_fields=Counter(k for a, b in zip(matrix, after) for k in fields if a[k] != b[k]),
    changed_rows=sum(a != b for a, b in zip(matrix, after)),
    changed_tasks=changes, csv_owners={r: owners[r] for r in affected},
    original_matches=True, only_criterion_same_delta=True, other_nine_fields_match=True,
), indent=2, sort_keys=True))
PY
```

La proiezione completa cambia 901 celle in 274 righe. Dei 10 campi
ammessi, il solo criterio riproduce tutta la differenza di 14 task.
Gli altri nove insieme non cambiano alcun task. Cambia soltanto
`requirement_ids` rispetto a `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`.
La colonna centrale coincide per tutti e 16 con `implementation_task`
di `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv`. Le colonne dei task
riportano il suffisso di OCOR-DEV fuori da G6 e G7.

| Requisito | Attuale | Generato dopo rettifica |
| --- | --- | --- |
| FR-046 | 0009 | 0039 |
| FR-047 | 0010 | 0010, 0045 |
| FR-048 | 0046 | 0047 |
| FR-138 | 0039 | 0042 |
| FR-140 | 0050 | 0051 |
| FR-142 | 0009 | 0043 |
| FR-148 | 0039 | 0042 |
| FR-150 | 0034 | 0034, 0048 |
| FR-156 | 0049 | 0040 |
| NFR-014 | 0034 | 0034, 0043 |
| NFR-039 | 0009 | nessuno |
| NFR-045 | 0009 | 0048 |
| NFR-056 | 0048 | 0034 |
| NFR-064 | 0048 | 0036 |
| NFR-070 | 0009 | 0043 |
| NFR-072 | 0045 | 0042 |

### Opzioni del quesito A

A1. **Vincolo puntuale dal CSV (raccomandata).** In `scripts/build_ocor_development_plan.py`,
   nella costruzione di `build_tasks`, sostituire la classificazione per
   parole per i soli 16 identificativi della tabella con il task del CSV
   verificato contro la colonna centrale. Rifiutare assenza, duplicato,
   task inesistente o diverso. Conservare l'ordine di inserimento storico,
   lasciando FR-047, FR-150 e NFR-014 alle regole esplicite esistenti
   senza assegnazione euristica aggiuntiva. Nessun altro nuovo vincolo di
   assegnazione. Si usa il CSV già letto per G7 e si evita che un termine
   del criterio sposti un requisito.
A2. **Allocazione esplicita nel generatore.** Stesso perimetro di A1 e
   stesso ordine storico, con i 16 valori della colonna centrale fissati
   nel generatore, verificati contro il CSV da un test indipendente.
   La classificazione non dipende dalla lettura del CSV per quei valori.
   Il costo è una seconda copia da mantenere.

## Quesito B. Proiezione delle nove priorità composte

Il §2 della decisione sulla matrice richiede `P0`–`P3` nella cella scalare
e parità con il Register. C1 del §3 di `FABLE52-PLAN-STATE-DOC-REFRESH
(2026-12-10)` fissa le nove righe per release e supera il §3 della
decisione sulla matrice. Resta da precisare il singolo valore da esporre
quando le priorità assegnate alle release sono diverse. Per esempio il
Register alla riga 414 dà a NFR-082 P1 per PoC e P0 per MVP.

### Opzioni del quesito B

B1. **Prima release applicabile (raccomandata).** Nelle sole nove righe C1,
   in ordine PoC, MVP, Production, Future, usare il primo valore applicabile
   come cella scalare di JSON e Markdown. FR-032, FR-035, FR-036, FR-037
   e FR-038 danno P0, FR-048 dà P2, NFR-082, NFR-083 e NFR-087 danno P1.
   Il valore descrive la prima release prevista senza anticipare i vincoli
   delle successive.
B2. **Massima severità.** Usare per le stesse nove celle il minimo
   indice numerico tra le release applicabili. NFR-082, NFR-083 e NFR-087
   danno P0. Gli altri sei valori coincidono con B1. Il riepilogo è più
   conservativo ma non identifica il livello della prima release.

## Prove, limiti e impatto

In entrambi i casi B conservare i valori letterali originali del Register
e tutte le priorità per release in
`reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix_ERRATA.md`. Precisare
la convenzione nell'erratum e nel test. Il riepilogo non attribuisce
credito. Per la release di interesse valgono il Register e la tabella C1
anche in `scripts/validate_runtime_evidence.py` (righe 127 e 525) e nel
futuro ledger di 0067. Coprire assenza e alterazione della tabella.

Per entrambe le scelte A, ammettere solo la correzione indicata e le
prove in `reports/tests/test_traceability_matrix_register_parity.py`,
con indice inverso e digest di piano. Verificare RED prima della modifica,
poi corrispondenza completa degli 84 task, ordine compreso, DAG e contesto
con `reports/tests/test_backlog_generator_reality_parity.py` invariato.
Verificare ciascuna assegnazione, i duplicati e le omissioni, la parità
delle 285 righe, la conservazione dei campi protetti e la ripetibilità
di JSON, Markdown ed erratum. La matrice interessata è
`reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json` e la copia
`reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.md`.
Nessuna rigenerazione del piano da CLI. Nessuna modifica a CSV,
backlog rispetto al WIP G7, Register, guard esistenti, workflow, soglie
o sigilli. Restano le riqualifiche, la revisione, la campagna completa,
la verifica indipendente e la CI.

Attende solo la rettifica e la qualifica di OCOR-DEV-REM-0077.
Restano eseguibili i lavori indipendenti. Nessun nuovo DEC.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Disposition del Product Owner

### OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY`: branch `governed/decision-request-rem0077-matrix-generator-parity`, commit `b1244028e832ceffe221e014f61f694002a210c3`, file `reports/development/decision_requests/OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY.md`, sha256 `65141f0aff62cee994d85b7b7994f41e4e41f707f0cd90528fb95d452e24d49e`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta **A1** per il quesito A e **B1** per il quesito B, come scritte nel file, con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`.
2. **A1, vincolo puntuale dal CSV.** In `build_tasks` di `scripts/build_ocor_development_plan.py`, per i soli sedici requisiti della tabella della richiesta, il task viene da `implementation_task` di `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv`, verificato contro la colonna centrale della tabella. Assenza, duplicato, task inesistente o diverso sono un errore. L'ordine d'inserimento storico resta; FR-047, FR-150 e NFR-014 restano alle regole esplicite esistenti. Nessun altro vincolo di assegnazione. Il backlog generato coincide con `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json` per tutti gli 84 task, ordine e DAG compresi. Se la rettifica delle celle cambia l'assegnazione di un requisito fuori dai sedici, ti fermi e apri una decision request, come dice `MATRIX-ERRATUM-NCP-U14 (2026-11-07)` §2.
3. **B1, cella scalare delle nove priorità composte.** Nelle sole nove righe di C1 di `FABLE52-PLAN-STATE-DOC-REFRESH (2026-12-10)`, la cella scalare di JSON e Markdown porta il valore della prima release applicabile, nell'ordine PoC, MVP, Production, Future. I valori letterali del Register e tutte le priorità per release restano nell'erratum. La cella scalare non dà credito e nessun controllo la usa come soglia: per ogni release valgono il Register e la tabella di C1.
4. **Invariati.** CSV, backlog, Register, guard esistenti, workflow, soglie, sigilli; nessuna rigenerazione del piano da riga di comando.
5. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
