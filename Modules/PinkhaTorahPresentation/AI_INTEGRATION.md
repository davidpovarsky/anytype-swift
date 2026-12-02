# Original editor / Inspector AI binding

`TorahEditorAIHost` borrows the original `TorahEditorSession`. It joins its exact
Space/object/association/selection/presentation host and captured native document
revision to the Kit's current AI context. SwiftUI recomposition reuses that frozen
capture; it does not refresh a stale revision. Changing or retiring either owner
invalidates the original context. The canonical host provides the authority
validator and cancellation callback.

The host constructs the original canonical chat surface in
`host.capability(id:canonicalContent:)`, then passes that capability to the
existing `.torahEditorHost(session:presentationHost:ai:)` modifier. This keeps AI
inside the existing sheet and preserves source/notes/related-document actions and
the native theme. With no capability, the existing UI is unchanged and no AI tool
is exposed. The original session's callbacks remain UI actions; a void callback
does not become a successful durable tool receipt.

## Canonical Hanlin mount requirement

The current standalone `PinkhaHanlinChatPresentation.validateInstallation` requires
its controller to have `presentingViewController != nil`. That contract is kept
unchanged. Embedding its view alone cannot satisfy that presentation's authority.
PRO-01 must supply the actual embedded host mount binding: retained canonical
HanlinHostSession/integration/store, real controller containment in the original
foreground window scene, mounted-owner validation, shared conversation UUID, and
revoke/drain when the Inspector context retires. Never replace this with a true
boolean, skip installation validation, or create a second chat engine.

This branch exposes the native consumer seam, but does not claim a live model
run, a valid embedded Hanlin mount, persisted conversation sharing, or device
acceptance. The production package graph pins TorahInspectorKit at
`968893c1eb902b7a78e227cb6df9aa26980f96f2`, the reviewed published Kit with
`TorahInspectorAICapability`. A native validation job can set
`TORAH_INSPECTOR_KIT_ROOT` to that exact original checkout; every direct module
dependency uses the same override. No SDK implementation is vendored. PRO-03 retains pin integration and
final publication; existing Unified Documents/native editor owners remain intact.
