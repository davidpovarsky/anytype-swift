import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Uses the production Sidebar model, real InfoContainer and original coalesced
/// publisher, plus the exact sheet-presentation object consumed by EditorLayout.
/// No native Context or mounted UIKit permission is fabricated.
@MainActor
final class PinkhaAuthoringLibraryNavigationLifetimeTests: XCTestCase {
    func testActualPresentationRetiresBeforeItsCompletionIsForwarded() throws {
        let presentation = PinkhaAuthoringOverlayPresentation()
        XCTAssertFalse(presentation.hasAppeared)
        XCTAssertFalse(presentation.hasDismissed)
        let appeared = try XCTUnwrap(presentation.appear())
        XCTAssertEqual(appeared, presentation.id)
        let completed = try XCTUnwrap(presentation.dismiss())
        XCTAssertEqual(completed, appeared)
        XCTAssertTrue(presentation.hasDismissed)
        XCTAssertNil(presentation.dismiss())
        XCTAssertNil(presentation.appear())
    }

    func testDismissalBeforeAppearanceStillRetiresTheOldActualPresentation() {
        let old = PinkhaAuthoringOverlayPresentation()
        XCTAssertNil(old.dismiss())
        XCTAssertTrue(old.hasDismissed)
        XCTAssertFalse(old.hasAppeared)
        XCTAssertNil(old.appear())
        XCTAssertNil(old.dismiss())
        let next = PinkhaAuthoringOverlayPresentation()
        XCTAssertNotEqual(old.id, next.id)
        XCTAssertNotNil(next.appear())
    }

    func testRepeatedContentAppearanceDoesNotCreateAnotherSheetIdentity() throws {
        let presentation = PinkhaAuthoringOverlayPresentation()
        let first = try XCTUnwrap(presentation.appear())
        XCTAssertNil(presentation.appear())
        XCTAssertEqual(first, presentation.id)
        XCTAssertFalse(presentation.hasDismissed)
        XCTAssertEqual(presentation.dismiss(), first)
        XCTAssertNil(presentation.appear())
    }

    func testActualOldPresentationCannotAcknowledgeANewLibraryRequest() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let old = PinkhaAuthoringOverlayPresentation()
        let oldID = try XCTUnwrap(old.appear())
        state.overlayDidPresent(oldID)
        let oldRequest = try XCTUnwrap(state.begin(destination: .recentOpen, scope: f.scope, requiresOverlay: true))
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        let current = PinkhaAuthoringOverlayPresentation()
        let currentID = try XCTUnwrap(current.appear())
        state.overlayDidPresent(currentID)
        let currentRequest = try XCTUnwrap(state.begin(destination: .recentEdit, scope: f.scope, requiresOverlay: true))
        let oldCompletion = try XCTUnwrap(old.dismiss())
        XCTAssertFalse(state.overlayDidDismiss(oldCompletion))
        XCTAssertNil(state.take(id: oldRequest.id, currentScope: f.scope, dismissedOverlayID: oldCompletion))
        XCTAssertEqual(state.pending?.id, currentRequest.id)
        let completion = try XCTUnwrap(current.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completion))
        XCTAssertEqual(state.take(id: currentRequest.id, currentScope: f.scope,
                                  dismissedOverlayID: completion)?.id, currentRequest.id)
        XCTAssertNil(current.dismiss())
    }

    func testLibraryToDocumentAndBackRetiresTheCapturedVisitSynchronously() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let first = f.scope
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: first, requiresOverlay: false))
        f.model.state.page = .document
        let documentVisit = f.model.libraryPresentationID
        XCTAssertNotEqual(documentVisit, first.libraryPresentationID)
        f.model.state.page = .library
        XCTAssertNotEqual(f.model.libraryPresentationID, documentVisit)
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: nil))
        XCTAssertNil(state.pending)
    }

    func testSamePageAndUnchangedStateAssignmentsDoNotCreateAReacceptLoop() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let original = f.model.libraryPresentationID
        let state = f.model.state
        f.model.state = state
        f.model.state.page = .library
        f.model.state.isPresented = true
        XCTAssertEqual(f.model.libraryPresentationID, original)
        XCTAssertEqual(f.model.state, state)
    }

    func testAdmittedCompactCloseKeepsTheVisitUntilActualDismissal() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let presentation = PinkhaAuthoringOverlayPresentation()
        let id = try XCTUnwrap(presentation.appear())
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(id)
        let scope = f.scope
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: scope, requiresOverlay: true))
        f.model.state.isPresented = false
        XCTAssertEqual(f.model.libraryPresentationID, scope.libraryPresentationID)
        XCTAssertEqual(f.scope, scope)
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: id))
        let completed = try XCTUnwrap(presentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completed))
        XCTAssertNotNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: completed))
        XCTAssertFalse(f.model.state.isPresented)
    }

    func testCoalescedCloseAndReopenStillInvalidatesTheOldVisitBeforeAnyRender() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let sheet = UUID()
        let oldScope = f.scope
        var state = PinkhaAuthoringLibraryNavigation()
        state.overlayDidPresent(sheet)
        let request = try XCTUnwrap(state.begin(destination: .recentEdit, scope: oldScope, requiresOverlay: true))
        // No manual acceptance or SwiftUI onChange is invoked between these writes.
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(f.scope.libraryPresentationID, oldScope.libraryPresentationID)
        XCTAssertTrue(state.overlayDidDismiss(sheet))
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: sheet))
        XCTAssertNil(state.pending)
        XCTAssertTrue(f.model.state.isPresented)
    }

    func testOriginalModelLifetimeRefusesClosedOrRetiredDocumentAvailability() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        XCTAssertTrue(f.model.supportsLibraryNavigation)
        f.document.setOpened(false)
        XCTAssertFalse(f.model.supportsLibraryNavigation)
        f.document.setOpened(true)
        XCTAssertTrue(f.model.supportsLibraryNavigation)
        f.authority.current = false
        XCTAssertFalse(f.model.supportsLibraryNavigation)
        f.authority.current = true
        XCTAssertTrue(f.model.supportsLibraryNavigation)
        f.model.invalidate()
        XCTAssertFalse(f.model.supportsLibraryNavigation)
        // A new UI visit is not native owner authority and cannot undo retirement.
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertFalse(f.model.supportsLibraryNavigation)
    }

    func testOriginalModelInvalidationRotatesTheVisitAndRejectsItsRetainedIntent() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let original = f.scope
        var state = PinkhaAuthoringLibraryNavigation()
        let request = try XCTUnwrap(state.begin(destination: .recentOpen, scope: original, requiresOverlay: false))
        f.model.invalidate()
        XCTAssertNotEqual(f.model.libraryPresentationID, original.libraryPresentationID)
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: nil))
        XCTAssertFalse(f.model.supportsLibraryNavigation)
    }

    func testUnrelatedDocumentFacetPreferenceDoesNotRelabelTheCurrentLibraryVisit() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let original = f.model.libraryPresentationID
        f.model.state.documentFacet = .tasks
        XCTAssertEqual(f.model.state.page, .library)
        XCTAssertEqual(f.model.state.documentFacet, .tasks)
        XCTAssertEqual(f.model.libraryPresentationID, original)
        XCTAssertTrue(f.model.supportsLibraryNavigation)
    }

    func testRealCoalescedNativePublicationPreservesTheLibraryVisitAndUpdatesOriginalRows() async {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        let original = f.model.libraryPresentationID
        let updated = expectation(description: "Original coalesced Sidebar publication reaches current rows")
        let observation = f.model.$rows.dropFirst()
            .filter { $0.contains { $0.id == "final-heading" } }.prefix(1)
            .sink { _ in updated.fulfill() }
        defer { observation.cancel() }
        f.document.replaceHeading("intermediate-heading")
        f.document.replaceHeading("final-heading")
        await fulfillment(of: [updated], timeout: 2)
        XCTAssertEqual(f.model.rows.map(\.id), ["final-heading"])
        XCTAssertEqual(f.model.libraryPresentationID, original)
        XCTAssertEqual(f.model.state.page, .library)
        XCTAssertTrue(f.model.supportsLibraryNavigation)
    }

    func testLocalVisitUUIDCannotSupplyAbsentOriginalAccountOrWindowIdentity() {
        let f = LibraryVisitFixture(accountID: "", windowID: "")
        defer { f.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let first = f.model.libraryPresentationID
        XCTAssertFalse(f.scope.hasRequiredIDs)
        XCTAssertNil(state.begin(destination: .recentOpen, scope: f.scope, requiresOverlay: false))
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(f.model.libraryPresentationID, first)
        XCTAssertFalse(f.scope.hasRequiredIDs)
        XCTAssertNil(state.begin(destination: .recentEdit, scope: f.scope, requiresOverlay: false))
    }
    func testRetainedProductionButtonCallbackCannotBeginAfterCoalescedCloseAndReopen() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        var admissions: [PinkhaAuthoringLibraryDestination] = []
        let rendered = PinkhaAuthoringLibraryRenderedAction(sidebar: f.model, destination: .recentOpen)
        let retainedButton = rendered.callback { action in
            action.withCurrentSidebar(f.model) { destination in
                admissions.append(destination)
                _ = state.begin(destination: destination, scope: f.scope, requiresOverlay: false)
            }
        }
        // The real Button installs this callback. There is no begin or render
        // between the original model's synchronous close/reopen writes.
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(rendered.libraryPresentationID, f.model.libraryPresentationID)
        retainedButton()
        XCTAssertTrue(admissions.isEmpty)
        XCTAssertNil(state.pending)
        XCTAssertTrue(f.model.supportsLibraryNavigation)
    }

    func testRetainedProductionButtonCallbackCannotBeginAfterLibraryDocumentLibrary() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        var admissions = 0
        let rendered = PinkhaAuthoringLibraryRenderedAction(sidebar: f.model, destination: .recentEdit)
        let retainedButton = rendered.callback { action in
            action.withCurrentSidebar(f.model) { destination in
                admissions += 1
                _ = state.begin(destination: destination, scope: f.scope, requiresOverlay: false)
            }
        }
        f.model.state.page = .document
        f.model.state.page = .library
        XCTAssertNotEqual(rendered.libraryPresentationID, f.model.libraryPresentationID)
        retainedButton()
        XCTAssertEqual(admissions, 0)
        XCTAssertNil(state.pending)
        XCTAssertEqual(f.model.state.page, .library)
        XCTAssertTrue(f.model.state.isPresented)
    }

    func testRetainedProductionCallbackCannotBindAnotherLiveOriginalSidebar() throws {
        let original = LibraryVisitFixture()
        let replacement = LibraryVisitFixture()
        defer { original.finish(); replacement.finish() }
        var mountedSidebar = original.model
        var state = PinkhaAuthoringLibraryNavigation()
        var admissions: [PinkhaAuthoringLibraryDestination] = []
        let retainedButton = PinkhaAuthoringLibraryRenderedAction(
            sidebar: original.model, destination: .recentOpen).callback { action in
                action.withCurrentSidebar(mountedSidebar) { destination in
                    admissions.append(destination)
                    _ = state.begin(destination: destination, scope: replacement.scope, requiresOverlay: false)
                }
            }
        mountedSidebar = replacement.model
        XCTAssertTrue(original.model.supportsLibraryNavigation)
        XCTAssertTrue(replacement.model.supportsLibraryNavigation)
        XCTAssertFalse(original.model === mountedSidebar)
        retainedButton()
        XCTAssertTrue(admissions.isEmpty)
        XCTAssertNil(state.pending)
        let currentButton = PinkhaAuthoringLibraryRenderedAction(
            sidebar: mountedSidebar, destination: .recentEdit).callback { action in
                action.withCurrentSidebar(mountedSidebar) { destination in
                    admissions.append(destination)
                    _ = state.begin(destination: destination, scope: replacement.scope, requiresOverlay: false)
                }
            }
        currentButton()
        XCTAssertEqual(admissions, [.recentEdit])
        let request = try XCTUnwrap(state.pending)
        XCTAssertEqual(request.destination, .recentEdit)
        XCTAssertEqual(request.scope, replacement.scope)
    }

    func testCurrentProductionCallbackAdmitsOnceAndWaitsForActualMatchingDismissal() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var state = PinkhaAuthoringLibraryNavigation()
        let presentation = PinkhaAuthoringOverlayPresentation()
        let presentationID = try XCTUnwrap(presentation.appear())
        state.overlayDidPresent(presentationID)
        var admitted: [UUID] = []
        var opened: [ScreenData] = []
        let navigation = PageNavigation(open: { opened.append($0) }, pushHome: {}, pop: {},
            popToFirstInSpace: {}, replace: { _ in }, replaceHome: { _, _ in })
        let currentButton = PinkhaAuthoringLibraryRenderedAction(
            sidebar: f.model, destination: .recentOpen).callback { action in
                action.withCurrentSidebar(f.model) { destination in
                    guard let request = state.begin(destination: destination, scope: f.scope,
                                                    requiresOverlay: true) else { return }
                    admitted.append(request.id)
                    f.model.state.isPresented = false
                }
            }
        currentButton()
        let request = try XCTUnwrap(state.pending)
        currentButton()
        XCTAssertEqual(admitted, [request.id])
        XCTAssertTrue(opened.isEmpty)
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: presentationID))
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: UUID()))
        let completed = try XCTUnwrap(presentation.dismiss())
        XCTAssertTrue(state.overlayDidDismiss(completed))
        let dispatch = try XCTUnwrap(state.take(id: request.id, currentScope: f.scope,
                                                dismissedOverlayID: completed))
        navigation.open(dispatch.screen)
        XCTAssertNil(state.pending)
        XCTAssertEqual(opened.count, 1)
        guard case .editor(.recentOpen(let spaceID)) = opened[0] else {
            return XCTFail("The original recent-open route must be retained")
        }
        XCTAssertTrue(spaceID.utf8.elementsEqual(f.document.spaceId.utf8))
        currentButton()
        XCTAssertEqual(admitted, [request.id])
        XCTAssertNil(state.take(id: request.id, currentScope: f.scope, dismissedOverlayID: completed))
        XCTAssertEqual(opened.count, 1)
    }

    func testProductionCallbackRejectsClosedNoncurrentAndRetiredOriginalModel() {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var admissions = 0
        let retainedButton = PinkhaAuthoringLibraryRenderedAction(
            sidebar: f.model, destination: .recentEdit).callback { action in
                action.withCurrentSidebar(f.model) { _ in admissions += 1 }
            }
        f.document.setOpened(false)
        retainedButton()
        XCTAssertEqual(admissions, 0)
        f.document.setOpened(true)
        f.authority.current = false
        retainedButton()
        XCTAssertEqual(admissions, 0)
        f.authority.current = true
        f.model.invalidate()
        retainedButton()
        XCTAssertEqual(admissions, 0)
        XCTAssertFalse(f.model.supportsLibraryNavigation)
    }

    func testHostOriginGateRechecksTheCapturedVisitAfterCallbackForwarding() throws {
        let f = LibraryVisitFixture()
        defer { f.finish() }
        var forwarded: PinkhaAuthoringLibraryRenderedAction?
        let retainedButton = PinkhaAuthoringLibraryRenderedAction(
            sidebar: f.model, destination: .recentOpen).callback { forwarded = $0 }
        retainedButton()
        let action = try XCTUnwrap(forwarded)
        var state = PinkhaAuthoringLibraryNavigation()
        var admissions = 0
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        // This is the same production gate called by Host before any Context
        // or begin; the fixture does not fabricate native permission.
        action.withCurrentSidebar(f.model) { destination in
            admissions += 1
            _ = state.begin(destination: destination, scope: f.scope, requiresOverlay: false)
        }
        XCTAssertEqual(admissions, 0)
        XCTAssertNil(state.pending)
        XCTAssertNotEqual(action.libraryPresentationID, f.model.libraryPresentationID)
    }

}

@MainActor
private final class LibraryVisitFixture {
    final class Authority { var current = true }
    let document: LibraryVisitDocument
    let authority: Authority
    let editorIdentity = NSObject()
    let windowIdentity = NSObject()
    let accountID: String
    let windowID: String
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel

    init(accountID: String = "library-account", windowID: String = "library-window") {
        let document = LibraryVisitDocument()
        let authority = Authority()
        let suite = "PinkhaLibraryNavigation-\(UUID().uuidString)"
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

private final class LibraryVisitDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "library-document"
    let spaceId = "library-space"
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

    init() { replaceHeading("heading", emit: false) }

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
