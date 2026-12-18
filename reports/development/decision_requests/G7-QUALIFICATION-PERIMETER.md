# G7-QUALIFICATION-PERIMETER

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`.

Implementatore di questa pubblicazione: OpenCode, modello SubQ Savant 1.4, fornitore Subquadratic.

Livello della richiesta: normativo. Un quesito sul perimetro della qualifica di G7
rispetto al rilascio che il registro dei requisiti assegna a ciascun requisito, posto da
`PERIMETRO-G7 (2026-12-18)`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`,
runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Contesto

Il backlog chiede a `OCOR-DEV-0067` un registro di 285 righe, ciascuna con evidenza
qualificante, e a `OCOR-DEV-0069` un pacchetto con 285 risultati, mentre il criterio
d'ingresso di G7 nel piano parla dei requisiti P0 e PoC. Il registro dei requisiti
assegna però a 68 dei 285 requisiti una release che non comprende il PoC, e il piano
dopo il PoC assegna a ciascuno di essi una coppia di realizzazione e verifica. Il quesito:
quali requisiti G7 qualifica per il candidato PoC-GO.

## Fatti misurati

F1. Conteggi per `register_release`. Comando:
`python3 -c "import csv,collections; rows=list(csv.DictReader(open('docs/development_plan/OCOR_TRACEABILITY_PLAN.csv'))); c=collections.Counter(r['register_release'] for r in rows); print(len(rows), sorted(c.items()))"`.
Esito: `285 [('Future', 3), ('MVP', 48), ('MVP, Production', 2), ('MVP/Future', 2), ('MVP; subset PoC', 1), ('MVP→Production', 1), ('Ogni release', 1), ('PoC', 192), ('PoC dry-run; MVP completo', 1), ('PoC exit / MVP entry', 1), ('PoC thin slice; MVP completo', 7), ('PoC, MVP', 1), ('PoC, MVP, Production', 11), ('PoC→Production', 2), ('Production', 12)]`.
Riassunto: `PoC` esatto 192; misti che contengono il PoC 25; requisiti senza PoC 68
(`MVP` 48, `Production` 12, `Future` 3, `MVP/Future` 2, `MVP, Production` 2,
`MVP→Production` 1).

F2. Regola dei rilasci misti. Nessuna fonte del repository fissa come si classifica un
rilascio misto ai fini di G7. La sola regola scritta vicina è
`classification_rule` di `docs/development_plan/post_poc/OCOR_POST_POC_REQUIREMENT_ALLOCATION.json`:
«The latest stage owns the single realise and verify pair. Production, Future or Ogni
release selects G11. Otherwise BR selects G8, FR or Funzionale selects G9, and NFR or
Non funzionale selects G10. A release of exactly PoC is out of this plan.». Per quella
regola i 93 requisiti non esattamente PoC (68 senza PoC e 25 misti) hanno una coppia
`realise_task`/`verify_task` post-PoC:
`python3 -c "import json,csv; a=json.load(open('docs/development_plan/post_poc/OCOR_POST_POC_REQUIREMENT_ALLOCATION.json')); rows=list(csv.DictReader(open('docs/development_plan/OCOR_TRACEABILITY_PLAN.csv'))); ids={r['requirement_id'] for r in rows if r['register_release']!='PoC'}; print(len(ids), len(a['requirements']), len({r['requirement_id'] for r in a['requirements']} & ids))"`
dà `93 93 93`. Il registro dei requisiti scrive il rilascio alla lettera:
`PoC thin slice; MVP completo` significa che il PoC copre una fetta sottile e l'MVP il
requisito completo. Nessuna fonte dice se la fetta PoC dei misti si qualifica in G7.

F3. Per ciascuno dei 68 requisiti. La tabella si rigenera a `origin/main` `6ef9c202`
con il comando
`git grep -o -E '(BR|FR|NFR)-[0-9]{3}' origin/main -- ocor-runtime/src ocor-runtime/tests reports/tests reports/evidence | python3 regen_table.py`
e lo script qui sotto, salvato come `regen_table.py` fuori dal repository:

```python
import csv, collections, json, sys
refs = collections.defaultdict(lambda: collections.defaultdict(set))
for line in sys.stdin:
    parts = line.rstrip('\n').split(':', 2)
    if len(parts) != 3:
        continue
    _, path, req = parts
    group = ('src' if path.startswith('ocor-runtime/src') else
             'test' if path.startswith(('ocor-runtime/tests', 'reports/tests')) else
             'evidence' if path.startswith('reports/evidence') else None)
    if group:
        refs[req][group].add(path)
rows = list(csv.DictReader(open('docs/development_plan/OCOR_TRACEABILITY_PLAN.csv')))
alloc = {r['requirement_id']: r for r in json.load(open('docs/development_plan/post_poc/OCOR_POST_POC_REQUIREMENT_ALLOCATION.json'))['requirements']}
reg = collections.defaultdict(list)
for e in json.load(open('reports/development/NORMATIVE_CONFORMANCE_REGISTER.json'))['entries']:
    for rid in e.get('requirement_ids') or []:
        reg[rid].append(e['id'] + ':' + str(e.get('status')))
for n, r in enumerate(rows, 2):
    rel = r['register_release']
    if rel not in ('MVP', 'Production', 'Future', 'MVP/Future', 'MVP, Production', 'MVP→Production'):
        continue
    rid = r['requirement_id']; a = alloc.get(rid, {})
    print('| `%s` | %d | %s | %s | %s / %s (%s) | %d | %d | %d | %s | nessuna |' % (
        rid, n, rel, r['verification_task'],
        a.get('realise_task', '?'), a.get('verify_task', '?'), a.get('gate', '?'),
        len(refs[rid]['src']), len(refs[rid]['test']), len(refs[rid]['evidence']),
        ', '.join(reg.get(rid, [])) or '—'))
```

L'esito del comando sul commit dichiarato è la tabella seguente, riga per riga.
Colonne: `riga CSV` è la riga del file (intestazione esclusa); `Codice`, `Test` ed
`Evidenza` sono il numero di file distinti che nominano il requisito, rispettivamente in
`ocor-runtime/src`, in `ocor-runtime/tests` e `reports/tests`, e in `reports/evidence`;
`Voci registro` sono le voci del registro di conformità con il loro stato; `Unità` sono
le unità non integrate che servono solo a quel requisito: nessuna unità ha un insieme
di requisiti serviti uguale a un solo requisito non PoC.

| Requisito | riga CSV | Release | Task di verifica | Coppia post-PoC (gate) | Codice | Test | Evidenza | Voci registro | Unità |
|---|---|---|---|---|---|---|---|---|---|
| `BR-004` | 5 | MVP | OCOR-DEV-0067 | OCOR-POST-G8-WS01-REALISE / OCOR-POST-G8-WS01-VERIFY (G8) | 0 | 2 | 3 | — | nessuna |
| `BR-017` | 18 | MVP | OCOR-DEV-0067 | OCOR-POST-G8-WS01-REALISE / OCOR-POST-G8-WS01-VERIFY (G8) | 0 | 2 | 3 | — | nessuna |
| `BR-018` | 19 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS13-REALISE / OCOR-POST-G11-WS13-VERIFY (G11) | 0 | 2 | 3 | NCR-PLAN-002:IN_REMEDIATION | nessuna |
| `FR-015` | 34 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS02-REALISE / OCOR-POST-G9-WS02-VERIFY (G9) | 0 | 2 | 0 | — | nessuna |
| `FR-016` | 35 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS09-REALISE / OCOR-POST-G9-WS09-VERIFY (G9) | 1 | 2 | 25 | NCR-C5-002:IN_REMEDIATION | nessuna |
| `FR-017` | 36 | Future | OCOR-DEV-0067 | OCOR-POST-G11-WS13-REALISE / OCOR-POST-G11-WS13-VERIFY (G11) | 0 | 1 | 4 | NCR-PLAN-002:IN_REMEDIATION | nessuna |
| `FR-018` | 37 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS02-REALISE / OCOR-POST-G9-WS02-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-019` | 38 | Future | OCOR-DEV-0067 | OCOR-POST-G11-WS05-REALISE / OCOR-POST-G11-WS05-VERIFY (G11) | 0 | 1 | 4 | — | nessuna |
| `FR-048` | 67 | Future | OCOR-DEV-0067 | OCOR-POST-G11-WS09-REALISE / OCOR-POST-G11-WS09-VERIFY (G11) | 0 | 4 | 10 | — | nessuna |
| `FR-049` | 68 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS02-REALISE / OCOR-POST-G9-WS02-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-052` | 71 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS09-REALISE / OCOR-POST-G9-WS09-VERIFY (G9) | 0 | 1 | 2 | — | nessuna |
| `FR-058` | 77 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 2 | 2 | 7 | NCR-C1-001:IN_REMEDIATION | nessuna |
| `FR-059` | 78 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 1 | 2 | 7 | NCR-C1-001:IN_REMEDIATION | nessuna |
| `FR-063` | 82 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-065` | 84 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS06-REALISE / OCOR-POST-G9-WS06-VERIFY (G9) | 2 | 2 | 18 | NCR-C4-002:IN_REMEDIATION | nessuna |
| `FR-067` | 86 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS11-REALISE / OCOR-POST-G9-WS11-VERIFY (G9) | 0 | 1 | 2 | — | nessuna |
| `FR-072` | 91 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS06-REALISE / OCOR-POST-G9-WS06-VERIFY (G9) | 1 | 2 | 27 | NCR-C5-002:IN_REMEDIATION | nessuna |
| `FR-073` | 92 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-081` | 100 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 1 | 1 | 0 | — | nessuna |
| `FR-084` | 103 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS06-REALISE / OCOR-POST-G9-WS06-VERIFY (G9) | 0 | 1 | 6 | — | nessuna |
| `FR-085` | 104 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 0 | 1 | 1 | — | nessuna |
| `FR-095` | 114 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 0 | 7 | 7 | NCR-C7-006:IN_REMEDIATION | nessuna |
| `FR-109` | 128 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS09-REALISE / OCOR-POST-G9-WS09-VERIFY (G9) | 0 | 1 | 2 | — | nessuna |
| `FR-116` | 135 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS02-REALISE / OCOR-POST-G9-WS02-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-132` | 151 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS07-REALISE / OCOR-POST-G11-WS07-VERIFY (G11) | 0 | 1 | 2 | — | nessuna |
| `FR-135` | 154 | Production | OCOR-DEV-0061 | OCOR-POST-G11-WS10-REALISE / OCOR-POST-G11-WS10-VERIFY (G11) | 0 | 2 | 6 | — | nessuna |
| `FR-137` | 156 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS07-REALISE / OCOR-POST-G11-WS07-VERIFY (G11) | 0 | 1 | 4 | — | nessuna |
| `FR-139` | 158 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 1 | 2 | 7 | NCR-C6-010:IN_REMEDIATION | nessuna |
| `FR-141` | 160 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 0 | 1 | 1 | — | nessuna |
| `FR-142` | 161 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-147` | 166 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS07-REALISE / OCOR-POST-G11-WS07-VERIFY (G11) | 0 | 1 | 2 | — | nessuna |
| `FR-151` | 170 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS07-REALISE / OCOR-POST-G11-WS07-VERIFY (G11) | 0 | 1 | 2 | — | nessuna |
| `FR-152` | 171 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS02-REALISE / OCOR-POST-G9-WS02-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `FR-153` | 172 | MVP/Future | OCOR-DEV-0067 | OCOR-POST-G11-WS11-REALISE / OCOR-POST-G11-WS11-VERIFY (G11) | 0 | 2 | 2 | — | nessuna |
| `FR-158` | 177 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS07-REALISE / OCOR-POST-G11-WS07-VERIFY (G11) | 0 | 1 | 7 | — | nessuna |
| `FR-159` | 178 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 0 | 1 | 1 | — | nessuna |
| `FR-160` | 179 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS11-REALISE / OCOR-POST-G9-WS11-VERIFY (G9) | 0 | 1 | 2 | — | nessuna |
| `FR-165` | 184 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS09-REALISE / OCOR-POST-G9-WS09-VERIFY (G9) | 0 | 1 | 2 | — | nessuna |
| `FR-167` | 186 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS07-REALISE / OCOR-POST-G9-WS07-VERIFY (G9) | 0 | 1 | 1 | — | nessuna |
| `FR-170` | 189 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS06-REALISE / OCOR-POST-G9-WS06-VERIFY (G9) | 0 | 1 | 1 | — | nessuna |
| `FR-171` | 190 | MVP | OCOR-DEV-0067 | OCOR-POST-G9-WS01-REALISE / OCOR-POST-G9-WS01-VERIFY (G9) | 0 | 1 | 0 | — | nessuna |
| `NFR-001` | 194 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS12-REALISE / OCOR-POST-G10-WS12-VERIFY (G10) | 0 | 3 | 5 | — | nessuna |
| `NFR-023` | 216 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS02-REALISE / OCOR-POST-G10-WS02-VERIFY (G10) | 0 | 2 | 0 | — | nessuna |
| `NFR-025` | 218 | MVP | OCOR-DEV-0061 | OCOR-POST-G10-WS10-REALISE / OCOR-POST-G10-WS10-VERIFY (G10) | 4 | 3 | 12 | NCR-C1-001:IN_REMEDIATION | nessuna |
| `NFR-028` | 221 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS06-REALISE / OCOR-POST-G10-WS06-VERIFY (G10) | 0 | 1 | 4 | — | nessuna |
| `NFR-033` | 226 | MVP | OCOR-DEV-0061 | OCOR-POST-G10-WS10-REALISE / OCOR-POST-G10-WS10-VERIFY (G10) | 0 | 2 | 5 | — | nessuna |
| `NFR-039` | 232 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS01-REALISE / OCOR-POST-G11-WS01-VERIFY (G11) | 0 | 1 | 0 | — | nessuna |
| `NFR-041` | 234 | MVP→Production | OCOR-DEV-0067 | OCOR-POST-G11-WS12-REALISE / OCOR-POST-G11-WS12-VERIFY (G11) | 0 | 1 | 5 | — | nessuna |
| `NFR-042` | 235 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS12-REALISE / OCOR-POST-G10-WS12-VERIFY (G10) | 0 | 1 | 6 | — | nessuna |
| `NFR-045` | 238 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS01-REALISE / OCOR-POST-G10-WS01-VERIFY (G10) | 0 | 1 | 0 | — | nessuna |
| `NFR-047` | 240 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS07-REALISE / OCOR-POST-G10-WS07-VERIFY (G10) | 1 | 3 | 8 | NCR-C6-004:IN_REMEDIATION, NCR-C6-010:IN_REMEDIATION | nessuna |
| `NFR-049` | 242 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS11-REALISE / OCOR-POST-G11-WS11-VERIFY (G11) | 0 | 1 | 2 | — | nessuna |
| `NFR-052` | 245 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS11-REALISE / OCOR-POST-G10-WS11-VERIFY (G10) | 0 | 1 | 2 | — | nessuna |
| `NFR-056` | 249 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS11-REALISE / OCOR-POST-G10-WS11-VERIFY (G10) | 0 | 1 | 2 | — | nessuna |
| `NFR-057` | 250 | MVP/Future | OCOR-DEV-0067 | OCOR-POST-G11-WS02-REALISE / OCOR-POST-G11-WS02-VERIFY (G11) | 0 | 1 | 0 | — | nessuna |
| `NFR-058` | 251 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS08-REALISE / OCOR-POST-G10-WS08-VERIFY (G10) | 0 | 1 | 1 | — | nessuna |
| `NFR-060` | 253 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS03-REALISE / OCOR-POST-G11-WS03-VERIFY (G11) | 0 | 1 | 3 | — | nessuna |
| `NFR-061` | 254 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS06-REALISE / OCOR-POST-G11-WS06-VERIFY (G11) | 0 | 1 | 1 | — | nessuna |
| `NFR-064` | 257 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS11-REALISE / OCOR-POST-G10-WS11-VERIFY (G10) | 0 | 1 | 2 | — | nessuna |
| `NFR-066` | 259 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS07-REALISE / OCOR-POST-G10-WS07-VERIFY (G10) | 0 | 1 | 3 | — | nessuna |
| `NFR-067` | 260 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS12-REALISE / OCOR-POST-G10-WS12-VERIFY (G10) | 0 | 1 | 5 | — | nessuna |
| `NFR-070` | 263 | Production | OCOR-DEV-0067 | OCOR-POST-G11-WS01-REALISE / OCOR-POST-G11-WS01-VERIFY (G11) | 0 | 1 | 0 | — | nessuna |
| `NFR-074` | 267 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS11-REALISE / OCOR-POST-G10-WS11-VERIFY (G10) | 0 | 1 | 2 | — | nessuna |
| `NFR-078` | 271 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS07-REALISE / OCOR-POST-G10-WS07-VERIFY (G10) | 0 | 4 | 3 | — | nessuna |
| `NFR-083` | 276 | MVP, Production | OCOR-DEV-0067 | OCOR-POST-G11-WS09-REALISE / OCOR-POST-G11-WS09-VERIFY (G11) | 0 | 2 | 2 | — | nessuna |
| `NFR-084` | 277 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS07-REALISE / OCOR-POST-G10-WS07-VERIFY (G10) | 0 | 1 | 3 | — | nessuna |
| `NFR-085` | 278 | MVP | OCOR-DEV-0067 | OCOR-POST-G10-WS09-REALISE / OCOR-POST-G10-WS09-VERIFY (G10) | 0 | 1 | 2 | — | nessuna |
| `NFR-087` | 280 | MVP, Production | OCOR-DEV-0067 | OCOR-POST-G11-WS11-REALISE / OCOR-POST-G11-WS11-VERIFY (G11) | 0 | 1 | 2 | — | nessuna |

Sintesi della tabella: 68 requisiti, tutti con una coppia post-PoC; 9 hanno almeno un
riferimento in `ocor-runtime/src`, 68 almeno un file di test, 53 almeno un file di
evidenza; 11 hanno voci del registro, tutte `IN_REMEDIATION`. 65 dei 68 hanno
`verification_task` `OCOR-DEV-0067`; `FR-135`, `NFR-025` e `NFR-033` hanno
`OCOR-DEV-0061`, che è già chiuso e la cui evidenza, secondo il punto 3 di
`NORMATIVE-CONFORMANCE-PLAN (2026-10-30)`, non qualifica quei tre requisiti.

F4. Testi che fissano 285 o «ogni requisito approvato» per G7 e per il candidato
PoC-GO, con file e riga:
- `docs/development_plan/OCOR_AUTONOMOUS_EXECUTION_HARNESS.md:40`: «G7 can prepare a PoC-GO candidate only after all 285 mappings … are qualifying and reproducible» (candidato PoC-GO);
- `docs/development_plan/OCOR_AI_FIRST_DEVELOPMENT_PLAN.md:55`: riga G7, «traceable to all P0/PoC requirements», con evidenza «285-row evidence validation» (candidato PoC-GO);
- `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json:17149`: titolo di `OCOR-DEV-0067`, «Close 285-requirement runtime traceability ledger» (candidato PoC-GO);
- `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json:17228`: «The ledger has one row per approved requirement (285)» (candidato PoC-GO);
- `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json:17229`: «for a requirement whose Register release does not include the PoC the row declares «fuori dal profilo PoC», without qualifying evidence» (candidato PoC-GO: già coerente con l'opzione (a));
- `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json:17564` e `:17622`: obiettivo e criterio di `OCOR-DEV-0069`, «285 results» (candidato PoC-GO);
- `reports/development/NORMATIVE_CONFORMANCE_REGISTER.json:18444` e `:18461`: gli stessi testi del backlog copiati nel registro (candidato PoC-GO);
- `scripts/build_ocor_development_plan.py:243`, `:765` e `:1122`: il generatore del piano che li produce;
- `scripts/validate_ocor_development_plan.py:219`: il controllo «285 requirement allocation»;
- `scripts/validate_rccad.py:425`: `AFF-010`, «traceability plan rows are not the 285 requirements of the matrix»;
- `docs/development_methodology/OCOR_DEFINITION_OF_DONE.md:15`: «285 requisiti tracciati» nella condizione `COMPLETE` della piattaforma, che non è il candidato PoC-GO;
- `ocor-runtime/docs/governance_dossier/ARA_DECISION_RECORD_v1.3.md:28`: i 285 requisiti registrati `FULLY_SPECIFIED` a livello di progetto, che non è una qualifica di campagna.

F5. Lavoro che dipende soltanto da requisiti non PoC.
- Campagne di G6: nessuna. Nessuno dei 68 requisiti compare nei `requirement_ids` di `OCOR-DEV-0060`–`0066`:
  `python3 -c "import csv,json; rows=list(csv.DictReader(open('docs/development_plan/OCOR_TRACEABILITY_PLAN.csv'))); nonpoc={r['requirement_id'] for r in rows if r['register_release'] in ('MVP','Production','Future','MVP/Future','MVP, Production','MVP→Production')}; b=json.load(open('docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json')); print({t['id']: sorted(set(t['requirement_ids'])&nonpoc) for t in b['tasks'] if t['id'] in [f'OCOR-DEV-00{n}' for n in range(60,67)]})"`
  dà per ogni task una lista vuota.
- `OCOR-DEV-REM-0077`: nessun lavoro dipende *soltanto* da requisiti non PoC; la rettifica della matrice copre tutte le 285 righe e i criteri di `0068`/`0069` sono di requisiti PoC.
- G7 (`OCOR-DEV-0067`): 65 righe del registro sono di requisiti non PoC. La stima non esiste in una fonte; la base è una riga per requisito (`docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json:17228`), con la coppia post-PoC dichiarata, e oggi manca un'evidenza qualificante per la maggior parte di esse (F3).

## Opzioni

1. **(a) G7 qualifica i requisiti il cui rilascio comprende il PoC, misti compresi per la parte PoC; gli altri restano nel registro con stato esplicito.** Le righe dei 68 requisiti restano nel registro di `OCOR-DEV-0067` con uno stato esplicito di requisito allocato al piano dopo il PoC e non qualificato per il PoC, con la sua coppia realise e verify; il pacchetto di `OCOR-DEV-0069` li dichiara fra i limiti; la condizione `COMPLETE` resta a 285.
2. **(b) Come (a), ma i requisiti non PoC già implementati e con evidenza esistente si qualificano comunque in G7.** Per ognuno di essi G7 produce un caso qualificante oltre a quelli PoC.
3. **(c) Il perimetro vigente di 285 requisiti qualificati.** Tutti i requisiti, compresi i 68 non PoC, ricevono da G7 un'evidenza qualificante.
4. **(d) La soluzione completa come la valuto io.** È (a) resa esplicita: G7 qualifica i 217 requisiti il cui rilascio comprende il PoC (192 esatti più 25 misti, per la parte che il criterio di accettazione del Register definisce a livello PoC); le 68 righe restano nel registro con lo stato esplicito, la coppia post-PoC e il gate, senza casi legati a requisiti; nessun esito del PoC promuove i profili MVP o Production (`BR-012`, riga 69 del Register); la condizione `COMPLETE` della piattaforma resta quella dei suoi 84 task e non cambia.

## Effetti delle opzioni

- **Produttore.** (a) e (d) non cambiano contratti né test: cambiano i criteri di `OCOR-DEV-0067` e la lettura di `OCOR-DEV-0069`. (b) aggiunge casi a G7 per requisiti già implementati. (c) lascia tutto com'è e obbliga G7 a produrre 68 evidenze qualificanti per requisiti fuori dal profilo PoC.
- **Consumatore.** Con (a) e (d) il candidato PoC-GO dichiara i limiti e non usa le 68 righe come evidenza; con (b) può citarne alcune; con (c) pretende di qualificarle tutte, con il rischio di attribuire al PoC esiti che appartengono all'MVP o alla Production (`BR-012`).
- **Lavoro risparmiato o aggiunto.** (a) e (d): 65 righe non qualificate, quindi 65 casi qualificanti in meno in G7, più il lavoro di dichiarazione (la stima non esiste in una fonte; la base è il numero di righe). (b): 68 casi in più in G7 rispetto ad (a), meno quelli già coperti. (c): 68 casi in più in G7 rispetto ad (a), con l'onere di trovare evidenza per requisiti che oggi non ne hanno.
- **Supersessioni.** (a), (b) e (d) cambiano i criteri di `0067`/`0069` e quindi superano i testi del F4 per la parte dei 68; (c) non supera nulla. La condizione `COMPLETE` non cambia in nessuna opzione.

## Raccomandazione

Opzione 1, (a). È la sola che segue il rilascio del Register e `BR-012` senza inventare un perimetro nuovo: (c) tratta come PoC ciò che il Register assegna all'MVP o alla Production, (b) qualifica in PoC requisiti fuori profilo senza un criterio scritto. (d) è la stessa scelta resa esplicita.

## Limiti dell'analisi

Le misure sono del 2026-12-18 sull'`origin/main` `6ef9c202`. Il numero di file che nominano un requisito (F3) è un indicatore di presenza, non una prova di qualifica: non dice se il test esercita il requisito per intero. La classificazione dei rilasci misti non ha una fonte nel repository: la interpretazione di questa richiesta è dichiarata, non è una regola approvata.
