import Foundation
import PinkhaKit
import Services
import SwiftProtobuf

/// Selected-heading consumer of the original captured insertion. Native IDs,
/// durable evidence, task tracking and Undo remain with that original route.
@MainActor
enum PinkhaNativeHeadingParagraphInsertion {
    typealias Intent = PinkhaHeadingParagraphInsertion

    struct Snapshot {
        let value: Intent.Snapshot
        let path: [BlockInformation]
        var blockID: String { value.path[value.path.count - 1].id }
        func matchesNative(_ current: Self) -> Bool { path == current.path }
    }

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, notConfirmed
        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaAuthoringStrings.text("הכותרת או מיקומה השתנו. בדוק את המסמך ונסה שוב.",
                    "The heading or its position changed. Review the document and try again.")
            case .notEditable:
                PinkhaAuthoringStrings.text("לא ניתן להוסיף פסקה למסמך זה כעת.",
                    "A paragraph cannot currently be added to this document.")
            case .unavailable:
                PinkhaAuthoringStrings.text("הוספת פסקה אחרי כותרת אינה זמינה כעת בעורך.",
                    "Adding a paragraph after a heading is not currently available in the editor.")
            case .notConfirmed:
                PinkhaAuthoringStrings.text("העורך לא אישר את ההוספה. בדוק את המסמך לפני ניסיון נוסף.",
                    "The editor did not confirm the insertion. Review the document before trying again.")
            }
        }
    }

    /// Called only after the explicit prepare action, never from a row body.
    static func snapshot(spaceID: String, objectID: String, generation: UUID,
                         path: [BlockInformation]) throws -> Snapshot {
        guard path.count >= 2, let heading = path.last,
              case .text(let text) = heading.content,
              let level = PinkhaNativeHeadingStyle.headingLevel(text.contentType) else {
            throw Failure.changed
        }
        let value = Intent.Snapshot(spaceID: spaceID, objectID: objectID,
            generation: generation, headingLevel: level, path: try path.map { try witness($0) })
        _ = try Intent.Request(expected: value)
        return Snapshot(value: value, path: path)
    }

    static func prepare(_ snapshot: Snapshot, in context: PinkhaNativeBlockNavigation.Context) throws -> Request {
        let editor = try context.validate()
        guard snapshot.value.spaceID.utf8.elementsEqual(context.document.spaceId.utf8),
              snapshot.value.objectID.utf8.elementsEqual(context.document.objectId.utf8) else {
            throw Failure.changed
        }
        try context.validate(path: snapshot.path.map(\.id))
        let route = try originalRoute(editor: editor, document: context.document)
        guard route.permitsRichCommand(.insertParagraph, blockIDs: [snapshot.blockID]) else {
            throw Failure.unavailable
        }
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
            self.intent = try Intent.Request(expected: snapshot.value)
        }

        func retire() { intent.retire() }

        func perform(generation: UUID, onFailure: @escaping @MainActor (Error) -> Void) throws {
            guard intent.phase == .pending, snapshot.value.generation == generation else {
                throw Failure.changed
            }
            let editor = try context.validate()
            let document = context.document
            let currentRoute = try originalRoute(editor: editor, document: document)
            guard ObjectIdentifier(currentRoute) == ObjectIdentifier(route) else { throw Failure.changed }
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            let current = try PinkhaNativeHeadingParagraphInsertion.snapshot(spaceID: document.spaceId,
                objectID: document.objectId, generation: generation, path: traversal.path(to: snapshot.blockID))
            guard snapshot.matchesNative(current) else { throw Failure.changed }
            try context.validate(path: current.path.map(\.id))
            guard route.permitsRichCommand(.insertParagraph, blockIDs: [snapshot.blockID]) else {
                throw Failure.unavailable
            }
            let blockID: String
            do { blockID = try intent.consume(current: current.value) }
            catch { throw Failure.changed }

            // No await precedes this original capture. Refusal stays refusal;
            // there is no createEmptyBlock/addBlock or uncaptured fallback.
            let submission = try route.captureRichCommand(.insertParagraph,
                blockIDs: [blockID], visibleInput: nil)
            let task = Task<Void, any Error> { @MainActor in
                do {
                    let accepted = try await submission.perform()
                    if !accepted { onFailure(Failure.notConfirmed) }
                    // No optimistic row, generated ID or caret is fabricated.
                } catch {
                    onFailure(error)
                    throw error
                }
            }
            route.trackRichCommandTask(task)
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
