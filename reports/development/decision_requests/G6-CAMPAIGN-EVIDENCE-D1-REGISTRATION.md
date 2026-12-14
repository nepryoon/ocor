# G6-CAMPAIGN-EVIDENCE-D1-REGISTRATION

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex gpt-6.3-astra (OpenAI), designazione ASTRA-63.

## Quesito

Quale change set può effettuare la registrazione di D1 e portare in main il
file di G6-CAMPAIGN-EVIDENCE-STANDARD con la disposition del PO del 14 dicembre
2026? I punti 8 e 10 incontrano tre vincoli distinti. Restano sospesi solo
l'allineamento D1 e il deposito del file della PR #992 su main. La decisione
del PO su A1, B1 e C1 resta in vigore. REM-0073 può proseguire.

## Prove riproducibili

Base `440e9e5bce950ffb3dc049224a8bdc8ab46074b4`. Dalla radice del repository
con la storia di main, eseguire il seguente controllo in sola lettura.

```python
import json
from scripts.classify_pull_request_ci_route import DiffEntry, classify_entries
from reports.tests.test_normative_conformance_register import resolved_entries, STATUSES
p = "reports/development/NORMATIVE_CONFORMANCE_REGISTER.json"
with open(p, encoding="utf-8") as source:
    register = json.load(source)
print(classify_entries([DiffEntry("M", p, old_mode="100644", new_mode="100644")]))
print(sorted(STATUSES), len(resolved_entries(register)))
```

- Il classificatore restituisce `('full', 'outside_closed_list')`. L'elenco
  chiuso di `scripts/classify_pull_request_ci_route.py` alle righe 35–43 non
  include il registro. La riga 161 rifiuta anche un diff misto di stato e richiesta.
- `reports/tests/test_normative_conformance_register.py` alle righe 35 e 202
  ammette solo `DECISION_REQUIRED`, `DEFERRED_BY_PO`, `IN_REMEDIATION`,
  `OPEN` e `REFUTED`. Il calcolo alle righe 117 e seguenti riconosce 81
  risoluzioni e considera soltanto voci in `IN_REMEDIATION`. Nessuno stato
  di risoluzione esplicita è ammesso. La modifica richiede un nuovo oracolo.
- Sul merge locale `ced623b4d12eb432c07fc882420742551fda876c` della PR #992
  con la base indicata, prima della disposition, il solo file aggiunto è
  `reports/development/decision_requests/G6-CAMPAIGN-EVIDENCE-STANDARD.md`.
  Il comando `python scripts/validate_ocor_development_plan.py --base-ref origin/main --authorized-extension`
  ha dato 36 PASS, 2 NOT_EXECUTED e 1 FAIL. La riga
  `authorized planning-only diff` rifiuta esattamente quel percorso. Per
  riprodurre dopo un avanzamento di main usare come base lo SHA della base
  indicata. Il controllo è obbligatorio in `ocor-tooling-bootstrap.yml`.

## Opzioni

1. **Unità governata con CI completa e risoluzione esplicita provata.** Autorizzare un'unità dedicata prima delle campagne G6. Ammettere nel validatore del piano i soli percorsi mancanti del file della PR #992, del registro, di `reports/tests/test_normative_conformance_register.py` e dei depositi esatti enumerati nel contratto prima del RED, con assestamento dei due file di piano. Nel test e nel registro aggiungere `RESOLVED` con il riferimento `remediation_record` già previsto. Per ogni voce in tale stato esigere tutte le prove attuali di `resolved_entries` e rifiutare record mancante, alterato, non sigillato, senza GO, HEAD estraneo, task diverso o ID assente. Conservare il calcolo per le voci in `IN_REMEDIATION`. Rimisurare l'insieme alla base e verificare che lo stato esplicito corrisponda esattamente alle risoluzioni provate, a contenuto invariato. Integrare il file della PR #992 con la disposition. Eseguire le sole riqualifiche dei pin misurati con supersession, revisione preventiva e verifica indipendente. Nello state sync immediatamente successivo allineare gli elenchi e chiudere le due registrazioni del punto 8 con le prove delle integrazioni. Lasciare intatto il classificatore.
2. **Conservare la risoluzione calcolata.** Superare solo la scrittura dello stato risolto nel registro e mantenere il calcolo e il test attuali. Autorizzare una modifica governata del piano per il solo percorso della richiesta della PR #992 con assestamento, verifiche e CI completa, poi eseguire nello state sync gli altri due allineamenti del punto 8. Chi legge il solo registro continuerà a vedere le voci in lavorazione.

## Raccomandazione e impatto

Raccomando l'opzione 1. Rende leggibile la risoluzione e la vincola alle
stesse prove del programma. Richiede un'unità in più. Nessun cambiamento
a soglie, contratti pubblici, backlog, workflow, input normativi o sigilli.
Nessun credito per requisito. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED,
PoC e Production NO-GO.

## G6-CAMPAIGN-EVIDENCE-D1-REGISTRATION (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `G6-CAMPAIGN-EVIDENCE-D1-REGISTRATION` (branch `governed/decision-request-g6-campaign-evidence-d1-registration`, commit `9af75f5c9cf8393e273f700a4a20cfa46729dc63`, file `reports/development/decision_requests/G6-CAMPAIGN-EVIDENCE-D1-REGISTRATION.md`, sha256 `bcc1d2c39205a462599434a0b79c21108a142fd7e70c5acc1bee38933bc930a7`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
