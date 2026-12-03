import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    public func listManagedAssets(objectID: String, after: String? = nil) async throws -> AnyManagedAssetPage {
        try await documents.owner.perform { lease in
            try await documents.client.listManagedAssets(spaceID: scope.spaceID, objectID: objectID,
                after: after, binding: documents.binding, authorize: { try await lease.validate() })
        }
    }

    public func attachManagedAsset(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool
    ) async throws -> AnyManagedAssetReference {
        guard consent, AnyManagedDocumentTransport.validComponent(objectID),
              AnyHTTPClient.validManagedAssetUpload(name: name, mime: mime, ifVersion: ifVersion),
              mutationID.uuidString != "00000000-0000-0000-0000-000000000000" else {
            throw AnyEngineError.invalidOperation("managed asset selection")
        }
        return try await documents.owner.perform { lease in
            let source = try await AnyManagedAssetSource.read(fileURL: fileURL)
            let identity = try managedAssetIdentity(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
                name: name, mime: mime, size: source.size, digest: source.sha256)
            try await documents.client.requireNativeAccountRun(documents.binding)
            try await lease.validate()
            try Task.checkCancellation()
            // The existing protected journal stores scope and digests only.
            // An old reservation may verify an original native intent, but
            // cannot dispatch another new attachment.
            let reservation = try await journal.reserve(identity)
            let asset = try await documents.client.attachManagedAsset(spaceID: scope.spaceID,
                objectID: objectID, ifVersion: ifVersion, ifStartedAt: scope.engineStartedAt,
                mutationID: mutationID, source: source, name: name, mime: mime, consent: consent,
                reconcileOnly: !reservation.ownsDispatch, binding: documents.binding,
                authorize: { try await lease.validate() })
            if let recorded = reservation.state.objectID, recorded != asset.fileID {
                throw AnyEngineError.writeUncertain
            }
            try await journal.record(.created(asset.fileID), identity: identity)
            _ = try await documents.client.readManagedAsset(spaceID: scope.spaceID, asset: asset,
                binding: documents.binding, authorize: { try await lease.validate() })
            try await journal.record(.verified(asset.fileID), identity: identity)
            try await lease.validate()
            try Task.checkCancellation()
            return asset
        }
    }

    public func readManagedAsset(_ asset: AnyManagedAssetReference) async throws -> Data {
        try await documents.owner.perform { lease in
            try await documents.client.readManagedAsset(spaceID: scope.spaceID,
                asset: asset, binding: documents.binding, authorize: { try await lease.validate() })
        }
    }

    private func managedAssetIdentity(objectID: String, ifVersion: String, mutationID: UUID,
        name: String, mime: String, size: Int64, digest: String
    ) throws -> AnyNativeCreationIdentity {
        let domain = "pinkha-managed-asset-v1"
        let mutation = mutationID.uuidString.lowercased()
        let fingerprint = AnyContentDigest.sha256(try AnyHostCanonical.bytes(.object([
            "domain": .string(domain), "mutationId": .string(mutation), "objectId": .string(objectID),
            "ifVersion": .string(ifVersion), "name": .string(name), "mime": .string(mime),
            "size": .integer(size), "sha256": .string(digest)
        ])))
        let key = AnyContentDigest.sha256(Data((domain + ":" + mutation).utf8))
        return try .init(workspace: documents.owner.workspace, mutationID: String(key.prefix(32)),
            kind: "fileAttachment", fingerprint: fingerprint)
    }
}
