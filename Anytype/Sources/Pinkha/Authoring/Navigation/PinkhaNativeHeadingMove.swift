import Foundation
import PinkhaKit
import Services
import SwiftProtobuf

/// Original captured single-block/subtree move consumer. Native admission,
/// retained input, saved evidence, task tracking and Undo remain original.
@MainActor
enum PinkhaNativeHeadingMove {
    typealias Intent = PinkhaHeadingMoveIntent

    struct Snapshot {
        let value: Intent.Snapshot
        // Retain the actual original values as well as their temporary wire
        // witnesses; converter omissions must not hide a native value change.
        let path: [BlockInformation]
        let subtree: [BlockInformation]
        let neighbor: BlockInformation

        var blockID: String { value.subtree[0].id }
        var direction: Intent.Direction { value.direction }
        var nestedBlockCount: Int { subtree.count - 1 }

        func matchesNative(_ current: Self) -> Bool {
            path == current.path && subtree == current.subtree && neighbor == current.neighbor
        }
    }

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, notConfirmed

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaAuthoringStrings.text("הכותרת, הבלוקים המקוננים או מיקומם השתנו. בדוק את המסמך ונסה שוב.",
                    "The heading, its nested blocks or their position changed. Review the document and try again.")
            case .notEditable:
                PinkhaAuthoringStrings.text("לא ניתן להעביר כותרות במסמך זה כעת.",
                    "Headings in this document cannot currently be moved.")
            case .unavailable:
                PinkhaAuthoringStrings.text("העברת הכותרת והבלוקים המקוננים שלה אינה זמינה כעת בעורך.",
                    "Moving this heading and its nested blocks is not currently available in the editor.")
            case .notConfirmed:
                PinkhaAuthoringStrings.text("העורך לא אישר את ההעברה. בדוק את המסמך לפני ניסיון נוסף.",
                    "The editor did not confirm the move. Review the document before trying again.")
            }
        }
    }

    /// Selected-only projection from the existing immutable native traversal.
    /// No capture, Task, mutation, provider or following-sibling section model.
    static func snapshots(spaceID: String, objectID: String, generation: UUID, blockID: String,
                          traversal: PinkhaNativeBlockTraversal) throws -> [Snapshot] {
        guard traversal.rootID.utf8.elementsEqual(objectID.utf8) else { throw Failure.changed }
        let path = try traversal.path(to: blockID)
        guard path.count >= 2, let heading = path.last,
              case .text(let text) = heading.content,
              let level = PinkhaNativeHeadingStyle.headingLevel(text.contentType),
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
        guard let selected = parent.childrenIds.firstIndex(where: { $0.utf8.elementsEqual(blockID.utf8) }) else {
            throw Failure.changed
        }

        return Intent.Direction.allCases.compactMap { direction in
            let index = direction == .up ? selected - 1 : selected + 1
            guard parent.childrenIds.indices.contains(index),
                  let neighbor = try? traversal.path(to: parent.childrenIds[index]).last,
                  let neighborValue = try? witness(neighbor) else { return nil }
            let value = Intent.Snapshot(spaceID: spaceID, objectID: objectID, generation: generation,
                headingLevel: level, direction: direction, path: pathValues,
                subtree: subtreeValues, neighbor: neighborValue)
            guard (try? Intent(expected: value)) != nil else { return nil }
            return Snapshot(value: value, path: path, subtree: subtree, neighbor: neighbor)
        }
    }

    /// Availability is a hint. perform rereads all actual native values and
    /// repeats the original current owner/permission/capture admission.
    static func available(_ values: [Snapshot], in context: PinkhaNativeBlockNavigation.Context) throws -> [Snapshot] {
        let editor = try context.validate()
        let route = try originalRoute(editor: editor, document: context.document)
        return values.filter { snapshot in
            guard let command = try? Intent(expected: snapshot.value).command(current: snapshot.value) else { return false }
            return route.permitsRichCommand(nativeCommand(command, contextID: context.document.objectId),
                blockIDs: [command.blockID])
        }
    }

    static func perform(expected: Snapshot, generation: UUID,
                        in context: PinkhaNativeBlockNavigation.Context,
                        onFailure: @escaping @MainActor (Error) -> Void) throws {
        let editor = try context.validate()
        let document = context.document
        let route = try originalRoute(editor: editor, document: document)
        guard expected.value.generation == generation else { throw Failure.changed }
        let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId, container: document.infoContainer)
        guard let current = try snapshots(spaceID: document.spaceId, objectID: document.objectId,
            generation: generation, blockID: expected.blockID, traversal: traversal)
            .first(where: { $0.direction == expected.direction }),
              expected.matchesNative(current) else { throw Failure.changed }
        let command: Intent.Command
        do { command = try Intent(expected: expected.value).command(current: current.value) }
        catch { throw Failure.changed }

        try context.validate(path: current.path.map(\.id))
        let currentRoute = try originalRoute(editor: editor, document: document)
        let native = nativeCommand(command, contextID: document.objectId)
        guard ObjectIdentifier(currentRoute) == ObjectIdentifier(route),
              route.permitsRichCommand(native, blockIDs: [command.blockID]) else { throw Failure.unavailable }

        // Capture is synchronous, before Task creation. The original submission
        // owns all post-capture fencing, uncertainty and saved acknowledgement.
        let submission = try route.captureRichCommand(native, blockIDs: [command.blockID], visibleInput: nil)
        let task = Task<Void, any Error> { @MainActor in
            do {
                let accepted = try await submission.perform()
                if !accepted { onFailure(Failure.notConfirmed) }
                // The original native publication is the only visible order.
            } catch {
                onFailure(error)
                throw error
            }
        }
        route.trackRichCommandTask(task)
    }

    private static func nativeCommand(_ command: Intent.Command, contextID: String) -> EditorCapturedRichCommand {
        .move(targetContextID: contextID, targetID: command.targetID,
            position: command.placement == .before ? .top : .bottom)
    }

    private static func witness(_ block: BlockInformation) throws -> Intent.Node {
        // The original converter asserts on these unsupported cases. Refuse
        // before invoking it; never convert opaque content to a replacement.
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
