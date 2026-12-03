import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyNativeCreationError: Error, Equatable, Sendable {
    case invalidIntent
    case contentConflict
    case journalUnavailable
    case corruptJournal
    case journalFull
    case writeUncertain
    case createdObjectIncomplete(String)
}

/// No user title/body enters the metadata journal, only its typed fingerprint.
public struct AnyNativeCreationIdentity: Codable, Equatable, Sendable {
    public let workspace: AnyTorahWorkspace
    public let mutationID: String
    public let kind: String
    public let fingerprint: String
    public var key: String {
        AnyContentDigest.sha256(Data(
            [workspace.accountID, workspace.spaceID, kind, mutationID]
                .map { "\($0.utf8.count):\($0)" }.joined(separator: "|").utf8))
    }
    public init(workspace: AnyTorahWorkspace, mutationID: String,
                kind: String, fingerprint: String) throws {
        guard Self.isHex(mutationID, count: 32), Self.isHex(fingerprint, count: 64),
              ["object", "editorBlock", "fileAttachment", "managedDocumentWorkflow", "managedDocumentNativeV2"].contains(kind) else { throw AnyNativeCreationError.invalidIntent }
        self.workspace = workspace; self.mutationID = mutationID
        self.kind = kind; self.fingerprint = fingerprint
    }
    private enum CodingKeys: String, CodingKey { case workspace, mutationID, kind, fingerprint }
    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(workspace: c.decode(AnyTorahWorkspace.self, forKey: .workspace),
            mutationID: c.decode(String.self, forKey: .mutationID),
            kind: c.decode(String.self, forKey: .kind), fingerprint: c.decode(String.self, forKey: .fingerprint))
    }
    static func isHex(_ value: String, count: Int) -> Bool {
        value.utf8.count == count && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}

public struct AnyNativeObjectCreationIntent: Codable, Equatable, Sendable {
    public let workspace: AnyTorahWorkspace
    public let mutationID: String
    public let typeID: String
    public let collections: [String]
    public let initialProperties: AnyJSON
    public let bookmarkDefinitionFrame: String?
    /// Explicit consent to server-readable content. Nil preserves the legacy encrypted intent.
    public let managedPlaintext: Bool?
    public let fingerprint: String
    public var identity: AnyNativeCreationIdentity {
        // Every field is checked at construction/decoding.
        try! .init(workspace: workspace, mutationID: mutationID, kind: "object", fingerprint: fingerprint)
    }
    public init(workspace: AnyTorahWorkspace, mutationID: String, typeID: String,
                collections: [String] = [], initialProperties: AnyJSON,
                bookmarkDefinitionFrame: String? = nil, managedPlaintext: Bool = false) throws {
        guard AnyNativeCreationIdentity.isHex(mutationID, count: 32),
              AnyEditorBlock.validID(typeID), collections.count <= 128,
              collections.allSatisfy(AnyEditorBlock.validID),
              Set(collections).count == collections.count,
              let groups = initialProperties.object,
              groups.values.allSatisfy({ $0.object != nil }),
              initialProperties["any"]?["type"] == nil,
              initialProperties["any"]?["collections"] == nil else {
            throw AnyNativeCreationError.invalidIntent
        }
        if managedPlaintext {
            guard typeID == "page", collections.isEmpty, bookmarkDefinitionFrame == nil,
                  groups.keys.allSatisfy({ $0 == "any" }),
                  (groups["any"]?.object ?? [:]).allSatisfy({ $0.key == "name" && $0.value.string != nil }) else {
                throw AnyNativeCreationError.invalidIntent
            }
        }
        if let bookmarkDefinitionFrame {
            try AnyNativeBookmarkCreationFrame.validateToken(bookmarkDefinitionFrame)
            guard initialProperties["any"]?["template"] == nil else {
                throw AnyNativeCreationError.invalidIntent
            }
        }
        let collections = collections.sorted()
        // Preserve every legacy nil-frame fingerprint byte. A guarded Bookmark
        // intent has a separate domain and freezes the exact opaque condition;
        // a fresh definition read can never silently replace this intent.
        var canonicalFields: [String: AnyJSON] = [
            "domain": .string(managedPlaintext ? "pinkha-any-object-intent/managed-v1" : (bookmarkDefinitionFrame == nil
                ? "pinkha-any-object-intent/v1" : "pinkha-any-object-intent/bookmark-v1")),
            "account": .string(workspace.accountID), "space": .string(workspace.spaceID),
            "mutationID": .string(mutationID), "type": .string(typeID),
            "collections": .array(collections.map(AnyJSON.string)), "properties": initialProperties]
        if let bookmarkDefinitionFrame {
            canonicalFields["bookmarkDefinitionFrame"] = .string(bookmarkDefinitionFrame)
        }
        if managedPlaintext { canonicalFields["managedPlaintext"] = .bool(true) }
        self.fingerprint = AnyContentDigest.sha256(try AnyHostCanonical.bytes(.object(canonicalFields)))
        self.workspace = workspace; self.mutationID = mutationID; self.typeID = typeID
        self.collections = collections; self.initialProperties = initialProperties
        self.bookmarkDefinitionFrame = bookmarkDefinitionFrame
        self.managedPlaintext = managedPlaintext ? true : nil
    }
    private enum CodingKeys: String, CodingKey {
        case workspace, mutationID, typeID, collections, initialProperties, fingerprint, bookmarkDefinitionFrame, managedPlaintext
    }
    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(workspace: c.decode(AnyTorahWorkspace.self, forKey: .workspace),
            mutationID: c.decode(String.self, forKey: .mutationID),
            typeID: c.decode(String.self, forKey: .typeID),
            collections: c.decode([String].self, forKey: .collections),
            initialProperties: c.decode(AnyJSON.self, forKey: .initialProperties),
            bookmarkDefinitionFrame: c.decodeIfPresent(String.self, forKey: .bookmarkDefinitionFrame),
            managedPlaintext: c.decodeIfPresent(Bool.self, forKey: .managedPlaintext) ?? false)
        guard try c.decode(String.self, forKey: .fingerprint) == fingerprint else {
            throw AnyNativeCreationError.contentConflict
        }
    }
    var body: AnyJSON {
        var fields: [String: AnyJSON] = ["type": .string(typeID),
            "collections": .array(collections.map(AnyJSON.string)), "initialProperties": initialProperties]
        if let bookmarkDefinitionFrame { fields["bookmarkDefinitionFrame"] = .string(bookmarkDefinitionFrame) }
        if managedPlaintext == true { fields["managedPlaintext"] = .bool(true) }
        return .object(fields)
    }
}

public enum AnyNativeCreationState: Codable, Equatable, Sendable {
    case reserved
    case created(String)
    case verified(String)
    public var objectID: String? {
        switch self { case .reserved: nil; case .created(let id), .verified(let id): id }
    }
}
public struct AnyNativeCreationReservation: Sendable {
    public let state: AnyNativeCreationState
    public let ownsDispatch: Bool
    public init(state: AnyNativeCreationState, ownsDispatch: Bool) {
        self.state = state; self.ownsDispatch = ownsDispatch
    }
}

/// One durable owner per account/Space. Reserve is persisted before dispatch;
/// unknown dispatch is retained, never converted to a fresh-object retry.
public protocol AnyNativeCreationJournaling: Sendable {
    var workspace: AnyTorahWorkspace { get }
    func reserve(_ identity: AnyNativeCreationIdentity) async throws -> AnyNativeCreationReservation
    func record(_ state: AnyNativeCreationState, identity: AnyNativeCreationIdentity) async throws
    func lookup(_ identity: AnyNativeCreationIdentity) async throws -> AnyNativeCreationState?
}

extension AnyNativeCreationJournaling {
    /// Authorization may suspend after reserve. Confirm the same durable owner
    /// and unresolved intention again at the existing native dispatch boundary.
    func requireReservedOwnership(_ identity: AnyNativeCreationIdentity) async throws {
        guard try await lookup(identity) == .reserved else {
            throw AnyNativeCreationError.writeUncertain
        }
    }
}

public actor AnyNativeObjectCreator {
    public nonisolated let workspace: AnyTorahWorkspace
    private let journal: any AnyNativeCreationJournaling
    private let dispatch: @Sendable (AnyNativeObjectCreationIntent, @escaping @Sendable () async throws -> Void) async throws -> String
    private let inspect: @Sendable (String) async throws -> AnyJSON
    private let validateContract: @Sendable (AnyNativeObjectCreationIntent) async throws -> Void
    private let validateManagedStorage: @Sendable (String) async throws -> Void
    private let bookmarkCreationFrameFactory: (@Sendable () throws -> AnyNativeBookmarkCreationFrameReader)?
    private let fileAttachmentFactory: (@Sendable () throws -> AnyNativeFileAttachmentCreator)?

    public init(client: AnyHTTPClient, workspace: AnyTorahWorkspace,
                journal: any AnyNativeCreationJournaling) throws {
        guard client.expectedAccountID == workspace.accountID, journal.workspace == workspace else {
            throw AnyHostError.wrongWorkspace
        }
        self.workspace = workspace; self.journal = journal
        // One attachment owner per existing object/journal owner. Reopening an
        // attachment sheet must not discard a real, not-yet-durable native ACK.
        let attachments = try AnyNativeFileAttachmentCreator(client: client, workspace: workspace, journal: journal)
        self.fileAttachmentFactory = { attachments }
        // Preserve ordinary creation's existing workspace admission. The
        // Bookmark-specific native identity bounds apply when its reader is
        // requested, without adding a restriction to the legacy constructor.
        self.bookmarkCreationFrameFactory = { try .init(client: client, workspace: workspace) }
        self.validateContract = { intent in
            let value = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"])
            guard value["contract"]?.string == "pinkha-torah-native-v1",
                  value["currentWriterObjectCreate"]?.integer == 1 else {
                throw AnyEngineError.incompatibleSchema("current-writer native object creation unavailable")
            }
            if intent.managedPlaintext == true, value["managedPlaintextDocuments"]?.integer != 1 {
                throw AnyEngineError.incompatibleSchema("managed plaintext documents unavailable")
            }
            if intent.bookmarkDefinitionFrame != nil {
                guard value["nativeBookmarkObjectCreate"]?.integer == 1 else {
                    throw AnyEngineError.incompatibleSchema("native Bookmark definition condition unavailable")
                }
            }
        }
        self.validateManagedStorage = { id in
            let value = try await client.requestJSON(method: "GET",
                path: ["v1", "spaces", workspace.spaceID, "pinkha", "managed-documents", id])
            guard value["objectId"]?.string == id, value["spaceId"]?.string == workspace.spaceID,
                  value["managedPlaintext"]?.bool == true else {
                throw AnyNativeCreationError.createdObjectIncomplete(id)
            }
        }
        self.dispatch = { intent, authorize in
            let value = try await client.requestJSON(method: "POST",
                path: ["v1", "spaces", workspace.spaceID, "pinkha", "objects"],
                body: intent.body, authorize: authorize)
            let id = try value.requireString("objectId")
            guard AnyEditorBlock.validID(id) else { throw AnyNativeCreationError.writeUncertain }
            return id
        }
        self.inspect = { id in
            let value = try await client.requestJSON(method: "GET",
                path: ["v1", "spaces", workspace.spaceID, "objects", id])
            guard value["objectId"]?.string == id, let record = value["record"],
                  record["id"]?.string == id, record["spaceId"]?.string == workspace.spaceID else {
                throw AnyNativeCreationError.createdObjectIncomplete(id)
            }
            return record
        }
    }

    /// Injection for crash/cancellation contracts; production uses native HTTP.
    init(workspace: AnyTorahWorkspace, journal: any AnyNativeCreationJournaling,
         dispatch: @escaping @Sendable (AnyNativeObjectCreationIntent, @escaping @Sendable () async throws -> Void) async throws -> String,
         inspect: @escaping @Sendable (String) async throws -> AnyJSON,
         validateContract: @escaping @Sendable () async throws -> Void = {},
         validateManagedStorage: @escaping @Sendable (String) async throws -> Void = { id in
             throw AnyNativeCreationError.createdObjectIncomplete(id)
         }) {
        self.workspace = workspace; self.journal = journal; self.dispatch = dispatch; self.inspect = inspect
        self.validateContract = { _ in try await validateContract() }
        self.validateManagedStorage = validateManagedStorage
        self.bookmarkCreationFrameFactory = nil
        self.fileAttachmentFactory = nil
    }

    /// Reuses this owner's original client, workspace and journal. Creating the
    /// service neither opens another journal nor admits a native mutation.
    public func makeFileAttachmentCreator() throws -> AnyNativeFileAttachmentCreator {
        guard let fileAttachmentFactory else {
            throw AnyEngineError.incompatibleSchema("native file attachment client unavailable")
        }
        return try fileAttachmentFactory()
    }

    /// Reads a definition condition with this creator's original native client
    /// and workspace. It does not reserve or dispatch an object mutation.
    public func makeBookmarkCreationFrameReader() throws -> AnyNativeBookmarkCreationFrameReader {
        guard let bookmarkCreationFrameFactory else {
            throw AnyEngineError.incompatibleSchema("native Bookmark definition reader unavailable")
        }
        return try bookmarkCreationFrameFactory()
    }

    public func recordedObjectID(for intent: AnyNativeObjectCreationIntent) async throws -> String? {
        guard intent.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        return try await journal.lookup(intent.identity)?.objectID
    }

    public func ensureObject(_ intent: AnyNativeObjectCreationIntent,
        authorize: @escaping @Sendable () async throws -> Void,
        onNativeConfirmed: @escaping @Sendable (String) async throws -> Void = { _ in }
    ) async throws -> String {
        try await ensureObjectUsing(intent, authorize: authorize, onNativeConfirmed: onNativeConfirmed,
            dispatch: dispatch, inspect: inspect, validateContract: validateContract,
            validateManagedStorage: validateManagedStorage)
    }

    /// The product workspace reuses this creator and journal. Only the HTTP
    /// backend changes to the exact captured account/run's dedicated routes.
    func ensureManagedObject(_ intent: AnyNativeObjectCreationIntent,
        transport: AnyManagedDocumentTransport,
        authorize: @escaping @Sendable () async throws -> Void,
        onNativeConfirmed: @escaping @Sendable (String) async throws -> Void = { _ in }
    ) async throws -> String {
        try transport.requireWorkspace(workspace)
        guard intent.managedPlaintext == true else { throw AnyNativeCreationError.invalidIntent }
        return try await ensureObjectUsing(intent, authorize: authorize, onNativeConfirmed: onNativeConfirmed,
            dispatch: { intent, authorize in
                let value = try await transport.boundRequest(method: "POST", suffix: [],
                    body: intent.body, authorize: authorize)
                let id = try value.requireString("objectId")
                guard AnyManagedDocumentTransport.validComponent(id) else {
                    throw AnyNativeCreationError.writeUncertain
                }
                return id
            },
            inspect: { id in try await transport.managedObjectRecord(id: id, authorize: authorize) },
            validateContract: { _ in try await transport.validate() },
            validateManagedStorage: { id in try await transport.requireManagedObject(id: id, authorize: authorize) })
    }

    private func ensureObjectUsing(_ intent: AnyNativeObjectCreationIntent,
        authorize: @escaping @Sendable () async throws -> Void,
        onNativeConfirmed: @escaping @Sendable (String) async throws -> Void,
        dispatch: @escaping @Sendable (AnyNativeObjectCreationIntent, @escaping @Sendable () async throws -> Void) async throws -> String,
        inspect: @escaping @Sendable (String) async throws -> AnyJSON,
        validateContract: @escaping @Sendable (AnyNativeObjectCreationIntent) async throws -> Void,
        validateManagedStorage: @escaping @Sendable (String) async throws -> Void
    ) async throws -> String {
        guard intent.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        try Task.checkCancellation()
        try await authorize()
        try await validateContract(intent)
        try Task.checkCancellation()
        try await authorize()
        let reservation = try await journal.reserve(intent.identity)
        if !reservation.ownsDispatch, reservation.state == .reserved {
            throw AnyNativeCreationError.writeUncertain
        }
        let journal = journal, dispatch = dispatch, inspect = inspect
        let validateManagedStorage = validateManagedStorage
        // Await this worker even if the caller is cancelled. Its session lease
        // must not drain until the original native/SDK receipts are persisted.
        let fence = AnyCreationDispatchFence()
        let id = try await withTaskCancellationHandler {
          let worker = Task.detached { () async throws -> String in
            let id: String
            var state = reservation.state
            if reservation.ownsDispatch {
                do {
                    id = try await dispatch(intent) {
                        try fence.check()
                        try await authorize()
                        try await journal.requireReservedOwnership(intent.identity)
                        try fence.beginDispatch()
                    }
                }
                catch let recovery as AnyObjectCreationUncertain {
                    guard recovery.spaceID == intent.workspace.spaceID,
                          AnyEditorBlock.validID(recovery.objectID) else {
                        throw AnyNativeCreationError.writeUncertain
                    }
                    // Preserve the known original-scope ID even when the
                    // generic journal cannot finish; Hanlin may still settle
                    // its independent metadata-only recovery sidecar.
                    try? await journal.record(.created(recovery.objectID), identity: intent.identity)
                    throw AnyNativeCreationError.createdObjectIncomplete(recovery.objectID)
                }
                catch { throw AnyNativeCreationError.writeUncertain }
                guard AnyEditorBlock.validID(id) else { throw AnyNativeCreationError.writeUncertain }
                do { try await journal.record(.created(id), identity: intent.identity) }
                catch { throw AnyNativeCreationError.createdObjectIncomplete(id) }
                state = .created(id)
            } else {
                guard let recorded = state.objectID else { throw AnyNativeCreationError.writeUncertain }
                id = recorded
            }
            let record: AnyJSON
            do { record = try await inspect(id) }
            catch { throw AnyNativeCreationError.createdObjectIncomplete(id) }
            guard record["any"]?["type"]?.string == intent.typeID,
                  record["any"]?["collections"] == nil || record["any"]?["collections"]?.array != nil else {
                throw AnyNativeCreationError.createdObjectIncomplete(id)
            }
            let collections = record["any"]?["collections"]?.array ?? []
            guard collections.allSatisfy({ $0.string != nil }),
                  !collections.contains(.string("template")) || intent.collections.contains("template"),
                  !collections.contains(.string("bin")),
                  Set(intent.collections).isSubset(of: Set(collections.compactMap(\.string))) else {
                throw AnyNativeCreationError.createdObjectIncomplete(id)
            }
            if intent.managedPlaintext == true {
                do { try await validateManagedStorage(id) }
                catch { throw AnyNativeCreationError.createdObjectIncomplete(id) }
            }
            if case .created = state {
                guard Self.containsExpected(record, expected: intent.initialProperties) else {
                    throw AnyNativeCreationError.createdObjectIncomplete(id)
                }
                do { try await journal.record(.verified(id), identity: intent.identity) }
                catch { throw AnyNativeCreationError.createdObjectIncomplete(id) }
            }
            // The callback refines the ORIGINAL Hanlin receipt before revocation
            // can suppress caller delivery; no additional approval is consumed.
            do { try await onNativeConfirmed(id) }
            catch { throw AnyNativeCreationError.createdObjectIncomplete(id) }
            return id
        }
          return try await worker.value
        } onCancel: { fence.revoke() }
        try Task.checkCancellation()
        try await authorize()
        try Task.checkCancellation()
        return id
    }

    static func containsExpected(_ actual: AnyJSON, expected: AnyJSON) -> Bool {
        if let object = expected.object {
            guard let candidates = actual.object else { return false }
            return object.allSatisfy { key, value in
                guard let index = candidates.index(forKey: key),
                      candidates[index].key.utf8.elementsEqual(key.utf8) else { return false }
                return containsExpected(candidates[index].value, expected: value)
            }
        }
        return exactInitialValue(actual, expected: expected)
    }

    /// String content, including URLs, is a byte-exact creation receipt. Arrays
    /// retain their original whole-value meaning; objects inside an array must
    /// not gain the subset semantics used for top-level property groups.
    static func exactInitialValue(_ actual: AnyJSON, expected: AnyJSON) -> Bool {
        switch expected {
        case .string(let text):
            guard case .string(let candidate) = actual else { return false }
            return candidate.utf8.elementsEqual(text.utf8)
        case .array(let values):
            guard case .array(let candidates) = actual, candidates.count == values.count else { return false }
            return zip(candidates, values).allSatisfy { pair in
                exactInitialValue(pair.0, expected: pair.1)
            }
        case .object(let values):
            guard case .object(let candidates) = actual, candidates.count == values.count else { return false }
            return values.allSatisfy { key, value in
                guard let index = candidates.index(forKey: key),
                      candidates[index].key.utf8.elementsEqual(key.utf8) else { return false }
                return exactInitialValue(candidates[index].value, expected: value)
            }
        default:
            return actual == expected
        }
    }
}


// The lock covers the synchronous cancellation/dispatch fence only. Native
// dispatch is never cancelled after this boundary; its original receipt settles.
final class AnyCreationDispatchFence: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    private var dispatched = false
    func revoke() { lock.withLock { cancelled = true } }
    func check() throws {
        try lock.withLock { if cancelled { throw CancellationError() } }
    }
    func beginDispatch() throws {
        try lock.withLock {
            guard !cancelled, !dispatched else { throw CancellationError() }
            dispatched = true
        }
    }
}
