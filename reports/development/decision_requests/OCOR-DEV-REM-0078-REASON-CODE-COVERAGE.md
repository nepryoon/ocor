# OCOR-DEV-REM-0078-REASON-CODE-COVERAGE

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-13.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale riallineamento di NCR-TESTS-004 ammettere per chiudere le dieci
voci di NCP-U15 senza attribuire una transizione FSM ai rifiuti che
precedono la creazione dell'istanza?

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, contratto di REM-0078
in `reports/assurance/OCOR-DEV-REM-0078-RCCAD/README.md` a
`07cc442fdbfc29dfe1c33af523f299f2fbccd3a7`.
In `reports/development/NORMATIVE_CONFORMANCE_REGISTER.json` righe
23491–23853, NCP-U15 impone di produrre i codici. Alla riga 23754
`existing_tests_to_realign_or_adapt` è vuoto. Il punto 5 di
NORMATIVE-CONFORMANCE-PLAN (2026-10-30) richiede una decisione per
riallineare un test esistente fuori elenco.

## Due vincoli del medesimo controllo

Il modulo `ocor-runtime/tests/tasks/test_ocor_dev_rem_0060.py` presenta due vincoli.

- Righe 685–723 e 851–880. Una coppia coperta presente in
  `KNOWN_DIVERGENCES` fa fallire la prova per eccezione obsoleta.
  La prova precedente richiede che ogni voce riferita sia ancora OPEN.
  Alla base le coppie scoperte sono esattamente le 32 eccezioni
  (C2 2, C5 2, C6 20, C7 5, C8 3), su dieci voci. Con copertura
  completa e mappa invariata, la differenza contiene 32 elementi.
  Un passaggio a IN_REMEDIATION viola anche il primo controllo.
- Righe 425–426, 547–550, 607–611, 851–858. Il criterio B2 di
  NCP-U12-UNPRODUCED-REASON-CODES del 2026-11-10 richiede il campo
  reason_code della transizione per i codici C6 allora asseriti solo
  come causa. Il filtro effettivo si applica a tutto C6. Per NCR-C6-015,
  `ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md`
  riga 2753 impone Violation e Audit Record correlati e vieta proprio
  la creazione di un'istanza e di una transizione. La sonda AST mostra che
  il campo dell'errore non ottiene credito mentre una chiave letterale
  in un dizionario estraneo può sembrare un record. Nessuno dei due
  risultati prova l'origine del dato.

## Riproduzione

Dalla radice della base, nell'ambiente Python del runtime, il comando
seguente misura la differenza e distingue la sola forma delle asserzioni.
I frammenti sono dati per il parser. Non eseguono azioni e non qualificano
alcun comportamento.

~~~bash
PYTHONPATH=ocor-runtime/tests/tasks:ocor-runtime/src ocor-runtime/.venv/bin/python - <<'PY'
import ast
import test_ocor_dev_rem_0060 as t
holes = {(c, k) for c, k, _, _ in t._uncovered()}
assert holes == set(t.KNOWN_DIVERGENCES)
print(len(holes), len(set(t.KNOWN_DIVERGENCES.values())))
for code in ("SCHEMA_VIOLATION", "CONTRACT_REJECTED"):
    for expr in ("error.reason_code", 'violation["reason_code"]'):
        text = ("from ocor_runtime.c6.engine import GovernedActionEngine\n"
                "def test_probe(error, violation):\n    assert GovernedActionEngine\n"
                f"    assert {expr} == '{code}'\n")
        rows = t._scan_module(ast.parse(text), "probe.py", ["c6"])
        print(code, expr, rows[0][-1])
PY
~~~

Attesi 32 e 10, poi False e True per ciascun codice. La prova
`test_a_genuine_gateway_credit_still_makes_the_registered_divergence_stale`
dello stesso modulo riproduce già il rifiuto di una coppia coperta.

## Opzioni

1. **Ritirare le eccezioni a copertura provata e distinguere la pre-ammissione.**
   Autorizzare in REM-0078, nel solo modulo citato, la rimozione dalla
   mappa delle sole coppie di U15 provate sul componente mantenuto,
   contestualmente ai test che le coprono. Al termine mantenere la mappa
   vuota tipizzata e i controlli su voci aperte, codici mancanti ed
   eccezioni obsolete. Aggiungere una prova di completezza indipendente
   che vincoli le 32 coppie iniziali alle rispettive dieci voci e richieda
   copertura integrale a chiusura. Nelle funzioni di scansione e di
   attribuzione del credito delle righe 607–664 e 851–858 distinguere
   solo le due coppie C6 di NCR-C6-015. Per esse richiedere uguaglianza
   diretta del reason_code del rifiuto di SubmitProposal e riscontro sul
   record di violazione e sull'audit correlati allo stesso tentativo,
   con verifica dell'assenza di istanza e transizioni. Per gli altri
   codici C6 conservare il vincolo FSM. Nuove prove RED e GREEN nel
   modulo di U15, con negativi per causa sola, record estraneo,
   correlazione errata, audit assente, transizione indebita, eccezione
   obsoleta e codice scoperto. Nessun credito da mera presenza di una
   chiave. Nessun altro cambiamento ai test preesistenti. Stima di
   un'iterazione aggiuntiva di lavoro nel budget corrente.
2. **Conservare la mappa storica e verificare una partizione esplicita.**
   Stessi requisiti della prima opzione per la pre-ammissione, il
   mantenimento del vincolo FSM altrove e le prove negative. Conservare
   invece le 32 coppie come insieme di partenza. Nelle due prove delle
   righe 861–880 e nei relativi aiuti separare le coppie ancora aperte
   dalle coppie coperte con prova diretta nel modulo U15. Verificare
   unione esatta, disgiunzione, stato delle voci, rifiuto di eccezioni
   obsolete e zero residui a chiusura. Una voce che cambia stato senza
   test non riceve credito. Costo stimato di due iterazioni nel budget
   corrente e una seconda rappresentazione permanente da mantenere.

## Raccomandazione e impatto

Raccomando l'opzione 1. Conserva una sola lista di eccezioni attive e
permette di rimuovere ciascuna soltanto insieme alla prova diretta.
In entrambe le opzioni, rieseguire la regressione di 0004 e 0049 se
confermate come teste che fissano il modulo, con ingressi misurati,
nuovi record e supersession. Conservare tutti i casi precedenti,
l'attribuzione HTTP del gateway, le altre regole di scansione e il
controllo del registro. Nessun cambiamento a schemi, contratti pubblici,
workflow, altri test esistenti, soglie, sigilli, inputs o claim.

La richiesta sospende il riallineamento e la chiusura di REM-0078.
Le altre unità indipendenti possono proseguire. NCP-U16 resta dipendente
da U15. Nessuna autorizzazione a introdurre nuove transizioni o a
rendere un rifiuto più permissivo.

## Disposition del Product Owner

### OCOR-DEV-REM-0078-REASON-CODE-COVERAGE (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-REM-0078-REASON-CODE-COVERAGE`: branch `governed/decision-request-rem0078-reason-code-coverage`, commit `ab5d8a6dce68567709747e849f42fa2de2c53419`, file `reports/development/decision_requests/OCOR-DEV-REM-0078-REASON-CODE-COVERAGE.md`, sha256 `92574a47484f9224b61f2c3aa27c096f1995a798497737c4c5062909998538df`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta l'**opzione 1** (eccezioni ritirate a copertura provata e pre-ammissione distinta), come scritta nel file, con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`. NCP-U16 resta dipendente da NCP-U15.
2. **Eccezioni.** In `ocor-runtime/tests/tasks/test_ocor_dev_rem_0060.py` una coppia esce da `KNOWN_DIVERGENCES` solo nello stesso commit dei test che la coprono sul componente mantenuto. A chiusura la mappa è vuota e tipizzata, e restano i controlli su voci aperte, codici mancanti ed eccezioni obsolete. Una prova di completezza indipendente vincola le 32 coppie iniziali alle loro dieci voci e richiede copertura integrale a chiusura.
3. **Pre-ammissione.** Solo per le due coppie C6 di NCR-C6-015 (`SCHEMA_VIOLATION`, `CONTRACT_REJECTED`), come prescrive ADD v1.3 alla riga 2753: uguaglianza diretta del `reason_code` del rifiuto di `SubmitProposal`, riscontro sul record di violazione e sull'audit correlati allo stesso tentativo, assenza di istanza e di transizioni. Per gli altri codici C6 resta il vincolo sulla transizione della FSM. Nessun credito dalla sola presenza di una chiave.
4. **Misura del credito per chiave letterale.** Prima del RED il contratto misura quante coppie già coperte ricevono credito solo da una chiave `reason_code` letterale in un dizionario. Se ce ne sono, le elenca nel dossier e apri una decision request; il loro credito non cambia in questa unità.
5. **Invariati.** Schemi, contratti pubblici, workflow, altri test esistenti, attribuzione HTTP del gateway, soglie, sigilli, `inputs/`, claim. Nessuna transizione nuova e nessun rifiuto più permissivo.
6. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
