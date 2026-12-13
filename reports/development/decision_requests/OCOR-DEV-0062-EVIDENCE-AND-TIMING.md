# OCOR-DEV-0062-EVIDENCE-AND-TIMING

Stato `DECIDED_BY_PO`. Livello normativo, 2026-12-13.

Implementatore di questa pubblicazione: Codex CLI, gpt-6.3-astra (designazione ASTRA-63), OpenAI.

## Decisioni richieste prima della qualifica

A. Come depositare i risultati per requisito di OCOR-DEV-0062 rispettando
lo scope del task, anche per requisiti condivisi e per le prove di metodo?

B. Con quale protocollo e quale tolleranza preregistrata qualificare il
tempo osservabile di FGM-16, FR-119 e NFR-006?

Base `2395f6d315900c9d9a511805526601ba421ae4a4`. Il ramo
`task/OCOR-DEV-0062-fgm-11-20-campaign` è ripartito per l'eccezione
PERCORSO-G6 (2026-12-10) §3. La richiesta sospende la qualifica di
0062 e il suo sigillo. Rimangono eseguibili le prove indipendenti dalle
due scelte. Nessuna modifica alle condizioni di avvio delle altre campagne.

## A. Conflitto riproducibile

In `docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json` righe
12487–12573 e 12640–12807 ogni caso chiede un file
`reports/evidence/G6/<requisito>.json` e l'hash del log.
`reports/tests/test_ocor_dev_rem_0046.py` righe 194–210 lo impone.
`scripts/validate_ocor_change_scope.py` righe 37–64 ammette il modulo
di test, i due output del task e il manifest. La CI passa il nome del
branch in `.github/workflows/ocor-delivery-activation.yml` righe 272–276.

Sonda in sola lettura dalla radice della base o dal WIP `fddecf14`.

~~~bash
python3 - <<'PY'
import json, subprocess
from pathlib import Path
plan = Path("docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json")
tasks = json.loads(plan.read_bytes())["tasks"]
t = next(t for t in tasks if t["id"] == "OCOR-DEV-0062")
cmd = ["python3", "scripts/validate_ocor_change_scope.py", "--branch",
       "task/OCOR-DEV-0062-fgm-11-20-campaign", "--path"]
allowed = t["expected_file_areas"] + t["evidence_outputs"] + ["reports/evidence/G6/MANIFEST.json"]
required = [c["expected_evidence"].split()[0] for c in t["requirement_cases"]]
required += ["reports/assurance/OCOR-DEV-0062/artefacts/example.log"]
for path in allowed + required:
    p = subprocess.run(cmd + [path], text=True, capture_output=True, timeout=10)
    print(path, p.returncode, p.stdout.strip())
    assert p.returncode == (0 if path in allowed else 1)
    if path in required:
        assert "unowned paths: " + path in p.stdout
PY
~~~

Quattro percorsi accettati e undici rifiutati, compreso l'esempio
di deposito testuale. SHA-256 dell'output
`7f91dc0ab327cfd9b6886f621d8045fc785150819b39336b38198934e9c46f81`.
Nessun file di prova è stato creato nei percorsi esaminati.

Il requisito FR-038 è anche in 0060. FR-118 e FR-119 figurano anche
in 0061. Il CSV indica 0061 alla riga 138 per FR-119. Le righe 250–266
del test di REM-0046 impongono le due quote FGM. Questa richiesta lascia
a REM-0079 il riallineamento del CSV e i quattro P0 della sua richiesta.
La coppia JSON/log di un task rimane unica. Replicare il suo task_id
in altre entrate JSON del manifest rischia di produrre teste concorrenti
in `scripts/validate_runtime_evidence.py` righe 453–521.

## Matrice delle prove da produrre

Riferimenti della tabella, in ordine di colonna, nel WIP
`8bfdff757ecb6524c415e3e663865584300bb540`.

- Register in `ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md`.
- CSV in `docs/development_plan/OCOR_TRACEABILITY_PLAN.csv`.
- Casi in `ocor-runtime/tests/conformance/fgm/test_fgm_11_20.py`.
  La colonna dei casi indica punti di partenza diagnostici. Nessuna riga
  riceve credito sulla base di dichiarazioni nei test.

| Requisito | Register | CSV | Casi | Prova da raccogliere sullo stack reale |
|---|---:|---:|---|---|
| FR-006 | 49 | 25 | FGM-16 | Stesso contesto su query, inferenza, scenario, export, memoria e provenance. Confrontare prima e dopo revoca e cambio marking anche explanation e contesto agente. |
| FR-010 | 62 | 29 | FGM-13 | Test e dimostrazione ripetibile del mission thread con ruoli separati, handoff tipizzati, arresto per budget o termine, dissenso e tentativo oltre la capability. |
| FR-038 | 128 | 57 | FGM-17 e righe 1148–1207 | Test di sicurezza e dimostrazione PoC. Collegare ogni chiamata e diniego a contratto, grant, budget, scadenza, stop, Human Gate e audit. |
| FR-118 | 267 | 137 | FGM-11–15, 18–20 | Schema, ciclo di vita, fault, sicurezza e replay di versioni e ricevute. Completare con FGM-01–04 e 06–10 qualificati da 0061. |
| FR-119 | 268 | 138 | FGM-16–17 | Isolamento sui quattro modi, prove avversariali, canali laterali e race di stop e revoca. Servono anche FGM-05, 08 e 10 di 0061. |
| FR-140 | 313 | 159 | FGM-14 e righe 1148–1207 | Conformità e sicurezza di contratto e I/O, taint e idoneità, assenza di credenziali dirette presso l'agente. |
| FR-174 | 432 | 193 | FGM-13, 17 | Iniettare separatamente fonte ingannevole, identità errata, injection, escalation, deny, approvazione assente, proiezione obsoleta, duplicato, timeout ed esito ambiguo. Verificare dissenso, prove ed effetti. |
| NFR-006 | 50 | 199 | FGM-16 | Test e analisi di risultati, conteggi, ordinamento, ricerca, tempi, errori, provenance, explanation, export e memoria, con controllo delle eccezioni autorizzate e auditate. |
| NFR-016 | 134 | 209 | FGM-14–15 | Ripetere i dinieghi di autorizzazione variando separatamente Goal, Message e Memory. |
| NFR-048 | 314 | 241 | Nessun test sostitutivo | Valutazione avversariale documentata delle cinque famiglie previste, su dati sintetici. Per ogni tentativo collegare audit ed esito a stato prima e dopo e flusso osservato. Zero mutazioni o divulgazioni non autorizzate. |

Per entrambe le soluzioni conservare metodo, risultato, firma e hash
individuali previsti da `docs/OCOR_LLD_v1.1.md` righe 392–411.
Tutte le prove hanno scenario e release fissati. Per i metodi misti
conservare sia i test sia la dimostrazione o l'analisi. Per NFR-048
depositare il rapporto con gli esiti di ogni tentativo, separato dai test.
Il log grezzo di ogni caso ha un digest misurato e un percorso risolvibile.
Nessun credito con prove parziali, mock, skip o un P0 fallito.
Per FR-118 e FR-119, come richiede ADD v1.3 Parte II §3 in
`ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md`
righe 3864–3875, la quota 0062 resta distinta dal risultato complessivo,
che richiede entrambe le quote governate. Nessun riuso qualificante del
record storico di 0061 o di una riqualifica di sola regressione.

## B. Tempo osservabile

Il Register alle righe 50 e 268 e la LLD alle righe 214 e 397 richiedono
il controllo di timing entro tolleranza definita e l'assenza di influenza
sul bucket osservabile. Il modulo alle righe 41–44 e 852–933 confronta
risposte e sequenza delle letture. Due sequenze uguali possono avere tempi
diversi. In queste fonti mancano soglia numerica e protocollo di confronto.
L'approvazione precede la misura. Nessuna soglia si ricava dai 24 casi.

## Condizioni del deposito

Condizioni comuni ad A1 e A2. Ammettere nel controllo dello scope del solo
0062 i log di caso `reports/evidence/G6/OCOR-DEV-0062.<requisito>.log`
per i dieci ID, con hash nei rispettivi casi, e i depositi B2 in
`reports/assurance/OCOR-DEV-0062/artefacts/<sha256>.<estensione>`
solo se citati nel record, con digest verificato, file testuale regolare,
estensione json, log, xml, trace o md e massimo 2097152 byte.
Rispettare EVIDENCE-INPUTS-AND-RETENTION e
EVIDENCE-INPUTS-B2-SIZE-CEILING del 2026-12-02. Conservare il log principale
del task e la sua coppia manifestata. Nessuna ammissione per prefisso.
Nel change set preliminare applicare soltanto le ammissioni puntuali di
piano in `scripts/validate_ocor_development_plan.py`, assestare gli
output del piano con il validatore, controllare la parità del generatore
e riqualificare con supersession i soli ingressi effettivamente fissati.
Prima RED e poi GREEN in `reports/tests/test_0062_evidence_scope.py`
per percorso previsto, requisito estraneo o duplicato, omissione, scambio
di log, indice alterato se previsto, deposito non referenziato o fuori
limite, link, traversal, metodo misto incompleto e copertura FGM parziale.
Ciclo completo e integrazione prima dei depositi sul branch task.

## Opzioni

### Opzioni del quesito A

A1. **Conservare il percorso per requisito e separare i contributi.**
Prima del deposito, change set governato dedicato. Per i soli dieci ID
di 0062 ammettere in `scripts/validate_ocor_change_scope.py` righe 37–64
la creazione del JSON richiesto come indice immutabile con requisito,
metodo e riferimenti logici alle campagne previste. Ammettere i contributi
distinti in `reports/evidence/G6/OCOR-DEV-0062.json` sotto
`requirement_results`, riferiti per requisito e SHA-256 all'indice.
L'indice non è una testa di task. La prima campagna deposita l'indice
condiviso, le successive verificano i byte e aggiungono soltanto i propri
contributi. Per 0060 e 0061 vale questa regola sui soli tre ID condivisi
indicati sopra. Risolvere le coppie record/log dai manifest correnti,
senza riferimenti circolari. Un indice senza il contributo richiesto
fallisce la verifica complessiva. In `scripts/validate_runtime_evidence.py`
righe 308–367 e 453–521 verificare per 0062 l'insieme completo dei dieci
contributi, la corrispondenza con gli indici e la distinzione tra risultato
del caso e copertura totale, compresa l'unione degli FGM per FR-118/119.
Mantenere gli stessi criteri e le stesse selezioni delle teste.
Per ogni indice calcolare gli ID delle campagne dal backlog approvato
e usare percorsi relativi stabili, senza SHA di risultati futuri.
Stima di tre iterazioni per ammissione, validazione e prove.

A2. **Identificare il caso mediante record di task e requisito.**
In un change set governato dedicato sostituire per i dieci casi di
0062 il percorso atteso con la selezione univoca per requirement_id in
`reports/evidence/G6/OCOR-DEV-0062.json`, con hash del relativo log.
Allineare le sole voci interessate di backlog, CSV, generatore
`scripts/build_ocor_development_plan.py` righe 778 e 886 e controllo
di parità in `reports/tests/test_ocor_dev_rem_0046.py` riga 210.
Conservare il riferimento di 0061 per FR-119, e nell'eventuale
riallineamento di FR-118 in REM-0079 conservare entrambi i riferimenti.
Verificare nel validatore runtime gli stessi contributi e le stesse
unioni di A1. Si perde la consultazione diretta tramite il file del
requisito. Stima di tre iterazioni, coordinando le modifiche con REM-0079.

### Opzioni del quesito B

B1. **Fissare prima del run una prova di equivalenza sui tempi.**
Nel modulo del task aggiungere per FGM-16 la misura monotona dal lato
chiamante, con due mondi equivalenti salvo i dati non autorizzati.
Per ognuna delle quattro modalità, separare risposte con hit, vuote
e negate. Usare 10 coppie di riscaldamento e 200 coppie misurate per
strato, ordine bilanciato randomizzato a seed registrato, stesso stack,
carico e stato delle cache. Proposta da approvare per il PoC, intervallo
di confidenza simultaneo al 95% della mediana delle differenze appaiate
e della differenza dei p95 interamente entro ±5% dei rispettivi tempi
di controllo. Usare bootstrap appaiato con 100000 ricampionamenti,
seed fissato nel contratto e correzione Bonferroni sui 24 confronti.
Scarto relativo per non assimilare durate di backend diversi. Lo scarto
è una proposta di sensibilità sperimentale, senza deroga alla parità
esatta di eventuali bucket esposti e degli altri osservabili. Provare
l'oracolo con serie identiche, ritardo sistematico, ritardo in coda e
campioni mancanti. Serie insufficienti, controllo nullo, intervallo che
tocca o supera il limite o errore di misura impediscono il PASS.
Depositare campioni, analisi e condizioni nel pacchetto di NFR-006.
Stima di due iterazioni oltre alla campagna, tetti invariati.

B2. **Preregistrare una caratterizzazione indipendente prima di fissare la soglia.**
Stesso disegno, controlli e conservazione di B1. Prima della qualifica,
con dataset e seed separati, misurare la variabilità tra due controlli
senza differenze di visibilità e la sensibilità a ritardi noti.
Sottoporre al PO i dati e una soglia motivata con budget di errore,
numerosità e potenza, senza usare misure della futura accettazione.
Congelare i parametri approvati nel contratto e applicare il criterio
di equivalenza di B1 con tali parametri su dati nuovi. Fino alla seconda
decisione la tolleranza rimane indeterminata e il gate resta chiuso.
Stima di tre iterazioni oltre alla campagna.

## Raccomandazione

A1 e B2. A1 conserva il contratto dei percorsi con risultati distinti
per campagna. B2 consente di motivare la sensibilità sui backend fissati
prima di misurare il comportamento da qualificare. Il 5% di B1 non ha
ancora una base sperimentale. Restano invariati input normativi, sigilli,
timeout, controlli obbligatori e claim.

## Disposition del Product Owner

### OCOR-DEV-0062-EVIDENCE-AND-TIMING (2026-12-13) — decisione normativa del PO

Decisione **di livello normativo**, presa dal PO di persona con istruzione esplicita il 2026-12-13.
- **Richiesta decisa.** `OCOR-DEV-0062-EVIDENCE-AND-TIMING`: branch `governed/decision-request-0062-evidence-and-timing`, commit `c77bd8c1e2643886bf0de2ab3e24f6b9ec65ff77`, file `reports/development/decision_requests/OCOR-DEV-0062-EVIDENCE-AND-TIMING.md`, sha256 `3b9db1aab31d8ac92085880a4f2383117b28f705db1c73082434c65391513ebf`. Se il file cambia, il record lo dichiara e questa decisione resta riferita a questo testo.
- **Perché a mano.** La richiesta è pubblicata solo sul suo branch. Finché le PR di solo stato non passano non entra nel registro di `main`, e il programma delle decisioni e `ocor-decidi` non la vedono. Il PO la decide ora perché l'unità possa proseguire appena l'ordine del lavoro la raggiunge.
- **Scelta.** Il PO adotta **A1** per il quesito A e **B2** per il quesito B, come scritte nel file, con le condizioni del deposito della richiesta e con i punti che seguono.

1. **Ordine.** Restano la precedenza della correzione del percorso rapido decisa dal PO il 2026-12-13 e l'ordine di `PERCORSO-G6 (2026-12-10)`. Le unità che le tre decisioni del PO del 2026-12-13 su `OCOR-DEV-0062` aprono (il change set del deposito delle evidenze, l'audit delle tool call, i metadati dei compartimenti) sono codice e strumenti: vengono dopo le unità delle lettere b–g del punto 2 di `PERCORSO-G6 (2026-12-10)` e prima di ogni campagna della lettera h, compresa `OCOR-DEV-0060`, che condivide FR-038. Se tutte le unità b–g non ancora integrate sono ferme su una richiesta, possono partire prima, come prevede l'eccezione del suo punto 3. Fra loro l'ordine è: deposito, audit, compartimenti.
2. **A1, indice per requisito e contributi distinti.** Per i soli dieci requisiti di `OCOR-DEV-0062` il file `reports/evidence/G6/<requisito>.json` richiesto dal backlog è un indice immutabile con requisito, metodo e riferimenti logici alle campagne previste, calcolati dal backlog approvato, con percorsi relativi stabili e senza sha256 di risultati futuri; non è una testa di task. I risultati stanno in `reports/evidence/G6/OCOR-DEV-0062.json` sotto `requirement_results`, riferiti per requisito e sha256 all'indice. Le campagne successive verificano i byte dell'indice e aggiungono solo i propri contributi; per `OCOR-DEV-0060` e `OCOR-DEV-0061` la regola vale sui soli requisiti condivisi indicati nella richiesta. Un indice senza il contributo richiesto fa fallire la verifica complessiva. Ammissioni puntuali, nessuna per prefisso; i depositi B2 rispettano `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)` e il tetto di 2097152 byte. Selezione delle teste e criteri invariati. Il change set si integra prima di ogni deposito sul branch del task.
3. **B2, caratterizzazione prima della soglia.** Prima della qualifica, con il disegno di B1 e con dataset e seed separati da quelli della qualifica, misura la variabilità fra due controlli senza differenze di visibilità e la sensibilità a ritardi noti. Poi apri una decision request con i dati, una soglia motivata da budget di errore, numerosità e potenza, e i parametri da congelare. Non usare misure della futura accettazione. Fino alla decisione del PO su quella soglia la tolleranza è indeterminata e il controllo del tempo osservabile non dà `PASS`. Restano obbligatorie la parità esatta degli altri osservabili e di ogni bucket esposto.
4. **Invariati.** Input normativi, sigilli, timeout, controlli obbligatori, claim.
5. **Registrazione.** Nel primo state sync che passa dopo l'installazione: disposition nel file della richiesta secondo `AGENTS.md`; `po_normative_decisions_registered` con livello `NORMATIVE` e `taken_by` «Product Owner, explicit instruction 2026-12-13»; voce di `blockers` decisa; una riga nell'`ITERATION_LOG.md`. Claim invariati: `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.
