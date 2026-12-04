@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Reads explicit native source availability without constructing a writer
    /// Store, opening a journal, activating an epoch or granting a lease.
    /// Missing capability fields and errors never fall back to original v2.
    public func structuralCompleteWindowCapabilities(
        objectID: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralCompleteWindowCapabilities {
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
            let result = try AnyStructuralCompleteWindowCapabilities(response)
            try await scopedAuthorize()
            try Task.checkCancellation()
            return result
        }
    }

    /// Borrows this workspace's original client and application session for one
    /// document editor lifetime. The caller supplies its already-open protected
    /// structural journal and keeps the body suspended until the editor closes.
    ///
    /// Admission validates the original account, network, Space, managed object
    /// class, and native runtime capabilities. Opening this scope neither
    /// activates an epoch nor resumes a retained operation. The body explicitly
    /// chooses those actions through the original structural document store.
    ///
    /// Every return path retires the document store and awaits any admitted
    /// operation before releasing the application lease. The application owner
    /// and caller's journal remain available to their existing owners.
    public func withStructuralDocument<Value: Sendable>(
        objectID: String,
        journal: AnyStructuralIntentJournal,
        authorize: @escaping @Sendable () async throws -> Void,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        _ = try AnyStructuralContract.id(objectID)
        try documents.requireWorkspace(journal.workspace)
        guard AnyStructuralContract.exact(journal.networkID, documents.binding.networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            // The identity/class route remains valid after structural controls;
            // reading legacy editor rows here would reject a valid document.
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let store = try await AnyStructuralDocumentStore.connect(
                client: documents.client, session: documents.owner, objectID: objectID,
                networkID: documents.binding.networkID, journal: journal,
                authorize: scopedAuthorize)
            do {
                let value = try await body(store)
                await store.revokeAndDrain()
                try await scopedAuthorize()
                return value
            } catch {
                await store.revokeAndDrain()
                throw error
            }
        }
    }
}

extension AnyManagedWorkspaceService {
    /// Original Native-owner integration only. NativeApplication surrounds
    /// this lower-layer candidate with actual Runtime-generation comparisons.
    /// The startup also seals the original native account/run, which must equal
    /// this scope's own live binding; an old token cannot bind to a new run.
    /// This method supplies its own session, never caller-created owner fields.
    @_spi(ManagedStructuralWriterRuntime)
    public func bindManagedExperimentalStructuralOwner(
        startup: AnyManagedExperimentalStructuralStartup,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralOwner {
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            let selected = try startup.bindOriginalOwner(binding: documents.binding,
                                                         applicationGeneration: documents.owner.generation)
            try await scopedAuthorize(); try Task.checkCancellation()
            return selected
        }
    }

    /// Reads configured experiment admission only. This neither constructs a
    /// selected startup nor opens a writer; the ordinary read owner is reused.
    public func managedExperimentalStructuralCapabilities(
        objectID: String, authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralCapabilities {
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
            let value = try await documents.client.requestStructuralJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "objects", objectID, "structural", "capabilities"],
                binding: documents.binding, authorize: scopedAuthorize)
            let result = try AnyManagedExperimentalStructuralCapabilities(value)
            try await scopedAuthorize(); try Task.checkCancellation()
            return result
        }
    }

    /// Explicit experimental overload. The selected startup/owner is supplied
    /// by the existing Native application; capability JSON cannot create it.
    /// The original client, session, managed-object classification, protected
    /// journal and revoke/drain boundary are shared with the ordinary scope.
    public func withStructuralDocument<Value: Sendable>(
        objectID: String, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        requiredContract: AnyManagedStructuralWriterContract = .keyboard,
        authorize: @escaping @Sendable () async throws -> Void,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        _ = try AnyStructuralContract.id(objectID)
        try documents.requireWorkspace(journal.workspace)
        guard AnyStructuralContract.exact(journal.networkID, documents.binding.networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        let documents = documents
        try experimentalOwner.requireCurrentOwner(binding: documents.binding,
                                                   applicationGeneration: documents.owner.generation)
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let store = try await AnyStructuralDocumentStore.connectExperimental(
                client: documents.client, session: documents.owner, objectID: objectID,
                networkID: documents.binding.networkID, journal: journal,
                experimentalOwner: experimentalOwner, requiredContract: requiredContract,
                authorize: scopedAuthorize)
            do {
                let value = try await body(store)
                await store.revokeAndDrain()
                try await scopedAuthorize()
                return value
            } catch {
                await store.revokeAndDrain()
                throw error
            }
        }
    }
}
