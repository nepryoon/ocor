# PERCORSO-G6

Status: `DECIDED_BY_PO`.

## Disposition

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-10. Fissa l'ordine del lavoro dall'integrazione di `OCOR-DEV-REM-0070` alle campagne di G6. Dichiara inoltre una dipendenza del piano approvato e allinea due riepiloghi del registro di conformità. Non cambia semantica, contratti, schemi, test, soglie, gate né claim. Non riguarda `OCOR-DEV-REM-0060`, né le regole su di essa. Nessun nuovo `DEC-*`.

Supera soltanto le parti seguenti:
- in `FABLE52-EXTENSION-ASSESSMENT (2026-11-12)`, punto 2, e in `FABLE52-EXTENSION-NCP-U15-ID-COLLISION (2026-11-13)`, punto 2, il valore `["NCP-U12"]` di `depends_on_units` dell'unità dell'ammissione dei claim e della risoluzione delle identità (`NCP-U16`). Diventa `["NCP-U12", "NCP-U15"]`. Motivo: l'oracolo di `NCP-U16` asserisce esiti di C6 che esistono solo dopo la risoluzione delle voci `NCR-C6-017` e `NCR-C6-019`, assegnate a `NCP-U15`;
- nella sezione del PO del 2026-12-10 sulla vista del mission thread (voce `NCR-PLAN-007`), punto 6, la frase sul blocco di `OCOR-DEV-0067`, per il solo campo `last_plan_unit` del punto 4 qui sotto.

Restano invariate le altre regole. In particolare valgono le condizioni di avvio del punto 11 di `NORMATIVE-CONFORMANCE-PLAN (2026-10-30)`, a cui questa decisione aggiunge l'ordine del punto 3.

1. **Fino a `OCOR-DEV-REM-0070`.** Fino all'integrazione di `OCOR-DEV-REM-0070` vale l'ordine delle decisioni vigenti, che questa decisione non cambia. Riguarda `OCOR-DEV-REM-0060`, la chiusura di `OCOR-DEV-REM-0063`, `OCOR-DEV-REM-0066`, `OCOR-DEV-REM-0067` e `OCOR-DEV-REM-0070`.
2. **Dopo l'integrazione di `OCOR-DEV-REM-0070`.** Il lavoro segue quest'ordine di priorità:
   a. la cache di `OCOR-DEV-REM-0061`, solo nel caso del punto 5 di `CONFINE-G6 (2026-11-20)`;
   b. l'adozione del pacchetto di Claude Fable 5.2 dell'11 novembre (branch `governed/fable52-realignment-20261111`), secondo `FABLE52-REALIGNMENT (2026-11-11)` e la sezione del PO dello stesso giorno sulla sua adozione;
   c. il change set dei criteri di `OCOR-DEV-0068` e `OCOR-DEV-0069` insieme all'unità `NCP-U14`. Base: punto 6 di `G7-REVIEW-AND-CANDIDATE-CRITERIA (2026-11-07)` e `MATRIX-ERRATUM-NCP-U14 (2026-11-07)`;
   d. `NCP-U15`, nella collocazione fissata da `NCP-U12-REASON-CODE-ENTRIES-PLAN (2026-11-10)`;
   e. `NCP-U16`;
   f. l'unità della vista del mission thread (voce `NCR-PLAN-007`);
   g. la riqualifica con supersession di `OCOR-DEV-0061` (punto 3 di `NORMATIVE-CONFORMANCE-PLAN (2026-10-30)`);
   h. le campagne `OCOR-DEV-0060`, `0062`, `0063`, `0064`, `0065` e `0066`, nell'ordine del backlog. Ciascuna parte quando valgono le sue condizioni del punto 11. Poi vengono `OCOR-DEV-0067`, `0068` e `0069`, con le loro regole.
3. **Prima il codice, poi le campagne.**
   - Nessuna campagna della lettera h parte prima dell'integrazione di tutte le unità delle lettere b–g. Motivo: le unità d–f cambiano il runtime (da C2 a C8); b, c e g cambiano strumenti, backlog e piano che i record di evidenza fissano. Una campagna eseguita prima lascerebbe scoperte le superfici nuove, per esempio quelle di lettura del gateway, e richiederebbe riqualifiche.
   - Un'unità ferma su una decision request ferma solo il lavoro che ne dipende. Si prosegue con la successiva dell'elenco le cui dipendenze sono integrate.
   - Unica eccezione: se tutte le unità b–g non ancora integrate sono ferme su una richiesta e non resta altro lavoro eseguibile, può partire `OCOR-DEV-0062`, se valgono le sue condizioni del punto 11. Il suo record lo dichiara, e le riqualifiche che ne seguono sono quelle ordinarie.
4. **Registro e stato.** Le modifiche si fanno nel primo state sync dopo l'integrazione di `OCOR-DEV-REM-0060`, e non prima, per non creare conflitti sul registro con il branch di quell'unità. Si fanno insieme alla registrazione della vista del mission thread oppure dopo:
   - nel registro di conformità, `plan_units.NCP-U16.depends_on_units` diventa `["NCP-U12", "NCP-U15"]`; nient'altro dell'unità cambia;
   - `last_plan_unit` di `OCOR-DEV-0067`, in `plan_summary.g6_unblocking` e in `g6_g7_proposals.tasks.OCOR-DEV-0067.unblocking`, diventa l'ultima unità di `plan_order` fra quelle il cui `resolves` contiene una voce `HIGH`. Si ricalcola in ogni state sync che aggiunge al piano un'unità con voci `HIGH`;
   - in `EXECUTION_STATE.json`, voce `NORMATIVE-CONFORMANCE-PROGRAMME` di `blockers`, si ricalcolano all'head dello state sync le `start_conditions` di `OCOR-DEV-0060` e `0062`–`0067`. Si ripete il ricalcolo in ogni state sync che integra un'unità del punto 2:
     - `ncp_u13_integrated_with_criteria` si ricava dal backlog;
     - le voci di `blocks` ancora aperte sono quelle non risolte e non `DEFERRED_BY_PO`, secondo la definizione di voce risolta di `NORMATIVE-CONFORMANCE-PROGRAMME (2026-10-29)`, che il test d'integrità del registro calcola e stampa;
     - per `OCOR-DEV-0067` si aggiungono le voci `HIGH` aperte e lo stato della riqualifica di `OCOR-DEV-0061`;
     - per tutti si aggiunge `g6_path_order_pending`, con l'elenco delle unità delle lettere b–g ancora da integrare;
     - un task esce da `blocked_tasks` solo quando tutte le sue condizioni sono soddisfatte, compreso l'ordine del punto 3;
   - si scrive `reports/development/decision_requests/PERCORSO-G6.md`, con stato `DECIDED_BY_PO` e il testo integrale di questa decisione come disposition. Il file entra nell'elenco dei percorsi del validatore del piano. Non si aggiunge per esso una voce aperta in `blockers`;
   - la decisione si registra in `po_normative_decisions_registered`, con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-10», e con una riga nell'`ITERATION_LOG.md`;
   - il test d'integrità del registro passa.

   Se un controllo del repository non ammette queste modifiche in un change set di solo stato, non registrarle e apri una sola decision request con il controllo e il suo esito. Il resto del lavoro prosegue.
5. **Claim.** Restano invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`. Nessuna modifica a `inputs/`, ad ADD v1.3, a LLD v1.1, al backlog o al piano di tracciabilità.
