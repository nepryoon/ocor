# OCOR-DEV-REM-0074-CYCLE3-NO-GO

Status: `DECIDED_BY_PO`. Livello normativo.

Implementatore di questa pubblicazione: Codex (OpenAI, designazione gpt-6.3-astra secondo ASTRA-63).

## Quesito

Come recuperare la verifica di merito del ciclo 3 di REM-0074 dopo
un diniego per indipendenza, senza attribuire credito alla verifica
mancante e senza autorizzare una quarta riparazione?

## Escalation e riscontri

Il verdetto `OCOR-DEV-REM-0074-a378918827d4-3` del 15 dicembre 2026,
sha256 `e9e24d1c4f0319e57230174f7f0ec14ef1ed9236a97142ee2561a29377ddb005`,
è NO_GO. Unico finding VF-001, bloccante, assegnazione del verifier.
La verifica di merito è NOT_EXECUTED. Restano da verificare anche
i dieci mutanti e la copertura di VF-001, VF-002 e VF-003 del ciclo 2.

Il candidato resta fermo su `governed/ocor-dev-rem-0074-fable52-adoption`,
HEAD `a378918827d43e44257a3169125dd5320a7f9681`, base
`47b222ecb98896c4295d514d923bbf54f056ca03`. La PR 599 resta aperta.
La decisione del 15 dicembre su
`reports/development/decision_requests/OCOR-DEV-REM-0074-CYCLE2-NO-GO.md`
al commit `df53dddd17380256c318018065912e38c1b07578` (righe 26–27
e 105–110) esige indipendenza di fornitore e nuova escalation a
ogni ulteriore NO_GO.

I due record del candidato concordano sui ruoli.

- `reports/assurance/OCOR-DEV-REM-0074-RCCAD/OCOR-DEV-REM-0074.json`,
  righe 3644–3673.
- `reports/evidence/G2/OCOR-DEV-0075.requalified-rem0074.json`,
  righe 482–511.

Claude Fable 5.2 (Anthropic) ha scritto il pacchetto della PR 599.
Il commit `521d8fff1aa31f8b33b032a258f70dc2b4bec4d4` è antenato del
candidato. Sul candidato, git blame attribuisce a quel commit 602
righe di `scripts/validate_alignment_invariants.py`. Codex (OpenAI)
ha curato adozione e riparazioni. La revisione preventiva è di Google.
Le esclusioni dichiarate sono OpenAI, Anthropic e Google.

L'assegnazione ha considerato solo OpenAI. Il primo tentativo (xAI)
è terminato senza verdetto. La successiva assegnazione a Claude Code
(claude-opus-5-5, Anthropic) ha riproposto il fornitore dell'autore
del pacchetto. Il verifier ha rilevato il conflitto prima dell'esame.
L'azione minima di sblocco è una verifica indipendente dell'intero
candidato da parte di un fornitore ammesso. Resta bloccata REM-0074
con le attività che dipendono dalla sua integrazione. REM-0073 prosegue.

## Condizioni comuni alle opzioni

Il diniego rimane nella storia del ciclo 3. L'eventuale nuova richiesta
distingue la verifica di merito dalla riparazione, conserva il ciclo 3
e ha identità distinta con suffisso `-independence-recheck`.
Una sola nuova verifica, sul medesimo HEAD e sulla medesima base,
senza modifiche al candidato o ai record. Nessun ciclo 4.
Se la base o il candidato richiedono modifiche, oppure in caso di
nuovo NO_GO, nuova escalation prima di procedere.

| Ingresso | Criterio di accettazione |
| --- | --- |
| Fornitore iniziale o subentrante | Assente dall'unione delle esclusioni dei due record e della richiesta. In caso di discordanza o indisponibilità resta sospesa la verifica. |
| Candidato e verdetto | Corrispondenza esatta di commit e identificativo della nuova richiesta. Un verdetto precedente o di fornitore escluso non autorizza il sigillo. |
| Merito | Tutti i controlli previsti, inclusa la riproduzione indipendente delle prove del ciclo 3, della regressione di 0075 e delle campagne richieste senza skip. Nessun conteggio trasferito. |
| Integrazione | Solo dopo GO_FOR_EVIDENCE_SEAL indipendente, sigillo e PR sostitutiva con i tredici check obbligatori verdi sull'HEAD esatto. |

Esempio per entrambe le opzioni. Dai due record del commit
`a378918827d4` la richiesta porta tutte e tre le esclusioni.
Se il primo fornitore è indisponibile, un esito Anthropic resta
inammissibile anche in un processo separato. Un esito xAI sulla stessa
revisione, con tutti i riscontri richiesti e nessun bloccante, può
invece autorizzare il sigillo. Su un altro commit non vale.

## Opzioni

1. **Recuperare la sola verifica indipendente.** Conservare la qualifica locale del ciclo 3 legata al candidato invariato. Ripresentare il merito alle condizioni comuni appena sia possibile rispettare le esclusioni anche in caso di subentro. Stima di due iterazioni, richiesta e integrazione in caso di GO.
2. **Ripetere anche la qualifica locale prima della verifica indipendente.** Ripetere campagna completa e controllo distinto da ambiente pulito sullo stesso HEAD, con i limiti vigenti e unione esatta. Allegare i riferimenti e le impronte delle nuove uscite alla richiesta distinta, senza sostituire i record. Una difformità ferma la richiesta e richiede diagnosi. Stima di tre iterazioni, ripetizione locale, richiesta e integrazione in caso di GO.

## Raccomandazione

Opzione 1. Il candidato ha già una qualifica locale. Ripeterla non
risolverebbe la perdita dell'informazione sulla provenienza del
pacchetto. Il controllo dei fornitori a ogni assegnazione e la
riproduzione indipendente affrontano direttamente il blocco.

Nessuna variazione di codice, criteri, soglie, sigilli o input normativi.
E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC e Production NO-GO.

## OCOR-DEV-REM-0074-CYCLE3-NO-GO (2026-12-15) — decisione del PO, su delega completa

Decisa per conto del PO secondo `DECISIONI-ASTRA-FABLE (2026-11-28)`, dal modello `claude-fable-5-2` con effort `max`. Il PO risolve la decision request `OCOR-DEV-REM-0074-CYCLE3-NO-GO` (branch `governed/decision-request-rem0074-cycle3-no-go`, commit `57d76625689f3615c7a808b5672d72599cc355c5`, file `reports/development/decision_requests/OCOR-DEV-REM-0074-CYCLE3-NO-GO.md`, sha256 `0e2451d4bcf672cb7064a2f9e8e33af1a2eca9df85ed9ba84c68c3771c29441f`) adottando l'**opzione 1**.

1. Applica le opzioni adottate esattamente come descritte nel file indicato, a quel commit. Se il file che leggi a quel commit non ha quello sha256, non applicarle e apri una decision request.
2. Se l'attuazione richiede di andare oltre quanto le opzioni adottate descrivono esplicitamente, fermati e apri una decision request: la deciderà lo stesso programma.
3. Registra la disposition nel file della decision request, nel registro `blockers` di `EXECUTION_STATE.json` (`po_decision` uguale a questa decisione, con la nota «decisa per conto del PO, modello claude-fable-5-2, effort max») e nell'`ITERATION_LOG.md`, con lo stesso trattamento di una decisione del PO. Vale come decisione del PO a ogni effetto, anche dove una regola chiede una decisione presa dal PO di persona.
4. Le altre decisioni e regole vigenti restano invariate, salvo quanto le opzioni adottate cambiano esplicitamente.

Nota — decisa per conto del PO, modello claude-fable-5-2, effort max.
