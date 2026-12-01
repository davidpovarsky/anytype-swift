import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// An authenticated transport for the bounded Notebook document adapter.
/// The owner supplies the native-resolved network; no endpoint or token is
/// accepted from document metadata, and no second document store is created.
public struct AnyManagedDocumentTransport: Sendable {
    public struct Scope: Equatable, Sendable {
        public let accountID: String
        public let spaceID: String
        public let engineStartedAt: String
        public let generation: UUID
    }

    public let scope: Scope
    // Module-internal access lets the typed managed workspace service reuse this
    // exact authenticated binding and existing owner without opening a session.
    let client: AnyHTTPClient
    let owner: AnyApplicationSession
    let binding: AnyNativeAccountRunBinding

    public static func connect(client: AnyHTTPClient, workspace: AnyTorahWorkspace,
                               expectedNetworkID: String) async throws -> Self {
        guard client.hasManagedAuthorization, Self.validComponent(workspace.spaceID),
              client.expectedAccountID.utf8.elementsEqual(workspace.accountID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        let binding = try await client.nativeAccountRunBinding(expectedNetworkID: expectedNetworkID)
        let capability = try await client.requestJSON(method: "GET", path: ["v1","pinkha","capabilities"])
        guard capability["managedPlaintextDocuments"]?.integer == 1,
              capability["managedDocumentBoundHTTP"]?.integer == 1 else {
            throw AnyEngineError.invalidOperation("managed document native contract")
        }
        let owner = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        do { try await client.requireNativeAccountRun(binding) }
        catch { await owner.revokeAndDrain(); throw error }
        return .init(scope: .init(accountID: workspace.accountID, spaceID: workspace.spaceID,
            engineStartedAt: owner.engineStartedAt, generation: owner.generation),
            client: client, owner: owner, binding: binding)
    }

    /// Attach to the application's already selected account/Space owner. The
    /// product facade never calls close on this borrowed transport; root teardown
    /// revokes and drains the original owner after presentation invalidation.
    public static func attach(client: AnyHTTPClient, session: AnyApplicationSession,
                              expectedNetworkID: String) async throws -> Self {
        let workspace = session.workspace
        guard client.hasManagedAuthorization, Self.validComponent(workspace.spaceID),
              client.expectedAccountID.utf8.elementsEqual(workspace.accountID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        let binding = try await session.perform { lease in
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: expectedNetworkID)
            let capability = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"])
            guard capability["managedPlaintextDocuments"]?.integer == 1,
                  capability["managedDocumentBoundHTTP"]?.integer == 1 else {
                throw AnyEngineError.invalidOperation("managed document native contract")
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate()
            return binding
        }
        return .init(scope: .init(accountID: workspace.accountID, spaceID: workspace.spaceID,
            engineStartedAt: session.engineStartedAt, generation: session.generation),
            client: client, owner: session, binding: binding)
    }

    public func validate() async throws {
        try await owner.perform { _ in try await client.requireNativeAccountRun(binding) }
    }

    public func close() async { await owner.revokeAndDrain() }

    /// Accept only the existing Notebook read/query/single-block patch vocabulary.
    /// The native engine performs final current-ACL and captured-run admission.
    public func request(method: String, path: [String], body: Data?) async throws -> Data {
        guard (body?.count ?? 0) <= 1 << 20 else { throw AnyEngineError.readLimit }
        let value = try body.map { try JSONDecoder().decode(AnyJSON.self, from: $0) }
        let mapped = try Self.boundPath(method: method, path: path, body: value, spaceID: scope.spaceID)
        if method == "PATCH" {
            try Self.requireParagraphEdit(value, engineStartedAt: scope.engineStartedAt)
        }
        return try await owner.perform { lease in
            let result: AnyJSON
            if let mapped {
                result = try await client.requestManagedDocumentJSON(method: method, path: mapped,
                    body: value, binding: binding, authorize: { try await lease.validate() })
            } else {
                try await client.requireNativeAccountRun(binding)
                result = try await client.requestJSON(method: "GET", path: path,
                    maximumResponseBytes: 65_536, authorize: { try await lease.validate() })
                try await client.requireNativeAccountRun(binding)
            }
            return try JSONEncoder().encode(result)
        }
    }

    static func boundPath(method: String, path: [String], body: AnyJSON?, spaceID: String) throws -> [String]? {
        guard path.allSatisfy(validComponent), method != "GET" || body == nil else {
            throw AnyEngineError.invalidOperation("managed document request")
        }
        if method == "GET", path == ["v1","pinkha","capabilities"] { return nil }
        guard path.count >= 4, Array(path.prefix(3)) == ["v1","spaces",spaceID] else {
            throw AnyHostError.wrongWorkspace
        }
        let base = ["v1","pinkha","bound","spaces",spaceID,"managed-documents"]
        if method == "GET", path.count == 6,
           Array(path[3...4]) == ["pinkha","managed-documents"] {
            return base + [path[5]]
        }
        if method == "GET", path.count == 7,
           Array(path[3...4]) == ["pinkha", "managed-documents"], path[6] == "identity" {
            return base + [path[5], "identity"]
        }
        if method == "POST", path.count == 4, path[3] == "query",
           let objectID = body?["objectId"]?.string, validComponent(objectID),
           body?["dataset"]?.string == "editor_blocks" {
            return base + [objectID,"query"]
        }
        guard path.count >= 5, path[3] == "objects" else {
            throw AnyEngineError.invalidOperation("managed document route")
        }
        if method == "GET", path.count == 5 { return base + [path[4],"object"] }
        if method == "GET", path.count == 8,
           Array(path[5...7]) == ["editor","editor_blocks","markdown"] {
            return base + [path[4],"editor","editor_blocks","markdown"]
        }
        if method == "PATCH", path.count == 9,
           Array(path[5...7]) == ["editor","editor_blocks","blocks"] {
            return base + [path[4],"editor","editor_blocks","blocks",path[8]]
        }
        throw AnyEngineError.invalidOperation("managed document route")
    }

    /// Only the exact existing-paragraph CAS body emitted by Notebook is admitted.
    /// Native current-writer authority and the editor version are still checked
    /// transactionally by the server; this boundary cannot grant that authority.
    static func requireParagraphEdit(_ value: AnyJSON?, engineStartedAt: String) throws {
        guard let fields = value?.object,
              Set(fields.keys) == Set(["set", "unset", "ifVersion", "ifStartedAt"]),
              let set = fields["set"]?.object, Set(set.keys) == Set(["text"]),
              let text = set["text"]?.string, text.utf8.count <= 65_536,
              let unset = fields["unset"]?.array, unset.isEmpty,
              let version = fields["ifVersion"]?.string,
              !version.isEmpty, version.utf8.count <= 1024,
              fields["ifStartedAt"]?.string == engineStartedAt,
              !engineStartedAt.isEmpty else {
            throw AnyEngineError.invalidOperation("managed paragraph edit body")
        }
    }

    static func validComponent(_ value: String) -> Bool {
        !value.isEmpty && value != "." && value != ".." && value.utf8.count <= 1024 &&
            value.utf8.allSatisfy { $0 >= 0x21 && $0 <= 0x7e } &&
            !value.contains("/") && !value.contains("\\") &&
            !value.contains("?") && !value.contains("#") && !value.contains("%")
    }
}
