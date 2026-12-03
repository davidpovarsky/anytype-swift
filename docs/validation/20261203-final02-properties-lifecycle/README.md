# PINKHA-FINAL-02 — original Properties lifetime

Base: `dfed8b31e11e0358d8199032fb2fc2fc14a541ac`.
Owner: parent conversation `conv-f931f7eba54641b19f21fe164692c345`,
Properties worker `agent-1e6cf9e5800d440fa61c3f297217391d`.
Branch: `codex/chatgpt-wave15-final02-properties-20261203`.

## Concrete source defects

The original Properties view starts unstructured tasks for row selection and
Retry. The existing selection helper checked caller cancellation but the view
did not retire the helper on disappearance. An already-issued native write
could therefore finish after the picker closed and still publish its old
callback/dismissal or failure. The view/model now signal their actual lifecycle.
A pending write stays serialized until its original operation settles; a
reopened picker receives only its own callbacks. Closed query owners cannot
publish late rows/errors or invalidate the shared lookup via a late Retry.
The original new-property coordinator, native mutation methods and appearance
are preserved.

The canonical identity cache removed its in-flight entries on invalidation but
the old tasks unconditionally wrote status and removed the current entry when
they completed. A late old provider could replace newer canonical/order
identities or erase a replacement lookup. Each lookup now owns a UUID token.
Only the current token may update status, remove its own entry or notify UI.
Invalidation and a current cached manifest retire old owners and cancel their
tasks outside the lock. A retired provider returns an unavailable identity;
it never returns its obsolete known IDs. This is an in-process owner fence,
not a new native account, network freshness or migration authority.

These are source-demonstrated defects. No claim is made that either caused the
historical physical iPad Add Property error.

## Production paths

- `Anytype/Sources/Pinkha/Torah/Properties/PinkhaPropertyPickerSelection.swift`
- `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahPropertyPolicy.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertyCreationView.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertyCreationViewModel.swift`

The original Properties sheet, three distinct Torah document Types, ordinary
Anytype properties, canonical IDs, native permissions and actual object/Type/Set
writes remain unchanged. No replacement editor or hierarchy is added.

## Focused hosted selection

The new tests append to existing AnytypeTests files; no project registration or
new target is required. Original test bodies remain intact.

| Suite / method | Cases |
| --- | ---: |
| PropertyCreationSelectionTests / retiredPickerKeepsPendingWriteSerialized(reopen:) | 2 |
| PropertyCreationSelectionTests / retiredPickerIgnoresLateFailure() | 1 |
| PropertyCreationSearchTests / retiredPickerRejectsLateSearch(reopen:) | 2 |
| PropertyIdentityLookupOwnershipTests / invalidatedIdentityCannotReplaceCurrentLookup(mode:) | 4 |
| PropertyIdentityLookupOwnershipTests / currentManifestSupersedesPendingIdentity() | 1 |

Run the existing six PropertyCreationSelectionTests methods with the new two
because their shared production helper changed. No unrelated previously accepted
Properties, Native or T4 suite should be repeated solely for this commit.
The new identity tests suspend the existing bootstrap service boundary, including
a provider that ignores cancellation; they exercise the actual policy/IdentityStore.
These component tests do not by themselves prove native account persistence or
visible sheet behavior.

At publication: **Swift compilation, hosted tests, simulator UI, native
postflight and physical-device acceptance are NOT_RUN.** Root owns the one
matching shared app/native run. No historical assertions or source tests are
weakened to claim success.

## Existing obligations retained

Asana `1220541253593988` remains open. Its November 28 source audit already
established that the current simulator validator rejects
`UseDestinationArtifacts=true`; that fix is not reimplemented here. The genuine
matching producer descriptor, original simulator data container preservation
and native postflight still require current runtime acceptance.

C14 `readCompletedCheckpoint` reconstructs historical saved plan/mappings and
explicitly does not prove current native state. Ordinary migrated document
Properties still requires the engine owner's admitted checkpoint locator/binding,
destination-document-to-source join, captured relation evidence and current
account/Space/lease cold-restoration context. No guessed mapping or duplicate
owner is introduced.

T4 source drop preview permission correction `1b9d6580` and historical successful
components remain in their original evidence scopes. Quote/drop/Undo/Redo/focus
and current app parity require the real mounted original editor.

## Integration and provenance

The source map preserves all 156 existing rows, changing only current hashes and
appending a validation note in zero-based rows 121, 122, 123 and 129. The upstream
exception register records the two narrow original picker hooks and the verified
fresh upstream `develop` SHA `7f4faf14b1d14274564a182c223d408527ce028f`.

The Google sparse worktree was created independently, preserving the source
repository and other workers. Its initial clone wrapper timed out; later commands
observed clone completion. A missing source-map blob was hydrated from the exact
GitHub object `383414e63a89f43ad4fe52a4d471871b92aba2fb`. Intermittent SentinelX
MCP errors prevented reliable continuation there, so immutable publication used
the connected GitHub API on the owned branch. No force-push or shared final ref
mutation is involved.

## Creation confirmation follow-up

The original creation sheet launches its native asynchronous create and dismisses
immediately. Its coordinator has a weak output, so checking the current sheet
item would incorrectly discard valid native completion. The picker now retains
one downstream confirmation relay per request; deactivation, another creation,
or selecting an existing property retires the old owner. A current callback may
complete after inner-sheet dismissal and publishes only once.

Additional original App tests:

| Suite | Method | Cases |
| --- | --- | ---: |
| PropertyCreationSearchTests | retiredPickerRejectsNewPropertyConfirmation | 1 |
| PropertyCreationSearchTests | creationCoordinatorCannotConfirmIntoReplacement | 2 |

The second method drives the actual original `PropertyInfoCoordinatorViewModel`
with its actual weak-output protocol. It holds the old output to exercise a late
callback after same-presentation replacement or picker deactivate/reactivate,
checks valid completion after the new child sheet dismisses, and rejects a second
completion. These add to the first commit's five methods/ten cases: **seven new
methods/thirteen cases**, all **NOT_RUN** until retained native results exist.
