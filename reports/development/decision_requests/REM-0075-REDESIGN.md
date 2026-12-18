# REM-0075-REDESIGN

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`.

Implementatore di questa pubblicazione: OpenCode, modello `opencode-go/subq-savant-1.4-free`, fornitore Subquadratic.

## Contesto

`OCOR-DEV-REM-0075` («Strumenti di evidenza», aperta da `FABLE52-EVIDENCE-TOOLS-VERSIONING (2026-12-10)`) porta in `scripts/evidence_tools/` gli strumenti di evidenza che i record citano da fuori del repository, con parità provata e backend reali. Il branch dell'unità è `governed/ocor-dev-rem-0075-evidence-tools`, con base `018c04106c8b0094253072518ef7d9ed6a0d1126` e HEAD `22c7474bf015d08a4ffd023e5f3400591fc6622b`.

Due verifiche indipendenti consecutive hanno dato `NO_GO`:

- `OCOR-DEV-REM-0075-803ee4035f07-0`, sull'HEAD `803ee4035f07b83a74b4fbfbc236ba2a61f562ec`: quattro finding bloccanti e due non bloccanti;
- `OCOR-DEV-REM-0075-22c7474bf015-1`, sull'HEAD `22c7474bf015d08a4ffd023e5f3400591fc6622b`: un finding bloccante `high` e due non bloccanti `low`.

Il ciclo di riparazione 1 ha chiuso tre dei quattro bloccanti del primo verdetto: il probe di mutazione vuoto, la campagna legata a un HEAD diverso e la prova live dei dinieghi SPIRE. Il bloccante della classe dei depositi si è ripetuto, ed è oggi il solo bloccante del secondo verdetto. Per `DECISIONI-AL-PO (2026-11-16)`, punto 2, quando due verdetti consecutivi hanno un finding bloccante della stessa classe non c'è un altro ciclo automatico: l'unità torna al progetto con questa richiesta.

La storia già pubblicata delle occorrenze del prefisso della home e del nome della postazione non si riapre: `STORIA-PUBBLICATA (2026-12-18)` ha deciso che per quella classe la storia non si riscrive, i file correnti si redigono con un commit nuovo e non serve una richiesta.

## Finding bloccanti affiancati per classe

| Classe | `OCOR-DEV-REM-0075-803ee4035f07-0` (HEAD `803ee403`) | `OCOR-DEV-REM-0075-22c7474bf015-1` (HEAD `22c7474b`) |
| --- | --- | --- |
| `DEPOSITI-REDATTI (2026-12-17)`, controllo aggiunto da una decisione del PO | **VF-003, bloccante, `high`.** Il dossier non riporta lo SHA-256 finale di sei strumenti depositati: l'indice di provenienza non è completo per ogni file. Percorso: `reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md:109-315`. | **VF-001, bloccante, `high`.** Il file `artefacts/campaign-result.json` depositato contiene 20 percorsi reali della home; il comando di redazione conservato nel record ne contiene uno; il JUnit depositato contiene il nome della postazione. Tre dei dodici artefatti non hanno voce d'indice né esito di scansione, e il controllo dei digest lo accetta. Percorso: `reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/campaign-result.json:40`. |
| `EVIDENCE-PATHS-ALLOWLIST-PRECHECK (2026-11-09)` | VF-006, non bloccante, `low`. | VF-002, non bloccante, `low`: `allowlist_precheck.proven_paths` ha 9 percorsi con prefisso ripetuto e non include i tre artefatti nuovi. |
| `PRE-CAMPAIGN-REVIEW (2026-10-26)` | nessuno | VF-003, non bloccante, `low`: il blocco `preventive_review` non riporta l'impronta dell'esito. |
| Chiusi nel ciclo di riparazione 1 | VF-001 (probe di mutazione vuoto), VF-002 (campagna su HEAD diverso), VF-004 (dinieghi SPIRE solo simulati) | - |
| Non bloccanti rimasti | VF-005 | VF-002, VF-003 |

Entrambi i finding bloccanti citano `DEPOSITI-REDATTI (2026-12-17)` nel proprio testo: il primo come indice di provenienza incompleto, il secondo anche come byte non redatti e scansione assente.

## Causa comune

L'albero dell'evidenza dell'unità si produce a mano, fuori da una procedura del repository, e il controllo che dovrebbe accorgersene verifica soltanto ciò che il record dichiara già.

- **Nessuna procedura di deposito.** I file entrano in `reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/` per copia, la redazione è una sostituzione testuale eseguita a mano e l'indice è compilato a mano. Il modello dell'indice pretende `original_commit` (`reports/tests/rem0075_record_tools.py`, funzione `_artefacts`, riga 626), quindi per indicizzare un artefatto i suoi byte non redatti devono essere stati committati.
- **Il controllo guarda solo le voci presenti.** `scan_digests` (`reports/tests/rem0075_record_tools.py`, riga 768) scorre le chiavi di `artifact_digests` e le voci di `provenance_index.artefacts`; non confronta l'insieme dei file in `artefacts/` con l'indice e non legge i byte depositati per cercare una classe vietata.
- **Lo scanner non può rilevare ciò che dichiara.** Il comando di scansione registrato nell'indice non riconosce gli indirizzi di posta non `noreply` né gli indirizzi di rete privati; non ha classi per il nome della postazione né per le assegnazioni di credenziali; non ha un controllo positivo. Un esito «nessuna corrispondenza» per quelle classi non prova nulla.
- **Le tracce si scrivono, non si generano.** `allowlist_precheck`, `preventive_review` e `pre_campaign_gate` sono campi liberi del record, compilati a mano e mai confrontati con il commit di esecuzione.

La conseguenza è che lo stesso difetto si ripresenta a ogni deposito, su file nuovi, e ogni riparazione chiude il caso nominato e non la classe: è il difetto di metodo descritto da `SELF-CHECK-CLASS-COVERAGE (2026-11-08)`.

## Fatti misurati all'HEAD `22c7474b`

Misurati il 2026-12-18 con comandi in sola lettura nel worktree dell'unità:

- `artefacts/` contiene 12 file; `provenance_index.artefacts` ha 9 voci; `artifact_digests` ha 10 chiavi.
- `artefacts/campaign-result.json` contiene 20 occorrenze del prefisso reale della home, nei campi `lanes[*].mounts` e `lanes[*].provision.repository`.
- `provenance_index.redaction.command` nel record contiene il prefisso reale della home.
- l'attributo `hostname` dell'elemento `testsuite` di `artefacts/suite-rem0075.junit.xml` porta il nome della postazione.
- `preventive_review` ha le chiavi `authority`, `findings`, `head`, `request`, `reviewer`, `status`: nessuna impronta dell'esito.
- `raw_output_redactions` ha due frasi generiche, senza file, posizione né classe.
- `scripts/evidence_tools/registration.py` definisce i pattern `HOME` e `EMAIL` (righe 68-69) e nessuna classe per il nome della postazione, per gli indirizzi di rete privati o per le assegnazioni di credenziali.

## Opzioni

### Opzioni del quesito A

A1. **Deposito unico, indice esatto e controllo fail-closed con prova positiva.** È la soluzione completa: una sola procedura versionata fa entrare i byte in `artefacts/`, e il controllo fallisce su ciò che manca e su ciò che non deve esserci.

   Contratto dell'unità risultante:

| # | Criterio di accettazione | Prova |
| --- | --- | --- |
| 1 | Un solo comando versionato deposita un file: scansiona, redige, scrive il file, la voce d'indice e il registro delle sostituzioni. Nessun file entra per copia manuale. | Un deposito sintetico produce i tre oggetti; un deposito a mano è rifiutato dal controllo. |
| 2 | Copertura esatta: per ogni file in `artefacts/` una e una sola voce in `provenance_index.artefacts` e una chiave in `artifact_digests`; nessuna voce o chiave in più. | Casi negativi: file senza voce, file senza chiave, voce in più, voce duplicata. |
| 3 | Ogni voce porta `repository_path`, `origin_path` scritto con `~`, `original_sha256`, `deposited_sha256`, `redacted`, i conteggi per classe e `scan` con lo strumento nel repository, la sua impronta al commit di esecuzione, le classi e l'esito. `original_commit` è rifiutato. | Un caso per ogni campo mancante o malformato; una voce con `original_commit` è rifiutata. |
| 4 | I byte depositati, il record e il dossier si scansionano per le classi: home, intestazioni PEM, formati noti di token, assegnazioni a nomi sensibili, posta non `noreply`, indirizzi di rete privati, nome della postazione. Ogni classe ha un controllo positivo su un campione sintetico e un caso negativo sul file reale. | Il campione con una istanza per classe è tutto rilevato; il file reale pulito non produce rilievi. |
| 5 | `redacted` è vero se e solo se ci sono sostituzioni registrate; le due impronte differiscono se e solo se `redacted` è vero. | Un caso per ciascuno dei due sensi. |
| 6 | Il registro delle sostituzioni ha una voce per sostituzione con file, posizione e classe, mai il valore. | Un registro che contiene una classe vietata è rifiutato. |
| 7 | `--originals <dir>` confronta gli originali conservati: assente, impronta diversa o redazione diversa dal deposito sono un errore. Senza l'opzione, l'uscita dichiara il confronto `NOT_EXECUTED`, mai `PASS`. | Un caso positivo e uno negativo per ciascuna condizione. |
| 8 | La suite dell'unità esegue `scan_digests` sul record reale: un deposito fatto fuori procedura fa fallire la suite da solo. | Una copia alterata del record produce il fallimento atteso. |
| 9 | Il produttore SPIRE registra comandi con percorsi relativi al repository e non scrive nella directory tracciata se `OCOR_REM0075_ARTEFACTS` manca. | Test senza Docker; la matrice live rieseguita resta verde. |
| 10 | Le tracce si generano: `allowlist_precheck` con un comando che crea i segnaposto in un worktree temporaneo, `preventive_review` con l'elenco di tutte le revisioni dell'unità e l'impronta di ciascun esito, `pre_campaign_gate` con l'HEAD del commit di esecuzione. | La scansione dei ruoli confronta ogni traccia con il commit di esecuzione: `FAIL` sull'HEAD `22c7474b`, `PASS` sul nuovo. |

   Esempio completo, dal produttore al consumatore.
   - Produttore: la campagna scrive il risultato con percorsi assoluti della home. La procedura di deposito, `scripts/evidence_tools/deposit.py` con il suo test `reports/tests/test_rem0075_deposit.py`, legge il file, trova 20 occorrenze, le sostituisce con `~`, scrive il file redatto e la voce `{"repository_path": "reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/campaign-result.json", "origin_path": "~/.ocor-codex/rem-0075/campaign-final/campaign_result.json", "original_sha256": "<impronta dei byte originali>", "deposited_sha256": "<impronta dei byte depositati>", "redacted": true, "redactions": {"home": 20}, "scan": {"tool": "scripts/evidence_tools/registration.py", "tool_sha256": "<impronta al commit di esecuzione>", "classes": ["home", "email", "hostname", "private-ipv4", "pem", "token", "credential-assignment"], "result": "PASS"}}`; il registro riceve `{"file": "campaign-result.json", "class": "home", "positions": ["lanes[0].mounts", "lanes[0].provision.repository", "..."], "count": 20}`, senza i valori.
   - Consumatore: `scan_digests` legge la directory. Se `campaign-result.json` manca dall'indice, `FAIL` con il percorso. Se contiene ancora il prefisso reale, `FAIL` con file, riga e classe. Se `redacted` è vero senza sostituzioni, `FAIL`. Sul deposito corretto: 12 file, 12 voci, 12 digest, `PASS`.

   Costo stimato: 10 iterazioni. Base: sette gruppi di RED/GREEN (contratto e RED dei depositi; `scan_digests`; scanner; procedura di deposito; produttore SPIRE; tracce; qualifica con campagna, record e verifica), più una iterazione per la campagna e una per gli esiti della revisione preventiva.

A2. **Correzione dei soli casi dei due verdetti.** Redige i tre file e il comando del record, aggiunge tre voci d'indice con il modello attuale, completa la traccia dell'allowlist e aggiunge l'impronta dell'esito della revisione.

   Contratto dell'unità risultante:

| # | Criterio di accettazione | Prova |
| --- | --- | --- |
| 1 | I tre file senza voce ricevono una voce d'indice con `original_commit` del commit che contiene i byte originali, impronta originale e depositata, esito della scansione e redazioni. | La copertura dei 12 file è completa. |
| 2 | `campaign-result.json`, il comando del record e il JUnit si redigono: prefisso della home con `~`, nome della postazione con un segnaposto fisso. | La ricerca del controllo del verdetto dà zero righe reali. |
| 3 | `preventive_review` porta l'impronta dell'esito della revisione `OCOR-DEV-REM-0075-09b0da7e8227-pre`. | L'impronta coincide con il file. |
| 4 | `allowlist_precheck.proven_paths` non ha prefissi ripetuti e comprende i percorsi di evidenza cambiati fra commit di esecuzione e HEAD. | Il confronto con `git diff --name-only` coincide. |
| 5 | I digest dipendenti si ricalcolano e il controllo del modello a due commit si ripete. | `scripts/check_execution_commit_inputs.py` dà `PASS`. |

   Esempio completo, dal produttore al consumatore.
   - Produttore: chi prepara il record copia il file della campagna, esegue la sostituzione della home e del nome della postazione, aggiunge tre voci d'indice e aggiorna l'impronta del controllo.
   - Consumatore: il verdetto successivo ripete la ricerca del prefisso reale e il confronto fra file presenti e voci d'indice: zero righe reali e 12 voci su 12 file.

   Lascia incompleto ciò che la causa comune descrive: `scan_digests` continua a verificare solo le voci presenti, non scansiona i byte, il modello dell'indice continua a richiedere originali committati, le tracce restano scritte a mano. Al deposito successivo il difetto si ripresenta.

   Costo stimato: 3 iterazioni (redazione e indice; tracce; digest, record e qualifica).

### Opzioni del quesito B

Riguarda gli identificativi SPIFFE degli agenti attestati che compaiono negli artefatti live: per costruzione incorporano il join token consumato all'attestazione. Il token è monouso, il server e la CA sono usa e getta, e non è un segreto operativo vivo; è comunque un valore in forma di token, e oggi la scansione non lo dichiara.

B1. **Segnaposto stabile, con classe dichiarata.** La scansione dichiara la classe «identificativo SPIFFE di agente attestato che incorpora il join token». Ogni valore distinto si sostituisce con un segnaposto stabile (`SPIFFE-AGENT-<n>`), e nel record va la mappa fra `n` e lo SHA-256 del valore, mai il valore. Lo stesso valore ha lo stesso segnaposto in tutti i file dell'unità, così i confronti fra campi che il test fa sui valori restano possibili: due campi uguali hanno lo stesso segnaposto, due campi diversi ne hanno di diversi.

   Contratto: i criteri 4, 5 e 6 dell'opzione 1 del quesito A si applicano con questa classe in più; un test verifica che la mappa conservi la distinzione e l'uguaglianza dei valori originali. Esempio: il test live scrive l'identificativo dell'agente; la procedura di deposito lo sostituisce; un test che confronta il campo `agent` prima e dopo l'attestazione continua a vedere i due valori uguali. Costo: 1 iterazione.

B2. **Valori conservati, classe dichiarata non segreta.** La scansione dichiara la classe e il record motiva che il token è consumato, monouso, con CA usa e getta, quindi non è una credenziale viva. Nessuna sostituzione.

   Contratto: il criterio 4 dell'opzione 1 del quesito A riporta per questa classe `DECLARED-NOT-REDACTED` con la motivazione; gli altri criteri restano. Esempio: il verdetto successivo legge la dichiarazione e la motivazione accanto agli artefatti. Costo: 1 iterazione. Lascia incompleto che un valore in forma di token resta nel repository pubblico e ogni scanner futuro lo segnalerà.

B3. **Artefatti non depositati.** Gli artefatti che contengono questi identificativi non entrano in `artefacts/`; se ne deposita solo l'impronta.

   Contratto: il criterio 2 dell'opzione 1 del quesito A si applica escludendo quei file, con la loro impronta nel record. Esempio: il record cita l'impronta del live e il file resta fuori. Costo: 2 iterazioni, perché urta l'opzione B1 di `REM-0075-EVIDENCE-AND-PARITY (2026-12-18)`, che richiede la prova live depositata: va superseded insieme a questa scelta. Lascia incompleto che la prova dei dinieghi non è più ispezionabile dal repository.

## Raccomandazione

Opzione 1 del quesito A e opzione 1 del quesito B: sono le uniche che eliminano la causa comune con un controllo che può fallire per la ragione giusta, e conservano la prova live senza depositare valori in forma di token.

## Impatto

- File toccati dall'opzione 1 del quesito A: `reports/tests/rem0075_record_tools.py`, `reports/tests/test_rem0075_record_tools.py`, `scripts/evidence_tools/deposit.py` (nuovo), `reports/tests/test_rem0075_deposit.py` (nuovo), `reports/tests/test_rem0075_spire_live_denials.py`, `reports/assurance/OCOR-DEV-REM-0075-RCCAD/OCOR-DEV-REM-0075.json`, `reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md`, gli artefatti della directory, `scripts/validate_ocor_development_plan.py` per i percorsi nuovi e i due file di piano.
- La campagna della verifica precedente non si trasferisce: cambiano input dichiarati, quindi cambia il commit di esecuzione (`REM-0075-EVIDENCE-AND-PARITY (2026-12-18)`, opzione A1).
- Nessun record sigillato cambia; nessun manifest è toccato; nessuna riqualifica: l'unità non dà credito ad alcun task. `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
