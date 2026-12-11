# OCOR-DEV-REM-0063-0031-INPUT-DRIFT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI 0.170.0, modello ed effort non esposti alla sessione, OpenAI.

## Contesto

`OCOR-DEV-REM-0063-PARTITION-ALIGNMENT (2026-12-10)`, opzione 1, autorizza la composizione dei workflow, del guard e dell’indice inverso nella PR #722. Chiede di fermare la pubblicazione se occorre riqualificare un task completato. Lo stesso vincolo è al punto 7 di `REM-0063-AMMISSIONE-PARTI (2026-12-10)`. La misura della richiesta precedente riguardava i file del riallineamento. La prova sul risultato del merge ha trovato una deriva fra il sorgente MCP già nel candidato e un ingresso di 0031 misurato e sigillato da NCP-U12.

| Oggetto | Misura |
|---|---|
| Base del merge | `e0b2546b0423c63abb725e8aabe7631d432409da` |
| Checkpoint del candidato | `7343d962ac62828feed3159c4d319c49e5e0eb19` |
| Testa corrente di 0031 | `OCOR-DEV-0031-requalified-rem0060-df57e2bc9a4f`, in `reports/evidence/G3/OCOR-DEV-0031.requalified-rem0060.json` |
| Ingresso misurato | `ocor-runtime/src/ocor_runtime/c1/codegen.py`, Git blob `6d0ffb384d660923d1b520f54df92c67935b83cf`, SHA-256 `e564ee4a80bf84c87f5f725603dcfc40072358b679ea91b49aad561461e970b3` |
| Ingresso nel merge | Stesso percorso, Git blob `7aa6a2ec954115e52348ac4b475fc966281558bb`, SHA-256 `d5036fc3072e4761db98b5a8fed1b5b6a7da1b0e5d0f4bca4e11e4adb2d34e99` |

Sul merge locale, `python scripts/validate_current_evidence_head.py --root .` esce 0, seleziona 75 teste e conferma l’identità di 0031 indicata nella tabella. `python scripts/validate_evidence_input_drift.py --root .` esce 1, controlla 729 ingressi di 75 task e riporta una sola deriva, su quell’ingresso di 0031. Lo stdout del secondo comando ha SHA-256 `6afb5f865d0fb93d3b5b98a2839d179ce1641b8ae0be0151b90e1e10bb1ab226`. Il confronto dei blob si ripete con `git show <rev>:ocor-runtime/src/ocor_runtime/c1/codegen.py | sha256sum` per le due revisioni in tabella. La prova locale è stata annullata senza un commit di merge. La PR #722 resta a `ff8561a962b7f24c68d220981b9590e438fd9131`.

## Quesito

Si autorizza una sola riqualifica con ingressi misurati di `OCOR-DEV-0031`, sulla combinazione del mission thread di NCP-U12 e del generatore del profilo MCP già verificato per REM-0063, nello stesso change set della PR #722?

## Opzioni

1. **Qualificare 0031 sul risultato del merge e integrare nella PR #722.** Superare espressamente la fermata di `REM-0063-AMMISSIONE-PARTI (2026-12-10)`, punto 7, e quella dell’opzione 1 di `OCOR-DEV-REM-0063-PARTITION-ALIGNMENT (2026-12-10)` per la sola deriva di `codegen.py` della testa corrente di 0031. Riprendere dal checkpoint, comporre i quattro conteggi e le guardie come già deciso, poi congelare l’albero di esecuzione. Sullo stack reale pinned eseguire il modulo di 0031 `ocor-runtime/tests/mission_thread/test_first_governed_slice.py` senza modifiche, con lo stesso comando di regressione del record corrente e la misura A1 estesa a tutti i processi. Aggiungere solo `reports/evidence/G3/OCOR-DEV-0031.requalified-rem0063-partition-alignment.{json,log,trace,xml}` per record, log, traccia e JUnit, la relativa nuova voce di `reports/evidence/G3/MANIFEST.json`, e le sole voci necessarie per quei quattro percorsi nel validatore del piano con l’assestamento dei due file di piano. Se il formato degli artefatti impone un percorso diverso, il perimetro va deciso prima di scrivere il record. La riqualifica è di sola regressione, senza risultati per requisito, con `supersedes` verso la testa corrente misurata su `origin/main` alla pubblicazione. Conservare i record sigillati, i casi e le asserzioni di NCP-U12 e i blob di produzione del merge. Una deriva nuova, una testa inattesa o un test fallito fermano la pubblicazione. Criteri e oracoli nella tabella sotto. Seguono gate locale, revisione preventiva, nuovo run CI e verifica indipendente come nell’opzione di composizione. Stima: tre iterazioni per riallineamento, qualifica e integrazione.
2. **Preservare il candidato in attesa di una nuova collocazione.** Mantenere #722 e il checkpoint con la fermata originale. Nessun cambiamento alle campagne o ai record. Questa opzione lascia irrisolta la deriva accertata e il percorso verso REM-0070. Un futuro change set richiederebbe una decisione sulla separazione della consegna MCP e la riqualifica di 0031 su un albero che contenga la consegna esatta. Stima: una registrazione di stato ora, più il ciclo completo del change set futuro.

## Criteri per l’opzione 1

| Passo | Criterio di accettazione | Oracolo |
|---|---|---|
| Esecuzione di 0031 | Tutti i casi del modulo raccolti sul commit di esecuzione terminano con zero fallimenti, errori e skip. Il confronto con il modulo su `origin/main` dà identità di byte. | JUnit, raccolta pytest e blob Git |
| Ingressi e deposito | Il record riproduce le letture effettive e aggiunge log, traccia e JUnit conservati con SHA-256, senza dipendenze da file sulla workstation. | Traccia A1, validatore del record e controllo del commit di esecuzione |
| Selezione | Entrambi i gate passano sul merge e selezionano una sola testa nuova di 0031. Una prova con un pin vecchio fallisce come nella misura riprodotta sopra. | `scripts/validate_current_evidence_head.py`, `scripts/validate_evidence_input_drift.py` |
| CI | Quattro conteggi misurati, guard di composizione e unioni JUnit esatte con i check obbligatori verdi sull’HEAD esatto. | `partition`, guard versionati e aggregatori CI |

Esempio positivo. Il generatore MCP del merge emette i propri artefatti, il mission thread di 0031 passa sullo stesso albero e i due gate concordano sulla testa nuova di 0031. Esempio negativo. Un record che conserva il digest di `codegen.py` di `origin/main` sul nuovo albero è respinto dal drift e la PR resta ferma.

## Raccomandazione

Opzione 1. Verifica il consumo effettivo del generatore nell’albero da integrare e risolve l’unica deriva osservata. L’opzione 2 preserva il checkpoint e lascia pendenti la consegna MCP e il percorso verso G6.

## Impatto

Bloccata l’integrazione di `OCOR-DEV-REM-0063`. `OCOR-DEV-REM-0070` segue la sua integrazione secondo `RUOLI-REM-0070 (2026-12-10)`, punto 2. Nessun nuovo `DEC-*`. `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Disposition del PO

`OCOR-DEV-REM-0063-0031-INPUT-DRIFT (2026-12-11)`. Opzione 1 adottata, decisa per conto del PO, modello `claude-opus-5-5`, effort `max`. Il blob della richiesta al commit `3dd7e754a08c6cd9bfd0ec896cc082f2f49a9624` ha SHA-256 `6f94df836ec858cc73888dfcc3e21a0a8a104609041d49377652c947b9203fcd`.

La decisione autorizza la riqualifica con ingressi misurati di `OCOR-DEV-0031` sul risultato del merge, nella PR #722 e nei percorsi dell’opzione adottata. L’attuazione riparte dal checkpoint `7343d962ac62828feed3159c4d319c49e5e0eb19`.
