# OCOR-DEV-REM-0076-S05-GUARD-ADMISSION

Stato `DECIDED_BY_PO`. Livello normativo per il punto 9
di `NORMATIVE-CONFORMANCE-PLAN (2026-10-30)`. Data 2026-12-13.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra, OpenAI.

## Quesito

Quale ammissione esatta autorizzare nei due moduli di test e nel validatore
del piano per attuare `FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10)`
§4 in REM-0076? Il punto 2 di `REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26)`
non comprende questa unità. L'ammissione del nono workflow riguarda REM-0074
e la richiesta distinta `OCOR-DEV-REM-0074-ALIGNMENT-GUARD-ADMISSION`.
Nessuna modifica a quel workflow è proposta qui.

## Inventario riproducibile

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, otto workflow.
Sorgente S05 della PR #599, `521d8fff1aa31f8b33b032a258f70dc2b4bec4d4`,
nove workflow. Anche il WIP di adozione
`3ee41ad10c97a84d8bff81af93f8e1b9f035d1e5` ne ha nove.
Il controllo `check_workflow_pins(GitTree(...))` di
`scripts/validate_alignment_invariants.py`, righe 288–310, produce sulle
tre revisioni le stesse undici chiavi S05 della baseline della PR.
Le ripetizioni nello stesso file contano una volta per chiave.
Ci sono 24 azioni con tag mobile e due runner mobili. S05 è consultivo.

Le sostituzioni proposte riusano le versioni già fissate in
`.github/workflows/ocor-rccad.yml` alla base. Per setup-uv si assume il
pin di RCCAD, delivery e validation, lasciando intatte le due occorrenze del diverso SHA
già presenti in tooling. La misura riguarda i riferimenti del repository.
Non attesta dove puntino oggi i tag esterni.

## Delta esatto

Sotto `.github/workflows/`, sostituire solo il valore a destra di
`uses:` o `runs-on:` nelle righe indicate, senza commenti aggiunti,
senza cambiare indentazione, terminatori o altri byte.

| Valore attuale | Valore proposto |
|---|---|
| `actions/checkout@v4` | `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` |
| `actions/setup-node@v4` | `actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020` |
| `actions/setup-python@v5` | `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065` |
| `actions/upload-artifact@v4` | `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` |
| `astral-sh/setup-uv@v6` | `astral-sh/setup-uv@d0cc045d04ccac9d8b7881df0226f9e82c39688e` |
| `ubuntu-latest` | `ubuntu-24.04` |

### `ocor-auto-merge.yml`

- `ubuntu-latest` alla riga 27.
- SHA-256 prima `c3d90ec2b956ce0e859ec8fec61e9d1cf0458b9c6d6977aefc741b2b36b20b06`.
- SHA-256 dopo `508229518e6a3589fcc5f931e6ed05ec36919f1506ff571399a4d0cb950247ed`.

### `ocor-lld-add-alignment.yml`

- `actions/checkout@v4` alla riga 30.
- `actions/upload-artifact@v4` alla riga 37.
- `ubuntu-latest` alla riga 27.
- SHA-256 prima `c9adf5ac14aefb944e33c6948cf2238b1f6355d4fb744a1fc23ac26ade44e6dc`.
- SHA-256 dopo `e834348cb4be92e7908a18799775330da534d8a872d92eeb074d4498cafda7bd`.

### `ocor-poc-ci.yml`

- `actions/checkout@v4` alle righe 22, 42, 78, 98, 118, 138.
- `actions/setup-python@v5` alle righe 23, 43, 79, 99, 119, 139.
- `astral-sh/setup-uv@v6` alle righe 26, 46, 82, 102, 122, 142.
- SHA-256 prima `9b209460e757a91f809aa1f68064191a5dfa9f5f730a14b574076b64fd27e553`.
- SHA-256 dopo `d976be5042156fe0647918b4186d5cd4bdc820b24188744d0442c3b719c3fca8`.

### `ocor-supply-chain.yml`

- `actions/checkout@v4` alla riga 24.
- `actions/setup-python@v5` alla riga 26.
- `actions/upload-artifact@v4` alla riga 319.
- SHA-256 prima `aab635eafb71a3ad705329b8a44d3eba8c06da5688206bd83bb75d2bef34d30d`.
- SHA-256 dopo `38d3c9790ec6566f75d3f756963aacd17d8c6a70898b2368be931439194ac46a`.

### `ocor-tooling-bootstrap.yml`

- `actions/setup-node@v4` alla riga 28.
- SHA-256 prima `82569251c77873e58fe8e2aa7636ff66cad00e8923bcc15bf6bbf5d3edb5369c`.
- SHA-256 dopo `4d7544d62fd8c95d1956b08eb43217bd36b5543d7c8e68d108bd3b5d5aac34d9`.

## Prove e vincoli

Sulla base, `python -m pytest -q reports/tests/test_kind_teardown_observation.py reports/tests/test_rem0034_secret_registry.py`
ha dato 106 casi e 558 sottocasi passati, zero skip. La prova
`current_baseline_proof()` restituisce le nove impronte storiche.
Per riprodurre la diagnosi leggere i cinque blob della base e formare
in memoria il testo proposto per ciascuno. Verificare entrambi i digest.
Invocare separatamente per ogni file la prova seguente dalla radice.

```python
from reports.tests.test_kind_teardown_observation import current_baseline_proof

def prova(path, testo_proposto):
    try:
        current_baseline_proof({path: testo_proposto})
    except AssertionError as errore:
        assert str(errore) == "Byte drift from 82b71d0: " + path
    else:
        raise AssertionError(path)
```

Tutti e cinque i rifiuti sono stati osservati. Lo stesso testo proposto
non produce finding in `workflow_findings`. Il confronto dei documenti
YAML con BaseLoader conferma che cambiano solo i valori elencati.
Sono misure diagnostiche, senza modifica dei workflow.

- `reports/tests/test_kind_teardown_observation.py` righe 1178–1248
  impone identità in byte verso `82b71d0` dopo i soli delta ammessi.
- In `reports/tests/test_rem0034_secret_registry.py` righe 165–198,
  ripetendo il confronto YAML con `80a97ba` dopo i due assestamenti già
  previsti e il confronto di `normalize_rem0034_secret_scanner` con lo
  stesso originale, entrambi danno uguaglianza sulla base e disuguaglianza
  sul testo proposto di supply-chain. Il blocco dello scanner resta identico.
- L'insieme letterale `extension_paths` di
  `scripts/validate_ocor_development_plan.py`, righe 274–2586, ammette
  quattro dei cinque file. Manca soltanto
  `.github/workflows/ocor-lld-add-alignment.yml`. I due moduli di test
  sono già ammessi.

## Condizioni comuni alle opzioni

Autorizzare solo il delta sopra e nei due moduli di test l'adattamento
dei confronti qui individuati, con i nuovi test. Conservare tutte le
asserzioni e i casi. Prima delle normalizzazioni storiche verificare
obbligatoriamente i byte nuovi per percorso, poi ricostruire gli originali
per le prove storiche. Applicare la stessa verifica anche alle sostituzioni
in memoria della prova corrente. Per i test REM-0034 controllare i pin
sul file effettivo prima dei confronti storici YAML e testuali, usando la
vista ripristinata solo in tali confronti. Eseguire ancora tutti i mutanti
dello scanner. Nessun cambiamento a normalizzazioni o baseline precedenti,
alla verifica dei file aggiunti o rimossi o alla regola di REM-0074.

Nel validatore del piano aggiungere il solo percorso di workflow mancante
e le voci esatte per dossier e depositi dell'unità e delle riqualifiche
necessarie, enumerate nel contratto prima del RED. Assestare i due file
di piano tramite il validatore. Nessun nuovo criterio di ammissione.

## Opzioni

1. **Inversione delle righe con doppia impronta.** Nel primo modulo aggiungere una funzione comune ai due moduli che verifica per percorso il digest proposto e inverte ciascuna sostituzione alla posizione indicata, controllando valore e conteggio. Esigere il digest originale prima di restituire i byte alle prove esistenti. Rifiutare ogni discrepanza. Nessun oggetto Git ulteriore richiesto per la trasformazione. Stima di due iterazioni per l'unità.
2. **Ricostruzione dalla revisione fissa.** Stessi limiti, condizioni e prove. Nella funzione comune leggere con Git i cinque blob dal commit di base completo indicato sopra, verificarne i digest originali e ricostruire in avanti le righe proposte con conteggi e posizioni esatti. Richiedere sia uguaglianza in byte con i file correnti sia digest proposti prima di restituire gli originali. Rifiutare oggetto assente, errore Git o lettura incompleta, con negativi dedicati. Stima di due iterazioni e dipendenza ulteriore dalla storia disponibile in CI.

## Raccomandazione e accettazione

Opzione 1. Le due impronte e i conteggi vincolano anche i byte estranei
alle righe interessate. L'opzione 2 offre lo stesso vincolo ma richiede
che il checkout disponga anche dei cinque oggetti di quella revisione.

Dopo il riallineamento ricontrollare le preimmagini e i pin. Se una
preimmagine cambia, fermare l'applicazione e seguire la regola vigente
per le decision request. Contratto, RED prima del codice e GREEN con S05
senza segnalazioni e con le impronte storiche conservate. Per ogni file
rifiutare ripristino del tag o runner, SHA troncato o diverso, posizione
errata, duplicazione, omissione e modifica di un byte estraneo anche in
commento. Conservare le prove di mutazione della selezione, delle soglie,
del timeout e del codice dello scanner. Verificare errori di lettura,
file aggiunto, rimosso o rinominato. Nessuna eccezione generica per
`uses:`, `runs-on:` o SHA di 40 caratteri.

## Impatto e ordine

Solo REM-0076 attende questa decisione. L'inventario è preliminare.
Le modifiche seguono l'adozione del pacchetto e REM-0075. Fra le 75 teste
selezionate con `select_current_heads`, 0003 fissa poc-ci e 0005, 0050,
0082 fissano supply-chain. Fra le remediation fuori da questo insieme
REM-0037 e REM-0038 citano il primo modulo di test e REM-0038 fissa anche
tooling-bootstrap. Rimisurare tutti gli ingressi alla base effettiva,
incluso il validatore del piano. Per entrambe le opzioni autorizzare
le sole riqualifiche di regressione necessarie per le teste che fissano
i file modificati, con ingressi misurati, nuovi record e supersession.

Restano obbligatori gate locale, revisione preventiva, campagna completa,
verifica indipendente, sigillo e CI sull'HEAD esatto. Restano invariati
i limiti, il ruleset, i permessi, la modalità di S05, le azioni GitHub
riservate al PO, gli input normativi e ogni sigillo storico. Nessun nuovo
DEC. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Disposition del Product Owner

### OCOR-DEV-REM-0076-S05-GUARD-ADMISSION (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-REM-0076-S05-GUARD-ADMISSION`: branch `governed/decision-request-rem0076-s05-guard-admission`, commit `07617401daf7edeaf96bd768667e3d6a111a6d06`, file `reports/development/decision_requests/OCOR-DEV-REM-0076-S05-GUARD-ADMISSION.md`, sha256 `c1d2106fab66c66110482d9c843950a9886dfc559f1cd4ba5f91fcaebf517b0a`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta l'**opzione 1** (inversione delle righe con doppia impronta), con le condizioni comuni della richiesta come scritte nel file e con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`. Come dice la richiesta, le modifiche seguono l'adozione del pacchetto di Fable e l'unità degli strumenti di evidenza (punto 4 di `FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10)`).
2. **Delta.** Solo le sostituzioni della tabella della richiesta, nelle righe e nei cinque workflow elencati, con le impronte di prima e di dopo indicate: valore a destra di `uses:` o `runs-on:`, senza commenti aggiunti e senza altri byte cambiati. Le due occorrenze di `astral-sh/setup-uv` già fissate in `ocor-tooling-bootstrap.yml` restano come sono.
3. **Prova.** Nel primo modulo di test, una funzione comune ai due moduli verifica per percorso l'impronta proposta, inverte ogni sostituzione nella posizione indicata controllando valore e conteggio, ed esige l'impronta originale prima di restituire i byte alle prove storiche. La stessa verifica vale nelle sostituzioni in memoria. Ogni discrepanza è un rifiuto. Nessun oggetto Git aggiuntivo serve alla trasformazione.
4. **Piano.** Nel validatore del piano si aggiungono soltanto `.github/workflows/ocor-lld-add-alignment.yml` e i percorsi esatti del dossier, dei depositi e delle riqualifiche dell'unità, enumerati nel contratto prima del RED. Nessun nuovo criterio di ammissione.
5. **Preimmagini.** Dopo il riallineamento si ricontrollano preimmagini e pin. Se una preimmagine cambia, l'applicazione si ferma e si apre una decision request.
6. **Riqualifiche.** Solo quelle di sola regressione delle teste che fissano i workflow modificati, con ingressi misurati alla base effettiva, nuovi record e supersession.
7. **Invariati.** La modalità consultiva di S05, il ruleset, i permessi, le azioni GitHub riservate al PO, le normalizzazioni e le baseline precedenti, la regola sul nono workflow, i mutanti dello scanner, gli input normativi e ogni sigillo storico.
8. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
