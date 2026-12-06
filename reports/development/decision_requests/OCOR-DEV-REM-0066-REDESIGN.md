# OCOR-DEV-REM-0066-REDESIGN

Stato: `DECIDED_BY_PO`.
Disposition: opzione 2 di `OCOR-DEV-REM-0066-REDESIGN (2026-12-06)`, decisa per conto del PO, modello `claude-fable-5-2`, effort max. Il file pubblicato a `0eb501900b3d8a25735c182ce77631ac5bf3321b` resta il testo delle opzioni, sha256 `e9a3e858343f855076af62ece4694e38b61b3e2d00d9b27a68142dcffacfa562`, salvo questa riga di stato. Questo commit registra la decisione e non attua gli scanner, il manifesto ne la proiezione. La fetta 1, contratto e oracolo rosso, e sul branch `governed/ocor-dev-rem-0066-state-only-ci`, commit `a63c462c0d7a15294033bc3f96c178805dcdd583`, parent `0425b40e57761b2af562f2da1ef9d44fa559009e`, non emendato. Il testo delle opzioni non cambia. Questo branch non si integra. Claim invariati.

Livello: operativo. Un solo quesito. Nessuna opzione si attua in questa pubblicazione. Nessun commit si aggiunge al branch `governed/ocor-dev-rem-0066-state-only-ci`. Nessun nuovo `DEC-*`. Non si indeboliscono test, soglie, timeout, tetti di campagna, gate né criteri. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

Head di `origin/main` alla pubblicazione: `62d0061a474716b2585cfcd579df53d51d5cb512`.

Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. La pubblicazione non avvia un revisore né un verifier.

## Contesto

`REM-0066-RITORNO-AL-PROGETTO (2026-12-05)` chiude il `repair_cycle` 6 di `OCOR-DEV-REM-0066` e riporta l'unità al progetto. Restano in vigore i punti 2 e 3 di `DECISIONI-AL-PO (2026-11-16)` per il tetto ai cicli. `REM-0066-AMMISSIONE-SCAN (2026-12-05)` e `REM-0066-DEPOSIT-GATE (2026-12-03)` restano in vigore. I commit già pubblicati sul branch dell'unità, a partire da `f692b73b3800037367b21a89973d58328c1b3d1b`, `a8b771970d9ab82a484d0d43b302389728777fcc` e `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0`, non si emendano, non si annullano e non si ribasano. Sono dati del progetto nuovo. Lo stesso vale per `7e93b29cd8afc05aea95c0a0912b0bed5134a67d`, `331bfdb3d9a754dd7f838b0a82ec9c4610589023`, `066eb294c8c500d84f29ee178c27eb85dca18910`, `9fcddede2706a05eac6b7a27024ae148bf7a451f`, `0425b40e57761b2af562f2da1ef9d44fa559009e` e `72c3b31baa0b761452424a199a4af8980e1fd690`.

Fatti ricontrollati sul commit `a8b771970d9ab82a484d0d43b302389728777fcc`, parent `f692b73b3800037367b21a89973d58328c1b3d1b`, albero identico al parent. Nel record `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json` di quel commit:

- `repair_cycle` è 4;
- `preventive_review.reviewed_head` è `b5526837cbc8b288afb1d040208b71b6d8547423`, `request_id` è `OCOR-DEV-REM-0066-b5526837cbc8-pre`, `result` è `NO_BLOCKING_FINDINGS`;
- `roles.preventive_reviewer.request_id` è lo stesso `OCOR-DEV-REM-0066-b5526837cbc8-pre`;
- `pre_campaign_gate.head` e `full_campaign.head` sono `b5526837cbc8b288afb1d040208b71b6d8547423`;
- lo SHA `a8b771970d9ab82a484d0d43b302389728777fcc` compare 0 volte; lo SHA `b5526837cbc8b288afb1d040208b71b6d8547423` compare 18 volte.

`scripts/rem0066_scan_roles.py` a quel commit, righe 16 e 36–86, apre quel record, legge `record["preventive_review"]`, `roles["preventive_reviewer"]`, il file di esito passato con `--outcome`, poi `record["pre_campaign_gate"]["head"]` e `record["full_campaign"]["head"]`, e li confronta con `reviewed_head`. Non contiene uno SHA letterale. Se quei campi concordano con l'esito vecchio, lo stato è `PASS`. Non esiste un esito `NOT_READY`. I blocchi laterali che nominano `331bfdb3d9a754dd7f838b0a82ec9c4610589023` non sono letti.

La citazione `7fdf0cad0cdb7986fb0ebf5ed174400b866523d0` è figlia di `a8b771970d9ab82a484d0d43b302389728777fcc` e deposita gli stdout delle scansioni. Il confronto `a8b771970d9ab82a484d0d43b302389728777fcc..0425b40e57761b2af562f2da1ef9d44fa559009e` non cambia `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py` né `scripts/rem0066_scan_roles.py`. La punta del branch dell'unità resta `0425b40e57761b2af562f2da1ef9d44fa559009e`.

## Causa comune

La classe che ha fatto scattare il tetto è Evidenza, nel senso del punto 1 di `DECISIONI-AL-PO (2026-11-16)`: il legame fra le scansioni, il record dell'unità e l'HEAD qualificante. Il record tiene le identità dei cicli passati negli stessi campi di primo livello che gli scanner trattano come il ciclo in corso. Non c'è un puntatore, dato e non scritto nel codice, che dica quale blocco è il ciclo corrente. Una citazione può dichiarare `scanned_head` uguale al commit nuovo mentre `scripts/rem0066_scan_roles.py` confronta ancora la revisione, il gate e la campagna vecchi. La scansione dei ruoli non può parlare del commit qualificante prima che la revisione di quel commit esista, e oggi un esito `PASS` contro la revisione vecchia non è distinto da «la revisione nuova non c'è ancora».

Questa classe è nei verdetti `NO_GO` consecutivi che il punto 2 di `DECISIONI-AL-PO (2026-11-16)` mette insieme: il `NO_GO` del 3 dicembre e il verdetto `OCOR-DEV-REM-0066-066eb294c8c5-4` del 5 dicembre. Il `repair_cycle` 6 ripete il difetto di VF-001 di quel verdetto. Non ogni finding della tabella è di questa classe. Gli altri restano sotto i controlli già presenti, che nessuna opzione allenta.

## Finding bloccanti affiancati per classe

Il verdetto `OCOR-DEV-REM-0066-3b2ee600ee5d-3` è di sola assegnazione: il merito è `NOT_EXECUTED` e non conta come ciclo di riparazione. Gli altri sono verdetti di merito `NO_GO`.

| Verdetto | Finding | Classe | Sintesi del fatto ricontrollato |
| --- | --- | --- | --- |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-001 | Copertura dei criteri | La route di solo stato installa Python, uv e ruff e salta la compilazione riservata alla route completa. La suite richiesta ha un FAIL di compilazione. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-002 | Sicurezza | Il job che classifica la route esegue, dal checkout dell'evento, lo script che decide la route e ne accetta il valore. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-003 | Copertura dei criteri | Sostituire la riga PASS del caso di digest malformato con la riga di accettazione lascia il controllo umano canonico in successo. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-004 | Evidenza | Le riqualifiche di `OCOR-DEV-0005`, `OCOR-DEV-0082` e `OCOR-DEV-0050` dichiarano Python 3.14.4. Il lock e `ocor-runtime/pyproject.toml` fissano 3.12.11. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-005 | Evidenza | Il record attribuisce controlli e campagna a `e737df83f1c855ee93bccefa603193c1ff6ef02c`, mentre il diff verso il commit successivo cambia file di quel perimetro. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-006 | Evidenza | Il record ha solo campagna e gate locali. Mancano i collegamenti della prova di solo stato e della prova con codice chiesti da `CI-STATO-RAPIDA (2026-11-14)`, punto 4. |
| `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` | VF-007 | Sicurezza | I passi di solo stato interpolano il ref della pull request nel testo di shell prima del controllo del nome del branch. |
| `OCOR-DEV-REM-0066-2ab8577d5b0a-1` | VF-001 | Gate | Il diff a tre punti e il diff a due punti non selezionano la stessa route quando la base ha adottato gli stessi file per conto suo. |
| `OCOR-DEV-REM-0066-2ab8577d5b0a-1` | VF-002 | Copertura dei criteri | `CI-STATO-RAPIDA (2026-11-14)`, punto 3, chiede il validatore delle decision request sul percorso rapido. L'argv del percorso non lo include fra i comandi che decidono l'esito. |
| `OCOR-DEV-REM-0066-2ab8577d5b0a-1` | VF-004 | Backend reali | Quarantacinque e quarantotto errori di setup in `test_ocor_dev_0049`, HTTP 429 sul pull anonimo dell'immagine fissata. Non è la classe del legame. |
| `OCOR-DEV-REM-0066-ffc6dbfb55dc-2` | VF-001 | Copertura dei criteri | Il validatore di formato esce 0 sia con un'opzione interamente in un blocco di codice sia con due sezioni di opzioni che ripetono la stessa etichetta. |
| `OCOR-DEV-REM-0066-ffc6dbfb55dc-2` | VF-002 | Gate | Il parser numstat accetta un contatore vuoto, un contatore non numerico e una coppia di un solo trattino, e seleziona ancora la route di solo stato. `CI-STATO-RAPIDA (2026-11-14)`, punto 2, chiede la route completa se i dati Git mancano o sono illeggibili. |
| `OCOR-DEV-REM-0066-3b2ee600ee5d-3` | VF-001 | Sicurezza | Verdetto di sola assegnazione. Il fornitore dichiarato per la verifica è anche fra gli implementatori conteggiati del ciclo. Merito `NOT_EXECUTED`. |
| `OCOR-DEV-REM-0066-3b2ee600ee5d-3-reassign` | VF-001 | Evidenza | Su `origin/main` `618e72c00f994e8ea8899914548cc38743aa4569`, `select_most_recent` di `scripts/validate_evidence_input_drift.py` sceglie per `OCOR-DEV-0005`, `OCOR-DEV-0050` e `OCOR-DEV-0082` teste diverse da quelle nominate dai record dell'unità. |
| `OCOR-DEV-REM-0066-3b2ee600ee5d-3-reassign` | VF-002 | Evidenza | Le tre `scanned_head` citano `ceae874eb2d0ca4076becb11b2e7abb265e9e29d`. Gate e campagne citano un altro SHA. |
| `OCOR-DEV-REM-0066-2efbe2bbe1ce-4` | VF-001 | Evidenza | Le tre scansioni P2 non sono sullo SHA passato a `--expected-head`. Il record a `61611896af6078982070b10cef5338ad26aee8d8` espone una tabella diversa da quella del commit qualificante. |
| `OCOR-DEV-REM-0066-2efbe2bbe1ce-4` | VF-002 | Evidenza | Il controllo di ogni stringa dei JSON di assurance che differisce da `origin/main`, chiesto da `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2 (2026-12-03)`, non vede un JSON di assurance nuovo in un repository temporaneo. |
| `OCOR-DEV-REM-0066-61b953fdc272-4` | VF-001 | Evidenza | Su `origin/main` `08962c3c7eaa353f76bd452d8aecaa25a962878f` il selettore sceglie i record con suffisso `requalified-evidence-inputs-a1-c3d0bd1f7deb`. I record nuovi nominano un altro predecessore, con gli input letti invariati. |
| `OCOR-DEV-REM-0066-61b953fdc272-4` | VF-002 | Evidenza | `result_path` punta a file della postazione. `git ls-tree` del record elenca solo il JSON di assurance. Il record non è autonomo nel repository. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-001 | Evidenza | Gli stdout e il controllo dei ruoli non riguardano il commit `a8b771970d9ab82a484d0d43b302389728777fcc`. Il confronto dei ruoli legge i blocchi di `b5526837cbc8b288afb1d040208b71b6d8547423`. È il difetto ripetuto dal `repair_cycle` 6. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-002 | Evidenza | `distinct_check_allowlist_331bfdb3.status` è `NOT_EXECUTED`. Il controllo distinto non è stato eseguito sullo stesso commit della suite. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-003 | Evidenza | `scripts/check_execution_commit_inputs.py` esce 1 con otto rilievi, e il record lega commit e input a `ceae874eb2d0ca4076becb11b2e7abb265e9e29d`. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-004 | Copertura dei criteri | Il controcaso cambia `scanned_head` e il numero di righe, non un deposito né un hash citato. Togliere il controllo lascia il test verde. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-005 | Evidenza | Il raw di campagna sha256 `b761227fdb25f81fbc5f2d670471ad86ede4f4f7b0e792505439b989fdfe04b9` è dichiarato fuori albero. Il raw del gate è solo un digest. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-006 | Tracciabilità | Record e richiesta dicono `repair_cycle` 4. Il blocco nuovo applica modifiche che `OCOR-DEV-REM-0066-CYCLE4-VERDICT-NO-GO (2026-12-03)` autorizza per il ciclo successivo. |
| `OCOR-DEV-REM-0066-066eb294c8c5-4` | VF-007 | Evidenza | Sullo stesso HEAD, `select_most_recent` e `scripts/validate_current_evidence_head.py --root .` non classificano allo stesso modo `OCOR-DEV-0005`, `OCOR-DEV-0050` e `OCOR-DEV-0082`. |

## Quesito

Come si distingue, nel record di `OCOR-DEV-REM-0066`, il ciclo in corso dalla storia, così che scansioni, gate pre-campagna, revisione preventiva, campagna e controllo distinto si leghino a un solo commit qualificante, gli scanner leggano quel ciclo da un puntatore fornito come dato e senza identità storiche scritte nel codice, e la scansione dei ruoli restituisca `NOT_READY` invece di `PASS` contro una revisione più vecchia finché la revisione di quel commit non esiste?

## Opzioni

1. **Busta del ciclo corrente nello stesso JSON di assurance.** Soluzione completa e attuabile. Non si attua in questa pubblicazione. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni.

Parte canonica per il ciclo in corso: l'oggetto `cycles.current` dentro `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json`. Parte storica: l'array `cycles.history` dello stesso file. I campi di primo livello `preventive_review`, `pre_campaign_gate`, `full_campaign` e i blocchi laterali che nominano uno SHA vecchio si spostano in `cycles.history` e non sono più letti. `cycles.current` contiene un solo `qualifying_commit` di 40 caratteri esadecimali, l'identificativo di ciclo come dato, e i sotto-oggetti `cell_scan`, `path_scan`, `review`, `roles_scan`, `pre_campaign_gate`, `full_campaign` e `distinct_check`. Un sotto-oggetto assente è `null`, non il sotto-oggetto di un ciclo precedente.

Commit di legame: ogni scansione, il gate, la revisione, la campagna e il controllo distinto nominano lo stesso `qualifying_commit`. Ordine rispetto alla revisione. Prima la cella e l'inventario dei percorsi, che non leggono la revisione. Poi il gate pre-campagna, che non legge la revisione e scrive `pre_campaign_gate.head` uguale a `qualifying_commit`. Poi la revisione preventiva di quel commit. Poi la scansione dei ruoli: se `review` è `null`, l'esito è `NOT_READY` e non `PASS`; se `review.reviewed_head` è diverso da `qualifying_commit`, l'esito è `FAIL` con codice `REVIEWED_HEAD_MISMATCH`. Poi la campagna e il controllo distinto, entrambi su quel commit, con zero skip. Il commit di citazione è un discendente in avanti, senza rebase e senza emendare i commit già pubblicati: sposta la busta precedente in `cycles.history` e scrive la busta nuova. Gli stdout e i raw citati sono blob di quel commit, e il nome esadecimale di ciascuno è lo sha256 dei suoi byte.

Gli scanner accettano solo il selettore dato `--cycle current`. Qualunque altro selettore, compresi i nomi dei campi storici, esce `FAIL` con codice `HISTORICAL_CYCLE_REJECTED`. Il codice non contiene SHA letterali. `scripts/rem0066_scan_cell.py` e `scripts/rem0066_scan_path.py` leggono solo `cycles.current.qualifying_commit` e rifiutano un artefatto il cui `scanned_head` è diverso. `scripts/rem0066_scan_roles.py` non apre più `record["preventive_review"]` di primo livello.

File e contratti toccati dopo la decisione, non in questa pubblicazione: `reports/assurance/OCOR-DEV-REM-0066-RCCAD/README.md` (contratto in inglese, una–tre pagine, prima del codice), `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json`, `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py`, `scripts/rem0066_scan_roles.py`, e un modulo di test nuovo sotto `reports/tests/` che non sostituisce i test esistenti. `scripts/validate_evidence_input_drift.py` e `scripts/validate_current_evidence_head.py` non si allentano: il modulo nuovo dimostra che una stringa aggiunta in `cycles.current` e diversa da `origin/main` è visibile al drift. Se il drift attuale non la vede, il fallimento è rosso prima della modifica, e la modifica aggiunge quel file all'insieme già visitato senza togliere percorsi.

Controlli che avrebbero intercettato i finding. Per ogni riga di Evidenza della tabella il cui fatto è un legame di SHA, il controllo è `REVIEWED_HEAD_MISMATCH`, `ARTEFACT_SUBJECT_MISMATCH` o `ARTEFACT_ABSENT`, più la sonda di mutazione: tolto il confronto, almeno un test fallisce. Questo intercetta VF-001, VF-002, VF-003, VF-005 e VF-007 di `OCOR-DEV-REM-0066-066eb294c8c5-4`, VF-001 e VF-002 di `OCOR-DEV-REM-0066-61b953fdc272-4` per la parte di testa e di percorso fuori albero, VF-001 e VF-002 di `OCOR-DEV-REM-0066-2efbe2bbe1ce-4`, VF-001 e VF-002 di `OCOR-DEV-REM-0066-3b2ee600ee5d-3-reassign`, e VF-005 di `OCOR-DEV-REM-0066-3d6b2fd72bb7-0`. VF-006 di `OCOR-DEV-REM-0066-066eb294c8c5-4` è intercettato dal dato `cycle_id` obbligatorio e diverso dall'etichetta storica, rifiutato se manca. VF-004 di quel verdetto è intercettato dalla sonda di mutazione. VF-004 di `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` è intercettato dal confronto di `environment.python` con `infra/toolchain.lock.json`, già richiesto e non allentato. VF-006 di quel verdetto resta il controllo di `CI-STATO-RAPIDA (2026-11-14)`, punto 4: identificativi di run presenti nel record. VF-001, VF-002 e VF-004 di `OCOR-DEV-REM-0066-2ab8577d5b0a-1` e VF-002 di `OCOR-DEV-REM-0066-ffc6dbfb55dc-2` restano i test di `scripts/classify_pull_request_ci_route.py` e di `scripts/run_state_only_ci_path.py`: dati Git illeggibili selezionano la route completa, e il validatore di formato è nel percorso rapido. VF-001 di `OCOR-DEV-REM-0066-ffc6dbfb55dc-2` resta il test che rifiuta un'opzione in un blocco di codice e un'etichetta ripetuta. VF-001, VF-002, VF-003 e VF-007 di `OCOR-DEV-REM-0066-3d6b2fd72bb7-0` restano i controlli di route, di compilazione, di oracolo del digest e di mancata interpolazione del ref. VF-001 di `OCOR-DEV-REM-0066-3b2ee600ee5d-3` resta il controllo di ruolo: il fornitore della verifica non è fra gli implementatori conteggiati. VF-004 di `OCOR-DEV-REM-0066-2ab8577d5b0a-1` non è chiuso da questa opzione: resta `PULL-BUDGET-CORSIE-SOGLIE (2026-11-15)`. Un HTTP 429 non diventa un `NO_GO` di prodotto e non si aggira alzando un tetto.

Matrice di accettazione. Punti d'ingresso: `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py`, `scripts/rem0066_scan_roles.py`, `scripts/validate_evidence_input_drift.py`, `scripts/validate_current_evidence_head.py`, `scripts/check_execution_commit_inputs.py`, `scripts/classify_pull_request_ci_route.py`, `scripts/validate_decision_request_format.py`. Classi di input ed esiti:

| Ingresso | Classe di input | Esito |
| --- | --- | --- |
| Scansione di cella o di percorsi | `cycles.current.qualifying_commit` uguale all'HEAD passato e agli artefatti | `PASS`, un solo head |
| Scansione di cella o di percorsi | selettore diverso da `current`, oppure `scanned_head` storico | `FAIL` `HISTORICAL_CYCLE_REJECTED` oppure `ARTEFACT_SUBJECT_MISMATCH` |
| Scansione dei ruoli | `review` assente | `NOT_READY` |
| Scansione dei ruoli | `review.reviewed_head` diverso da `qualifying_commit` | `FAIL` `REVIEWED_HEAD_MISMATCH` |
| Scansione dei ruoli | gate, campagna e controllo distinto presenti e uguali a `qualifying_commit`, revisione dello stesso head, digest degli artefatti uguali ai blob | `PASS` |
| Scansione dei ruoli | sha256 citato il cui blob ha `scanned_head` vecchio, oppure percorso di postazione | `FAIL` `ARTEFACT_SUBJECT_MISMATCH` oppure `ARTEFACT_ABSENT` |
| Drift e testa corrente | due selettori che classificano in modo diverso lo stesso task | `FAIL`, un solo esito ammesso |
| Drift | stringa nuova nel JSON di assurance, assente su `origin/main` | `FAIL` finché non è spiegata; mai un salto silenzioso |
| Classificatore di route | numstat vuoto, non numerico, illeggibile, o rami divergenti | route completa, mai `state_only` |
| Validatore di formato | opzione in un blocco di codice, o etichetta ripetuta | exit 1 |
| Controllo degli input | commit di esecuzione diverso dai digest, o file assente dall'albero | exit 1 |
| Route di solo stato | suite che richiede la compilazione, classificatore caricato dall'albero della pull request, ref interpolato in shell | `FAIL`; la route completa resta obbligatoria quando i dati Git non sono affidabili |

Esempio positivo. Il produttore, dopo la revisione del commit Q, scrive `cycles.current` con `qualifying_commit` Q, `review.reviewed_head` Q e il digest dell'esito di quella revisione, e con gate, campagna e controllo distinto assenti oppure già uguali a Q. Il consumatore `scripts/rem0066_scan_roles.py --cycle current` legge solo quella busta e il file di esito. L'oracolo è: `outcome.head_sha` uguale a `qualifying_commit`, uguale a `pre_campaign_gate.head`, a `full_campaign.head` e a `distinct_check.head` quando quei passi esistono, e ogni sha256 citato è un blob del commit di citazione il cui `scanned_head` è Q. Esito `PASS` solo quando la revisione di Q esiste; prima, `NOT_READY`.

Esempio negativo. Il produttore lascia la revisione `OCOR-DEV-REM-0066-b5526837cbc8-pre` nel campo che lo scanner legge e scrive `scanned_head` Q solo in una nota laterale. Il consumatore esce `FAIL` con `REVIEWED_HEAD_MISMATCH`, oppure `HISTORICAL_CYCLE_REJECTED` se il selettore non è `current`. Non esce `PASS`. Un secondo negativo: lo sha256 citato esiste, ma il blob ha `scanned_head` uguale a `b5526837cbc8b288afb1d040208b71b6d8547423`. Esito `ARTEFACT_SUBJECT_MISMATCH`.

Oracolo. Selezione di riferimento scritta nei test su un modello astratto del record, con la sola libreria standard e senza importare gli scanner. L'esito atteso di ogni cella della matrice è calcolato da quel modello. Sonde di mutazione: togliere il confronto `reviewed_head` contro `qualifying_commit`, togliere il rifiuto del selettore storico, e togliere il confronto fra sha256 citato e `scanned_head` del blob fa fallire almeno un test ciascuno. È il controllo che avrebbe reso rosso VF-004 di `OCOR-DEV-REM-0066-066eb294c8c5-4`.

Ordine dei lavori, dopo la decisione e con il conteggio dei verdetti che riparte come al punto 4 di `DECISIONI-AL-PO (2026-11-16)`. Contratto nel README, poi test rossi, poi scanner verdi e migrazione del record in un commit in avanti, poi scansioni di cella e di percorsi, gate, revisione preventiva, scansione dei ruoli, campagna, controllo distinto, verifica indipendente, sigillo e integrazione. I commit elencati nel contesto non si emendano.

Costo. Sei iterazioni dopo la decisione, senza un `NO_GO` ulteriore: una per contratto e rosso, una per verde e migrazione, una per gate e revisione, una per campagna e controllo distinto, una per la verifica, una per sigillo e integrazione. La stima non è gonfiata e non conta un verdetto negativo.

Ciò che resta incompleto. Lo scanner continua ad aprire il file che contiene la storia. Un nome di campo futuro, non elencato nel rifiuto del selettore, può di nuovo leggere un ciclo vecchio e dare `PASS`. La protezione è un test sul selettore noto, non l'impossibilità strutturale di vedere la storia. È il motivo per cui questa opzione non è la raccomandata.

2. **Manifesto di ciclo separato, unico ingresso degli scanner.** Soluzione completa. Elimina la causa: gli scanner non aprono il file che contiene la storia. Non si attua in questa pubblicazione. Non richiede risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. È la raccomandazione.

Parte canonica per il ciclo in corso: il file nuovo `reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`. Parte storica: `reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json`, che diventa la proiezione controllata e l'archivio. Gli scanner rifiutano di aprire `OCOR-DEV-REM-0066.json`. Un test legge il sorgente di `scripts/rem0066_scan_cell.py`, `scripts/rem0066_scan_path.py` e `scripts/rem0066_scan_roles.py` e fallisce se contiene il nome di quel JSON o uno SHA di 40 caratteri esadecimali. Il manifesto è l'unico ingresso. Lo schema è lo stesso oggetto descritto nell'opzione 1 per `cycles.current`: `qualifying_commit`, `cycle_id` come dato, `cell_scan`, `path_scan`, `review`, `roles_scan`, `pre_campaign_gate`, `full_campaign`, `distinct_check`, con `null` per il passo non ancora fatto. Nessun campo porta un'identità storica al posto del passo mancante.

Commit di legame e ordine, gli stessi dell'opzione 1, tutti sul `qualifying_commit` del manifesto. Cella e inventario prima della revisione. Gate pre-campagna prima della revisione, con `head` uguale al commit qualificante. Revisione preventiva di quel commit. Scansione dei ruoli dopo, `NOT_READY` se `review` è `null`, `FAIL` `REVIEWED_HEAD_MISMATCH` se l'head della revisione è diverso. Campagna e controllo distinto dopo, sullo stesso commit, zero skip. Il commit di citazione, discendente in avanti, sostituisce `current_cycle.json` e accoda il manifesto precedente nella proiezione storica. La proiezione si ricalcola e si confronta; gli scanner non sono la funzione di proiezione. Gli artefatti citati sono blob di quel commit.

File e contratti, oltre a quelli dell'opzione 1: il manifesto nuovo e la frase del README che lo dichiara unico ingresso. I tre scanner ricevono il percorso del manifesto come argomento e rifiutano qualunque altro percorso relativo. I test esistenti di classificatore, formato, route, digest, drift e sicurezza restano e non diventano meno severi. Il drift visita ogni stringa del manifesto: una stringa nuova non spiegata è `FAIL`, come chiede `OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2 (2026-12-03)` per i JSON di assurance. Se oggi un JSON nuovo sotto `reports/assurance/` non è visitato, il test rosso lo dimostra prima del codice e la correzione aggiunge il manifesto all'insieme, senza togliere file.

Controlli. La tabella dell'opzione 1 vale anche qui, con una differenza strutturale sui finding di legame. VF-001 di `OCOR-DEV-REM-0066-066eb294c8c5-4` non può più dare `PASS`: lo scanner non legge `preventive_review` del JSON grande, quindi la revisione `OCOR-DEV-REM-0066-b5526837cbc8-pre` non è un ingresso. Lo stesso vale per VF-002 di `OCOR-DEV-REM-0066-3b2ee600ee5d-3-reassign`, VF-001 di `OCOR-DEV-REM-0066-2efbe2bbe1ce-4` e VF-005 di `OCOR-DEV-REM-0066-3d6b2fd72bb7-0`. VF-002 e VF-005 di `OCOR-DEV-REM-0066-066eb294c8c5-4` e VF-002 di `OCOR-DEV-REM-0066-61b953fdc272-4` sono `ARTEFACT_ABSENT` se il blob non è nell'albero, e `NOT_READY` se il controllo distinto o la campagna non sono ancora nel manifesto. VF-003 e VF-007 di `OCOR-DEV-REM-0066-066eb294c8c5-4`, VF-001 di `OCOR-DEV-REM-0066-61b953fdc272-4` e VF-001 di `OCOR-DEV-REM-0066-3b2ee600ee5d-3-reassign` restano il disaccordo fra selettori, eseguito sul manifesto e sulla proiezione: due esiti diversi sono `FAIL`. VF-002 di `OCOR-DEV-REM-0066-2efbe2bbe1ce-4` è il drift sul manifesto. VF-004 e VF-006 di `OCOR-DEV-REM-0066-066eb294c8c5-4` sono la sonda di mutazione e il `cycle_id` dato. I finding di Gate, Copertura dei criteri, Sicurezza e Backend reali restano i controlli già nominati nell'opzione 1, non allentati e non riscritti da questa opzione. VF-004 di `OCOR-DEV-REM-0066-2ab8577d5b0a-1` resta `PULL-BUDGET-CORSIE-SOGLIE (2026-11-15)` e non è chiuso dal manifesto.

Matrice di accettazione. Gli ingressi sono gli stessi dell'opzione 1, con il manifesto al posto di `cycles.current`.

| Ingresso | Classe di input | Esito |
| --- | --- | --- |
| I tre scanner | percorso diverso da `reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json`, oppure apertura di `OCOR-DEV-REM-0066.json` | `FAIL` `HISTORICAL_CYCLE_REJECTED` |
| Cella e percorsi | manifesto ben formato, `scanned_head` uguale a `qualifying_commit` | `PASS`, un solo head |
| Cella e percorsi | artefatto il cui `scanned_head` è un commit storico | `FAIL` `ARTEFACT_SUBJECT_MISMATCH` |
| Ruoli | `review` null | `NOT_READY` |
| Ruoli | revisione, gate, campagna e controllo distinto tutti uguali a `qualifying_commit`, digest uguali ai blob | `PASS` |
| Ruoli | revisione di un altro commit, anche se un campo laterale del JSON grande nomina il commit nuovo | `FAIL` `REVIEWED_HEAD_MISMATCH` |
| Ruoli | sha256 citato assente dall'albero, o percorso di postazione | `FAIL` `ARTEFACT_ABSENT` |
| Proiezione | `OCOR-DEV-REM-0066.json` diverso dal manifesto più la storia accodata | `FAIL` della funzione di proiezione; gli scanner non la eseguono |
| Drift | stringa del manifesto diversa da `origin/main` e non spiegata | `FAIL` |
| Drift e testa corrente | due classificazioni dello stesso task | `FAIL` |
| Classificatore e validatore di formato | numstat illeggibile, rami divergenti, opzione in un blocco di codice, etichetta ripetuta | route completa, oppure exit 1 del validatore |
| Route e workflow | compilazione assente sulla suite che la richiede, classificatore letto dall'albero della pull request, ref interpolato in shell | `FAIL` |
| Input di esecuzione | digest non allineati al commit, file non nell'albero | exit 1 |

Esempio positivo. Il produttore scrive `current_cycle.json` con `qualifying_commit` Q dopo che la revisione di Q esiste, `review.reviewed_head` Q e il digest dell'esito. Il consumatore `scripts/rem0066_scan_roles.py` riceve solo quel percorso e il file di esito. Non apre `OCOR-DEV-REM-0066.json`. L'oracolo è `outcome.head_sha == qualifying_commit == pre_campaign_gate.head == full_campaign.head == distinct_check.head`, e ogni sha256 citato è uguale al blob del commit di citazione il cui soggetto è Q. Esito `PASS`. Prima della revisione di Q l'esito è `NOT_READY`.

Esempio negativo. Il produttore lascia nel JSON grande la revisione `b5526837cbc8b288afb1d040208b71b6d8547423` e scrive Q solo in una nota. Il manifesto è assente oppure ha `review.reviewed_head` diverso da Q. Il consumatore non legge il JSON grande: esce `NOT_READY` se il manifesto non ha la revisione, oppure `FAIL` `REVIEWED_HEAD_MISMATCH`. Non esce `PASS`. Il secondo negativo è uno sha256 citato il cui blob ha `scanned_head` storico: `ARTEFACT_SUBJECT_MISMATCH`.

Oracolo. Lo stesso modello astratto dell'opzione 1, più il divieto di aprire il JSON grande. Togliere dal sorgente dello scanner il rifiuto del percorso, oppure reintrodurre la lettura di `record["preventive_review"]`, fa fallire almeno un test. Togliere il confronto `reviewed_head` contro `qualifying_commit` fa fallire almeno un test. I test esistenti di route, formato, digest e sicurezza restano nell'oracolo: un caso che oggi è rosso resta rosso.

Ordine dei lavori. Identico all'opzione 1: contratto, rosso, verde, migrazione con il manifesto e la proiezione, scansioni che non leggono la revisione, gate, revisione, scansione dei ruoli, campagna, controllo distinto, verifica, sigillo. Nessun commit elencato nel contesto si emenda. Dopo la decisione il conteggio dei verdetti riparte, come al punto 4 di `DECISIONI-AL-PO (2026-11-16)`.

Costo. Sei iterazioni dopo la decisione, nella stessa ripartizione dell'opzione 1. Il manifesto non aggiunge un'iterazione: nasce nel commit verde insieme agli scanner.

Ciò che l'opzione 1 lascia incompiuto, e questa chiude. L'opzione 1 tiene la storia nello stesso file aperto dagli scanner. Qui gli scanner non hanno quel file fra gli ingressi. Un campo storico rinominato non è leggibile da loro. La proiezione resta controllata da un confronto, non dal `PASS` di una scansione.

## Raccomandazione

Adottare l'opzione 2. È la soluzione che toglie la causa, non solo il caso `b5526837cbc8b288afb1d040208b71b6d8547423`: gli scanner non possono più confrontare una revisione storica perché non aprono il file che la contiene. L'opzione 1 è attuabile e copre la matrice, ma lascia la storia nell'ingresso degli scanner, quindi la stessa classe può tornare con un nome di campo nuovo. Non si raccomanda l'opzione 2 perché è la più breve. Le due opzioni hanno lo stesso costo. Si raccomanda perché il prodotto che ne esce non dipende da un elenco di chiavi vietate. Nessuna opzione si attua in questa pubblicazione.

Entrambe le opzioni sono complete senza risorse a pagamento, account o credenziali nuovi, modifiche a `inputs/`, strumenti della postazione, configurazione del loop o file di istruzioni. Nessuna alza un tetto, aggiunge uno skip o indebolisce un test.

## Impatto

Finché questa richiesta è aperta, `OCOR-DEV-REM-0066` è bloccata su di essa. Il branch `governed/ocor-dev-rem-0066-state-only-ci` non riceve commit. Non si esegue un altro passo del `repair_cycle` 6 e non si apre un `repair_cycle` 7. Non si avvia `OCOR-DEV-REM-0060`: `CONFINE-G6 (2026-11-20)`, punto 3, lo fa partire solo dopo l'integrazione di `OCOR-DEV-REM-0066`, e la sezione del suo ciclo eccezionale non è fra le istruzioni. Il blocco non cambia l'ordine fra le altre unità. L'esame di quell'ordine è nello state sync che registra questa richiesta, non in un'attuazione.

`OCOR-DEV-REM-0063-CI-PART-WALL-PLAN-ALLOWLIST (2026-12-04)` resta chiusa senza opzione adottata. Il push di `60509de132db03f1302466b3322d57e4e9d0f520` resta fermo. Le pull request #722, #860 e #861 non si mergiano. Claim invariati.
