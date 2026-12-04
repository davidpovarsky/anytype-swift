import Foundation
import PinkhaAnyEngine

/// Exact source-bound retention limits, not a native capability or an enlarged
/// physical journal. The original result/event/transport limits remain intact.
public enum HeartTableCaptureRecoveryLimits {
    public static let originalNativeCommit = "767c9babcdb370fc6cc351fbfe7242b8fec985fe"
    public static let recoveryEncoderSHA256 = "abb97a483cfc6f0a7e55ad986e5630b66fe274aeadfd5d81bbb4301542f282ec"
    public static let discardEncoderSHA256 = "a9d8ca5d0fa37671992f665043ecc967b4333cf026d6ebe2eefc496f43f6e3c2"
    public static let maximumReply = (8 << 20) + 4_096
    // Exact original DiscardCapture -> NewWriterResult -> application -> encoder:
    // four 64-hex correlations, no variable identity/model/request/event, and all
    // seven maximum closed error slots total 1,316 compact JSON bytes. A larger
    // or malformed result remains uncertainty; this is not a generic native cap.
    public static let fixedDiscardReply = 4_096
    static let profile = "original-heart-capture-retrieval-discard-credit-v1"
}

public enum HeartTableCaptureRecoveryState: String, Sendable {
    case availableForDiscard = "capture-available-for-discard"
    case unavailable = "capture-unavailable"
    case pending = "outcome-pending"
}

/// Exact original DATA for explicit status/discard. No public conversion to an
/// original-capture Apply input exists, even when retrieval uses the same token.
public struct HeartTableDiscardOnlyInput: Sendable {
    public let operationID: HeartTableOperationID
    public let scope: HeartTableScope
    public let requestSHA256: String
    public let requestBytes: Data
    public let rowID: String
    public let isHeader: Bool
    public var authority: String { "discard-and-status-only" }

    init(_ input: HeartTableRetainedInput) {
        operationID = input.operationID; scope = input.scope
        requestSHA256 = input.requestSHA256; requestBytes = input.requestBytes
        rowID = input.rowID; isHeader = input.isHeader
    }
}

/// The separate seventeen-field retrieval carrier. The original writer's four
/// actions/result decoder remain closed. This value is never an owner, native
/// Apply admission, event, ACK, runtime qualification or activation.
public struct HeartTableCaptureRecoveryObservation: Sendable {
    public let originalBytes: Data
    public let operationID: HeartTableOperationID
    public let captureInputSHA256: String
    public let state: HeartTableCaptureRecoveryState
    public let inputForDiscardOrStatus: HeartTableDiscardOnlyInput?
    public var applyEligible: Bool { false }
    public var verifiedACK: Bool { false }

    public init(originalBytes: Data, captureInput: HeartTableCaptureInput) throws {
        let shape = try HeartJSONShape.scan(originalBytes, maximum: HeartTableCaptureRecoveryLimits.maximumReply)
        let fields = try shape.object(keys: ["contract", "capability", "action", "state", "operationID",
            "captureInputSHA256", "authority", "retainedRequest", "requestSHA256", "nativeOwnerAuthorized",
            "applyEligible", "nativeMutationAttempted", "responseEventAvailable", "otherSessionsOffered",
            "verifiedACK", "runtimeQualified", "activated"])
        for name in ["applyEligible", "nativeMutationAttempted", "responseEventAvailable", "otherSessionsOffered",
                     "verifiedACK", "runtimeQualified", "activated"] {
            guard let node = fields[name], originalBytes.subdata(in: node.range) == Data("false".utf8) else {
                throw HeartTableDataError.invalidShape
            }
        }
        guard let owner = fields["nativeOwnerAuthorized"], originalBytes.subdata(in: owner.range) == Data("true".utf8) else {
            throw HeartTableDataError.invalidShape
        }
        let wire = try JSONDecoder().decode(Wire.self, from: originalBytes)
        guard wire.contract == "pinkha-heart-owned-table-row-header-recovery-transport-v1",
              wire.capability == "pinkha-heart-owned-table-row-header-retrieval-v1",
              wire.action == "retrieve-capture-for-discard", wire.authority == "discard-and-status-only",
              wire.operationID == captureInput.operationID.rawValue,
              wire.captureInputSHA256 == AnyContentDigest.sha256(captureInput.originalBytes),
              HeartTableWire.isDigest(wire.captureInputSHA256),
              let state = HeartTableCaptureRecoveryState(rawValue: wire.state),
              let requestNode = fields["retainedRequest"] else { throw HeartTableDataError.invalidCorrelation }
        if state == .availableForDiscard {
            guard let encoded = wire.retainedRequest, !requestNode.isNull, HeartTableWire.isDigest(wire.requestSHA256),
                  originalBytes.subdata(in: requestNode.range) == Data(("\"" + encoded + "\"").utf8) else {
                throw HeartTableDataError.invalidShape
            }
            let bytes = try HeartTableWire.base64(encoded, maximum: HeartTableWriterLimits.retainedInput, allowEmpty: false)
            guard AnyContentDigest.sha256(bytes) == wire.requestSHA256 else { throw HeartTableDataError.invalidCorrelation }
            let original = try HeartTableRetainedInput(originalBytes: bytes, operationID: captureInput.operationID,
                scope: captureInput.scope, capture: captureInput)
            inputForDiscardOrStatus = HeartTableDiscardOnlyInput(original)
        } else {
            guard requestNode.isNull, wire.retainedRequest == nil, wire.requestSHA256.isEmpty else {
                throw HeartTableDataError.invalidShape
            }
            inputForDiscardOrStatus = nil
        }
        self.originalBytes = originalBytes; operationID = captureInput.operationID
        captureInputSHA256 = wire.captureInputSHA256; self.state = state
    }

    private struct Wire: Decodable {
        let contract, capability, action, state, operationID, captureInputSHA256, authority: String
        let retainedRequest: String?
        let requestSHA256: String
        // Boolean values are required as literal native tokens before decoding.
    }
}
