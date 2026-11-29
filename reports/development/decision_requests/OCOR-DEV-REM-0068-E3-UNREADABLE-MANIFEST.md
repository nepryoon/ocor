# OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST

Stato: `CLOSED_WITHOUT_ADOPTED_OPTION`.
Disposition: rinviata per riformulazione, modello gpt-6.2-astra, effort ultra. Nessuna opzione è adottata. Il file pubblicato a `f640c901c275322135e9e6faa6e174113838b5d0` resta sha256 `e83fbd80ad45e1789b33ca6b966f0ecc7f6afd1570d2745bfbed849a4b576129`. La richiesta successiva è `OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST-REFORMULATION`, commit `86690dcf620dc3baba93a648b5e4c286feeb41f5`, sha256 `4552339c545edfe3aedc7dcd61dd7905135ef837b51085e33caafcca310078ee`, branch `governed/decision-request-ocor-dev-rem-0068-e3-unreadable-manifest-reformulation`, senza pull request. Nessuna sua opzione è applicata. Non si aggiunge un commit sul branch `governed/ocor-dev-rem-0068-current-head`. Non si avvia la campagna. Claim invariati. Questo branch non si integra.
Livello: normativo. La questione tocca un criterio di accettazione del gate della testa corrente e una frase dell'opzione 1 già adottata di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)`. Nessun nuovo `DEC-*`.
Head di `origin/main` alla pubblicazione: `b668d36e4a66da30b8411f88b6b66e2bd23cb2ea`.
Candidato: branch `governed/ocor-dev-rem-0068-current-head`, base `23e6b62c36627de91cb85329b9a1164f3219cd53`. Il RED è `ada3d51679895cae7105f9cb194a0c60f08ae000`. Il GREEN è `c465bda69618409547f285dbc0f6d939d91ac566`. Il commit successivo, solo sul modulo di test, è `b2e3bc51e1f99b189aaef84c4e9c02b6df24b79c`. Questa pubblicazione non aggiunge commit su quel branch, non lo mergia e non ne apre la pull request.
Decisione che impone questa richiesta: l'opzione 1 di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)`. Il file di quella richiesta al commit `f2adb7ee3b1ac7d2eccbab33175be58ad7d735a9` ha sha256 `4efa8735ad19f4a36c3c29d8e67654556f2f9c76477371d855efc515e2e4454a`. L'opzione 1 è già applicata. Due frasi di quell'opzione sono il punto colpito: «I test che questo verdetto registra verdi restano, con la stessa attesa» e «Il README non si modifica». Questa pubblicazione non cambia quel file e non applica una nuova opzione di quella decisione.
Implementatore dell'unità e di questa pubblicazione: Grok Build, modello `grok-4.7`, fornitore xAI. Revisione preventiva `OCOR-DEV-REM-0068-51ae5a00fca5-pre`, esito `BLOCKING_FINDINGS`, head revisionato `51ae5a00fca58e05ac0e01951fbc36ef7f27ca9f`, sha256 dell'esito `131431dc4de68313ca7239203b2cf4e84b70e26e1b69a3d6794709d2c0f24779`. Revisore: Claude Code, modello `claude-fable-5-2`, effort max, fornitore Anthropic, incarico `REVISORE-REM-0068 (2026-11-28)`. Non è un revisore di riserva. Il fornitore è diverso dall'implementatore e dal verifier Codex di OpenAI. Lo stesso modello ha redatto alcune decisioni delegate di questa unità: è il limite di indipendenza. Non si chiede una seconda revisione preventiva. Il verifier non è avviato.

## Contesto e perimetro

Il contratto è `reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md` sul candidato. La riga 28 dice che i test del ciclo 0 e della riprogettazione che i verdetti registrano verdi restano, con la stessa attesa, e che le celle dichiarate restano 69. La riga 71 dice che E3 riceve solo il manifest richiesto e i file che esso elenca, applica la classe 16 solo nella directory di quel manifest e non apre `reports/development/EXECUTION_STATE.json` né un file di un altro gate. La riga 72 dice che un documento oltre la profondità 11 è `UNREADABLE_JSON` che nomina il task, su ogni ingresso che lo carica, e che non si emette `RecursionError`.

Sul candidato `b2e3bc51e1f99b189aaef84c4e9c02b6df24b79c`, in `scripts/validate_current_evidence_head.py`, `_acquire_e3` alle righe 1488-1493 lascia `allowed` a `None` quando il manifest richiesto è illeggibile o assente. `_directory_records`, riga 1442, con `allowed is None` apre ogni JSON di quella directory. Il docstring alle righe 1479-1480 dice che così il finding illeggibile conserva il task nominato da quei record. E3 non apre lo stato di esecuzione. Se non resta alcun record, `_e3_task` restituisce `UNSCOPED`.

La cella (17, E3) è in `reports/tests/test_validate_current_evidence_head.py`, riga 793. Il manifest è illeggibile e il mondo contiene un record del task `OCOR-DEV-0099`. L'attesa è `UNREADABLE_JSON`. L'oracolo `_manifest_outcome`, riga 612, emette `UNREADABLE_JSON` su `OCOR-DEV-0099` prima del ciclo sui record, perché il manifest è illeggibile. La produzione legge il record della directory e nomina lo stesso task. Il confronto fra oracolo e produzione resta verde. Se E3 si fermasse al manifest e non aprisse altri file, la stessa cella diventerebbe `UNREADABLE_JSON` su `UNSCOPED` e il confronto verde fallirebbe. Quella attesa è fra i test che il verdetto `OCOR-DEV-REM-0068-8ed01d00ecd3-0` registra verdi. Il documento di quel verdetto ha sha256 `b2b6ee155b9909deeae53e25fc9e37fe7f6619db5d311c3fca438dd87e32e97c` e l'HEAD rifiutato è `8ed01d00ecd3b31bd3f17fd337ee882e4d574484`.

`Store.files` elenca in profondità il prefisso che riceve. E3 gli passa la directory del manifest richiesto, non `reports/evidence` per intero: un manifest assente di `reports/evidence/G0/MANIFEST.json` non elenca un altro gate. La questione aperta è il corpo dei JSON di quella stessa directory, non la visita di un altro gate.

Le altre correzioni della stessa revisione, sul manifest leggibile, sulla ricerca dei cicli, sulla coppia surrogata e su `OSError`, sono nei commit citati sopra. Non dipendono da questa scelta e non si disfano. Il manifest leggibile già scarta i record non elencati in `_narrow_e3`, riga 1521, e ne conserva il nome. Questa richiesta non riapre quel percorso e non cambia la cella (17, E1): lì il JSON illeggibile non elencato resta `UNREADABLE_JSON` sul task, perché E1 legge il corpo.

Nessuna delle due letture sta dentro l'opzione 1 già adottata. Fermare la lettura della directory cambia l'attesa di un test verde. Scrivere la lettura nel contratto modifica il README. Per questo si apre una sola richiesta, prima della campagna, e non si avvia la campagna su un HEAD che dipende dalla scelta. `OCOR-DEV-REM-0060` non parte. Il ciclo 4 di `OCOR-DEV-REM-0066` resta fermo. `EVIDENCE-INPUTS-AND-RETENTION` non si apre. `vf004_schema_conformance` resta `NOT_CORRECTED` e non è `PASS`. Il VF-007 del verdetto di riprogettazione non è `PASS`. Con un `NO_GO` della verifica non c'è un altro ciclo.

Il percorso di questo file non è nell'allowlist di `scripts/validate_ocor_development_plan.py`. Questa pubblicazione non modifica quel validatore. Non si apre una pull request di questo file.

## Quesito

Quando il manifest richiesto è illeggibile o assente, E3 apre solo quel manifest, oppure continua a caricare i JSON della sua directory così che `UNREADABLE_JSON` possa nominare il task che quei record portano?

## Opzioni

1. **Chiudere la classe: il manifest illeggibile non ha membri.** Non si attua in questa pubblicazione. Un manifest illeggibile o assente non elenca membri. E3 apre solo il manifest richiesto e non apre un JSON della directory. Il finding è `UNREADABLE_JSON`. Il task è `UNSCOPED`: E3 non apre `reports/development/EXECUTION_STATE.json` e il corpo del manifest non fornisce un `task_id`. La cella (17, E3) passa da `UNREADABLE_JSON` su `OCOR-DEV-0099` a `UNREADABLE_JSON` su `UNSCOPED`. L'oracolo `_manifest_outcome` e il ramo `allowed is None` di `_acquire_e3` cambiano insieme. Prova positiva: manifest illeggibile, un JSON nella stessa directory, E3 non legge quel JSON e il finding è `UNREADABLE_JSON` su `UNSCOPED`. Prova negativa: se la produzione torna a leggere la directory, il finding nomina `OCOR-DEV-0099` e non concorda con l'oracolo. Il README non si modifica in questa opzione: la riga 71 già limita E3 al manifest e ai file elencati, e un manifest illeggibile non ne elenca. La riga 72, che chiede il nome del task, è soddisfatta da `UNSCOPED` quando il task non si può leggere senza aprire un altro file. Le altre 68 celle e i test verdi che non dipendono da questa lettura restano, con la stessa attesa. Lo script di drift resta byte-identico. Nessun record sigillato si riscrive. Non si chiede una seconda revisione preventiva. La campagna parte sull'HEAD che contiene questa modifica, non su `b2e3bc51e1f99b189aaef84c4e9c02b6df24b79c`. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore. Il produttore scrive in `reports/evidence/G0` un manifest illeggibile e il record `head.json` del task `OCOR-DEV-0099`. Il consumatore E3 apre solo `reports/evidence/G0/MANIFEST.json`, non apre `head.json`, non apre lo stato e restituisce `UNREADABLE_JSON` su `UNSCOPED`. Costo stimato: un commit di codice, la campagna e la verifica, circa tre iterazioni. Non è la stima più breve. Colpisce la frase «I test che questo verdetto registra verdi restano, con la stessa attesa» dell'opzione 1 di `OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28)`, limitatamente a questa cella. Claim invariati.

| Criterio | Prova |
| --- | --- |
| E3 non apre un JSON della directory se il manifest è illeggibile o assente | audit delle aperture vuoto su `head.json` |
| Il finding è `UNREADABLE_JSON` su `UNSCOPED` | CLI, `select_graph` e oracolo sulla cella (17, E3) |
| La cella (17, E1) non si sposta | lo stesso JSON illeggibile non elencato resta `UNREADABLE_JSON` sul task |
| Il README non cambia | `git diff` del README vuoto |
| Drift byte-identico; record sigillati non riscritti | `git diff` di quei percorsi vuoto |
| `vf004_schema_conformance` non è `PASS` | stesso `NOT_CORRECTED` |

2. **Tenere i JSON della directory e scriverlo nel contratto.** Non si attua in questa pubblicazione. Se il manifest è illeggibile o assente, E3 continua a caricare i JSON della sola directory di quel manifest, così il finding può nominare l'unico task che quei record portano. La cella (17, E3) resta `UNREADABLE_JSON` su `OCOR-DEV-0099`. L'oracolo descrive quella lettura e non descrive la lettura di un altro gate. Il README, riga 71, riceve l'eccezione esplicita: un manifest illeggibile o assente non elenca membri e la directory di quel manifest resta caricata al solo scopo di nominare il task. Il ramo `allowed is None` resta. Una prova negativa mostra che un JSON di un altro gate non è aperto. Lo script di drift resta byte-identico. Nessun record sigillato si riscrive. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore: lo stesso manifest illeggibile e `head.json`; il consumatore E3 legge `head.json`, non legge un altro gate e restituisce `UNREADABLE_JSON` su `OCOR-DEV-0099`. Costo stimato: un commit di contratto e la campagna, circa due iterazioni. È più breve dell'opzione 1 e lascia alla riga 71 un'eccezione. Colpisce la frase «Il README non si modifica» della stessa opzione 1. Claim invariati.

| Criterio | Prova |
| --- | --- |
| La cella (17, E3) resta `UNREADABLE_JSON` su `OCOR-DEV-0099` | lo stesso confronto oracolo e produzione |
| L'eccezione è scritta alla riga 71 | diff limitato al README |
| Un altro gate non è aperto | audit delle aperture |
| I test verdi non si allentano | stesse attese sulle altre celle |
| Drift byte-identico | `git diff` dello script di drift vuoto |

3. **Non cambiare questo comportamento.** Non si attua come scelta nuova di codice: è il comportamento già pubblicato su `b2e3bc51e1f99b189aaef84c4e9c02b6df24b79c`. `allowed is None` resta. La cella (17, E3) resta `UNREADABLE_JSON` su `OCOR-DEV-0099`. Il README non si modifica. I JSON della directory di un manifest illeggibile restano caricati. Non si avvia la campagna su una lettura che questa richiesta non ha adottato. Le correzioni del manifest leggibile, della ricerca dei cicli, della coppia surrogata e di `OSError` restano sul candidato e non dipendono da questa scelta. Il contratto che ne risulta è la tabella sotto. Esempio dal produttore al consumatore: il comportamento osservato oggi, senza un commit ulteriore su questo punto. Costo stimato: nessun commit di codice per questo punto. È la più breve e non chiude la classe della riga 71. Claim invariati.

| Criterio | Prova |
| --- | --- |
| Nessun commit ulteriore su `_acquire_e3` per il manifest illeggibile | `git diff` di quel ramo vuoto rispetto a `b2e3bc51e1f99b189aaef84c4e9c02b6df24b79c` |
| La cella (17, E3) resta quella verde | stesso `UNREADABLE_JSON` su `OCOR-DEV-0099` |
| Il README non cambia | `git diff` del README vuoto |
| La classe della riga 71 resta aperta su questo punto | il docstring alle righe 1479-1480 resta |
| `vf004_schema_conformance` non è `PASS` | stesso `NOT_CORRECTED` |

## Raccomandazione

Opzione 1. È la sola che chiude la classe della riga 71 senza aprire altri file e aggiorna insieme la cella (17, E3) e l'oracolo. Non si raccomanda perché è la più breve. L'opzione 2 è più breve e modifica il README che l'opzione 1 già adottata non modifica. L'opzione 3 è ancora più breve e lascia la classe aperta. Chi apre questa richiesta non ne applica nessuna opzione.

## Impatto

Unità bloccata da questa richiesta finché è aperta: la campagna e il merge di `OCOR-DEV-REM-0068`. Finché la richiesta è aperta non si mergia il candidato, non si apre la sua pull request e non si avvia la campagna. `OCOR-DEV-REM-0060` non si avvia. Il ciclo 4 di `OCOR-DEV-REM-0066` non parte. `EVIDENCE-INPUTS-AND-RETENTION` non si apre prima che `OCOR-DEV-REM-0068` sia su `origin/main`. Le correzioni già pubblicate sul candidato, che non dipendono da questa scelta, restano. VF-004 dello schema resta `NOT_CORRECTED`. Il VF-007 del verdetto di riprogettazione non si segna `PASS`.

Nessun nuovo `DEC-*`. Nessuna modifica a `inputs/`, ai record sigillati, ai gate, alle soglie o ai claim da questa pubblicazione. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. L'estensione dell'allowlist per il percorso di questa richiesta è un change set a parte e non fa parte di questa pubblicazione: il validatore del piano non si modifica qui.
