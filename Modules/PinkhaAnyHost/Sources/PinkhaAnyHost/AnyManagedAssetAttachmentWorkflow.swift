import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Original selection metadata only. Its identity uses the existing journal
/// domain and fingerprint; neither file bytes nor names enter that journal.
struct AnyManagedAssetAttachmentPlan: Sendable {
    let workspace: AnyTorahWorkspace
    let objectID: String
    let ifVersion: String
    let mutationID: UUID
    let name: String
    let mime: String
    let consent: Bool

    init(workspace: AnyTorahWorkspace, objectID: String, ifVersion: String,
         mutationID: UUID, name: String, mime: String, consent: Bool) throws {
        guard consent, AnyManagedDocumentTransport.validComponent(objectID),
              AnyHTTPClient.validManagedAssetUpload(name: name, mime: mime, ifVersion: ifVersion),
              mutationID.uuidString != "00000000-0000-0000-0000-000000000000" else {
            throw AnyEngineError.invalidOperation("managed asset selection")
        }
        self.workspace = workspace; self.objectID = objectID; self.ifVersion = ifVersion
        self.mutationID = mutationID; self.name = name; self.mime = mime; self.consent = consent
    }

    func identity(for source: AnyManagedAssetSource) throws -> AnyNativeCreationIdentity {
        let domain = "pinkha-managed-asset-v1"
        let mutation = mutationID.uuidString.lowercased()
        let fingerprint = AnyContentDigest.sha256(try AnyHostCanonical.bytes(.object([
            "domain": .string(domain), "mutationId": .string(mutation), "objectId": .string(objectID),
            "ifVersion": .string(ifVersion), "name": .string(name), "mime": .string(mime),
            "size": .integer(source.size), "sha256": .string(source.sha256)
        ])))
        let key = AnyContentDigest.sha256(Data((domain + ":" + mutation).utf8))
        return try .init(workspace: workspace, mutationID: String(key.prefix(32)),
            kind: "fileAttachment", fingerprint: fingerprint)
    }
}

/// Reuses the original protected journal and original HTTP attachment/readback
/// operations. Injection tests these admission/lifetime boundaries, not native
/// persistence or signatures. Production supplies the captured owner/client.
struct AnyManagedAssetAttachmentWorkflow: Sendable {
    typealias Authorize = @Sendable () async throws -> Void
    let journal: any AnyNativeCreationJournaling
    let request: @Sendable (Bool, @escaping Authorize) async throws -> AnyManagedAssetReference
    let readback: @Sendable (AnyManagedAssetReference, @escaping Authorize) async throws -> Void

    func attach(_ identity: AnyNativeCreationIdentity,
                authorize: @escaping Authorize) async throws -> AnyManagedAssetReference {
        try requireWorkspace(identity)
        try await authorize()
        try Task.checkCancellation()
        let reservation = try await journal.reserve(identity)
        return try await complete(identity, reservation: reservation, authorize: authorize)
    }

    /// Absence is a status result. It never calls reserve or owns a fresh send.
    func reconcile(_ identity: AnyNativeCreationIdentity,
                   authorize: @escaping Authorize) async throws -> AnyManagedAssetReference? {
        try requireWorkspace(identity)
        try await authorize()
        try Task.checkCancellation()
        guard let state = try await journal.lookup(identity) else {
            try await authorize()
            try Task.checkCancellation()
            return nil
        }
        return try await complete(identity, reservation: .init(state: state, ownsDispatch: false),
                                  authorize: authorize)
    }

    private func requireWorkspace(_ identity: AnyNativeCreationIdentity) throws {
        guard journal.workspace == identity.workspace else { throw AnyHostError.wrongWorkspace }
    }

    private func complete(_ identity: AnyNativeCreationIdentity,
                          reservation: AnyNativeCreationReservation,
                          authorize: @escaping Authorize) async throws -> AnyManagedAssetReference {
        // A suspended authorization must not outlive the original journal
        // owner. Lookup checks its durable custody and the full original input.
        let authorizeExisting: Authorize = {
            try await authorize()
            guard let current = try await journal.lookup(identity) else {
                throw AnyNativeCreationError.writeUncertain
            }
            if let recorded = reservation.state.objectID, current.objectID != recorded {
                throw AnyNativeCreationError.contentConflict
            }
            try Task.checkCancellation()
        }
        let asset = try await request(!reservation.ownsDispatch, authorizeExisting)
        if let recorded = reservation.state.objectID, recorded != asset.fileID {
            throw AnyEngineError.writeUncertain
        }
        // Retain the actual native receipt before subsequent lifetime awaits.
        try await journal.record(.created(asset.fileID), identity: identity)
        try await readback(asset, authorizeExisting)
        try await journal.record(.verified(asset.fileID), identity: identity)
        try await authorizeExisting()
        return asset
    }
}
