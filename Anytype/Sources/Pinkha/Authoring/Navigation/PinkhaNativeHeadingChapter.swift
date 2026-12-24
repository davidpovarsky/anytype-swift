import Foundation
import PinkhaKit
import Services

/// Moves a heading together with its text in an ordinary document. Anytype stores the text
/// after a heading as the heading's siblings, so the native move of one heading leaves its
/// text behind. A chapter here is the heading and what follows it, up to the next heading of
/// the same or a higher level. Everything moves in one native call, so it is one Undo.
@MainActor
enum PinkhaNativeHeadingChapter {
    enum Placement: Hashable, Sendable {
        case up, down
        case before(String), after(String)
    }

    struct Choice: Equatable, Identifiable, Sendable {
        let id: String
        let title: String
        let level: Int
    }

    /// The exact native move. It is computed again from the current document before it runs.
    struct Move: Equatable, Sendable {
        let headingTitle: String
        let neighborTitle: String
        /// A lower chapter placed after a higher one becomes the last part of it.
        let endsInsideNeighbor: Bool
        /// The whole chapter that the learner chose, for the panel's text.
        let chapterCount: Int
        let blockIDs: [String]
        let targetID: String
        let position: BlockPosition
    }

    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable, nowhere

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaHeartAuthoringStrings.text("The heading or its position changed. Review the document and try again.")
            case .notEditable:
                PinkhaHeartAuthoringStrings.text("Headings in this document cannot currently be moved.")
            case .unavailable:
                PinkhaHeartAuthoringStrings.text("Moving this heading and its nested blocks is not currently available in the editor.")
            case .nowhere:
                PinkhaHeartAuthoringStrings.text("There is no other chapter at this level to move past.")
            }
        }
    }

    /// The original handler of an ordinary document, or nil where a write owner orders every
    /// edit. Those documents keep their captured single-block commands.
    static func ordinaryHandler(editor: EditorPageController,
                                document: any BaseDocumentProtocol) throws -> (any EditorOrdinaryBlockMoving)? {
        guard let model = editor.viewModel, model.document === document,
              document.mode.isHandling, document.isOpened, document.details?.isDeleted != true,
              !document.isLocked, document.permissions.canEditBlocks else { throw Failure.notEditable }
        guard let handler = model.actionHandler as? any EditorOrdinaryBlockMoving,
              !handler.usesCapturedRichCommands else { return nil }
        return handler
    }

    /// Only headings of the same or a higher level: next to a lower one, the moved chapter
    /// would cut another chapter in two and take over its remaining text.
    static func choices(for blockID: String, in traversal: PinkhaNativeBlockTraversal) throws -> [Choice] {
        let source = try Section(headingID: blockID, in: traversal)
        let moved = try source.nativeIDs(in: traversal)
        return try traversal.orderedBlocks.compactMap { block in
            guard !moved.contains(block.id), case .text(let text) = block.content,
                  let level = PinkhaNativeHeadingStyle.headingLevel(text.contentType), level <= source.level,
                  try !isInsideTable(block.id, in: traversal) else { return nil }
            guard try [Placement.before(block.id), .after(block.id)].contains(where: {
                try move($0, of: blockID, in: traversal) != nil
            }) else { return nil }
            return Choice(id: block.id, title: text.text, level: level)
        }
    }

    /// Nil when there is no such place, or the chapter is already there.
    static func move(_ placement: Placement, of blockID: String,
                     in traversal: PinkhaNativeBlockTraversal) throws -> Move? {
        let source = try Section(headingID: blockID, in: traversal)
        switch placement {
        case .up:
            guard let index = source.siblings[..<source.range.lowerBound].lastIndex(where: {
                boundaryLevel($0).map { $0 <= source.level } ?? false
            }), boundaryLevel(source.siblings[index]) == source.level else { return nil }
            return result(source, moving: source, neighbor: source.siblings[index],
                          target: source.siblings[index].id, position: .top)
        case .down:
            // The next chapter is lifted above this one. The result is the same, the target is
            // always a heading, and note bodies kept at the end of the page stay there.
            guard let index = source.siblings[(source.range.lowerBound + 1)...].firstIndex(where: {
                boundaryLevel($0).map { $0 <= source.level } ?? false
            }), boundaryLevel(source.siblings[index]) == source.level else { return nil }
            let next = Section(index: index, level: source.level, siblings: source.siblings)
            return result(source, moving: next, neighbor: source.siblings[index],
                          target: blockID, position: .top)
        case .before(let targetID):
            let target = try destination(targetID, for: source, in: traversal)
            let index = target.range.lowerBound
            // The preceding block belonging to the chapter means it is already there.
            guard index == 0 || target.siblings[index - 1].id != source.blocks.last?.id else { return nil }
            return result(source, moving: source, neighbor: target.heading, target: targetID, position: .top)
        case .after(let targetID):
            let target = try destination(targetID, for: source, in: traversal)
            let moved = Set(source.blocks.map(\.id))
            let remaining = target.siblings.filter { !moved.contains($0.id) }
            guard let start = remaining.firstIndex(where: { $0.id == targetID }) else { throw Failure.changed }
            let rest = Section(index: start, level: target.level, siblings: remaining)
            guard let last = rest.blocks.last else { throw Failure.changed }
            if let index = target.siblings.firstIndex(where: { $0.id == last.id }),
               target.siblings.indices.contains(index + 1),
               target.siblings[index + 1].id == blockID { return nil }
            if remaining.indices.contains(rest.range.upperBound) {
                return result(source, moving: source, neighbor: target.heading,
                              target: remaining[rest.range.upperBound].id, position: .top)
            }
            return result(source, moving: source, neighbor: target.heading, target: last.id, position: .bottom)
        }
    }

    /// The caller keeps the move that was on screen; any change to the chapter's extent or
    /// neighbor since then refuses instead of moving something the learner did not see.
    static func perform(_ expected: Move, placement: Placement, blockID: String,
                        in context: PinkhaNativeBlockNavigation.Context,
                        onFailure: @escaping @MainActor (Error) -> Void) throws {
        let editor = try context.validate()
        let document = context.document
        guard let handler = try ordinaryHandler(editor: editor, document: document) else { throw Failure.unavailable }
        let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId, container: document.infoContainer)
        guard try move(placement, of: blockID, in: traversal) == expected else { throw Failure.changed }
        Task { @MainActor in
            do {
                try await handler.moveBlocks(expected.blockIDs, targetID: expected.targetID, position: expected.position)
            } catch { onFailure(error) }
        }
    }

    // MARK: - Chapter

    private struct Section {
        let siblings: [BlockInformation]
        let range: Range<Int>
        let level: Int
        var heading: BlockInformation { siblings[range.lowerBound] }
        var blocks: ArraySlice<BlockInformation> { siblings[range] }

        @MainActor
        init(headingID: String, in traversal: PinkhaNativeBlockTraversal) throws {
            let path = try traversal.path(to: headingID)
            guard let heading = path.last, case .text(let text) = heading.content,
                  let level = PinkhaNativeHeadingStyle.headingLevel(text.contentType),
                  try !isInsideTable(headingID, in: traversal),
                  let parent = path.dropLast().last(where: { !isSplit($0) }) else { throw Failure.changed }
            let blocks = Dictionary(uniqueKeysWithValues: traversal.orderedBlocks.map { ($0.id, $0) })
            let siblings = logicalChildren(of: parent, in: blocks)
            guard let index = siblings.firstIndex(where: { $0.id == headingID }) else { throw Failure.changed }
            self.init(index: index, level: level, siblings: siblings)
        }

        @MainActor
        init(index: Int, level: Int, siblings: [BlockInformation]) {
            var end = siblings[(index + 1)...].firstIndex {
                boundaryLevel($0).map { $0 <= level } ?? false
            } ?? siblings.endIndex
            // Note bodies are kept at the end of the page. They belong to the whole document,
            // not to whichever chapter happens to be last.
            while end > index + 1, siblings[end - 1].fields[PinkhaFootnoteMetadata.key] != nil { end -= 1 }
            self.siblings = siblings
            self.range = index..<end
            self.level = level
        }

        @MainActor
        func nativeIDs(in traversal: PinkhaNativeBlockTraversal) throws -> Set<String> {
            let byID = Dictionary(uniqueKeysWithValues: traversal.orderedBlocks.map { ($0.id, $0) })
            var pending = blocks.map(\.id)
            var result = Set<String>()
            while let id = pending.popLast() {
                guard result.insert(id).inserted else { continue }
                pending.append(contentsOf: byID[id]?.childrenIds ?? [])
            }
            return result
        }
    }

    private static func destination(_ id: String, for source: Section,
                                    in traversal: PinkhaNativeBlockTraversal) throws -> Section {
        let target = try Section(headingID: id, in: traversal)
        guard target.level <= source.level, try !source.nativeIDs(in: traversal).contains(id) else {
            throw Failure.changed
        }
        return target
    }

    private static func result(_ source: Section, moving: Section, neighbor: BlockInformation,
                               target: String, position: BlockPosition) -> Move {
        Move(headingTitle: title(source.heading), neighborTitle: title(neighbor),
             endsInsideNeighbor: (boundaryLevel(neighbor) ?? source.level) < source.level,
             chapterCount: source.range.count, blockIDs: moving.blocks.map(\.id),
             targetID: target, position: position)
    }

    private static func title(_ block: BlockInformation) -> String {
        guard case .text(let text) = block.content else { return "" }
        return text.text
    }

    /// Toggle headings are not listed in the sidebar, but on the page they do start a chapter.
    private static func boundaryLevel(_ block: BlockInformation) -> Int? {
        guard case .text(let text) = block.content else { return nil }
        return switch text.contentType {
        case .toggleHeader: 1
        case .toggleHeader2: 2
        case .toggleHeader3: 3
        default: PinkhaNativeHeadingStyle.headingLevel(text.contentType)
        }
    }

    /// Heart splits a long page into invisible groups, so neighbors on the page can have
    /// different native parents.
    private static func isSplit(_ block: BlockInformation) -> Bool {
        guard case .layout(let layout) = block.content else { return false }
        return layout.style == .div
    }

    private static func logicalChildren(of parent: BlockInformation,
                                        in blocks: [String: BlockInformation]) -> [BlockInformation] {
        var pending = Array(parent.childrenIds.reversed())
        var result: [BlockInformation] = []
        while let id = pending.popLast() {
            guard let block = blocks[id] else { continue }
            if isSplit(block) {
                pending.append(contentsOf: block.childrenIds.reversed())
            } else {
                result.append(block)
            }
        }
        return result
    }

    private static func isInsideTable(_ id: String, in traversal: PinkhaNativeBlockTraversal) throws -> Bool {
        try traversal.path(to: id).contains {
            if case .table = $0.content { true } else { false }
        }
    }
}
