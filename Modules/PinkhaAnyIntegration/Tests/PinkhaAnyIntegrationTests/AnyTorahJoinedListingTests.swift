import Foundation
import Testing
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Public protocol/decoder orchestration controls only. These fixture DATA
/// values are not signed native evidence; the real post-compound claims,
/// target/SSE and reader ACL gates are owned by the native acceptance cohort.
@Suite("Complete joined Torah listing capture")
struct AnyTorahJoinedListingTests {
    @Test func movingReadinessRetriesWholeCaptureBeforePublishingCanonicalRecords() async throws {
        let first = try joinedOperation("1", itemID: "first")
        // Context links share semantic identity by source, regardless of item ID.
        // This retry control needs two distinct original canonical sources.
        let secondItem = TorahAssociationItem(id: "second", kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis.1.2", canonicalKey: "Genesis 1:2", labelHe: "בראשית")
        let secondPayload = try TorahAssociationPayloadCodec().encodeCanonicalDocument(.init(records: [
            .init(location: .init(spaceId: "space", target: .object(objectId: "document")), item: secondItem)
        ]))
        let second = try AnyTorahOperation(operationID: String(repeating: "2", count: 32),
            spaceID: "space", authorID: "account", kind: .add, targetObjectID: "document",
            providerID: secondItem.providerID, canonicalRef: secondItem.canonicalKey, payload: secondPayload)
        let store = JoinedListingStore(try [joinedSnapshot("a", [first]),
            joinedSnapshot("b", [first, second]), joinedSnapshot("b", [first, second]),
            joinedSnapshot("b", [first, second])])
        let quote = JoinedQuoteReader()
        let repository = try joinedRepository(store, quote)
        let result = try await repository.associationListing(objectID: "document", spaceID: "space")
        #expect(Set(try result.canonicalRecordsForLegacyConsumer().map(\.item.id)) == ["first", "second"])
        #expect(result.canonicalReadinessGeneration == String(repeating: "b", count: 64))
        #expect(await quote.reads == 2)
        #expect(await store.globalReads == 0)
    }

    @Test func continuouslyMovingReadinessRefusesInsteadOfReturningPartialOrPolling() async throws {
        let store = JoinedListingStore(try ["a", "b", "c", "d", "e", "f"].map { try joinedSnapshot($0, []) })
        let quote = JoinedQuoteReader()
        let repository = try joinedRepository(store, quote)
        await #expect(throws: AnyTorahQuoteError.staleInput) {
            try await repository.associationListing(objectID: "document", spaceID: "space")
        }
        #expect(await store.reads == 6)
        #expect(await quote.reads == 3)
        #expect(await store.globalReads == 0)
    }

    @Test func sameReadinessWithDifferentOriginalClosureIsRejected() async throws {
        let first = try joinedOperation("1", itemID: "first")
        let second = try joinedOperation("2", itemID: "second")
        let store = JoinedListingStore(try [joinedSnapshot("a", [first]), joinedSnapshot("a", [first, second])])
        let repository = try joinedRepository(store, JoinedQuoteReader())
        await #expect(throws: AnyLiveQueryError.invalidSequence("native readiness reused for different object closure")) {
            try await repository.associationListing(objectID: "document", spaceID: "space")
        }
    }

    @Test func incompleteCompoundReadCannotBecomeCanonicalOnlySuccess() async throws {
        let store = JoinedListingStore(try [joinedSnapshot("a", [joinedOperation("1", itemID: "first")])])
        let quote = JoinedQuoteReader(refuses: true)
        let repository = try joinedRepository(store, quote)
        await #expect(throws: AnyTorahQuoteError.incompleteClosure) {
            try await repository.associationListing(objectID: "document", spaceID: "space")
        }
        #expect(await store.reads == 1)
        #expect(await store.globalReads == 0)
    }
}

private func joinedRepository(_ store: JoinedListingStore, _ quote: JoinedQuoteReader) throws
    -> AnyTorahAssociationRepository {
    try .init(workspace: store.workspace, store: store, access: JoinedListingAccess(), documentQuotes: quote)
}

private func joinedOperation(_ id: String, itemID: String) throws -> AnyTorahOperation {
    let item = TorahAssociationItem(id: itemID, kind: .ref, role: .context, providerID: "sefaria",
        externalID: "Genesis.1.1", canonicalKey: "Genesis 1:1", labelHe: "בראשית")
    let bytes = try TorahAssociationPayloadCodec().encodeCanonicalDocument(.init(records: [
        .init(location: .init(spaceId: "space", target: .object(objectId: "document")), item: item)
    ]))
    return try .init(operationID: String(repeating: id, count: 32), spaceID: "space", authorID: "account",
        kind: .add, targetObjectID: "document", providerID: item.providerID,
        canonicalRef: item.canonicalKey, payload: bytes)
}

private func joinedSnapshot(_ generation: String, _ operations: [AnyTorahOperation]) throws
    -> AnyGuardedTorahObjectSnapshot {
    let records = operations.map { operation -> AnyJSON in
        var fields = operation.fields.object!
        fields["id"] = .string(operation.recordID); fields["creator"] = .string(operation.authorID)
        fields["nativeChangeId"] = .string("fixture-change"); fields["nativeACLHeadId"] = .string("fixture-acl")
        return .object(fields)
    }
    // Decode through the existing original complete-object contract. No
    // alternate fold/parser or fabricated compound receipt is used here.
    return try .init(response: .object([
        "contract": .string("pinkha-torah-native-v1"), "scope": .string("object-logical-closure"),
        "version": .integer(1), "spaceId": .string("space"), "rootObjectId": .string("root"),
        "dataset": .string("pinkha_torah_claims_v1"), "targetObjectId": .string("document"),
        "complete": .bool(true), "limit": .integer(10_000), "records": .array(records),
        "reachableClaimBlockIds": .array([]),
        "readiness": .object(["version": .integer(1), "state": .string("ready-local-snapshot"),
                              "generation": .string(String(repeating: generation, count: 64))])
    ]), expectedSpaceID: "space", expectedRootObjectID: "root", expectedObjectID: "document")
}

private actor JoinedListingStore: AnyTorahObjectOperationReading {
    nonisolated let workspace = try! AnyTorahWorkspace(accountID: "account", spaceID: "space")
    private var snapshots: [AnyGuardedTorahObjectSnapshot]
    private(set) var reads = 0
    private(set) var globalReads = 0
    init(_ snapshots: [AnyGuardedTorahObjectSnapshot]) { self.snapshots = snapshots }
    func objectSnapshot(objectID: String, limit: Int) throws -> AnyGuardedTorahObjectSnapshot {
        reads += 1
        guard objectID == "document", limit == 10_000, !snapshots.isEmpty else { throw AnyEngineError.readLimit }
        return snapshots.removeFirst()
    }
    func snapshot() throws -> AnyTorahProjection { globalReads += 1; throw AnyEngineError.readLimit }
    func append(_ operation: AnyTorahOperation, authorize: @escaping @Sendable () async throws -> Void) throws {
        throw AnyEngineError.unverifiedWrite
    }
}

private actor JoinedQuoteReader: AnyTorahDocumentQuoteReading {
    nonisolated let workspace = try! AnyTorahWorkspace(accountID: "account", spaceID: "space")
    private let refuses: Bool
    private(set) var reads = 0
    init(refuses: Bool = false) { self.refuses = refuses }
    func readQuoteAssociations(objectID: String) throws -> AnyTorahDocumentQuoteObservation {
        reads += 1
        if refuses { throw AnyTorahQuoteError.incompleteClosure }
        return .canonicalOnly(native: .object(["managedPlaintext": .bool(false),
            "spaceId": .string("space"), "objectId": .string(objectID)]))
    }
}

private struct JoinedListingAccess: AnyTorahTargetAccess {
    let workspace = try! AnyTorahWorkspace(accountID: "account", spaceID: "space")
    func validate(_ target: TorahAssociationTarget, intent: AnyTorahTargetIntent) throws {
        guard target == .object(objectId: "document") else { throw TorahAssociationRepositoryError.targetNotFound }
    }
}

/// Ordinary imports above ensure that a consumer can call the additive
/// awaited API without @testable, an Engine implementation type or a new owner.
private func externalJoinedObserverCompileFixture(
    repository: AnyTorahAssociationRepository, stream: AnyStreamSession,
    callback: @escaping @Sendable (AnyTorahAssociationListingObservation) async throws -> Void
) async throws {
    try await repository.observeAssociationListings(objectID: "document", spaceID: "space",
        session: stream, onChange: callback)
}
