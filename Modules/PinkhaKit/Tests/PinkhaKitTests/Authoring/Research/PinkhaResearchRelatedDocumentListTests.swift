import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchRelatedDocumentListTests: XCTestCase {
    func testRecentOrderUsesActualDatesAndKeepsUnknownDatesLast() {
        let input = [
            row("b", title: "Same", updatedAt: date(20)),
            row("unknownB", title: "Note 10"),
            row("old", title: "Note 2", updatedAt: date(10)),
            row("a", title: "Same", updatedAt: date(20)),
            row("new", title: "Note 10", updatedAt: date(30)),
            row("unknownA", title: "Note 2")
        ]
        let result = PinkhaResearchRelatedDocumentList(documents: input, ordering: .recentlyUpdated)
        XCTAssertEqual(result.documents.map(\.id), ["new", "a", "b", "old", "unknownA", "unknownB"])
        XCTAssertNil(result.documents.last?.updatedAt)
        XCTAssertEqual(result.documents.first?.updatedAt, date(30))
        XCTAssertEqual(input.map(\.id), ["b", "unknownB", "old", "a", "new", "unknownA"])
    }

    func testKindFiltersUseOriginalKindWithoutGuessingFromTypeOrTitle() {
        let document = TorahRelatedDocument(id: "document", spaceID: "s", objectID: "o1",
            title: "Note", sourceReference: "Genesis 1:1", kind: .document, typeID: "opaque-note-like-type")
        let note = TorahRelatedDocument(id: "note", spaceID: "s", objectID: "o2",
            title: "Research document", sourceReference: "Genesis 1:1", kind: .note, typeID: "opaque-page-like-type")
        let input = [note, document]
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input, kind: .documents).documents, [document])
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input, kind: .notes).documents, [note])
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input).documents.count, 2)
    }

    func testTargetFiltersKeepActualDocumentAndPassageTargetsDistinct() {
        let document = row("whole", title: "A", snippet: "A real snippet is not a block target")
        let passage = row("passage", title: "B", blockID: "native-block")
        let unspecified = row("unspecified", title: "C", blockID: "")
        let input = [passage, document, unspecified]
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input, target: .documents).documents, [document])
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input, target: .passages).documents, [passage])
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input).documents.map(\.id),
                       ["whole", "passage", "unspecified"])
        XCTAssertEqual(PinkhaResearchRelatedDocumentList(documents: input, target: .passages).documents[0].blockID,
                       "native-block")
    }

    func testNewFiltersComposeWithOriginalBoardSearchAndSpaceCoverage() {
        let note = row("note", title: "עִיּוּן 2", kind: .note, blockID: "block", updatedAt: date(10))
        let document = row("document", title: "עיון 10", updatedAt: date(20))
        let different = row("different", title: "Different", kind: .note, blockID: "other", updatedAt: date(40))
        let foreign = row("foreign", title: "עיון 1", spaceID: "foreign", kind: .note,
                          blockID: "foreign-block", updatedAt: date(99))
        let limitations: [TorahRelatedDocumentsLimitation] = [.sourceQuotesNotIndexed, .resultLimitReached, .indexFreshnessUnverified]
        let snapshot = TorahRelatedDocumentsSnapshot(documents: [foreign, different, document, note],
            coverage: .indexedTargetsOnly, limitations: limitations)
        let board = PinkhaResearchBoardProjection(spaceID: "s", sources: [], questions: [],
                                                  related: snapshot, query: "עיון")
        let list = PinkhaResearchRelatedDocumentList(documents: board.documents, kind: .notes,
                                                     target: .passages, ordering: .recentlyUpdated)
        XCTAssertEqual(list.documents, [note])
        XCTAssertEqual(board.coverage, .indexedTargetsOnly)
        XCTAssertEqual(board.limitations, limitations)
        XCTAssertEqual(snapshot.documents, [foreign, different, document, note])
        XCTAssertEqual(Set(board.documents.map(\.id)), ["note", "document"])
    }

    func testFilteringRetainsEveryOriginalNavigationAndDisplayField() {
        let first = TorahRelatedDocument(id: "target-1", spaceID: "s", objectID: "same-object",
            title: "עיון", snippet: "ש\u{05c1}\u{05b8} e\u{0301}", sourceReference: "Genesis 1:1",
            kind: .note, blockID: "first-native-block", typeID: "opaque-type",
            iconEmoji: "📖", iconName: "native-icon", iconImageID: "native-image",
            updatedAt: date(7), canUnlink: false)
        let second = TorahRelatedDocument(id: "target-2", spaceID: "s", objectID: "same-object",
            title: "עיון", snippet: "Second original context", sourceReference: "Genesis 1:1",
            kind: .note, blockID: "second-native-block", typeID: "opaque-type",
            updatedAt: date(9), canUnlink: true)
        let list = PinkhaResearchRelatedDocumentList(documents: [first, second], kind: .notes,
                                                     target: .passages, ordering: .recentlyUpdated)
        XCTAssertEqual(list.documents, [second, first])
        XCTAssertEqual(list.documents.map(\.objectID), ["same-object", "same-object"])
        XCTAssertEqual(list.documents.map(\.blockID), ["second-native-block", "first-native-block"])
        XCTAssertEqual(Data(list.documents[1].snippet!.utf8), Data(first.snippet!.utf8))
        XCTAssertEqual(list.documents[1].typeID, first.typeID)
        XCTAssertEqual(list.documents[1].iconEmoji, first.iconEmoji)
        XCTAssertEqual(list.documents[1].iconName, first.iconName)
        XCTAssertEqual(list.documents[1].iconImageID, first.iconImageID)
        XCTAssertFalse(list.documents[1].canUnlink)
    }

    func testDefaultOrderMatchesOriginalBoardAndMissingRowsStayEmpty() {
        let input = [row("c", title: "Note 10"), row("b", title: "Note 2"), row("a", title: "Note 2")]
        let snapshot = TorahRelatedDocumentsSnapshot(documents: input, coverage: .currentDocumentOnly,
                                                     limitations: [.blockAssociationsNotIndexed])
        let board = PinkhaResearchBoardProjection(spaceID: "s", sources: [], questions: [], related: snapshot)
        let result = PinkhaResearchRelatedDocumentList(documents: board.documents)
        XCTAssertEqual(result.documents.map(\.id), ["a", "b", "c"])
        XCTAssertEqual(result.documents, board.documents)
        XCTAssertEqual(board.coverage, .currentDocumentOnly)
        let unavailable = PinkhaResearchBoardProjection(spaceID: "s", sources: [], questions: [], related: nil)
        let empty = PinkhaResearchRelatedDocumentList(documents: unavailable.documents, kind: .notes,
                                                      target: .passages, ordering: .recentlyUpdated)
        XCTAssertTrue(empty.documents.isEmpty)
        XCTAssertNil(unavailable.coverage)
    }

    private func row(_ id: String, title: String, spaceID: String = "s", kind: TorahRelatedDocumentKind = .document,
                     blockID: String? = nil, snippet: String? = nil, updatedAt: Date? = nil) -> TorahRelatedDocument {
        .init(id: id, spaceID: spaceID, objectID: "object-" + id, title: title, snippet: snippet,
              sourceReference: "Genesis 1:1", kind: kind, blockID: blockID, updatedAt: updatedAt)
    }

    private func date(_ offset: TimeInterval) -> Date { Date(timeIntervalSince1970: 1_800_000_000 + offset) }
}
