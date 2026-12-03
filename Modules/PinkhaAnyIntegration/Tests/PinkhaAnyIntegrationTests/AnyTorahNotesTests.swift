import Foundation
import Testing
import PinkhaKit
import PinkhaAnyEngine
@testable import PinkhaAnyIntegration

private actor NoteOperationStore: AnyTorahOperationStore {
    nonisolated let workspace: AnyTorahWorkspace
    private var claims: [AnyTorahClaim] = []
    private var failOriginRemoval = false
    func failNextOriginRemoval() { failOriginRemoval = true }
    init(_ workspace: AnyTorahWorkspace) { self.workspace = workspace }
    func snapshot() throws -> AnyTorahProjection { try .init(claims: claims) }
    func append(_ operation: AnyTorahOperation,
                authorize: @escaping @Sendable () async throws -> Void) async throws {
        try await authorize()
        if failOriginRemoval, operation.kind == .remove, operation.targetObjectID == "origin" {
            failOriginRemoval = false
            throw AnyEngineError.unverifiedWrite
        }
        if claims.contains(where: { $0.id == operation.claimID }) { return }
        guard !claims.contains(where: { $0.operation.logicalKey == operation.logicalKey }) else {
            throw AnyEngineError.collision(operation.logicalKey)
        }
        claims.append(try .init(operation: operation, creator: workspace.accountID))
    }
    func count() -> Int { claims.count }
}

private actor NoteAccess: AnyTorahTargetAccess {
    nonisolated let workspace: AnyTorahWorkspace
    private var allowed = true
    init(_ workspace: AnyTorahWorkspace) { self.workspace = workspace }
    func revoke() { allowed = false }
    func validate(_ target: TorahAssociationTarget, intent: AnyTorahTargetIntent) throws {
        guard allowed else { throw TorahAssociationRepositoryError.permissionDenied }
        guard ["origin", "note"].contains(target.objectId) else { throw TorahAssociationRepositoryError.targetNotFound }
    }
}

/// Explicit dependency fixture: this models the required host journal contract.
/// Native editor creation/conditional-write proof belongs to PinkhaAnyHost.
private actor NoteDocuments: AnyTorahNoteDocumentEditing {
    nonisolated let workspace: AnyTorahWorkspace
    private var fingerprint: String?
    private var creations = 0
    private var lineFailures = 0
    private var lines: [String: String] = [:]
    init(_ workspace: AnyTorahWorkspace) { self.workspace = workspace }
    func failNextLine() { lineFailures += 1 }
    func counts() -> (objects: Int, lines: Int) { (creations, lines.count) }
    func ensureNoteObject(plan: AnyTorahNoteCreationPlan,
                          authorize: @escaping AnyTorahNoteAuthorization) async throws -> String {
        try await authorize()
        if let fingerprint {
            guard fingerprint == plan.fingerprint else { throw AnyEngineError.collision(plan.objectIntentID) }
        } else { fingerprint = plan.fingerprint; creations += 1 }
        return "note"
    }
    func ensureSourceLine(objectID: String, sourceLine: String, mutationID: String,
                          authorize: @escaping AnyTorahNoteAuthorization) async throws {
        try await authorize()
        guard objectID == "note" else { throw AnyEngineError.unverifiedWrite }
        if lineFailures > 0 { lineFailures -= 1; throw AnyEngineError.unverifiedWrite }
        if let existing = lines[mutationID] {
            guard existing == sourceLine else { throw AnyEngineError.collision(mutationID) }
        } else { lines[mutationID] = sourceLine }
    }
}

@Suite("Original T5 flow on explicit native note boundaries")
@MainActor
struct AnyTorahNotesTests {
    private func fixture() throws -> (AnyTorahWorkspace, NoteOperationStore, NoteAccess, NoteDocuments, AnyTorahAssociationRepository, AnyTorahNotesService) {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let store = NoteOperationStore(workspace)
        let access = NoteAccess(workspace)
        let documents = NoteDocuments(workspace)
        let repository = try AnyTorahAssociationRepository(workspace: workspace, store: store, access: access)
        let service = try AnyTorahNotesService(
            workspace: workspace, associations: repository, documents: documents, access: access)
        return (workspace, store, access, documents, repository, service)
    }
    private func plan(_ workspace: AnyTorahWorkspace) throws -> AnyTorahNoteCreationPlan {
        try .init(workspace: workspace, planID: String(repeating: "a", count: 32),
                  originObjectID: "origin", providerID: "sefaria", canonicalReference: "Genesis 1:1",
                  selectionID: "source-selection", createdAt: Date(timeIntervalSince1970: 1_700_000_000.125))
    }

    @Test func planRoundTripKeepsEntireIntentAndPhaseIdentities() throws {
        let (workspace, _, _, _, _, _) = try fixture()
        let original = try plan(workspace)
        let reopened = try JSONDecoder().decode(AnyTorahNoteCreationPlan.self, from: JSONEncoder().encode(original))
        #expect(reopened == original)
        #expect(reopened.fingerprint == original.fingerprint)
        #expect(Set([original.objectIntentID, original.sourceLineMutationID,
                     original.sourceOperationID, original.originOperationID]).count == 4)
        #expect(original.sourceLine == "מקור: Genesis 1:1")
    }

    @Test func failedSourceLineRetriesEveryPhaseWithoutDuplicatePageOrLinks() async throws {
        let (workspace, store, _, documents, repository, service) = try fixture()
        let plan = try plan(workspace)
        await documents.failNextLine()
        let partial = try await service.createNote(plan: plan)
        #expect(partial.objectID == "note")
        #expect(partial.recoveryError != nil)
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").isEmpty)
        let completed = try await service.createNote(plan: plan)
        #expect(completed.recoveryError == nil)
        #expect(await documents.counts().objects == 1)
        #expect(await documents.counts().lines == 1)
        #expect(await store.count() == 2)
        #expect(try await service.noteItems(originObjectID: "origin", selectionID: "source-selection").count == 1)
    }

    @Test func repeatingCompletedPlanIsIdempotent() async throws {
        let (workspace, store, _, documents, _, service) = try fixture()
        let plan = try plan(workspace)
        for _ in 0..<3 { #expect(try await service.createNote(plan: plan).recoveryError == nil) }
        #expect(await documents.counts().objects == 1)
        #expect(await documents.counts().lines == 1)
        #expect(await store.count() == 2)
    }

    @Test func existingSourceAssociationAndUserMetadataAreNotOverwritten() async throws {
        let (workspace, _, _, _, repository, service) = try fixture()
        let plan = try plan(workspace)
        var existing = plan.source.item
        existing.id = "existing-source"
        existing.labelHe = "User-edited label"
        existing.unknownFields = ["future": .string("preserved")]
        _ = try await repository.addAssociation(existing, target: .object(objectId: "note"), spaceId: "space")
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        let after = try await repository.listDocumentAssociations(objectId: "note", spaceId: "space")
        #expect(after == [existing])
    }

    @Test func retryCannotResurrectSourceLinkRemovedAfterCompletion() async throws {
        let (workspace, store, _, documents, repository, service) = try fixture()
        let plan = try plan(workspace)
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        try await repository.removeAssociation(
            associationId: plan.sourceAssociationID, target: .object(objectId: "note"), spaceId: "space")
        let retried = try await service.createNote(plan: plan)
        #expect(retried.objectID == "note")
        #expect(retried.recoveryError != nil)
        #expect(try await repository.listDocumentAssociations(objectId: "note", spaceId: "space").isEmpty)
        #expect(await documents.counts().objects == 1)
        #expect(await store.count() == 3)
    }

    @Test func unlinkKeepsTheNativeNoteAndUnrelatedSourceOrQuote() async throws {
        let (workspace, _, _, documents, repository, service) = try fixture()
        let plan = try plan(workspace)
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        var unrelated = T5SourceIdentity(providerID: "sefaria", canonicalReference: "Exodus 2:2").item
        unrelated.id = "unrelated"
        var quote = plan.source.item
        quote.id = "quote"
        quote.role = .sourceQuote
        for item in [unrelated, quote] {
            _ = try await repository.addAssociation(item, target: .object(objectId: "note"), spaceId: "space")
        }
        try await service.unlinkNote(associationID: plan.originAssociationID,
            originObjectID: "origin", selectionID: plan.selectionID, source: plan.source)
        let remaining = try await repository.listDocumentAssociations(objectId: "note", spaceId: "space")
        #expect(Set(remaining.map(\.id)) == ["unrelated", "quote"])
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").isEmpty)
        #expect(await documents.counts().objects == 1)
    }

    @Test func revokedOriginPreventsAnyNoteCreation() async throws {
        let (workspace, store, access, documents, _, service) = try fixture()
        await access.revoke()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            _ = try await service.createNote(plan: plan(workspace))
        }
        #expect(await documents.counts().objects == 0)
        #expect(await store.count() == 0)
    }

    @Test func removeRechecksCallerAuthorityAtAppend() async throws {
        let (workspace, store, _, _, repository, _) = try fixture()
        let item = try plan(workspace).source.item
        _ = try await repository.addAssociation(item, target: .object(objectId: "note"), spaceId: "space")
        actor Authorization {
            private var calls = 0
            func validate() throws {
                calls += 1
                if calls > 1 { throw TorahAssociationRepositoryError.permissionDenied }
            }
        }
        let authorization = Authorization()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            try await repository.removeAssociation(
                associationId: item.id, target: .object(objectId: "note"), spaceId: "space") {
                    try await authorization.validate()
                }
        }
        #expect(await store.count() == 1)
    }

    @Test func originalPlanDecodesWithoutMetadataAndKeepsPublishedFingerprint() throws {
        let (workspace, _, _, _, _, _) = try fixture()
        let original = try plan(workspace)
        let data = try JSONEncoder().encode(original)
        let fields = try #require(JSONSerialization.jsonObject(with: data) as? [String: Any])
        #expect(fields["sourceIdentityMetadata"] == nil)
        #expect(original.fingerprint == "44e09097e2fdce64a829709e8be006c3b56b52e358b47d8bd7218d90fd652cb2")
        let reopened = try JSONDecoder().decode(AnyTorahNoteCreationPlan.self, from: data)
        #expect(reopened == original)
        #expect(try reopened.noteSourceIdentity.isUnversioned)
        #expect(reopened.objectIntentID == original.objectIntentID)
        #expect(reopened.sourceOperationID == original.sourceOperationID)
    }

    @Test func canonicalNotesSurviveChangedUISelectionAndRejectAnotherSource() async throws {
        let (workspace, _, _, _, _, service) = try fixture()
        #expect(try await service.createNote(plan: plan(workspace)).recoveryError == nil)
        let canonical = try TorahNoteSourceIdentity(unversionedProviderID: "sefaria",
                                                    canonicalReference: "Genesis 1:1")
        let actual = try await service.noteItems(originObjectID: "origin", sourceIdentity: canonical)
        #expect(actual.count == 1)
        #expect(actual.first?.noteObjectID == "note")
        #expect(actual.first?.sourceAssociations.count == 1)
        #expect(actual.first?.isUnversioned == true)
        // A mounted selector can change without changing the actual source.
        #expect(try await service.noteItems(originObjectID: "origin", selectionID: "reopened-ui-selection").isEmpty)
        for other in [
            try TorahNoteSourceIdentity(unversionedProviderID: "sefaria", canonicalReference: "Genesis 1:2"),
            try TorahNoteSourceIdentity(unversionedProviderID: "otzaria", canonicalReference: "Genesis 1:1")
        ] {
            #expect(try await service.noteItems(originObjectID: "origin", sourceIdentity: other).isEmpty)
        }
    }

    @Test func exactPlanPreservesEditionAfterReopenAndDoesNotAdoptAnotherEdition() async throws {
        let (workspace, _, _, _, repository, service) = try fixture()
        let identity = try exactIdentity()
        let exact = try exactPlan(workspace, identity: identity)
        let reopened = try JSONDecoder().decode(AnyTorahNoteCreationPlan.self, from: JSONEncoder().encode(exact))
        #expect(reopened == exact)
        #expect(reopened.fingerprint == exact.fingerprint)
        #expect(try reopened.noteSourceIdentity == exactIdentity(generation: "new-generation"))
        #expect(try await service.createNote(plan: reopened).recoveryError == nil)
        let same = try await service.noteItems(originObjectID: "origin",
            sourceIdentity: exactIdentity(generation: "new-generation"))
        #expect(same.count == 1)
        #expect(same.first?.isUnversioned == false)
        let other = try exactIdentity(edition: "other-edition")
        #expect(try await service.noteItems(originObjectID: "origin", sourceIdentity: other).isEmpty)
        let origins = try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space")
        #expect(try origins.first.map { try TorahNoteSourceIdentity.recorded(in: $0) } == identity)
        #expect(try exact.noteSourceIdentity == identity)
    }

    @Test func exactNoteDisappearsAfterSourceRemovalWithoutDeletingItsBody() async throws {
        let (workspace, _, _, documents, repository, service) = try fixture()
        let identity = try exactIdentity()
        let plan = try exactPlan(workspace, identity: identity)
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        #expect(try await service.noteItems(originObjectID: "origin", sourceIdentity: identity).count == 1)
        try await repository.removeAssociation(associationId: plan.sourceAssociationID,
            target: .object(objectId: "note"), spaceId: "space")
        #expect(try await service.noteItems(originObjectID: "origin", sourceIdentity: identity).isEmpty)
        #expect(await documents.counts().objects == 1)
        #expect(await documents.counts().lines == 1)
    }

    @Test func exactCreationCannotReuseUnversionedOrDifferentEditionLink() async throws {
        for oldIdentity in [Optional<TorahNoteSourceIdentity>.none, try exactIdentity(edition: "other-edition")] {
            let (workspace, _, _, _, repository, service) = try fixture()
            var existing = T5SourceIdentity(providerID: "sefaria", canonicalReference: "Genesis 1:1").item
            existing.id = "existing"
            if let oldIdentity { existing.customMetadata = [
                TorahNoteSourceIdentity.metadataKey: try oldIdentity.encodedMetadata()] }
            _ = try await repository.addAssociation(existing, target: .object(objectId: "note"), spaceId: "space")
            let result = try await service.createNote(plan: exactPlan(workspace, identity: exactIdentity()))
            #expect(result.recoveryError != nil)
            #expect(try await repository.listDocumentAssociations(objectId: "note", spaceId: "space") == [existing])
            #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").isEmpty)
        }
    }

    @Test func partialUnlinkRetryKeepsLaterSourceAndRejectsSourceRetargeting() async throws {
        let (workspace, store, _, documents, repository, service) = try fixture()
        let plan = try plan(workspace)
        let identity = try plan.noteSourceIdentity
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        await store.failNextOriginRemoval()
        await #expect(throws: AnyEngineError.unverifiedWrite) {
            try await service.unlinkNote(associationID: plan.originAssociationID,
                originObjectID: "origin", sourceIdentity: identity)
        }
        #expect(try await repository.listDocumentAssociations(objectId: "note", spaceId: "space").isEmpty)
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").count == 1)
        var later = plan.source.item
        later.id = "added-after-unlink"
        later.labelHe = "Later user link"
        _ = try await repository.addAssociation(later, target: .object(objectId: "note"), spaceId: "space")
        let different = try TorahNoteSourceIdentity(unversionedProviderID: "sefaria", canonicalReference: "Genesis 1:2")
        await #expect(throws: TorahAssociationRepositoryError.writeConflict("The pending note source changed")) {
            try await service.unlinkNote(associationID: plan.originAssociationID,
                originObjectID: "origin", sourceIdentity: different)
        }
        try await service.unlinkNote(associationID: plan.originAssociationID,
            originObjectID: "origin", sourceIdentity: identity)
        #expect(try await repository.listDocumentAssociations(objectId: "note", spaceId: "space") == [later])
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").isEmpty)
        #expect(await documents.counts().objects == 1)
        #expect(await documents.counts().lines == 1)
    }

    @Test func canonicalLookupRejectsRevokedAccessAndCallerCancellation() async throws {
        let (workspace, _, access, _, _, service) = try fixture()
        let identity = try plan(workspace).noteSourceIdentity
        #expect(try await service.createNote(plan: plan(workspace)).recoveryError == nil)
        let cancelled = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            return try await service.noteItems(originObjectID: "origin", sourceIdentity: identity)
        }
        await #expect(throws: CancellationError.self) { _ = try await cancelled.value }
        await access.revoke()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            _ = try await service.noteItems(originObjectID: "origin", sourceIdentity: identity)
        }
    }

    @Test func sourceMetadataDecodeRejectsChangedReferenceAndUnknownVersion() throws {
        let (workspace, _, _, _, _, _) = try fixture()
        let exact = try exactPlan(workspace, identity: exactIdentity())
        let data = try JSONEncoder().encode(exact)
        var fields = try #require(JSONSerialization.jsonObject(with: data) as? [String: Any])
        fields["canonicalReference"] = "Genesis 1:2"
        #expect(throws: (any Error).self) {
            try JSONDecoder().decode(AnyTorahNoteCreationPlan.self, from: JSONSerialization.data(withJSONObject: fields))
        }
        fields["canonicalReference"] = "Genesis 1:1"
        fields["sourceIdentityMetadata"] = "{\"version\":2,\"kind\":\"exact\"}"
        #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            try JSONDecoder().decode(AnyTorahNoteCreationPlan.self, from: JSONSerialization.data(withJSONObject: fields))
        }
    }

    @Test func legacyPlanCannotAdoptAnExactSourceAfterConcurrentEditionChange() async throws {
        let (workspace, _, _, _, repository, service) = try fixture()
        let exact = try exactIdentity(edition: "later-edition")
        var item = exact.originalSource.item
        item.id = "later-exact-source"
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try exact.encodedMetadata()]
        _ = try await repository.addAssociation(item, target: .object(objectId: "note"), spaceId: "space")
        let outcome = try await service.createNote(plan: plan(workspace))
        #expect(outcome.recoveryError != nil)
        #expect(try await repository.listDocumentAssociations(objectId: "note", spaceId: "space") == [item])
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").isEmpty)
    }

    @Test func spaceNotesDiscoverOriginalSourceWithoutOriginBacklink() async throws {
        let (_, _, _, _, repository, service) = try fixture()
        let identity = try exactIdentity()
        var item = identity.originalSource.item
        item.id = "remote-note-source"
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        _ = try await repository.addAssociation(item, target: .object(objectId: "note"), spaceId: "space")
        #expect(try await service.noteItems(originObjectID: "origin", sourceIdentity: identity).isEmpty)
        let row = TorahSpaceNoteCandidate(id: "original-t5-row", spaceID: "space", objectID: "note",
            title: "Written elsewhere", sourceReference: "Genesis 1:1", kind: .note, canUnlink: true)
        let actual = try await service.spaceNotes(documents: [row], sourceIdentity: identity)
        #expect(actual.count == 1)
        #expect(actual.first?.document.id == row.id)
        #expect(actual.first?.sourceAssociations == [item])
        try await repository.removeAssociation(associationId: item.id,
            target: .object(objectId: "note"), spaceId: "space")
        #expect(try await service.spaceNotes(documents: [row], sourceIdentity: identity).isEmpty)
    }

    @Test func spaceNoteUnlinkPreservesBodyOtherSourcesAndLaterLinks() async throws {
        let (workspace, _, _, documents, repository, service) = try fixture()
        let plan = try exactPlan(workspace, identity: exactIdentity())
        let identity = try plan.noteSourceIdentity
        #expect(try await service.createNote(plan: plan).recoveryError == nil)
        var unrelated = T5SourceIdentity(providerID: "sefaria", canonicalReference: "Exodus 1:1").item
        unrelated.id = "other-source"
        _ = try await repository.addAssociation(unrelated, target: .object(objectId: "note"), spaceId: "space")
        let row = TorahSpaceNoteCandidate(id: "original-t5-row", spaceID: "space", objectID: "note",
            title: "Written elsewhere", sourceReference: "Genesis 1:1", kind: .note, canUnlink: true)
        let admitted = try #require(try await service.spaceNotes(documents: [row], sourceIdentity: identity).first)
        try await service.unlinkSpaceNote(admitted, sourceIdentity: identity)
        var later = identity.originalSource.item
        later.id = "new-source-link"
        later.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        _ = try await repository.addAssociation(later, target: .object(objectId: "note"), spaceId: "space")
        try await service.unlinkSpaceNote(admitted, sourceIdentity: identity)
        let after = try await repository.listDocumentAssociations(objectId: "note", spaceId: "space")
        #expect(Set(after.map(\.id)) == ["other-source", "new-source-link"])
        #expect(try await repository.listDocumentAssociations(objectId: "origin", spaceId: "space").count == 1)
        #expect(await documents.counts().objects == 1)
        #expect(await documents.counts().lines == 1)
    }

    @Test func spaceNoteReadAndUnlinkEnforceCurrentAuthority() async throws {
        let (_, _, access, _, repository, service) = try fixture()
        let identity = try exactIdentity()
        var item = identity.originalSource.item
        item.id = "space-source"
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        _ = try await repository.addAssociation(item, target: .object(objectId: "note"), spaceId: "space")
        let row = TorahSpaceNoteCandidate(id: "row", spaceID: "space", objectID: "note",
            title: "Read only", sourceReference: "Genesis 1:1", kind: .note, canUnlink: false)
        let admitted = try #require(try await service.spaceNotes(documents: [row], sourceIdentity: identity).first)
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            try await service.unlinkSpaceNote(admitted, sourceIdentity: identity)
        }
        await access.revoke()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            _ = try await service.spaceNotes(documents: [row], sourceIdentity: identity)
        }
    }

    private func exactIdentity(edition: String = "edition-a", generation: String = "generation-a") throws -> TorahNoteSourceIdentity {
        try .init(source: .init(providerID: "sefaria", stableBookID: "Genesis", editionID: edition,
            generationID: generation, canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 1, endLine: 1))
    }

    private func exactPlan(_ workspace: AnyTorahWorkspace, identity: TorahNoteSourceIdentity) throws -> AnyTorahNoteCreationPlan {
        try .init(workspace: workspace, planID: String(repeating: "b", count: 32),
            originObjectID: "origin", providerID: "sefaria", canonicalReference: "Genesis 1:1",
            selectionID: "mounted-exact-selection", createdAt: Date(timeIntervalSince1970: 1_700_000_000.125),
            sourceIdentity: identity)
    }
}
