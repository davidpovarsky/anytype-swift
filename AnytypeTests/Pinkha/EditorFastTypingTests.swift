import AnytypeCore
import Combine
import ProtobufMessages
import PinkhaKit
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
        document.mockPermissions.canEditBlocks = true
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

    func makeHandler(document: some BaseDocumentProtocol, info: BlockInformation, service: BlockActionServiceMock,
                     cursor: EditorCursorManager, writer: BlockActionHandler, markup: BlockMarkupChanger,
                     typeAhead: EditorTypeAhead, rebinder: BlockForkRebinder? = nil) -> TextBlockActionHandler {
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
            rebindForkedBlock: { [weak rebinder] in rebinder?.rebind(oldInfo: $0, to: $1) ?? false },
            rollbackForkedBlockRebind: { [weak rebinder] in rebinder?.rollbackFailedFork(replacementId: $0, oldId: $1) },
            typeAhead: typeAhead)
    }
}

@MainActor
final class PausedTextSaves {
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

extension EditorFastTypingTests {
    func pendingQueue(_ handler: TextBlockActionHandler) throws -> PinkhaSerialTextEditQueue {
        let queues = Mirror(reflecting: handler).children.compactMap { $0.value as? PinkhaSerialTextEditQueue }
        try #require(queues.count == 1)
        return try #require(queues.first)
    }

    @Test("A fresh key after a failed first fill uses the moved row", .enabled(if: FeatureFlags.forkEmptyBlockOnFill))
    func freshKeyAfterFailedFillAndMove() async throws {
        try await exerciseFirstFill(.freshKey)
    }

    @Test("A later peer fill survives defocus after rollback", .enabled(if: FeatureFlags.forkEmptyBlockOnFill))
    func peerAfterFailedFillSurvivesDefocus() async throws {
        try await exerciseFirstFill(.latePeer)
    }

    @Test("Identity Undo and changes to the original block retire queued typing",
          .enabled(if: FeatureFlags.forkEmptyBlockOnFill),
          arguments: [FirstFill.undo, .peerFilled, .restyled, .moved, .background, .newChild])
    func changedRowOrUndoRetiresQueuedTyping(scenario: FirstFill) async throws {
        try await exerciseFirstFill(scenario)
    }

    // Diagnostic only. The current rollback resets the queue and can fail the suffix assertion.
    @Test("Probe a suffix queued behind a failing first fill",
          .enabled(if: FeatureFlags.forkEmptyBlockOnFill && ProcessInfo.processInfo.environment["PINKHA_PROBE_FIRST_FILL"] == "1"))
    func firstFillWithQueuedSuffix() async throws {
        try await exerciseFirstFill(.queued)
    }

    enum FirstFill: Sendable {
        case freshKey, latePeer, undo, queued, peerFilled, restyled, moved, background, newChild
    }

    private func exerciseFirstFill(_ scenario: FirstFill) async throws {
        let original = BlockInformation.empty(id: "original", content: .text(.empty(contentType: .text)))
        let container = InfoContainer()
        container.add(original)
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        document.mockInfoContainer = container
        document.mockPermissions.canEditBlocks = true
        let service = BlockActionServiceMock()
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: service)
        let subjects = FocusSubjectsHolder()
        let cursor = EditorCursorManager(focusSubjectHolder: subjects)
        let models = EditorMainItemModelsHolder()
        let rebinder = BlockForkRebinder(modelsHolder: models, rowIdentityMap: BlockRowIdentityMap(),
            infoContainer: container, focusSubjectHolder: subjects, cursorManager: cursor,
            collectionController: EditorBlockCollectionController(viewInput: nil))
        let handler = makeHandler(document: document, info: original, service: service,
            cursor: cursor, writer: writer, markup: markup, typeAhead: EditorTypeAhead(), rebinder: rebinder)
        let model = TextBlockViewModel(document: document,
            blockInformationProvider: BlockModelInfomationProvider(document: document, info: original),
            actionHandler: handler, cursorManager: cursor, rowIdentity: original.id)
        handler.viewModel = model
        models.items = [.block(model)]
        let row = TextBlockContentView(frame: .zero)
        row.update(with: model.textBlockContentConfiguration())
        let input = row.textView.textView
        let queue = try pendingQueue(handler)
        let first = PausedTextSaves()
        defer {
            first.release()
            service.onReplaceBlock = nil
            withExtendedLifetime((row, rebinder)) {}
        }
        var attempts = [String]()
        var firstID: String?
        service.onSetText = { _, _, _ in Issue.record("Unexpected whole-text write after failed first fill") }
        service.onReplaceBlock = { replacement, target in
            #expect(target == original.id)
            attempts.append(try #require(replacement.textContent?.text))
            if attempts.count == 1 {
                firstID = replacement.id
                try await first.accept(replacement.id)
                if scenario != .undo { throw CancellationError() }
            } else if scenario == .freshKey {
                #expect(replacement.configurationData.parentId == "new-parent")
            }
            return replacement.id
        }
        input.text = "X"
        handler.textBlockActions().textViewDidChangeText(input)
        try await first.wait { first.isPaused }
        let minted = try #require(firstID)
        try #require(minted != original.id && model.info.id == minted && handler.info.id == minted)

        if scenario != .freshKey && scenario != .latePeer {
            let full = "X שָׁלוֹם abc"
            input.text = full
            handler.textBlockActions().textViewDidChangeText(input)
            switch scenario {
            case .undo:
                rebinder.rebindUndoneForks(presentIds: [minted])
                rebinder.rebindUndoneForks(presentIds: [original.id])
            case .peerFilled:
                container.add(original.updated(content: .text(.plain("peer", contentType: .text))))
            case .restyled:
                container.add(original.updated(content: .text(.empty(contentType: .numbered))))
            case .moved:
                container.add(original.updated(metadata: .init(parentId: "other", backgroundColor: .default)))
            case .background:
                container.add(original.updated(backgroundColor: .blue))
            case .newChild:
                container.add(original.updated(childrenIds: ["child"]))
            case .queued, .freshKey, .latePeer:
                break
            }
            first.release()
            try await queue.drain()
            if scenario != .queued {
                #expect(attempts == ["X"])
                #expect(handler.info.id == original.id)
            } else {
                #expect(attempts.map { Array($0.unicodeScalars) } == ["X", full].map { Array($0.unicodeScalars) })
            }
            #expect(!queue.hasPendingChanges)
            return
        }

        // No successor until the failing request and rollback have both finished.
        first.release()
        do {
            try await queue.drain()
            Issue.record("Expected the failed replacement to throw")
        } catch is CancellationError {}
        try #require(model.info.id == original.id && handler.info.id == original.id)
        let next = scenario == .freshKey
            ? original.updated(metadata: .init(parentId: "new-parent", backgroundColor: .default))
            : original.updated(content: .text(.plain("peer", contentType: .text)))
        container.add(next)
        model.rebind(to: next)
        row.update(with: model.textBlockContentConfiguration())
        if scenario == .freshKey {
            input.text = "Y"
            handler.textBlockActions().textViewDidChangeText(input)
            try await queue.drain()
            #expect(attempts == ["X", "Y"])
        } else {
            #expect(input.text == "peer")
            handler.textBlockActions().textViewDidEndEditing(input)
            // With no new submission, drain would rethrow the original failure.
            if queue.hasPendingChanges { try await queue.drain() }
            #expect(attempts == ["X"])
            #expect(container.get(id: original.id) == next)
        }
        #expect(!queue.hasPendingChanges)
    }

    enum Acknowledgement: CaseIterable, Sendable { case normalizedMarks, reorderedMarks, changedText }

    @Test("Live defocus preserves final letters across the preceding acknowledgement", arguments: Acknowledgement.allCases)
    func liveDefocusDuringRunningSave(acknowledgement: Acknowledgement) async throws {
        try await exerciseDefocus(acknowledgement)
    }

    // Diagnostic only. Releasing the last handler can skip the final queued write.
    @Test("Probe row release with the previous save in flight",
          .enabled(if: ProcessInfo.processInfo.environment["PINKHA_PROBE_ROW_RELEASE"] == "1"))
    func releasedRowDuringRunningSave() async throws {
        try await exerciseDefocus(nil)
    }

    private func exerciseDefocus(_ acknowledgement: Acknowledgement?) async throws {
        let block = BlockInformation.empty(id: "leaving", content: .text(.plain("a", contentType: .text)))
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        let container = InfoContainer()
        container.add(block)
        document.mockInfoContainer = container
        document.mockPermissions.canEditBlocks = true
        let service = BlockActionServiceMock()
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: service)
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        var handler: TextBlockActionHandler? = makeHandler(document: document, info: block, service: service,
            cursor: cursor, writer: writer, markup: markup, typeAhead: EditorTypeAhead())
        var model: TextBlockViewModel? = TextBlockViewModel(document: document,
            blockInformationProvider: BlockModelInfomationProvider(document: document, info: block),
            actionHandler: try #require(handler), cursorManager: cursor, rowIdentity: block.id)
        handler?.viewModel = model
        weak var binding = model
        weak var released = handler
        let queue = try pendingQueue(#require(handler))
        let first = PausedTextSaves()
        defer { first.release() }
        var writes = [String]()
        service.onSetText = { context, id, value in
            #expect(context == document.objectId)
            #expect(id == block.id)
            writes.append(value.text)
            _ = LocalEventConverter(infoContainer: container).convert(.setText(blockId: id, text: value))
            if writes.count == 1 {
                try await first.accept(value.text)
                if let acknowledgement {
                    var response = Anytype_Event.Block.Set.Text()
                    response.id = id
                    response.text.value = acknowledgement == .changedText ? "AB" : value.text
                    response.marks.value = value.marks
                    if acknowledgement == .normalizedMarks {
                        // Two adjacent bold runs become one without changing the formatting.
                        let bold = value.marks.marks.filter { $0.type == .bold }
                        try #require(bold.count == 2)
                        var combined = try #require(bold.first)
                        combined.range.from = 0
                        combined.range.to = 2
                        response.marks.value.marks.removeAll { $0.type == .bold }
                        response.marks.value.marks.append(combined)
                    } else if acknowledgement == .reorderedMarks {
                        try #require(value.marks.marks.count >= 2)
                        response.marks.value.marks.reverse()
                    }
                    let converter = MiddlewareEventConverter(infoContainer: container,
                        informationCreator: BlockInformationCreator(validator: BlockValidator(), infoContainer: container),
                        detailsStorage: document.detailsStorage, restrictionsContainer: ObjectRestrictionsContainer())
                    #expect(converter.convert(.blockSetText(response)) == .block(blockId: id))
                    let current = try #require(container.get(id: id)?.textContent)
                    #expect(current.text == response.text.value)
                    #expect(current.marks == response.marks.value)
                }
            }
        }
        let input = UITextView()
        input.text = "ab"
        if let acknowledgement, acknowledgement != .changedText {
            let styled = NSMutableAttributedString(string: "ab")
            let boldLength = acknowledgement == .normalizedMarks ? 2 : 1
            styled.addAttribute(.font, value: UIFont.boldSystemFont(ofSize: 16), range: NSRange(location: 0, length: boldLength))
            styled.addAttribute(.strikethroughStyle, value: 1, range: NSRange(location: 1, length: 1))
            input.attributedText = styled
        }
        handler?.textBlockActions().textViewDidChangeText(input)
        try await first.wait { first.isPaused }
        try #require(container.get(id: block.id)?.textContent?.text == "ab")
        let final = "abc שָׁלוֹם"
        input.text = final
        handler?.textBlockActions().textViewDidChangeText(input)
        try #require(binding != nil)
        handler?.textBlockActions().textViewDidEndEditing(input)
        if acknowledgement == nil {
            model = nil
            handler = nil
            try #require(binding == nil)
        }
        input.text = "reused"
        first.release()
        try await queue.drain()
        if acknowledgement != nil {
            withExtendedLifetime(model) { #expect(binding != nil) }
        } else {
            #expect(released == nil)
        }
        #expect(writes == ["ab", final])
        let saved = try #require(container.get(id: block.id)?.textContent?.text)
        #expect(Array(saved.unicodeScalars) == Array(final.unicodeScalars))
        #expect(!queue.hasPendingChanges)
    }
}
