import Foundation
import Testing
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Genuine exported native carrier DATA, with explicitly controlled canonical
/// operation/access collaborators. This is consumer projection evidence, not
/// a native index, signed write, current ACL, or application acceptance.
@MainActor @Suite("Space Notes retain original tagged document carriers")
struct AnyTorahNativeNoteListingTests {
    @Test func canonicalNoteRemainsReadableWhenItsDocumentContainsNativeCarriers() async throws {
        let fixture = try NativeNotesFixture()
        let result = try await fixture.service.spaceNotes(
            documents: [fixture.row], sourceIdentity: fixture.identity)
        let note = try #require(result.first)
        #expect(result.count == 1)
        #expect(note.document.objectID == fixture.objectID)
        #expect(note.sourceAssociations == [fixture.item])
        #expect(note.isUnversioned)
        #expect(!note.canUnlink, "A legacy canonical mutation must not edit a compound-bearing document")
        #expect(await fixture.store.appendAttempts == 0)
    }
}

/// Explicit source-derived DTO/protocol controls. No native export, signed
/// operation, installed corpus, real ACL or runtime receipt is manufactured.
@MainActor @Suite("Tagged Notes consumer orchestration controls")
struct AnyTorahTaggedNoteControlsTests {
    @Test func originalTaggedListingKeepsCanonicalNoteReadableAndReadOnly() async throws {
        let fixture = try controlledNotesFixture()
        let notes = try await fixture.service.spaceNotes(
            documents: [fixture.row], sourceIdentity: fixture.identity)
        let note = try #require(notes.first)
        #expect(notes.count == 1)
        #expect(note.sourceAssociations == [fixture.item])
        #expect(!note.canUnlink)
        let listing = try #require(note.nativeListing)
        guard case .structural(let retained) = listing.compoundObservation else {
            Issue.record("The original native observation must remain tagged"); return
        }
        #expect(try torahVectorJSONBytes(retained.native.original) == torahVectorJSONBytes(fixture.native.original))
        #expect(listing.entries.count == 2)
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            try await fixture.service.unlinkSpaceNote(note, sourceIdentity: fixture.identity)
        }
        #expect(await fixture.store.appendAttempts == 0)
    }

    @Test func quoteKeepsExactNativeBlockAndCarrierWithoutCanonicalMutationIdentity() async throws {
        let fixture = try controlledNotesFixture()
        let blockID = try #require(fixture.native.effects.first).finalBlockID
        let row = TorahSpaceNoteCandidate(id: "admitted-block", spaceID: fixture.workspace.spaceID,
            objectID: fixture.objectID, title: "Original block note", sourceReference: "Genesis 1:1",
            kind: .note, blockID: blockID, canUnlink: true)
        let exact = try TorahNoteSourceIdentity(source: .init(providerID: "sefaria",
            stableBookID: "Genesis", editionID: "current-edition", canonicalRef: "Genesis 1:1"))
        let result = try await fixture.service.spaceNotes(documents: [row], sourceIdentity: exact)
        let note = try #require(result.first)
        #expect(note.document.blockID == blockID)
        #expect(note.sourceAssociations.isEmpty)
        #expect(note.structuralQuotes.count == 1)
        #expect(note.isUnversioned, "A source payload without edition metadata cannot acquire the current edition")
        #expect(!note.canUnlink)
        let retained = try #require(note.structuralQuotes.first)
        let original = try #require(fixture.native.effects.first)
        #expect(retained.effect.sourceCaptureBytes == original.sourceCaptureBytes)
        #expect(retained.effect.source.originalCarrier == original.source.originalCarrier)
        #expect(try torahVectorJSONBytes(retained.effect.original) == torahVectorJSONBytes(original.original))
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            try await fixture.service.unlinkSpaceNote(note, sourceIdentity: exact)
        }
        #expect(await fixture.store.appendAttempts == 0)
    }

    @Test func inactiveQuoteCannotReappearThroughCanonicalObjectSource() async throws {
        let fixture = try controlledNotesFixture(active: false)
        let blockID = try #require(fixture.native.effects.first).finalBlockID
        let row = TorahSpaceNoteCandidate(id: "stale-block", spaceID: fixture.workspace.spaceID,
            objectID: fixture.objectID, title: "Inactive quote", sourceReference: "Genesis 1:1",
            kind: .note, blockID: blockID)
        #expect(try await fixture.service.spaceNotes(documents: [row], sourceIdentity: fixture.identity).isEmpty)
    }

    @Test func activeQuoteWithoutCurrentNativeReachabilityIsRefused() async throws {
        let fixture = try controlledNotesFixture(reachable: false)
        await #expect(throws: AnyTorahQuoteError.staleInput) {
            try await fixture.service.spaceNotes(documents: [fixture.row], sourceIdentity: fixture.identity)
        }
    }

    @Test func opaqueProviderSourceCannotBecomeGuessedIdentityOrEmptySuccess() async throws {
        let fixture = try controlledNotesFixture(opaque: true)
        let blockID = try #require(fixture.native.effects.first).finalBlockID
        let row = TorahSpaceNoteCandidate(id: "opaque-block", spaceID: fixture.workspace.spaceID,
            objectID: fixture.objectID, title: "Opaque source", sourceReference: "Genesis 1:1",
            kind: .note, blockID: blockID)
        await #expect(throws: AnyTorahQuoteError.unsupportedSourceProjection) {
            try await fixture.service.spaceNotes(documents: [row], sourceIdentity: fixture.identity)
        }
    }

    @Test func freshCanonicalRemovalCannotUsePreviousTaggedResult() async throws {
        let fixture = try controlledNotesFixture()
        #expect(try await fixture.service.spaceNotes(documents: [fixture.row], sourceIdentity: fixture.identity).count == 1)
        try await fixture.store.removeSource()
        #expect(try await fixture.service.spaceNotes(documents: [fixture.row], sourceIdentity: fixture.identity).isEmpty)
    }

    @Test func taggedNotesHonorCurrentSpacePermissionAndCancellation() async throws {
        let fixture = try controlledNotesFixture()
        let wrong = TorahSpaceNoteCandidate(id: "other-space", spaceID: "different-space",
            objectID: fixture.objectID, title: "Not current", sourceReference: "Genesis 1:1", kind: .note)
        await #expect(throws: TorahAssociationRepositoryError.targetOutsideSpace) {
            try await fixture.service.spaceNotes(documents: [wrong], sourceIdentity: fixture.identity)
        }
        let cancelled = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            return try await fixture.service.spaceNotes(documents: [fixture.row], sourceIdentity: fixture.identity)
        }
        await #expect(throws: CancellationError.self) { _ = try await cancelled.value }
        await fixture.access.revoke()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            try await fixture.service.spaceNotes(documents: [fixture.row], sourceIdentity: fixture.identity)
        }
        #expect(await fixture.store.appendAttempts == 0)
    }


}

@MainActor private func controlledNotesFixture(active: Bool = true, opaque: Bool = false,
                                    reachable: Bool = true) throws -> NativeNotesFixture {
    let workspace = try AnyTorahWorkspace(accountID: "controlled-account", spaceID: "controlled-space")
    let objectID = "controlled-document", blockID = "controlled-quote-block"
    let providerID = opaque ? "otzaria" : "sefaria"
    let identity = try TorahNoteSourceIdentity(unversionedProviderID: providerID, canonicalReference: "Genesis 1:1")
    let payload = TorahSourceQuotePayload(providerID: providerID, externalID: "Genesis.1.1",
        canonicalKey: "Genesis 1:1", labelHe: "בראשית", snapshotText: "טקסט")
    let carrier = opaque ? Data("{\"opaqueControl\":true}".utf8)
        : try TorahAssociationPayloadCodec().encodeSourceQuote(payload)
    let source = try AnyTorahQuoteSourceCapture(providerID: providerID,
        encoding: opaque ? .otzariaActionTextRef : .pinkhaSourceQuotePayload,
        originalCarrier: carrier)
    // Locally constructed source DATA for parser/projection controls only.
    // This never enters NativeTorahVectorCorpus or the real transport.
    let sourceBytes = try JSONEncoder().encode(source.nativeJSON)
    let effect: AnyJSON = .object([
        "OperationID": .string(String(repeating: "c", count: 64)),
        "InputSHA256": .string(String(repeating: "d", count: 64)),
        "ChangeID": .string("controlled-change"), "Creator": .string("controlled-creator"),
        "ACLHeadID": .string("controlled-acl"), "BirthOrdinal": .integer(0),
        "FinalBlockID": .string(blockID), "QuoteUTF8": .string(Data("טקסט".utf8).base64EncodedString()),
        "QuoteDirection": .string("rightToLeft"), "Source": source.nativeJSON,
        "SourceCaptureBytes": .string(sourceBytes.base64EncodedString()),
        "SourceSHA256": .string(AnyContentDigest.sha256(sourceBytes)),
        "CurrentOutcome": .object(["ChangeID": .string("controlled-change"),
            "Status": .string(active ? "applied-provisionally" : "conflict"),
            "Code": .string("controlled"), "Related": .array([])]),
        "CurrentTargetState": .string(active ? "active" : "not-applied")
    ])
    let read = try AnyTorahQuoteNativeRead(native: .object([
        "Contract": .string(AnyTorahQuoteContract.contract),
        "Editor": .object(["SpaceID": .string(workspace.spaceID), "ObjectID": .string(objectID),
            "Blocks": .array(reachable ? [.object(["ID": .string(blockID)])] : [])]),
        "Effects": .array([effect]), "CompleteOperationClosureVerified": .bool(true)
    ]))
    return try .init(workspace: workspace, objectID: objectID, native: read, identity: identity)
}

private struct NativeNotesFixture {
    let workspace: AnyTorahWorkspace
    let objectID: String
    let identity: TorahNoteSourceIdentity
    let item: TorahAssociationItem
    let row: TorahSpaceNoteCandidate
    let native: AnyTorahQuoteNativeRead
    let store: NativeNotesCanonicalStore
    let access: NativeNotesAccess
    let service: AnyTorahNotesService

    @MainActor init() throws {
        let corpus = try NativeTorahVectorCorpus()
        let binding = try #require(try corpus.value("capture")["Binding"])
        let workspace = try AnyTorahWorkspace(accountID: binding.requireString("AccountID"),
                                              spaceID: binding.requireString("SpaceID"))
        let objectID = try binding.requireString("ObjectID")
        try self.init(workspace: workspace, objectID: objectID,
            native: AnyTorahQuoteNativeRead(native: corpus.value("collisionRead")))
    }

    @MainActor init(workspace: AnyTorahWorkspace, objectID: String, native: AnyTorahQuoteNativeRead,
                    identity: TorahNoteSourceIdentity? = nil) throws {
        self.workspace = workspace; self.objectID = objectID; self.native = native
        let blocks = try #require(native.editor["Blocks"]?.array)
        let quote = try AnyTorahDocumentQuoteSnapshot(workspace: workspace, objectID: objectID,
            native: native, reachableBlockIDs: blocks.map { try $0.requireString("ID") })
        self.identity = try identity ?? .init(unversionedProviderID: "sefaria", canonicalReference: "Genesis 1:1")
        var item = self.identity.originalSource.item
        item.id = "controlled-canonical-note-source"
        self.item = item
        row = .init(id: "admitted-original-t5-candidate", spaceID: workspace.spaceID,
                    objectID: objectID, title: "Original note", sourceReference: "Genesis 1:1",
                    kind: .note, canUnlink: true)
        let payload = try TorahAssociationPayloadCodec().encodeCanonicalDocument(.init(records: [
            .init(location: .init(spaceId: workspace.spaceID, target: .object(objectId: objectID)), item: item)
        ]))
        let operation = try AnyTorahOperation(operationID: String(repeating: "1", count: 32),
            spaceID: workspace.spaceID, authorID: workspace.accountID, kind: .add,
            targetObjectID: objectID, providerID: item.providerID, canonicalRef: item.canonicalKey, payload: payload)
        store = try .init(workspace: workspace, objectID: objectID, operation: operation)
        access = .init(workspace: workspace, objectID: objectID)
        let repository = try AnyTorahAssociationRepository(workspace: workspace, store: store, access: access,
            documentQuotes: NativeNotesQuoteReader(workspace: workspace, objectID: objectID,
                                                   observation: .structural(quote)))
        service = try .init(workspace: workspace, associations: repository,
                            documents: NativeNotesUnusedDocuments(workspace: workspace), access: access)
    }
}

private actor NativeNotesCanonicalStore: AnyTorahObjectOperationReading {
    nonisolated let workspace: AnyTorahWorkspace
    private let objectID: String
    private var original: AnyGuardedTorahObjectSnapshot
    private(set) var appendAttempts = 0
    init(workspace: AnyTorahWorkspace, objectID: String, operation: AnyTorahOperation) throws {
        self.workspace = workspace; self.objectID = objectID
        original = try Self.snapshot(workspace: workspace, objectID: objectID, operation: operation)
    }
    func removeSource() throws {
        original = try Self.snapshot(workspace: workspace, objectID: objectID, operation: nil)
    }
    func objectSnapshot(objectID: String, limit: Int) throws -> AnyGuardedTorahObjectSnapshot {
        guard objectID.utf8.elementsEqual(self.objectID.utf8), limit == 10_000 else {
            throw AnyEngineError.readLimit
        }
        return original
    }
    func snapshot() -> AnyTorahProjection { original.projection }
    func append(_ operation: AnyTorahOperation, authorize: @escaping @Sendable () async throws -> Void) throws {
        appendAttempts += 1
        throw AnyEngineError.unverifiedWrite
    }
    private static func snapshot(workspace: AnyTorahWorkspace, objectID: String,
                                 operation: AnyTorahOperation?) throws -> AnyGuardedTorahObjectSnapshot {
        let records: [AnyJSON]
        if let operation {
            var fields = try #require(operation.fields.object)
            fields["id"] = .string(operation.recordID); fields["creator"] = .string(operation.authorID)
            fields["nativeChangeId"] = .string("controlled-canonical-change")
            fields["nativeACLHeadId"] = .string("controlled-canonical-acl")
            records = [.object(fields)]
        } else { records = [] }
        return try .init(response: .object([
            "contract": .string("pinkha-torah-native-v1"), "scope": .string("object-logical-closure"),
            "version": .integer(1), "spaceId": .string(workspace.spaceID),
            "rootObjectId": .string("controlled-claims-root"), "dataset": .string("pinkha_torah_claims_v1"),
            "targetObjectId": .string(objectID), "complete": .bool(true), "limit": .integer(10_000),
            "records": .array(records), "reachableClaimBlockIds": .array([]),
            "readiness": .object(["version": .integer(1), "state": .string("ready-local-snapshot"),
                "generation": .string(String(repeating: operation == nil ? "b" : "a", count: 64))])
        ]), expectedSpaceID: workspace.spaceID, expectedRootObjectID: "controlled-claims-root",
            expectedObjectID: objectID)
    }
}

private struct NativeNotesQuoteReader: AnyTorahDocumentQuoteReading {
    let workspace: AnyTorahWorkspace
    let objectID: String
    let observation: AnyTorahDocumentQuoteObservation
    func readQuoteAssociations(objectID: String) throws -> AnyTorahDocumentQuoteObservation {
        guard objectID.utf8.elementsEqual(self.objectID.utf8) else { throw AnyTorahQuoteError.wrongScope }
        return observation
    }
}

private actor NativeNotesAccess: AnyTorahTargetAccess {
    nonisolated let workspace: AnyTorahWorkspace
    private let objectID: String
    private var revoked = false
    init(workspace: AnyTorahWorkspace, objectID: String) { self.workspace = workspace; self.objectID = objectID }
    func revoke() { revoked = true }
    func validate(_ target: TorahAssociationTarget, intent: AnyTorahTargetIntent) throws {
        guard !revoked else { throw TorahAssociationRepositoryError.permissionDenied }
        guard target.objectId.utf8.elementsEqual(objectID.utf8) else {
            throw TorahAssociationRepositoryError.targetNotFound
        }
    }
}

private struct NativeNotesUnusedDocuments: AnyTorahNoteDocumentEditing {
    let workspace: AnyTorahWorkspace
    func ensureNoteObject(plan: AnyTorahNoteCreationPlan,
                          authorize: @escaping AnyTorahNoteAuthorization) throws -> String {
        throw AnyEngineError.unverifiedWrite
    }
    func ensureSourceLine(objectID: String, sourceLine: String, mutationID: String,
                          authorize: @escaping AnyTorahNoteAuthorization) throws {
        throw AnyEngineError.unverifiedWrite
    }
}
