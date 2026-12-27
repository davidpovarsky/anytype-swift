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
                     typeAhead: EditorTypeAhead, rebinder: BlockForkRebinder? = nil,
                     virtual: (any VirtualTrailingBlockSessionProtocol)? = nil) -> TextBlockActionHandler {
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
            virtualBlockSession: virtual,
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

    enum ForkOutcome: CaseIterable, Sendable {
        case rollback, defocused, teardown, renumbered, displayColor, identicalDefocus
        case undo, deleted, differentRow, peerFilled, restyled, newChild, moved, background
    }

    @Test("A failed replacement keeps newer input only for its restored block", arguments: ForkOutcome.allCases)
    func firstFillWithQueuedSuffix(outcome: ForkOutcome) async throws {
        let original = BlockInformation.empty(id: "original",
            content: .text(.empty(contentType: outcome == .renumbered ? .numbered : .text)))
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
        var rebinder: BlockForkRebinder? = BlockForkRebinder(modelsHolder: models, rowIdentityMap: BlockRowIdentityMap(),
            infoContainer: container, focusSubjectHolder: subjects, cursorManager: cursor,
            collectionController: EditorBlockCollectionController(viewInput: nil))
        var handler: TextBlockActionHandler? = makeHandler(document: document, info: original, service: service,
            cursor: cursor, writer: writer, markup: markup, typeAhead: EditorTypeAhead(), rebinder: rebinder)
        do {
            let owner = try #require(handler)
            let model = TextBlockViewModel(document: document,
                blockInformationProvider: BlockModelInfomationProvider(document: document, info: original),
                actionHandler: owner, cursorManager: cursor, rowIdentity: original.id)
            owner.viewModel = model
            models.items = [.block(model)]
        }
        weak var liveModel = handler?.viewModel
        weak var liveRebinder = rebinder
        weak var liveHandler = handler
        defer {
            service.onReplaceBlock = nil
            models.items = []
        }
        let queue = try pendingQueue(#require(handler))
        let input = UITextView()
        let complete = "שָׁלוֹם abc"
        let first = PausedTextSaves()
        defer { first.release() }
        var firstID: String?
        var targets = [String]()
        var accepted = [String]()
        service.onSetText = { _, _, _ in Issue.record("First fill must preserve the identity fork") }
        service.onReplaceBlock = { replacement, target in
            targets.append(target)
            if targets.count == 1 {
                try #require(replacement.textContent?.text == "ש")
                firstID = replacement.id
                try await first.accept(replacement.id)
                if outcome == .undo { return replacement.id }
                throw CancellationError()
            }
            if outcome == .renumbered { #expect(replacement.textContent?.number == 2) }
            accepted.append(try #require(replacement.textContent?.text))
            return replacement.id
        }
        input.text = "ש"
        handler?.textBlockActions().textViewDidChangeText(input)
        try await first.wait { first.isPaused }
        let replacementID = try #require(handler?.info.id)
        try #require(replacementID == firstID && replacementID != original.id)
        try #require(liveModel?.info.id == replacementID)
        if outcome != .identicalDefocus {
            input.text = complete
            handler?.textBlockActions().textViewDidChangeText(input)
        }
        switch outcome {
        case .undo:
            rebinder?.rebindUndoneForks(presentIds: [replacementID])
            rebinder?.rebindUndoneForks(presentIds: [original.id])
        case .deleted:
            container.remove(id: original.id)
        case .peerFilled:
            container.add(original.updated(content: .text(.plain("peer", contentType: .text))))
        case .restyled:
            container.add(original.updated(content: .text(.empty(contentType: .numbered))))
        case .moved:
            container.add(original.updated(metadata: .init(parentId: "other", backgroundColor: .default)))
        case .background:
            container.add(original.updated(backgroundColor: .blue))
        case .displayColor:
            container.add(original.updated(metadata: .init(backgroundColor: nil)))
        case .newChild:
            container.add(original.updated(childrenIds: ["child"]))
        case .differentRow:
            let other = BlockInformation.empty(id: "other", content: .text(.empty(contentType: .text)))
            container.add(other)
            liveModel?.rebind(to: other)
            handler?.info = other
            models.updateMappings()
        case .renumbered:
            let content = try #require(original.textContent)
            container.add(original.updated(content: .text(content.updated(number: 2))))
        case .defocused, .teardown, .identicalDefocus:
            handler?.textBlockActions().textViewDidEndEditing(input)
            if outcome == .teardown {
                models.items = []
                rebinder = nil
                handler = nil
                try #require(liveModel == nil && liveRebinder == nil)
            }
        case .rollback:
            break
        }
        first.release()
        try await queue.drain()
        withExtendedLifetime((handler, rebinder)) {}
        if outcome == .teardown { #expect(liveHandler == nil) }
        if [.rollback, .defocused, .teardown, .renumbered, .displayColor].contains(outcome) {
            #expect(targets == [original.id, original.id])
            #expect(accepted.map { Array($0.unicodeScalars) } == [Array(complete.unicodeScalars)])
        } else {
            #expect(targets == [original.id])
            #expect(accepted.isEmpty)
            if outcome == .undo { #expect(handler?.info.id == original.id) }
            if outcome == .differentRow { #expect(handler?.info.id == "other") }
        }
        #expect(queue.hasPendingChanges == (outcome == .identicalDefocus))
    }

    enum Departure: CaseIterable, Sendable {
        case released, afterAcknowledgement, deleted, rebound, closed, locked, readOnly, preview
        case peer, undo, undoWithoutSuffix, merged, marks, changedKind, reorderedMarks
        case liveNormalizedMarks, liveReorderedMarks, liveChangedText
    }

    @Test("Defocus follows the row lifetime at dispatch, after the previous acknowledgement", arguments: Departure.allCases)
    func defocusDuringRunningSave(departure: Departure) async throws {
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
        let live = [.liveNormalizedMarks, .liveReorderedMarks, .liveChangedText].contains(departure)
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
                if live {
                    var response = Anytype_Event.Block.Set.Text()
                    response.id = id
                    response.text.value = departure == .liveChangedText ? "AB" : value.text
                    response.marks.value = value.marks
                    if departure == .liveNormalizedMarks {
                        // Two adjacent bold runs become one without changing the formatting.
                        let bold = value.marks.marks.filter { $0.type == .bold }
                        try #require(bold.count == 2)
                        var combined = try #require(bold.first)
                        combined.range.from = 0
                        combined.range.to = 2
                        response.marks.value.marks.removeAll { $0.type == .bold }
                        response.marks.value.marks.append(combined)
                    } else if departure == .liveReorderedMarks {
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
        if [.reorderedMarks, .liveReorderedMarks, .liveNormalizedMarks].contains(departure) {
            let styled = NSMutableAttributedString(string: "ab")
            let boldLength = departure == .liveNormalizedMarks ? 2 : 1
            styled.addAttribute(.font, value: UIFont.boldSystemFont(ofSize: 16), range: NSRange(location: 0, length: boldLength))
            styled.addAttribute(.strikethroughStyle, value: 1, range: NSRange(location: 1, length: 1))
            input.attributedText = styled
        }
        handler?.textBlockActions().textViewDidChangeText(input)
        try await first.wait { first.isPaused }
        try #require(container.get(id: block.id)?.textContent?.text == "ab")
        if departure == .afterAcknowledgement {
            // No reconfiguration has updated handler.info. Defocus will coalesce the next edit.
            first.release()
            try await queue.drain()
        }
        if departure != .undoWithoutSuffix {
            input.text = "abc שָׁלוֹם"
            handler?.textBlockActions().textViewDidChangeText(input)
        }
        try #require(binding != nil)
        handler?.textBlockActions().textViewDidEndEditing(input)
        if !live {
            // Release only after enqueue. Keep the handler alive in every negative control.
            model = nil
            try #require(binding == nil)
        }
        switch departure {
        case .deleted:
            container.remove(id: block.id)
        case .rebound:
            let other = BlockInformation.empty(id: "other", content: .text(.plain("other", contentType: .text)))
            container.add(other)
            handler?.info = other
        case .closed:
            document.mockIsOpened = false
        case .locked:
            document.mockIsLocked = true
        case .readOnly:
            document.mockPermissions.canEditBlocks = false
        case .preview:
            document.mockMode = .preview
        case .peer, .merged:
            let text = departure == .peer ? "peer" : "ab-B"
            let changed = block.updated(content: .text(.plain(text, contentType: .text)))
            container.add(changed)
            handler?.info = changed
        case .undo, .undoWithoutSuffix:
            container.add(block)
        case .marks:
            var marked = BlockText.plain("ab", contentType: .text)
            var mark = Anytype_Model_Block.Content.Text.Mark()
            mark.type = .bold
            mark.range.to = 2
            marked.marks.marks = [mark]
            container.add(block.updated(content: .text(marked)))
        case .reorderedMarks:
            var content = try #require(container.get(id: block.id)?.textContent)
            try #require(content.marks.marks.count >= 2)
            content.marks.marks.reverse()
            container.add(block.updated(content: .text(content)))
        case .changedKind:
            container.add(block.updated(content: .text(.plain("ab", contentType: .numbered))))
        case .released, .afterAcknowledgement:
            handler = nil
        case .liveNormalizedMarks, .liveReorderedMarks, .liveChangedText:
            break
        }
        let beforeRelease = container.get(id: block.id)
        input.text = "reused"
        first.release()
        try await queue.drain()
        if live { withExtendedLifetime(model) { #expect(binding != nil) } }
        model = nil
        if live || [.released, .afterAcknowledgement, .reorderedMarks].contains(departure) {
            handler = nil
            #expect(writes == ["ab", "abc שָׁלוֹם"])
            let saved = try #require(container.get(id: block.id)?.textContent?.text)
            #expect(Array(saved.unicodeScalars) == Array("abc שָׁלוֹם".unicodeScalars))
            #expect(!queue.hasPendingChanges)
        } else {
            #expect(writes == ["ab"])
            #expect(container.get(id: block.id) == beforeRelease)
            #expect(queue.hasPendingChanges)
            withExtendedLifetime(handler) { #expect(released != nil) }
            handler = nil
        }
        #expect(released == nil)
    }

    @Test("Defocus creates the still virtual row even after its placeholder was removed", arguments: [false, true])
    func virtualDefocus(removed: Bool) async throws {
        let block = BlockInformation.empty(id: "virtual", content: .text(.empty(contentType: .text)))
        let document = MockBaseDocument(objectId: UUID().uuidString, details: nil)
        let container = InfoContainer()
        container.add(block)
        document.mockInfoContainer = container
        document.mockPermissions.canEditBlocks = true
        let service = BlockActionServiceMock()
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: service)
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let session = VirtualCommit()
        var handler: TextBlockActionHandler? = makeHandler(document: document, info: block, service: service,
            cursor: cursor, writer: writer, markup: markup, typeAhead: EditorTypeAhead(), virtual: session)
        let queue = try pendingQueue(#require(handler))
        let input = UITextView()
        input.text = "שָׁלוֹם"
        handler?.textBlockActions().textViewDidEndEditing(input)
        if removed { container.remove(id: block.id) }
        handler = nil
        try await queue.drain()
        #expect(session.creations == ["שָׁלוֹם"])
        #expect(!queue.hasPendingChanges)
    }
}

@MainActor
private final class VirtualCommit: VirtualTrailingBlockSessionProtocol {
    let blockId = "virtual"
    var creations = [String]()
    var isMaterialized: Bool { !creations.isEmpty }
    var isMaterializing: Bool { false }
    func dismiss() {}
    func dismissAndFocusPreviousBlock() {}
    func materialize(carrying content: BlockText) async throws -> VirtualTrailingBlockMaterialization {
        creations.append(content.text)
        return VirtualTrailingBlockMaterialization(info: .empty(id: blockId, content: .text(content)), contentCarried: true)
    }
}
