import Foundation
import PinkhaKit
import Services
import SwiftProtobuf

/// A consumer of the original captured style command. Original native capture,
/// owner admission, task tracking, saved evidence and Undo remain unchanged.
@MainActor
enum PinkhaNativeHeadingStyle {
    typealias Snapshot = PinkhaHeadingStyleIntent.Snapshot

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, notConfirmed

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaHeartAuthoringStrings.text("The heading or its structure changed. Review its current state and try again.")
            case .notEditable:
                PinkhaHeartAuthoringStrings.text("Headings in this document cannot currently be changed.")
            case .unavailable:
                PinkhaHeartAuthoringStrings.text("Changing this heading level is not currently available in the editor.")
            case .notConfirmed:
                PinkhaHeartAuthoringStrings.text("The editor did not confirm the heading change. Review the document before trying again.")
            }
        }
    }

    /// Projection only: no capture, provider work or mutation.
    static func snapshot(spaceID: String, objectID: String, path: [BlockInformation]) throws -> Snapshot {
        guard let block = path.last, case .text(let text) = block.content,
              let level = headingLevel(text.contentType) else { throw Failure.changed }
        let result = Snapshot(spaceID: spaceID, objectID: objectID, blockID: block.id,
            path: path.map(\.id), text: text.text, marks: try text.marks.serializedData(),
            children: block.childrenIds, level: level)
        _ = try PinkhaHeadingStyleIntent(expected: result, level: level)
        return result
    }

    /// Availability is only a presentation hint. perform rereads the actual
    /// hierarchy/source and repeats original permission/admission checks.
    static func availableLevels(for expected: Snapshot,
                                in context: PinkhaNativeBlockNavigation.Context) throws -> [Int] {
        let editor = try context.validate()
        if try PinkhaNativeHeadingChapter.ordinaryHandler(editor: editor, document: context.document) != nil {
            return Array(1...4)
        }
        let route = try originalRoute(editor: editor, document: context.document)
        return try (1...4).filter {
            route.permitsRichCommand(.style(try style(for: $0)), blockIDs: [expected.blockID])
        }
    }

    static func perform(expected: Snapshot, level: Int,
                        in context: PinkhaNativeBlockNavigation.Context,
                        onFailure: @escaping @MainActor (Error) -> Void) throws {
        let editor = try context.validate()
        let document = context.document
        let ordinary = try PinkhaNativeHeadingChapter.ordinaryHandler(editor: editor, document: document)
        let route = ordinary == nil ? try originalRoute(editor: editor, document: document) : nil
        let path = try PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer).path(to: expected.blockID)
        let current = try snapshot(spaceID: document.spaceId, objectID: document.objectId, path: path)
        let decision: PinkhaHeadingStyleIntent.Decision
        do {
            decision = try PinkhaHeadingStyleIntent(expected: expected, level: level).decision(current: current)
        } catch { throw Failure.changed }

        try context.validate(path: path.map(\.id))
        if let ordinary {
            // An ordinary document has no owner to capture for; this is the style menu's own call.
            guard case .submit(let desiredLevel) = decision else { return }
            let style = try style(for: desiredLevel)
            Task { @MainActor in
                do { try await ordinary.turnInto(style, blockId: expected.blockID, route: nil) }
                catch { onFailure(error) }
            }
            return
        }
        guard let route else { throw Failure.unavailable }
        let currentRoute = try originalRoute(editor: editor, document: document)
        guard ObjectIdentifier(currentRoute) == ObjectIdentifier(route),
              (1...4).contains(level),
              route.permitsRichCommand(.style(try style(for: level)), blockIDs: [expected.blockID]) else {
            throw Failure.unavailable
        }
        guard case .submit(let desiredLevel) = decision else { return }

        // Synchronous original capture precedes Task creation. No async UI
        // precondition is inserted after capture: the original submission owns
        // its retained input, owner fencing, refusal and reconciliation.
        let submission = try route.captureRichCommand(.style(try style(for: desiredLevel)),
            blockIDs: [expected.blockID], visibleInput: nil)
        let task = Task<Void, any Error> { @MainActor in
            do {
                let accepted = try await submission.perform()
                if !accepted { onFailure(Failure.notConfirmed) }
                // No optimistic row update or invented saved acknowledgement.
                // The original document publication supplies the visible level.
            } catch {
                onFailure(error)
                throw error
            }
        }
        route.trackRichCommandTask(task)
    }

    static func headingLevel(_ style: BlockText.Style) -> Int? {
        switch style {
        case .header: 1
        case .header2: 2
        case .header3: 3
        case .header4: 4
        // Toggle headings keep their own original structural semantics.
        default: nil
        }
    }

    static func style(for level: Int) throws -> BlockText.Style {
        switch level {
        case 1: .header
        case 2: .header2
        case 3: .header3
        case 4: .header4
        default: throw Failure.unavailable
        }
    }

    private static func originalRoute(editor: EditorPageController,
                                      document: any BaseDocumentProtocol) throws
        -> any EditorCapturedRichCommandHandling {
        guard let model = editor.viewModel, model.document === document,
              document.mode.isHandling, document.isOpened, document.details?.isDeleted != true,
              !document.isLocked, document.permissions.canEditBlocks else {
            throw Failure.notEditable
        }
        guard let route = model.actionHandler as? any EditorCapturedRichCommandHandling,
              route.usesCapturedRichCommands else { throw Failure.unavailable }
        return route
    }
}
