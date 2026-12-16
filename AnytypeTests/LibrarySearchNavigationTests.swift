import Foundation
import XCTest
@testable import Anytype

/// Real production request/take/dispatch types. These local Scope identities
/// are fixture values, not mounted UIKit or original native Context evidence.
@MainActor
final class LibrarySearchNavigationTests: XCTestCase {
    func testWideSearchDispatchCallsOnlyOriginalPageNavigationOpenSearchOnce() throws {
        let identities = LibrarySearchIdentityFixture()
        let rawSpace = "space-e\u{0301}-אב"
        let scope = identities.scope(spaceID: rawSpace)
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        let dispatch = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        var searches = 0
        var otherRoutes = 0
        let navigation = PageNavigation(open: { _ in otherRoutes += 1 }, pushHome: { otherRoutes += 1 },
            pop: { otherRoutes += 1 }, popToFirstInSpace: { otherRoutes += 1 },
            replace: { _ in otherRoutes += 1 }, openSearch: { searches += 1 },
            replaceHome: { _, _ in otherRoutes += 1 })
        XCTAssertEqual(dispatch.requestID, request.id)
        XCTAssertEqual(Data(dispatch.scope.spaceID.utf8), Data(rawSpace.utf8))
        XCTAssertNil(request.overlayID)
        XCTAssertNil(state.pendingSearch)
        XCTAssertTrue(dispatch.perform(using: navigation))
        XCTAssertFalse(dispatch.perform(using: navigation))
        XCTAssertEqual(searches, 1)
        XCTAssertEqual(otherRoutes, 0)
        withExtendedLifetime(identities) {}
    }

    func testCompactSearchCannotBeTakenBeforeActualMatchingDismissal() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        let presentation = PinkhaAuthoringOverlayPresentation()
        let actualID = try XCTUnwrap(presentation.appear())
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(actualID)
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: true))
        XCTAssertEqual(request.overlayID, actualID)
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: actualID))
        XCTAssertEqual(state.pendingSearch?.id, request.id)
        let completion = try XCTUnwrap(presentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completion))
        let dispatch = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: completion))
        var calls = 0
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        XCTAssertEqual(calls, 1)
        XCTAssertNil(presentation.dismiss())
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: completion))
        withExtendedLifetime(identities) {}
    }

    func testOldPresentationCannotAcknowledgeNewSearchRequest() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        let oldPresentation = PinkhaAuthoringOverlayPresentation()
        let currentPresentation = PinkhaAuthoringOverlayPresentation()
        let oldID = try XCTUnwrap(oldPresentation.appear())
        let currentID = try XCTUnwrap(currentPresentation.appear())
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(oldID)
        let old = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: true))
        state.overlayDidPresent(currentID)
        let current = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: true))
        let oldCompletion = try XCTUnwrap(oldPresentation.dismiss())
        XCTAssertFalse(state.overlayDidDismiss(oldCompletion))
        XCTAssertNil(state.takeSearch(id: old.id, currentScope: scope, dismissedOverlayID: oldCompletion))
        XCTAssertNil(state.takeSearch(id: current.id, currentScope: scope, dismissedOverlayID: oldCompletion))
        XCTAssertEqual(state.pendingSearch?.id, current.id)
        let completion = try XCTUnwrap(currentPresentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completion))
        XCTAssertEqual(state.takeSearch(id: current.id, currentScope: scope,
                                       dismissedOverlayID: completion)?.requestID, current.id)
        withExtendedLifetime(identities) {}
    }

    func testCompactAdmissionRequiresActualOverlayAndWideAdmissionRejectsOne() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: true))
        let presentation = PinkhaAuthoringOverlayPresentation()
        let id = try XCTUnwrap(presentation.appear())
        state.overlayDidPresent(id)
        XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNotNil(state.beginSearch(scope: scope, requiresOverlay: true))
        withExtendedLifetime(identities) {}
    }

    func testWideSearchRejectsInventedDismissalWithoutConsumingPendingRequest() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: UUID()))
        XCTAssertEqual(state.pendingSearch?.id, request.id)
        XCTAssertNotNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        withExtendedLifetime(identities) {}
    }

    func testWrongRequestIdentityLeavesCurrentSearchPending() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNil(state.takeSearch(id: UUID(), currentScope: scope, dismissedOverlayID: nil))
        XCTAssertEqual(state.pendingSearch?.id, request.id)
        XCTAssertEqual(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil)?.requestID,
                       request.id)
        withExtendedLifetime(identities) {}
    }

    func testEachMissingRawIdentityRejectsSearchAdmission() {
        let identities = LibrarySearchIdentityFixture()
        let invalid = [identities.scope(accountID: ""), identities.scope(spaceID: ""),
                       identities.scope(objectID: ""), identities.scope(windowID: "")]
        for scope in invalid {
            var state = PinkhaAuthoringLibraryNavigation()
            XCTAssertFalse(state.canBegin(scope: scope, requiresOverlay: false))
            XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: false))
            XCTAssertNil(state.pendingSearch)
        }
        withExtendedLifetime(identities) {}
    }

    func testChangingAnyRawAccountSpaceDocumentOrWindowRejectsSearchTake() throws {
        let identities = LibrarySearchIdentityFixture()
        let original = identities.scope()
        let replacements = [identities.scope(accountID: "another-account"),
            identities.scope(spaceID: "another-space"), identities.scope(objectID: "another-document"),
            identities.scope(windowID: "another-window")]
        for replacement in replacements {
            var state = PinkhaAuthoringLibraryNavigation()
            let request = try XCTUnwrap(state.beginSearch(scope: original, requiresOverlay: false))
            XCTAssertNil(state.takeSearch(id: request.id, currentScope: replacement, dismissedOverlayID: nil))
            XCTAssertNil(state.pendingSearch)
        }
        withExtendedLifetime(identities) {}
    }

    func testCanonicalEquivalentUnicodeIsNotTheSameOriginalSearchScope() throws {
        let identities = LibrarySearchIdentityFixture()
        let composed = "é"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let pairs = [(identities.scope(accountID: composed), identities.scope(accountID: decomposed)),
            (identities.scope(spaceID: composed), identities.scope(spaceID: decomposed)),
            (identities.scope(objectID: composed), identities.scope(objectID: decomposed)),
            (identities.scope(windowID: composed), identities.scope(windowID: decomposed))]
        for (before, after) in pairs {
            XCTAssertNotEqual(before, after)
            var state = PinkhaAuthoringLibraryNavigation()
            let request = try XCTUnwrap(state.beginSearch(scope: before, requiresOverlay: false))
            XCTAssertNil(state.takeSearch(id: request.id, currentScope: after, dismissedOverlayID: nil))
            XCTAssertNil(state.pendingSearch)
        }
        withExtendedLifetime(identities) {}
    }

    func testReplacementOfAnyOriginalObjectIdentityRejectsSearchTake() throws {
        let identities = LibrarySearchIdentityFixture()
        let replacement = NSObject()
        let scope = identities.scope()
        let others = [identities.scope(editor: replacement), identities.scope(model: replacement),
                      identities.scope(document: replacement), identities.scope(window: replacement)]
        for other in others {
            var state = PinkhaAuthoringLibraryNavigation()
            let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
            XCTAssertNil(state.takeSearch(id: request.id, currentScope: other, dismissedOverlayID: nil))
            XCTAssertNil(state.pendingSearch)
        }
        withExtendedLifetime((identities, replacement)) {}
    }

    func testNewLibraryVisitCannotConsumeEarlierSearchRequest() throws {
        let identities = LibrarySearchIdentityFixture()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: identities.scope(), requiresOverlay: false))
        let later = identities.scope(visit: UUID())
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: later, dismissedOverlayID: nil))
        XCTAssertNil(state.pendingSearch)
        XCTAssertNotNil(state.beginSearch(scope: later, requiresOverlay: false))
        withExtendedLifetime(identities) {}
    }

    func testRepeatedSearchAdmissionCannotReplaceOriginalPendingRequest() throws {
        let identities = LibrarySearchIdentityFixture()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: identities.scope(), requiresOverlay: false))
        XCTAssertNil(state.beginSearch(scope: identities.scope(), requiresOverlay: false))
        XCTAssertNil(state.beginSearch(scope: identities.scope(visit: UUID()), requiresOverlay: false))
        XCTAssertEqual(state.pendingSearch?.id, request.id)
        withExtendedLifetime(identities) {}
    }

    func testPendingRecentAndSearchUseTheSameExclusiveAdmission() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        let destinations: [PinkhaAuthoringLibraryDestination] = [.recentOpen, .recentEdit]
        for destination in destinations {
            var state = PinkhaAuthoringLibraryNavigation()
            let recent = try XCTUnwrap(state.begin(destination: destination, scope: scope, requiresOverlay: false))
            XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: false))
            XCTAssertEqual(state.pending?.id, recent.id)
            state.retire()
            let search = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
            XCTAssertNil(state.begin(destination: destination, scope: scope, requiresOverlay: false))
            XCTAssertEqual(state.pendingSearch?.id, search.id)
            XCTAssertNil(state.pending)
        }
        withExtendedLifetime(identities) {}
    }

    func testConsumedSearchBlocksRecentAndSearchUntilANewVisit() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        _ = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNil(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        XCTAssertNil(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: false))
        XCTAssertNotNil(state.beginSearch(scope: identities.scope(visit: UUID()), requiresOverlay: false))
        withExtendedLifetime(identities) {}
    }

    func testConsumedRecentAlsoBlocksSearchInTheSameVisit() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let recent = try XCTUnwrap(state.begin(destination: .recentEdit, scope: scope, requiresOverlay: false))
        _ = try XCTUnwrap(state.take(id: recent.id, currentScope: scope, dismissedOverlayID: nil))
        XCTAssertNil(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNotNil(state.beginSearch(scope: identities.scope(visit: UUID()), requiresOverlay: false))
        withExtendedLifetime(identities) {}
    }

    func testRetireDropsPendingSearchWithoutAllowingItsOldRequestToTakeANewOne() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let old = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        state.retire()
        XCTAssertNil(state.pendingSearch)
        let current = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        XCTAssertNil(state.takeSearch(id: old.id, currentScope: scope, dismissedOverlayID: nil))
        XCTAssertEqual(state.pendingSearch?.id, current.id)
        XCTAssertNotNil(state.takeSearch(id: current.id, currentScope: scope, dismissedOverlayID: nil))
        withExtendedLifetime(identities) {}
    }

    func testDetachRetiresPendingOverlayAndConsumedVisitTogether() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let presentation = PinkhaAuthoringOverlayPresentation()
        let id = try XCTUnwrap(presentation.appear())
        state.overlayDidPresent(id)
        let old = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: true))
        state.detach()
        XCTAssertNil(state.pendingSearch)
        XCTAssertNil(state.pending)
        XCTAssertNil(state.activeOverlayID)
        XCTAssertNil(state.completedOverlayID)
        XCTAssertFalse(state.overlayDidDismiss(id))
        XCTAssertNil(state.takeSearch(id: old.id, currentScope: scope, dismissedOverlayID: id))
        XCTAssertNotNil(state.beginSearch(scope: identities.scope(visit: UUID()), requiresOverlay: false))
        withExtendedLifetime(identities) {}
    }

    func testRepeatedActualPresentationDoesNotRetireAdmittedSearch() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let presentation = PinkhaAuthoringOverlayPresentation()
        let id = try XCTUnwrap(presentation.appear())
        state.overlayDidPresent(id)
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: true))
        state.overlayDidPresent(id)
        XCTAssertEqual(state.pendingSearch?.id, request.id)
        XCTAssertNil(presentation.appear())
        XCTAssertTrue(state.overlayDidDismiss(try XCTUnwrap(presentation.dismiss())))
        XCTAssertNotNil(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: id))
        withExtendedLifetime(identities) {}
    }

    func testDispatchConsumesBeforeReentrantOriginalCallback() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        let dispatch = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        var callbacks = 0
        var repeatedDispatch: Bool?
        var reentrantAdmission: PinkhaAuthoringLibraryNavigation.SearchRequest?
        let navigation = librarySearchTestNavigation {
            callbacks += 1
            repeatedDispatch = dispatch.perform(using: librarySearchTestNavigation { callbacks += 100 })
            reentrantAdmission = state.beginSearch(scope: scope, requiresOverlay: false)
        }
        XCTAssertTrue(dispatch.perform(using: navigation))
        XCTAssertEqual(callbacks, 1)
        XCTAssertEqual(repeatedDispatch, false)
        XCTAssertNil(reentrantAdmission)
        XCTAssertNil(state.pendingSearch)
        withExtendedLifetime(identities) {}
    }

    func testOriginalRecentDestinationRemainsExactAfterSearchRetirement() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope(spaceID: "exact-מרחב")
        var state = PinkhaAuthoringLibraryNavigation()
        _ = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        state.retire()
        let recent = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: false))
        let taken = try XCTUnwrap(state.take(id: recent.id, currentScope: scope, dismissedOverlayID: nil))
        guard case .editor(.recentOpen(let spaceID)) = taken.screen else {
            return XCTFail("Search must not replace the original Recent destination")
        }
        XCTAssertEqual(Data(spaceID.utf8), Data(scope.spaceID.utf8))
        XCTAssertNil(state.pendingSearch)
        withExtendedLifetime(identities) {}
    }

    func testSearchTakeClearsPendingStateEvenWhenOriginalCallbackDoesNothing() throws {
        let identities = LibrarySearchIdentityFixture()
        let scope = identities.scope()
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: scope, requiresOverlay: false))
        let dispatch = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: scope, dismissedOverlayID: nil))
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation {}))
        XCTAssertNil(state.pendingSearch)
        XCTAssertFalse(dispatch.perform(using: librarySearchTestNavigation {}))
        XCTAssertFalse(state.canBegin(scope: scope, requiresOverlay: false))
        // The Void callback is not asserted to have opened, loaded or closed UI.
        withExtendedLifetime(identities) {}
    }
}

@MainActor
func librarySearchTestNavigation(_ search: @escaping () -> Void) -> PageNavigation {
    PageNavigation(open: { _ in }, pushHome: {}, pop: {}, popToFirstInSpace: {},
                   replace: { _ in }, openSearch: search, replaceHome: { _, _ in })
}

@MainActor
final class LibrarySearchIdentityFixture {
    let editor = NSObject()
    let model = NSObject()
    let document = NSObject()
    let window = NSObject()
    let visit = UUID()

    func scope(accountID: String = "search-account", spaceID: String = "search-space",
               objectID: String = "search-document", windowID: String = "search-window",
               editor: NSObject? = nil, model: NSObject? = nil,
               document: NSObject? = nil, window: NSObject? = nil,
               visit: UUID? = nil) -> PinkhaAuthoringLibraryNavigation.Scope {
        .init(accountID: accountID, spaceID: spaceID, objectID: objectID, windowID: windowID,
              editorIdentity: ObjectIdentifier(editor ?? self.editor),
              modelIdentity: ObjectIdentifier(model ?? self.model),
              documentIdentity: ObjectIdentifier(document ?? self.document),
              windowIdentity: ObjectIdentifier(window ?? self.window),
              libraryPresentationID: visit ?? self.visit)
    }
}
