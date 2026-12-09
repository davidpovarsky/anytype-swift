import Foundation
import XCTest
@testable import PinkhaKit

/// Canonical producer inputs, not a second resolver or a fixture-only model.
/// These cases are source fixtures until executed by the original Apple owner.
final class PinkhaFootnoteNavigatorTests: XCTestCase {
    typealias Navigator = PinkhaFootnoteNavigator

    func testOriginalDocumentOrderAndNumberingSurviveSearch() throws {
        let first = try anchor(1), second = try anchor(2)
        let value = try Navigator(snapshot: document(
            pair(second, prefix: "second", body: "הערה שנייה") + pair(first, prefix: "first", body: "הערה ראשונה")))
        XCTAssertEqual(value.rows.map(\.anchor), [second, first])
        XCTAssertEqual(value.rows.map(\.number), [1, 2])
        let filtered = value.filteredRows(query: "ראשונה", locale: Locale(identifier: "he"))
        XCTAssertEqual(filtered.map(\.anchor), [first])
        XCTAssertEqual(filtered.map(\.number), [2], "A filtered result keeps its original ordinal.")
    }

    func testSplitReferenceRetainsEveryOriginalFragmentAndUTF16Range() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            .init(id: "first", text: try .init(text: "אב", marks: [.init(anchor: note, range: NSRange(location: 1, length: 1))])),
            .init(id: "last", text: try .init(text: "ג📖 ד", marks: [.init(anchor: note, range: NSRange(location: 0, length: 3))])),
            .init(id: "body", text: try .init(text: "הערה"), footnoteAnchor: note)
        ]))
        let row = try XCTUnwrap(value.rows.first)
        XCTAssertEqual(row.fragments.map(\.blockID), ["first", "last"])
        XCTAssertEqual(row.fragments.map(\.range), [NSRange(location: 1, length: 1), NSRange(location: 0, length: 3)])
        XCTAssertEqual(row.fragments.map(\.text), ["ב", "ג📖"])
        XCTAssertEqual(row.referenceText, "ב\nג📖")
        XCTAssertEqual(row.referenceBlocks.map(\.text.text), ["אב", "ג📖 ד"])
        XCTAssertEqual(try value.request(anchor: note, destination: .reference).anchor, note)
    }

    func testFullBodyDescendantsAndFormattingRemainOriginal() throws {
        let note = try anchor(1)
        let root = PinkhaAuthoringBlock(id: "body", text: try .init(text: "שורש"),
            style: .quote, children: ["child"], direction: .rightToLeft,
            indentationLevel: 2, indentationPoints: 28, footnoteAnchor: note)
        let child = PinkhaAuthoringBlock(id: "child", text: try .init(text: "Full child 📖\nשָׁלוֹם"),
            style: .checkbox(true), inlineStyles: [.init(range: NSRange(location: 0, length: 4), styles: [.bold])],
            direction: .leftToRight, alignment: .center, indentationLevel: 3, indentationPoints: 42)
        let snapshot = document([try reference(note), root, child])
        let row = try XCTUnwrap(Navigator(snapshot: snapshot).rows.first)
        XCTAssertEqual(row.bodyBlocks.map(\.id), ["body", "child"])
        XCTAssertEqual(row.bodyBlocks.map(\.text), [root.text, child.text])
        XCTAssertEqual(row.bodyBlocks.map(\.children), [["child"], []])
        XCTAssertEqual(row.bodyBlocks.map(\.style), [.quote, .checkbox(true)])
        XCTAssertEqual(row.bodyBlocks.last?.inlineStyles, child.inlineStyles)
        XCTAssertEqual(row.bodyBlocks.last?.alignment, .center)
        XCTAssertEqual(row.bodyText, "שורש\nFull child 📖\nשָׁלוֹם")
        XCTAssertEqual(row.bodyTargets, ["body"])
    }

    func testOriginalTableAndAllCellTextRemainInTheBody() throws {
        let note = try anchor(1)
        let table = PinkhaAuthoringTable(columnIDs: ["column"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["cell"])])
        let snapshot = document([
            try reference(note),
            .init(id: "body", text: try .init(text: "הערה"), children: ["table"], footnoteAnchor: note),
            .init(id: "table", text: try .init(text: ""), children: ["cell"], table: table),
            .init(id: "cell", text: try .init(text: "תא מלא 📖"))
        ])
        let row = try XCTUnwrap(Navigator(snapshot: snapshot).rows.first)
        XCTAssertEqual(row.bodyBlocks.map(\.id), ["body", "table", "cell"])
        XCTAssertEqual(row.bodyBlocks[1].table, table)
        XCTAssertTrue(row.bodyText.hasSuffix("תא מלא 📖"))
        XCTAssertEqual(row.bodyTargets, ["body"])
    }

    func testDisplaySearchMatchesNiqqudCaseAndEmojiWithoutChangingBytes() throws {
        let note = try anchor(1)
        let exact = "שָׁלוֹם ABC 📖 ש\u{05c1}"
        let value = try Navigator(snapshot: document(pair(note, prefix: "n", body: exact)))
        for query in ["שלום", "abc", "📖"] {
            XCTAssertEqual(value.filteredRows(query: query, locale: Locale(identifier: "he")).map(\.anchor), [note])
        }
        XCTAssertTrue(try XCTUnwrap(value.rows.first).bodyText.utf8.elementsEqual(exact.utf8))
    }

    func testDistinctEqualTextNotesKeepSeparateCanonicalIdentities() throws {
        let a = try anchor(1), b = try anchor(2)
        let value = try Navigator(snapshot: document(pair(a, prefix: "a", body: "זהה") + pair(b, prefix: "b", body: "זהה")))
        XCTAssertEqual(value.filteredRows(query: "זהה").count, 2)
        XCTAssertNotEqual(value.rows[0].id, value.rows[1].id)
        XCTAssertNotEqual(try value.request(anchor: a, destination: .body).bodyBlockID,
                          try value.request(anchor: b, destination: .body).bodyBlockID)
    }

    func testMissingReferenceRetainsBodyWithoutInventedOrdinalOrReferenceAction() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            .init(id: "body", text: try .init(text: "גוף שנשמר"), footnoteAnchor: note)
        ]))
        let row = try XCTUnwrap(value.rows.first)
        XCTAssertEqual(row.issue, .missingAnchor)
        XCTAssertNil(row.number)
        XCTAssertTrue(row.fragments.isEmpty)
        XCTAssertEqual(row.bodyText, "גוף שנשמר")
        XCTAssertEqual(try value.request(anchor: note, destination: .body).bodyBlockID, "body")
        assertFailure(.unresolvedReference) { try value.request(anchor: note, destination: .reference) }
    }

    func testAmbiguousReferenceIsOriginalIssueNotAnOrdinal() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            try reference(note, id: "a"),
            .init(id: "gap", text: try .init(text: "לא קשור")),
            try reference(note, id: "b"),
            .init(id: "body", text: try .init(text: "גוף"), footnoteAnchor: note)
        ]))
        XCTAssertEqual(value.rows.first?.issue, .ambiguousAnchor)
        XCTAssertNil(value.rows.first?.number)
        assertFailure(.unresolvedReference) { try value.request(anchor: note, destination: .reference) }
    }

    func testEmptyBodyRemainsAnOriginalEmptyNoteIssue() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            try reference(note), .init(id: "body", text: try .init(text: " \n"), footnoteAnchor: note)
        ]))
        XCTAssertEqual(value.rows.first?.issue, .emptyNote)
        XCTAssertNil(value.rows.first?.number)
        XCTAssertEqual(value.rows.first?.bodyText, " \n")
        XCTAssertNoThrow(try value.request(anchor: note, destination: .body))
    }

    func testNestedReferenceIsPreservedAsOriginalIssue() throws {
        let first = try anchor(1), nested = try anchor(2)
        let value = try Navigator(snapshot: document([
            try reference(first),
            .init(id: "body", text: try .init(text: "מקור", marks: [.init(anchor: nested, range: NSRange(location: 0, length: 4))]),
                  footnoteAnchor: first),
            .init(id: "nested-body", text: try .init(text: "פנימי"), footnoteAnchor: nested)
        ]))
        let row = try XCTUnwrap(value.row(for: first))
        XCTAssertEqual(row.issue, .nestedFootnote)
        XCTAssertNil(row.number)
        XCTAssertEqual(row.bodyBlocks[0].text.marks.first?.anchor, nested)
    }

    func testStatusFiltersRetainOriginalIssuesAndOrder() throws {
        let resolved = try anchor(1), orphan = try anchor(2)
        let value = try Navigator(snapshot: document(pair(resolved, prefix: "a", body: "תקין")
            + [.init(id: "orphan", text: try .init(text: "שמור"), footnoteAnchor: orphan)]))
        XCTAssertEqual(value.resolvedCount, 1)
        XCTAssertEqual(value.issueCount, 1)
        XCTAssertEqual(value.filteredRows(query: "", status: .resolved).map(\.anchor), [resolved])
        XCTAssertEqual(value.filteredRows(query: "", status: .issues).map(\.anchor), [orphan])
        XCTAssertNil(value.filteredRows(query: "", status: .issues).first?.number)
    }

    func testUnmarkedDescendantCannotBecomeBodyNavigationTarget() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            try reference(note),
            .init(id: "root", text: try .init(text: "שורש"), children: ["child"], footnoteAnchor: note),
            .init(id: "child", text: try .init(text: "צאצא"))
        ]))
        assertFailure(.missingBody) { try value.request(anchor: note, destination: .body, bodyBlockID: "child") }
        XCTAssertEqual(try value.request(anchor: note, destination: .body).bodyBlockID, "root")
    }

    func testEveryExplicitBodyOfSameNoteRemainsIndividuallyAddressable() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document([
            try reference(note),
            .init(id: "one", text: try .init(text: "א"), footnoteAnchor: note),
            .init(id: "two", text: try .init(text: "ב"), footnoteAnchor: note)
        ]))
        XCTAssertEqual(value.rows.first?.bodyTargets, ["one", "two"])
        XCTAssertEqual(try value.request(anchor: note, destination: .body, bodyBlockID: "two").bodyBlockID, "two")
    }

    func testHiddenRowCannotPrepareNavigation() throws {
        let note = try anchor(1)
        let value = try Navigator(snapshot: document(pair(note, prefix: "a", body: "הערה")))
        assertFailure(.hiddenRow) { try value.request(anchor: note, destination: .body, query: "אין התאמה") }
        assertFailure(.hiddenRow) { try value.request(anchor: note, destination: .body, status: .issues) }
    }

    func testFreshEqualOriginalSnapshotAcceptsFullRequest() throws {
        let note = try anchor(1)
        let snapshot = document(try pair(note, prefix: "a", body: "מדויק"))
        let first = try Navigator(snapshot: snapshot), second = try Navigator(snapshot: snapshot)
        XCTAssertNotEqual(first.id, second.id)
        let request = try first.request(anchor: note, destination: .reference)
        XCTAssertEqual(try second.validate(request).anchor, note)
    }

    func testWrongSpaceOrObjectCannotValidateRequest() throws {
        let note = try anchor(1)
        let first = try Navigator(snapshot: document(pair(note, prefix: "a", body: "גוף")))
        let request = try first.request(anchor: note, destination: .body)
        for scope in [("other", "document"), ("space", "other")] {
            let foreign = try anchor(1, space: scope.0, object: scope.1)
            let value = try Navigator(snapshot: document(pair(foreign, prefix: "a", body: "גוף"),
                                                          space: scope.0, object: scope.1))
            assertFailure(.wrongDocument) { try value.validate(request) }
        }
    }

    func testCanonicallyEquivalentSpaceAndObjectStayByteDistinct() throws {
        let composed = "caf\u{00e9}", decomposed = "cafe\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let a = try anchor(1, space: composed, object: composed)
        let b = try anchor(1, space: decomposed, object: decomposed)
        let first = try Navigator(snapshot: document(pair(a, prefix: "a", body: "גוף"), space: composed, object: composed))
        let second = try Navigator(snapshot: document(pair(b, prefix: "a", body: "גוף"), space: decomposed, object: decomposed))
        let request = try first.request(anchor: a, destination: .body)
        assertFailure(.wrongDocument) { try second.validate(request) }
    }

    func testCanonicallyEquivalentBodyIDCannotReuseRequest() throws {
        let note = try anchor(1)
        let first = try Navigator(snapshot: document([try reference(note),
            .init(id: "caf\u{00e9}", text: try .init(text: "גוף"), footnoteAnchor: note)]))
        let second = try Navigator(snapshot: document([try reference(note),
            .init(id: "cafe\u{0301}", text: try .init(text: "גוף"), footnoteAnchor: note)]))
        let request = try first.request(anchor: note, destination: .body)
        assertFailure(.changedSource) { try second.validate(request) }
        assertFailure(.missingBody) { try first.request(anchor: note, destination: .body, bodyBlockID: "cafe\u{0301}") }
    }

    func testCanonicallyEquivalentBodyTextCannotReuseRequest() throws {
        let note = try anchor(1)
        let first = try Navigator(snapshot: document(pair(note, prefix: "a", body: "\u{fb2a}")))
        let second = try Navigator(snapshot: document(pair(note, prefix: "a", body: "\u{05e9}\u{05c1}")))
        let request = try first.request(anchor: note, destination: .body)
        assertFailure(.changedSource) { try second.validate(request) }
    }

    func testCanonicallyEquivalentReferenceTextCannotReuseRequest() throws {
        let note = try anchor(1)
        func value(_ text: String) throws -> Navigator {
            try Navigator(snapshot: document([
                reference(note, text: text),
                .init(id: "body", text: try .init(text: "גוף"), footnoteAnchor: note)
            ]))
        }
        let first = try value("\u{fb2a}"), second = try value("\u{05e9}\u{05c1}")
        let request = try first.request(anchor: note, destination: .reference)
        assertFailure(.changedSource) { try second.validate(request) }
    }

    func testUnrelatedSourceEditAlsoRetiresWholeSnapshotRequest() throws {
        let note = try anchor(1)
        let initial = try pair(note, prefix: "a", body: "גוף")
        let first = try Navigator(snapshot: document(initial + [.init(id: "other", text: try .init(text: "לפני"))]))
        let second = try Navigator(snapshot: document(initial + [.init(id: "other", text: try .init(text: "אחרי"))]))
        let request = try first.request(anchor: note, destination: .body)
        assertFailure(.changedSource) { try second.validate(request) }
    }

    func testBodyFormattingAndChildOrderArePartOfTheRequestWitness() throws {
        let note = try anchor(1)
        func value(children: [String], style: PinkhaAuthoringBlockStyle) throws -> Navigator {
            try Navigator(snapshot: document([
                reference(note),
                .init(id: "body", text: try .init(text: "גוף"), style: style, children: children, footnoteAnchor: note),
                .init(id: "one", text: try .init(text: "א")),
                .init(id: "two", text: try .init(text: "ב"))
            ]))
        }
        let first = try value(children: ["one", "two"], style: .paragraph)
        let request = try first.request(anchor: note, destination: .body)
        assertFailure(.changedSource) { try value(children: ["two", "one"], style: .paragraph).validate(request) }
        assertFailure(.changedSource) { try value(children: ["one", "two"], style: .quote).validate(request) }
    }

    func testRenumberingPreservesOnlyTheSameSelectedAnchor() throws {
        let a = try anchor(1), b = try anchor(2)
        let first = try Navigator(snapshot: document(pair(a, prefix: "a", body: "א") + pair(b, prefix: "b", body: "ב")))
        let moved = try Navigator(snapshot: document(pair(b, prefix: "b", body: "ב") + pair(a, prefix: "a", body: "א")))
        var selection = Navigator.Selection(anchor: a)
        selection.reconcile(in: moved.rows)
        XCTAssertEqual(selection.anchor, a)
        XCTAssertEqual(moved.row(for: a)?.number, 2)
        XCTAssertEqual(selection.position(in: moved.rows), 2)
        let request = try first.request(anchor: a, destination: .body)
        assertFailure(.changedSource) { try moved.validate(request) }
    }

    func testFilteringOrDeletionClearsSelectionWithoutSelectingAnotherNote() throws {
        let a = try anchor(1), b = try anchor(2)
        let first = try Navigator(snapshot: document(pair(a, prefix: "a", body: "א") + pair(b, prefix: "b", body: "ב")))
        var selection = Navigator.Selection(anchor: a)
        selection.reconcile(in: first.filteredRows(query: "ב"))
        XCTAssertNil(selection.anchor)
        XCTAssertTrue(selection.select(a, in: first.rows))
        let deleted = try Navigator(snapshot: document(pair(b, prefix: "b", body: "ב")))
        selection.reconcile(in: deleted.rows)
        XCTAssertNil(selection.anchor)
    }

    func testUndoShapedReturnDoesNotReviveADeletedSelection() throws {
        let note = try anchor(1)
        let snapshot = document(try pair(note, prefix: "a", body: "הערה"))
        let first = try Navigator(snapshot: snapshot)
        var selection = Navigator.Selection(anchor: note)
        selection.reconcile(in: try Navigator(snapshot: document([])).rows)
        XCTAssertNil(selection.anchor)
        let restored = try Navigator(snapshot: snapshot)
        selection.reconcile(in: restored.rows)
        XCTAssertNil(selection.anchor, "Only a new explicit selection revives navigation.")
        XCTAssertTrue(selection.select(note, in: restored.rows))
    }

    func testPreviousNextUseVisibleOrderAndNeverWrap() throws {
        let a = try anchor(1), b = try anchor(2), c = try anchor(3)
        let value = try Navigator(snapshot: document(pair(a, prefix: "a", body: "בחר")
            + pair(b, prefix: "b", body: "אחר") + pair(c, prefix: "c", body: "בחר")))
        let visible = value.filteredRows(query: "בחר")
        var selection = Navigator.Selection()
        XCTAssertTrue(selection.move(.next, in: visible))
        XCTAssertEqual(selection.anchor, a)
        XCTAssertFalse(selection.move(.previous, in: visible))
        XCTAssertTrue(selection.move(.next, in: visible))
        XCTAssertEqual(selection.anchor, c)
        XCTAssertFalse(selection.move(.next, in: visible))
        XCTAssertEqual(selection.position(in: visible), 2)
        XCTAssertTrue(selection.move(.previous, in: visible))
        XCTAssertEqual(selection.anchor, a)
    }

    func testNavigationSnapshotDoesNotWaiveOriginalExportRestrictions() throws {
        let note = try anchor(1)
        let snapshot = document(try pair(note, prefix: "a", body: "גוף"), restrictions: ["unsupported original block"])
        XCTAssertThrowsError(try snapshot.validated())
        XCTAssertEqual(try Navigator(snapshot: snapshot).resolvedCount, 1)
        XCTAssertEqual(snapshot.exportRestrictions, ["unsupported original block"])
    }

    func testOriginalForeignAnchorAndDuplicateBlockRefusalsRemainInForce() throws {
        let foreign = try anchor(1, space: "foreign")
        XCTAssertThrowsError(try Navigator(snapshot: document(pair(foreign, prefix: "a", body: "גוף"))))
        let local = try anchor(1)
        XCTAssertThrowsError(try Navigator(snapshot: document([
            reference(local, id: "same"),
            .init(id: "same", text: try .init(text: "גוף"), footnoteAnchor: local)
        ])))
    }

    func testOriginalBodyCycleAndConflictingOwnerRefusalsRemainInForce() throws {
        let a = try anchor(1), b = try anchor(2)
        XCTAssertThrowsError(try Navigator(snapshot: document([
            reference(a),
            .init(id: "body", text: try .init(text: "גוף"), children: ["body"], footnoteAnchor: a)
        ])))
        XCTAssertThrowsError(try Navigator(snapshot: document([
            reference(a),
            .init(id: "body", text: try .init(text: "גוף"), children: ["child"], footnoteAnchor: a),
            .init(id: "child", text: try .init(text: "אחר"), footnoteAnchor: b)
        ])))
    }

    func testLargeFlatOriginalProjectionRetainsTheFinalNoteWithoutTimingClaim() throws {
        let count = 1_024
        var blocks: [PinkhaAuthoringBlock] = []
        for index in 1...count {
            blocks += try pair(anchor(index), prefix: "note-\(index)", body: "גוף \(index) 📖")
        }
        let value = try Navigator(snapshot: document(blocks))
        XCTAssertEqual(value.rows.count, count)
        XCTAssertEqual(value.resolvedCount, count)
        XCTAssertEqual(value.rows.last?.number, count)
        XCTAssertEqual(value.rows.last?.bodyText, "גוף \(count) 📖")
        XCTAssertEqual(value.bodyBlockIDs.count, count)
        XCTAssertEqual(value.filteredRows(query: "גוף \(count) 📖").map(\.number), [count])
    }

    private func anchor(_ number: Int, space: String = "space", object: String = "document") throws -> PinkhaSemanticTextAnchor {
        let id = UUID(uuid: (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, UInt8(number / 256), UInt8(number % 256)))
        return try .init(spaceID: space, objectID: object, id: id)
    }

    private func reference(_ anchor: PinkhaSemanticTextAnchor, id: String = "reference",
                           text: String = "מקור") throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: text, marks: [
            .init(anchor: anchor, range: NSRange(location: 0, length: text.utf16.count))
        ]))
    }

    private func pair(_ anchor: PinkhaSemanticTextAnchor, prefix: String, body: String) throws -> [PinkhaAuthoringBlock] {
        [try reference(anchor, id: prefix + "-reference"),
         .init(id: prefix + "-body", text: try .init(text: body), footnoteAnchor: anchor)]
    }

    private func document(_ blocks: [PinkhaAuthoringBlock], space: String = "space", object: String = "document",
                          restrictions: [String] = []) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: space, objectID: object, title: "מסמך", localeIdentifier: "he",
              blocks: blocks, exportRestrictions: restrictions)
    }

    private func assertFailure<T>(_ expected: Navigator.Failure,
                                  file: StaticString = #filePath, line: UInt = #line,
                                  _ action: () throws -> T) {
        XCTAssertThrowsError(try action(), file: file, line: line) {
            XCTAssertEqual($0 as? Navigator.Failure, expected, file: file, line: line)
        }
    }
}
