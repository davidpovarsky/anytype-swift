import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/// The identity of one active native engine, captured by the server. This is
/// separate from the managed control token and must not be persisted or logged.
public struct AnyNativeAccountRunBinding: Equatable, Sendable,
    CustomStringConvertible, CustomDebugStringConvertible {
    public static let contract = "pinkha-any-http-engine-binding-v1"
    public let accountID: String
    public let networkID: String
    let runID: String

    init(accountID: String, networkID: String, runID: String) throws {
        guard Self.validIdentity(accountID), Self.validIdentity(networkID),
              runID.utf8.count == 64,
              runID.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw AnyEngineError.invalidIdentity("native account/run binding")
        }
        self.accountID = accountID
        self.networkID = networkID
        self.runID = runID
    }

    public var description: String { "AnyNativeAccountRunBinding(redacted)" }
    public var debugDescription: String { description }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.accountID.utf8.elementsEqual(rhs.accountID.utf8)
            && lhs.networkID.utf8.elementsEqual(rhs.networkID.utf8)
            && lhs.runID.utf8.elementsEqual(rhs.runID.utf8)
    }

    static func decode(_ value: AnyJSON, expectedAccountID: String,
                       expectedNetworkID: String) throws -> Self {
        guard let fields = value.object,
              Set(fields.keys) == Set(["contract", "accountId", "networkId", "runId"]),
              let contract = fields["contract"]?.string,
              contract.utf8.elementsEqual(Self.contract.utf8),
              let account = fields["accountId"]?.string,
              let network = fields["networkId"]?.string,
              let run = fields["runId"]?.string else {
            throw AnyEngineError.malformedResponse("native account/run binding")
        }
        let binding = try Self(accountID: account, networkID: network, runID: run)
        guard account.utf8.elementsEqual(expectedAccountID.utf8),
              network.utf8.elementsEqual(expectedNetworkID.utf8) else {
            throw AnyEngineError.accountChanged
        }
        return binding
    }

    func apply(to request: inout URLRequest) {
        request.setValue(accountID, forHTTPHeaderField: "X-Any-Expected-Account-Id")
        request.setValue(runID, forHTTPHeaderField: "X-Any-Expected-Run-Id")
    }

    /// Successful mutations must identify the engine that actually performed
    /// them. The caller retains this acknowledgment before any awaited check.
    func requireResponse(_ response: HTTPURLResponse) throws {
        guard let contract = response.value(forHTTPHeaderField: "X-Any-Binding-Contract"),
              contract.utf8.elementsEqual(Self.contract.utf8),
              let account = response.value(forHTTPHeaderField: "X-Any-Bound-Account-Id"),
              account.utf8.elementsEqual(accountID.utf8),
              let run = response.value(forHTTPHeaderField: "X-Any-Bound-Run-Id"),
              run.utf8.elementsEqual(runID.utf8) else {
            throw AnyEngineError.writeUncertain
        }
    }

    /// Dedicated paths make an older server reject the request before a
    /// mutation; an older unbound route must never be used as a fallback.
    static func requireRoute(method: String, path: [String]) throws {
        guard path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".."
            && !$0.utf8.contains(0) }) else {
            throw AnyEngineError.invalidEndpoint
        }
        let settings = method == "PATCH" && path.count == 6
            && Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"]
            && path[5] == "settings"
        let localProperty = method == "POST" && path.count == 9
            && Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"]
            && path[5] == "properties" && path[7] == "set" && path[8] == "any"
        guard settings || localProperty || isRenditionRoute(method: method, path: path)
            || isStructuralRoute(method: method, path: path)
            || isManagedDocumentRoute(method: method, path: path)
            || isManagedSourceRoute(method: method, path: path) else {
            throw AnyEngineError.invalidOperation("native bound mutation route")
        }
    }

    /// The four prepared-rendition endpoints are independently gated by the
    /// same captured-engine middleware. No original-file endpoint is admitted
    /// by this predicate and no ordinary Attach fallback is permitted.
    static func isRenditionRoute(method: String, path: [String]) -> Bool {
        guard path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".."
            && !$0.utf8.contains(0) }), path.count >= 7,
            Array(path.prefix(2)) == ["v1", "spaces"],
            Array(path[3...4]) == ["pinkha", "migration"] else { return false }
        if method == "GET", path.count == 7,
           Array(path[5...6]) == ["rendition", "capabilities"] { return true }
        guard (8...9).contains(path.count), path[5] == "intents", path[7] == "rendition",
              path[6].utf8.count == 64,
              path[6].utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            return false
        }
        if path.count == 8 { return method == "GET" }
        return (method == "PUT" && path[8] == "prepare")
            || (method == "POST" && path[8] == "commit")
    }

    /// Exact dedicated native routes only. An older binary refuses these;
    /// ordinary editor POST/PATCH is never a structural fallback.
    static func isStructuralRoute(method: String, path: [String]) -> Bool {
        if isStructuralManagedAssetRoute(method: method, path: path) { return true }
        guard path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." && !$0.utf8.contains(0) }),
              (9...10).contains(path.count),
              Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"],
              path[5] == "objects", path[7] == "structural" else { return false }
        let role = path.dropFirst(8).joined(separator: "/")
        if method == "GET" { return role == "capabilities" }
        guard method == "POST" else { return false }
        return ["discover", "read", "source", "capture",
                "activation/capture", "activation/prepare", "activation/commit", "activation/status",
                "epoch/prepare", "epoch/commit", "epoch/status",
                "keyboard/capture", "group/prepare", "group/commit", "group/status",
                "inverse/read", "inverse/capture",
                "torah-quote/capture", "torah-quote/prepare", "torah-quote/commit",
                "torah-quote/status", "torah-quote/read",
                "complete/capture", "complete/keyboard", "complete/prepare",
                "complete/commit", "complete/status",
                "complete-rich/capture", "complete-rich/prepare", "complete-rich/commit",
                "complete-rich/status", "complete-rich/read",
                "complete-table/capture", "complete-table/prepare", "complete-table/commit", "complete-table/status",
                "relation-value/capture", "relation-value/prepare", "relation-value/commit", "relation-value/status"].contains(role)
    }

    /// The asset service has its own exact closed routes. It never enables
    /// ordinary Attach, a wildcard editor operation or a FilesV2 identifier.
    static func isStructuralManagedAssetRoute(method: String, path: [String]) -> Bool {
        guard method == "POST", (11...12).contains(path.count),
              path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." && !$0.utf8.contains(0) }),
              Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"],
              path[5] == "objects", path[7] == "structural" else { return false }
        return ["complete-rich/assets/capture", "complete-rich/assets/prepare",
                "complete-rich/assets/commit", "complete-rich/assets/status",
                "complete-rich/assets/reference/capture", "complete-rich/assets/reference/prepare",
                "complete-rich/assets/reference/commit", "complete-rich/assets/reference/status",
                "complete-rich/assets/reference/read"].contains(path.dropFirst(8).joined(separator: "/"))
    }


    static func isManagedDocumentRoute(method: String, path: [String]) -> Bool {
        guard path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." &&
            $0.utf8.count <= 1024 && $0.utf8.allSatisfy({ $0 >= 0x21 && $0 <= 0x7e }) &&
            !$0.contains("/") && !$0.contains("\\") && !$0.contains("?") &&
            !$0.contains("#") && !$0.contains("%") }),
            (6...11).contains(path.count),
            Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"],
            path[5] == "managed-documents" else { return false }
        if path.count == 6 { return method == "POST" }
        if path.count == 7 {
            return method == "GET" || (method == "POST" && ["query", "creations"].contains(path[6]))
        }
        if path[7] == "assets" && path[6] != "creations" {
            if path.count == 8 { return method == "GET" || method == "POST" }
            return method == "GET" && path.count == 10 && path[9] == "content" &&
                AnyManagedAssetReference.isDigest(path[8])
        }
        if path.count == 8 {
            if path[6] == "creations" {
                return method == "GET" && canonicalManagedCreationUUID(path[7])
            }
            return (method == "GET" && ["object", "identity", "editor-mode"].contains(path[7])) ||
                (method == "POST" && ["query", "mutations"].contains(path[7]))
        }
        if path.count == 9, path[6] == "creations", path[8] == "resume" {
            return method == "POST" && canonicalManagedCreationUUID(path[7])
        }
        // Additive native v1 routes retain the same captured account/run
        // binding. No generic modify or unbound history route is admitted.
        if path.count == 9, path[6] != "creations", path[7] == "history" {
            return method == "POST" && ["query", "view"].contains(path[8])
        }
        guard path.count >= 10, path[7] == "editor", path[8] == "editor_blocks" else { return false }
        if path.count == 10 {
            return (method == "GET" && path[9] == "markdown") ||
                (method == "POST" && path[9] == "blocks")
        }
        return method == "PATCH" && path[9] == "blocks"
    }


    /// Source-derived roots use their own exact native contract and routes.
    /// These paths do not admit ordinary unbound writes or wildcard operations.
    static func isManagedSourceRoute(method: String, path: [String]) -> Bool {
        guard path.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." &&
            $0.utf8.count <= 1024 && $0.utf8.allSatisfy({ $0 >= 0x21 && $0 <= 0x7e }) &&
            !$0.contains("/") && !$0.contains("\\") && !$0.contains("?") &&
            !$0.contains("#") && !$0.contains("%") }),
            (7...8).contains(path.count),
            Array(path.prefix(4)) == ["v1", "pinkha", "bound", "spaces"],
            path[5] == "managed-sources" else { return false }
        if path.count == 7 { return method == "POST" && ["commit", "recover", "resolve"].contains(path[6]) }
        return method == "GET" && path[7] == "identity"
    }

    private static func canonicalManagedCreationUUID(_ value: String) -> Bool {
        guard let id = UUID(uuidString: value), value != "00000000-0000-0000-0000-000000000000" else { return false }
        return value.utf8.elementsEqual(id.uuidString.lowercased().utf8)
    }

    private static func validIdentity(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 4096
            && value.utf8.allSatisfy({ $0 > 32 && $0 != 127 })
    }
}

/// A known acknowledgment in the original native account/run. Keeping it
/// separate lets a caller reconcile a later lease failure without resending.
public struct AnyNativeBoundMutationResponse: Sendable {
    public let binding: AnyNativeAccountRunBinding
    public let response: AnyHTTPJSONResponse
}
