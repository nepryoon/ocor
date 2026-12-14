# OCOR-DEV-REM-0073-ITERATION-LIMIT

Status: `DECIDED_BY_PO`. Livello normativo per il limite di questa sola unità.

Implementatore di questa pubblicazione: Codex gpt-6.3-astra (OpenAI).

## Quesito

Quale durata autorizzare per completare REM-0073 oltre l'iterazione
12 di stima 4, ciclo 0? Il punto 2 di NCP-THROUGHPUT-RULES del
5 novembre 2026 impone lo stop prima di superare tre volte la stima.
La decisione GUARD-SUBTESTS del 14 dicembre mantiene quel limite.
La decisione sul limite di REM-0075 riguarda solo quella unità.

## Riscontro

Alla base `a40f406634b8aae79c1327f9809aa871417bb387`, la voce
`remediation_status.REM_0073_CAMPAIGN_MEASURED_WEIGHTS` di
`reports/development/EXECUTION_STATE.json` registra la stima e il passo 11.
Nel branch `governed/ocor-dev-rem-0073-measured-weights` il contratto
`reports/assurance/OCOR-DEV-REM-0073-RCCAD/README.md` documenta
l'estensione della riqualifica a otto teste e le correzioni successive.

- Passo 11, `694795b318aa3b853f27a05bf4b2b78053382d64`.
  La verifica per parte e i lettori del supervisore superano i 54 casi.
  La prova integrale respinge il totale del JUnit dei guard perché
  pytest conta i sottocasi superati senza emettere nodi separati.
- Passo 12, `ae9dd3d40739fccabe9a3ea2c9311f9231185266`.
  Applicata l'opzione 1 di GUARD-SUBTESTS. I sei casi RED passano.
  Il passo delle righe 373–381 di
  `.github/workflows/ocor-validation-closure.yml` riscontra 1027
  identità e 618 sottocasi nel totale di 1645. Zero skip.
  SHA-256 del JUnit
  `d9d5b5192902378c0a3f1b83eae0e31eb88e05ebb39928b319ffb5cda8020249`.

Restano l'autocontrollo completo, la revisione preventiva esterna,
la campagna, il controllo distinto, la verifica indipendente, la CI
e l'integrazione. Queste fasi richiedono più invocazioni anche con
un esito favorevole al primo tentativo.

## Opzioni

1. **Proseguire fino all'integrazione della sola REM-0073.** Eliminare per questa unità il solo stop numerico a tre volte la stima, mantenendo la stima 4 e il conteggio progressivo. Dal passo 13 riallineare il candidato con merge ordinario, ripetere gli inventari e convalidare gli ingressi delle otto triple. Completare l'autocontrollo su tutti i percorsi, ripetere i gate sul commit risultante e passare alla revisione preventiva, alla qualifica, alla verifica e all'integrazione nell'ordine vigente. Conservare lo stop dopo due iterazioni consecutive senza avanzamento.
2. **Estendere il limite fino al passo 18 compreso.** Applicare la stessa sequenza e lo stesso stop per mancato avanzamento. Se le sei iterazioni aggiuntive non bastano, fermarsi prima del passo 19 e presentare un'unica richiesta con le fasi residue, le durate e le cause del ritardo.

## Raccomandazione e impatto

Si raccomanda l'opzione 1. I due ultimi passi hanno entrambi prodotto
correzioni verificabili. Il limite per mancato avanzamento intercetta
uno stallo anche durante le fasi che richiedono esiti indipendenti.
La durata residua stimata è di quattro iterazioni senza finding.
Entrambe le opzioni conservano i due cicli di riparazione, le regole
su nuove teste e richieste fuori perimetro, i file ammessi, i gate,
le soglie, i limiti di tempo, i ruoli e i sigilli. Nessun credito per
requisito. È sospesa solo REM-0073. REM-0074 può proseguire dal suo
checkpoint. Restano invariati tutti i NO-GO.

## OCOR-DEV-REM-0073-ITERATION-LIMIT (2026-12-14) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0073-ITERATION-LIMIT` (branch `governed/decision-request-rem0073-iteration-limit`, commit `dd417b2775637402c755b181bc5c8cd87645047b`, file `reports/development/decision_requests/OCOR-DEV-REM-0073-ITERATION-LIMIT.md`, sha256 `1dbbdb18be092c5aaa447174708afdd826b5e45c341b05aea01a53a954d0d504`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
