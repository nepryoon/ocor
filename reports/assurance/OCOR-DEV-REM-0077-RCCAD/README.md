# OCOR-DEV-REM-0077 — Criteri G7 e rettifica della matrice NCP-U14

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, ciclo 0. Codex
(OpenAI, identificativo gpt-6.3-astra secondo ASTRA-63) è implementatore
di riserva. Stima congiunta di sette iterazioni (3 + 2 + 2).
Il prerequisito NCP-U12 è integrato. PERCORSO-G6 §2c e §3 e
CONTINUITA-OPERATIVA consentono il lavoro indipendente in attesa di
REM-0073–0076. Prima di qualificare, riallineare alle integrazioni
intervenute e rimisurare gli ingressi. I task 0068 e 0069 rimangono
bloccati rispettivamente da 0067 e 0068.

## Matrice di accettazione e oracoli

| Percorso | Caso valido | Rifiuto e oracolo indipendente |
| --- | --- | --- |
| Generatore del piano → backlog → AFF-010 | 0068 riceve cinque casi, 0069 sette. Per ogni requisito il Register v1.1 determina riga, metodo, priorità e release. Il CSV determina il task implementativo. | BR-003 isolato, caso assente, duplicato o fuori ordine devono produrre AFF-010. Confronto indipendente con le dodici ancore, il CSV e i criteri sigillati, parità con il generatore e conservazione dei campi estranei. |
| Register → matrice JSON e Markdown → contesto | 285 righe nello stesso ordine. FR-022 alla riga 112 dà P0, PoC e Ispezione automatizzata. Le sei intestazioni si leggono per nome. | DEC-060 come priorità di FR-022, identificatore duplicato, cella mancante e intestazione ambigua non passano la parità. Oracolo tabellare indipendente, confronto con i byte storici per campi protetti e tracciabilità inversa. |
| Errata → priorità per release → validatore e ledger | Nove casi C1, fra cui FR-036 P0 solo PoC e NFR-083 P1 MVP e P0 Production. | Profilo assente, cella incoerente o alterata non conferiscono credito. Verificare contro la regola del PO e le celle originali. |
| Generatore → piano e stato documentale | 84 task, 28 in G2, 29 onde. Confrontare con il DAG. Testo B1 esatto del PO, stato satellite e protezioni allineati. | Numero o digest errato, variazione fuori dai due blocchi B1, differenza negli altri task o nel CSV devono fallire il confronto. Mypy strict include il generatore. |

Per G7 valgono G7-REVIEW-AND-CANDIDATE-CRITERIA §§1–4 e 6
(7 novembre 2026) e le proposte del record sigillato REM-0046
`d097c0dd86b85ef7e06d760bfc2fde9f44cd7d374b8a86c53b9e188e60be026c`.
Per esempio NFR-092 collega la riga 431 alla verifica delle soglie
relative preregistrate prima del blind run. Una soglia mancante in
NFR-009 impedisce l'approvazione del pacchetto. Il piano descrive le
prove future. Nessun rapporto o pacchetto G7 viene prodotto qui.

MATRIX-ERRATUM-NCP-U14 §2 limita la correzione ai dieci campi derivati
dal Register. L'erratum elenca ogni differenza con riga e valori,
autorità e digest prima e dopo. I nove casi composti seguono
FABLE52-PLAN-STATE-DOC-REFRESH C1. A1 e B1 della stessa decisione
disciplinano piano, protezioni, stato satellite e testi vincolati.
Il generatore del piano si esercita per funzione, senza invocare la CLI.
La rettifica conserva il sigillo storico DEC-209 riferito alla sua base.

## Perimetro e riqualifiche

La prima iterazione copre i due task di
`docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json`, il generatore
`scripts/build_ocor_development_plan.py`, l'estensione AFF-010 in
`scripts/validate_rccad.py`, il nuovo test
`reports/tests/test_ocor_dev_rem_0077.py`, questo dossier e i relativi
hash del piano. In `scripts/validate_ocor_development_plan.py` sono
ammesse solo voci puntuali per i percorsi prodotti. Il validatore
assesta i suoi due file di piano. Il resto del change set richiede
i propri RED prima delle modifiche.

Inventario rimisurato all'head `5d1e169b` dopo l'allineamento a
`origin/main` (`0cb06409`), con `discover_records` e `select_most_recent`
di `scripts/validate_evidence_input_drift.py` e intersezione dei percorsi
con le chiavi di `inputs`: 75 teste ammesse, 1721 ingressi controllati,
19 ingressi divergenti in 10 task, 4 file distinti (`AGENTS.md`,
`ocor-runtime/AGENTS.md`, `ocor-runtime/tests/tasks/test_ocor_dev_0001.py`,
`pyproject.toml`). La riqualifica è di sola regressione con supersession,
misura A1 e depositi B2. Rimisurare prima di ogni intervento.

| Testa corrente da supersedere | Task | File divergenti |
| --- | --- | --- |
| `OCOR-DEV-0003-requalified-rem0076-c2de6863d90f` | `OCOR-DEV-0003` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0004-requalified-rem0073-3227399c5404` | `OCOR-DEV-0004` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0005-requalified-rem0076-c2de6863d90f` | `OCOR-DEV-0005` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0031-requalified-rem0063-partition-alignment-b11b5ad919bc` | `OCOR-DEV-0031` | `ocor-runtime/AGENTS.md` |
| `OCOR-DEV-0049-requalified-rem0073-f2eb177cb05c` | `OCOR-DEV-0049` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0050-requalified-rem0073-3227399c5404` | `OCOR-DEV-0050` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0073-requalified-rem0067-8a2f3a35811a` | `OCOR-DEV-0073` | `pyproject.toml` |
| `OCOR-DEV-0075-requalified-rem0076-c2de6863d90f` | `OCOR-DEV-0075` | `AGENTS.md`, `pyproject.toml` |
| `OCOR-DEV-0079-requalified-rem0073-3227399c5404` | `OCOR-DEV-0079` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |
| `OCOR-DEV-0082-requalified-rem0073-3227399c5404` | `OCOR-DEV-0082` | `ocor-runtime/AGENTS.md`, `test_ocor_dev_0001.py`, `pyproject.toml` |

Le riqualifiche sono la prossima unità di lavoro: record nuovi che
nominano in `supersedes` la testa della tabella, comandi del record
corrente rieseguiti sullo stack, traccia A1 accanto al record e voci nuove
nei manifest. All'head `5d1e169b` il validatore del piano è `PASS`
(37 PASS, 2 NOT_EXECUTED) e `scripts/validate_rccad.py` è
`PASS_LOCAL_PRECHECK`; il gate di deriva resta `FAIL` finché le
riqualifiche non sono depositate. Il vincolo A1 della decisione
`OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY` è attuato: per i sedici
requisiti della tabella il task implementativo viene dal CSV, e il
backlog rigenerato in processo è committato.

Il confronto distinto di `discover_records` e `select_most_recent`
copre 87 gruppi. Fra quelli esterni alle 75 teste, REM-0018, 0022, 0023,
0036, 0037, 0038, 0047, 0053, 0056, 0062 e 0064 citano il validatore
del piano. REM-0037, 0047, 0053, 0056 e 0064 citano anche lo stato del
piano. REM-0047 cita il validatore runtime. Riconciliare le impronte
storiche con la base del diff finale prima della riqualifica.

Restano invariati input normativi, Register, tracciabilità CSV, contratti,
workflow, test esistenti, record sigillati e limiti. Per NCR-GOVERNANCE-002
si applica solo la transizione prevista al completamento della prova.
Prima di integrare servono gate locali, revisione preventiva, campagna,
verifica indipendente, sigillo e CI obbligatoria sull'HEAD esatto.
Rollback mediante revert coordinato e nuova verifica dei digest e della
parità. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.
