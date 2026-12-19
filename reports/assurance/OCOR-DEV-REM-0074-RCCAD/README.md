# OCOR-DEV-REM-0074 — Adozione della PR #599

## Contratto prima del RED

Base `018c04106c8b0094253072518ef7d9ed6a0d1126`, sorgente
`521d8fff1aa31f8b33b032a258f70dc2b4bec4d4`, antenato comune
`113f935cf6e04df460406a0b5dfea6949df6723a`. Autorità del PO
`FABLE52-REALIGNMENT`, `ADOZIONE-PR599-FABLE52`, `CONFINE-G6` e
`PERCORSO-G6` §2b. La cache è condizionale e REM-0070 è integrata.
Claude Fable 5.2 (Anthropic) ha scritto il pacchetto. Codex (OpenAI,
gpt-6.3-astra secondo ASTRA-63) cura l'adozione nel ciclo 0.
Il loop assegna revisione e verifica tenendo conto di entrambi i fornitori.

L'unità conserva la storia della sorgente con un merge su un branch proprio.
La PR dell'unità citerà la #599, che resterà in bozza fino all'integrazione.
Il piano ammette solo percorsi espliciti del pacchetto e del dossier.
Il validatore del piano rigenera i due file di pianificazione. La baseline
del guard resta identica alla sorgente. L'audit è un documento di review.
Le sette decisioni restano separate dalla loro attuazione. Le disposition
nei file e la registrazione delle azioni GitHub riservate al PO seguono
l'adozione. Nessuna modifica di ruleset, event policy o check obbligatori.

## Matrice e oracolo

L'oracolo usa il diff Git indipendente, le impronte del PO, le chiavi attese
dei finding e i codici di uscita. Le prove negative usano repository temporanei
di fixture. Il checkout sotto esame conserva input e sigilli.

| Controllo | Positivo | Negativo e osservazione attesa |
| --- | --- | --- |
| Provenienza | 12 aggiunte con byte identici | File assente, cambiato o in più interrompe il confronto |
| Test importati | Tutti i casi del modulo raccolti e verdi | Sulla base il modulo di test da solo rileva il validatore assente |
| Ammissione | Diff autorizzato alla base effettiva e piano stabile | Prima dell'elenco esplicito il piano rifiuta i percorsi |
| D01 | Nuovo registro ammesso dalla fixture | Cambi a input, LLD o dossier esistente bloccati |
| D02 | Recinto invariato | Variazione dei claim o del recinto rilevata |
| D03 | Append al manifest e nuovo record | Perdita di una voce, rimozione o modifica del sigillo rilevata |
| S01–S10 e D04–D07 | Osservazioni già registrate distinte dalle nuove | Divergenze consultive visibili, nessuna rigenerazione della baseline |
| Esito | Nessun nuovo blocco e nessun controllo obbligatorio indisponibile | Errore di lettura obbligatorio impedisce PASS, modalità non valida rifiutata |
| Workflow | Solo base in checkout, permessi contents read, credenziali non persistenti, HEAD letto come oggetti | Una differenza di SHA arresta il job prima del giudizio |

Per l'adozione la base manca del guard. Eseguire la diagnosi locale con la
baseline della sorgente e il confronto tra base e HEAD. Le PR successive
usano il guard e la baseline della propria base. Conservare l'elenco dei
finding nuovi e verificarli contro le decisioni applicabili. Un disallineamento
reale senza copertura richiede registrazione separata. Il punto S10 resta
consultivo secondo `FABLE52-PLAN-STATE-DOC-REFRESH`.

## Impronte della sorgente

Riprodurre con `git diff --name-status 521d8fff^ 521d8fff` e
`git show 521d8fff:<percorso> | sha256sum`. Le sette impronte delle
richieste coincidono con i riferimenti del PO dell'11 novembre e del
10 dicembre 2026.

| Percorso | SHA-256 |
| --- | --- |
| `.github/workflows/ocor-alignment-guard.yml` | `fe926757a2f13fc3f5ce1a7c2a68b0c79629602ac3ba9ec1a23f70c5d6a851b5` |
| `reports/development/ALIGNMENT_BASELINE.json` | `70f618e46164ebce8ecf3f2b803cc0c099f980997a7fbd083480b02a8ce66dbc` |
| `reports/development/decision_requests/FABLE52-ALIGNMENT-GUARD-ENFORCEMENT.md` | `f838f1c55856658c3da5a3ab17d95d86a4c21d28ddf56c3715a57ac21ef03769` |
| `reports/development/decision_requests/FABLE52-EVIDENCE-TOOLS-VERSIONING.md` | `abaa3c0ca26663d120843ce6573bcc547e3c554f92f33142dd90545384b0d8ca` |
| `reports/development/decision_requests/FABLE52-LOOP-INSTRUCTIONS-AND-ARCHIVE.md` | `9305bc8cc57d461b28ffb9fa0b0ad98d88bc84834270c1c90311333a6b49d789` |
| `reports/development/decision_requests/FABLE52-PLAN-STATE-DOC-REFRESH.md` | `0f711ebf03b254586f57a61f564f2005cc14dbb72d29e41c7f253f5626387314` |
| `reports/development/decision_requests/FABLE52-POST-POC-PROGRAMME.md` | `e00a3c3b0d50a2e844a0d35deda61f961ab43ab85ca173732a267a54febfda23` |
| `reports/development/decision_requests/FABLE52-RUNTIME-PACKAGING-AND-CLI.md` | `4dc3d15063ba9a5cdafb86c33abace7b757e0a39e3443bf7f1f120e668dfe5da` |
| `reports/development/decision_requests/FABLE52-SCOPE-ALLOWLIST-DATA.md` | `dc69ecf3e028f14f90841907c95c888972d87be3a90269974ef4be8ef456e8bd` |
| `reports/review/OCOR_FABLE52_AUDIT_2026-11-11.md` | `47939724e04f8949b3055fa6ff29a218a9b2361a9496316c6baa369a703a91aa` |
| `reports/tests/test_validate_alignment_invariants.py` | `f02b5587f9d51082006d82b01155501d53b90d2c6d4c4efae1d8592c4349e90b` |
| `scripts/validate_alignment_invariants.py` | `2aed36a2315c920b149e690b2a91b2b318756223221344c3a3ff1fd783e0f2a8` |

## Ingressi alla base

`select_current_heads(Store(Path.cwd(), None))` in
`scripts/validate_current_evidence_head.py` seleziona le 75 teste
ammesse senza finding. Su 980 ingressi, nessuna deriva e nessun riferimento
al pacchetto, al dossier, al validatore del piano o ai due file generati.
Rimisurare sul diff finale e riqualificare le teste coinvolte secondo
`EVIDENCE-INPUTS-AND-RETENTION` A1. Conservare le prove secondo B2.

Il controllo distinto con `discover_records` e `select_most_recent`
di `scripts/validate_evidence_input_drift.py` copre 87 gruppi. Le seguenti
impronte sono esterne al gruppo completato. V indica
`scripts/validate_ocor_development_plan.py`, P indica
`reports/planning/OCOR_PLAN_RUN_STATE.json`. Restano storiche.

| Record | File | SHA-256 |
| --- | --- | --- |
| `OCOR-DEV-REM-0018-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0022-requalified-fuseki-20261121-dd0467f18816` | V | `c284752fc081be0a9e7ee63da42460aa3e54fd79a562c32ab8bc98d329123827` |
| `OCOR-DEV-REM-0023-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0036-requalified-rem0059-636975eaacd7` | V | `7bcb652ccbed7d5154d3231b386725dbb31bfe199c5a9ac053977e6828ce196b` |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0037-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0038-requalified-rem0063-ci-argv-45c0a6b11a80` | V | `1e9ae1aa23c1874f81ade2597e16082de72ac0c03b19b5032d2634f9d8ab3d0d` |
| `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0047-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | P | `2cbe44c0bde095c486c1ab24c1e2e21e065744cf084bf9c510b116d89c7f2952` |
| `OCOR-DEV-REM-0053-requalified-rem0054-ff0508c04e5c` | V | `62661c88b7c864748d0ec8a31b9128dd8b6bb1a5ee7da34259966abdca1e6bf1` |
| `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0056-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0062-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |
| `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | P | `a9b523fa50b7cce5dc3f9d476a81fe4aa08d0f3cfd3d3b5d7531256641c25c78` |
| `OCOR-DEV-REM-0064-requalified-rem0063-cycle12d-049a64961b80` | V | `9e0f29d7805955c465a847c17b687fa31329ff2008ed725937285d5d2d255806` |

## Uscita e rollback

Prima della campagna servono i controlli locali ricavati dai workflow
e la revisione preventiva. Poi campagna completa, verifica indipendente,
sigillo e tredici check verdi sull'HEAD esatto. Nessun credito qualificante
deriva dall'inventario. Prima del merge il rollback lascia l'unità separata.
Dopo il merge occorre un revert governato con nuova verifica dei gate.
Nessuna migrazione di dati. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED,
PoC e Production NO-GO.

## Iterazione 2, ciclo 0 — contratto A1 prima del RED

Autorità `OCOR-DEV-REM-0074-ALIGNMENT-GUARD-ADMISSION` del 13 dicembre
2026, richiesta a `d3f4bc27cd91425505d359d1965ef45ed7408421` con SHA-256
`acb9008bb44f4f91b78f10b492d0f7d4ff15a454ff16fdc31c047b098844b90f`.
Autori del pacchetto e dell'adozione invariati. Base di integrazione
`baf358cd9958498c1a359b131f555d8371da6c19`, merge di allineamento
`756808eb64954cdd5e0064fe1e488037bf3634f7`. Le dodici aggiunte hanno
modo e blob identici alla sorgente e gli SHA-256 della tabella precedente.
Il piano conserva le tredici ammissioni puntuali e il rapporto di main.

Prima delle prove, sulle 75 teste correnti alla nuova base, 1.697 ingressi
senza deriva. Confrontare le chiavi di `inputs` selezionate con i percorsi
di `git diff --name-only baf358cd...3ee41ad1` più
`reports/tests/test_kind_teardown_observation.py`. Un solo pin corrente,
quello di quest'ultimo file, SHA-256
`a60f5176de8cd723c802a50858a845a71ec09e443e04f5a77d2b89b3eb180c68`
in `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0082.json`.
I due selettori concordano sui 75 percorsi. I 18 riferimenti in dieci REM
esterne ai completati restano storici. Ripetere la misura sul diff finale.
Riqualificare 0075 per sola regressione con ingressi misurati e supersession
prima del gate del candidato. Depositi previsti in `reports/evidence/G2/`
come `OCOR-DEV-0075.requalified-rem0074.json` e
`OCOR-DEV-0075.requalified-rem0074.log`, con append al manifest e tracce
B2 per digest. Nessun credito sui requisiti.

L'oracolo A1 usa l'elenco di `82b71d0` e le costanti della decisione.
La prova si limita a `reports/tests/test_kind_teardown_observation.py`.

| Superficie | Accettazione | Rifiuto |
| --- | --- | --- |
| Insieme | Otto percorsi storici più il solo guard | Assenza, rinomina, aggiunta, perdita di un percorso storico |
| Identità | File regolare, modo Git 100644, blob bd16fe7c8c9286b96de0e6efdf4062c33a212f20, SHA-256 in tabella | Link, modo eseguibile, indice difforme, singolo byte alterato anche in commento |
| Sostituzioni in memoria | Stessi byte e identità del file su disco | Differenza nella sostituzione o nella sorgente, anche se l'altra copia è corretta |
| Prova | Nove digest storici identici e impronta separata del guard | Variazione di workflow storico o supervisore fuori dalle normalizzazioni già autorizzate |

B1 segue in un passo distinto con il proprio RED. La prova A1 non usa
la storia Git di #599 e non modifica il workflow o le modalità dei controlli.

### Esito A1

```bash
p=reports/tests/test_kind_teardown_observation.py
python -m pytest -q "$p"::AlignmentWorkflowAdmission \
  "$p"::GuardBaselineConsolidation::test_the_current_proof_covers_every_workflow_and_the_supervisor
```

- RED `c8a6a05449f1720fc84c13b7a9f07dcf11e749ea`, uscita 1. Il
  confronto respinge il nono percorso e accetta la sua assenza. La prova
  diretta del nuovo helper lo trova ancora assente. Quattro fallimenti
  inclusa la controprova di assenza. SHA-256 del log
  `179f460a03a8f864081898999a854cbed45ba4755f47d2959dc297652a77e965`.
- GREEN `32ec90e4685c030933725cf1f13942a5837be0bb`, uscita 0.
  Quattro casi e tredici sottocasi, SHA-256 del log
  `6a7e25fabaada99a5f54837ae5a358877caece84592e814d0f73e63604473295`.
  Confronto AST dei metodi di test con la base, 73 invariati e tre aggiunti.
  Le sedici prove importate del validatore passano, prima di B1.
- Primo run dei sette moduli del passo guard di `validation-closure` sul
  commit GREEN, diagnostico. 806 passati, un FAIL TS2688 per assenza dei
  tipi Node e uno skip TEST-INFRA-004 per assenza dell'oracolo compilato.
  SHA-256 del log
  `12c8c00270467c423996aae55469404bbbf817abecfc8a642f4742433cd56fa5`.
  In `ocor-runtime/sdk/typescript`, `npm ci --offline && npm run build`
  con Node 20.20.2 e TypeScript 7.0.2. I due casi passano.
- Ripetizione dell'intero passo locale di guardia con SDK compilato,
  stessi sette moduli della riga 374, output fuori dal checkout.
  808 casi e 571 sottocasi passati. `check_junit` conta entrambi,
  1.379 in totale, zero failure, error o skip. SHA-256 del log
  `01fdf69bcf123a14251bfb34af071a8e4505680de1ac870b03c0fa76446985e9`
  e del JUnit
  `32870ef0856f3da51928a29ea10ed392a30da5cff33c3110ba8d7872a1a18150`.

La deriva sul WIP riguarda solo 0075. Il nuovo digest del modulo è
`e35736707a5c85d1a418d91aa6e3c96e8b9bd85fbd843710f32a2d62fa5fd32f`.
La riqualifica richiederà anche il deposito `.trace` omonimo. Nessun
conteggio passa alla campagna. Il gate completo, la revisione preventiva,
la verifica esterna e la CI del candidato restano NOT_EXECUTED.

## Iterazione 3, ciclo 0 — contratto B1 prima del RED

Stessa autorità e stessi implementatori di A1. Si modificano solo il
validatore di allineamento e il suo modulo di test, oltre al presente
dossier. La base di integrazione è avanzata solo nei tre file di stato.
Il pin di 0075 resta da riqualificare prima della revisione preventiva.

| Lettura | Positivo | Negativo |
| --- | --- | --- |
| Directory e Git | Testo UTF-8, percorsi con spazi, assenza facoltativa | Byte invalidi, errore di accesso, oggetto mancante per voce censita, uscita Git non valida, timeout |
| JSON e baseline | Oggetti con campi opzionali omessi, registrazioni esistenti | Chiavi duplicate anche annidate, non finiti anche per overflow, surrogati isolati, contenitori o valori incompatibili |
| S01–S10 | Oracolo reale sotto indicato | Nessuna conversione di sequenze o identificativi di tipo errato, letture interrotte visibili |
| D02 | Recinto identico e campi facoltativi validi | E1 falso o float, lista in claims, metodologia o dati malformati su entrambi i lati |
| D03 | Append, candidato e allegato privo di record facoltativo | Record base illeggibile, status malformato, manifest modificato illeggibile da uno dei lati, elementi incompleti o di tipo errato |
| Esito | Baseline omessa senza argomento | Baseline richiesta indisponibile, controllo obbligatorio indisponibile, errore dati o processo senza traceback né successo |

Oracolo congelato a H = `2b74d8524848f418e07ba0d2dcb9cbcaf4b02e6d`,
B = `cda6c877124cd41061d2e9b4a4a2dbf05592fcbb`. Eseguire
`python -I scripts/validate_alignment_invariants.py` con
`--repo . --base-ref B --head-ref H --baseline-ref H` e separatamente
`--root . --baseline reports/development/ALIGNMENT_BASELINE.json`.
Per ogni uscita confrontare il report e la lista ordinata delle quadruple
`[id,status,mode,[key,...]]` in JSON compatto Python senza newline.
Git, 17 controlli, SHA-256
`6768d62d47b668f783f8b2885410ef91ff114580d0dd624632905e98b7f1a355`.
Directory, dieci controlli, SHA-256
`02621482810a79407fc153fca403fc686be9f35fa0f2fe0049dac74a0c4c4a6c`.
Entrambe le uscite 0, 31 finding già registrati. D01–D03 PASS,
quattro nuove chiavi consultive D07 nel confronto Git. Nessun controllo
indisponibile. Un errore di lettura deve produrre ValidatorError tradotto
in NOT_EXECUTED o un controllo NOT_EXECUTED, bloccante se obbligatorio.

### Esito B1

Codex (OpenAI, designazione gpt-6.3-astra del PO) ha eseguito il passo B1
sull'importazione di Claude Fable 5.2 (Anthropic). Comando
`python -m pytest -q reports/tests/test_validate_alignment_invariants.py`.
Le impronte sotto sono SHA-256 dei log. I guasti di processo iniettati
esercitano solo la gestione degli errori. Le letture Git usano anche
repository temporanei reali.

- Contratto `bf86005bbd65b2d8dfa27e5b25d81344e542aa1d`.
  RED `0828cfb460e134de06fb40c1f3f11bf8e56a4b42`, exit 1, 63 fallimenti
  inclusi sottocasi. Impronta
  `018d8320e8b54440f5bc26b2f50145054ccec6213849c2673d11eef6a7039853`.
- Diagnostica intermedia, due rifiuti mancanti a repository rimosso
  per la cache del catalogo. Dopo la sua eliminazione, GREEN
  `3baf4f59682c6146f6a873be1fa990fd5580957f`, 25 casi e 65 sottocasi.
- Controprove `800f130d1c1ef18a98cee51f482b51d59a39a9b1`, exit 1,
  tre fallimenti sui campi vuoti del manifest, impronta
  `e5cf197ee0284ff6178b7d8c1f302eea83f5fee6ad0b8399dab3c8702205d3c5`.
- GREEN `3aac74c347ee01868c39c543c29410363f4bb6b9` con
  `--junitxml` esterno, exit 0, 32 casi e 159 sottocasi, zero skip.
  Log `d9a829645ab2cc8adbde3eefbe3dbea7bef9786321b9dfbb44fac7ffabde5063`,
  JUnit `ce0887e7b3149931307d18d86d092a9418602f6c3553bbeab0d44e91ecdc459b`.
  Le 16 funzioni di test iniziali hanno AST identico alla sorgente.
- Sui due comandi dell'oracolo coincidono sia le proiezioni sia i report
  completi, confronto byte per byte. SHA-256 Git
  `0dac287400287db17f1d7c6147775405c2a37f0f4971d1101b4412c4ff9e9cc8`,
  directory `53ed7a74194c6c10f69f0fa2c212dec9ff75aec65f44a42c2a9c0ca1fbd375f3`.

### Autocontrollo locale B1

Percorsi in `scripts/validate_alignment_invariants.py`, prove nella classe
`BoundaryChecks` del modulo omonimo. La decodifica e la verifica dei
numeri JSON avvengono prima della lettura dei campi. I lettori non
costruiscono record normativi. Le prove degli ingressi di processo
riguardano testo UTF-8, nomi, codici di uscita e identificativi Git.
Non eseguono calcoli su numeri del protocollo Git.

| Percorso | Decodifica e tipi | Numeri e risorse | Oracolo e prova |
| --- | --- | --- | --- |
| DirectoryTree read, exists, files | FIXED, lstat e lettura stretta, assenza distinta | PASS, lettura con rilascio, errori di attraversamento visibili | test_optional_absence_and_failed_directory_reads, test_listing_and_process_failures_are_typed |
| run_git, GitTree e difference | FIXED, controllo SHA e liste terminate da NUL | PASS, subprocess.run con timeout e uscita controllata | test_git_process_errors_and_malformed_output, test_git_absence_listing_and_io_failure, test_git_invalid_utf8_and_missing_blob, quattro liste errate in test_listing_and_process_failures_are_typed |
| Difference.added_lines, D04–D06 | FIXED, nomi separati dal testo, decodifica stretta | PASS, stessa gestione di processo | test_added_lines_are_data_even_if_they_look_like_headers, cinque nomi per tre righe, confronto con il testo originale |
| Tree.json, _document, load_baseline, main | FIXED, chiavi uniche e campi tipizzati | FIXED, rifiuto di non finiti e overflow, I/O gestito | test_strict_json_on_disk_and_git, 8 × 2, test_bad_baseline_and_explicit_missing_baseline, test_baseline_write_error_and_incomplete_snapshot |
| S01–S10, CSV, TOML e AST | FIXED, forme controllate prima delle conversioni | PASS, interi distinti da bool, campi TOML di dipendenze solo stringhe | test_snapshot_fields_reject_implicit_coercion, test_listed_snapshot_file_disappears_or_is_invalid e dieci confronti reali |
| claims_of e _fence, D02 | FIXED, tipi dei sei campi noti e oggetto obbligatorio se presente | FIXED, JSON stretto su entrambi i lati | test_d02_claims_and_methodology_types_on_both_sides, test_typed_fields_and_non_finite_numbers, 42 combinazioni di tipo errato e dieci numeri non finiti |
| manifest_entries e sealed_at_base, D03 | FIXED, tre stringhe non vuote, status facoltativo di tipo stringa | FIXED, stesso lettore JSON, nessuna ricaduta dopo errore | test_d03_malformed_base_record_does_not_authorise_rewrite, test_d03_malformed_manifest_never_becomes_an_empty_set, 21 campi errati e 12 permutazioni con andata e ritorno in test_permutations_and_round_trips |

Alla fine dell’iterazione 3 i dodici file della sorgente avevano due delta. Le impronte di questa misura storica sono superate dalla misura dell’iterazione 6 in package.files. Il validatore
ha SHA-256 `0fb8bf0c59f454dbf2bf7bcc246889603eb05e2c829889da9e5b1ff5b572501f`
e il modulo di test `457fdd9b12904b67a76717802a17237ac6afcbc52a49b0909b5755a61917ce94`.
Per gli altri dieci valgono le impronte della tabella di provenienza.
Sul diff a tre punti con B le 75 teste confermano il solo pin del test di A1
in 0075. Deriva WIP FAIL su quel pin. Piano PASS con 37 PASS e due
NOT_EXECUTED. Lingua, Ruff e mypy PASS. Prima della revisione restano
riqualifica e gate completo. Nessun trasferimento di credito.

## Iterazione 4, ciclo 0 — regressione di OCOR-DEV-0075

Il merge `fd2f5c95fac44279d362cadd26c8da0b037122e8` incorpora
`50eaa908e31278a77dc20c6fff2913d448b7c56f` nel WIP `65640a76`.
Sono cambiati soltanto i tre file di stato rispetto al WIP.
Implementatori dell'unità Claude Fable 5.2 (Anthropic, PR #599) e
Codex (OpenAI, designazione gpt-6.3-astra del PO). Codex ha eseguito
questa regressione. Revisione preventiva e verifica indipendente pendenti.

Alla base i due selettori concordano sui 75 record completati.
L'intersezione dei loro ingressi con i 17 percorsi del diff prima
del deposito conferma il solo pin di 0075 su
`reports/tests/test_kind_teardown_observation.py`.
Il gate di deriva rileva una sola divergenza su 1.697 ingressi.
La regressione ripete i quattro comandi della testa di REM-0082 su un
daemon Docker privato con l'immagine di sviluppo verificata. Il bootstrap
CI del preflight è separato. Gli 11 servizi risultano READY in entrambe
le esecuzioni. Il test di identità Fuseki passa in tutti i 14 casi,
zero skip. Nessun residuo, etichette Fuseki invariate.

Il record candidato `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json`
conserva comandi, ambiente, riferimento al predecessore e hash del log e
della traccia accanto al record. I 314 ingressi misurati corrispondono
al commit di esecuzione. La sola nuova operazione rispetto alla traccia
precedente è STAT sul modulo `reports/tests/test_validate_alignment_invariants.py`.
Il solo hash cambiato fra i file già presenti è quello del test di
teardown. Una copia temporanea dei file misurati è accettata da
`_input_findings`. Invertendo il bit meno significativo del primo byte
del test di teardown si ottiene un solo `input hash mismatch` per quel file.

L'append al manifest G2 aggiunge 375 byte. La rimozione delle sole due
nuove voci restituisce i byte della base. Il validatore del piano con
`--base-ref origin/main --authorized-extension` ha rifiutato esattamente
i tre percorsi del deposito prima della loro ammissione puntuale
(SHA-256 del rapporto RED
`945735223cbcd6bd8e30e05edfc31ecde52b14b367ccc5aacd5bfecd68734588`).
Dopo l'assestamento 37 PASS, 0 FAIL, 2 NOT_EXECUTED per i due strumenti
esterni facoltativi del piano. Nessun credito sui requisiti.

## Iterazione 5, ciclo 0 — identità dei nomi Git

Alla base riallineata e9e5daba, due file di fixture con CR e LF nella
stessa posizione hanno prodotto due volte il nome con LF e il contenuto
del secondo file. La conversione universale dei fine riga precede la
lettura dei campi Git terminati da NUL. Per B1 il lettore deve conservare
ogni carattere UTF-8 dei nomi e distinguere i contenuti. L'oracolo
confronta il dizionario di partenza con elenco, lettura, differenza e
righe aggiunte per tutte le coppie di CR, LF e CRLF. Un esito di processo
di forma errata o un identificativo Git malformato devono produrre
ValidatorError. Il lettore JSON deve distinguere anche nelle strutture
annidate un surrogato isolato da una coppia valida. Si ripete la misura
di 0075 perché il suo candidato di iterazione 4 fissa il modulo di test.

### Esito delle controprove e del deposito

Il merge e9e5daba incorpora solo i tre file di stato da 264a1967. I pin
delle 75 teste coincidono con l'inventario dell'iterazione precedente sia
per la base che per il candidato. Il confronto usa il ruolo del commit
(base o candidato), perché l'ordine lessicografico degli SHA è cambiato.

Dopo il contratto b2957d56, RED su 801846c7 con otto fallimenti inclusi
sette sottocasi. Su 6f4d0763 il lettore decodifica i byte Git senza
normalizzare i percorsi. Uscita 0 su 35 test e 178 sottocasi. Anche
le tre annotazioni mancanti nei casi B1 e i tipi dei nuovi dati di
prova sono stati verificati con mypy strict sui due file. Nessuna
asserzione preesistente cambia. Le impronte correnti dei due file
del pacchetto con delta stanno in inputs del record dell'unità.

L'unico scarto di 0075 prima della nuova esecuzione riguardava il
modulo di test del validatore. Nuova misura a 6f4d0763 con i quattro
comandi di regressione, 11 servizi READY, 14 casi passati, zero skip,
314 ingressi, 375 byte aggiunti al manifest rispetto alla base. La
traccia delle operazioni è identica, gli hash dei contenuti sono stati
riletti. Nessun sigillo preesistente è cambiato. Nel worktree temporaneo
i dieci percorsi del dossier hanno prodotto il rifiuto atteso, poi il
solo hash del validatore del piano è stato assestato. Piano 37 PASS,
due controlli opzionali NOT_EXECUTED. Nessun file di prova è confluito
nel deposito.

La tabella in artefacts/precheck.json copre le letture del validatore,
le prove di identità del workflow e la fixture Git. Il programma
testuale in artefacts/precheck.log verifica ogni cella, la raccolta,
i ruoli e i legami al commit. I conteggi per oracolo riguardano il
gruppo condiviso dalle righe e non si sommano. La scansione non
qualifica requisiti. Campagna completa e verifica indipendente pendenti.

## Iterazione 6, ciclo 0 — correzioni dopo la revisione preventiva

Il merge `6d0bf5e0` eredita dalla base `4b8916e6` i tre file di stato.
Il record dell’unità riporta l’identità del revisore, l’impronta dell’esito e
le disposition in `preventive_review`. Claude Fable 5.2 (Anthropic) ha scritto
il pacchetto della PR #599. Codex (OpenAI, designazione gpt-6.3-astra del PO)
ha eseguito le correzioni e le prove. Il revisore è Antigravity CLI
(gemini-4-carbon-high, Google). I tre fornitori sono esclusi dalla verifica.

Il commit RED `d0526552` aggiunge sei prove. La selezione
`-k test_review_` sul modulo del validatore restituisce exit 1 con 94
fallimenti inclusi i sottocasi. L’impronta del log è
`47fef3377d745ea61da5ca8d070390bcd647cdf2f7e9b30c4756490fd0012298`.
Sul commit `da0e5812d8edbe3e84fa27167d023d52006f9b6a` lo stesso
modulo intero supera 41 casi e 277 sottocasi. Sui dati reali, il confronto
tra il validatore sorgente e quello corretto usa la stessa base e lo
stesso commit corretto con `--baseline-ref` sul commit corretto.
Coincidono stato e chiavi ordinate dei finding di tutti i 17 controlli.

| Lettura | Controllo introdotto | Controprova |
| --- | --- | --- |
| S06 e S07 | Tutti i reali TOML passano da `_finite` | Valori annidati non finiti, overflow e sintassi errata |
| S09 e D02 | Cinque claim comuni obbligatori, Verified intero facoltativo, recinto della metodologia con E1 ed E2 | Chiavi mancanti ed estranee da entrambi i lati. Lo stato reale omette Verified |
| Baseline | Schema chiuso, commit esadecimale se dichiarato, nomi noti e riferimenti non vuoti | Identificativi non ASCII, commit troncati, chiavi e riferimenti vuoti |
| S10 | Validazione prima del filtro per stato e nome di unità | Tipi errati anche nelle voci non selezionate. Stringa vuota ammessa per le unità non assegnate |
| S08 e CLI | Stessa destinazione su disco e Git, sorgenti esclusive, baseline locale regolare | Sei link, opzioni in conflitto e link simbolico |

Le impronte correnti dei dodici file rispetto a `521d8fff` sono in
`package.files`. Dieci coincidono. Le due modifiche B1 sono il validatore
(`d1b2148f1b8d13f07f2a6d5681b7b172cba4e938fbcbaec6e98ed0d30f945772`)
e il modulo di test
(`678f898691c01f27c4d6e169b3a43eb11685c3d3906d117b344321189e2393ab`).
Il workflow e la baseline sono immutati.

Per 0075 la modifica del modulo di test ha prodotto una singola deriva
sul candidato. La nuova regressione ha misurato 314 ingressi, 14 casi
superati e zero skip. Il bootstrap CI del preflight e quello di sviluppo
del predecessore hanno entrambi raggiunto 11 servizi READY. Il daemon
privato non ha lasciato residui. La deriva finale è zero su 1.698 ingressi.

Il record separa il gate di `aa884241` da quello di
`8b0bad5ec18edf7b2560085a4d6177ff86bec9e5`. Ogni traccia conserva passo, origine,
esito, impronta del comando e del log, oppure motivo di NOT_EXECUTED.
Il secondo gate include i 118 test con 848 sottocasi dei due moduli.
La prova dei quattordici percorsi è in `evidence_paths_precheck`.
Il gate sul commit che include il presente dossier si registra nello
state sync. La campagna completa, il verifier e la CI del candidato
restano NOT_EXECUTED in questo passo. Nessun credito sui requisiti.

## Iterazione 7, ciclo 0 — contratto B1 per i percorsi Git non attraversabili

Il merge `5e4103ba` dalla base `43458a85` incorpora solo i tre file di stato.
L'inventario delle 75 teste rileva sulla base un solo pin coinvolto,
il modulo dei test del teardown in OCOR-DEV-0075. La sua riqualifica
candidata misura anche il modulo dei test del validatore. Ogni modifica
di quel modulo richiede una nuova misura.

Una lettura facoltativa distingue l'assenza del percorso dalla presenza
di un componente che ne impedisce l'attraversamento. Un esperimento
su un repository temporaneo ha dato due risultati discordanti. Su Git,
S08 considerava esistente un collegamento simbolico interrotto e
`claims_of` restituiva un dizionario vuoto quando `reports/development`
era un file. Su disco entrambe le letture erano rifiutate.

Prima della correzione, confrontare i due lettori sullo stesso albero
committato. L'oracolo è il tipo di voce costruita nella fixture, senza
seguire link. Con directory regolari, un file valido è leggibile e un
percorso mancante restituisce assenza. Con un antenato file o link,
anche a più livelli di distanza, read, exists e files devono rifiutare.
D02 deve risultare NOT_EXECUTED e il giudizio obbligatorio FAIL, in
entrambe le direzioni del confronto. Verificare anche i link diretti e
interrotti in S08 e nelle enumerazioni, anche quando il suffisso li
escluderebbe dalla selezione. Conservare il confronto sui dati reali
dei 17 controlli e tutti i casi precedenti.

### Risultato della controprova sui percorsi

Codex (OpenAI, designazione gpt-6.3-astra del PO) ha eseguito il passo.
Claude Fable 5.2 (Anthropic) è autore del pacchetto della PR #599.
Restano le esclusioni della revisione preventiva dell'iterazione 6.

Il primo RED `ffc1e801` ha registrato 26 fallimenti. Dopo una prima
modifica ne restavano quattro. Invertire i due riferimenti non inverte
il confronto con l'antenato comune. La fixture ora crea un commit
di rimozione dell'ostacolo per esercitare realmente una base bloccata.
I due log diagnostici sono identificati in `path_regression`.

Sul validatore originale del passo, il RED `dc9fa49d` riproduce 26
fallimenti con il comando `python -m pytest -q --tb=short reports/tests/test_validate_alignment_invariants.py -k test_path_`.
SHA-256 `815ef93c1eada828ba21bd3da0e19fe42f4b47fcad8933d78640224dfe2abcb2`.
Il GREEN `4137278a` supera i due casi con 52 sottocasi. Il lettore
controlla gli antenati quando Git non elenca il percorso e rifiuta
link e gitlink prima di filtrare per suffisso. I due moduli completi
superano 120 casi e 900 sottocasi, senza skip.

Il confronto con `521d8fff` su base `43458a85` e testa `4137278a`
conferma gli esiti e le chiavi dei finding per tutti i 17 controlli.
D07 è consultivo e segnala i quattro percorsi di controllo autorizzati
da A1 e B1 e dall'adozione del pacchetto. Nessun nuovo blocco.
Le impronte attuali dei dodici file sono in `package.files`.

Una sola deriva su 0075 prima della regressione, relativa al modulo
di test del validatore. Nel preflight CI e nella regressione separata
sul daemon privato, 11 servizi READY e zero residui. La regressione
di 0075 supera 14 casi, senza skip, con 314 file misurati. Su
`45b0db8b` la deriva è nulla su 1.698 ingressi. I 14 percorsi di
deposito sono ammessi. Per i controlli locali si vedano
`pre_campaign_gate` e il successivo state sync per il commit del
dossier. Campagna completa, controllo distinto e verifica
indipendente restano da eseguire. Nessun credito sui requisiti.

## Iterazione 8, ciclo 0 — campagna di regressione

La base è `e963d445dc0efaa13e134833587870800e3dc9e2`. Il merge
`36ed81b98a12a64a53cfca2c6fba83ef53c7fd9c` eredita da #1010 i soli tre file
di stato. Inventario su 75 teste correnti e riscontro separato con
`discover_records`. Solo 0075 fissa file modificati. I 314 ingressi
della riqualifica sono invariati rispetto al commit di esecuzione
`4137278a7cc9eb9bf5f6546d8faa294c6d6c4b55`.
L'ammissione dei 14 percorsi è passata prima della campagna.

Codex (OpenAI, designazione gpt-6.3-astra del PO) ha eseguito questa
iterazione. Il pacchetto della PR #599 è di Claude Fable 5.2 (Anthropic).
La revisione preventiva di Antigravity CLI, gemini-4-carbon-high (Google),
rimane quella di `OCOR-DEV-REM-0074-aa8842417890-pre`.
I tre fornitori figurano nelle esclusioni della verifica indipendente.

Il gate sul merge ha dato 62 PASS e 7 NOT_EXECUTED.
Il record riporta ogni passo e il motivo di ogni mancata esecuzione.
Il confronto Git ha coperto 17 controlli, con 31 rilievi già censiti,
quattro nuovi rilievi consultivi e zero nuovi blocchi.
Il primo bootstrap ha richiesto un worktree privo di credenziali
pregresse. In un checkout nuovo sullo stesso commit sono risultati
READY 11 servizi. Entrambi i teardown hanno lasciato zero residui.

Quattro corsie in ambiente pulito, con bootstrap CI isolato per corsia.
L'unione JUnit coincide con la raccolta di 60189 casi.
Zero assenti, duplicati, inattesi, errori, fallimenti o skip.
Durata complessiva 2993.583 s. Nessun residuo.
Il controllo distinto dei due moduli ha eseguito 120 test e 900
sottocasi con zero skip, fuori dal conteggio della campagna.
I risultati e i controlli sui download sono in `artefacts/`.

Per ripetere la scansione dalla radice usare
`python - < reports/assurance/OCOR-DEV-REM-0074-RCCAD/artefacts/precheck.log`.
Il file `input-check.json` conserva la scansione prima della campagna.
Il file `scan.json` contiene quella del deposito prima del commit.
Rieseguendo la scansione sul candidato cambia il campo `head`.
La verifica indipendente e la CI del candidato sono pendenti.
Nessun credito sui requisiti. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Ciclo 1, contratto di riparazione prima del RED

Il verdetto `OCOR-DEV-REM-0074-7fc65f19c229-0` del 14 dicembre 2026
riguarda la copertura dei criteri A1 e B1. SHA-256 del verdetto
`ec8d012a59ee947101f3c6e603157c01382b8a7638dcb794f80267c969056fe2`.
Claude Code (claude-opus-5-5, Anthropic) condivide il fornitore con
Claude Fable 5.2, autore della PR #599. Codex (OpenAI, designazione PO
gpt-6.3-astra) cura adozione e riparazione. L'esito resta NO_GO.

| Finding | Oracolo positivo | Controprova e causa necessaria |
| --- | --- | --- |
| VF-001 | Indice originale e byte correnti identici, con e senza sostituzione | Un byte di commento diverso con indice valido, senza sostituzione e con sostituzione uguale al disco, fallisce per content drift. Anche una sola impronta discordante basta. |
| VF-002 S02 | Un requisito in tutte e quattro le fonti, ordine delle colonne ininfluente | Intestazioni, forma delle righe e virgolette errate rendono il controllo indisponibile. Una riga valida ma divergente produce il finding del CSV. |
| VF-002 S03 e S04 | Fonti coerenti e disaccordi di dominio con chiavi attese | Oggetto, lista o stringa di tipo sbagliato bloccano nel punto di lettura corrispondente. |
| VF-002 S10 | Stato aperto anche con unità vuota, oppure unità assegnata | Identificativo o stato vuoti e unità vuota in IN_REMEDIATION, anche con soli spazi, rendono la voce incompleta. |

Per i dati illeggibili verificare insieme causa, NOT_EXECUTED e FAIL in
modalità obbligatoria. Il RED usa copie temporanee con controlli rimossi.
Il GREEN usa i controlli integri. Nessuna modifica al validatore o ai workflow.
Alla base `f6a970e0b5351be02e5d0441ae3152993430a48e` solo la testa di
0075 fissa un modulo toccato. La coppia candidata e la traccia già ammesse
vanno rimisurate. Il dossier aggiorna i percorsi esistenti, con impronte
dei mutanti e risultati nel record e nella tabella di autocontrollo. Campagna
e revisione del ciclo 0 restano storiche nel commit `7fc65f19`.

## Iterazione 10, ciclo 1 — contratto delle controprove preventive

Su `11e487ca32a7c0853a7e180ab76930979174b7e1`, dopo il solo allineamento
di stato con #1012, l'inventario delle 75 teste conferma il vincolo di
0075 sul modulo di prova. Ripetere la misura della regressione G2.
Modificare solo il modulo di prova B1 e i depositi candidati già ammessi.
Nessuna variazione al validatore, alle modalità o al workflow.

| Caso | Accettazione | Rifiuto necessario |
| --- | --- | --- |
| P1, disco | Radice directory e lettura interna | File come radice, percorso assoluto e componente padre anche se il file esiste. Verificare il motivo specifico. |
| P1, oggetti Git | Lettura del blob e lista dell'albero prima della chiusura | Lettura dell'albero come file e lista del blob come directory. Un errore Git generico non basta. |
| P1, S08 | Collegamento interno risolto | Per ciascun documento, percorso assoluto o con componente padre rifiutato prima della ricerca. Verificare il motivo e il fallimento in modalità obbligatoria. |
| P2, CLI | Tre revisioni valide, confronto e baseline osservabili | Svuotare un solo riferimento per volta. Richiedere uscita 2 del parser, motivo preciso e nessun report di esito. |

Prima della correzione misurare la sopravvivenza delle sei rimozioni
singole nel modulo completo su copie isolate. Ripeterle dopo i nuovi
test e controllare anche le alternative delle condizioni composte.
Verificare tutti i rami dei lettori e del parser con la copertura
strumentata. Controllare i tipi esplicitamente su entrambi i moduli.

### Esito delle controprove del ciclo 1

La revisione preventiva `OCOR-DEV-REM-0074-5e4b239efd37-pre` è di
Antigravity CLI, gemini-4-carbon-high (Google). Claude Fable 5.2
(Anthropic) ha scritto il pacchetto della PR #599. Codex (OpenAI,
designazione gpt-6.3-astra del PO) ha eseguito le correzioni.
I record candidati indicano tutti e tre i fornitori esclusi dalla verifica.

Con il modulo precedente i sei mutanti passavano i 46 test e 465
sottocasi. Al commit `3b3769b30d722ec4f130db861019b1c6df5ca521`
il modulo aggiornato li rifiuta tutti, insieme alle sette varianti
parziali. Per riprodurre le prove usare le righe, i comandi e le
impronte di `preventive_repair`. I test controllano anche la causa
del rifiuto. Il controllo sulle due revisioni del modulo e sui byte
dei mutanti è in `artefacts/precheck.log`.

I due moduli insieme superano 131 test e 1067 sottocasi senza skip.
La copertura strumentata comprende le sei guardie e tutte le righe
eseguibili dei lettori concreti e di main. Restano fuori tre metodi
astratti, l'avvio da riga di comando e gli archi riportati nel record.
Il controllo strict esplicito sul validatore e sul modulo B1 passa.
Le sei segnalazioni iniziali riguardavano le fixture dei test.

La riqualifica di regressione di 0075 misura 314 ingressi e 14 test.
Il file `artefacts/scan.json` conserva i tre esiti nel campo `results`.
Il gate su `a385859dd084ed21664cf2c97bfabc4d083aa4a0` riporta 62 PASS,
zero FAIL e sette NOT_EXECUTED con il relativo motivo. I conteggi
del ciclo 0 restano storici. Campagna completa, controllo distinto,
verifica indipendente e CI del ciclo 1 restano NOT_EXECUTED.

## Iterazione 11, ciclo 1 — qualifica del 15 dicembre 2026

Il merge `881581de1b25d9235ac760a521f4e66f207621a8` incorpora dalla PR #1013
solo i tre file di stato. Base `87b14f182259cdbf98892588873497e1411a4cc7`.
L'inventario delle 75 teste correnti conferma come unico task
interessato OCOR-DEV-0075. I 314 ingressi della riqualifica sono
stati ricontrollati sul suo commit di esecuzione. Il piano ammette
i 14 percorsi di evidenza. La scansione prima della campagna è
in `artefacts/input-check.json`.

Codex (OpenAI, designazione gpt-6.3-astra del PO) ha eseguito la
qualifica. Il pacchetto della PR #599 è di Claude Fable 5.2 (Anthropic).
Resta la revisione preventiva di Antigravity CLI, gemini-4-carbon-high
(Google), `OCOR-DEV-REM-0074-5e4b239efd37-pre`.
La verifica indipendente esclude i tre fornitori.

Il gate locale riporta 62 PASS e 7 NOT_EXECUTED motivati nel record.
I 17 controlli di allineamento su Git rilevano 31 voci già censite
e quattro rilievi D07 consultivi, senza nuovi blocchi.
Il bootstrap CI ha restituito 11 servizi READY. Il reset e lo
smontaggio delle quattro corsie hanno lasciato zero residui.

La campagna completa ha impiegato 2967.327 s. L'unione JUnit
coincide con i 60189 casi raccolti. Zero assenti, duplicati,
inattesi, fallimenti, errori o skip. Il controllo distinto dei due
moduli ha superato 131 test e 1067 sottocasi senza skip e resta fuori
dal totale della campagna. I dati sono in `artefacts/campaign-result.json`,
`artefacts/distinct.log` e `artefacts/pull-observations.jsonl`.
Il record conserva le impronte del ciclo 0 nel campo
`cycle_0.archived_artifacts` al commit di quel candidato.
Nessun conteggio trasferito.

Dalla radice si ripete la scansione con
`python - < reports/assurance/OCOR-DEV-REM-0074-RCCAD/artefacts/precheck.log`.
Il campo `results` di `artefacts/scan.json` contiene gli esiti prima
del commit di deposito. Sul candidato cambia il campo `head`.
Verifica indipendente e CI del candidato restano da eseguire.
Nessun credito sui requisiti. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Iterazione 12, ciclo 2 — contratto prima delle controprove

Il verdetto `OCOR-DEV-REM-0074-32f9b603be21-1` è NO_GO. Claude Code
(Anthropic) condivide il fornitore con Claude Fable 5.2, autore della
PR #599. Si conserva il limite dichiarato nel verdetto. Codex (OpenAI,
designazione gpt-6.3-astra del PO) cura la riparazione. L'allineamento
`04f95f6bc6f9a9e019b17f0171b976d6758b9b68` eredita dalla PR #1014
solo i tre file di stato. Sulla base `5e9256d16770664bfbdd7db521a76fc92969e43a`
l'unico task coinvolto è 0075. Il suo record candidato misura entrambi
i moduli di test. Si ripete la misura negli stessi percorsi del ciclo 1.

| Finding | Oracolo indipendente | Mutazione che deve fallire |
| --- | --- | --- |
| VF-001 | Su due commit Git temporanei, uscita 0 e PASS per modifica ammessa e per il solo avviso S08. Uscita 1 e FAIL sia per D01 con modifica di un input sintetico sia per D02 NOT_EXECUTED con claims di tipo lista. | Uscita sempre zero dopo il report. |
| VF-002 | D03 blocca separatamente modifica del record sigillato, modifica del suo log e cancellazione di un file di assurance. Ammette la modifica di un candidato. Controllare la chiave esatta e l'uscita della CLI. | Omissione di reports/assurance/ da D03. |
| VF-003 | Un link interrotto aggiuntivo cambia l'inventario. Liste Git fuori percorso o duplicate sono invalide. Verified è estraneo al recinto della metodologia. OPEN resta distinto da IN_REMEDIATION anche a unità integrata. | Rimozione separata di ogni condizione. |

Mutanti soltanto in un worktree temporaneo. Per ogni RED si richiede
un'asserzione fallita nel caso mirato. Il GREEN usa il validatore integro.
Restano invariati workflow, controlli, baseline, sigilli e claim. Per il
rollback si ripristinano con un nuovo commit test e depositi del ciclo 1.

### Esito delle controprove del ciclo 2

Al commit `3d1a29ea1126707478282fd7c4c7aa67b7cde43d` la suite dei
due moduli ha eseguito 137 test e 1079 sottocasi senza skip.
Il validatore e il workflow sono invariati rispetto al ciclo 1.
Le copie temporanee hanno prodotto i seguenti RED.

| Mutazione | Asserzioni fallite | Riscontro |
| --- | ---: | --- |
| Uscita sempre zero | 2 | Il report resta FAIL per D01 e D02 ma la CLI non blocca più il chiamante. |
| Omissione delle assurance | 3 | Modifica del record sigillato, modifica del log e cancellazione passano indebitamente. |
| Omissione dei link interrotti | 1 | La copia con il link in più supera il confronto. |
| Percorso Git inatteso ammesso | 2 | Elenco puntuale e ricorsivo accettano una voce estranea. |
| Percorso Git duplicato ammesso | 2 | Entrambi gli elenchi perdono la seconda voce. |
| Campo Verified ammesso in metodologia | 1 | Il valore zero è accettato malgrado la forma chiusa. |
| Omissione dello stato in S10 | 1 | La voce OPEN genera un finding indebito. |

Le due prime prove del link si erano fermate su un errore Git della
fixture e non contano come RED. La prova finale legge l'indice reale,
confronta una copia integra e ripete il controllo dopo la sola aggiunta
del link. Il record conserva per ogni mutante sostituzione, impronta,
test e digest del log. Il comando `python - < reports/assurance/OCOR-DEV-REM-0074-RCCAD/artefacts/precheck.log`
ricontrolla inventario, impronte, identità dei test e legami ai commit.

La regressione di 0075 ha misurato 314 ingressi nel daemon isolato.
I 14 casi sono passati, con 11 servizi READY e nessun residuo.
La campagna del ciclo 1 resta storica al commit
`32f9b603be2105bcb28e2a305349316c0556861c`. Il ciclo 2 richiede la
revisione preventiva del loop prima della nuova campagna.

## Iterazione 13, ciclo 2 — qualifica del 15 dicembre 2026

Il merge `61ba5d9da486fab38ef9e34095a7bef8817f5472` incorpora dalla PR #1015
solo i tre file di stato. Base `d9109e86dd2308eb5fdb27877f46cd958c260087`.
L'inventario delle 75 teste correnti conferma come unico task
interessato OCOR-DEV-0075. I 314 ingressi della riqualifica sono
stati ricontrollati sul suo commit di esecuzione. Il piano ammette
i 14 percorsi di evidenza. La scansione prima della campagna è
in `artefacts/input-check.json`.

Codex (OpenAI, designazione gpt-6.3-astra del PO) ha eseguito la
qualifica. Il pacchetto della PR #599 è di Claude Fable 5.2 (Anthropic).
Il loop ha registrato `OCOR-DEV-REM-0074-98eb0bd292fb-pre` come `SKIPPED` per indisponibilità
del revisore. L'esito consultivo non dà credito. La verifica indipendente
esclude OpenAI e Anthropic. Il deposito aggiorna i ruoli nei due record
candidati e la sola impronta di quel candidato nel manifest di G2.
Il raw e la traccia di 0075 restano invariati.

Il gate locale riporta 62 PASS e 7 NOT_EXECUTED motivati nel record.
I 17 controlli di allineamento su Git rilevano 31 voci già censite
e quattro rilievi D07 consultivi, senza nuovi blocchi. Le modifiche
segnalate riguardano il workflow del guard, la baseline, il validatore
di allineamento e le ammissioni puntuali del piano. Le azioni su
GitHub riservate al PO restano successive al merge.
Il bootstrap CI ha restituito 11 servizi READY. Il reset e lo
smontaggio delle quattro corsie hanno lasciato zero residui.

La campagna completa ha impiegato 2963.013 s. L'unione JUnit
coincide con i 60189 casi raccolti. Zero assenti, duplicati,
inattesi, fallimenti, errori o skip. Il controllo distinto dei due
moduli ha superato 137 test e 1079 sottocasi senza skip e resta fuori
dal totale della campagna. I dati sono in `artefacts/campaign-result.json`,
`artefacts/distinct.log` e `artefacts/pull-observations.jsonl`.
Il record conserva le impronte del ciclo 1 nel campo
`cycle_1.archived_artifacts` al commit di quel candidato.
Nessun conteggio trasferito.

Dalla radice si ripete la scansione con
`python - < reports/assurance/OCOR-DEV-REM-0074-RCCAD/artefacts/precheck.log`.
Il campo `results` di `artefacts/scan.json` contiene gli esiti prima
del commit di deposito. Sul candidato cambia il campo `head`.
Verifica indipendente e CI del candidato restano da eseguire.
Nessun credito sui requisiti. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Iterazione 15, ciclo 3 — contratto prima dei test

Il PO ha adottato l'opzione 1 di OCOR-DEV-REM-0074-CYCLE2-NO-GO
il 15 dicembre 2026. La richiesta a
`df53dddd17380256c318018065912e38c1b07578` ha SHA-256
`4fb8fd9d5fd74024ceb590b0addcad2b351d7e3f4f82d813b7e5db7b78774eb5`.
Il NO_GO su `99eb7e54a0fbee49435ce1e31ecda26ecb0ccfe1` resta storico.
Claude Fable 5.2 (Anthropic) ha scritto il pacchetto della PR 599.
Codex (OpenAI, designazione gpt-6.3-astra del PO) cura adozione e
riparazioni. La nuova verifica richiede un altro fornitore rispetto a entrambi.

Il merge `b70b18adee85732f4d3c0f2a1f3b48ab9afacfc1` eredita solo lo
stato da `30d484168ae5672a743d75796f5b28ad67b2bf00`. Sulle 75 teste
selezionate a ciascuna revisione, l'intersezione degli ingressi con il
diff riguarda solo OCOR-DEV-0075. La testa integrata rem0082 fissa
test_kind_teardown_observation.py, il candidato rem0074 fissa anche
test_validate_alignment_invariants.py (SHA-256 prima delle aggiunte
`97415d99fa49a07c55f127f30651c790ed909dd4a4ab73b0aa92fdd1d7329b27`).
Si ripete solo questa regressione, nei percorsi esistenti.

| Classe | Oracolo indipendente su commit sintetici, via V.main | Mutanti isolati |
| --- | --- | --- |
| VF-001 | In EXECUTION_STATE, NORMATIVE_CONFORMANCE_REGISTER e TERMINAL_BLOCKED_REPORT sotto reports/development, aggiunta, rimozione e sostituzione con E1, E2, Verified a zero, PoC_GO e Production_readiness NO-GO, runtime_conformance NOT_ESTABLISHED. Per ogni nome un valore difforme dello stesso tipo, compreso Verified a 5 anche come singola chiave opzionale. | Confronto unilaterale disattivato, esclusione separata di ciascuno dei tre percorsi. |
| VF-002 | La base giudica la modifica di inputs/normative/SHA256SUMS anche se la testa ammette la chiave o declassa D01. Ammissione solo alla base e modifica lecita come controlli. | Lettura della baseline di testa. |
| VF-003 | Suffisso SEALED protetto, CANDIDATE modificabile. Ammissione esatta distinta dal prefisso. D03 implicito bloccante. Generazione con base e rilettura contro delta lecito e vietato. Rami divergenti con modifica solo sulla punta di base e variazione indipendente sulla testa. | Uguaglianza SEALED, ammissione per prefisso, default senza D03, generazione consultiva, confronto con la punta. |

Ogni rifiuto richiede uscita 1, FAIL e chiave bloccante esatta
D02:percorso:nome, D01:percorso o D03:percorso. Ogni controllo ammesso
richiede 0, PASS e zero nuovi blocchi. S09 e D07 restano distinti.
Si registrano le impronte del singolo mutante e dell'asserzione fallita.
Nessuna variazione al validatore, ai test preesistenti, ai workflow,
alla baseline e ai sigilli. Rollback per abbandono delle aggiunte.
Nessun trasferimento dei conteggi. Dopo i gate e la revisione preventiva
servono campagna nuova, controllo distinto e verifica indipendente.
Un nuovo NO_GO richiede escalation, senza ciclo 4 automatico.

### Controprove del ciclo 3

Contratto `b3743efb`, test `0f5580fda7e93bbfdc238abbc0ccda7f7c9d7bfa`.
Ogni mutante ha cambiato un solo frammento in una copia isolata.
La classe BlockingPolicyCLI crea esclusivamente repository temporanei.
La matrice D02 ha 120 celle, da tre percorsi per sei campi per tre
operazioni per due esiti, più dodici transizioni della sola chiave
Verified. Quando si rimuove l'intero stato o registro, il test esige
anche l'elenco esatto dei controlli consultivi privi di ingresso.
Gli avvisi S09 e D07 non sostituiscono il blocco atteso.

| Mutante | Asserzioni fallite | Causa del RED |
| --- | ---: | --- |
| Confronto unilaterale assente | 42 | La CLI accetta valori fuori recinto presenti solo da un lato. |
| Omissione dello stato | 20 | La CLI perde i blocchi D02 dello stato. |
| Omissione del registro | 20 | La CLI perde i blocchi D02 del registro. |
| Omissione del rapporto terminale | 20 | La CLI perde i blocchi D02 del rapporto. |
| Baseline della testa | 3 | Due violazioni passano e l'ammissione della sola base è persa. |
| Stato SEALED per uguaglianza | 1 | La modifica del record con suffisso passa. |
| Ammissione per prefisso | 1 | Una chiave più lunga è accettata. |
| D03 escluso dai modi impliciti | 3 | Manca un modo vincolante o passa la modifica vietata. |
| Generazione consultiva | 1 | L'insieme dei modi bloccanti è vuoto. |
| Punta invece dell'antenato | 2 | Il delta lecito viene bloccato e il rapporto identifica la base errata. |

Sul sorgente integro i due moduli passano con 142 test e 1209
sottocasi, zero skip. Il campo cycle_3_repair riporta sostituzioni,
impronte dei mutanti e dei log, comandi e risultati. La regressione
di OCOR-DEV-0075 al commit dei test ha misurato 314 ingressi nel
daemon privato, 14 test passati e 11 servizi READY. Il deposito G2
`a004b86bb522a05dc33205b2ce98022ba7bf0036` conserva la traccia
identica, aggiorna solo la coppia candidata e le rispettive impronte.
Nessun residuo. Campagna completa e verifica del ciclo 3 NOT_EXECUTED.
Gli artefatti della campagna precedente restano storici al candidato
`99eb7e54a0fbee49435ce1e31ecda26ecb0ccfe1`.

## Iterazione 16, ciclo 3 — revisione preventiva del 15 dicembre 2026

Il pacchetto della PR #599 è di Claude Fable 5.2 (Anthropic).
Codex (OpenAI, designazione gpt-6.3-astra del PO) cura adozione,
riparazioni e qualifica. Antigravity CLI, gemini-4-carbon-high
(Google), ha esaminato `4e19a30b3766` senza rilievi bloccanti.
Il verifier deve appartenere a un fornitore diverso da tutti e tre.

- P1. Il solo delta sul test del ciclo 3 dopo la revisione è
  l'annotazione locale di `changes`. Il confronto per cancellazione
  della riga ripristina i byte esaminati. Il controllo strict sui due
  moduli passa. Le dieci mutazioni e il positivo sono stati rieseguiti.
- P2. Il campo `results` di `artefacts/scan.json` conserva le tre
  uscite dei controlli, in ordine.
- P3. Entrambi i record e la scansione includono Google fra i
  fornitori esclusi dalla verifica. La revisione è consultiva.

Il merge `af2cf35c9b43` importa dalla PR #1019 i soli tre file di stato.
Il nuovo inventario sulla base `47b222ecb988` individua il solo
OCOR-DEV-0075. La sua regressione a `2688f0320a08` misura 314 ingressi.
La traccia ha la stessa impronta della precedente perché registra le
operazioni e i percorsi. Il record candidato fissa i nuovi byte.
Nessun risultato dei cicli precedenti entra nei conteggi del ciclo 3.

### Qualifica locale del ciclo 3

Sul commit `1ae53605a2aa28567f4607bdb34cec8ee43fa890` le quattro corsie hanno
eseguito tutti i 60189 casi raccolti in 2993.166 s.
L'unione non presenta omissioni, duplicati o elementi inattesi.
Nessun errore, fallimento o skip. Smontaggio completato senza residui.
Il controllo distinto riporta 142 test e 1209 sottocasi superati.
Il gate locale riporta 62 PASS e 7 NOT_EXECUTED.
Le motivazioni dei controlli non eseguiti sono nel record.

Il comando `python - < reports/assurance/OCOR-DEV-REM-0074-RCCAD/artefacts/precheck.log` ricontrolla i due
record ai rispettivi commit di esecuzione. Il campo `results` di
`artefacts/scan.json` contiene le tre uscite prima del deposito.
La verifica indipendente è in attesa. E1=0, E2=0, Verified=0,
runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## Iterazione 17, integrazione allineata a main (18-19 dicembre 2026)

L'integrazione riparte dall'HEAD pubblicato `28d9490d9221` dopo il merge non
distruttivo di `origin/main` `6607b2d91927`, senza rebase, reset o force-push.
L'implementatore di questa iterazione e' OpenCode, modello
`subq-savant-1.4-free`, fornitore Subquadratic (`SUBQ-IMPLEMENTATORE`,
2026-12-16); gli implementatori precedenti restano quelli dei ruoli del record.

- Riconciliazione della testa corrente di OCOR-DEV-0075: `remaining_head` e'
  la testa che `select_most_recent` seleziona su `origin/main`, con
  `selection_proof` rigenerato e il record del candidato elencato fra quelli
  superati. Nessun record sigillato e nessuna voce esistente di manifest
  riscritta.
- La riqualifica di regressione sull'HEAD allineato e' il record
  `OCOR-DEV-0075-requalified-rem0074-a5a347a782e6`, che nomina in
  `supersedes` la testa selezionata e misura 315 ingressi. Nessun credito di
  requisito: la campagna di 0075 non si trasferisce.
- Gate locale all'HEAD `28d9490d9221`: 62 PASS e 7 NOT_EXECUTED. Il passo
  «0004 execution commit input bindings» era stato eseguito sul record 0004
  superato (`requalified-rem0081`); sulla testa corrente
  (`requalified-rem0073`) passa. Gli altri controlli non eseguiti richiedono
  lo stack reale o la CI e hanno la motivazione nel record.
- Campagna qualificante a quattro corsie sull'HEAD `28d9490d9221`: 60189 casi
  in 3029.973 s, zero errori, zero fallimenti, zero skip; unione esatta delle
  corsie; smontaggio di tutte e quattro le sandbox senza residui sull'host.
  Fuseki invariato (`ocor/jena-fuseki:6.2.0` e la tag di preservazione hanno
  lo stesso id). Alimentazione da rete elettrica all'inizio e alla fine.
- Controllo distinto: 151 test e 1601 sottocasi superati, zero skip.
- Revisione preventiva `OCOR-DEV-REM-0074-28d9490d9221-pre`: `SKIPPED`,
  nessun revisore disponibile fra quelli ammessi.
- La verifica indipendente del nuovo candidato e' richiesta e non ancora
  eseguita. E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production
  NO-GO.
