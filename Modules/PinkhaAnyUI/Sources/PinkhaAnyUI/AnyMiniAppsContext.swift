#if canImport(UIKit) && canImport(HanlinMiniAppsBridge)
import Foundation
import UIKit
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaHanlinCore
import PinkhaHanlinUI
import HanlinMiniAppsBridge

struct AnyMiniAppsBlockMetadata: Codable, Equatable, Sendable {
    let type: String
    let inlineMarkdown: String
    let style: AnyJSON

    init(_ block: AnyEditorBlock) {
        type = block.type; inlineMarkdown = block.text
        style = block.native["style"] ?? .object([:])
    }

    var projection: AnyInlineMarkdown {
        type == "code" ? .init(literal: inlineMarkdown) : .init(inlineMarkdown)
    }

    func replacing(_ mutation: PinkhaMiniAppsEditPlan.Mutation) throws -> Self {
        let value = try projection.replacing(
            displayRange: .init(location: mutation.location, length: mutation.length),
            withLiteral: mutation.replacement)
        return .init(type: type, inlineMarkdown: value, style: style)
    }

    private init(type: String, inlineMarkdown: String, style: AnyJSON) {
        self.type = type; self.inlineMarkdown = inlineMarkdown; self.style = style
    }

    /// Restrict exact representation checks to this native MiniApps contract.
    /// The general AnyJSON equality and the serialized journal stay unchanged.
    func matchesExactly(_ other: Self) -> Bool {
        type.utf8.elementsEqual(other.type.utf8) &&
        inlineMarkdown.utf8.elementsEqual(other.inlineMarkdown.utf8) &&
        Self.exactStyle(style, other.style)
    }

    private static func exactStyle(_ lhs: AnyJSON, _ rhs: AnyJSON) -> Bool {
        switch (lhs, rhs) {
        case (.string(let lhs), .string(let rhs)):
            return lhs.utf8.elementsEqual(rhs.utf8)
        case (.array(let lhs), .array(let rhs)):
            return lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { exactStyle($0.0, $0.1) }
        case (.object(let lhs), .object(let rhs)):
            guard lhs.count == rhs.count else { return false }
            let left = lhs.sorted { $0.key.utf8.lexicographicallyPrecedes($1.key.utf8) }
            let right = rhs.sorted { $0.key.utf8.lexicographicallyPrecedes($1.key.utf8) }
            return zip(left, right).allSatisfy {
                $0.0.key.utf8.elementsEqual($0.1.key.utf8) && exactStyle($0.0.value, $0.1.value)
            }
        default:
            return lhs == rhs
        }
    }

    func snapshot(id: String) throws -> PinkhaMiniAppsBlockSnapshot {
        .init(id: id, text: projection.display, marks: try AnyMiniAppsCodec.encode(self))
    }
}

enum AnyMiniAppsCodec {
    static func encode<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }
    static func digest<T: Encodable>(_ value: T) throws -> String {
        AnyContentDigest.sha256(try encode(value))
    }
    static var sourceAppID: String? { Bundle.main.bundleIdentifier }
    static var callbacks: MiniAppCallbacks {
        let types = Bundle.main.object(forInfoDictionaryKey: "CFBundleURLTypes") as? [[String: Any]] ?? []
        guard let scheme = types.compactMap({ $0["CFBundleURLSchemes"] as? [String] }).flatMap({ $0 }).first,
              let url = URL(string: scheme + "://miniapps/return") else { return .init() }
        return .init(success: url, error: url, cancel: url)
    }

    @MainActor
    static func returnTarget(_ request: MiniAppInvocation) -> PinkhaMiniAppsReturnQueue.Target? {
        guard request.source.appID == AnyMiniAppsCodec.sourceAppID,
              PinkhaMiniAppsEngineScope.any.matches(request.source),
              let account = request.source.metadata["anytype.accountID"],
              let space = request.source.metadata["anytype.spaceID"],
              let object = request.source.documentID,
              !account.isEmpty, !space.isEmpty, AnyEditorBlock.validID(object) else { return nil }
        return .init(requestID: request.id, engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                     accountID: account, spaceID: space, documentID: object, sceneID: request.source.sceneID)
    }

    @MainActor
    static func matches(_ request: MiniAppInvocation, document: AnyDocumentPresentation) -> Bool {
        guard let target = returnTarget(request) else { return false }
        return matches(target, document: document)
    }

    @MainActor
    static func matches(_ target: PinkhaMiniAppsReturnQueue.Target, document: AnyDocumentPresentation) -> Bool {
        let editor = document.surface as? AnyNativeEditorController
        return target.matchesEditor(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                    accountID: document.workspace.accountID, spaceID: document.workspace.spaceID,
                                    documentID: document.objectID,
                                    sceneID: editor?.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier)
    }
}

struct AnyMiniAppsCapturedContext: Sendable {
    let source: MiniAppSourceContext
    let inputs: [MiniAppContent]

    struct SelectionOrigin {
        let blockIDs: [String]
        let focusedBlockID: String?
        let range: NSRange
        let visibleText: String?
    }

    @MainActor
    static func selectionAction(document: AnyDocumentPresentation, textView: UITextView,
                                blockID: String?, range: NSRange) -> UIAction? {
        guard document.isMounted, let blockID, range.length > 0,
              textView.window != nil, textView.markedTextRange == nil,
              let text = textView.text,
              PinkhaMiniAppsEditPlanner.range(location: range.location,
                                             length: range.length, in: text) != nil else { return nil }
        let origin = SelectionOrigin(blockIDs: [blockID], focusedBlockID: blockID,
                                     range: range, visibleText: text)
        let owner = document.mountedOwnerID
        return UIAction(title: "MiniApps", image: UIImage(systemName: "square.grid.2x2"),
                        identifier: .init("pinkha.miniapps.selection")) { [weak document] _ in
            guard let document, (try? document.requireMounted(owner)) != nil else { return }
            AnyNativeMiniAppsCoordinator.shared.present(document, selection: origin)
        }
    }

    @MainActor
    static func capture(document: AnyDocumentPresentation, editor: AnyNativeEditorController,
                        origin: SelectionOrigin,
                        additionalInputs: [MiniAppContent] = []) async throws -> Self {
        guard !document.blocksLegacyStructuralAccess else { throw AnyHostError.changedDocument }
        let owner = document.mountedOwnerID
        let selected = origin.blockIDs
        let selectionRange = origin.range
        await document.flush()
        try document.requireMounted(owner)
        guard !document.blocksLegacyStructuralAccess, !document.hasPendingEdits, !document.isLoading,
              let visible = document.read, let appID = AnyMiniAppsCodec.sourceAppID,
              AnyMiniAppsCodec.callbacks.success != nil else { throw AnyHostError.changedDocument }
        let store = document.documents, objectID = document.objectID
        let current = try await document.nativeSession.perform {
            try await store.read(objectID: objectID, lease: $0)
        }
        try document.requireMounted(owner)
        guard !document.blocksLegacyStructuralAccess,
              current.snapshot == visible.snapshot, current.nativeVersion == visible.nativeVersion,
              document.read?.snapshot == visible.snapshot, !document.hasPendingEdits
        else { throw AnyHostError.changedDocument }

        let blocks = Dictionary(uniqueKeysWithValues: current.snapshot.blocks.map { ($0.id, $0) })
        let textTypes = Set(["paragraph", "heading", "quote", "code", "list_item", "check_list_item"])
        let snapshots = try current.snapshot.depthFirstIDs.compactMap { id -> PinkhaMiniAppsBlockSnapshot? in
            guard let block = blocks[id], textTypes.contains(block.type) else { return nil }
            return try AnyMiniAppsBlockMetadata(block).snapshot(id: id)
        }
        let selection: MiniAppTextSelection?
        if selected.count == 1, let id = selected.first, id == origin.focusedBlockID {
            guard let block = snapshots.first(where: { $0.id == id }),
                  origin.visibleText.map({ block.text.utf8.elementsEqual($0.utf8) }) ?? true,
                  let range = PinkhaMiniAppsEditPlanner.range(location: selectionRange.location,
                    length: selectionRange.length, in: block.text) else { throw AnyHostError.invalidSelection }
            selection = .init(location: selectionRange.location, length: selectionRange.length,
                              text: String(block.text[range]), blockIDs: [id])
        } else if !selected.isEmpty {
            guard Set(selected).isSubset(of: Set(current.snapshot.depthFirstIDs)) else { throw AnyHostError.invalidSelection }
            let picked = snapshots.filter { selected.contains($0.id) }
            let text = picked.map(\.text).joined(separator: "\n")
            selection = .init(location: 0, length: text.utf16.count, text: text, blockIDs: picked.map(\.id))
        } else { selection = nil }

        let encoded = try AnyMiniAppsCodec.encode(snapshots)
        guard let encodedString = String(data: encoded, encoding: .utf8) else { throw AnyHostError.invalidSelection }
        let metadata = [
            PinkhaMiniAppsEngineScope.metadataKey: PinkhaMiniAppsEngineScope.any.rawValue,
            "anytype.accountID": document.workspace.accountID,
            "anytype.spaceID": document.workspace.spaceID,
            "anytype.blocks": encodedString,
            "anytype.nativeVersion": current.nativeVersion,
            "anytype.insertionAnchor": selected.last ?? origin.focusedBlockID ?? current.snapshot.depthFirstIDs.last ?? ""
        ]
        let source = MiniAppSourceContext(appID: appID, displayName: "Pinkha",
            documentID: document.objectID, documentTitle: current.snapshot.title,
            revision: current.snapshot.revision, selection: selection,
            documentText: snapshots.map(\.text).joined(separator: "\n"),
            kind: "editor", locator: document.objectID,
            sceneID: editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier,
            metadata: metadata)
        var inputs: [MiniAppContent] = [.init(kind: .text, text: selection?.text ?? "",
                                            typeIdentifier: "public.utf8-plain-text")]
        inputs.append(contentsOf: additionalInputs)
        return .init(source: source, inputs: inputs)
    }
}
#endif
