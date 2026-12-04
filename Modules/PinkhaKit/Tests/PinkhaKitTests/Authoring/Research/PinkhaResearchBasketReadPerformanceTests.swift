import Foundation
import CryptoKit
import XCTest
@testable import PinkhaKit
import TorahInspectorCore

/// Baseline and exact-preservation controls for the ORIGINAL repository's public
/// read. The fixed metadata/canonical inputs below are component fixtures, not
/// native owners, backend stores, provider observations or storage-capacity proof.
@MainActor
final class PinkhaResearchBasketReadPerformanceTests: XCTestCase {
    func testReadCostAt512And2048OriginalBasketRows() async throws {
        for count in [512, 2_048] {
            let canonical = (0..<count).map { association("id-\($0)", reference: "Fixture reference \($0)") }
            let expected = try canonical.enumerated().map { index, item in
                try collected(index, item: item, group: "קבוצה \(index % 7)")
            }
            let raw = try metadata(expected.map { try row($0, unknown: true) })
            let fixture = try environment(raw: raw, canonical: canonical)
            let expectedBytes = try encoded(expected)
            let expectedDigest = digest(expectedBytes)
            let before = Data(raw.utf8)

            // Three recorded samples at each bounded size. Output validation
            // and digest construction are outside the measured public read.
            for sample in 1...3 {
                let started = ProcessInfo.processInfo.systemUptime
                let result = try await fixture.repository.sources()
                let elapsed = ProcessInfo.processInfo.systemUptime - started
                XCTAssertEqual(result.count, count)
                XCTAssertEqual(try encoded(result), expectedBytes)
                try metric([
                    "rows": count, "canonicalRows": canonical.count, "sample": sample,
                    "metadataUTF8Bytes": before.count, "elapsedSeconds": elapsed,
                    "outputRows": result.count, "outputSHA256": expectedDigest
                ])
            }

            await assertReadOnly(fixture, metadataReads: 3, associationReads: 3)
            XCTAssertEqual(fixture.metadata.raw.map { Data($0.utf8) }, before)
        }
    }

    func testFirstMatchMissingAndRepeatedRowsPreserveExactPayload() async throws {
        let composed = "relation-\u{00e9}"
        let decomposed = "relation-e\u{0301}"
        XCTAssertEqual(composed, decomposed, "Preserve the original Swift String equality contract")
        XCTAssertNotEqual(Data(composed.utf8), Data(decomposed.utf8))

        // Reuse the exact retained public capture; no new provider request or
        // source-context synthesis is involved in this new lookup control.
        let fixtureName = "PinkhaSefariaGenesis126Miqra20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: fixtureName, withExtension: "json")
            ?? Bundle.module.url(forResource: fixtureName, withExtension: "json", subdirectory: "Fixtures"))
        let capturedBytes = try Data(contentsOf: url)
        XCTAssertEqual(digest(capturedBytes), "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114")
        let excerpt = try JSONDecoder().decode(CapturedFixture.self, from: capturedBytes).transfer
        XCTAssertNotNil(excerpt.sourceContext)
        var first = TorahAssociationItem(id: composed, kind: .ref, role: .context,
            providerID: excerpt.providerID, externalID: excerpt.canonicalRef,
            canonicalKey: excerpt.canonicalRef, labelHe: "תווית מקורית e\u{0301}",
            labelEn: excerpt.canonicalRef)
        first.providerPayload = "original opaque payload 😀"
        first.customMetadata = ["fixtureMetadata": "נשמר"]
        first.unknownFields["futureFixtureField"] = .string("first payload")
        var later = first
        later.id = decomposed
        later.labelHe = "later duplicate must not replace the first"
        later.providerPayload = "later payload"
        later.unknownFields["futureFixtureField"] = .string("later payload")
        let other = association("other", reference: "Fixture reference other")
        let a = try collected(1, item: other, group: "ראשון")
        let b = try collected(2, item: first, group: "קבוצה", excerpt: excerpt)
        let c = try collected(3, item: first, group: "")
        var bRow = try row(b, associationID: decomposed, unknown: true)
        bRow["futureFixturePayload"] = ["doNotRewrite": "raw metadata survives"]
        let missing = try row(collected(4, item: association("missing", reference: "Fixture missing")))
        // The duplicate stored UUID is intentionally retained by the read.
        let raw = try metadata([try row(a), bRow, missing, try row(c), bRow])
        let fixture = try environment(raw: raw, canonical: [first, later, other])
        let result = try await fixture.repository.sources()

        XCTAssertEqual(try encoded(result), try encoded([a, b, c, b]))
        XCTAssertEqual(result.map(\.id), [a.id, b.id, c.id, b.id])
        XCTAssertEqual(Data(try XCTUnwrap(result[1].association.providerPayload).utf8),
                       Data("original opaque payload 😀".utf8))
        XCTAssertEqual(result[1].association.unknownFields["futureFixtureField"], .string("first payload"))
        XCTAssertEqual(try encoded(XCTUnwrap(result[1].excerpt)), try encoded(excerpt))
        XCTAssertEqual(fixture.metadata.raw.map { Data($0.utf8) }, Data(raw.utf8))
        await assertReadOnly(fixture, metadataReads: 1, associationReads: 1)
    }

    func testOnlyFirstMatchingCanonicalItemIsValidated() async throws {
        let valid = association("match", reference: "Fixture valid")
        let expected = try collected(1, item: valid)
        let raw = try metadata([try row(expected)])
        let invalidFirst = TorahAssociationItem(id: valid.id, kind: .topic, role: .context,
            providerID: valid.providerID, externalID: valid.externalID, canonicalKey: valid.canonicalKey,
            labelHe: "not a source reference", labelEn: "")
        let refusing = try environment(raw: raw, canonical: [invalidFirst, valid])
        do {
            _ = try await refusing.repository.sources()
            XCTFail("A later valid duplicate must not replace the original first match")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .invalidSource)
        }
        await assertReadOnly(refusing, metadataReads: 1, associationReads: 1)

        var unused = invalidFirst
        unused.id = "not-referenced"
        let accepted = try environment(raw: raw, canonical: [unused, valid])
        let result = try await accepted.repository.sources()
        XCTAssertEqual(try encoded(result), try encoded([expected]))
        await assertReadOnly(accepted, metadataReads: 1, associationReads: 1)
    }

    func testMetadataErrorPrecedenceAndAcceptedEmptySnapshotDoNotWrite() async throws {
        let denied = try environment(raw: nil, canonical: [], metadataError: .metadataUnavailable,
                                     associationError: .associationsUnavailable)
        do {
            _ = try await denied.repository.sources()
            XCTFail("A metadata read error must be returned before asking for associations")
        } catch {
            XCTAssertEqual(error as? FixtureFailure, .metadataUnavailable)
        }
        await assertReadOnly(denied, metadataReads: 1, associationReads: 0)

        let unsupported = try environment(raw: "{\"version\":2,\"value\":[]}", canonical: [],
                                          associationError: .associationsUnavailable)
        do {
            _ = try await unsupported.repository.sources()
            XCTFail("Unsupported metadata must remain the first error")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .unsupportedVersion(2))
        }
        await assertReadOnly(unsupported, metadataReads: 1, associationReads: 0)

        let unavailable = try environment(raw: nil, canonical: [], associationError: .associationsUnavailable)
        do {
            _ = try await unavailable.repository.sources()
            XCTFail("An empty basket does not waive the original canonical read")
        } catch {
            XCTAssertEqual(error as? FixtureFailure, .associationsUnavailable)
        }
        await assertReadOnly(unavailable, metadataReads: 1, associationReads: 1)

        let raw = try metadata([])
        let empty = try environment(raw: raw, canonical: [])
        let result = try await empty.repository.sources()
        XCTAssertTrue(result.isEmpty)
        XCTAssertEqual(empty.metadata.raw, raw)
        await assertReadOnly(empty, metadataReads: 1, associationReads: 1)
    }

    private func association(_ id: String, reference: String) -> TorahAssociationItem {
        var item = TorahAssociationItem(id: id, kind: .ref, role: .context,
            providerID: "fixture-provider", externalID: reference, canonicalKey: reference,
            labelHe: "מקור בדיקה \(id)", labelEn: reference,
            createdAt: Date(timeIntervalSinceReferenceDate: 12))
        item.unknownFields["fixtureFutureField"] = .string("preserved \(id)")
        return item
    }

    private func collected(_ index: Int, item: TorahAssociationItem, group: String = "",
                           excerpt: TorahSourceTransfer? = nil) throws -> PinkhaCollectedSource {
        let id = try XCTUnwrap(UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", index + 1)))
        return try PinkhaCollectedSource(id: id, association: item, excerpt: excerpt,
            permitsExcerptRetention: excerpt != nil, group: group,
            collectedAt: Date(timeIntervalSinceReferenceDate: 10_000 + Double(index)))
    }

    /// The actual version-one metadata shape accepted by the original decoder.
    /// Optional fields are encoded from the ORIGINAL transfer/context models.
    private func row(_ source: PinkhaCollectedSource, associationID: String? = nil,
                     unknown: Bool = false) throws -> [String: Any] {
        var value: [String: Any] = [
            "id": source.id.uuidString, "associationID": associationID ?? source.association.id,
            "group": source.group, "collectedAt": source.collectedAt.timeIntervalSinceReferenceDate
        ]
        if let excerpt = source.excerpt {
            value["excerpt"] = try JSONSerialization.jsonObject(with: encoded(excerpt))
        }
        if let context = source.sourceContext {
            value["sourceContext"] = try JSONSerialization.jsonObject(with: encoded(context))
        }
        if unknown { value["futureFixturePayload"] = ["retained": "e\u{0301} 😀"] }
        return value
    }

    private func metadata(_ rows: [[String: Any]]) throws -> String {
        String(decoding: try JSONSerialization.data(withJSONObject: ["version": 1, "value": rows],
                                                    options: [.sortedKeys]), as: UTF8.self)
    }

    private func encoded<Value: Encodable>(_ value: Value) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private func digest(_ bytes: Data) -> String {
        SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }

    private func metric(_ value: [String: Any]) throws {
        let bytes = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
        print("PINKHA_BASKET_READ_METRIC " + String(decoding: bytes, as: UTF8.self))
    }

    private func environment(raw: String?, canonical: [TorahAssociationItem],
                             metadataError: FixtureFailure? = nil,
                             associationError: FixtureFailure? = nil) throws -> ReadFixture {
        let metadata = ReadMetadata(raw: raw, error: metadataError)
        let associations = ReadAssociations(items: canonical, error: associationError)
        let repository = try PinkhaResearchRepository(spaceID: "fixture-space", objectID: "fixture-document",
                                                       store: metadata, associations: associations)
        return ReadFixture(metadata: metadata, associations: associations, repository: repository)
    }

    private func assertReadOnly(_ fixture: ReadFixture, metadataReads: Int, associationReads: Int,
                                file: StaticString = #filePath, line: UInt = #line) async {
        let counts = await fixture.associations.counts()
        XCTAssertEqual(fixture.metadata.reads, metadataReads, file: file, line: line)
        XCTAssertEqual(fixture.metadata.writes, 0, file: file, line: line)
        XCTAssertEqual(fixture.metadata.blockReads, 0, file: file, line: line)
        XCTAssertEqual(counts.documentReads, associationReads, file: file, line: line)
        XCTAssertEqual(counts.blockReads, 0, file: file, line: line)
        XCTAssertEqual(counts.writes, 0, file: file, line: line)
    }

    private struct CapturedFixture: Decodable {
        let transfer: TorahSourceTransfer
    }

    private struct ReadFixture {
        let metadata: ReadMetadata
        let associations: ReadAssociations
        let repository: PinkhaResearchRepository
    }

    private enum FixtureFailure: Error, Sendable, Equatable {
        case metadataUnavailable, associationsUnavailable, unexpectedScope
        case unexpectedWrite, unexpectedBlockRead
    }

    /// Supplies a fixed serialized input and counts calls to the existing
    /// protocol. Every attempted write fails; this is not a native store.
    @MainActor
    private final class ReadMetadata: PinkhaResearchMetadataStore {
        let raw: String?
        let error: FixtureFailure?
        private(set) var reads = 0
        private(set) var writes = 0
        private(set) var blockReads = 0

        init(raw: String?, error: FixtureFailure?) { self.raw = raw; self.error = error }

        func read(blockID: String, key: String) async throws -> String? {
            reads += 1
            guard blockID == "fixture-document", key == PinkhaResearchRepository.basketKey else {
                throw FixtureFailure.unexpectedScope
            }
            if let error { throw error }
            return raw
        }

        func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
            writes += 1
            throw FixtureFailure.unexpectedWrite
        }

        func liveBlockIDs() async throws -> Set<String> {
            blockReads += 1
            throw FixtureFailure.unexpectedBlockRead
        }
    }

    /// Fixed canonical results at the original repository protocol boundary.
    /// No producer/permission/persistence capability is simulated or accepted.
    private actor ReadAssociations: TorahAssociationRepository {
        private let items: [TorahAssociationItem]
        private let error: FixtureFailure?
        private var documentReads = 0
        private var blockReads = 0
        private var writes = 0

        init(items: [TorahAssociationItem], error: FixtureFailure?) {
            self.items = items
            self.error = error
        }

        func counts() -> (documentReads: Int, blockReads: Int, writes: Int) {
            (documentReads, blockReads, writes)
        }

        func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] {
            documentReads += 1
            guard objectId == "fixture-document", spaceId == "fixture-space" else {
                throw FixtureFailure.unexpectedScope
            }
            if let error { throw error }
            return items
        }

        func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] {
            blockReads += 1
            throw FixtureFailure.unexpectedBlockRead
        }

        func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                            spaceId: String) async throws -> TorahAssociationItem {
            writes += 1
            throw FixtureFailure.unexpectedWrite
        }

        func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                               spaceId: String) async throws -> TorahAssociationItem {
            writes += 1
            throw FixtureFailure.unexpectedWrite
        }

        func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                               spaceId: String) async throws -> TorahAssociationItem {
            writes += 1
            throw FixtureFailure.unexpectedWrite
        }

        func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws {
            writes += 1
            throw FixtureFailure.unexpectedWrite
        }
    }
}
