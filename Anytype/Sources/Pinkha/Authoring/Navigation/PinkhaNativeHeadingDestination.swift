import Foundation
import PinkhaKit
import Services
import SwiftProtobuf

/// Explicit Sidebar destination selection over the original native hierarchy.
/// Capture, permissions, protected blocks, saved acknowledgement and Undo stay
/// with the original document and its captured rich-command route.
@MainActor
enum PinkhaNativeHeadingDestination {
    typealias Intent = PinkhaHeadingDestinationIntent

    struct Choice: Identifiable {
        let id: String
        let title: String
        let headingLevel: Int
    }

    /// One selected-heading read. The destination list stores lightweight native
    /// headings, not a complete ancestor path or serialized subtree per row.
    @MainActor
    struct Catalog {
        let blockID: String
        let title: String
        let headingLevel: Int
        let nestedBlockCount: Int
        let generation: UUID
        let choices: [Choice]
        fileprivate let spaceID: String
        fileprivate let objectID: String
        fileprivate let traversal: PinkhaNativeBlockTraversal
        fileprivate let path: [BlockInformation]
        fileprivate let subtree: [BlockInformation]
        fileprivate let pathValues: [Intent.Node]
        fileprivate let subtreeValues: [Intent.Node]

        /// Only an explicit target selection materializes this target's path.
        func snapshots(targetID: String) throws -> [Snapshot] {
            guard let choice = choices.first(where: { $0.id.utf8.elementsEqual(targetID.utf8) }) else {
                throw Failure.changed
            }
            let targetPath = try traversal.path(to: targetID)
            guard let target = targetPath.last, case .text(let targetText) = target.content,
                  PinkhaNativeHeadingStyle.headingLevel(targetText.contentType) == choice.headingLevel else {
                throw Failure.changed
            }
            let targetValues = try targetPath.map { try PinkhaNativeHeadingDestination.witness($0) }
            return Intent.Placement.allCases.compactMap { placement in
                let value = Intent.Snapshot(spaceID: spaceID, objectID: objectID, generation: generation,
                    headingLevel: headingLevel, targetHeadingLevel: choice.headingLevel,
                    placement: placement, path: pathValues, subtree: subtreeValues, targetPath: targetValues)
                // A valid native destination can still already satisfy a placement.
                guard (try? Intent.Request(expected: value)) != nil else { return nil }
                return Snapshot(value: value, path: path, subtree: subtree, targetPath: targetPath)
            }
        }
    }

    struct Snapshot {
        let value: Intent.Snapshot
        let path: [BlockInformation]
        let subtree: [BlockInformation]
        let targetPath: [BlockInformation]

        var blockID: String { value.subtree[0].id }
        var targetID: String { value.targetPath[value.targetPath.count - 1].id }
        var placement: Intent.Placement { value.placement }

        func matchesNative(_ current: Self) -> Bool {
            path == current.path && subtree == current.subtree && targetPath == current.targetPath
        }
    }

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, notConfirmed

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaAuthoringStrings.text("הכותרת, היעד או מבנה המסמך השתנו. בחר יעד מחדש.",
                    "The heading, destination or document structure changed. Choose the destination again.")
            case .notEditable:
                PinkhaAuthoringStrings.text("לא ניתן להעביר כותרות במסמך זה כעת.",
                    "Headings cannot currently be moved in this document.")
            case .unavailable:
                PinkhaAuthoringStrings.text("אין העברה זמינה לכותרת היעד שנבחרה.",
                    "No move is available for the chosen destination heading.")
            case .notConfirmed:
                PinkhaAuthoringStrings.text("העורך לא אישר את ההעברה. בדוק את המסמך לפני ניסיון נוסף.",
                    "The editor did not confirm the move. Review the document before trying again.")
            }
        }
    }

    /// Called after an explicit action, never for each Sidebar row or menu.
    static func catalog(spaceID: String, objectID: String, generation: UUID, blockID: String,
                        traversal: PinkhaNativeBlockTraversal) throws -> Catalog {
        guard traversal.rootID.utf8.elementsEqual(objectID.utf8) else { throw Failure.changed }
        let path = try traversal.path(to: blockID)
        guard path.count >= 2, let heading = path.last, case .text(let selectedText) = heading.content,
              let level = PinkhaNativeHeadingStyle.headingLevel(selectedText.contentType),
              let start = traversal.orderedBlocks.firstIndex(where: { $0.id.utf8.elementsEqual(blockID.utf8) }) else {
            throw Failure.changed
        }
        var pending = [blockID]
        var subtree: [BlockInformation] = []
        var cursor = start
        while let next = pending.popLast() {
            try Task.checkCancellation()
            guard traversal.orderedBlocks.indices.contains(cursor) else { throw Failure.changed }
            let block = traversal.orderedBlocks[cursor]
            guard block.id.utf8.elementsEqual(next.utf8) else { throw Failure.changed }
            subtree.append(block)
            pending.append(contentsOf: block.childrenIds.reversed())
            cursor += 1
        }
        let excluded = Set(subtree.map(\.id))
        let choices = traversal.orderedBlocks.compactMap { block -> Choice? in
            guard !block.id.utf8.elementsEqual(objectID.utf8), !excluded.contains(block.id),
                  case .text(let text) = block.content,
                  let targetLevel = PinkhaNativeHeadingStyle.headingLevel(text.contentType) else { return nil }
            return Choice(id: block.id, title: text.text, headingLevel: targetLevel)
        }
        return Catalog(blockID: heading.id, title: selectedText.text, headingLevel: level,
            nestedBlockCount: subtree.count - 1, generation: generation, choices: choices,
            spaceID: spaceID, objectID: objectID, traversal: traversal, path: path, subtree: subtree,
            pathValues: try path.map { try witness($0) }, subtreeValues: try subtree.map { try witness($0) })
    }

    static func prepare(_ snapshot: Snapshot, in context: PinkhaNativeBlockNavigation.Context) throws -> Request {
        let editor = try context.validate()
        let document = context.document
        guard snapshot.value.spaceID.utf8.elementsEqual(document.spaceId.utf8),
              snapshot.value.objectID.utf8.elementsEqual(document.objectId.utf8) else { throw Failure.changed }
        try context.validate(path: snapshot.path.map(\.id))
        try context.validate(path: snapshot.targetPath.map(\.id))
        let route = try originalRoute(editor: editor, document: document)
        let command = try Intent.Request(expected: snapshot.value).proposedCommand
        guard route.permitsRichCommand(nativeCommand(command, contextID: document.objectId),
            blockIDs: [command.blockID]) else { throw Failure.unavailable }
        return try Request(snapshot: snapshot, context: context, route: route)
    }

    @MainActor
    final class Request {
        let snapshot: Snapshot
        private let context: PinkhaNativeBlockNavigation.Context
        private let route: any EditorCapturedRichCommandHandling
        private var intent: Intent.Request
        var id: UUID { intent.id }

        fileprivate init(snapshot: Snapshot, context: PinkhaNativeBlockNavigation.Context,
                         route: any EditorCapturedRichCommandHandling) throws {
            self.snapshot = snapshot
            self.context = context
            self.route = route
            intent = try Intent.Request(expected: snapshot.value)
        }

        func retire() { intent.retire() }

        func perform(generation: UUID, onFailure: @escaping @MainActor (Error) -> Void) throws {
            guard intent.phase == .pending else { throw Failure.changed }
            defer { if intent.phase == .pending { intent.retire() } }
            guard snapshot.value.generation == generation else { throw Failure.changed }
            let editor = try context.validate()
            let document = context.document
            let currentRoute = try originalRoute(editor: editor, document: document)
            guard ObjectIdentifier(currentRoute) == ObjectIdentifier(route) else { throw Failure.changed }

            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            let currentCatalog = try PinkhaNativeHeadingDestination.catalog(spaceID: document.spaceId,
                objectID: document.objectId, generation: generation, blockID: snapshot.blockID, traversal: traversal)
            guard let current = try currentCatalog.snapshots(targetID: snapshot.targetID)
                .first(where: { $0.placement == snapshot.placement }),
                  snapshot.matchesNative(current) else { throw Failure.changed }
            try context.validate(path: current.path.map(\.id))
            try context.validate(path: current.targetPath.map(\.id))
            let proposed = intent.proposedCommand
            guard route.permitsRichCommand(nativeCommand(proposed, contextID: document.objectId),
                blockIDs: [proposed.blockID]) else { throw Failure.unavailable }
            let command: Intent.Command
            do { command = try intent.consume(current: current.value) }
            catch { throw Failure.changed }

            // No suspension between current authority, one-use consumption and
            // the original synchronous capture. The original route owns ACK.
            let submission = try route.captureRichCommand(nativeCommand(command, contextID: document.objectId),
                blockIDs: [command.blockID], visibleInput: nil)
            let task = Task<Void, any Error> { @MainActor in
                do {
                    let accepted = try await submission.perform()
                    if !accepted { onFailure(Failure.notConfirmed) }
                } catch {
                    onFailure(error)
                    throw error
                }
            }
            route.trackRichCommandTask(task)
        }
    }

    static func nativeCommand(_ command: Intent.Command, contextID: String) -> EditorCapturedRichCommand {
        switch command.placement {
        case .before: .move(targetContextID: contextID, targetID: command.targetID, position: .top)
        case .after: .move(targetContextID: contextID, targetID: command.targetID, position: .bottom)
        case .lastChild: .move(targetContextID: contextID, targetID: command.targetID, position: .inner)
        }
    }

    private static func witness(_ block: BlockInformation) throws -> Intent.Node {
        switch block.content {
        case .featuredRelations, .unsupported, .widget, .chat, .embed: throw Failure.unavailable
        default: break
        }
        guard let native = BlockInformationConverter.convert(information: block) else { throw Failure.unavailable }
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        return Intent.Node(id: block.id, children: block.childrenIds,
            nativeValue: try native.serializedData(options: options),
            background: block.backgroundColor?.rawValue,
            configurationParentID: block.configurationData.parentId,
            configurationBackground: block.configurationData.backgroundColor?.rawValue)
    }

    private static func originalRoute(editor: EditorPageController,
                                      document: any BaseDocumentProtocol) throws -> any EditorCapturedRichCommandHandling {
        guard let model = editor.viewModel, model.document === document,
              document.mode.isHandling, document.isOpened, document.details?.isDeleted != true,
              !document.isLocked, document.permissions.canEditBlocks else { throw Failure.notEditable }
        guard let route = model.actionHandler as? any EditorCapturedRichCommandHandling,
              route.usesCapturedRichCommands else { throw Failure.unavailable }
        return route
    }
}
