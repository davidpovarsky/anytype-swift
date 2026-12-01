import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyManagedMigrationJournalError: Error, Equatable, Sendable {
    case invalidIntent, wrongScope, tooLarge, invalidTransition, changedInput
}

public enum AnyManagedMigrationJournalState: String, Sendable {
    case captured
    /// Preparation may have written a staging target. This is not dispatch ownership.
    case preparing
    /// Local exact readback retained; no active-authority switch is implied.
    case prepared
}

public struct AnyManagedMigrationJournalEntry: Sendable {
    public let migrationID: UUID
    public let sourceObjectID: String
    public let payload: Data
    public let state: AnyManagedMigrationJournalState
    public let target: Data?
    public let assetRequest: Data?
    public let assetReceipt: Data?
    public let verification: Data?
}

/// A bounded migration view of the host's ORIGINAL protected intention journal.
/// The caller must borrow the same open instance used by structural editing.
/// Native creation and asset journals, not this view, own mutation dispatch.
public struct AnyManagedMigrationJournal: Sendable {
    public static let maximumPayloadBytes = 256 * 1024
    private static let kind = "managed-content-migration-v1"
    private let journal: AnyStructuralIntentJournal
    public var workspace: AnyTorahWorkspace { journal.workspace }
    public var networkID: String { journal.networkID }

    public init(journal: AnyStructuralIntentJournal, accountID: String, spaceID: String) throws {
        guard journal.workspace.accountID.utf8.elementsEqual(accountID.utf8),
              journal.workspace.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw AnyManagedMigrationJournalError.wrongScope
        }
        self.journal = journal
    }

    @discardableResult
    public func capture(migrationID: UUID, sourceObjectID: String,
                        payload: Data) throws -> AnyManagedMigrationJournalEntry {
        guard migrationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              AnyManagedDocumentTransport.validComponent(sourceObjectID), !payload.isEmpty else {
            throw AnyManagedMigrationJournalError.invalidIntent
        }
        guard payload.count <= Self.maximumPayloadBytes else { throw AnyManagedMigrationJournalError.tooLarge }
        try journal.reserve(objectID: sourceObjectID, operationID: key(migrationID), kind: Self.kind,
            request: .object(["contract": .string(Self.kind),
                "migrationId": .string(migrationID.uuidString.lowercased()),
                "sourceObjectId": .string(sourceObjectID),
                "payload": .string(payload.base64EncodedString())]))
        return try entry(migrationID)
    }

    public func entry(_ migrationID: UUID) throws -> AnyManagedMigrationJournalEntry {
        let value = try journal.entry(key(migrationID))
        guard value.kind == Self.kind, value.request["contract"]?.string == Self.kind,
              value.request["migrationId"]?.string == migrationID.uuidString.lowercased(),
              value.request["sourceObjectId"]?.string?.utf8.elementsEqual(value.objectID.utf8) == true,
              let encoded = value.request["payload"]?.string, let payload = Data(base64Encoded: encoded),
              !payload.isEmpty, payload.count <= Self.maximumPayloadBytes,
              Set(value.inputs.keys).isSubset(of: ["migration-target", "migration-asset-request",
                                                   "migration-asset-receipt", "migration-verification"]),
              value.observations.isEmpty else { throw AnyManagedMigrationJournalError.invalidIntent }
        func bytes(_ role: String) throws -> Data? {
            guard let input = value.inputs[role] else { return nil }
            guard let encoded = input.string, let bytes = Data(base64Encoded: encoded),
                  !bytes.isEmpty, bytes.count <= 32 * 1024 else {
                throw AnyManagedMigrationJournalError.invalidIntent
            }
            return bytes
        }
        let target = try bytes("migration-target")
        let request = try bytes("migration-asset-request")
        let receipt = try bytes("migration-asset-receipt")
        let verification = try bytes("migration-verification")
        let state: AnyManagedMigrationJournalState
        switch value.state {
        case "captured":
            guard value.inputs.isEmpty else { throw AnyManagedMigrationJournalError.invalidTransition }
            state = .captured
        case "pending": state = .preparing
        case "verified-provisional":
            guard target != nil, request != nil, receipt != nil, verification != nil else {
                throw AnyManagedMigrationJournalError.invalidTransition
            }
            state = .prepared
        default: throw AnyManagedMigrationJournalError.invalidTransition
        }
        guard request == nil || target != nil,
              receipt == nil || request != nil,
              verification == nil || receipt != nil else {
            throw AnyManagedMigrationJournalError.invalidTransition
        }
        return .init(migrationID: migrationID, sourceObjectID: value.objectID, payload: payload,
                     state: state, target: target, assetRequest: request, assetReceipt: receipt,
                     verification: verification)
    }

    /// Idempotent status only. Concurrent callers still use the same native
    /// creation/asset intent; this method never grants a fresh dispatch token.
    public func beginPreparation(_ migrationID: UUID) throws {
        switch try entry(migrationID).state {
        case .captured: try journal.mark("pending", operationID: key(migrationID))
        case .preparing, .prepared: break
        }
    }

    public func bindTarget(_ migrationID: UUID, bytes: Data) throws {
        try retain(migrationID, role: "migration-target", bytes: bytes)
    }

    /// Contains the ORIGINAL asset CAS, before calling native attachment.
    public func bindAssetRequest(_ migrationID: UUID, bytes: Data) throws {
        guard try entry(migrationID).target != nil else { throw AnyManagedMigrationJournalError.invalidTransition }
        try retain(migrationID, role: "migration-asset-request", bytes: bytes)
    }

    public func retainAssetReceipt(_ migrationID: UUID, bytes: Data) throws {
        guard try entry(migrationID).assetRequest != nil else { throw AnyManagedMigrationJournalError.invalidTransition }
        try retain(migrationID, role: "migration-asset-receipt", bytes: bytes)
    }

    /// A crash between immutable receipt retention and the final marker is
    /// recoverable: the SAME receipt can finish the pending transition.
    public func retainVerification(_ migrationID: UUID, bytes: Data) throws {
        guard try entry(migrationID).assetReceipt != nil else { throw AnyManagedMigrationJournalError.invalidTransition }
        try retain(migrationID, role: "migration-verification", bytes: bytes)
        if try entry(migrationID).state != .prepared {
            try journal.mark("verified-provisional", operationID: key(migrationID))
        }
    }

    private func retain(_ migrationID: UUID, role: String, bytes: Data) throws {
        guard !bytes.isEmpty, bytes.count <= 32 * 1024 else { throw AnyManagedMigrationJournalError.tooLarge }
        let old = try entry(migrationID)
        guard old.state != .captured else { throw AnyManagedMigrationJournalError.invalidTransition }
        let value = try journal.entry(key(migrationID))
        if let previous = value.inputs[role] {
            guard previous.string == bytes.base64EncodedString() else { throw AnyManagedMigrationJournalError.changedInput }
            return
        }
        guard old.state == .preparing else { throw AnyManagedMigrationJournalError.invalidTransition }
        try journal.bindInput(.string(bytes.base64EncodedString()), role: role, operationID: key(migrationID))
    }

    private func key(_ migrationID: UUID) -> String {
        AnyContentDigest.sha256(Data([Self.kind, journal.networkID, workspace.accountID,
            workspace.spaceID, migrationID.uuidString.lowercased()].joined(separator: "\u{0}").utf8))
    }
}
