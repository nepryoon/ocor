# OCOR-DEV-REM-0068-VERIFICATION-NO-GO

Stato: `DECIDED_BY_PO`.
Disposition: opzione 1 di `OCOR-DEV-REM-0068-VERIFICATION-NO-GO (2026-11-29)`, decisa per conto del PO, modello `claude-fable-5-2`, effort max. La pubblicazione `0005d21e8cd0317a6cf7159d86217a5f8db4c91a` non applicava alcuna opzione. Questo commit registra la decisione. Il RED è `daba3ac48de98f349553980a6de8063088619f08`. Lo script di produzione non è ancora modificato. Claim invariati.
Livello: normativo. La questione chiede di modificare frasi già adottate che vietano un altro ciclo dopo il `NO_GO` della verifica. Nessun nuovo `DEC-*`.
Head di `origin/main` alla pubblicazione: `1c0a4be6ed83c5659f0e4392669e880830510be9`.
Candidato: branch `governed/ocor-dev-rem-0068-current-head`, HEAD `0f436d27ecb29b00f2c14efb03e3421032c3e88d`, merge-base con `origin/main` `23e6b62c36627de91cb85329b9a1164f3219cd53`. Il commit di codice della campagna è `8cce7588101cd988101ffd1edbd9358eb2dd1710`. Fra i due commit cambia soltanto `reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json`. Questa pubblicazione non aggiunge commit su quel branch, non lo mergia e non ne apre la pull request.
Decisione che impone questa richiesta: la frase dell'opzione 1 di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)`, «Con un `NO_GO` della verifica non c'è un altro ciclo: una sola richiesta nuova», ripetuta nell'opzione 1 di `OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST-REFORMULATION (2026-11-29)` e nella riga del README «No further cycle after a `NO_GO` | One new request only». Il file della chiusura al commit `f2adb7ee3b1ac7d2eccbab33175be58ad7d735a9` ha sha256 `4efa8735ad19f4a36c3c29d8e67654556f2f9c76477371d855efc515e2e4454a`. Il file della riformulazione al commit `86690dcf620dc3baba93a648b5e4c286feeb41f5` ha sha256 `4552339c545edfe3aedc7dcd61dd7905135ef837b51085e33caafcca310078ee`. Entrambe le opzioni 1 sono già applicate. Questa pubblicazione non cambia quei file e non applica una nuova opzione di quelle decisioni. Senza una decisione su questa richiesta l'implementatore non avvia il ciclo che l'opzione scelta descrive.
Implementatore dell'unità e di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. Revisore preventivo della campagna, `OCOR-DEV-REM-0068-51ae5a00fca5-pre`: Claude Code, modello `claude-fable-5-2`, effort max, fornitore Anthropic, incarico `REVISORE-REM-0068 (2026-11-28)`. Verifier di questo `NO_GO`: Codex, fornitore OpenAI, effort xhigh, modello `NOT_EXPOSED_BY_RUNTIME`, non avviato dall'implementatore. Processo e contesto separati. Alcune decisioni delegate dell'unità hanno usato OpenAI o Anthropic: è il limite di indipendenza già dichiarato.

## Contesto e perimetro

Il verdetto `OCOR-DEV-REM-0068-0f436d27ecb2-0` è `NO_GO` sull'HEAD `0f436d27ecb29b00f2c14efb03e3421032c3e88d`. Documento sha256 `49da1f243fe9f0838d5df5dcb5d6c525053f11e6e0ab328fb4fc6cf95a4f718c`, `created_at` `2026-11-29T11:04:31+00:00`, `repair_cycle` 0, base `23e6b62c36627de91cb85329b9a1164f3219cd53`, `review_type` `REMEDIATION`. Questa pubblicazione non riscrive il verdetto e non ne trasferisce l'esito a un altro HEAD.

La campagna locale `8cce7588101c-1795942620` è PASS sull'HEAD di codice `8cce7588101cd988101ffd1edbd9358eb2dd1710`: quattro corsie, 5826 test, 0 fallimenti, 0 errori, 0 skip, unione 1, 1854, 2436 e 1535, 1876,975 s. Non qualifica un HEAD successivo a `0f436d27ecb29b00f2c14efb03e3421032c3e88d` e non cancella i finding. La campagna indipendente del verifier sullo stesso HEAD non ha un PASS aggregato: la corsia 1 ha un JUnit con 1 PASS; le corsie 2, 3 e 4 sono `DIAGNOSTIC_ONLY` per `OSError` `[Errno 122] Disk quota exceeded` durante la raccolta. Non esiste un `campaign_result.json` di quell'esecuzione e i JUnit delle corsie interrotte mancano o sono vuoti. È il finding VF-009. Non è un'asserzione fallita del codice sotto test.

Il contratto vigente è `reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md` sull'HEAD rifiutato. Le frasi che i finding confrontano sono già scritte: un ingresso presentato non si salta; ogni voce di manifest è ammessa o produce un finding; E3 riceve solo il manifest richiesto e i file che esso elenca; un file il cui nome finisce in `.reconciliation.json`, ovunque sotto `reports/evidence/`, è un record di evidenza; la forma storica lunga è esatta; due record con la stessa chiave sono `AMBIGUOUS_IDENTITY`; la classe 7 è `TWO_SUCCESSORS` solo per il bivio corrente; ogni altra seconda testa è `MULTIPLE_HEADS`. `scripts/validate_evidence_input_drift.py` resta byte-identico. `vf004_schema_conformance` resta `NOT_CORRECTED` e non è `PASS`: il caso `CANONICAL_COMMIT` R1 senza Human Gate resta `ACCEPT` anziché `REJECT`, come il verifier ha rimisurato, 97/98. Il VF-007 del verdetto `OCOR-DEV-REM-0068-bb9986ce1b32-redesign` non è un finding di questo verdetto, non è `PASS` e non entra in nessuna opzione. Il VF-007 di questo verdetto è un altro controllo: l'ammissione del percorso del manifest.

I verdetti non portano un campo classe. La classe usata qui è il controllo a cui il finding bloccante appartiene.

| Verdetto | Finding | Classe | Bloccante |
| --- | --- | --- | --- |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-001, una sottodirectory illeggibile scompare dall'enumerazione e E1 dà PASS | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-002, un nodo presentato non leggibile o una collisione di percorso dà PASS | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-003, E3 apre un manifest annidato fuori dalla directory richiesta | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-004, `.reconciliation.json` sotto una directory esclusa non entra nella decisione | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-005, la forma storica lunga è accettata anche se commit di sigillo o ID GO cambiano | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-006, due record distinti con lo stesso `record_id` non emettono un finding se entrambi sarebbero ritirati | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-007, la CLI e il selettore puro non ammettono lo stesso percorso di manifest | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-008, due bivi indipendenti emettono solo `TWO_SUCCESSORS` e sopprimono `MULTIPLE_HEADS` | Copertura dei criteri | sì |
| `OCOR-DEV-REM-0068-0f436d27ecb2-0` | VF-009, la campagna indipendente non si conclude per quota del disco | Ambiente | sì |

Sul candidato `0f436d27ecb29b00f2c14efb03e3421032c3e88d`, in `scripts/validate_current_evidence_head.py`:

VF-001. `Store.files`, righe 1162-1165, cattura `OSError` di `Path.rglob` e restituisce una lista vuota. Una sottodirectory di modo `000` non entra nell'elenco. E1 può dare PASS sul solo record che resta visibile. Il contratto dice che un ingresso presentato non si salta.

VF-002. Un nodo presentato il cui corpo non è `bytes`, o due voci dello stesso percorso, non diventano un finding: la proiezione può dare PASS e scartare l'altro nodo. Il contratto dice che un ingresso presentato non si salta e che ogni voce è ammessa o produce un finding.

VF-003. Con un manifest che elenca un percorso fuori dalla propria directory, l'apertura segue quel percorso prima del confinamento. Il contratto, riga 71 del README sull'HEAD rifiutato, limita apertura e presenza alla directory del manifest richiesto.

VF-004. `EXCLUDED_PARTS`, riga 24, comprende `local-gates`. `_evidence_records`, righe 1361-1362, scarta un `.reconciliation.json` che sta sotto una di quelle parti. Il contratto dice che quel suffisso, ovunque sotto `reports/evidence/`, entra nel grafo o produce un finding.

VF-005. `_long_form`, righe 353-366, riconosce il prefisso `path@sha256:digest` e non confronta il resto dell'annotazione. Un commit di sigillo o un ID GO alterato di un carattere resta ammesso se il digest non cambia. Il contratto e l'opzione 1 di `OCOR-DEV-REM-0068-REDESIGN-NO-GO (2026-11-28)` chiedono la forma storica esatta. Il blob di riferimento è `reports/evidence/G4/OCOR-DEV-0049.json`, sha256 `c2355d6d25714fb21b03f473c330d997e3ba4749bfc123ae490c4938c6c2683f`.

VF-006. `_ambiguous_keys` non tratta come ambigua un'identità canonica esplicita ripetuta quando entrambi i record sarebbero ritirati da un successore. Due record distinti con lo stesso `record_id` possono dare PASS sulla testa che li ritira. Il contratto chiede identità determinata e `AMBIGUOUS_IDENTITY` per la chiave ripetuta.

VF-007. `_manifests`, riga 1372, ammette solo i percorsi che finiscono in `MANIFEST.json`. La CLI di E3 accetta un manifest esplicito con un altro suffisso e può uscire 0. `select_graph`, con gli stessi byte nell'elenco dei manifest, restituisce `UNREADABLE_JSON` su `UNSCOPED`. Il contratto chiede una sola regola di ammissione per CLI e selettore.

VF-008. `check_multiple_heads`, righe 757-760, sopprime `MULTIPLE_HEADS` quando ogni testa corrente appartiene a un bivio. Due bivi indipendenti emettono solo `TWO_SUCCESSORS`. L'opzione A1 di `OCOR-DEV-REM-0068-CURRENT-HEAD-READING` chiede `MULTIPLE_HEADS` per ogni altra seconda testa. Il caso di un solo bivio resta `TWO_SUCCESSORS`.

VF-009 non è un difetto del sorgente. Non si cambia l'harness, la partizione, il timer, il tetto, la selezione o un gate per farlo passare. La campagna locale già PASS non si trasferisce al ciclo nuovo.

`OCOR-DEV-REM-0060` non parte. Il ciclo 4 di `OCOR-DEV-REM-0066` resta fermo. `EVIDENCE-INPUTS-AND-RETENTION` non si apre in questa pubblicazione. Non si scrive `verify_request.json`. Non si avvia il revisore.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore. Non si apre una pull request di questo file.

## Quesito

Il verdetto `OCOR-DEV-REM-0068-0f436d27ecb2-0` è `NO_GO` su nove finding bloccanti e la frase vigente ammette una sola richiesta nuova. Questa è quella richiesta. Si allinea il codice al contratto già scritto, per l'intera classe di VF-001–VF-008, con un solo ciclo e una campagna nuova; si coprono solo i nove casi senza chiudere la classe; oppure il candidato resta fermo e il gate non si integra?

## Opzioni

1. **Allineare il codice al contratto già scritto, per l'intera classe.** Soluzione completa. Non si attua in questa pubblicazione. Questa opzione chiede di modificare, soltanto per il verdetto `OCOR-DEV-REM-0068-0f436d27ecb2-0`, la frase «Con un `NO_GO` della verifica non c'è un altro ciclo: una sola richiesta nuova» dell'opzione 1 di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)` e la stessa frase nell'opzione 1 di `OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST-REFORMULATION (2026-11-29)`. La modifica è solo questa: è autorizzato un solo ciclo di riparazione di VF-001–VF-008 di quel verdetto; dopo un `NO_GO` di quel ciclo non c'è un altro ciclo e si apre una sola richiesta nuova. Chiede inoltre di modificare la frase «Il README non si modifica» della stessa opzione 1 di chiusura, soltanto per la riga del README «No further cycle after a `NO_GO` | One new request only», che registra lo stesso limite. Chiede di modificare la frase «Non si chiede una seconda revisione preventiva» dell'opzione 1 della riformulazione, soltanto per autorizzare una revisione preventiva di questo ciclo, di fornitore diverso da xAI, che l'implementatore non avvia. La revisione `OCOR-DEV-REM-0068-51ae5a00fca5-pre` resta storica. Chiede di modificare la frase «I test che questo verdetto registra verdi restano, con la stessa attesa», soltanto per i test che oggi attendono un PASS su un comportamento che VF-001–VF-008 mostrano già vietato dal contratto: l'attesa di quei test diventa il finding che il contratto già nomina, e il record del ciclo li elenca prima della modifica di produzione. Ogni altra attesa verde resta. Se nessun test verde attende quel PASS, la frase non si modifica e il record lo scrive.

   Sopra `0f436d27ecb29b00f2c14efb03e3421032c3e88d`, senza rebase, reset o force-push. RED solo in `reports/tests/test_validate_current_evidence_head.py`, prima di ogni modifica di `scripts/validate_current_evidence_head.py`. GREEN solo in quello script. Poi, se la riga del README cambia, un commit che cambia soltanto quella riga di `reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md`. Poi la revisione preventiva. Poi una campagna a quattro corsie sull'HEAD finale del codice. Poi una verifica di un verifier il cui fornitore non è xAI e che l'implementatore non avvia. Per qualunque altro file di produzione ci si ferma e si apre una sola richiesta nuova.

   VF-001. Un errore di enumerazione o di ispezione di un percorso sotto `reports/evidence/` arriva fino alla decisione E1. Non diventa una lista vuota e non diventa PASS. Prova positiva: una testa con scansione completa. Prova negativa: due teste e il secondo sottoalbero illeggibile. Il RED fallisce sull'HEAD rifiutato perché E1 esce 0.

   VF-002. I nodi presentati si conservano. Un corpo che non è leggibile e una collisione di percorso emettono un finding. Nessuno dei due nodi è scartato in silenzio. Il RED copre il corpo non `bytes` e la doppia voce dello stesso percorso, su E1 e sulla proiezione che il verdetto ha mostrato PASS.

   VF-003. Il confinamento nella directory del manifest richiesto precede enumerazione e apertura. Un manifest annidato non fa aprire la directory di un altro manifest. Un audit delle aperture sul caso del verdetto è vuoto fuori da quella directory. Il caso del file non elencato nella stessa directory, già chiuso, resta.

   VF-004. Ogni file il cui nome finisce in `.reconciliation.json` sotto `reports/evidence/` entra nella decisione o produce un finding, anche sotto `local-gates` o un'altra parte oggi esclusa. Il RED include quel suffisso sotto una directory esclusa. `EXCLUDED_PARTS` non scarta quel suffisso.

   VF-005. Il confronto della forma storica lunga è sull'intera chiave autorizzata, non sul solo prefisso. Il caso esatto del blob di riferimento resta ammesso. Un commit di sigillo alterato e un ID GO alterato, ciascuno da solo, sono rifiutati. Il RED copre i due negativi isolati.

   VF-006. Due record distinti con lo stesso `record_id` emettono un finding di identità in E1 e in E2 anche se un successore li ritirerebbe entrambi. L'arco non cancella la collisione. Il caso di una sola identità resta.

   VF-007. CLI e `select_graph` usano la stessa regola di ammissione del percorso di manifest esplicito. Lo stesso manifest e gli stessi byte danno lo stesso esito. Il RED copre il percorso che oggi la CLI accetta e il selettore rifiuta, e il caso negativo corrispondente.

   VF-008. I gruppi di predecessori correnti si confrontano. Un solo bivio resta `TWO_SUCCESSORS` senza `MULTIPLE_HEADS`. Due bivi indipendenti emettono entrambi i codici. Il RED conserva il caso di un solo bivio e aggiunge i due bivi.

   VF-009. Nessuna modifica di harness, partizione, selezione, timer, tetto o gate. La campagna `8cce7588101c-1795942620` non si trasferisce. La campagna nuova è sull'HEAD finale del codice, quattro corsie, unione esatta, zero skip. Un run che fallisce solo per quota del disco, senza un'asserzione fallita, resta diagnostico e si ripete secondo `QUALIFICATION-CAMPAIGN-INFRA-RERUN (2026-10-12)`, al massimo due volte. Al terzo fallimento infrastrutturale ci si ferma e si apre una sola richiesta nuova. Non si chiede di cambiare la quota, gli strumenti o la configurazione della macchina.

   Lo script di drift resta byte-identico. Nessun record sigillato si riscrive. `vf004_schema_conformance` resta `NOT_CORRECTED`. Il VF-007 del verdetto di riprogettazione non è `PASS`. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore. Il produttore scrive due teste sotto `reports/evidence/G0`, rende illeggibile la directory della seconda, presenta due volte lo stesso percorso di cui una con corpo non leggibile, elenca dal manifest di G0 un file di un manifest annidato, aggiunge `local-gates/second.reconciliation.json` dello stesso task, altera di un carattere il commit di sigillo della forma lunga esatta, duplica un `record_id` che un successore ritirerebbe, consegna a E3 un manifest il cui percorso non finisce in `MANIFEST.json` e costruisce due bivi indipendenti. Il consumatore non dà PASS: emette il finding di enumerazione, il finding del nodo illeggibile, non apre il manifest annidato, fa entrare il suffisso escluso, rifiuta la forma lunga alterata, emette l'identità ambigua, dà a CLI e selettore lo stesso esito e emette `TWO_SUCCESSORS` insieme a `MULTIPLE_HEADS`. Costo stimato: RED, GREEN, la riga del README se serve, revisione preventiva, campagna e verifica, da cinque a sette iterazioni. Non è la stima più breve. Non richiede risorse a pagamento, account o credenziali nuovi, né modifiche a `inputs/`. Claim invariati.

| Criterio | Prova |
| --- | --- |
| La frase sul ciclo ulteriore è modificata solo per questo verdetto | la decisione adottata nomina `OCOR-DEV-REM-0068-0f436d27ecb2-0` e un solo ciclo |
| Dopo un `NO_GO` di quel ciclo non c'è un altro ciclo | una sola richiesta nuova |
| La riga del README cambia solo quel limite | `git diff` del README limitato a quella riga |
| E1 non dà PASS se l'enumerazione fallisce | sottoalbero illeggibile, exit diverso da 0 |
| Nodo illeggibile e collisione di percorso sono finding | le due proiezioni del verdetto |
| E3 non apre fuori dalla directory del manifest | audit delle aperture |
| Il suffisso sotto una directory esclusa entra | fixture `local-gates/second.reconciliation.json` |
| La forma lunga alterata è rifiutata e quella esatta resta | due negativi isolati e il blob di riferimento |
| `record_id` duplicato è un finding anche se ritirato | E1 ed E2 |
| CLI e selettore concordano sul percorso del manifest | stesso file, stesso esito |
| Due bivi emettono entrambi i codici; un bivio no | i due casi |
| La campagna locale non si trasferisce | campagna nuova sull'HEAD finale del codice |
| Drift byte-identico; record sigillati non riscritti | `git diff` di quei percorsi vuoto |
| `vf004_schema_conformance` non è `PASS` | stesso `NOT_CORRECTED` |
| Il VF-007 del verdetto di riprogettazione non è `PASS` | non è un finding di questo verdetto |

2. **Toppa dei soli nove casi.** Non si attua in questa pubblicazione. Questa opzione chiede la stessa modifica delle frasi sul ciclo, sul README, sulla revisione preventiva e sulle attese verdi, limitata però a una fixture per ciascun finding del verdetto, senza estendere la classe. Sopra lo stesso HEAD, senza rebase, reset o force-push. L'enumerazione fallita si prova su una sola sottodirectory. Il nodo non leggibile si prova sul solo valore `non-bytes` del verdetto. Il manifest annidato si prova sul solo percorso del verdetto. Il suffisso escluso si prova sul solo `local-gates/second.reconciliation.json`, e `EXCLUDED_PARTS` resta per ogni altro nome. La forma lunga si prova sui due caratteri del verdetto, senza un confronto dell'intera annotazione su ogni altra alterazione. Il `record_id` duplicato si prova sulla sola terna del verdetto. CLI e selettore si allineano sul solo suffisso di quel caso. I due bivi si provano sulla sola disposizione di sei record del verdetto. VF-009 non cambia l'harness. Lo script di drift resta byte-identico. Non elimina la classe: un'altra forma di enumerazione, un'altra collisione, un altro suffisso o un'altra annotazione restano fuori dalle fixture. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore: il produttore consegna i nove casi del verdetto; il consumatore li rifiuta; la stessa fixture non obbliga la classe. Costo stimato: RED, GREEN e una campagna, circa tre iterazioni, senza revisione preventiva nuova. È più breve dell'opzione 1 e lascia la classe incompleta. Non richiede risorse a pagamento, account o credenziali nuovi, né modifiche a `inputs/`. Claim invariati.

| Criterio | Prova |
| --- | --- |
| I nove finding hanno una fixture ciascuno | i casi del verdetto falliscono prima del codice e passano dopo |
| La classe non è chiusa | il diff non copre ogni enumerazione, ogni collisione e ogni annotazione |
| Nessuna revisione preventiva nuova | la revisione storica non è rieseguita |
| Drift byte-identico | `git diff` dello script di drift vuoto |
| `vf004_schema_conformance` non è `PASS` | stesso `NOT_CORRECTED` |

3. **Non cambiare il candidato.** Non si attua come scelta di codice: è lo stato già pubblicato. Il candidato resta `0f436d27ecb29b00f2c14efb03e3421032c3e88d`. Non si chiede di modificare le frasi sul ciclo, sul README, sulla revisione preventiva o sulle attese verdi. Nessun commit ulteriore. I nove finding restano aperti. Il gate della testa corrente non si integra. `vf004_schema_conformance` resta `NOT_CORRECTED`. Il VF-007 del verdetto di riprogettazione non è `PASS`. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore: il comportamento osservato dal verdetto, senza un commit ulteriore. Costo stimato: nessun commit di codice. È la più breve e non consegna il gate dell'unità. Non richiede risorse a pagamento, account o credenziali nuovi, né modifiche a `inputs/`. Claim invariati.

| Criterio | Prova |
| --- | --- |
| Nessun commit sopra `0f436d27ecb29b00f2c14efb03e3421032c3e88d` | `git rev-parse` del branch |
| Le frasi vigenti non si modificano | nessun file di quelle decisioni cambia |
| I nove finding restano aperti | il verdetto non si riscrive |
| Il gate non si integra | nessuna pull request del candidato |
| `vf004_schema_conformance` non è `PASS` | stesso `NOT_CORRECTED` |

## Raccomandazione

Opzione 1. È la sola che attua le frasi già scritte del contratto sull'intera classe di VF-001–VF-008, chiede in modo esplicito la modifica delle frasi che vietano quel ciclo e non lascia un PASS su un ingresso presentato, su un'apertura fuori perimetro, su una forma storica inesatta o su una seconda testa. Non si raccomanda perché è la più breve. L'opzione 2 è più breve e lascia la classe incompleta. L'opzione 3 è ancora più breve e non consegna il gate. Chi apre questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: `OCOR-DEV-REM-0068`. Finché la richiesta è aperta non si modifica né si mergia `0f436d27ecb29b00f2c14efb03e3421032c3e88d`, non si apre la sua pull request, non si avvia il ciclo descritto dall'opzione 1, non si scrive `verify_request.json` e non si avvia il revisore. `OCOR-DEV-REM-0060` non si avvia. Il ciclo 4 di `OCOR-DEV-REM-0066` non parte. `EVIDENCE-INPUTS-AND-RETENTION` non si apre prima che `OCOR-DEV-REM-0068` sia su `origin/main`. VF-001–VF-009 non si segnano `PASS` in questa pubblicazione. Il VF-007 del verdetto di riprogettazione non si segna `PASS` e non entra in nessuna opzione.

Nessun nuovo `DEC-*`. Nessuna modifica a `inputs/`, ai record sigillati, ai gate, alle soglie o ai claim da questa pubblicazione. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. L'estensione dell'allowlist per il percorso di questa richiesta è un change set a parte e non fa parte di questa pubblicazione: il validatore del piano non si modifica qui.
