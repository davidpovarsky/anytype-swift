# Managed workspace product facade — source contract

This isolated successor adds native logical creation v2 to the explicit `verified-unified-managed-v1` profile. It requires exact full native manifest `d17898cb6e5c5e88b82d96982a806c9958f643898221d34f5bb13204e25bb852` / snapshot `8c5a92182101e265f0eac37c8737a4f0d92d3538`. Source reconstruction and native signed-storage/HTTP qualification passed; Swift compilation, the combined Apple artifact and two-app acceptance remain pending. See `../ProductNative/BUILD.md` for the packet and owner sequence.

## Application composition

Use the unchanged `PinkhaEmbeddedAnyLaunchConfiguration.current()` and `PinkhaEmbeddedAnyApplication(dataDirectory:credentialService:)`. Create `PinkhaEmbeddedAnyPresentation(application:managedWorkspace: true)`, then mount `PinkhaEmbeddedAnyRootView(session:workspaceContent:)`. Its workspace closure supplies `PinkhaEmbeddedManagedWorkspace`.

The existing account, recovery acknowledgement, Space selection, private credential vault, runtime start/stop, application session and protected journal remain the owners. The custom closure replaces only the workspace library view. This does not implement a managed identity/recovery backend or remove the recovery-phrase requirement. The existing presentation is iOS/UIKit-only; a mounted macOS owner remains unimplemented.

DEBUG acceptance uses the established `--native-ui-tests --native-ui-test-scope <UUID>` pair for a separate runtime directory and credential service. No test may use an existing personal runtime or another application's container.

## Public API

`PinkhaEmbeddedManagedWorkspace` is MainActor-isolated. Its immutable `Scope` contains accountID, spaceID, engineStartedAt and generation. Display metadata conveys no native authority.

| Member | Contract |
| --- | --- |
| `displayName`, `isCurrent` | Current presentation metadata and synchronous lifetime fence. |
| `register(revoke:drain:) throws -> UUID` | Registers with the actual root presentation lifetime; synchronous revoke precedes drain. |
| `unregister(_:)` | Removes that consumer registration. |
| `validate() async throws` | Validates the original parent/native run. |
| `request(method:path:body:) async throws -> Data` | Existing bounded Notebook paragraph protocol; no new routes admitted through this method. |
| `list(after:) async throws -> Page` | Managed rows and an optional account/Space/generation-bound continuation. |
| `create(creationID:title:initialParagraph:) async throws -> CreationReceipt` | First dispatch reserves protected metadata, then invokes native v2 with the caller UUID and exact input. Existing reservation only reconciles; it does not automatically resume a partial or absent result. Existing v1 workflow metadata uses only the legacy read/reconcile path. |
| `reconcile(creationID:title:initialParagraph:) async throws -> CreationReceipt?` | Native reads plus local metadata refinement only. Nil is unresolved and never permission for another create. |
| `creationRecovery(creationID:) async throws -> CreationRecovery` | New metadata-only native status read, using the existing protected contract/fingerprint even if original title/body is unavailable. No root reservation, append or POST. |
| `resumeOriginalCreation(creationID:title:initialParagraph:) async throws -> CreationReceipt` | New explicit user action. Requires an existing matching protected v2 reservation, a fresh matching partial native result and the exact original input. It calls the native existing-intent resume endpoint; absence cannot allocate a root. A complete/modified result returns historical acknowledgment without a POST. |
| `pendingCreations() async throws -> [PendingCreation]` | Existing metadata only: original UUID, fingerprint, known object ID and contract. No title/body reconstruction, automatic status query or mutation. |
| `requestClose() async` | Existing root close/drain, after the consumer resolves ordinary dirty/pending navigation. |

Exact consumer declarations:

```swift
public func creationRecovery(creationID: UUID) async throws -> CreationRecovery

public func resumeOriginalCreation(
    creationID: UUID,
    title: String,
    initialParagraph: String
) async throws -> CreationReceipt
```

`CreationReceipt` contains `creationID`, `objectID`, `firstParagraphID` and `state`. `CreationRecovery` contains the same optional native IDs, `state`, computed `canResumeOriginal` and an optional historical `receipt`. `PendingCreation` adds `contract` and `requiresOriginalInputForReconciliation`. That property is false for v2 status reads; explicit partial resume always requires original input.

`CreationRecoveryState` is the public typealias of `AnyManagedWorkspaceCreationRecoveryState`:

| State | Meaning and permitted consumer action |
| --- | --- |
| `legacyUnresolved` | Existing v1 workflow cannot adopt native v2 identity. Keep the old input-based read-only reconciliation route where available. |
| `absent` | No receipt in this retained native SDK database. Keep uncertainty; do not redispatch or mint another UUID. |
| `rootPrepared`, `rootStored`, `bootstrapPrepared`, `bootstrapStored`, `paragraphPrepared` | Existing original native creation is partial. `canResumeOriginal` is true only after protected identity/fingerprint validation. Resume is a separate explicit action with exact original input. |
| `complete` | Original root/bootstrap/paragraph history and current content agree; receipt is available. |
| `completeModified` | Original creation is historically acknowledged but content has since changed. Read current document state; never reapply the original input. |
| `completeDeleted` | Original first paragraph was deleted. Terminal for this creation; no recreation. |
| `deleted` | Original root or bootstrap is deleted. Terminal; no revival. |
| `obsolete` | Original preparation is no longer compatible with current native history. No resume or fresh create under that intent. |

The receipt's `state` must remain visible to a v2 recovery UI. A terminal state is not an instruction to discard an unsent local draft silently. The consumer retains recovery input according to its own account/Space policy and offers only operations whose current owner contract permits them.

## Native identity, durability and scope

Contract `pinkha-managed-document-creation-v2` is separate from old `pinkha-managed-document-workflow/v1`. Attach requires `managedDocumentCreation:2`, `managedDocumentLogicalIdentity:1` and `managedDocumentCreationResume:1` plus the existing workspace/current-writer capabilities.

The logical UUID is canonical lowercase, hyphenated and nonzero. The native root's signed immutable ChangePayload contains the versioned contract, logical UUID and native input fingerprint. The SDK stores original signed root/bootstrap/paragraph preparation in its existing database. Every preparation is durably checkpointed before the original native append. Exact native CID/raw history establishes acknowledgment; retries preserve original parent, timestamp, identity and payload. Current native authority is rechecked before any recovery append.

The fingerprint is SHA-256 over six raw UTF-8 values, each preceded by its 8-byte unsigned big-endian byte length: contract, authenticated account ID, captured Space ID, lowercase logical UUID, exact title, exact paragraph. There is no JSON or Unicode normalization. Creation title is nonblank and at most 512 UTF-8 bytes; initial paragraph is at most 65,536 bytes; neither permits NUL.

Every non-absent GET result must match the protected contract, canonical UUID and fingerprint before native IDs, state or resumability are exposed. Known native IDs cannot change under the existing journal. A previously verified creation cannot be resumed from a partial replacement database. Native resume independently requires the existing original root under the creation lock, so a GET/POST disappearance race cannot fall back to creating a new root.

**Identity and idempotent recovery are scoped to the authenticated account/Space and one retained native SDK database.** There is no global cross-device uniqueness claim. A missing local receipt cannot prove that another device or replaced database never created the document. The protected Swift metadata journal is separately retained so an SDK rebuild cannot silently turn an uncertain intent into a fresh create. It persists contract identity/fingerprint/native ID, not user title/body. Exact original input must come from retained local draft ownership if a partial creation is explicitly resumed.

The protected journal now admits `managedDocumentNativeV2` in addition to preserved `managedDocumentWorkflow`. It does not translate old v1 records into v2. Older readers that lack the additive kind fail closed; this isolated experiment is not a production downgrade migration.

## Pagination and lifetime

Display/read title is at most 16,384 UTF-8 bytes. The server scans at most 100 native rows per page with a 32 MiB buffered response bound. A continuation is scoped pagination metadata, not an authority token. It can encode the last scanned ordinary root ID in the authorized Space; ordinary titles, content and returned document rows remain excluded. Empty pages can advance a cursor. Concurrent changes require refresh; there is no frozen cross-page snapshot claim.

Ordinary navigation retains the Notebook controller until its dirty/pending decision resolves. Forced revocation captures only permitted same-account/Space recovery state, synchronously invalidates the controller and hides old-account content. A consumer drain must not await these same facade operations: this owner already cancels and drains them under the original parent session. Local draft-file flush may be drained separately without native calls. `presentation.suspendAndWait()` owns forced scene/runtime teardown.

The owner stores a native ACK in protected metadata before a later awaited lifetime check, then suppresses delivery if the caller has been revoked. Closing remains outside its own operation drain to avoid self-await. Reopening requires a new facade/controller scope; no stale account view is reused.

## Acceptance boundary

Actual native tests prove signed storage, final authority, local restart/ACK recovery and explicit-resume refusal. New Swift controlled-response tests and protected-journal reopen tests are authored but pending Apple execution. The actual application/Keychain/combined-runtime test now exercises metadata-only recovery before and after native restart. It remains a distinct gate from mounting both product applications and editing through their UI.

Frozen Notebook local unsent drafts preserve exact original input under the same runtime namespace and account/Space, but do not create a document database or background sync queue. The additive metadata-only status / explicit-resume UI is separately owned and not claimed complete here.

Managed no-phrase sign-in requires a real approved identity/recovery owner; none was found in the reviewed source or configuration. The existing device-only vault and backup guard remain. Rich/AsciiDoc/attachments, metadata parity, mounted macOS ownership, offline document synchronization, migration/rollback and actual two-app acceptance remain explicit P1 product requirements.
