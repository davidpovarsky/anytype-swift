import AnytypeCore
import Combine
import Services
import Testing
import UIKit
@testable import Anytype

@Suite("The first tap on an empty table row brings the caret", .serialized)
@MainActor
struct SimpleTableNewCellFocusTests {
    private let cellID = "row-column"

    @Test("The caret request waits before the row is filled")
    func requestIsReadyForTheNewCell() async throws {
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let service = RowFillService()
        let pending: String? = await withCheckedContinuation { continuation in
            service.onFill = { continuation.resume(returning: cursor.blockFocus?.id) }
            EmptyRowViewViewModel(contextId: "document", rowId: "row", columnId: "column",
                                  tablesService: service, cursorManager: cursor, isHeaderRow: false)
                .set(focus: .beginning)
        }
        #expect(pending == cellID)
    }

    @Test("A row that was not filled leaves no request behind, and a newer request stays")
    func failureClearsOnlyItsOwnRequest() async {
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        await #expect(throws: CancellationError.self) {
            try await cursor.focusNewRow(cellID) { throw CancellationError() }
        }
        #expect(cursor.blockFocus == nil)
        await #expect(throws: CancellationError.self) {
            try await cursor.focusNewRow(cellID) {
                cursor.blockFocus = BlockFocus(id: "newer", position: .end)
                throw CancellationError()
            }
        }
        #expect(cursor.blockFocus?.id == "newer")
    }

    @Test("A failed fill also stops a request that the new cell already took")
    func failureStopsATakenRequest() async {
        var taken: BlockFocus?
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        await #expect(throws: CancellationError.self) {
            try await cursor.focusNewRow(cellID) {
                taken = cursor.consumeBlockFocus(for: cellID)
                throw CancellationError()
            }
        }
        #expect(taken != nil && cursor.focusRequestId != taken?.requestId)
    }

    @Test("Writing elsewhere first gives up the request", arguments: [false, true])
    func anotherCaretWins(alreadyTaken: Bool) async throws {
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        var taken: BlockFocus?
        try await cursor.focusNewRow(cellID) {
            if alreadyTaken { taken = cursor.consumeBlockFocus(for: cellID) }
            NotificationCenter.default.post(name: UITextView.textDidBeginEditingNotification, object: UITextView())
        }
        #expect(cursor.blockFocus == nil)
        #expect(cursor.consumeBlockFocus(for: cellID) == nil)
        #expect((taken != nil) == alreadyTaken)
        if let taken { #expect(cursor.focusRequestId != taken.requestId) }
    }

    @Test("A caret that starts elsewhere is told apart from the cell that is being saved")
    func watchIgnoresItsOwnCell() {
        let cell = UITextView()
        let watch = EditorCaretMoveWatch(from: cell)
        NotificationCenter.default.post(name: UITextView.textDidBeginEditingNotification, object: cell)
        #expect(!watch.didMove)
        NotificationCenter.default.post(name: UITextView.textDidBeginEditingNotification, object: UITextView())
        #expect(watch.didMove)
    }

    @Test("Measuring the table leaves the request for the cell that is shown")
    func measuringDoesNotTakeTheRequest() throws {
        let table = Table(cellID: cellID)
        table.source.allModels = [[.block(table.model)]]
        table.cursor.blockFocus = BlockFocus(id: cellID, position: .beginning)
        _ = table.source.templateCell(at: IndexPath(row: 0, section: 0))
        #expect(table.cursor.blockFocus?.id == cellID)
    }

    @Test("The cell that replaces an empty one gets the caret")
    func shownCellBecomesFirstResponder() async throws {
        let window = try TextBlockFocusWindow()
        defer { window.close() }
        let table = Table(cellID: cellID)
        let empty = EditorItem.system(EmptyRowViewViewModel(
            contextId: "document", rowId: "row", columnId: "column",
            tablesService: RowFillService(), cursorManager: table.cursor, isHeaderRow: false))
        table.source.update(changes: [empty], allModels: [[empty]])
        window.attach(table.collection)

        try await table.cursor.focusNewRow(cellID) {
            table.source.update(changes: [.block(table.model)], allModels: [[.block(table.model)]])
            table.collection.layoutIfNeeded()
        }
        for _ in 0..<100 where table.caretRow == nil { try await Task.sleep(for: .milliseconds(20)) }
        let row = try #require(table.caretRow)
        #expect(row.textView.textView.selectedRange == NSRange(location: 0, length: 0))
        withExtendedLifetime(table) {}
    }
}

@MainActor
private final class Table {
    let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
    let model: TextBlockViewModel
    let layout = SpreadsheetLayout()
    let collection: EditorCollectionView
    let source: SpreadsheetViewDataSource
    private let actions: IdleTextActions

    init(cellID: String) {
        let info = BlockInformation.empty(id: cellID, content: .text(.plain("", contentType: .text)))
        let container = InfoContainer()
        container.add(info)
        let document = MockBaseDocument(objectId: "document", details: nil)
        document.mockInfoContainer = container
        document.mockPermissions.canEditBlocks = true
        actions = IdleTextActions(info: info)
        model = TextBlockViewModel(
            document: document, blockInformationProvider: BlockModelInfomationProvider(document: document, info: info),
            actionHandler: actions, cursorManager: cursor, rowIdentity: info.id)
        collection = EditorCollectionView(frame: CGRect(x: 0, y: 0, width: 320, height: 200), collectionViewLayout: layout)
        collection.isEditing = true
        source = SpreadsheetViewDataSource(collectionView: collection)
        layout.dataSource = source
        layout.itemWidths = [170]
    }

    /// The row on the screen that holds the caret.
    var caretRow: TextBlockContentView? {
        var remaining: [UIView] = collection.visibleCells
        while let view = remaining.popLast() {
            if let row = view as? TextBlockContentView, row.textView.textView.isFirstResponder { return row }
            remaining += view.subviews
        }
        return nil
    }
}

@MainActor
private final class IdleTextActions: TextBlockActionHandlerProtocol {
    var info: BlockInformation
    let resetSubject = PassthroughSubject<NSAttributedString?, Never>()
    let focusSubject = PassthroughSubject<BlockFocusPosition, Never>()

    init(info: BlockInformation) { self.info = info }

    func textBlockActions() -> TextBlockContentConfiguration.Actions { TextBlockContentConfiguration.empty.actions }
    func resetEmptyBlockFork() {}
}

private final class RowFillService: BlockTableServiceProtocol, @unchecked Sendable {
    var onFill: @MainActor () -> Void = {}

    func rowListFill(contextId: String, targetIds: [String]) async throws { await onFill() }

    func createTable(contextId: String, targetId: String, position: BlockPosition,
                     rowsCount: Int, columnsCount: Int) async throws -> String { throw CancellationError() }
    func insertColumn(contextId: String, targetId: String, position: BlockPosition) async throws {}
    func deleteColumn(contextId: String, targetId: String) async throws {}
    func columnDuplicate(contextId: String, targetId: String) async throws {}
    func columnSort(contextId: String, columnId: String, blocksSortType: BlocksSortType) async throws {}
    func columnMove(contextId: String, targetId: String, dropTargetID: String, position: BlockPosition) async throws {}
    func insertRow(contextId: String, targetId: String, position: BlockPosition) async throws {}
    func deleteRow(contextId: String, targetId: String) async throws {}
    func rowDuplicate(contextId: String, targetId: String) async throws {}
    func rowMove(contextId: String, targetId: String, dropTargetID: String, position: BlockPosition) async throws {}
    func clearContents(contextId: String, blockIds: [String]) async throws {}
    func clearStyle(contextId: String, blocksIds: [String]) async throws {}
}
