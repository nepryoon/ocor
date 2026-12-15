# OCOR-DEV-REM-0073-BOUNDARY-ORACLES

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Contesto e riproduzione

La decisione OCOR-DEV-REM-0073-SUPERVISOR-BOUNDARIES del 14 dicembre 2026,
opzione 1, prescrive l'inversione dei byte prima delle prove storiche.
La richiesta a fa9473ed, righe 147–158, ammette nel guard soltanto le
righe 1178–1243, 1404–1434 e la coda. Nelle due fixture Docker ammette
solo il completamento dei dati con confronto AST delle asserzioni.
Il controllo del passo 16 aveva provato la mutazione della CLI con
`current_guard_failures`. Era incompleto perché non aveva eseguito
l'asserzione diretta sul testo del launcher né confrontato il letterale
dell'asserzione sul nodo. Il passo 17 ha isolato entrambi i vincoli.

Riscontro a `457d03301fb57a1273695ab260365db34e55e3b3` sul branch
`governed/ocor-dev-rem-0073-measured-weights` con Python 3.12.11.

```sh
ocor-runtime/.venv/bin/python -m pytest -q --tb=short reports/tests/test_qualifying_campaign_guard.py reports/tests/test_kind_teardown_observation.py
```

Uscita 1, 655 casi e 760 subtest superati, zero skip, un solo fallimento
alla riga 1659. SHA-256 del log
`5f2ad3642f730ea03c78825a7a2245c5b6e3a116e48132fa420084743e31928b`.
I 61 casi mirati sono verdi. Il caso reale oltre ARG_MAX conserva la
lunghezza cinque del comando e gli argomenti effettivi di pytest.

Controprova da passare su stdin a `ocor-runtime/.venv/bin/python -`.

```python
import ast, hashlib, subprocess, sys
from pathlib import Path
sys.path.insert(0, 'reports/tests')
import test_kind_teardown_observation as k
src = Path(k.CAMPAIGN_PATH).read_bytes().decode()
block = k.REM0063_ARGV_FRAGMENTS[2][0]
old = k.normalize_boundaries(src)
assert old.encode() == subprocess.check_output(['git', 'show', '1cc72bbe:' + k.CAMPAIGN_PATH])
print('bytes', len(block.encode()), 'counts', src.count(block), old.count(block))
print('current', hashlib.sha256(src.encode()).hexdigest())
print('restored', hashlib.sha256(old.encode()).hexdigest())
print('guard', sorted(k.current_guard_failures({})))
print('old-as-input', sorted(k.current_guard_failures({k.CAMPAIGN_PATH: old})))
test = Path('reports/tests/test_qualifying_campaign_guard.py').read_text()
line = test.splitlines()[641]
print('literal', line.strip())
print('same AST', ast.dump(ast.parse(line.strip())) ==
      ast.dump(ast.parse(line.strip().replace("'node-id'", "'a' * 64"))))
```

Uscita con LF finale, SHA-256
`10e07005ee878c34bad114cfb2d87ed5350b4505d1a708f8a0bdea1942f688a0`.

```text
bytes 4141 counts 0 1
current 30ab20e8616284b015c357cc54b7ecee4f967c7bb5ac1c703760babf5a033eb4
restored dc35b05f17fbb2bb4bf83dcfc33cb3303d5d9beccbed2b6ecb7505ba069c31ad
guard []
old-as-input ['bytes-82b71d0']
literal assert all(c[2] == 'node-id' for c in calls if c[:2] == ['docker', 'exec'])
same AST False
```

## Quesito A

Come provare lo spostamento del launcher nel metodo
`Rem0063CiArgvLauncherGuardAdmission.test_every_other_difference_still_fails`
di `reports/tests/test_kind_teardown_observation.py` (righe 1655–1693,
1619–1657 prima del nuovo guard)? Il metodo conta e sposta il blocco
storico sul testo corrente. Quel blocco contiene i due lettori da
sostituire. Presentare al guard il testo già invertito per tutti i
mutanti darebbe un rifiuto anche senza mutazione, come mostra la riga
`old-as-input`. Non si può attribuire credito a un rifiuto per quella
ragione.

### Opzioni del quesito A

A1. **Verificare entrambe le rappresentazioni e mutare il sorgente corrente.** Nel solo metodo citato conservare la ricerca del blocco storico una volta dopo l'inversione a dc35b05f. Sul testo corrente isolare lo stesso intervallo tra gli estremi unici del blocco storico, dai byte iniziali del raise della raccolta fino alla firma inclusa di partition_units. Esigere posizione, SHA-256 fissato e molteplicità uno del blocco corrente. Spostare proprio quel blocco in coda e sottoporre il testo mutato a current_guard_failures. Conservare tutti gli altri mutanti sul testo corrente, con positivo non mutato prima dei negativi. Stima di un passo.
A2. **Ricostruire il blocco corrente per sostituzioni esatte.** Nello stesso metodo e in una funzione in coda partire dal blocco storico, applicare in avanti i soli cinque intervalli della consegna fissati a 457d0330, con verifica dei byte prima e dopo e delle coordinate. Contare e spostare il blocco così ricostruito nel sorgente corrente. Stessi controlli positivi, negativi e storici di A1. Stima di due passi per la seconda trasformazione.

## Quesito B

Come aggiornare il valore atteso nel test di appartenenza del nodo?
In `reports/tests/test_qualifying_campaign_guard.py:629–654` le risposte
usano node-id e foreign-id. Alla riga 642 il confronto richiede proprio
node-id come destinazione di ogni docker exec. Un ID Docker completo
non può uguagliare questa stringa. Il percorso di recupero in
`scripts/observe_kind_teardown.py:212–217` richiede già 64 cifre
esadecimali minuscole. La prova qui è statica, la modifica del nodo
non è iniziata.

### Opzioni del quesito B

B1. **Ammettere la sola sostituzione del dato letterale.** Nelle risposte delle due fixture usare rispettivamente 64 a e 64 b minuscole come ID, con prefisso di 12 nel listato, campi di stato e reti completi e nome estraneo invariato. Alla riga 642 sostituire solo il letterale node-id con la stringa letterale di 64 a. Verificare che l'inversione di quella sola costante restituisca l'AST originale delle asserzioni, con casi e decorator invariati. In coda aggiungere anche la prova che esistono esattamente due exec verso l'ID completo e nessuno verso un nodo estraneo o riavviato. Stima di un passo insieme al RED del nodo.
B2. **Confrontare con il dato di una fixture esplicita.** Nelle sole due funzioni usare gli stessi dati completi di B1, assegnando l'ID a una costante locale distinta per caso. Alla riga 642 usare il nome della costante al posto del letterale e provare meccanicamente il valore, l'assenza di riassegnazioni e l'uguaglianza AST dopo sostituzione inversa. Stessi nuovi casi di B1. Stima di un passo con verifica aggiuntiva del binding.

## Raccomandazione e impatto

Raccomando A1 e B1. Il mutante agisce sul testo realmente eseguito
e il valore atteso per Docker resta indipendente dal produttore.
I due passi possono seguire nello stesso turno, in commit distinti.
Resta bloccato solo il completamento di REM-0073. In ogni opzione
valgono le controprove dei byte, i controlli di identità e riavvio,
le fasi prima e dopo il collegamento alla rete e la prova sullo stack
reale di SUPERVISOR-BOUNDARIES. Restano tutte le altre prescrizioni,
inclusi i due riscontri degli inventari, le regressioni 0075 e REM-0038,
il confronto delle altre sei triple, i limiti, la selezione, i workflow,
la prova v2, le revisioni e la CI. Nessun cambiamento a sigilli o claim.

## OCOR-DEV-REM-0073-BOUNDARY-ORACLES (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-BOUNDARY-ORACLES` (branch `governed/decision-request-rem0073-boundary-oracles`, commit `26b42cc3f5468dbd697841373a5f1d44d8c4727e`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-BOUNDARY-ORACLES.md`, sha256 `b6ac0a9dd659a182c56e96d9777c2a845b03c450b9f81dc3937366a67a3b9f6d`) adottando per il quesito A l'**opzione A1**; per il quesito B l'**opzione B1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
