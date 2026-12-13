# OCOR-DEV-REM-0077-RUNNER-PROTECTION

Stato `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo.
2026-12-13.
Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Conflitto su A1

`FABLE52-PLAN-STATE-DOC-REFRESH (2026-12-10)`, punto 1 A1, richiede
che configurazione e nota sulla protezione rispecchino il ruleset.
La clausola «Che cosa non cambia» conserva i test runtime.
Quale modifica puntuale del test di controllo del runner è ammessa
per eliminare la compensazione quando manca la protezione del server?

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, ramo
`governed/ocor-dev-rem-0077-g7-criteria-matrix`, checkpoint
`813948f44e9c4204290c8b686ae7ae544acd2fe8`. La questione riguarda
la protezione del ramo, indipendente dalle assegnazioni della matrice.

- `gh api repos/nepryoon/ocor/rulesets/23412233` restituisce
  `active`, ramo predefinito, zero attori di bypass e i 13 contesti di
  `reports/development/EXECUTION_STATE.json` in
  `latest_ci_evidence.required_checks`. La voce
  `GITHUB-BRANCH-PROTECTION-001` è `RESOLVED_SERVER_SIDE`.
  `gh api repos/nepryoon/ocor/branches/main --jq .protected` dà true.
- `docs/development_plan/OCOR_DELIVERY_RUNNER_CONFIG.json` righe 11–21
  richiede due contesti e dichiara la compensazione attiva.
  `reports/planning/OCOR_COMPENSATING_PROTECTION_MODE.md` righe 5–7
  riporta ancora HTTP 403.
- `scripts/ocor_autonomous_delivery.py` righe 918–929 e 957
  accetta un ramo non protetto se la compensazione è abilitata,
  pendente e non equivalente. Cambiare solo
  `require_branch_protection_for_merge` non chiude questo percorso.
- `ocor-runtime/tests/tasks/test_ocor_dev_0001.py` righe 30–35
  carica la configurazione reale. Le righe 395–403 impongono
  esattamente il dizionario con `enabled=True` e
  `status=EXTERNAL_CONTROL_PENDING`. Il controllo S04 del pacchetto
  di allineamento, `scripts/validate_alignment_invariants.py` righe
  269–285 a `3ee41ad10c97a84d8bff81af93f8e1b9f035d1e5`, segnala
  proprio quello stato quando la protezione risulta risolta.

## Riproduzione

Dalla radice del checkpoint, con l'ambiente di test del progetto,
il primo controllo passa. Il secondo fallisce alla riga 397 con
`AssertionError`, exit 1. Nessuna chiamata di consegna o modifica su disco.
La prova è anche in `reports/assurance/OCOR-DEV-REM-0077-RCCAD/artefacts/satellite-state.json`.

```python
import json,runpy
from pathlib import Path
root=Path.cwd()
mod=runpy.run_path('ocor-runtime/tests/tasks/test_ocor_dev_0001.py')
plan=mod['delivery'].Plan.load(root)
test=mod['test_compensating_mode_is_explicitly_not_server_side_equivalent']
test(plan)
state=json.loads(Path('reports/development/EXECUTION_STATE.json').read_bytes())
required=state['latest_ci_evidence']['required_checks']
print('Current runner',len(plan.config['mandatory_check_contexts']),'required',len(required))
assert set(required)!=set(plan.config['mandatory_check_contexts'])
plan.config['mandatory_check_contexts']=required
plan.config['require_branch_protection_for_merge']=True
plan.config['compensating_protection'].update(enabled=False,status='RESOLVED_SERVER_SIDE')
test(plan)
```

## Perimetro comune

Entrambe le opzioni ammettono solo per questa disposizione la modifica
del test citato e i nuovi casi in `reports/tests/test_ocor_dev_rem_0077.py`.
Configurazione come nella prova, con elenco esatto dei tredici contesti
senza duplicati. Invariati `server_side_equivalent=False`, impronta
di inputs, pattern del coordinatore e ogni altro campo. Aggiornare la
nota con ruleset, data, fonte, lista e controllo dell'HEAD. Nessun
cambio al codice del runner, ai workflow, al ruleset o agli altri test.
Ammettere nel validatore del piano i soli percorsi esatti mancanti
della configurazione, nota e prove, con assestamento dei due file
di piano tramite il validatore.

Prima della modifica, RED sulla configurazione reale. Dopo, GREEN sul
dizionario completo, corrispondenza allo stato e prova di `ci_is_green`
con tutti i contesti completati con successo e, per ciascuno, assenza,
fallimento, skip e stato incompleto. Provare il rifiuto della configurazione
compensativa e della divergenza del digest. Nessuna esecuzione remota del
runner. Conservare casi, identificativi, controlli di isolamento e tutti
gli altri assert. Riqualifica di sola regressione con supersession,
ingressi misurati e depositi testuali delle teste che fissano i file
modificati, senza riscrivere sigilli.

Inventario alla base mediante `select_current_heads` e intersezione
con le chiavi di `inputs` dei 75 record. Zero pin per la configurazione
e la nota. Il modulo di test è fissato da 0004, 0005, 0049, 0050 e 0082,
già interessati da B1. Rimisurare dopo riallineamento e svolgere una sola
riqualifica per testa sull'albero comune. Conservare le regressioni di
0001 e il ciclo completo di REM-0077 con verifica indipendente.

## Opzioni

1. **Vincolare il test alla configurazione effettiva.** Sostituire nel
   dizionario atteso soltanto i valori di `enabled` e `status` con
   `False` e `RESOLVED_SERVER_SIDE`. Il test mantiene il confronto
   integrale sulla configurazione caricata, aggiungendo il controllo
   esplicito di `require_branch_protection_for_merge is True`.
   Stima di una iterazione oltre alle prove comuni.
2. **Conservare anche la verifica storica.** Applicare lo stesso controllo
   alla configurazione effettiva come in opzione 1 e conservare in un
   caso aggiuntivo il confronto integrale di partenza contro la configurazione
   storica, letta come dati dal blob della base con digest verificato.
   Il caso storico non può autorizzare il merge. Richiede anche la
   disponibilità della base in CI. Stima di due iterazioni.

## Raccomandazione e impatto

Opzione 1. Il confronto integrale intercetta la riattivazione della
compensazione e conserva il controllo su ogni altro campo, senza una
dipendenza dalla profondità del checkout. Solo la parte protezione
e la qualifica finale di REM-0077 attendono la decisione.
Nessuna variazione di E1, E2, Verified, dei NO-GO o di inputs.
