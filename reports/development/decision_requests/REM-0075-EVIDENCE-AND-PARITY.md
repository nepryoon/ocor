# REM-0075-EVIDENCE-AND-PARITY

Status: `OPEN_PO_NORMATIVE_DECISION_REQUIRED`.

Implementatore di questa pubblicazione: OpenCode, modello SubQ Savant 1.4, fornitore Subquadratic.

Livello della richiesta: normativo. Tre quesiti collegati, nati dal verdetto `NO_GO`
`OCOR-DEV-REM-0075-803ee4035f07-0` (gravità `high`) sull'unità `OCOR-DEV-REM-0075`,
branch `governed/ocor-dev-rem-0075-evidence-tools`, HEAD verificato
`803ee4035f07b83a74b4fbfbc236ba2a61f562ec`, base
`018c04106c8b0094253072518ef7d9ed6a0d1126`. Claim invariati: `E1=0`, `E2=0`,
`Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Contesto

L'unità porta nel repository gli strumenti di evidenza che i record citano dalla
workstation: 22 strumenti sotto `scripts/evidence_tools/` e 21 moduli
`reports/tests/test_rem0075_*.py`, più il dossier
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md`. Il dossier è l'unico file di
evidenza dell'unità ammesso dall'allowlist di
`scripts/validate_ocor_development_plan.py` (righe 1341-1384), insieme ai moduli di test e
agli strumenti. Il record JSON dell'unità
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/OCOR-DEV-REM-0075.json` non esiste, e
l'allowlist non lo ammette.

Il verdetto ha quattro finding bloccanti: VF-001, un controllo portato che accetta una
prova di mutazione vuota; VF-002, la campagna registrata nel dossier è del commit
`f90535699cc6a9463e06de4366d9ce4a88fd82a5`, non dell'HEAD richiesto; VF-003, manca un
indice di provenienza con le impronte finali dei file depositati; VF-004, i dinieghi
SPIRE sono provati solo con test che sostituiscono il processo. Ha inoltre due finding
non bloccanti: VF-005, un percorso di comando non ripetibile nel dossier; VF-006,
mancano le tracce finali di autocontrollo.

VF-001 e un'inventario di difetti dello stesso tipo fuori dal verdetto si correggono nel
ciclo di riparazione 1 con prove RED/GREEN, già avviato sul branch
`governed/ocor-dev-rem-0075-evidence-tools`. Restano da decidere i tre quesiti qui sotto,
che nessuna prova eseguibile risolve da sola.

## Fatti misurati

- La campagna registrata, `~/.ocor-codex/rem-0075/campaign-iter42-full/campaign_result.json`
  (SHA-256 `cd4a4010ab97b9e01328dd2e2fb93f037a02d205d3c89ad03e17fc6024c7a9a9`), è `PASS`
  con 60189 casi su `f9053569`, quattro corsie, 2971,183 s.
- `git diff --name-status f9053569 803ee403` mostra soltanto
  `M reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md`; gli alberi sono
  `c52b608e6985a1af23497b42614b0769f660cbba` e
  `d4156f9672b224f42d5430ca5e30d6e3ea7327ae`.
- Il terzo comando di validazione dell'ultima richiesta, con
  `--expected-head f90535699cc6a9463e06de4366d9ce4a88fd82a5`, fallisce con
  `candidate HEAD mismatch: 803ee4035f07b83a74b4fbfbc236ba2a61f562ec`.
- La verifica indipendente ha eseguito una campagna propria sull'HEAD esatto
  `803ee403`: `PASS`, 60189/60189, quattro corsie, 2972,327 s, zero skip, zero
  fallimenti, zero errori. Non modifica il record del candidato.
- Nella verifica di `OCOR-DEV-REM-0073` (verdetto `GO_FOR_EVIDENCE_SEAL` del 2026-12-16) il
  commit di esecuzione `72b12505…` è diverso dall'HEAD verificato `293dc969…`, provato con
  `scripts/check_execution_commit_inputs.py` sul record dell'unità.
- `CANDIDATE-INTEGRATION-STATE-FREEZE (2026-10-14)` ammette oggi, fra l'HEAD qualificato e
  quello successivo, soltanto `EXECUTION_STATE.json`, `MODEL_HANDOFF.json` e
  `ITERATION_LOG.md`.
- Lo strumento `scripts/evidence_tools/register_control_plane.py` legge i container
  `ocor-bootstrap-spire-server-1` e `ocor-bootstrap-spire-agent-1` e il dominio
  `ocor.test`; `scripts/bootstrap_ci_environment.py` (righe 405-408) crea già l'entry del
  control-plane, quindi lo stack della CI non offre mai gli stati zero agenti, più agenti
  o dominio errato.
- I record sigillati di `OCOR-DEV-REM-0044` e `OCOR-DEV-REM-0045` hanno rispettivamente 7
  e 6 casi con `requirement_id` nullo, legati a un `normative_element`; il probe reale del
  profilo `rem-0024` non ha la chiave `results`.

## Quesito A — come la campagna si lega all'HEAD chiesto in verifica

Registrare l'esito di una campagna nel repository sposta l'HEAD: una campagna
«sull'HEAD finale dopo l'ultimo commit» non è registrabile alla lettera. Senza una regola,
una seconda verifica può ripetere VF-002.

### Opzioni del quesito A

A1. **Modello a due commit con commit di esecuzione dichiarato.** Il record
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/OCOR-DEV-REM-0075.json`, nuovo e ammesso
nell'allowlist del piano, dichiara `commit` uguale al commit di esecuzione `E` (l'HEAD della
campagna qualificante) e, per ogni input, percorso e sha256 calcolati su `E`. Il dossier, il
record e gli artefatti si committano a un HEAD successivo `H`. La richiesta di verifica ha
`head_sha` uguale a `H`; il comando della campagna e `--expected-head` nominano `E`;
`scripts/check_execution_commit_inputs.py --execution-commit E --record
reports/assurance/OCOR-DEV-REM-0075-RCCAD/OCOR-DEV-REM-0075.json` prova che nessun input
dichiarato è cambiato fra `E` e `H`; `git diff --name-status E H` è limitato ai percorsi di
evidenza dell'unità (record, dossier, artefatti e manifest). `CANDIDATE-INTEGRATION-STATE-FREEZE
(2026-10-14)` si estende: fra l'HEAD qualificato e quello verificato possono differire i tre
file di stato e i percorsi di evidenza dichiarati dal record, e nient'altro. Effetto: una
campagna vale per un HEAD successivo solo se il record la nomina e il controllo dei digest
passa; nessuna campagna si trasferisce per analogia.

A2. **Autorizzazione puntuale per questo commit documentale.** Il PO autorizza una volta il
commit `803ee403` come qualificato dalla campagna `f9053569` e dalla campagna indipendente
sull'HEAD esatto, perché fra i due commit cambia solo
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md`. Il dossier dichiara la campagna
`f9053569` diagnostica e cita la campagna indipendente sull'HEAD esatto con il suo esito.
`CANDIDATE-INTEGRATION-STATE-FREEZE` non cambia; per ogni unità successiva la questione
resta aperta. Effetto: sblocca questa unità senza regola generale; una seconda verifica può
ripetere VF-002 su un'altra differenza di soli documenti.

A3. **Nessun cambiamento: campagna solo sull'HEAD esatto, eseguita dopo il commit dell'evidenza.**
Il record si scrive prima della campagna, con il comando esatto e `--expected-head` dell'HEAD
che lo contiene; la campagna gira su quell'HEAD e il suo esito resta fuori dal repository,
citato per hash. La qualificazione è la campagna indipendente sull'HEAD esatto. Il record non
può contenere l'esito della campagna che lo segue. Effetto: nessuna modifica di regole, ma
l'esito della campagna dell'implementatore non entra nel record, e il modello di evidenza di
`DEPOSITI-REDATTI (2026-12-17)` resta incompleto.

## Quesito B — prova dal vivo dei dinieghi SPIRE

La matrice del contratto chiede, per la riga `spire`: «Zero, più agenti o dominio errato
impediscono la registrazione. Conservare il limite di attesa della variante». Oggi
`reports/tests/test_rem0075_register_control_plane.py` sostituisce `subprocess.run` e
`time.sleep`, e il dossier dichiara diagnostiche locali le prove di due agenti e dominio
diverso. Il verifier ha rifiutato il mock come prova live.

### Opzioni del quesito B

B1. **Procedura versionata su stack usa e getta.** Un nuovo modulo di test ammesso
nell'allowlist, per esempio `reports/tests/test_rem0075_spire_live_denials.py`, esegue la
procedura documentata di smontaggio, avvia uno stack SPIRE usa e getta con i nomi
`ocor-bootstrap-spire-server-1` e `ocor-bootstrap-spire-agent-1` e il dominio `ocor.test`,
configurato in una directory temporanea per ottenere i tre stati (zero agenti, due agenti
attestati, dominio errato), esegue `scripts/evidence_tools/register_control_plane.py` nei
profili `once` e `wait`, conserva i log grezzi come artefatti ammessi sotto
`reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/`, e riavvia lo stack condiviso alla
fine. Attesi: per ciascuno stato e profilo, uscita 1 nella fase `agent-list`, stdout vuoto,
numero di entry invariato. I limiti dello strumento restano (timeout 30 s e 15 s, attese 1,
2, 4, 8 s). Effetto: sei esecuzioni negative e due positive, ripetibili; costo alto e stack
condiviso fermo durante la prova.

B2. **Limite dichiarato e prova live differita alle campagne G6.** Il contratto e il record dichiarano
i dinieghi con più agenti e dominio errato `NOT_EXECUTED`; i test che sostituiscono il processo
restano diagnostici e non sono presentati come prova live. La prova si esegue nella campagna
di `OCOR-DEV-0062`, dove lo stack della CI si può estendere, con le stesse attese di B1. Effetto:
onesto e senza rischio sullo stack, ma il criterio della riga `spire` resta non eseguito
finché quella campagna non parte.

B3. **Estensione dello stack standard.** Un change set governato separato estende
`scripts/bootstrap_ci_environment.py` perché offra gli stati di fault injection; l'unità ne dipende.
Effetto: la prova diventa parte della procedura standard, ma tocca uno script fuori dal
perimetro dell'unità e ne allunga la dipendenza.

## Quesito C — che cosa un port può rifiutare in più della sorgente

Il contratto dice «lo stesso comportamento», ma la revisione preventiva ha chiesto rifiuti
che la sorgente non fa, e la seconda revisione li ha estesi a forme che esistono
nell'evidenza sigillata (probe di REM-0024 senza `results`; `requirement_id` nullo in
REM-0044 e REM-0045).

### Opzioni del quesito C

C1. **Regola di parità con tabella delle divergenze.** Un port rifiuta con l'errore tipizzato
solo dove la sorgente fallisce o il tipo è sbagliato; ogni forma che la sorgente accetta e
che esiste in evidenza sigillata conserva l'esito; ogni divergenza voluta sta in una tabella
del contratto con il suo test. Effetto: parità dimostrata per costruzione, con le divergenze
esplicite.

C2. **Rigore mantenuto con eccezioni nominate.** Il port resta più severo della sorgente su
tutte le forme non espressamente accettate da una tabella; ogni eccezione (null o assenza di
`requirement_id`, assenza di `results` nei profili non di riparazione) è nominata con un
test. Effetto: difese in più, ma la parità va dimostrata caso per caso.

C3. **Nessun cambiamento.** Restano i rifiuti attuali, che però respingono forme reali
dell'evidenza sigillata e fanno fallire i confronti differenziali. Effetto: non sostenibile
senza indebolire l'evidenza; resta come termine di confronto.

## Raccomandazione

A1, B1, C1. A1 elimina la causa di VF-002 con una regola generale già praticata da
`OCOR-DEV-REM-0073`, senza trasferire campagne per analogia. B1 è la sola opzione che
prova dal vivo ciò che il contratto chiede, e la procedura usa e getta non cambia nomi,
dominio o semantica dello strumento. C1 è la regola che il contratto già intende con «lo
stesso comportamento» e che avrebbe evitato i difetti della classe 1.

## Impatto

- A1: nuovo record JSON dell'unità e artefatti da ammettere nell'allowlist del piano; una campagna nuova sul commit di esecuzione dopo le riparazioni; nessuna campagna trasferita per analogia.
- B1: un nuovo modulo di test e artefatti da ammettere nell'allowlist; stack condiviso fermo durante la prova.
- B2: nessun file nuovo; criterio della riga `spire` non eseguito fino alla campagna di `OCOR-DEV-0062`.
- C1: correzione di `verify_mutants` e `remediation_bindings` già avviata, più una tabella delle divergenze nel contratto.
- Nessuna opzione cambia requisiti, soglie, gate o claim; nessun record sigillato si modifica.
