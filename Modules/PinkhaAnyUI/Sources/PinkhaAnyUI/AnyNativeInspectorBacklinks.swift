#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration

struct AnyNativeInspectorBacklink: Hashable, Identifiable, Sendable {
    let sourceObjectID: String
    let sourceBlockID: String?
    let scope: Scope
    let structuralTarget: StructuralTarget?

    struct StructuralTarget: Hashable, Sendable {
        let editorID: UUID
        let epochCID: String
        let projectionSHA256: String
        let blockID: String?
    }

    enum Scope: Hashable, Sendable {
        case document
        case parts
    }

    var id: Self { self }
}

@MainActor
private struct AnyNativeInspectorBacklinkReader {
    let document: AnyDocumentPresentation
    let owner: UUID
    let isCurrent: @MainActor @Sendable () -> Bool
    let structuralEditor: AnyStructuralEditorPresentation?
    let structuralRead: AnyStructuralRead?

    struct Snapshot: Sendable {
        let rows: [AnyNativeInspectorBacklink]
        let truncated: Bool
    }

    func read() async throws -> Snapshot {
        try requireCurrent()
        let workspace = document.workspace, objectID = document.objectID
        if let structuralEditor, let structuralRead {
            let indexed = try await structuralEditor.readBacklinks(epochCID: structuralRead.epochCID,
                projectionSHA256: structuralRead.projectionSHA256)
            try requireCurrent()
            let rows = try Self.structuralRows(indexed, workspace: workspace, objectID: objectID,
                editorID: structuralEditor.id, read: structuralRead)
            return Snapshot(rows: rows.rows, truncated: indexed.truncated || rows.omittedParts)
        }
        let documents = document.documents, links = AnyNativeObjectLinks(client: document.client)
        return try await document.nativeSession.perform { lease in
            let authorize: @Sendable () async throws -> Void = {
                try await self.requireCurrent()
                try await lease.validate()
            }
            try await authorize()
            _ = try await documents.read(objectID: objectID, lease: lease)
            let result = try await links.backlinks(spaceID: workspace.spaceID, objectID: objectID,
                requireComplete: false, authorize: authorize)
            try await authorize()
            return Snapshot(rows:
                Self.rows(result.object, scope: .document, spaceID: workspace.spaceID)
                + Self.rows(result.parts, scope: .parts, spaceID: workspace.spaceID),
                truncated: result.truncated)
        }
    }

    func title(for row: AnyNativeInspectorBacklink) async throws -> String {
        try requireCurrent()
        let reader = try AnyHTTPTorahRelatedDocumentReader(client: document.client, workspace: document.workspace,
            allowedTypeIDs: document.capabilities.allowedTargetTypes, noteCollectionIDs: [document.noteMarker.collectionID],
            documentTypePolicy: .nativeCanonicalEditorV1)
        return try await document.nativeSession.perform { lease in
            try await self.requireCurrent()
            let data = try await reader.metadata(objectID: row.sourceObjectID)
            try await lease.validate()
            try await self.requireCurrent()
            return data.title
        }
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard isCurrent() else { throw AnyHostError.sessionClosed }
        try document.requireMounted(owner)
        if document.blocksLegacyStructuralAccess {
            guard let structuralEditor, let structuralRead,
                  document.structuralEditor === structuralEditor, structuralEditor.active,
                  structuralEditor.read?.epochCID == structuralRead.epochCID,
                  structuralEditor.read?.projectionSHA256 == structuralRead.projectionSHA256 else {
                throw AnyStructuralEditorError.staleInput
            }
        } else if structuralEditor != nil {
            throw AnyStructuralEditorError.staleInput
        }
    }

    nonisolated private static func rows(_ links: [AnyNativeObjectLink], scope: AnyNativeInspectorBacklink.Scope,
                                         spaceID: String) -> [AnyNativeInspectorBacklink] {
        var seen = Set<AnyNativeInspectorBacklink>()
        return links.compactMap { link in
            let source = link.source
            guard source.spaceID.utf8.elementsEqual(spaceID.utf8),
                  AnyEditorBlock.validID(source.objectID) else { return nil }
            let blockID = source.dataset == "editor_blocks" && AnyEditorBlock.validID(source.recordID)
                ? source.recordID : nil
            let row = AnyNativeInspectorBacklink(sourceObjectID: source.objectID, sourceBlockID: blockID, scope: scope, structuralTarget: nil)
            return seen.insert(row).inserted ? row : nil
        }
    }
    nonisolated private static func structuralRows(_ indexed: AnyNativeBacklinksSnapshot,
        workspace: AnyTorahWorkspace, objectID: String, editorID: UUID, read: AnyStructuralRead
    ) throws -> (rows: [AnyNativeInspectorBacklink], omittedParts: Bool) {
        guard indexed.accountID.utf8.elementsEqual(workspace.accountID.utf8),
              indexed.spaceID.utf8.elementsEqual(workspace.spaceID.utf8),
              indexed.objectID.utf8.elementsEqual(objectID.utf8) else { throw AnyHostError.wrongWorkspace }

        let blocks = Set(read.blocks.map(\.id))
        var seen = Set<AnyNativeInspectorBacklink>()
        func make(_ link: AnyNativeObjectLink, scope: AnyNativeInspectorBacklink.Scope,
                  targetBlockID: String?) -> AnyNativeInspectorBacklink? {
            let source = link.source
            guard source.spaceID.utf8.elementsEqual(workspace.spaceID.utf8),
                  AnyEditorBlock.validID(source.objectID) else { return nil }
            let sourceBlockID = source.dataset == "editor_blocks" &&
                AnyEditorBlock.validID(source.recordID) ? source.recordID : nil
            let target = AnyNativeInspectorBacklink.StructuralTarget(editorID: editorID,
                epochCID: read.epochCID, projectionSHA256: read.projectionSHA256, blockID: targetBlockID)
            let row = AnyNativeInspectorBacklink(sourceObjectID: source.objectID, sourceBlockID: sourceBlockID,
                scope: scope, structuralTarget: target)
            return seen.insert(row).inserted ? row : nil
        }

        let whole = indexed.object.compactMap { make($0, scope: .document, targetBlockID: nil) }
        var omittedParts = false
        let parts = indexed.parts.compactMap { link -> AnyNativeInspectorBacklink? in
            guard link.target.kind == .object, link.target.dataset == "editor_blocks",
                  let blockID = link.target.recordID, blocks.contains(blockID) else {
                omittedParts = true
                return nil
            }
            return make(link, scope: .parts, targetBlockID: blockID)
        }
        return (whole + parts, omittedParts)
    }

}

@MainActor
struct AnyNativeInspectorBacklinks: View {
    let document: AnyDocumentPresentation
    let isCurrent: @MainActor @Sendable () -> Bool
    let open: (AnyNativeInspectorBacklink) -> Void
    @State private var result: AnyNativeInspectorBacklinkReader.Snapshot?
    @State private var failure: String?
    @State private var retryID = UUID()
    @State private var requestedID: UUID?

    var body: some View {
        let structuralEditor = document.blocksLegacyStructuralAccess ? document.structuralEditor : nil
        let reader = AnyNativeInspectorBacklinkReader(document: document, owner: document.mountedOwnerID,
            isCurrent: isCurrent, structuralEditor: structuralEditor, structuralRead: structuralEditor?.read)
        Group {
            if let result {
                if structuralEditor != nil {
                    Text(AnyUIErrorText.text("תוצאות ממפתח הקישורים של המכשיר", "Results from this device’s link index"))
                        .foregroundStyle(.secondary)
                }
                if result.rows.isEmpty && !result.truncated {
                    Text(AnyUIErrorText.text("אין קישורים נכנסים במפתח של מרחב זה", "No indexed backlinks in this Space"))
                        .foregroundStyle(.secondary)
                }
                if result.truncated {
                    Label(AnyUIErrorText.text("מוצגת רשימה חלקית של הקישורים", "Showing a partial list of backlinks"),
                          systemImage: "info.circle")
                        .foregroundStyle(.secondary)
                }
                section(.document, result: result, reader: reader)
                section(.parts, result: result, reader: reader)
            } else if let failure {
                Text(failure).foregroundStyle(.secondary)
                Button(AnyUIErrorText.text("נסה שוב", "Try again")) {
                    retryID = UUID()
                }
            } else {
                ProgressView()
            }
        }
        .task(id: retryID) {
            guard requestedID != retryID else { return }
            requestedID = retryID
            failure = nil
            do { result = try await reader.read() }
            catch is CancellationError {}
            catch {
                guard !Task.isCancelled, isCurrent() else { return }
                failure = AnyUIErrorText.describe(error)
            }
        }
        .accessibilityIdentifier("any-native-document-inspector.backlinks")
    }

    @ViewBuilder
    private func section(_ scope: AnyNativeInspectorBacklink.Scope, result: AnyNativeInspectorBacklinkReader.Snapshot,
                         reader: AnyNativeInspectorBacklinkReader) -> some View {
        let rows = result.rows.filter { $0.scope == scope }
        if !rows.isEmpty {
            Section(scope == .document ? AnyUIErrorText.text("קישורים למסמך", "Links to the document")
                                       : AnyUIErrorText.text("קישורים לחלקים במסמך", "Links to parts of the document")) {
                ForEach(rows) { row in
                    AnyNativeInspectorBacklinkRow(row: row, reader: reader, open: open)
                }
            }
        }
    }
}

@MainActor
private struct AnyNativeInspectorBacklinkRow: View {
    let row: AnyNativeInspectorBacklink
    let reader: AnyNativeInspectorBacklinkReader
    let open: (AnyNativeInspectorBacklink) -> Void
    @State private var title: String?
    @State private var unavailable = false

    var body: some View {
        Group {
            if let title {
                let label = title.isEmpty ? AnyUIErrorText.text("ללא כותרת", "Untitled") : title
                if row.sourceObjectID != reader.document.objectID || row.sourceBlockID != nil {
                    Button(label) { open(row) }
                        .accessibilityIdentifier("any-native-document-inspector.backlink." + row.sourceObjectID)
                } else {
                    Text(label)
                }
            } else if unavailable {
                Text(AnyUIErrorText.text("המסמך המקשר אינו זמין", "Linking document unavailable"))
                    .foregroundStyle(.secondary)
            } else {
                ProgressView()
            }
        }
        .task(id: row) {
            guard title == nil, !unavailable else { return }
            do { title = try await reader.title(for: row) }
            catch is CancellationError {}
            catch {
                if !Task.isCancelled, reader.isCurrent() { unavailable = true }
            }
        }
    }
}
#endif
