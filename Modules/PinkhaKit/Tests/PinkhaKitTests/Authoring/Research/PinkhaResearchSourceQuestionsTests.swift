import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSourceQuestionsTests: XCTestCase {
    private let date = Date(timeIntervalSince1970: 100)

    private func question(space: String = "space", object: String = "document",
                          block: String = "block", anchor: PinkhaSemanticTextAnchor? = nil,
                          state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: object, blockID: block, anchor: anchor,
                  text: "מדוע כך?", state: state, resolution: "תירוץ מלא",
                  createdAt: date, updatedAt: date)
    }

    private func item(id: String = UUID().uuidString, provider: String = "sefaria",
                      reference: String = "Genesis 1:1",
                      role: TorahAssociationRole = .context) -> TorahAssociationItem {
        var result = TorahAssociationItem(kind: .ref, role: role, providerID: provider, externalID: reference,
            canonicalKey: reference, labelHe: "אותה תווית", labelEn: "Same display label", createdAt: date)
        result.id = id
        return result
    }

    private func originalItem(id: String) throws -> TorahAssociationItem {
        let reference = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "original-edition", profileID: "original-profile", generationID: "old-installation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: reference)
        var result = identity.originalSource.item
        result.id = id
        result.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                                 "future-metadata": "preserved"]
        result.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        return result
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item, unknownFields: ["future-record": .string("preserved")])
    }

    private func source(_ item: TorahAssociationItem) throws -> PinkhaCollectedSource {
        try .init(association: item, collectedAt: date)
    }

    private func input(_ source: PinkhaCollectedSource, _ questions: [PinkhaOpenQuestion],
                       space: String = "space", object: String = "document",
                       snapshot: UUID = UUID()) throws -> PinkhaResearchSourceQuestions.Input {
        try .init(source: source, questions: questions, spaceID: space, objectID: object,
                  questionSnapshotID: snapshot)
    }

    func testOriginalCanonicalMembershipPreservesOrderDeduplicatesQuestionsAndExplainsScopes() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let anchored = try question(block: "first", anchor: anchor)
        let resolved = try question(block: "second", state: .resolved)
        let other = try question(block: "third")
        let collected = try source(originalItem(id: "collected"))
        let objectLocation = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        var quote = try originalItem(id: "same-original-id")
        quote.role = .sourceQuote
        let excerpt = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: originalItem(id: "excerpt"), location: objectLocation)
        let expected = [
            record(quote, block: anchored.blockID),
            record(try originalItem(id: "same-original-id")),
            record(item(id: "second-block"), block: resolved.blockID),
            record(excerpt)
        ]
        let original = TorahCanonicalAssociationsPayload(records: expected,
            unknownFields: ["future-envelope": .object(["retained": .bool(true)])])
        let codec = TorahAssociationPayloadCodec()
        let originalBytes = try codec.encodeCanonicalDocument(original)
        let reopened = try codec.decodeCanonicalDocument(originalBytes, legacyLocation: objectLocation)
        let readInput = try input(collected, [resolved, anchored, other])
        let projection = PinkhaResearchSourceQuestions(input: readInput, records: reopened.records)

        XCTAssertEqual(projection.rows.map(\.question), [resolved, anchored, other])
        XCTAssertEqual(projection.rows.map(\.scopes), [[.document, .block], [.document, .block, .excerpt], [.document]])
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 3)
        XCTAssertEqual(projection.unavailableRecordCount, 0)
        let reordered = PinkhaResearchSourceQuestions(input: readInput, records: Array(reopened.records.reversed()))
        for row in projection.rows {
            XCTAssertEqual(try reordered.question(for: row), row.question, "Supplier order is not relationship identity.")
        }
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), originalBytes)
        XCTAssertEqual(collected.sourceContext?.editionID, "original-edition")
        XCTAssertEqual(collected.sourceContext?.startLine, 7)
        XCTAssertEqual(collected.sourceContext?.endLine, 9)
    }

    func testOnlyByteExactProviderReferenceAndNativeTargetCanIncludeAQuestion() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let anchor = try PinkhaSemanticTextAnchor(spaceID: composed, objectID: "document")
        let otherAnchor = try PinkhaSemanticTextAnchor(spaceID: composed, objectID: "document")
        let exact = try question(space: composed, block: composed, anchor: anchor)
        let outside = try question(space: composed, block: "outside")
        let collected = try source(item(provider: composed, reference: composed))
        let readInput = try input(collected, [exact, outside], space: composed)
        let location = TorahAssociationLocation(spaceId: composed, target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item(id: "semantic", provider: composed, reference: composed), location: location)
        let other = try TorahSemanticAnchorAssociation(anchor: otherAnchor)
            .attaching(to: item(id: "other-anchor", provider: composed, reference: composed), location: location)
        let records = [
            record(item(id: composed, provider: composed, reference: composed), block: composed, space: composed),
            record(item(id: decomposed, provider: composed, reference: composed), block: composed, space: composed),
            record(semantic, space: composed),
            record(other, space: composed),
            record(item(provider: decomposed, reference: composed), space: composed),
            record(item(provider: composed, reference: decomposed), space: composed),
            record(item(provider: composed, reference: composed), block: decomposed, space: composed),
            record(item(provider: composed, reference: composed), space: decomposed),
            record(item(provider: composed, reference: composed), space: composed, object: "other-document")
        ]
        let projection = PinkhaResearchSourceQuestions(input: readInput, records: records)
        XCTAssertEqual(projection.rows.map(\.question), [exact])
        XCTAssertEqual(projection.rows.first?.scopes, [.block, .excerpt])
        XCTAssertEqual(projection.unavailableRecordCount, 0, "Byte-distinct IDs at one target are not duplicates.")
        let onlyExcerpt = PinkhaResearchSourceQuestions(input: readInput, records: [record(semantic, space: composed)])
        XCTAssertEqual(onlyExcerpt.rows.map(\.question), [exact], "A semantic link cannot fall back to the whole document.")
        XCTAssertEqual(onlyExcerpt.rows.first?.scopes, [.excerpt])
    }

    func testMalformedFutureAndAmbiguousRecordsCannotProduceFalseMembership() throws {
        let q = try question()
        let readInput = try input(source(item()), [q])
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: item(), location: location)
        var malformed = item()
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        var future = item()
        future.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{\"version\":99,\"marker\":\"future\"}"]
        var invalidIdentity = try originalItem(id: "invalid-identity")
        invalidIdentity.customMetadata?[TorahNoteSourceIdentity.metadataKey] = "{broken"
        let candidates = [record(malformed), record(future), record(semantic, block: q.blockID),
                          record(invalidIdentity), record(item(id: "")), record(item(), block: "")]
        for candidate in candidates {
            let projection = PinkhaResearchSourceQuestions(input: readInput, records: [candidate])
            XCTAssertTrue(projection.rows.isEmpty)
            XCTAssertEqual(projection.unavailableRecordCount, 1)
        }
        let duplicate = item(id: "collision")
        var topic = duplicate
        topic.kind = .topic
        for pair in [[record(duplicate), record(topic)],
                     [record(duplicate), record(item(id: duplicate.id, reference: "Genesis 1:2"))]] {
            let projection = PinkhaResearchSourceQuestions(input: readInput, records: pair)
            XCTAssertTrue(projection.rows.isEmpty)
            XCTAssertEqual(projection.unavailableRecordCount, 1)
        }
        let doubled = PinkhaResearchSourceQuestions(input: readInput, records: [record(duplicate), record(duplicate)])
        XCTAssertTrue(doubled.rows.isEmpty)
        XCTAssertEqual(doubled.unavailableRecordCount, 2)
        let healthy = PinkhaResearchSourceQuestions(input: readInput,
            records: [record(item(id: "healthy")), record(malformed)])
        XCTAssertEqual(healthy.rows.map(\.question), [q])
        XCTAssertEqual(healthy.unavailableRecordCount, 1)
        var noCanonical = item()
        noCanonical.canonicalKey = ""
        let unrelated = PinkhaResearchSourceQuestions(input: readInput,
            records: [record(topic), record(noCanonical), record(invalidIdentity, block: "other-block")])
        XCTAssertTrue(unrelated.rows.isEmpty, "External ID and display label are not canonical-reference fallbacks.")
        XCTAssertEqual(unrelated.unavailableRecordCount, 0)
    }

    func testActionTimeResolutionRejectsUnlinkedRetargetedChangedAndRetiredRows() throws {
        let q = try question()
        let collected = try source(item())
        let generation = UUID()
        let readInput = try input(collected, [q], snapshot: generation)
        let original = record(try originalItem(id: "original"))
        let visible = PinkhaResearchSourceQuestions(input: readInput, records: [original])
        let row = try XCTUnwrap(visible.rows.first)
        XCTAssertEqual(try visible.question(for: row), q)
        var metadata = original
        metadata.item.customMetadata?["future-metadata"] = "changed"
        var role = original
        role.item.role = .sourceQuote
        var unknown = original
        unknown.unknownFields["future-record"] = .string("changed")
        for records in [[], [metadata], [role], [unknown], [record(original.item, block: q.blockID)],
                        [original, original], [record(item(id: "original", reference: "Genesis 1:2"))]] {
            XCTAssertThrowsError(try PinkhaResearchSourceQuestions(input: readInput, records: records).question(for: row))
        }
        let unrelated = PinkhaResearchSourceQuestions(input: readInput,
            records: [original, record(item(id: "unrelated", reference: "Genesis 1:2"))])
        XCTAssertEqual(try unrelated.question(for: row), q)
        var updated = q
        updated.resolution += " נוסף"
        var changedCapture = collected
        changedCapture.group = "changed"
        for changedInput in [try input(collected, [updated], snapshot: generation),
                             try input(changedCapture, [q], snapshot: generation),
                             try input(collected, [q], snapshot: UUID())] {
            XCTAssertThrowsError(try PinkhaResearchSourceQuestions(input: changedInput, records: [original]).question(for: row))
        }
    }

    func testInputRequiresExactCaptureWholeQuestionSnapshotAndScopeWithoutFetchingLegacyEdition() throws {
        let q = try question()
        let collected = try source(item())
        let generation = UUID()
        let readInput = try input(collected, [q], snapshot: generation)
        XCTAssertNoThrow(try readInput.validate(sources: [collected], questions: [q], spaceID: "space", objectID: "document"))
        for sources in [[], [collected, collected], [try source(collected.association)]] {
            XCTAssertThrowsError(try readInput.validate(sources: sources, questions: [q], spaceID: "space", objectID: "document"))
        }
        var updated = q
        updated.resolution += " נוסף"
        for questions in [[], [q, q], [updated], [q, try question(block: "new")]] {
            XCTAssertThrowsError(try readInput.validate(sources: [collected], questions: questions,
                                                      spaceID: "space", objectID: "document"))
        }
        XCTAssertThrowsError(try readInput.validate(sources: [collected], questions: [q], spaceID: "other", objectID: "document"))
        var composed = collected
        composed.group = "\u{00e9}"
        var decomposed = composed
        decomposed.group = "e\u{0301}"
        XCTAssertEqual(composed.group, decomposed.group)
        let exact = try input(composed, [q], snapshot: generation)
        XCTAssertThrowsError(try exact.validate(sources: [decomposed], questions: [q], spaceID: "space", objectID: "document"))
        XCTAssertNotEqual(exact, try input(decomposed, [q], snapshot: generation))
        XCTAssertEqual(readInput, try input(collected, [q], snapshot: generation))
        XCTAssertNotEqual(readInput, try input(collected, [q], snapshot: UUID()))
        var invalid = q
        invalid.blockID = ""
        XCTAssertThrowsError(try input(collected, [invalid]))
        XCTAssertThrowsError(try input(collected, [q, q]))
        XCTAssertThrowsError(try input(collected, [q], space: "other"))

        let legacy = try PinkhaCollectedSource(association: item(),
            excerpt: TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1", hebrewRef: nil,
                text: "ציטוט שנשמר בעבר", versionTitle: "Legacy edition", retrievedAt: date),
            permitsExcerptRetention: true, collectedAt: date)
        XCTAssertThrowsError(try legacy.selection, "A legacy title still cannot authorize a new source-text fetch.")
        let legacyInput = try input(legacy, [q])
        XCTAssertEqual(PinkhaResearchSourceQuestions(input: legacyInput, records: [record(item())]).rows.map(\.question), [q])
    }

    func testLoadLifetimeDistinguishesEmptyFailureCancellationAndRetiredCompletions() throws {
        let readInput = try input(source(item()), [question()])
        let projection = PinkhaResearchSourceQuestions(input: readInput, records: [record(item())])
        var state = PinkhaResearchSourceQuestionsLoadState()
        XCTAssertNil(state.projection)
        let old = state.begin(readInput)
        let current = state.begin(readInput)
        XCTAssertFalse(state.complete(old, projection: projection))
        XCTAssertFalse(state.fail(old, error: PinkhaResearchError.invalidScope))
        let foreign = PinkhaResearchSourceQuestions(input: try input(readInput.source, readInput.questions), records: [])
        XCTAssertFalse(state.complete(current, projection: foreign))
        XCTAssertTrue(state.isLoading)
        XCTAssertTrue(state.complete(current, projection: projection))
        XCTAssertFalse(state.complete(current, projection: projection))
        XCTAssertFalse(state.fail(current, error: PinkhaResearchError.invalidScope))
        let empty = state.begin(readInput)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.complete(empty, projection: .init(input: readInput, records: [])))
        XCTAssertNotNil(state.projection)
        XCTAssertTrue(state.projection?.rows.isEmpty == true)
        XCTAssertNil(state.error)
        let failed = state.begin(readInput)
        XCTAssertTrue(state.fail(failed, error: TorahAssociationRepositoryError.permissionDenied))
        XCTAssertNil(state.projection)
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .permissionDenied)
        XCTAssertFalse(state.complete(failed, projection: projection))
        let cancelled = state.begin(readInput)
        XCTAssertTrue(state.fail(cancelled, error: nil))
        XCTAssertNil(state.projection)
        XCTAssertNil(state.error)
        let pending = state.begin(readInput)
        state.discard(for: readInput, error: TorahAssociationRepositoryError.targetOutsideSpace)
        XCTAssertFalse(state.complete(pending, projection: projection))
        XCTAssertFalse(state.fail(pending, error: PinkhaResearchError.invalidScope))
        XCTAssertNil(state.projection)
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .targetOutsideSpace)
        state.discard()
        XCTAssertNil(state.input)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.isLoading)
    }

    func testTwoThousandQuestionsAndRepeatedSourceLinksHaveNoMissingOrExtraCanonicalMatches() throws {
        let questions = try (0..<2048).map { try question(block: "block-\($0)", state: $0.isMultiple(of: 3) ? .resolved : .open) }
        let readInput = try input(source(item()), questions)
        let documentLinks = (0..<2048).map { record(item(id: "document-\($0)")) }
        let blockLinks = stride(from: 0, to: 2048, by: 2).map {
            record(item(id: "block-\($0)"), block: questions[$0].blockID)
        }
        let unrelated = (0..<2048).map { record(item(id: "other-\($0)", reference: "Genesis 1:2")) }
        let projection = PinkhaResearchSourceQuestions(input: readInput, records: documentLinks + blockLinks + unrelated)
        XCTAssertEqual(projection.rows.map(\.question), questions)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 2048)
        XCTAssertEqual(projection.unavailableRecordCount, 0)
        for (index, row) in projection.rows.enumerated() {
            XCTAssertEqual(row.scopes, index.isMultiple(of: 2) ? [.document, .block] : [.document])
        }
        let onlyBlocks = PinkhaResearchSourceQuestions(input: readInput, records: blockLinks + unrelated)
        XCTAssertEqual(onlyBlocks.rows.map(\.question), stride(from: 0, to: 2048, by: 2).map { questions[$0] })
        XCTAssertEqual(onlyBlocks.rows.count, 1024)
        XCTAssertTrue(onlyBlocks.rows.allSatisfy { $0.scopes == [.block] })
    }
}
