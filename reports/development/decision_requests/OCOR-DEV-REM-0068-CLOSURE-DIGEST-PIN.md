# OCOR-DEV-REM-0068-CLOSURE-DIGEST-PIN

Stato: `OPEN_PO_DECISION_REQUIRED`.
Livello: operativo. Nessun nuovo `DEC-*`.
Head di `origin/main` alla pubblicazione: `458311b14d9e8cd42e06e569d085eeddd91f3c4a`.
Candidato: branch `governed/ocor-dev-rem-0068-current-head`, HEAD `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, parent `dcc6356c9401292c020d4d3c9875c9e7ef52ce27`, merge-base con `origin/main` `23e6b62c36627de91cb85329b9a1164f3219cd53`. Nessun commit è aggiunto sopra quell'HEAD da questa pubblicazione. Il candidato non si modifica e non si mergia. Non si apre la sua pull request.
Decisione che impone questa richiesta: il punto 2 dell'opzione 1 di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)`, già adottata. Se l'attuazione deve andare oltre ciò che l'opzione descrive, ci si ferma e si apre una sola richiesta nuova. Il file di quella decisione al commit `f2adb7ee3b1ac7d2eccbab33175be58ad7d735a9` ha sha256 `4efa8735ad19f4a36c3c29d8e67654556f2f9c76477371d855efc515e2e4454a`. La disposition è il commit `879e8788274c9adebc4cc124ef66dab9bc4dbedc`, sha256 `85540eae36db3758920f271acff48b576c5c752db90f1c12e7b250ab10037a11`. L'opzione 1 è già applicata fino all'indice. Questa pubblicazione non cambia quel file e non applica una nuova opzione.
Implementatore di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. Lo stesso implementatore ha pubblicato il RED `2f90abf9a0f4f2195ad89e90be4596df936445bc`, il GREEN `dcc6356c9401292c020d4d3c9875c9e7ef52ce27` e l'indice `24c39e5f22c590c5f9443b3fcda6b03e1044c964`. Il verifier del `NO_GO` `OCOR-DEV-REM-0068-8ed01d00ecd3-0` è Codex, fornitore OpenAI, modello `NOT_EXPOSED_BY_RUNTIME`, non avviato dall'implementatore.

## Contesto e perimetro

L'opzione 1 già adottata ha pubblicato tre commit sopra l'HEAD rifiutato `8ed01d00ecd3b31bd3f17fd337ee882e4d574484`, senza rebase, reset o force-push. Il RED cambia solo `reports/tests/test_validate_current_evidence_head.py`. Il GREEN cambia solo `scripts/validate_current_evidence_head.py`. L'indice cambia solo `reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json`: la voce `reports/tests/test_validate_current_evidence_head.py`, `requirement_ids` esattamente `["BR-003"]`, base `named_in_test`. `scripts/validate_test_reverse_traceability.py` è uscito 0. La rimisura dei pin sul parent `dcc6356c9401292c020d4d3c9875c9e7ef52ce27` ha contato 83 task e una sola testa fuori da `completed_evidence_tasks`, `OCOR-DEV-REM-0053`, pin `090e2613f9d1cce73c7a6989fcbe4f0c4e459a5e9b5781bbb2ed7f14a1a0873c`. Quel residuo non si riqualifica. La campagna non è stata eseguita su questi commit. `vf004_schema_conformance` resta `NOT_CORRECTED` e non è `PASS`. Il VF-007 del verdetto di riprogettazione non è `PASS`. La revisione storica `OCOR-DEV-REM-0068-fc9147863f86-pre` resta storica e non è la revisione di questo ciclo.

Il passo pubblicato dopo l'indice è la richiesta di revisione preventiva sull'HEAD `24c39e5f22c590c5f9443b3fcda6b03e1044c964`. `AUTOCONTROLLO-DIGEST-COMMIT (2026-11-11)`, punti 1 e 3, la vieta senza un controllo meccanico in PASS, con comando, esito e impronta dell'uscita nel record dell'unità. L'opzione 1 già adottata non revoca quel controllo e non elenca un commit di record fra l'indice e la revisione. Il punto 2 della stessa decisione vieta di riscrivere un'impronta o un commit per farli coincidere senza rieseguire. Il record che registra la campagna e la revisione è, nel testo dell'opzione già adottata, successivo a entrambe.

Il record di unità è `reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json` sull'HEAD di indice. Alla riga 10, `commit` è `39785fe47ab1a858ad62fb86647979bd806d8d34`. Alla riga 11, `commit_role` attribuisce quell'esecuzione all'opzione 1 di `OCOR-DEV-REM-0068-REDESIGN (2026-11-28)`. `inputs_tree` è assente. `inputs`, righe 464-467:

| Percorso | sha256 registrato |
| --- | --- |
| `scripts/validate_current_evidence_head.py` | `4e38df1ab6841c47992f6d05de78da139ffe7285cabeaeee9c0ff0cdfce350a5` |
| `scripts/validate_evidence_input_drift.py` | `945f80d712c0abfc83bd2333bf48487844e051727809ace61749368c2bef7b8f` |
| `scripts/validate_ocor_development_plan.py` | `ce925a4e2c3fdfb939418e5c3ba1aa2045d8e9d6618cccf0aae9130a1b1819f5` |

Lo sha256 registrato di `scripts/validate_current_evidence_head.py` è lo sha256 di `git show 39785fe47ab1a858ad62fb86647979bd806d8d34:scripts/validate_current_evidence_head.py`. Gli altri due coincidono sia con quel commit sia con l'HEAD di indice. Il blob dello stesso script all'HEAD di indice, identico al GREEN `dcc6356c9401292c020d4d3c9875c9e7ef52ce27`, è `b8a41b01cb496644ed13df0968e29f392ed72da6a9db9947ca40e77cc5f10b5b`. L'indice non ha cambiato i tre script. Il RED ha cambiato solo il modulo di test.

## Esito del controllo

Comando, nella worktree del candidato, HEAD `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, il `2026-11-29T01:52:05Z`:

`/home/luca/projects/ocor-detailed-design/ocor-runtime/.venv/bin/python /home/luca/projects/ocor-detailed-design/scripts/check_execution_commit_inputs.py --root . --execution-commit 39785fe47ab1a858ad62fb86647979bd806d8d34 --record reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json`

Il blob di `scripts/check_execution_commit_inputs.py` è `ec1336886a25e336e9ef3589fe439fbc8e21c89d`, uguale su `origin/main` e sull'HEAD di indice. Esito: exit 1. Stato del payload: `FAIL`. Stdout sha256 `d30b29c0b5890c227d384c65421346fdc2667639f9818e08a939f4c75f1cde5d`. Due finding, entrambi sul record di unità e su `scripts/validate_current_evidence_head.py`: `changed between the execution commit and HEAD` e `working tree differs from the execution commit`. Nessun finding `input hash mismatch`. Il controllo non riscrive il record.

Lo stesso controllo, un record per invocazione, con il commit dichiarato da quel record, sugli altri JSON di evidenza o di riqualifica modificati dall'unità fra il merge-base e l'HEAD di indice:

| Record | Commit dichiarato | Exit | Stdout sha256 | Soli motivi |
| --- | --- | --- | --- | --- |
| `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068.json` | `8f52865f2277e05236b3f820285ca3fad22c91ea` | 1 | `42b22d5bac0484a10d06c1aedfa3961c0b0016bf578f576643ebdbe021230248` | cambiamento successivo |
| `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-guard.json` | `d6f72ad425345d70010d2e204dd04ae2a8330a18` | 1 | `a8f7cac14a5bc31f108a30e73c02a4920f9b78e35e51999f8ee44d30bf8ba0e4` | cambiamento successivo |
| `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-repair1.json` | `043e7039e891f96e20df91bcfcf409078d535231` | 0 | `f88734929d16c54c57b4f21df9344725d3983be32b6d1367e3e8336cd0063e28` | nessuno |
| `reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068.json` | `8f52865f2277e05236b3f820285ca3fad22c91ea` | 1 | `e00e64b8e7fc2cd57a6598eebcbbe4303c9775f5746088cb025c311df70d9119` | cambiamento successivo |
| `reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-guard.json` | `d6f72ad425345d70010d2e204dd04ae2a8330a18` | 1 | `45bff8228c5b2b7f628cd4fd125e3828f49d31dca49da8039e02645b503d83b9` | cambiamento successivo |
| `reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-repair1.json` | `043e7039e891f96e20df91bcfcf409078d535231` | 0 | `d164d089abadb8d1251ec3d862c36b34a7d2670aaf55d11323ac6cfc27184dad` | nessuno |
| `reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068.json` | `8f52865f2277e05236b3f820285ca3fad22c91ea` | 1 | `e28f6aa2aa3cc1aca20e15ae92db96fc511e2295afa59ec66bc8199b8c5574ac` | cambiamento successivo |
| `reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-guard.json` | `d6f72ad425345d70010d2e204dd04ae2a8330a18` | 1 | `88f4ebb7b8204f7838150a36417bc31792a065927814f9809371d9461458f8d1` | cambiamento successivo |
| `reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-repair1.json` | `043e7039e891f96e20df91bcfcf409078d535231` | 0 | `aecf0a3b57998e5e36d82c276c2cfeeb1ff42853f5e69642e3b06eae008020b6` | nessuno |

I sei exit 1 non hanno finding `input hash mismatch`. I percorsi che differiscono fra il commit dichiarato e l'HEAD di indice sono `scripts/validate_ocor_development_plan.py` e, su quattro di essi, `reports/tests/test_kind_teardown_observation.py`. I 75 JSON sotto `reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/` non hanno `commit`, `execution_commit` né `inputs`. Non si riscrivono. Nessuno di questi dieci record è modificato da questa pubblicazione. Lo stato di ciascuno è `CANDIDATE`.

Sull'HEAD di indice il controllo del record di unità non può uscire 0 lasciando `commit` a `39785fe47ab1a858ad62fb86647979bd806d8d34`: il GREEN ha cambiato `scripts/validate_current_evidence_head.py` e l'opzione già adottata non si reverte. Spostare `commit` e l'impronta sul blob GREEN senza una esecuzione nuova è il punto 2 di `AUTOCONTROLLO-DIGEST-COMMIT (2026-11-11)`. Mettere la traccia nel record richiede un commit che l'opzione già adottata non elenca prima della revisione, e cambia l'HEAD su cui la revisione era stata pubblicata come passo successivo.

`OCOR-DEV-REM-0060` non parte. Il ciclo 4 di `OCOR-DEV-REM-0066` non parte. `EVIDENCE-INPUTS-AND-RETENTION` non si apre prima che `OCOR-DEV-REM-0068` sia su `origin/main`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Opzioni

1. **Chiedere la revisione preventiva sull'HEAD di indice, senza modificare i record.** Non si attua in questa pubblicazione. Non si aggiunge alcun commit sopra `24c39e5f22c590c5f9443b3fcda6b03e1044c964`. Non si riscrivono `commit` né le impronte del record di unità, né i sei record di riqualifica in exit 1, né i tre in exit 0. Per la sola richiesta di revisione preventiva di questa chiusura si sospende il punto 3 di `AUTOCONTROLLO-DIGEST-COMMIT (2026-11-11)` nella frase che vieta la richiesta senza esito PASS, e si sospende l'obbligo di mettere quella traccia dentro il record. Non si sospende il punto 2: le impronte che già coincidono con `git show <commit dichiarato>:<percorso>` restano. La traccia dell'exit 1 resta nello stato dell'iterazione che scrive la richiesta, non nel record. La richiesta nomina head `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, base `23e6b62c36627de91cb85329b9a1164f3219cd53`, branch `governed/ocor-dev-rem-0068-current-head`. Il fornitore della revisione resta quello dell'opzione 1 già adottata: diverso da xAI. La revisione storica `OCOR-DEV-REM-0068-fc9147863f86-pre` non soddisfa quel vincolo. La campagna a quattro corsie non parte prima dell'esito di quella revisione. La richiesta di verifica non si scrive. Il candidato non si mergia. Il contratto che ne risulta è la tabella sotto. Esempio: il record continua a dichiarare l'esecuzione `39785fe47ab1a858ad62fb86647979bd806d8d34` e l'impronta `4e38df1ab6841c47992f6d05de78da139ffe7285cabeaeee9c0ff0cdfce350a5`, e la revisione legge l'HEAD di indice il cui script ha l'altra impronta. Costo stimato: la richiesta di revisione, poi la campagna e la verifica già previste dall'opzione adottata. Non aggiunge un'esecuzione. Claim invariati.

| Criterio | Prova |
| --- | --- |
| Nessun commit sopra l'HEAD di indice | `git rev-parse` del branch candidato resta `24c39e5f22c590c5f9443b3fcda6b03e1044c964` |
| Nessuna impronta riscritta | `git diff` vuoto sui dieci record della tabella |
| La richiesta nomina l'HEAD di indice | head, base e branch della richiesta sono quelli di questa opzione |
| Il punto 2 non è sospeso | le impronte registrate restano uguali ai blob dei commit dichiarati |
| La campagna non parte prima della revisione | nessun risultato di campagna nuovo |

2. **Rieseguire il test del gate e aggiornare solo il record di unità.** Non si attua in questa pubblicazione. Nella worktree del candidato, su `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, si esegue `reports/tests/test_validate_current_evidence_head.py` con `ocor-runtime/.venv/bin/python`. Si conservano exit code e sha256 dello stdout. Se l'exit non è 0 non si fa alcun commit e non si scrive la richiesta di revisione. Se l'exit è 0, un commit ha parent esattamente `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, senza rebase, reset o force-push, e cambia solo `reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json`. In quel commit `commit` diventa `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, perché è il commit del blob eseguito. L'impronta di `scripts/validate_current_evidence_head.py` è lo sha256 di `git show 24c39e5f22c590c5f9443b3fcda6b03e1044c964:scripts/validate_current_evidence_head.py`, misurato su quel commit, non una copia della stringa citata nel contesto. Le altre due impronte si rimisurano allo stesso modo e si sostituiscono solo se la misura differisce. La riga 11 conserva la frase che l'esecuzione dell'opzione 1 di `OCOR-DEV-REM-0068-REDESIGN (2026-11-28)` è `39785fe47ab1a858ad62fb86647979bd806d8d34` e aggiunge che il `commit` del controllo è l'indice dopo questa riesecuzione. Il commit registra comando, exit e sha256 dello stdout del test. Non registra una campagna, una revisione o una verifica che non è avvenuta. Poi, sul nuovo HEAD, `scripts/check_execution_commit_inputs.py --root . --execution-commit 24c39e5f22c590c5f9443b3fcda6b03e1044c964 --record reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json` deve uscire 0. Un secondo commit, parent del primo, cambia solo lo stesso record e aggiunge la traccia di quel PASS: comando, exit 0, HEAD misurato, sha256 dello stdout. Non riscrive la traccia del test. Lo stesso controllo rieseguito sul secondo HEAD deve uscire ancora 0, perché i tre input non cambiano. I sei record in exit 1 e i tre in exit 0 non si modificano. Per quei sei soltanto, questa opzione sospende l'obbligo di exit 0 all'HEAD della revisione: i loro finding sono solo un cambiamento successivo e le impronte coincidono con i commit dichiarati. La richiesta di revisione preventiva nomina l'HEAD del secondo commit, non `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, con la stessa base `23e6b62c36627de91cb85329b9a1164f3219cd53` e lo stesso branch. Il fornitore resta diverso da xAI. La campagna a quattro corsie non parte prima della revisione. La richiesta di verifica non si scrive. Il candidato non si mergia. Se il test o uno dei due controlli del record di unità non esce 0, non si scrive la richiesta e si apre una sola richiesta nuova. Il contratto che ne risulta è la tabella sotto. Esempio: il campo `commit` del record di unità diventa l'indice, l'impronta dello script diventa quella del blob eseguito, e la riga 11 continua a nominare `39785fe47ab1a858ad62fb86647979bd806d8d34` come esecuzione della riprogettazione. Costo stimato: due commit di solo record, la riesecuzione del modulo di test, poi revisione, campagna e verifica. È più lungo dell'opzione 1 e sposta il commit dichiarato. Claim invariati.

| Criterio | Prova |
| --- | --- |
| Il test è rieseguito prima del commit | exit 0 e sha256 dello stdout nel record |
| Un solo percorso nei due commit | `git diff --name-only` del parent di indice |
| L'impronta è misurata | uguale a `git show` del commit dichiarato, non copiata dal contesto |
| I sei record storici non cambiano | `git diff` vuoto su quei percorsi |
| Il controllo del record di unità esce 0 | stdout del secondo HEAD, exit 0 |
| La campagna non parte prima della revisione | nessun risultato di campagna nuovo |

3. **Nessun commit e nessuna richiesta.** Non si attua come scelta ulteriore rispetto a questa pubblicazione: questa pubblicazione fa già così, e l'opzione lo conferma come esito stabile. Il candidato resta `24c39e5f22c590c5f9443b3fcda6b03e1044c964`. Non si scrive la richiesta di revisione preventiva. Non si aggiorna il record. Non si riesegue il test. Non parte la campagna. Non si scrive la richiesta di verifica. Il candidato non si mergia. L'unità resta ferma finché una richiesta successiva non offre un'opzione diversa. Il contratto che ne risulta è la tabella sotto. Esempio: l'HEAD di indice e il record alla riga 10 restano quelli misurati in questa richiesta, e non esiste una richiesta di revisione su quell'HEAD. Costo stimato: nessuna iterazione di codice. È la più breve e non consegna la revisione già prevista dall'opzione 1 adottata. Claim invariati.

| Criterio | Prova |
| --- | --- |
| L'HEAD candidato non si muove | `24c39e5f22c590c5f9443b3fcda6b03e1044c964` |
| Nessuna richiesta di revisione | assenza della richiesta per quell'HEAD |
| Nessun record modificato | gli sha256 dei dieci record restano quelli di questa tabella |
| Nessuna campagna | nessun risultato nuovo |

## Raccomandazione

Opzione 1. Le impronte dichiarate coincidono già con i blob dei commit di esecuzione: il FAIL non è un'impronta falsa, è il GREEN richiesto dall'opzione già adottata, che ha cambiato `scripts/validate_current_evidence_head.py` dopo `39785fe47ab1a858ad62fb86647979bd806d8d34`. L'opzione 2 ottiene un PASS solo spostando il `commit` del record e sospende comunque il controllo sui sei record storici. L'opzione 3 lascia ferma la chiusura dopo l'indice. Non si raccomanda l'opzione 1 perché è la più breve. Chi apre questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: `OCOR-DEV-REM-0068`. Finché la richiesta è aperta non si modifica né si mergia `24c39e5f22c590c5f9443b3fcda6b03e1044c964`, non si scrive la richiesta di revisione preventiva, non si scrive la richiesta di verifica e non si avvia la campagna. `OCOR-DEV-REM-0060` non si avvia. Il ciclo 4 di `OCOR-DEV-REM-0066` non parte. `EVIDENCE-INPUTS-AND-RETENTION` non si apre prima che `OCOR-DEV-REM-0068` sia su `origin/main`. `vf004_schema_conformance` non si segna `PASS`. Il VF-007 del verdetto di riprogettazione non si segna `PASS`.

Nessun nuovo `DEC-*`. Nessuna modifica a `inputs/`, ai record sigillati, ai gate, alle soglie o ai claim da questa pubblicazione. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. L'estensione dell'allowlist per il percorso di questa richiesta è un change set a parte e non fa parte di questa pubblicazione: il validatore del piano non si modifica qui.
