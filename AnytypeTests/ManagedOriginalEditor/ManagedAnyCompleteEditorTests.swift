#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import UIKit
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services
import UnifiedDocumentsSDK
@testable import PinkhaAnyOriginalEditor

/// Original UI capture and native DATA/journal boundaries only. No engine is
/// opened, no capability is granted, no HTTP envelope/ACK is fabricated, and no
/// Store observation is manufactured. A real onSaved callback needs the later
/// separately admitted production-mount/native-artifact gate.
@MainActor
final class ManagedAnyCompleteEditorTests: XCTestCase {
    /// Exercises the production callback/capture boundary with actual UIKit
    /// ranges. The local validity closure supplies no native writer or ACK.
    func testOriginalHostSelectionKeepsUTF16AndRejectsStaleRowLifetime() throws {
        let corpus = try ManagedAnyCompleteVectorCorpus()
        let item = try XCTUnwrap(corpus.cases.first)
        let f = try CompleteRendererCase(item: item, gateInput: corpus.gateInputSHA256)
        let firstID = try XCTUnwrap(f.before.editor.blocks.first?.id)
        let secondID = try XCTUnwrap(f.before.editor.blocks.dropFirst().first?.id)
        let generation = UUID()
        var current = true
        var events: [AnyManagedOriginalEditorSelection] = []
        let host = AnyManagedOriginalEditorHost(onCloseRequested: {}, onUnsupportedAction: { _ in },
            onMessage: { _ in }, onOpenURL: { _ in }, onError: { _ in },
            onSelectionChanged: { events.append($0) })
        let interaction = ManagedAnyHostUI(host: host).makeInteraction(
            reference: f.reference, ownerGeneration: generation, isCurrent: { current })
        let first = UITextView(frame: .zero)
        first.text = "א😀ב e\u{0301}"
        first.selectedRange = NSRange(location: 1, length: 2)
        interaction.textSelectionBegan(contextID: f.objectID, nativeBlockID: firstID,
            textView: first, rangeUTF16: first.selectedRange)
        let observed = try XCTUnwrap(events.last)
        XCTAssertEqual(Data(observed.reference.nativeObjectID.utf8), Data(f.objectID.utf8))
        XCTAssertEqual(observed.ownerGeneration, generation)
        guard case let .text(blockID, range, marked) = observed.state else {
            return XCTFail("Expected original text selection")
        }
        XCTAssertEqual(Data(blockID.utf8), Data(firstID.utf8))
        XCTAssertEqual(range, NSRange(location: 1, length: 2))
        XCTAssertNil(marked)

        first.selectedRange = NSRange(location: 4, length: 0)
        first.setMarkedText("文", selectedRange: NSRange(location: 1, length: 0))
        let actualMarked = try XCTUnwrap(first.markedTextRange)
        let actualStart = first.offset(from: first.beginningOfDocument, to: actualMarked.start)
        let actualLength = first.offset(from: actualMarked.start, to: actualMarked.end)
        interaction.textSelectionChanged(contextID: f.objectID, nativeBlockID: firstID,
            textView: first, rangeUTF16: first.selectedRange)
        guard case let .text(_, composingSelection, composingRange) = try XCTUnwrap(events.last).state else {
            return XCTFail("Expected actual marked selection")
        }
        XCTAssertEqual(composingSelection, first.selectedRange)
        XCTAssertEqual(composingRange, NSRange(location: actualStart, length: actualLength))

        let second = UITextView(frame: .zero)
        second.text = "second"
        second.selectedRange = NSRange(location: 2, length: 0)
        interaction.textSelectionBegan(contextID: f.objectID, nativeBlockID: secondID,
            textView: second, rangeUTF16: second.selectedRange)
        let beforeStaleEnd = events.count
        interaction.textSelectionChanged(contextID: f.objectID, nativeBlockID: firstID,
            textView: first, rangeUTF16: first.selectedRange)
        interaction.textSelectionEnded(contextID: f.objectID, nativeBlockID: firstID, textView: first)
        XCTAssertEqual(events.count, beforeStaleEnd, "An old row cannot clear the current row")
        interaction.blockSelectionChanged(contextID: f.objectID, nativeBlockIDs: [firstID, secondID])
        guard case let .blocks(blocks) = try XCTUnwrap(events.last).state else {
            return XCTFail("Expected original block selection")
        }
        XCTAssertEqual(blocks.map { Data($0.utf8) }, [firstID, secondID].map { Data($0.utf8) })
        let beforeLateTextEnd = events.count
        interaction.textSelectionEnded(contextID: f.objectID, nativeBlockID: secondID, textView: second)
        XCTAssertEqual(events.count, beforeLateTextEnd)
        interaction.endBlockSelection()
        guard case .cleared = try XCTUnwrap(events.last).state else { return XCTFail("Expected clear") }

        current = false
        interaction.textSelectionBegan(contextID: f.objectID, nativeBlockID: secondID,
            textView: second, rangeUTF16: second.selectedRange)
        let afterRetirement = events.count
        XCTAssertFalse(interaction.permits(.textStyle))
        interaction.retire()
        interaction.blockSelectionChanged(contextID: f.objectID, nativeBlockIDs: [firstID])
        interaction.textSelectionEnded(contextID: f.objectID, nativeBlockID: secondID, textView: second)
        XCTAssertEqual(events.count, afterRetirement, "No event escapes a retired generation")
    }

    func testOriginalAccessoryRestrictionRemovesControlsAndDispatchWithoutGrantingCommands() {
        let legacy = CursorModeAccessoryViewModel()
        let original = CursorModeAccessoryViewModel(hostInteraction: EditorHostInteraction(
            contextID: "local-toolbar-test", toolbarConfiguration: .original,
            isCurrent: { true }, onSelectionChanged: { _ in }))
        let textView = UITextView(frame: .zero)
        let configuration = TextViewAccessoryConfiguration(textView: textView,
            contentType: .text(.text), usecase: .editor, output: nil)
        legacy.update(with: configuration)
        original.update(with: configuration)
        XCTAssertEqual(original.items, legacy.items, "Default keeps the original control set")

        var current = true
        let interaction = EditorHostInteraction(contextID: "local-toolbar-test",
            toolbarConfiguration: .init(disabledCommands: [.insertBlock, .mention, .textStyle]),
            isCurrent: { current }, onSelectionChanged: { _ in })
        let restricted = CursorModeAccessoryViewModel(hostInteraction: interaction)
        restricted.update(with: configuration)
        XCTAssertFalse(restricted.items.contains(.slash))
        XCTAssertFalse(restricted.items.contains(.mention))
        XCTAssertFalse(restricted.items.contains(.style))
        XCTAssertTrue(restricted.items.contains(.actions))
        var delivered = 0
        restricted.onActionHandler = { _ in delivered += 1 }
        restricted.handle(.slashMenu)
        restricted.handle(.mention)
        restricted.handle(.showStyleMenu)
        XCTAssertEqual(delivered, 0, "A retained disabled button cannot dispatch")
        restricted.handle(.editingMode)
        XCTAssertEqual(delivered, 1)
        current = false
        restricted.handle(.editingMode)
        restricted.handle(.keyboardDismiss)
        XCTAssertEqual(delivered, 1, "Original lifetime validation precedes dispatch")

        let hidden = EditorHostInteraction(contextID: "local-toolbar-test",
            toolbarConfiguration: .init(showsKeyboardAccessory: false),
            isCurrent: { true }, onSelectionChanged: { _ in })
        XCTAssertFalse(hidden.showsKeyboardAccessory)
        XCTAssertFalse(hidden.permits(.changeObjectType))
        XCTAssertFalse(hidden.permits(.richTextFormatting))
    }

    /// Real UIKit capture plus the existing queue's structural segment. This
    /// exercises no native provider and supplies no ACK or capability evidence.
    func testCapturedKeyboardRetainsUTF16AndMandatoryQueueOrder() async throws {
        let view = UITextView(frame: .zero)
        let text = "א😀ב e\u{0301}"
        view.attributedText = NSAttributedString(string: text)
        view.selectedRange = NSRange(location: 1, length: 2)
        let returnAction = try XCTUnwrap(CustomTextView.KeyboardAction.build(
            attributedText: view.attributedText, range: view.selectedRange, replacement: "\n"))
        let captured = try EditorCapturedKeyboardInput.capture(contextID: "captured-key-context",
            blockID: "captured-key-native-row", action: returnAction, textView: view)
        XCTAssertEqual(captured.action, .returnKey)
        XCTAssertEqual(Data(captured.input.value.text.utf8), Data(text.utf8))
        XCTAssertEqual(captured.input.selection, NSRange(location: 1, length: 2))
        XCTAssertFalse(captured.input.isComposing)
        try ManagedAnyCompleteEvidence.validateVisibleInput(captured.input, allowComposition: false)
        view.text = "a reused view"
        view.selectedRange = NSRange(location: 0, length: 0)
        XCTAssertThrowsError(try EditorCapturedKeyboardInput.capture(contextID: "captured-key-context",
            blockID: "captured-key-native-row", action: returnAction, textView: view))
        XCTAssertEqual(Data(captured.input.value.text.utf8), Data(text.utf8))

        let queue = PinkhaSerialTextEditQueue()
        var received: [String] = []
        let previous = queue.enqueue { received.append("previous-body"); return true }
        let keyboard = EditorCapturedTextSubmission(input: captured.input) {
            XCTAssertEqual(captured.input.selection, NSRange(location: 1, length: 2))
            received.append("captured-return"); return true
        }
        let keyTask = queue.enqueue(mode: .mandatory) { try await keyboard.dispatchAcceptedInput() }
        let superseded = queue.enqueue { received.append("superseded-body"); return true }
        let latest = queue.enqueue { received.append("latest-body"); return true }
        try await latest.value
        try await previous.value; try await keyTask.value; try await superseded.value
        try await queue.drain()
        XCTAssertEqual(received, ["previous-body", "captured-return", "latest-body"])
        XCTAssertFalse(queue.hasPendingChanges)

        let deleteAction = try XCTUnwrap(CustomTextView.KeyboardAction.build(
            attributedText: view.attributedText, range: view.selectedRange, replacement: ""))
        let deletion = try EditorCapturedKeyboardInput.capture(contextID: "captured-key-context",
            blockID: "captured-key-native-row", action: deleteAction, textView: view)
        XCTAssertEqual(deletion.action, .backspace)
        XCTAssertEqual(deletion.input.selection, NSRange(location: 0, length: 0))

        view.text = "אב"
        view.selectedRange = NSRange(location: 1, length: 0)
        view.setMarkedText("文", selectedRange: NSRange(location: 1, length: 0))
        XCTAssertNotNil(view.markedTextRange)
        let composingAction = try XCTUnwrap(CustomTextView.KeyboardAction.build(
            attributedText: view.attributedText, range: view.selectedRange, replacement: "\n"))
        let composing = try EditorCapturedKeyboardInput.capture(contextID: "captured-key-context",
            blockID: "captured-key-native-row", action: composingAction, textView: view)
        XCTAssertTrue(composing.input.isComposing)
        var entered = false
        let deferred = EditorCapturedTextSubmission(input: composing.input) { entered = true; return true }
        let deferredTask = queue.enqueue(mode: .mandatory) { try await deferred.dispatchAcceptedInput() }
        try await deferredTask.value
        XCTAssertFalse(entered, "A structural key cannot force a marked buffer through dispatch")
        XCTAssertTrue(queue.hasPendingChanges)
    }

    func testActualUIKitCapturePreservesSelectionAndDefersMarkedInput() async throws {
        let corpus = try ManagedAnyCompleteVectorCorpus()
        let item = try XCTUnwrap(corpus.cases.first)
        let f = try CompleteRendererCase(item: item, gateInput: corpus.gateInputSHA256)
        let blockID = try XCTUnwrap(item.value("request")["Request"]?.requireString("BlockID"))
        let view = UITextView(frame: .init(x: 0, y: 0, width: 320, height: 100))
        let original = "א😀ב e\u{0301}"
        view.attributedText = NSAttributedString(string: original)
        view.selectedRange = .init(location: 1, length: 2)
        let captured = EditorCapturedTextInput.capture(
            contextID: f.objectID, blockID: blockID, textView: view)
        XCTAssertEqual(Data(captured.value.text.utf8), Data(original.utf8))
        XCTAssertEqual(captured.selection, NSRange(location: 1, length: 2))
        XCTAssertFalse(captured.isComposing)
        try ManagedAnyCompleteEvidence.validateVisibleInput(captured, allowComposition: false)
        let input = try AnyStructuralCompleteKeyboardInput(read: f.before, objectID: f.objectID,
            blockID: blockID, action: .edit, draft: captured.value.text,
            selection: captured.selection, revision: 1, isComposing: captured.isComposing)
        XCTAssertEqual(input.original.request["SelectionUTF16"], .integer(1))
        XCTAssertEqual(input.original.request["SelectionLengthUTF16"], .integer(2))
        XCTAssertEqual(Data(try input.original.request.requireString("DraftText").utf8), Data(original.utf8))

        // A queued capture does not reread a reused or subsequently edited view.
        view.attributedText = NSAttributedString(string: "later buffer")
        view.selectedRange = .init(location: 0, length: 0)
        XCTAssertEqual(Data(captured.value.text.utf8), Data(original.utf8))
        XCTAssertEqual(captured.selection, NSRange(location: 1, length: 2))
        let splitScalar = EditorCapturedTextInput(contextID: f.objectID, blockID: blockID,
            value: captured.value, selection: .init(location: 2, length: 0), isComposing: false)
        XCTAssertThrowsError(try ManagedAnyCompleteEvidence.validateVisibleInput(splitScalar, allowComposition: false))

        // Use UIKit's ACTUAL marked range; absence is a failed control, never a
        // hand-set isComposing flag or an alternate test-only IME implementation.
        view.text = "אב"
        view.selectedRange = .init(location: 1, length: 0)
        view.setMarkedText("文", selectedRange: .init(location: 1, length: 0))
        XCTAssertNotNil(view.markedTextRange)
        let marked = EditorCapturedTextInput.capture(
            contextID: f.objectID, blockID: blockID, textView: view)
        XCTAssertTrue(marked.isComposing)
        XCTAssertEqual(marked.selection, view.selectedRange)
        try ManagedAnyCompleteEvidence.validateVisibleInput(marked, allowComposition: true)
        XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: f.before, objectID: f.objectID,
            blockID: blockID, action: .edit, draft: marked.value.text,
            selection: marked.selection, revision: 2, isComposing: marked.isComposing))

        // Exercise the SAME optional-input gate and original row queue. This
        // counter is UI dispatch DATA, not a native Store or a saved callback.
        let queue = PinkhaSerialTextEditQueue()
        var dispatches: [Data] = []
        let composingSubmission = EditorCapturedTextSubmission(input: marked) {
            dispatches.append(Data(marked.value.text.utf8)); return true
        }
        let deferred = queue.enqueue { try await composingSubmission.dispatchAcceptedInput() }
        try await deferred.value
        XCTAssertTrue(dispatches.isEmpty)
        XCTAssertTrue(queue.hasPendingChanges)

        view.unmarkText()
        XCTAssertNil(view.markedTextRange)
        let finished = EditorCapturedTextInput.capture(
            contextID: f.objectID, blockID: blockID, textView: view)
        XCTAssertFalse(finished.isComposing)
        let accepted = EditorCapturedTextSubmission(input: finished) {
            dispatches.append(Data(finished.value.text.utf8)); return true
        }
        let dispatched = queue.enqueue { try await accepted.dispatchAcceptedInput() }
        // Mutation after enqueue cannot change the value crossing that boundary.
        view.text = "reused again"
        try await dispatched.value
        try await queue.drain()
        XCTAssertEqual(dispatches, [Data(finished.value.text.utf8)])
        XCTAssertFalse(queue.hasPendingChanges)
    }

    func testCompleteProjectionRetainsOpaqueSourceAndHistoricalQuoteAfterBodyEdit() throws {
        let corpus = try ManagedAnyCompleteVectorCorpus()
        for item in corpus.cases {
            let f = try CompleteRendererCase(item: item, gateInput: corpus.gateInputSHA256)
            let blockID = try XCTUnwrap(item.value("request")["Request"]?.requireString("BlockID"))
            let before = try ManagedAnyCompleteProjection(read: f.before, reference: f.reference, title: "מקור")
            let after = try ManagedAnyCompleteProjection(read: f.after, reference: f.reference, title: "מקור")
            let reopened = try ManagedAnyCompleteProjection(read: f.reopened, reference: f.reference, title: "מקור")
            for (projection, read) in [(before, f.before), (after, f.after), (reopened, f.reopened)] {
                XCTAssertEqual(projection.children.map { Data($0.id.utf8) },
                    read.editor.blocks.map { Data($0.id.utf8) })
                XCTAssertEqual(try completeRendererVectorJSONBytes(projection.retainedRead.native.original),
                    try completeRendererVectorJSONBytes(read.native.original))
                XCTAssertEqual(try completeRendererVectorJSONBytes(projection.retainedRead.editor.original),
                    try completeRendererVectorJSONBytes(read.editor.original))
                XCTAssertEqual(projection.retainedRead.editor.blocks.map(\.canonicalContent),
                    read.editor.blocks.map(\.canonicalContent))
                XCTAssertTrue(projection.editableIDs.contains(blockID))
                let quote = try XCTUnwrap(projection.children.first { $0.id == blockID })
                guard case let .text(text) = quote.content else { return XCTFail("Original quote row absent") }
                XCTAssertEqual(text.contentType, .quote)
                XCTAssertEqual(Data(text.text.utf8), Data(try XCTUnwrap(read.editor.block(blockID)).rawText.utf8))

                // This genuine corpus includes an opaque original paragraph
                // style. Keep its original row and bytes; never flatten it into
                // a writable plain paragraph or parse its anyenc in Swift.
                let unsupported = try XCTUnwrap(read.editor.blocks.first {
                    $0.type == "paragraph" && $0.paragraphStyle == nil
                })
                let retained = try XCTUnwrap(projection.children.first { $0.id == unsupported.id })
                XCTAssertEqual(retained.content, .unsupported)
                XCTAssertFalse(projection.editableIDs.contains(unsupported.id))
                XCTAssertEqual(try XCTUnwrap(projection.retainedRead.editor.block(unsupported.id)).canonicalContent,
                    unsupported.canonicalContent)
            }
            let oldEffect = try XCTUnwrap(f.before.native.effects.first)
            let newEffect = try XCTUnwrap(f.after.native.effects.first)
            XCTAssertEqual(try completeRendererVectorJSONBytes(oldEffect.original),
                try completeRendererVectorJSONBytes(newEffect.original))
            XCTAssertEqual(oldEffect.sourceCaptureBytes, newEffect.sourceCaptureBytes)
            XCTAssertEqual(Data(oldEffect.sourceSHA256.utf8), Data(newEffect.sourceSHA256.utf8))
            XCTAssertNotEqual(newEffect.quoteUTF8, Data(try XCTUnwrap(f.after.editor.block(blockID)).rawText.utf8))
            XCTAssertEqual(AnyManagedCompleteOriginalEditorMount.capabilities.editableNativeBlockKinds,
                ["paragraph", "quote"])
            XCTAssertTrue(AnyManagedCompleteOriginalEditorMount.supportsParagraphReturn)
            XCTAssertTrue(AnyManagedCompleteOriginalEditorMount.supportsBlockMerge)
            XCTAssertFalse(AnyManagedCompleteOriginalEditorMount.supportsRichBodyEditing)
        }
    }

    /// Original preserving parser + actual UIKit capture, without a Store,
    /// acceptance object, native mutation, or fabricated saved observation.
    func testRichDisplaySourceCapturePreservesRawUTF16AndRefusesAmbiguity() throws {
        let markedSource = "**bold** _italic_"
        let expectedMarks = try ManagedAnyInlineCodec.read(source: markedSource, literal: false,
            spaceID: "local-rich-mapping-space", objectID: "local-rich-mapping-object")
        var reversedMarks = expectedMarks.marks
        reversedMarks.marks.reverse()
        let reordered = MiddlewareString(text: expectedMarks.text, marks: reversedMarks)
        XCTAssertTrue(try ManagedAnyInlineCodec.equivalent(expectedMarks, reordered,
            spaceID: "local-rich-mapping-space", objectID: "local-rich-mapping-object"))
        var unsupportedMarks = expectedMarks.marks
        unsupportedMarks.marks[0].type = .underscored
        XCTAssertThrowsError(try ManagedAnyInlineCodec.equivalent(expectedMarks,
            MiddlewareString(text: expectedMarks.text, marks: unsupportedMarks),
            spaceID: "local-rich-mapping-space", objectID: "local-rich-mapping-object"))
        let source = "_left_ 😀 **ימין** e\u{0301}"
        let parsed = AnyInlineMarkdown(source)
        XCTAssertTrue(parsed.isEditable)
        let displayRange = (parsed.display as NSString).range(of: "😀")
        XCTAssertEqual(displayRange.length, 2)
        let rawRange = try parsed.sourceRange(for: displayRange)
        XCTAssertNotEqual(rawRange.location, displayRange.location,
            "The displayed offset must not become the native raw-source offset")
        let preserving = try parsed.replacing(displayRange: displayRange, withLiteral: "🌱")
        XCTAssertEqual(Data(preserving.utf8), Data("_left_ 🌱 **ימין** e\u{0301}".utf8))
        let splice = ManagedAnyCompleteRichInput.difference(from: source, to: preserving)
        XCTAssertEqual(splice.0, rawRange)
        XCTAssertEqual(Data((source as NSString).replacingCharacters(in: splice.0, with: splice.1).utf8),
                       Data(preserving.utf8))
        XCTAssertThrowsError(try parsed.sourceRange(for: .init(location: displayRange.location + 1, length: 0)))
        XCTAssertThrowsError(try ManagedAnyCompleteRichInput.requireSource("x PINKHA-ANCHOR:protected y"))
        XCTAssertThrowsError(try ManagedAnyCompleteRichInput.trait(.underscored))
        XCTAssertThrowsError(try ManagedAnyCompleteRichInput.style(.toggleHeader, current: [:]))

        let corpus = try ManagedAnyCompleteVectorCorpus()
        let item = try XCTUnwrap(corpus.cases.first)
        let f = try CompleteRendererCase(item: item, gateInput: corpus.gateInputSHA256)
        let id = try XCTUnwrap(item.value("request")["Request"]?.requireString("BlockID"))
        let block = try XCTUnwrap(f.before.editor.block(id))
        XCTAssertEqual(Data(block.rawText.utf8), Data(block.displayText.utf8))
        let view = UITextView(frame: .init(x: 0, y: 0, width: 320, height: 100))
        view.attributedText = NSAttributedString(string: block.displayText)
        view.selectedRange = NSRange(location: 0, length: block.displayText.utf16.count)
        let captured = EditorCapturedTextInput.capture(contextID: f.objectID, blockID: id, textView: view)
        let operation = try XCTUnwrap(ManagedAnyCompleteRichInput.inlineOperation(
            block: block, input: captured, reference: f.reference, formatting: .bold))
        let inline = try XCTUnwrap(operation.original["Inline"])
        XCTAssertEqual(inline["SourceInlineMarkdown"]?.string.map { Data($0.utf8) }, Data(block.rawText.utf8))
        let start = try XCTUnwrap(inline["SourceStartUTF16"]?.integer)
        let length = try XCTUnwrap(inline["SourceLengthUTF16"]?.integer)
        let replacement = try inline.requireString("ReplacementInlineMarkdown")
        let result = (block.rawText as NSString).replacingCharacters(
            in: NSRange(location: Int(start), length: Int(length)), with: replacement)
        XCTAssertEqual(Data(result.utf8), Data(try AnyInlineMarkdown(block.rawText).toggling(.bold, to: captured.selection).utf8))
        view.text = "different reused buffer"
        XCTAssertEqual(Data(try inline.requireString("SourceInlineMarkdown").utf8), Data(block.rawText.utf8))
        XCTAssertEqual(Data(captured.value.text.utf8), Data(block.displayText.utf8))

        view.text = block.displayText
        view.selectedRange = .init(location: 0, length: 0)
        view.setMarkedText("文", selectedRange: .init(location: 1, length: 0))
        XCTAssertNotNil(view.markedTextRange)
        let marked = EditorCapturedTextInput.capture(contextID: f.objectID, blockID: id, textView: view)
        XCTAssertThrowsError(try ManagedAnyCompleteRichInput.inlineOperation(
            block: block, input: marked, reference: f.reference, formatting: .bold))
        XCTAssertFalse(AnyManagedCompleteOriginalEditorMount.supportsRichBodyEditing,
            "The old default mount has not acquired rich capability")
        XCTAssertEqual(AnyManagedCompleteOriginalEditorMount.richCapabilities.editorID,
                       "pinkha.original.complete-window.rich.v1")
    }

    func testOriginalPendingProposalColdReopenAndCurrentReadbackStayBound() throws {
        #if DEBUG && canImport(Darwin)
        let corpus = try ManagedAnyCompleteVectorCorpus()
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(
            "pro02-complete-editor-component-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        var completed = false
        defer {
            if completed && testRun?.totalFailureCount == 0 {
                try? FileManager.default.removeItem(at: parent)
            } else {
                print("Complete editor component journal retained: " + parent.path)
            }
        }
        for item in corpus.cases {
            let f = try CompleteRendererCase(item: item, gateInput: corpus.gateInputSHA256)
            let operationID = try item.binding.requireString("OperationID")
            let request = try item.value("request"), proposal = try item.value("proposal")
            let local = parent.appendingPathComponent(item.rootKind, isDirectory: true)
            try FileManager.default.createDirectory(at: local, withIntermediateDirectories: false,
                attributes: [.posixPermissions: 0o700])
            func open() throws -> AnyStructuralIntentJournal {
                // Local component file scope only; the corpus has no network
                // binding and this string cannot confer native authority.
                try .openForTesting(workspace: f.workspace,
                    networkID: "component-custody-" + corpus.gateInputSHA256, parent: local)
            }
            var journal: AnyStructuralIntentJournal? = try open()
            try journal!.reserve(objectID: f.objectID, operationID: operationID,
                kind: AnyStructuralCompleteWindowContract.contract, request: request)
            try journal!.bindInput(proposal, role: "complete-window", operationID: operationID)
            try journal!.mark("pending", operationID: operationID)
            weak var previousOwner = journal
            journal = nil
            XCTAssertNil(previousOwner, "The real original flock must be released before cold reopen")
            journal = try open()
            let pending = try XCTUnwrap(journal!.unresolved(objectID: f.objectID))
            XCTAssertEqual(pending.state, "pending")
            XCTAssertEqual(try completeRendererVectorJSONBytes(pending.request),
                try completeRendererVectorJSONBytes(request))
            let retainedProposal = try XCTUnwrap(pending.inputs["complete-window"])
            XCTAssertEqual(try completeRendererVectorJSONBytes(retainedProposal),
                try completeRendererVectorJSONBytes(proposal))
            XCTAssertTrue(pending.observations.isEmpty, "No native observation is fabricated by this test")
            let retained = AnyStructuralCompleteRetainedInput(operationID: pending.operationID,
                request: pending.request, proposal: retainedProposal,
                state: pending.state, nativeObservations: [])
            try ManagedAnyCompleteEvidence.requireRetained(retained, request: request)

            // A new visible draft cannot alter the operation already retained.
            let changedKeyboard = try completeRendererVectorReplacing(XCTUnwrap(request["Request"]),
                "DraftText", with: .string("different accepted DATA"))
            let changedRequest = try completeRendererVectorReplacing(request, "Request", with: changedKeyboard)
            XCTAssertThrowsError(try ManagedAnyCompleteEvidence.requireRetained(retained, request: changedRequest))
            XCTAssertThrowsError(try journal!.reserve(objectID: f.objectID, operationID: operationID,
                kind: AnyStructuralCompleteWindowContract.contract, request: changedRequest)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
            }
            XCTAssertEqual(try completeRendererVectorJSONBytes(journal!.entry(operationID).request),
                try completeRendererVectorJSONBytes(request))

            // These are the unmodified native exporter roles. This pure join
            // neither injects them into the journal nor calls onSaved; the live
            // provider must additionally deliver verifiedProvisional after its
            // original Store and write-owner postflights.
            let stored = try item.value("stored")
            let changeID = try ManagedAnyCompleteEvidence.requireRecordReadback(
                request: request, proposal: proposal, receipt: stored, read: f.after, reference: f.reference)
            XCTAssertEqual(Data(changeID.utf8),
                Data(try XCTUnwrap(stored["Record"]?.requireString("ChangeID")).utf8))
            _ = try ManagedAnyCompleteEvidence.requireRecordReadback(request: request, proposal: proposal,
                receipt: item.value("statusAfterReopen"), read: f.reopened, reference: f.reference)
            XCTAssertThrowsError(try ManagedAnyCompleteEvidence.requireRecordReadback(
                request: request, proposal: proposal, receipt: item.value("prepared"),
                read: f.after, reference: f.reference))
            XCTAssertThrowsError(try ManagedAnyCompleteEvidence.requireRecordReadback(
                request: request, proposal: proposal, receipt: stored, read: f.before, reference: f.reference))
            XCTAssertThrowsError(try ManagedAnyCompleteEvidence.requireRecordReadback(
                request: changedRequest, proposal: proposal, receipt: stored,
                read: f.after, reference: f.reference))
            let other = try XCTUnwrap(corpus.cases.first { $0.rootKind != item.rootKind })
            XCTAssertThrowsError(try ManagedAnyCompleteEvidence.requireRecordReadback(
                request: request, proposal: proposal, receipt: other.value("stored"),
                read: f.after, reference: f.reference))
            XCTAssertTrue(try journal!.entry(operationID).observations.isEmpty)
            journal = nil
        }
        completed = true
        #else
        throw ManagedAnyCompleteVectorFailure.genuineDarwinJournalRequired
        #endif
    }
    /// Reproduces the interleaving at the original owner's awaited postflight:
    /// another attempt is rejected but still reaches its finally cleanup.
    /// This is local ownership DATA, not a native receipt or onSaved/UI proof.
    func testRejectedCleanupPreservesCompleteOperationAdmission() throws {
        typealias Admission = ManagedAnyCompleteOperationAdmission
        for kind in [Admission.Kind.dispatch, .reconciliation] {
            let otherKind: Admission.Kind = kind == .dispatch ? .reconciliation : .dispatch
            var admission = Admission()
            let first = Admission.Attempt(kind)
            let rejectedSameKind = Admission.Attempt(kind)
            let rejectedOtherKind = Admission.Attempt(otherKind)
            try admission.admit(first, sequence: 41)

            // A second row or reconciliation is rejected before it owns state.
            // Its unconditional finally cannot retire the first admitted task.
            XCTAssertThrowsError(try admission.admit(rejectedSameKind, sequence: 42))
            XCTAssertFalse(admission.finish(rejectedSameKind))
            XCTAssertThrowsError(try admission.admit(rejectedOtherKind, sequence: 42))
            XCTAssertFalse(admission.finish(rejectedOtherKind))
            XCTAssertTrue(admission.owns(first))
            XCTAssertEqual(admission.isDispatching, kind == .dispatch)
            XCTAssertEqual(admission.isReconciling, kind == .reconciliation)
            XCTAssertThrowsError(try admission.sequence(for: rejectedSameKind))
            XCTAssertThrowsError(try admission.sequence(for: rejectedOtherKind))

            // The first task can still cross the SAME token/sequence gate used
            // by acceptVerified after its real write-owner postflight. Native
            // evidence validation remains a separate, unchanged requirement.
            XCTAssertEqual(try admission.sequence(for: first), 41)
            XCTAssertTrue(admission.finish(first))
            XCTAssertFalse(admission.isDispatching)
            XCTAssertFalse(admission.isReconciling)

            // A stale finally from any prior attempt must not clear a later
            // admitted operation or lend the earlier invalidation sequence.
            let next = Admission.Attempt(otherKind)
            try admission.admit(next, sequence: 43)
            XCTAssertFalse(admission.finish(first))
            XCTAssertFalse(admission.finish(rejectedSameKind))
            XCTAssertFalse(admission.finish(rejectedOtherKind))
            XCTAssertThrowsError(try admission.sequence(for: first))
            XCTAssertTrue(admission.owns(next))
            XCTAssertEqual(try admission.sequence(for: next), 43)
            XCTAssertTrue(admission.finish(next))
        }
    }

}

private struct CompleteRendererCase {
    let workspace: AnyTorahWorkspace
    let objectID: String
    let reference: UnifiedDocumentReference
    let before: AnyTorahQuoteRead
    let after: AnyTorahQuoteRead
    let reopened: AnyTorahQuoteRead

    init(item: ManagedAnyCompleteVectorCorpus.RootCase, gateInput: String) throws {
        workspace = try AnyTorahWorkspace(accountID: item.binding.requireString("AccountID"),
            spaceID: item.binding.requireString("SpaceID"))
        objectID = try item.binding.requireString("ObjectID")
        let scope = try UnifiedDocumentScope(accountID: workspace.accountID,
            workspaceID: "renderer-component-" + gateInput, spaceID: workspace.spaceID)
        // Logical ID and workspaceID are component-only reference DATA. Native
        // account, Space, object, operation and all signed bodies stay original.
        reference = try UnifiedDocumentReference(scope: scope,
            logicalID: UUID(uuidString: "981afcc8-90bb-41cb-8a8a-5810d9b93db7")!,
            nativeObjectID: objectID)
        before = try AnyTorahQuoteRead(item.value("beforeRead"), workspace: workspace,
            objectID: objectID, expectedEpoch: item.epochCID)
        after = try AnyTorahQuoteRead(item.value("read"), workspace: workspace,
            objectID: objectID, expectedEpoch: item.epochCID)
        reopened = try AnyTorahQuoteRead(item.value("readAfterReopen"), workspace: workspace,
            objectID: objectID, expectedEpoch: item.epochCID)
    }
}
#endif
