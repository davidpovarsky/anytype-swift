#if os(iOS)
import Foundation
import XCTest
import UIKit
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaAnyRuntime
import PinkhaTorahPresentation
#if PINKHA_DUAL_ENGINE_RUNTIME
import HanlinMiniAppsBridge
import PinkhaHanlinUI
#endif
@testable import PinkhaAnyUI
@testable import PinkhaAnyNative

// The same original native fixture is also compiled inside the unified host.
// Each build mode still requires its explicit qualified runtime identity.
#if PINKHA_DUAL_ENGINE_RUNTIME
private let nativePublicationExpectedBuild = AnyEmbeddedBuild.pinkhaUnifiedV1
#else
private let nativePublicationExpectedBuild = AnyEmbeddedBuild.pinkhaNativeV1
#endif

/// Actual AnyLib reads and writes with a bounded delivery gate. The surface is
/// synthetic; these tests certify model publication, not UIKit gestures.
@MainActor
final class NativeDocumentPublicationTests: XCTestCase {
    func testAcknowledgedNativeEditsRetireOlderReadsAndKeepUndo() async throws {
        try await withDocument { fixture in
            let model = fixture.model, blockID = fixture.blockID
            let original = try fixture.block()
            let held = await fixture.gate.arm(.load)
            let oldLoad = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(held)

            try fixture.type("נשמר כעת")
            await model.flush()
            XCTAssertEqual(model.writeState, .saved)
            let acknowledged = try XCTUnwrap(model.read?.nativeVersion)
            let history = model.textHistoryEpochs
            let stored = try await fixture.read()
            XCTAssertEqual(stored.snapshot.blocks.first { $0.id == blockID }?.text, "נשמר כעת")
            await fixture.gate.release(held)
            await oldLoad.value
            try await fixture.settleDeferredReads()

            XCTAssertEqual(try fixture.block().text, "נשמר כעת")
            XCTAssertEqual(model.read?.nativeVersion, acknowledged)
            XCTAssertEqual(model.textHistoryEpochs, history)
            await model.undoLastNativeEdit()
            try await fixture.settleDeferredReads()
            XCTAssertEqual(try fixture.block().text, original.text,
                           "A late display read must not clear the acknowledged native Undo.")
            let undone = try await fixture.read()
            XCTAssertEqual(undone.snapshot.blocks.first { $0.id == blockID }?.text, original.text)

            let styleBefore = try fixture.block().native["style"]
            let heldStyle = await fixture.gate.arm(.load)
            let oldStyleLoad = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(heldStyle)
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: .init(location: 0, length: 0))
            await model.setWritingStyle(direction: .rightToLeft, alignment: .right)
            let styledVersion = try XCTUnwrap(model.read?.nativeVersion)
            XCTAssertEqual(try fixture.block().direction, .rightToLeft)
            XCTAssertEqual(try fixture.block().alignment, .right)
            await fixture.gate.release(heldStyle)
            await oldStyleLoad.value
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.read?.nativeVersion, styledVersion)
            XCTAssertEqual(try fixture.block().direction, .rightToLeft)
            await model.undoLastNativeEdit()
            try await fixture.settleDeferredReads()
            XCTAssertEqual(try fixture.block().native["style"], styleBefore)

            let heldCreate = await fixture.gate.arm(.load)
            let oldCreateLoad = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(heldCreate)
            await model.addParagraph()
            let acknowledgedIDs = model.orderedBlocks.map(\.id)
            XCTAssertEqual(acknowledgedIDs.count, 2)
            let insertedID = try XCTUnwrap(model.focusedBlockID)
            XCTAssertNotEqual(insertedID, blockID)
            await fixture.gate.release(heldCreate)
            await oldCreateLoad.value
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.orderedBlocks.map(\.id), acknowledgedIDs)
            XCTAssertEqual(model.focusedBlockID, insertedID)
            let created = try await fixture.read()
            XCTAssertEqual(created.snapshot.depthFirstIDs, acknowledgedIDs)
        }
    }

    func testStaleReadFailureAndDeferCannotReplaceNewOwnerState() async throws {
        try await withDocument { fixture in
            let model = fixture.model
            let heldError = await fixture.gate.arm(.load)
            let oldError = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(heldError)
            try fixture.type("שמירה מאוחרת")
            await model.flush()
            XCTAssertEqual(model.writeState, .saved)
            model.message = "current-publication"
            await fixture.gate.release(heldError, fail: true)
            await oldError.value
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.message, "current-publication")
            XCTAssertEqual(try fixture.block().text, "שמירה מאוחרת")

            model.unmount()
            let oldOwner = model.mountedOwnerID
            let heldOldOwner = await fixture.gate.arm(.load)
            let oldOwnerLoad = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(heldOldOwner)
            XCTAssertTrue(model.isLoading)
            // SwiftUI can start a read before UIKit mounts the actual surface.
            model.mount(surface: fixture.surface)
            XCTAssertNotEqual(model.mountedOwnerID, oldOwner)
            let heldNewOwner = await fixture.gate.arm(.load)
            let newOwnerLoad = fixture.start { await model.load() }
            try await fixture.gate.waitUntilCaptured(heldNewOwner)
            XCTAssertTrue(model.isLoading)
            model.message = "new-owner-publication"
            await fixture.gate.release(heldOldOwner, fail: true)
            await oldOwnerLoad.value
            XCTAssertTrue(model.isLoading, "The old defer cannot finish a newer owner's load.")
            XCTAssertEqual(model.message, "new-owner-publication")
            await fixture.gate.release(heldNewOwner)
            await newOwnerLoad.value
            try await fixture.settleDeferredReads()
            XCTAssertFalse(model.isLoading)
            XCTAssertTrue(model.canMutate)
            XCTAssertEqual(try fixture.block().text, "שמירה מאוחרת")
        }
    }

    func testTypingAndCompositionBackToBaseDuringNativeSaveRetainNewRevision() async throws {
        try await withDocument { fixture in
            let model = fixture.model
            let original = try fixture.block().text
            let held = await fixture.gate.arm(.mutationReadback)
            try fixture.type("טיוטה ראשונה")
            // Exercise the real 450ms debounce owner, not a separate manual flush.
            try await fixture.gate.waitUntilCaptured(held)
            let alreadyStored = try await fixture.read()
            XCTAssertEqual(alreadyStored.snapshot.blocks.first { $0.id == fixture.blockID }?.text, "טיוטה ראשונה")
            try fixture.type(original)
            XCTAssertEqual(model.recoveredDrafts.first?.inlineMarkdown, original,
                           "Typing back to the old base is still a newer unsaved intent.")
            await fixture.gate.release(held)
            try await fixture.waitUntilSaved()
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.writeState, .saved)
            XCTAssertFalse(model.hasPendingEdits)
            XCTAssertEqual(try fixture.block().text, original)
            let restored = try await fixture.read()
            XCTAssertEqual(restored.snapshot.blocks.first { $0.id == fixture.blockID }?.text, original)

            let heldComposition = await fixture.gate.arm(.mutationReadback)
            try fixture.type("טיוטה בזמן הקלדה")
            try await fixture.gate.waitUntilCaptured(heldComposition)
            let rendered = try fixture.block()
            let source = model.source(for: rendered)
            try model.beginTextComposition(renderedBlock: rendered, source: source,
                selection: .init(location: source.utf16.count, length: 0))
            let output = model.finishTextComposition(blockID: fixture.blockID, display: original,
                selection: .init(location: original.utf16.count, length: 0), allowSaving: true)
            XCTAssertEqual(output, original)
            XCTAssertEqual(model.recoveredDrafts.first?.inlineMarkdown, original)
            await fixture.gate.release(heldComposition)
            try await fixture.waitUntilSaved()
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.writeState, .saved)
            XCTAssertFalse(model.hasPendingEdits)
            XCTAssertEqual(try fixture.block().text, original)
            let final = try await fixture.read()
            XCTAssertEqual(final.snapshot.blocks.first { $0.id == fixture.blockID }?.text, original)
        }
    }

    func testSemanticAnchorCancelCaptureEditsResolveAndUndoUseRealNativeStore() async throws {
        try await withDocument { fixture in
            let model = fixture.model, blockID = fixture.blockID
            let original = try fixture.block()
            let range = NSRange(location: 0, length: 4)
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: range)
            let cancelled = try await model.prepareSemanticAnchor(
                blockID: blockID, range: range, visibleText: "מקור א")
            let beforeCancel = try await fixture.read()
            model.cancelSemanticAnchor(cancelled)
            let afterCancel = try await fixture.read()
            XCTAssertEqual(afterCancel.nativeVersion, beforeCancel.nativeVersion)
            XCTAssertEqual(afterCancel.snapshot.blocks, beforeCancel.snapshot.blocks,
                           "Preview and Cancel must not write the native document.")

            let intent = try await model.prepareSemanticAnchor(
                blockID: blockID, range: range, visibleText: "מקור א")
            XCTAssertNotEqual(intent.anchor, cancelled.anchor)
            let anchor = try await model.applySemanticAnchor(intent)
            try await fixture.settleDeferredReads()
            XCTAssertEqual(model.writeState, .saved)
            XCTAssertFalse(model.isCreatingTextAnchor)
            XCTAssertTrue(model.canMutate)
            let anchored = try await fixture.read()
            let stored = try XCTUnwrap(anchored.snapshot.blocks.first { $0.id == blockID })
            XCTAssertEqual(stored.native["style"], original.native["style"])
            XCTAssertEqual(stored.native["nav"], original.native["nav"])
            XCTAssertEqual(stored.type, original.type)
            XCTAssertEqual(AnyInlineMarkdown(stored.text).display, "מקור א")
            guard case .resolved(let captured) = try AnySemanticAnchorDocument.resolve(anchor, read: anchored) else {
                return XCTFail("The actual native marker must resolve.")
            }
            XCTAssertEqual(captured.count, 1)
            XCTAssertEqual(captured.first?.range, range)
            XCTAssertEqual(captured.first?.text, "מקור")
            do { _ = try await model.applySemanticAnchor(intent); XCTFail("Consumed intent was replayed.") }
            catch AnyHostError.changedDocument {}
            let afterReplay = try await fixture.read()
            XCTAssertEqual(afterReplay.nativeVersion, anchored.nativeVersion)

            let prefix = "חדש "
            let shifted = try AnyInlineMarkdown(try fixture.block().text)
                .replacing(displayRange: .init(location: 0, length: 0), withLiteral: prefix)
            try model.changeText(blockID: blockID, source: shifted,
                displaySelection: .init(location: prefix.utf16.count, length: 0), renderedBlock: fixture.block())
            await model.flush()
            try await fixture.settleDeferredReads()
            guard case .resolved(let moved) = try await model.revealSemanticAnchor(anchor) else {
                return XCTFail("Native prefix editing must move the marker without an old-offset fallback.")
            }
            XCTAssertEqual(moved.first?.range, NSRange(location: prefix.utf16.count, length: 4))
            XCTAssertEqual(moved.first?.text, "מקור")

            let changed = try AnyInlineMarkdown(try fixture.block().text).replacing(
                displayRange: .init(location: prefix.utf16.count + 1, length: 1), withLiteral: "X")
            try model.changeText(blockID: blockID, source: changed,
                displaySelection: .init(location: prefix.utf16.count + 2, length: 0), renderedBlock: fixture.block())
            await model.flush()
            try await fixture.settleDeferredReads()
            guard case .resolved(let edited) = try await model.revealSemanticAnchor(anchor) else {
                return XCTFail("The same native marker must follow edits inside the selected text.")
            }
            XCTAssertEqual(edited.first?.text, "מXור")
            let currentRange = try XCTUnwrap(edited.first?.range)
            let removed = try AnyInlineMarkdown(try fixture.block().text)
                .replacing(displayRange: currentRange, withLiteral: "")
            try model.changeText(blockID: blockID, source: removed,
                displaySelection: .init(location: currentRange.location, length: 0), renderedBlock: fixture.block())
            await model.flush()
            try await fixture.settleDeferredReads()
            let missing = try await model.revealSemanticAnchor(anchor)
            XCTAssertEqual(missing, .missing)
            await model.undoLastNativeEdit()
            try await fixture.settleDeferredReads()
            guard case .resolved(let restored) = try await model.revealSemanticAnchor(anchor) else {
                return XCTFail("Native Undo must restore the actual marker, not a saved locator.")
            }
            XCTAssertEqual(restored.first?.text, "מXור")
            XCTAssertEqual(try fixture.block().native["style"], original.native["style"])
        }
    }

    func testSemanticAnchorStaleIntentAndRetiredReadbackCannotWriteOrPublishAgain() async throws {
        try await withDocument { fixture in
            let model = fixture.model, blockID = fixture.blockID
            let range = NSRange(location: 0, length: 4)
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: range)
            let stale = try await model.prepareSemanticAnchor(
                blockID: blockID, range: range, visibleText: "מקור א")
            let documents = model.documents, objectID = model.objectID
            let external = try await fixture.owner.session.perform { lease in
                let read = try await documents.read(objectID: objectID, lease: lease)
                let edit = try documents.prepareTextEdit(read, blockID: blockID, inlineMarkdown: "מקור ב")
                let receipt = try await documents.apply(edit, lease: lease)
                guard receipt.readback == .verifiedCurrent else { throw AnyHostError.writeUncertain }
                return try await documents.read(objectID: objectID, lease: lease)
            }
            await model.load()
            do { _ = try await model.applySemanticAnchor(stale); XCTFail("A stale native selection was written.") }
            catch AnyHostError.changedDocument {}
            let afterRefusal = try await fixture.read()
            XCTAssertEqual(afterRefusal.nativeVersion, external.nativeVersion)
            XCTAssertFalse(model.isCreatingTextAnchor)

            await model.load()
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: range)
            let intent = try await model.prepareSemanticAnchor(
                blockID: blockID, range: range, visibleText: "מקור ב")
            let before = try XCTUnwrap(model.read?.nativeVersion)
            let held = await fixture.gate.arm(.mutationReadback)
            let apply = Task { @MainActor in try await model.applySemanticAnchor(intent) }
            try await fixture.gate.waitUntilCaptured(held)
            XCTAssertTrue(model.isCreatingTextAnchor)
            XCTAssertFalse(model.canMutate)
            XCTAssertThrowsError(try fixture.type("must not replace a pending anchor"))
            model.unmount()
            await fixture.gate.release(held)
            do { _ = try await apply.value; XCTFail("A retired view published the native result.") }
            catch AnyHostError.sessionClosed {}
            XCTAssertEqual(model.read?.nativeVersion, before)
            XCTAssertFalse(model.isCreatingTextAnchor)
            let committed = try await fixture.read()
            guard case .resolved(let fragments) = try AnySemanticAnchorDocument.resolve(intent.anchor, read: committed) else {
                return XCTFail("The already accepted native write must remain recoverable.")
            }
            XCTAssertEqual(fragments.count, 1)
            XCTAssertEqual(fragments.first?.text, "מקור")

            model.mount(surface: fixture.surface)
            await model.load()
            do { _ = try await model.applySemanticAnchor(intent); XCTFail("A retired intent was retried.") }
            catch AnyHostError.sessionClosed {}
            catch AnyHostError.changedDocument {}
            let afterRetiredReplay = try await fixture.read()
            XCTAssertEqual(afterRetiredReplay.nativeVersion, committed.nativeVersion)
        }
    }

    /// Real AnyLib persistence and the production Sefaria resolver. This is a
    /// mounted-model test; the separate UIKit test owns physical selection and
    /// cold-process reopening.
    func testSemanticSourceLinksPersistCanonicalIdentityAndRejectMissingOrForeignTargets() async throws {
        try await withDocument { fixture in
            let model = fixture.model, blockID = fixture.blockID
            let firstRange = NSRange(location: 0, length: 4)
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: firstRange)
            let firstIntent = try await model.prepareSemanticAnchor(
                blockID: blockID, range: firstRange, visibleText: "מקור א")
            let first = try await model.applySemanticAnchor(firstIntent)
            try await fixture.settleDeferredReads()
            let initial = try await fixture.read()
            try await model.torah.presentSemanticAnchorSources(first)
            let opened = try await fixture.read()
            XCTAssertEqual(initial.nativeVersion, opened.nativeVersion,
                           "Opening anchored sources is read-only.")
            let firstContext = TorahAssociationContext(spaceId: model.workspace.spaceID,
                objectId: model.objectID, scope: .semantic(first))
            XCTAssertEqual(model.torah.associationContext, firstContext)

            let result = TorahEditorSession.SearchResult(id: "semantic-native-source",
                scope: .references, providerValue: "Genesis 1:1", labelHe: nil, labelEn: nil,
                fallbackTitle: "Genesis 1:1", fallbackSubtitle: nil)
            let values = try await model.torah.link(result, to: firstContext, rawQuery: "Genesis 1:1")
            XCTAssertEqual(model.torah.persistenceState, .saved)
            XCTAssertEqual(values.count, 1)
            let storedFirst = try XCTUnwrap(values.first)
            XCTAssertEqual(storedFirst.canonicalKey, "Genesis 1:1")
            XCTAssertEqual(storedFirst.providerID, "sefaria")
            let location = TorahAssociationLocation(spaceId: model.workspace.spaceID,
                                                     target: .object(objectId: model.objectID))
            XCTAssertEqual(try TorahSemanticAnchorAssociation.decoding(storedFirst,
                location: location)?.anchor, first)
            let canonical = TorahAssociationPayloadCodec()
            let storedWire = try canonical.encodeDocument(.init(items: [storedFirst]))
            let independentFirst = try await fixture.associationRecords()
            XCTAssertEqual(independentFirst.count, 1)
            XCTAssertNil(independentFirst.first?.blockId)
            XCTAssertEqual(try canonical.encodeDocument(.init(items: independentFirst.map(\.item))), storedWire)

            let repeated = try await model.torah.link(result, to: firstContext, rawQuery: "Genesis 1:1")
            XCTAssertEqual(repeated.count, 1, "A retry of the same canonical source cannot create a second link.")
            XCTAssertEqual(repeated.first?.id, storedFirst.id)
            let ordinaryContext = TorahAssociationContext(spaceId: model.workspace.spaceID,
                                                           objectId: model.objectID, scope: .document)
            XCTAssertTrue(model.torah.cachedAssociations(for: ordinaryContext).isEmpty,
                          "An anchored source is never presented as a whole-document association.")

            await model.load()
            let secondRange = NSRange(location: 5, length: 1)
            model.select(blockIDs: [blockID], focusedBlockID: blockID, range: secondRange)
            let secondIntent = try await model.prepareSemanticAnchor(
                blockID: blockID, range: secondRange, visibleText: "מקור א")
            let second = try await model.applySemanticAnchor(secondIntent)
            try await fixture.settleDeferredReads()
            XCTAssertNotEqual(first, second)
            let secondContext = TorahAssociationContext(spaceId: model.workspace.spaceID,
                objectId: model.objectID, scope: .semantic(second))
            let secondValues = try await model.torah.link(result, to: secondContext, rawQuery: "Genesis 1:1")
            let storedSecond = try XCTUnwrap(secondValues.first)
            XCTAssertEqual(secondValues.count, 1)
            XCTAssertNotEqual(storedFirst.id, storedSecond.id,
                              "The same verse linked to two distinct text anchors has two canonical identities.")
            let independentBoth = try await fixture.associationRecords()
            XCTAssertEqual(independentBoth.count, 2)
            XCTAssertEqual(Set(try independentBoth.compactMap {
                try TorahSemanticAnchorAssociation.decoding($0.item, location: $0.location)?.anchor
            }), Set([first, second]))

            let prefix = "חדש "
            let prefixed = try AnyInlineMarkdown(try fixture.block().text)
                .replacing(displayRange: .init(location: 0, length: 0), withLiteral: prefix)
            try model.changeText(blockID: blockID, source: prefixed,
                displaySelection: .init(location: prefix.utf16.count, length: 0), renderedBlock: fixture.block())
            await model.flush()
            try await fixture.settleDeferredReads()
            guard case .resolved(let moved) = try await model.inspectSemanticAnchor(first) else {
                return XCTFail("The canonical source must remain attached to its actual edited native marker.")
            }
            XCTAssertEqual(moved.first?.range, .init(location: prefix.utf16.count, length: 4))
            XCTAssertEqual(moved.first?.text, "מקור")
            let retainedValues = try await model.torah.associationSnapshot(for: firstContext)
            XCTAssertEqual(retainedValues.count, 1)
            XCTAssertEqual(retainedValues.first?.id, storedFirst.id)

            let foreign = try PinkhaSemanticTextAnchor(spaceID: model.workspace.spaceID,
                objectID: model.objectID + "-foreign", id: first.id)
            do {
                try await model.torah.presentSemanticAnchorSources(foreign)
                XCTFail("A foreign document marker opened this document's source UI.")
            } catch PinkhaSemanticTextAnchorError.wrongDocument {}
            let beforeDenied = try await fixture.associationRecords()
            do {
                _ = try await model.torah.link(result, to: firstContext, rawQuery: "Genesis 1:1",
                                               isCurrentRequest: { false })
                XCTFail("A retired request wrote a source.")
            } catch is CancellationError {}
            let afterDenied = try await fixture.associationRecords()
            XCTAssertEqual(try canonical.encodeDocument(.init(items: beforeDenied.map(\.item))),
                           try canonical.encodeDocument(.init(items: afterDenied.map(\.item))))

            // Remove the actual marker through the ordinary editor write path.
            // Retain its canonical source until the user explicitly unlinks it.
            let removed = try AnyInlineMarkdown(try fixture.block().text)
                .replacing(displayRange: try XCTUnwrap(moved.first?.range), withLiteral: "")
            try model.changeText(blockID: blockID, source: removed,
                displaySelection: .init(location: prefix.utf16.count, length: 0), renderedBlock: fixture.block())
            await model.flush()
            try await fixture.settleDeferredReads()
            let missing = try await model.inspectSemanticAnchor(first)
            XCTAssertEqual(missing, .missing)
            let beforeMissing = try await fixture.associationRecords()
            do {
                _ = try await model.torah.link(result, to: firstContext, rawQuery: "Genesis 1:1")
                XCTFail("A missing anchor was recreated or silently retargeted.")
            } catch TorahSemanticAnchorResolutionError.missing {}
            let afterMissing = try await fixture.associationRecords()
            XCTAssertEqual(try canonical.encodeDocument(.init(items: beforeMissing.map(\.item))),
                           try canonical.encodeDocument(.init(items: afterMissing.map(\.item))))
            let removedLinks = try await model.torah.unlinkAssociation(storedFirst, from: firstContext)
            XCTAssertTrue(removedLinks.isEmpty)
            let finalRecords = try await fixture.associationRecords()
            XCTAssertEqual(finalRecords.map(\.item.id), [storedSecond.id])
            XCTAssertEqual(try TorahSemanticAnchorAssociation.decoding(finalRecords[0].item,
                location: finalRecords[0].location)?.anchor, second)
            XCTAssertEqual(model.torah.persistenceState, .saved)
        }
    }

    func testNativeBinRestoresExactObjectAndBodyAndRejectsRetiredPresentation() async throws {
        try await withDocument { fixture in
            let owner = fixture.owner
            let library = AnyLibraryPresentation(client: owner.client, session: owner.session,
                objects: owner.objects, blocks: owner.blocks, capabilities: owner.capabilities,
                lifetime: fixture.lifetime, recovery: AnyNativeLibraryRecovery(workspace: owner.workspace),
                personalNavigation: try XCTUnwrap(owner.personalNavigation))
            await library.open()
            if library.requiresSetup { await library.installWorkspace() }
            XCTAssertTrue(library.isReady)
            XCTAssertTrue(library.canWrite)
            let title = "שחזור סל מחזור " + UUID().uuidString
            await library.create(title: title, kind: .writingDocument, parentID: nil)
            let item = try XCTUnwrap(library.hierarchy?.items.first { $0.title == title })
            let schema = try XCTUnwrap(library.hierarchy?.schema)
            let store = try AnyGuardedHTTPHierarchyRecordStore(client: owner.client, workspace: owner.workspace,
                schema: schema, engineStartedAt: owner.session.engineStartedAt)
            let block = try AnyNativeBlockCreationIntent(workspace: owner.workspace,
                mutationID: Self.intentID(), objectID: item.objectID, type: "paragraph",
                text: "Archive and restore — הטקסט המקורי נשמר",
                style: .object(["nativeBinUnknown": .string("preserve")]),
                parentID: "", position: AnyLexicographicPosition.middle)
            let blockID = try await owner.session.perform { lease in
                try await owner.blocks.ensureBlock(block) { try await lease.validate() }
            }
            let document = try library.document(item.objectID)
            let documents = document.documents
            let before = try await owner.session.perform { lease in
                let row = try await store.readObject(objectID: item.objectID)
                let read = try await documents.read(objectID: item.objectID, lease: lease)
                return (row, read.snapshot.blocks.map(\.native))
            }
            XCTAssertEqual(before.1.count, 1)
            XCTAssertEqual(before.1.first?["id"]?.string, blockID)
            await library.remove(item)
            await library.refreshBin()
            XCTAssertEqual(library.binItems.map(\.id), [item.objectID])
            XCTAssertFalse(library.hierarchy?.itemsByID.keys.contains(item.objectID) ?? true)
            await library.restoreFromBin(objectID: item.objectID)
            XCTAssertTrue(library.binItems.isEmpty)
            XCTAssertEqual(library.hierarchy?.itemsByID[item.objectID]?.title, title)
            let restored = try await owner.session.perform { lease in
                let row = try await store.readObject(objectID: item.objectID)
                let read = try await documents.read(objectID: item.objectID, lease: lease)
                return (row, read.snapshot.blocks.map(\.native))
            }
            XCTAssertEqual(restored.0["any"]?["collections"], before.0["any"]?["collections"])
            XCTAssertEqual(restored.0[schema.collectionID], before.0[schema.collectionID])
            XCTAssertEqual(restored.1, before.1, "Restore must retain original native block IDs and bytes.")

            await library.remove(try XCTUnwrap(library.hierarchy?.itemsByID[item.objectID]))
            await library.refreshBin()
            XCTAssertEqual(library.binItems.map(\.id), [item.objectID])
            library.revoke()
            await library.restoreFromBin(objectID: item.objectID)
            let stillArchived = try await owner.session.perform { lease in
                let value = try await store.readObject(objectID: item.objectID)
                try await lease.validate(); return value
            }
            XCTAssertTrue(stillArchived["any"]?["collections"]?.array?.contains(.string("bin")) == true,
                          "A retired presentation must not restore through its old UI action.")
            await library.drain()
        }
    }

    private func withDocument(expectedBuild: AnyEmbeddedBuild = nativePublicationExpectedBuild,
        requiresStructuralDiscovery: Bool = false,
        _ body: @MainActor (NativePublicationFixture) async throws -> Void) async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, expectedBuild)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("native-publication-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.native.publication.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
        var accountID: String?
        var spaceID: String?
        var fixture: NativePublicationFixture?
        do {
            try await application.start(network: .official)
            let account = try await application.createAccount()
            accountID = account.id
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let space = try await application.createSpace(name: "Disposable editor publication")
            spaceID = space
            let owner = try await application.connectSpace(id: space)
            let personalNavigation = try XCTUnwrap(owner.personalNavigation,
                "The managed workspace must supply its native account binding.")
            if requiresStructuralDiscovery {
                guard owner.capabilities.structuralKeyboardQualified, owner.personalNavigation != nil else {
                    XCTFail("This new structural boundary requires the actual qualified native capability and owner.")
                    throw AnyNativeApplicationError.invalidConfiguration
                }
            }
            let operations = try AnyGuardedTorahOperationStore(client: owner.client, workspace: owner.workspace)
            let marker = try await AnyNoteBootstrap.install(client: owner.client, session: owner.session)
            try await owner.session.perform { lease in
                try await operations.repository.install { try await lease.validate() }
            }
            let intent = try AnyNativeObjectCreationIntent(workspace: owner.workspace,
                mutationID: Self.intentID(), typeID: "page",
                initialProperties: .object(["any": .object(["name": .string("בדיקת פרסום עורך")])]))
            let objectID = try await owner.session.perform { lease in
                try await owner.objects.ensureObject(intent) { try await lease.validate() }
            }
            let block = try AnyNativeBlockCreationIntent(workspace: owner.workspace,
                mutationID: Self.intentID(), objectID: objectID, type: "paragraph", text: "מקור א",
                style: .object(["pinkhaWritingDirection": .string("natural"),
                    "pinkhaTextAlignment": .string("natural"), "pinkhaAlignmentWasExplicit": .bool(false),
                    "publicationFixtureUnknown": .string("preserved")]),
                parentID: "", position: AnyLexicographicPosition.middle)
            let blockID = try await owner.session.perform { lease in
                try await owner.blocks.ensureBlock(block) { try await lease.validate() }
            }
            let lifetime = AnyUIPresentationLifetime()
            let model = try AnyDocumentPresentation(client: owner.client, session: owner.session,
                objects: owner.objects, blocks: owner.blocks, capabilities: owner.capabilities,
                operations: operations, noteMarker: marker, objectID: objectID, lifetime: lifetime,
                recovery: AnyNativeLibraryRecovery(workspace: owner.workspace),
                personalNavigation: personalNavigation)
            let gate = NativePublicationReadGate()
            model.editorReadOperation = { purpose, documents, objectID, lease in
                try await gate.read(purpose, documents: documents, objectID: objectID, lease: lease)
            }
            let access = try AnyHTTPTorahTargetAccess(client: owner.client, workspace: owner.workspace,
                allowedTypeIDs: owner.capabilities.allowedTargetTypes, documentTypePolicy: .nativeCanonicalEditorV1)
            let canonicalReader = try AnyTorahAssociationRepository(workspace: owner.workspace,
                store: operations, access: access)
            let associationReader = try AnySessionTorahAssociationRepository(session: owner.session,
                repository: canonicalReader, operations: operations)
            let value = NativePublicationFixture(owner: owner, model: model, gate: gate,
                lifetime: lifetime, blockID: blockID, associationReader: associationReader)
            fixture = value
            model.mount(surface: value.surface)
            await model.load()
            XCTAssertTrue(model.canMutate)
            XCTAssertEqual(try value.block().text, "מקור א")
            try await body(value)
            await value.finish()
            let remaining = await gate.pendingCount
            XCTAssertEqual(remaining, 0, "No paused read or continuation survives the fixture drain.")
            try await application.deleteSpace(id: space)
            spaceID = nil
            try await application.signOut()
            try await application.removeSavedAccount(id: account.id)
            await application.stop()
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            await fixture?.finish()
            if let spaceID { try? await application.deleteSpace(id: spaceID) }
            await application.stop()
            if let accountID {
                try? AnyNativeCredentialVault(service: credentialService).remove(accountID: accountID)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID)
            }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    private static func intentID() -> String {
        UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    }
}

@MainActor
private final class NativePublicationFixture {
    let owner: AnyNativeWorkspaceOwner
    let model: AnyDocumentPresentation
    let gate: NativePublicationReadGate
    let lifetime: AnyUIPresentationLifetime
    let blockID: String
    private let associationReader: AnySessionTorahAssociationRepository
    let surface = NativePublicationSurface()
    private var tasks: [Task<Void, Never>] = []

    init(owner: AnyNativeWorkspaceOwner, model: AnyDocumentPresentation, gate: NativePublicationReadGate,
         lifetime: AnyUIPresentationLifetime, blockID: String,
         associationReader: AnySessionTorahAssociationRepository) {
        self.owner = owner; self.model = model; self.gate = gate
        self.lifetime = lifetime; self.blockID = blockID; self.associationReader = associationReader
    }

    func associationRecords() async throws -> [TorahStoredAssociationRecord] {
        try await associationReader.listAssociationRecords(objectId: model.objectID, spaceId: owner.workspace.spaceID)
    }

    func block() throws -> AnyEditorBlock {
        try XCTUnwrap(model.read?.snapshot.blocks.first { $0.id == blockID })
    }

    func type(_ text: String) throws {
        let rendered = try block()
        let display = rendered.type == "code"
            ? AnyInlineMarkdown(literal: text).display : AnyInlineMarkdown(text).display
        try model.changeText(blockID: blockID, source: text,
            displaySelection: .init(location: display.utf16.count, length: 0), renderedBlock: rendered)
    }

    func read() async throws -> AnyEditorRead {
        let documents = model.documents, objectID = model.objectID
        return try await owner.session.perform { try await documents.read(objectID: objectID, lease: $0) }
    }

    func settleDeferredReads() async throws {
        guard let pending = model.pendingDeferredEditorRead else { return }
        let completion = NativePublicationCompletion()
        let observer = Task {
            await pending.value
            await completion.finish()
        }
        defer { observer.cancel() }
        do {
            for _ in 0..<2_000 {
                try Task.checkCancellation()
                if await completion.finished {
                    await observer.value
                    return
                }
                try await Task.sleep(for: .milliseconds(10))
            }
        } catch {
            pending.cancel()
            await observer.value
            throw error
        }
        // A failed barrier cancels only the owned deferred read before fixture
        // cleanup; it cannot leave an unstructured waiter or a native lease.
        pending.cancel()
        await observer.value
        throw NativePublicationGateError.timeout
    }

    func waitUntilSaved() async throws {
        for _ in 0..<2_000 {
            try Task.checkCancellation()
            if !model.hasPendingEdits, model.writeState == .saved { return }
            switch model.writeState {
            case .conflict, .uncertain, .failed: throw NativePublicationGateError.saveFailed
            default: break
            }
            try await Task.sleep(for: .milliseconds(10))
        }
        throw NativePublicationGateError.timeout
    }

    func start(_ action: @escaping @MainActor @Sendable () async -> Void) -> Task<Void, Never> {
        let task = Task { await action() }
        tasks.append(task)
        return task
    }

    func finish() async {
        await gate.releaseAll()
        for task in tasks { task.cancel() }
        for task in tasks { await task.value }
        tasks.removeAll()
        await lifetime.drain()
    }
}

@MainActor
private final class NativePublicationSurface: AnyEditorMountedSurface {
    let sceneID = UUID()
    var isForegroundMounted = true
    func isBlockVisible(_ id: String) -> Bool { true }
    func reveal(blockID: String, selection: NSRange?) {}
    func dismissKeyboard() {}
}

private actor NativePublicationCompletion {
    private(set) var finished = false
    func finish() { finished = true }
}

private enum NativePublicationGateError: Error { case timeout, unknownRead, injectedDeliveryFailure, saveFailed }

private actor NativePublicationReadGate {
    private struct Hold {
        let purpose: AnyDocumentReadPurpose
        var captured = false
        var outcome: Bool?
    }
    private var holds: [UUID: Hold] = [:]
    private var order: [UUID] = []
    var pendingCount: Int { holds.count }

    func arm(_ purpose: AnyDocumentReadPurpose) -> UUID {
        let id = UUID()
        holds[id] = .init(purpose: purpose); order.append(id)
        return id
    }

    func read(_ purpose: AnyDocumentReadPurpose, documents: AnyEditorDocumentStore,
              objectID: String, lease: AnyHostLease) async throws -> AnyEditorRead {
        let value = try await documents.read(objectID: objectID, lease: lease)
        guard let id = order.first(where: { holds[$0]?.purpose == purpose && holds[$0]?.captured == false }),
              var hold = holds[id] else { return value }
        hold.captured = true; holds[id] = hold
        defer { holds.removeValue(forKey: id); order.removeAll { $0 == id } }
        // Polling has an explicit bound and cancellation; no continuation can
        // outlive fixture cleanup or prevent the real native lease from draining.
        for _ in 0..<3_000 {
            try Task.checkCancellation()
            if let outcome = holds[id]?.outcome {
                if outcome { return value }
                throw NativePublicationGateError.injectedDeliveryFailure
            }
            try await Task.sleep(for: .milliseconds(10))
        }
        throw NativePublicationGateError.timeout
    }

    func waitUntilCaptured(_ id: UUID) async throws {
        for _ in 0..<2_000 {
            try Task.checkCancellation()
            guard let hold = holds[id] else { throw NativePublicationGateError.unknownRead }
            if hold.captured { return }
            try await Task.sleep(for: .milliseconds(10))
        }
        throw NativePublicationGateError.timeout
    }

    func release(_ id: UUID, fail: Bool = false) {
        guard var hold = holds[id] else { return }
        hold.outcome = !fail; holds[id] = hold
    }

    func releaseAll() {
        for id in order {
            guard var hold = holds[id] else { continue }
            hold.outcome = true; holds[id] = hold
        }
    }
}

#if PINKHA_DUAL_ENGINE_RUNTIME
extension NativeDocumentPublicationTests {
    /// Uses the real combined Any runtime and the SDK's durable transport.
    /// The producer callback is supplied at its public boundary; this does not
    /// certify a companion app launch or physical UIKit selection.
    func testMiniAppsNativeReplacementPreservesFormattingAndAcknowledgesAfterReadback() async throws {
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            let original = try await fixture.read()
            let formatted = "**מקור** א"
            try fixture.type(formatted)
            await fixture.model.flush()
            try await fixture.settleDeferredReads()
            let before = try await miniAppsFormattingReadback(
                fixture, markdown: formatted, previousVersion: original.nativeVersion)
            try await withMiniApps(fixture, operation: .replaceSelection,
                                  range: .init(location: 5, length: 1),
                                  items: [.init(kind: .text, text: "שלום")],
                                  expectedCapture: before) { request, result, store, journal in
                XCTAssertEqual(try store.pendingResults(sourceAppID: request.source.appID).count, 1)
                let preserved = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                XCTAssertFalse(preserved)
                let native = try await fixture.read()
                let block = try XCTUnwrap(native.snapshot.blocks.first { $0.id == fixture.blockID })
                XCTAssertEqual(block.text, "**מקור** שלום")
                XCTAssertEqual(block.native["style"], before.snapshot.blocks.first { $0.id == fixture.blockID }?.native["style"])
                XCTAssertEqual(native.snapshot.depthFirstIDs, before.snapshot.depthFirstIDs)
                let receipt = try XCTUnwrap(journal.load())
                XCTAssertTrue(receipt.plan.completed)
                XCTAssertEqual(receipt.plan.appliedBlocks, [fixture.blockID])
                XCTAssertEqual(receipt.dispatchVersions?[fixture.blockID], before.nativeVersion)
                XCTAssertTrue(try store.pendingResults(sourceAppID: request.source.appID).isEmpty)
                _ = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                let replayed = try await fixture.read()
                XCTAssertEqual(replayed.nativeVersion, native.nativeVersion)
                XCTAssertEqual(replayed.snapshot.blocks, native.snapshot.blocks)
            }
        }
    }

    func testMiniAppsNativeReturnPreservesNewerContentAndCreatesOneDurableResultBlock() async throws {
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            try await withMiniApps(fixture, operation: .replaceSelection,
                                  range: .init(location: 0, length: 4),
                                  items: [.init(kind: .text, text: "Returned result")]) { request, result, store, journal in
                try fixture.type("תוכן חדש שנשמר")
                await fixture.model.flush()
                try await fixture.settleDeferredReads()
                let preserved = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                XCTAssertTrue(preserved)
                let native = try await fixture.read()
                XCTAssertEqual(native.snapshot.blocks.first { $0.id == fixture.blockID }?.text, "תוכן חדש שנשמר")
                let additions = native.snapshot.blocks.filter { $0.text == "Returned result" }
                XCTAssertEqual(additions.count, 1)
                let receipt = try XCTUnwrap(journal.load())
                XCTAssertEqual(Set(receipt.plan.insertedBlocks.values), Set(additions.map(\.id)))
                XCTAssertTrue(receipt.plan.completed)
                XCTAssertTrue(receipt.plan.preservedNewerContent)
                XCTAssertTrue(try store.pendingResults(sourceAppID: request.source.appID).isEmpty)
                _ = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                let replayed = try await fixture.read()
                XCTAssertEqual(replayed.nativeVersion, native.nativeVersion)
                XCTAssertEqual(replayed.snapshot.blocks, native.snapshot.blocks)
            }
        }
    }

    func testMiniAppsNativeFileReturnReadsExactStoredBytesBeforeAcknowledging() async throws {
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            let payload = Data("שלום — native MiniApps attachment\n".utf8)
            try await withMiniApps(fixture, operation: .insert, range: nil, items: [],
                                  attachment: payload) { request, result, store, journal in
                _ = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                let receipt = try XCTUnwrap(journal.load())
                XCTAssertTrue(receipt.plan.completed)
                XCTAssertEqual(receipt.files.count, 1)
                let file = try XCTUnwrap(receipt.files["miniapps-result-0"])
                XCTAssertEqual(file.bytes, Int64(payload.count))
                XCTAssertEqual(file.sha256, AnyContentDigest.sha256(payload))
                XCTAssertEqual(file.name, "native-return.txt")
                XCTAssertEqual(file.mime, "text/plain")
                let client = fixture.owner.client, workspace = fixture.owner.workspace
                let digest = try await fixture.owner.session.perform { lease in
                    try await client.readFileContentDigest(spaceID: workspace.spaceID,
                        fileID: file.fileID, size: file.bytes, mime: file.mime,
                        authorize: { try await lease.validate() })
                }
                XCTAssertEqual(digest.byteCount, Int64(payload.count))
                XCTAssertEqual(digest.sha256, AnyContentDigest.sha256(payload))
                XCTAssertTrue(try store.pendingResults(sourceAppID: request.source.appID).isEmpty)
                _ = try await AnyMiniAppsResultApplier.apply(
                    request: request, result: result, document: fixture.model, store: store)
                XCTAssertEqual(try journal.load()?.files["miniapps-result-0"]?.fileID, file.fileID)
                XCTAssertEqual(try journal.load()?.files.count, 1)
            }
        }
    }

    func testRetiredMiniAppsDocumentCannotWriteOrAcknowledgeItsNativeReturn() async throws {
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            try await withMiniApps(fixture, operation: .replaceSelection,
                                  range: .init(location: 0, length: 4),
                                  items: [.init(kind: .text, text: "must remain pending")]) { request, result, store, _ in
                let before = try await fixture.read()
                fixture.model.unmount()
                do {
                    _ = try await AnyMiniAppsResultApplier.apply(
                        request: request, result: result, document: fixture.model, store: store)
                    XCTFail("A retired editor accepted a MiniApps mutation.")
                } catch AnyHostError.sessionClosed {}
                let after = try await fixture.read()
                XCTAssertEqual(after.nativeVersion, before.nativeVersion)
                XCTAssertEqual(after.snapshot.blocks, before.snapshot.blocks)
                XCTAssertEqual(try store.pendingResults(sourceAppID: request.source.appID).map(\.requestID), [request.id])
            }
        }
    }

    func testIssuedMiniAppsNativeMutationDoesNotAppendAfterLaterUserEdit() async throws {
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            try await withMiniApps(fixture, operation: .replaceSelection,
                                  range: .init(location: 0, length: 4),
                                  items: [.init(kind: .text, text: "Returned")]) { request, result, store, journal in
                let before = try await fixture.read()
                var receipt = AnyMiniAppsJournalRecord(requestDigest: journal.requestDigest,
                    resultDigest: journal.resultDigest,
                    plan: try PinkhaMiniAppsEditPlanner.make(request: request, result: result))
                receipt.dispatchVersions?[fixture.blockID] = before.nativeVersion
                try journal.save(receipt)
                // Reproduce the uncertain dispatch boundary with two real
                // native saves. No final receipt or bridge ACK is fabricated.
                try fixture.type("Returned א")
                await fixture.model.flush()
                try await fixture.settleDeferredReads()
                try fixture.type("עריכת המשתמש אחרי החזרה")
                await fixture.model.flush()
                try await fixture.settleDeferredReads()
                let newer = try await fixture.read()
                do {
                    _ = try await AnyMiniAppsResultApplier.apply(
                        request: request, result: result, document: fixture.model, store: store)
                    XCTFail("An uncertain prior dispatch appended a duplicate return.")
                } catch MiniAppBridgeError.selectionChanged {}
                let after = try await fixture.read()
                XCTAssertEqual(after.nativeVersion, newer.nativeVersion)
                XCTAssertEqual(after.snapshot.blocks, newer.snapshot.blocks)
                XCTAssertFalse(try XCTUnwrap(journal.load()).plan.completed)
                XCTAssertEqual(try store.pendingResults(sourceAppID: request.source.appID).map(\.requestID), [request.id])
            }
        }
    }

    /// These two cases exercise the real mounted UIKit coordinator, native
    /// mutation/readback, durable receipt and SDK ACK. Only producer records are
    /// supplied at the SDK boundary; companion execution belongs to the paired
    /// UI cases and is never claimed by this fixture.
    func testMountedMiniAppsLatestCallbackDrainsOlderResultBeforeItsOwnAcknowledgement() async throws {
        executionTimeAllowance = 300
        continueAfterFailure = false
        try requireMountedMiniAppsInputs()
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            try await withMountedMiniAppsEditor(fixture) { editor in
                let pair = try await mountedMiniAppsPair(fixture, editor: editor)
                let router = AnyMiniAppsReturnRouter.shared
                // Both records are real durable pending results. Receiving R2
                // synchronously starts consumption of the older R1. The normal
                // library routing callback then marks R2 navigating while that
                // one existing task owns the document.
                XCTAssertTrue(router.receive(try XCTUnwrap(pair.requests[1].callbackURL(for: pair.results[1]))))
                router.didRoute(accountID: fixture.model.workspace.accountID,
                    spaceID: fixture.model.workspace.spaceID, objectID: fixture.model.objectID)
                XCTAssertNil(router.pendingObject(accountID: fixture.model.workspace.accountID,
                    spaceID: fixture.model.workspace.spaceID),
                    "R2 is already navigating; an unrelated navigation event must not be needed to drain it.")
                try await verifyMountedMiniAppsPair(pair, fixture: fixture, editor: editor,
                    reportName: "miniapps-mounted-latest-callback.json",
                    trigger: "R2 callback followed synchronously by the original didRoute boundary")
            }
        }
    }

    func testMountedMiniAppsSingleConsumptionDrainsBothAlreadyPendingResults() async throws {
        executionTimeAllowance = 300
        continueAfterFailure = false
        try requireMountedMiniAppsInputs()
        try await withDocument(expectedBuild: .pinkhaUnifiedV1) { fixture in
            try await withMountedMiniAppsEditor(fixture) { editor in
                let pair = try await mountedMiniAppsPair(fixture, editor: editor)
                // No callbacks, synthetic revision events or repeated consumes
                // help the second result. Only successful task completion may
                // continue the original coordinator after its task is cleared.
                fixture.model.consumeMiniAppsResults()
                try await verifyMountedMiniAppsPair(pair, fixture: fixture, editor: editor,
                    reportName: "miniapps-mounted-single-consume.json",
                    trigger: "one original consumeMiniAppsResults call with two pending results")
            }
        }
    }

    /// The future structural-qualified native product is required explicitly.
    /// This exercises the real mounted MiniApps mutation owner and native CAS
    /// boundary; it does not claim companion execution or structural editing.
    func testMountedMiniAppsMutationRefusesAfterStructuralDiscoveryStarts() async throws {
        executionTimeAllowance = 300
        continueAfterFailure = false
        try requireMountedMiniAppsInputs()
        try await withDocument(expectedBuild: .pinkhaUnifiedV1, requiresStructuralDiscovery: true) { fixture in
            try await withMountedMiniAppsEditor(fixture) { _ in
                let model = fixture.model
                XCTAssertTrue(model.canMountStructuralSurface)
                XCTAssertFalse(model.blocksLegacyStructuralAccess)
                let before = try await fixture.read()
                let held = await fixture.gate.arm(.mutationReadback)
                let outcome = MiniAppsStructuralRevocationOutcome()
                let documents = model.documents, objectID = model.objectID, blockID = fixture.blockID
                let gate = fixture.gate
                let mutation = fixture.start {
                    do {
                        try await model.performMiniAppsMutation { lease, authorize in
                            // The existing bounded gate delays only delivery of
                            // an actual native read, before the next real write.
                            let current = try await gate.read(.mutationReadback,
                                documents: documents, objectID: objectID, lease: lease)
                            try await authorize()
                            let edit = try documents.prepareTextEdit(current, blockID: blockID,
                                inlineMarkdown: "Must remain unapplied after structural discovery")
                            let receipt = try await documents.apply(edit, lease: lease, authorize: authorize)
                            guard receipt.readback == .verifiedCurrent else { throw AnyHostError.writeUncertain }
                            let readback = try await documents.read(objectID: objectID, lease: lease)
                            return ((), readback, receipt.undo)
                        }
                        outcome.completed = true
                    } catch AnyHostError.changedDocument {
                        outcome.refused = true
                    } catch {
                        outcome.failure = String(describing: error)
                    }
                }
                try await gate.waitUntilCaptured(held)
                XCTAssertTrue(model.isApplyingMiniApps)
                // This is the same action as the document's ordinary Refresh.
                // Discovery refuses the in-flight mutation but must also revoke
                // that mutation's subsequent dispatch/publication authority.
                await model.retryObservation()
                XCTAssertTrue(model.blocksLegacyStructuralAccess)
                XCTAssertFalse(model.canMutate)
                await gate.release(held)
                await mutation.value
                XCTAssertTrue(outcome.refused)
                XCTAssertFalse(outcome.completed)
                XCTAssertNil(outcome.failure)
                XCTAssertFalse(model.isApplyingMiniApps)
                let after = try await fixture.read()
                XCTAssertEqual(after.nativeVersion, before.nativeVersion)
                XCTAssertEqual(after.snapshot, before.snapshot)
                XCTAssertEqual(model.read?.snapshot, before.snapshot)
                XCTAssertEqual(model.workspace, fixture.owner.workspace)
                XCTAssertTrue(model.blocksLegacyStructuralAccess)
            }
        }
    }

    @MainActor
    private final class MiniAppsStructuralRevocationOutcome {
        var completed = false
        var refused = false
        var failure: String?
    }

    private struct MountedMiniAppsPair {
        let store: MiniAppBridgeStore
        let before: AnyEditorRead
        let requests: [MiniAppInvocation]
        let results: [MiniAppResult]
        let journals: [AnyMiniAppsJournal]
        let texts: [String]
        let owner: UUID
    }

    private func requireMountedMiniAppsInputs() throws {
        let environment = ProcessInfo.processInfo.environment
        guard environment["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1",
              let bundle = environment["PINKHA_MINIAPPS_SOURCE_BUNDLE"], !bundle.isEmpty,
              bundle == Bundle.main.bundleIdentifier,
              AnyEmbeddedBuild.linked == .pinkhaUnifiedV1 else {
            XCTFail("The mounted native fixture requires the explicitly owned current unified App.")
            throw AnyNativeApplicationError.invalidConfiguration
        }
        for (key, length) in [("PINKHA_MINIAPPS_SOURCE_SHA", 40),
                              ("PINKHA_CURRENT_NATIVE_SOURCE_MANIFEST_SHA256", 64),
                              ("PINKHA_CURRENT_NATIVE_PRODUCTS_SHA256", 64)] {
            let value = try XCTUnwrap(environment[key])
            guard value.range(of: "^[a-f0-9]{\(length)}$", options: .regularExpression) != nil else {
                XCTFail("An actual source/product binding is required: " + key)
                throw AnyNativeApplicationError.invalidConfiguration
            }
        }
        guard let runID = environment["PINKHA_MINIAPPS_EXECUTION_ID"], !runID.isEmpty else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        _ = try MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared")
    }

    private func withMountedMiniAppsEditor(
        _ fixture: NativePublicationFixture,
        body: @MainActor (AnyNativeEditorController) async throws -> Void
    ) async throws {
        fixture.model.unmount()
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
            .first { $0.activationState == .foregroundActive })
        let previousKeyWindow = scene.windows.first { $0.isKeyWindow }
        let window = UIWindow(windowScene: scene)
        // Mount the actual controller without the surrounding SwiftUI view's
        // revision/foreground retry handlers. Those real UI handlers are covered
        // by paired UI; here they must not conceal a missing task continuation.
        let editor = AnyNativeEditorController(presentation: fixture.model)
        let host = UINavigationController(rootViewController: editor)
        window.rootViewController = host
        window.makeKeyAndVisible()
        host.view.layoutIfNeeded()
        defer {
            fixture.model.unmount()
            window.isHidden = true
            window.rootViewController = nil
            previousKeyWindow?.makeKeyAndVisible()
        }
        try await mountedMiniAppsWait("The original UIKit editor never acquired its foreground mount.") {
            editor.viewIfLoaded?.window === window &&
                fixture.model.surface === editor && fixture.model.isMounted &&
                fixture.model.canMutate && !fixture.model.isLoading && !fixture.model.hasPendingEdits &&
                editor.isBlockVisible(fixture.blockID)
        }
        XCTAssertTrue(fixture.model.surface === editor)
        // The actual SwiftUI document performs this original registration on
        // appearance. Do it before this fixture publishes either result, then
        // leave its revision/foreground retry callbacks out of the drain test.
        fixture.model.consumeMiniAppsResults()
        try await body(editor)
    }

    private func mountedMiniAppsPair(
        _ fixture: NativePublicationFixture, editor: AnyNativeEditorController
    ) async throws -> MountedMiniAppsPair {
        let document = fixture.model
        let origin = AnyMiniAppsCapturedContext.SelectionOrigin(
            blockIDs: document.selectedBlockIDs, focusedBlockID: document.focusedBlockID,
            range: document.selectedTextRange, visibleText: nil)
        let captured = try await AnyMiniAppsCapturedContext.capture(
            document: document, editor: editor, origin: origin)
        let before = try await fixture.read()
        let store = try MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared")
        let created = Date()
        let suffix = UUID().uuidString
        let texts = ["Mounted older R1 " + suffix, "Mounted newer R2 " + suffix]
        let requests = texts.enumerated().map { index, _ in
            MiniAppInvocation(appID: "native-mounted-coordinator-boundary-fixture",
                source: captured.source, inputs: captured.inputs, operation: .insert,
                callbacks: AnyMiniAppsCodec.callbacks, createdAt: created.addingTimeInterval(Double(index) / 1_000))
        }
        let results = zip(requests, texts).map {
            MiniAppResult(requestID: $0.0.id, operation: .insert, items: [.init(kind: .text, text: $0.1)])
        }
        let journals = try zip(requests, results).map {
            try AnyMiniAppsJournal(request: $0.0, result: $0.1,
                workspace: fixture.model.workspace, objectID: fixture.model.objectID)
        }
        for journal in journals { XCTAssertNil(try journal.load(), "The native receipts must be produced by the real applier.") }
        for (request, result) in zip(requests, results) {
            try store.enqueue(request)
            try store.complete(result)
        }
        let ids = Set(requests.map(\.id))
        XCTAssertEqual(try store.pendingResults(sourceAppID: captured.source.appID)
            .filter { ids.contains($0.requestID) }.map(\.requestID), requests.map(\.id))
        return .init(store: store, before: before, requests: requests, results: results,
            journals: journals, texts: texts, owner: fixture.model.mountedOwnerID)
    }

    private func verifyMountedMiniAppsPair(
        _ pair: MountedMiniAppsPair, fixture: NativePublicationFixture,
        editor: AnyNativeEditorController, reportName: String, trigger: String
    ) async throws {
        let ids = Set(pair.requests.map(\.id))
        try await mountedMiniAppsWait("A successful mounted R1 did not drain the pending R2.") {
            let pending = try pair.store.pendingResults(sourceAppID: pair.requests[0].source.appID)
            return !pending.contains { ids.contains($0.requestID) }
        }
        XCTAssertEqual(fixture.model.mountedOwnerID, pair.owner)
        XCTAssertTrue(fixture.model.surface === editor && editor.isForegroundMounted)
        let after = try await fixture.read()
        XCTAssertNotEqual(after.nativeVersion, pair.before.nativeVersion)
        XCTAssertEqual(after.snapshot.depthFirstIDs.count, pair.before.snapshot.depthFirstIDs.count + 2)
        XCTAssertEqual(Set(after.snapshot.depthFirstIDs).count, after.snapshot.depthFirstIDs.count)
        let oldBlock = try XCTUnwrap(pair.before.snapshot.blocks.first { $0.id == fixture.blockID })
        let newBlock = try XCTUnwrap(after.snapshot.blocks.first { $0.id == fixture.blockID })
        XCTAssertEqual(newBlock.text, oldBlock.text)
        XCTAssertEqual(newBlock.native["style"], oldBlock.native["style"])
        var actualReceipts: [[String: Any]] = []
        for index in pair.requests.indices {
            let receipt = try XCTUnwrap(pair.journals[index].load())
            XCTAssertTrue(receipt.plan.completed)
            let added = after.snapshot.blocks.filter { $0.text == pair.texts[index] }
            XCTAssertEqual(added.count, 1)
            XCTAssertEqual(Set(receipt.plan.insertedBlocks.values), Set(added.map(\.id)))
            let receiptBytes = try Data(contentsOf: pair.journals[index].url)
            actualReceipts.append([
                "requestID": pair.requests[index].id.uuidString.lowercased(),
                "nativeBlockIDs": added.map(\.id),
                "receiptSHA256": AnyContentDigest.sha256(receiptBytes),
                "wholeOriginalReceiptBase64": receiptBytes.base64EncodedString()
            ])
        }
        XCTAssertEqual(fixture.model.read?.snapshot.blocks, after.snapshot.blocks)
        XCTAssertNil(AnyMiniAppsReturnRouter.shared.pendingObject(accountID: fixture.model.workspace.accountID,
            spaceID: fixture.model.workspace.spaceID))
        // Re-deliver both genuine local callback identities. These already
        // acknowledged requests may not schedule another native mutation.
        for (request, result) in zip(pair.requests, pair.results) {
            XCTAssertTrue(AnyMiniAppsReturnRouter.shared.receive(try XCTUnwrap(request.callbackURL(for: result))))
        }
        let replayed = try await fixture.read()
        XCTAssertEqual(replayed.nativeVersion, after.nativeVersion)
        XCTAssertEqual(replayed.snapshot.blocks, after.snapshot.blocks)
        let environment = ProcessInfo.processInfo.environment
        let report: [String: Any] = [
            "status": "ACTUAL_MOUNTED_NATIVE_COORDINATOR_PASS",
            "sourceSHA": try XCTUnwrap(environment["PINKHA_MINIAPPS_SOURCE_SHA"]),
            "nativeSourceManifestSHA256": try XCTUnwrap(environment["PINKHA_CURRENT_NATIVE_SOURCE_MANIFEST_SHA256"]),
            "nativeProductsSHA256": try XCTUnwrap(environment["PINKHA_CURRENT_NATIVE_PRODUCTS_SHA256"]),
            "runID": try XCTUnwrap(environment["PINKHA_MINIAPPS_EXECUTION_ID"]),
            "trigger": trigger, "engine": "any", "actualUIKitController": String(describing: type(of: editor)),
            "accountID": fixture.model.workspace.accountID, "spaceID": fixture.model.workspace.spaceID,
            "documentID": fixture.model.objectID, "nativeVersionBefore": pair.before.nativeVersion,
            "nativeVersionAfter": after.nativeVersion, "originalBlockID": fixture.blockID,
            "returnedTexts": pair.texts, "actualReceipts": actualReceipts,
            "producerBoundaryFixtureRecords": 2, "companionExecutionClaim": false,
            "physicalGestureClaim": false, "callbackReplays": 2
        ]
        let support = try FileManager.default.url(for: .applicationSupportDirectory,
            in: .userDomainMask, appropriateFor: nil, create: true)
        let output = support.appendingPathComponent(reportName)
        try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
            .write(to: output, options: .withoutOverwriting)
    }

    private func mountedMiniAppsWait(
        _ message: String, _ predicate: @MainActor () throws -> Bool
    ) async throws {
        let clock = ContinuousClock(), deadline = clock.now.advanced(by: .seconds(60))
        while try !predicate() {
            try Task.checkCancellation()
            guard clock.now < deadline else {
                XCTFail(message)
                throw NativePublicationGateError.timeout
            }
            try await Task.sleep(for: .milliseconds(20))
        }
    }

    private func miniAppsFormattingReadback(
        _ fixture: NativePublicationFixture, markdown: String, previousVersion: String
    ) async throws -> AnyEditorRead {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(10))
        while clock.now < deadline {
            try Task.checkCancellation()
            let read = try await fixture.read()
            if read.nativeVersion != previousVersion,
               let block = read.snapshot.blocks.first(where: { $0.id == fixture.blockID }),
               block.text.utf8.elementsEqual(markdown.utf8) {
                return read
            }
            try await Task.sleep(for: .milliseconds(20))
        }
        XCTFail("The formatted MiniApps seed never appeared in a new native revision.")
        throw NativePublicationGateError.timeout
    }

    private func withMiniApps(
        _ fixture: NativePublicationFixture, operation: MiniAppOperation, range: NSRange?,
        items: [MiniAppContent], attachment: Data? = nil, expectedCapture: AnyEditorRead? = nil,
        body: @MainActor (MiniAppInvocation, MiniAppResult, MiniAppBridgeStore, AnyMiniAppsJournal) async throws -> Void
    ) async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(
            "native-miniapps-" + UUID().uuidString, isDirectory: true)
        let store = try MiniAppBridgeStore(containerURL: root)
        defer { try? FileManager.default.removeItem(at: root) }
        let read = try await fixture.read(), model = fixture.model
        if let expectedCapture {
            let readyBlock = try XCTUnwrap(expectedCapture.snapshot.blocks.first { $0.id == fixture.blockID })
            let capturedBlock = try XCTUnwrap(read.snapshot.blocks.first { $0.id == fixture.blockID })
            guard read.nativeVersion == expectedCapture.nativeVersion,
                  read.snapshot.revision == expectedCapture.snapshot.revision,
                  AnyMiniAppsBlockMetadata(capturedBlock).matchesExactly(AnyMiniAppsBlockMetadata(readyBlock)) else {
                XCTFail("MiniApps capture did not match the verified native formatting seed.")
                throw AnyHostError.changedDocument
            }
        }
        let snapshots = try read.snapshot.depthFirstIDs.map { id -> PinkhaMiniAppsBlockSnapshot in
            let block = try XCTUnwrap(read.snapshot.blocks.first { $0.id == id })
            return try AnyMiniAppsBlockMetadata(block).snapshot(id: id)
        }
        let selection: MiniAppTextSelection?
        if let range {
            let block = try XCTUnwrap(snapshots.first { $0.id == fixture.blockID })
            let selected = try XCTUnwrap(Range(range, in: block.text))
            selection = .init(location: range.location, length: range.length,
                              text: String(block.text[selected]), blockIDs: [fixture.blockID])
        } else { selection = nil }
        let appID = try XCTUnwrap(AnyMiniAppsCodec.sourceAppID)
        let source = MiniAppSourceContext(appID: appID, displayName: "Pinkha native acceptance",
            documentID: model.objectID, revision: read.snapshot.revision, selection: selection,
            documentText: snapshots.map(\.text).joined(separator: "\n"), metadata: [
                PinkhaMiniAppsEngineScope.metadataKey: PinkhaMiniAppsEngineScope.any.rawValue,
                "anytype.accountID": model.workspace.accountID,
                "anytype.spaceID": model.workspace.spaceID,
                "anytype.blocks": String(decoding: try AnyMiniAppsCodec.encode(snapshots), as: UTF8.self),
                "anytype.nativeVersion": read.nativeVersion
            ])
        let request = MiniAppInvocation(appID: "native-publication-boundary-fixture",
                                       source: source, operation: operation)
        var outputs = items
        if let attachment {
            outputs.append(try store.writeAttachment(attachment, name: "native-return.txt",
                                                      typeIdentifier: "public.plain-text"))
        }
        let result = MiniAppResult(requestID: request.id, operation: operation, items: outputs)
        try store.enqueue(request)
        try store.complete(result)
        let journal = try AnyMiniAppsJournal(request: request, result: result,
                                             workspace: model.workspace, objectID: model.objectID)
        defer { try? FileManager.default.removeItem(at: journal.url) }
        try await body(request, result, store, journal)
    }
}
#endif
#endif
