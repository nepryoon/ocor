# OCOR-DEV-REM-0073-GUARD-SUBTESTS

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Quale prova autorizzare per i sottocasi del solo JUnit dei guard in
`validation-closure`? La decisione OCOR-DEV-REM-0073-SUPERVISOR-INPUTS del
14 dicembre 2026, opzione 1, prescrive totali coerenti e circoscrive
lettori e ingressi. I sottocasi superati sono compresi nel totale di pytest
ma non sono elementi XML autonomi. Per distinguerli da una manomissione
serve una fonte ulteriore, fuori dal perimetro esplicito. Non è ammesso
accettare un totale maggiore sulla sola base del nome del file.

## Riscontro sulla revisione da correggere

Branch `governed/ocor-dev-rem-0073-measured-weights`, commit
`6a30cd4d49b153bedae6b3bf0a788fca3f6d09e5`, base
`ba3547a7916550497f2b8560ba8de5adfb6402b5`. Ciclo 0, iterazione 11
di stima 4. In `.github/workflows/ocor-validation-closure.yml` righe
374–380 il comando dei sette moduli produce `reports/tests/guards_junit.xml`
e `reports/tests/ci_guards.log`, poi invoca `check_junit`.
Riprodotto localmente con Python 3.12.11 e pytest 9.1.1 dal lock.
Il log contiene «1020 passed, 594 subtests passed». Il JUnit ha 1020
identità distinte e tests=1614, errori, fallimenti e skip a zero.
SHA-256 del JUnit `a0f7894e18fa64f4dbef32471d936b09241fe50815f350e187cac79fb6a0a5cd`.
SHA-256 del log del passo `cc408dd49f4b951fb7266548fa3629bc90185c2b626bd0d6cc2ba8659b6af89d`.
Il passo esce con 1 in `scripts/run_qualifying_campaign.py` righe 690 e 844,
`CampaignError: nonqualifying JUnit: incorrect suite or totals`.
PRE-CAMPAIGN-GATE locale con 71 PASS, 1 FAIL e 7 NOT_EXECUTED.

Riproduzione minima, da una directory temporanea vuota con lo stesso ambiente.

```bash
cat >test_counts.py <<'PY'
import unittest

class Counts(unittest.TestCase):
    def test_group(self):
        for i in range(2):
            with self.subTest(i=i):
                self.assertLess(i, 2)
PY
python -m pytest -q -p no:cacheprovider --junitxml=counts.xml test_counts.py
python - <<'PY'
import xml.etree.ElementTree as ET
suite = ET.parse('counts.xml').getroot()[0]
print(suite.get('tests'), len(suite.findall('testcase')))
PY
```

Osservati «1 passed, 2 subtests passed» e `3 1`. Nel modulo
`_pytest/junitxml.py` installato, righe 188–189, 553–556 e 655–670,
il contatore delle chiamate passate alimenta tests. I sottocasi non
hanno un'identità separata nel documento. Non c'è un limite superiore
deducibile dai soli nodi. Il caso con tests=99 e una sola identità
resta obbligatoriamente respinto. Nel runtime non sono emersi usi di
`subTest(` o `subtests.test(` con git grep sotto `ocor-runtime/tests`.

## Vincoli comuni

- Estensione puntuale di SUPERVISOR-INPUTS per il solo JUnit dei guard
  del percorso sopra, nel medesimo change set REM-0073. In ogni altro
  caso, anche per dati identici trasferiti come parte, resta l'uguaglianza
  stretta già introdotta. Nessuna eccezione basata solo sul percorso.
  Invariati tutti i controlli di identità, partizione, selezione, aggregazione,
  esiti, tempi, codifica, duplicati e contenuti. Invariati generatore,
  workflow, immagini, lock, casi e asserzioni esistenti, marcatori e soglie.
- Contratto aggiornato prima del RED nel README del dossier REM-0073.
  In `scripts/run_qualifying_campaign.py` solo il lettore dei guard e
  la sua validazione. In `reports/tests/test_qualifying_campaign_guard.py`
  positivi reali con pytest fissato per zero e più sottocasi e negativi
  per totale falso, sottocaso fallito o saltato, prova assente, corrotta,
  ambigua o estranea, identità diverse e tentativo di riuso per una parte.
  Ripetere il passo integrale del workflow. In
  `reports/tests/test_kind_teardown_observation.py` ammettere i soli nuovi
  frammenti del lettore per posizione, molteplicità e SHA-256, invertendoli
  prima delle prove attuali e ripetendo le controprove storiche.
- Ripetere entrambi gli inventari e le due regressioni complete di 0075
  e REM-0038 con le condizioni di SUPERVISOR-INPUTS opzione 1, ingressi
  misurati, supersession, zero skip, deposito B2 e manifest reversibili.
  Confermare le altre sei triple con le stesse verifiche. Stop per
  ulteriori teste. Solo ammissioni puntuali del dossier nel validatore
  del piano e assestamento dei due file generati. Nessun altro percorso,
  salvo quello esplicito dell'opzione scelta e i file ordinari di stato.
  Nessuna modifica a sigilli, input normativi o claim.
- Dopo il GREEN, autocontrollo completo e tutte le fasi ordinarie,
  compresi gate locali, revisione preventiva, campagna, verifica e CI.
  Restano i limiti vigenti sulle iterazioni e sulle riparazioni.

## Opzioni

1. **Misura del produttore con legame al JUnit.** Ammettere inoltre in `reports/tests/conftest.py` un osservatore pytest che interviene soltanto nella produzione del percorso esatto dei guard e non modifica il marcatore né gli esiti. Contare per identità le chiamate e i report dei sottocasi superati, verificare completamento e assenza di errori, scrivere atomicamente a fine sessione una prova temporanea separata da Git con schema chiuso, identità, conteggi e SHA-256 dei byte finali del JUnit. Eliminare l'eventuale prova precedente all'avvio. Il lettore esige file regolari senza link, corrispondenza del digest e di tutte le identità, e totale uguale a casi più sottocasi provati. Verificare che un cambio della prova o dei byte e un'esecuzione interrotta siano rifiutati. Il pin del conftest è stato trovato in 0075. Stima di due iterazioni per correzione e regressioni.
2. **Riscontro sul log del medesimo passo.** Lasciare invariato il conftest e leggere anche il file regolare `reports/tests/ci_guards.log` prodotto da tee. Richiedere un'unica sessione completa riconoscibile, raccolta, elenco ordinato dei casi passati coincidente con il JUnit e unico riepilogo finale ancorato con conteggi interi distinti di casi e sottocasi. Rifiutare formati non riconosciuti, log troncati, supplementari o con altri esiti. Esigere l'uguaglianza aritmetica esatta. Stima di due iterazioni. Il legame con la sessione dipende dal comando con pipefail e dalla freschezza dei file nello stesso checkout.

## Raccomandazione e impatto

Opzione 1. Il legame con i byte finali e la misura per identità evitano
di interpretare il formato della console. Solo il proseguimento della
qualifica e dell'integrazione di REM-0073 dipende dalla scelta.
REM-0074 può proseguire dal suo checkpoint. Nessuna campagna G6 parte.

## OCOR-DEV-REM-0073-GUARD-SUBTESTS (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-GUARD-SUBTESTS` (branch `governed/decision-request-rem0073-guard-subtests`, commit `b5cb612efea05b59beba37a1b341f6b64a8e3746`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-GUARD-SUBTESTS.md`, sha256 `12def36f0945eec32c5ef0c905f4b10fa763235a8e9f80176d6717a63f36e37e`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
