import AnytypeCore
import Combine
import Factory
import PinkhaKit
import Services
import UIKit
import XCTest
@testable import Anytype

@MainActor
final class EditorRowMergeTests: XCTestCase {
    func testLastUpperSavePrecedesOneMergeEvenWithKeyRepeat() async throws {
        let rows = try MergeRows.mock()
        defer { rows.close() }
        var writes = [String]()
        rows.service.onSetText = { [unowned rows] _, id, value in
            XCTAssertEqual(id, rows.a.info.id)
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 0, "SetText after Merge")
            writes.append(value.text)
            rows.publishUpper(value.text)
            if writes.count == 1 { try await rows.gate.accept(value.text) }
        }
        rows.typeUpper("prefix")
        try await rows.gate.wait { rows.gate.isPaused }
        rows.typeUpper("עִבְרִית")
        rows.backspace()
        rows.backspace()
        try await Task.sleep(for: .milliseconds(50))
        XCTAssertTrue(rows.a.hasPendingTextChanges)
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
        rows.gate.release()
        try await rows.settle()
        XCTAssertEqual(writes, ["prefix", "עִבְרִית"])
        XCTAssertFalse(rows.a.hasPendingTextChanges)
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
        XCTAssertEqual(rows.service.mergeSecondBlockId, rows.b.info.id)
        XCTAssertEqual(rows.service.deleteNumberOfCalls, 0)
    }

    func testCleanRowsMergeImmediately() async throws {
        let rows = try MergeRows.mock()
        defer { rows.close() }
        let start = ContinuousClock.now
        rows.backspace()
        try await rows.settle()
        XCTAssertLessThan(start.duration(to: .now), .milliseconds(500))
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
    }

    func testRefusalsAndStaleCommandsLeaveBothRows() async throws {
        enum Change: CaseIterable {
            case failed, deferred, lowerDeferred, timeout, watchdog, typing, caret, replaced, changed, empty
        }
        for change in Change.allCases {
            let rows = try MergeRows.mock(upper: change == .empty ? "" : "A",
                                          commandTimeout: change == .watchdog ? 0.04 : 3)
            defer { rows.close() }
            let queue = try EditorFastTypingTests().pendingQueue(change == .lowerDeferred ? rows.b : rows.a)
            let save = queue.enqueue {
                try await rows.gate.accept("held")
                if change == .failed { throw CancellationError() }
                return change != .deferred && change != .lowerDeferred
            }
            try await rows.gate.wait { rows.gate.isPaused }
            let start = ContinuousClock.now
            rows.backspace()
            rows.backspace()
            try await Task.sleep(for: .milliseconds(30))
            switch change {
            case .timeout, .watchdog:
                try await rows.settle()
                if change == .timeout {
                    XCTAssertGreaterThan(start.duration(to: .now), .seconds(1))
                    XCTAssertLessThan(start.duration(to: .now), .milliseconds(2800))
                } else {
                    rows.backspace()
                }
            case .typing:
                let input = rows.input
                let allowed = input.delegate?.textView?(input, shouldChangeTextIn: input.selectedRange,
                                                        replacementText: "x")
                XCTAssertEqual(allowed, true)
                if allowed == true { input.insertText("x") }
            case .caret:
                rows.input.selectedRange = NSRange(location: 1, length: 0)
            case .replaced:
                rows.replaceUpper()
            case .changed:
                rows.publishUpper("later")
            default:
                break
            }
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 0, "\(change)")
            rows.gate.release()
            _ = await save.result
            try await rows.settle()
            try await Task.sleep(for: .milliseconds(40))
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 0, "\(change)")
            XCTAssertEqual(rows.service.deleteNumberOfCalls, 0, "\(change)")
            if change == .typing { XCTAssertEqual(rows.input.text, "xB") }
            if change == .timeout {
                rows.backspace()
                try await rows.settle()
                XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
            }
        }
    }

    func testCleanEmptyUpperRowStillDeletesOnce() async throws {
        var deleted = [String]()
        let rows = try MergeRows.mock(upper: "", onDelete: { deleted += $0 })
        defer { rows.close() }
        rows.backspace()
        rows.backspace()
        try await rows.settle()
        XCTAssertEqual(deleted, [rows.a.info.id])
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
    }

    func testQuoteConversionDoesNotWaitForUpperRow() async throws {
        let rows = try MergeRows.mock(style: .quote)
        defer { rows.close() }
        rows.service.turnIntoStub = true
        let queue = try EditorFastTypingTests().pendingQueue(rows.a)
        queue.enqueue { try await rows.gate.accept("held"); return true }
        try await rows.gate.wait { rows.gate.isPaused }
        rows.backspace()
        try await rows.settle()
        XCTAssertTrue(rows.gate.isPaused)
        XCTAssertEqual(rows.service.turnIntoNumberOfCalls, 1)
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
    }
}

@MainActor
final class MergeRows {
    let service: BlockActionServiceMock
    let gate = PausedTextSaves()
    let a: TextBlockActionHandler
    let b: TextBlockActionHandler
    let native: BlockActionService
    private let document: any BaseDocumentProtocol
    private let models: EditorMainItemModelsHolder
    private let cursor: EditorCursorManager
    private let window: TextBlockFocusWindow
    private let row = TextBlockContentView(frame: .zero)
    private let typeAhead: EditorTypeAhead
    var input: UITextView { row.textView.textView }

    static func mock(upper: String = "A", style: BlockText.Style = .text,
                     commandTimeout: TimeInterval = 3, materialization: PausedTextSaves? = nil,
                     onDelete: @escaping @MainActor ([String]) -> Void = { XCTFail("Unexpected deletion \($0)") }) throws -> MergeRows {
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        let container = InfoContainer()
        document.mockInfoContainer = container
        document.mockPermissions.canEditBlocks = true
        let parent = document.objectId
        func block(_ value: String, _ style: BlockText.Style) -> BlockInformation {
            BlockInformation.empty(id: UUID().uuidString, content: .text(.plain(value, contentType: style)))
                .updated(metadata: .init(parentId: parent, backgroundColor: nil))
        }
        let a = block(upper, .text), b = block("B", style)
        container.add(.empty(id: parent, content: .smartblock(.init(style: .page))).updated(childrenIds: [a.id, b.id]))
        container.add(a)
        container.add(b)
        let blocks = BlockServiceMock()
        blocks.deleteStub = { ids in onDelete(ids) }
        Container.shared.manager.push()
        defer { Container.shared.manager.pop() }
        Container.shared.blockService.register { blocks }
        return try MergeRows(document: document, upper: a, lower: b, nativeMerge: false,
                             commandTimeout: commandTimeout, virtual: materialization.map { MergeVirtualRow(b, $0) })
    }

    init(document: any BaseDocumentProtocol, upper: BlockInformation, lower: BlockInformation,
         nativeMerge: Bool, commandTimeout: TimeInterval = 3, virtual: (any VirtualTrailingBlockSessionProtocol)? = nil) throws {
        let service = BlockActionServiceMock()
        service.mergeStub = true
        service.deleteStub = true
        service.onSetText = { _, _, _ in }
        let models = EditorMainItemModelsHolder()
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let native = BlockActionService(documentId: document.objectId, modelsHolder: models, cursorManager: cursor)
        let typeAhead = EditorTypeAhead(commandTimeout: commandTimeout)
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: service)
        let router = EditorRouter(viewController: UIViewController(), document: document, output: nil)
        let slash = SlashMenuActionHandler(document: document, actionHandler: writer, router: router,
            cursorManager: cursor, mediaBlockActionsProvider: MediaBlockActionsProvider(handler: writer, router: router))
        let collection = EditorBlockCollectionController(viewInput: nil)
        let actions: any BlockActionServiceProtocol = nativeMerge ? native : service
        let keyboard = KeyboardActionHandler(documentId: document.objectId, spaceId: document.spaceId,
            service: actions, toggleStorage: .shared, container: document.infoContainer,
            modelsHolder: models, editorCollectionController: collection)
        func handler(_ info: BlockInformation) -> TextBlockActionHandler {
            let handler = TextBlockActionHandler(document: document, info: info, focusSubject: PassthroughSubject(),
                showObject: { _ in }, openURL: { _ in }, onShowStyleMenu: { _ in }, onEnterSelectionMode: { _ in },
                onSelectUndoRedo: {}, onDeleteBlock: { _ in }, onIndentLeft: { _ in }, onIndentRight: { _ in },
                showTextIconPicker: {}, showWaitingView: { _ in }, hideWaitingView: {}, showURLBookmarkPopup: { _ in },
                actionHandler: writer, pasteboardService: nil, markdownListener: MarkdownListenerImpl(internalListeners: []),
                collectionController: collection, cursorManager: cursor, accessoryViewStateManager: MergeAccessory(),
                keyboardHandler: keyboard, markupChanger: markup, slashMenuActionHandler: slash,
                openLinkToObject: { _ in }, virtualBlockSession: info.id == lower.id ? virtual : nil,
                rebindForkedBlock: { _, _ in false },
                rollbackForkedBlockRebind: { _, _ in }, typeAhead: typeAhead)
            let model = TextBlockViewModel(document: document,
                blockInformationProvider: BlockModelInfomationProvider(document: document, info: info),
                actionHandler: handler, cursorManager: cursor, rowIdentity: info.id)
            handler.viewModel = model
            models.items.append(.block(model))
            return handler
        }
        self.service = service
        self.document = document
        self.models = models
        self.cursor = cursor
        self.native = native
        self.typeAhead = typeAhead
        a = handler(upper)
        b = handler(lower)
        window = try TextBlockFocusWindow()
        row.update(with: try XCTUnwrap(b.viewModel).textBlockContentConfiguration())
        var state = UICellConfigurationState(traitCollection: UITraitCollection())
        state.isEditing = true
        row.update(with: state)
        window.attach(row)
        row.takeFocus(at: .beginning)
        XCTAssertTrue(input.isFirstResponder)
        XCTAssertEqual(input.selectedRange, NSRange(location: 0, length: 0))
    }

    func replaceUpper() {
        let model = TextBlockViewModel(document: document,
            blockInformationProvider: BlockModelInfomationProvider(document: document, info: a.info),
            actionHandler: a, cursorManager: cursor, rowIdentity: a.info.id)
        models.items[0] = .block(model)
    }

    func publishUpper(_ value: String) {
        document.infoContainer.add(a.info.updated(content: .text(.plain(value, contentType: .text))))
        (document as? MockBaseDocument)?.simulateUpdate([.block(blockId: a.info.id)])
    }

    func typeUpper(_ text: String) {
        let view = UITextView()
        view.text = text
        a.textBlockActions().textViewDidChangeText(view)
    }

    func backspace() {
        row.keyboardAction(.delete)
    }

    func settle() async throws {
        try await gate.wait { !self.typeAhead.isHolding }
    }

    func close() {
        gate.release()
        service.onSetText = nil
        window.close()
    }
}

private struct MergeAccessory: AccessoryViewStateManager {
    func willBeginEditing(with configuration: TextViewAccessoryConfiguration) {}
    func didBeginEdition(with configuration: TextViewAccessoryConfiguration) {}
    func didEndEditing(with configuration: TextViewAccessoryConfiguration) {}
    func textDidChange(changeType: TextChangeType) {}
    func selectionDidChange(range: NSRange) {}
}

extension EditorRowMergeTests {
    func testMentionRemovalMustFinishBeforeMerge() async throws {
        let rows = try MergeRows.mock()
        defer { rows.close() }
        rows.service.onSetText = { [unowned rows] _, id, value in
            XCTAssertEqual(id, rows.a.info.id)
            XCTAssertEqual(value.text, "kept")
            rows.publishUpper(value.text)
            try await rows.gate.accept(value.text)
        }
        let input = UITextView()
        let text = NSMutableAttributedString(string: "kept")
        text.append(NSAttributedString(string: "name", attributes: [.mention: "object"]))
        input.attributedText = text
        input.selectedRange = NSRange(location: text.length, length: 0)
        XCTAssertFalse(rows.a.textBlockActions().textViewShouldReplaceText(input, "", NSRange(location: 7, length: 1)))
        XCTAssertTrue(rows.a.hasPendingTextChanges)
        try await rows.gate.wait { rows.gate.isPaused }
        rows.backspace()
        try await Task.sleep(for: .milliseconds(40))
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
        rows.gate.release()
        try await rows.settle()
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
    }

    func testWatchdogCannotReplayIntoUpperRowDuringMerge() async throws {
        let keys = EditorTypeAhead(commandTimeout: 0.03)
        let source = UITextView(), upper = UITextView()
        upper.text = "A"
        upper.selectedRange = NSRange(location: 1, length: 0)
        let id = keys.begin(in: source, merging: true)
        XCTAssertTrue(keys.beginMergeDispatch(id))
        keys.didFocus(upper)
        XCTAssertTrue(keys.hold("x", range: upper.selectedRange, in: upper))
        try await Task.sleep(for: .milliseconds(100))
        XCTAssertTrue(keys.isHolding)
        XCTAssertEqual(upper.text, "A")
        upper.text = "AB"
        upper.selectedRange = NSRange(location: 1, length: 0)
        keys.finish(id, movesFocus: true)
        try await PausedTextSaves().wait { !keys.isHolding }
        XCTAssertEqual(upper.text, "AxB")
    }

    func testNoPreviousRowDeletesOnlyAfterCleanDrain() async throws {
        var deleted = [String]()
        let rows = try MergeRows.loneRow { deleted += $0 }
        defer { rows.close() }
        let queue = try EditorFastTypingTests().pendingQueue(rows.b)
        try await queue.enqueue { false }.value
        rows.backspace()
        try await rows.settle()
        try await Task.sleep(for: .milliseconds(40))
        XCTAssertTrue(deleted.isEmpty)
        try await queue.enqueue { true }.value
        rows.backspace()
        try await rows.settle()
        try await rows.gate.wait { !deleted.isEmpty }
        XCTAssertEqual(deleted, [rows.b.info.id])
    }

    func testCleanMergeHoldsImmediateTyping() async throws {
        let rows = try MergeRows.mock()
        defer { rows.close() }
        rows.backspace()
        XCTAssertFalse(rows.b.textBlockActions().textViewShouldReplaceText(rows.input, "x", rows.input.selectedRange))
        let upper = rows.focusJoinedRow()
        try await rows.settle()
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
        XCTAssertEqual(upper.text, "AxB")
    }

    func testBackspaceAfterHeldLetterDeletesOnlyThatLetter() async throws {
        let rows = try MergeRows.mock()
        defer { rows.close() }
        rows.backspace()
        rows.backspace()
        XCTAssertFalse(rows.b.textBlockActions().textViewShouldReplaceText(rows.input, "x", rows.input.selectedRange))
        rows.backspace()
        rows.backspace()
        let upper = rows.focusJoinedRow()
        try await rows.settle()
        XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
        XCTAssertEqual(upper.text, "AB")
        XCTAssertEqual(upper.selectedRange.location, 1)
    }

    func testBackspaceResubmitsPreviouslyDeferredOrFailedSource() async throws {
        for failed in [false, true] {
            let rows = try MergeRows.mock()
            defer { rows.close() }
            rows.input.text = "edited"
            rows.input.selectedRange = NSRange(location: 0, length: 0)
            let queue = try EditorFastTypingTests().pendingQueue(rows.b)
            let previous = queue.enqueue {
                if failed { throw CancellationError() }
                return false
            }
            _ = await previous.result
            XCTAssertTrue(queue.hasPendingChanges)
            var saved = [String]()
            rows.service.onSetText = { [unowned rows] _, id, value in
                XCTAssertEqual(id, rows.b.info.id)
                XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
                saved.append(value.text)
                rows.publishLower(value.text)
            }
            rows.backspace()
            try await rows.settle()
            XCTAssertEqual(saved, ["edited"])
            XCTAssertFalse(queue.hasPendingChanges)
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 1)
        }
    }

    func testSourceReplacedOrChangedDuringUpperSaveCancelsMerge() async throws {
        for change in MergeRows.SourceChange.allCases {
            let rows = try MergeRows.mock()
            defer { rows.close() }
            let queue = try EditorFastTypingTests().pendingQueue(rows.a)
            queue.enqueue { try await rows.gate.accept("held"); return true }
            try await rows.gate.wait { rows.gate.isPaused }
            rows.backspace()
            rows.changeSource(change)
            rows.gate.release()
            try await rows.settle()
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
        }
    }
}

private extension MergeRows {
    static func loneRow(onDelete: @escaping @MainActor ([String]) -> Void) throws -> MergeRows {
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        document.mockPermissions.canEditBlocks = true
        let container = InfoContainer()
        document.mockInfoContainer = container
        let lower = BlockInformation.empty(id: "only", content: .text(.empty(contentType: .text)))
            .updated(metadata: .init(parentId: document.objectId, backgroundColor: nil))
        container.add(.empty(id: document.objectId, content: .smartblock(.init(style: .page))).updated(childrenIds: [lower.id]))
        container.add(lower)
        let blocks = BlockServiceMock()
        blocks.deleteStub = { ids in onDelete(ids) }
        Container.shared.manager.push()
        defer { Container.shared.manager.pop() }
        Container.shared.blockService.register { blocks }
        let rows = try MergeRows(document: document, upper: .emptyText, lower: lower, nativeMerge: true)
        rows.models.items.removeFirst()
        return rows
    }

    func focusJoinedRow() -> UITextView {
        let upper = UITextView()
        upper.text = "AB"
        upper.selectedRange = NSRange(location: 1, length: 0)
        typeAhead.didFocus(upper)
        return upper
    }

    func publishLower(_ text: String) {
        document.infoContainer.add(b.info.updated(content: .text(.plain(text, contentType: .text))))
        (document as? MockBaseDocument)?.simulateUpdate([.block(blockId: b.info.id)])
    }

    enum SourceChange: CaseIterable { case replaced, edited, moved, readOnly }

    func changeSource(_ change: SourceChange) {
        switch change {
        case .replaced:
            models.items[1] = .block(TextBlockViewModel(document: document,
                blockInformationProvider: BlockModelInfomationProvider(document: document, info: b.info),
                actionHandler: b, cursorManager: cursor, rowIdentity: b.info.id))
        case .edited:
            publishLower("other")
        case .moved:
            document.infoContainer.add(b.info.updated(metadata: .init(parentId: "other", backgroundColor: nil)))
        case .readOnly:
            (document as? MockBaseDocument)?.mockPermissions.canEditBlocks = false
        }
    }
}

extension EditorRowMergeTests {
    func testStalledMergeReplaysOnceAtItsOwnDeadline() async throws {
        let keys = EditorTypeAhead(commandTimeout: 0.1, mergeTimeout: 0.25)
        let row = UITextView()
        let id = keys.begin(in: row, merging: true)
        try await Task.sleep(for: .milliseconds(40))
        let dispatched = ContinuousClock.now
        XCTAssertTrue(keys.beginMergeDispatch(id))
        XCTAssertTrue(keys.hold("x", range: row.selectedRange, in: row))
        try await Task.sleep(for: .milliseconds(100))
        XCTAssertTrue(keys.isHolding)
        XCTAssertEqual(row.text, "")
        try await PausedTextSaves().wait { !keys.isHolding }
        XCTAssertGreaterThanOrEqual(dispatched.duration(to: .now), .milliseconds(240))
        XCTAssertEqual(row.text, "x")
        XCTAssertFalse(keys.beginMergeDispatch(id))
        keys.finish(id, movesFocus: false)
        await Task.yield()
        XCTAssertEqual(row.text, "x")
    }

    func testTrailingRowMaterializedDuringDrainMergesOnlyWhenAlreadyReady() async throws {
        for busy in [false, true] {
            let creation = PausedTextSaves()
            let rows = try MergeRows.mock(materialization: creation)
            defer { creation.release(); rows.close() }
            if busy { rows.a.textEditQueue.enqueue { try await rows.gate.accept("A"); return true } }
            rows.b.textBlockActions().textViewDidChangeText(rows.input)
            try await creation.wait { creation.isPaused }
            rows.backspace()
            creation.release()
            let start = ContinuousClock.now
            try await rows.settle()
            XCTAssertLessThan(start.duration(to: .now), .seconds(1))
            XCTAssertEqual(rows.service.mergeNumberOfCalls, busy ? 0 : 1)
        }
    }

    func testOtherTextPredecessorChecksTextAfterLowerDrain() async throws {
        for changed in [false, true] {
            let rows = try MergeRows.mock()
            defer { rows.close() }
            rows.useOtherTextModel()
            rows.b.textEditQueue.enqueue { try await rows.gate.accept("B"); return true }
            try await rows.gate.wait { rows.gate.isPaused }
            rows.backspace()
            if changed { rows.publishUpper("changed") }
            XCTAssertEqual(rows.service.mergeNumberOfCalls, 0)
            rows.gate.release()
            try await rows.settle()
            XCTAssertEqual(rows.service.mergeNumberOfCalls, changed ? 0 : 1)
        }
    }
}

private extension MergeRows {
    func useOtherTextModel() {
        models.items[0] = .block(UnsupportedBlockViewModel(info: a.info))
    }
}

@MainActor
private final class MergeVirtualRow: VirtualTrailingBlockSessionProtocol {
    let info: BlockInformation
    let gate: PausedTextSaves
    var blockId: String { info.id }
    var isMaterialized = false
    var isMaterializing: Bool { gate.isPaused }

    init(_ info: BlockInformation, _ gate: PausedTextSaves) {
        self.info = info
        self.gate = gate
    }

    func materialize(carrying content: BlockText) async throws -> VirtualTrailingBlockMaterialization {
        try await gate.accept(content.text)
        isMaterialized = true
        return .init(info: info.updated(content: .text(content)), contentCarried: true)
    }

    func dismiss() {}
    func dismissAndFocusPreviousBlock() { XCTFail("Already materialized") }
}
