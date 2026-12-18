# G6-PRE-CAMPAIGN-ORDER

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`.

Implementatore di questa pubblicazione: OpenCode, modello SubQ Savant 1.4, fornitore Subquadratic.

Livello della richiesta: normativo. Un quesito sull'ordine delle unità non ancora
integrate che precedono le campagne di G6, posto da `RIORDINO-G6 (2026-12-18)`.
Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`,
PoC e Production `NO-GO`.

## Contesto

`PERCORSO-G6 (2026-12-10)`, punto 3, vieta di far partire una campagna della lettera h
prima dell'integrazione di tutte le unità delle lettere b–g. `RIORDINO-G6 (2026-12-18)`
chiede se riordinarle per anticipare la prima campagna qualificante, a cominciare da
`OCOR-DEV-0062`. Le misure qui sotto sono prese sull'`origin/main`
`6ef9c202` (2026-12-18) e dicono, unità per unità, da che cosa dipende ciascuna, che
cosa cambia e quanto costa.

Le tredici unità non integrate sono: `OCOR-DEV-REM-0076`, `OCOR-DEV-REM-0077`,
`OCOR-DEV-REM-0078`, `OCOR-DEV-REM-0079`, `NCP-U16`, la vista del mission thread
(`NCP-U17`), la riga di comando e il pacchetto del runtime, le tre unità aperte dalle
decisioni del 2026-12-13 su `OCOR-DEV-0062` (deposito delle evidenze, audit delle tool
call, metadati dei compartimenti), D1, B1/C1 e A1.

## Fatti misurati

F1. Backlog (`docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`): 84 task, 75
in `completed_evidence_tasks`; i task G6/G7 ancora aperti sono `OCOR-DEV-0060` e
`OCOR-DEV-0062`–`0069`. Comando:
`python3 -c "import json; b=json.load(open('docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json')); s=json.load(open('reports/development/EXECUTION_STATE.json')); d=set(s['completed_evidence_tasks']); print([t['id'] for t in b['tasks'] if t['id']>='OCOR-DEV-0060' and t['id'] not in d])"`.
Esito: `['OCOR-DEV-0060', 'OCOR-DEV-0062', 'OCOR-DEV-0063', 'OCOR-DEV-0064', 'OCOR-DEV-0065', 'OCOR-DEV-0066', 'OCOR-DEV-0067', 'OCOR-DEV-0068', 'OCOR-DEV-0069']`.
Nessuna `hard_dependencies` dei task G6/G7 nomina un'unità `OCOR-DEV-REM-*`:
`python3 -c "import json; b=json.load(open('docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json')); print([d for t in b['tasks'] if t['id']>='OCOR-DEV-0060' for d in t['hard_dependencies'] if 'REM' in d])"`
dà `[]`. L'ordine delle unità b–g viene quindi dalle decisioni e dal registro di
conformità, non dal backlog.

F2. Registro di conformità (`reports/development/NORMATIVE_CONFORMANCE_REGISTER.json`).
Comando:
`python3 -c "import json; r=json.load(open('reports/development/NORMATIVE_CONFORMANCE_REGISTER.json')); [print(u, r['plan_units'][u]['estimate_iterations'], sorted({t for e in r['entries'] if e['id'] in r['plan_units'][u]['resolves'] for t in e.get('blocks',[])})) for u in ('NCP-U14','NCP-U15','NCP-U16','NCP-U17')]"`.
Esito: `NCP-U14 2 []`, `NCP-U15 5 ['OCOR-DEV-0060', 'OCOR-DEV-0063', 'OCOR-DEV-0064', 'OCOR-DEV-0065']`,
`NCP-U16 8 ['OCOR-DEV-0060', 'OCOR-DEV-0063', 'OCOR-DEV-0065']`, `NCP-U17 4 ['OCOR-DEV-0063']`.
Tutte e quattro sono `PROPOSED` con `remediation_unit` vuoto. `NCR-GOVERNANCE-002`
(`NCP-U14`) ha `blocks` vuoto.

F3. Branch delle unità, al 2026-12-18. Comando:
`for b in governed/ocor-dev-rem-0077-g7-criteria-matrix governed/ocor-dev-rem-0078-ncp-u15 governed/ocor-dev-rem-0079-fgm-requalification; do git log --oneline -1 $b; git diff --stat origin/main...$b | tail -1; done`.
Esito: `0077` a `6d880b8d`, 22 file, `1610 insertions(+), 102 deletions(-)`;
`0078` a `dcdc88e6` e `0079` a `34676e7f`, entrambi al solo contratto (4 file,
`README.md` del dossier più le due righe di piano e la riga dell'allowlist).
`OCOR-DEV-REM-0076` non ha branch. Il branch di campagna di `0062`,
`task/OCOR-DEV-0062-fgm-11-20-campaign`, è pubblicato su `origin` all'HEAD
`a947e5cf` e aggiunge un solo file,
`ocor-runtime/tests/conformance/fgm/test_fgm_11_20.py`, 3432 righe; il worktree
`.ocor/worktrees/ocor-dev-0062` è pulito a quell'HEAD. I test NFR-006 del branch
stanno alle righe 1513, 1565, 1597, 1696, 1777, 1883 e 1976 di quel file
(`test_fgm_16_positive_…`, `test_fgm_16_negative_…`,
`test_compartment_isolation_of_exact_reads_and_replay`,
`test_provenance_of_foreign_memory_matches_absence`,
`test_graph_walks_of_foreign_memory_match_absence`,
`test_pages_of_foreign_memory_match_absence`,
`test_json_ld_export_of_foreign_memory_matches_absence`).

F4. Ingressi di campagna. Una campagna di G6 esegue il codice e i test del runtime e
i gate del piano; i record di evidenza fissano per hash i file del proprio change set.
Un file che la campagna esegue o che un record fissa è un ingresso: cambiarlo dopo una
campagna produce deriva (`scripts/validate_evidence_input_drift.py`) e una
riqualifica. Non sono ingressi di campagna i soli file di stato e di registro non
letti dalla suite. La colonna «Ingresso» della tabella seguente distingue i due casi.

F5. Stime. Le stime scritte in una fonte sono: `REM-0076` 2 iterazioni
(`FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10)`, punto 4); `REM-0077` 3
(`G7-REVIEW-AND-CANDIDATE-CRITERIA (2026-11-07)`, punto 6) più 2 se nello stesso
change set entra A1 di `FABLE52-PLAN-STATE-DOC-REFRESH (2026-12-10)`; `REM-0078` 5,
`NCP-U16` 8, `NCP-U17` 4 (`estimate_iterations` del registro); riga di comando e
pacchetto 8 (`FABLE52-RUNTIME-PACKAGING-AND-CLI (2026-12-10)`, punto 2).
Per `REM-0079`, le tre unità di `0062`, B1/C1 e A1 nessuna fonte dà una stima: la
stima della tabella è dell'implementatore, e la sua base è indicata riga per riga.

## Unità, dipendenze, file e stime

| Unità | Task G6/G7 che ne dipendono (fonte) | File e componenti | Ingresso | Stima (base) |
|---|---|---|---|---|
| `OCOR-DEV-REM-0076` | Nessuno per nome; tutte le campagne h (PERCORSO-G6 punto 3) | `.github/workflows/ocor-poc-ci.yml`, `ocor-supply-chain.yml`, `ocor-lld-add-alignment.yml`, `ocor-tooling-bootstrap.yml`, `ocor-auto-merge.yml`, più ogni workflow segnalato da S05 | Sì (i workflow eseguono le parti) | 2 (decisione) |
| `OCOR-DEV-REM-0077` | `OCOR-DEV-0068`, `OCOR-DEV-0069` (i loro criteri: G7-REVIEW… punto 6); `NCP-U14` (nessun task) | 22 file del branch `6d880b8d`, fra cui backlog, piano di tracciabilità, `scripts/build_ocor_development_plan.py`, `scripts/validate_rccad.py`, `scripts/validate_ocor_development_plan.py`, matrice JSON/MD, `pyproject.toml`, `AGENTS.md` | Sì (backlog, piano, validatori, test) | 5 (3 + 2) |
| `OCOR-DEV-REM-0078` | `0060`, `0063`, `0064`, `0065` (unione di `blocks`) | reason code di C2, C5, C6, C7, C8; `ocor-runtime/tests/tasks/test_ocor_dev_rem_0060.py`; branch `dcdc88e6` al contratto | Sì (runtime e test) | 5 (registro) |
| `OCOR-DEV-REM-0079` | `OCOR-DEV-0067` (piano, punto 11); `0061` stesso | `ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py`, righe di `0061` e `FR-118` in `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv`, casi nuovi; branch `34676e7f` al contratto | Sì (test e piano) | 3 (nessuna stima in fonte; base: contratto fatto, campagna di riqualifica di `0061` e verifica) |
| `NCP-U16` | `0060`, `0063`, `0065` (righe `NCR-C3-008`, `NCR-C3-009`) | C3, C6, gateway, `docs/OCOR_LLD_v1.1_ADDENDUM_A.md`, test nuovo | Sì (runtime) | 8 (registro) |
| `NCP-U17` | `0063` (riga `NCR-PLAN-007`) | Contratto `ocor-named-query-gateway` 1.2.0→1.3.0, gateway C2, test, dimostrazione SDK | Sì (contratto e runtime) | 4 (registro) |
| Riga di comando e pacchetto | `0065` (`FR-050`, `FR-164`) | `ocor-runtime/pyproject.toml`, `uv.lock`, entry point, risorse del pacchetto, adapter Workload API | Sì (dipendenze e packaging) | 8 (decisione) |
| `0062` — deposito delle evidenze (A1) | `0062`; la regola vale anche sui requisiti condivisi di `0060` e `0061` (decisione A1) | Indice `reports/evidence/G6/<requisito>.json`, `reports/evidence/G6/OCOR-DEV-0062.json`, strumenti e test del deposito | Sì (strumenti e test) | 3 (nessuna stima in fonte; base: strumento più test più campagna) |
| `0062` — audit delle tool call | `0062`; `0060`, `0063`, `0065` usano il runtime dei tool di C8 | `ocor-runtime/src/ocor_runtime/c8/tool_runtime.py`, test | Sì (runtime) | 4 (nessuna stima; base: modifica di runtime più test più campagna) |
| `0062` — metadati dei compartimenti | `0062`; `0060`, `0064`, `0065`, `0066` usano C2/C4 | `ocor-runtime/src/ocor_runtime/c2/gateway.py`, `c4/object_projection.py`, test | Sì (runtime) | 4 (nessuna stima; stessa base) |
| D1 | Nessuno (solo registro e blockers) | `reports/development/NORMATIVE_CONFORMANCE_REGISTER.json`, `reports/development/EXECUTION_STATE.json`, `reports/development/ITERATION_LOG.md` | No (solo stato; il registro è letto dal suo test d'integrità) | 1 (state sync) |
| B1/C1 | Tutte le campagne h (nessuna parte finché la chiave non c'è: G6-CAMPAIGN-EVIDENCE-STANDARD punto 7); `0068` | `scripts/validate_runtime_evidence.py`, `reports/tests/test_runtime_evidence_validator.py`, schema dell'evidenza, chiave Transit e istanza OpenBao persistente (create dal PO), chiave pubblica nel repository | Sì (la firma entra nei record) | 4 (nessuna stima; base: validatore, test, chiave di prova, campagna) |
| A1 | `0060`, `0062`, `0063`, `0064`, `0065`, `0066` (tabella dei requisiti senza soglia e FGM-16 di `0062`) | Workload manifest preregistrato nuovo, test della misura, record; nessuna modifica al runtime | Sì indirettamente (le soglie decidono i controlli), nessun file di runtime cambia | 3 (nessuna stima; base: manifest, misura, richiesta di soglie) |

## Opzioni

1. **(a) Come la descrive RIORDINO-G6.** Prima le unità da cui le misure fanno dipendere un task di G6, con in testa D1 e il contratto di B1/C1 (così la chiave di evidenza si può creare mentre il lavoro procede), poi le tre unità di `OCOR-DEV-0062` e il resto di B1/C1; una sola caratterizzazione A1 sul codice finale di G6; `OCOR-DEV-0062` prima campagna; le unità che servono solo a G7 o al processo dopo le campagne di G6 e prima di quelle di G7.
2. **(b) Come (a), ma con A1 e la decisione sulle soglie divise per campagna.** `OCOR-DEV-0062` parte appena le sue unità sono integrate. Cambia la decisione A1 di `G6-CAMPAIGN-EVIDENCE-STANDARD (2026-12-14)` (una sola caratterizzazione, una sola decisione) e riapre il rischio che un'unità successiva cambi gli ingressi della campagna già eseguita, con riqualifica.
3. **(c) L'ordine vigente di PERCORSO-G6 (2026-12-10).** Le unità seguono l'ordine delle decisioni già scritte, senza riordino.
4. **(d) La soluzione completa come la valuto io.** È (a) resa esplicita: D1; B1/C1; le tre unità di `0062`; `REM-0078`; `NCP-U16`; `NCP-U17`; riga di comando e pacchetto; `REM-0077`; `REM-0079`; `REM-0076`; A1. Le unità a monte di `0062` vengono prima, A1 resta l'ultima, e le unità che toccano backlog e piano (`REM-0077`) vengono dopo quelle che toccano il runtime ma prima di A1.

## Effetti delle opzioni

- **Produttore.** (a) e (d) non cambiano il numero di unità né i loro contratti: cambiano solo l'ordine. (b) divide A1 in più decisioni, quindi cambia la decisione A1 e il numero di fermate; (c) non cambia nulla.
- **Consumatore.** Con (a) e (d) la chiave di firma può essere creata prima e la caratterizzazione A1 misura il codice finale. Con (b) `0062` può partire prima solo nel caso eccezionale del punto 3 di PERCORSO-G6 (tutte le unità b–g rimanenti ferme su una richiesta), e rischia una riqualifica se un'unità successiva cambia gli ingressi della campagna. Con (c) la chiave e la caratterizzazione arrivano quando arrivano.
- **Tempo stimato.** Il cammino fino alla prima campagna è lo stesso in (a), (c) e (d): la somma delle 13 stime, 54 iterazioni, più la decisione sulle soglie di A1; 8 delle 13 stime non hanno una fonte e sono dell'implementatore (F5). (b) può anticipare la prima campagna di `0062` solo nel caso eccezionale, al costo di 4–5 decisioni in più (una per campagna) e di una riqualifica probabile. Fino all'ultima campagna di G6 si aggiungono le sei campagne, `0067`, `0068` e `0069`; la durata di una campagna è limitata dai tetti vigenti (5400 s in locale, 45 minuti per parte in CI) e non si stima in iterazioni.
- **Supersessioni.** (a) e (d) non superano nessuna decisione: rendono esplicito l'ordine che PERCORSO-G6 già consente. (b) supererebbe il punto 2 della decisione A1 di G6-CAMPAIGN-EVIDENCE-STANDARD. (c) non ne supera nessuna.

## Raccomandazione

Opzione 1, (a). È la sola che anticipa la creazione della chiave e la prima campagna di `0062` senza dividere la caratterizzazione A1 e senza aumentare le fermate; (d) è la stessa sequenza resa esplicita e si può adottare al suo posto senza differenze misurate.
