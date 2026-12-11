# OCOR-DEV-REM-0067-HELM-OPENBAO-MOUNT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI, modello non esposto dal runtime, OpenAI.

## Quesito

Quale change set deve rendere concorrente e fail-closed l’inizializzazione di OpenBao Transit dei backup Helm, così da poter riprendere la qualifica di `OCOR-DEV-REM-0067`?

## Misure

La campagna a quattro corsie di `OCOR-DEV-REM-0067` sul commit `264fbdef302dfbbba0919f43ca84ae259b26fe09`, identificativo `264fbdef302d-1796977350`, è terminata con uscita 1 in 549,156 s. I quattro bootstrap sono passati con gli undici controlli tipizzati `READY` per corsia. Nella corsia 1 il caso `ocor-runtime/tests/tasks/test_ocor_dev_0049.py::test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness` fallisce alle righe 3354–3361. Il job schedulato non raggiunge `succeeded == 1`: termina con `BackoffLimitExceeded` dopo che `init-keys` riceve `OSError: openbao POST sys -> 400`. Il job manuale era stato avviato tre secondi prima del tick. Il risultato di campagna ha SHA-256 `6add75623f8de9fa03b990bf22183d5ae6e99a8bc12937b0e3985c4222347f22`; il log pytest della corsia 1 ha SHA-256 `576bae3afb20aabc65a4f23e446867a2f4d9460a6a0296842c5b2e669b8defdd`. Il JUnit di quella corsia registra un fallimento. I JUnit delle altre corsie sono parziali e l’unione non è qualificante. Lo smontaggio ha restituito zero residui. Le due etichette Fuseki della workstation conservano entrambe l’ID di partenza.

`deploy/helm/ocor-poc/templates/backup-cronjob.yaml:54` esegue `init-keys` in ogni job prima del sigillo. Lo script proviene dalla configurazione Compose tramite `deploy/helm/ocor-poc/templates/configmap.yaml:13`. `deploy/helm/ocor-poc/compose.profiles.yaml:895–900` legge `sys/mounts`, tenta di creare il mount se assente e poi chiede le due chiavi. Le righe 889–892 conservano lo status HTTP e scartano il corpo della risposta. I file del deploy e il test 0049 hanno gli stessi blob su `origin/main` e sul candidato.

Una sonda in un container isolato senza rete ha riprodotto l’interleaving con OpenBao fissato a `sha256:11fd73a2102cda9c55d5d881a8c3210303146a7ec1e8ac76f526e175c6d24641`. Due `bao secrets list -format=json` leggono il mount assente prima di ogni scrittura. La prima `bao secrets enable -path=<mount> transit` esce 0. La seconda esce 2 con HTTP 400 e `path is already in use`. Una nuova lettura mostra il mount di tipo `transit`. Container e volumi: zero residui; SHA-256 dell’esito `a71b1a699cbc7c5443ca154c315a6d86af575eccfd7752f52b514c2eb07e0a68`. È una riproduzione deterministica della stessa firma HTTP con il backend fissato. Il corpo scartato dal job della campagna impedisce di attribuire con certezza quel singolo 400 allo stesso interleaving.

Il caso esercita davvero la sovrapposizione fra job manuale e schedulato imposta dal test 0049. Il Register v1.1 (`ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md:355`, `NFR-065`) fissa RPO ≤ 15 minuti e RTO ≤ 4 ore. `FUSEKI-ETICHETTA-CI (2026-11-21)`, punto 3, limita le modifiche di `OCOR-DEV-REM-0067` ai due script di bootstrap CI e verifica tipizzata. `QUALIFICATION-CAMPAIGN-INFRA-RERUN (2026-10-12)`, punto 2, esclude dal semplice rerun un run con un’asserzione fallita. Il controllo distinto su questo HEAD è `NOT_EXECUTED`.

## Opzioni

1. **Rendere convergente l’inizializzazione di Transit in una remediation separata.** Autorizzare un change set governato sul deploy di 0049, con il prossimo identificativo libero verificato, prima della ripresa di REM-0067. Perimetro di produzione: `Transit.call` e `Transit.ensure_keys` in `deploy/helm/ocor-poc/compose.profiles.yaml`, mantenendo il relativo uso da Helm e Compose. Perimetro di prova: un modulo nuovo in `reports/tests/` e i record ordinari. Sul 400 della creazione, rileggere il mount esatto e procedere soltanto se confermato `transit`. Anche i percorsi a mount già presente e di creazione concorrente delle chiavi richiedono la conferma del tipo esatto e dei metadati attesi per entrambe le chiavi. Un errore di accesso, lettura, tipo o assenza resta bloccante prima del sigillo. Il caso Helm esistente non cambia. RED deterministico con due inizializzatori e letture iniziali controllate sul backend fissato, GREEN per entrambi, negativi per mount errato o assente, chiave incompatibile e OpenBao indisponibile. Esempio positivo: il job manuale crea il mount, il job schedulato ne conferma il tipo dopo il 400 e ambedue sigillano esiti distinti. Esempio negativo: OpenBao restituisce 400 e la rilettura mostra un mount non Transit; il job si ferma prima del sigillo. Poi suite 0049, suite completa, riqualifica con supersession di 0049 e degli altri task che fissano i file toccati, verifica indipendente e integrazione. Riallineare REM-0067 a `main`, rimisurare gli ingressi e rifare la qualifica sull’HEAD risultante. Stima: tre iterazioni per la remediation più la ripresa della qualifica Fuseki.
2. **Provisioning dedicato, backup come soli consumatori di chiavi.** Autorizzare una remediation separata che sposti l’inizializzazione di mount e chiavi nel provisioning OpenBao del profilo PoC prima di ammettere i job di backup. Il change set tocca `deploy/helm/ocor-poc/compose.profiles.yaml`, i template Helm di provisioning e `deploy/helm/ocor-poc/templates/backup-cronjob.yaml`. Aggiunge un controllo di precondizione tipizzato nel consumatore e mantiene il transito di Compose con la medesima autorità. Il provisioner verifica durevolmente i tipi e converge anche al riavvio e in caso di due bootstrap concorrenti. Ad ogni uso il backup verifica la presenza del mount e delle due chiavi con i tipi ammessi. Esempio positivo: entrambi i job sigillano i loro recovery point alla sovrapposizione usando le chiavi già attive. Esempio negativo: con chiavi assenti o di tipo errato, il job fallisce senza creare chiavi o scrivere nel vault. RED/GREEN reali per bootstrap concorrenti, precondizioni positive e negative, copia e ripristino con il test Helm invariato. Stesse riqualifiche e ordine d’integrazione dell’opzione 1. Stima: cinque iterazioni più la ripresa di REM-0067. Se per separare i privilegi occorre cambiare il modello di autorità approvato, fissarlo prima del codice con la relativa decisione normativa.

## Raccomandazione

Opzione 1. Rende sicuro l’interleaving nel punto di scrittura per entrambi i consumatori e convalida i metadati di custodia anche dopo una creazione concorrente. L’opzione 2 separa anche il ciclo di vita delle chiavi da quello dei job e richiede un contratto di provisioning comune ai due profili. Entrambe conservano la prova di sovrapposizione e i vincoli di recovery.

## Impatto

Blocca la campagna qualificante e la verifica di `OCOR-DEV-REM-0067`. Non blocca `OCOR-DEV-REM-0063`. La campagna fallita è diagnostica, senza trasferimento di conteggi. I test, i record sigillati, gli ingressi e le etichette Fuseki della workstation non si modificano per questa decisione. Nessun nuovo DEC. `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Disposition del 2026-12-11

Adottata l'opzione 1 di `OCOR-DEV-REM-0067-HELM-OPENBAO-MOUNT (2026-12-11)`,
decisa per conto del PO, modello `claude-opus-5-5`, effort `max`.
La remediation separata è `OCOR-DEV-REM-0071`. La qualifica di REM-0067
riprende dopo l'integrazione di REM-0071. Il run Helm interrotto rimane diagnostico.
