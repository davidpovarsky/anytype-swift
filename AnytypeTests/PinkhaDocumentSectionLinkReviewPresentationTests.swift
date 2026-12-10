import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Original Sidebar, InfoContainer, native traversal/converters and the SAME
/// rendered-action factory used by the Buttons. The fixture never fabricates
/// an Editor/Native Context; successful mounted reveal/open remains a separate gate.
@MainActor
final class PinkhaDocumentSectionLinkReviewPresentationTests: XCTestCase {
    private typealias Review = PinkhaDocumentSectionLinkReview
    private typealias Links = PinkhaDocumentLinkOccurrences

    func testOriginalChapterKeepsAllNativeLinkOccurrencesIncludingFoldedChildren() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["hidden", "x1", "x2", "x3"])
        XCTAssertEqual(f.model.links.map(\.id), ["pre", "hidden", "x1", "x2", "x3", "outside"])
        XCTAssertEqual(f.model.sectionContents.projection?.orderedBlockIDs, ["b", "hidden", "x1", "nested", "x2", "x3"])
        XCTAssertTrue(f.document.children.allSatisfy { $0.id != "hidden" })
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualBeginCallbackConsumesBeforeTheOriginalNativeContextFailure() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let callback = f.callback()
        let visit = f.model.sectionLinkVisit
        callback()
        XCTAssertEqual(f.authority.contextAttempts, 1)
        XCTAssertNotEqual(f.model.sectionLinkVisit, visit)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertNil(f.model.displayedSectionLinkReview)
        XCTAssertNotNil(f.model.error)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.authority.opens, 0)
    }

    func testSavedBeginCannotReplayAfterFailureButANewRenderedActionCanTryCurrentRead() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        old()
        old()
        XCTAssertEqual(f.authority.contextAttempts, 1)
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 2)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
    }

    func testBeforeAdmissionCallbackCannotEnterAfterCloseAndReopen() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        let visit = f.model.sectionLinkVisit
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(f.model.sectionLinkVisit, visit)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 1)
    }

    func testBeforeAdmissionCallbackCannotEnterANewLibraryRoundTripVisit() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.model.state.page = .library
        f.model.state.page = .document
        f.selectChapter("b")
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertNil(f.model.sectionLinkReview)
    }

    func testBeforeAdmissionCallbackCannotEnterAfterFacetRoundTrip() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.model.state.documentFacet = .sources
        f.model.state.documentFacet = .links
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
    }

    func testSavedChapterCallbackCannotAdmitADifferentCurrentChapter() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.selectChapter("z")
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["outside"])
        XCTAssertNil(f.model.sectionLinkReview)
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 1)
        XCTAssertEqual(f.model.sectionContents.headingID, "z")
    }

    func testActualExplicitRetirementRejectsBeforeAnyDisappearCallback() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.model.retireSectionLinkReview()
        XCTAssertTrue(f.model.state.isPresented)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
    }

    func testHiddenSidebarAndLostOwnerRejectBeforeSamplingAnyNativeContext() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.authority.isCurrent = false
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.displayedSectionLinkReview)
        XCTAssertNil(f.model.displayedSectionContents)
        f.authority.isCurrent = true
        f.model.state.isPresented = false
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testClosedOriginalDocumentRejectsBeforeItsPublisherDelivers() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.document.setOpened(false)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.displayedSectionLinkReview)
        XCTAssertNil(f.model.displayedSectionContents)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testMissingOriginalAccountOrWindowCannotAdmitTheRenderedAction() throws {
        for pair in [("", "window"), ("account", "")] {
            let f = ChapterLinkFixture(account: pair.0, window: pair.1)
            defer { f.finish() }
            f.selectChapter("b")
            f.callback()()
            XCTAssertEqual(f.authority.contextAttempts, 0)
            XCTAssertNil(f.model.sectionLinkReview)
            XCTAssertTrue(f.authority.jumps.isEmpty)
        }
    }

    func testMissingOriginalNativeContextNeverBecomesSyntheticReadAuthority() throws {
        let f = ChapterLinkFixture(hasContextBoundary: false)
        defer { f.finish() }
        f.selectChapter("b")
        XCTAssertFalse(f.model.supportsLinkOccurrencesReview)
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertNotNil(f.model.error)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.authority.opens, 0)
    }

    func testOutsideBodyEditBeforePublisherDeliveryInvalidatesAdmission() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.document.replace(changes: [ChapterLinkDocument.heading("pa", "Changed outside", style: .text)], emit: false)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNotNil(f.model.error)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testRawUTF8OutsideLinkRetargetIsRejectedBeforeNativeContextAdmission() async throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let first = f.model.sectionContents.presentationID
        await nextUpdate(f, matching: { $0.presentationID != first }) {
            f.document.replace(changes: [ChapterLinkDocument.link("pre", "e\u{0301}")])
        }
        let old = f.callback()
        XCTAssertEqual("e\u{0301}", "é")
        XCTAssertNotEqual(Data("e\u{0301}".utf8), Data("é".utf8))
        f.document.replace(changes: [ChapterLinkDocument.link("pre", "é")], emit: false)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNotNil(f.model.error)
        XCTAssertNil(f.model.sectionLinkReview)
    }

    func testRawUTF8HeadingEditIsRejectedEvenWhenSwiftTitlesCompareEqual() async throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let first = f.model.sectionContents.presentationID
        await nextUpdate(f, matching: { $0.presentationID != first }) {
            f.document.replace(changes: [ChapterLinkDocument.heading("b", "e\u{0301}", style: .toggleHeader2, children: ["hidden"])])
        }
        let old = f.callback()
        f.document.replace(changes: [ChapterLinkDocument.heading("b", "é", style: .toggleHeader2, children: ["hidden"])], emit: false)
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNotNil(f.model.error)
        XCTAssertNil(f.model.sectionLinkReview)
    }

    func testCoalescedLinkReplacementWithEqualHeadingsRetiresTheOldRenderedButton() async throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        let headings = f.model.rows
        let order = f.document.rootOrder.map { $0 == "x2" ? "replacement" : $0 }
        await nextUpdate(f, matching: { $0.projection?.linkIDs.contains("replacement") == true }) {
            f.document.replace(changes: [ChapterLinkDocument.link("x2", "intermediate")])
            f.document.replace(order: order, changes: [ChapterLinkDocument.link("replacement", "final")])
        }
        XCTAssertEqual(f.model.rows, headings)
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["hidden", "x1", "replacement", "x3"])
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
    }

    func testDemotedChapterDoesNotSilentlyBecomeAWholeDocumentReview() async throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        await nextUpdate(f, matching: { $0.scopeWasRemoved }) {
            f.document.replace(changes: [ChapterLinkDocument.heading("b", "Body now", style: .text, children: ["hidden"])])
        }
        XCTAssertNil(f.model.sectionContents.headingID)
        XCTAssertTrue(f.model.sectionContents.scopeWasRemoved)
        old()
        f.callback()()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertEqual(f.model.displayedLinks.map(\.id), f.model.links.map(\.id))
    }

    func testBrokenOriginalHierarchyFailsBeforeAnyNativeReadOrJump() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.selectChapter("b")
        let old = f.callback()
        f.document.breakOriginalChildReference()
        old()
        XCTAssertEqual(f.authority.contextAttempts, 0)
        XCTAssertNotNil(f.model.error)
        XCTAssertNil(f.model.sectionLinkReview)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.authority.opens, 0)
    }

    func testRetainedActualCallbackDoesNotKeepItsSidebarAlive() throws {
        var f: ChapterLinkFixture? = ChapterLinkFixture()
        try XCTUnwrap(f).selectChapter("b")
        weak var model = f?.model
        let callback = try XCTUnwrap(f).callback()
        f?.finish()
        f = nil
        XCTAssertNil(model)
        callback()
        XCTAssertNil(model)
    }

    func testOldModelCallbackCannotDispatchThroughAReplacementModel() throws {
        let old = ChapterLinkFixture()
        let replacement = ChapterLinkFixture(account: "other-account")
        defer { old.finish(); replacement.finish() }
        old.selectChapter("b")
        replacement.selectChapter("z")
        let callback = old.callback()
        old.model.invalidate()
        callback()
        XCTAssertEqual(old.authority.contextAttempts, 0)
        XCTAssertEqual(replacement.authority.contextAttempts, 0)
        XCTAssertEqual(replacement.model.sectionContents.headingID, "z")
        XCTAssertNil(replacement.model.sectionLinkReview)
    }

    func testOriginalNativeConverterAndSelectionKeepTheRealLayoutSpecificRoute() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        let projected = try originalInput(f)
        var review = try Review(input: projected.input)
        let group = try XCTUnwrap(review.groups.firstIndex { $0.occurrences.contains { $0.id == "hidden" } })
        _ = try review.perform(XCTUnwrap(review.action(.group(group)))) { projected.input }
        let effect = try review.perform(XCTUnwrap(review.action(.open))) { projected.input }
        guard case .open(let occurrence) = effect else { return XCTFail("Original open effect required") }
        XCTAssertEqual(occurrence.id, "hidden")
        let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
            in: projected.items, context: projected.input.links.context)
        let block = try XCTUnwrap(projected.blocks.first { $0.id == occurrence.id })
        let details = target("shared", layout: .collection, archived: true)
        let selection = try PinkhaNativeLinkedDocument.Selection(item: item, block: block, details: details)
        let resolved = try selection.resolve(block: block, details: details)
        XCTAssertEqual(selection.blockID, "hidden")
        XCTAssertEqual(selection.targetObjectID, "shared")
        XCTAssertEqual(resolved.screenData, details.screenData())
        guard case .editor(.list(let route)) = resolved.screenData else { return XCTFail("Preserve original collection route") }
        XCTAssertEqual(route.objectId, "shared")
        XCTAssertEqual(route.spaceId, "target-space")
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.authority.opens, 0)
    }

    func testOriginalCompleteNativeInputRejectsRetargetingOutsideTheVisibleChapter() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        let first = try originalInput(f)
        var review = try Review(input: first.input)
        _ = try review.perform(XCTUnwrap(review.action(.group(0)))) { first.input }
        let reveal = try XCTUnwrap(review.action(.reveal))
        f.document.replace(changes: [ChapterLinkDocument.link("outside", "new-destination")], emit: false)
        let changed = try originalInput(f)
        XCTAssertEqual(first.input.section.linkIDs, changed.input.section.linkIDs)
        XCTAssertThrowsError(try review.perform(reveal) { changed.input })
        XCTAssertTrue(review.original.isRetired)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testOriginalKeyboardNavigationUsesOnlyMappedChapterOccurrencesInNativeOrder() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        let projected = try originalInput(f)
        let review = try Review(input: projected.input)
        let group = try XCTUnwrap(review.groups.first)
        XCTAssertEqual(group.occurrences.map(\.id), ["hidden", "x2", "x3"])
        XCTAssertEqual(group.originalOccurrenceIndexes, [1, 2, 3])
        let items = group.occurrences.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.title ?? "Link") }
        let ids = items.map(\.id)
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "hidden", direction: .next, orderedIDs: ids), "x2")
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "x2", direction: .next, orderedIDs: ids), "x3")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "hidden", direction: .previous, orderedIDs: ids))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "x3", direction: .next, orderedIDs: ids))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "pre", direction: .next, orderedIDs: ids))
    }

    func testFailureAndRetirementPreserveOutlineFocusSearchQueryAndExistingChapterScope() throws {
        let f = ChapterLinkFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "a", presentedBy: f.model.outlineFocus.presentationID)
        f.model.updateOutlineQuery("Branch")
        f.model.updateDocumentSearchQuery("kept search")
        PinkhaDocumentSectionSearchRenderedAction(sidebar: f.model,
            operation: .chapter("b", outline: f.model.outlineFocus.presentationID)).callback()()
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        f.selectChapter("b")
        let outlineQuery = f.model.outlineQuery
        let searchQuery = f.model.searchState.query
        f.callback()()
        f.model.retireSectionLinkReview()
        XCTAssertEqual(f.model.outlineFocus.headingID, "a")
        XCTAssertEqual(f.model.outlineQuery, outlineQuery)
        XCTAssertEqual(f.model.searchState.query, searchQuery)
        XCTAssertEqual(f.model.sectionSearch.headingID, "b")
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertNil(f.model.sectionLinkReview)
    }

    private func nextUpdate(_ f: ChapterLinkFixture,
                            matching predicate: @escaping (PinkhaDocumentSectionContents) -> Bool,
                            action: () -> Void) async {
        let applied = expectation(description: "Original coalesced native stream updates actual Sidebar section")
        let subscription = f.model.$sectionContents.dropFirst().filter(predicate).prefix(1).sink { _ in applied.fulfill() }
        action()
        await fulfillment(of: [applied], timeout: 2)
        withExtendedLifetime(subscription) {}
    }

    private func originalInput(_ f: ChapterLinkFixture) throws
        -> (input: Review.Input, items: [PinkhaNativeSidebarItems.LinkItem], blocks: [BlockInformation]) {
        let traversal = try PinkhaNativeBlockTraversal(rootID: f.document.objectId, container: f.document.infoContainer)
        let blocks = traversal.orderedBlocks
        let native = PinkhaNativeSidebarItems(blocks: blocks,
            linkLabel: { .init(title: $0.targetBlockID, archived: false, deleted: false) }, fileName: { _ in nil })
        let headings = blocks.compactMap { block -> PinkhaDocumentOutline.Heading? in
            guard case .text(let text) = block.content else { return nil }
            let level: Int
            switch text.contentType {
            case .header, .toggleHeader: level = 1
            case .header2, .toggleHeader2: level = 2
            case .header3, .toggleHeader3: level = 3
            case .header4: level = 4
            default: return nil
            }
            return .init(id: block.id, title: text.text, level: level)
        }
        let contents = try PinkhaDocumentSectionContents.Input(outline: PinkhaDocumentOutline(headings: headings),
            orderedBlockIDs: blocks.map(\.id), taskIDs: native.tasks.map(\.id),
            attachmentIDs: native.attachments.map(\.id), linkIDs: native.links.map(\.id))
        // Pure original data identity only, never a fabricated native Context.
        let scope = Links.Context(accountID: "account", spaceID: f.document.spaceId,
            objectID: f.document.objectId, windowID: "window",
            sessionID: UUID(uuidString: "00000000-0000-0000-0000-000000000011")!,
            generation: UUID(uuidString: "00000000-0000-0000-0000-000000000012")!)
        let links = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: native.links)
        return (try .init(links: links, contents: contents, headingID: "b"), native.links, blocks)
    }

    private func target(_ id: String, layout: DetailsLayout, archived: Bool) -> ObjectDetails {
        .init(id: id, values: [
            BundledPropertyKey.spaceId.rawValue: "target-space".protobufValue,
            BundledPropertyKey.name.rawValue: "מקור מקורי".protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: layout.rawValue.protobufValue,
            BundledPropertyKey.isArchived.rawValue: archived.protobufValue,
            BundledPropertyKey.isDeleted.rawValue: false.protobufValue
        ])
    }
}

@MainActor
private final class ChapterLinkFixture {
    final class Authority {
        var isCurrent = true
        var contextAttempts = 0
        var jumps: [String] = []
        var opens = 0
    }
    private enum Boundary: Error { case originalNativeContextUnavailable }
    let document: ChapterLinkDocument
    let authority: Authority
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel

    init(account: String = "account", window: String = "window", hasContextBoundary: Bool = true) {
        let document = ChapterLinkDocument()
        let authority = Authority()
        let suite = "PinkhaChapterLinkTests-\(UUID().uuidString)"
        let preferences = UserDefaults(suiteName: suite)!
        self.document = document; self.authority = authority
        self.suite = suite; self.preferences = preferences
        let context: (@MainActor () throws -> PinkhaNativeBlockNavigation.Context)?
        if hasContextBoundary {
            context = { authority.contextAttempts += 1; throw Boundary.originalNativeContextUnavailable }
        } else { context = nil }
        model = PinkhaAuthoringSidebarModel(document: document, accountID: account, windowID: window,
            preferences: preferences, isCurrent: { authority.isCurrent },
            makeSearchContext: context, jump: { authority.jumps.append($0) })
        model.state.isPresented = true
        model.state.page = .document
        model.state.documentFacet = .outline
    }

    func selectChapter(_ id: String) {
        model.state.documentFacet = .outline
        model.reviewSectionContents(on: id, presentedBy: model.outlineFocus.presentationID)
        model.showSectionContentsFacet(.links, presentedBy: model.sectionContents.presentationID)
    }

    func callback() -> () -> Void {
        PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .begin)
            .callback(openLinkedDocument: { [authority] _ in authority.opens += 1 })
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class ChapterLinkDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private(set) var rootOrder: [String] = []
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "section-link-document"
    let spaceId = "section-link-space"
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
        replace(order: ["pre", "a", "pa", "b", "x1", "nested", "x2", "x3", "z", "outside"],
            changes: [
                Self.link("pre", "shared"),
                Self.heading("a", "Root", style: .header),
                Self.heading("pa", "Outside body", style: .text),
                Self.heading("b", "Branch", style: .toggleHeader2, children: ["hidden"]),
                Self.link("hidden", "shared", parent: "b"),
                Self.link("x1", "other"),
                Self.heading("nested", "Nested", style: .header4),
                Self.link("x2", "shared"), Self.link("x3", "shared"),
                Self.heading("z", "Last", style: .header2),
                Self.link("outside", "shared")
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

    static func link(_ id: String, _ target: String, parent: String? = "section-link-document") -> BlockInformation {
        block(id, .link(.empty(targetBlockID: target)), parent: parent)
    }

    private static func block(_ id: String, _ content: BlockContent, children: [String] = [],
                              parent: String? = "section-link-document") -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:])
    }
}
