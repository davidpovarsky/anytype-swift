import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchQuestionSourcesTests: XCTestCase {
    private let date = Date(timeIntervalSince1970: 100)

    private func question(space: String = "space", object: String = "document",
                          block: String = "block", anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: object, blockID: block, anchor: anchor,
                  text: "מדוע כך?", resolution: "תירוץ מלא", createdAt: date, updatedAt: date)
    }

    private func item(id: String = UUID().uuidString, role: TorahAssociationRole = .context) throws -> TorahAssociationItem {
        let source = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "original-edition", profileID: "original-profile", generationID: "old-installation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: source)
        var item = identity.originalSource.item
        item.id = id
        item.role = role
        item.labelHe = "בראשית א׳:א׳"
        item.labelEn = "Genesis 1:1"
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                               "future-metadata": "preserved"]
        item.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        return item
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item, unknownFields: ["future-record": .string("preserved")])
    }

    private func input(_ question: PinkhaOpenQuestion, snapshot: UUID = UUID()) throws -> PinkhaResearchQuestionSources.Input {
        try .init(question: question, questionSnapshotID: snapshot)
    }

    func testOriginalCanonicalRecordsKeepOrderScopeQuoteAndExactEdition() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let q = try question(anchor: anchor)
        let objectLocation = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        var document = try item(id: "same-original-id")
        document.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "מקור של הקושיה"
        let quote = try item(id: "same-original-id", role: .sourceQuote)
        let excerpt = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item(id: "excerpt"), location: objectLocation)
        let expected = [record(quote, block: q.blockID), record(document), record(excerpt)]
        let original = TorahCanonicalAssociationsPayload(records: expected,
            unknownFields: ["future-envelope": .object(["retained": .bool(true)])])
        let codec = TorahAssociationPayloadCodec()
        let originalBytes = try codec.encodeCanonicalDocument(original)
        let reopened = try codec.decodeCanonicalDocument(originalBytes, legacyLocation: objectLocation)
        let projection = PinkhaResearchQuestionSources(input: try input(q), records: reopened.records)

        XCTAssertEqual(projection.rows.map(\.record), expected)
        XCTAssertEqual(projection.rows.map(\.scope), [.block, .document, .excerpt])
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 3, "The same ID at different original targets stays separate.")
        XCTAssertEqual(projection.rows[1].label(locale: Locale(identifier: "he")), "מקור של הקושיה")
        for row in projection.rows {
            let selection = try projection.selection(for: row)
            let source = try XCTUnwrap(selection.expectedSource)
            XCTAssertTrue(selection.requiresExactSource)
            XCTAssertEqual(source.providerID, "sefaria")
            XCTAssertEqual(source.stableBookID, "Genesis")
            XCTAssertEqual(source.editionID, "original-edition")
            XCTAssertEqual(source.profileID, "original-profile")
            XCTAssertEqual(source.startLine, 7)
            XCTAssertEqual(source.endLine, 9)
            XCTAssertNil(source.generationID, "The original resolver removes installation-local authority.")
            XCTAssertEqual(selection.relationshipRef, "Genesis 1:1")
        }
        XCTAssertEqual(projection.unavailableRecordCount, 0)
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), originalBytes)
    }

    func testOnlyByteExactScopeAndOriginalSemanticAnchorCanMatchQuestion() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let anchor = try PinkhaSemanticTextAnchor(spaceID: composed, objectID: "document")
        let otherAnchor = try PinkhaSemanticTextAnchor(spaceID: composed, objectID: "document")
        let q = try question(space: composed, block: composed, anchor: anchor)
        let location = TorahAssociationLocation(spaceId: composed, target: .object(objectId: "document"))
        let exact = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: item(id: "exact"), location: location)
        let other = try TorahSemanticAnchorAssociation(anchor: otherAnchor).attaching(to: item(id: "other"), location: location)
        let records = [
            record(try item(id: composed), space: composed),
            record(try item(id: decomposed), space: composed),
            record(try item(id: "block"), block: composed, space: composed),
            record(exact, space: composed),
            record(other, space: composed),
            record(try item(id: "wrong-block"), block: decomposed, space: composed),
            record(try item(id: "wrong-space"), space: decomposed),
            record(try item(id: "wrong-document"), space: composed, object: "another-document")
        ]
        let projection = PinkhaResearchQuestionSources(input: try input(q), records: records)
        XCTAssertEqual(projection.rows.count, 4)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 4, "Unicode-equivalent item IDs must not collide.")
        XCTAssertEqual(projection.rows.last?.scope, .excerpt)
        XCTAssertEqual(projection.unavailableRecordCount, 0)
        let unanchored = PinkhaResearchQuestionSources(input: try input(question(space: composed, block: composed)),
            records: [record(exact, space: composed)])
        XCTAssertTrue(unanchored.rows.isEmpty, "A semantic association cannot fall back to the containing document.")
    }

    func testMalformedFutureAndAmbiguousRecordsAreUnavailableWithoutFallback() throws {
        let q = try question()
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: item(), location: location)
        var malformed = try item()
        malformed.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = "{broken"
        var future = try item()
        future.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = "{\"version\":99,\"marker\":\"future\"}"
        var invalidIdentity = try item()
        invalidIdentity.canonicalKey = "Genesis 1:2"
        var missingProvider = try item()
        missingProvider.providerID = ""
        let candidates = [record(malformed), record(future), record(semantic, block: q.blockID),
                          record(invalidIdentity), record(missingProvider), record(try item(), block: "")]
        for candidate in candidates {
            let projection = PinkhaResearchQuestionSources(input: try input(q), records: [candidate])
            XCTAssertTrue(projection.rows.isEmpty)
            XCTAssertEqual(projection.unavailableRecordCount, 1)
        }
        let duplicate = try item(id: "ambiguous")
        var topic = duplicate
        topic.kind = .topic
        let collision = PinkhaResearchQuestionSources(input: try input(q), records: [record(duplicate), record(topic)])
        XCTAssertTrue(collision.rows.isEmpty)
        XCTAssertEqual(collision.unavailableRecordCount, 1)
        let double = PinkhaResearchQuestionSources(input: try input(q), records: [record(duplicate), record(duplicate)])
        XCTAssertTrue(double.rows.isEmpty)
        XCTAssertEqual(double.unavailableRecordCount, 2)
        let unrelated = PinkhaResearchQuestionSources(input: try input(q),
            records: [record(topic), record(invalidIdentity, block: "another-block")])
        XCTAssertTrue(unrelated.rows.isEmpty)
        XCTAssertEqual(unrelated.unavailableRecordCount, 0)
    }

    func testActionTimeSelectionRejectsDeletedChangedOrRetargetedOriginalRecord() throws {
        let q = try question()
        let readInput = try input(q)
        let original = record(try item(id: "source"))
        let visible = PinkhaResearchQuestionSources(input: readInput, records: [original])
        let row = try XCTUnwrap(visible.rows.first)
        XCTAssertNoThrow(try visible.selection(for: row))
        var changed = original
        changed.item.customMetadata?["future-metadata"] = "updated"
        var changedRole = original
        changedRole.item.role = .sourceQuote
        var changedRecord = original
        changedRecord.unknownFields["future-record"] = .string("updated")
        let retargeted = record(original.item, block: q.blockID)
        for current in [[], [changed], [changedRole], [changedRecord], [retargeted], [original, original]] {
            let fresh = PinkhaResearchQuestionSources(input: readInput, records: current)
            XCTAssertThrowsError(try fresh.selection(for: row))
        }
        let same = PinkhaResearchQuestionSources(input: readInput, records: [original])
        XCTAssertNoThrow(try same.selection(for: row))
    }

    func testInputRequiresUniqueExactQuestionAndAcceptedSnapshotGeneration() throws {
        let q = try question()
        let generation = UUID()
        let readInput = try input(q, snapshot: generation)
        XCTAssertNoThrow(try readInput.validate(questions: [q], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertThrowsError(try readInput.validate(questions: [], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertThrowsError(try readInput.validate(questions: [q, q], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertThrowsError(try readInput.validate(questions: [q], spaceID: "foreign", objectID: q.objectID))
        var newer = q
        newer.resolution += " נוסף"
        XCTAssertThrowsError(try readInput.validate(questions: [newer], spaceID: q.spaceID, objectID: q.objectID))
        var moved = q
        moved.blockID = "moved"
        XCTAssertThrowsError(try readInput.validate(questions: [moved], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertNotEqual(readInput, try input(q, snapshot: UUID()))
        XCTAssertEqual(readInput, try input(q, snapshot: generation))
        var composed = q
        composed.text = "\u{00e9}"
        var decomposed = composed
        decomposed.text = "e\u{0301}"
        XCTAssertEqual(composed.text, decomposed.text)
        let exact = try input(composed, snapshot: generation)
        XCTAssertNotEqual(exact, try input(decomposed, snapshot: generation))
        XCTAssertThrowsError(try exact.validate(questions: [decomposed], spaceID: q.spaceID, objectID: q.objectID))
        var invalid = q
        invalid.blockID = ""
        XCTAssertThrowsError(try input(invalid))
    }

    func testLoadStateRequiresCurrentRequestAndDistinguishesAcceptedEmptyRead() throws {
        let q = try question()
        let readInput = try input(q)
        let projection = PinkhaResearchQuestionSources(input: readInput, records: [record(try item())])
        var state = PinkhaResearchQuestionSourcesLoadState()
        XCTAssertNil(state.projection)
        let old = state.begin(readInput)
        let current = state.begin(readInput)
        XCTAssertFalse(state.complete(old, projection: projection))
        XCTAssertFalse(state.fail(old, error: PinkhaResearchError.invalidScope))
        let foreign = PinkhaResearchQuestionSources(input: try input(q), records: [])
        XCTAssertFalse(state.complete(current, projection: foreign))
        XCTAssertTrue(state.isLoading)
        XCTAssertTrue(state.complete(current, projection: projection))
        XCTAssertEqual(state.projection?.rows.count, 1)
        XCTAssertFalse(state.complete(current, projection: projection))
        XCTAssertFalse(state.fail(current, error: PinkhaResearchError.invalidScope))
        let empty = state.begin(readInput)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.complete(empty, projection: .init(input: readInput, records: [])))
        XCTAssertNotNil(state.projection)
        XCTAssertTrue(state.projection?.rows.isEmpty == true)
        XCTAssertFalse(state.isLoading)
        XCTAssertNil(state.error)
    }

    func testFailureCancellationAndAccessRetirementRejectLateRows() throws {
        let readInput = try input(question())
        let projection = PinkhaResearchQuestionSources(input: readInput, records: [record(try item())])
        var state = PinkhaResearchQuestionSourcesLoadState()
        let loaded = state.begin(readInput)
        XCTAssertTrue(state.complete(loaded, projection: projection))
        let failed = state.begin(readInput)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.fail(failed, error: TorahAssociationRepositoryError.permissionDenied))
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
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .targetOutsideSpace)
        XCTAssertNil(state.projection)
        state.discard()
        XCTAssertNil(state.input)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.isLoading)
    }
}
