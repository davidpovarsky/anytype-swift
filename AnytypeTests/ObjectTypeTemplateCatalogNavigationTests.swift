import Foundation
import XCTest
import Services
@testable import Anytype

/// Exercises the actual original type-template consumer with its existing
/// controlled protocol fixture. It does not substitute a catalog or renderer.
@MainActor
final class ObjectTypeTemplateCatalogNavigationTests: XCTestCase {
    func testEmptyQueryPreservesOriginalOrderDefaultAndAddCard() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-b", emit: false)
            try await f.load(rows: [f.template("b", title: "Beta"), f.template("a", title: "Alpha")])
            let original = f.model.templates.map(\.model)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-b", "template-a", "Add template"])
            XCTAssertEqual(f.model.catalogTemplates.map(\.model), original)
            XCTAssertEqual(f.model.catalogMatchCount, 2)
            XCTAssertEqual(f.model.templatesCount, 2)
            let row = try f.row("template-b")
            guard case .installed(let value) = row.model.mode else {
                return XCTFail("The original installed preview was replaced")
            }
            XCTAssertTrue(value.isDefault)
        }
    }

    func testTrimmedCaseInsensitiveQueryFiltersOnlyLoadedTitles() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("b", title: "Beta"), f.template("a", title: "Alpha")])
            let original = f.model.templates.map(\.model)
            f.model.setCatalogQuery("  aLPHa  ", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogQuery, "  aLPHa  ")
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-a", "Add template"])
            XCTAssertEqual(f.model.catalogMatchCount, 1)
            XCTAssertEqual(f.model.templatesCount, 2)
            XCTAssertEqual(f.model.templates.map(\.model), original)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testHebrewDiacriticsAreMatchedWithoutChangingStoredTitles() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("m", title: "מִשְׁנָה"), f.template("g", title: "גמרא")])
            f.model.setCatalogQuery("משנה", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-m", "Add template"])
            let original = try f.row("template-m")
            guard case .installed(let value) = original.model.mode else {
                return XCTFail("Expected the original installed preview")
            }
            XCTAssertEqual(Array(value.title.utf8), Array("מִשְׁנָה".utf8))
        }
    }

    func testWhitespaceAndClearRestoreEveryOriginalPreviewValue() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("b", title: "Beta"), f.template("a", title: "Alpha")])
            let original = f.model.templates.map(\.model)
            let context = f.model.presentationID
            f.model.setCatalogQuery("Beta", presentationID: context)
            XCTAssertEqual(f.model.catalogMatchCount, 1)
            f.model.setCatalogQuery(" \n ", presentationID: context)
            XCTAssertFalse(f.model.catalogHasQuery)
            XCTAssertEqual(f.model.catalogTemplates.map(\.model), original)
            f.model.setCatalogQuery("", presentationID: context)
            XCTAssertEqual(f.model.catalogTemplates.map(\.model), original)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testNoMatchKeepsExplicitAddWithoutStartingAnyMutation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha")])
            f.model.setCatalogQuery("not a template name", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogMatchCount, 0)
            XCTAssertEqual(f.model.templatesCount, 1)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["Add template"])
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testReadonlyCatalogSearchStillUsesOriginalInspectionRoute() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            f.model.setCatalogQuery("Beta", presentationID: f.model.presentationID)
            XCTAssertTrue(f.model.canSearchCatalog)
            XCTAssertFalse(f.model.canEdit)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-b"])
            let row = try f.row("template-b")
            let snapshot = f.model.catalogSnapshot
            f.model.onCatalogTemplateTap(model: row.model, from: snapshot)
            XCTAssertEqual(f.output!.navigations, [.init(
                objectID: f.document.objectId, spaceID: f.document.spaceId, templateID: "template-b"
            )])
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testDirectChoiceRequiresTheExactCurrentVisibleRow() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let hidden = try f.row("template-b")
            f.model.setCatalogQuery("Alpha", presentationID: f.model.presentationID)
            f.model.onCatalogTemplateTap(model: hidden.model, from: f.model.catalogSnapshot)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let visible = try f.row("template-a")
            f.model.onCatalogTemplateTap(model: visible.model, from: f.model.catalogSnapshot)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-a"])
        }
    }

    func testRetainedRowCallbackRejectsAChangedQuery() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let row = try f.row("template-b")
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: row.model, from: snapshot) }
            f.model.setCatalogQuery("Alpha", presentationID: f.model.presentationID)
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNotEqual(snapshot, f.model.catalogSnapshot)
        }
    }

    func testQueryABARejectsTheEarlierCapturedCatalogAction() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let row = try f.row("template-b")
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: row.model, from: snapshot) }
            f.model.setCatalogQuery("Alpha", presentationID: f.model.presentationID)
            f.model.setCatalogQuery("", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-a", "template-b", "Add template"])
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNotEqual(snapshot, f.model.catalogSnapshot)
        }
    }

    func testReorderRejectsSavedCallbackAndCurrentCallbackKeepsIdentity() async throws {
        try await withTemplateWorkflowFixture { f in
            let a = f.template("a", title: "Alpha")
            let b = f.template("b", title: "Beta")
            try await f.load(rows: [a, b])
            let row = try f.row("template-b")
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: row.model, from: snapshot) }
            await f.subscription.publish(0, rows: [b, a])
            try await f.waitUntil("original reordered catalog") {
                f.model.catalogSnapshot != snapshot
                    && f.model.catalogTemplates.map(\.id) == ["template-b", "template-a", "Add template"]
            }
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let current = try f.row("template-b")
            f.model.onCatalogTemplateTap(model: current.model, from: f.model.catalogSnapshot)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-b"])
        }
    }

    func testSameIDTitleReplacementInvalidatesTheCapturedRow() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Old title")])
            let old = try f.row()
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: old.model, from: snapshot) }
            await f.subscription.publish(0, rows: [f.template("a", title: "New title")])
            try await f.waitUntil("replacement original title") {
                guard let row = f.model.templates.first,
                      case .installed(let value) = row.model.mode else { return false }
                return f.model.catalogSnapshot != snapshot && value.title == "New title"
            }
            f.model.setCatalogQuery("New", presentationID: f.model.presentationID)
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertEqual(f.model.catalogMatchCount, 1)
        }
    }

    func testEquivalentCatalogReemissionStillRetiresTheEarlierCallback() async throws {
        try await withTemplateWorkflowFixture { f in
            let a = f.template("a", title: "Alpha")
            try await f.load(rows: [a])
            let row = try f.row()
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: row.model, from: snapshot) }
            await f.subscription.publish(0, rows: [a])
            try await f.waitUntil("a distinct accepted catalog assignment") { f.model.catalogSnapshot != snapshot }
            XCTAssertEqual(f.model.catalogSnapshot.rows, snapshot.rows)
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testPermissionOnlyChangeKeepsReadonlySearchAndDefaultDecoration() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-b", emit: false)
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let before = f.model.catalogSnapshot
            f.document.setEditable(false)
            try await f.waitUntil("original permission projection") {
                f.model.catalogSnapshot != before && !f.model.canEdit
                    && f.model.templates.map(\.id) == ["template-a", "template-b"]
            }
            f.model.setCatalogQuery("Beta", presentationID: f.model.presentationID)
            XCTAssertTrue(f.model.canSearchCatalog)
            XCTAssertEqual(f.model.catalogTemplates.map(\.id), ["template-b"])
            let row = try f.row("template-b")
            guard case .installed(let value) = row.model.mode else {
                return XCTFail("Expected the original default row")
            }
            XCTAssertTrue(value.isDefault)
            f.model.onCatalogTemplateTap(model: row.model, from: f.model.catalogSnapshot)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-b"])
        }
    }

    func testSearchAndClearLeaveOriginalFailureAndRetryStateIntact() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha")])
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            let errorID = try XCTUnwrap(f.model.operationFailure).id
            f.model.setCatalogQuery("Alpha", presentationID: f.model.presentationID)
            f.model.setCatalogQuery("", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.operationFailure?.id, errorID)
            XCTAssertTrue(f.model.canRetryOperation)
            XCTAssertNil(f.model.toastBarData)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 1)
        }
    }

    func testRepeatedQueriesDoNotRestartTheOriginalSubscription() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load(rows: [f.template("a", title: "Alpha")])
            let context = f.model.presentationID
            for query in ["a", "al", "no match", "", "Alpha"] {
                f.model.setCatalogQuery(query, presentationID: context)
            }
            let starts = await f.subscription.startCount
            let stops = await f.subscription.stopCount
            let active = await f.subscription.activeCount
            XCTAssertEqual(starts, 1)
            XCTAssertEqual(stops, 0)
            XCTAssertEqual(active, 1)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testSearchIsUnavailableBeforeOriginalCatalogEmission() async throws {
        try await withTemplateWorkflowFixture { f in
            f.model.onAppear()
            f.model.setCatalogQuery("premature", presentationID: f.model.presentationID)
            XCTAssertTrue(f.model.isLoadingTemplates)
            XCTAssertFalse(f.model.canSearchCatalog)
            XCTAssertEqual(f.model.catalogQuery, "")
            try await f.load(rows: [f.template("a", title: "Alpha")])
            f.model.setCatalogQuery("Alpha", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogQuery, "Alpha")
            XCTAssertEqual(f.model.catalogMatchCount, 1)
        }
    }

    func testCanonicallyEquivalentLookingIDsStayDistinctInProjection() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            let composed = f.template("\u{00e9}", title: "Same title")
            let decomposed = f.template("e\u{0301}", title: "Same title")
            try await f.load(rows: [composed, decomposed])
            f.model.setCatalogQuery("same", presentationID: f.model.presentationID)
            let ids = f.model.catalogTemplates.map { Array($0.id.utf8) }
            XCTAssertEqual(ids, [Array(composed.id.utf8), Array(decomposed.id.utf8)])
            XCTAssertNotEqual(ids[0], ids[1])
            XCTAssertEqual(f.model.catalogMatchCount, 2)
            XCTAssertEqual(f.model.templatesCount, 2)
        }
    }
}
