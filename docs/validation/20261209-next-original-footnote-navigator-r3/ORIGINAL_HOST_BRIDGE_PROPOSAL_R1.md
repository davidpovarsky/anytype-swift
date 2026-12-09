# Original host bridge proposal — NOT APPLIED

Target held file: Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift  
Exact current preimage: **706f0b2404dd0c3a36aabcc8425e3a1ce0f97f7a**, **49,737 bytes**.  
Consumer source: **8c997abefa7206fc481f31869d3e9734926800d0**.

**This document does not grant or apply edits to the original file.** Original 019/FINAL04/FINAL02 ownership remains held. Only the five new consumer components are authorized in this delivery. The owner must confirm the exact seam or provide the original bridge handoff.

The proposed delta has five additive locations. Every existing line, including the old item() method, old footnotes destination, all existing authorizations, snapshot/read/write methods, navigation generation/dismissal methods, research/history and ExportView must remain byte-exact. Removing the additions must recover the full preimage.

## 1. Original controller factory and body handoff

Add immediately before the existing private static blockID(input:editor:) declaration, without replacing any old method:

~~~swift
func makeFootnoteNavigator(
    id: UUID,
    presentationIsCurrent: @escaping @MainActor () -> Bool
) throws -> PinkhaNativeFootnoteNavigator {
    try authorizeRead()
    guard let editor else { throw Failure.staleDocument }
    return try PinkhaNativeFootnoteNavigator(id: id, controller: self, editor: editor,
        presentationIsCurrent: presentationIsCurrent,
        navigateBody: { [weak self] request in
            guard let self else { throw Failure.staleDocument }
            try self.navigateFootnoteNavigatorBody(request)
        })
}

private func navigateFootnoteNavigatorBody(
    _ request: PinkhaNativeFootnoteNavigator.BodyNavigation
) throws {
    try authorizeRead()
    try request.validateBeforeDismissal()
    let generation = beginNavigation()
    performAfterDismiss(forNavigation: generation) { [self] in
        guard generation == navigationGeneration else { return }
        navigationTask = Task { @MainActor [weak self] in
            guard let self else { return }
            defer {
                if generation == self.navigationGeneration {
                    self.navigationTask = nil
                    self.dismissalHandoffGeneration = nil
                }
            }
            do {
                try await request.revealAfterActualDismissal {
                    try self.authorizeRead()
                    guard generation == self.navigationGeneration else {
                        throw CancellationError()
                    }
                }
            } catch is CancellationError {
                // The existing owner cancellation remains authoritative.
            } catch {
                guard generation == self.navigationGeneration else { return }
                self.showNativeMessage(PinkhaAuthoringMessages.message(for: error))
            }
        }
    }
}
~~~

The request already retains the full canonical row witness, original source fence, an unchanged accepted UIKit chain, and document-only retained identity. The latter does not admit a reveal. The new consumer method creates a fresh uncovered Context only when the original controller's actual dismissal completion calls it. The existing beginNavigation, performAfterDismiss, navigationTask and dismissalHandoffGeneration implementations remain unchanged.

The original reference path needs no new controller method: the consumer calls controller.navigateReference(anchor, bodyBlockID:) directly.

## 2. New destination case

Add a separate case before the existing var id; leave the old case line untouched:

~~~swift
case footnoteNavigator
~~~

## 3. Retain the concrete child session

Add one independent State immediately after the current research State:

~~~swift
@State private var footnoteNavigator: PinkhaNativeFootnoteNavigator?
~~~

The child must be created before assigning the destination. An arbitrary non-nil child is not sufficient: the host predicate must match the fresh session ID and the actual current destination. The original native Context separately verifies the editor, account, owner, window and full UIKit chain.

## 4. Dedicated menu button

Add immediately after the existing item(.footnotes, ...) line. Do not change the original item() implementation:

~~~swift
Button {
    guard destination == nil else { return }
    controller.cancelPendingNavigation()
    let id = UUID()
    let currentDestination = $destination
    let currentNavigator = $footnoteNavigator
    do {
        let next = try controller.makeFootnoteNavigator(id: id,
            presentationIsCurrent: {
                currentDestination.wrappedValue == .footnoteNavigator
                    && currentNavigator.wrappedValue?.id == id
                    && currentNavigator.wrappedValue?.isRetired == false
            })
        footnoteNavigator = next
        destination = .footnoteNavigator
    } catch {
        controller.message = PinkhaAuthoringMessages.message(for: error)
    }
} label: {
    Label(tr("ניווט בהערות שוליים", "Footnote navigator"),
          systemImage: "list.number")
}
.accessibilityIdentifier("pinkha.authoring.open.footnoteNavigator")
~~~

The new session releases its stored host predicate on actual retirement/Close. That breaks a binding-to-session retention cycle after its view disappears. The original owner still must check real presentation failure/retirement behavior and confirm that no older route can retain or invoke this child. No default-success predicate is supplied.

## 5. New destination view

Add a separate switch case before the existing .footnotes case:

~~~swift
case .footnoteNavigator:
    if let footnoteNavigator {
        PinkhaFootnoteNavigatorView(session: footnoteNavigator)
    }
~~~

The view invokes the original controller's explicit Close cancellation and passive presentationDidDisappear semantics. Its session retains only a matching accepted body handoff after its own disappearance. Both the original workspace and the new child may observe dismissal; stale or duplicate child callbacks cannot manufacture handoff authority.

## Required original-owner acceptance

Before any claim of reachability, the actual original owner must review and wire the above narrow seams or hand off an exact source equivalent, preserve the old 49,737 bytes by inverse verification, and validate the actual retained child/presentation lifecycle. Root is the sole shared-candidate writer.

No change to these old bodies is proposed:
- authorizeRead / authorizeWrite / canEdit / snapshot / researchModel;
- beginNavigation / cancelPendingNavigation / performAfterDismiss / presentationDidDisappear;
- original native anchor and reference resolution;
- old footnotes manager, native body writes, history/Undo;
- all ExportView and original exporter/provider/SDK code.

Source compilation and all real Core/App/UIKit/device checks remain NOT_RUN. A successful static snippet review is not native acceptance.
