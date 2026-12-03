import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Each view is discovered independently through the existing managed owner.
    /// Merely constructing a view neither activates native mutation nor borrows
    /// another account/engine. Read has no append-capability dependency.
    public func structuralAssetReadCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralManagedAssetReadCapabilities {
        let value = try await structuralAssetCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }
    public func structuralAssetAppendCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralManagedAssetAppendCapabilities {
        let value = try await structuralAssetCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }
    public func structuralAssetReferenceCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralManagedAssetReferenceCapabilities {
        let value = try await structuralAssetCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }

    private func structuralAssetCapabilityBody(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyJSON {
        _ = try AnyStructuralContract.id(objectID)
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize(); try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let value = try await documents.client.requestStructuralJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "objects", objectID, "structural", "capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            try await scopedAuthorize(); try Task.checkCancellation()
            return value
        }
    }
}
