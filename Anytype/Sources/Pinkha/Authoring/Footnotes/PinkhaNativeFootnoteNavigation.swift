import Foundation
import UIKit
import Services
import PinkhaKit

enum PinkhaNativeFootnoteNavigationError: Error, LocalizedError {
    case detachedEditor
    case wrongDocument
    case unresolvedFootnote(PinkhaFootnoteProjection.Issue.Reason)
    case bodyUnavailable
    case bodyNotVisible

    var errorDescription: String? {
        switch self {
        case .detachedEditor:
            return text("The document changed or closed. Open the reference again.")
        case .wrongDocument:
            return text("This reference does not belong to the open document.")
        case .unresolvedFootnote(.missingAnchor):
            return text("The note reference is missing. Its body remains in Footnotes.")
        case .unresolvedFootnote(.ambiguousAnchor):
            return text("The note reference is ambiguous. Its body remains in Footnotes.")
        case .unresolvedFootnote(.emptyNote):
            return text("The note body is empty. Open and edit it from Footnotes.")
        case .unresolvedFootnote(.nestedFootnote):
            return text("The note contains a nested footnote. Its body has been preserved for review.")
        case .bodyUnavailable:
            return text("The note body could not be located. Refresh Footnotes.")
        case .bodyNotVisible:
            return text("The note body is folded or has not been displayed yet. Open its section and try again.")
        }
    }

    private func text(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaFootnoteNavigation", bundle: .main)
    }
}

/// An additive downstream route used by the original semantic-anchor link hook.
/// Only a confirmed native footnote consumes a tap. Other anchors remain owned by
/// the existing Torah Inspector; an invalid owned note throws instead of misrouting.
@MainActor
enum PinkhaNativeFootnoteNavigation {
    private struct Proof {
        let note: PinkhaFootnoteProjection.Entry
        let source: PinkhaNativeFootnoteSourceFence
        let completeSource: PinkhaNativeFootnoteSourceFence
    }

    static func open(anchor: PinkhaSemanticTextAnchor, from editor: EditorPageController) async throws -> Bool {
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor)
        let jump = editor.beginPinkhaJump()
        return try await editor.whileLatestPinkhaJump(jump) {
            try await openLatest(anchor: anchor, from: editor, context: context, jump: jump)
        }
    }

    private static func openLatest(anchor: PinkhaSemanticTextAnchor, from editor: EditorPageController,
                                   context: PinkhaNativeBlockNavigation.Context, jump: UInt64) async throws -> Bool {
        let model = try mountedModel(editor)
        guard let owner = model.pinkhaOriginalWriteOwner else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        let objectID = model.document.objectId
        let spaceID = model.document.spaceId
        let proof = try await proof(anchor: anchor, from: editor)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        // Also before `false`, which opens the Sources screen.
        try editor.checkPinkhaJump(jump)
        guard let proof else { return false }
        guard let body = proof.note.bodyBlocks.first else { throw PinkhaNativeFootnoteNavigationError.bodyUnavailable }
        let document = model.document
        try await PinkhaNativeBlockNavigation.reveal(blockID: body.id, from: editor, jump: jump) {
            try proof.source.validate(in: document)
            try PinkhaNativeFootnoteSourceFence.validateBody(anchor: anchor, bodyBlockID: body.id, in: document)
        }
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        // The final consumed=true decision must remain unique across the whole
        // current tree, even if an original publication is still queued.
        try proof.completeSource.validate(in: document)
        try proof.source.validate(in: document)
        try PinkhaNativeFootnoteSourceFence.validateBody(anchor: anchor, bodyBlockID: body.id, in: document)
        try editor.checkPinkhaJump(jump)
        // A short document does not scroll, so without this the tap looks like it did nothing.
        if let item = editor.dataSourceItem(for: body.id),
           let index = editor.dataSource.indexPath(for: item),
           let frame = editor.collectionView.layoutAttributesForItem(at: index)?.frame {
            PinkhaBlockFlashView.show(frame: frame, in: editor.collectionView)
        }
        return true
    }

    /// Read-only lookup. Inline ordinals use the scoped live display feed; this
    /// returned projection is not an enduring rendering or navigation authority.
    static func entry(anchor: PinkhaSemanticTextAnchor,
                      from editor: EditorPageController) async throws -> PinkhaFootnoteProjection.Entry? {
        try await proof(anchor: anchor, from: editor)?.note
    }

    private static func proof(anchor: PinkhaSemanticTextAnchor,
                              from editor: EditorPageController) async throws -> Proof? {
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor)
        let model = try mountedModel(editor)
        guard let owner = model.pinkhaOriginalWriteOwner else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        let document = model.document
        let objectID = document.objectId
        let spaceID = document.spaceId
        guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaNativeFootnoteNavigationError.wrongDocument
        }
        try Task.checkCancellation()
        let original = try PinkhaNativeBlockTraversal(rootID: objectID, container: document.infoContainer).orderedBlocks
        let source = try PinkhaNativeFootnoteSourceFence(blocks: original)
        let hasNativeBody = try original.contains { block in
            guard let value = block.fields[PinkhaFootnoteMetadata.key] else { return false }
            if case .nullValue = value.kind { return false }
            guard case .stringValue(let marker) = value.kind else {
                throw PinkhaNativeFootnoteNavigationError.bodyUnavailable
            }
            return try PinkhaFootnoteMetadata.decode(marker, spaceID: spaceID, objectID: objectID) == anchor
        }
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document, forNavigation: true,
                                                                     nativeOwner: owner)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        try source.validate(in: document)
        try PinkhaNativeFootnoteSourceFence.validateProjection(snapshot, in: document)
        guard snapshot.spaceID == spaceID, snapshot.objectID == objectID else {
            throw PinkhaNativeFootnoteNavigationError.wrongDocument
        }
        // A Torah/open-question anchor without a native note body must not consume
        // its source tap, including when unrelated notes need review elsewhere.
        let hasSnapshotBody = snapshot.blocks.contains(where: { $0.footnoteAnchor == anchor })
        guard hasNativeBody == hasSnapshotBody else { throw PinkhaNativeBlockNavigationError.changedStructure }
        guard hasSnapshotBody else { return nil }
        let projection = try await PinkhaNativeFootnoteProjection.make(snapshot)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        try owner.validateOwnership()
        try source.validate(in: document)
        if let issue = projection.issues.first(where: { $0.anchor == anchor }) {
            throw PinkhaNativeFootnoteNavigationError.unresolvedFootnote(issue.reason)
        }
        guard let note = projection.entries.first(where: { $0.anchor == anchor }),
              let body = note.bodyBlocks.first else {
            throw PinkhaNativeFootnoteNavigationError.bodyUnavailable
        }
        try PinkhaNativeFootnoteSourceFence.validateBody(anchor: anchor, bodyBlockID: body.id, in: document)
        let witness = try source.witness(for: [body.id] + note.fragments.map(\.blockID), in: document)
        return .init(note: note, source: witness, completeSource: source)
    }

    private static func mountedModel(_ editor: EditorPageController) throws -> any EditorPageViewModelProtocol {
        guard let model = editor.viewModel, editor.viewIfLoaded?.window != nil else {
            throw PinkhaNativeFootnoteNavigationError.detachedEditor
        }
        return model
    }

    private static func ensureMounted(_ editor: EditorPageController, model: any EditorPageViewModelProtocol,
                                      objectID: String, spaceID: String, owner: EditorDocumentWriteOwner) throws {
        guard editor.viewIfLoaded?.window != nil, editor.viewModel === model,
              editor.viewModel.pinkhaOriginalWriteOwner === owner,
              editor.viewModel.document.objectId == objectID,
              editor.viewModel.document.spaceId == spaceID else {
            throw PinkhaNativeFootnoteNavigationError.detachedEditor
        }
    }
}
