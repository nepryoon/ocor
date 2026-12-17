# REM-0075-TRANSFER-PERIMETER

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`

Implementatore di questa pubblicazione: OpenCode, modello
`opencode-go/subq-savant-1.4-free`, fornitore Subquadratic.

Livello: normativo. Riguarda il perimetro del trasferimento degli strumenti di evidenza in
`scripts/evidence_tools/`, fissato dalla decisione del PO su
`FABLE52-EVIDENCE-TOOLS-VERSIONING (2026-12-10)`, e la classificazione
dell'iterazione 10 di `OCOR-DEV-REM-0075`. Claim invariati: `E1=0`, `E2=0`,
`Verified=0`, runtime `NOT_ESTABLISHED`, PoC `NO-GO`, Production `NO-GO`.

## Contesto

`OCOR-DEV-REM-0075` porta nel repository, in Python tipizzato sotto
`scripts/evidence_tools/`, gli script di produzione o di confronto dell'evidenza
che i record citano dalla workstation. Il contratto dell'unità è
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md`. L'inventario iniziale è la tabella delle
righe 111–315, misurata al commit `018c04106c8b0094253072518ef7d9ed6a0d1126` con i comandi
scritti nel contratto («Come ripetere la misura»). L'HEAD del branch dell'unità
è `96615f167aa06e7f931fdc0f4484583a6473c448`, iterazione 36.

## Misure

Le misure sono state eseguite il 2026-12-17 sull'HEAD del branch. Sono un punto di
partenza verificabile, non una prova di conformità.

- **Inventario.** Estrazione delle tre colonne fra backtick delle righe 111–315 del contratto:
   205 righe. Sette righe `ops` sono escluse; 42 righe appartengono alle cinque famiglie già
   trasferite (`check_evidence.py`, `ast_compare.py`, `register_control_plane.py`,
   `supply_chain.py`, `supply_scan.py`). Restano 156 righe: `ast` 4, `inspect` 36,
   `produce` 14, `run` 77, `scan` 25.
- **Presenza e digest.** Delle 198 righe non `ops`, 184 esistono nella posizione originale con
   SHA-256 coincidente; 14 sono assenti (13 coperte dalle fonti alternative dichiarate
   all'iterazione 10; 1, la riga 133 `rem-0019-r1m/check_evidence.py`, senza copia); nessun
   digest difforme.
- **Citazione da una testa corrente.** Applicando `discover_records` e `select_most_recent`
   di `scripts/validate_evidence_input_drift.py` ai record di `reports/evidence`, delle 156
   righe residue una sola è citata dalla testa corrente di un task completato: la riga 148,
   `ocor-dev-0053-repair2/mutation_probe.py`, citata da
   `reports/evidence/G5/OCOR-DEV-0053.json`. Nessuna delle altre 155 è citata da una testa
   corrente.
- **Uso nelle campagne di G6 o G7.** Nessun record di G6 o G7 cita oggi una delle 156 righe,
   salvo la riga 148 già contata; l'uso futuro non si ricava dai record.
- **Iterazioni spese e durata.** 36 iterazioni, come le numera il loop all'HEAD; il contratto
   ha 33 sezioni di iterazione numerate da 2 a 36. Dal commit di base `018c0410` all'HEAD
   sono trascorsi 391.783 s (circa 108,8 h, dal 2026-12-12 al 2026-12-17T11:10Z). Gli ultimi
   13 intervalli fra commit hanno mediana 966 s (16,1 min), minimo 572 s, massimo 2.277 s.
- **Sorgenti trasferite per iterazione.** Una.
- **Stima delle iterazioni rimaste.** Delle 156 righe, 11 sono nominate come `Sorgente` di
   una sezione di port successiva alla classificazione (19 compaiono nel testo successivo):
   restano da trasferire 137–145 sorgenti. Alla mediana di 966 s per iterazione sono
   circa 132.000–140.000 s, cioè 37–39 h, 137–145 iterazioni. Base della stima: una sorgente
   per iterazione; il conteggio delle righe è un limite superiore agli script distinti,
   perché varianti diverse condividono lo stesso script.

## Opzioni

1. **Trasferimento completo.** Proseguire il port di tutte le 156 righe, una per iterazione,
   con test, oracoli e gate come oggi, finché l'inventario non è vuoto (137–145 iterazioni stimate, 37–39 h). Conseguenza: ogni strumento diventa eseguibile e provato nel repository; il costo è alto e 155 sorgenti su 156 non servono a nessuna testa corrente né a un record di G6 o G7.
2. **Trasferire con prove solo ciò che è citato o serve alle campagne, copie identiche per il resto.** Portare con prove solo le sorgenti citate da una testa corrente o necessarie alle campagne di G6 e G7 (oggi una), e per le altre depositare nel repository una copia identica in byte, con SHA-256, percorso d'origine e provenienza, senza eseguirla, senza port e senza prove, dichiarando che la ripetibilità del comportamento di quelle sorgenti non è dimostrata. Conseguenza: i byte sono conservati e la provenienza è verificabile; il comportamento delle 155 copie non è provato, e una campagna futura che ne avesse bisogno dovrebbe fermarsi e chiedere un port.
3. **Priorità al consumatore, copie per tutto, port su richiesta.** Come l'opzione 2 per il deposito, con in più: (a) si chiude prima il consumatore con l'unica sorgente citata oggi, la riga 148; (b) un indice di provenienza versionato (percorso d'origine, percorso nel repository, SHA-256, commit d'origine) è verificato da un test che fallisce se una copia manca o diverge; (c) quando una campagna o una testa corrente inizia a citare una sorgente, quella si porta con prove nella stessa unità che la cita, e la decisione non richiede una richiesta nuova; (d) il perimetro resta questo finché non cambiano sigilli, voci di manifest, gate o validatori. Conseguenza: nessuna sorgente si perde, nessun port senza prova, il costo si paga solo dove l'evidenza lo richiede; il rischio è che una campagna futura debba attendere il port di una copia, mitigato da (c) e dall'indice.

## Raccomandazione

L'opzione 3. È la soluzione completa: conserva i byte e la provenienza di tutte le sorgenti, dimostra la ripetibilità solo dove l'evidenza la usa, elimina la causa del costo residuo (il port preventivo di strumenti mai citati) e lega ogni port futuro a una citazione reale. L'opzione 1 spende 37–39 h per 155 sorgenti non citate; l'opzione 2 non lascia un percorso dichiarato per il port quando una campagna lo richieda.

## Impatto

- Fino alla decisione, `OCOR-DEV-REM-0075` prosegue con le regole vigenti, una sorgente per iterazione.
- Nessun test, limite, timeout, soglia o gate cambia; `inputs/` resta intatto.
- Le unità che attendono `OCOR-DEV-REM-0075` restano ferme; le altre proseguono.
