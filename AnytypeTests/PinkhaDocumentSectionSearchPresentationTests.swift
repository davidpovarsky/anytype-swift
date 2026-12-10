import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Actual Sidebar model, original InfoContainer/traversal and coalesced update
/// stream. The captured callback is the SAME factory used by the real Buttons.
/// No native Context/provider is fabricated; successful native reads/reveal and
/// mounted UI remain separate acceptance gates.
@MainActor
final class PinkhaDocumentSectionSearchPresentationTests: XCTestCase {
    func testRenderedHeadingActionUsesOriginalCompleteChapterAndPreservesOutlineQuery() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.model.updateOutlineQuery("Branch")
        f.model.updateDocumentSearchQuery("retained query")
        let originalBlocks = try PinkhaNativeBlockTraversal(rootID: f.document.objectId,
            container: f.document.infoContainer).orderedBlocks
        f.chapter("b")()
        XCTAssertEqual(f.model.state.documentFacet, .search)
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        XCTAssertEqual(f.model.displayedDocumentSearchSection?.orderedBlockIDs, ["b", "hidden", "pb", "c", "pc"])
        XCTAssertEqual(f.model.outlineQuery, "Branch")
        XCTAssertEqual(f.model.searchState.query, "retained query")
        XCTAssertEqual(try PinkhaNativeBlockTraversal(rootID: f.document.objectId,
            container: f.document.infoContainer).orderedBlocks, originalBlocks)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testSelectedContentsChapterUsesItsCapturedOriginalPresentation() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.model.reviewSectionContents(on: "b", presentedBy: f.model.outlineFocus.presentationID)
        let content = f.model.sectionContents.presentationID
        let callback = f.action(.section("b", content: content))
        callback()
        XCTAssertEqual(f.model.state.documentFacet, .search)
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertEqual(f.model.sectionSearch.section?.breadcrumbs.map(\.id), ["a", "b"])
        XCTAssertTrue(f.model.searchState.matches.isEmpty)
    }

    func testSavedHeadingCallbackCannotEnterAfterCloseAndReopen() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        let visit = f.model.documentSearchVisit
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(f.model.documentSearchVisit, visit)
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertEqual(f.model.state.documentFacet, .outline)
        f.chapter("b")()
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
    }

    func testSavedHeadingCallbackCannotEnterAfterLibraryRoundTrip() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.model.state.page = .library
        f.model.state.page = .document
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testSavedHeadingCallbackCannotEnterAfterFacetRoundTrip() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.model.state.documentFacet = .sources
        f.model.state.documentFacet = .outline
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertEqual(f.model.state.documentFacet, .outline)
    }

    func testOldQueryBindingCannotEditAReplacementSearchVisit() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        let old = f.model.documentSearchVisit
        f.model.updateRenderedDocumentSearchQuery("first", visit: old)
        f.model.state.documentFacet = .outline
        f.chapter("z")()
        f.model.updateRenderedDocumentSearchQuery("stale", visit: old)
        XCTAssertEqual(f.model.searchState.query, "first")
        XCTAssertEqual(f.model.sectionSearch.headingID, "z")
        f.model.updateRenderedDocumentSearchQuery("current", visit: f.model.documentSearchVisit)
        XCTAssertEqual(f.model.searchState.query, "current")
    }

    func testQueryEditsKeepTheTextFieldVisitButRetireOldClearAndSubmitCallbacks() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        let visit = f.model.documentSearchVisit
        f.model.updateRenderedDocumentSearchQuery("old", visit: visit)
        let oldClear = f.action(.clear)
        let oldSubmit = f.action(.submit)
        let generation = f.model.sectionSearch.presentationID
        f.model.updateRenderedDocumentSearchQuery("new", visit: visit)
        XCTAssertEqual(f.model.documentSearchVisit, visit)
        XCTAssertNotEqual(f.model.sectionSearch.presentationID, generation)
        oldClear()
        oldSubmit()
        XCTAssertEqual(f.model.searchState.query, "new")
        XCTAssertNil(f.model.searchFailure)
        XCTAssertNil(f.model.searchState.activeRequest)
        XCTAssertEqual(f.authority.contextAttempts, 0)
        f.action(.clear)()
        XCTAssertEqual(f.model.searchState.query, "")
    }

    func testOriginalManagedDocumentSearchIsStillUnsupportedWithoutInvokingContext() throws {
        let f = SectionSearchFixture(failingNativeContext: true)
        defer { f.finish() }
        f.chapter("b")()
        f.model.updateRenderedDocumentSearchQuery("needle", visit: f.model.documentSearchVisit)
        XCTAssertFalse(f.model.supportsDocumentSearch)
        f.action(.submit)()
        XCTAssertNotNil(f.model.searchFailure)
        XCTAssertNil(f.model.searchState.activeRequest)
        XCTAssertTrue(f.model.displayedDocumentSearchMatches.isEmpty)
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testMissingOriginalNativeContextDoesNotBecomeReadAuthority() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        f.model.updateRenderedDocumentSearchQuery("needle", visit: f.model.documentSearchVisit)
        f.action(.submit)()
        XCTAssertFalse(f.model.supportsDocumentSearch)
        XCTAssertNotNil(f.model.searchFailure)
        XCTAssertEqual(f.model.searchState.phase, .idle)
        XCTAssertFalse(f.model.sectionSearch.hasAcceptedResults)
    }

    func testOriginalOwnerLossRejectsSavedActionsAndHidesChapterText() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.authority.isCurrent = false
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertNil(f.model.displayedDocumentSearchSection)
        XCTAssertTrue(f.model.displayedDocumentSearchMatches.isEmpty)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testDocumentCloseIsRejectedBeforeItsCoalescedNotification() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.document.setOpened(false)
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertEqual(f.model.state.documentFacet, .outline)
        XCTAssertNil(f.model.searchState.activeRequest)
    }

    func testOriginalNativeEditBeforePublisherDeliveryRejectsTheRenderedChapter() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        let visit = f.model.documentSearchVisit
        f.document.replace(changes: [SectionSearchDocument.heading("pb", "changed before delivery", style: .text)], emit: false)
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertNotEqual(f.model.documentSearchVisit, visit)
        XCTAssertNotNil(f.model.searchFailure)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.model.state.documentFacet, .outline)
    }

    func testCanonicalEquivalentNativeTextEditStillInvalidatesBeforeDelivery() async throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let first = f.model.sectionSearch.presentationID
        await nextUpdate(f, matching: { $0.presentationID != first }) {
            f.document.replace(changes: [SectionSearchDocument.heading("pb", "e\u{0301}", style: .text)])
        }
        let old = f.chapter("b")
        XCTAssertEqual("e\u{0301}", "é")
        XCTAssertNotEqual(Data("e\u{0301}".utf8), Data("é".utf8))
        f.document.replace(changes: [SectionSearchDocument.heading("pb", "é", style: .text)], emit: false)
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertNotNil(f.model.searchFailure)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testCoalescedBodyReplacementRetiresScopeActionsWithEqualVisibleHeadings() async throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        let rows = f.model.rows
        let oldWhole = f.action(.wholeDocument)
        let oldVisit = f.model.documentSearchVisit
        let finalOrder = f.document.rootOrder.map { $0 == "pb" ? "replacement" : $0 }
        await nextUpdate(f, matching: { $0.section?.orderedBlockIDs.contains("replacement") == true }) {
            f.document.replace(changes: [SectionSearchDocument.heading("pb", "intermediate", style: .text)])
            f.document.replace(order: finalOrder, changes: [SectionSearchDocument.heading("replacement", "final", style: .text)])
        }
        XCTAssertEqual(f.model.rows, rows)
        XCTAssertNotEqual(f.model.documentSearchVisit, oldVisit)
        XCTAssertEqual(f.model.sectionSearch.section?.orderedBlockIDs, ["b", "hidden", "replacement", "c", "pc"])
        oldWhole()
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        XCTAssertTrue(f.model.displayedDocumentSearchMatches.isEmpty)
    }

    func testDemotedChapterRemainsUnavailableInsteadOfDisplayingWholeDocumentResults() async throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        await nextUpdate(f, matching: { $0.headingID == "b" && !$0.isAvailable }) {
            f.document.replace(changes: [SectionSearchDocument.heading("b", "Now body", style: .text, children: ["hidden"])])
        }
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        XCTAssertNil(f.model.displayedDocumentSearchSection)
        XCTAssertFalse(f.model.sectionSearch.isAvailable)
        f.model.updateRenderedDocumentSearchQuery("needle", visit: f.model.documentSearchVisit)
        f.action(.submit)()
        XCTAssertNil(f.model.searchState.activeRequest)
        XCTAssertTrue(f.model.displayedDocumentSearchMatches.isEmpty)
        f.action(.wholeDocument)()
        XCTAssertFalse(f.model.sectionSearch.isChapter)
        XCTAssertTrue(f.model.sectionSearch.isAvailable)
        XCTAssertFalse(f.model.sectionSearch.hasAcceptedResults)
    }

    func testReparentAndRenameRefreshOriginalBreadcrumbsAndLogicalOrder() async throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        await nextUpdate(f, matching: { $0.section?.breadcrumbs.map(\.id) == ["z", "b"] }) {
            f.document.replace(order: ["prefix", "a", "pa", "z", "b", "pb", "c", "pc", "d", "pd", "pz"],
                changes: [SectionSearchDocument.heading("b", "חדש", style: .toggleHeader2, children: ["hidden"])])
        }
        XCTAssertEqual(f.model.displayedDocumentSearchSection?.root.heading.title, "חדש")
        XCTAssertEqual(f.model.displayedDocumentSearchSection?.orderedBlockIDs, ["b", "hidden", "pb", "c", "pc"])
        XCTAssertFalse(f.model.sectionSearch.hasAcceptedResults)
    }

    func testOldWholeDocumentActionCannotClearANewerChapterChoice() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        let old = f.action(.wholeDocument)
        f.model.state.documentFacet = .outline
        f.chapter("z")()
        old()
        XCTAssertEqual(f.model.sectionSearch.headingID, "z")
        f.action(.wholeDocument)()
        XCTAssertNil(f.model.sectionSearch.headingID)
    }

    func testBrokenOriginalContainerRefusesBeforeSearchAdmissionOrReveal() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.document.breakOriginalChildReference()
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertNotNil(f.model.searchFailure)
        XCTAssertNil(f.model.searchState.activeRequest)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualExplicitRetirementRejectsBeforeAnyDisappearCallback() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        let old = f.chapter("b")
        f.model.retireDocumentSearchPresentation(resetScope: true)
        XCTAssertTrue(f.model.state.isPresented)
        old()
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertEqual(f.model.state.documentFacet, .outline)
    }

    func testRenderedActionDoesNotKeepAnOldSidebarAlive() throws {
        var fixture: SectionSearchFixture? = SectionSearchFixture()
        weak var model = fixture?.model
        let old = try XCTUnwrap(fixture).chapter("b")
        fixture?.finish()
        fixture = nil
        XCTAssertNil(model)
        old()
        XCTAssertNil(model)
    }

    func testMissingAccountOrWindowScopeCannotAdmitChapterActions() throws {
        for scope in [("", "window"), ("account", "")] {
            let f = SectionSearchFixture(account: scope.0, window: scope.1)
            defer { f.finish() }
            f.chapter("b")()
            XCTAssertNil(f.model.sectionSearch.headingID)
            XCTAssertTrue(f.authority.jumps.isEmpty)
        }
    }

    func testInvalidationClearsQueryChapterTextAndRetainedActions() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.chapter("b")()
        f.model.updateRenderedDocumentSearchQuery("private query", visit: f.model.documentSearchVisit)
        let old = f.action(.submit)
        f.model.invalidate()
        old()
        XCTAssertEqual(f.model.searchState.query, "")
        XCTAssertNil(f.model.sectionSearch.headingID)
        XCTAssertNil(f.model.sectionSearch.section)
        XCTAssertTrue(f.model.sectionSearch.matches.isEmpty)
        XCTAssertFalse(f.model.sectionSearch.hasAcceptedResults)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testChapterSearchDoesNotReassignOriginalOutlineFocusOrContentsScope() throws {
        let f = SectionSearchFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "a", presentedBy: f.model.outlineFocus.presentationID)
        f.model.reviewSectionContents(on: "b", presentedBy: f.model.outlineFocus.presentationID)
        let content = try XCTUnwrap(f.model.sectionContents.projection)
        f.action(.section("b", content: f.model.sectionContents.presentationID))()
        XCTAssertEqual(f.model.outlineFocus.headingID, "a")
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertEqual(f.model.sectionContents.projection?.orderedBlockIDs, content.orderedBlockIDs)
        f.action(.wholeDocument)()
        XCTAssertEqual(f.model.outlineFocus.headingID, "a")
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertFalse(f.model.sectionSearch.isChapter)
    }

    private func nextUpdate(_ f: SectionSearchFixture,
                            matching predicate: @escaping (PinkhaDocumentSectionSearch) -> Bool,
                            action: () -> Void) async {
        let applied = expectation(description: "Original coalesced stream refreshes actual Sidebar chapter search")
        let subscription = f.model.$sectionSearch.dropFirst().filter(predicate).prefix(1).sink { _ in applied.fulfill() }
        action()
        await fulfillment(of: [applied], timeout: 2)
        withExtendedLifetime(subscription) {}
    }
}

@MainActor
private final class SectionSearchFixture {
    final class Authority {
        var isCurrent = true
        var jumps: [String] = []
        var contextAttempts = 0
    }
    private enum Boundary: Error { case noNativeContext }
    let document: SectionSearchDocument
    let authority: Authority
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel

    init(account: String = "account", window: String = "window", failingNativeContext: Bool = false) {
        let document = SectionSearchDocument()
        let authority = Authority()
        let suite = "PinkhaSectionSearchTests-\(UUID().uuidString)"
        let preferences = UserDefaults(suiteName: suite)!
        self.document = document
        self.authority = authority
        self.suite = suite
        self.preferences = preferences
        let context: (@MainActor () throws -> PinkhaNativeBlockNavigation.Context)?
        if failingNativeContext {
            context = {
                authority.contextAttempts += 1
                throw Boundary.noNativeContext
            }
        } else { context = nil }
        model = PinkhaAuthoringSidebarModel(document: document, accountID: account, windowID: window,
            preferences: preferences, isCurrent: { authority.isCurrent }, makeSearchContext: context,
            jump: { authority.jumps.append($0) })
        model.state.isPresented = true
        model.state.page = .document
        model.state.documentFacet = .outline
    }

    func chapter(_ id: String) -> () -> Void {
        action(.chapter(id, outline: model.outlineFocus.presentationID))
    }

    func action(_ operation: PinkhaDocumentSectionSearchRenderedAction.Operation) -> () -> Void {
        PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: operation).callback()
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class SectionSearchDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private(set) var rootOrder: [String] = []
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "section-search-document"
    let spaceId = "section-search-space"
    var infoContainer: any InfoContainerProtocol { information }
    var children: [BlockInformation] { information.children(of: objectId).filter { $0.id != "hidden" } }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { children.isEmpty }
    var isOpened: Bool { lock.withLock { opened } }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var permissions: ObjectPermissions { .init() }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { updates.eraseToAnyPublisher() }

    init() {
        replace(order: ["prefix", "a", "pa", "b", "pb", "c", "pc", "d", "pd", "z", "pz"],
            changes: [
                Self.heading("prefix", "Prefix", style: .text),
                Self.heading("a", "Root", style: .header),
                Self.heading("pa", "Root text", style: .text),
                Self.heading("b", "Branch", style: .toggleHeader2, children: ["hidden"]),
                Self.block("hidden", .text(.plain("Folded text", contentType: .text)), parent: "b"),
                Self.heading("pb", "Branch text", style: .text),
                Self.heading("c", "Nested", style: .header4),
                Self.heading("pc", "Nested text", style: .text),
                Self.heading("d", "Sibling", style: .header2),
                Self.heading("pd", "Sibling text", style: .text),
                Self.heading("z", "Last", style: .header),
                Self.heading("pz", "Last text", style: .text)
            ], emit: false)
    }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? update : []))
            .map { incoming in incoming.contains(.general) ? update : update.filter { incoming.contains($0) } }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func replace(order: [String]? = nil, changes: [BlockInformation] = [], emit: Bool = true) {
        if let order { rootOrder = order }
        for block in changes { information.add(block) }
        information.add(Self.block(objectId, .text(.empty(contentType: .title)), children: rootOrder, parent: nil))
        if emit { signal() }
    }

    func breakOriginalChildReference() {
        information.setChildren(ids: ["missing-original-block"], parentId: objectId)
    }

    func setOpened(_ value: Bool) { lock.withLock { opened = value } }
    func signal() { updates.send([.children]) }
    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { signal() }
    @MainActor func close() async throws { setOpened(false); signal() }

    static func heading(_ id: String, _ title: String, style: BlockText.Style,
                        children: [String] = []) -> BlockInformation {
        block(id, .text(.plain(title, contentType: style)), children: children)
    }

    private static func block(_ id: String, _ content: BlockContent, children: [String] = [],
                              parent: String? = "section-search-document") -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:])
    }
}
