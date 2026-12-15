import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

public struct UnifiedQueuedTextEdit: Sendable {
    public let operationID: UUID
    public let document: UnifiedDocumentReference
    public let blockID: String
    public let text: String
    public let originalNativeVersion: String
    public let originalResponses: UnifiedNativeResponses
    public let state: AnyManagedDocumentOutboxState
    public let attemptedNativeRequest: Data?
    public let nativeReceipt: Data?
}

public enum UnifiedQueueDrainOutcome: Sendable {
    case acknowledged(UUID, UnifiedAcknowledgement)
    case conflict(UUID)
    case unresolved(UUID)
    /// No mutating transport was called; reconnect may retry this same intention.
    case deferredBeforeDispatch(UUID, String)
}

private struct ArchivedManagedTextEdit: Codable, Sendable {
    let schemaVersion: Int
    let operationID: UUID
    let reference: UnifiedDocumentReference
    let blockID: String
    let text: String
    let nativeVersion: String
    let originalRunTimestamp: String
    let identity: Data
    let object: Data
    let blocks: Data
    let markdown: Data

    init(_ edit: UnifiedTextEdit) {
        schemaVersion = 1; operationID = edit.operationID
        reference = edit.original.reference; blockID = edit.blockID; text = edit.text
        nativeVersion = edit.original.nativeVersion; originalRunTimestamp = edit.original.engineStartedAt
        identity = edit.original.responses.identity; object = edit.original.responses.object
        blocks = edit.original.responses.blockQuery; markdown = edit.original.responses.markdown
    }

    func documentIdentity(networkID: String) throws -> AnyManagedDocumentIdentity {
        let decoded = try AnyManagedDocumentIdentity.decode(
            JSONDecoder().decode(AnyJSON.self, from: identity),
            expectedObjectID: reference.nativeObjectID, accountID: reference.scope.accountID,
            networkID: networkID, spaceID: reference.scope.spaceID, workspaceID: reference.scope.workspaceID)
        guard decoded.logicalID == reference.logicalID else { throw UnifiedDocumentFailure.invalidReference }
        return decoded
    }

    func snapshot(generation: UUID, networkID: String) throws -> UnifiedDocumentSnapshot {
        guard schemaVersion == 1, !nativeVersion.isEmpty, !originalRunTimestamp.isEmpty,
              UnifiedDocumentScope.validComponent(blockID), text.utf8.count <= 65_536,
              !text.utf8.contains(0) else { throw UnifiedDocumentFailure.invalidInput("queued text intention") }
        let decoder = JSONDecoder()
        _ = try documentIdentity(networkID: networkID)
        let objectValue = try decoder.decode(AnyJSON.self, from: object)
        let markdownValue = try decoder.decode(AnyJSON.self, from: markdown)
        guard objectValue["objectId"]?.string == reference.nativeObjectID,
              let record = objectValue["record"],
              record["id"]?.string == reference.nativeObjectID,
              record["spaceId"]?.string == reference.scope.spaceID,
              markdownValue["version"]?.string == nativeVersion,
              let content = markdownValue["content"]?.string else {
            throw UnifiedDocumentFailure.invalidReference
        }
        let native = try AnyEditorSnapshot(spaceID: reference.scope.spaceID,
            objectID: reference.nativeObjectID, title: record["any"]?["name"]?.string ?? "",
            response: decoder.decode(AnyJSON.self, from: blocks))
        return .init(reference: reference, nativeVersion: nativeVersion,
            engineStartedAt: originalRunTimestamp, ownerGeneration: generation, native: native,
            nativeObject: record, markdown: content,
            responses: .init(identity: identity, object: object, blockQuery: blocks, markdown: markdown))
    }
}

/// Durable offline intentions use the host's already-open structural journal.
/// Each drain borrows a fresh adapter for the same account/workspace/Space.
/// Captured writes can proceed only if their original snapshot still matches;
/// an attempted legacy PATCH is never replayed on reconnect.
public actor ManagedDocumentsOfflineQueue {
    public let scope: UnifiedDocumentScope
    private let outbox: AnyManagedDocumentOutbox
    // The original journal supplies native network authority; no second scope,
    // caller display ID or duplicated persistence field is introduced.
    private let networkID: String
    private var draining = false

    public init(scope: UnifiedDocumentScope, journal: AnyStructuralIntentJournal) throws {
        self.scope = scope
        self.networkID = journal.networkID
        outbox = try .init(journal: journal, accountID: scope.accountID, spaceID: scope.spaceID)
    }

    /// Queue support is advertised only by an instance attached to the original
    /// protected journal, with the original per-record retention bound visible.
    public func capabilities(using adapter: ManagedDocumentsAdapter) async throws -> UnifiedDocumentCapabilities {
        guard adapter.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
        let base = try await adapter.capabilities()
        return .init(contractVersion: base.contractVersion,
            operations: base.operations.union([.durableOfflineQueue]),
            editableTextBlockKinds: base.editableTextBlockKinds, maximumAssetBytes: base.maximumAssetBytes,
            contentIsServerReadable: base.contentIsServerReadable, preservedFormats: base.preservedFormats,
            limitations: base.limitations + [
                "The complete encoded queued text intention is limited to " +
                String(AnyManagedDocumentOutbox.maximumPayloadBytes) + " bytes by the existing journal.",
                "One unresolved intention per native document is shared with the structural editor."
            ])
    }

    @discardableResult
    public func enqueue(_ edit: UnifiedTextEdit) throws -> UnifiedQueuedTextEdit {
        guard edit.original.reference.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
        guard edit.original.editableTextBlocks.contains(where: { $0.id == edit.blockID }) else {
            throw UnifiedDocumentFailure.readOnlyBlock(edit.blockID)
        }
        let archived = ArchivedManagedTextEdit(edit)
        _ = try archived.snapshot(generation: edit.original.ownerGeneration, networkID: networkID)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let entry = try outbox.capture(operationID: edit.operationID,
            objectID: edit.original.reference.nativeObjectID, payload: encoder.encode(archived))
        return try decoded(entry)
    }

    public func pendingEdits(includeTerminal: Bool = false) throws -> [UnifiedQueuedTextEdit] {
        try outbox.entries().map(decoded).filter {
            includeTerminal || $0.state == .captured || $0.state == .attempted
        }
    }

    public func cancelBeforeAttempt(_ operationID: UUID) throws {
        _ = try decoded(outbox.entry(operationID))
        try outbox.cancelBeforeAttempt(operationID)
    }

    public func drain(using adapter: ManagedDocumentsAdapter) async throws -> [UnifiedQueueDrainOutcome] {
        try await drain(selectedOperationID: nil, using: adapter)
    }

    /// Drains only this exact original journal intention. A mounted editor must
    /// use this overload so saving its document cannot dispatch other documents'
    /// queued writes. Terminal entries produce no outcome; an absent UUID throws
    /// without selecting another entry. Attempted writes use the same read-only
    /// native reconciliation as the broad drain and are never replayed.
    public func drain(operationID: UUID, using adapter: ManagedDocumentsAdapter) async throws -> [UnifiedQueueDrainOutcome] {
        try await drain(selectedOperationID: operationID, using: adapter)
    }

    private func drain(selectedOperationID: UUID?, using adapter: ManagedDocumentsAdapter) async throws -> [UnifiedQueueDrainOutcome] {
        guard adapter.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
        guard !draining else { throw UnifiedDocumentFailure.queueAlreadyDraining }
        draining = true; defer { draining = false }
        var outcomes: [UnifiedQueueDrainOutcome] = []
        let entries: [AnyManagedDocumentOutboxEntry]
        if let selectedOperationID {
            entries = [try outbox.entry(selectedOperationID)]
        } else {
            entries = try outbox.entries()
        }
        for entry in entries {
            let archived = try archive(entry)
            guard archived.reference.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
            let requiredNetwork: String?
            switch try archived.documentIdentity(networkID: networkID).kind {
            case .creationV2: requiredNetwork = nil // Existing v2 archives/test seams remain compatible.
            case .sourceV1: requiredNetwork = networkID
            }
            // This runs before either a read-only status request or a first
            // dispatch. A source archive never borrows another network's owner.
            try Self.requireNativeNetwork(requiredNetwork, backend: adapter.backend)
            switch entry.state {
            case .attempted:
                if let originalRequest = entry.attemptedNativeRequest,
                   (try? JSONDecoder().decode(AnyJSON.self, from: originalRequest))?["action"]?.string == "text" {
                    do {
                        let acknowledgement = try await adapter.reconcileNativeMutation(in: archived.reference,
                            operationID: entry.operationID, originalNativeRequest: originalRequest)
                        try outbox.retainNativeAcknowledgement(entry.operationID, receipt: acknowledgement.nativeResponse)
                        outcomes.append(.acknowledged(entry.operationID, acknowledgement))
                    } catch {
                        outcomes.append(.unresolved(entry.operationID))
                    }
                } else {
                    // A legacy PATCH has no native operation identity. It cannot
                    // be replayed or settled from current matching text.
                    outcomes.append(.unresolved(entry.operationID))
                }
                continue
            case .captured: break
            case .nativeAccepted, .conflict, .cancelledBeforeAttempt: continue
            }
            do {
                try Task.checkCancellation()
                let current = try await adapter.read(archived.reference)
                try Self.requireNativeNetwork(requiredNetwork, backend: adapter.backend)
                let original = try archived.snapshot(generation: current.ownerGeneration, networkID: networkID)
                guard current.nativeVersion.utf8.elementsEqual(archived.nativeVersion.utf8),
                      adapter.sameContent(current, original) else {
                    try outbox.recordConflict(entry.operationID, evidence: Data("original native precondition changed".utf8))
                    outcomes.append(.conflict(entry.operationID))
                    continue
                }
                let edit = try adapter.prepareTextEdit(in: current, blockID: archived.blockID,
                    text: archived.text, operationID: entry.operationID)
                let originalOutbox = outbox
                let result = try await adapter.apply(edit, beforeDispatch: { body in
                    try Self.requireNativeNetwork(requiredNetwork, backend: adapter.backend)
                    try originalOutbox.beginAttempt(entry.operationID, nativeRequest: body)
                })
                // Retain the exact authenticated native receipt even if later
                // readback or a concurrent writer prevented current verification.
                try outbox.retainNativeAcknowledgement(entry.operationID,
                    receipt: result.acknowledgement.nativeResponse)
                outcomes.append(.acknowledged(entry.operationID, result.acknowledgement))
            } catch UnifiedDocumentFailure.conflict {
                try outbox.recordConflict(entry.operationID, evidence: Data("native compare-and-swap conflict".utf8))
                outcomes.append(.conflict(entry.operationID))
            } catch {
                let after = try outbox.entry(entry.operationID)
                if after.state == .attempted {
                    outcomes.append(.unresolved(entry.operationID))
                } else {
                    outcomes.append(.deferredBeforeDispatch(entry.operationID, String(describing: error)))
                }
            }
        }
        return outcomes
    }

    private static func requireNativeNetwork(_ expected: String?, backend: any ManagedDocumentsBackend) throws {
        guard let expected else { return }
        guard let actual = backend.nativeNetworkID, Data(actual.utf8) == Data(expected.utf8) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
    }

    private func archive(_ entry: AnyManagedDocumentOutboxEntry) throws -> ArchivedManagedTextEdit {
        let value = try JSONDecoder().decode(ArchivedManagedTextEdit.self, from: entry.payload)
        guard value.schemaVersion == 1, value.operationID == entry.operationID,
              value.reference.nativeObjectID == entry.objectID,
              value.reference.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
        return value
    }

    private func decoded(_ entry: AnyManagedDocumentOutboxEntry) throws -> UnifiedQueuedTextEdit {
        let value = try archive(entry)
        return .init(operationID: entry.operationID, document: value.reference,
            blockID: value.blockID, text: value.text, originalNativeVersion: value.nativeVersion,
            originalResponses: .init(identity: value.identity, object: value.object,
                                     blockQuery: value.blocks, markdown: value.markdown),
            state: entry.state, attemptedNativeRequest: entry.attemptedNativeRequest,
            nativeReceipt: entry.nativeReceipt)
    }
}
