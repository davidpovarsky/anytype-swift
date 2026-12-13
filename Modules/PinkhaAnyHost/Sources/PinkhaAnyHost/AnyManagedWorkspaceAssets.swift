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
        guard let asset = try await managedAssetAttachment(objectID: objectID, ifVersion: ifVersion,
            mutationID: mutationID, fileURL: fileURL, name: name, mime: mime, consent: consent,
            reconcileOnly: false) else {
            throw AnyEngineError.writeUncertain
        }
        return asset
    }

    /// Status-only recovery of an identical existing attachment intention. The
    /// original version, selected bytes/digest, metadata and consent are required.
    /// Nil is local absence, never permission to reserve or send another write.
    public func reconcileManagedAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool
    ) async throws -> AnyManagedAssetReference? {
        try await managedAssetAttachment(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
            fileURL: fileURL, name: name, mime: mime, consent: consent, reconcileOnly: true)
    }

    private func managedAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool, reconcileOnly: Bool
    ) async throws -> AnyManagedAssetReference? {
        // Reject absent consent before opening the selected file.
        let plan = try AnyManagedAssetAttachmentPlan(workspace: documents.owner.workspace,
            objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
            name: name, mime: mime, consent: consent)
        return try await documents.owner.perform { lease in
            let source = try await AnyManagedAssetSource.read(fileURL: fileURL)
            let identity = try plan.identity(for: source)
            try await documents.client.requireNativeAccountRun(documents.binding)
            try await lease.validate()
            try Task.checkCancellation()
            let workflow = AnyManagedAssetAttachmentWorkflow(journal: journal,
                request: { statusOnly, authorize in
                    try await documents.client.attachManagedAsset(spaceID: scope.spaceID,
                        objectID: plan.objectID, ifVersion: plan.ifVersion, ifStartedAt: scope.engineStartedAt,
                        mutationID: plan.mutationID, source: source, name: plan.name, mime: plan.mime,
                        consent: plan.consent, reconcileOnly: statusOnly, binding: documents.binding,
                        authorize: authorize)
                }, readback: { asset, authorize in
                    _ = try await documents.client.readManagedAsset(spaceID: scope.spaceID, asset: asset,
                        binding: documents.binding, authorize: authorize)
                })
            if reconcileOnly {
                return try await workflow.reconcile(identity, authorize: { try await lease.validate() })
            }
            return try await workflow.attach(identity, authorize: { try await lease.validate() })
        }
    }

    public func readManagedAsset(_ asset: AnyManagedAssetReference) async throws -> Data {
        try await documents.owner.perform { lease in
            try await documents.client.readManagedAsset(spaceID: scope.spaceID,
                asset: asset, binding: documents.binding, authorize: { try await lease.validate() })
        }
    }

}
