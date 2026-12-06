import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSourceLocationsTests: XCTestCase {
    private typealias Locations = PinkhaDocumentSourceLocations
    private let scope = try! Locations.Scope(spaceID: "space", objectID: "doc")

    func testBlockAndSemanticLocationsFollowCurrentNativeOrder() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let first = try PinkhaSemanticText(text: "אב", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        let second = try PinkhaSemanticText(text: "גד", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        let records = [
            record("later", block: "b3"),
            try semantic("excerpt", anchor: anchor),
            record("block", block: "b1")
        ]
        let input = try make(records, blocks: [
            block("doc", text: ""), .init(id: "b1", content: first),
            .init(id: "b2", content: second), block("b3", text: "סוף")
        ])
        let projection = try Locations.Projection(input: input)
        XCTAssertEqual(projection.rows.map(\.record.item.id), ["excerpt", "block", "later"])
        XCTAssertEqual(projection.rows[0].preview, "אב\nגד")
        XCTAssertEqual(projection.rows[0].fragments.count, 2)
        XCTAssertEqual(try projection.selection(rowID: projection.rows[0].id).resolve(current: input), "b1")
        XCTAssertEqual(try projection.selection(rowID: projection.rows[2].id).resolve(current: input), "b3")
    }

    func testDocumentTagsNotesAndForeignRecordsHaveSeparateCoverage() throws {
        var foreign = record("foreign", block: "b")
        foreign.spaceId = "other"
        var note = record("note", block: "b")
        note.item.canonicalKey = "anytype-note:original-note"
        let input = try make([record("tag", block: nil), foreign, note, record("link", block: "b")],
                             blocks: [block("doc"), block("b")])
        let projection = try Locations.Projection(input: input)
        XCTAssertEqual(projection.rows.map(\.record.item.id), ["link"])
        XCTAssertEqual(projection.documentTagCount, 1)
        XCTAssertEqual(projection.foreignRecordCount, 1)
        XCTAssertEqual(projection.internalNoteCount, 1)
    }

    func testCanonicalEquivalentAliasesNeverRetargetScopeBlockOrRowIdentity() throws {
        let composed = "caf\u{E9}", decomposed = "cafe\u{301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(try Locations.Scope(spaceID: composed, objectID: "doc"),
                          try Locations.Scope(spaceID: decomposed, objectID: "doc"))
        var first = record(composed, block: "b")
        var second = record(decomposed, block: "b")
        first.item.labelHe = "א"; second.item.labelHe = "ב"
        let aliases = try Locations.Projection(input: make([first, second], blocks: [block("b")]))
        XCTAssertEqual(aliases.rows.count, 2)
        XCTAssertEqual(Set(aliases.rows.map(\.id)).count, 2)
        XCTAssertTrue(aliases.rows.allSatisfy { $0.unavailable == .duplicateIdentity })
        let blockAlias = try Locations.Projection(input: make([record("id", block: decomposed)],
                                                              blocks: [block(composed)]))
        XCTAssertEqual(blockAlias.rows[0].unavailable, .missingBlock)
        XCTAssertThrowsError(try blockAlias.selection(rowID: blockAlias.rows[0].id))
        XCTAssertThrowsError(try make([], blocks: [block(composed), block(decomposed)]))
    }

    func testInvalidForeignFutureAndBlockOwnedSemanticMetadataNeverFallsBack() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        var blockOwned = try semantic("block-owned", anchor: anchor)
        blockOwned.blockId = "b"
        var invalid = record("invalid", block: nil)
        invalid.item.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{bad"]
        var future = record("future", block: nil)
        future.item.customMetadata = [TorahSemanticAnchorAssociation.metadataKey:
            "{\"version\":99,\"marker\":\"\(anchor.markerString)\"}"]
        let foreign = try PinkhaSemanticTextAnchor(spaceID: "other", objectID: "doc")
        var foreignRecord = record("foreign-anchor", block: nil)
        foreignRecord.item.customMetadata = [TorahSemanticAnchorAssociation.metadataKey:
            "{\"version\":1,\"marker\":\"\(foreign.markerString)\"}"]
        let projection = try Locations.Projection(input: make([blockOwned, invalid, future, foreignRecord],
                                                              blocks: [block("b", text: "original")]))
        XCTAssertEqual(projection.rows.count, 4)
        XCTAssertTrue(projection.rows.allSatisfy { $0.unavailable == .invalidAnchor && $0.blockID == nil })
        for row in projection.rows { XCTAssertThrowsError(try projection.selection(rowID: row.id)) }
    }

    func testMissingAndAmbiguousAnchorsAndRootBlockRemainUnavailable() throws {
        let missing = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let ambiguous = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let marked = try PinkhaSemanticText(text: "אב", marks: [.init(anchor: ambiguous, range: NSRange(location: 0, length: 2))])
        let records = [try semantic("missing", anchor: missing), try semantic("ambiguous", anchor: ambiguous),
                       record("root", block: "doc"), record("deleted", block: "deleted")]
        let projection = try Locations.Projection(input: make(records, blocks: [
            block("doc", text: ""), .init(id: "a", content: marked), block("gap"), .init(id: "b", content: marked)
        ]))
        XCTAssertEqual(projection.rows.map(\.unavailable), [.missingAnchor, .ambiguousAnchor, .rootBlock, .missingBlock])
        XCTAssertTrue(projection.rows.allSatisfy { !$0.canReveal })
    }

    func testSelectionRetainsCompleteOriginalRecordPayloadIncludingUnknownFieldsAndDateBits() throws {
        var original = record("link", block: "b")
        original.item.createdAt = Date(timeIntervalSinceReferenceDate: 123.25)
        original.item.updatedAt = Date(timeIntervalSinceReferenceDate: 456.5)
        original.item.providerPayload = "{\"edition\":\"original\"}"
        original.unknownFields = ["future": .string("caf\u{E9}"), "item": .string("shadow")]
        original.item.unknownFields = ["providerID": .string("shadow"), "future": .number(7)]
        let input = try make([original], blocks: [block("b")])
        let projection = try Locations.Projection(input: input)
        let selection = try projection.selection(rowID: projection.rows[0].id)
        XCTAssertEqual(try selection.resolve(current: input), "b")
        var variations: [TorahStoredAssociationRecord] = []
        var value = original; value.item.providerPayload = "{\"edition\":\"changed\"}"; variations.append(value)
        value = original; value.unknownFields["future"] = .string("cafe\u{301}"); variations.append(value)
        value = original; value.unknownFields["item"] = .string("different-shadow"); variations.append(value)
        value = original; value.item.unknownFields["providerID"] = .string("different-shadow"); variations.append(value)
        value = original; value.item.updatedAt = Date(timeIntervalSinceReferenceDate: 456.5001); variations.append(value)
        value = original; value.item.customMetadata = ["edition": "next"]; variations.append(value)
        value = original; value.item.labelHe = "another title"; variations.append(value)
        value = original; value.blockId = "c"; variations.append(value)
        for changed in variations {
            let current = try make([changed], blocks: input.blocks)
            XCTAssertFalse(try Locations.Input.sameRecords([original], [changed]))
            XCTAssertThrowsError(try selection.resolve(current: current))
        }
        XCTAssertThrowsError(try selection.resolve(current: make([], blocks: input.blocks)))
    }

    func testChangedTextOrderOrExtraSemanticMarkerRetiresTheCapturedSelection() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let marked = try PinkhaSemanticText(text: "אב", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        let record = try semantic("excerpt", anchor: anchor)
        let input = try make([record], blocks: [.init(id: "a", content: marked), block("b", text: "גד")])
        let projection = try Locations.Projection(input: input)
        let selection = try projection.selection(rowID: projection.rows[0].id)
        let changedText = try make([record], blocks: [.init(id: "a", content: marked), block("b", text: "דה")])
        XCTAssertThrowsError(try selection.resolve(current: changedText))
        let changedOrder = try make([record], blocks: [input.blocks[1], input.blocks[0]])
        XCTAssertThrowsError(try selection.resolve(current: changedOrder))
        let duplicate = try make([record], blocks: [input.blocks[0], .init(id: "b", content: marked)])
        XCTAssertThrowsError(try selection.resolve(current: duplicate))
        let other = try Locations.Input(scope: .init(spaceID: "other", objectID: "doc"),
                                         records: input.records, blocks: input.blocks)
        XCTAssertThrowsError(try selection.resolve(current: other))
    }

    func testSameCanonicalSourceAtDifferentLocationsRemainsDistinctAndExactDuplicatesAreUnavailable() throws {
        let first = record("same-id", block: "a")
        let second = record("same-id", block: "b")
        let input = try make([second, first], blocks: [block("a"), block("b")])
        let projection = try Locations.Projection(input: input)
        XCTAssertEqual(projection.rows.count, 2)
        XCTAssertEqual(projection.rows.map(\.blockID), ["a", "b"])
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 2)
        XCTAssertTrue(projection.rows.allSatisfy(\.canReveal))
        let duplicate = try Locations.Projection(input: make([first, first], blocks: input.blocks))
        XCTAssertEqual(duplicate.rows.count, 2)
        XCTAssertTrue(duplicate.rows.allSatisfy { $0.unavailable == .duplicateIdentity })
    }

    func testLoadGenerationCancellationAndForeignCompletionCannotReviveResults() throws {
        let projection = try Locations.Projection(input: make([record("id", block: "b")], blocks: [block("b")]))
        var state = Locations.LoadState()
        let first = state.begin(scope: scope)
        let second = state.begin(scope: scope)
        XCTAssertFalse(state.complete(first, projection: projection))
        XCTAssertFalse(state.fail(first))
        state.invalidate()
        XCTAssertFalse(state.complete(second, projection: projection))
        XCTAssertEqual(state.phase, .idle)
        XCTAssertNil(state.projection)
        let third = state.begin(scope: scope)
        let foreign = try Locations.Projection(input: .init(scope: .init(spaceID: "foreign", objectID: "doc"),
            records: [], blocks: []))
        XCTAssertFalse(state.complete(third, projection: foreign))
        XCTAssertTrue(state.complete(third, projection: projection))
        XCTAssertEqual(state.phase, .ready)
        XCTAssertFalse(state.complete(third, projection: projection))
        state.invalidate()
        XCTAssertNil(state.projection)
        let failed = state.begin(scope: scope)
        XCTAssertTrue(state.fail(failed))
        XCTAssertFalse(state.complete(failed, projection: projection))
        XCTAssertEqual(state.phase, .failed)
    }

    func test4096OriginalLocationsKeepAllOrderedTargetsWithoutDeduplication() throws {
        let count = 4_096
        let blocks = try (0..<count).map { try block("block-\($0)", text: "מקור \($0)") }
        let records = (0..<count).reversed().map { record("source-\($0)", block: "block-\($0)") }
        let input = try make(records, blocks: blocks)
        let projection = try Locations.Projection(input: input)
        XCTAssertEqual(projection.rows.count, count)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, count)
        XCTAssertEqual(projection.rows.map(\.nativePosition), Array(0..<count).map(Optional.some))
        for index in [0, 2_047, 4_095] {
            XCTAssertEqual(try projection.selection(rowID: projection.rows[index].id).resolve(current: input),
                           "block-\(index)")
        }
    }

    private func block(_ id: String, text: String = "קטע") throws -> PinkhaSemanticTextAnchorResolver.Block {
        .init(id: id, content: try .init(text: text))
    }

    private func record(_ id: String, block: String?) -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: scope.spaceID,
            target: block.map { .block(objectId: scope.objectID, blockId: $0) } ?? .object(objectId: scope.objectID)),
            item: .init(id: id, kind: .ref, role: .context, providerID: "original",
                        externalID: "reference", canonicalKey: "same-canonical-source", labelHe: "מקור"))
    }

    private func semantic(_ id: String, anchor: PinkhaSemanticTextAnchor) throws -> TorahStoredAssociationRecord {
        var result = record(id, block: nil)
        result.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: result.item, location: result.location)
        return result
    }

    private func make(_ records: [TorahStoredAssociationRecord],
                      blocks: [PinkhaSemanticTextAnchorResolver.Block]) throws -> Locations.Input {
        try .init(scope: scope, records: records, blocks: blocks)
    }
}
