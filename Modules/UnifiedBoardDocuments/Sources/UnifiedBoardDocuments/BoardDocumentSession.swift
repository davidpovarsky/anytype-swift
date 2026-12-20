import Foundation
import UnifiedDocumentsSDK
import PinkhaAnyEngine
import iTorahBoardKit

/// Scoped to an already enrolled document. The host supplies the original service
/// and its explicit consent decision. Opening never creates or publishes assets.
public struct BoardDocumentSession: Sendable {
    private let store: ManagedDocumentsAdapter
    private let reference: UnifiedDocumentReference
    private static let mime = "application/json"

    public init(store: ManagedDocumentsAdapter, reference: UnifiedDocumentReference) throws {
        guard store.scope == reference.scope else { throw BoardFailure.invalidScope }
        self.store = store
        self.reference = reference
    }

    public struct Revision: Sendable {
        public let board: BoardDocument
        public let native: UnifiedDocumentSnapshot
        public let asset: AnyManagedAssetReference
    }

    private func check(_ board: BoardDocument) throws {
        try board.validate()
        guard UUID(uuidString: board.id) == reference.logicalID,
              board.accountID.utf8.elementsEqual(reference.scope.accountID.utf8),
              board.workspaceID.utf8.elementsEqual(reference.scope.workspaceID.utf8)
        else { throw BoardFailure.invalidScope }
    }

    private func assetName(_ revision: Int) -> String {
        "itorah-board-v1-\(reference.logicalID.uuidString.lowercased())-\(revision).json"
    }

    public func read(revision: Int? = nil) async throws -> Revision? {
        let snapshot = try await store.read(reference)
        var cursor: String?
        var seen = Set<String>()
        var versions: [Int: AnyManagedAssetReference] = [:]
        repeat {
            try Task.checkCancellation()
            let page = try await store.assets(in: reference, after: cursor)
            for asset in page.assets {
                guard let number = Int(asset.name.dropLast(5).split(separator: "-").last ?? ""),
                      number >= 0, asset.name == assetName(number) else { continue }
                guard asset.mime == Self.mime, asset.size <= 8_388_608,
                      versions[number] == nil else { throw BoardFailure.conflict }
                versions[number] = asset
            }
            cursor = page.nextCursor
            if let cursor, !seen.insert(cursor).inserted { throw BoardFailure.conflict }
        } while cursor != nil
        guard let target = revision ?? versions.keys.max(), let asset = versions[target] else { return nil }
        let board = try BoardDocument.read(try await store.readAsset(asset, in: reference))
        try check(board)
        guard board.revision == target,
              try await store.read(reference).nativeVersion == snapshot.nativeVersion else {
            throw BoardFailure.conflict
        }
        return Revision(board: board, native: snapshot, asset: asset)
    }

    public func enroll(_ initial: BoardDocument, operationID: UUID,
                       serverReadableConsent: Bool) async throws -> Revision {
        guard serverReadableConsent else { throw BoardFailure.invalidScope }
        try check(initial)
        let snapshot = try await store.read(reference)
        guard initial.revision == 0, try await read() == nil else { throw BoardFailure.conflict }
        return try await write(initial, against: snapshot, operationID: operationID, consent: serverReadableConsent)
    }

    public func apply(_ operation: BoardOperation, against original: Revision,
                      editableKinds: Set<String>, serverReadableConsent: Bool) async throws -> Revision {
        guard serverReadableConsent, original.native.reference == reference,
              let mutation = UUID(uuidString: operation.operationID) else { throw BoardFailure.invalidScope }
        guard let latest = try await read(), latest.asset == original.asset,
              latest.native.nativeVersion == original.native.nativeVersion else { throw BoardFailure.conflict }
        let next = try latest.board.applying(operation, editableKinds: editableKinds)
        return try await write(next, against: original.native, operationID: mutation, consent: serverReadableConsent)
    }

    private func write(_ board: BoardDocument, against snapshot: UnifiedDocumentSnapshot,
                       operationID: UUID, consent: Bool) async throws -> Revision {
        try check(board)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let data = try encoder.encode(board)
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: directory) }
        let url = directory.appendingPathComponent(assetName(board.revision))
        try data.write(to: url, options: .atomic)
        try Task.checkCancellation()
        let asset = try await store.attachAsset(to: snapshot, operationID: operationID, fileURL: url,
                                                name: url.lastPathComponent, mime: Self.mime,
                                                serverReadableConsent: consent)
        guard let result = try await read(revision: board.revision), result.asset == asset,
              result.board == board else { throw UnifiedDocumentFailure.unresolvedWrite(operationID) }
        return result
    }
}
