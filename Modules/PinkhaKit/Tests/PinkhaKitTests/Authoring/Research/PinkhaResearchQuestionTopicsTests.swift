import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchQuestionTopicsTests: XCTestCase {
    private let space = "space"
    private let object = "document"
    private let date = Date(timeIntervalSince1970: 100)

    private func question(id: UUID = UUID(), block: String = "block",
                          anchor: PinkhaSemanticTextAnchor? = nil,
                          space: String = "space", object: String = "document",
                          text: String = "צריך עיון alpha",
                          kind: PinkhaQuestionKind = .question,
                          state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: space, objectID: object, blockID: block,
                  anchor: anchor, text: text, kind: kind, state: state,
                  createdAt: date, updatedAt: date)
    }

    private func item(id: String = UUID().uuidString, key: String,
                      provider: String = "sefaria") -> TorahAssociationItem {
        .init(id: id, kind: .topic, role: .context, providerID: provider,
              externalID: key, canonicalKey: key, labelHe: "נושא " + key,
              labelEn: "Topic " + key, createdAt: date,
              customMetadata: ["future": "retained"],
              unknownFields: ["futureField": .array([.number(42), .bool(true)])])
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item,
              unknownFields: ["futureRecord": .string("preserve")])
    }

    private func topic(_ key: String, provider: String = "sefaria") -> PinkhaResearchQuestionTopics.TopicID {
        .init(providerID: provider, canonicalKey: key)
    }

    func testOriginalCanonicalPayloadAndSemanticTargetsSelectOnlyTheirQuestions() throws {
        let firstAnchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let secondAnchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let first = try question(block: "one", anchor: firstAnchor)
        let second = try question(block: "two", anchor: secondAnchor)
        let third = try question(block: "three")
        let questions = [first, second, third]
        let objectLocation = TorahAssociationLocation(spaceId: space, target: .object(objectId: object))
        var whole = item(id: "whole", key: "whole-topic")
        whole.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "כותרת אישית"
        let semantic = try TorahSemanticAnchorAssociation(anchor: secondAnchor)
            .attaching(to: item(id: "semantic", key: "phrase-topic"), location: objectLocation)
        let original = TorahCanonicalAssociationsPayload(records: [
            record(whole), record(item(id: "block", key: "block-topic"), block: "one"),
            record(semantic)
        ], unknownFields: ["futureEnvelope": .bool(true)])
        let codec = TorahAssociationPayloadCodec()
        let originalBytes = try codec.encodeCanonicalDocument(original)
        let reopened = try codec.decodeCanonicalDocument(originalBytes, legacyLocation: objectLocation)
        let projection = PinkhaResearchQuestionTopics(
            input: .init(spaceID: space, objectID: object, questions: questions),
            records: reopened.records)

        XCTAssertEqual(projection.filtering(questions, by: topic("whole-topic")).map(\.id),
                       questions.map(\.id))
        XCTAssertEqual(projection.filtering(questions, by: topic("block-topic")).map(\.id), [first.id])
        XCTAssertEqual(projection.filtering(questions, by: topic("phrase-topic")).map(\.id), [second.id])
        XCTAssertEqual(projection.choices.first { $0.id == topic("whole-topic") }?.questionCount, 3)
        let retained = try XCTUnwrap(projection.choices.first { $0.id == topic("whole-topic") })
        XCTAssertEqual(retained.association, whole)
        XCTAssertEqual(retained.label(locale: Locale(identifier: "he")), "כותרת אישית")
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), originalBytes)
        XCTAssertEqual(projection.unavailableRecordCount, 0)
    }

    func testExactScopeProviderAndCanonicalIdentityNeverAliasDisplayStrings() throws {
        let composed = "\u{00e9}"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed) // Swift String equality is intentionally broader.
        let q = try question(space: composed)
        let foreign = try question(space: decomposed)
        let sameTitleA = item(id: "a", key: composed, provider: composed)
        var sameTitleB = item(id: "b", key: decomposed, provider: composed)
        sameTitleB.labelHe = sameTitleA.labelHe
        let providerB = item(id: "c", key: composed, provider: decomposed)
        let projection = PinkhaResearchQuestionTopics(
            input: .init(spaceID: composed, objectID: object, questions: [q, foreign]),
            records: [
                record(sameTitleA, space: composed), record(sameTitleB, space: composed),
                record(providerB, space: composed),
                record(item(id: "foreign", key: "foreign-topic"), space: decomposed)
            ])
        XCTAssertEqual(Set(projection.choices.map(\.id)).count, 3)
        XCTAssertNotEqual(topic(composed, provider: composed), topic(decomposed, provider: composed))
        XCTAssertNotEqual(topic(composed, provider: composed), topic(composed, provider: decomposed))
        XCTAssertEqual(projection.filtering([foreign, q], by: topic(composed, provider: composed)).map(\.id), [q.id])
        XCTAssertTrue(projection.filtering([q], by: topic("foreign-topic")).isEmpty)

        var moved = q
        moved.blockID = "another-block"
        XCTAssertTrue(projection.filtering([moved], by: topic(composed, provider: composed)).isEmpty,
                      "A retained UUID does not authorize a changed question location.")
    }

    func testMalformedForeignAndAmbiguousRecordsCannotCreateTopicMembership() throws {
        let q = try question()
        let input = PinkhaResearchQuestionTopics.Input(spaceID: space, objectID: object, questions: [q])
        let anchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let location = TorahAssociationLocation(spaceId: space, target: .object(objectId: object))
        let validSemantic = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item(id: "semantic", key: "bad"), location: location)
        var malformed = item(key: "bad")
        malformed.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = "{broken"
        var future = item(key: "bad")
        future.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = "{\"version\":99,\"marker\":\"future\"}"
        let foreignAnchor = try PinkhaSemanticTextAnchor(spaceID: "foreign", objectID: object)
        let foreignSemantic = try TorahSemanticAnchorAssociation(anchor: foreignAnchor)
            .attaching(to: item(key: "bad"),
                       location: .init(spaceId: "foreign", target: .object(objectId: object)))
        var noProvider = item(key: "bad")
        noProvider.providerID = ""
        var noIdentity = item(key: "")
        noIdentity.externalID = ""
        let invalid = [
            record(malformed), record(future), record(validSemantic, block: q.blockID),
            record(foreignSemantic), record(noProvider), record(noIdentity),
            record(item(key: "bad"), block: "")
        ]
        for candidate in invalid {
            let projection = PinkhaResearchQuestionTopics(input: input, records: [candidate])
            XCTAssertTrue(projection.choices.isEmpty)
            XCTAssertEqual(projection.unavailableRecordCount, 1)
        }

        let duplicate = item(id: "same-record", key: "a")
        let ambiguous = PinkhaResearchQuestionTopics(input: input, records: [
            record(duplicate), record(item(id: "same-record", key: "b"))
        ])
        XCTAssertTrue(ambiguous.choices.isEmpty)
        XCTAssertEqual(ambiguous.unavailableRecordCount, 2)
        var wrongKind = duplicate
        wrongKind.kind = .ref
        XCTAssertTrue(PinkhaResearchQuestionTopics(input: input, records: [
            record(duplicate), record(wrongKind)
        ]).choices.isEmpty)

        var quote = item(key: "quote")
        quote.role = .sourceQuote
        let irrelevant = PinkhaResearchQuestionTopics(input: input, records: [
            record(item(key: "foreign"), object: "other"),
            record(quote), record(item(key: "deleted-block"), block: "not-a-current-question")
        ])
        XCTAssertTrue(irrelevant.choices.isEmpty)
        XCTAssertEqual(irrelevant.unavailableRecordCount, 0)
    }

    func testTopicFilterIntersectsOriginalBoardCriteriaWithoutChangingAllOrOrder() throws {
        let first = try question(block: "one")
        let resolved = try question(block: "two", state: .resolved)
        let otherKind = try question(block: "three", kind: .needsStudy)
        let otherText = try question(block: "four", text: "unrelated")
        let questions = [otherText, otherKind, resolved, first]
        let projection = PinkhaResearchQuestionTopics(
            input: .init(spaceID: space, objectID: object, questions: questions),
            records: [record(item(key: "shared"))])
        let filtered = PinkhaResearchBoardProjection(
            spaceID: space, sources: [], questions: questions, related: nil,
            query: "alpha", group: "source-basket-group", includesResolved: false,
            questionKind: .question).questions
        XCTAssertEqual(filtered.map(\.id), [first.id])
        XCTAssertEqual(projection.filtering(filtered, by: topic("shared")).map(\.id), [first.id])
        XCTAssertEqual(projection.filtering(questions, by: nil), questions)
        XCTAssertEqual(projection.filtering(Array(questions.reversed()), by: topic("shared")).map(\.id),
                       questions.reversed().map(\.id))
        XCTAssertTrue(projection.filtering(filtered, by: topic("missing")).isEmpty)

        var fallback = item(key: "")
        fallback.externalID = "original-external-id"
        let legacy = PinkhaResearchQuestionTopics(input: projection.input, records: [record(fallback)])
        XCTAssertEqual(legacy.choices.map(\.id), [topic("original-external-id")])
        XCTAssertEqual(legacy.choices.first?.association.canonicalKey, "",
                       "The original fallback is a view key, not a rewritten payload.")
    }

    func testReadInputTracksExactLocationsAndSuccessfulSnapshotGenerationOnly() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let q = try question(anchor: anchor)
        let other = try question(block: "two")
        let revision = UUID()
        let input = PinkhaResearchQuestionTopics.Input(spaceID: space, objectID: object,
            questions: [q, other], questionSnapshotID: revision)
        var displayOnly = q
        displayOnly.text = "edited"
        displayOnly.kind = .unfinishedAnswer
        displayOnly.state = .resolved
        displayOnly.resolution = "answer"
        displayOnly.updatedAt = Date(timeIntervalSince1970: 999)
        XCTAssertEqual(input, .init(spaceID: space, objectID: object,
            questions: [other, displayOnly], questionSnapshotID: revision))
        var moved = q
        moved.blockID = "moved"
        XCTAssertNotEqual(input, .init(spaceID: space, objectID: object,
            questions: [moved, other], questionSnapshotID: revision))
        let replacedAnchor = try question(id: q.id,
            anchor: PinkhaSemanticTextAnchor(spaceID: space, objectID: object))
        XCTAssertNotEqual(input, .init(spaceID: space, objectID: object,
            questions: [replacedAnchor, other], questionSnapshotID: revision))
        XCTAssertNotEqual(input, .init(spaceID: space, objectID: object,
            questions: [q, other], questionSnapshotID: UUID()))
        XCTAssertNotEqual(input, .init(spaceID: "different", objectID: object,
            questions: [q, other], questionSnapshotID: revision))
        XCTAssertEqual(Set([input, .init(spaceID: space, objectID: object,
            questions: [other, displayOnly], questionSnapshotID: revision)]).count, 1)

        let duplicateID = PinkhaResearchQuestionTopics(input: .init(spaceID: space, objectID: object,
            questions: [q, moved]), records: [record(item(key: "all"))])
        XCTAssertTrue(duplicateID.choices.isEmpty)
    }

    func testActualLoadStateRejectsSupersededAndDuplicateCompletions() throws {
        let q = try question()
        let input = PinkhaResearchQuestionTopics.Input(spaceID: space, objectID: object, questions: [q])
        let records = [record(item(key: "loaded"))]
        var state = PinkhaResearchQuestionTopicsLoadState()
        XCTAssertNil(state.projection)
        let old = state.begin(input)
        let retry = state.begin(input)
        XCTAssertTrue(state.isLoading)
        XCTAssertFalse(state.complete(old, records: records))
        XCTAssertFalse(state.fail(old, error: PinkhaResearchError.invalidScope))
        XCTAssertTrue(state.complete(retry, records: records))
        XCTAssertEqual(state.projection?.choices.map(\.id), [topic("loaded")])
        XCTAssertFalse(state.complete(retry, records: []))
        XCTAssertFalse(state.fail(retry, error: CancellationError()))
        XCTAssertEqual(state.projection?.choices.map(\.id), [topic("loaded")])

        let empty = state.begin(input)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.complete(empty, records: []))
        XCTAssertNotNil(state.projection, "An accepted empty native read is not an unavailable read.")
        XCTAssertTrue(state.projection?.choices.isEmpty == true)
        XCTAssertFalse(state.isLoading)
    }

    func testFailureCancellationAndRetirementClearAcceptedRowsAndRejectLatePublication() throws {
        let q = try question()
        let input = PinkhaResearchQuestionTopics.Input(spaceID: space, objectID: object, questions: [q])
        let records = [record(item(key: "loaded"))]
        var state = PinkhaResearchQuestionTopicsLoadState()
        let accepted = state.begin(input)
        XCTAssertTrue(state.complete(accepted, records: records))
        let failing = state.begin(input)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.fail(failing, error: TorahAssociationRepositoryError.permissionDenied))
        XCTAssertNil(state.projection)
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .permissionDenied)
        XCTAssertFalse(state.complete(failing, records: records))

        let cancelled = state.begin(input)
        XCTAssertTrue(state.fail(cancelled, error: nil))
        XCTAssertNil(state.projection)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.isLoading)
        let retired = state.begin(input)
        state.discard(for: input, error: TorahAssociationRepositoryError.targetOutsideSpace)
        XCTAssertFalse(state.complete(retired, records: records))
        XCTAssertFalse(state.fail(retired, error: PinkhaResearchError.invalidScope))
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .targetOutsideSpace)
        XCTAssertNil(state.projection)
        state.discard()
        XCTAssertNil(state.input)
        XCTAssertNil(state.error)
    }
}
