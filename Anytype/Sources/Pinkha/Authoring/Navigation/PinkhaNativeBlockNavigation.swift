import Foundation
import UIKit
import Factory
import Services

enum PinkhaNativeBlockNavigationError: Error, LocalizedError {
    case staleContext, presentationChanged, missingBlock, changedStructure, disclosureUnavailable, rowUnavailable, timedOut

    var errorDescription: String? {
        switch self {
        case .staleContext:
            PinkhaHeartAuthoringStrings.text("The document, account or window changed. Open the reference again.")
        case .presentationChanged:
            PinkhaHeartAuthoringStrings.text("The presentation above the editor changed. Return to the document and open the reference again.")
        case .missingBlock:
            PinkhaHeartAuthoringStrings.text("This block is no longer in the open document.")
        case .changedStructure:
            PinkhaHeartAuthoringStrings.text("The document structure changed during navigation. Try again.")
        case .disclosureUnavailable:
            PinkhaHeartAuthoringStrings.text("This chapter cannot currently be expanded or collapsed in the original editor.")
        case .rowUnavailable:
            PinkhaHeartAuthoringStrings.text("The original editor has not displayed this block.")
        case .timedOut:
            PinkhaHeartAuthoringStrings.text("The editor did not finish displaying this block. Try again after its update finishes.")
        }
    }
}

/// Navigation over the actual native hierarchy and row models. It never builds
/// a text configuration, writes fields, creates a toggle store, or owns a writer.
@MainActor
enum PinkhaNativeBlockNavigation {
    /// A bounded operation's original UI identity, reusable across an earlier
    /// asynchronous anchor lookup. It grants no additional document authority.
    @MainActor
    final class Context {
        enum PresentationRequirement: Equatable {
            /// A retained request awaiting its own sheet's actual dismissal.
            /// The later action must create a fresh, stricter Context.
            case documentOnly
            /// Disclosure can run inside the same original sidebar presentation.
            case unchanged
            /// A reveal must start and finish with the editor uncovered.
            case uncovered
        }

        private struct PresentationSnapshot: Equatable {
            struct Edge: Equatable {
                let presenter: ObjectIdentifier
                let presented: ObjectIdentifier
            }
            let ancestors: [ObjectIdentifier]
            let root: ObjectIdentifier?
            let edges: [Edge]
            let coversEditor: Bool
        }

        let document: any BaseDocumentProtocol
        private weak var editor: EditorPageController?
        private weak var model: (any EditorPageViewModelProtocol)?
        private weak var window: UIWindow?
        private weak var owner: EditorDocumentWriteOwner?
        private let ownerID: ObjectIdentifier?
        private let accountStorage: any BasicUserInfoStorageProtocol
        private let accountID: String
        private let spaceID: String
        private let objectID: String
        private let windowID: String
        private let presentation: PresentationSnapshot?
        private let validateTarget: @MainActor () throws -> Void

        init(editor: EditorPageController,
             presentation requirement: PresentationRequirement = .unchanged,
             accountStorage: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage(),
             validateTarget: @escaping @MainActor () throws -> Void = {}) throws {
            guard let model = editor.viewModel, let window = editor.viewIfLoaded?.window,
                  let windowID = window.windowScene?.session.persistentIdentifier,
                  !windowID.isEmpty, !accountStorage.usersId.isEmpty else {
                throw PinkhaNativeBlockNavigationError.staleContext
            }
            self.editor = editor; self.model = model; self.window = window
            document = model.document
            owner = model.pinkhaOriginalWriteOwner
            ownerID = model.pinkhaOriginalWriteOwner.map(ObjectIdentifier.init)
            self.accountStorage = accountStorage; accountID = accountStorage.usersId
            self.validateTarget = validateTarget
            spaceID = document.spaceId; objectID = document.objectId; self.windowID = windowID
            switch requirement {
            case .documentOnly:
                presentation = nil
            case .unchanged, .uncovered:
                let snapshot = try Self.presentationSnapshot(editor: editor, window: window)
                guard requirement != .uncovered || !snapshot.coversEditor else {
                    throw PinkhaNativeBlockNavigationError.presentationChanged
                }
                presentation = snapshot
            }
            _ = try validate()
        }

        @discardableResult
        func validate() throws -> EditorPageController {
            try Task.checkCancellation()
            guard let editor, let model, let window, editor.viewModel === model,
                  model.document === document, editor.viewIfLoaded?.window === window,
                  document.isOpened, document.mode.isHandling, document.details?.isDeleted != true,
                  accountStorage.usersId.utf8.elementsEqual(accountID.utf8),
                  document.spaceId.utf8.elementsEqual(spaceID.utf8),
                  document.objectId.utf8.elementsEqual(objectID.utf8),
                  window.windowScene?.session.persistentIdentifier.utf8.elementsEqual(windowID.utf8) == true,
                  model.pinkhaOriginalWriteOwner.map(ObjectIdentifier.init) == ownerID else {
                throw PinkhaNativeBlockNavigationError.staleContext
            }
            if ownerID != nil {
                guard let owner else { throw PinkhaNativeBlockNavigationError.staleContext }
                try owner.validateDocument(document)
            }
            // The original Inspector reserves presentation before UIKit has a
            // presented controller. Observe that same session on every wake.
            if let session = model.torahSession, session.presentationHost == .editor,
               session.selection != nil || session.isSearchPresented || session.isInspectorPending {
                throw PinkhaNativeBlockNavigationError.presentationChanged
            }
            if let presentation,
               try Self.presentationSnapshot(editor: editor, window: window) != presentation {
                throw PinkhaNativeBlockNavigationError.presentationChanged
            }
            try validateTarget()
            return editor
        }

        /// Capture real UIKit containment and presentation edges. A controller
        /// presenting the editor's own container is not covering the editor;
        /// any other presented controller is. No navigator or registry is added.
        private static func presentationSnapshot(editor: EditorPageController,
                                                 window: UIWindow) throws -> PresentationSnapshot {
            var ancestors: [UIViewController] = []
            var ancestorIDs = Set<ObjectIdentifier>()
            var current: UIViewController? = editor
            while let controller = current {
                guard ancestors.count < 128, ancestorIDs.insert(ObjectIdentifier(controller)).inserted,
                      !controller.isBeingDismissed, !controller.isBeingPresented else {
                    throw PinkhaNativeBlockNavigationError.presentationChanged
                }
                ancestors.append(controller)
                current = controller.parent
            }
            var seeds = ancestors
            if let root = window.rootViewController, !ancestorIDs.contains(ObjectIdentifier(root)) {
                seeds.append(root)
            }
            var visited = Set<ObjectIdentifier>()
            var edges: [PresentationSnapshot.Edge] = []
            var coversEditor = false
            for seed in seeds {
                var presenter: UIViewController? = seed
                while let controller = presenter, visited.insert(ObjectIdentifier(controller)).inserted {
                    guard visited.count <= 256, !controller.isBeingDismissed, !controller.isBeingPresented else {
                        throw PinkhaNativeBlockNavigationError.presentationChanged
                    }
                    guard let presented = controller.presentedViewController else { break }
                    edges.append(.init(presenter: ObjectIdentifier(controller), presented: ObjectIdentifier(presented)))
                    if !ancestorIDs.contains(ObjectIdentifier(presented)) { coversEditor = true }
                    presenter = presented
                }
            }
            return .init(ancestors: ancestors.map(ObjectIdentifier.init),
                         root: window.rootViewController.map(ObjectIdentifier.init),
                         edges: edges, coversEditor: coversEditor)
        }

        func validate(path: [String]) throws {
            _ = try validate()
            guard path.first?.utf8.elementsEqual(document.objectId.utf8) == true else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
            for (index, id) in path.enumerated() {
                guard let block = document.infoContainer.get(id: id),
                      block.id.utf8.elementsEqual(id.utf8) else {
                    throw PinkhaNativeBlockNavigationError.missingBlock
                }
                if index > 0 {
                    guard let parent = document.infoContainer.get(id: path[index - 1]),
                          parent.childrenIds.filter({ $0.utf8.elementsEqual(id.utf8) }).count == 1 else {
                        throw PinkhaNativeBlockNavigationError.changedStructure
                    }
                }
            }
        }
    }

    /// `jump` comes from `beginPinkhaJump()`. A caller that works before it gets here takes it when
    /// the learner asks, so that the order of the requests decides and not which one is ready first.
    static func reveal(blockID: String, from editor: EditorPageController, jump: UInt64? = nil,
                       validateTarget: @escaping @MainActor () throws -> Void = {}) async throws {
        let jump = jump ?? editor.beginPinkhaJump()
        try await editor.whileLatestPinkhaJump(jump) {
            try await revealLatest(blockID: blockID, from: editor, jump: jump, validateTarget: validateTarget)
        }
    }

    private static func revealLatest(blockID: String, from editor: EditorPageController, jump: UInt64,
                                     validateTarget: @escaping @MainActor () throws -> Void) async throws {
        let context = try Context(editor: editor, presentation: .uncovered) { [weak editor] in
            try editor?.checkPinkhaJump(jump)
            try validateTarget()
        }
        let deadline = ContinuousClock().now.advanced(by: .seconds(3))
        let path = try nativePath(blockID: blockID, context: context)
        let tableID = try PinkhaNativeTableCellReveal.tableID(
            blockID: blockID, path: path, container: context.document.infoContainer)
        try await expandAncestors(path: path, context: context, deadline: deadline)
        if let tableID {
            _ = try await waitForRow(blockID: tableID, path: path, context: context, deadline: deadline)
            try context.validate(path: path)
            editor.revealBlock(blockId: tableID)
            try context.validate(path: path)
            try await PinkhaNativeTableCellReveal.reveal(blockID: blockID, tableID: tableID,
                path: path, context: context, deadline: deadline)
            try context.validate(path: path)
            return
        }
        _ = try await waitForRow(blockID: blockID, path: path, context: context, deadline: deadline)
        try context.validate(path: path)
        // A long jump lands on rows that still have estimated heights. They resize once they
        // appear and push the target away, so scroll again until it is on screen and stays put.
        try await waitUntilSettled(deadline: deadline) {
            try context.validate(path: path)
            editor.revealBlock(blockId: blockID)
            editor.collectionView.layoutIfNeeded()
            guard let index = nativeRow(blockID: blockID, editor: editor)?.index,
                  let frame = editor.collectionView.layoutAttributesForItem(at: index)?.frame,
                  frame.intersects(visibleRect(editor.collectionView)),
                  editor.collectionView.indexPathsForVisibleItems.contains(index) else { return nil }
            return frame
        }
        try context.validate(path: path)
    }

    /// Returns once `visibleFrame` gives the same frame on two turns in a row; nil means not visible yet.
    static func waitUntilSettled(deadline: ContinuousClock.Instant,
                                 visibleFrame: @MainActor () throws -> CGRect?) async throws {
        var previous: CGRect?
        while true {
            try requireTime(deadline)
            let frame = try visibleFrame()
            if let frame, frame == previous { return }
            previous = frame
            try await Task.sleep(for: .milliseconds(16))
        }
    }

    static func setDisclosure(expanded: Bool, blockID: String,
                              from editor: EditorPageController) async throws {
        let context = try Context(editor: editor)
        let deadline = ContinuousClock().now.advanced(by: .seconds(3))
        let path = try nativePath(blockID: blockID, context: context)
        try await expandAncestors(path: path, context: context, deadline: deadline)
        let row = try await waitForRow(blockID: blockID, path: path, context: context, deadline: deadline)
        try context.validate(path: path)
        guard let block = context.document.infoContainer.get(id: blockID),
              block.content.isToggle, !block.childrenIds.isEmpty else {
            throw PinkhaNativeBlockNavigationError.disclosureUnavailable
        }
        if block.isToggled != expanded {
            try performOriginalDisclosure(row: row.item, blockID: blockID, expanded: expanded)
        }
        try context.validate(path: path)
        guard context.document.infoContainer.get(id: blockID)?.isToggled == expanded else {
            throw PinkhaNativeBlockNavigationError.changedStructure
        }

        // The original renderer decides which children become rows. Observe its
        // actual model publication; a successful action alone is not row readiness.
        while true {
            try context.validate(path: path)
            try requireTime(deadline)
            guard let current = context.document.infoContainer.get(id: blockID), current.isToggled == expanded else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
            // Native descendants or their own disclosures can change while the
            // renderer publishes. Compare against THIS wake's actual subtree.
            let descendants = try PinkhaNativeBlockTraversal(rootID: blockID,
                container: context.document.infoContainer).orderedBlocks.dropFirst()
            let descendantIDs = Set(descendants.map(\.id))
            let expectedIDs = Set(current.flatChildrenTree(container: context.document.infoContainer)
                .map(\.id).filter { !$0.utf8.elementsEqual(blockID.utf8) })
            let visible = Set(context.document.children.map(\.id))
            let rendered = Set(editor.dataSource.snapshot().itemIdentifiers.map(\.blockId))
            let hidden = descendantIDs.subtracting(expectedIDs)
            if expectedIDs.isSubset(of: visible), expectedIDs.isSubset(of: rendered),
               hidden.isDisjoint(with: visible), hidden.isDisjoint(with: rendered) {
                return
            }
            try await Task.sleep(for: .milliseconds(16))
        }
    }

    private static func nativePath(blockID: String, context: Context) throws -> [String] {
        _ = try context.validate()
        let tree = try PinkhaNativeBlockTraversal(rootID: context.document.objectId,
            container: context.document.infoContainer)
        let path = try tree.path(to: blockID).map(\.id)
        try context.validate(path: path)
        return path
    }

    private static func expandAncestors(path: [String], context: Context,
                                        deadline: ContinuousClock.Instant) async throws {
        for id in path.dropLast() {
            try context.validate(path: path)
            try requireTime(deadline)
            guard let block = context.document.infoContainer.get(id: id) else {
                throw PinkhaNativeBlockNavigationError.missingBlock
            }
            guard block.content.isToggle, !block.isToggled else { continue }
            guard !block.childrenIds.isEmpty else { throw PinkhaNativeBlockNavigationError.changedStructure }
            let row = try await waitForRow(blockID: id, path: path, context: context, deadline: deadline)
            try context.validate(path: path)
            if context.document.infoContainer.get(id: id)?.isToggled == false {
                try performOriginalDisclosure(row: row.item, blockID: id, expanded: true)
            }
            guard context.document.infoContainer.get(id: id)?.isToggled == true else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
        }
    }

    private static func performOriginalDisclosure(row: EditorItem, blockID: String, expanded: Bool) throws {
        guard case .block(let model) = row, let text = model as? TextBlockViewModel,
              text.blockId.utf8.elementsEqual(blockID.utf8),
              text.pinkhaSetDisclosureExpanded(expanded) else {
            throw PinkhaNativeBlockNavigationError.disclosureUnavailable
        }
    }

    private static func waitForRow(blockID: String, path: [String], context: Context,
                                   deadline: ContinuousClock.Instant) async throws -> (item: EditorItem, index: IndexPath) {
        while true {
            try context.validate(path: path)
            try requireTime(deadline)
            let editor = try context.validate()
            editor.collectionView.layoutIfNeeded()
            if let row = nativeRow(blockID: blockID, editor: editor),
               let frame = editor.collectionView.layoutAttributesForItem(at: row.index)?.frame,
               frame.width.isFinite, frame.height.isFinite, frame.width > 0, frame.height > 0 {
                try context.validate(path: path)
                return row
            }
            // Cooperatively yield to the original diffable/native publication.
            // Every wake revalidates actual state; elapsed time never means success.
            try await Task.sleep(for: .milliseconds(16))
        }
    }

    private static func nativeRow(blockID: String, editor: EditorPageController)
        -> (item: EditorItem, index: IndexPath)? {
        guard let item = editor.dataSourceItem(for: blockID),
              item.blockId.utf8.elementsEqual(blockID.utf8),
              let index = editor.dataSource.indexPath(for: item) else { return nil }
        return (item, index)
    }

    private static func requireTime(_ deadline: ContinuousClock.Instant) throws {
        try Task.checkCancellation()
        guard ContinuousClock().now < deadline else { throw PinkhaNativeBlockNavigationError.timedOut }
    }

    private static func visibleRect(_ collection: UICollectionView) -> CGRect {
        let inset = collection.adjustedContentInset
        return CGRect(x: collection.contentOffset.x + inset.left, y: collection.contentOffset.y + inset.top,
            width: max(0, collection.bounds.width - inset.left - inset.right),
            height: max(0, collection.bounds.height - inset.top - inset.bottom))
    }
}
