import Foundation
import PinkhaAnyEngine

/// Versioned native extensions. The service borrows its original account/Space
/// owner and writes only through the existing authenticated native runtime.
extension AnyManagedWorkspaceService {
    public func unifiedManagedCapabilities() async throws -> AnyJSON {
        try await unifiedRequest(method: "GET", suffix: ["capabilities"])
    }

    /// Body: operationId/logicalId/action and ORIGINAL native CAS capture.
    /// `reconcileOnly: true` may observe signed history after an engine restart;
    /// it never dispatches the captured mutation again. A committed receipt is
    /// historical evidence, not a claim that the current document still matches.
    public func unifiedManagedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await unifiedRequest(method: "POST", suffix: [objectID, "mutations"], body: body)
    }

    /// Native keyset query. Search covers title/description; tags are exact.
    /// State is `active`, `trash`, or `all`; no second index is constructed.
    public func unifiedManagedQuery(body: AnyJSON) async throws -> AnyJSON {
        try await unifiedRequest(method: "POST", suffix: ["query"], body: body)
    }

    public func unifiedManagedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await unifiedRequest(method: "POST", suffix: [objectID, "history", "query"], body: body)
    }

    /// The native signed historical projection preserves its original fields.
    /// Only `objects` and `editor_blocks` are admitted; asset bytes are read via
    /// the authenticated asset API rather than exposed by a generic history read.
    public func unifiedManagedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await unifiedRequest(method: "POST", suffix: [objectID, "history", "view"], body: body)
    }

    private func unifiedRequest(method: String, suffix: [String], body: AnyJSON? = nil) async throws -> AnyJSON {
        if let body, try JSONEncoder().encode(body).count > 1 << 20 {
            throw AnyEngineError.readLimit
        }
        return try await documents.owner.perform { lease in
            let result = try await documents.boundRequest(method: method, suffix: suffix, body: body,
                authorize: { try await lease.validate() })
            try await lease.validate()
            return result
        }
    }
}
