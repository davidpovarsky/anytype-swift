import Foundation
import PinkhaAnyEngine

extension AnyNativeManagedWorkspace {
    public func listManagedAssets(objectID: String, after: String? = nil) async throws -> AnyManagedAssetPage {
        try await perform { service in try await service.listManagedAssets(objectID: objectID, after: after) }
    }

    public func attachManagedAsset(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool
    ) async throws -> AnyManagedAssetReference {
        try await perform { service in
            try await service.attachManagedAsset(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
                fileURL: fileURL, name: name, mime: mime, consent: consent)
        }
    }

    public func readManagedAsset(_ asset: AnyManagedAssetReference) async throws -> Data {
        try await perform { service in try await service.readManagedAsset(asset) }
    }

    /// Reuses the original presentation/owner cancellation slot and journal.
    /// Absence never reserves or dispatches a new attachment.
    public func reconcileManagedAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool
    ) async throws -> AnyManagedAssetReference? {
        try await perform { service in
            try await service.reconcileManagedAssetAttachment(objectID: objectID, ifVersion: ifVersion,
                mutationID: mutationID, fileURL: fileURL, name: name, mime: mime, consent: consent)
        }
    }
}
