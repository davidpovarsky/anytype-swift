#if DEBUG && targetEnvironment(simulator) && PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import AnytypeCore
import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import UIKit
import XCTest
@testable import Anytype

/// Types and saves at the same time against the ACTUAL Heart, in a disposable local
/// account. The ordinary typing route has no owner, so nothing orders it against the
/// study board and footnote saves; this is the proof that neither side loses anything.
/// Run on a simulator without an account: TEST_RUNNER_PINKHA_DISPOSABLE_HEART=1.
@MainActor
final class EditorOrdinaryConcurrentSaveTests: XCTestCase {
    private static let keystrokes = 200
    private static let saves = 25

    func testTypingWhileSavingLosesNothing() async throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_DISPOSABLE_HEART"] == "1",
                          "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let page = try await makeDisposablePage()
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        state.model.viewDidLoad()
        let document = state.model.document
        try await wait("owner") { state.model.pinkhaOriginalWriteOwner != nil && document.permissions.canEditBlocks }
        let owner = try XCTUnwrap(state.model.pinkhaOriginalWriteOwner)
        XCTAssertTrue(owner.isReadOnly)
        let typing = BlockActionHandler(
            document: document, markupChanger: BlockMarkupChanger(),
            service: BlockActionService(
                documentId: page.objectId, modelsHolder: EditorMainItemModelsHolder(),
                cursorManager: EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())))
        let typed = try await addBlock("start", to: page)
        let anchored = try await addBlock("before word after", to: page)
        try await wait("blocks") {
            document.infoContainer.get(id: typed) != nil && document.infoContainer.get(id: anchored) != nil
        }
        let store = AnytypePinkhaResearchMetadataStore(document: document, writeOwner: owner)
        let research = try PinkhaResearchRepository(spaceID: page.spaceId, objectID: page.objectId, store: store,
                                                    associations: AnytypeTorahAssociationRepository())

        // 1. Only the named saves write, and only through their own calls.
        await assertRefused { try await owner.performMutation(contextId: page.objectId) {} }
        await assertRefused {
            // Naming an edition uses this same store directly, outside any save.
            try await store.compareAndSet(blockID: page.objectId, key: "pinkha.authoring.test.v1",
                                          expected: nil, replacement: "x")
        }
        for save in EditorDocumentAuthoringSave.allCases {
            await assertRefused {
                try await owner.performAuthoringSave(save, contextId: page.objectId) {
                    _ = try await ClientCommands.blockTextSetText(.with {
                        $0.contextID = page.objectId
                        $0.blockID = typed
                        $0.text = "overwritten"
                    }).invoke()
                }
            }
        }

        try await verifyExportNextToTyping(document: document, owner: owner, typing: typing, typed: typed)

        // 2. Questions on the very block that is being typed in.
        var questions = Set<UUID>()
        var savesDuringTyping = 0
        var isTyping = true
        let typingRun = Task { @MainActor in
            defer { isTyping = false }
            for index in 1...Self.keystrokes {
                try await typing.changeText(
                    NSAttributedString(string: Self.line(index)).sendable(), blockId: typed)
            }
        }
        // 3. A footnote mark on text that moves underneath it must fail or land, never revert text.
        let markRun = Task { @MainActor in
            var landed = 0
            for _ in 0..<10 {
                if await self.mark(typed, in: page, owner: owner) { landed += 1 }
            }
            return landed
        }
        for index in 0..<Self.saves {
            let question = try PinkhaOpenQuestion(
                spaceID: page.spaceId, objectID: page.objectId,
                blockID: index.isMultiple(of: 2) ? typed : anchored, text: "קושיה \(index)")
            try await owner.performAuthoringSave(.studyBoard, contextId: page.objectId) {
                try await research.addQuestion(question)
            }
            questions.insert(question.id)
            if isTyping { savesDuringTyping += 1 }
        }
        try await typingRun.value
        let marksDuringTyping = await markRun.value
        XCTAssertGreaterThan(savesDuringTyping, 0, "Nothing overlapped, so this run proves nothing")

        // 4. A complete footnote on still text.
        let landed = await mark(anchored, in: page, owner: owner)
        XCTAssertTrue(landed)
        let note = try await owner.performAuthoringSave(.footnote, contextId: page.objectId) {
            try await Container.shared.blockService().add(
                contextId: page.objectId, targetId: typed,
                info: .empty(content: .text(.plain("הערה", contentType: .text))), position: .bottom)
        }
        try await verify(page, typed: typed, anchored: anchored, note: note, questions: questions, research: research)

        // 5. The same after closing and opening the document again.
        try await document.close()
        // A closed document object never opens again, and the provider still caches this one.
        // A relaunched app starts with an empty cache, so the test must too.
        Container.shared.documentsProvider.reset()
        Container.shared.openedDocumentProvider.reset()
        let reopened = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        reopened.model.viewDidLoad()
        XCTAssertFalse(reopened.model.document === document)
        try await wait("reopened owner") { reopened.model.pinkhaOriginalWriteOwner != nil }
        let secondStore = AnytypePinkhaResearchMetadataStore(
            document: reopened.model.document, writeOwner: reopened.model.pinkhaOriginalWriteOwner)
        let second = try PinkhaResearchRepository(spaceID: page.spaceId, objectID: page.objectId, store: secondStore,
                                                  associations: AnytypeTorahAssociationRepository())
        try await verify(page, typed: typed, anchored: anchored, note: note, questions: questions, research: second)
        print("CONCURRENT_SAVE_DONE keystrokes=\(Self.keystrokes) questions=\(questions.count) "
              + "savesDuringTyping=\(savesDuringTyping) marksLandedDuringTyping=\(marksDuringTyping)")
        try await verifyChapterMoves(spaceID: page.spaceId)
        try await reopened.model.document.close()
        _ = try await ClientCommands.accountStop(.with { $0.removeData = true }).invoke()
    }

    // Diagnostic only. The destination save can race the merge. Run separately on a blank simulator.
    func testBackspaceWhilePreviousBlockIsSaving() async throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_PROBE_BACKSPACE"] == "1",
                          "Opt in to the Backspace overwrite probe")
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_DISPOSABLE_HEART"] == "1",
                          "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let page = try await makeDisposablePage(registerCleanup: true)
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        let document = state.model.document
        addTeardownBlock { try await document.close() }
        state.model.viewDidLoad()
        try await wait("open") { document.isOpened && document.permissions.canEditBlocks }
        var checks = [MergeCheck]()
        for schedule in MergeSchedule.allCases {
            checks.append(try await verifyBackspace(page: page, document: document, schedule: schedule))
        }

        // Heart can buffer SetText until close. An immediate Show can still show the earlier merge.
        try await document.close()
        XCTAssertFalse(document.isOpened)
        Container.shared.documentsProvider.reset()
        Container.shared.openedDocumentProvider.reset()
        let reopened = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        let fresh = reopened.model.document
        addTeardownBlock { try await fresh.close() }
        XCTAssertFalse(fresh === document)
        reopened.model.viewDidLoad()
        try await wait("fresh document") { fresh.isOpened && reopened.model.pinkhaOriginalWriteOwner != nil }
        let after = try await nativeBlocks(page)
        for check in checks {
            XCTAssertNil(after[check.b])
            XCTAssertNil(fresh.infoContainer.get(id: check.b))
            let saved = try XCTUnwrap(after[check.a]?.text.text)
            let loaded = try XCTUnwrap(fresh.infoContainer.get(id: check.a)?.textContent?.text)
            XCTAssertEqual(Array(saved.unicodeScalars), check.expected, "Heart after reopen, \(check.schedule)")
            XCTAssertEqual(Array(loaded.unicodeScalars), check.expected, "Fresh editor, \(check.schedule)")
        }
        try await fresh.close()
    }

    private enum MergeSchedule: CaseIterable { case running, queued, queuedWithoutDefocus }

    private struct MergeCheck {
        let schedule: MergeSchedule
        let a: String
        let b: String
        let expected: [Unicode.Scalar]
    }

    private func verifyBackspace(page: EditorPageObject, document: any BaseDocumentProtocol,
                                 schedule: MergeSchedule) async throws -> MergeCheck {
        let queued = schedule != .running
        let right = "B-שָׁלוֹם"
        let latest = "A-עִבְרִית"
        let a = try await addBlock("A", to: page)
        let b = try await addBlock(right, to: page, after: a)
        let next = try await addBlock("next", to: page, after: b)
        let container = document.infoContainer
        try await wait("three rows") { [a, b, next].allSatisfy { container.get(id: $0) != nil } }
        let left = try XCTUnwrap(container.get(id: a))
        let source = try XCTUnwrap(container.get(id: b))
        let parent = try XCTUnwrap(source.configurationData.parentId)
        let siblings = container.children(of: parent).map(\.id)
        let start = try XCTUnwrap(siblings.firstIndex(of: a))
        XCTAssertEqual(Array(siblings.dropFirst(start).prefix(3)), [a, b, next])

        let models = EditorMainItemModelsHolder()
        let cursor = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let native = BlockActionService(documentId: page.objectId, modelsHolder: models, cursorManager: cursor)
        let delayed = BlockActionServiceMock()
        let markup = BlockMarkupChanger()
        let writer = BlockActionHandler(document: document, markupChanger: markup, service: delayed)
        let typeAhead = EditorTypeAhead()
        func row(_ info: BlockInformation) -> (TextBlockViewModel, TextBlockActionHandler) {
            let handler = EditorFastTypingTests().makeHandler(document: document, info: info, service: delayed,
                cursor: cursor, writer: writer, markup: markup, typeAhead: typeAhead)
            let model = TextBlockViewModel(document: document,
                blockInformationProvider: BlockModelInfomationProvider(document: document, info: info),
                actionHandler: handler, cursorManager: cursor, rowIdentity: info.id)
            handler.viewModel = model
            return (model, handler)
        }
        let (modelA, handlerA) = row(left)
        let (modelB, _) = row(source)
        models.items = [.block(modelA), .block(modelB)]
        let first = PausedTextSaves()
        defer {
            first.release()
            withExtendedLifetime(models) {}
        }
        var submitted = [String]()
        delayed.onSetText = { context, id, value in
            XCTAssertEqual(context, page.objectId)
            XCTAssertEqual(id, a)
            submitted.append(value.text)
            if submitted.count == 1 && !queued { try await first.accept(value.text) }
            try await native.setText(contextId: context, blockId: id, middlewareString: value)
            if submitted.count == 1 && queued { try await first.accept(value.text) }
        }
        let queue = try EditorFastTypingTests().pendingQueue(handlerA)
        addTeardownBlock {
            await first.release()
            try await queue.drain()
        }
        let input = UITextView()
        input.text = queued ? "A-prefix" : latest
        handlerA.textBlockActions().textViewDidChangeText(input)
        try await wait("held A save") { first.isPaused }
        if queued {
            input.text = latest
            handlerA.textBlockActions().textViewDidChangeText(input)
        }
        // Compare the queued write with and without a superseding defocus submission.
        if schedule != .queuedWithoutDefocus { handlerA.textBlockActions().textViewDidEndEditing(input) }
        let keyboard = KeyboardActionHandler(documentId: page.objectId, spaceId: page.spaceId, service: native,
            toggleStorage: .shared, container: container, modelsHolder: models,
            editorCollectionController: EditorBlockCollectionController(viewInput: nil))
        let second = UITextView()
        second.text = right
        second.selectedRange = NSRange(location: 0, length: 0)
        try await keyboard.handle(info: source, textView: second, action: .delete)
        let merged = try await nativeBlocks(page)
        XCTAssertNil(merged[b])
        let before = try XCTUnwrap(merged[a]?.text.text)
        let prior = queued ? "A-prefix" : "A"
        XCTAssertTrue(before.hasPrefix(prior) && before.hasSuffix(right), "Check the merge before releasing A")
        try await wait("merge visible before releasing A") {
            container.get(id: b) == nil && container.get(id: a)?.textContent?.text == before
        }
        XCTAssertTrue(first.isPaused && handlerA.hasPendingTextChanges)
        first.release()
        try await queue.drain()
        XCTAssertFalse(queue.hasPendingChanges, "Unsettled A after drain, \(schedule)")
        XCTAssertEqual(submitted.last, latest, "Latest A never submitted, \(schedule), dirty = \(queue.hasPendingChanges)")
        let expected = Array(latest.unicodeScalars) + before.unicodeScalars.dropFirst(prior.unicodeScalars.count)
        return MergeCheck(schedule: schedule, a: a, b: b, expected: expected)
    }

    func testQueuedUpperTextSurvivesBackspaceReopenUndoAndRedo() async throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_DISPOSABLE_HEART"] == "1",
                          "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let page = try await makeDisposablePage(registerCleanup: true)
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        let document = state.model.document
        addTeardownBlock { try await document.close() }
        state.model.viewDidLoad()
        try await wait("open") { document.isOpened && document.permissions.canEditBlocks }
        let latest = "עִבְרִית", right = "שָׁלוֹם"
        let a = try await addBlock("A", to: page)
        let b = try await addBlock(right, to: page, after: a)
        let next = try await addBlock("next", to: page, after: b)
        let container = document.infoContainer
        try await wait("rows") { [a, b, next].allSatisfy { container.get(id: $0) != nil } }
        let rows = try MergeRows(document: document, upper: XCTUnwrap(container.get(id: a)),
                                 lower: XCTUnwrap(container.get(id: b)), nativeMerge: true)
        let queue = try EditorFastTypingTests().pendingQueue(rows.a)
        addTeardownBlock {
            await rows.gate.release()
            try await queue.drain()
            await rows.close()
        }
        var writes = [String]()
        rows.service.onSetText = { [unowned rows] context, id, value in
            XCTAssertEqual(id, a)
            XCTAssertNotNil(container.get(id: b), "Upper save after Merge")
            writes.append(value.text)
            try await rows.native.setText(contextId: context, blockId: id, middlewareString: value)
            if writes.count == 1 { try await rows.gate.accept(value.text) }
        }
        rows.typeUpper("prefix")
        try await rows.gate.wait { rows.gate.isPaused }
        rows.typeUpper(latest)
        rows.backspace()
        try await Task.sleep(for: .milliseconds(80))
        let held = try await nativeBlocks(page)
        XCTAssertNotNil(held[b])
        XCTAssertTrue(queue.hasPendingChanges)
        rows.gate.release()
        try await rows.settle()
        try await queue.drain()
        XCTAssertEqual(writes, ["prefix", latest])
        XCTAssertFalse(queue.hasPendingChanges)
        try await rows.gate.wait { container.get(id: b) == nil }
        rows.close()
        try await document.close()
        Container.shared.documentsProvider.reset()
        Container.shared.openedDocumentProvider.reset()
        let reopened = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        let fresh = reopened.model.document
        addTeardownBlock { try await fresh.close() }
        XCTAssertFalse(fresh === document)
        reopened.model.viewDidLoad()
        try await wait("fresh rows") { fresh.isOpened && fresh.infoContainer.get(id: a) != nil }

        func check(joined: Bool, line: UInt = #line) async throws {
            let native = try await nativeBlocks(page)
            let expected = Array((joined ? latest + right : latest).unicodeScalars)
            let saved = try XCTUnwrap(native[a]?.text.text, line: line)
            let loaded = try XCTUnwrap(fresh.infoContainer.get(id: a)?.textContent?.text, line: line)
            XCTAssertEqual(Array(saved.unicodeScalars), expected, line: line)
            XCTAssertEqual(Array(loaded.unicodeScalars), expected, line: line)
            if joined {
                XCTAssertNil(native[b], line: line)
                XCTAssertNil(fresh.infoContainer.get(id: b), line: line)
            } else {
                let split = try XCTUnwrap(native[b]?.text.text, line: line)
                let restored = try XCTUnwrap(fresh.infoContainer.get(id: b)?.textContent?.text, line: line)
                XCTAssertEqual(Array(split.unicodeScalars), Array(right.unicodeScalars), line: line)
                XCTAssertEqual(Array(restored.unicodeScalars), Array(right.unicodeScalars), line: line)
            }
        }
        try await check(joined: true)
        _ = try await ClientCommands.objectUndo(.with { $0.contextID = page.objectId }).invoke()
        try await wait("undo split") { fresh.infoContainer.get(id: b) != nil }
        try await check(joined: false)
        _ = try await ClientCommands.objectRedo(.with { $0.contextID = page.objectId }).invoke()
        try await wait("redo merge") { fresh.infoContainer.get(id: b) == nil }
        try await check(joined: true)
    }

    /// The engine moves the sources of a quote with its text: split, undo, merge, cut and paste, copy.
    func testSourceFollowsItsQuoteThroughSplitMergeAndPaste() async throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_DISPOSABLE_HEART"] == "1",
                          "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let page = try await makeDisposablePage(registerCleanup: true)
        _ = try await Container.shared.pinkhaBootstrapService().bootstrapSpace(spaceId: page.spaceId)
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        let document = state.model.document
        addTeardownBlock { try await document.close() }
        state.model.viewDidLoad()
        try await wait("open") { document.isOpened && document.permissions.canEditBlocks }
        let container = document.infoContainer
        let quote = try await addBlock("בראשית ברא", to: page)
        let plain = try await addBlock("plain", to: page, after: quote)
        let repository = AnytypeTorahAssociationRepository()
        for (id, block, reference) in [("first", quote, "Genesis 1:1"), ("second", plain, "Exodus 3:2")] {
            _ = try await repository.addAssociation(
                TorahAssociationItem(id: id, kind: .ref, role: .sourceQuote, providerID: "sefaria",
                                     externalID: reference, canonicalKey: reference, labelHe: "מקור", labelEn: reference,
                                     rawInput: reference, providerPayload: nil, customMetadata: nil),
                target: .block(objectId: page.objectId, blockId: block), spaceId: page.spaceId)
        }
        func check(_ block: String, _ expected: [String], line: UInt = #line) async throws {
            let items = try await repository.listBlockAssociations(
                objectId: page.objectId, blockId: block, spaceId: page.spaceId)
            XCTAssertEqual(items.map(\.canonicalKey).sorted(), expected, line: line)
        }
        let text = Container.shared.textService(), pasteboard = Container.shared.pasteboardMiddleService()

        let tail = try await text.split(contextId: page.objectId, blockId: quote,
                                        range: NSRange(location: 6, length: 0), style: .text, mode: .bottom)
        XCTAssertNotEqual(tail, quote)
        try await check(quote, ["Genesis 1:1"])
        try await check(tail, ["Genesis 1:1"])
        _ = try await ClientCommands.objectUndo(.with { $0.contextID = page.objectId }).invoke()
        try await check(quote, ["Genesis 1:1"])
        _ = try await ClientCommands.objectRedo(.with { $0.contextID = page.objectId }).invoke()
        try await check(tail, ["Genesis 1:1"])

        try await text.merge(contextId: page.objectId, firstBlockId: quote, secondBlockId: tail)
        try await check(quote, ["Genesis 1:1"])
        try await text.merge(contextId: page.objectId, firstBlockId: quote, secondBlockId: plain)
        try await check(quote, ["Exodus 3:2", "Genesis 1:1"])

        for cut in [false, true] {
            // Pasting over a selected paragraph replaces it.
            let target = try await addBlock("target", to: page, after: quote)
            try await wait("merged") { container.get(id: plain) == nil && container.get(id: target) != nil }
            let info = try XCTUnwrap(container.get(id: quote))
            let whole = NSRange(location: 0, length: 0)
            let copied = cut
                ? try await pasteboard.cut(blockInformations: [info], objectId: page.objectId, selectedTextRange: whole)
                : try await pasteboard.copy(blockInformations: [info], objectId: page.objectId, selectedTextRange: whole)
            let slot = try XCTUnwrap(copied?.blockSlot)
            let pasted = try await pasteboard.pasteBlock(slot, objectId: page.objectId, context: .selected(blockIds: [target]))
            let copy = try XCTUnwrap(pasted.blockIds.first)
            XCTAssertNotEqual(copy, quote)
            try await check(copy, ["Exodus 3:2", "Genesis 1:1"])
            if !cut { try await check(quote, ["Exodus 3:2", "Genesis 1:1"]) }
        }
    }

    // MARK: - Steps

    /// An export started right after typing, or during it, holds a whole saved text or is refused.
    private func verifyExportNextToTyping(document: any BaseDocumentProtocol, owner: EditorDocumentWriteOwner,
                                          typing: BlockActionHandler, typed: String) async throws {
        var refused = 0, previous = "start"
        for index in 1...20 {
            let next = "ייצוא " + Self.line(index)
            let edit = Task { @MainActor in
                try await typing.changeText(NSAttributedString(string: next).sendable(), blockId: typed)
            }
            do {
                let during = try await PinkhaNativeExportSnapshot.capture(document: document, nativeOwner: owner)
                let text = during.blocks.first { $0.id == typed }?.text.text
                XCTAssertTrue(text == previous || text == next, "Exported text that was never typed")
            } catch PinkhaNativeExportSnapshot.Failure.changedDocument { refused += 1 }
            try await edit.value
            try await wait("typed text on screen") { document.infoContainer.get(id: typed)?.textContent?.text == next }
            let after = try await PinkhaNativeExportSnapshot.whenSaved {
                try await PinkhaNativeExportSnapshot.capture(document: document, nativeOwner: owner)
            }
            XCTAssertEqual(after.blocks.first { $0.id == typed }?.text.text, next)
            previous = next
        }
        print("EXPORT_NEXT_TO_TYPING_DONE refusedWhileTyping=\(refused)")
    }

    /// Moves whole chapters of a page long enough for Heart to split into groups, with the same
    /// computation and handler as the sidebar. Nothing may be lost, reordered or left behind.
    private func verifyChapterMoves(spaceID: String) async throws {
        let created = try await Container.shared.objectActionsService().createObject(
            name: "Chapters", typeUniqueKey: .page, shouldDeleteEmptyObject: false, shouldSelectType: false,
            shouldSelectTemplate: false, spaceId: spaceID, origin: .none, templateId: nil)
        let page = EditorPageObject(objectId: created.id, spaceId: spaceID)
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        state.model.viewDidLoad()
        let document = state.model.document
        try await wait("chapters page") { document.isOpened && document.permissions.canEditBlocks }
        // Three chapters; every one ends in an EMPTY row, which Heart could treat as replaceable.
        let rows = (1...3).flatMap { chapter in
            ["#\(chapter)"] + (1...25).map { "\(chapter).\($0)" } + [""]
        }
        var target = "header"
        var ids: [String] = []
        for row in rows {
            let block = Anytype_Model_Block.with {
                $0.restrictions = .init()
                $0.text = .with { $0.text = row; $0.style = row.hasPrefix("#") ? .header1 : .paragraph }
            }
            target = try await ClientCommands.blockCreate(.with {
                $0.contextID = page.objectId; $0.targetID = target; $0.position = .bottom; $0.block = block
            }).invoke().blockID
            ids.append(target)
        }
        let first = ids[0], second = ids[27], third = ids[54]
        let chapters = [Array(ids[0..<27]), Array(ids[27..<54]), Array(ids[54..<81])]
        func order() throws -> [String] {
            let known = Set(ids)
            return try PinkhaNativeBlockTraversal(rootID: document.objectId, container: document.infoContainer)
                .orderedBlocks.map(\.id).filter { known.contains($0) }
        }
        func step(_ placement: PinkhaNativeHeadingChapter.Placement, _ heading: String,
                  expected: [Int], line: UInt = #line) async throws {
            let move = try XCTUnwrap(PinkhaNativeHeadingChapter.move(placement, of: heading, in: .init(
                rootID: document.objectId, container: document.infoContainer)), line: line)
            let handler = try XCTUnwrap(state.model.actionHandler as? any EditorOrdinaryBlockMoving, line: line)
            XCTAssertFalse(handler.usesCapturedRichCommands)
            try await handler.moveBlocks(move.blockIDs, targetID: move.targetID, position: move.position)
            let wanted = expected.flatMap { chapters[$0] }
            try await wait("move at line \(line)") { (try? order()) == wanted }
        }
        try await wait("chapters") { (try? order()) == ids }
        let native = try await nativeBlocks(page)
        print("CONCURRENT_SAVE_GROUPS \(native.values.filter { $0.layout.style == .div && $0.childrenIds.count > 0 }.count)")
        try await step(.down, first, expected: [1, 0, 2])
        try await step(.up, third, expected: [1, 2, 0])
        try await step(.after(first), second, expected: [2, 0, 1])
        try await step(.before(third), second, expected: [1, 2, 0])
        let texts = try await nativeBlocks(page)
        XCTAssertEqual(ids.map { texts[$0]?.text.text }, rows)
        // Each move is one step back for the learner.
        _ = try await ClientCommands.objectUndo(.with { $0.contextID = page.objectId }).invoke()
        try await wait("undo") { (try? order()) == [2, 0, 1].flatMap { chapters[$0] } }
        try await document.close()
        print("CONCURRENT_SAVE_CHAPTERS_DONE rows=\(rows.count)")
    }

    private static func line(_ index: Int) -> String {
        "הקלדה \(index) " + String(repeating: "א", count: index % 40)
    }

    private func verify(_ page: EditorPageObject, typed: String, anchored: String, note: String,
                        questions: Set<UUID>, research: PinkhaResearchRepository) async throws {
        let blocks = try await nativeBlocks(page)
        XCTAssertEqual(blocks[typed]?.text.text, Self.line(Self.keystrokes))
        XCTAssertEqual(blocks[anchored]?.text.text, "before word after")
        XCTAssertEqual(blocks[anchored]?.text.marks.marks.filter { $0.type == .link }.count, 1)
        XCTAssertEqual(blocks[note]?.text.text, "הערה")
        let saved = try await research.questions()
        XCTAssertEqual(Set(saved.map(\.id)), questions)
        XCTAssertEqual(saved.count, Self.saves)
    }

    /// Marks the first word of the block's current native text; false means it was refused.
    private func mark(_ blockID: String, in page: EditorPageObject, owner: EditorDocumentWriteOwner) async -> Bool {
        do {
            let text = try await nativeBlocks(page)[blockID]?.text.text ?? ""
            let word = (text as NSString).range(of: String(text.prefix { $0 != " " }))
            let anchor = try PinkhaSemanticTextAnchor(spaceID: page.spaceId, objectID: page.objectId)
            let lease = try PinkhaNativeReadLifetime.shared.lease(forOpenedSpaceID: page.spaceId)
            let service = AnytypeHeartSemanticAnchorService()
            try await owner.performAuthoringSave(.footnote, contextId: page.objectId) { @MainActor in
                let pending = try await service.prepareVisibleSelection(
                    anchor: anchor, blockID: blockID, visibleText: text, selection: word, lease: lease)
                _ = try await service.apply(pending)
            }
            return true
        } catch {
            print("CONCURRENT_SAVE_MARK_REFUSED \(error)")
            return false
        }
    }

    private func makeDisposablePage(registerCleanup: Bool = false) async throws -> EditorPageObject {
        Container.shared.serverConfigurationStorage().setupCurrentConfiguration(config: .localOnly)
        let auth = Container.shared.authService()
        let mnemonic = try await auth.createWallet()
        try Container.shared.seedService().saveSeed(mnemonic)
        _ = try await auth.createAccount(name: "Concurrent save", iconOption: 1, imagePath: "")
        if registerCleanup {
            // Registered first so document teardown runs before account removal even on a thrown check.
            addTeardownBlock {
                _ = try await ClientCommands.accountStop(.with { $0.removeData = true }).invoke()
            }
        }
        let spaceID = try await Container.shared.workspaceService().createSpace(
            name: "Concurrent save", iconOption: 1, accessType: .private,
            useCase: .none, withChat: false, spaceType: .regular).spaceID
        _ = try await Container.shared.activeSpaceManager().setActiveSpace(spaceId: spaceID)
        _ = try await ClientCommands.workspaceOpen(.with { $0.spaceID = spaceID }).invoke()
        let page = try await Container.shared.objectActionsService().createObject(
            name: "Trial", typeUniqueKey: .page, shouldDeleteEmptyObject: false, shouldSelectType: false,
            shouldSelectTemplate: false, spaceId: spaceID, origin: .none, templateId: nil)
        return EditorPageObject(objectId: page.id, spaceId: spaceID)
    }

    private func addBlock(_ value: String, to page: EditorPageObject, after target: String = "header") async throws -> String {
        let block = Anytype_Model_Block.with {
            $0.restrictions = .init()
            $0.text = .with {
                $0.text = value
                $0.style = .paragraph
            }
        }
        return try await ClientCommands.blockCreate(.with {
            $0.contextID = page.objectId
            $0.targetID = target
            $0.position = .bottom
            $0.block = block
        }).invoke().blockID
    }

    private func nativeBlocks(_ page: EditorPageObject) async throws -> [String: Anytype_Model_Block] {
        let view = try await ClientCommands.objectShow(.with {
            $0.contextID = page.objectId
            $0.objectID = page.objectId
            $0.spaceID = page.spaceId
        }).invoke().objectView
        return Dictionary(uniqueKeysWithValues: view.blocks.map { ($0.id, $0) })
    }

    private func assertRefused(_ body: () async throws -> Void, line: UInt = #line) async {
        do {
            try await body()
            XCTFail("Expected a refusal", line: line)
        } catch {
            XCTAssertEqual(error as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch), line: line)
        }
    }

    private func wait(_ label: String, _ condition: () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(30))
        while !condition() {
            guard clock.now < deadline else {
                XCTFail("Timed out: \(label)")
                throw CancellationError()
            }
            await Task.yield()
        }
    }
}
#endif
