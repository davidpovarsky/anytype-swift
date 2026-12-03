import Foundation
import Testing
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Ordinary imports exercise the actual public repository adapter. The native
/// compound DTOs are genuine exported DATA; the canonical operation/protocol
/// collaborators below are explicitly synthetic orchestration controls. They
/// do not establish a managed class, account permission, SSE or native ACK.
@Suite("Tagged Torah carrier compatibility")
struct AnyTorahTaggedListingTests {
    @Test func taggedListingPreservesAllCarriersAndRefusesLegacyReadAndMutation() async throws {
        let corpus = try NativeTorahVectorCorpus()
        let capture = try corpus.value("capture")
        let binding = try #require(capture["Binding"])
        let workspace = try AnyTorahWorkspace(accountID: binding.requireString("AccountID"),
            spaceID: binding.requireString("SpaceID"))
        let objectID = try binding.requireString("ObjectID")
        let collision = try AnyTorahQuoteNativeRead(native: corpus.value("collisionRead"))
        let blocks = try #require(collision.editor["Blocks"]?.array)
        let snapshot = try AnyTorahDocumentQuoteSnapshot(workspace: workspace, objectID: objectID,
            native: collision, reachableBlockIDs: blocks.map { try $0.requireString("ID") })
        let item = TorahAssociationItem(id: "synthetic-canonical-item", kind: .ref, role: .context,
            providerID: "sefaria", externalID: "Genesis.1.1", canonicalKey: "Genesis 1:1", labelHe: "בראשית")
        let payload = try TorahAssociationPayloadCodec().encodeCanonicalDocument(.init(records: [
            .init(location: .init(spaceId: workspace.spaceID, target: .object(objectId: objectID)), item: item)
        ]))
        let canonicalOperation = try AnyTorahOperation(operationID: String(repeating: "1", count: 32),
            spaceID: workspace.spaceID, authorID: workspace.accountID, kind: .add,
            targetObjectID: objectID, providerID: item.providerID, canonicalRef: item.canonicalKey, payload: payload)
        let original = try taggedCanonicalSnapshot(workspace: workspace, objectID: objectID, operation: canonicalOperation)
        let store = TaggedCanonicalStore(workspace: workspace, objectID: objectID, original: original)
        let access = TaggedCanonicalAccess(workspace: workspace, objectID: objectID)
        let repository = try AnyTorahAssociationRepository(workspace: workspace, store: store, access: access,
            documentQuotes: TaggedQuoteReader(workspace: workspace, objectID: objectID, observation: .structural(snapshot)))

        let listing = try await repository.associationListing(objectID: objectID, spaceID: workspace.spaceID)
        var canonical: [TorahStoredAssociationRecord] = []
        var compounds: [AnyTorahStructuralQuoteAssociation] = []
        for entry in listing.entries {
            switch entry {
            case .canonicalBundleV1(let value): canonical.append(value)
            case .documentStructuralQuoteV1(let value): compounds.append(value)
            }
        }
        #expect(canonical.count == 1)
        let originalCanonicalRecord = try #require(canonical.first)
        #expect(originalCanonicalRecord.item == item)
        #expect(compounds.count == 3)
        #expect(Set(compounds.map { Data($0.effect.changeID.utf8) }) == Set(collision.effects.map { Data($0.changeID.utf8) }))
        #expect(listing.canonicalReadinessGeneration == original.readinessGeneration)
        #expect(listing.canonicalProjection == original.projection)
        for compound in compounds {
            let native = try #require(collision.effects.first { $0.changeID.utf8.elementsEqual(compound.effect.changeID.utf8) })
            #expect(try torahVectorJSONBytes(compound.effect.original) == torahVectorJSONBytes(native.original))
            #expect(compound.effect.sourceCaptureBytes == native.sourceCaptureBytes)
            #expect(compound.effect.source.originalCarrier == native.source.originalCarrier)
            #expect(compound.effect.source.originalAnchorCapture == native.source.originalAnchorCapture)
            #expect(compound.effect.source.annotation == nil)
            #expect(compound.effect.operationID.utf8.count == 64)
            #expect(!compound.isCurrentlyReachable)
            #expect(compound.effect.currentOutcome.status == .conflict)
            #expect(compound.effect.currentTargetState == .notApplied)
            // The native fixture deliberately retains an original opaque
            // Otzaria ActionTextRef. There is no substitute provider parser.
            switch compound.display {
            case .unsupported: break
            case .pinkha: Issue.record("An opaque non-Pinkha carrier must not become a canonical/display payload")
            }
        }
        #expect(canonicalOperation.operationID.utf8.count == 32,
            "The original canonical operation domain must remain distinct from structural op64")
        #expect(throws: AnyTorahQuoteError.unsupportedSourceProjection) {
            try listing.canonicalRecordsForLegacyConsumer()
        }
        await #expect(throws: AnyTorahQuoteError.unsupportedSourceProjection) {
            try await repository.listDocumentAssociations(objectId: objectID, spaceId: workspace.spaceID)
        }
        await #expect(throws: AnyTorahQuoteError.compoundMutationUnsupported) {
            try await repository.updateAssociation(item, target: .object(objectId: objectID), spaceId: workspace.spaceID)
        }
        await #expect(throws: AnyTorahQuoteError.compoundMutationUnsupported) {
            try await repository.removeAssociation(associationId: item.id,
                target: .object(objectId: objectID), spaceId: workspace.spaceID)
        }
        #expect(await store.appendAttempts == 0, "Legacy refusal must happen before a canonical append")

        // Original canonical-only DATA control, using the unchanged public
        // initializer. No compound is cast to a canonical record or exported.
        let canonicalOnly = try AnyTorahAssociationRepository(workspace: workspace, store: store, access: access)
        let originalItems = try await canonicalOnly.listDocumentAssociations(objectId: objectID, spaceId: workspace.spaceID)
        #expect(originalItems == [item])
        #expect(await store.appendAttempts == 0)
        let observedCanonical = try AnyTorahAssociationRepository(workspace: workspace, store: store, access: access,
            documentQuotes: TaggedQuoteReader(workspace: workspace, objectID: objectID,
                observation: .canonicalOnly(native: .object(["managedPlaintext": .bool(false),
                    "spaceId": .string(workspace.spaceID), "objectId": .string(objectID)]))))
        let only = try await observedCanonical.associationListing(objectID: objectID, spaceID: workspace.spaceID)
        #expect(try only.canonicalRecordsForLegacyConsumer().map(\.item) == [item])
    }
}

private func taggedCanonicalSnapshot(workspace: AnyTorahWorkspace, objectID: String,
                                     operation: AnyTorahOperation) throws -> AnyGuardedTorahObjectSnapshot {
    var fields = try #require(operation.fields.object)
    fields["id"] = .string(operation.recordID)
    fields["creator"] = .string(operation.authorID)
    fields["nativeChangeId"] = .string("synthetic-canonical-change-data")
    fields["nativeACLHeadId"] = .string("synthetic-canonical-acl-data")
    return try .init(response: .object([
        "contract": .string("pinkha-torah-native-v1"), "scope": .string("object-logical-closure"),
        "version": .integer(1), "spaceId": .string(workspace.spaceID), "rootObjectId": .string("synthetic-canonical-root-data"),
        "dataset": .string("pinkha_torah_claims_v1"), "targetObjectId": .string(objectID),
        "complete": .bool(true), "limit": .integer(10_000), "records": .array([.object(fields)]),
        "reachableClaimBlockIds": .array([]),
        "readiness": .object(["version": .integer(1), "state": .string("ready-local-snapshot"),
            "generation": .string(String(repeating: "a", count: 64))])
    ]), expectedSpaceID: workspace.spaceID, expectedRootObjectID: "synthetic-canonical-root-data", expectedObjectID: objectID)
}

private actor TaggedCanonicalStore: AnyTorahObjectOperationReading {
    nonisolated let workspace: AnyTorahWorkspace
    private let objectID: String
    private let original: AnyGuardedTorahObjectSnapshot
    private(set) var appendAttempts = 0
    init(workspace: AnyTorahWorkspace, objectID: String, original: AnyGuardedTorahObjectSnapshot) {
        self.workspace = workspace; self.objectID = objectID; self.original = original
    }
    func objectSnapshot(objectID: String, limit: Int) throws -> AnyGuardedTorahObjectSnapshot {
        guard objectID.utf8.elementsEqual(self.objectID.utf8), limit == 10_000 else { throw AnyEngineError.readLimit }
        return original
    }
    func snapshot() -> AnyTorahProjection { original.projection }
    func append(_ operation: AnyTorahOperation, authorize: @escaping @Sendable () async throws -> Void) throws {
        appendAttempts += 1
        throw AnyEngineError.unverifiedWrite
    }
}

private struct TaggedQuoteReader: AnyTorahDocumentQuoteReading {
    let workspace: AnyTorahWorkspace
    let objectID: String
    let observation: AnyTorahDocumentQuoteObservation
    func readQuoteAssociations(objectID: String) throws -> AnyTorahDocumentQuoteObservation {
        guard objectID.utf8.elementsEqual(self.objectID.utf8) else { throw AnyTorahQuoteError.wrongScope }
        return observation
    }
}

private struct TaggedCanonicalAccess: AnyTorahTargetAccess {
    let workspace: AnyTorahWorkspace
    let objectID: String
    func validate(_ target: TorahAssociationTarget, intent: AnyTorahTargetIntent) throws {
        guard target == .object(objectId: objectID) else { throw TorahAssociationRepositoryError.targetNotFound }
    }
}
