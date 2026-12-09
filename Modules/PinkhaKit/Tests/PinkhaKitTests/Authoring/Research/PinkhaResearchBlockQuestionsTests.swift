import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Exercises the production projection with the original DTO and full payload
/// witness. Native storage/CAS/device acceptance remains the original App gate.
final class PinkhaResearchBlockQuestionsTests: XCTestCase {
    private let snapshot = UUID(uuidString: "B547DC6B-7A28-4B04-9802-4A076F786439")!
    private let date = Date(timeIntervalSince1970: 1_700_000_000)

    private func scope(space: String = "space", object: String = "document",
                       block: String = "selected") throws -> PinkhaResearchBlockQuestions.Scope {
        try .init(spaceID: space, objectID: object, blockID: block)
    }

    private func question(id: UUID = UUID(), space: String = "space", object: String = "document",
                          block: String = "selected", text: String = "צריך עיון בדברי המקור",
                          kind: PinkhaQuestionKind = .needsStudy, state: PinkhaQuestionState = .open,
                          resolution: String = "", anchor: PinkhaSemanticTextAnchor? = nil,
                          createdAt: Date? = nil, updatedAt: Date? = nil) throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: space, objectID: object, blockID: block, anchor: anchor,
            text: text, kind: kind, state: state, resolution: resolution,
            createdAt: createdAt ?? date, updatedAt: updatedAt ?? date)
    }

    private func projection(_ questions: [PinkhaOpenQuestion], scope: PinkhaResearchBlockQuestions.Scope? = nil,
                            snapshotID: UUID? = nil) throws -> PinkhaResearchBlockQuestions {
        try .init(scope: scope ?? self.scope(), questions: questions, snapshotID: snapshotID ?? snapshot)
    }

    func testEmptyAndRootScopesCannotBeSelectedAsAChildBlock() throws {
        for value in [("", "document", "selected"), ("space", "", "selected"),
                      ("space", "document", ""), ("space", "document", "document")] {
            XCTAssertThrowsError(try scope(space: value.0, object: value.1, block: value.2))
        }
        _ = try scope(block: "document-child")
    }

    func testScopeEqualityAndHashingRetainExactUTF8ForEachIdentity() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed, "Swift display equality is insufficient for original identity.")
        let exact = try scope(space: composed, object: composed, block: "block-" + composed)
        let variants = [
            try scope(space: decomposed, object: composed, block: "block-" + composed),
            try scope(space: composed, object: decomposed, block: "block-" + composed),
            try scope(space: composed, object: composed, block: "block-" + decomposed)
        ]
        for value in variants { XCTAssertNotEqual(exact, value) }
        XCTAssertEqual(Set([exact] + variants).count, 4)
        XCTAssertEqual(exact, try scope(space: composed, object: composed, block: "block-" + composed))
    }

    func testProjectionPreservesOriginalReadOrderAndOnlyTheExactSelectedBlock() throws {
        let resolved = try question(text: "תירוץ שכבר נשמר", state: .resolved, resolution: "ראיה מקורית")
        let open = try question(text: "קושיה פתוחה", kind: .question)
        let other = try question(block: "another-block", text: "שייכת לבלוק אחר")
        let proof = try question(text: "בדיקת הראיה", kind: .proofToCheck)
        let original = [resolved, other, open, proof]
        let value = try projection(original)
        XCTAssertEqual(value.rows.map(\.question), [resolved, open, proof])
        XCTAssertEqual(value.rows.map(\.id), [resolved.id, open.id, proof.id])
        XCTAssertEqual(value.openCount, 2)
        XCTAssertEqual(value.resolvedCount, 1)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertEqual(original, [resolved, other, open, proof], "A view must not reorder or mutate its input.")
    }

    func testAnEmptyOriginalReadIsAnAcceptedEmptyProjection() throws {
        let value = try projection([])
        XCTAssertTrue(value.rows.isEmpty)
        XCTAssertEqual(value.openCount, 0)
        XCTAssertEqual(value.resolvedCount, 0)
        XCTAssertEqual(value.scope, try scope())
    }

    func testQuestionsOnOtherNativeBlocksDoNotBecomeSelectedRows() throws {
        let value = try projection([question(block: "other"), question(block: "third")])
        XCTAssertTrue(value.rows.isEmpty)
        XCTAssertEqual(value.openCount + value.resolvedCount, 0)
    }

    func testCanonicalEquivalentBlockIDsAreNotCombined() throws {
        let exact = try question(block: "\u{00e9}")
        let alias = try question(block: "e\u{0301}")
        let value = try projection([alias, exact], scope: scope(block: "\u{00e9}"))
        XCTAssertEqual(value.rows.map(\.id), [exact.id])
        XCTAssertFalse(value.scope.contains(alias))
        XCTAssertThrowsError(try value.selection(for: alias.id))
    }

    func testForeignSpaceReadFailsInsteadOfPublishingPartialCounts() throws {
        let original = try question()
        XCTAssertThrowsError(try projection([original, question(space: "foreign")]))
        let exact = try question(space: "\u{00e9}")
        let alias = try question(space: "e\u{0301}")
        XCTAssertThrowsError(try projection([exact, alias], scope: scope(space: "\u{00e9}")))
    }

    func testForeignDocumentReadFailsEvenForTheSameBlockID() throws {
        let original = try question()
        XCTAssertThrowsError(try projection([original, question(object: "other-document")]))
        let exact = try question(object: "\u{00e9}")
        let alias = try question(object: "e\u{0301}")
        XCTAssertThrowsError(try projection([exact, alias], scope: scope(object: "\u{00e9}")))
    }

    func testDuplicateOriginalQuestionIdentityFailsEvenWhenPayloadsMatch() throws {
        let q = try question()
        XCTAssertThrowsError(try projection([q, q]))
    }

    func testDuplicateIdentityOnDifferentBlocksCannotSelectTheFirstOccurrence() throws {
        let q = try question()
        let other = try question(id: q.id, block: "other", text: "different payload")
        XCTAssertThrowsError(try projection([q, other]))
        XCTAssertThrowsError(try projection([other, q]))
    }

    func testAllOriginalKindsStatesAnchorResolutionAndTimesSurviveProjection() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        var original: [PinkhaOpenQuestion] = []
        for kind in PinkhaQuestionKind.allCases {
            for state in PinkhaQuestionState.allCases {
                original.append(try question(kind: kind, state: state, resolution: "תירוץ \u{00e9}",
                    anchor: anchor, updatedAt: date.addingTimeInterval(17)))
            }
        }
        let value = try projection(original)
        XCTAssertEqual(value.rows.map(\.question), original)
        XCTAssertEqual(value.openCount, PinkhaQuestionKind.allCases.count)
        XCTAssertEqual(value.resolvedCount, PinkhaQuestionKind.allCases.count)
        for row in value.rows {
            let nativeWitness = try PinkhaResearchQuestionSources.Input(
                question: row.question, questionSnapshotID: snapshot)
            XCTAssertEqual(row.input, nativeWitness)
            XCTAssertEqual(row.question.anchor, anchor)
            XCTAssertEqual(row.question.updatedAt, date.addingTimeInterval(17))
        }
    }

    func testSelectionUsesTheExistingOriginalFullPayloadWitness() throws {
        let q = try question(resolution: "מקור ותירוץ")
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        XCTAssertEqual(selected, try PinkhaResearchQuestionSources.Input(question: q, questionSnapshotID: snapshot))
        XCTAssertEqual(try value.validatedQuestion(for: selected, in: [q]), q)
        XCTAssertThrowsError(try value.selection(for: UUID()))
    }

    func testSelectionFromAnotherAcceptedSnapshotDoesNotBorrowThisGeneration() throws {
        let q = try question()
        let first = try projection([q])
        let second = try projection([q], snapshotID: UUID())
        XCTAssertThrowsError(try second.validatedQuestion(for: first.selection(for: q.id), in: [q]))
    }

    func testFreshIdenticalRepositoryReadCanValidateTheReviewedValueWithoutInventingARevision() throws {
        let q = try question()
        let other = try question(block: "other")
        let value = try projection([q, other])
        let selected = try value.selection(for: q.id)
        var updatedOther = other
        updatedOther.text = "Another block changed"
        updatedOther.updatedAt = date.addingTimeInterval(1)
        XCTAssertEqual(try value.validatedQuestion(for: selected, in: [updatedOther, q]), q)
        let reread = try projection([updatedOther, q], snapshotID: UUID())
        XCTAssertEqual(reread.rows.map(\.question), [q])
        XCTAssertNotEqual(reread.snapshotID, value.snapshotID)
    }

    func testEveryChangedPayloadFieldRejectsTheOldReviewedValue() throws {
        let q = try question()
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        var candidates: [PinkhaOpenQuestion] = []
        var changed = q; changed.text = "נוסח אחר"; candidates.append(changed)
        changed = q; changed.kind = .proofToCheck; candidates.append(changed)
        changed = q; changed.state = .resolved; candidates.append(changed)
        changed = q; changed.resolution = "תירוץ חדש"; candidates.append(changed)
        changed = q; changed.updatedAt = date.addingTimeInterval(1); candidates.append(changed)
        candidates.append(try question(id: q.id, createdAt: date.addingTimeInterval(-1)))
        candidates.append(try question(id: q.id, anchor: PinkhaSemanticTextAnchor(
            spaceID: "space", objectID: "document")))
        for current in candidates {
            XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [current]))
        }
    }

    func testCanonicalEquivalentTextAndResolutionCannotPassTheFullWitness() throws {
        let q = try question(text: "\u{00e9}", resolution: "\u{00e9}")
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        var textChanged = q; textChanged.text = "e\u{0301}"
        var resolutionChanged = q; resolutionChanged.resolution = "e\u{0301}"
        XCTAssertEqual(q, textChanged, "The original DTO's Swift equality can normalize text.")
        XCTAssertEqual(q, resolutionChanged)
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [textChanged]))
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [resolutionChanged]))
    }

    func testDeletedQuestionDoesNotSelectAnotherQuestionOrRestoreAnOrphan() throws {
        let q = try question()
        let replacement = try question()
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: []))
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [replacement]))
    }

    func testOriginalStructuralRebindingRejectsTheOldBlockAndAppearsUnderTheNewBlock() throws {
        let q = try question()
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        var rebound = q
        rebound.blockID = "native-split-destination"
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [rebound]))
        XCTAssertTrue(try projection([rebound]).rows.isEmpty)
        let moved = try projection([rebound], scope: scope(block: rebound.blockID), snapshotID: UUID())
        XCTAssertEqual(moved.rows.map(\.question), [rebound])
        XCTAssertEqual(try moved.validatedQuestion(for: moved.selection(for: q.id), in: [rebound]), rebound)
    }

    func testFreshForeignOrDuplicateReadCannotValidateAnOtherwiseUnchangedQuestion() throws {
        let q = try question()
        let value = try projection([q])
        let selected = try value.selection(for: q.id)
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [q, q]))
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [q, question(object: "foreign")]))
        var malformed = try question(block: "other")
        malformed.blockID = ""
        XCTAssertThrowsError(try value.validatedQuestion(for: selected, in: [q, malformed]))
    }

    func testLongOriginalQuestionReadKeepsExactOrderAndIndependentBlockCounts() throws {
        var original: [PinkhaOpenQuestion] = []
        for index in 0..<512 {
            original.append(try question(block: index.isMultiple(of: 3) ? "selected" : "other",
                text: "שאלה \(index)", kind: PinkhaQuestionKind.allCases[index % PinkhaQuestionKind.allCases.count],
                state: index.isMultiple(of: 2) ? .open : .resolved))
        }
        let expected = original.filter { $0.blockID == "selected" }
        let value = try projection(original)
        XCTAssertEqual(value.rows.map(\.question), expected)
        XCTAssertEqual(value.openCount, expected.filter { $0.state == .open }.count)
        XCTAssertEqual(value.resolvedCount, expected.filter { $0.state == .resolved }.count)
        for q in [try XCTUnwrap(expected.first), try XCTUnwrap(expected.last)] {
            XCTAssertEqual(try value.validatedQuestion(for: value.selection(for: q.id), in: original), q)
        }
    }
}
