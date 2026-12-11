# OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex CLI (OpenAI), modello ed effort non esposti dal runtime.

## Contesto

La PR #722 è integrata a `2891ebb85308176693986e6c391bc816a0b1d6d8`, con tutti i 13 check obbligatori verdi sul commit di sigillo `9e6a124a58d0a43af3470e120d8c3e205411c8f4`. I 44 job delle parti sono verdi. Il sigillo storico di REM-0063 e il nuovo record di sola regressione di 0031 sono verificati sull’albero integrato.

Il percorso rapido di `CI-STATO-RAPIDA (2026-11-14)`, punto 3, esegue anche `reports/tests/test_evidence_manifest_regression_class.py:737–766`. Lo state sync locale `dca2f1dea57a7654ddbd7e9e2a1ae24908a1bbc4` ha restituito 3 fail, 2.239 pass e zero skip (3 deselezioni del percorso rapido, 3.613 subtest pass). I tre fallimenti si riproducono nel test isolato su `main` anche senza i file dello state sync. Il percorso rapido resta bloccante.

## Prova e causa

Comando sul venv fissato da un worktree pulito di ciascuna revisione: `ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider reports/tests/test_evidence_manifest_regression_class.py::test_repository_walk_reaches_the_latest_non_regression_record`. Sulla base `e053f29496b564debfbffd67c18f2c398da6310d`: `4 passed`, uscita 0, SHA-256 del log `2207aede3effc76057a2a3e57150b95838d002e9383df950aadd0fec45f590e8`. Su `2891ebb8`: `3 failed, 1 passed`, uscita 1, SHA-256 `53326491bd72eb1052a555631ba770549026cbf16c2adc54b8139e3518e9e0f2`. Il run rapido completo ha SHA-256 `c25c7e5fcbee8fe98003d665b81308bc7a72f1f31c61cf29602cc56e7acdf4fd`. I riproduttori isolati eseguono il test esistente senza cambiarne le asserzioni.

- `ocor-runtime/tools/evidence_manifest.py:334–369` prende indipendentemente la prima voce JSON e la prima voce raw del task. In `reports/evidence/G0/MANIFEST.json:4`, `reports/evidence/G5/MANIFEST.json:4` e `reports/evidence/G2/MANIFEST.json:4` sono ora in testa gli orfani `requalified-rem0063-cycle12d-orphan` di `OCOR-DEV-0005`, `OCOR-DEV-0050` e `OCOR-DEV-0082`. Il validatore storico li rifiuta con `regression requalification record binds a case to a requirement` in `ocor-runtime/tools/evidence_manifest.py:258`, prima di `supersedes`. L’asserzione alla riga 763 trova `visited=[]`. SHA-256 della misura `4cfe29d4a877d00eefb5387b69b32a71467852f392ae7ec6d965c641c662987f`.
- `scripts/validate_current_evidence_head.py --root .` e `scripts/validate_evidence_input_drift.py --root .` passano su `2891ebb8` e selezionano per tutti e tre il record `requalified-evidence-inputs-a1-c3d0bd1f7deb`. Il gate di deriva controlla 75 task e 730 ingressi. I record orfani appartengono alla storia del sigillo e la scelta dei due gate già li esclude. Il consumo della storia nel validatore dei manifest deve conservare i controlli di `NCP-U06-0004-REGRESSION-MANIFEST-VALIDATION (2026-11-04)`, opzione 1.
- In copie temporanee dei tre manifest, mantenendo la struttura `reports/evidence/<gate>/`, la sola promozione in prima posizione della coppia JSON/raw della testa scelta fa percorrere 31, 30 e 31 collegamenti. Il controllo finale conserva l’errore atteso `executed command/result cardinality mismatch` rispettivamente su `OCOR-DEV-0005.requalified-rem0039.json`, `OCOR-DEV-0050.requalified-rem0037.json` e `OCOR-DEV-0082.requalified-rem0039.json`. SHA-256 del diagnostico `4cab2a7155923a2d1b95016b7ba0003ecb238964f2b81410642667b35e5c852a`.

## Quesito

Come ripristinare il gate delle PR di solo stato dopo l’integrazione di REM-0063, facendo partire il controllo probatorio dalla testa autorizzata per ciascun task e conservando il rifiuto previsto per i record qualificanti storici?

## Opzioni

1. **Usare la testa canonica nel validatore storico dei manifest.** Autorizzare un change set governato dedicato dal `main` integrato prima dello state sync di REM-0063, senza attendere quell’aggiornamento. Per i manifest del repository, `ocor-runtime/tools/evidence_manifest.py` riceve la testa, il percorso e la coppia raw dalla decisione del selettore di `scripts/validate_current_evidence_head.py`, usando gli stessi dati acquisiti una volta. Rifiuta con `ManifestError` un risultato assente, ambiguo o riferito a un’altra coppia/task. Sui manifest di fixture fuori dal repository conserva ed esercita il contratto di file locale. Mantiene i controlli sui digest, sull’identità e su ogni collegamento di supersession fino al primo record non di regressione, e mantiene tutti i controlli qualificanti finali. Lo scope ammette il validatore storico, il minimo port necessario nel selettore se la sua interfaccia attuale non espone tutti i campi, e `reports/tests/test_evidence_manifest_regression_class.py` per aggiunta di prove, oltre ai percorsi di evidenza ordinari. Nessun byte nei manifest o nei record sigillati cambia. RED prima del codice sui tre casi e su un manifest con permutazione, rifiuto della testa ambigua/assente, raw mancante/non corrispondente e predecessore alterato. GREEN: permutazioni con stessa testa e stesso esito e tutti i controlli esistenti invariati. Ciclo RCCAD completo, verifica indipendente e CI obbligatoria. Riqualifiche sui file effettivamente fissati, dopo inventario. Quando il fix è integrato, rieseguire lo state sync rapido di REM-0063 e poi registrare la richiesta sui pesi già prevista. Stima: tre iterazioni per il fix oltre alla ripresa dello state sync. La stessa scelta vale anche quando i produttori accodano nuove voci prima di quelle precedenti.
2. **Riallineare l’ordine dei tre manifest e controllarne la corrispondenza.** Autorizzare esplicitamente, come change set separato, l’eccezione limitata al riordino di `reports/evidence/G0/MANIFEST.json`, `reports/evidence/G5/MANIFEST.json` e `reports/evidence/G2/MANIFEST.json`: la coppia della testa già scelta da entrambi i gate precede le altre voci dello stesso task. Multinsieme delle voci, hash, campi di ledger e byte di ogni record restano identici. Aggiungere nel test dei manifest un controllo fail-closed che confronti la prima coppia con la testa validata per ogni task elencato con più teste storiche coinvolto da questa riparazione. RED sul manifest attuale, GREEN sul solo riordino, negativo con prima coppia errata e prova dell’identità di tutte le voci. Riqualifiche dopo inventario e ciclo RCCAD completo. Si riprende lo state sync solo dopo il merge. Stima: due iterazioni oltre alla ripresa dello state sync. La sonda descritta nei fatti dimostra il comportamento sui tre manifest correnti, mentre i futuri produttori devono mantenere la convenzione d’ordine e il consumer storico continua a dipenderne.

## Contratto di accettazione

| Ingresso | Esito dell’opzione 1 | Esito dell’opzione 2 |
|---|---|---|
| Testa corrente e raw integri | Percorso fino all’antenato qualificante | Stesso esito con coppia canonica in prima posizione |
| Voce storica davanti alla testa | Si usa la testa validata | Il controllo di ordine rifiuta la prima coppia |
| Raw o predecessore assente, alterato, ambiguo | Rifiuto tipizzato | Rifiuto, mantenendo i controlli dei gate correnti |
| Record qualificante storico con cardinalità non valida | Errore di cardinalità originario | Stesso errore, dopo il percorso della catena |

Esempio positivo: la testa A1 di 0005 e il suo raw entrano nel validatore, che visita 31 collegamenti e consegna al controllo qualificante il record `requalified-rem0039`, con l’errore storico previsto. Esempio negativo: una coppia raw che non appartiene alla testa non può ottenere PASS. Oracolo: testa validata su snapshot e percorrenza esplicita per identità fino al primo record non di regressione, con lo stesso esito atteso del test storico.

## Raccomandazione

Opzione 1. Usa l’identità della testa già validata alla fonte e rimuove la dipendenza dalla posizione senza riscrivere manifest e storia. L’opzione 2 richiede ai produttori successivi di mantenere l’ordine nel manifest.

## Impatto

Bloccato lo state sync di integrazione di REM-0063 e ogni altra PR di solo stato che eserciti lo stesso gate. La PR #722 e i suoi sigilli restano integrati. Non si autorizzano riscritture di record sigillati, modifiche a `inputs/`, deselezioni dei casi, soglie più permissive, nuovi `DEC-*` o promozioni dei claim. L’apertura di `CI-CAMPAIGN-MEASURED-WEIGHTS` resta subordinata alla presenza del merge di REM-0063 nello stato di `origin/main`, come richiede la decisione del 2026-12-11.

## Disposition del Product Owner

`OCOR-DEV-REM-0063-STATE-SYNC-MANIFEST-SELECTION (2026-12-11)`, opzione 1. Decisione normativa del PO presa di persona.

L'interfaccia interna usa la decisione pura di REM-0068 e l'acquisizione unica. Il consumatore dei manifest del repository la adotta. Le fixture locali conservano il contratto di file. La riqualifica di 0004 segue la decisione distinta sul deposito.
