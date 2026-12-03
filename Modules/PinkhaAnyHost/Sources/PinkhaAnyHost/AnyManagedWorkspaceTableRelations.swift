import PinkhaAnyEngine
import PinkhaAnyIntegration

/// The original complete-window read service is independent of table/rich,
/// relation and general mutation activation. It grants no future write lease.
public struct AnyStructuralWindowReadCapabilities: Sendable {
    public let original: AnyJSON
    public let serviceAvailable: Bool
    init(_ value: AnyJSON) throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(value)
        original = value; serviceAvailable = true
    }
}

/// This is the original property/catalog read declaration, not relation-write
/// activation. The original application policy and native readers stay intact.
public struct AnyStructuralPropertyReadCapabilities: Sendable {
    public let original: AnyJSON
    public let serviceAvailable: Bool
    init(_ value: AnyJSON) throws {
        try AnyNativePropertyStore.requireCapability(value, "nativeDocumentTypePolicy")
        original = value; serviceAvailable = true
    }
}

extension AnyManagedWorkspaceService {
    /// Uses the existing workspace owner, binding and exact native decoder.
    /// No StructuralDocumentStore, structural journal or writer admission is
    /// constructed. The caller supplies its genuine epoch comparison input.
    public func readStructuralWindow(objectID: String, epochCID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyTorahQuoteRead {
        _ = try AnyStructuralContract.id(epochCID)
        let documents = documents
        return try await withTableRelationRead(objectID: objectID, authorize: authorize) { lease, scopedAuthorize in
            let root = ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID, "objects", objectID, "structural"]
            let capabilities = try await documents.client.requestStructuralJSON(method: "GET", path: root + ["capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            _ = try AnyStructuralWindowReadCapabilities(capabilities)
            let response = try await documents.client.requestStructuralJSON(method: "POST", path: root + ["torah-quote", "read"],
                body: .object(["Contract": .string(AnyTorahQuoteContract.contract), "ObjectID": .string(objectID),
                               "EpochCID": .string(epochCID)]), binding: documents.binding, authorize: scopedAuthorize)
            let envelope = try AnyStructuralNativeEnvelope(response)
            return try AnyTorahQuoteRead(envelope.requireResult(), workspace: lease.workspace,
                                         objectID: objectID, expectedEpoch: epochCID)
        }
    }

    /// Original catalog and property snapshots retain unknown/orphan values,
    /// original native policy, and the original bounded read/fence algorithm.
    /// Snapshot permission fields do not activate the new relation mutation.
    public func readStructuralProperties(objectID: String, policy: AnyNativePropertyPolicy,
        catalog: AnyNativePropertyCatalog? = nil,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyNativePropertySnapshot {
        let documents = documents
        return try await withTableRelationRead(objectID: objectID, authorize: authorize) { lease, _ in
            let reader = try AnyNativePropertyStore(client: documents.client, workspace: lease.workspace, policy: policy)
            return try await reader.read(objectID: objectID, lease: lease, catalog: catalog)
        }
    }

    public func readStructuralPropertyCatalog(objectID: String, policy: AnyNativePropertyPolicy,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyNativePropertyCatalog {
        let documents = documents
        return try await withTableRelationRead(objectID: objectID, authorize: authorize) { lease, _ in
            let reader = try AnyNativePropertyStore(client: documents.client, workspace: lease.workspace, policy: policy)
            return try await reader.catalog(lease: lease)
        }
    }

    public func structuralWindowReadCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralWindowReadCapabilities {
        let value = try await tableRelationCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }
    public func structuralTableSourceCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralTableSourceCapabilities {
        let value = try await tableRelationCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }
    public func structuralRelationValueCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralRelationValueCapabilities {
        let value = try await tableRelationCapabilityBody(objectID: objectID, authorize: authorize)
        return try .init(value)
    }
    public func structuralPropertyReadCapabilities(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralPropertyReadCapabilities {
        let documents = documents
        return try await withTableRelationRead(objectID: objectID, authorize: authorize) { _, scopedAuthorize in
            let value = try await documents.client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"],
                authorize: scopedAuthorize)
            return try AnyStructuralPropertyReadCapabilities(value)
        }
    }

    private func tableRelationCapabilityBody(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyJSON {
        let documents = documents
        return try await withTableRelationRead(objectID: objectID, authorize: authorize) { lease, scopedAuthorize in
            try await documents.client.requestStructuralJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID, "objects", objectID, "structural", "capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
        }
    }

    /// One read borrow of the existing owner. Original property subrequests
    /// keep their own account/lifetime/ACL fences; this adds the captured native
    /// run and managed-object/current permission checks around final delivery.
    private func withTableRelationRead<Value: Sendable>(objectID: String,
        authorize: @escaping @Sendable () async throws -> Void,
        _ body: @escaping @Sendable (AnyHostLease, @escaping @Sendable () async throws -> Void) async throws -> Value
    ) async throws -> Value {
        _ = try AnyStructuralContract.id(objectID)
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
            let result = try await body(lease, scopedAuthorize)
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            try await scopedAuthorize(); try Task.checkCancellation()
            return result
        }
    }
}
