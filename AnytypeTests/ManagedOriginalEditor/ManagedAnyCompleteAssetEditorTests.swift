#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import Foundation
import QuickLook
import UIKit
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost
import Services
import UnifiedDocumentsSDK
@testable import PinkhaAnyOriginalEditor

/// Component tests of the actual original view models, view/preview lifecycle,
/// immutable selection, and original document owner. The typed rows below are
/// explicitly synthetic presentation/readiness DATA. No engine, Store, native
/// ACK, opaque selected owner or document-saved event is supplied by this fixture.
@MainActor
final class ManagedAnyCompleteAssetEditorTests: XCTestCase {
    func testOriginalFileAndImageModelsUseTypedRowsWithoutHeartFileIdentities() throws {
        for presentation in [AnyStructuralManagedAssetPresentation.file, .pdf, .image] {
            let f = try AssetViewData(presentation: presentation)
            let document = AssetViewDocument(reference: f.observed.reference)
            let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
                spaceId: document.spaceId), lifetimeDocument: document)
            let media = AssetPresentationServices(row: f.row, document: document, owner: owner)
            let projection = try ManagedAnyCompleteProjection(read: f.read.window,
                reference: f.observed.reference, title: "Asset component", assetRead: f.read)
            let info = try XCTUnwrap(projection.children.first { $0.id == f.row.blockID })
            XCTAssertEqual(info.content, .unsupported, "Do not impersonate a Heart BlockFile")
            XCTAssertEqual(projection.assetIDs, [f.row.blockID])
            XCTAssertTrue(projection.editableIDs.isEmpty)
            XCTAssertEqual(projection.retainedRead.editor.blocks.map(\.canonicalContent),
                           f.read.window.editor.blocks.map(\.canonicalContent))
            let provider = BlockModelInfomationProvider(document: document, info: info,
                                                        publicationLifetime: document.editorWriteLifetime)
            var previews: [ManagedAnyAssetRow] = []
            if presentation == .image {
                let model = BlockImageViewModel(documentId: document.objectId, spaceId: document.spaceId,
                    blockInformationProvider: provider, managedMedia: media,
                    onPreview: { row, _ in previews.append(row) })
                XCTAssertNil(model.fileData)
                _ = model.makeContentConfiguration(maxWidth: 320)
                model.didSelectRowInTableView(editorEditingState: .readonly)
                XCTAssertEqual(previews, [f.row])
                document.editorWriteLifetime.markUnavailable()
                model.didSelectRowInTableView(editorEditingState: .readonly)
            } else {
                let model = BlockFileViewModel(informationProvider: provider, documentId: document.objectId,
                    spaceId: document.spaceId, managedMedia: media, onPreview: { previews.append($0) })
                _ = model.makeContentConfiguration(maxWidth: 320)
                model.didSelectRowInTableView(editorEditingState: .readonly)
                XCTAssertEqual(previews, [f.row])
                let configuration = BlockFileConfiguration(managedRow: f.row)
                XCTAssertNil(configuration.data)
                let view = BlockFileView(frame: .zero)
                view.update(with: configuration)
                XCTAssertEqual(Data((view.titleView.text ?? "").utf8), Data(f.row.name.utf8))
                XCTAssertEqual(view.sizeView.text, ByteCountFormatter.fileFormatter.string(fromByteCount: f.row.size))
                document.editorWriteLifetime.markUnavailable()
                model.didSelectRowInTableView(editorEditingState: .readonly)
            }
            XCTAssertEqual(previews.count, 1, "The retained row cannot open after owner revocation")
            XCTAssertEqual(media.refusals.count, 1)
            XCTAssertTrue(owner.isRetired)
            XCTAssertEqual(owner.pendingOperationCount, 0)
            XCTAssertFalse(media.canAppend)
        }
    }

    func testOriginalImageViewRejectsLateContentAfterOwnerRevocation() async throws {
        let f = try AssetViewData(presentation: .image)
        let document = AssetViewDocument(reference: f.observed.reference)
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document)
        let media = AssetPresentationServices(row: f.row, document: document, owner: owner)
        let started = expectation(description: "Original image view requested content")
        media.imageStarted = started
        let view = BlockImageContentView(frame: .zero)
        let configuration = BlockImageConfiguration(blockId: f.row.blockID, maxWidth: 320,
            alignment: .left, managedRow: f.row, managedMedia: media, imageViewTapHandler: { _ in })
        XCTAssertNil(configuration.fileData)
        view.update(with: configuration)
        await fulfillment(of: [started], timeout: 1)
        let imageView = try XCTUnwrap(view.subviews.compactMap { $0 as? UIImageView }.first)
        document.editorWriteLifetime.markUnavailable()
        media.invalidation.send(())
        let returned = expectation(description: "Admitted presentation read returned")
        media.imageReturned = returned
        media.finishImage(UIImage())
        await fulfillment(of: [returned], timeout: 1)
        await Task.yield()
        XCTAssertTrue(media.imageFinished)
        XCTAssertNil(imageView.image)
        XCTAssertNil(media.row(blockID: f.row.blockID))
        XCTAssertTrue(view.gestureRecognizers?.allSatisfy { !$0.isEnabled } ?? false)
        XCTAssertTrue(media.errors.isEmpty, "Cancellation is not a fabricated saved failure")
    }

    func testOriginalOwnerDrainsAdmittedReadButRejectsPostRevocationDelivery() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document)
        let entered = expectation(description: "Original owner admitted the read")
        let gate = AssetReadGate(entered: entered)
        let task = Task { @MainActor in
            try await owner.performRead(contextId: document.objectId, spaceId: document.spaceId) {
                await gate.read()
            }
        }
        await fulfillment(of: [entered], timeout: 1)
        XCTAssertEqual(owner.pendingOperationCount, 1)
        let closing = document.editorWriteLifetime.beginClosing()
        XCTAssertThrowsError(try owner.validateDocument(document))
        XCTAssertFalse(owner.isDrained, "Revocation does not erase admitted original work")
        gate.finish(Data("late content".utf8))
        do { _ = try await task.value; XCTFail("A retired owner must reject content delivery") }
        catch { XCTAssertEqual(error as? EditorDocumentWriteError, .completedWithoutOwnership(.retired)) }
        XCTAssertTrue(owner.isDrained)
        XCTAssertEqual(owner.pendingOperationCount, 0)
        closing.cancel()
        XCTAssertThrowsError(try owner.validateDocument(document), "Closing completion cannot revive the old generation")
    }

    func testOriginalSelectionIsRetainedOnceAndAppendRemainsSeparateFromReference() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let directory = try privateDirectory(); defer { try? FileManager.default.removeItem(at: directory) }
        let url = directory.appendingPathComponent("selected.pdf")
        let original = Data("first selected bytes\u{0}e\u{301}".utf8)
        try original.write(to: url, options: .withoutOverwriting)
        let source = try await AnyManagedAssetSource.read(fileURL: url)
        let input = try AnyStructuralManagedAssetAppendCapture(read: f.read.window,
            objectID: f.observed.reference.nativeObjectID, source: source,
            name: "מסמך e\u{301}.pdf", mime: "application/pdf", consent: true)
        let capture = ManagedAnyCompleteAssetCapture(base: f.observed, revision: 7, input: .append(input, source))
        try Data("later file contents".utf8).write(to: url)
        XCTAssertEqual(source.copyContents(), original)
        XCTAssertEqual(capture.publicDraft.contentSize, Int64(original.count))
        XCTAssertEqual(capture.publicDraft.contentSHA256, AnyContentDigest.sha256(original))
        XCTAssertEqual(capture.publicDraft.request, input.request)
        XCTAssertEqual(capture.publicDraft.request["Contract"]?.string, AnyStructuralManagedAssetContract.append)
        XCTAssertNil(capture.publicDraft.request["Operation"], "Appending has no implicit editor reference")
        XCTAssertEqual(capture.publicDraft.revision, 7)
        let reference = try AnyStructuralManagedAssetReferenceOperation.insert(f.row.value.assetRecord,
            presentation: .pdf, relativeTo: f.otherBlockID, placement: .after)
        let separate = try AnyStructuralManagedAssetReferenceCapture(read: f.read.window,
            objectID: f.observed.reference.nativeObjectID, operation: reference)
        XCTAssertNotEqual(separate.operationID, input.operationID)
        XCTAssertEqual(separate.request["Contract"]?.string, AnyStructuralManagedAssetContract.reference)
        XCTAssertFalse(f.observed.capabilities.runtimeQualified)
        XCTAssertFalse(f.observed.capabilities.keyboardActivated)
        XCTAssertFalse(f.observed.assetJournalInspected)
    }

    func testPreviewUsesOriginalQuickLookAndRemovesOnlyItsUnchangedPrivateCopy() async throws {
        let directory = try privateDirectory(); defer { try? FileManager.default.removeItem(at: directory) }
        let original = Data("bounded presentation bytes".utf8)
        let url = directory.appendingPathComponent(UUID().uuidString + ".pdf")
        try original.write(to: url, options: .withoutOverwriting)
        let item = try ManagedAnyAssetPreviewItem(url: url, directory: directory,
            title: "מסמך e\u{301}.pdf", digest: AnyContentDigest.sha256(original))
        var finishes = 0; item.onFinish = { finishes += 1 }
        let controller = AnytypePreviewController(managedItem: item, sourceView: nil)
        XCTAssertEqual(controller.numberOfPreviewItems(in: controller), 1)
        XCTAssertTrue(controller.previewController(controller, previewItemAt: 0) === item)
        XCTAssertEqual(item.previewItemURL, url)
        XCTAssertEqual(item.previewItemTitle, "מסמך e\u{301}.pdf")
        XCTAssertEqual(controller.previewController(controller, editingModeFor: item), .disabled)
        controller.previewControllerDidDismiss(controller)
        await item.close()
        XCTAssertEqual(finishes, 1)
        XCTAssertNil(item.previewItemURL)
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))

        let changedURL = directory.appendingPathComponent(UUID().uuidString + ".pdf")
        try original.write(to: changedURL, options: .withoutOverwriting)
        let changed = try ManagedAnyAssetPreviewItem(url: changedURL, directory: directory,
            title: "retained", digest: AnyContentDigest.sha256(original))
        let replacement = Data("changed bytes must remain".utf8)
        try replacement.write(to: changedURL)
        changed.finish()
        XCTAssertEqual(try Data(contentsOf: changedURL), replacement)
        XCTAssertNil(changed.previewItemURL)

        let replacedURL = directory.appendingPathComponent(UUID().uuidString + ".pdf")
        try original.write(to: replacedURL, options: .withoutOverwriting)
        let replaced = try ManagedAnyAssetPreviewItem(url: replacedURL, directory: directory,
            title: "original inode", digest: AnyContentDigest.sha256(original))
        let retainedOld = directory.appendingPathComponent(UUID().uuidString + ".retained")
        try FileManager.default.moveItem(at: replacedURL, to: retainedOld)
        try original.write(to: replacedURL, options: .withoutOverwriting)
        replaced.finish()
        XCTAssertEqual(try Data(contentsOf: replacedURL), original,
                       "Equal bytes on another inode are not the owned presentation copy")
        XCTAssertEqual(try Data(contentsOf: retainedOld), original)
    }

    func testTypedAssetPresentationRequiresExactWindowScopeAndGeneration() throws {
        let f = try AssetViewData(presentation: .pdf)
        let actual = try XCTUnwrap(f.read.reference(for: f.row.blockID))
        var wrong = try XCTUnwrap(actual.original.object)
        wrong["BlockID"] = .string(f.otherBlockID)
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceReadRow(.object(wrong),
            block: XCTUnwrap(f.read.window.editor.block(f.row.blockID)),
            workspace: f.workspace, objectID: f.observed.reference.nativeObjectID))
        let anotherGeneration = ManagedAnyCompleteReadObservation(reference: f.observed.reference,
            ownerGeneration: UUID(), engineStartedAt: f.observed.engineStartedAt,
            networkID: f.observed.networkID, capabilities: f.observed.capabilities,
            read: f.read.window, pending: nil, assetRead: f.read)
        let later = try ManagedAnyAssetRow(observed: anotherGeneration, row: actual)
        XCTAssertNotEqual(later, f.row)
        XCTAssertNotEqual(later.identity, f.row.identity)
        XCTAssertEqual(Data(later.blockID.utf8), Data(f.row.blockID.utf8))
        let wrongScope = try UnifiedDocumentScope(accountID: "other-account", workspaceID: "component",
                                                  spaceID: f.workspace.spaceID)
        let wrongReference = try UnifiedDocumentReference(scope: wrongScope, logicalID: UUID(),
            nativeObjectID: f.observed.reference.nativeObjectID)
        XCTAssertThrowsError(try ManagedAnyCompleteAssetEvidence.requireScope(f.row.value.assetRecord,
                                                                             reference: wrongReference))
    }

    /// Direct coverage of the production Document publication fence. The
    /// retained bytes below are a cleanup sentinel, never a native ACK/receipt.
    /// No live provider, alternate document initializer or mutation gate exists.
    func testOriginalDocumentPublicationFenceRetainsPendingAcrossSynchronousInvalidation() throws {
        enum Fault: CaseIterable { case retire, lifetime, attempt, invalidation, closed, pending }
        for fault in Fault.allCases {
            let lifetime = EditorDocumentWriteLifetime()
            var operation = ManagedAnyCompleteOperationAdmission()
            let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.dispatch)
            try operation.admit(attempt, sequence: 7)
            var sequence: UInt64 = 9 // Earlier native-read reconciliation is already complete.
            var opened = true, retired = false
            var pending: String? = "local-retained-operation"
            let retainedBytes = Data("retained-input-and-ack-cleanup-sentinel".utf8)
            var retained: Data? = retainedBytes
            var delivered = 0
            func current() -> ManagedAnyCompleteDocument.SavedDeliveryState {
                .init(opened: opened, retired: retired, operation: operation,
                      invalidationSequence: sequence, pendingOperationID: pending)
            }
            let fence = try ManagedAnyCompleteDocument.SavedDeliveryFence(
                lifetime: lifetime, state: current(), attempt: attempt)
            let updates = PassthroughSubject<Void, Never>()
            let subscriber = updates.sink {
                switch fault {
                case .retire: retired = true; lifetime.markUnavailable()
                case .lifetime: lifetime.invalidate()
                case .attempt:
                    XCTAssertTrue(operation.finish(attempt))
                    XCTAssertNoThrow(try operation.admit(.init(.dispatch), sequence: 7))
                case .invalidation: sequence += 1
                case .closed: opened = false
                case .pending: pending = "different-local-operation"
                }
            }
            XCTAssertThrowsError(try fence.publishThenComplete(lifetime: lifetime,
                publish: { updates.send(()) }, current: current) {
                    retained = nil; pending = nil; delivered += 1
                }, "A synchronous subscriber must fence cleanup and saved delivery: \(fault)")
            XCTAssertEqual(retained, retainedBytes)
            XCTAssertEqual(delivered, 0)
            withExtendedLifetime(subscriber) { }
        }
    }

    func testOriginalDocumentPublicationFenceRechecksAfterFirstSavedCallback() throws {
        let lifetime = EditorDocumentWriteLifetime()
        var operation = ManagedAnyCompleteOperationAdmission()
        let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.reconciliation)
        try operation.admit(attempt, sequence: 4)
        var pending: String? = "original-local-operation"
        var retained: Data? = Data("cleanup-sentinel".utf8)
        var saved = 0, secondCallback = 0, publications = 0
        func current() -> ManagedAnyCompleteDocument.SavedDeliveryState {
            .init(opened: true, retired: false, operation: operation,
                  invalidationSequence: 4, pendingOperationID: pending)
        }
        let fence = try ManagedAnyCompleteDocument.SavedDeliveryFence(
            lifetime: lifetime, state: current(), attempt: attempt)
        let updates = PassthroughSubject<Void, Never>()
        let subscriber = updates.sink { publications += 1 }
        try fence.publishThenComplete(lifetime: lifetime,
            publish: { updates.send(()) }, current: current) {
                XCTAssertEqual(publications, 1)
                retained = nil; pending = nil
                saved += 1 // Local callback counter, not a native saved observation.
                lifetime.invalidate() // A synchronous saved subscriber retires this generation.
                if (try? fence.requireCurrent(lifetime: lifetime,
                    state: current(), retainedPending: false)) != nil { secondCallback += 1 }
            }
        XCTAssertNil(retained)
        XCTAssertEqual(saved, 1)
        XCTAssertEqual(secondCallback, 0)
        XCTAssertTrue(operation.owns(attempt), "Delivery fencing never finishes or replaces the original attempt")
        withExtendedLifetime(subscriber) { }
    }

    /// Exercises the production combined join and projection. These decoder
    /// values remain synthetic DATA with every mutation capability false.
    func testCombinedProjectionKeepsRichTextAndAssetIdentityInOneWindow() throws {
        let f = try CombinedViewData()
        let joined = try ManagedAnyCompleteOperationProvider.joinRichAssets(f.rich, assets: f.assets())
        let richRead = try XCTUnwrap(joined.richRead)
        let assetRead = try XCTUnwrap(joined.assetRead)
        try richRead.requireSameWindow(joined.read)
        try assetRead.requireSameWindow(joined.read)
        let projection = try ManagedAnyCompleteProjection(read: joined.read, reference: joined.reference,
            title: "Combined component", richRead: richRead, assetRead: assetRead)
        let text = try XCTUnwrap(projection.children.first { $0.id == f.textID }?.textContent)
        XCTAssertEqual(Data(text.text.utf8), Data(f.text.utf8))
        XCTAssertEqual(projection.editableIDs, [f.textID])
        XCTAssertEqual(projection.assetIDs, [f.base.row.blockID])
        let assetInfo = try XCTUnwrap(projection.children.first { $0.id == f.base.row.blockID })
        XCTAssertEqual(assetInfo.content, .unsupported)
        XCTAssertEqual(projection.retainedRead.editor.blocks.map(\.canonicalContent),
                       joined.read.editor.blocks.map(\.canonicalContent))
        let row = try ManagedAnyAssetRow(observed: joined,
            row: XCTUnwrap(assetRead.reference(for: f.base.row.blockID)))
        XCTAssertEqual(Data(row.blockID.utf8), Data(f.base.row.blockID.utf8))
        XCTAssertEqual(row.value.assetRecord.original, f.base.row.value.assetRecord.original)
        XCTAssertFalse(joined.capabilities.runtimeQualified)
        XCTAssertFalse(joined.capabilities.keyboardActivated)
        XCTAssertFalse(try XCTUnwrap(joined.richCapabilities).mutationQualified)
        XCTAssertNil(joined.assetAppendCapabilities)
        XCTAssertNil(joined.assetReferenceCapabilities)
        XCTAssertNil(joined.pending)
        XCTAssertNil(joined.richPending)
        XCTAssertNil(joined.assetPending)
        XCTAssertTrue(joined.assetJournalInspected)

        // Existing asset-only and rich-only projections keep their meanings.
        let assetsOnly = try ManagedAnyCompleteProjection(read: joined.read, reference: joined.reference,
            title: "Assets", assetRead: assetRead)
        XCTAssertTrue(assetsOnly.editableIDs.isEmpty)
        let richOnly = try ManagedAnyCompleteProjection(read: joined.read, reference: joined.reference,
            title: "Rich", richRead: richRead)
        XCTAssertEqual(richOnly.editableIDs, [f.textID])
        XCTAssertTrue(richOnly.assetIDs.isEmpty)
    }

    func testCombinedJoinRefusesDifferentFullWindowOwnerAndCapabilityData() throws {
        let f = try CombinedViewData()
        var window = try XCTUnwrap(f.window.object)
        var editor = try XCTUnwrap(window["Editor"]?.object)
        editor["ComponentOpaqueFutureField"] = .string("different preserved native field")
        window["Editor"] = .object(editor)
        let different = try f.assets(window: .object(window))
        XCTAssertEqual(different.read.editor.epochCID, f.rich.read.editor.epochCID)
        XCTAssertEqual(different.read.editor.frontier, f.rich.read.editor.frontier)
        XCTAssertEqual(different.read.editor.projectionSHA256, f.rich.read.editor.projectionSHA256)
        XCTAssertThrowsError(try ManagedAnyCompleteOperationProvider.joinRichAssets(f.rich, assets: different))
        XCTAssertThrowsError(try ManagedAnyCompleteOperationProvider.joinRichAssets(
            f.rich, assets: f.assets(ownerGeneration: UUID())))
        XCTAssertThrowsError(try ManagedAnyCompleteOperationProvider.joinRichAssets(
            f.rich, assets: f.assets(inspected: false)))
        var declared = try XCTUnwrap(f.base.observed.capabilities.original.object)
        declared["ComponentOpaqueCapability"] = .string("different declaration, no authority")
        let capabilities = try AnyStructuralCompleteWindowCapabilities(.object(declared))
        XCTAssertFalse(capabilities.runtimeQualified)
        XCTAssertThrowsError(try ManagedAnyCompleteOperationProvider.joinRichAssets(
            f.rich, assets: f.assets(capabilities: capabilities)))
    }

    func testCheckpointEmptyRPCBarrierDrainsOriginalScopedChildAndRemainsNonterminal() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let source = try EditorDocumentWriteSourceBinding(lifetime: document.editorWriteLifetime,
            isCurrent: { document.isOpened })
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document, sourceBinding: source)
        let childEntered = expectation(description: "Original scoped child entered")
        let outerReturned = expectation(description: "Checkpoint callback returned before child")
        let child = CheckpointScopedRead(entered: childEntered)
        defer { child.finish() }
        let barrier = Task { @MainActor in
            try await owner.withExclusiveRead(contextId: document.objectId, spaceId: document.spaceId,
                rpcNames: [], retireOnSuccess: false) {
                let inherited = try await owner.childSourceBinding()
                await child.start(inherited)
                outerReturned.fulfill()
                return 17
            }
        }
        await fulfillment(of: [childEntered, outerReturned], timeout: 1)
        XCTAssertTrue(owner.isCapturing)
        XCTAssertFalse(owner.isDrained, "Returning a DATA value is not original child drain")
        do {
            _ = try await owner.performRead(contextId: document.objectId, spaceId: document.spaceId,
                rpcNames: []) { 0 }
            XCTFail("A fresh read cannot pass the original capture barrier")
        } catch { XCTAssertEqual(error as? EditorDocumentWriteError, .rejected(.captureInProgress)) }
        child.finish()
        let captured = try await barrier.value
        XCTAssertEqual(captured, 17)
        try await child.waitForActualCompletion()
        XCTAssertTrue(owner.isDrained); XCTAssertFalse(owner.isCapturing)
        XCTAssertFalse(owner.isRetired)
        try owner.validateDocument(document)
        let next = try await owner.withExclusiveRead(contextId: document.objectId,
            spaceId: document.spaceId, rpcNames: []) { 19 }
        XCTAssertEqual(next, 19, "A checkpoint does not retire or replace the original owner")
    }

    func testCheckpointCancellationDoesNotReleaseAnUndrainedOriginalChild() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let source = try EditorDocumentWriteSourceBinding(lifetime: document.editorWriteLifetime,
            isCurrent: { document.isOpened })
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document, sourceBinding: source)
        let entered = expectation(description: "Child retained by original owner")
        let returned = expectation(description: "Outer callback returned")
        let child = CheckpointScopedRead(entered: entered)
        defer { child.finish() }
        let barrier = Task { @MainActor in
            try await owner.withExclusiveRead(contextId: document.objectId, spaceId: document.spaceId,
                rpcNames: []) {
                let inherited = try await owner.childSourceBinding()
                await child.start(inherited); returned.fulfill()
            }
        }
        await fulfillment(of: [entered, returned], timeout: 1)
        barrier.cancel()
        do { try await barrier.value; XCTFail("Cancelled checkpoint cannot claim success") }
        catch {
            let original = error as? EditorDocumentWriteError
            XCTAssertTrue(error is CancellationError || original == .rejected(.cancelled)
                || original == .completedWithoutOwnership(.cancelled))
        }
        XCTAssertTrue(owner.isCapturing)
        XCTAssertFalse(owner.isDrained)
        child.finish(); try await child.waitForActualCompletion()
        XCTAssertTrue(owner.isDrained); XCTAssertFalse(owner.isCapturing)
        try owner.validateDocument(document)
        let next = try await owner.withExclusiveRead(contextId: document.objectId,
            spaceId: document.spaceId, rpcNames: []) { true }
        XCTAssertTrue(next)
    }

    func testCheckpointPassiveFenceRejectsLaterInputInvalidationAndOriginalLifetimeChange() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document)
        let fence = try await owner.withExclusiveRead(contextId: document.objectId,
            spaceId: document.spaceId, rpcNames: []) {
            try ManagedAnyCompleteCheckpointFence(lifetime: document.editorWriteLifetime,
                version: 7, invalidation: 2)
        }
        try fence.requireCurrent(lifetime: document.editorWriteLifetime, version: 7, invalidation: 2)
        XCTAssertThrowsError(try fence.requireCurrent(lifetime: document.editorWriteLifetime,
            version: 8, invalidation: 2))
        XCTAssertThrowsError(try fence.requireCurrent(lifetime: document.editorWriteLifetime,
            version: 7, invalidation: 3))
        document.editorWriteLifetime.invalidate()
        XCTAssertThrowsError(try fence.requireCurrent(lifetime: document.editorWriteLifetime,
            version: 7, invalidation: 2))
        XCTAssertThrowsError(try owner.validateDocument(document))
        XCTAssertTrue(owner.isDrained)
    }

    func testCheckpointTransferRequiresActualReleaseSameScopeAndOneSuccessfulConsumption() throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let other = AssetViewDocument(reference: f.observed.reference)
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document)
        // Exercise the exact local transfer state machine with real object
        // identities. This is not a public handoff constructor or native grant.
        var transfer = ManagedAnyCompleteCheckpointTransfer(workspaceIdentity: ObjectIdentifier(document))
        XCTAssertThrowsError(try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document)))
        owner.retire(); XCTAssertTrue(owner.isDrained)
        try transfer.didDrain()
        XCTAssertThrowsError(try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(other)))
        let first = try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document))
        XCTAssertThrowsError(try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document)))
        transfer.failedRestore(UUID())
        XCTAssertThrowsError(try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document)))
        transfer.failedRestore(first)
        let second = try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document))
        XCTAssertThrowsError(try transfer.completedRestore(first))
        try transfer.completedRestore(second)
        transfer.failedRestore(second)
        XCTAssertTrue(transfer.isReleased); XCTAssertTrue(transfer.isConsumed)
        XCTAssertThrowsError(try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(document)))
    }

    func testCheckpointRestoresExactLocalInputOnOriginalRowsWithoutDispatchOrNativeReconstruction() throws {
        let f = try CombinedViewData()
        let joined = try ManagedAnyCompleteOperationProvider.joinRichAssets(f.rich, assets: f.assets())
        let value = "Unsent e\u{301} 🌱"
        let input = EditorCapturedTextInput(contextID: joined.reference.nativeObjectID,
            blockID: f.textID, value: .init(text: value, marks: .init()),
            selection: .init(location: value.utf16.count, length: 0), isComposing: false)
        let capture = ManagedAnyCompleteCapture(input: input, base: joined, revision: 11, action: .edit)
        let payload = try checkpointData(observed: joined, drafts: [input.blockID: capture])
        try payload.requireBounded()
        let restored = try payload.restoration(over: joined, currentPending: nil)
        XCTAssertTrue(restored.sameWindow); XCTAssertNil(restored.pending)
        let projection = try ManagedAnyCompleteProjection(read: joined.read, reference: joined.reference,
            title: payload.title, richRead: joined.richRead, assetRead: joined.assetRead)
        let rows = try payload.presentationChildren(afterExactWindowJoin: projection.children)
        XCTAssertEqual(rows.map(\.id), projection.children.map(\.id))
        let row = try XCTUnwrap(rows.first { $0.id == f.textID })
        XCTAssertEqual(Data(try XCTUnwrap(row.textContent).text.utf8), Data(value.utf8))
        XCTAssertEqual(try row.textContent?.marks.serializedData(), try input.value.marks.serializedData())
        XCTAssertEqual(payload.visibleCaptures.last?.selection, input.selection)
        XCTAssertEqual(payload.drafts[input.blockID]?.revision, 11)
        XCTAssertEqual(payload.observed.read.editor.blocks.map(\.canonicalContent),
                       joined.read.editor.blocks.map(\.canonicalContent))
        let asset = try XCTUnwrap(rows.first { $0.id == f.base.row.blockID })
        let originalAsset = try XCTUnwrap(projection.children.first { $0.id == f.base.row.blockID })
        XCTAssertEqual(Data(asset.id.utf8), Data(originalAsset.id.utf8))
        XCTAssertEqual(asset.content, originalAsset.content)
        XCTAssertFalse(joined.capabilities.runtimeQualified)
        // No provider, transport, Store, new capture constructor, task or onSaved
        // exists in this production DATA join; this is not mounted UIKit acceptance.
    }

    func testCheckpointRestoreRefusesOtherPendingAndPreservesCurrentJournalHistory() throws {
        let f = try CombinedViewData()
        let joined = try ManagedAnyCompleteOperationProvider.joinRichAssets(f.rich, assets: f.assets())
        let request = AnyJSON.object(["Contract": .string(AnyStructuralRichContract.contract),
                                      "OperationID": .string("component-retained-operation")])
        let oldHistory = AnyJSON.object(["ComponentObservation": .string("older opaque DATA")])
        let newHistory = AnyJSON.object(["ComponentObservation": .string("later opaque DATA")])
        let old = AnyStructuralRichRetainedInput(operationID: "component-retained-operation",
            request: request, proposal: nil, state: "pending", nativeObservations: [oldHistory])
        let now = AnyStructuralRichRetainedInput(operationID: old.operationID,
            request: request, proposal: nil, state: "pending", nativeObservations: [oldHistory, newHistory])
        let pending = ManagedAnyCompletePending(request: request, capture: nil, richRetained: old)
        let current = ManagedAnyCompletePending(request: request, capture: nil, richRetained: now)
        let payload = try checkpointData(observed: joined, pending: pending)
        let restored = try payload.restoration(over: joined, currentPending: current)
        XCTAssertEqual(restored.pending?.request, request)
        XCTAssertEqual(restored.pending?.richRetained?.nativeObservations, [oldHistory, newHistory])
        XCTAssertEqual(payload.pending?.richRetained?.nativeObservations, [oldHistory])
        XCTAssertThrowsError(try payload.restoration(over: joined, currentPending: nil))
        let other = ManagedAnyCompletePending(request: .object([
            "Contract": .string(AnyStructuralRichContract.contract),
            "OperationID": .string("different component operation")]), capture: nil)
        XCTAssertThrowsError(try payload.restoration(over: joined, currentPending: other))
        XCTAssertThrowsError(try payload.restoration(over: f.assets(ownerGeneration: UUID()), currentPending: current))
        var window = try XCTUnwrap(f.window.object)
        var editor = try XCTUnwrap(window["Editor"]?.object)
        editor["CheckpointOpaqueCurrentField"] = .string("changed original window")
        window["Editor"] = .object(editor)
        let changed = try f.assets(window: .object(window))
        let changedResult = try payload.restoration(over: changed, currentPending: current)
        XCTAssertFalse(changedResult.sameWindow, "The production Document retains input unresolved and never rebases it")
        XCTAssertEqual(changedResult.pending?.request, request)
    }

    func testCheckpointRefusesIMEAndOversizedCaptureBeforeExport() throws {
        let f = try CombinedViewData()
        let joined = try ManagedAnyCompleteOperationProvider.joinRichAssets(f.rich, assets: f.assets())
        func payload(text: String, composing: Bool) throws -> ManagedAnyCompleteCheckpointPayload {
            let input = EditorCapturedTextInput(contextID: joined.reference.nativeObjectID,
                blockID: f.textID, value: .init(text: text, marks: .init()),
                selection: .init(location: 0, length: 0), isComposing: composing)
            let capture = ManagedAnyCompleteCapture(input: input, base: joined, revision: 3, action: .edit)
            return try checkpointData(observed: joined, drafts: [input.blockID: capture])
        }
        let marked = try payload(text: "未確定", composing: true)
        XCTAssertThrowsError(try marked.requireBounded())
        XCTAssertTrue(try XCTUnwrap(marked.drafts[f.textID]).input.isComposing)
        XCTAssertEqual(marked.drafts[f.textID]?.revision, 3)
        let large = try payload(text: String(repeating: "x", count: 65_537), composing: false)
        XCTAssertThrowsError(try large.requireBounded())
        XCTAssertEqual(large.drafts[f.textID]?.input.value.text.utf8.count, 65_537)
    }

    func testCheckpointRefusesTrackedSelectionWithoutLosingItsFirstRead() async throws {
        let f = try AssetViewData(presentation: .pdf)
        let document = AssetViewDocument(reference: f.observed.reference)
        let owner = try EditorDocumentWriteOwner(data: .init(objectId: document.objectId,
            spaceId: document.spaceId), lifetimeDocument: document)
        let directory = try privateDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let url = directory.appendingPathComponent("selected.pdf")
        let firstBytes = Data("first immutable selected asset bytes".utf8)
        try firstBytes.write(to: url)
        let entered = expectation(description: "Original asset source read precedes capture")
        let gate = AssetReadGate(entered: entered)
        defer { gate.finish(Data()) }
        var reads = 0
        var retainedSource: AnyManagedAssetSource?
        let task = Task<Void, any Error> { @MainActor in
            reads += 1
            let source = try await AnyManagedAssetSource.read(fileURL: url)
            // Hold the real source after its original read, before capture.
            // No alternate source reader, provider, native ACK or writer exists.
            _ = await gate.read()
            try owner.validateDocument(document)
            retainedSource = source
        }
        let id = UUID()
        var tracked = [id: task]
        await fulfillment(of: [entered], timeout: 1)
        XCTAssertEqual(reads, 1); XCTAssertNil(retainedSource)
        var checkpointStarted = false
        do {
            try ManagedAnyCompleteDocument.requireCheckpointTasksDrained(tracked)
            checkpointStarted = true
            XCTFail("Pause must refuse before changing capture state")
        } catch AnyManagedCompleteEditorFailure.unresolvedInput { }
        XCTAssertFalse(checkpointStarted); XCTAssertFalse(task.isCancelled)
        try owner.validateDocument(document)
        // A URL change cannot replace the already-selected first bytes.
        try Data("later unrelated URL contents".utf8).write(to: url)
        gate.finish(Data()); try await task.value
        XCTAssertEqual(try XCTUnwrap(retainedSource).copyContents(), firstBytes)
        XCTAssertEqual(reads, 1)
        XCTAssertThrowsError(try ManagedAnyCompleteDocument.requireCheckpointTasksDrained(tracked),
            "Actual completion does not fabricate the original cleanup event")
        tracked.removeValue(forKey: id) // Only after the actual task result above.
        try ManagedAnyCompleteDocument.requireCheckpointTasksDrained(tracked)
        let selected = try XCTUnwrap(retainedSource)
        let retained = try await owner.withExclusiveRead(contextId: document.objectId,
            spaceId: document.spaceId, rpcNames: []) {
            selected.copyContents()
        }
        XCTAssertEqual(retained, firstBytes); XCTAssertEqual(reads, 1)
        XCTAssertTrue(owner.isDrained); XCTAssertFalse(owner.isRetired)
        // This exercises the production entry guard and original read/owner
        // boundary. It is not mounted Document or native checkpoint acceptance.
    }

    /// Synthetic capability DATA exercises only the same pure readiness checks
    /// used before capture. It supplies no opaque owner, Store or native ACK.
    func testSelectedReadinessRequiresExplicitPolicyAndClosedNativeDeclaration() throws {
        let f = try SelectedWriterViewData()
        let observed = try f.observation()
        try ManagedAnyCompleteSelectedWriterEvidence.requireRead(observed, selected: .experimentalV1)
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(observed, selected: nil))
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(observed, selected: .disabled))
        let unmarked = try f.observation(marker: nil)
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(unmarked, selected: .experimentalV1))
        XCTAssertThrowsError(try ManagedAnyCompleteRichEvidence.requireWriter(XCTUnwrap(unmarked.richCapabilities)))
        let absent = try f.observation {
            $0.removeValue(forKey: "managedExperimentalStructuralWriterPolicy")
            $0.removeValue(forKey: "managedExperimentalStructuralWriterAdmitted")
            $0.removeValue(forKey: "managedExperimentalStructuralWriterContracts")
        }
        let partial = try f.observation { $0.removeValue(forKey: "managedExperimentalStructuralWriterAdmitted") }
        let disabled = try f.observation {
            $0["managedExperimentalStructuralWriterPolicy"] = .string("")
            $0["managedExperimentalStructuralWriterAdmitted"] = .bool(false)
            $0["managedExperimentalStructuralWriterContracts"] = .array([])
        }
        let notAdmitted = try f.observation {
            $0["managedExperimentalStructuralWriterAdmitted"] = .bool(false)
            $0["managedExperimentalStructuralWriterContracts"] = .array([])
        }
        let unknown = try f.observation {
            $0["managedExperimentalStructuralWriterContracts"] = .array([
                .string(AnyManagedStructuralWriterContract.keyboard.rawValue), .string("component-unknown-family")])
        }
        let duplicate = try f.observation {
            $0["managedExperimentalStructuralWriterContracts"] = .array([
                .string(AnyManagedStructuralWriterContract.keyboard.rawValue),
                .string(AnyManagedStructuralWriterContract.keyboard.rawValue)])
        }
        for refused in [absent, partial, disabled, notAdmitted, unknown, duplicate] {
            XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(refused, selected: .experimentalV1))
        }
        XCTAssertFalse(observed.capabilities.originalRuntimeQualified)
        XCTAssertFalse(observed.capabilities.runtimeQualified)
        XCTAssertFalse(try XCTUnwrap(observed.richCapabilities).mutationQualified)
        XCTAssertFalse(try XCTUnwrap(observed.assetAppendCapabilities).mutationQualified)
        XCTAssertFalse(try XCTUnwrap(observed.assetReferenceCapabilities).mutationQualified)
    }

    func testSelectedReadinessKeepsRichAppendAndReferenceFamiliesIndependent() throws {
        let f = try SelectedWriterViewData()
        let cases: [(contracts: [AnyManagedStructuralWriterContract], ready: [AnyManagedStructuralWriterContract])] = [
            ([.keyboard], []), ([.keyboard, .rich], [.rich]),
            ([.keyboard, .assetAppend], [.assetAppend]),
            ([.keyboard, .assetReference], []),
            ([.keyboard, .assetAppend, .assetReference], [.assetAppend, .assetReference])
        ]
        for entry in cases {
            let observed = try f.observation {
                $0["managedExperimentalStructuralWriterContracts"] = .array(entry.contracts.map { .string($0.rawValue) })
            }
            try ManagedAnyCompleteSelectedWriterEvidence.requireRead(observed, selected: .experimentalV1)
            let families: [AnyManagedStructuralWriterContract] = [.rich, .assetAppend, .assetReference]
            for family in families {
                if entry.ready.contains(family) {
                    XCTAssertNoThrow(try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                        family: family, selected: .experimentalV1))
                } else {
                    XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                        family: family, selected: .experimentalV1))
                }
            }
        }
        let unavailableAppend = try f.observation { $0["structuralManagedAssetAppendServiceAvailable"] = .bool(false) }
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(unavailableAppend,
            family: .assetReference, selected: .experimentalV1))
        let unavailableRich = try f.observation { $0["completeRichServiceAvailable"] = .bool(false) }
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(unavailableRich,
            family: .rich, selected: .experimentalV1))
        let unavailableRead = try f.observation { $0["completeRichReadServiceAvailable"] = .bool(false) }
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(unavailableRead,
            family: .rich, selected: .experimentalV1))
        // These are independent UI readiness values, not an append/reference
        // operation, shared transaction or native authorization observation.
    }

    func testSelectedReadinessRejectsRawCapabilityDriftAndQualificationPromotion() throws {
        let f = try SelectedWriterViewData()
        var changed = try XCTUnwrap(f.original.object)
        changed["ComponentUnrelatedField"] = .string("different native response")
        let drift = try f.observation(richOriginal: .object(changed))
        XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(drift, selected: .experimentalV1))
        for key in ["runtimeQualified", "keyboardActivated", "completeWindowRuntimeQualified",
                    "completeWindowActivated", "completeRichRuntimeQualified", "completeRichActivated",
                    "structuralManagedAssetRuntimeQualified", "structuralManagedAssetActivated"] {
            let promoted = try f.observation { $0[key] = .bool(true) }
            XCTAssertThrowsError(try ManagedAnyCompleteSelectedWriterEvidence.requireRead(promoted, selected: .experimentalV1), key)
        }
        let observed = try f.observation()
        let before = try ManagedAnyCompleteEvidence.bytes(observed.capabilities.original)
        try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed, family: .rich, selected: .experimentalV1)
        XCTAssertEqual(try ManagedAnyCompleteEvidence.bytes(observed.capabilities.original), before)
        XCTAssertEqual(observed.capabilities.original, observed.richCapabilities?.original)
        XCTAssertEqual(observed.capabilities.original, observed.assetAppendCapabilities?.original)
        XCTAssertEqual(observed.capabilities.original, observed.assetReferenceCapabilities?.original)
    }

    func testSelectedRestoreAuthorizationPrecedesConsumptionAndFailureKeepsTransferReady() async throws {
        let identity = NSObject()
        var transfer = ManagedAnyCompleteCheckpointTransfer(workspaceIdentity: ObjectIdentifier(identity))
        try transfer.didDrain()
        let rejected = SelectedWriterAuthorizationProbe(refuses: true)
        do {
            try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(retained: .experimentalV1,
                selected: nil, authorize: { try await rejected.authorize() })
            XCTFail("Ordinary restore cannot consume a selected handoff")
        } catch { }
        let initialCalls = await rejected.calls; XCTAssertEqual(initialCalls, 0)
        do {
            try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(retained: .experimentalV1,
                selected: .experimentalV1, authorize: { try await rejected.authorize() })
            XCTFail("Caller authorization must complete before beginRestore")
        } catch { }
        let rejectedCalls = await rejected.calls; XCTAssertEqual(rejectedCalls, 1)
        XCTAssertTrue(transfer.isReleased); XCTAssertFalse(transfer.isConsumed)
        let proofOfReady = try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(identity))
        transfer.failedRestore(proofOfReady)
        do {
            try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(retained: .experimentalV1,
                selected: .experimentalV1, authorize: nil)
            XCTFail("A retained policy is not a fresh caller callback")
        } catch { }
        let fresh = SelectedWriterAuthorizationProbe(refuses: false)
        try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(retained: .experimentalV1,
            selected: .experimentalV1, authorize: { try await fresh.authorize() })
        let freshCalls = await fresh.calls; XCTAssertEqual(freshCalls, 1)
        let attempt = try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(identity))
        try transfer.completedRestore(attempt)
        XCTAssertTrue(transfer.isConsumed)
        // This is the production DATA gate plus original once-consumption
        // bookkeeping, not a constructed native owner or mounted restoration.
    }

    func testSelectedRestoreCancellationAfterAuthorizationDoesNotConsumeTransfer() async throws {
        let identity = NSObject()
        var transfer = ManagedAnyCompleteCheckpointTransfer(workspaceIdentity: ObjectIdentifier(identity))
        try transfer.didDrain()
        let entered = expectation(description: "Fresh authorization entered")
        let gate = AssetReadGate(entered: entered)
        defer { gate.finish(Data()) }
        let task = Task {
            try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(retained: .experimentalV1,
                selected: .experimentalV1, authorize: { _ = await gate.read() })
        }
        await fulfillment(of: [entered], timeout: 1)
        task.cancel(); gate.finish(Data())
        do { try await task.value; XCTFail("Cancelled authorization cannot begin consumption") }
        catch { XCTAssertTrue(error is CancellationError) }
        XCTAssertTrue(transfer.isReleased); XCTAssertFalse(transfer.isConsumed)
        let attempt = try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(identity))
        transfer.failedRestore(attempt)
        XCTAssertFalse(transfer.isConsumed)
    }

    func testSelectedCheckpointRetainsExactInputAndPolicyWhenCurrentFamilyRefuses() throws {
        let f = try SelectedWriterViewData(), observed = try f.observation()
        let text = "Unsent selected e\u{301} 🌱"
        let input = EditorCapturedTextInput(contextID: observed.reference.nativeObjectID,
            blockID: f.combined.textID, value: .init(text: text, marks: .init()),
            selection: .init(location: text.utf16.count, length: 0), isComposing: false)
        let capture = ManagedAnyCompleteRichCapture(base: observed, revision: 17,
            blockID: input.blockID, visibleInput: input, isBodyInput: true, request: nil)
        let template = try checkpointData(observed: observed)
        let payload = ManagedAnyCompleteCheckpointPayload(reference: template.reference, title: template.title,
            mode: template.mode, assetPolicy: template.assetPolicy, observed: observed, drafts: [:],
            richDraft: capture, assetDraft: nil, pending: nil, revision: 17,
            resolutionRequired: false, invalidationFrontier: nil, retained: template.retained)
        try payload.requireBounded()
        XCTAssertEqual(payload.selectedWriterPolicy, .experimentalV1)
        let ordinary = try f.observation(marker: nil)
        XCTAssertThrowsError(try payload.restoration(over: ordinary, currentPending: nil))
        let familyRemoved = try f.observation {
            $0["managedExperimentalStructuralWriterContracts"] = .array([.string(AnyManagedStructuralWriterContract.keyboard.rawValue)])
        }
        XCTAssertNoThrow(try template.restoration(over: familyRemoved, currentPending: nil),
            "An empty local checkpoint may still display preserved read-only components")
        XCTAssertThrowsError(try payload.restoration(over: familyRemoved, currentPending: nil))
        XCTAssertEqual(payload.richDraft?.revision, 17)
        XCTAssertEqual(payload.richDraft?.visibleInput?.value.text, text)
        XCTAssertEqual(payload.richDraft?.visibleInput?.selection, input.selection)
        XCTAssertEqual(payload.observed.read.editor.original, observed.read.editor.original)
        let restored = try payload.restoration(over: observed, currentPending: nil)
        XCTAssertTrue(restored.sameWindow); XCTAssertNil(restored.pending)
        XCTAssertEqual(payload.visibleCaptures.last?.value.text, text)
        // No native read/write, owner, journal, recapture or saved delivery is
        // fabricated by this component fixture or the production restoration join.
    }

    /// Synthetic immutable DATA for the production restoration join only.
    /// It never initializes a Document/provider/owner or native acceptance gate.
    private func checkpointData(observed: ManagedAnyCompleteReadObservation,
        drafts: [String: ManagedAnyCompleteCapture] = [:], pending: ManagedAnyCompletePending? = nil)
        throws -> ManagedAnyCompleteCheckpointPayload {
        let retained = AnyManagedCompleteEditorRetainedState(reference: observed.reference,
            currentRead: observed.read, nativeCapabilities: observed.capabilities,
            pendingRequest: pending?.request, retainedNativeInput: pending?.retained,
            lastNativeObservation: nil, drafts: try drafts.values.map { try $0.publicDraft() },
            refreshRequired: false, richRead: observed.richRead, richCapabilities: observed.richCapabilities,
            richDraft: nil, retainedRichInput: pending?.richRetained, lastRichObservation: nil,
            assetRead: observed.assetRead, assetDraft: nil, retainedAssetInput: pending?.assetRetained,
            lastAssetAppend: nil, lastAssetReference: nil, assetJournalInspected: observed.assetJournalInspected)
        return .init(reference: observed.reference, title: "Checkpoint DATA", mode: .richAssets,
            assetPolicy: .readOnly, observed: observed, drafts: drafts, richDraft: nil, assetDraft: nil,
            pending: pending, revision: drafts.values.map(\.revision).max() ?? 0,
            resolutionRequired: pending != nil, invalidationFrontier: nil, retained: retained)
    }

    private func privateDirectory() throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("asset-view-unit-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false,
                                                 attributes: [.posixPermissions: 0o700])
        return url
    }
}

/// Test presentation dependency only. It cannot construct or invoke a Store,
/// append, reference command, transport, journal or native success observation.
@MainActor
private final class AssetPresentationServices: EditorManagedAssetMediaServices {
    let selected: ManagedAnyAssetRow
    let document: AssetViewDocument
    let owner: EditorDocumentWriteOwner
    let invalidation = PassthroughSubject<Void, Never>()
    var invalidated: AnyPublisher<Void, Never> { invalidation.eraseToAnyPublisher() }
    let canAppend = false
    var refusals: [String] = []
    var errors: [any Error] = []
    var imageStarted: XCTestExpectation?
    var imageReturned: XCTestExpectation?
    var imageFinished = false
    private var imageContinuation: CheckedContinuation<UIImage, Never>?
    init(row: ManagedAnyAssetRow, document: AssetViewDocument, owner: EditorDocumentWriteOwner) {
        selected = row; self.document = document; self.owner = owner
    }
    func row(blockID: String) -> ManagedAnyAssetRow? {
        guard (try? owner.validateDocument(document)) != nil,
              ManagedAnyCompleteEvidence.exact(blockID, selected.blockID) else { return nil }
        return selected
    }
    func image(for row: ManagedAnyAssetRow) async throws -> UIImage {
        defer { imageFinished = true; imageReturned?.fulfill() }
        return await withCheckedContinuation { continuation in
            imageContinuation = continuation; imageStarted?.fulfill()
        }
    }
    func finishImage(_ value: UIImage) { let next = imageContinuation; imageContinuation = nil; next?.resume(returning: value) }
    func preview(for row: ManagedAnyAssetRow) async throws -> ManagedAnyAssetPreviewItem { throw AnyManagedCompleteEditorFailure.unavailable }
    func append(fileURL: URL, name: String, mime: String, consent: Bool) async throws { throw AnyManagedCompleteEditorFailure.unavailable }
    func captureRemove(blockIDs: [String]) throws -> EditorCapturedAssetSubmission { throw AnyManagedCompleteEditorFailure.unavailable }
    func captureMove(blockIDs: [String], targetContextID: String, targetID: String,
                     position: BlockPosition) throws -> EditorCapturedAssetSubmission { throw AnyManagedCompleteEditorFailure.unavailable }
    func trackTask(_ task: Task<Void, any Error>) { task.cancel() }
    func refuse(_ action: String) { refusals.append(action) }
    func report(_ error: any Error) { errors.append(error) }
}

@MainActor
private final class CheckpointScopedRead {
    let entered: XCTestExpectation
    private var child: Task<Void, any Error>?
    private var enteredChild = false
    private var entryWaiter: CheckedContinuation<Void, Never>?
    private var completion: CheckedContinuation<Void, Never>?
    init(entered: XCTestExpectation) { self.entered = entered }
    func start(_ binding: EditorDocumentWriteSourceBinding) async {
        child = Task { @MainActor in
            try await binding.performRead(rpcNames: []) { await self.read() }
        }
        if !enteredChild { await withCheckedContinuation { entryWaiter = $0 } }
    }
    private func read() async {
        await withCheckedContinuation { continuation in
            completion = continuation; enteredChild = true
            let waiter = entryWaiter; entryWaiter = nil; waiter?.resume()
            entered.fulfill()
        }
    }
    func finish() { let actual = completion; completion = nil; actual?.resume() }
    func waitForActualCompletion() async throws { if let child { try await child.value } }
}

@MainActor
private final class AssetReadGate {
    let entered: XCTestExpectation
    private var continuation: CheckedContinuation<Data, Never>?
    init(entered: XCTestExpectation) { self.entered = entered }
    func read() async -> Data {
        await withCheckedContinuation { continuation in self.continuation = continuation; entered.fulfill() }
    }
    func finish(_ value: Data) { let next = continuation; continuation = nil; next?.resume(returning: value) }
}

/// No service or engine: only the original owner's BaseDocument contract. The
/// real lifetime/owner classes above perform admission, retirement and drain.
private final class AssetViewDocument: BaseDocumentProtocol, EditorDocumentWriteLifetimeProviding, @unchecked Sendable {
    let objectId: String, spaceId: String
    let mode: DocumentMode = .handling
    let infoContainer: any InfoContainerProtocol = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()
    let editorWriteLifetime = EditorDocumentWriteLifetime()
    let children: [BlockInformation] = []
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { true }
    var isEmpty: Bool { false }
    var isOpened: Bool { true }
    var details: ObjectDetails? { nil }
    var permissions: ObjectPermissions { .init() }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { Empty().eraseToAnyPublisher() }
    init(reference: UnifiedDocumentReference) { objectId = reference.nativeObjectID; spaceId = reference.scope.spaceID }
    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> { syncPublisher }
    @MainActor func open() async throws { }
    @MainActor func update() async throws { }
    @MainActor func close() async throws { editorWriteLifetime.markUnavailable() }
}

/// Closed synthetic decoder input for component coverage only. Digest/identity
/// fields deliberately name unit data; opaque canonical bytes are never parsed
/// or used as a native signature, capability, receipt or runtime qualification.
private struct AssetViewData {
    let workspace: AnyTorahWorkspace
    let read: AnyStructuralManagedAssetReferenceRead
    let observed: ManagedAnyCompleteReadObservation
    let row: ManagedAnyAssetRow
    let otherBlockID = "component-other-row"

    init(presentation: AnyStructuralManagedAssetPresentation) throws {
        let account = "component-account", space = "component-space", object = "component-object"
        let id = "component-asset-e\u{301}", birth = "component-birth"
        workspace = try .init(accountID: account, spaceID: space)
        let reference = try UnifiedDocumentReference(scope: .init(accountID: account,
            workspaceID: "component-workspace", spaceID: space), logicalID: UUID(), nativeObjectID: object)
        let mime = presentation == .image ? "image/png" : "application/pdf"
        let content = Data("opaque unit asset \u{0} canonical".utf8)
        let otherContent = Data("opaque unsupported unit row".utf8)
        func block(_ id: String, type: String, position: String, content: Data) -> AnyJSON {
            .object(["ID": .string(id), "OriginID": .string(id), "BirthCID": .string(birth), "StateWriter": .string(birth),
                "Type": .string(type), "ParentID": .string(""), "Position": .string(position),
                "RawText": .string(""), "DisplayText": .string(""), "Editable": .bool(false), "Literal": .bool(false),
                "Marks": .null, "StyleProjectionContract": .string("pinkha-structural-paragraph-style-v1"), "Style": .null,
                "CanonicalContent": .string(content.base64EncodedString()), "ContentSHA256": .string(AnyContentDigest.sha256(content)),
                "ParentCapturedID": .string(""), "ParentOriginID": .string("")])
        }
        let blocks = [block(id, type: "managed_asset", position: "PPPP", content: content),
                      block(otherBlockID, type: "opaque", position: "PPQY", content: otherContent)]
        let editor: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service), "Grammar": .string(AnyTorahQuoteContract.contract),
            "SpaceID": .string(space), "ObjectID": .string(object), "Dataset": .string("editor_blocks"),
            "EpochCID": .string("component-epoch"), "SeedActivationCID": .string("component-seed"),
            "SeedSHA256": .string(String(repeating: "a", count: 64)), "HistorySHA256": .string(String(repeating: "b", count: 64)),
            "ProjectionSHA256": .string(String(repeating: "c", count: 64)), "NativeFrontier": .array([.string(birth)]),
            "LocalAddSeq": .integer(1), "LocalApplySeq": .integer(1), "Blocks": .array(blocks), "Bindings": .null,
            "Lineage": .array([id, otherBlockID].map { .object(["ID": .string($0), "OriginID": .string($0),
                "BirthCID": .string(birth), "StateWriter": .string(birth), "Active": .bool(true), "PermanentlyDeleted": .bool(false)]) }),
            "Outcomes": .array([]), "RetiredMarkers": .null, "UnavailableMarkers": .null,
            "CurrentSignedFrontierVerified": .bool(true), "WholeGroupSemanticsVerified": .bool(true),
            "AtomicallyPublished": .bool(true), "Provisional": .bool(true), "CurrentWriterLeaseGranted": .bool(false)])
        let metadata: AnyJSON = .object(["fileId": .string(String(repeating: "d", count: 64)), "objectId": .string(object),
            "name": .string("מסמך e\u{301}.pdf"), "mime": .string(mime), "size": .integer(5),
            "sha256": .string(AnyContentDigest.sha256(Data("bytes".utf8)))])
        let record: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.assetRecord),
            "AccountID": .string(account), "SpaceID": .string(space), "ObjectID": .string(object),
            "ChangeID": .string("component-asset-change"), "RawSHA256": .string(String(repeating: "e", count: 64)),
            "PayloadSHA256": .string(String(repeating: "f", count: 64)), "NativeDataType": .string("managed_document_assets"),
            "NativeDataVersion": .string("managed-asset-v2"), "Asset": metadata])
        let value: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.reference),
            "AssetRecord": record, "Presentation": .string(presentation.rawValue)])
        let rows: [AnyJSON] = blocks.enumerated().map { index, block in .object([
            "BlockID": block["ID"]!, "Type": block["Type"]!, "ContentSHA256": block["ContentSHA256"]!,
            "Supported": .bool(index == 0), "Reference": index == 0 ? value : .null]) }
        let body: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.read),
            "Window": .object(["Contract": .string(AnyTorahQuoteContract.contract), "Editor": editor,
                "Effects": .null, "CompleteOperationClosureVerified": .bool(true)]), "References": .array(rows)])
        read = try .init(body, workspace: workspace, objectID: object, expectedEpoch: "component-epoch")
        let capabilities = try AnyStructuralCompleteWindowCapabilities(.object([
            "contract": .string(AnyStructuralContract.transport), "serviceContract": .string(AnyStructuralContract.service),
            "groupGrammar": .string(AnyStructuralContract.grammar), "keyboardContract": .string(AnyStructuralContract.keyboard),
            "completeWindowContract": .string(AnyStructuralCompleteWindowContract.contract),
            "completeWindowGroupGrammar": .string(AnyStructuralCompleteWindowContract.groupGrammar),
            "completeWindowReadGrammar": .string(AnyStructuralCompleteWindowContract.readGrammar),
            "torahQuoteContract": .string(AnyTorahQuoteContract.contract), "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
            "torahQuoteRuntimeQualified": .bool(false), "torahQuoteActivated": .bool(false),
            "completeWindowServiceAvailable": .bool(true), "completeWindowRuntimeQualified": .bool(false),
            "completeWindowActivated": .bool(false), "runtimeQualified": .bool(false), "keyboardActivated": .bool(false),
            "torahQuoteServiceAvailable": .bool(true)]))
        observed = .init(reference: reference, ownerGeneration: UUID(), engineStartedAt: "component-run",
            networkID: "component-network", capabilities: capabilities, read: read.window,
            pending: nil, assetRead: read)
        row = try .init(observed: observed, row: XCTUnwrap(read.reference(for: id)))
    }
}

/// Two typed views of one synthetic original Window. No writer, receipt,
/// journal, transport or acceptance fixture is constructed by this helper.
private struct CombinedViewData {
    let base: AssetViewData
    let window: AnyJSON
    let rich: ManagedAnyCompleteReadObservation
    let text: String
    var textID: String { base.otherBlockID }

    init() throws {
        let base = try AssetViewData(presentation: .pdf)
        self.base = base
        let text = "Rich e\u{301} 🌱"; self.text = text
        var window = try XCTUnwrap(base.read.original["Window"]?.object)
        var editor = try XCTUnwrap(window["Editor"]?.object)
        var blocks = try XCTUnwrap(editor["Blocks"]?.array)
        let index = try XCTUnwrap(blocks.firstIndex { $0["ID"]?.string == base.otherBlockID })
        var paragraph = try XCTUnwrap(blocks[index].object)
        let opaque = Data("opaque combined paragraph canonical".utf8)
        paragraph["Type"] = .string("paragraph")
        paragraph["RawText"] = .string(text); paragraph["DisplayText"] = .string(text)
        paragraph["Editable"] = .bool(true); paragraph["Style"] = .object([:])
        paragraph["CanonicalContent"] = .string(opaque.base64EncodedString())
        paragraph["ContentSHA256"] = .string(AnyContentDigest.sha256(opaque))
        blocks[index] = .object(paragraph); editor["Blocks"] = .array(blocks)
        window["Editor"] = .object(editor)
        let combinedWindow = AnyJSON.object(window); self.window = combinedWindow
        let styles = blocks.map { block -> AnyJSON in
            let supported = block["ID"]?.string == base.otherBlockID
            return .object(["BlockID": block["ID"]!, "Type": block["Type"]!,
                "ContentSHA256": block["ContentSHA256"]!, "Supported": .bool(supported),
                "Style": supported ? .object([:]) : .null])
        }
        let richRead = try AnyStructuralRichReadObservation(.object([
            "Contract": .string(AnyStructuralRichReadContract.contract),
            "StyleContract": .string(AnyStructuralRichReadContract.styleContract),
            "Window": combinedWindow, "Styles": .array(styles)]), workspace: base.workspace,
            objectID: base.observed.reference.nativeObjectID, expectedEpoch: "component-epoch")
        var capabilities = try XCTUnwrap(base.observed.capabilities.original.object)
        capabilities["completeRichContract"] = .string(AnyStructuralRichContract.contract)
        capabilities["completeRichServiceAvailable"] = .bool(true)
        capabilities["completeRichRuntimeQualified"] = .bool(false)
        capabilities["completeRichActivated"] = .bool(false)
        capabilities["completeRichSemanticMarkerEditing"] = .bool(false)
        capabilities["completeRichOperations"] = .array(AnyStructuralRichOperationKind.allCases.map { .string($0.rawValue) })
        rich = .init(reference: base.observed.reference, ownerGeneration: base.observed.ownerGeneration,
            engineStartedAt: base.observed.engineStartedAt, networkID: base.observed.networkID,
            capabilities: base.observed.capabilities, read: richRead.window, pending: nil,
            richRead: richRead, richCapabilities: try .init(.object(capabilities)))
    }

    func assets(window changedWindow: AnyJSON? = nil, ownerGeneration: UUID? = nil,
                inspected: Bool = true, capabilities: AnyStructuralCompleteWindowCapabilities? = nil) throws
        -> ManagedAnyCompleteReadObservation {
        let current = changedWindow ?? window
        let blocks = try XCTUnwrap(current["Editor"]?["Blocks"]?.array)
        let originalRows = try XCTUnwrap(base.read.original["References"]?.array)
        let rows = try blocks.map { block -> AnyJSON in
            let original = try XCTUnwrap(originalRows.first { $0["BlockID"] == block["ID"] })
            return .object(["BlockID": block["ID"]!, "Type": block["Type"]!,
                "ContentSHA256": block["ContentSHA256"]!, "Supported": original["Supported"]!,
                "Reference": original["Reference"]!])
        }
        let read = try AnyStructuralManagedAssetReferenceRead(.object([
            "Contract": .string(AnyStructuralManagedAssetContract.read), "Window": current,
            "References": .array(rows)]), workspace: base.workspace,
            objectID: base.observed.reference.nativeObjectID, expectedEpoch: "component-epoch")
        return .init(reference: base.observed.reference,
            ownerGeneration: ownerGeneration ?? base.observed.ownerGeneration,
            engineStartedAt: base.observed.engineStartedAt, networkID: base.observed.networkID,
            capabilities: capabilities ?? base.observed.capabilities, read: read.window,
            pending: nil, assetRead: read, assetJournalInspected: inspected)
    }
}

/// Synthetic DATA only for pure route/readiness joins. All original mutation
/// qualification flags remain false; this value cannot issue an opaque owner.
private struct SelectedWriterViewData {
    let combined: CombinedViewData
    let original: AnyJSON

    init() throws {
        let combined = try CombinedViewData(); self.combined = combined
        var fields = try XCTUnwrap(combined.rich.richCapabilities?.original.object)
        fields["activationContract"] = .string(AnyStructuralContract.activation)
        fields["discoveryContract"] = .string(AnyStructuralContract.discovery)
        fields["requiresExplicitEpoch"] = .bool(true); fields["inverse"] = .bool(true)
        fields["completeRichReadContract"] = .string(AnyStructuralRichReadContract.contract)
        fields["completeRichStyleContract"] = .string(AnyStructuralRichReadContract.styleContract)
        fields["completeRichReadServiceAvailable"] = .bool(true)
        fields["structuralManagedAssetAppendContract"] = .string(AnyStructuralManagedAssetContract.append)
        fields["structuralManagedAssetReferenceContract"] = .string(AnyStructuralManagedAssetContract.reference)
        fields["structuralManagedAssetAppendServiceAvailable"] = .bool(true)
        fields["structuralManagedAssetReferenceServiceAvailable"] = .bool(true)
        fields["structuralManagedAssetRuntimeQualified"] = .bool(false)
        fields["structuralManagedAssetActivated"] = .bool(false)
        fields["structuralManagedAssetMaximumUploadBytes"] = .integer(4 << 20)
        fields["structuralManagedAssetMaximumEnvelopeBytes"] = .integer(1 << 20)
        fields["structuralManagedAssetMaximumDecodedPayloadBytes"] = .integer(1 << 20)
        fields["structuralManagedAssetMaximumHistoryBytes"] = .integer(8 << 20)
        fields["structuralManagedAssetAllMaximumSizeUploadsSupported"] = .bool(false)
        fields["structuralManagedAssetCrossDatasetAtomic"] = .bool(false)
        fields["managedExperimentalStructuralWriterPolicy"] = .string(AnyManagedStructuralWriterPolicy.experimentalV1.rawValue)
        fields["managedExperimentalStructuralWriterAdmitted"] = .bool(true)
        let contracts: [AnyManagedStructuralWriterContract] = [.keyboard, .complete, .rich, .assetAppend, .assetReference]
        fields["managedExperimentalStructuralWriterContracts"] = .array(contracts.map { .string($0.rawValue) })
        original = .object(fields)
    }

    func observation(marker: AnyManagedStructuralWriterPolicy? = .experimentalV1,
        richOriginal: AnyJSON? = nil, edit: (inout [String: AnyJSON]) -> Void = { _ in }) throws
        -> ManagedAnyCompleteReadObservation {
        var fields = try XCTUnwrap(original.object); edit(&fields)
        let value = AnyJSON.object(fields)
        let rich = combined.rich, assets = try combined.assets()
        return .init(reference: rich.reference, ownerGeneration: rich.ownerGeneration,
            engineStartedAt: rich.engineStartedAt, networkID: rich.networkID,
            capabilities: try .init(value), read: rich.read, pending: nil,
            richRead: rich.richRead, richCapabilities: try .init(richOriginal ?? value),
            assetRead: assets.assetRead, assetAppendCapabilities: try .init(value),
            assetReferenceCapabilities: try .init(value), assetJournalInspected: true,
            selectedWriterPolicy: marker)
    }
}

private actor SelectedWriterAuthorizationProbe {
    private(set) var calls = 0
    private let refuses: Bool
    init(refuses: Bool) { self.refuses = refuses }
    func authorize() throws {
        calls += 1
        if refuses { throw AnyManagedCompleteEditorFailure.unavailable }
    }
}
#endif
