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
}
