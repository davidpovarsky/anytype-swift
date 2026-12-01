import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Exact identifiers supplied by the original source importer. These strings are
/// never case-folded, Unicode-normalized, replaced with filenames or UUID guesses.
public struct AnyManagedSourceKey: Sendable, Equatable {
    public let providerID: String
    public let workspaceID: String
    public let sourceNamespace: String
    public let sourceID: String

    public init(providerID: String, workspaceID: String, sourceNamespace: String, sourceID: String) throws {
        guard [providerID, workspaceID, sourceNamespace, sourceID].allSatisfy({ NativeSourceContract.valid($0, maximum: 8192) }) else {
            throw AnyEngineError.invalidOperation("bounded original source key")
        }
        self.providerID = providerID; self.workspaceID = workspaceID
        self.sourceNamespace = sourceNamespace; self.sourceID = sourceID
    }
    public static func == (a: Self, b: Self) -> Bool {
        NativeSourceContract.exact(a.providerID, b.providerID) &&
        NativeSourceContract.exact(a.workspaceID, b.workspaceID) &&
        NativeSourceContract.exact(a.sourceNamespace, b.sourceNamespace) &&
        NativeSourceContract.exact(a.sourceID, b.sourceID)
    }
    var json: AnyJSON { .object(["providerId": .string(providerID), "workspaceId": .string(workspaceID),
        "sourceNamespace": .string(sourceNamespace), "sourceId": .string(sourceID)]) }
    var orderedJSON: String { NativeSourceContract.object([
        ("providerId", NativeSourceContract.quoted(providerID)), ("workspaceId", NativeSourceContract.quoted(workspaceID)),
        ("sourceNamespace", NativeSourceContract.quoted(sourceNamespace)), ("sourceId", NativeSourceContract.quoted(sourceID))]) }
    static func decode(_ value: AnyJSON) throws -> Self {
        let fields = try NativeSourceContract.fields(value, required: ["providerId", "workspaceId", "sourceNamespace", "sourceId"])
        return try .init(providerID: NativeSourceContract.string(fields, "providerId"),
            workspaceID: NativeSourceContract.string(fields, "workspaceId"),
            sourceNamespace: NativeSourceContract.string(fields, "sourceNamespace"),
            sourceID: NativeSourceContract.string(fields, "sourceId"))
    }
}

/// Revision is the native source DAG frontier, distinct from an editor's CAS.
public struct AnyManagedSourceReference: Sendable, Equatable {
    public let logicalID: UUID
    public let objectID: String
    public let projectionID: String
    public let revision: String

    public init(logicalID: UUID, objectID: String, projectionID: String, revision: String) throws {
        guard logicalID != UUID(uuidString: "00000000-0000-0000-0000-000000000000"),
              AnyManagedDocumentTransport.validComponent(objectID),
              AnyManagedDocumentTransport.validComponent(projectionID), NativeSourceContract.isDigest(revision) else {
            throw AnyEngineError.invalidOperation("original source reference")
        }
        self.logicalID = logicalID; self.objectID = objectID; self.projectionID = projectionID; self.revision = revision
    }
    public static func == (a: Self, b: Self) -> Bool {
        a.logicalID == b.logicalID && NativeSourceContract.exact(a.objectID, b.objectID) &&
        NativeSourceContract.exact(a.projectionID, b.projectionID) && NativeSourceContract.exact(a.revision, b.revision)
    }
    var json: AnyJSON { .object(["logicalId": .string(logicalID.uuidString.lowercased()), "objectId": .string(objectID),
        "projectionId": .string(projectionID), "revision": .string(revision)]) }
    var orderedJSON: String { NativeSourceContract.object([
        ("logicalId", NativeSourceContract.quoted(logicalID.uuidString.lowercased())),
        ("objectId", NativeSourceContract.quoted(objectID)), ("projectionId", NativeSourceContract.quoted(projectionID)),
        ("revision", NativeSourceContract.quoted(revision))]) }
    static func decode(_ value: AnyJSON) throws -> Self {
        let f = try NativeSourceContract.fields(value, required: ["logicalId", "objectId", "projectionId", "revision"])
        return try .init(logicalID: NativeSourceContract.uuid(NativeSourceContract.string(f, "logicalId")),
            objectID: NativeSourceContract.string(f, "objectId"), projectionID: NativeSourceContract.string(f, "projectionId"),
            revision: NativeSourceContract.string(f, "revision"))
    }
}

public struct AnyManagedSourceInput: Sendable {
    public let source: AnyManagedSourceKey
    /// Original opaque batch operation ID; not a newly generated retry ID.
    public let operationID: String
    /// Full original batch manifest hash, including every original item/asset.
    public let payloadHash: String
    public let sourceHash: String
    public let title: String
    public let paragraph: String
    public let previous: AnyManagedSourceReference?

    public init(source: AnyManagedSourceKey, operationID: String, payloadHash: String, sourceHash: String,
                title: String, paragraph: String, previous: AnyManagedSourceReference? = nil) throws {
        guard NativeSourceContract.valid(operationID, maximum: 8192),
              NativeSourceContract.isDigest(payloadHash), NativeSourceContract.isDigest(sourceHash),
              !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, title.utf8.count <= 512,
              !title.utf8.contains(0), paragraph.utf8.count <= 65_536, !paragraph.utf8.contains(0) else {
            throw AnyEngineError.invalidOperation("bounded native source input")
        }
        self.source = source; self.operationID = operationID; self.payloadHash = payloadHash
        self.sourceHash = sourceHash; self.title = title; self.paragraph = paragraph; self.previous = previous
    }
    var json: AnyJSON {
        var f: [String: AnyJSON] = ["source": source.json, "operationId": .string(operationID),
            "payloadHash": .string(payloadHash), "sourceHash": .string(sourceHash), "title": .string(title),
            "paragraph": .string(paragraph)]
        if let previous { f["previous"] = previous.json }
        return .object(f)
    }
    var orderedJSON: String {
        var f = [("source", source.orderedJSON), ("operationId", NativeSourceContract.quoted(operationID)),
            ("payloadHash", NativeSourceContract.quoted(payloadHash)), ("sourceHash", NativeSourceContract.quoted(sourceHash)),
            ("title", NativeSourceContract.quoted(title)), ("paragraph", NativeSourceContract.quoted(paragraph))]
        if let previous { f.append(("previous", previous.orderedJSON)) }
        return NativeSourceContract.object(f)
    }
    static func decode(_ value: AnyJSON) throws -> Self {
        let f = try NativeSourceContract.fields(value,
            required: ["source", "operationId", "payloadHash", "sourceHash", "title", "paragraph"], optional: ["previous"])
        return try .init(source: .decode(f["source"]!), operationID: NativeSourceContract.string(f, "operationId"),
            payloadHash: NativeSourceContract.string(f, "payloadHash"), sourceHash: NativeSourceContract.string(f, "sourceHash"),
            title: NativeSourceContract.string(f, "title"), paragraph: NativeSourceContract.string(f, "paragraph"),
            previous: f["previous"].map { try .decode($0) })
    }
}

/// A native-inspected identity. The digest is verified locally as a protocol
/// consistency check; authority still comes only from the bound native verifier.
public struct AnyManagedSourceIdentity: Sendable {
    public static let contract = "pinkha-managed-source-document-v1"
    public let accountID: String
    public let networkID: String
    public let spaceID: String
    public let source: AnyManagedSourceKey
    public let digest: String
    public let logicalID: UUID
    public let projectionID: String

    static func derive(accountID: String, networkID: String, spaceID: String, source: AnyManagedSourceKey) throws -> Self {
        guard [accountID, networkID, spaceID].allSatisfy({ NativeSourceContract.valid($0, maximum: 8192) }) else {
            throw AnyEngineError.invalidIdentity("native source authority")
        }
        let digest = NativeSourceContract.hash([contract, accountID, networkID, spaceID,
            source.providerID, source.workspaceID, source.sourceNamespace, source.sourceID])
        var hex = Array(digest.prefix(32))
        hex[12] = "8"
        guard let variant = hex[16].hexDigitValue else { throw AnyEngineError.malformedResponse("source digest") }
        hex[16] = Array("0123456789abcdef")[(variant & 3) | 8]
        let logical = String(hex[0..<8]) + "-" + String(hex[8..<12]) + "-" + String(hex[12..<16]) +
            "-" + String(hex[16..<20]) + "-" + String(hex[20..<32])
        let result = Self(accountID: accountID, networkID: networkID, spaceID: spaceID, source: source,
            digest: digest, logicalID: try NativeSourceContract.uuid(logical), projectionID: "source_" + digest)
        guard result.orderedJSON.utf8.count <= 65_536 else { throw AnyEngineError.readLimit }
        return result
    }
    private var orderedJSON: String {
        let scope = NativeSourceContract.object([("accountId", NativeSourceContract.quoted(accountID)),
            ("networkId", NativeSourceContract.quoted(networkID)), ("spaceId", NativeSourceContract.quoted(spaceID)),
            ("source", source.orderedJSON)])
        return NativeSourceContract.object([("contract", NativeSourceContract.quoted(Self.contract)), ("scope", scope),
            ("digest", NativeSourceContract.quoted(digest)), ("logicalId", NativeSourceContract.quoted(logicalID.uuidString.lowercased())),
            ("projectionId", NativeSourceContract.quoted(projectionID))])
    }
    static func decode(_ value: AnyJSON, accountID: String, networkID: String, spaceID: String,
                       workspaceID: String) throws -> Self {
        let f = try NativeSourceContract.fields(value, required: ["contract", "scope", "digest", "logicalId", "projectionId"])
        let scope = try NativeSourceContract.fields(f["scope"]!, required: ["accountId", "networkId", "spaceId", "source"])
        let source = try AnyManagedSourceKey.decode(scope["source"]!)
        guard NativeSourceContract.exact(try NativeSourceContract.string(f, "contract"), contract),
              NativeSourceContract.exact(try NativeSourceContract.string(scope, "accountId"), accountID),
              NativeSourceContract.exact(try NativeSourceContract.string(scope, "networkId"), networkID),
              NativeSourceContract.exact(try NativeSourceContract.string(scope, "spaceId"), spaceID),
              NativeSourceContract.exact(source.workspaceID, workspaceID) else { throw AnyHostError.wrongWorkspace }
        let expected = try derive(accountID: accountID, networkID: networkID, spaceID: spaceID, source: source)
        guard NativeSourceContract.exact(try NativeSourceContract.string(f, "digest"), expected.digest),
              NativeSourceContract.exact(try NativeSourceContract.string(f, "logicalId"), expected.logicalID.uuidString.lowercased()),
              NativeSourceContract.exact(try NativeSourceContract.string(f, "projectionId"), expected.projectionID) else {
            throw AnyEngineError.malformedResponse("native source identity proof")
        }
        return expected
    }
}

/// Persist these bytes in the consumer's ORIGINAL operation journal before
/// dispatch. Restoring them creates no engine, store, operation ID or new CAS.
public struct AnyManagedSourceOperation: Sendable {
    public static let contract = "pinkha-managed-source-operation/v1"
    public let input: AnyManagedSourceInput
    public let accountID: String
    public let networkID: String
    public let spaceID: String
    public let engineStartedAt: String
    public let fingerprint: String
    let identity: AnyManagedSourceIdentity

    init(input: AnyManagedSourceInput, accountID: String, networkID: String, spaceID: String, engineStartedAt: String) throws {
        let identity = try AnyManagedSourceIdentity.derive(accountID: accountID, networkID: networkID, spaceID: spaceID, source: input.source)
        if let previous = input.previous {
            guard previous.logicalID == identity.logicalID,
                  NativeSourceContract.exact(previous.projectionID, identity.projectionID) else { throw AnyHostError.wrongWorkspace }
        }
        guard NativeSourceContract.valid(engineStartedAt, maximum: 128),
              input.orderedJSON.utf8.count <= 1 << 20 else { throw AnyEngineError.invalidOperation("source original capture") }
        self.input = input; self.accountID = accountID; self.networkID = networkID; self.spaceID = spaceID
        self.engineStartedAt = engineStartedAt; self.identity = identity
        fingerprint = NativeSourceContract.hash([AnyManagedSourceIdentity.contract + "/operation", identity.digest, input.orderedJSON])
    }
    public func serialized() throws -> Data {
        let value: AnyJSON = .object(["contract": .string(Self.contract), "input": input.json,
            "accountId": .string(accountID), "networkId": .string(networkID), "spaceId": .string(spaceID),
            "engineStartedAt": .string(engineStartedAt), "fingerprint": .string(fingerprint)])
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(value)
        guard bytes.count <= 1 << 20 else { throw AnyEngineError.readLimit }
        return bytes
    }
    public init(restoring bytes: Data) throws {
        guard !bytes.isEmpty, bytes.count <= 1 << 20 else { throw AnyEngineError.readLimit }
        let f = try NativeSourceContract.fields(JSONDecoder().decode(AnyJSON.self, from: bytes),
            required: ["contract", "input", "accountId", "networkId", "spaceId", "engineStartedAt", "fingerprint"])
        guard try NativeSourceContract.string(f, "contract") == Self.contract else {
            throw AnyEngineError.invalidOperation("source operation version")
        }
        let value = try Self(input: .decode(f["input"]!), accountID: NativeSourceContract.string(f, "accountId"),
            networkID: NativeSourceContract.string(f, "networkId"), spaceID: NativeSourceContract.string(f, "spaceId"),
            engineStartedAt: NativeSourceContract.string(f, "engineStartedAt"))
        guard NativeSourceContract.exact(try NativeSourceContract.string(f, "fingerprint"), value.fingerprint) else {
            throw AnyEngineError.invalidOperation("source original input changed")
        }
        self = value
    }
    func requireAuthority(_ service: AnyManagedWorkspaceService) throws {
        guard NativeSourceContract.exact(accountID, service.scope.accountID),
              NativeSourceContract.exact(networkID, service.networkID),
              NativeSourceContract.exact(spaceID, service.scope.spaceID) else { throw AnyHostError.wrongWorkspace }
    }
}

public struct AnyManagedSourceOutcome: Sendable {
    public enum State: String, Sendable { case committed, unchanged, resolved, inspected }
    public enum Acknowledgement: String, Sendable { case signedLocalCommit, durableLocalReadback }
    public let identity: AnyManagedSourceIdentity
    public let reference: AnyManagedSourceReference
    public let state: State
    public let acknowledgement: Acknowledgement?
    public let operationID: String?
    public let fingerprint: String?
    public let changeID: String?
    public let evidenceChangeID: String?
    public let replayed: Bool
    public let currentReference: AnyManagedSourceReference?
    public let currentState: String

    static func decode(_ value: AnyJSON, accountID: String, networkID: String, spaceID: String, workspaceID: String,
                       operation: AnyManagedSourceOperation? = nil, expectedState: State? = nil) throws -> Self {
        let f = try NativeSourceContract.fields(value,
            required: ["contract", "identity", "reference", "operationId", "payloadHash", "sourceHash", "fingerprint", "state", "replayed", "currentState"],
            optional: ["changeId", "acknowledgement", "evidenceChangeId", "currentReference"])
        guard try NativeSourceContract.string(f, "contract") == AnyManagedSourceIdentity.contract,
              let state = State(rawValue: try NativeSourceContract.string(f, "state")),
              let replayed = f["replayed"]?.bool else { throw AnyEngineError.malformedResponse("source outcome contract") }
        if let expectedState, state != expectedState { throw AnyEngineError.malformedResponse("source outcome kind") }
        let identity = try AnyManagedSourceIdentity.decode(f["identity"]!, accountID: accountID, networkID: networkID, spaceID: spaceID, workspaceID: workspaceID)
        let reference = try AnyManagedSourceReference.decode(f["reference"]!)
        try require(reference, identity: identity)
        let currentState = try NativeSourceContract.string(f, "currentState")
        let current = try f["currentReference"].map { try AnyManagedSourceReference.decode($0) }
        guard ["ready", "unavailable", "partial"].contains(currentState),
              (currentState == "ready") == (current != nil) else { throw AnyEngineError.malformedResponse("source current projection") }
        if let current {
            try require(current, identity: identity)
            guard NativeSourceContract.exact(current.objectID, reference.objectID) else { throw AnyEngineError.malformedResponse("source current root") }
        }
        let change = try NativeSourceContract.optionalComponent(f, "changeId")
        let evidence = try NativeSourceContract.optionalComponent(f, "evidenceChangeId")
        let operationID = try NativeSourceContract.string(f, "operationId")
        let fingerprint = try NativeSourceContract.string(f, "fingerprint")
        let payloadHash = try NativeSourceContract.string(f, "payloadHash")
        let sourceHash = try NativeSourceContract.string(f, "sourceHash")
        var acknowledgement: Acknowledgement?
        if let operation {
            guard identity.source == operation.input.source,
                  NativeSourceContract.exact(fingerprint, operation.fingerprint),
                  NativeSourceContract.exact(operationID, operation.input.operationID),
                  NativeSourceContract.exact(payloadHash, operation.input.payloadHash),
                  NativeSourceContract.exact(sourceHash, operation.input.sourceHash) else {
                throw AnyEngineError.malformedResponse("source outcome differs from original immutable input")
            }
            if let previous = operation.input.previous {
                guard NativeSourceContract.exact(reference.objectID, previous.objectID) else { throw AnyHostError.wrongWorkspace }
            }
            if state == .committed {
                guard f["acknowledgement"]?.string == Acknowledgement.signedLocalCommit.rawValue,
                      change != nil, evidence == nil else { throw AnyEngineError.malformedResponse("source signed outcome") }
                acknowledgement = .signedLocalCommit
            } else if state == .unchanged {
                guard f["acknowledgement"]?.string == Acknowledgement.durableLocalReadback.rawValue,
                      change == nil, evidence != nil else { throw AnyEngineError.malformedResponse("source local readback") }
                acknowledgement = .durableLocalReadback
            } else { throw AnyEngineError.malformedResponse("source operation is not an acknowledgement") }
        } else {
            guard state == .resolved || state == .inspected, operationID.isEmpty, fingerprint.isEmpty,
                  payloadHash.isEmpty, sourceHash.isEmpty, change == nil, f["acknowledgement"] == nil, !replayed else {
                throw AnyEngineError.malformedResponse("identity inspection is not an operation acknowledgement")
            }
            if state == .inspected {
                guard evidence != nil, currentState != "partial" else { throw AnyEngineError.malformedResponse("signed source bootstrap proof") }
            } else {
                guard currentState == "ready", current == reference, evidence == nil else { throw AnyEngineError.malformedResponse("source resolve proof") }
            }
        }
        return .init(identity: identity, reference: reference, state: state, acknowledgement: acknowledgement,
            operationID: operationID.isEmpty ? nil : operationID, fingerprint: fingerprint.isEmpty ? nil : fingerprint,
            changeID: change, evidenceChangeID: evidence, replayed: replayed, currentReference: current, currentState: currentState)
    }
    private static func require(_ reference: AnyManagedSourceReference, identity: AnyManagedSourceIdentity) throws {
        guard reference.logicalID == identity.logicalID,
              NativeSourceContract.exact(reference.projectionID, identity.projectionID) else {
            throw AnyEngineError.malformedResponse("source reference identity")
        }
    }
}

// Exact wire encoding specified by the original Go source-binding contract.
// This verifies a receipt; it neither derives a native root nor writes content.
enum NativeSourceContract {
    static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    static func valid(_ value: String, maximum: Int) -> Bool { !value.isEmpty && value.utf8.count <= maximum && !value.utf8.contains(0) }
    static func isDigest(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
    static func uuid(_ value: String) throws -> UUID {
        guard let id = UUID(uuidString: value), value != "00000000-0000-0000-0000-000000000000",
              exact(id.uuidString.lowercased(), value) else { throw AnyEngineError.malformedResponse("canonical source UUID") }
        return id
    }
    static func fields(_ value: AnyJSON, required: Set<String>, optional: Set<String> = []) throws -> [String: AnyJSON] {
        guard let fields = value.object, required.isSubset(of: Set(fields.keys)),
              Set(fields.keys).isSubset(of: required.union(optional)) else { throw AnyEngineError.malformedResponse("exact source fields") }
        return fields
    }
    static func string(_ fields: [String: AnyJSON], _ key: String) throws -> String {
        guard let value = fields[key]?.string else { throw AnyEngineError.malformedResponse("source string " + key) }
        return value
    }
    static func optionalComponent(_ f: [String: AnyJSON], _ key: String) throws -> String? {
        guard let value = f[key] else { return nil }
        guard let s = value.string, AnyManagedDocumentTransport.validComponent(s) else {
            throw AnyEngineError.malformedResponse("source native evidence ID")
        }
        return s
    }
    static func hash(_ parts: [String]) -> String {
        var data = Data()
        for part in parts {
            let bytes = Data(part.utf8)
            var count = UInt64(bytes.count).bigEndian
            withUnsafeBytes(of: &count) { data.append(contentsOf: $0) }
            data.append(bytes)
        }
        return AnyContentDigest.sha256(data)
    }
    static func object(_ fields: [(String, String)]) -> String {
        "{" + fields.map { quoted($0.0) + ":" + $0.1 }.joined(separator: ",") + "}"
    }
    static func quoted(_ value: String) -> String {
        var out = "\""
        for scalar in value.unicodeScalars {
            switch scalar.value {
            case 34: out += "\\\""
            case 92: out += "\\\\"
            case 8: out += "\\b"
            case 9: out += "\\t"
            case 10: out += "\\n"
            case 12: out += "\\f"
            case 13: out += "\\r"
            case 0...31, 38, 60, 62, 0x2028, 0x2029:
                let hex = String(scalar.value, radix: 16)
                out += "\\u" + String(repeating: "0", count: 4 - hex.count) + hex
            default: out.unicodeScalars.append(scalar)
            }
        }
        return out + "\""
    }
}
