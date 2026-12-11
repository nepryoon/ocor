# OCOR-DEV-REM-0063-0031-EVIDENCE-DEPOSIT

Status: `DECIDED_BY_PO`.

Implementatore di questa pubblicazione: Codex (OpenAI), modello ed effort non esposti alla sessione.

## Contesto

`OCOR-DEV-REM-0063-0031-INPUT-DRIFT (2026-12-11)`, opzione 1, autorizza come nuovi soltanto `reports/evidence/G3/OCOR-DEV-0031.requalified-rem0063-partition-alignment.{json,log,trace,xml}` e chiede una decisione sul perimetro se il formato impone un percorso diverso. `EVIDENCE-INPUTS-AND-RETENTION (2026-12-02)`, B2, e `EVIDENCE-INPUTS-B2-SIZE-CEILING (2026-12-02)`, opzione 1, fissano per i nuovi artefatti testuali il percorso `reports/assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/<sha256>.<estensione>` e il tetto di 2.097.152 byte.

Il manifest G3 deve ammettere i propri membri nella sua directory. `scripts/validate_current_evidence_head.py:1103-1122` rifiuta con `MANIFEST_MISSING` un membro presente in un'altra directory. `scripts/validate_runtime_evidence.py:459-486` cerca il log con lo stesso nome base del JSON e suffisso `.log` nell'inventario dei risultati. Il solo log nell'archivio B2 non è sufficiente per entrambi i lettori. La sonda di sola lettura ha chiamato `check_manifest_missing` su due istanze di `Manifest` con un `ManifestEntry` RAW ciascuna e il rispettivo percorso nell'insieme dei file presenti. Il log fratello in G3 dà zero finding. La voce `../../assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/<sha256>.log` dà `MANIFEST_MISSING`. SHA-256 dello stdout `08d422dd16d124286752939e2274ab4477ab89d823ed4879c1528a39ebc8a30c`.

Il merge locale `b11b5ad919bc9432ac9d50808867c0097338655f` conserva il modulo di test di 0031 con blob `1c066ec98cc1202390d96764a61e5fbe9cffd379`, identico a `origin/main` `b613181929752d16d70f34ba64be751d431b94c8`. Sullo stack pinned isolato cinque casi raccolti e cinque passati, zero fallimenti, errori o skip, teardown senza residui. I 104 ingressi misurati comprendono `ocor-runtime/src/ocor_runtime/c1/codegen.py` con SHA-256 `d5036fc3072e4761db98b5a8fed1b5b6a7da1b0e5d0f4bca4e11e4adb2d34e99`. Il log, la traccia A1 ridotta e JUnit misurano rispettivamente 3.689, 11.084 e 1.101 byte, tutti sotto il tetto. Le prove sono conservate per il deposito. Nessun record nuovo o sigillato è stato scritto. La PR #722 resta a `ff8561a962b7f24c68d220981b9590e438fd9131`.

## Quesito

Quale collocazione autorizzare per log, traccia A1 e JUnit della sola riqualifica 0031, affinché siano conservati e leggibili dai gate sul candidato della PR #722?

## Opzioni

1. **Archivio per digest e copia del solo log per il manifest.** Estendere il perimetro di `OCOR-DEV-REM-0063-0031-INPUT-DRIFT (2026-12-11)`, opzione 1, sostituendo i percorsi G3 di traccia e JUnit con le rispettive voci `<sha256>.trace` e `<sha256>.xml` sotto `reports/assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/` e aggiungendovi `<sha256>.log`. Il JSON e il log fratello restano nei percorsi G3 già autorizzati. Il manifest aggiunge soltanto JSON e log fratello. Quest'ultimo è una copia byte per byte del log B2 e il record ne verifica l'identità di SHA-256. Il record cita inoltre il percorso e il digest di ogni artefatto nell'archivio. Nel validatore del piano si ammettono solo quei percorsi esatti, rimuovendo le due voci ancora inutilizzate per traccia e JUnit in G3, con assestamento dei due file del piano. Le prove di accettazione sono identità dei due log, tetto B2, JUnit con unione esatta, tracciamento A1, validazione non-skipped di G3, controllo del commit d'esecuzione, teste correnti e drift verdi. Si usa il run già eseguito se i suoi ingressi sono identici sull'albero da pubblicare. Una deriva nuova segue la fermata già in vigore. Stima: un passaggio di deposito e gate prima della revisione.
2. **Eccezione di percorso limitata alla riqualifica 0031.** Superare espressamente la regola del percorso di B2 e di `EVIDENCE-INPUTS-B2-SIZE-CEILING (2026-12-02)`, opzione 1, soltanto per questi tre artefatti. Usare i quattro percorsi G3 della decisione già adottata, con log fratello nel manifest, riferimenti e SHA-256 di traccia e JUnit nel JSON, e tetto B2 invariato. Si verificano con gli stessi gate della prima opzione, con l'identità dei digest dichiarati al posto del confronto delle due copie del log. La prova è durevole e il manifest resta leggibile. L'archivio per digest non contiene la quaterna di 0031. Stima: un passaggio di deposito e gate prima della revisione.

## Raccomandazione

Opzione 1. Mantiene l'archivio canonico B2 e rende esplicito il solo duplicato necessario al consumatore del manifest. La seconda opzione richiede un'eccezione di collocazione per tutti e tre gli artefatti.

## Impatto

Esempio positivo. Il JSON di 0031 punta alla traccia e a JUnit conservati con SHA-256. Il manifest ammette il log G3, il suo digest coincide con quello della copia B2, entrambi i gate scelgono la nuova testa e la deriva è zero. Esempio negativo. Un log G3 assente o diverso dall'archivio impedisce la pubblicazione, anche se i cinque casi sono passati. Restano fermi pubblicazione della PR #722 e avvio di REM-0070. Nessun nuovo requisito qualificato, nessun cambio a gate, test, record sigillati, `inputs/` o claim.

## Disposition del PO del 2026-12-11

`OCOR-DEV-REM-0063-0031-EVIDENCE-DEPOSIT (2026-12-11)`, opzione 1. Decisa per conto del PO, modello `claude-opus-5-5`, effort `max`. Il riferimento è il testo al commit `b8c20d904ec008a9655a1e43d7eac183600b158d`, SHA-256 `4feefc1f8d35e4e70c12bdd65f8b1d17423c4a60226da050523b5a8092085230`.

La decisione autorizza il deposito del log, della traccia A1 e di JUnit per digest e la copia byte per byte del solo log richiesto dal manifest G3. Il record e il log fratello sono i soli membri aggiunti a G3.
