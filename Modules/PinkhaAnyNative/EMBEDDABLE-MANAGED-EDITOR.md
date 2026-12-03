# Current Pinkha Any-native managed document editor

This boundary reuses the repository's current AnyNativeManagedDocumentMount,
AnyNativeManagedDocumentView, AnyNativeDocumentView and AnyNativeEditorController
from the c94 source lineage. It retains that existing block presentation,
toolbar, selection, relations and attachment interface.

This is distinct from the historical AnytypeOriginalEditor framework and its
EditorPage / PreparedEditorPage renderer. The mount and evidence below do not
qualify that historical original Anytype renderer for managed documents.
Original-Anytype-editor integration remains a separate unmet product gate.

## Host ownership

Keep one original `AnyNativeApplication` and its
`AnyNativePresentationSession` for the hosting process/scene owner. The
session must already be authenticated and have the selected native Space
mounted. The managed presentation is explicitly constructed with
`managedWorkspace: true`; managed identity enrollment additionally receives
the opt-in `AnyNativeManagedIdentityConfiguration`.

`AnyNativeRootView(session:isActive:workspaceContent:)` allows a host to supply
its own workspace navigation after the existing account/Space flow. A host can
therefore use a Notebook or Otzaria document list and the native editor without
mounting the complete Pinkha library interface. This keeps the original
account, backup, Space and foreground/background lifecycle in one owner.
The existing imported-document mount remains available for its separate
preservation contract.

The headless `UnifiedDocumentsSDK` consumes the original managed service and
does not depend on this UI package. Reuse the original application workspace's
session, protected journal and creators when attaching the service. Do not
open another journal/store or link a separate AnyLib/Go binary to host the SDK.

## Borrowing the same service for the shared SDK

The current Any-native presentation exposes a scoped operation. It supplies the
service already attached to its selected account/Space, protected journal and
original creators. It does not open an engine, reconnect an account, copy a
repository or construct a second session.

    import PinkhaAnyNative
    import UnifiedDocumentsSDK

    let snapshot = try await presentationSession.performManagedWorkspaceOperation(
        expectedAccountID: reference.scope.accountID,
        expectedSpaceID: reference.scope.spaceID
    ) { service in
        let sdk = try ManagedDocumentsAdapter(
            service: service,
            workspaceID: reference.scope.workspaceID
        )
        return try await sdk.read(reference)
    }

This callback is a cooperative ownership contract, not a Swift-enforced
non-escaping borrow. A long-lived host provider must re-enter it for each
operation instead of retaining a raw service or adapter.

Await all SDK work inside the operation. Do not retain or return the borrowed
service/adapter, launch escaping tasks, or call owner close/suspend from inside
its own operation. The original presentation task slot and managed workspace
registration cancel and drain the work before native teardown. The result is
refused if its original account, Space, presentation or owner generation has
retired. A host-supplied workspace label does not grant authority.

A cancellation or generation/epoch error after a dispatched native mutation
does not prove that nothing committed. The host must retain the original
durable operation ID, intent, CAS and request bytes and reconcile that exact
operation through its existing journal/Annotation Exchange integration. Do
not allocate a replacement mutation ID, infer rollback, refresh the original
CAS, or treat this wrapper's thrown error as a not-committed receipt.

A long-lived host wrapper can retain the presentation alone and run the sample
above inside each read/update method. It must not retain the callback's SDK
adapter or managed service. UI lifetime, native authority and durable intent
resolution remain separate responsibilities.

This API belongs to AnyNativePresentationSession; it is not a cast or
compatibility extension for historical AnytypeOriginalEditorAccountSession.
The historical framework owns the separate original Heart protobuf services.
The single qualified Lib contains both original engine families in one Go
runtime, with separate account/Space authorization. Hosts must choose one
coherent owner/source/native/resource closure. Never reconstruct an Any session
from Heart display IDs or start another authority to make a facade compatible.

The accessor is an additive source candidate after recorded R10/R12 gates.
Those receipts establish their original tested surfaces, not this later
accessor. Its Apple consumer compilation and same-owner host acceptance remain
pending; no duplicate native binary build is required.

## Opening the existing document

Obtain a `UnifiedDocumentReference` through the shared SDK/native mapping.
Its logical UUID is created once by the native managed creation contract.
Keep the original account, workspace, Space and native object locator. The
mount accepts the expected account/Space and verifies the native root's
logical UUID before it creates an editor presentation.

```swift
// MainActor; presentationSession is the existing original native session.
let mount = try await presentationSession.mountManagedDocument(
    expectedAccountID: reference.scope.accountID,
    expectedSpaceID: reference.scope.spaceID,
    objectID: reference.nativeObjectID,
    expectedLogicalID: reference.logicalID
)

mount.onEvent = { event in
    // Update host navigation/selection/save observations on MainActor.
}
mount.onOpenDocument = { nativeObjectID, nativeBlockID in
    // Resolve the destination through the same current native owner.
    // Obtain that document's logical ID before mounting it.
}
```

Render `AnyNativeManagedDocumentView(mount: mount)` in the host's navigation
container. The mount exposes its original `AnyDocumentPresentation` while
active. Host navigation should use the original editor's dirty/uncertain-save
state to resolve a requested editor switch before closing the mount.

There is no implicit storage copy or Markdown import in this path. An editor
switch keeps the logical/native document identity. Existing rich and opaque
native fields remain in the original object. A narrower editor must follow the
SDK's preservation/capability contract; it must not round-trip the complete
object through a plain-text projection.

## Events and lifetime

| Event | Meaning |
| --- | --- |
| `opened(identity)` | The original editor has loaded a document whose current native logical identity matched the requested locator. |
| `selectionChanged(blockIDs:range:)` | Current selection from the original presentation; the range is the native text selection range. |
| `writeStateChanged(state:nativeVersion:)` | Original local editor write/readback state and observed native version. It is not a peer delivery or remote ACK. |
| `closed(identity)` | This child presentation has been revoked. |

Call `await mount.closeAndDrain()` after resolving the ordinary dirty/pending
navigation decision. Closing a child revokes only that editor and drains its
registered work; the parent account/Space and other views remain available.
`requestClose()` synchronously fences callbacks and starts the same drain.
Neither call is an implicit save of a retained unsent draft.

Account change, sign-out or process suspension uses the original parent
revocation/drain lifecycle. The parent synchronously invalidates children
before native teardown. The host should await
`presentationSession.suspendAndWait()` before transferring ownership to an
incompatible host scene/runtime. The view intentionally does not destroy the
mount on every SwiftUI `onDisappear`.

## Native artifact and platform boundary

The experimental managed selection is
`PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1`. The runtime profile
expects the exact final d527 native source closure documented in
`Tools/ManagedDocuments/ProductNative/PRO02-BUILD.md`; an older fe2 artifact
must not be relabelled as that binary.

The UI is the current Pinkha Any-native UIKit/SwiftUI editor, including Hanlin and
Expo consumers. Its current original application build uses iOS 27. The
headless SDK/runtime macOS acceptance is a separate boundary. No AppKit editor
port or macOS UI acceptance is claimed by this mount.

Two exact-hash guarded Hanlin consumer compatibility overlays are documented
and implemented in `Tools/Hanlin`: a nested model initializer's MainActor
annotation and its existing schema-validator module import. The original
supplier files and hashes are retained with separate receipts. These builds
are not described as unmodified supplier source.

## Qualified evidence and remaining host gates

The real original hosted method
`AnyManagedEditorMountTests.testOriginalEditorMountVerifiesIdentityAndClosesOnlyItsChild`
passed against the new d527 native simulator binary in cohort R10, together
with the original managed workspace/reopen method and three managed identity
methods (5/5 total). It renders the original SwiftUI editor through a real
UIHostingController, refuses a wrong logical UUID, observes selection, edits
Hebrew/decomposed Unicode through the original editor, verifies the local saved
native version, closes/reopens a fresh child, verifies persisted text and
tests parent revocation. The original parent remains usable after child close.

Qualified consumer source:
`5fa4bd171607327f81872f45f1c4c039589f379a`.
Native source:
`d5279d963e2ae43d554956981fd7e484e19bdfe4`.
Binary SHA-256:
`e7c3a6e29d7b5a88fe9ab17ddb2290bde89db806d7efcdd30d304d04e5546756`.
Actual result bundle:
`/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/PinkhaManagedOriginalFive-r10.xcresult`.
The adjacent `hosted-original-five-r10-qualified.json` contains the exact
five method results and runner/log/xcresult-summary hashes.

This cohort does not qualify the later public SDK native method, the actual
app's opt-in UI journey, device-to-device delivery, multiple signed bundle
Keychain access, three mounted applications or production migration authority.
Those have separate receipts and remain PRO-03 integration gates until their
actual evidence exists. Reuse this cohort when the tested inputs are unchanged.
