import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

struct ManagedBackendRow: Sendable {
    let objectID: String
    let title: String
}
struct ManagedBackendPage: Sendable {
    let rows: [ManagedBackendRow]
    let nextCursor: String?
}

/// Only this internal seam is doubled by focused SDK tests. Production always borrows the original service.
protocol ManagedDocumentsBackend: Sendable {
    var accountID: String { get }
    var nativeNetworkID: String? { get }
    var spaceID: String { get }
    var engineStartedAt: String { get }
    var generation: UUID { get }
    func validate() async throws
    func request(method: String, path: [String], body: Data?) async throws -> Data
    func list(after: String?) async throws -> ManagedBackendPage
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation]
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference
    func reconcileAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                                   name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference?
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data
    func editorMode(objectID: String) async throws -> AnyManagedDocumentEditorModeObservation
    func unifiedCapabilities() async throws -> AnyJSON
    func unifiedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON
    func unifiedQuery(body: AnyJSON) async throws -> AnyJSON
    func unifiedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON
    func unifiedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON
}

struct OriginalManagedDocumentsBackend: ManagedDocumentsBackend {
    let service: AnyManagedWorkspaceService
    var accountID: String { service.scope.accountID }
    var nativeNetworkID: String? { service.networkID }
    var spaceID: String { service.scope.spaceID }
    var engineStartedAt: String { service.scope.engineStartedAt }
    var generation: UUID { service.scope.generation }
    func validate() async throws { try await service.validate() }
    func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await service.request(method: method, path: path, body: body)
    }
    func list(after: String?) async throws -> ManagedBackendPage {
        let page = try await service.list(after: after)
        return .init(rows: page.documents.map { .init(objectID: $0.id, title: $0.title) },
                     nextCursor: page.nextCursor)
    }
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await service.create(creationID: intent.logicalID, title: intent.title,
                                 initialParagraph: intent.initialParagraph)
    }
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus {
        let result = try await service.creationRecovery(creationID: logicalID)
        return .init(logicalID: result.creationID, state: result.state,
                     nativeObjectID: result.objectID, firstParagraphID: result.firstParagraphID)
    }
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await service.resumeOriginalCreation(creationID: intent.logicalID, title: intent.title,
                                                 initialParagraph: intent.initialParagraph)
    }
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] {
        try await service.pendingCreations()
    }
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage {
        let page = try await service.listManagedAssets(objectID: objectID, after: after)
        return .init(assets: page.assets, nextCursor: page.nextAfterID)
    }
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference {
        try await service.attachManagedAsset(objectID: objectID, ifVersion: ifVersion,
            mutationID: mutationID, fileURL: fileURL, name: name, mime: mime, consent: consent)
    }
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data {
        try await service.readManagedAsset(asset)
    }

    func reconcileAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                                   name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference? {
        try await service.reconcileManagedAssetAttachment(objectID: objectID, ifVersion: ifVersion,
            mutationID: mutationID, fileURL: fileURL, name: name, mime: mime, consent: consent)
    }
}

extension ManagedDocumentsBackend {
    // Old test seams have no native network authority and cannot admit source-v1.
    var nativeNetworkID: String? { nil }
    func reconcileAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                                   name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference? {
        throw UnifiedDocumentFailure.unsupported(.attachAsset)
    }
    func editorMode(objectID: String) async throws -> AnyManagedDocumentEditorModeObservation {
        throw UnifiedDocumentFailure.unsupported(.read)
    }
    func unifiedCapabilities() async throws -> AnyJSON { throw UnifiedDocumentFailure.unsupported(.uncertainWriteReconciliation) }
    func unifiedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON { throw UnifiedDocumentFailure.unsupported(.uncertainWriteReconciliation) }
    func unifiedQuery(body: AnyJSON) async throws -> AnyJSON { throw UnifiedDocumentFailure.unsupported(.search) }
    func unifiedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON { throw UnifiedDocumentFailure.unsupported(.history) }
    func unifiedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON { throw UnifiedDocumentFailure.unsupported(.history) }
}

extension OriginalManagedDocumentsBackend {
    func editorMode(objectID: String) async throws -> AnyManagedDocumentEditorModeObservation {
        try await service.observeManagedDocumentEditorMode(objectID: objectID)
    }
    func unifiedCapabilities() async throws -> AnyJSON { try await service.unifiedManagedCapabilities() }
    func unifiedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await service.unifiedManagedMutate(objectID: objectID, body: body)
    }
    func unifiedQuery(body: AnyJSON) async throws -> AnyJSON { try await service.unifiedManagedQuery(body: body) }
    func unifiedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await service.unifiedManagedHistory(objectID: objectID, body: body)
    }
    func unifiedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await service.unifiedManagedHistoryView(objectID: objectID, body: body)
    }
}

enum NativeExact {
    static func equal(_ lhs: AnyJSON?, _ rhs: AnyJSON?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): true
        case (.null?, .null?): true
        case (.bool(let a)?, .bool(let b)?): a == b
        case (.integer(let a)?, .integer(let b)?): a == b
        case (.number(let a)?, .number(let b)?): a == b
        case (.string(let a)?, .string(let b)?): a.utf8.elementsEqual(b.utf8)
        case (.array(let a)?, .array(let b)?):
            a.count == b.count && zip(a, b).allSatisfy { equal($0, $1) }
        case (.object(let a)?, .object(let b)?):
            a.count == b.count && a.allSatisfy { key, value in
                guard let exactKey = b.keys.first(where: { $0.utf8.elementsEqual(key.utf8) }) else { return false }
                return equal(value, b[exactKey])
            }
        default: false
        }
    }

    static func content(_ row: AnyJSON) -> [String: AnyJSON] {
        let bookkeeping: Set<String> = ["_ver", "_addSeq", "_applySeq", "_traces"]
        return row.object?.filter { !bookkeeping.contains($0.key) } ?? [:]
    }
}

actor UnifiedLocalChangeBus {
    private var subscribers: [UUID: AsyncStream<UnifiedDocumentChange>.Continuation] = [:]

    deinit {
        for subscriber in subscribers.values { subscriber.finish() }
    }

    func stream() -> AsyncStream<UnifiedDocumentChange> {
        let id = UUID()
        return AsyncStream(bufferingPolicy: .bufferingNewest(64)) { continuation in
            subscribers[id] = continuation
            continuation.onTermination = { @Sendable [weak self] _ in
                guard let self else { return }
                Task { await self.remove(id) }
            }
        }
    }
    private func remove(_ id: UUID) { subscribers.removeValue(forKey: id) }
    func publish(_ change: UnifiedDocumentChange) {
        for subscriber in subscribers.values { subscriber.yield(change) }
    }
}
