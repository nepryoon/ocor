# OCOR-DEV-REM-0073-ITERATION-LIMIT

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`. Livello normativo per il limite di questa sola unità.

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
