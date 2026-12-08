import Foundation
import Dispatch
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// The same complete fixture is used with the original and candidate sources.
/// Its oracle is the public single-source contract plus explicit expected results;
/// it never calls the candidate's internal preparation or cache.
final class PinkhaResearchTopicQuestionsBatchingTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicQuestions
    private typealias Single = PinkhaResearchSourceQuestions
    private let date = Date(timeIntervalSince1970: 123)
    private let group = "סוגיה"

    private func item(id: String = UUID().uuidString, provider: String = "sefaria",
                      reference: String = "Genesis 1:1") -> TorahAssociationItem {
        var value = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: reference, canonicalKey: reference, labelHe: "מקור מקורי",
            labelEn: "Original source", createdAt: date)
        value.id = id
        return value
    }

    private func source(_ reference: String = "Genesis 1:1", id: UUID = UUID(),
                        group: String = "סוגיה", provider: String = "sefaria",
                        edition: String? = nil) throws -> PinkhaCollectedSource {
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "original-installation",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        return try .init(id: id, association: item(provider: provider, reference: reference),
                         group: group, collectedAt: date, sourceContext: context)
    }

    private func replacing(_ source: PinkhaCollectedSource, item: TorahAssociationItem? = nil,
                           collectedAt: Date? = nil, context: TorahSourceReference? = nil) throws -> PinkhaCollectedSource {
        try .init(id: source.id, association: item ?? source.association, excerpt: source.excerpt,
            permitsExcerptRetention: source.excerpt != nil, group: source.group,
            collectedAt: collectedAt ?? source.collectedAt, sourceContext: context ?? source.sourceContext)
    }

    private func question(id: UUID = UUID(), space: String = "space", object: String = "document",
                          block: String = "block", anchor: PinkhaSemanticTextAnchor? = nil,
                          state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: space, objectID: object, blockID: block, anchor: anchor,
            text: "מַדּוּעַ כך? \u{00e9} e\u{0301}", kind: .question, state: state,
            resolution: "תירוץ מקורי", createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item,
              unknownFields: ["future-record": .string("retained")])
    }

    private func input(_ sources: [PinkhaCollectedSource], _ questions: [PinkhaOpenQuestion],
                       space: String = "space", object: String = "document",
                       sourceID: UUID = UUID(), questionID: UUID = UUID()) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: group,
            spaceID: space, objectID: object, sourceSnapshotID: sourceID, questionSnapshotID: questionID)
    }

    /// Compare every capture and question through the genuine public single-source
    /// resolver. Explicit assertions in the cases below also pin independent outcomes.
    private func assertSingleSourceParity(_ review: Review, records: [TorahStoredAssociationRecord],
                                          file: StaticString = #filePath, line: UInt = #line) throws {
        let accepted = review.input
        let singles = try accepted.sources.map {
            Single(input: try accepted.sourceInput(for: $0.id), records: records)
        }
        XCTAssertEqual(review.coverage.map(\.sourceID), accepted.sources.map(\.id), file: file, line: line)
        XCTAssertEqual(review.coverage.map(\.sourceOrdinal), Array(accepted.sources.indices), file: file, line: line)
        for (ordinal, single) in singles.enumerated() {
            XCTAssertEqual(review.coverage[ordinal].questionCount, single.rows.count, file: file, line: line)
            XCTAssertEqual(review.coverage[ordinal].unavailableRecordCount,
                           single.unavailableRecordCount, file: file, line: line)
        }
        let included = accepted.questions.filter { question in
            singles.contains { $0.rows.contains { $0.id == question.id } }
        }
        XCTAssertEqual(review.rows.map(\.question), included, file: file, line: line)
        for row in review.rows {
            let ordinals = singles.indices.filter { index in singles[index].rows.contains { $0.id == row.id } }
            XCTAssertEqual(row.matches.map(\.sourceOrdinal), ordinals, file: file, line: line)
            XCTAssertEqual(row.matches.map(\.sourceID), ordinals.map { accepted.sources[$0].id }, file: file, line: line)
            for match in row.matches {
                let original = try XCTUnwrap(singles[match.sourceOrdinal].rows.first { $0.id == row.id },
                                            file: file, line: line)
                XCTAssertEqual(match.scopes, original.scopes, file: file, line: line)
            }
            XCTAssertEqual(try review.question(for: row), row.question, file: file, line: line)
        }
    }

    func testInterleavedRepeatedReferencesKeepEveryCaptureEditionOrdinalAndScope() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let firstQuestion = try question(block: "marked", anchor: anchor)
        let secondQuestion = try question(block: "other", state: .resolved)
        let sources = [
            try source(edition: "first-edition"),
            try source("Genesis 1:2", edition: "other-edition"),
            try source(edition: "second-edition"),
            try source("Genesis 1:3"),
            try source(edition: "third-edition")
        ]
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item(id: "semantic"), location: location)
        let records = [
            record(item(id: "document")),
            record(item(id: "block"), block: "marked"),
            record(semantic),
            record(item(id: "other-reference", reference: "Genesis 1:2"), block: "other")
        ]
        let accepted = try input(sources, [secondQuestion, firstQuestion])
        let review = try Review(input: accepted, records: records)
        XCTAssertEqual(review.rows.map(\.question), [secondQuestion, firstQuestion])
        XCTAssertEqual(review.rows[0].matches.map(\.sourceOrdinal), [0, 1, 2, 4])
        XCTAssertEqual(review.rows[0].matches.map(\.scopes), [[.document], [.block], [.document], [.document]])
        XCTAssertEqual(review.rows[1].matches.map(\.sourceOrdinal), [0, 2, 4])
        XCTAssertEqual(review.rows[1].matches.map(\.scopes),
                       [[.document, .block, .excerpt], [.document, .block, .excerpt], [.document, .block, .excerpt]])
        XCTAssertEqual(review.coverage.map(\.questionCount), [2, 1, 2, 0, 2])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [0, 0, 0, 0, 0])
        XCTAssertEqual(accepted.sources.map(\.id), sources.map(\.id))
        XCTAssertEqual(accepted.sources.map { $0.sourceContext?.editionID },
                       ["first-edition", "other-edition", "second-edition", nil, "third-edition"])
        try assertSingleSourceParity(review, records: records)
    }

    func testCanonicallyEquivalentUTF8KeysRemainDistinctAcrossInterleavedCaptures() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Data(composed.utf8), Data(decomposed.utf8))
        let sources = [
            try source(composed, provider: composed),
            try source(composed, provider: decomposed),
            try source(decomposed, provider: composed),
            try source(composed, provider: composed)
        ]
        let q = try question(block: composed)
        let outside = try question(block: "outside")
        let records = [
            record(item(id: composed, provider: composed, reference: composed), block: composed),
            record(item(id: decomposed, provider: composed, reference: composed), block: composed),
            record(item(id: "other-provider", provider: decomposed, reference: composed)),
            record(item(id: "other-reference", provider: composed, reference: decomposed), block: "outside"),
            record(item(id: "wrong-block-bytes", provider: composed, reference: composed), block: decomposed)
        ]
        let review = try Review(input: input(sources, [outside, q]), records: records)
        XCTAssertEqual(review.rows.map(\.question), [outside, q])
        XCTAssertEqual(review.rows[0].matches.map(\.sourceOrdinal), [1, 2])
        XCTAssertEqual(review.rows[0].matches.map(\.scopes), [[.document], [.block]])
        XCTAssertEqual(review.rows[1].matches.map(\.sourceOrdinal), [0, 1, 3])
        XCTAssertEqual(review.rows[1].matches.map(\.scopes), [[.block], [.document], [.block]])
        XCTAssertEqual(review.coverage.map(\.questionCount), [1, 2, 1, 1])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [0, 0, 0, 0])
        try assertSingleSourceParity(review, records: records)
    }

    func testAllKindsAndReferencesStillParticipateInStorageCollisionRefusal() throws {
        let sources = [try source(), try source("Genesis 1:2"), try source(edition: "second")]
        let q = try question()
        let kindCollision = item(id: "cross-kind")
        var topic = kindCollision
        topic.kind = .topic
        let records = [
            record(kindCollision), record(topic),
            record(item(id: "cross-reference")),
            record(item(id: "cross-reference", reference: "Genesis 1:2")),
            record(item(id: "same-at-another-target"), block: q.blockID),
            record(item(id: "same-at-another-target", reference: "Genesis 1:2"))
        ]
        let review = try Review(input: input(sources, [q]), records: records)
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [2, 1, 2])
        XCTAssertEqual(review.coverage.map(\.questionCount), [1, 1, 1])
        XCTAssertEqual(review.rows[0].matches.map(\.scopes), [[.block], [.document], [.block]])
        let collisionsOnly = Array(records.prefix(4))
        let refused = try Review(input: review.input, records: collisionsOnly)
        XCTAssertTrue(refused.rows.isEmpty)
        XCTAssertEqual(refused.coverage.map(\.unavailableRecordCount), [2, 1, 2])
        try assertSingleSourceParity(review, records: records)
        try assertSingleSourceParity(refused, records: collisionsOnly)
    }

    func testMalformedFutureAndUnknownPayloadsKeepPerCapturePartialResults() throws {
        let sources = [try source(), try source("Genesis 1:2"), try source(edition: "second")]
        let q = try question()
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        var future = item(id: "future")
        future.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{\"version\":99,\"marker\":\"future\"}"]
        let context = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "first", profileID: "profile", generationID: "generation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: context)
        var invalidNote = identity.originalSource.item
        invalidNote.id = "invalid-note"
        invalidNote.customMetadata = [TorahNoteSourceIdentity.metadataKey: "{broken"]
        let unrelatedAnchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let unrelatedSemantic = try TorahSemanticAnchorAssociation(anchor: unrelatedAnchor)
            .attaching(to: item(id: "unrelated-semantic"), location: location)
        let healthy = item(id: "healthy")
        let records = [
            record(healthy), record(malformed), record(future), record(invalidNote),
            record(unrelatedSemantic),
            record(item(id: "outside-block"), block: "not-a-question"),
            record(item(id: "different-source", reference: "Genesis 1:2"), block: q.blockID)
        ]
        let accepted = try input(sources, [q])
        let review = try Review(input: accepted, records: records)
        XCTAssertEqual(review.rows[0].matches.map(\.sourceOrdinal), [0, 1, 2])
        XCTAssertEqual(review.rows[0].matches.map(\.scopes), [[.document], [.block], [.document]])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [3, 0, 3])
        try assertSingleSourceParity(review, records: records)
        let codec = TorahAssociationPayloadCodec()
        let original = TorahCanonicalAssociationsPayload(records: records,
            unknownFields: ["future-envelope": .object(["retained": .bool(true)])])
        let bytes = try codec.encodeCanonicalDocument(original)
        let reopened = try codec.decodeCanonicalDocument(bytes, legacyLocation: location)
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), bytes)
        let reopenedReview = try Review(input: accepted, records: reopened.records)
        XCTAssertEqual(reopenedReview.coverage.map(\.unavailableRecordCount), [3, 0, 3])
        XCTAssertEqual(try reopenedReview.question(for: review.rows[0]), q)
    }

    func testNonFirstRepeatedCaptureFullWitnessStillRetiresActions() throws {
        let first = try source(edition: "first")
        let second = try source(edition: "second")
        let q = try question()
        let sourceGeneration = UUID(), questionGeneration = UUID()
        let accepted = try input([first, second], [q], sourceID: sourceGeneration, questionID: questionGeneration)
        let records = [record(item(id: "original-link"))]
        let review = try Review(input: accepted, records: records)
        let row = try XCTUnwrap(review.rows.first)
        var changedItem = second.association
        changedItem.unknownFields = ["labelHe": .string("shadow"), "future": .array([.bool(true)])]
        let changedContext = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "other-edition", profileID: "original-profile",
            generationID: "original-installation", canonicalRef: "Genesis 1:1",
            sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let alternatives = [
            try replacing(second, item: changedItem),
            try replacing(second, context: changedContext),
            try replacing(second, collectedAt: date.addingTimeInterval(1))
        ]
        for changed in alternatives {
            XCTAssertThrowsError(try accepted.validate(sources: [first, changed], questions: [q],
                spaceID: "space", objectID: "document", group: group))
            let fresh = try Review(input: input([first, changed], [q],
                sourceID: sourceGeneration, questionID: questionGeneration), records: records)
            XCTAssertEqual(fresh.rows.map(\.question), review.rows.map(\.question))
            XCTAssertEqual(fresh.rows[0].matches, row.matches)
            XCTAssertThrowsError(try fresh.question(for: row))
        }
        let negativeZero = try replacing(second, collectedAt: Date(timeIntervalSinceReferenceDate: -0.0))
        let positiveZero = try replacing(second, collectedAt: Date(timeIntervalSinceReferenceDate: 0.0))
        XCTAssertNotEqual(negativeZero.collectedAt.timeIntervalSinceReferenceDate.bitPattern,
                          positiveZero.collectedAt.timeIntervalSinceReferenceDate.bitPattern)
        let negativeInput = try input([first, negativeZero], [q],
            sourceID: sourceGeneration, questionID: questionGeneration)
        let positiveInput = try input([first, positiveZero], [q],
            sourceID: sourceGeneration, questionID: questionGeneration)
        XCTAssertNotEqual(negativeInput, positiveInput)
        XCTAssertThrowsError(try negativeInput.validate(sources: [first, positiveZero], questions: [q],
            spaceID: "space", objectID: "document", group: group))
        let negativeReview = try Review(input: negativeInput, records: records)
        let positiveReview = try Review(input: positiveInput, records: records)
        XCTAssertThrowsError(try positiveReview.question(for: negativeReview.rows[0]))
    }

    func testCompleteOrderedRecordWitnessRejectsHiddenChangesDespiteEqualRows() throws {
        let sources = [try source(), try source(edition: "second")]
        let q = try question()
        let accepted = try input(sources, [q])
        let linked = record(item(id: "visible"))
        let hidden = record(item(id: "hidden", reference: "Genesis 1:99"))
        let records = [linked, hidden]
        let review = try Review(input: accepted, records: records)
        let row = try XCTUnwrap(review.rows.first)
        let changedHidden = TorahStoredAssociationRecord(location: hidden.location, item: hidden.item,
            unknownFields: ["future-record": .string("changed-but-not-visible")])
        for changed in [[hidden, linked], [linked, changedHidden]] {
            let fresh = try Review(input: accepted, records: changed)
            XCTAssertEqual(fresh.rows.map(\.question), review.rows.map(\.question))
            XCTAssertEqual(fresh.rows[0].matches, row.matches)
            XCTAssertEqual(fresh.coverage.map(\.questionCount), review.coverage.map(\.questionCount))
            XCTAssertThrowsError(try fresh.question(for: row))
        }
        let foreign = record(item(id: "foreign", reference: "Genesis 1:99"), object: "another-document")
        XCTAssertThrowsError(try Review(input: accepted, records: records + [foreign]))
        try assertSingleSourceParity(review, records: records)
    }

    func testStandaloneReorderingRemainsHarmlessWhileTopicAuthorityBindsFullOrder() throws {
        let sources = [try source(), try source(edition: "repeat")]
        let q = try question()
        let accepted = try input(sources, [q])
        let records = [
            record(item(id: "document")),
            record(item(id: "block"), block: q.blockID),
            record(item(id: "unrelated", reference: "Genesis 1:2"))
        ]
        let reordered = Array(records.reversed())
        for capture in sources {
            let originalInput = try accepted.sourceInput(for: capture.id)
            let first = Single(input: originalInput, records: records)
            let second = Single(input: originalInput, records: reordered)
            XCTAssertEqual(first.rows[0].scopes, [.document, .block])
            XCTAssertEqual(try second.question(for: first.rows[0]), q)
        }
        let first = try Review(input: accepted, records: records)
        let second = try Review(input: accepted, records: reordered)
        XCTAssertEqual(first.rows[0].matches, second.rows[0].matches)
        XCTAssertThrowsError(try second.question(for: first.rows[0]))
        try assertSingleSourceParity(second, records: reordered)
    }

    func testPreparationCannotEscapeItsQuestionsTargetOrSnapshotGeneration() throws {
        let sources = [try source(), try source(edition: "second")]
        let anchorA = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let anchorB = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let a = try question(block: "a", anchor: anchorA)
        let b = try question(block: "b", anchor: anchorB)
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let linkB = try TorahSemanticAnchorAssociation(anchor: anchorB)
            .attaching(to: item(id: "semantic-b"), location: location)
        let records = [record(item(id: "block-a"), block: "a"), record(linkB)]
        let sourceID = UUID(), questionID = UUID()
        let inputA = try input(sources, [a], sourceID: sourceID, questionID: questionID)
        let inputB = try input(sources, [b], sourceID: sourceID, questionID: questionID)
        let first = try Review(input: inputA, records: records)
        let second = try Review(input: inputB, records: records)
        XCTAssertEqual(first.rows.map(\.question), [a])
        XCTAssertEqual(first.rows[0].matches.map(\.scopes), [[.block], [.block]])
        XCTAssertEqual(second.rows.map(\.question), [b])
        XCTAssertEqual(second.rows[0].matches.map(\.scopes), [[.excerpt], [.excerpt]])
        XCTAssertEqual(first.coverage.map(\.unavailableRecordCount), [0, 0])
        XCTAssertEqual(second.coverage.map(\.unavailableRecordCount), [0, 0])
        XCTAssertThrowsError(try second.question(for: first.rows[0]))
        let combined = try Review(input: input(sources, [b, a],
            sourceID: sourceID, questionID: questionID), records: records)
        XCTAssertEqual(combined.rows.map(\.question), [b, a])
        XCTAssertEqual(try Review(input: inputA, records: records).question(for: first.rows[0]), a)
        let newGeneration = try Review(input: input(sources, [a],
            sourceID: sourceID, questionID: UUID()), records: records)
        XCTAssertEqual(newGeneration.rows.map(\.question), [a])
        XCTAssertThrowsError(try newGeneration.question(for: first.rows[0]))
        let otherQuestion = try question(object: "other-document", block: "a")
        let other = try Review(input: input(sources, [otherQuestion], object: "other-document",
            sourceID: sourceID, questionID: questionID),
            records: [record(item(id: "other-target"), object: "other-document")])
        XCTAssertEqual(other.rows.map(\.question), [otherQuestion])
        XCTAssertThrowsError(try other.question(for: first.rows[0]))
        let noLinks = try Review(input: inputA, records: [])
        XCTAssertTrue(noLinks.rows.isEmpty)
        XCTAssertEqual(noLinks.coverage.map(\.questionCount), [0, 0])
        try assertSingleSourceParity(first, records: records)
        try assertSingleSourceParity(second, records: records)
        try assertSingleSourceParity(combined, records: records)
    }

    private struct Scenario {
        let input: Review.Input
        let records: [TorahStoredAssociationRecord]
        let uniqueReferences: Int
        let questionCount: Int
        let recordCount: Int
    }

    private func scenario(captures: Int, unique: Int, questions: Int, records: Int) throws -> Scenario {
        precondition(captures >= unique && unique > 0 && questions > 0 && records >= unique)
        let sources = try (0..<captures).map {
            try source("Genesis 1:\($0 % unique + 1)", edition: "edition-\($0)")
        }
        let qs = try (0..<questions).map { try question(block: "block-\($0)") }
        let links = (0..<records).map { index in
            record(item(id: "record-\(index)", reference: "Genesis 1:\(index % unique + 1)"),
                   block: index < unique ? nil : "block-\(index % questions)")
        }
        return Scenario(input: try input(sources, qs), records: links, uniqueReferences: unique,
                        questionCount: questions, recordCount: records)
    }

    /// The generator creates one document link for every reference, then a known
    /// modular block pattern. These expected results do not inspect internal buckets.
    private func assertScenario(_ review: Review, _ scenario: Scenario,
                                file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(review.rows.map(\.question), scenario.input.questions, file: file, line: line)
        XCTAssertEqual(review.coverage.map(\.sourceID), scenario.input.sources.map(\.id), file: file, line: line)
        XCTAssertEqual(review.coverage.map(\.sourceOrdinal), Array(scenario.input.sources.indices), file: file, line: line)
        XCTAssertEqual(review.coverage.map(\.questionCount),
                       Array(repeating: scenario.questionCount, count: scenario.input.sources.count),
                       file: file, line: line)
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount),
                       Array(repeating: 0, count: scenario.input.sources.count), file: file, line: line)
        for (questionOrdinal, row) in review.rows.enumerated() {
            XCTAssertEqual(row.matches.map(\.sourceID), scenario.input.sources.map(\.id), file: file, line: line)
            XCTAssertEqual(row.matches.map(\.sourceOrdinal), Array(scenario.input.sources.indices), file: file, line: line)
            for match in row.matches {
                let hasBlock = (scenario.uniqueReferences..<scenario.recordCount).contains {
                    $0 % scenario.uniqueReferences == match.sourceOrdinal % scenario.uniqueReferences
                        && $0 % scenario.questionCount == questionOrdinal
                }
                XCTAssertEqual(match.scopes, hasBlock ? [.document, .block] : [.document], file: file, line: line)
            }
        }
    }

    private actor Gate {
        private var entered = false
        private var released = false
        private var waiter: CheckedContinuation<Void, Never>?
        private var observer: CheckedContinuation<Void, Never>?

        func wait() async {
            entered = true
            observer?.resume()
            observer = nil
            if released { return }
            await withCheckedContinuation { waiter = $0 }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { observer = $0 }
        }

        func release() {
            released = true
            waiter?.resume()
            waiter = nil
        }
    }

    func testLargeMixedGroupRetainsCompleteResultsAndJoinsCancelledConstruction() async throws {
        let data = try scenario(captures: 96, unique: 6, questions: 48, records: 384)
        let review = try Review(input: data.input, records: data.records)
        assertScenario(review, data)
        try assertSingleSourceParity(review, records: data.records)

        // Hold an actual retained Task before the original cancellation
        // boundary, cancel, release the gate, and join that same Task handle.
        let gate = Gate()
        let accepted = data.input
        let records = data.records
        let worker = Task.detached { () -> Bool in
            await gate.wait()
            do {
                _ = try Review(input: accepted, records: records)
                return false
            } catch is CancellationError {
                return true
            } catch {
                return false
            }
        }
        await gate.waitUntilEntered()
        worker.cancel()
        await gate.release()
        let rejected = await worker.value
        XCTAssertTrue(rejected, "Cancellation must not become accepted empty membership.")
        // Cancellation of the preceding Task must not poison another construction.
        let fresh = try Review(input: data.input, records: data.records)
        assertScenario(fresh, data)
    }

    private struct Measurement: Encodable {
        let schema: String
        let captures: Int
        let uniqueReferences: Int
        let questions: Int
        let records: Int
        let warmups: Int
        let rounds: Int
        let constructionsPerRound: Int
        let elapsedNanoseconds: [UInt64]
        let medianRoundNanoseconds: UInt64
        let semanticChecksOutsideTiming: Bool
    }

    func testFiniteOriginalConstructionMeasurementsWithExactSemanticChecks() throws {
        let scenarios = [(captures: 1, unique: 1), (captures: 16, unique: 1),
                         (captures: 64, unique: 4), (captures: 64, unique: 64)]
        for dimensions in scenarios {
            // All source/question/record construction and accepted Input work is
            // outside the measured interval in both identical fixture versions.
            let data = try scenario(captures: dimensions.captures, unique: dimensions.unique,
                                    questions: 128, records: 512)
            let warmup = try Review(input: data.input, records: data.records)
            assertScenario(warmup, data)
            try assertSingleSourceParity(warmup, records: data.records)
            var samples: [UInt64] = []
            for _ in 0..<5 {
                var results: [Review] = []
                results.reserveCapacity(2)
                let start = DispatchTime.now().uptimeNanoseconds
                for _ in 0..<2 {
                    results.append(try Review(input: data.input, records: data.records))
                }
                let elapsed = DispatchTime.now().uptimeNanoseconds - start
                samples.append(elapsed)
                XCTAssertEqual(results.count, 2)
                for result in results { assertScenario(result, data) }
            }
            XCTAssertEqual(samples.count, 5)
            let measurement = Measurement(schema: "pinkha-topic-question-construction/1",
                captures: dimensions.captures, uniqueReferences: dimensions.unique,
                questions: 128, records: 512, warmups: 1, rounds: 5, constructionsPerRound: 2,
                elapsedNanoseconds: samples, medianRoundNanoseconds: samples.sorted()[2],
                semanticChecksOutsideTiming: true)
            let bytes = try JSONEncoder().encode(measurement)
            print("PINKHA_TOPIC_QUESTION_CONSTRUCTION " + String(decoding: bytes, as: UTF8.self))
            // No timing threshold or speedup claim is inferred by this fixture.
            // Actual baseline/candidate measurements require the original Native run.
        }
    }
}
