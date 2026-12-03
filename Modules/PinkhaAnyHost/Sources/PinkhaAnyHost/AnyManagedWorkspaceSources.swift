import Foundation
import PinkhaAnyEngine

extension AnyManagedWorkspaceService {
    /// Actual native-resolved network captured by the existing account/run owner.
    /// A host's displayed workspace name is not a substitute for this authority.
    public var networkID: String { documents.binding.networkID }

    /// Prepare once; retain serialized() in the ORIGINAL consumer journal.
    /// There is no Swift-side content store, new source ID or second engine.
    public func prepareManagedSource(_ input: AnyManagedSourceInput,
                                     serverReadableConsent: Bool) throws -> AnyManagedSourceOperation {
        guard serverReadableConsent else { throw AnyEngineError.invalidOperation("explicit server-readable source consent") }
        return try .init(input: input, accountID: scope.accountID, networkID: networkID,
                         spaceID: scope.spaceID, engineStartedAt: scope.engineStartedAt)
    }

    /// retainOutcome must durably record the verified historical outcome in the
    /// caller's existing journal before returning. It runs before the owner's
    /// final awaited lifetime check. A later failure never means "not committed".
    /// Keep the exact operation and use recoverManagedSource after an uncertain reply.
    public func commitManagedSource(_ operation: AnyManagedSourceOperation, serverReadableConsent: Bool,
        retainOutcome: @escaping @Sendable (AnyManagedSourceOutcome) async throws -> Void) async throws -> AnyManagedSourceOutcome {
        try await managedSourceOperation(operation, action: "commit", consent: serverReadableConsent, retainOutcome: retainOutcome)
    }

    /// Native read-only reconciliation: no reservation, adoption, root creation
    /// or append. An absent native operation is unresolved, never an ACK.
    public func recoverManagedSource(_ operation: AnyManagedSourceOperation, serverReadableConsent: Bool,
        retainOutcome: @escaping @Sendable (AnyManagedSourceOutcome) async throws -> Void) async throws -> AnyManagedSourceOutcome {
        try await managedSourceOperation(operation, action: "recover", consent: serverReadableConsent, retainOutcome: retainOutcome)
    }

    public func resolveManagedSource(_ source: AnyManagedSourceKey) async throws -> AnyManagedSourceOutcome {
        try await documents.owner.perform { lease in
            try await requireManagedSourceCapability(lease)
            let value = try await documents.client.requestManagedDocumentJSON(method: "POST",
                path: managedSourcePath + ["resolve"], body: .object(["source": source.json]),
                binding: documents.binding, authorize: { try await lease.validate() })
            let result = try AnyManagedSourceOutcome.decode(value, accountID: scope.accountID, networkID: networkID,
                spaceID: scope.spaceID, workspaceID: source.workspaceID, expectedState: .resolved)
            guard result.identity.source == source else { throw AnyHostError.wrongWorkspace }
            return result
        }
    }

    /// Identity remains inspectable after a genuine editor removes the importer
    /// paragraph. Import overwrite remains refused if that projection is absent.
    public func inspectManagedSource(objectID: String, workspaceID: String) async throws -> AnyManagedSourceOutcome {
        guard AnyManagedDocumentTransport.validComponent(objectID) else { throw AnyEngineError.invalidEndpoint }
        return try await documents.owner.perform { lease in
            try await requireManagedSourceCapability(lease)
            let value = try await documents.client.requestManagedDocumentJSON(method: "GET",
                path: managedSourcePath + [objectID, "identity"], binding: documents.binding,
                authorize: { try await lease.validate() })
            let result = try AnyManagedSourceOutcome.decode(value, accountID: scope.accountID, networkID: networkID,
                spaceID: scope.spaceID, workspaceID: workspaceID, expectedState: .inspected)
            guard NativeSourceContract.exact(result.reference.objectID, objectID) else { throw AnyHostError.wrongWorkspace }
            return result
        }
    }

    private var managedSourcePath: [String] { ["v1", "pinkha", "bound", "spaces", scope.spaceID, "managed-sources"] }

    private func requireManagedSourceCapability(_ lease: AnyHostLease) async throws {
        try await documents.client.requireNativeAccountRun(documents.binding)
        let caps = try await documents.client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"],
            maximumResponseBytes: 65_536, authorize: { try await lease.validate() })
        guard caps["managedSourceBinding"]?.integer == 1, caps["managedSourceIdentityAdmission"]?.integer == 1 else {
            throw AnyEngineError.incompatibleSchema("native source-v1 and common document admission")
        }
        try await documents.client.requireNativeAccountRun(documents.binding)
        try await lease.validate()
    }

    private func managedSourceOperation(_ operation: AnyManagedSourceOperation, action: String, consent: Bool,
        retainOutcome: @escaping @Sendable (AnyManagedSourceOutcome) async throws -> Void) async throws -> AnyManagedSourceOutcome {
        guard consent, action == "commit" || action == "recover" else {
            throw AnyEngineError.invalidOperation("explicit source operation and consent")
        }
        try operation.requireAuthority(self)
        let body: AnyJSON = .object(["input": operation.input.json, "ifStartedAt": .string(operation.engineStartedAt),
            "serverReadableConsent": .bool(true)])
        guard try JSONEncoder().encode(body).count <= 1 << 20 else { throw AnyEngineError.readLimit }
        return try await documents.owner.perform { lease in
            try await requireManagedSourceCapability(lease)
            // This original transport retains the successful bound receipt
            // before any later lease await; it creates no independent owner.
            let response = try await documents.client.dispatchBoundJSONResponse(method: "POST",
                path: managedSourcePath + [action], body: body, binding: documents.binding,
                maximumResponseBytes: 1 << 20, authorize: { try await lease.validate() })
            let result = try AnyManagedSourceOutcome.decode(response.response.body,
                accountID: scope.accountID, networkID: networkID, spaceID: scope.spaceID,
                workspaceID: operation.input.source.workspaceID, operation: operation)
            try await retainOutcome(result)
            return result
        }
    }
}
