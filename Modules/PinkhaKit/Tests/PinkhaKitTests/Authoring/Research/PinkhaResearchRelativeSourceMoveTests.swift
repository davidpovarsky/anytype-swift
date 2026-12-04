import Foundation
import XCTest
@testable import PinkhaKit
import TorahInspectorCore

/// Exercises the original repository through its existing metadata protocol.
/// Native owner, Object.Show/Undo and mounted App acceptance remain separate.
@MainActor
final class PinkhaResearchRelativeSourceMoveTests: XCTestCase {
    private typealias Move = PinkhaResearchRepository.SourceMove

    private func environment() throws -> (RelativeMoveStore, RelativeMoveAssociations, PinkhaResearchRepository) {
        let store = RelativeMoveStore()
        let associations = RelativeMoveAssociations()
        return (store, associations, try PinkhaResearchRepository(
            spaceID: "space", objectID: "doc", store: store, associations: associations))
    }

    private func seed(_ repository: PinkhaResearchRepository) async throws -> [PinkhaCollectedSource] {
        var result: [PinkhaCollectedSource] = []
        for index in 0..<4 {
            let ref = "Genesis 1:\(index + 1)"
            let association = TorahAssociationItem(
                id: ref, kind: .ref, role: .context, providerID: "sefaria",
                externalID: ref, canonicalKey: ref, labelHe: "מקור \(index + 1)", labelEn: ref)
            let excerpt = TorahSourceTransfer(providerID: "sefaria", canonicalRef: ref,
                hebrewRef: "בראשית", text: "קטע שנשמר \(index + 1) — שָׁלוֹם 😀",
                versionTitle: "מהדורה \(index + 1)", license: "CC-BY")
            let item = try PinkhaCollectedSource(association: association, excerpt: excerpt,
                permitsExcerptRetention: true, group: index == 0 || index == 3 ? "גלוי" : "מוסתר",
                collectedAt: Date(timeIntervalSince1970: Double(1_000 + index)))
            result.append(try await repository.collect(item))
        }
        return result
    }

    private func envelope(_ raw: String) throws -> [String: Any] {
        try XCTUnwrap(JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: Any])
    }

    private func encoded(_ value: [String: Any]) throws -> String {
        String(decoding: try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]), as: UTF8.self)
    }

    private func rowsByID(_ raw: String) throws -> [String: Data] {
        let rows = try XCTUnwrap(try envelope(raw)["value"] as? [[String: Any]])
        return try rows.reduce(into: [:]) { result, row in
            result[try XCTUnwrap(row["id"] as? String)] =
                try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
        }
    }

    func testVisibleNeighborMovesInBothDirectionsPreserveEveryOtherRowAndCapture() async throws {
        let cases: [(Int, Int, Move.Placement, [Int])] = [
            (3, 0, .before, [3, 0, 1, 2]),
            (0, 3, .after, [1, 2, 3, 0]),
            (0, 2, .before, [1, 0, 2, 3]),
            (3, 1, .after, [0, 1, 3, 2])
        ]
        for (source, neighbor, placement, expectedIndices) in cases {
            let (store, associations, repository) = try environment()
            let captures = try await seed(repository)
            let initialRaw = try XCTUnwrap(store.raw)
            let initialRows = try rowsByID(initialRaw)
            let canonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
            let upserts = await associations.upsertAttempts
            let writes = store.writeAttempts
            let visible = PinkhaResearchBoardProjection(spaceID: "space", sources: captures,
                questions: [], related: nil, query: "", group: "גלוי", includesResolved: false).sources
            XCTAssertEqual(visible.map(\.id), [captures[0].id, captures[3].id])

            try await repository.moveSource(.init(sourceID: captures[source].id,
                neighborID: captures[neighbor].id, placement: placement))

            let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
                store: store, associations: associations)
            let loaded = try await reopened.sources()
            XCTAssertEqual(loaded.map(\.id), expectedIndices.map { captures[$0].id })
            XCTAssertEqual(loaded.filter { $0.group == "מוסתר" }.map(\.id),
                           [captures[1].id, captures[2].id], "Hidden rows keep their relative order")
            if neighbor == 0 || neighbor == 3 {
                XCTAssertEqual(loaded.filter { $0.group == "גלוי" }.map(\.id),
                               [captures[3].id, captures[0].id], "Moving crosses the visible neighbor")
            }
            XCTAssertEqual(try rowsByID(try XCTUnwrap(store.raw)), initialRows,
                           "Only array order changes; captured editions and provenance stay intact")
            let canonicalAfter = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
            let upsertsAfter = await associations.upsertAttempts
            XCTAssertEqual(canonicalAfter, canonical)
            XCTAssertEqual(upsertsAfter, upserts, "No canonical association mutation")
            XCTAssertEqual(store.writeAttempts, writes + 1)
        }
    }

    func testQueuedIntentResolvesNeighborAfterAnotherWindowReorders() async throws {
        let (store, associations, repository) = try environment()
        let captures = try await seed(repository)
        let queued = Move(sourceID: captures[3].id, neighborID: captures[0].id, placement: .before)
        // The existing index API remains available to another caller/window.
        let other = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
            store: store, associations: associations)
        try await other.moveSource(id: captures[2].id, to: 0)
        let latest = try await other.sources()
        XCTAssertEqual(latest.map(\.id), [captures[2].id, captures[0].id, captures[1].id, captures[3].id])

        try await repository.moveSource(queued)
        let loaded = try await repository.sources()
        XCTAssertEqual(loaded.map(\.id), [captures[2].id, captures[3].id, captures[0].id, captures[1].id],
                       "Resolve the selected UUID, never reuse the former zero index")
    }

    func testMissingOrAmbiguousCapturedIdentitiesRefuseWithoutRewriting() async throws {
        for removeNeighbor in [false, true] {
            let (store, _, repository) = try environment()
            let captures = try await seed(repository)
            let move = Move(sourceID: captures[3].id, neighborID: captures[0].id, placement: .before)
            try await repository.removeSource(id: removeNeighbor ? move.neighborID : move.sourceID)
            let before = try XCTUnwrap(store.raw)
            let writes = store.writeAttempts
            do {
                try await repository.moveSource(move)
                XCTFail("A missing captured source or neighbor is not a new numeric destination")
            } catch {
                XCTAssertEqual(error as? PinkhaResearchError, .missingItem)
            }
            XCTAssertEqual(store.writeAttempts, writes)
            XCTAssertEqual(Data(try XCTUnwrap(store.raw).utf8), Data(before.utf8))
        }
        for duplicateNeighbor in [false, true] {
            let (store, _, repository) = try environment()
            let captures = try await seed(repository)
            var value = try envelope(try XCTUnwrap(store.raw))
            var rows = try XCTUnwrap(value["value"] as? [[String: Any]])
            rows.append(rows[duplicateNeighbor ? 0 : 3])
            value["value"] = rows
            store.raw = try encoded(value)
            let before = try XCTUnwrap(store.raw)
            let writes = store.writeAttempts
            do {
                try await repository.moveSource(.init(sourceID: captures[3].id,
                    neighborID: captures[0].id, placement: .before))
                XCTFail("Ambiguous UUIDs must not pick an arbitrary duplicate")
            } catch {
                XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
            }
            XCTAssertEqual(store.writeAttempts, writes)
            XCTAssertEqual(Data(try XCTUnwrap(store.raw).utf8), Data(before.utf8))
        }
    }

    func testOriginalCASRejectsConcurrentMetadataChangeAndPreservesThatWrite() async throws {
        let (store, associations, repository) = try environment()
        let captures = try await seed(repository)
        var concurrent = try envelope(try XCTUnwrap(store.raw))
        var rows = try XCTUnwrap(concurrent["value"] as? [[String: Any]])
        rows[1]["group"] = "עריכה מחלון אחר"
        concurrent["value"] = rows
        let external = try encoded(concurrent)
        store.replacementBeforeNextCAS = external
        let writes = store.writeAttempts
        let upserts = await associations.upsertAttempts
        do {
            try await repository.moveSource(.init(sourceID: captures[3].id,
                neighborID: captures[0].id, placement: .before))
            XCTFail("The existing CAS must surface a race after the fresh read")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .writeConflict)
        }
        XCTAssertEqual(store.writeAttempts, writes + 1, "One CAS attempt; no blind retry")
        XCTAssertEqual(Data(try XCTUnwrap(store.raw).utf8), Data(external.utf8))
        let afterUpserts = await associations.upsertAttempts
        XCTAssertEqual(afterUpserts, upserts)
    }

    func testUnknownMetadataIsPreservedOnNoOpAndRefusedBeforeActualReorder() async throws {
        for unknownAtRoot in [false, true] {
            let (store, _, repository) = try environment()
            let captures = try await seed(repository)
            var value = try envelope(try XCTUnwrap(store.raw))
            if unknownAtRoot {
                value["futureBasket"] = ["text": "שָׁלוֹם", "values": [1, 2]]
            } else {
                var rows = try XCTUnwrap(value["value"] as? [[String: Any]])
                rows[1]["futureCapture"] = ["text": "שָׁלוֹם", "values": [1, 2]]
                value["value"] = rows
            }
            store.raw = try encoded(value)
            let before = try XCTUnwrap(store.raw)
            let writes = store.writeAttempts
            try await repository.moveSource(.init(sourceID: captures[0].id,
                neighborID: captures[1].id, placement: .before))
            XCTAssertEqual(store.writeAttempts, writes, "An already adjacent order needs no write")
            do {
                try await repository.moveSource(.init(sourceID: captures[3].id,
                    neighborID: captures[0].id, placement: .before))
                XCTFail("The existing unknown-field guard must refuse a destructive rewrite")
            } catch {
                XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
            }
            XCTAssertEqual(store.writeAttempts, writes)
            XCTAssertEqual(Data(try XCTUnwrap(store.raw).utf8), Data(before.utf8))
        }
    }

    func testCancellationDuringReadReachesOriginalSaveGuardBeforeCAS() async throws {
        let (store, associations, repository) = try environment()
        let captures = try await seed(repository)
        let before = try XCTUnwrap(store.raw)
        let writes = store.writeAttempts
        let upserts = await associations.upsertAttempts
        let attempt = Task { @MainActor in
            store.cancelAfterNextRead = true
            do {
                try await repository.moveSource(.init(sourceID: captures[3].id,
                    neighborID: captures[0].id, placement: .before))
                XCTFail("Cancelled mutation must not reach metadata CAS")
                return false
            } catch is CancellationError {
                return true
            } catch {
                XCTFail("Unexpected error: \(error)")
                return false
            }
        }
        let cancelled = await attempt.value
        XCTAssertTrue(cancelled)
        XCTAssertFalse(Task.isCancelled)
        XCTAssertEqual(store.writeAttempts, writes)
        XCTAssertEqual(Data(try XCTUnwrap(store.raw).utf8), Data(before.utf8))
        let afterUpserts = await associations.upsertAttempts
        XCTAssertEqual(afterUpserts, upserts)
    }
}

@MainActor
private final class RelativeMoveStore: PinkhaResearchMetadataStore {
    var raw: String?
    var writeAttempts = 0
    var cancelAfterNextRead = false
    var replacementBeforeNextCAS: String?

    func read(blockID: String, key: String) async throws -> String? {
        guard blockID == "doc", key == PinkhaResearchRepository.basketKey else {
            throw PinkhaResearchError.missingBlock
        }
        if cancelAfterNextRead {
            cancelAfterNextRead = false
            withUnsafeCurrentTask { $0?.cancel() }
        }
        return raw
    }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        writeAttempts += 1
        guard blockID == "doc", key == PinkhaResearchRepository.basketKey else {
            throw PinkhaResearchError.missingBlock
        }
        if let concurrent = replacementBeforeNextCAS {
            replacementBeforeNextCAS = nil
            raw = concurrent
        }
        guard raw.map({ Data($0.utf8) }) == expected.map({ Data($0.utf8) }) else {
            throw PinkhaResearchError.writeConflict
        }
        raw = replacement
    }

    func liveBlockIDs() async throws -> Set<String> { ["doc"] }
}

private actor RelativeMoveAssociations: TorahAssociationRepository {
    var payload = TorahCanonicalAssociationsPayload(records: [])
    var count: Int { payload.records.count }
    var upsertAttempts = 0
    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        TorahCanonicalAssociationCollectionPolicy.items(in: payload,
            at: .init(spaceId: spaceId, target: .object(objectId: objectId)))
    }
    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        TorahCanonicalAssociationCollectionPolicy.items(in: payload,
            at: .init(spaceId: spaceId, target: .block(objectId: objectId, blockId: blockId)))
    }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        let result = TorahCanonicalAssociationCollectionPolicy.adding(item, to: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        upsertAttempts += 1
        let result = TorahCanonicalAssociationCollectionPolicy.upserting(item, into: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        let result = try TorahCanonicalAssociationCollectionPolicy.updating(item, in: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws {
        payload = TorahCanonicalAssociationCollectionPolicy.removing(id: associationId, from: payload,
            at: .init(spaceId: spaceId, target: target))
    }
}

