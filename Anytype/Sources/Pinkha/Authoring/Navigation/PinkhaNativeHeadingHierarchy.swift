import Foundation
import PinkhaKit
import Services
import SwiftProtobuf

/// Selected-heading consumer of the original captured move. The original
/// document owns permission, protected blocks, saved evidence, tracking and Undo.
@MainActor
enum PinkhaNativeHeadingHierarchy {
    typealias Intent = PinkhaHeadingHierarchyIntent

    struct Snapshot {
        let value: Intent.Snapshot
        let path: [BlockInformation]
        let subtree: [BlockInformation]
        let target: BlockInformation

        var blockID: String { value.subtree[0].id }
        var operation: Intent.Operation { value.operation }
        var nestedBlockCount: Int { subtree.count - 1 }
        var targetTitle: String {
            if case .text(let text) = target.content { return text.text }
            return ""
        }

        func matchesNative(_ current: Self) -> Bool {
            path == current.path && subtree == current.subtree && target == current.target
        }
    }

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, notConfirmed

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaAuthoringStrings.text("הכותרת, ההורה או הבלוקים המקוננים השתנו. בדוק את המסמך ונסה שוב.",
                    "The heading, its parent or nested blocks changed. Review the document and try again.")
            case .notEditable:
                PinkhaAuthoringStrings.text("לא ניתן לשנות את ההורה של הכותרת במסמך זה כעת.",
                    "The heading's parent cannot currently be changed in this document.")
            case .unavailable:
                PinkhaAuthoringStrings.text("אין כעת שינוי הורה זמין לכותרת זו בעורך.",
                    "No parent change is currently available for this heading in the editor.")
            case .notConfirmed:
                PinkhaAuthoringStrings.text("העורך לא אישר את שינוי ההורה. בדוק את המסמך לפני ניסיון נוסף.",
                    "The editor did not confirm the parent change. Review the document before trying again.")
            }
        }
    }

    /// Explicit preparation only. Traversal and full native serialization happen
    /// once for this selected heading, never for every row/body/context menu.
    static func snapshots(spaceID: String, objectID: String, generation: UUID, blockID: String,
                          traversal: PinkhaNativeBlockTraversal) throws -> [Snapshot] {
        guard traversal.rootID.utf8.elementsEqual(objectID.utf8) else { throw Failure.changed }
        let path = try traversal.path(to: blockID)
        guard path.count >= 2, let heading = path.last,
              case .text(let selectedText) = heading.content,
              let level = PinkhaNativeHeadingStyle.headingLevel(selectedText.contentType),
              let start = traversal.orderedBlocks.firstIndex(where: { $0.id.utf8.elementsEqual(blockID.utf8) }) else {
            throw Failure.changed
        }

        var pending = [blockID]
        var subtree: [BlockInformation] = []
        var cursor = start
        while let next = pending.popLast() {
            guard traversal.orderedBlocks.indices.contains(cursor) else { throw Failure.changed }
            let block = traversal.orderedBlocks[cursor]
            guard block.id.utf8.elementsEqual(next.utf8) else { throw Failure.changed }
            subtree.append(block)
            pending.append(contentsOf: block.childrenIds.reversed())
            cursor += 1
        }
        let pathValues = try path.map { try witness($0) }
        let subtreeValues = try subtree.map { try witness($0) }
        let parent = path[path.count - 2]
        guard let selectedIndex = parent.childrenIds.firstIndex(where: { $0.utf8.elementsEqual(blockID.utf8) }) else {
            throw Failure.changed
        }

        return Intent.Operation.allCases.compactMap { operation in
            let target: BlockInformation
            switch operation {
            case .nestUnderPreviousHeading:
                guard selectedIndex > 0,
                      let previous = try? traversal.path(to: parent.childrenIds[selectedIndex - 1]).last else { return nil }
                target = previous
            case .moveOutAfterParent:
                guard path.count >= 3 else { return nil }
                target = parent
            }
            guard case .text(let targetText) = target.content,
                  let targetLevel = PinkhaNativeHeadingStyle.headingLevel(targetText.contentType),
                  let targetValue = try? witness(target) else { return nil }
            let value = Intent.Snapshot(spaceID: spaceID, objectID: objectID, generation: generation,
                headingLevel: level, operation: operation, path: pathValues,
                subtree: subtreeValues, target: targetValue, targetHeadingLevel: targetLevel)
            guard (try? Intent.Request(expected: value)) != nil else { return nil }
            return Snapshot(value: value, path: path, subtree: subtree, target: target)
        }
    }

    static func prepare(_ snapshot: Snapshot, in context: PinkhaNativeBlockNavigation.Context) throws -> Request {
        let editor = try context.validate()
        let document = context.document
        guard snapshot.value.spaceID.utf8.elementsEqual(document.spaceId.utf8),
              snapshot.value.objectID.utf8.elementsEqual(document.objectId.utf8) else { throw Failure.changed }
        try context.validate(path: snapshot.path.map(\.id))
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
            // Every pre-capture refusal retires this same retained request.
            defer { if intent.phase == .pending { intent.retire() } }
            guard snapshot.value.generation == generation else { throw Failure.changed }
            let editor = try context.validate()
            let document = context.document
            let currentRoute = try originalRoute(editor: editor, document: document)
            guard ObjectIdentifier(currentRoute) == ObjectIdentifier(route) else { throw Failure.changed }

            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            guard let current = try PinkhaNativeHeadingHierarchy.snapshots(spaceID: document.spaceId,
                objectID: document.objectId, generation: generation, blockID: snapshot.blockID, traversal: traversal)
                .first(where: { $0.operation == snapshot.operation }),
                  snapshot.matchesNative(current) else { throw Failure.changed }
            try context.validate(path: current.path.map(\.id))
            let proposed = intent.proposedCommand
            guard route.permitsRichCommand(nativeCommand(proposed, contextID: document.objectId),
                blockIDs: [proposed.blockID]) else { throw Failure.unavailable }
            let command: Intent.Command
            do { command = try intent.consume(current: current.value) }
            catch { throw Failure.changed }

            // The original route validates protected parent/subtree and actual
            // placement. Capture is synchronous, before creating the Task.
            let submission = try route.captureRichCommand(nativeCommand(command, contextID: document.objectId),
                blockIDs: [command.blockID], visibleInput: nil)
            let task = Task<Void, any Error> { @MainActor in
                do {
                    let accepted = try await submission.perform()
                    if !accepted { onFailure(Failure.notConfirmed) }
                    // Only original native publication changes the visible tree.
                } catch {
                    onFailure(error)
                    throw error
                }
            }
            route.trackRichCommandTask(task)
        }
    }

    /// The actual original command type and placements, with no alternate writer.
    static func nativeCommand(_ command: Intent.Command, contextID: String) -> EditorCapturedRichCommand {
        .move(targetContextID: contextID, targetID: command.targetID,
            position: command.placement == .lastChild ? .inner : .bottom)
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
