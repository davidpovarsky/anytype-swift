import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Real Sidebar model, original InfoContainer/BlockInformation and original
/// coalesced document stream. No editor, native Context or permission writer is
/// replaced. Mounted SwiftUI, keyboard/VoiceOver and device gates remain separate.
@MainActor
final class PinkhaDocumentOutlineFocusPresentationTests: XCTestCase {
    func testFocusUsesOriginalNativeRowsAndKeepsTheOriginalNavigationGate() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        let originalBlocks = f.document.children
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "c", "d", "other"])
        f.model.focusOutline(on: "b", presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["b", "c"])
        XCTAssertEqual(f.model.outlineFocus.projection?.breadcrumbs.map(\.id), ["a", "b"])
        XCTAssertEqual(f.model.displayedOutlineRows.map { f.model.displayedOutlineDepth($0) }, [0, 1])
        f.model.navigateDisplayedOutline("c", presentedBy: f.token)
        XCTAssertEqual(f.authority.jumps, ["c"])
        XCTAssertEqual(f.model.state.lastVisitedBlockID, "c")
        f.authority.deniedIDs.insert("b")
        f.model.navigateDisplayedOutline("b", presentedBy: f.token)
        XCTAssertEqual(f.authority.jumps, ["c"])
        XCTAssertNotNil(f.model.error)
        f.model.navigateDisplayedOutline("other", presentedBy: f.token)
        XCTAssertEqual(f.authority.jumps, ["c"])
        XCTAssertEqual(f.document.children, originalBlocks)
    }

    func testFocusDisclosureAndScrollLeaveFullOutlinePreferencesUntouched() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.rememberOutlineScrollAnchor("other", displayedQuery: "")
        f.model.toggle("a")
        let originalState = f.model.state
        let key = PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: f.document.spaceId,
            objectID: f.document.objectId, windowID: "window")
        let persisted = f.preferences.data(forKey: key)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "other"])
        f.model.focusOutline(on: "a", presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "c", "d"])
        f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: f.token)
        f.model.toggleDisplayedOutline("b", presentedBy: f.token)
        XCTAssertNil(f.model.outlineFocus.scrollAnchorID)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "d"])
        XCTAssertEqual(f.model.state, originalState)
        XCTAssertEqual(f.preferences.data(forKey: key), persisted)
        f.model.showFullOutline(presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "other"])
        XCTAssertEqual(f.model.displayedOutlineScrollAnchorID, "other")
        XCTAssertEqual(f.model.state, originalState)
        XCTAssertEqual(f.preferences.data(forKey: key), persisted)
    }

    func testFocusedSearchKeepsOriginalFullQueryAndFilteredScrollForReturn() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.updateOutlineQuery("needle")
        f.model.rememberOutlineScrollAnchor("other", displayedQuery: "needle")
        let fullRows = f.model.displayedOutlineRows
        XCTAssertEqual(f.model.outlineFilter.matchCount, 2)
        f.model.focusOutline(on: "a", presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineQuery, "needle")
        XCTAssertEqual(f.model.displayedOutlineMatchCount, 1)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "c"])
        f.model.updateDisplayedOutlineQuery("Sibling", presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "d"])
        XCTAssertEqual(f.model.outlineQuery, "needle")
        XCTAssertEqual(f.model.filteredOutlineScrollAnchorID, "other")
        f.model.showFullOutline(presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineQuery, "needle")
        XCTAssertEqual(f.model.displayedOutlineRows, fullRows)
        XCTAssertEqual(f.model.displayedOutlineScrollAnchorID, "other")
    }

    func testLateFullAndFocusedCallbacksCannotMutateTheReplacementPresentation() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        let full = f.token
        f.model.focusOutline(on: "a", presentedBy: full)
        let chapter = f.token
        f.model.focusOutline(on: "b", presentedBy: chapter)
        let saved = f.model.state
        for stale in [full, chapter] {
            f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: stale)
            f.model.navigateDisplayedOutline("c", presentedBy: stale)
            f.model.toggleDisplayedOutline("b", presentedBy: stale)
            f.model.updateDisplayedOutlineQuery("wrong", presentedBy: stale)
            f.model.focusOutline(on: "a", presentedBy: stale)
            f.model.moveOutlineFocusUp(presentedBy: stale)
            f.model.showFullOutline(presentedBy: stale)
        }
        XCTAssertEqual(f.model.outlineFocus.headingID, "b")
        XCTAssertEqual(f.model.displayedOutlineQuery, "")
        XCTAssertNil(f.model.outlineFocus.scrollAnchorID)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["b", "c"])
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.model.state, saved)
        let oldQuery = f.token
        f.model.updateDisplayedOutlineQuery("needle", presentedBy: oldQuery)
        f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: oldQuery)
        XCTAssertNil(f.model.outlineFocus.scrollAnchorID)
    }

    func testOriginalCurrentOwnerAndOpenedDocumentGatesRefuseNewFocusActions() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        let full = f.token
        f.authority.isCurrent = false
        f.model.focusOutline(on: "a", presentedBy: full)
        XCTAssertNil(f.model.outlineFocus.headingID)
        f.authority.isCurrent = true
        f.model.focusOutline(on: "a", presentedBy: f.token)
        let focused = f.token
        f.document.setOpened(false)
        f.model.updateDisplayedOutlineQuery("needle", presentedBy: focused)
        f.model.navigateDisplayedOutline("c", presentedBy: focused)
        f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: focused)
        f.model.showFullOutline(presentedBy: focused)
        XCTAssertEqual(f.model.outlineFocus.headingID, "a")
        XCTAssertEqual(f.model.displayedOutlineQuery, "")
        XCTAssertNil(f.model.outlineFocus.scrollAnchorID)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        f.model.invalidate()
        XCTAssertNil(f.model.outlineFocus.projection)
        f.document.setOpened(true)
        f.model.focusOutline(on: "a", presentedBy: f.token)
        XCTAssertNil(f.model.outlineFocus.headingID)
    }

    func testActualDocumentStreamRebuildsRenamedAndReparentedBreadcrumbs() async throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: f.token)
        let stale = f.token
        await nextFocus(f, matching: { value in
            value.projection?.breadcrumbs.map(\.id) == ["other", "b"]
        }) {
            f.document.replace([
                ("a", "Original root", .header),
                ("other", "New parent", .header),
                ("b", "שם חדש e\u{0301}", .header3),
                ("c", "needle", .header4)
            ])
        }
        let projection = try XCTUnwrap(f.model.outlineFocus.projection)
        XCTAssertEqual(projection.rows.map(\.id), ["b", "c"])
        XCTAssertEqual(Data(projection.root.heading.title.utf8), Data("שם חדש e\u{0301}".utf8))
        XCTAssertEqual(f.model.displayedOutlineRows.map { f.model.displayedOutlineDepth($0) }, [0, 1])
        XCTAssertEqual(f.model.outlineFocus.scrollAnchorID, "c")
        f.model.navigateDisplayedOutline("c", presentedBy: stale)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualDemotionRetiresFocusAndShowsTheCurrentFullOutline() async throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        let stale = f.token
        await nextFocus(f, matching: { $0.focusWasRemoved }) {
            f.document.replace([
                ("a", "Root", .header), ("b", "Now ordinary text", .text),
                ("c", "needle", .header4), ("other", "Other", .header)
            ])
        }
        XCTAssertNil(f.model.outlineFocus.projection)
        XCTAssertTrue(f.model.outlineFocus.focusWasRemoved)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "c", "other"])
        f.model.navigateDisplayedOutline("c", presentedBy: stale)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testMalformedOriginalNativeTraversalCannotKeepAStaleFocusedBranch() async throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        await nextFocus(f, matching: { $0.headingID == nil }) {
            f.document.breakOriginalChildReference()
        }
        XCTAssertNil(f.model.outlineFocus.projection)
        XCTAssertTrue(f.model.displayedOutlineRows.isEmpty)
        XCTAssertNotNil(f.model.error)
        f.model.navigateDisplayedOutline("c", presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualClosedDocumentUpdateRetiresFocusWithoutInventingADeletion() async throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "a", presentedBy: f.token)
        await nextFocus(f, matching: { $0.headingID == nil }) {
            f.document.setOpened(false)
            f.document.signal()
        }
        XCTAssertNil(f.model.outlineFocus.projection)
        XCTAssertFalse(f.model.outlineFocus.focusWasRemoved)
        f.model.navigateDisplayedOutline("b", presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testFacetAndViewRetirementKeepOriginalRowIDsButRejectEarlierSelection() throws {
        let f = SidebarOutlineFocusFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        let beforeFacet = f.token
        f.model.state.documentFacet = .links
        XCTAssertNotEqual(f.token, beforeFacet)
        XCTAssertEqual(f.model.outlineFocus.headingID, "b")
        f.model.navigateDisplayedOutline("c", presentedBy: beforeFacet)
        f.model.state.documentFacet = .outline
        let beforeDisappear = f.token
        f.model.retireOutlinePresentation()
        f.model.rememberDisplayedOutlineScrollAnchor("c", presentedBy: beforeDisappear)
        f.model.navigateDisplayedOutline("c", presentedBy: beforeDisappear)
        XCTAssertNil(f.model.outlineFocus.scrollAnchorID)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        // These are the exact original values passed to the existing keyboard
        // row and accessibility rotor; this does not claim mounted UI execution.
        let items = f.model.displayedOutlineRows.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.heading.title) }
        XCTAssertEqual(items.map(\.id), ["b", "c"])
        XCTAssertEqual(items.map(\.label), ["הלכה Café", "needle"])
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: "b", direction: .next, orderedIDs: items.map(\.id)), "c")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "c", direction: .next, orderedIDs: items.map(\.id)))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "other", direction: .next, orderedIDs: items.map(\.id)))
        f.model.moveOutlineFocusUp(presentedBy: f.token)
        XCTAssertEqual(f.model.outlineFocus.headingID, "a")
        f.model.moveOutlineFocusUp(presentedBy: f.token)
        XCTAssertNil(f.model.outlineFocus.projection)
    }

    func testActualCanonicalUnicodeChangesRefreshTitleAndRetireAnAliasedNativeID() async throws {
        let exactID = "e\u{0301}"
        let aliasID = "\u{00E9}"
        let f = SidebarOutlineFocusFixture(headings: [
            (exactID, "Cafe\u{0301}", .header), ("child", "Child", .header3)
        ])
        defer { f.finish() }
        f.model.focusOutline(on: exactID, presentedBy: f.token)
        let oldTitle = f.token
        await nextFocus(f, matching: {
            $0.projection.map { Data($0.root.heading.title.utf8) == Data("Café".utf8) } == true
        }) {
            f.document.replace([(exactID, "Café", .header), ("child", "Child", .header3)])
        }
        XCTAssertEqual(Data(try XCTUnwrap(f.model.outlineFocus.headingID).utf8), Data(exactID.utf8))
        f.model.navigateDisplayedOutline("child", presentedBy: oldTitle)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        let oldIdentity = f.token
        await nextFocus(f, matching: { $0.focusWasRemoved }) {
            f.document.replace([(aliasID, "Café", .header), ("child", "Child", .header3)])
        }
        XCTAssertNil(f.model.outlineFocus.projection)
        XCTAssertEqual(Data(try XCTUnwrap(f.model.displayedOutlineRows.first).id.utf8), Data(aliasID.utf8))
        f.model.navigateDisplayedOutline("child", presentedBy: oldIdentity)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    private func nextFocus(_ f: SidebarOutlineFocusFixture,
                           matching predicate: @escaping (PinkhaDocumentOutlineFocus) -> Bool,
                           action: () -> Void) async {
        let applied = expectation(description: "Original coalesced document stream applies the current outline")
        let subscription = f.model.$outlineFocus.filter(predicate).prefix(1).sink { _ in applied.fulfill() }
        action()
        await fulfillment(of: [applied], timeout: 2)
        withExtendedLifetime(subscription) {}
    }
}

@MainActor
private final class SidebarOutlineFocusFixture {
    final class Authority {
        var isCurrent = true
        var deniedIDs: Set<String> = []
        var jumps: [String] = []
    }

    let document: SidebarOutlineFocusDocument
    let authority: Authority
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel
    var token: UUID { model.outlineFocus.presentationID }

    init(headings: [(String, String, BlockText.Style)]? = nil) {
        let document = SidebarOutlineFocusDocument(headings: headings)
        let authority = Authority()
        let suite = "PinkhaOutlineFocusTests-\(UUID().uuidString)"
        let preferences = UserDefaults(suiteName: suite)!
        self.document = document
        self.authority = authority
        self.suite = suite
        self.preferences = preferences
        model = PinkhaAuthoringSidebarModel(document: document, accountID: "account", windowID: "window",
            preferences: preferences, isCurrent: { authority.isCurrent },
            canNavigate: { !authority.deniedIDs.contains($0) }, jump: { authority.jumps.append($0) })
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class SidebarOutlineFocusDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "outline-focus-document"
    let spaceId = "outline-focus-space"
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

    init(headings: [(String, String, BlockText.Style)]? = nil) {
        replace(headings ?? [
            ("a", "פרק א", .header), ("b", "הלכה Café", .header2),
            ("c", "needle", .header4), ("d", "Sibling", .header2),
            ("other", "Other needle", .header)
        ], emit: false)
    }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? update : []))
            .map { incoming in incoming.contains(.general) ? update : update.filter { incoming.contains($0) } }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func replace(_ headings: [(String, String, BlockText.Style)], emit: Bool = true) {
        for (id, title, style) in headings {
            information.add(block(id, .text(.plain(title, contentType: style)), parent: objectId))
        }
        information.add(block(objectId, .text(.empty(contentType: .title)), children: headings.map { $0.0 }))
        if emit { signal() }
    }

    func breakOriginalChildReference() {
        information.setChildren(ids: ["missing-original-child"], parentId: objectId)
        signal()
    }

    func setOpened(_ value: Bool) { lock.withLock { opened = value } }
    func signal() { updates.send([.children]) }

    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { signal() }
    @MainActor func close() async throws { setOpened(false); signal() }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       parent: String? = nil) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:])
    }
}
