import AnytypeCore
import Combine
import ProtobufMessages
import Services
import Testing
import UIKit
@testable import Anytype

@MainActor
@Suite("Fast typing in an ordinary text row", .serialized)
struct EditorFastTypingTests {
    @Test("Delayed text responses preserve the live input and the final save", arguments: [false, true])
    func pointedHebrewDuringSlowSaves(switchRows: Bool) async throws {
        let window = try TextBlockFocusWindow()
        defer { window.close() }
        let initial = BlockInformation.empty(id: UUID().uuidString, content: .text(.plain("א", contentType: .text)))
        let container = InfoContainer()
        container.add(initial)
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        document.mockInfoContainer = container
        let subscription = await EventBunchSubscribtion.default.addHandlerAwaiting { events in
            guard events.contextId == document.objectId else { return }
            let local = LocalEventConverter(infoContainer: container)
            for event in events.localEvents { _ = local.convert(event) }
        }
        defer { subscription.cancel() }

        let service = BlockActionServiceMock()
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: service)
        let typeAhead = EditorTypeAhead()
        func mount(_ info: BlockInformation, y: CGFloat) -> (TextBlockContentView, TextBlockViewModel, TextBlockActionHandler) {
            let handler = makeHandler(document: document, info: info, service: service, cursor: cursor,
                                      writer: writer, markup: markup, typeAhead: typeAhead)
            let model = TextBlockViewModel(document: document,
                blockInformationProvider: BlockModelInfomationProvider(document: document, info: info),
                actionHandler: handler, cursorManager: cursor, rowIdentity: info.id)
            handler.viewModel = model
            let row = TextBlockContentView(frame: .zero)
            row.update(with: model.textBlockContentConfiguration())
            var state = UICellConfigurationState(traitCollection: UITraitCollection())
            state.isEditing = true
            row.update(with: state)
            window.attach(row, y: y)
            return (row, model, handler)
        }
        let other = BlockInformation.empty(id: UUID().uuidString, content: .text(.plain("B", contentType: .text)))
        container.add(other)
        let (row, model, handler) = mount(initial, y: 80)
        let (secondRow, secondModel, secondHandler) = mount(other, y: 240)
        row.takeFocus(at: .end)
        let input = row.textView.textView
        try #require(input.isFirstResponder)

        let converter = MiddlewareEventConverter(infoContainer: container,
            informationCreator: BlockInformationCreator(validator: BlockValidator(), infoContainer: container),
            detailsStorage: document.detailsStorage, restrictionsContainer: ObjectRestrictionsContainer())
        let saves = PausedTextSaves()
        let otherSaves = PausedTextSaves()
        defer {
            otherSaves.release()
            service.onSetText = nil
            saves.release()
        }
        service.onSetText = { context, id, value in
            #expect(context == document.objectId)
            try #require(id == initial.id || id == other.id)
            let target = id == initial.id ? saves : otherSaves
            try await target.accept(value.text)
            var response = Anytype_Event.Block.Set.Text()
            response.id = id
            response.text.value = value.text
            let update = converter.convert(.blockSetText(response))
            #expect(update == .block(blockId: id))
            if id == initial.id {
                row.update(with: model.textBlockContentConfiguration())
            } else {
                secondRow.update(with: secondModel.textBlockContentConfiguration())
            }
        }

        let middle = String(repeating: "בְּרֵאשִׁית A12 שָׁלוֹם ", count: 16)
        let end = String(repeating: "עִבְרִית 42 e\u{301} 📖 ", count: 16)
        let expected = "אב" + middle + end
        input.insertText("ב")
        try await saves.wait { saves.isPaused }
        #expect(container.get(id: initial.id)?.textContent?.text == "אב")
        for scalar in middle.unicodeScalars { input.insertText(String(scalar)) }
        input.insertText("X")
        input.deleteBackward()
        let caret = NSRange(location: ("אב" + middle).utf16.count, length: 0)
        #expect(input.selectedRange == caret)
        saves.release()
        try await saves.wait { saves.isPaused }
        #expect(saves.saved == ["אב"])
        #expect(handler.hasPendingTextChanges)
        #expect(input.isFirstResponder)
        #expect(input.selectedRange == caret)
        #expect(Array(input.text.unicodeScalars) == Array(("אב" + middle).unicodeScalars))

        for scalar in end.unicodeScalars { input.insertText(String(scalar)) }
        if switchRows {
            secondRow.takeFocus(at: .end)
            try #require(secondRow.textView.textView.isFirstResponder)
            secondRow.textView.textView.insertText(" שָׁלוֹם")
            try await otherSaves.wait { otherSaves.isPaused }
            #expect(saves.isPaused)
            otherSaves.release()
            try await otherSaves.wait { !secondHandler.hasPendingTextChanges }
        }
        let typed = Array(input.text.unicodeScalars)
        #expect(typed == Array(expected.unicodeScalars))
        saves.release()
        try await saves.wait { saves.isPaused }
        #expect(Array(input.text.unicodeScalars) == typed)
        saves.release()
        try await saves.wait { !handler.hasPendingTextChanges || saves.isPaused }
        try #require(!handler.hasPendingTextChanges)
        let stored = try #require(container.get(id: initial.id)?.textContent?.text)
        #expect(saves.saved.map { Array($0.unicodeScalars) } ==
            ["אב", "אב" + middle, expected].map { Array($0.unicodeScalars) })
        #expect(Array(stored.unicodeScalars) == typed)
        row.update(with: model.textBlockContentConfiguration())
        #expect(Array(input.text.unicodeScalars) == typed)
        if switchRows {
            let otherText = try #require(container.get(id: other.id)?.textContent?.text)
            #expect(otherSaves.saved.count == 1)
            #expect(otherSaves.saved.first?.utf8.elementsEqual("B שָׁלוֹם".utf8) == true)
            #expect(otherText.utf8.elementsEqual("B שָׁלוֹם".utf8))
            #expect(secondRow.textView.textView.text.utf8.elementsEqual(otherText.utf8))
            #expect(secondRow.textView.textView.isFirstResponder)
        } else {
            #expect(input.isFirstResponder)
            #expect(input.selectedRange == NSRange(location: expected.utf16.count, length: 0))
        }
    }

    private func makeHandler(document: MockBaseDocument, info: BlockInformation, service: BlockActionServiceMock,
                             cursor: EditorCursorManager, writer: BlockActionHandler, markup: BlockMarkupChanger,
                             typeAhead: EditorTypeAhead) -> TextBlockActionHandler {
        let router = EditorRouter(viewController: UIViewController(), document: document, output: nil)
        let slash = SlashMenuActionHandler(document: document, actionHandler: writer, router: router,
            cursorManager: cursor, mediaBlockActionsProvider: MediaBlockActionsProvider(handler: writer, router: router))
        let collection = EditorBlockCollectionController(viewInput: nil)
        let keyboard = KeyboardActionHandler(documentId: document.objectId, spaceId: document.spaceId,
            service: service, toggleStorage: ToggleStorage.shared, container: document.infoContainer,
            modelsHolder: EditorMainItemModelsHolder(), editorCollectionController: collection)
        return TextBlockActionHandler(document: document, info: info, focusSubject: PassthroughSubject(),
            showObject: { _ in }, openURL: { _ in }, onShowStyleMenu: { _ in }, onEnterSelectionMode: { _ in },
            onSelectUndoRedo: {}, onDeleteBlock: { _ in }, onIndentLeft: { _ in }, onIndentRight: { _ in },
            showTextIconPicker: {}, showWaitingView: { _ in }, hideWaitingView: {}, showURLBookmarkPopup: { _ in },
            actionHandler: writer, pasteboardService: nil, markdownListener: MarkdownListenerImpl(internalListeners: []),
            collectionController: collection, cursorManager: cursor, accessoryViewStateManager: TypingAccessory(),
            keyboardHandler: keyboard, markupChanger: markup, slashMenuActionHandler: slash, openLinkToObject: { _ in },
            rebindForkedBlock: { _, _ in false }, rollbackForkedBlockRebind: { _, _ in }, typeAhead: typeAhead)
    }
}

@MainActor
private final class PausedTextSaves {
    private var gate: CheckedContinuation<Void, Never>?
    private(set) var saved = [String]()
    var isPaused: Bool { gate != nil }

    func accept(_ value: String) async throws {
        try #require(!isPaused)
        await withCheckedContinuation { gate = $0 }
        saved.append(value)
    }

    func release() {
        let pending = gate
        gate = nil
        pending?.resume()
    }

    func wait(until ready: () -> Bool) async throws {
        let deadline = ContinuousClock.now + .seconds(5)
        while !ready(), ContinuousClock.now < deadline { await Task.yield() }
        try #require(ready(), "Expected the next save or acknowledgement")
    }
}

private struct TypingAccessory: AccessoryViewStateManager {
    func willBeginEditing(with configuration: TextViewAccessoryConfiguration) {}
    func didBeginEdition(with configuration: TextViewAccessoryConfiguration) {}
    func didEndEditing(with configuration: TextViewAccessoryConfiguration) {}
    func textDidChange(changeType: TextChangeType) {}
    func selectionDidChange(range: NSRange) {}
}
