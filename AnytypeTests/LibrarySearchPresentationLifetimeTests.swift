import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Uses the actual Sidebar model, rendered Button factory, original InfoContainer
/// and actual EditorLayout presentation object. Native Context stays unmocked;
/// mounted UI, original permissions and search results require native acceptance.
@MainActor
final class LibrarySearchPresentationLifetimeTests: XCTestCase {
    func testActualRenderedSearchCallbackAdmitsItsCurrentOriginalSidebar() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var received: PinkhaAuthoringLibraryNavigation.SearchRequest?
        let savedButton = action.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                received = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }
        savedButton()
        let request = try XCTUnwrap(received)
        XCTAssertEqual(action.libraryPresentationID, fixture.model.libraryPresentationID)
        XCTAssertEqual(request.scope, fixture.scope)
        let dispatch = try XCTUnwrap(state.takeSearch(id: request.id, currentScope: fixture.scope, dismissedOverlayID: nil))
        var calls = 0
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        savedButton()
        XCTAssertEqual(calls, 1)
        XCTAssertNil(received)
        XCTAssertNil(state.pendingSearch)
    }

    func testSavedButtonFromBeforeCloseAndReopenCannotAdoptNewVisit() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let old = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var oldCalls = 0
        let savedOld = old.callback { _ in oldCalls += 1 }
        fixture.model.state.isPresented = false
        fixture.model.state.isPresented = true
        XCTAssertNotEqual(old.libraryPresentationID, fixture.model.libraryPresentationID)
        savedOld()
        XCTAssertEqual(oldCalls, 0)
        let current = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var request: PinkhaAuthoringLibraryNavigation.SearchRequest?
        current.callback { action in
            action.withCurrentSidebar(fixture.model) {
                request = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }()
        XCTAssertNotNil(request)
        XCTAssertEqual(state.pendingSearch?.id, request?.id)
    }

    func testSavedButtonFromLibraryDocumentLibraryCannotAdoptLaterVisit() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var calls = 0
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        let saved = action.callback { _ in calls += 1 }
        fixture.model.state.page = .document
        fixture.model.state.page = .library
        saved()
        XCTAssertEqual(calls, 0)
        XCTAssertNotEqual(action.libraryPresentationID, fixture.model.libraryPresentationID)
    }

    func testActualHostEntryGateRejectsDifferentMountedSidebarWithSameRawIDs() {
        let first = LibrarySearchVisitFixture()
        let second = LibrarySearchVisitFixture()
        defer { first.finish(); second.finish() }
        XCTAssertEqual(first.document.spaceId, second.document.spaceId)
        XCTAssertEqual(first.document.objectId, second.document.objectId)
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: first.model)
        var admitted = 0
        action.callback { rendered in
            rendered.withCurrentSidebar(second.model) { admitted += 1 }
        }()
        XCTAssertEqual(admitted, 0)
        action.withCurrentSidebar(first.model) { admitted += 1 }
        XCTAssertEqual(admitted, 1)
    }

    func testVisitReplacedBetweenButtonFactoryAndHostEntryIsRejected() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var delivered = 0
        var admitted = 0
        action.callback { rendered in
            delivered += 1
            fixture.model.state.isPresented = false
            fixture.model.state.isPresented = true
            rendered.withCurrentSidebar(fixture.model) { admitted += 1 }
        }()
        XCTAssertEqual(delivered, 1)
        XCTAssertEqual(admitted, 0)
    }

    func testRenderedActionRejectsInvalidatedOriginalSidebar() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var calls = 0
        let saved = action.callback { _ in calls += 1 }
        fixture.model.invalidate()
        saved()
        action.withCurrentSidebar(fixture.model) { calls += 1 }
        XCTAssertEqual(calls, 0)
        XCTAssertFalse(fixture.model.supportsLibraryNavigation)
    }

    func testRenderedActionRejectsClosedOriginalDocumentBeforeAdmission() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var calls = 0
        let saved = action.callback { _ in calls += 1 }
        fixture.document.setOpened(false)
        saved()
        action.withCurrentSidebar(fixture.model) { calls += 1 }
        XCTAssertEqual(calls, 0)
        XCTAssertFalse(fixture.model.supportsLibraryNavigation)
    }

    func testOriginalSidebarCurrentAuthorityFailureRejectsSavedAction() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var calls = 0
        fixture.authority.current = false
        action.callback { _ in calls += 1 }()
        action.withCurrentSidebar(fixture.model) { calls += 1 }
        XCTAssertEqual(calls, 0)
        // This fixture boolean exercises the original consumer callback only.
        // It does not impersonate an original native owner or permission grant.
    }

    func testNilMountedSidebarCannotReceiveRenderedSearchAction() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var calls = 0
        action.callback { rendered in
            rendered.withCurrentSidebar(nil) { calls += 1 }
        }()
        XCTAssertEqual(calls, 0)
    }

    func testCompactAdmittedCloseKeepsOriginalVisitUntilActualDismissal() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let presentation = PinkhaAuthoringOverlayPresentation()
        let id = try XCTUnwrap(presentation.appear())
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(id)
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var request: PinkhaAuthoringLibraryNavigation.SearchRequest?
        action.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                request = state.beginSearch(scope: fixture.scope, requiresOverlay: true)
            }
        }()
        let original = try XCTUnwrap(request)
        fixture.model.state.isPresented = false
        XCTAssertEqual(original.scope.libraryPresentationID, fixture.model.libraryPresentationID)
        XCTAssertNil(state.takeSearch(id: original.id, currentScope: fixture.scope, dismissedOverlayID: nil))
        var inadmissibleCallback = 0
        action.callback { _ in inadmissibleCallback += 1 }()
        XCTAssertEqual(inadmissibleCallback, 0)
        let completion = try XCTUnwrap(presentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completion))
        let dispatch = try XCTUnwrap(state.takeSearch(id: original.id, currentScope: fixture.scope,
                                                     dismissedOverlayID: completion))
        var calls = 0
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        XCTAssertEqual(calls, 1)
        XCTAssertNil(presentation.dismiss())
    }

    func testWideCloseThenExplicitReopenCreatesANewEligibleSearchVisit() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let originalScope = fixture.scope
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        var request: PinkhaAuthoringLibraryNavigation.SearchRequest?
        action.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                request = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }()
        fixture.model.state.isPresented = false
        let admitted = try XCTUnwrap(request)
        let dispatch = try XCTUnwrap(state.takeSearch(id: admitted.id, currentScope: fixture.scope, dismissedOverlayID: nil))
        var calls = 0
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        XCTAssertEqual(fixture.scope, originalScope)
        fixture.model.state.isPresented = true
        XCTAssertNotEqual(fixture.scope.libraryPresentationID, originalScope.libraryPresentationID)
        XCTAssertTrue(state.canBegin(scope: fixture.scope, requiresOverlay: false))
        action.callback { _ in calls += 100 }()
        XCTAssertEqual(calls, 1)
        let fresh = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        fresh.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                request = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }()
        XCTAssertEqual(state.pendingSearch?.scope, fixture.scope)
    }

    func testOldActualSheetCompletionCannotTakeReopenedSearch() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let oldPresentation = PinkhaAuthoringOverlayPresentation()
        let oldID = try XCTUnwrap(oldPresentation.appear())
        state.overlayDidPresent(oldID)
        let old = try XCTUnwrap(state.beginSearch(scope: fixture.scope, requiresOverlay: true))
        fixture.model.state.isPresented = false
        fixture.model.state.isPresented = true
        let currentPresentation = PinkhaAuthoringOverlayPresentation()
        let currentID = try XCTUnwrap(currentPresentation.appear())
        state.overlayDidPresent(currentID)
        let current = try XCTUnwrap(state.beginSearch(scope: fixture.scope, requiresOverlay: true))
        let stale = try XCTUnwrap(oldPresentation.dismiss())
        XCTAssertFalse(state.overlayDidDismiss(stale))
        XCTAssertNil(state.takeSearch(id: old.id, currentScope: fixture.scope, dismissedOverlayID: stale))
        XCTAssertEqual(state.pendingSearch?.id, current.id)
        let completion = try XCTUnwrap(currentPresentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completion))
        XCTAssertNotNil(state.takeSearch(id: current.id, currentScope: fixture.scope,
                                         dismissedOverlayID: completion))
    }

    func testSearchAndOriginalRecentRenderedCallbacksCompeteForOneRequest() throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let search = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        let recent = PinkhaAuthoringLibraryRenderedAction(sidebar: fixture.model, destination: .recentEdit)
        var recentRequest: PinkhaAuthoringLibraryNavigation.Request?
        recent.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) { destination in
                recentRequest = state.begin(destination: destination, scope: fixture.scope, requiresOverlay: false)
            }
        }()
        let originalRecent = try XCTUnwrap(recentRequest)
        var searchRequest: PinkhaAuthoringLibraryNavigation.SearchRequest?
        search.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                searchRequest = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }()
        XCTAssertNil(searchRequest)
        XCTAssertEqual(state.pending?.id, originalRecent.id)
        state.retire()
        search.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                searchRequest = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }()
        let admittedSearch = try XCTUnwrap(searchRequest)
        recent.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) { destination in
                recentRequest = state.begin(destination: destination, scope: fixture.scope, requiresOverlay: false)
            }
        }()
        XCTAssertNil(recentRequest)
        XCTAssertEqual(state.pendingSearch?.id, admittedSearch.id)
    }

    func testDifferentOriginalSceneCannotConsumeRetainedSearch() throws {
        let first = LibrarySearchVisitFixture(windowID: "window-A")
        let second = LibrarySearchVisitFixture(windowID: "window-B")
        defer { first.finish(); second.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: first.scope, requiresOverlay: false))
        XCTAssertNotEqual(first.scope.windowIdentity, second.scope.windowIdentity)
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: second.scope, dismissedOverlayID: nil))
        XCTAssertNil(state.pendingSearch)
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: first.model)
        var calls = 0
        action.withCurrentSidebar(second.model) { calls += 1 }
        XCTAssertEqual(calls, 0)
    }

    func testDifferentOriginalSpaceCannotConsumeRetainedSearch() throws {
        let first = LibrarySearchVisitFixture(spaceID: "space-A")
        let second = LibrarySearchVisitFixture(spaceID: "space-B")
        defer { first.finish(); second.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.beginSearch(scope: first.scope, requiresOverlay: false))
        XCTAssertNotEqual(Data(first.scope.spaceID.utf8), Data(second.scope.spaceID.utf8))
        XCTAssertNil(state.takeSearch(id: request.id, currentScope: second.scope, dismissedOverlayID: nil))
        XCTAssertNil(state.pendingSearch)
    }

    func testUnchangedOriginalStateDoesNotInvalidateRenderedSearchAction() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        let original = fixture.model.libraryPresentationID
        fixture.model.state = fixture.model.state
        fixture.model.state.page = .library
        fixture.model.state.isPresented = true
        var calls = 0
        action.callback { _ in calls += 1 }()
        XCTAssertEqual(calls, 1)
        XCTAssertEqual(original, fixture.model.libraryPresentationID)
    }

    func testOriginalDocumentContentChangeDoesNotRelabelLibraryVisit() {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        let original = fixture.model.libraryPresentationID
        fixture.document.replaceHeading("updated-original-heading")
        var calls = 0
        action.callback { _ in calls += 1 }()
        XCTAssertEqual(calls, 1)
        XCTAssertEqual(original, fixture.model.libraryPresentationID)
        XCTAssertNotNil(fixture.document.infoContainer.get(id: "updated-original-heading"))
    }

    func testSuspendedActualSavedCallbackRejectsVisitReplacementBeforeEntry() async throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let gate = LibrarySearchCallbackGate()
        var calls = 0
        let saved = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
            .callback { _ in calls += 1 }
        let task = Task { @MainActor in await gate.wait(); saved() }
        defer { gate.release(); task.cancel() }
        await gate.waitForArrival()
        XCTAssertTrue(gate.arrived)
        fixture.model.state.isPresented = false
        fixture.model.state.isPresented = true
        gate.release()
        await task.value
        XCTAssertEqual(calls, 0)
    }

    func testSuspendedActualCallbackKeepsUnchangedVisitAndDispatchesOnce() async throws {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let gate = LibrarySearchCallbackGate()
        var state = PinkhaAuthoringLibraryNavigation()
        var request: PinkhaAuthoringLibraryNavigation.SearchRequest?
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
        let saved = action.callback { rendered in
            rendered.withCurrentSidebar(fixture.model) {
                request = state.beginSearch(scope: fixture.scope, requiresOverlay: false)
            }
        }
        let task = Task { @MainActor in await gate.wait(); saved() }
        defer { gate.release(); task.cancel() }
        await gate.waitForArrival()
        XCTAssertTrue(gate.arrived)
        gate.release()
        await task.value
        let admitted = try XCTUnwrap(request)
        let dispatch = try XCTUnwrap(state.takeSearch(id: admitted.id, currentScope: fixture.scope, dismissedOverlayID: nil))
        var calls = 0
        XCTAssertTrue(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        XCTAssertFalse(dispatch.perform(using: librarySearchTestNavigation { calls += 1 }))
        XCTAssertEqual(calls, 1)
    }

    func testSearchCallbackCannotRestoreAnInvalidatedPresentationAfterSuspension() async {
        let fixture = LibrarySearchVisitFixture()
        defer { fixture.finish() }
        let gate = LibrarySearchCallbackGate()
        var calls = 0
        let saved = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: fixture.model)
            .callback { _ in calls += 1 }
        let task = Task { @MainActor in await gate.wait(); saved() }
        defer { gate.release(); task.cancel() }
        await gate.waitForArrival()
        XCTAssertTrue(gate.arrived)
        fixture.model.invalidate()
        gate.release()
        await task.value
        XCTAssertEqual(calls, 0)
        XCTAssertFalse(fixture.model.supportsLibraryNavigation)
    }
}

@MainActor
private final class LibrarySearchCallbackGate {
    private var continuation: CheckedContinuation<Void, Never>?
    private var arrivalContinuation: CheckedContinuation<Void, Never>?
    private var released = false
    private(set) var arrived = false

    func wait() async {
        arrived = true
        let arrival = arrivalContinuation
        arrivalContinuation = nil
        arrival?.resume()
        if released { return }
        await withCheckedContinuation { continuation = $0 }
    }

    func waitForArrival() async {
        if arrived { return }
        await withCheckedContinuation { arrivalContinuation = $0 }
    }

    func release() {
        released = true
        let saved = continuation
        continuation = nil
        saved?.resume()
    }
}

@MainActor
private final class LibrarySearchVisitFixture {
    final class Authority { var current = true }
    let document: LibrarySearchDocument
    let authority: Authority
    let editorIdentity = NSObject()
    let windowIdentity = NSObject()
    let accountID: String
    let windowID: String
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel

    init(accountID: String = "library-search-account", spaceID: String = "library-search-space",
         objectID: String = "library-search-document", windowID: String = "library-search-window") {
        let document = LibrarySearchDocument(spaceID: spaceID, objectID: objectID)
        let authority = Authority()
        let suite = "PinkhaLibrarySearch-\(UUID().uuidString)"
        let preferences = UserDefaults(suiteName: suite)!
        self.document = document
        self.authority = authority
        self.accountID = accountID
        self.windowID = windowID
        self.suite = suite
        self.preferences = preferences
        model = PinkhaAuthoringSidebarModel(document: document, accountID: accountID, windowID: windowID,
            preferences: preferences, isCurrent: { authority.current }, jump: { _ in })
        model.state.page = .library
        model.state.isPresented = true
    }

    var scope: PinkhaAuthoringLibraryNavigation.Scope {
        .init(accountID: accountID, spaceID: document.spaceId, objectID: document.objectId,
              windowID: windowID, editorIdentity: ObjectIdentifier(editorIdentity),
              modelIdentity: ObjectIdentifier(model), documentIdentity: ObjectIdentifier(document),
              windowIdentity: ObjectIdentifier(windowIdentity), libraryPresentationID: model.libraryPresentationID)
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class LibrarySearchDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    let detailsStorage = ObjectDetailsStorage()
    let objectId: String
    let spaceId: String
    var infoContainer: any InfoContainerProtocol { information }
    var children: [BlockInformation] { information.children(of: objectId) }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { children.isEmpty }
    var isOpened: Bool { lock.withLock { opened } }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var permissions: ObjectPermissions { .init() }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { updates.eraseToAnyPublisher() }

    init(spaceID: String, objectID: String) {
        spaceId = spaceID
        objectId = objectID
        replaceHeading("original-heading", emit: false)
    }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? update : []))
            .map { incoming in incoming.contains(.general) ? update : update.filter { incoming.contains($0) } }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func replaceHeading(_ id: String, emit: Bool = true) {
        information.add(.init(id: id, content: .text(.plain("Original heading", contentType: .header)),
            backgroundColor: nil, horizontalAlignment: .left, childrenIds: [],
            configurationData: .init(parentId: objectId, backgroundColor: nil), fields: [:]))
        information.add(.init(id: objectId, content: .text(.empty(contentType: .title)),
            backgroundColor: nil, horizontalAlignment: .left, childrenIds: [id],
            configurationData: .init(parentId: nil, backgroundColor: nil), fields: [:]))
        if emit { updates.send([.children]) }
    }

    func setOpened(_ value: Bool) { lock.withLock { opened = value } }
    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { updates.send([.children]) }
    @MainActor func close() async throws { setOpened(false); updates.send([.children]) }
}
