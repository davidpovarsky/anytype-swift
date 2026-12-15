import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

public struct UnifiedEditorProjection: Sendable {
    public let document: UnifiedDocumentReference
    /// Existing native block ID; a projection never creates another document identity.
    public let projectionID: String
    public let revision: String
    public let title: String
    public let source: String
    /// Native inline Markdown/source, not a conversion of the full object.
    public let syntax: String
    /// Original full read plus owner and CAS captures. Treat these bytes as opaque.
    public let opaqueState: Data
    public init(document: UnifiedDocumentReference, projectionID: String, revision: String,
                title: String, source: String, syntax: String, opaqueState: Data) {
        self.document = document; self.projectionID = projectionID; self.revision = revision
        self.title = title; self.source = source; self.syntax = syntax; self.opaqueState = opaqueState
    }
}

private struct EditorProjectionArchive: Codable {
    let contract: String
    let schemaVersion: Int
    let document: UnifiedDocumentReference
    let projectionID: String
    let nativeVersion: String
    let engineStartedAt: String
    let ownerGeneration: UUID
    let responses: UnifiedNativeResponses
}

extension ManagedDocumentsAdapter {
    /// Hosts such as Notebook edit an explicit native source projection. Unknown
    /// blocks and metadata remain in the one native document and the frozen read.
    public func editorProjection(in snapshot: UnifiedDocumentSnapshot,
                                 blockID: String) throws -> UnifiedEditorProjection {
        try requireCurrentOwner(snapshot)
        guard let block = snapshot.editableTextBlocks.first(where: { $0.id == blockID }) else {
            throw UnifiedDocumentFailure.readOnlyBlock(blockID)
        }
        let archive = EditorProjectionArchive(contract: UnifiedDocumentsContract.identifier,
            schemaVersion: 1, document: snapshot.reference, projectionID: blockID,
            nativeVersion: snapshot.nativeVersion, engineStartedAt: snapshot.engineStartedAt,
            ownerGeneration: snapshot.ownerGeneration, responses: snapshot.responses)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return .init(document: snapshot.reference, projectionID: blockID, revision: snapshot.nativeVersion,
            title: snapshot.title, source: block.text, syntax: block.type == "code" ? "plain-text" : "markdown", opaqueState: try encoder.encode(archive))
    }

    public func prepareTextEdit(from projection: UnifiedEditorProjection, source: String,
                                operationID: UUID) throws -> UnifiedTextEdit {
        let (archive, snapshot) = try projectionSnapshot(projection)
        return try prepareTextEdit(in: snapshot, blockID: archive.projectionID, text: source, operationID: operationID)
    }

    public func prepareTitleEdit(from projection: UnifiedEditorProjection, title: String,
                                 operationID: UUID) throws -> UnifiedPreparedNativeMutation {
        let (_, snapshot) = try projectionSnapshot(projection)
        return try prepareMetadataEdit(in: snapshot, patch: .init(name: title), operationID: operationID)
    }

    /// Rehydrates only frozen read data, never credentials or a native session.
    /// The same scope/run/generation is checked before it can prepare a new write.
    public func editorProjection(opaqueState: Data) throws -> UnifiedEditorProjection {
        guard opaqueState.count <= 48 * 1024 * 1024 else { throw UnifiedDocumentFailure.invalidInput("projection state") }
        let archive = try JSONDecoder().decode(EditorProjectionArchive.self, from: opaqueState)
        let snapshot = try decodeProjection(archive)
        let value = try editorProjection(in: snapshot, blockID: archive.projectionID)
        return .init(document: value.document, projectionID: value.projectionID, revision: value.revision,
            title: value.title, source: value.source, syntax: value.syntax, opaqueState: opaqueState)
    }

    private func projectionSnapshot(_ projection: UnifiedEditorProjection) throws -> (EditorProjectionArchive, UnifiedDocumentSnapshot) {
        guard projection.opaqueState.count <= 48 * 1024 * 1024 else {
            throw UnifiedDocumentFailure.invalidInput("projection state")
        }
        let archive = try JSONDecoder().decode(EditorProjectionArchive.self, from: projection.opaqueState)
        guard archive.document == projection.document, archive.projectionID == projection.projectionID,
              archive.nativeVersion.utf8.elementsEqual(projection.revision.utf8) else {
            throw UnifiedDocumentFailure.invalidReference
        }
        return (archive, try decodeProjection(archive))
    }

    private func decodeProjection(_ archive: EditorProjectionArchive) throws -> UnifiedDocumentSnapshot {
        guard archive.contract == UnifiedDocumentsContract.identifier, archive.schemaVersion == 1 else {
            throw UnifiedDocumentFailure.invalidInput("projection contract")
        }
        try requireScope(archive.document)
        let identity = try AnyManagedDocumentIdentity.decode(decode(archive.responses.identity),
            expectedObjectID: archive.document.nativeObjectID, accountID: scope.accountID,
            networkID: backend.nativeNetworkID ?? "", spaceID: scope.spaceID, workspaceID: scope.workspaceID)
        let object = try decode(archive.responses.object)
        let rendered = try decode(archive.responses.markdown)
        guard identity.objectID.utf8.elementsEqual(archive.document.nativeObjectID.utf8),
              identity.logicalID == archive.document.logicalID,
              object["objectId"]?.string == archive.document.nativeObjectID,
              let record = object["record"], record["id"]?.string == archive.document.nativeObjectID,
              record["spaceId"]?.string == scope.spaceID,
              let renderedVersion = rendered["version"]?.string,
              renderedVersion.utf8.elementsEqual(archive.nativeVersion.utf8),
              let source = rendered["content"]?.string else { throw UnifiedDocumentFailure.invalidReference }
        let native = try AnyEditorSnapshot(spaceID: scope.spaceID, objectID: archive.document.nativeObjectID,
            title: record["any"]?["name"]?.string ?? "", response: decode(archive.responses.blockQuery))
        return .init(reference: archive.document, nativeVersion: archive.nativeVersion,
            engineStartedAt: archive.engineStartedAt, ownerGeneration: archive.ownerGeneration,
            native: native, nativeObject: record, markdown: source, responses: archive.responses)
    }
}
