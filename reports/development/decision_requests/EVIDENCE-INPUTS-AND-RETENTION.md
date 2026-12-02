# EVIDENCE-INPUTS-AND-RETENTION

Stato: `RESOLVED_PO_NORMATIVE_DECISION_REGISTERED_EXECUTION_QUEUED`.
Disposition: opzioni A1, B2 e C1 di `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`, decisa per conto del PO, modello `claude-fable-5-2`, effort max. La pubblicazione `ad7b6566521d5b4c138b26a996cb550520f410e8` non applicava alcuna opzione e resta sha256 `23ff29c78b3607d8382a6f04964fe279205054c507463fdc3ccbc1feb3b62352`. Questo commit registra la decisione. Il testo delle opzioni non cambia. Nessun nuovo `DEC-*`: la decisione non ne stabilisce uno.

Nota C1, senza cambiare stato né claim. I tre `environment.json` del fatto 6 non sono disponibili. Causa: ambienti di verifica cancellati dopo tre giorni; contenuto unico, non recuperato. Il verifier di una riqualifica futura di `OCOR-DEV-0059` o `OCOR-DEV-0061` li tratta come storici, non come prova corrente.
- Citato da `reports/evidence/G5/OCOR-DEV-0059.json`, percorso `/home/luca/.ocor-codex/verify-env/OCOR-DEV-0059-28173a069bee-1-env-recheck/environment.json`, sha256 `773d57322e96a0493eb8a1057bd89e98adf09ecf34abd4a809fe1b4fc1193ac5`.
- Citato da `reports/evidence/G6/OCOR-DEV-0061.json`, percorso `/home/luca/.ocor-codex/verify-env/OCOR-DEV-0061-42992d6713db-0/environment.json`, sha256 `6d8097b19948ad6e74ecb43f5d5621f03792d39893509da67ea574868ac9ace1`.
- Citato dallo stato per `OCOR-DEV-0058` in `reports/development/EXECUTION_STATE.json`, percorso `/home/luca/.ocor-codex/verify-env/OCOR-DEV-0058-353ef892ff6e-1/environment.json`, sha256 `f904b98e881e1cdfc58b99bede675e575995b32fe07ba1d2517262ccebab4a78`.

L'opzione A1 si attua nell'unità dedicata successiva, prima del ciclo 4 di `OCOR-DEV-REM-0066`. L'opzione B2 è adottata; il tetto di dimensione non è un numero nel testo, quindi non si inventa: l'unità che deve copiare gli artefatti si ferma e apre una decision request. La protezione provvisoria del fatto 7 resta finché la regola è in vigore e la storia è coperta.

Testo della pubblicazione, invariato da qui in poi. Richiesta aperta per istruzione del PO. Tre quesiti collegati, di livello normativo, su che cosa significa un record di evidenza sigillato: quali file dichiara come ingressi (quesito A), dove stanno le prove che cita (quesito B) e come si trattano tre prove già perse (quesito C). Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. Se serve un nuovo `DEC-*` lo stabilisce il PO.

## Contesto

Ogni unità che cambia `scripts/validate_ocor_development_plan.py`, `reports/tests/test_kind_teardown_observation.py` o altri file fissati riqualifica di sola regressione le teste di `OCOR-DEV-0005`, `OCOR-DEV-0050` e `OCOR-DEV-0082`. I record citano inoltre, con lo sha256, file che stanno solo sulla workstation, fuori dal repository. Una parte di quei file è stata cancellata dalla manutenzione degli ambienti di verifica, che li toglie dopo tre giorni.

## Fatti

1. Su `origin/main` `23e6b62c36627de91cb85329b9a1164f3219cd53` ci sono 41 record di riqualifica di `OCOR-DEV-0005`, 58 di `OCOR-DEV-0050` e 38 di `OCOR-DEV-0082`.
2. `scripts/validate_ocor_development_plan.py` è entrato negli ingressi di `OCOR-DEV-0005` con `reports/evidence/G0/OCOR-DEV-0005.requalified-rem0035.json` (21 ottobre 2026). I record precedenti non lo dichiaravano: `reports/evidence/G0/OCOR-DEV-0005.json` (2 settembre, tre ingressi), `OCOR-DEV-0005.requalified.json` (1 ottobre, tre ingressi), `OCOR-DEV-0005.requalified-rem0034.json` (19 ottobre, sette ingressi). Ogni successore lo ha poi ereditato.
3. `ocor-runtime/tests/tasks/test_ocor_dev_0005.py`, `test_ocor_dev_0050.py` e `test_ocor_dev_0082.py` non nominano il validatore del piano né `reports/tests/test_kind_teardown_observation.py`.
4. Misura dinamica fuori dal loop, non evidenza di progetto: il comando dei record di riqualifica (`pytest` sui tre moduli), eseguito su `23e6b62c` sotto un tracciamento delle chiamate di sistema di tutti i processi (apertura, lettura dei metadati, esecuzione), con Python 3.12.11 del lock: 214 test superati, come nel record. Nessun accesso a `scripts/validate_ocor_development_plan.py`, `reports/tests/test_kind_teardown_observation.py`, `reports/planning/OCOR_PLAN_RUN_STATE.json`, `.github/workflows/ocor-tooling-bootstrap.yml` o a un `MANIFEST.json`. File del repository letti: `.github/workflows/ocor-supply-chain.yml`, `reports/assurance/OCOR-DEV-REM-0034-RCCAD/synthetic-secret-occurrences.json`, due file di `reports/contracts/`, `scripts/ocor_bootstrap_lib.py`, `scripts/reset_test_environment.py`, più l'elenco della cartella `scripts/`. Sha256 della traccia: `3d1111aaf20e180dc5f354c4a302b59a414f7c77ec77506fc28feac58a3531dc`. Una sola esecuzione, fuori dalla workstation.
5. `OCOR-DEV-REM-0068-GUARD-ADMISSION` (branch `governed/decision-request-ocor-dev-rem-0068-guard-admission`, commit `49c04bae7696419ca1c00a80ed49858dcf197614`, fatto 3) richiede di nuovo le riqualifiche di `OCOR-DEV-0005` e `OCOR-DEV-0050`, perché le loro teste fissano `reports/tests/test_kind_teardown_observation.py`.
6. Su `origin/main` `3a82adb36b04d929716e15f157dde9f08a382270`, 596 record JSON in `reports/` citano con sha256 233 file della workstation. Controllo sulla workstation del 27 novembre 2026: 204 presenti e uguali, 7 cambiati (un file d'istruzioni citato con l'impronta del momento), 22 assenti. Dei 22 assenti, 16 hanno ancora una copia identica per sha256 sulla workstation (interpreti e strumenti); 6 stavano in ambienti di verifica cancellati dopo tre giorni, e fra questi 3 descrittori d'ambiente (`environment.json`) con contenuto unico sono persi: quelli citati da `reports/evidence/G5/OCOR-DEV-0059.json`, da `reports/evidence/G6/OCOR-DEV-0061.json` e dallo stato per `OCOR-DEV-0058`.
7. Dal 27 novembre 2026 i file di primo livello degli ambienti di verifica sono copiati ogni ora in un archivio della workstation in sola aggiunta, indirizzato per sha256. È una protezione provvisoria, fuori dal repository.

## Evidenze dalla letteratura (revisione completa, 27 novembre 2026)

- Quesito A, livello L1 sul principio: un esito resta valido se le sue dipendenze complete non cambiano; le dipendenze dichiarate divergono da quelle lette in entrambe le direzioni e si rilevano osservando l'esecuzione. Liu et al., ISSTA 2023, doi:10.1145/3597926.3598086; Elsner et al., ICSE-SEIP 2022, doi:10.1145/3510457.3513078; Zhang et al., ASE 2024, doi:10.1145/3691620.3695525; Wang, Pradel, Liu, PACMSE 2026, doi:10.1145/3832218; Maurina, Cazzola, Ghosh, TSE 2025, doi:10.1109/TSE.2025.3554403; Curtsinger, Barowy, USENIX ATC 2022, pp. 885–898; Lyu et al., ISSTA 2024, doi:10.1145/3650212.3652105, e TSE 2025, doi:10.1109/TSE.2025.3566225; Wu et al., ASE 2022, doi:10.1145/3551349.3556930. Livello L4 per la correttezza: Spall, Mitchell, Tobin-Hochstadt, CPP 2022, doi:10.1145/3497775.3503687. La misura deve comprendere le letture di cartelle (Curtsinger, Barowy) e non basta l'analisi statica (Wang et al.; Maurina et al.).
- Quesito B, livello L1 sul problema: gli artefatti tenuti fuori da un archivio durevole decadono e impediscono la riverifica. Liu et al., JSS 2024, doi:10.1016/j.jss.2024.112032; Samuel, Mietchen, GigaScience 2024, doi:10.1093/gigascience/giad113; ICSE 2026, doi:10.1145/3744916.3787813. Per i binari, l'identificazione con una descrizione fissata è sostenuta a livello L2 (Malka, Zacchiroli, Zimmermann, MSR 2025, doi:10.1109/MSR66628.2025.00115). Nessuno studio confronta direttamente il repository con un archivio esterno indirizzato per contenuto: quella scelta è giudizio ingegneristico.

## Opzioni

### Opzioni del quesito A

A1. **Ingressi uguali alle letture misurate.** Gli ingressi di una riqualifica di sola regressione sono i file che i suoi comandi leggono davvero. Si misurano con un tracciamento dinamico del comando esatto, al commit di esecuzione, su tutti i processi, comprese aperture, letture di metadati, elenchi di cartelle ed esecuzioni, più un controllo statico degli import. Il record riporta il comando di misura, il commit di esecuzione, il codice di uscita e lo sha256 della traccia, e la traccia è nel repository accanto al record. Un'unità dedicata riqualifica una volta `OCOR-DEV-0005`, `OCOR-DEV-0050` e `OCOR-DEV-0082` con questa regola, prima del ciclo 4 di `OCOR-DEV-REM-0066`; da allora un'unità che cambia solo file non letti da quei test non li riqualifica. Il verifier riesegue la misura sul commit di esecuzione: un file letto e non dichiarato, o un ingresso dichiarato e non letto, è un finding. Gate di drift e gate della testa corrente invariati.
A2. **Allowlist in un file non fissato.** L'allowlist esce da `scripts/validate_ocor_development_plan.py` e va in un file di dati che i record non fissano. Una riqualifica per lo spostamento; restano gli ingressi dichiarati e non letti, e ogni cambiamento del codice del validatore o di `reports/tests/test_kind_teardown_observation.py` ricrea la cascata.
A3. **Cascata generata.** Uno script scrive le riqualifiche di sola regressione in modo meccanico. Meno errori di registrazione, stesso numero di riqualifiche.
A4. **Nessun cambiamento.**

### Opzioni del quesito B

B1. **Archivio esterno indirizzato per contenuto.** Al sigillo, ogni file citato da un record e assente dal repository si copia in un archivio fuori da git, in sola aggiunta e indirizzato per sha256; l'indice (percorso, sha256, dimensione, record) sta nel repository. Il verifier controlla presenza e impronta. Nulla si cancella finché un record lo cita.
B2. **Prove testuali nel repository, binari dal lock.** Gli artefatti testuali citati da un record sigillato (log, descrittori JSON, risultati), fino a un limite di dimensione, entrano nel repository con il record, in `reports/assurance/<unità>/artefacts/`. Interpreti e strumenti non si citano più con un percorso della workstation, ma con la loro voce in `infra/toolchain.lock.json`, `infra/services.lock.json` o `ocor-runtime/uv.lock`. Nessun record cita altri file presenti solo sulla workstation. La protezione provvisoria del fatto 7 resta finché la regola è in vigore e la storia è coperta.
B3. **Solo impronta fuori dal repository.** La pratica attuale; tre file unici sono già persi.
B4. **Tutto nel repository.** Come B2, senza limite di dimensione.

### Opzioni del quesito C

C1. **Nota storica.** Una nota nel repository dichiara non disponibili i tre `environment.json` del fatto 6, con sha256 e causa, senza cambiare stato né claim. Il verifier di una riqualifica futura di `OCOR-DEV-0059` o `OCOR-DEV-0061` li tratta come storici, non come prova corrente.
C2. **Riqualifica subito.** Riqualifiche di sola regressione di `OCOR-DEV-0059` e `OCOR-DEV-0061` con la regola del quesito B.

## Raccomandazione

A1, B2 e C1. A1 elimina la causa della cascata con la base più forte (L1 sul principio, L4 sulla correttezza). B2 rende le prove riproducibili in un ambiente pulito senza infrastruttura nuova; la scelta fra B1 e B2 è giudizio ingegneristico. C1 tiene il record onesto senza esecuzioni nuove; C2 serve solo se un gate o il verifier devono rileggere quei file, cosa che nel repository non risulta.

## Impatto

- A1: un'unità nuova prima del ciclo 4 di `OCOR-DEV-REM-0066`, che cambia l'ordine fissato da `REM-0066-CYCLE3-NO-GO (2026-11-24)`. Ogni riqualifica futura porta il blocco di misura; il verifier aggiunge una riesecuzione. Le riqualifiche dovute a file non letti scompaiono.
- B2: le unità mettono nel repository le prove testuali citate; l'allowlist cresce di quei percorsi, senza riqualifiche se è adottata A1. Crescita del repository limitata dal tetto di dimensione.
- C1: nessuna esecuzione; C2: due riqualifiche.
- Unità bloccate fino alla decisione: il ciclo 4 di `OCOR-DEV-REM-0066` e ogni unità che cambia `scripts/validate_ocor_development_plan.py` o `reports/tests/test_kind_teardown_observation.py`. `OCOR-DEV-REM-0068` non è bloccata.
