import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Reads through this workspace's existing owner and native binding. This
    /// entry creates no writer Store or journal and requires no mutation flags.
    /// Native read permission and the captured lifetime are checked again before
    /// the exact typed window is delivered to the caller.
    public func readStructuralAssetReferences(objectID: String, epochCID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralManagedAssetReferenceRead {
        _ = try AnyStructuralContract.id(objectID)
        _ = try AnyStructuralContract.id(epochCID)
        let documents = documents
        return try await documents.owner.perform { lease in
            guard lease.generation == documents.scope.generation,
                  AnyStructuralContract.exact(lease.workspace.accountID, documents.scope.accountID),
                  AnyStructuralContract.exact(lease.workspace.spaceID, documents.scope.spaceID) else {
                throw AnyStructuralEditorError.wrongScope
            }
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize(); try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let root = ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                        "objects", objectID, "structural"]
            let capabilities = try await documents.client.requestStructuralJSON(method: "GET",
                path: root + ["capabilities"], binding: documents.binding, authorize: scopedAuthorize)
            try AnyStructuralManagedAssetReadCapabilities(capabilities).requireService()
            let response = try await documents.client.requestStructuralJSON(method: "POST",
                path: root + ["complete-rich", "assets", "reference", "read"],
                body: .object(["Contract": .string(AnyStructuralManagedAssetContract.read),
                               "ObjectID": .string(objectID), "EpochCID": .string(epochCID)]),
                binding: documents.binding, authorize: scopedAuthorize)
            let envelope = try AnyStructuralNativeEnvelope(response)
            let read = try AnyStructuralManagedAssetReferenceRead(envelope.requireResult(),
                workspace: lease.workspace, objectID: objectID, expectedEpoch: epochCID)
            // This is read delivery, so no journal/ACK boundary prevents a
            // current native classification/ACL and account/run recheck.
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            try await scopedAuthorize(); try Task.checkCancellation()
            return read
        }
    }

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
