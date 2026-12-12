# OCOR-DEV-REM-0074-ALIGNMENT-GUARD-ADMISSION

Stato `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo per il punto 9 di
`NORMATIVE-CONFORMANCE-PLAN (2026-10-30)`. Data 2026-12-12.
Implementatore della pubblicazione e dell'adozione Codex (OpenAI, gpt-6.3-astra).
Pacchetto originale Claude Fable 5.2 (Anthropic).

## Contesto e riproduzione

`PERCORSO-G6 (2026-12-10)` §2b, `FABLE52-REALIGNMENT (2026-11-11)` §§1–3 e
`ADOZIONE-PR599-FABLE52 (2026-11-11)` §§3–5 richiedono l'adozione della PR #599.
Su `governed/ocor-dev-rem-0074-fable52-adoption`, base
`018c04106c8b0094253072518ef7d9ed6a0d1126`, HEAD
`3ee41ad10c97a84d8bff81af93f8e1b9f035d1e5`, i dodici file sono identici a
`521d8fff1aa31f8b33b032a258f70dc2b4bec4d4`. Il ramo originale resta in bozza.
Il contratto è in `reports/assurance/OCOR-DEV-REM-0074-RCCAD/README.md`.
I sedici test del validatore passano. Il piano ha richiesto tredici ammissioni
esatte. Il test di `NCR-PLAN-006` ha richiesto il solo collegamento non normativo
di D01 a `OCOR-DEV-0001` per la protezione dei percorsi. Ora passano tutti e
diciassette. Nessun credito di requisito.

## Quesito A — Insieme dei workflow

`PRE-CAMPAIGN-GATE` su `69f8a1cd2469c7337837f2eef5aebad1a0f7738b` ha dato
55 PASS, due FAIL e sette NOT_EXECUTED. Il collegamento già descritto risolve
il primo FAIL. Il secondo riguarda il passo dei guard di validation-closure
con 14 fallimenti, 648 casi passati e 516 subtest passati. I 14 casi richiamano
la stessa prova `bytes-82b71d0`. La sola aggiunta tra i workflow è
`.github/workflows/ocor-alignment-guard.yml`, righe 1–66, modo Git 100644,
blob `bd16fe7c8c9286b96de0e6efdf4062c33a212f20`, SHA-256
`fe926757a2f13fc3f5ce1a7c2a68b0c79629602ac3ba9ec1a23f70c5d6a851b5`.

Riproduzione sul nuovo HEAD con Python 3.12.11, uscita 1 alla riga 1211.
Il confronto in memoria senza la sola aggiunta restituisce i nove digest
storici degli otto workflow e del supervisore. È una diagnosi senza effetto
sulla prova obbligatoria.

```bash
python -m pytest -q reports/tests/test_kind_teardown_observation.py::GuardBaselineConsolidation::test_the_current_proof_covers_every_workflow_and_the_supervisor
python -c 'from reports.tests.test_kind_teardown_observation import current_baseline_proof as proof; print(proof({".github/workflows/ocor-alignment-guard.yml": None}))'
```

`reports/tests/test_kind_teardown_observation.py` righe 1114–1138,
1178–1248 e 1298–1317 impone l'insieme e i byte della baseline
`82b71d0db410bcdb8124e8ec8a8235631ecfa1fa` con i soli delta ammessi.
`REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26)` §2 non comprende REM-0074.
Il file di guard ha SHA-256
`a60f5176de8cd723c802a50858a845a71ec09e443e04f5a77d2b89b3eb180c68`.
Nessuna delle 75 teste ammesse lo fissa. Nell'inventario esteso lo citano
REM-0037 e REM-0038, esterne al gruppo completato.

### Opzioni del quesito A

A1. **Nono file ammesso solo per identità esatta.** Autorizzare nel solo `reports/tests/test_kind_teardown_observation.py` l'estensione di `current_baseline_proof` e i relativi test. L'insieme atteso è esattamente l'unione degli otto percorsi storici con quello del quesito A. Verificare che il nuovo file sia regolare, senza link, con i byte del digest SHA-256 indicato sopra, anche nelle prove con sostituzioni in memoria. Riportare la sua impronta in un campo separato della prova. Gli otto file e il supervisore mantengono le nove impronte storiche e le normalizzazioni esistenti. RED/GREEN sull'insieme esatto, assenza del nuovo file, rinomina, link, singolo byte alterato anche in commento, workflow supplementare, rimozione o variazione di un workflow precedente. Tutte le asserzioni esistenti rimangono. Stima di un'iterazione tecnica.

A2. **Confronto con due revisioni fisse.** Stesso perimetro, insieme esatto, campo separato, vincoli e prove di A1. Per il solo nuovo percorso confrontare i byte direttamente con il blob della revisione completa di origine `521d8fff1aa31f8b33b032a258f70dc2b4bec4d4`, controllando anche l'identità Git indicata sopra. Oggetto indisponibile o errore Git impediscono il successo e richiedono prove negative dedicate. L'opzione aggiunge una dipendenza dalla storia della PR #599 in ogni checkout. Stima di un'iterazione tecnica.

## Quesito B — Dati illeggibili e tipi del recinto

`FABLE52-REALIGNMENT` §1 conserva i file del pacchetto salvo correzioni chieste
dai controlli del repository. `ADOZIONE-PR599-FABLE52` §3 conserva il senso
del pacchetto. Occorre delimitare la correzione di esiti osservabili del
validatore stesso, prima della revisione. In
`scripts/validate_alignment_invariants.py`, righe 120–197, 384–401, 480–543
e 603–627, la lettura sostituisce byte non decodificabili, le conversioni
perdono distinzioni di tipo e la lettura della baseline accetta forme inattese
o propaga eccezioni. Diagnostica sui soli dati sintetici del modulo originale
`reports/tests/test_validate_alignment_invariants.py` righe 146–199.

```python
import json
from reports.tests.test_validate_alignment_invariants import BASE_FILES, FENCE, Repository, V
for claims in (dict(FENCE, E1=0), dict(FENCE, E1=False), [], dict(FENCE, E1=1)):
    repo = Repository(BASE_FILES, {V.STATE: json.dumps({"claims": claims})})
    try:
        check = V.execute("D02", V.check_claims_unchanged, repo.difference())
        print(V.report([check], {}, {}, {})["status"])
    finally:
        repo.close()
```

Esiti osservati nell'ordine `PASS PASS PASS FAIL`. I due centrali non
provano la parità. Inoltre `DirectoryTree.json` legge `b'{"v":"\\xff"}'`
con sostituzione del byte, `{"v":1,"v":0}` come zero e `{"v":NaN}` come
numero non finito. Con `{"schema":"ocor-alignment-baseline/1","modes":1}`
`load_baseline` propaga `TypeError`. Nessun file reale di stato è stato alterato.

### Opzioni del quesito B

B1. **Correzione locale dei confini di lettura.** Autorizzare un commit successivo all'importazione in `scripts/validate_alignment_invariants.py` e prove aggiuntive in `reports/tests/test_validate_alignment_invariants.py`. Rendere rigorose le letture di directory, oggetti e output Git, baseline, claim, manifest e record letti dai controlli. Distinguere assenza ammessa da errore di lettura. Rifiutare UTF-8 invalido, chiavi duplicate, numeri non finiti, tipi o forme incompatibili prima di conversioni o confronti. Conservare il trattamento dei campi facoltativi validi. Usare gli esiti tipizzati del validatore per errori di dati, I/O e processo, con risorse rilasciate. Un controllo obbligatorio indisponibile impedisce PASS. RED/GREEN per ciascuna classe e percorso, compresi D02 con i due casi centrali rifiutati e D03 con dati illeggibili, e confronto degli esiti e delle chiavi sulla base reale per tutti i controlli. Conservare il comportamento sui dati validi, le modalità, la baseline, il workflow e tutti i test originali. Stima di due iterazioni tecniche.

B2. **Separare la correzione dall'adozione.** Conservare invariati i due file del pacchetto nell'unità. Aprire una remediation preliminare sullo stesso sorgente con il primo ID libero verificato, con tutti i criteri e le prove di B1, stessi due percorsi, contratto, dossier, ammissioni puntuali del piano e ciclo completo. Integrare prima quella correzione, riallineare REM-0074 mantenendo i due file corretti e ricontrollare il delta rispetto alla sorgente. Nessuna integrazione del workflow prima della correzione. Stima di quattro iterazioni tecniche e due cicli di qualifica distinti.

## Raccomandazione

A1 e B1. Un'impronta fissa limita l'ammissione ai byte già esaminati anche
in un checkout senza il commit originale. Le correzioni nel validatore
prima dell'adozione consentono di qualificarlo insieme al proprio workflow.

## Impatto e task bloccati

Solo REM-0074 dipende da questa richiesta. Per tutte le combinazioni,
rimisurare i pin alla base di integrazione. Riqualificare solo le teste
correnti effettivamente coinvolte con ingressi misurati e supersession.
Ammettere nel piano soltanto i percorsi esatti dei dossier, delle prove e
delle eventuali riqualifiche, con assestamento dei due file generati.
Rieseguire il gate locale sull'HEAD finale, poi revisione preventiva,
campagna completa, verifica indipendente, sigillo e CI obbligatoria.
Restano immutati i controlli preesistenti, i timer, i limiti, la selezione,
la partizione, gli input normativi, le evidenze sigillate, i ruoli e le
azioni GitHub riservate al PO. Nessun nuovo DEC. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.
