import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaQuestionKindFilterTests: XCTestCase {
    func testEveryStoredKindHasItsOwnCurrentSpaceRowsInOriginalOrder() throws {
        let closedProof = try question("ראיה שנבדקה", kind: .proofToCheck, state: .resolved)
        let needsStudy = try question("צריך לעיין", kind: .needsStudy)
        let openProof = try question("ראיה פתוחה", kind: .proofToCheck)
        let unfinished = try question("תירוץ לא גמור", kind: .unfinishedAnswer)
        let closedQuestion = try question("קושיה שנפתרה", kind: .question, state: .resolved)
        let foreignProof = try question("ראיה במרחב אחר", kind: .proofToCheck, space: "other")
        let questions = [closedProof, needsStudy, openProof, unfinished, closedQuestion, foreignProof]
        let before = try encoded(questions)

        XCTAssertEqual(board(questions, kind: .proofToCheck).questions, [closedProof, openProof])
        XCTAssertEqual(board(questions, kind: .needsStudy).questions, [needsStudy])
        XCTAssertEqual(board(questions, kind: .unfinishedAnswer).questions, [unfinished])
        XCTAssertEqual(board(questions, kind: .question).questions, [closedQuestion])
        XCTAssertEqual(try encoded(questions), before)
    }

    func testKindFilterCombinesWithExistingOpenAllControlAndResolutionSearch() throws {
        let closedProof = try question("ראיה שנבדקה", kind: .proofToCheck, state: .resolved,
                                       resolution: "הסבר נבדק במקור")
        let unfinished = try question("הסבר חלקי", kind: .unfinishedAnswer)
        let openProof = try question("בדיקת הסבר", kind: .proofToCheck)
        let foreignProof = try question("הסבר במרחב אחר", kind: .proofToCheck, space: "other")
        let questions = [closedProof, unfinished, openProof, foreignProof]

        XCTAssertEqual(board(questions, kind: .proofToCheck, includesResolved: false, query: "הסבר").questions,
                       [openProof])
        XCTAssertEqual(board(questions, kind: .proofToCheck, includesResolved: true, query: "הסבר").questions,
                       [closedProof, openProof])
        XCTAssertEqual(board(questions, kind: .unfinishedAnswer, query: "הסבר").questions, [unfinished])
        XCTAssertTrue(board(questions, kind: .proofToCheck, query: "לא נמצא").questions.isEmpty)
        XCTAssertEqual(board(questions, kind: .proofToCheck, query: "נבדק במקור").questions.first?.resolution,
                       "הסבר נבדק במקור")
    }

    func testOptionalKindKeepsOriginalDefaultsAndDoesNotFilterOtherBoardCards() throws {
        let closed = try question("קושיה סגורה", kind: .question, state: .resolved)
        let open = try question("צריך לעיין", kind: .needsStudy)
        let questions = [closed, open]
        let association = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1", labelHe: "בראשית א׳:א׳",
            labelEn: "Genesis 1:1")
        let source = try PinkhaCollectedSource(association: association, group: "topic")
        let document = TorahRelatedDocument(id: "linked", spaceID: "space", objectID: "linked-object",
            title: "Linked document", sourceReference: "Genesis 1:1", blockID: "linked-block", canUnlink: false)
        let snapshot = TorahRelatedDocumentsSnapshot(documents: [document], coverage: .indexedDocumentsOnly,
                                                     limitations: [.indexFreshnessUnverified])
        let filtered = PinkhaResearchBoardProjection(spaceID: "space", sources: [source], questions: questions,
            related: snapshot, group: "topic", includesResolved: false, questionKind: .proofToCheck)

        XCTAssertTrue(filtered.questions.isEmpty)
        XCTAssertEqual(filtered.sources, [source])
        XCTAssertEqual(filtered.topicSources, [source])
        XCTAssertEqual(filtered.documents, [document])
        XCTAssertEqual(filtered.coverage, .indexedDocumentsOnly)
        XCTAssertEqual(filtered.limitations, [.indexFreshnessUnverified])

        // The original initializer and the explicit nil-filter entry point keep
        // their prior default visibility, including resolved rows.
        let original = PinkhaResearchBoardProjection(spaceID: "space", sources: [], questions: questions, related: nil)
        XCTAssertEqual(original.questions, [closed, open])
        XCTAssertEqual(board(questions, kind: nil).questions, [closed, open])
        XCTAssertEqual(board(questions, kind: nil, includesResolved: false).questions, [open])
        XCTAssertEqual(original.questions.map(\.id), [closed.id, open.id])
    }

    private func board(_ questions: [PinkhaOpenQuestion], kind: PinkhaQuestionKind?,
                       includesResolved: Bool = true, query: String = "") -> PinkhaResearchBoardProjection {
        .init(spaceID: "space", sources: [], questions: questions, related: nil,
              query: query, includesResolved: includesResolved, questionKind: kind)
    }

    private func question(_ text: String, kind: PinkhaQuestionKind, state: PinkhaQuestionState = .open,
                          space: String = "space", resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: "document", blockID: "original-block",
                  text: text, kind: kind, state: state, resolution: resolution,
                  createdAt: Date(timeIntervalSince1970: 1_700_000_000))
    }

    private func encoded(_ questions: [PinkhaOpenQuestion]) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        return try encoder.encode(questions)
    }
}
