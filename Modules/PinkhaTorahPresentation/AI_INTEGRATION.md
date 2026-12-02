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

## Original canonical Hanlin containment

`PinkhaHanlinEmbeddedChatController` contains the existing
`PinkhaHanlinChatController` and its supplied original `PinkhaHanlinChatPresentation`.
It does not create a model, session, permission service, history store or document.
The original host is retained by the original presentation. Callers supply the
canonical presentation and its original conversation UUID; an Inspector context
UUID identifies the view lifetime only.

The presentation selects its native mode once, before mount. Modal mode retains
its original presentation check. Embedded mode records the exact parent/child
controllers and the source's original `UIWindow` and foreground `UIWindowScene`.
Validation checks real containment, window/view ancestry, bounds, visibility and
navigation/removal state, followed by the original Inspector/document validator.
UIKit may report the containing Sheet's presenter for a child, so inherited
`presentingViewController` alone is not used to distinguish embedded ownership.
An unmounted, hidden, moved or retired surface cannot acquire native permission.
The canonical install, Any source owner and Heart read/write/Allow paths all
retain their original account, Space, document, selection and consent checks.

For native Any composition, `AnyHanlinPresentation.embedded(...)` and
`embeddedForSavingMessages(...)` use the same original `AnyHanlinHost`, native
document store and save planner as their modal counterparts. They return the
real child-controller container. The trusted host must supply `validateScope`
and `requestClose`; it must then call `containingSurfaceDidDismiss()` from the
containing Sheet's actual dismissal callback. These callbacks confer no tool
grant and must not mint a durable insertion receipt.

`TorahEditorHanlinEmbedding` is the retained Heart application's concrete join.
It accepts the actual canonical presentation factory, borrows
`TorahEditorAIHost`'s frozen native revision and original actions, and renders
`PinkhaHanlinEmbeddedChat` inside the existing Inspector. It caches one original
controller for the current Kit context. A validator must check the original
native source independently of mounted-presentation validation: recursively
calling `presentation.validateInstallation` from `validateScope` is rejected.

Retirement synchronously revokes the original presentation, physically detaches
the real child, and retains the original `revokeAndDrain()` task. A requested
Return keeps its original handoff completion until both real child detachment
and the original containing Sheet's `onDismiss` have happened. The existing Kit
already separates its close request from that actual host dismissal callback;
the application modifier wraps the latter without dropping the original session
action. The original native target validator remains the only source of a
successful Return receipt. There is no timer, synthetic ACK or assumed rollback.

Seven UIKit tests cover exact original-store session binding and synchronous lease
revocation, as well as the dismissal join in both event orders, the distinction
between controller/view detachment, and refusal to rebind an attached child. They
use a no-effect canonical-host fixture, not a model or native-write fixture.
The additional test holds the actual presentation-to-native drain callback open,
then reports an unresolved receipt and verifies that handoff cannot complete.
They do not establish foreground app-scene, account, model or end-to-end evidence.

## Original execution-store injection

`PinkhaHanlinConversationPersistence` accepts the exact original
`HanlinHostSession`, an existing `HanlinConversationStore`, and the revoker for
that store's actual access lease. The canonical presentation passes that SAME
store to the existing `HanlinAgentSession`. It rejects a mismatched original
session before mounting, revokes once synchronously on retirement, and preserves
the existing native/SDK drain. A rejected late persistence operation is not
reported as a rollback or a committed receipt. The original four-parameter
presentation initializer remains as an exact forwarding overload.

The original Heart builder and new native Any embedded factories accept
`persistenceFactory`, invoked with the original newly verified host session.
PRO-01's concrete `HanlinSharedExecutionConversationStore` can be supplied here;
its `HanlinSQLiteConversationStore` and exact bound
`HanlinSharedConversationAccess` remain owned by that factory. Non-shared
presentations retain the existing in-memory default. The adapter never invents
a shared principal, App Group, relative storage path, conversation UUID,
old-writer cutover or history membership. It does not manufacture a chat message
projection from execution-event metadata; PRO-01's original shared history and
renderer continue to own historical message presentation.

Source intake: PRO-01 integration `50a8f25138be9b12a34d667f82a1cd1257d728b8`,
contract documentation `e73c7e6e3e191ce58345597a672ea1ce2c524613`. That contract
explicitly requires an owning identity mapping, entitled conversation directory
and canonical UUID. Those are distinct from the Torah corpus App Group and its
lease. No downstream shared-history or device acceptance is inferred here.

## Integration evidence and remaining work

The embedding source is separate from the previously published consumer pin.
Native compilation and app acceptance must identify the exact embedding commit.
The retained Heart editor now installs the concrete factory in its actual
`EditorPageCoordinatorView`: `EditorPageView` supplies its original
`stateModel.viewController` through a defaulted callback, and the existing
`pinkhaHanlinRouteOwner` environment supplies the native route owner. The retained
`TorahEditorNativeHanlinOwner` lazily calls the same original application builder
at the actual AI mount, captures `presentation.session.context.sourceRevision`,
and joins that exact revision/Space/object to the Inspector context. A failed or
retired intention cannot silently refresh on recomposition. Original native
source validation is exposed separately from UI-mount validation to avoid
recursion; read/write/Allow still require the complete original checks. One
canonical conversation UUID survives this editor owner, independently of Kit
view scopes. The injected builder/optional canonical ID remain the seam for
PRO-01 persistent-history ownership. Cross-app persistent conversation identity/storage
still requires PRO-01's canonical handoff; the existing standalone presentation's
in-memory store is not relabeled as shared persistence. Live model, writable
quotation, shared-history and device acceptance remain separate gates.

The production package graph pins TorahInspectorKit at
`968893c1eb902b7a78e227cb6df9aa26980f96f2`, the reviewed published Kit with
`TorahInspectorAICapability`. A native validation job can set
`TORAH_INSPECTOR_KIT_ROOT` to that exact original checkout; every direct module
dependency uses the same override. No SDK implementation is vendored. PRO-03 retains pin integration and
final publication; existing Unified Documents/native editor owners remain intact.

## Shared original Torah tools

The real Heart `TorahEditorNativeHanlinOwner` now joins the original editor and
Inspector context before awaiting shared corpus preparation. Preparation cannot
recapture a later source revision or association scope. Retirement synchronously
revokes the pending canonical presentation while its original drain continues.

After preparation it installs the read-only Torah contributor through the SAME
canonical presentation host and original router before first mount/catalog.
Sefaria is network-enabled only for an explicitly selected Sefaria source;
Otzaria/Zayit remain a local provider subset. The contributor still requires the
original native consent, source lifetime and call ledger on every invocation.
The presentation-host forwarding default is denied, not a placeholder grant.

This composition requires the sibling Core `PinkhaHanlinTorahInstallation`/
`installReadOnlyTorah` feature to be combined by the parent PRO-02 owner before
native admission. Final main/release integration belongs to PRO-03. The shared
provider service has its own original-reader package pin; no second Hanlin engine,
dispatcher or history store is constructed. Quote mutation tools remain absent
until the original owner supplies an atomic native source-association receipt.

## Original drain before successor issuance

A new embedded presentation is issued only after the previous original native
and canonical SDK persistence barriers succeed. `revokeAndDrainForHandoff()` is
separate from ordinary nonthrowing dismissal. Its host-side default refuses an
unqualified barrier; the real native host must return the original settled
receipt outcome. The original receipt state also rejects uncertain persistence.
A failed barrier remains retained and blocks a successor.

Before awaiting that barrier, the actual Heart owner captures a read-only source
preparation witness through `PinkhaHanlinNativeAccess`'s existing projector,
source fence and selection/account notifications. It creates no new host session
or grant. After the await, the original native presentation must match this
same source, selection, account and scene. Every factory/installation callback
is followed by another exact context and owner check before publication.
Reentrant retirement cannot refresh or republish an old Kit intention.

This source additionally requires the sibling original-router
`invalidateAndDrainForHandoff()` feature. The parent combines that owned feature
before its single native validation; a Void cancellation return is never treated
as a successful native handoff receipt.
