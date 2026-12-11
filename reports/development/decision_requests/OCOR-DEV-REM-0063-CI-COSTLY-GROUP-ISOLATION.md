# OCOR-DEV-REM-0063-CI-COSTLY-GROUP-ISOLATION

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI, modello non esposto dal runtime, OpenAI.

## Quesito

Quale partizione adottare sulla PR #722 per eseguire tutti i casi entro 2700 s per parte dopo il secondo timeout sistematico, preservando il sigillo storico, il supervisore fail-closed e i tredici check richiesti?

## Misure

L’HEAD di PR è `62f59a8e4d6b0f12769368a2eb681a3783ab4d4f`. I job hanno usato il merge GitHub `4521f6c6cc57cac384ffa9846aa5ab849eb13c57`, con i blob dell’HEAD e lo stesso albero `4f8e6b4c37870039687fe4c3846b224c7fb170fd`. Dieci check obbligatori sono verdi. `delivery-activation`, `rccad-methodology` e `validation-closure` sono falliti perché le parti 6 e 7 sono fallite in tutti e quattro i gruppi. Venti parti su 28 sono verdi. Il provisioning e lo smontaggio degli otto stack interessati sono riusciti.

Tutti e otto i `campaign_result.json` riportano `45-minute campaign limit reached`. I JUnit parziali hanno zero asserzioni fallite, zero errori e zero skip registrati. I casi mancanti impediscono l’unione esatta. Conteggi ricavati confrontando `junit_identity` di ogni caso selezionato con le identità del JUnit, senza attribuire esiti ai casi mancanti.

| Parte | Casi presenti / selezionati | Tempo JUnit (s) | Job | SHA-256 del log |
| --- | ---: | ---: | --- | --- |
| conditional-infrastructure-0049 part 6/7 | 2037 / 3385 | 2701.718 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191007/job/149810576934) | `51a2f0c80f5e55a45ca301c84b617229a82da3dae62b9aa1e8b54572cc4a374c` |
| conditional-infrastructure-0049 part 7/7 | 4252 / 4418 | 2700.200 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191007/job/149810577188) | `cb810a1683fe37866fff81a2a130e94573f345677431d1af32b5d1e0ff5eab9e` |
| delivery-activation part 6/7 | 2005 / 3385 | 2703.714 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191120/job/149810632943) | `0ecd6d9ceffde1984fcaf8b5b41272f9b02f036b74948540815f9c8f5c6466b0` |
| delivery-activation part 7/7 | 4357 / 4418 | 2702.588 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191120/job/149810633147) | `f5655cca709321b2fd5974131391fd2710224695b2e93f79ddb6d073139baa52` |
| rccad-methodology part 6/7 | 2608 / 3385 | 2702.436 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191030/job/149810636173) | `4bdb48470f7a8aabc34b770764bc007beb1f77276e738a71d52022cee1f31d10` |
| rccad-methodology part 7/7 | 3066 / 4418 | 2700.399 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191030/job/149810636237) | `4a34d09fe698d45bf2b068b05a4de2fc94003e217b76a23e2307eb0d31d6254a` |
| validation-closure part 6/7 | 1969 / 3385 | 2704.866 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191007/job/149810577302) | `3b8effd21f2ae78ca65f31606b45cac7c1a428d531275eb47f9a86d6900ba667` |
| validation-closure part 7/7 | 4282 / 4418 | 2703.845 | [job](https://github.com/nepryoon/ocor/actions/runs/48734191007/job/149810577343) | `7ea674e77f8b40e71932a8a8b64459c29bbf181823f0c69e56141f675d296516` |

In ciascun gruppo la parte 6 contiene le due unità indivisibili `test_ocor_dev_rem_0063_part_4.py` e `test_ocor_dev_rem_0063_part_7.py`, la parte 7 le unità dei moduli `part_5.py` e `part_8.py`. Ogni unità contiene 1.152 casi del prodotto costoso. Ciascuna delle due parti pesa 1.161,5 s secondo i pesi vigenti, che assegnano 0,1 s a ciascuno di quei casi. Le mediane osservate nei JUnit parziali per i moduli che risultano eseguiti vanno da 0,602 s a 1,057 s per caso. L’assegnazione ricompone quindi due gruppi costosi proprio dove il peso nominale li tratta come leggeri. La firma si ripete in quattro workflow sullo stesso albero, senza prova di un guasto esterno ripetibile.

## Prova di partizione in sola lettura

Raccolta riprodotta sull’HEAD con Python 3.12.11, `PYTHONPATH` dalla radice di runtime e della repository come nel supervisore, `python -m pytest --collect-only -q -p no:cacheprovider tests/` dalla radice di `ocor-runtime`. `collection_digest` restituisce `069cd0951e594217766383e7900bb4ec26a83a462eac2f64223f4f9d8819b24b` per 60.189 casi, uguale alle otto parti CI. Applicazione di `partition(nodeids, N)` di `scripts/run_qualifying_campaign.py:533` agli stessi node ID, senza modifiche al supervisore. Unione e cardinalità esatte per ciascun N.

| Parti | Massimo di casi delle quattro unità in una parte | Massimo peso delle parti con più unità (s) |
| ---: | ---: | ---: |
| 7 | 2304 | 1161.5 |
| 8 | 3456 | 929.2 |
| 9 | 2304 | 744.9 |
| 10 | 2304 | 620.8 |
| 11 | 1152 | 532.1 |

La simulazione a sette riproduce il digest CI `f6bd51ba4e24d35b0475288ecbd35a8e6041cb04cfa697ed270b916b08d3ab30`. A undici il digest è `6072916d115c07c0744ec9baa82bc0b0a072a0f6a36322415a802285de1cfc85`; le quattro unità hanno ciascuna la propria parte tra 8 e 11. Helm resta nella parte 1 e i due moduli da 18.000 casi restano unità singole. Undici è il primo valore che separa i quattro gruppi su questa collezione. La simulazione dimostra l’assegnazione e l’unione, mentre i tempi del nuovo assetto si misurano sulla nuova CI.

## Opzioni

1. **Separare le quattro unità con undici parti.** Autorizzare sulla PR #722, dal commit `62f59a8e4d6b0f12769368a2eb681a3783ab4d4f`, il solo passaggio esatto da sette a undici nei quattro calcoli in `.github/workflows/ocor-rccad.yml` righe 56–62, 171 e 378, `.github/workflows/ocor-delivery-activation.yml` righe 56–62, 173 e 366 e `.github/workflows/ocor-validation-closure.yml` righe 59–65, 174, 365, 504–510, 626 e 707. In `reports/tests/test_kind_teardown_observation.py` righe 1656–1822 e `reports/tests/test_fuseki_archive_acquisition.py` righe 181 e 244–249, aggiornare i soli oracoli esatti e i dati di mutazione associati all’ampiezza autorizzata. In `ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py` aggiungere la prova RED/GREEN sull’intera raccolta che rifiuta l’accoppiamento di due di questi quattro moduli e impone al massimo 1.152 casi di questi moduli per parte. Conservare il test precedente. La nuova regola del minimo N aggiunge questo vincolo di isolamento ai vincoli del punto 4 di `REM-0063-AMMISSIONE-PARTI (2026-12-10)`. Prima del codice, riverificare i pin correnti sul risultato del merge con `origin/main`, e fermare la modifica se emerge una riqualifica non autorizzata. Criteri: stesso hash di collezione e stesse asserzioni, niente rimozioni o spostamenti di casi, 11 shard per ciascun gruppo, fail-closed su numero errato, riga di workflow in più, parte mancante, doppia o matrice alterata. Esempio positivo: la parte con `part_4.py` esegue i suoi 1.152 casi una sola volta e l’aggregatore li trova nell’unione esatta. Esempio negativo: due moduli costosi nello stesso shard o un file JUnit incompleto fanno fallire i rispettivi controlli. Blob del supervisore `41078d6862a56b02dfcefcddadec75f167f273d7`, soglie, tetti, immagini, runner e check richiesti invariati. Nuovo gate locale, revisione preventiva sul delta, una sola nuova CI sull’HEAD esatto, poi verifica. Nessun rerun del candidato fallito. Stima: due iterazioni fino alla richiesta di verifica, più l’integrazione dopo verdetto.
2. **Riservare una parte ad ogni modulo costoso.** Estendere esplicitamente il perimetro di `REM-0063-AMMISSIONE-PARTI (2026-12-10)` al solo calcolo di assegnazione in `scripts/run_qualifying_campaign.py:533` e ai suoi guard, per riservare una parte indipendente a ciascuno dei quattro moduli e lasciare la partizione attuale per gli altri casi, con Helm in una parte propria. Ricavare N dalla raccolta più le parti riservate, senza cambiare selezione, peso nominale, timer o gate. I tre workflow e i loro oracoli cambiano solamente nei conteggi coerenti con quel N. Il test RED prima del codice dimostra l’accoppiamento attuale. I nuovi test di proprietà provano unione esatta, ordine invariato dentro ogni unità, rifiuto di una parte mista riservata e indipendenza dai casi aggiunti nei moduli ordinari. Esempio positivo: una nuova fixture ordinaria non occupa la parte riservata. Esempio negativo: una parte riservata che omette un caso fallisce all’aggregazione. Inventario dei pin prima del codice, gestione esplicita di eventuali riqualifiche, revisione del delta, nuova CI e verifica. Stima: quattro iterazioni fino alla richiesta di verifica, più integrazione. Risolve la concentrazione anche se muta il carico dei moduli ordinari, con una modifica al supervisore condiviso e una superficie di riqualifica maggiore.

## Raccomandazione

Opzione 1. L’assegnazione misurata separa tutti e quattro i gruppi e verifica meccanicamente il vincolo che è mancato al candidato. Mantiene il supervisore e gli input di runtime. L’opzione 2 dà una riserva permanente a questi moduli, ma richiede di cambiare l’assegnazione condivisa e riqualificare i suoi consumer. La CI precedente resta fallita in entrambi i casi.

## Impatto

La PR #722 resta aperta su `62f59a8e4d6b0f12769368a2eb681a3783ab4d4f`. L’integrazione di `OCOR-DEV-REM-0063` è bloccata dalla decisione su questa modifica. Il suo sigillo precedente rimane storico. Segue l’ordine già stabilito per `OCOR-DEV-REM-0070`. Nessun nuovo DEC. `E1=0`, `E2=0`, `Verified=0`, runtime `NOT_ESTABLISHED`, PoC e Production `NO-GO`.

## Disposition del 2026-12-11

Il PO adotta l’opzione 1 di questa richiesta al commit `10687223f110a737e8f0dc241fd421ef07d72f5b`, SHA-256 `6e9e4c9ebc3e825142a44bc3bf560e7cae0f6c73bd1204cce44e0ab57167e01d`. Decisa per conto del PO, modello `claude-opus-5-5`, effort `max`. Il candidato adotta undici parti nei quattro gruppi ed è soggetto alla sequenza di controllo, revisione preventiva, nuova CI e verifica prevista dall’opzione 1. I run precedenti restano diagnostici.
