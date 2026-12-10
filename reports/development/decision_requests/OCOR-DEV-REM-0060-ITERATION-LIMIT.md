# OCOR-DEV-REM-0060-ITERATION-LIMIT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex, modello non esposto alla sessione, OpenAI.

## Contesto

NCP-U12 ha raggiunto l'iterazione 13. L'opzione B1 di `NCP-U12-CONTRACT-ERROR-CODES (2026-11-10)`, in `reports/development/decision_requests/NCP-U12-CONTRACT-ERROR-CODES.md` al commit `ed75f85493f3c8814c08e0c162c4dd25d26c962e`, estende il limite dalla nona alla tredicesima iterazione e prescrive una richiesta normativa se l'unità resta da integrare. `ROTAZIONE-REM-0060 (2026-12-10)` conserva il limite.

Per `REM-0060-VERDETTO-ARCHIVIATO (2026-12-10)` i due esiti della richiesta `OCOR-DEV-REM-0060-26ef5c9f8818-0` contano insieme come un solo `NO_GO`. Il ciclo di riparazione 1 è aperto. Il candidato pubblicato è ancora `26ef5c9f881815ce716004a4783c1d1e633bdce2`. Il checkpoint locale è `c79b61acc2cda04df11783907a26a86d107150f5` su `governed/ocor-dev-rem-0060-repair1-checkpoint`, discendente di quel candidato.

Il checkpoint ripristina il campo di `OCOR-DEV-0067` alla base e registra le correzioni dei test. Il corpus esercita 48 occorrenze `if`/`then` e 53 alternative `oneOf`. Il run mirato ha superato 534 test e 1.043 sottocasi con zero skip, e le sei sonde JSON hanno intercettato le modifiche mirate. Il record di avanzamento è `reports/assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json`, campo `repair_cycle_1_checkpoint`.

Restano la regressione A1 di `OCOR-DEV-0031` con traccia e record coerente, il deposito B2 e l'allineamento del record ai due esiti della verifica. La revisione preventiva del ciclo, la qualifica del candidato aggiornato e la verifica finale richiedono iterazioni distinte. Nessuna prova mirata sostituisce la campagna del nuovo candidato.

## Opzioni

1. **Tre iterazioni per chiudere il ciclo 1.** Estendere il limite di B1 fino all'iterazione 16, soltanto per completare il ciclo 1. L'iterazione 14 prepara la regressione osservata, i percorsi B2, l'autocontrollo e i gate rapidi e chiede la revisione preventiva. L'iterazione 15 applica l'esito, completa la campagna e il controllo distinto, deposita le prove, verifica hash e teste e chiede la verifica finale sull'HEAD esatto. L'iterazione 16 tratta il verdetto. Con `GO_FOR_EVIDENCE_SEAL` sigilla e integra sull'HEAD esatto con i tredici check richiesti e sincronizza lo stato. Conserva lo stop anticipato previsto da `NCP-THROUGHPUT-RULES (2026-11-05)`. Al successivo `NO_GO` o senza integrazione entro l'estensione, registra il residuo secondo le regole vigenti. L'opzione non autorizza un ulteriore ciclo di riparazione né cambia file ammessi, ruoli, prove richieste o condizioni di integrazione.
2. **Conservare il checkpoint e il limite vigente.** Fermare il ciclo 1 al checkpoint registrato e lasciare REM-0060 fuori da `main`. I task e le unità che dipendono dalla sua integrazione restano bloccati. Per completare NCP-U12 occorrerà una decisione che ne riapra il percorso, con nuova qualifica e stima di almeno tre iterazioni per la sequenza residua.

## Raccomandazione

Opzione 1.

## Impatto

L'opzione 1 conserva il perimetro di NCP-U12 e permette di completare le prove dei due verdetti. L'opzione 2 lascia aperti i finding di evidenza e l'integrazione di NCP-U12. Nessuna opzione cambia `inputs/`, evidenze sigillate, soglie, test, gate o claim.

## Disposition del PO

`OCOR-DEV-REM-0060-ITERATION-LIMIT (2026-12-10)`. Opzione 1 adottata al commit `ffc06f523f07fac18d22df38036fc9ff148127e1`, SHA-256 `c12d8eef7f1bb95475ef8072a2d48d11168935cc121ca026394c6aeccb2b5f57`. Decisione presa per conto del PO da `claude-opus-5-5`, effort `max`.

Il limite arriva all’iterazione 16 per completare il solo ciclo di riparazione 1. I passi delle iterazioni 14–16, lo stop anticipato e le condizioni di integrazione sono quelli dell’opzione adottata.
