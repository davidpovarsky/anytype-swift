import Foundation
import Factory
import PinkhaKit
import Services
import ProtobufMessages
import SwiftProtobuf

/// All authoring metadata belongs to native blocks and participates in the
/// original document's persistence, Undo and sync. This adapter owns no store.
@MainActor
final class AnytypePinkhaResearchMetadataStore: PinkhaResearchBatchMetadataStore {
    enum Failure: Error {
        case closedDocument, permissionDenied, wrongScope, missingBlock
        case malformedValue, unsupportedKey, conflict, mutationInProgress, readbackFailed
        case unqualifiedWriter, writeUncertain
    }

    private struct Scope: Hashable {
        let accountID: String
        let spaceID: String
        let objectID: String
        let blockID: String
    }
    private static var activeMutations = Set<Scope>()

    let spaceID: String
    let objectID: String
    private let accountID: String
    private let document: any BaseDocumentProtocol
    private let blockService: any BlockServiceProtocol
    private let accountStorage: any BasicUserInfoStorageProtocol
    private weak var writeOwner: EditorDocumentWriteOwner?

    init(document: some BaseDocumentProtocol,
         writeOwner: EditorDocumentWriteOwner? = nil,
         blockService: any BlockServiceProtocol = Container.shared.blockService(),
         accountStorage: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage()) {
        self.document = document
        self.writeOwner = writeOwner
        self.spaceID = document.spaceId
        self.objectID = document.objectId
        self.blockService = blockService
        self.accountStorage = accountStorage
        self.accountID = accountStorage.usersId
    }

    func read(blockID: String, key: String) async throws -> String? {
        try validateKey(key)
        let blocks = try await readBlocks(writing: false)
        guard let block = blocks.first(where: { $0.id == blockID }) else { throw Failure.missingBlock }
        return try Self.value(block.fields.fields[key])
    }

    func readMetadataForLiveBlocks(key: String) async throws -> [String: String] {
        try validateKey(key)
        let blocks = try await readBlocks(writing: false)
        var result: [String: String] = [:]
        for block in blocks {
            if let string = try Self.value(block.fields.fields[key]) { result[block.id] = string }
        }
        return result
    }

    func liveBlockIDs() async throws -> Set<String> {
        Set(try await readBlocks(writing: false).map(\.id))
    }

    /// The original native command replaces the complete field map. Preserve
    /// all freshly read unrelated fields. The local lock prevents
    /// reentrancy across scenes; expected-value + fresh readback detects a
    /// conflict. It is not claimed to be a cross-client atomic transaction.
    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        guard let writeOwner else { throw Failure.unqualifiedWriter }
        try writeOwner.validateDocument(document)
        try await writeOwner.performMutation(contextId: objectID) { [self] in
            try await applyMutation(blockID: blockID, key: key, expected: expected, replacement: replacement)
        }
    }

    private func applyMutation(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        try validateKey(key)
        try validateScope(writing: true)
        let scope = Scope(accountID: accountID, spaceID: spaceID, objectID: objectID, blockID: blockID)
        guard Self.activeMutations.insert(scope).inserted else { throw Failure.mutationInProgress }
        defer { Self.activeMutations.remove(scope) }
        let blocks = try await readBlocks(writing: true)
        guard let block = blocks.first(where: { $0.id == blockID }) else { throw Failure.missingBlock }
        guard !block.fields.fields["isLocked", default: .init()].boolValue else { throw Failure.permissionDenied }
        guard exact(try Self.value(block.fields.fields[key]), expected) else { throw Failure.conflict }
        if exact(expected, replacement) { return }
        try validateScope(writing: true)
        var fields = block.fields.fields
        if let replacement { fields[key] = .with { $0.stringValue = replacement } }
        else { fields.removeValue(forKey: key) }
        var writeFailed = false
        do { try await blockService.setFields(objectId: objectID, blockId: blockID, fields: fields) }
        catch { writeFailed = true }
        // Do not return success from an RPC receipt alone. Read the live original
        // object, including after an uncertain cancellation at the write boundary.
        do {
            try validateScope(writing: true, checkCancellation: false)
            let after = try await readBlocks(writing: true, checkCancellation: false)
            guard let written = after.first(where: { $0.id == blockID }),
                  exact(try Self.value(written.fields.fields[key]), replacement),
                  try encodedFields(written.fields.fields) == encodedFields(fields) else {
                throw Failure.readbackFailed
            }
        } catch {
            // Do not retry a possibly applied native write or detach it from its
            // original owner after cancellation/retirement.
            if writeFailed { throw Failure.writeUncertain }
            throw error
        }
    }

    private func validateScope(writing: Bool, checkCancellation: Bool = true) throws {
        if checkCancellation { try Task.checkCancellation() }
        guard !accountID.isEmpty, accountStorage.usersId == accountID,
              document.spaceId == spaceID, document.objectId == objectID else { throw Failure.wrongScope }
        guard document.isOpened, document.mode.isHandling else { throw Failure.closedDocument }
        guard let writeOwner else { throw Failure.unqualifiedWriter }
        try writeOwner.validateDocument(document)
        if writing, document.isLocked || !document.permissions.canEditBlocks { throw Failure.permissionDenied }
    }

    private func readBlocks(writing: Bool, checkCancellation: Bool = true) async throws -> [Anytype_Model_Block] {
        guard let writeOwner else { throw Failure.unqualifiedWriter }
        return try await writeOwner.performRead(contextId: objectID, spaceId: spaceID, rpcNames: ["ObjectShow"]) { [self] in
            try await readNativeBlocks(writing: writing, checkCancellation: checkCancellation)
        }
    }

    private func readNativeBlocks(writing: Bool, checkCancellation: Bool) async throws -> [Anytype_Model_Block] {
        try validateScope(writing: writing, checkCancellation: checkCancellation)
        let response = try await ClientCommands.objectShow(.with {
            $0.contextID = objectID
            $0.objectID = objectID
            $0.spaceID = spaceID
        }).invoke()
        try validateScope(writing: writing, checkCancellation: checkCancellation)
        return try Self.validatedSnapshot(response, spaceID: spaceID, objectID: objectID, writing: writing).blocks
    }

    static func validatedSnapshot(
        _ response: Anytype_Rpc.Object.Show.Response, spaceID: String, objectID: String, writing: Bool,
        validateVisibility: (ObjectDetails) throws -> Void = { _ in }
    ) throws -> (details: ObjectDetails, blocks: [Anytype_Model_Block]) {
        guard response.objectView.rootID == objectID,
              let raw = response.objectView.details.first(where: { $0.id == objectID })?.details else {
            throw Failure.wrongScope
        }
        let details = try ObjectDetails(protobufStruct: raw)
        guard details.id == objectID, details.spaceId == spaceID else { throw Failure.wrongScope }
        try validateVisibility(details)
        guard !details.isDeleted else { throw Failure.wrongScope }
        if writing {
            let restrictions = MiddlewareObjectRestrictionsConverter
                .convertObjectRestrictions(middlewareRestrictions: response.objectView.restrictions).objectRestriction
            guard !details.isReadonly, !details.isArchived, !restrictions.contains(.blocks) else {
                throw Failure.permissionDenied
            }
        }
        let blocks = response.objectView.blocks
        guard Set(blocks.map(\.id)).count == blocks.count,
              blocks.contains(where: { $0.id == objectID }) else { throw Failure.malformedValue }
        let indexed = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
        var pending = [objectID], reached = Set<String>()
        while let id = pending.popLast() {
            guard reached.insert(id).inserted, let block = indexed[id] else { throw Failure.malformedValue }
            pending.append(contentsOf: block.childrenIds)
        }
        guard reached.count == blocks.count else { throw Failure.malformedValue }
        return (details, blocks)
    }

    private func validateKey(_ key: String) throws {
        guard key.hasPrefix("pinkha.authoring."), key.hasSuffix(".v1"), key.utf8.count <= 128 else {
            throw Failure.unsupportedKey
        }
    }

    static func value(_ value: Google_Protobuf_Value?) throws -> String? {
        guard let value else { return nil }
        switch value.kind {
        case .stringValue(let string): return string
        case .nullValue: return nil
        default: throw Failure.malformedValue
        }
    }

    private func exact(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): return true
        case let (.some(lhs), .some(rhs)): return lhs.utf8.elementsEqual(rhs.utf8)
        default: return false
        }
    }

    private func encodedFields(_ fields: BlockFields) throws -> Data {
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        return try Google_Protobuf_Struct.with { $0.fields = fields }.serializedData(options: options)
    }
}
