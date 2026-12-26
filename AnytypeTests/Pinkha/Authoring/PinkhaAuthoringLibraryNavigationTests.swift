import Combine
import Foundation
import XCTest
@testable import Anytype

/// Exercises the production one-use state and the original destination/callback
/// types. Identity tokens here test local equality only; no UIKit Context, owner
/// acknowledgement, provider result or native permission is fabricated.
@MainActor
final class PinkhaAuthoringLibraryNavigationTests: XCTestCase {
    func testLibraryUsesOriginalWidgetsInTheCapturedSpaceAfterDismissal() throws {
        let identities = LibraryNavigationIdentities()
        let scope = identities.scope(spaceID: "space-e\u{0301}-אב")
        let overlay = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(overlay)
        let request = try XCTUnwrap(state.begin(destination: .library, scope: scope, requiresOverlay: true))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: overlay))
        XCTAssertTrue(state.overlayDidDismiss(overlay))
        let destination = try XCTUnwrap(state.take(id: request.id, currentScope: scope, dismissedOverlayID: overlay))
        guard case .widget(let data) = destination.screen else {
            return XCTFail("The Library must use the original Space widgets destination")
        }
        XCTAssertEqual(Data(data.spaceId.utf8), Data(scope.spaceID.utf8))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: overlay))
        withExtendedLifetime(identities) {}
    }

    func testRecentOpenDispatchUsesOriginalPageNavigationAndExactCapturedSpace() throws {
        let ids = LibraryNavigationIdentities()
        let rawSpace = "space-e\u{0301}-אב"
        let scope = ids.scope(spaceID: rawSpace)
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        let consumed = try XCTUnwrap(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        var received: [ScreenData] = []
        let navigation = PageNavigation(open: { received.append($0) }, pushHome: {}, pop: {},
            popToFirstInSpace: {}, replace: { _ in }, replaceHome: { _, _ in })
        navigation.open(consumed.screen)
        XCTAssertEqual(received.count, 1)
        guard case .editor(.recentOpen(let spaceID)) = try XCTUnwrap(received.first) else {
            return XCTFail("Must use the existing RecentOpen editor destination")
        }
        XCTAssertEqual(Data(spaceID.utf8), Data(rawSpace.utf8))
        XCTAssertNil(state.pending)
        withExtendedLifetime(ids) {}
    }

    func testRecentEditDispatchUsesOriginalNativeDestinationWithoutInferringAnObject() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope(spaceID: "original-space")
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: false))
        let consumed = try XCTUnwrap(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        guard case .editor(.recentEdit(let spaceID)) = consumed.screen else {
            return XCTFail("Must use the existing RecentEdit editor destination")
        }
        XCTAssertEqual(Data(spaceID.utf8), Data(scope.spaceID.utf8))
        XCTAssertEqual(consumed.scope.objectID, "original-document")
        XCTAssertEqual(consumed.destination, .recentEdit)
        withExtendedLifetime(ids) {}
    }

    func testEachAbsentOriginalIdentityRejectsLocalAdmission() {
        let ids = LibraryNavigationIdentities()
        let missing = [
            ids.scope(accountID: ""), ids.scope(spaceID: ""),
            ids.scope(objectID: ""), ids.scope(windowID: "")
        ]
        for scope in missing {
            var state = PinkhaAuthoringLibraryNavigation()
            XCTAssertFalse(scope.hasRequiredIDs)
            XCTAssertFalse(state.canBegin(scope: scope, requiresOverlay: false))
            XCTAssertNil(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
            XCTAssertNil(state.pending)
        }
        withExtendedLifetime(ids) {}
    }

    func testCanonicalEquivalentAccountSpaceDocumentAndWindowAliasesRemainDifferentScopes() {
        let ids = LibraryNavigationIdentities()
        let composed = "é"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let pairs = [
            (ids.scope(accountID: composed), ids.scope(accountID: decomposed)),
            (ids.scope(spaceID: composed), ids.scope(spaceID: decomposed)),
            (ids.scope(objectID: composed), ids.scope(objectID: decomposed)),
            (ids.scope(windowID: composed), ids.scope(windowID: decomposed))
        ]
        for (original, alias) in pairs {
            XCTAssertNotEqual(original, alias)
            XCTAssertTrue(original.hasRequiredIDs)
            XCTAssertTrue(alias.hasRequiredIDs)
        }
        withExtendedLifetime(ids) {}
    }

    func testReplacingAnyOriginalObjectIdentityRejectsTheRetainedIntent() throws {
        let ids = LibraryNavigationIdentities()
        let replacement = NSObject()
        let original = ids.scope()
        let replacements = [
            ids.scope(editor: replacement), ids.scope(model: replacement),
            ids.scope(document: replacement), ids.scope(window: replacement)
        ]
        for scope in replacements {
            var state = PinkhaAuthoringLibraryNavigation()
            let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: original, requiresOverlay: false))
            XCTAssertNotEqual(original, scope)
            XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
            XCTAssertNil(state.pending)
        }
        withExtendedLifetime((ids, replacement)) {}
    }

    func testCompactAdmissionRequiresAnActualPresentationIdentityAndWideAdmissionRejectsOne() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        XCTAssertNil(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        let presentation = PinkhaAuthoringOverlayPresentation()
        let actualID = try XCTUnwrap(presentation.appear())
        state.overlayDidPresent(actualID)
        XCTAssertFalse(state.canBegin(scope: scope, requiresOverlay: false))
        XCTAssertNil(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        XCTAssertEqual(request.overlayID, actualID)
        withExtendedLifetime(ids) {}
    }

    func testKnowingTheExpectedDismissalUUIDCannotConsumeBeforeTheRealCompletion() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        let presentation = PinkhaAuthoringOverlayPresentation()
        let actualID = try XCTUnwrap(presentation.appear())
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(actualID)
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: actualID))
        XCTAssertEqual(state.pending?.id, request.id)
        XCTAssertNil(state.completedOverlayID)
        let completed = try XCTUnwrap(presentation.dismiss())
        XCTAssertTrue(presentation.hasDismissed)
        XCTAssertTrue(state.overlayDidDismiss(completed))
        XCTAssertNotNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: completed))
        withExtendedLifetime(ids) {}
    }

    func testUnrelatedDismissalCannotRetireOrDispatchTheCurrentCompactRequest() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        let current = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(current)
        let request = try XCTUnwrap(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: true))
        XCTAssertFalse(state.overlayDidDismiss(UUID()))
        XCTAssertEqual(state.activeOverlayID, current)
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: UUID()))
        XCTAssertEqual(state.pending?.id, request.id)
        XCTAssertTrue(state.overlayDidDismiss(current))
        XCTAssertEqual(state.take(id: request.id, currentScope: scope, dismissedOverlayID: current)?.id, request.id)
        withExtendedLifetime(ids) {}
    }

    func testRepeatedAppearanceOfTheSameSheetDoesNotReplaceItsPendingIntent() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        let presentation = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(presentation)
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        state.overlayDidPresent(presentation)
        XCTAssertEqual(state.pending?.id, request.id)
        XCTAssertEqual(state.activeOverlayID, presentation)
        XCTAssertNil(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: true))
        withExtendedLifetime(ids) {}
    }

    func testNewActualSheetRetiresOldIntentAndOldDismissalCannotConsumeItsReplacement() throws {
        let ids = LibraryNavigationIdentities()
        let oldScope = ids.scope()
        let newScope = ids.scope(visit: UUID())
        let oldID = UUID(), newID = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(oldID)
        let oldRequest = try XCTUnwrap(state.begin(destination: .recentOpen, scope: oldScope, requiresOverlay: true))
        state.overlayDidPresent(newID)
        XCTAssertNil(state.pending)
        let current = try XCTUnwrap(state.begin(destination: .recentEdit, scope: newScope, requiresOverlay: true))
        XCTAssertFalse(state.overlayDidDismiss(oldID))
        XCTAssertNil(state.take(id: oldRequest.id, currentScope: newScope, dismissedOverlayID: oldID))
        XCTAssertEqual(state.pending?.id, current.id)
        XCTAssertTrue(state.overlayDidDismiss(newID))
        XCTAssertEqual(state.take(id: current.id, currentScope: newScope, dismissedOverlayID: newID)?.id, current.id)
        withExtendedLifetime(ids) {}
    }

    func testConsumptionPrecedesTheOriginalCallbackAndBlocksSynchronousReentrantDispatch() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        let consumed = try XCTUnwrap(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        var callbacks = 0
        var reentrantAccepted = false
        let navigation = PageNavigation(open: { _ in
            callbacks += 1
            XCTAssertNil(state.pending)
            reentrantAccepted = state.begin(destination: .recentEdit, scope: scope, requiresOverlay: false) != nil
            XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        }, pushHome: {}, pop: {}, popToFirstInSpace: {}, replace: { _ in }, replaceHome: { _, _ in })
        navigation.open(consumed.screen)
        XCTAssertEqual(callbacks, 1)
        XCTAssertFalse(reentrantAccepted)
        XCTAssertFalse(state.canBegin(scope: scope, requiresOverlay: false))
        withExtendedLifetime(ids) {}
    }

    func testWrongRequestIdentifierCannotConsumeOrEraseTheCurrentRequest() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let current = try XCTUnwrap(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: false))
        XCTAssertNil(state.take(id: UUID(), currentScope: scope, dismissedOverlayID: nil))
        XCTAssertEqual(state.pending?.id, current.id)
        XCTAssertNotNil(state.take(id: current.id, currentScope: scope, dismissedOverlayID: nil))
        withExtendedLifetime(ids) {}
    }

    func testChangedRawSpaceAtActualDismissalDropsTheOldIntentWithoutRetargeting() throws {
        let ids = LibraryNavigationIdentities()
        let original = ids.scope(spaceID: "e\u{0301}")
        let alias = ids.scope(spaceID: "é")
        let sheet = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(sheet)
        let current = try XCTUnwrap(state.begin(destination: .recentOpen, scope: original, requiresOverlay: true))
        XCTAssertTrue(state.overlayDidDismiss(sheet))
        XCTAssertNil(state.take(id: current.id, currentScope: alias, dismissedOverlayID: sheet))
        XCTAssertNil(state.pending)
        XCTAssertNil(state.take(id: current.id, currentScope: original, dismissedOverlayID: sheet))
        withExtendedLifetime(ids) {}
    }

    func testExplicitRetirementCannotBeRevivedByTheLateMatchingDismissal() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        let sheet = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(sheet)
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        state.retire()
        XCTAssertNil(state.pending)
        XCTAssertTrue(state.overlayDidDismiss(sheet))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: sheet))
        withExtendedLifetime(ids) {}
    }

    func testActualDetachDropsPendingAndCompletedPresentationState() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        let sheet = UUID()
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(sheet)
        let request = try XCTUnwrap(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: true))
        state.detach()
        XCTAssertNil(state.pending)
        XCTAssertNil(state.activeOverlayID)
        XCTAssertNil(state.completedOverlayID)
        XCTAssertFalse(state.overlayDidDismiss(sheet))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: sheet))
        withExtendedLifetime(ids) {}
    }

    func testOnlyANewLibraryVisitMayAdmitAnotherIntentAfterDispatch() throws {
        let ids = LibraryNavigationIdentities()
        let first = ids.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentEdit, scope: first, requiresOverlay: false))
        XCTAssertNotNil(state.take(id: request.id, currentScope: first, dismissedOverlayID: nil))
        state.retire()
        XCTAssertNil(state.begin(destination: .recentOpen, scope: first, requiresOverlay: false))
        let next = ids.scope(visit: UUID())
        let later = try XCTUnwrap(state.begin(destination: .recentOpen, scope: next, requiresOverlay: false))
        XCTAssertNotEqual(later.id, request.id)
        XCTAssertNotNil(state.take(id: later.id, currentScope: next, dismissedOverlayID: nil))
        withExtendedLifetime(ids) {}
    }

    func testWideIntentCannotBeConsumedThroughAnUnrelatedSheetCallback() throws {
        let ids = LibraryNavigationIdentities()
        let scope = ids.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        XCTAssertNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: UUID()))
        XCTAssertEqual(state.pending?.id, request.id)
        XCTAssertNotNil(state.take(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        withExtendedLifetime(ids) {}
    }

    func testDetachingAnIdleHostPublishesNothing() throws {
        let model = PinkhaAuthoringNativeHostModel()
        var changes = 0
        let subscription = model.objectWillChange.sink { _ in changes += 1 }
        model.disappear()
        model.disappear()
        XCTAssertEqual(changes, 0)

        let ids = LibraryNavigationIdentities()
        var state = PinkhaAuthoringLibraryNavigation()
        XCTAssertTrue(state.isDetached)
        _ = try XCTUnwrap(state.begin(destination: .library, scope: ids.scope(), requiresOverlay: false))
        XCTAssertFalse(state.isDetached)
        state.detach()
        XCTAssertTrue(state.isDetached)
        withExtendedLifetime((ids, subscription)) {}
    }
}

private final class LibraryNavigationIdentities {
    let editor = NSObject()
    let model = NSObject()
    let document = NSObject()
    let window = NSObject()
    let visit = UUID()

    func scope(accountID: String = "original-account", spaceID: String = "original-space",
               objectID: String = "original-document", windowID: String = "original-window",
               editor: NSObject? = nil, model: NSObject? = nil, document: NSObject? = nil,
               window: NSObject? = nil, visit: UUID? = nil) -> PinkhaAuthoringLibraryNavigation.Scope {
        .init(accountID: accountID, spaceID: spaceID, objectID: objectID, windowID: windowID,
            editorIdentity: ObjectIdentifier(editor ?? self.editor),
            modelIdentity: ObjectIdentifier(model ?? self.model),
            documentIdentity: ObjectIdentifier(document ?? self.document),
            windowIdentity: ObjectIdentifier(window ?? self.window),
            libraryPresentationID: visit ?? self.visit)
    }
}
