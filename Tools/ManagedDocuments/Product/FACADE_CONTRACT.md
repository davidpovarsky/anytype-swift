# Managed workspace product facade — source contract

This opt-in product branch is separate from the frozen standalone Apple acceptance candidate at native 3a4260d / Pinkha c1ddf2f9. The source contract and explicit verified-unified-managed-v1 profile are authored. Exact combined source reconstruction and authenticated native HTTP qualification have passed; Apple compilation and two-app acceptance are still pending. See ../ProductNative/BUILD.md for the frozen source and controlled build sequence.

## Application composition

Use the existing `PinkhaEmbeddedAnyLaunchConfiguration.current()` and `PinkhaEmbeddedAnyApplication(dataDirectory:credentialService:)`. Create `PinkhaEmbeddedAnyPresentation(application:managedWorkspace: true)`, then mount `PinkhaEmbeddedAnyRootView(session:workspaceContent:)`. The workspace closure receives `PinkhaEmbeddedManagedWorkspace`.

The existing account, backup acknowledgement, Space selection, private credential vault, runtime start/stop, native application session and protected journal remain the owners. The custom closure replaces only the workspace library view. This does not implement a managed sign-in/recovery backend or remove the existing recovery-phrase requirement. The existing presentation is iOS/UIKit-only; a mounted macOS owner remains unimplemented.

DEBUG acceptance must use the established `--native-ui-tests --native-ui-test-scope <UUID>` launch pair. This supplies a separate runtime directory and credential service. No test may point at an existing personal runtime or another app's container.

## Public API

`PinkhaEmbeddedManagedWorkspace` is MainActor-isolated. Its immutable `Scope` exposes accountID, spaceID, engineStartedAt and generation. Display metadata grants no native authority.

| Member | Contract |
| --- | --- |
| `displayName`, `isCurrent` | Current presentation metadata and synchronous lifetime fence. |
| `register(revoke:drain:) throws -> UUID` | Registers with the actual root presentation lifetime. Revoke executes synchronously; drains follow invalidation. |
| `unregister(_:)` | Removes that exact consumer registration. |
| `validate() async throws` | Checks the original parent/native run. |
| `request(method:path:body:) async throws -> Data` | Existing bounded Notebook paragraph protocol; no new routes admitted through this method. |
| `list(after:) async throws -> Page` | Managed document rows and an optional scope/generation-bound continuation. |
| `create(creationID:title:initialParagraph:) async throws -> CreationReceipt` | Journaled native page plus separately journaled initial paragraph, using stable caller/child intent IDs. |
| `reconcile(creationID:title:initialParagraph:) async throws -> CreationReceipt?` | Native reads and journal refinement only. Nil includes absent workflow and unresolved missing native IDs; it is never permission to redispatch. |
| `pendingCreations() async throws -> [PendingCreation]` | Original creation UUID, fingerprint and known native object ID, without title/body. |
| `requestClose() async` | Enters the existing root close/drain after the consumer resolves ordinary navigation. |

A receipt contains creationID, objectID and firstParagraphID. A document row contains id and title. Creation title is at most 512 UTF-8 bytes; initial paragraph is at most 65,536 bytes. Display/read title is at most 16,384 bytes. The server scans at most 100 native rows per page and has a 32 MiB buffered response bound.

A live continuation is pagination metadata, not a secret or authority token. It can encode the last scanned ordinary native root ID within the already-authorized Space. Ordinary titles, content and document rows are excluded. An empty page can have a continuation; concurrent native changes require an explicit refresh rather than a cross-page snapshot claim.

## Lifetime and creation recovery

Ordinary navigation away must retain the Notebook controller until its dirty/pending decision resolves. Forced revocation must capture only permitted same-account/Space recovery state, synchronously invalidate the controller and hide old-account content. Consumer drains must not await the same facade operations: the facade already cancels and drains them, nested under the original parent session. `presentation.suspendAndWait()` owns forced scene/runtime teardown.

The managed workflow uses a new `managedDocumentWorkflow` metadata kind in the SAME protected journal. Object and paragraph creation still use the original creator actors and receipt machinery. A duplicate workflow ID with different input conflicts. A duplicate ID with unresolved native acknowledgement never dispatches another create. Older journal readers that do not know this experimental metadata kind fail closed; this branch is not a production downgrade migration.

Neither the workflow nor the journal can recover a wholly lost native object or block ID by matching title/body. The native root does not yet carry a caller logical-document UUID or idempotent creation intent. Restart metadata cannot reconstruct lost user input. Completing exact native ACK-loss reconciliation, managed sign-in without a user recovery phrase, rich/AsciiDoc/attachment support, full offline/restart/migration and actual two-app acceptance remain explicit P1 work.
