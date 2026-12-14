# Original Set creation settings: use the captured view

## Product change

Base: `3be47afe643dfcc997013db4bd225c1f2226cbd0`.
The original `EditorSetCoordinatorViewModel.showSetObjectCreationSettings` captures
the requested `viewId` in `SetObjectCreationData`. SwiftUI subsequently creates
`SetObjectCreationSettingsInteractor` with that ID. Its initializer already stores
`setDocument.view(by: viewId)` as `dataView`, including the requested view's default
template. However, it resolved the initial object type through
`defaultObjectTypeForActiveView()`, which reads the document's independently
changeable active view.

For a requested view B and a later active view A, the initial template subscription
therefore used A's type. If B has no explicit default, A's override also displaced
the original page fallback for B. The existing synchronization path already uses
`defaultObjectTypeForView(dataView)`, so the initial and subsequent reads disagreed.

The only product change is to use that same original view-specific API during
initialization. The Type Set `filteredSetOf` override is unchanged, as are writes,
subscriptions, permissions, native services, document identities and UI layout.
This does not claim to fix the independent default-write or template-editing
callback lifetimes documented in the original Template Application task.

## Provenance and scope

The product path is upstream-owned:
`Anytype/Sources/PresentationLayer/ObjectCreationSettings/Views/Selection/Dataview/SetObjectCreationSettingsInteractor.swift`.
Its complete 7,790-byte preimage is identical in the current App base and official
Anytype `7f4faf14b1d14274564a182c223d408527ce028f`, SHA256
`f5c664fab0ab967cecc2dc0fb318f6333272f0d2c21bd28aa6daf8fad9d73d11`.
The official `develop` ref was freshly observed as
`0279aeecd250132be946f815311cc5dad3a794f6`; that observation is not a claim that its
whole tree or this file's contents were compared or adopted.

The owner explicitly authorized current product development, commits and
publication in the V3 session and cancelled waiting for previous UI owners.
Shira assigned this independent original document/navigation gap while the App
build is pending. A wrapper cannot correct this private initializer's first
provider argument without replacing the original consumer. The narrow original
hook is recorded as an append-only exception; existing exceptions are preserved.

Related original map: Asana `1221014094580415`, areas C/F.
Template workflow follow-up read: `1221363547422849`.
Worktree: `/mnt/development/projects/pinkha-v3-ayala-set-view-scope-49d39a71`.
Branch: `codex/chatgpt-wave15-v3-ayala-set-view-scope-20261213`.

## Verification and remaining acceptance

`SetObjectCreationSettingsViewScopeTests` adds four genuine App test methods using
the actual original interactor, original `SetDocumentProtocol` and finite
`TemplatesSubscriptionServiceProtocol` test doubles. The tests assert both the
selected object type and the actual initial template-reader type/Space arguments.
They cover changed active view, the requested view's page fallback, unchanged
active view, and the existing Type Set query override. The existing controlled
Object Types provider/service/Space test doubles are reused without edits.

Source checks verify the literal inverse of the single product hunk, the complete
exception-register prefix, unchanged existing test files and automatic membership
under the existing `AnytypeTests` synchronized root. These are source checks only.
Noga independently reviewed the product delta, original protocol and fixture API
compatibility and found no source blocker. No Swift compiler is available on this
source host; all four new App methods remain **NOT_RUN**. Mounted original Set
selection, iPhone/iPad, RTL and persistence acceptance remain open.

No acceptance controller, original test method, UI fixture, dependency pin,
SDK, project configuration, Mac source, simulator or build artifact was changed.
The previously successful UI-only runner and its receipts are preserved. Actual
four-configuration UI execution remains assigned to Ayala after a qualified App
build becomes available.

Rollback is a normal revert of this isolated commit. The product inverse restores
every original source byte; no data migration or persisted-value rewrite exists.
