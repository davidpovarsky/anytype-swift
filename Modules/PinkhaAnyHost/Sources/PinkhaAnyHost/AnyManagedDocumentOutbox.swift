import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyManagedDocumentOutboxError: Error, Equatable, Sendable {
    case invalidIntent, intentTooLarge, wrongScope, invalidTransition
}

public enum AnyManagedDocumentOutboxState: String, Sendable {
    /// Durable and provably not passed to a mutating transport.
    case captured
    /// Dispatch may have occurred. Only original native operation status can settle it.
    case attempted
    /// Native receipt retained; does not imply remote-peer convergence or current text.
    case nativeAccepted
    case conflict
    case cancelledBeforeAttempt
}

public struct AnyManagedDocumentOutboxEntry: Sendable {
    public let operationID: UUID
    public let objectID: String
    public let payload: Data
    public let state: AnyManagedDocumentOutboxState
    /// The exact first request given to the native mutation endpoint, including its original CAS.
    public let attemptedNativeRequest: Data?
    public let nativeReceipt: Data?
}

/// A view over the existing protected structural intention journal. It neither
/// owns another file store nor replaces native document storage.
/// The journal must be shared with the host's structural editor, not reopened.
public struct AnyManagedDocumentOutbox: Sendable {
    public static let maximumPayloadBytes = 384 * 1024
    private static let kind = "managed-document-text-v1"
    private let journal: AnyStructuralIntentJournal
    public var workspace: AnyTorahWorkspace { journal.workspace }
    public var networkID: String { journal.networkID }

    public init(journal: AnyStructuralIntentJournal, accountID: String, spaceID: String) throws {
        guard journal.workspace.accountID.utf8.elementsEqual(accountID.utf8),
              journal.workspace.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw AnyManagedDocumentOutboxError.wrongScope
        }
        self.journal = journal
    }

    @discardableResult
    public func capture(operationID: UUID, objectID: String, payload: Data) throws -> AnyManagedDocumentOutboxEntry {
        guard operationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              !payload.isEmpty, AnyManagedDocumentTransport.validComponent(objectID) else {
            throw AnyManagedDocumentOutboxError.invalidIntent
        }
        guard payload.count <= Self.maximumPayloadBytes else { throw AnyManagedDocumentOutboxError.intentTooLarge }
        let request: AnyJSON = .object([
            "contract": .string(Self.kind), "operationId": .string(operationID.uuidString.lowercased()),
            "objectId": .string(objectID), "payload": .string(payload.base64EncodedString())
        ])
        try journal.reserve(objectID: objectID, operationID: key(operationID), kind: Self.kind, request: request)
        return try entry(operationID)
    }

    public func entries() throws -> [AnyManagedDocumentOutboxEntry] {
        try journal.managedEntries().map(Self.decode).sorted {
            $0.operationID.uuidString < $1.operationID.uuidString
        }
    }

    public func entry(_ operationID: UUID) throws -> AnyManagedDocumentOutboxEntry {
        try Self.decode(journal.entry(key(operationID)))
    }

    /// One atomic durable transition before invoking the transport. A second
    /// worker cannot acquire the same captured operation.
    public func beginAttempt(_ operationID: UUID, nativeRequest: Data) throws {
        guard !nativeRequest.isEmpty, nativeRequest.count <= 128 * 1024 else {
            throw AnyManagedDocumentOutboxError.invalidIntent
        }
        try journal.transitionManaged(operationID: key(operationID), expectedState: "captured", state: "pending",
            input: .string(nativeRequest.base64EncodedString()))
    }

    public func retainNativeAcknowledgement(_ operationID: UUID, receipt: Data) throws {
        guard !receipt.isEmpty, receipt.count <= 128 * 1024 else {
            throw AnyManagedDocumentOutboxError.invalidIntent
        }
        try journal.transitionManaged(operationID: key(operationID), expectedState: "pending",
            state: "verified-provisional", observation: .string(receipt.base64EncodedString()))
    }

    /// A typed native conflict or an observed changed precondition is terminal
    /// for this immutable intention. Rebase requires a new explicit host edit.
    public func recordConflict(_ operationID: UUID, evidence: Data) throws {
        guard !evidence.isEmpty, evidence.count <= 128 * 1024 else {
            throw AnyManagedDocumentOutboxError.invalidIntent
        }
        let old = try entry(operationID)
        let expected: String
        switch old.state {
        case .captured: expected = "captured"
        case .attempted: expected = "pending"
        default: throw AnyManagedDocumentOutboxError.invalidTransition
        }
        try journal.transitionManaged(operationID: key(operationID), expectedState: expected,
            state: "conflict", observation: .string(evidence.base64EncodedString()))
    }

    /// An attempted write cannot be cancelled into a new retryable operation.
    public func cancelBeforeAttempt(_ operationID: UUID) throws {
        try journal.transitionManaged(operationID: key(operationID), expectedState: "captured",
                                      state: "refused-before-prepare")
    }

    private func key(_ operationID: UUID) -> String {
        let identity = [Self.kind, journal.networkID, workspace.accountID, workspace.spaceID,
                        operationID.uuidString.lowercased()].joined(separator: "\u{0}")
        return AnyContentDigest.sha256(Data(identity.utf8))
    }

    private static func decode(_ value: AnyStructuralJournalEntry) throws -> AnyManagedDocumentOutboxEntry {
        guard value.kind == kind, value.request["contract"]?.string == kind,
              let rawID = value.request["operationId"]?.string, let operationID = UUID(uuidString: rawID),
              operationID.uuidString.lowercased() == rawID,
              value.request["objectId"]?.string?.utf8.elementsEqual(value.objectID.utf8) == true,
              let encoded = value.request["payload"]?.string, let payload = Data(base64Encoded: encoded),
              payload.count <= maximumPayloadBytes else { throw AnyManagedDocumentOutboxError.invalidIntent }
        let state: AnyManagedDocumentOutboxState
        switch value.state {
        case "captured": state = .captured
        case "pending": state = .attempted
        case "verified-provisional": state = .nativeAccepted
        case "conflict": state = .conflict
        case "refused-before-prepare": state = .cancelledBeforeAttempt
        default: throw AnyManagedDocumentOutboxError.invalidTransition
        }
        let attempted = value.inputs["managed-native-request"]?.string.flatMap { Data(base64Encoded: $0) }
        // Conflict diagnostics are not native acknowledgements.
        let receipt = value.observations.last(where: { $0.role == "managed-ack" })?.body.string
            .flatMap { Data(base64Encoded: $0) }
        guard (state == .captured || state == .conflict || state == .cancelledBeforeAttempt || attempted != nil),
              state != .nativeAccepted || receipt != nil else {
            throw AnyManagedDocumentOutboxError.invalidIntent
        }
        return .init(operationID: operationID, objectID: value.objectID, payload: payload,
                     state: state, attemptedNativeRequest: attempted, nativeReceipt: receipt)
    }
}
