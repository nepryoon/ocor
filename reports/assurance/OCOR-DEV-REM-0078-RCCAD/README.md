# OCOR-DEV-REM-0078 — Codici di rifiuto dei componenti mantenuti

Contratto di NCP-U15, ciclo 0, iterazione 1 di stima 5 (stop a 3E).
Base `018c04106c8b0094253072518ef7d9ed6a0d1126`. Codex CLI di riserva,
OpenAI, identificativo `gpt-6.3-astra` secondo ASTRA-63, effort non esposto.
NCP-U12, unica dipendenza, è integrata con `43c92285caf5a1f298cce4a91606debab2c9216b`.
PERCORSO-G6 §2d e §3 consente l'inventario mentre NCP-U14 attende una decisione.
La risoluzione di NCR-C6-017 e NCR-C6-019 è necessaria all'oracolo di NCP-U16.

## Criterio di accettazione

Per ogni riga partire da una richiesta lecita sul percorso mantenuto e
variare una condizione alla volta. Osservare insieme risposta, effetto
persistito e assenza di effetti vietati. Verificare anche la combinazione
dei guasti che competono per lo stesso esito. Usare lo stack reale.
L'oracolo è la norma citata, letta indipendentemente dalle costanti e
dalle tabelle del produttore. Una stringa in uno schema, una causa annidata
o una riga di log da sola non dimostra l'esito.

Le righe ADD si riferiscono a
`ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md`,
le righe LLD a `docs/OCOR_LLD_v1.1.md`. Le ancore requisito sono nel
Register v1.1 del dossier, righe 199, 205, 209, 216, 232, 239 e 255.
La matrice copre le dieci voci di `plan_units.NCP-U15` del registro di
conformità. Ogni codice della colonna negativa richiede un caso distinto.

| Voce e percorso | Controllo positivo | Caso negativo e osservazione prescritta |
| --- | --- | --- |
| NCR-C2-014 · richiesta HTTP → gateway → Problem, contratto gateway righe 456 e 466, ADD 173, 177, 382 e 387 | GetObject ammesso sul ramo servito, GCS e release coerenti | Capability negata → CAPABILITY_DENIED. Violazione dell'isolamento → SCENARIO_ISOLATION_VIOLATION. Verificare 403, corpo, audit e assenza di dati o letture alternative da main. Conservare il 501 per una combinazione semplicemente non supportata. |
| NCR-C6-015 · SubmitProposal → G-CONTRACT, ADD 2753, LLD 254 e 262, FR-077 | Proposta valida → ACT-T01 | Forma invalida → SCHEMA_VIOLATION. Tipo firmato inattivo o pin non valido → CONTRACT_REJECTED. Verificare Violation e audit correlati, zero istanze, transizioni, approvazioni e ricevute esecutive. |
| NCR-C6-016 · ammissione → FSM, LLD 262–264, FR-077 | Stessa chiave e stessa impronta nello stato di ACT-T02 → ricevuta originale | Impronta diversa → ACT-T03 da [*], DENIED, IDEMPOTENCY_CONFLICT. Verificare la correlazione del tentativo rifiutato e l'integrità della prima istanza, senza nuove emissioni. |
| NCR-C6-017 · invio C6 → rifiuto tipizzato C3 → FSM, ADD 2569, LLD 304–305, FR-077 | Commit confermato una volta, con ricevuta | Da CANONICAL_COMMIT_PENDING, PRECONDITION_FAILED e INVARIANT_VIOLATION → ACT-T31a, EXECUTION_FAILED. REVISION_CONFLICT e GATE_PACKAGE_MISMATCH → ACT-T31b, INVALIDATED. Conservare l'incertezza e il blocco del retry se manca la risposta. |
| NCR-C6-018 · controlli di autorità ed emissione, ADD 2332–2339 e 2351, LLD 254–276, FR-077 | Authority, policy, quorum, contesto, proiezione, release e lease validi | Forzare separatamente POLICY_DENIED, AUTHORITY_MISSING, APPROVAL_REQUIRED, STALE_CONTEXT, PROJECTION_NOT_READY, RELEASE_MISMATCH e CAPABILITY_LEASE_EXPIRED. Leggere il reason_code persistito della transizione pertinente, verificare che nessun comando superi il controllo fallito. |
| NCR-C6-019 · scadenza, dispatch e riconciliazione, ADD 2335 e 2341–2345, LLD 271, 282–283, 291 e 297–298, FR-077 e FR-083 | Approvazione valida, audit disponibile, esecuzione o compensazione confermata entro la deadline | ACT-T09b → APPROVAL_EXPIRED. Audit assente → AUDIT_UNAVAILABLE senza invio. ACT-T18a e ACT-T18b → EXECUTION_UNKNOWN. ACT-T21c → COMPENSATION_UNKNOWN. Alle deadline ACT-T24 → EXECUTION_INDETERMINATE e ACT-T25 → COMPENSATION_INDETERMINATE. Verificare transizione, sospensione del retry e conservazione del ConflictScope nei casi ambigui. |
| NCR-C5-004 · subscribe → store, ADD 2667 e 2669, FR-069 e FR-074 | Sottoscrizione autorizzata alla release attiva, consegna al principal corretto | Autorità mancante → AUTHORITY_MISSING. Pin discordante → RELEASE_MISMATCH. Nessuna sottoscrizione creata, consegna o avanzamento del cursore. |
| NCR-C7-008 · query → esito causale, LLD 177, ADD 3010–3022, FR-098 | Stima identificata su evidenza sufficiente, fresca, nel dominio e nel supporto | ABSTAIN senza stima per INSUFFICIENT_EVIDENCE, EXTRAPOLATIVE, STALE_CONTEXT e NOT_TRANSPORTABLE. Confrontare i sottoinsiemi dei quattro trigger con la precedenza di riga 3020 ove compatibili. Tenere distinti vincoli espliciti, OOD empirico e input malformato. |
| NCR-C7-009 · ScenarioRunSpec → overlay, ADD 177 e 387, FR-092 | Fork autorizzato con pin integri, scrittura sul solo overlay | Violazione del sandbox → SCENARIO_ISOLATION_VIOLATION. Confrontare le revisioni di main prima e dopo. Conservare il distinto rifiuto della query fattuale contaminata. |
| NCR-C8-009 · tool → esito governato, ADD 1662, 1769, 1776–1777 e 1990, FR-108 | Operazione consentita con requisiti soddisfatti, singola ricevuta | APPROVAL_EXPIRED per scadenza provata, COMPENSATION_REQUIRED quando occorre compensare, COMPENSATION_UNKNOWN se l'esito della compensazione è ambiguo. Nessun successo implicito o retry cieco. L'assenza di approvazione resta distinta dalla scadenza. |

## Superficie e dipendenze osservate

Sotto `ocor-runtime/src/ocor_runtime/`, l'inventario preliminare considera
gli import Python assoluti, relativi e i nomi di modulo letterali. Le
dipendenze dinamiche e i consumer dei port vanno ricontrollati sul diff
effettivo prima della revisione. La colonna finale riporta i suffissi
dei task che fissano almeno uno dei file esaminati tra le 75 teste
correnti di `select_current_heads` alla base. Ripetere l'intersezione
con le chiavi di `inputs` sul diff RED e a ogni riallineamento.

| File esaminati (moduli Python) | Punti d'ingresso e consumer da verificare | Pin possibili |
| --- | --- | --- |
| c2/{gateway,ports,problem,transport} | gateway.py 506 e 520, adapter HTTP, planner, proiezioni C4, ricostruzione e adapter TypeDB | 0012, 0031, 0034 |
| c5/{backbone,policy,subscription} | backbone.py 405–418, store PostgreSQL, operations, relay C3, projector C4 | 0031, 0040 |
| c6/{contract,engine,dispatch,fsm,human_gate,records,safety} | contract.py 178–214, engine.py 669, 795, 829, 917–924, 941, 1101 e 1183, composition, Temporal, stop PostgreSQL, promotion della memoria, C8 | 0030, 0031, 0042, 0043, 0044 |
| c7/{runtime,scenario_run,scenario_overlay} | runtime.py 423 e 792–846, scenario_run.py 484 e 555, jobs, sealed_results, adapter DoWhy, PostgreSQL, SeaweedFS e TerminusDB | 0031, solo runtime.py anche 0045 |
| c8/{mcp_call,tool_contract,tool_runtime} | tool_runtime.py 318–322 e 1085, orchestrator, confine MCP di C2 | 0031, 0047 |
| ocor-runtime/tests/tasks/test_ocor_dev_rem_0060.py | inventario NCR-TESTS-004, credito HTTP, guardia sulle eccezioni obsolete | 0004, 0049 |

Il registro e il validatore del piano non hanno pin fra le 75 teste.
Una riqualifica con supersession per ogni testa effettivamente coinvolta,
secondo la classe applicabile. Una previsione di pin non autorizza modifiche.
Preservare slice legacy, contratti pubblici, gate, soglie, record sigillati
e tutti gli esiti di diniego più restrittivi. Nessun nuovo canale che accetti
approvazioni del chiamante. Il ramo C8 attuale vieta i tool con approvazione
obbligatoria. Prima di introdurre un'autorità o una semantica mancante
serve una decisione normativa.

## Condizioni per il RED

Alla base `_uncovered()` e `KNOWN_DIVERGENCES` coincidono su 32 coppie
distinte (C2 2, C5 2, C6 20, C7 5, C8 3). I test di NCP-U12 richiedono
che ciascuna resti scoperta e associata a una voce OPEN. Il piano non
ammette ancora riallineamenti di test per U15. Inoltre la regola di
credito per C6 presume un record FSM anche prima di ACT-T01.
La richiesta `OCOR-DEV-REM-0078-REASON-CODE-COVERAGE` riguarda questi
due vincoli. Nessuna eccezione rimossa e nessun credito di copertura
assegnato da questo inventario.

Dopo la decisione, riprodurre sulla base effettiva anche i casi storici
di d307a0bb (ACT-T03), 689aff28 (ACT-T31a/b) e 4f062b2 (ACT-T09b).
Conservare il fingerprint del RED per ogni caso, poi GREEN, regressioni,
controllo degli ingressi, revisione preventiva, campagna completa e verifica
indipendente. Altri adattamenti dei test richiedono un'autorizzazione
puntuale. Rollback con revert del change set, senza riscrivere la storia.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.
