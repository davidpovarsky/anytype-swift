import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Production Sidebar model + original InfoContainer/native items + real
/// coalesced publisher. Native Context is never fabricated. Successful native
/// writes/previews, mounted SwiftUI and device behavior remain separate gates.
@MainActor
final class PinkhaDocumentSectionContentsPresentationTests: XCTestCase {
    func testSelectionUsesCompleteNativeOrderAndKeepsWholeDocumentArraysUntouched() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        let original = try PinkhaNativeBlockTraversal(rootID: f.document.objectId, container: f.document.infoContainer).orderedBlocks
        let allTasks = f.model.tasks
        let allFiles = f.model.attachments
        let allLinks = f.model.links
        f.select("a")
        XCTAssertEqual(f.model.state.documentFacet, .tasks)
        XCTAssertEqual(f.model.displayedTasks.map(\.id), ["ta", "hidden-task", "tb", "tc", "td"])
        XCTAssertEqual(f.model.displayedAttachments.map(\.id), ["fa", "hidden-file", "fb"])
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["la", "hidden-link", "lb"])
        XCTAssertEqual(f.model.tasks, allTasks)
        XCTAssertEqual(f.model.attachments, allFiles)
        XCTAssertEqual(f.model.links, allLinks)
        XCTAssertEqual(f.model.displayedSectionContents?.breadcrumbs.map(\.id), ["a"])
        XCTAssertEqual(f.model.displayedLinks.filter { $0.targetObjectID == "shared" }.map(\.id), ["la", "lb"])
        XCTAssertEqual(try PinkhaNativeBlockTraversal(rootID: f.document.objectId, container: f.document.infoContainer).orderedBlocks, original)
    }

    func testFoldedNativeDescendantsAreCountedButOriginalVisibilityGateStillOwnsNavigation() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        XCTAssertFalse(f.document.children.contains { $0.id == "hidden-task" })
        f.select("b")
        XCTAssertEqual(f.model.displayedTasks.map(\.id), ["hidden-task", "tb", "tc"])
        XCTAssertEqual(f.model.displayedAttachments.map(\.id), ["hidden-file", "fb"])
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["hidden-link", "lb"])
        f.authority.deniedIDs.insert("hidden-task")
        f.model.navigateDisplayedContent("hidden-task", facet: .tasks, presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertNotNil(f.model.error)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: f.token)
        XCTAssertEqual(f.authority.jumps, ["tb"])
        XCTAssertEqual(f.model.state.lastVisitedBlockID, "tb")
        XCTAssertEqual(f.model.displayedSectionContents?.taskIDs.count, 3)
    }

    func testScopedFacetScrollNeverOverwritesOriginalWholeDocumentAnchors() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.model.rememberFacetScrollAnchor("tz", facet: .tasks)
        f.model.rememberFacetScrollAnchor("fz", facet: .attachments)
        f.model.rememberFacetScrollAnchor("lz", facet: .links)
        f.select("b")
        f.model.rememberDisplayedContentScrollAnchor("tc", facet: .tasks, presentedBy: f.token)
        f.model.rememberDisplayedContentScrollAnchor(nil, facet: .tasks, presentedBy: f.token)
        f.model.rememberDisplayedContentScrollAnchor("ta", facet: .tasks, presentedBy: f.token)
        XCTAssertEqual(f.model.displayedContentScrollAnchor(facet: .tasks, presentedBy: f.token), "tc")
        f.model.showSectionContentsFacet(.attachments, presentedBy: f.token)
        f.model.rememberDisplayedContentScrollAnchor("fb", facet: .attachments, presentedBy: f.token)
        f.model.showSectionContentsFacet(.links, presentedBy: f.token)
        f.model.rememberDisplayedContentScrollAnchor("lb", facet: .links, presentedBy: f.token)
        XCTAssertEqual(f.model.state.taskScrollAnchorID, "tz")
        XCTAssertEqual(f.model.state.attachmentScrollAnchorID, "fz")
        XCTAssertEqual(f.model.state.linkScrollAnchorID, "lz")
        XCTAssertEqual(f.model.sectionContents.scrollAnchor(for: .tasks), "tc")
        XCTAssertEqual(f.model.sectionContents.scrollAnchor(for: .attachments), "fb")
        f.model.showFullDocumentContents(presentedBy: f.token)
        XCTAssertEqual(f.model.displayedContentScrollAnchor(facet: .links, presentedBy: f.token), "lz")
        XCTAssertEqual(f.model.displayedLinks, f.model.links)
        XCTAssertNil(f.model.sectionContents.scrollAnchor(for: .links))
    }

    func testOldWholeDocumentAndOldSectionCallbacksCannotActInsideAReplacementScope() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.model.state.documentFacet = .tasks
        let whole = f.token
        f.select("a")
        let first = f.token
        f.select("b")
        let current = f.token
        for stale in [whole, first] {
            f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: stale)
            f.model.rememberDisplayedContentScrollAnchor("tb", facet: .tasks, presentedBy: stale)
            f.model.showFullDocumentContents(presentedBy: stale)
            f.model.showSectionContentsFacet(.links, presentedBy: stale)
        }
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertEqual(f.token, current)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertNil(f.model.sectionContents.scrollAnchor(for: .tasks))
        f.model.navigateDisplayedContent("ta", facet: .tasks, presentedBy: current)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        f.model.navigateDisplayedContent("tc", facet: .tasks, presentedBy: current)
        XCTAssertEqual(f.authority.jumps, ["tc"])
    }

    func testFacetReplacementRetiresCallbacksAndLibraryDepartureClearsScopeTextAndRows() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let tasks = f.token
        f.model.showSectionContentsFacet(.links, presentedBy: tasks)
        XCTAssertNotEqual(f.token, tasks)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: tasks)
        f.model.rememberDisplayedContentScrollAnchor("tb", facet: .tasks, presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertNil(f.model.sectionContents.scrollAnchor(for: .tasks))
        f.model.state.page = .library
        XCTAssertNil(f.model.sectionContents.projection)
        XCTAssertNil(f.model.sectionContents.headingID)
        f.model.navigateDisplayedContent("lb", facet: .links, presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        f.model.state.page = .document
        XCTAssertEqual(f.model.displayedLinks, f.model.links)
    }

    func testExplicitViewRetirementRejectsCallbacksAndAllowsANewSelectionFromCurrentOriginalRows() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let previous = f.token
        f.model.retireSectionContents()
        XCTAssertNil(f.model.displayedSectionContents)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: previous)
        f.model.showSectionContentsFacet(.links, presentedBy: previous)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        f.select("b")
        XCTAssertEqual(f.model.displayedTasks.map(\.id), ["hidden-task", "tb", "tc"])
        XCTAssertNotEqual(f.token, previous)
    }

    func testSameHeadingSnapshotStillRefreshesRealTaskTextAndCheckedStateBeforeEarlyReturn() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let headings = f.model.rows
        let old = f.token
        await nextUpdate(f, matching: { $0.presentationID != old }) {
            f.document.replace(changes: [SectionContentsDocument.task("tb", "מעודכן e\u{0301}", checked: true)])
        }
        XCTAssertEqual(f.model.rows, headings)
        let item = try XCTUnwrap(f.model.displayedTasks.first { $0.id == "tb" })
        XCTAssertEqual(Data(item.text.utf8), Data("מעודכן e\u{0301}".utf8))
        XCTAssertTrue(item.isChecked)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: old)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testCoalescedContentOnlyReplacementUsesFinalLiveRowsAndDropsDeadScopedScroll() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        f.model.rememberDisplayedContentScrollAnchor("tb", facet: .tasks, presentedBy: f.token)
        let old = f.token
        let order = f.document.rootOrder.map { $0 == "tb" ? "replacement-task" : $0 }
        await nextUpdate(f, matching: { $0.projection?.taskIDs.contains("replacement-task") == true }) {
            f.document.replace(changes: [SectionContentsDocument.task("tb", "Intermediate", checked: true)])
            f.document.replace(order: order, changes: [SectionContentsDocument.task("replacement-task", "Final", checked: false)])
        }
        XCTAssertEqual(f.model.displayedTasks.map(\.id), ["hidden-task", "replacement-task", "tc"])
        XCTAssertEqual(f.model.displayedTasks.first { $0.id == "replacement-task" }?.text, "Final")
        XCTAssertNil(f.model.sectionContents.scrollAnchor(for: .tasks))
        XCTAssertNotEqual(f.token, old)
        XCTAssertFalse(f.model.tasks.contains { $0.id == "tb" })
    }

    func testOriginalFileStateAndLinkTargetRefreshWithoutAnOutlineChange() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        XCTAssertEqual(f.model.displayedAttachments.first?.state, .uploading)
        XCTAssertEqual(f.model.displayedLinks.first?.targetState, .empty)
        let old = f.token
        await nextUpdate(f, matching: { $0.presentationID != old }) {
            f.document.replace(changes: [
                SectionContentsDocument.file("fb", target: "changed", state: .error),
                SectionContentsDocument.link("lb", target: "new-uncached-target")
            ])
        }
        let file = try XCTUnwrap(f.model.displayedAttachments.first { $0.id == "fb" })
        XCTAssertEqual(file.state, .error)
        XCTAssertEqual(file.targetObjectID, "changed")
        XCTAssertFalse(file.canPreviewTarget)
        let link = try XCTUnwrap(f.model.displayedLinks.first { $0.id == "lb" })
        XCTAssertEqual(link.targetObjectID, "new-uncached-target")
        XCTAssertEqual(link.targetState, .unavailable)
        XCTAssertFalse(link.canOpenTarget)
        XCTAssertEqual(f.model.displayedSectionContents?.attachmentIDs, ["hidden-file", "fb"])
    }

    func testRealRenameAndReparentUpdateBreadcrumbsWithoutChangingOriginalNavigationIdentity() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        await nextUpdate(f, matching: { $0.projection?.breadcrumbs.map(\.id) == ["z", "b"] }) {
            f.document.replace(order: ["a", "ta", "z", "b", "tb", "fb", "lb", "c", "tc", "d", "td"],
                changes: [SectionContentsDocument.heading("b", "חדש Café", style: .toggleHeader2,
                    children: ["hidden-task", "hidden-file", "hidden-link"])])
        }
        XCTAssertEqual(f.model.displayedSectionContents?.root.heading.title, "חדש Café")
        XCTAssertEqual(f.model.displayedTasks.map(\.id), ["hidden-task", "tb", "tc"])
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: f.token)
        XCTAssertEqual(f.authority.jumps, ["tb"])
    }

    func testDemotedHeadingFallsBackVisiblyToFullNativeFacetLists() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let old = f.token
        await nextUpdate(f, matching: { $0.scopeWasRemoved }) {
            f.document.replace(changes: [SectionContentsDocument.heading("b", "Now text", style: .text,
                children: ["hidden-task", "hidden-file", "hidden-link"])])
        }
        XCTAssertNil(f.model.sectionContents.projection)
        XCTAssertTrue(f.model.sectionContents.scopeWasRemoved)
        XCTAssertEqual(f.model.displayedTasks, f.model.tasks)
        XCTAssertTrue(f.model.displayedTasks.contains { $0.id == "tz" })
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: old)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testDeletedSectionHeadingCannotRetainItsOldTitleOrSubset() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        await nextUpdate(f, matching: { $0.scopeWasRemoved }) {
            f.document.replace(order: f.document.rootOrder.filter { $0 != "b" })
        }
        XCTAssertNil(f.model.sectionContents.headingID)
        XCTAssertNil(f.model.displayedSectionContents)
        XCTAssertEqual(f.model.displayedLinks, f.model.links)
        XCTAssertFalse(f.model.links.contains { $0.id == "hidden-link" })
    }

    func testMalformedOriginalTraversalClearsTheScopeAndCannotDispatchOldRows() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let stale = f.token
        await nextUpdate(f, matching: { $0.scopeWasRemoved }) {
            f.document.breakOriginalChildReference()
        }
        XCTAssertNil(f.model.displayedSectionContents)
        XCTAssertTrue(f.model.displayedTasks.isEmpty)
        XCTAssertTrue(f.model.displayedAttachments.isEmpty)
        XCTAssertTrue(f.model.displayedLinks.isEmpty)
        XCTAssertNotNil(f.model.error)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: stale)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testCurrentOwnerLossImmediatelyHidesRowsAndTheRealUpdateClearsLocalScope() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let stale = f.token
        f.authority.isCurrent = false
        XCTAssertNil(f.model.displayedSectionContents)
        XCTAssertTrue(f.model.displayedTasks.isEmpty)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: stale)
        XCTAssertTrue(f.authority.jumps.isEmpty)
        await nextUpdate(f, matching: { $0.headingID == nil }) { f.document.signal() }
        XCTAssertNil(f.model.sectionContents.projection)
        XCTAssertFalse(f.model.sectionContents.scopeWasRemoved)
        f.authority.isCurrent = true
        f.model.invalidate()
        f.select("a")
        XCTAssertNil(f.model.sectionContents.headingID)
    }

    func testClosedDocumentRetiresLocalTextWithoutInventingADeletedHeading() async throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        await nextUpdate(f, matching: { $0.headingID == nil }) {
            f.document.setOpened(false)
            f.document.signal()
        }
        XCTAssertNil(f.model.displayedSectionContents)
        XCTAssertFalse(f.model.sectionContents.scopeWasRemoved)
        XCTAssertTrue(f.model.displayedAttachments.isEmpty)
        XCTAssertTrue(f.model.displayedLinks.isEmpty)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: f.token)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testCanonicalUnicodeAliasCannotSelectOrReplaceTheOriginalHeadingIdentity() async throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let f = SectionContentsFixture(branchID: exact)
        defer { f.finish() }
        f.select(alias)
        XCTAssertNil(f.model.sectionContents.headingID)
        f.select(exact)
        XCTAssertEqual(Data(try XCTUnwrap(f.model.sectionContents.headingID).utf8), Data(exact.utf8))
        let old = f.token
        await nextUpdate(f, matching: { $0.scopeWasRemoved }) {
            f.document.replace(order: f.document.rootOrder.map { $0.utf8.elementsEqual(exact.utf8) ? alias : $0 },
                changes: [SectionContentsDocument.heading(alias, "Branch", style: .toggleHeader2,
                    children: ["hidden-task", "hidden-file", "hidden-link"]),
                    SectionContentsDocument.task("hidden-task", "Hidden", parent: alias),
                    SectionContentsDocument.file("hidden-file", target: "pending", state: .uploading, parent: alias),
                    SectionContentsDocument.link("hidden-link", target: "", parent: alias)])
        }
        XCTAssertNil(f.model.sectionContents.projection)
        f.model.navigateDisplayedContent("tb", facet: .tasks, presentedBy: old)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testOriginalTaskCompletionFailureDoesNotOptimisticallyChangeTheNativeCheckbox() throws {
        let f = SectionContentsFixture(failingNativeContext: true)
        defer { f.finish() }
        f.select("b")
        let item = try XCTUnwrap(f.model.displayedTasks.first { $0.id == "tb" })
        let nativeBefore = f.document.infoContainer.get(id: "tb")
        let old = f.token
        f.model.setDisplayedTaskCompletion(item, checked: true, presentedBy: old)
        XCTAssertEqual(f.authority.contextAttempts, 1)
        XCTAssertEqual(f.document.infoContainer.get(id: "tb"), nativeBefore)
        XCTAssertFalse(try XCTUnwrap(f.model.displayedTasks.first { $0.id == "tb" }).isChecked)
        XCTAssertNotNil(f.model.error)
        XCTAssertNotEqual(f.token, old)
        f.model.setDisplayedTaskCompletion(item, checked: true, presentedBy: old)
        XCTAssertEqual(f.authority.contextAttempts, 1)
    }

    func testScopedPreviewAndOpenRejectOldTicketsBeforeTheOriginalContextFactory() throws {
        let f = SectionContentsFixture(failingNativeContext: true)
        defer { f.finish() }
        f.select("b")
        f.model.showSectionContentsFacet(.attachments, presentedBy: f.token)
        let file = try XCTUnwrap(f.model.displayedAttachments.first { $0.id == "fb" })
        let previous = f.token
        f.model.showSectionContentsFacet(.links, presentedBy: f.token)
        XCTAssertThrowsError(try f.model.prepareDisplayedAttachment(file, presentedBy: previous))
        XCTAssertEqual(f.authority.contextAttempts, 0)
        let link = try XCTUnwrap(f.model.displayedLinks.first { $0.id == "lb" })
        XCTAssertThrowsError(try f.model.prepareDisplayedLink(link, presentedBy: f.token))
        XCTAssertEqual(f.authority.contextAttempts, 1)
        f.model.showSectionContentsFacet(.attachments, presentedBy: f.token)
        XCTAssertThrowsError(try f.model.prepareDisplayedAttachment(file, presentedBy: f.token))
        XCTAssertEqual(f.authority.contextAttempts, 2)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        XCTAssertEqual(f.model.displayedAttachments.map(\.id), ["hidden-file", "fb"])
    }

    func testLinksByDestinationExitsSectionBeforeCallingTheUnchangedWholeDocumentRoute() throws {
        let f = SectionContentsFixture(failingNativeContext: true)
        defer { f.finish() }
        f.select("b")
        f.model.showSectionContentsFacet(.links, presentedBy: f.token)
        let scoped = f.token
        XCTAssertEqual(f.model.displayedLinks.count, 2)
        f.model.beginFullDocumentLinkOccurrencesReview(presentedBy: scoped)
        XCTAssertNil(f.model.sectionContents.projection)
        XCTAssertEqual(f.model.displayedLinks.map(\.id), ["la", "hidden-link", "lb", "lz"])
        XCTAssertEqual(f.authority.contextAttempts, 1)
        XCTAssertNil(f.model.linkOccurrencesReview)
        XCTAssertNotNil(f.model.error)
        // Failure to obtain a real native Context is not invented authority or
        // successful full-review admission; only the display scope was cleared.
        f.model.beginFullDocumentLinkOccurrencesReview(presentedBy: scoped)
        XCTAssertEqual(f.authority.contextAttempts, 1)
    }

    func testOutlineQueryFocusAndWholeDocumentSourceSearchStateAreNotRewrittenByScope() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.model.updateOutlineQuery("Branch")
        let originalRows = f.model.displayedOutlineRows
        let originalQuery = f.model.outlineQuery
        let originalSourcePhase = f.model.sourceLocations.phase
        let originalSearchQuery = f.model.searchState.query
        f.model.reviewSectionContents(on: "b", presentedBy: f.model.outlineFocus.presentationID)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        f.model.state.documentFacet = .sources
        XCTAssertEqual(f.model.sourceLocations.phase, originalSourcePhase)
        f.model.state.documentFacet = .search
        XCTAssertEqual(f.model.searchState.query, originalSearchQuery)
        f.model.showSectionContentsFacet(.outline, presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows, originalRows)
        XCTAssertEqual(f.model.outlineQuery, originalQuery)
        XCTAssertNil(f.model.outlineFocus.headingID)
        f.model.showFullDocumentContents(presentedBy: f.token)
        XCTAssertEqual(f.model.displayedOutlineRows, originalRows)
        XCTAssertEqual(f.model.outlineQuery, "Branch")
    }

    func testScopedKeyboardAndRotorInputsKeepExactNativeIDsAndOrder() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        f.select("b")
        let items = f.model.displayedTasks.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.text) }
        XCTAssertEqual(items.map(\.id), ["hidden-task", "tb", "tc"])
        XCTAssertEqual(items.map(\.label), ["Hidden", "Branch task", "Child task"])
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "hidden-task", direction: .next,
            orderedIDs: items.map(\.id)), "tb")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "ta", direction: .next, orderedIDs: items.map(\.id)))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "tc", direction: .next, orderedIDs: items.map(\.id)))
        // Exact inputs to the existing modifiers, not a mounted UI claim.
        XCTAssertEqual(f.model.tasks.last?.id, "tz")
    }

    func testStaleOutlineSelectionCannotReenterAReplacementSection() throws {
        let f = SectionContentsFixture()
        defer { f.finish() }
        let old = f.model.outlineFocus.presentationID
        f.model.reviewSectionContents(on: "a", presentedBy: old)
        f.model.reviewSectionContents(on: "b", presentedBy: old)
        XCTAssertEqual(f.model.sectionContents.headingID, "a")
        f.model.state.documentFacet = .outline
        f.model.reviewSectionContents(on: "b", presentedBy: f.model.outlineFocus.presentationID)
        XCTAssertEqual(f.model.sectionContents.headingID, "b")
        let current = f.token
        f.authority.isCurrent = false
        f.model.showFullDocumentContents(presentedBy: current)
        XCTAssertTrue(f.model.displayedTasks.isEmpty)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    private func nextUpdate(_ f: SectionContentsFixture,
                            matching predicate: @escaping (PinkhaDocumentSectionContents) -> Bool,
                            action: () -> Void) async {
        let applied = expectation(description: "Production model accepts the original coalesced native update")
        let subscription = f.model.$sectionContents.dropFirst().filter(predicate).prefix(1).sink { _ in applied.fulfill() }
        action()
        await fulfillment(of: [applied], timeout: 2)
        withExtendedLifetime(subscription) {}
    }
}

@MainActor
private final class SectionContentsFixture {
    final class Authority {
        var isCurrent = true
        var deniedIDs: Set<String> = []
        var jumps: [String] = []
        var contextAttempts = 0
    }

    private enum Boundary: Error { case noNativeContext }
    let document: SectionContentsDocument
    let authority: Authority
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel
    var token: UUID { model.sectionContents.presentationID }

    init(branchID: String = "b", failingNativeContext: Bool = false) {
        let document = SectionContentsDocument(branchID: branchID)
        let authority = Authority()
        let suite = "PinkhaSectionContentsTests-\(UUID().uuidString)"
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
        model = PinkhaAuthoringSidebarModel(document: document, accountID: "account", windowID: "window",
            preferences: preferences, isCurrent: { authority.isCurrent },
            canNavigate: { !authority.deniedIDs.contains($0) }, makeSearchContext: context,
            jump: { authority.jumps.append($0) })
    }

    func select(_ headingID: String) {
        model.state.page = .document
        model.state.documentFacet = .outline
        model.reviewSectionContents(on: headingID, presentedBy: model.outlineFocus.presentationID)
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class SectionContentsDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private let hidden: Set<String> = ["hidden-task", "hidden-file", "hidden-link"]
    private(set) var rootOrder: [String] = []
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "section-contents-document"
    let spaceId = "section-contents-space"
    var infoContainer: any InfoContainerProtocol { information }
    // The real Sidebar must use the complete InfoContainer traversal rather
    // than this document's visible rows when a native chapter is folded.
    var children: [BlockInformation] { information.children(of: objectId).filter { !hidden.contains($0.id) } }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { children.isEmpty }
    var isOpened: Bool { lock.withLock { opened } }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var permissions: ObjectPermissions { .init() }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { updates.eraseToAnyPublisher() }

    init(branchID: String = "b") {
        replace(order: ["prefix", "a", "ta", "fa", "la", branchID, "tb", "fb", "lb", "c", "tc", "d", "td",
                        "z", "tz", "fz", "lz"],
            changes: [
                Self.heading("prefix", "Prefix", style: .text),
                Self.heading("a", "Chapter A", style: .header),
                Self.task("ta", "Root task"), Self.file("fa", target: "shared", state: .done),
                Self.link("la", target: "shared"),
                Self.heading(branchID, "Branch", style: .toggleHeader2,
                    children: ["hidden-task", "hidden-file", "hidden-link"]),
                Self.task("hidden-task", "Hidden", parent: branchID),
                Self.file("hidden-file", target: "pending", state: .uploading, parent: branchID),
                Self.link("hidden-link", target: "", parent: branchID),
                Self.task("tb", "Branch task"), Self.file("fb", target: "shared", state: .done),
                Self.link("lb", target: "shared"),
                Self.heading("c", "Child", style: .header4), Self.task("tc", "Child task"),
                Self.heading("d", "Sibling", style: .header2), Self.task("td", "Sibling task"),
                Self.heading("z", "Next", style: .header), Self.task("tz", "Outside task"),
                Self.file("fz", target: "outside", state: .done), Self.link("lz", target: "outside")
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
        signal()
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

    static func task(_ id: String, _ text: String, checked: Bool = false,
                     parent: String = "section-contents-document") -> BlockInformation {
        var value = BlockText.plain(text, contentType: .checkbox)
        value.checked = checked
        return block(id, .text(value), parent: parent)
    }

    static func file(_ id: String, target: String, state: BlockFileState,
                     parent: String = "section-contents-document") -> BlockInformation {
        block(id, .file(.init(metadata: .init(targetObjectId: target), contentType: .file, state: state)),
              parent: parent)
    }

    static func link(_ id: String, target: String,
                     parent: String = "section-contents-document") -> BlockInformation {
        block(id, .link(.empty(targetBlockID: target)), parent: parent)
    }

    private static func block(_ id: String, _ content: BlockContent, children: [String] = [],
                              parent: String? = "section-contents-document") -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:])
    }
}
