import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Reads the new bound interface declaration through the original owner.
    /// No Store/journal is created and no native epoch or operation is activated.
    public func structuralRichCapabilities(
        objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralRichCapabilities {
        _ = try AnyStructuralContract.id(objectID)
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let response = try await documents.client.requestStructuralJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "objects", objectID, "structural", "capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            let result = try AnyStructuralRichCapabilities(response)
            try await scopedAuthorize(); try Task.checkCancellation()
            return result
        }
    }


    /// Separate read-only capability discovery, never inferred from write flags.
    public func structuralRichReadCapabilities(
        objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralRichReadCapabilities {
        _ = try AnyStructuralContract.id(objectID)
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let response = try await documents.client.requestStructuralJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "objects", objectID, "structural", "capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            let result = try AnyStructuralRichReadCapabilities(response)
            try await scopedAuthorize(); try Task.checkCancellation()
            return result
        }
    }

    /// Reads the original typed rich window without entering a writable Store.
    /// The selected owner, native account/run and current managed-object read
    /// authority remain required before the request and before delivery. This
    /// neither opens a structural journal nor activates an epoch or mutation.
    public func readStructuralRichDocument(
        objectID: String,
        epochCID: String? = nil,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralRichReadObservation {
        _ = try AnyStructuralContract.id(objectID)
        if let epochCID { _ = try AnyStructuralContract.id(epochCID) }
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
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let root = ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                        "objects", objectID, "structural"]
            let capabilities = try await documents.client.requestStructuralJSON(
                method: "GET", path: root + ["capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            try AnyStructuralRichReadCapabilities(capabilities).requireService()
            let response = try await documents.client.requestStructuralJSON(
                method: "POST", path: root + ["complete-rich", "read"],
                body: .object(["Contract": .string(AnyStructuralRichReadContract.contract),
                               "ObjectID": .string(objectID), "EpochCID": .string(epochCID ?? "")]),
                binding: documents.binding, authorize: scopedAuthorize)
            let envelope = try AnyStructuralNativeEnvelope(response)
            let read = try AnyStructuralRichReadObservation(envelope.requireResult(),
                workspace: lease.workspace, objectID: objectID, expectedEpoch: epochCID)
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            try await scopedAuthorize(); try Task.checkCancellation()
            return read
        }
    }
}
