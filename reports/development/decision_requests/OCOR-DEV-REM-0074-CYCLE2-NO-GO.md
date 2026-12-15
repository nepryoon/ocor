# OCOR-DEV-REM-0074-CYCLE2-NO-GO

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito e perimetro

Quale riparazione autorizzare dopo il secondo e ultimo ciclo ordinario di
OCOR-DEV-REM-0074, per provare che il guard rifiuta una violazione anche
quando cambiano la presenza di un claim o le regole proposte nella PR?

Il candidato su `governed/ocor-dev-rem-0074-fable52-adoption` resta fermo a
`99eb7e54a0fbee49435ce1e31ecda26ecb0ccfe1`, base integrata
`d9109e86dd2308eb5fdb27877f46cd958c260087`.
Il verdetto `OCOR-DEV-REM-0074-99eb7e54a0fb-2` del 15 dicembre 2026 è
`NO_GO` (sha256 `ef72ff2485821daf7483f6ca284d80438b8f180c274cf1d4ed714a29cc7e5697`).
Sono esauriti i cicli 1 e 2. Nessun sigillo, nessuna integrazione.
La PR 599 resta aperta. Il solo passo bloccato direttamente è la
prosecuzione di REM-0074. REM-0073 può proseguire.

Il pacchetto della PR 599 è di Claude Fable 5.2 (Anthropic), adozione e
riparazioni di Codex (OpenAI). Claude Code, claude-opus-5-5 (Anthropic),
ha dichiarato la sovrapposizione di fornitore con l'autore del pacchetto.
ADOZIONE-PR599-FABLE52 del 2026-11-11, punto 5, lo include fra gli
implementatori. Il diniego resta acquisito. Nessuna opzione lo converte
in assenso o consente un GO dello stesso fornitore.

## Riscontro ed escalation

Il verifier ha osservato 137 test e 1079 sottocasi verdi anche con le
mutazioni bloccanti. Il risultato riguarda i moduli
`reports/tests/test_validate_alignment_invariants.py` e
`reports/tests/test_kind_teardown_observation.py`. I mutanti e le uscite
descritte qui sono quelli del verdetto, senza nuova esecuzione.
Il confronto con il sorgente del candidato conferma le lacune di prova.
Il comportamento osservato sul validatore originale è corretto.

- VF-001, bloccante. In `scripts/validate_alignment_invariants.py`,
  righe 67 e 695–705, l'insieme dei file e il confronto con il recinto
  sul solo lato presente sono essenziali. Il test alle righe 233–240
  introduce Verified a zero. Confronta già PoC_GO e la metodologia, ma
  non dimostra il rigetto di Verified a 5 quando la chiave è nuova.
  Con `changed = False` alla riga 703 il comando accetta il nuovo valore.
  Omettere separatamente il registro o il rapporto terminale dalla tupla
  lascia passare PoC_GO fuori dal recinto nel file omesso.
- VF-002, bloccante. La riga 951 legge la revisione indicata da
  `--baseline-ref`. Il workflow `.github/workflows/ocor-alignment-guard.yml`
  vi passa la base. Usare invece `args.head_ref` consente alla testa di
  ammettere la propria modifica vietata o di rendere D01 consultivo.
  Le prove con baseline identiche sui due lati non discriminano le letture.
- VF-003, consultivo. Le righe 47, 676, 718, 850–852 e 895–897
  governano i modi predefiniti e generati, l'antenato comune, i sigilli
  con suffisso e il confronto esatto delle chiavi ammesse. Il verdetto
  documenta cinque ulteriori varianti sopravvissute.

Lacune di copertura già presenti al ciclo 1, emerse dopo le controprove
del ciclo 2. L'azione minima di sblocco è l'autorizzazione di un solo
ciclo 3 di prove sullo stesso ramo con nuova verifica.

## Condizioni comuni

Un solo ciclo 3 da quel commit, riallineato per merge senza riscrittura.
Prima dei nuovi test, matrice per classe nel dossier esistente
`reports/assurance/OCOR-DEV-REM-0074-RCCAD/`, oracolo indipendente e
inventario dei pin sulla base effettiva. Solo aggiunte al modulo
`reports/tests/test_validate_alignment_invariants.py`, nel perimetro B1
di OCOR-DEV-REM-0074-ALIGNMENT-GUARD-ADMISSION del 2026-12-13.
Nessun cambio al validatore, ai test preesistenti, al workflow, alla
baseline, alle autorizzazioni o agli input. Solo repository temporanei
di fixture per i confronti Git, nessuna scrittura negli input reali.

Per ogni variante, RED su mutante isolato con differenza singola,
impronta e causa dell'asserzione fallita, GREEN con il sorgente originale.
Il test attraversa `V.main` e controlla insieme uscita, stato e chiavi
esatte del rapporto, senza ricavare le attese dal codice sotto prova.
Il caso ammesso corrispondente passa senza nuovi blocchi.

- D02 copre i tre percorsi letterali sotto `reports/development/`
  (`EXECUTION_STATE.json`, `NORMATIVE_CONFORMANCE_REGISTER.json`,
  `TERMINAL_BLOCKED_REPORT.json`) e i sei nomi del recinto, con valori
  tipizzati conformi e difformi, aggiunta, rimozione e sostituzione.
  Compresi Verified a 5 che compare e scompare nello stato, un nuovo
  file di claim fuori recinto e PoC_GO variato in ciascuno degli altri
  due file. Attesi 1, FAIL e `D02:<percorso>:<nome>`. Mutanti separati
  per il ramo disattivato e per ciascuna omissione di percorso.
- D01 usa una base vincolante e una testa diversa che altera il file
  fittizio `inputs/normative/SHA256SUMS`. La testa inserisce la chiave
  in `accepted_findings` oppure imposta D01 ad ADVISORY. In entrambi i
  casi con `--baseline-ref` alla base sono attesi 1, FAIL e
  `D01:inputs/normative/SHA256SUMS` nuovo e bloccante. Mutante con
  lettura dalla testa. Controllo speculare con ammissione nella sola
  base e controllo di un delta lecito.

Aggiornamento delle sole prove candidate nei percorsi già autorizzati,
autocontrollo per classe e nuova misura della regressione OCOR-DEV-0075.
Il suo record candidato in `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json`
fissa il modulo di test a
`97415d99fa49a07c55f127f30651c790ed909dd4a4ab73b0aa92fdd1d7329b27`.
Nuovi ingressi misurati, raw, supersession della testa integrata e
aggiornamento delle sole voci candidate nel manifest G2. Nessuna
riscrittura dei sigilli. Ulteriori pin fuori perimetro richiedono
una nuova decisione prima della modifica.

Gate locali, revisione preventiva, nuova campagna completa e controllo
distinto senza skip, nessun trasferimento dei conteggi. Nuova verifica
sull'HEAD esatto di un fornitore diverso da OpenAI e Anthropic.
Solo dopo GO, sigillo e PR sostitutiva con i controlli obbligatori verdi
sull'HEAD esatto. Un ulteriore NO_GO comporta una nuova escalation,
senza ciclo 4 automatico. Rollback per abbandono delle sole aggiunte
candidate. Soglie e limiti invariati. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Opzioni

1. **Ciclo 3 con copertura di tutte le varianti osservate.** Alle condizioni comuni si aggiungono cinque coppie di prove per VF-003. Un record con stato SEALED seguito da suffisso resta protetto a differenza di un candidato, una chiave ammessa non copre una chiave più lunga, D03 senza modalità esplicita resta bloccante, la baseline generata con `--write-baseline` e `--base-ref` mantiene D01–D03 bloccanti, due rami divergenti confrontano la testa con l'antenato comune escludendo le modifiche della sola punta di base. I rispettivi mutanti usano uguaglianza con SEALED, ammissione per prefisso, omissione di D03 dai default, modalità ADVISORY generate e confronto con la punta. Stima di tre iterazioni incluse prove, qualifica e integrazione.
2. **Ciclo 3 limitato ai due finding bloccanti.** Valgono le condizioni comuni e il dossier mantiene VF-003 aperto come rischio consultivo con le cinque varianti nominate. Risparmio delle cinque coppie di prove, a parità di costo di riqualifica e di campagna. Stima di tre iterazioni.

## Raccomandazione

Opzione 1. Le cinque varianti insistono sullo stesso giudizio di
ammissione. Trattarle insieme rende verificabile la distinzione tra
dato proposto e autorità della base con una sola nuova riqualifica.

## OCOR-DEV-REM-0074-CYCLE2-NO-GO (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0074-CYCLE2-NO-GO` (branch `governed/decision-request-rem0074-cycle2-no-go`, commit `df53dddd17380256c318018065912e38c1b07578`, file `reports/development/decision_requests/OCOR-DEV-REM-0074-CYCLE2-NO-GO.md`, sha256 `4fb8fd9d5fd74024ceb590b0addcad2b351d7e3f4f82d813b7e5db7b78774eb5`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
