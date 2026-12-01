# Current original Anytype renderer integration — PRO-02

Status: source preparation in progress; no Apple compile, original-renderer runtime, or three-application acceptance is claimed for this patch.

## Source and owner boundary

This branch starts at fab3f66c778a72e8c3a5264ecc7b899468c02859. Its original renderer source is the current c94c5db54b8582e91c681d555d23ba899fbb2921 family. It reuses EditorPageController, TextBlockContentView, the original selection/toolbar code, BlockViewModelBuilder and SimpleTableBlockView. No historical e973 renderer files, generated Protobuf files, or Lib binary are substituted.

The earlier PinkhaAnyUI.AnyNativeEditor mount is a separate custom current renderer. Its R10 acceptance does not qualify this original Anytype renderer. Original Heart account sessions also remain a different authority from the original Any owner; IDs do not bridge those authorities.

## Explicit original renderer services

EditorPageModuleAssembly has a prepared-document overload that checks the exact opened document and its existing EditorDocumentWriteOwner before and after synchronous construction. It does not fetch a second global document. Original default entrypoints continue to use their current Heart Container providers.

The original constructor graph receives an explicit EditorPageServiceDependencies set. The affected classes no longer initialize @Injected storage before an override is considered. Their default branch still resolves the same providers. The managed branch must supply every service; a missing native operation must be refused and disclosed as an unavailable capability, never delegated to a Heart provider.

Account information is not fabricated for a projection. The original model receives a network display callback; target-document lookup is an explicit throwing callback. Managed local events have their own publisher. A pre-await text-draft hook captures a later queued display intention before an older native acknowledgement can refresh the UI. It is not a write, receipt, CAS refresh, or operation-ID allocation.

## Headless actual-owner seam

AnyNativeManagedWorkspace.attach accepts an actual AnyNativeWorkspaceOwner, its one AnyNativeLibraryRecovery, and its existing presentation lifetime. It attaches the service to that owner's client/session/creation journal. No custom Pinkha root view or library view is required. The ordinary root passes its exact already-owned recovery instance into the same seam.

performEditorOperation borrows the existing recovery owner's cached, exclusively locked AnyStructuralIntentJournal and the already-bound native service inside the original cancellation/drain slot. It opens no second journal handle. Keep one recovery owner per account/Space across mounts and same-account run restarts. Revoke and drain its presentation lifetime before closing the native parent.

Callbacks are cooperative scoped borrows, not a compiler-enforced nonescaping lease. Await all operations inside them; never retain or return the service, journal or SDK adapter, and never launch detached work. Closing an owner inside its own awaited operation would create a drain cycle. A cancellation or owner failure after native dispatch is not proof of no commit: retain the exact original durable operation and reconcile its authenticated receipt.

## Pending integration and verification

The Any-backed model/codec/text-service projection is authored in a separate owned lane. Its exact native snapshot, immutable failed write, and later undispatched display draft must remain distinct. The durable SDK queue requires a targeted operation drain so one mounted document cannot dispatch other documents' queued intentions.

Remaining constructor and action audits include original MiniApps/navigation entrypoints, route-specific capabilities, unsupported rich-object services, and current-framework packaging. This patch does not claim a complete prepared factory or allow production selection of an incomplete provider set. Complex native records remain raw and read-only until their original service adapters are qualified.

Apple execution is held because the shared Scaleway Mac remains overloaded. The d5279d963e2ae43d554956981fd7e484e19bdfe4 simulator and macOS native products already exist; this work must reuse them. Required next gates are focused original renderer/projection/owner tests and the real existing-binary macOS SDK probe after queue admission. R10 five and R12 SDK one remain separate accepted evidence and are not rerun merely for this source checkpoint.

No release branch merge, distribution claim, user-data migration, or security/permission change is included.


## Prepared presentation checkpoint

The current original controller's prepared path now receives explicit host navigation, settings content, appear/disappear and optional Hanlin/MiniApps callbacks. It does not automatically attach the Heart MiniApps coordinator or instantiate the Heart ObjectSettingsMenuContainer. Missing optional entrypoints are hidden in the original navigation/selection controls. The ordinary Heart path retains the original coordinator, menu and environment navigation. The only change in PinkhaHanlinSelectionEntry.swift is a selection-control visibility setter; its open method and native/Hanlin contracts are untouched.

This is presentation wiring, not accepted MiniApps support on Any. A real host callback must still use the existing Hanlin contracts and same native owner. Native semantic anchors, rich-object routes, text-row service construction and original empty-block replacement behavior remain under source audit before the factory is enabled. Exact file ownership and before/after hashes are in presentation-source-checkpoint.json.
