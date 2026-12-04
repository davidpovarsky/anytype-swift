import Foundation
import PinkhaAnyEngine

/// Closed DATA for the original Heart row-header writer. These types do not
/// create a session, admit a native owner, or activate an experimental profile.
public enum HeartTableDataError: Error, Equatable, Sendable {
    case invalidIdentifier, invalidOperationID, invalidShape, invalidCorrelation
    case invalidRetainedInput, invalidResult, invalidEvent, unavailableNativeABI
}

public struct HeartTableOperationID: Hashable, Sendable, Codable {
    public let rawValue: String

    public init(_ rawValue: String) throws {
        guard HeartTableWire.isDigest(rawValue) else { throw HeartTableDataError.invalidOperationID }
        self.rawValue = rawValue
    }

    public init(from decoder: Decoder) throws {
        try self.init(decoder.singleValueContainer().decode(String.self))
    }

    public func encode(to encoder: Encoder) throws {
        var value = encoder.singleValueContainer(); try value.encode(rawValue)
    }
}

public struct HeartTableScope: Sendable, Equatable, Codable {
    public let networkID: String
    public let accountID: String
    public let spaceID: String
    public let objectID: String
    public let tableID: String

    public init(networkID: String, accountID: String, spaceID: String, objectID: String, tableID: String) throws {
        for value in [networkID, accountID, spaceID, objectID, tableID] { try HeartTableWire.identifier(value) }
        self.networkID = networkID; self.accountID = accountID; self.spaceID = spaceID
        self.objectID = objectID; self.tableID = tableID
    }

    public static func == (a: Self, b: Self) -> Bool {
        zip([a.networkID, a.accountID, a.spaceID, a.objectID, a.tableID],
            [b.networkID, b.accountID, b.spaceID, b.objectID, b.tableID]).allSatisfy { HeartTableWire.exact($0.0, $0.1) }
    }

    private enum CodingKeys: String, CodingKey { case networkID, accountID, spaceID, objectID, tableID }
    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(networkID: c.decode(String.self, forKey: .networkID),
                      accountID: c.decode(String.self, forKey: .accountID),
                      spaceID: c.decode(String.self, forKey: .spaceID),
                      objectID: c.decode(String.self, forKey: .objectID),
                      tableID: c.decode(String.self, forKey: .tableID))
    }
}

public enum HeartTableAction: String, Sendable, Codable {
    case capture, apply, status
    case discardCapture = "discard-capture"
}

public enum HeartTableAttemptState: String, Sendable, Codable {
    case notAttempted = "not-attempted"
    case attemptedFailed = "attempted-failed"
    case attemptedSucceeded = "attempted-succeeded"
}

public enum HeartTableResponseEventState: String, Sendable, Codable {
    case none, included, unavailable
}

public enum HeartTableOtherSessionsState: String, Sendable, Codable {
    case notAttempted = "not-attempted"
    case attempted
}

/// Bounds derived from the exact R4 encoder, not a new native capability or a
/// promise that every possible native request fits the existing 32-MiB journal.
public enum HeartTableWriterLimits {
    public static let originalEncoderSHA256 = "a9d8ca5d0fa37671992f665043ecc967b4333cf026d6ebe2eefc496f43f6e3c2"
    public static let captureInput = 16 << 10
    public static let retainedInput = 8 << 20
    public static let resultJSON = 8 << 20
    public static let event = 8 << 20
    public static let captureOrStatusReply = (8 << 20) + 4_096
    public static let applyReply = 19_577_516
    public static let originalNativeTransport = 24 << 20

    public static func maximumReply(for action: HeartTableAction) -> Int {
        action == .apply ? applyReply : captureOrStatusReply
    }
}

public struct HeartTableCaptureInput: Sendable {
    public let operationID: HeartTableOperationID
    public let scope: HeartTableScope
    public let rowID: String
    public let isHeader: Bool
    public let originalBytes: Data

    public init(operationID: HeartTableOperationID, scope: HeartTableScope, rowID: String, isHeader: Bool) throws {
        try HeartTableWire.identifier(rowID)
        let wire = CaptureWire(contract: HeartTableWire.captureContract, operationID: operationID.rawValue,
            accountID: scope.accountID, spaceID: scope.spaceID, objectID: scope.objectID,
            tableID: scope.tableID, rowID: rowID, isHeader: isHeader)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        try self.init(originalBytes: encoder.encode(wire), networkID: scope.networkID)
    }

    public init(originalBytes: Data, networkID: String) throws {
        let node = try HeartJSONShape.scan(originalBytes, maximum: HeartTableWriterLimits.captureInput)
        _ = try node.object(keys: ["contract", "operationID", "accountID", "spaceID", "objectID", "tableID", "rowID", "isHeader"])
        let wire = try JSONDecoder().decode(CaptureWire.self, from: originalBytes)
        guard wire.contract == HeartTableWire.captureContract else { throw HeartTableDataError.invalidShape }
        operationID = try HeartTableOperationID(wire.operationID)
        scope = try HeartTableScope(networkID: networkID, accountID: wire.accountID,
            spaceID: wire.spaceID, objectID: wire.objectID, tableID: wire.tableID)
        try HeartTableWire.identifier(wire.rowID)
        rowID = wire.rowID; isHeader = wire.isHeader; self.originalBytes = originalBytes
    }

    private struct CaptureWire: Codable {
        let contract: String
        let operationID: String
        let accountID: String
        let spaceID: String
        let objectID: String
        let tableID: String
        let rowID: String
        let isHeader: Bool
    }
}

/// Original native capture bytes. There is no public arbitrary-byte initializer.
/// Validation checks DATA correlation only; native history/model/ACL admission
/// remains authoritative, and no opaque model protobuf is decoded or rewritten.
public struct HeartTableRetainedInput: Sendable {
    public let operationID: HeartTableOperationID
    public let scope: HeartTableScope
    public let requestSHA256: String
    public let requestBytes: Data
    public let rowID: String
    public let isHeader: Bool

    init(originalBytes: Data, operationID: HeartTableOperationID, scope: HeartTableScope,
         capture: HeartTableCaptureInput? = nil) throws {
        let shape = try HeartJSONShape.scan(originalBytes, maximum: HeartTableWriterLimits.retainedInput)
        let fields = try shape.object(keys: ["contract", "operationID", "accountID", "spaceID", "objectID",
            "rootID", "rootSHA256", "expectedHeadIDs", "tableID", "operation", "knownModelComparisons"])
        guard let operation = fields["operation"], let comparisons = fields["knownModelComparisons"] else {
            throw HeartTableDataError.invalidRetainedInput
        }
        _ = try operation.object(keys: ["kind", "rowID", "isHeader"])
        guard case .array(let rows) = comparisons.kind, !rows.isEmpty, rows.count <= 4_096 else {
            throw HeartTableDataError.invalidRetainedInput
        }
        for row in rows {
            _ = try row.object(keys: ["id", "parentID", "childrenIDs", "modelProto", "modelSHA256"])
        }
        let wire = try JSONDecoder().decode(RetainedWire.self, from: originalBytes)
        guard wire.contract == HeartTableWire.requestContract, wire.operationID == operationID.rawValue,
              HeartTableWire.exact(wire.accountID, scope.accountID), HeartTableWire.exact(wire.spaceID, scope.spaceID),
              HeartTableWire.exact(wire.objectID, scope.objectID), HeartTableWire.exact(wire.tableID, scope.tableID),
              HeartTableWire.isDigest(wire.rootSHA256), wire.operation.kind == "set-existing-row-header" else {
            throw HeartTableDataError.invalidCorrelation
        }
        try HeartTableWire.identifier(wire.rootID); try HeartTableWire.identifier(wire.operation.rowID)
        try HeartTableWire.heads(wire.expectedHeadIDs)
        var ids = Set<Data>(); var total = 0
        for row in wire.knownModelComparisons {
            try HeartTableWire.identifier(row.id)
            if !row.parentID.isEmpty { try HeartTableWire.identifier(row.parentID) }
            guard ids.insert(Data(row.id.utf8)).inserted, row.childrenIDs.count <= 4_096,
                  Set(row.childrenIDs.map { Data($0.utf8) }).count == row.childrenIDs.count else {
                throw HeartTableDataError.invalidRetainedInput
            }
            for child in row.childrenIDs { try HeartTableWire.identifier(child) }
            let model = try HeartTableWire.base64(row.modelProto, maximum: 256 << 10, allowEmpty: false)
            guard HeartTableWire.isDigest(row.modelSHA256), AnyContentDigest.sha256(model) == row.modelSHA256,
                  model.count <= (4 << 20) - total else { throw HeartTableDataError.invalidRetainedInput }
            total += model.count
        }
        if let capture {
            guard capture.operationID == operationID, capture.scope == scope,
                  HeartTableWire.exact(capture.rowID, wire.operation.rowID), capture.isHeader == wire.operation.isHeader else {
                throw HeartTableDataError.invalidCorrelation
            }
        }
        self.operationID = operationID; self.scope = scope; requestBytes = originalBytes
        requestSHA256 = AnyContentDigest.sha256(originalBytes)
        rowID = wire.operation.rowID; isHeader = wire.operation.isHeader
    }

    private struct RetainedWire: Decodable {
        let contract, operationID, accountID, spaceID, objectID, rootID, rootSHA256, tableID: String
        let expectedHeadIDs: [String]
        let operation: Operation
        let knownModelComparisons: [Comparison]
        struct Operation: Decodable { let kind, rowID: String; let isHeader: Bool }
        struct Comparison: Decodable {
            let id, parentID, modelProto, modelSHA256: String
            let childrenIDs: [String]
        }
    }
}

public struct HeartTableSignedRecord: Sendable {
    public let nativeChangeID: String
    public let nativeRawChange: Data
    public let nativeRawSHA256: String
    public let nativeParentIDs: [String]
    public let observedHeadIDs: [String]
}

public struct HeartTableCurrentEffect: Sendable {
    public let state: String
    public let observedHeadIDs: [String]
    public let documentChangeID: String
    public let scope: String
}

public struct HeartTableWriterResult: Sendable {
    public let state: String
    public let operationID: HeartTableOperationID
    public let requestSHA256: String
    public let retainedInput: HeartTableRetainedInput?
    public let signedRecord: HeartTableSignedRecord?
    public let currentEffect: HeartTableCurrentEffect?
    public let historyCompatibilityVerified: Bool
    public let matchedRecordEffectVerified: Bool
    public let verifiedACK: Bool
    public let originalResultBytes: Data
    // These are retained native observations, not a new host signature verifier.

    init(bytes: Data, shape: HeartJSONShape.Node, action: HeartTableAction,
         operationID: HeartTableOperationID, inputSHA256: String,
         scope: HeartTableScope, capture: HeartTableCaptureInput?) throws {
        guard bytes.count <= HeartTableWriterLimits.resultJSON else { throw HeartTableDataError.invalidResult }
        let fields = try shape.object(keys: ["contract", "state", "operationID", "requestSHA256", "retainedRequest",
            "signedRecord", "historyCompatibilityVerified", "matchedRecordEffectVerified", "currentEffect",
            "verifiedACK", "nativeOwnerAuthorized", "runtimeQualified", "activated"])
        if let signed = fields["signedRecord"], !signed.isNull {
            _ = try signed.object(keys: ["nativeChangeID", "nativeRawChange", "nativeRawSHA256", "nativeParentIDs", "observedHeadIDs"])
        }
        if let current = fields["currentEffect"], !current.isNull {
            _ = try current.object(keys: ["state", "observedHeadIDs", "documentChangeID", "scope"])
        }
        let wire = try JSONDecoder().decode(ResultWire.self, from: bytes)
        guard wire.contract == HeartTableWire.resultContract, wire.operationID == operationID.rawValue,
              HeartTableWire.isDigest(wire.requestSHA256), wire.nativeOwnerAuthorized,
              !wire.runtimeQualified, !wire.activated,
              action == .capture || wire.requestSHA256 == inputSHA256 else {
            throw HeartTableDataError.invalidResult
        }
        var retained: HeartTableRetainedInput?
        var signed: HeartTableSignedRecord?
        var current: HeartTableCurrentEffect?
        switch wire.state {
        case "captured":
            guard let raw = wire.retainedRequest, wire.signedRecord == nil, wire.currentEffect == nil,
                  !wire.verifiedACK, !wire.historyCompatibilityVerified, !wire.matchedRecordEffectVerified else {
                throw HeartTableDataError.invalidResult
            }
            let body = try HeartTableWire.base64(raw, maximum: HeartTableWriterLimits.retainedInput, allowEmpty: false)
            retained = try HeartTableRetainedInput(originalBytes: body, operationID: operationID, scope: scope, capture: capture)
            guard retained?.requestSHA256 == wire.requestSHA256 else { throw HeartTableDataError.invalidResult }
        case "capture-discarded", "outcome-pending":
            guard wire.retainedRequest == nil, wire.signedRecord == nil, wire.currentEffect == nil,
                  !wire.verifiedACK, !wire.historyCompatibilityVerified, !wire.matchedRecordEffectVerified else {
                throw HeartTableDataError.invalidResult
            }
        case "signed-record-observed", "verified-row-header-commit":
            guard wire.retainedRequest == nil, let record = wire.signedRecord, let effect = wire.currentEffect,
                  wire.historyCompatibilityVerified,
                  (wire.state == "verified-row-header-commit") == wire.verifiedACK,
                  wire.verifiedACK == wire.matchedRecordEffectVerified,
                  ["verified-current", "not-current", "unavailable"].contains(effect.state),
                  effect.state != "verified-current" || wire.matchedRecordEffectVerified,
                  effect.scope == "complete-captured-known-model-graph",
                  effect.documentChangeID.utf8.count <= 4_096,
                  zip(effect.observedHeadIDs, record.observedHeadIDs).allSatisfy({ HeartTableWire.exact($0.0, $0.1) }),
                  effect.observedHeadIDs.count == record.observedHeadIDs.count else {
                throw HeartTableDataError.invalidResult
            }
            try HeartTableWire.identifier(record.nativeChangeID)
            try HeartTableWire.heads(record.nativeParentIDs); try HeartTableWire.heads(record.observedHeadIDs)
            try HeartTableWire.heads(effect.observedHeadIDs)
            let raw = try HeartTableWire.base64(record.nativeRawChange, maximum: 10 << 20, allowEmpty: false)
            guard HeartTableWire.isDigest(record.nativeRawSHA256), AnyContentDigest.sha256(raw) == record.nativeRawSHA256 else {
                throw HeartTableDataError.invalidResult
            }
            signed = .init(nativeChangeID: record.nativeChangeID, nativeRawChange: raw,
                nativeRawSHA256: record.nativeRawSHA256, nativeParentIDs: record.nativeParentIDs,
                observedHeadIDs: record.observedHeadIDs)
            current = .init(state: effect.state, observedHeadIDs: effect.observedHeadIDs,
                documentChangeID: effect.documentChangeID, scope: effect.scope)
        default:
            throw HeartTableDataError.invalidResult
        }
        self.state = wire.state; self.operationID = operationID; requestSHA256 = wire.requestSHA256
        retainedInput = retained; signedRecord = signed; currentEffect = current
        historyCompatibilityVerified = wire.historyCompatibilityVerified
        matchedRecordEffectVerified = wire.matchedRecordEffectVerified; verifiedACK = wire.verifiedACK
        originalResultBytes = bytes
    }

    private struct ResultWire: Decodable {
        let contract, state, operationID, requestSHA256: String
        let retainedRequest: String?
        let signedRecord: Signed?
        let currentEffect: Current?
        let historyCompatibilityVerified, matchedRecordEffectVerified, verifiedACK: Bool
        let nativeOwnerAuthorized, runtimeQualified, activated: Bool
        struct Signed: Decodable {
            let nativeChangeID, nativeRawChange, nativeRawSHA256: String
            let nativeParentIDs, observedHeadIDs: [String]
        }
        struct Current: Decodable {
            let state, documentChangeID, scope: String
            let observedHeadIDs: [String]
        }
    }
}

public enum HeartTableResultComponent: Sendable {
    case none
    case decoded(HeartTableWriterResult)
    case refused(HeartTableDataError)
}

public struct HeartTableTransportError: Decodable, Sendable, Equatable {
    public let stage: String
    public let code: String
}

public struct HeartTableTransportObservation: Sendable {
    public let originalBytes: Data
    public let action: HeartTableAction
    public let operationID: HeartTableOperationID
    public let inputSHA256: String
    public let attemptState: HeartTableAttemptState
    public let result: HeartTableResultComponent
    public let responseEventBytes: Data?
    public let responseEventState: HeartTableResponseEventState
    public let otherSessionsState: HeartTableOtherSessionsState
    public let errors: [HeartTableTransportError]
    public let runtimeQualified: Bool
    public let activated: Bool

    /// The caller must durably retain originalBytes before interpreting them.
    /// This decoder never invokes a handler, changes a journal or issues native work.
    public init(originalBytes: Data, action: HeartTableAction, operationID: HeartTableOperationID,
                exactInput: Data, expectedScope: HeartTableScope) throws {
        let shape = try HeartJSONShape.scan(originalBytes, maximum: HeartTableWriterLimits.maximumReply(for: action))
        let fields = try shape.object(keys: ["contract", "action", "operationID", "inputSHA256", "attemptState",
            "result", "responseEvent", "responseEventState", "otherSessionsState", "errors", "runtimeQualified", "activated"])
        guard let errorShape = fields["errors"], case .array(let failures) = errorShape.kind, failures.count <= 7 else {
            throw HeartTableDataError.invalidShape
        }
        for failure in failures { _ = try failure.object(keys: ["stage", "code"]) }
        let wire = try JSONDecoder().decode(TransportWire.self, from: originalBytes)
        guard wire.contract == HeartTableWire.transportContract, wire.action == action,
              wire.operationID == operationID.rawValue, wire.inputSHA256 == AnyContentDigest.sha256(exactInput),
              HeartTableWire.isDigest(wire.inputSHA256), !wire.runtimeQualified, !wire.activated,
              Set(wire.errors.map(\.stage)).count == wire.errors.count,
              wire.errors.allSatisfy({ HeartTableWire.allowedErrors[$0.stage]?.contains($0.code) == true }) else {
            throw HeartTableDataError.invalidCorrelation
        }
        let capture: HeartTableCaptureInput?
        if action == .capture {
            let parsed = try HeartTableCaptureInput(originalBytes: exactInput, networkID: expectedScope.networkID)
            guard parsed.scope == expectedScope, parsed.operationID == operationID else {
                throw HeartTableDataError.invalidCorrelation
            }
            capture = parsed
        } else {
            _ = try HeartTableRetainedInput(originalBytes: exactInput, operationID: operationID, scope: expectedScope)
            capture = nil
        }
        let event: Data?
        if action == .apply, wire.attemptState == .attemptedSucceeded {
            guard wire.responseEventState == .included || wire.responseEventState == .unavailable else {
                throw HeartTableDataError.invalidEvent
            }
            if wire.responseEventState == .included {
                guard let bytes = wire.responseEvent else { throw HeartTableDataError.invalidEvent }
                event = try HeartTableWire.base64(bytes, maximum: HeartTableWriterLimits.event, allowEmpty: false)
            } else {
                guard wire.responseEvent == nil else { throw HeartTableDataError.invalidEvent }
                event = nil
            }
        } else {
            guard (action == .apply || wire.attemptState == .notAttempted),
                  wire.responseEventState == .none, wire.responseEvent == nil,
                  wire.otherSessionsState == .notAttempted else { throw HeartTableDataError.invalidEvent }
            event = nil
        }
        guard let resultShape = fields["result"] else { throw HeartTableDataError.invalidShape }
        if resultShape.isNull {
            result = .none
        } else {
            do {
                result = .decoded(try HeartTableWriterResult(bytes: originalBytes.subdata(in: resultShape.range),
                    shape: resultShape, action: action, operationID: operationID, inputSHA256: wire.inputSHA256,
                    scope: expectedScope, capture: capture))
            } catch {
                // A result refusal remains visible and the full original packet
                // stays retained. It does not erase an independently eligible event.
                result = .refused(.invalidResult)
            }
        }
        self.originalBytes = originalBytes; self.action = action; self.operationID = operationID
        inputSHA256 = wire.inputSHA256; attemptState = wire.attemptState
        responseEventBytes = event; responseEventState = wire.responseEventState
        otherSessionsState = wire.otherSessionsState; errors = wire.errors
        runtimeQualified = wire.runtimeQualified; activated = wire.activated
    }

    public var hasFreshSuccessfulCommandEvent: Bool {
        action == .apply && attemptState == .attemptedSucceeded && responseEventState == .included && responseEventBytes != nil
    }

    private struct TransportWire: Decodable {
        let contract, operationID, inputSHA256: String
        let action: HeartTableAction
        let attemptState: HeartTableAttemptState
        let responseEvent: String?
        let responseEventState: HeartTableResponseEventState
        let otherSessionsState: HeartTableOtherSessionsState
        let errors: [HeartTableTransportError]
        let runtimeQualified, activated: Bool
        // result is deliberately decoded separately after envelope correlation.
    }
}

enum HeartTableWire {
    static let captureContract = "pinkha-heart-owned-table-row-header-capture-v1"
    static let requestContract = "pinkha-heart-owned-table-row-header-v1"
    static let resultContract = "pinkha-heart-owned-table-row-header-result-v1"
    static let transportContract = "pinkha-heart-owned-table-row-header-transport-v1"
    static let allowedErrors: [String: Set<String>] = [
        "operation": ["canceled", "deadline-exceeded", "writer-binding-refused", "capture-pending",
                      "operation-collision", "capture-unavailable", "intent-refused", "compatibility-refused", "native-refused"],
        "command": ["original-apply-failed"], "owner": ["native-owner-refused"],
        "publication": ["native-owner-refused", "native-sender-refused", "native-event-unavailable"],
        "event-encoding": ["native-event-unavailable", "native-event-bounds", "native-event-encode-failed"],
        "result-encoding": ["native-result-refused"],
        "transport-encoding": ["native-outcome-refused", "native-outcome-bounds", "native-outcome-encode-failed"]
    ]
    static func isDigest(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
    static func identifier(_ value: String) throws {
        guard !value.isEmpty, value.utf8.count <= 4_096, !value.utf8.contains(0) else {
            throw HeartTableDataError.invalidIdentifier
        }
    }
    static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    static func heads(_ values: [String]) throws {
        guard !values.isEmpty, values.count <= 128,
              Set(values.map { Data($0.utf8) }).count == values.count else { throw HeartTableDataError.invalidShape }
        for value in values { try identifier(value) }
    }
    static func base64(_ value: String, maximum: Int, allowEmpty: Bool) throws -> Data {
        guard value.utf8.count <= ((maximum + 2) / 3) * 4,
              let data = Data(base64Encoded: value), data.count <= maximum,
              allowEmpty || !data.isEmpty, data.base64EncodedString() == value else {
            throw HeartTableDataError.invalidShape
        }
        return data
    }
}

/// A bounded lexical shape/duplicate-key preflight, not a replacement JSON or
/// protobuf value decoder. Foundation decodes all accepted typed values. Raw
/// spans let an invalid result remain separate from the original event carrier.
struct HeartJSONShape {
    struct Node {
        let range: Range<Int>
        let kind: Kind
        var duplicateKeys = false
        indirect enum Kind { case object([String: Node]), array([Node]), scalar, null }
        var isNull: Bool { if case .null = kind { return true }; return false }
        func object(keys: Set<String>) throws -> [String: Node] {
            guard !duplicateKeys, case .object(let value) = kind, Set(value.keys) == keys else { throw HeartTableDataError.invalidShape }
            return value
        }
    }
    private let bytes: [UInt8]
    private var cursor = 0
    private var nodes = 0

    static func scan(_ data: Data, maximum: Int) throws -> Node {
        guard !data.isEmpty, data.count <= maximum, String(data: data, encoding: .utf8) != nil else {
            throw HeartTableDataError.invalidShape
        }
        var scanner = HeartJSONShape(bytes: Array(data))
        let node = try scanner.value(depth: 0)
        scanner.space()
        guard scanner.cursor == scanner.bytes.count else { throw HeartTableDataError.invalidShape }
        return node
    }
    private mutating func space() {
        while cursor < bytes.count, [9, 10, 13, 32].contains(bytes[cursor]) { cursor += 1 }
    }
    private mutating func take(_ byte: UInt8) throws {
        guard cursor < bytes.count, bytes[cursor] == byte else { throw HeartTableDataError.invalidShape }
        cursor += 1
    }
    private mutating func string() throws -> Range<Int> {
        let start = cursor; try take(34)
        while cursor < bytes.count {
            let byte = bytes[cursor]; cursor += 1
            if byte == 34 { return start..<cursor }
            guard byte >= 32 else { throw HeartTableDataError.invalidShape }
            if byte == 92 {
                guard cursor < bytes.count else { throw HeartTableDataError.invalidShape }
                let escape = bytes[cursor]; cursor += 1
                if escape == 117 {
                    guard cursor + 4 <= bytes.count,
                          bytes[cursor..<(cursor+4)].allSatisfy({ (48...57).contains($0) || (65...70).contains($0) || (97...102).contains($0) }) else {
                        throw HeartTableDataError.invalidShape
                    }
                    cursor += 4
                } else if ![34, 92, 47, 98, 102, 110, 114, 116].contains(escape) {
                    throw HeartTableDataError.invalidShape
                }
            }
        }
        throw HeartTableDataError.invalidShape
    }
    private mutating func value(depth: Int) throws -> Node {
        space(); nodes += 1
        guard depth <= 64, nodes <= 262_144, cursor < bytes.count else { throw HeartTableDataError.invalidShape }
        let start = cursor
        switch bytes[cursor] {
        case 123:
            cursor += 1; space(); var members: [String: Node] = [:]; var duplicateKeys = false
            if cursor < bytes.count, bytes[cursor] == 125 { cursor += 1; return Node(range: start..<cursor, kind: .object(members)) }
            while true {
                space(); let keyRange = try string()
                guard keyRange.count <= 256 else { throw HeartTableDataError.invalidShape }
                let key = try JSONDecoder().decode(String.self, from: Data(bytes[keyRange]))
                if members[key] != nil { duplicateKeys = true }
                space(); try take(58); members[key] = try value(depth: depth + 1); space()
                if cursor < bytes.count, bytes[cursor] == 125 { cursor += 1; break }
                try take(44)
            }
            return Node(range: start..<cursor, kind: .object(members), duplicateKeys: duplicateKeys)
        case 91:
            cursor += 1; space(); var members: [Node] = []
            if cursor < bytes.count, bytes[cursor] == 93 { cursor += 1; return Node(range: start..<cursor, kind: .array(members)) }
            while true {
                members.append(try value(depth: depth + 1)); space()
                if cursor < bytes.count, bytes[cursor] == 93 { cursor += 1; break }
                try take(44)
            }
            return Node(range: start..<cursor, kind: .array(members))
        case 34:
            _ = try string(); return Node(range: start..<cursor, kind: .scalar)
        case 110, 116, 102:
            let literal: [UInt8] = bytes[cursor] == 110 ? Array("null".utf8) : bytes[cursor] == 116 ? Array("true".utf8) : Array("false".utf8)
            guard cursor + literal.count <= bytes.count, bytes[cursor..<(cursor+literal.count)].elementsEqual(literal) else {
                throw HeartTableDataError.invalidShape
            }
            cursor += literal.count
            return Node(range: start..<cursor, kind: literal[0] == 110 ? .null : .scalar)
        default:
            while cursor < bytes.count, (48...57).contains(bytes[cursor]) || [43, 45, 46, 69, 101].contains(bytes[cursor]) { cursor += 1 }
            guard cursor > start, cursor - start <= 128 else { throw HeartTableDataError.invalidShape }
            // JSONDecoder remains the scalar grammar/type authority.
            _ = try JSONDecoder().decode(Double.self, from: Data(bytes[start..<cursor]))
            return Node(range: start..<cursor, kind: .scalar)
        }
    }
}
