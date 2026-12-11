import Foundation
import Testing
@testable import Services
import Combine
import SwiftProtobuf
import AnytypeCore
import AsyncTools
import ProtobufMessages
@testable import Anytype

@Suite(.serialized)
final class QuickCaptureServiceTests {
    private let storage: CaptureDraftStorageStub
    private let middleware: CaptureMiddlewareStub
    private let service: QuickCaptureService
    private let types: CaptureTypeProviderStub
    private let active: CaptureActiveSpaceStub

    init() {
        let storage = CaptureDraftStorageStub()
        let middleware = CaptureMiddlewareStub()
        self.storage = storage
        self.middleware = middleware
        let types = CaptureTypeProviderStub()
        self.types = types
        let active = CaptureActiveSpaceStub()
        self.active = active
        Container.shared.quickCaptureDraftStorage.register { storage }
        Container.shared.objectLifecycleService.register { middleware }
        Container.shared.objectActionsService.register { middleware }
        Container.shared.searchMiddleService.register { middleware }
        Container.shared.crossSpaceSearchMiddleService.register { middleware }
        Container.shared.participantsStorage.register { CaptureParticipantsStub() }
        Container.shared.objectTypeProvider.register { types }
        Container.shared.activeSpaceManager.register { active }
        Container.shared.blockService.register { middleware }
        Container.shared.pasteboardMiddleService.register { middleware }
        service = QuickCaptureService()
    }

    deinit {
        Container.shared.quickCaptureDraftStorage.reset()
        Container.shared.objectLifecycleService.reset()
        Container.shared.objectActionsService.reset()
        Container.shared.searchMiddleService.reset()
        Container.shared.crossSpaceSearchMiddleService.reset()
        Container.shared.participantsStorage.reset()
        Container.shared.objectTypeProvider.reset()
        Container.shared.activeSpaceManager.reset()
        Container.shared.blockService.reset()
        Container.shared.pasteboardMiddleService.reset()
    }

    @Test func explicitlyDiscardedDraftIsDeletedBeforePointerIsCleared() async throws {
        await middleware.setView(view())
        try await service.clearDraft(objectId: "draft", spaceId: "space")
        #expect(await middleware.deletedIds == ["draft"])
        #expect(storage.draftObjectId(spaceId: "space") == nil)
        #expect(await middleware.archiveCalls == 0)
    }

    @Test func failedExplicitDiscardPreservesPointer() async {
        await middleware.setView(view())
        await middleware.failDelete()
        await #expect(throws: CaptureTestError.self) {
            try await service.clearDraft(objectId: "draft", spaceId: "space")
        }
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func missingSnapshotRootOrDetailsNeverAuthorizesDeletion() async {
        var noRoot = view()
        noRoot.blocks = []
        var noDetails = view()
        noDetails.details = []
        for snapshot in [noRoot, noDetails] {
            await middleware.setView(snapshot)
            await #expect(throws: QuickCaptureError.self) {
                try await service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space")
            }
        }
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func failedReadNeverDeletesOrClearsPointer() async {
        await #expect(throws: CaptureTestError.self) {
            try await service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space")
        }
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func cancellationBeforeDeleteKeepsTheDraftAndPointer() async {
        await middleware.setView(view())
        let service = service
        let cleanup = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return try await service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space")
        }
        await #expect(throws: CancellationError.self) { try await cleanup.value }
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func visibleDraftIsNotAutoDeleted() async throws {
        await middleware.setView(view(details: draft().updated(by: ["isHidden": false.protobufValue])))
        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func publishedArchivedDeletedAndForeignObjectsAreProtected() async {
        let variants = [
            draft().updated(by: ["isDraft": false.protobufValue]),
            draft().updated(by: ["isArchived": true.protobufValue]),
            draft().updated(by: ["isDeleted": true.protobufValue]),
            draft().updated(by: ["creator": "someone-else".protobufValue])
        ]
        for details in variants {
            await middleware.setView(view(details: details))
            await #expect(throws: QuickCaptureError.self) {
                try await service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space")
            }
        }
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func descriptionAndNestedBodyTextAreProtected() async throws {
        for style in [BlockText.Style.description, .text] {
            var snapshot = view()
            snapshot.blocks.append(try #require(BlockInformationConverter.convert(information:
                .empty(id: "nested", content: .text(.plain("Unsent", contentType: style)))
            )))
            await middleware.setView(snapshot)
            #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        }
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func attachmentOnlyDraftIsProtected() async throws {
        var snapshot = view()
        snapshot.blocks.append(try #require(BlockInformationConverter.convert(information:
            .empty(id: "image", content: .file(.empty(contentType: .image)))
        )))
        await middleware.setView(snapshot)
        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func unconvertibleBlockPreventsCleanup() async {
        var snapshot = view()
        snapshot.blocks.append(.with { $0.id = "unknown" })
        await middleware.setView(snapshot)
        await #expect(throws: QuickCaptureError.self) {
            try await service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space")
        }
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func cleanupDoesNotClearReplacementPointer() async throws {
        await middleware.setView(view())
        storage.setDraftObjectId("replacement", spaceId: "space")
        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        #expect(storage.draftObjectId(spaceId: "space") == "replacement")
        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test(arguments: [true, false])
    func legacyDraftIsResolvedWithoutWritingDraftFlag(preferLocalHint: Bool) async throws {
        // Object.SetDetails rejects isDraft in a space where no object was created with it,
        // so opening never stamps a legacy draft.
        let legacy = ObjectDetails(id: "draft", values: [
            "isHidden": true.protobufValue, "spaceId": "space".protobufValue,
            "creator": "me".protobufValue, "createdDate": 1.protobufValue,
            "name": "Unsent legacy draft".protobufValue, "isDraft": .with { $0.nullValue = .nullValue }
        ])
        let newer = draft(id: "newer").updated(by: ["createdDate": 2.protobufValue])
        await middleware.setSearchRecords([legacy, newer])
        _ = try await service.discoverDrafts()

        let resolved = try await service.storedDraft(spaceId: "space", preferLocalHint: preferLocalHint)

        #expect(resolved?.id == "newer")
        #expect(await middleware.detailWrites.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "newer")
    }

    @Test func clearedDraftIsNotResurrectedByStaleSearch() async throws {
        // The stub keeps deleted records in search results, like the space index does for a
        // moment after Object.ListDelete.
        await middleware.setSearchRecords([draft()])

        try await service.clearDraft(objectId: "draft", spaceId: "space")

        #expect(await middleware.deletedIds == ["draft"])
        #expect(storage.draftObjectId(spaceId: "space") == nil)
        #expect(try await service.storedDraft(spaceId: "space") == nil)
        #expect(try await service.discoverDrafts().drafts.isEmpty)
    }

    @Test func publishingLegacyDraftWritesOnlyHiddenFlag() async throws {
        let legacy = ObjectDetails(id: "draft", values: [
            "isHidden": true.protobufValue, "spaceId": "space".protobufValue, "creator": "me".protobufValue
        ])
        await middleware.setSearchRecords([legacy])

        try await service.commitDraft(objectId: "draft", spaceId: "space")

        let writes = await middleware.detailWrites
        #expect(writes.count == 1)
        #expect(writes.first?.contextID == "draft")
        let flags = writtenFlags(writes.first?.details)
        #expect(flags.isHidden == false)
        #expect(flags.isDraft == nil)
    }

    @Test func publishingFlaggedDraftClearsBothFlagsInOneWrite() async throws {
        await middleware.setSearchRecords([draft()])

        try await service.commitDraft(objectId: "draft", spaceId: "space")

        let writes = await middleware.detailWrites
        #expect(writes.count == 1)
        let flags = writtenFlags(writes.first?.details)
        #expect(flags.isDraft == false)
        #expect(flags.isHidden == false)
    }


    @Test func completeCopyRetainsSourceWithoutAConditionalDeleteContract() async {
        await configureMove()
        await expectUnverifiedMove()
        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.deletedIds.isEmpty)
        #expect(await middleware.previewReads == ["draft", "copy", "draft", "copy"])
        expectBothPointers()
        #expect(storage.lastCaptureSpaceId() == "space")
    }

    @Test func moveWithLostFormattingKeepsBothRecoverableDrafts() async {
        var target = moveView(target: true)
        target.blocks[1].text.clearMarks()
        await configureMove(target: [target])
        await expectMoveRefusal()
        #expect(await middleware.previewReads == ["draft", "copy"])
    }

    @Test func moveWithChangedSourceNativeDataNeverDeletesIt() async {
        var changed = moveView()
        changed.blocks[1].verticalAlign = .bottom
        await configureMove(source: [moveView(), changed])
        await expectMoveRefusal()
        #expect(await middleware.previewReads == ["draft", "copy", "draft"])
    }

    @Test func moveRechecksTargetAfterTheSourceReadSuspends() async {
        var changed = moveView(target: true)
        changed.blocks[1].text.text = "A later remote edit"
        await configureMove(target: [moveView(target: true), changed])
        await expectMoveRefusal()
        #expect(await middleware.previewReads == ["draft", "copy", "draft", "copy"])
    }

    @Test func failedMoveReadbackKeepsBothPointersAndNeverDeletes() async {
        await configureMove(target: [])
        await #expect(throws: CaptureTestError.self) {
            try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
        }
        expectBothPointers()
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func moveNeverDispatchesTheUnconditionalDeleteEvenIfItWouldFail() async {
        await configureMove()
        await middleware.failDelete()
        await expectUnverifiedMove()
        expectBothPointers()
        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func missingCrossSpaceTypeDoesNotFallBackOrDeleteTheSource() async {
        await configureMove()
        types.failTargetMapping.value = true
        await #expect(throws: CaptureTestError.self) {
            try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
        }
        #expect(await middleware.createdCalls == 0)
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(storage.draftObjectId(spaceId: "target-space") == nil)
    }

    @Test func cancellationAfterPasteKeepsBothDraftsAndNeverDeletes() async {
        await configureMove()
        await middleware.cancelOnPaste()
        let service = service
        let move = Task {
            try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
        }
        await #expect(throws: CancellationError.self) { try await move.value }
        expectBothPointers()
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func targetWithWrongTypeOrSpaceNeverAuthorizesSourceDeletion() async {
        for changedFields in [
            ["type": "wrong-type".protobufValue],
            ["spaceId": "wrong-space".protobufValue]
        ] {
            var changed = moveView(target: true)
            changed.details[0].details.fields.merge(changedFields) { _, new in new }
            await configureMove(target: [changed])
            await #expect(throws: QuickCaptureError.self) {
                try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
            }
            expectBothPointers()
            #expect(await middleware.deletedIds.isEmpty)
            // A retained partial target is deliberately not discoverable as a
            // disposable empty draft for the second independent fixture variant.
            storage.setDraftObjectId(nil, spaceId: "target-space")
        }
    }


    @Test func alreadyCancelledObtainDoesNotPrepareSearchOrCreate() async {
        let service = service
        let operation = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return try await service.obtainDraft(spaceId: "target-space")
        }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(active.prepares.value == 0)
        #expect(await middleware.searchCalls == 0)
        #expect(await middleware.createdCalls == 0)
        #expect(storage.lastCaptureSpaceId() == "space")
    }

    @Test func cancellationDuringPreparationDoesNotStartDraftResolution() async {
        await configureMove()
        active.cancelsAfterPrepare.value = true
        let service = service
        let operation = Task { try await service.obtainDraft(spaceId: "target-space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.searchCalls == 0)
        #expect(await middleware.createdCalls == 0)
        #expect(storage.draftObjectId(spaceId: "target-space") == nil)
    }

    @Test func cancelledRestoredReadDoesNotChangeTheLastCaptureSpace() async {
        storage.setDraftObjectId("restored", spaceId: "target-space")
        let restored = ObjectDetails(id: "restored", values: [
            "spaceId": "target-space".protobufValue, "isDraft": true.protobufValue,
            "isHidden": true.protobufValue, "creator": "me".protobufValue
        ])
        await middleware.setSearchRecords([restored])
        await middleware.cancelOnSearch()
        let service = service
        let operation = Task { try await service.obtainDraft(spaceId: "target-space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(storage.draftObjectId(spaceId: "target-space") == "restored")
        #expect(storage.lastCaptureSpaceId() == "space")
        #expect(await middleware.createdCalls == 0)
    }

    @Test func cancellationDuringDraftReadNeverStartsDeletion() async {
        await middleware.setSearchRecords([draft()])
        await middleware.cancelOnSearch()
        let service = service
        let operation = Task { try await service.clearDraft(objectId: "draft", spaceId: "space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.deleteAttempts == 0)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func cancellationDuringDraftReadNeverStartsPublication() async {
        await middleware.setSearchRecords([draft()])
        await middleware.cancelOnSearch()
        let service = service
        let operation = Task { try await service.commitDraft(objectId: "draft", spaceId: "space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.detailWrites.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
    }

    @Test func cancelledEmptySearchDoesNotCreateAReplacementDraft() async {
        await configureMove()
        await middleware.cancelOnSearch()
        let service = service
        let operation = Task { try await service.obtainDraft(spaceId: "target-space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.createdCalls == 0)
        #expect(storage.draftObjectId(spaceId: "target-space") == nil)
    }

    @Test func cancellationAfterPositiveCreateRetainsItsRecoveryPointer() async {
        await configureMove()
        await middleware.cancelOnCreate()
        let service = service
        let operation = Task { try await service.obtainDraft(spaceId: "target-space") }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.createdCalls == 1)
        #expect(storage.draftObjectId(spaceId: "target-space") == "copy")
        #expect(storage.lastCaptureSpaceId() == "space")
        #expect(await middleware.deletedIds.isEmpty)
    }

    @Test func cancellationAfterAcknowledgedPublicationKeepsItsAcknowledgement() async throws {
        await middleware.setSearchRecords([draft()])
        await middleware.cancelOnDetailsWrite()
        let service = service
        let operation = Task { try await service.commitDraft(objectId: "draft", spaceId: "space") }
        try await operation.value
        #expect(await middleware.detailWrites.count == 1)
        #expect(storage.draftObjectId(spaceId: "space") == nil)
        #expect(await middleware.searchCalls == 1)
    }

    @Test func cancellationAfterAcknowledgedDeleteKeepsItsAcknowledgement() async throws {
        await middleware.setSearchRecords([draft()])
        await middleware.cancelOnDelete()
        let service = service
        let operation = Task { try await service.clearDraft(objectId: "draft", spaceId: "space") }
        try await operation.value
        #expect(await middleware.deleteAttempts == 1)
        #expect(await middleware.deletedIds == ["draft"])
        #expect(storage.draftObjectId(spaceId: "space") == nil)
    }

    @Test func cancellationAfterCopyNeverCreatesOrPublishesATarget() async {
        await configureMove()
        await middleware.cancelOnCopy()
        let service = service
        let operation = Task {
            try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
        }
        await #expect(throws: CancellationError.self) { try await operation.value }
        #expect(await middleware.createdCalls == 0)
        #expect(await middleware.detailWrites.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(storage.draftObjectId(spaceId: "target-space") == nil)
    }

    @Test func sourceChangedDuringSecondTargetReadIsRetainedWithoutDelete() async throws {
        await configureMove()
        var changed = moveView()
        changed.blocks[1].text.text = "A source edit after the source verification"
        await middleware.changeSourceDuringSecondTargetRead(changed)
        await expectUnverifiedMove()
        #expect(await middleware.previewReads == ["draft", "copy", "draft", "copy"])
        #expect(await middleware.deleteAttempts == 0)
        let remaining = try #require(await middleware.currentSourceView())
        #expect(remaining.blocks[1].text.text == "A source edit after the source verification")
        expectBothPointers()
    }

    @Test func repeatedMoveDoesNotManufactureMorePartiallyCopiedDrafts() async {
        var partial = moveView(target: true)
        partial.blocks = [.with { $0.id = "copy"; $0.smartblock = .init() }]
        await configureMove(target: [partial])
        for _ in 0..<2 {
            await #expect(throws: QuickCaptureError.self) {
                try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
            }
            expectBothPointers()
        }
        #expect(await middleware.createdCalls == 1)
        #expect(await middleware.deleteAttempts == 0)
    }


    @Test func emptyDraftSnapshotIsRetainedWithoutConditionalDelete() async throws {
        await middleware.setView(view())

        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))

        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.deletedIds.isEmpty)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(storage.lastCaptureSpaceId() == "space")
        #expect(await middleware.detailWrites.isEmpty)
        #expect(await middleware.archiveCalls == 0)
    }

    @Test func contentArrivingAfterTheEmptyPreviewIsNeverDeleted() async throws {
        await middleware.setView(view())
        var changed = view()
        changed.blocks[0].childrenIds = ["arrived-after-read"]
        changed.blocks.append(.with {
            $0.id = "arrived-after-read"
            $0.text.text = "A remote edit after the empty read"
        })
        // The original ObjectShow boundary returns its captured empty value
        // after the fixture's current native object has already changed.
        await middleware.replaceAfterNextPreview(changed)

        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))

        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.deletedIds.isEmpty)
        let retained = try #require(await middleware.currentPreviewSnapshot())
        #expect(retained == changed)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(storage.lastCaptureSpaceId() == "space")
    }

    @Test func nativeDeleteEmptyFlagDoesNotAuthorizeAnUnconditionalDelete() async throws {
        let flagged = draft().updated(by: [
            "internalFlags": .with {
                $0.listValue.values = [Anytype_Model_InternalFlag.Value.editorDeleteEmpty.rawValue.protobufValue]
            }
        ])
        #expect(flagged.internalFlagsValue.contains(.editorDeleteEmpty))
        await middleware.setView(view(details: flagged))

        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))

        #expect(await middleware.deleteAttempts == 0)
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(await middleware.detailWrites.isEmpty)
    }

    @Test func repeatedAutomaticCleanupReopensTheSameRecoverableDraft() async throws {
        await middleware.setView(view())
        await middleware.setSearchRecords([draft()])
        for _ in 0..<3 {
            #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        }

        let restored = try await service.obtainDraft(spaceId: "space")

        #expect(restored.id == "draft")
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(await middleware.createdCalls == 0)
        #expect(await middleware.deleteAttempts == 0)
        #expect(await middleware.detailWrites.isEmpty)
    }

    @Test func explicitDiscardAfterRetainedCleanupUsesTheOriginalAcknowledgement() async throws {
        await middleware.setView(view())
        await middleware.setSearchRecords([draft()])
        #expect(try await !service.deleteDraftIfEmpty(objectId: "draft", spaceId: "space"))
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(await middleware.deleteAttempts == 0)

        try await service.clearDraft(objectId: "draft", spaceId: "space")

        #expect(await middleware.deleteAttempts == 1)
        #expect(await middleware.deletedIds == ["draft"])
        #expect(storage.draftObjectId(spaceId: "space") == nil)
        #expect(await middleware.archiveCalls == 0)
        #expect(try await service.storedDraft(spaceId: "space") == nil)
    }

    private func configureMove(
        source: [ObjectViewModel]? = nil, target: [ObjectViewModel]? = nil
    ) async {
        await middleware.configureMove(
            source: source ?? [moveView()], target: target ?? [moveView(target: true)],
            created: moveDetails(target: true)
        )
    }

    private func expectUnverifiedMove() async {
        do {
            _ = try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
            Issue.record("A move must not report completion without an original conditional delete")
        } catch QuickCaptureError.sourceDeletionUnverified {
            // The original and positively created target remain independently recoverable.
        } catch {
            Issue.record("Unexpected move failure: \(error)")
        }
    }

    private func expectMoveRefusal() async {
        await #expect(throws: QuickCaptureError.self) {
            try await service.moveDraft(objectId: "draft", from: "space", to: "target-space")
        }
        expectBothPointers()
        #expect(await middleware.deletedIds.isEmpty)
    }

    private func expectBothPointers() {
        #expect(storage.draftObjectId(spaceId: "space") == "draft")
        #expect(storage.draftObjectId(spaceId: "target-space") == "copy")
    }

    private func moveDetails(target: Bool) -> ObjectDetails {
        ObjectDetails(id: target ? "copy" : "draft", values: [
            "isHidden": true.protobufValue, "isDraft": true.protobufValue,
            "spaceId": (target ? "target-space" : "space").protobufValue,
            "type": (target ? "target-type" : "source-type").protobufValue,
            "creator": "me".protobufValue
        ])
    }

    private func moveView(target: Bool = false) -> ObjectViewModel {
        let details = moveDetails(target: target)
        let bodyID = target ? "copy-body" : "source-body"
        return .with {
            $0.rootID = details.id
            $0.blocks = [
                .with { $0.id = details.id; $0.smartblock = .init(); $0.childrenIds = [bodyID] },
                .with {
                    $0.id = bodyID
                    $0.text.text = "Keep"
                    $0.text.marks.marks = [.with {
                        $0.type = .bold; $0.range.from = 0; $0.range.to = 4
                    }]
                }
            ]
            $0.details = [.with { $0.id = details.id; $0.details.fields = details.values }]
        }
    }

    private func writtenFlags(_ details: [BundledDetails]?) -> (isDraft: Bool?, isHidden: Bool?) {
        var flags: (isDraft: Bool?, isHidden: Bool?) = (nil, nil)
        for detail in details ?? [] {
            switch detail {
            case .isDraft(let value): flags.isDraft = value
            case .isHidden(let value): flags.isHidden = value
            default: break
            }
        }
        return flags
    }

    private func draft(id: String = "draft") -> ObjectDetails {
        ObjectDetails(id: id, values: [
            "isHidden": true.protobufValue, "isDraft": true.protobufValue,
            "spaceId": "space".protobufValue, "creator": "me".protobufValue
        ])
    }

    private func view(details: ObjectDetails? = nil) -> ObjectViewModel {
        let details = details ?? draft()
        return .with {
            $0.rootID = details.id
            $0.blocks = [.with { $0.id = details.id; $0.smartblock = .init() }]
            $0.details = [.with { $0.id = details.id; $0.details.fields = details.values }]
        }
    }
}

private enum CaptureTestError: Error { case unavailable }

private final class CaptureDraftStorageStub: QuickCaptureDraftStorageProtocol, Sendable {
    private let ids = AtomicStorage(["space": "draft"])
    private let lastSpace = AtomicStorage("space")
    func draftObjectId(spaceId: String) -> String? { ids.value[spaceId] }
    func draftObjectIds() -> [String] { Array(ids.value.values) }
    func setDraftObjectId(_ objectId: String?, spaceId: String) { ids.access { $0[spaceId] = objectId } }
    func clearDraftObjectId(_ objectId: String, spaceId: String) {
        ids.access {
            guard let currentId = $0[spaceId], currentId.utf8.elementsEqual(objectId.utf8) else { return }
            $0[spaceId] = nil
        }
    }
    func lastCaptureSpaceId() -> String? { lastSpace.value }
    func setLastCaptureSpaceId(_ spaceId: String) { lastSpace.value = spaceId }
}

private final class CaptureParticipantsStub: ParticipantsStorageProtocol, Sendable {
    let participants = ["space", "target-space"].map { spaceId in Participant(
        id: "me", localName: "", globalName: "", icon: nil, status: .active, permission: .owner,
        identity: "", identityProfileLink: "", spaceId: spaceId, type: ""
    ) }
    private let stream = AsyncToManyStream<[Participant]>()
    var participantsSequence: AnyAsyncSequence<[Participant]> { stream.eraseToAnyAsyncSequence() }
    func startSubscription() async { }
    func stopSubscription() async { }
}

private actor CaptureMiddlewareStub: ObjectLifecycleServiceProtocol, ObjectActionsServiceProtocol, SearchMiddleServiceProtocol, CrossSpaceSearchMiddleServiceProtocol {
    private var snapshot: ObjectViewModel?
    private var replacementAfterPreview: ObjectViewModel?
    private var records = [ObjectDetails]()
    private var deleteFails = false
    private var moveViews: [String: [ObjectViewModel]]?
    private var createdDraft: ObjectDetails?
    fileprivate var cancelsOnPaste = false
    private(set) var previewReads = [String]()
    private(set) var createdCalls = 0
    private(set) var searchCalls = 0
    private(set) var deleteAttempts = 0
    private var cancelsOnSearch = false
    private var cancelsOnCreate = false
    private var cancelsOnDetailsWrite = false
    private var cancelsOnDelete = false
    fileprivate var cancelsOnCopy = false
    private var sourceChangeDuringSecondTargetRead: ObjectViewModel?
    private(set) var deletedIds = [String]()
    private(set) var detailWrites = [(contextID: String, details: [BundledDetails])]()
    private(set) var archiveCalls = 0

    func setView(_ view: ObjectViewModel) { snapshot = view }
    func replaceAfterNextPreview(_ value: ObjectViewModel) { replacementAfterPreview = value }
    func currentPreviewSnapshot() -> ObjectViewModel? { snapshot }
    func setSearchRecords(_ records: [ObjectDetails]) { self.records = records }
    func failDelete() { deleteFails = true }
    func cancelOnPaste() { cancelsOnPaste = true }
    func cancelOnSearch() { cancelsOnSearch = true }
    func cancelOnCreate() { cancelsOnCreate = true }
    func cancelOnDetailsWrite() { cancelsOnDetailsWrite = true }
    func cancelOnDelete() { cancelsOnDelete = true }
    func cancelOnCopy() { cancelsOnCopy = true }
    func changeSourceDuringSecondTargetRead(_ value: ObjectViewModel) { sourceChangeDuringSecondTargetRead = value }
    func currentSourceView() -> ObjectViewModel? { moveViews?["draft"]?.first }
    func configureMove(source: [ObjectViewModel], target: [ObjectViewModel], created: ObjectDetails) {
        moveViews = ["draft": source, "copy": target]
        createdDraft = created
    }

    func openForPreview(contextId: String, spaceId: String) async throws -> ObjectViewModel {
        if var views = moveViews?[contextId] {
            previewReads.append(contextId)
            if contextId == "copy", previewReads.filter({ $0 == "copy" }).count == 2,
               let changed = sourceChangeDuringSecondTargetRead {
                moveViews?["draft"] = [changed]
            }
            guard let first = views.first else { throw CaptureTestError.unavailable }
            if views.count > 1 { views.removeFirst(); moveViews?[contextId] = views }
            return first
        }
        guard let snapshot else { throw CaptureTestError.unavailable }
        if let replacement = replacementAfterPreview {
            self.snapshot = replacement
            replacementAfterPreview = nil
        }
        return snapshot
    }
    func open(contextId: String, spaceId: String) async throws -> ObjectViewModel { throw CaptureTestError.unavailable }
    func close(contextId: String, spaceId: String) async throws { }

    func delete(objectIds: [String]) async throws {
        deleteAttempts += 1
        if deleteFails { throw CaptureTestError.unavailable }
        deletedIds.append(contentsOf: objectIds)
        if cancelsOnDelete { withUnsafeCurrentTask { $0?.cancel() } }
    }

    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws {
        detailWrites.append((contextID, details))
        if cancelsOnDetailsWrite { withUnsafeCurrentTask { $0?.cancel() } }
    }

    func search(data: SearchRequest) async throws -> [ObjectDetails] {
        searchCalls += 1
        if cancelsOnSearch { withUnsafeCurrentTask { $0?.cancel() } }
        if let ids = data.filters.first(where: { $0.relationKey == "id" })?.value.listValue.values.map(\.stringValue) {
            return records.filter { $0.spaceId == data.spaceId && ids.contains($0.id) }
        }
        return records.filter { $0.spaceId == data.spaceId && $0.values["isDraft"]?.boolValue == true }
            .sorted { ($0.createdDate ?? .distantPast) > ($1.createdDate ?? .distantPast) }
    }

    func search(data: CrossSpaceSearchRequest) async throws -> CrossSpaceSearchResult {
        let localIds = data.filters.first?.nestedFilters.first(where: { $0.relationKey == "id" })?.value.listValue.values.map(\.stringValue) ?? []
        return CrossSpaceSearchResult(records: records.filter { $0.values["isDraft"]?.boolValue == true || localIds.contains($0.id) }
            .sorted { ($0.createdDate ?? .distantPast) > ($1.createdDate ?? .distantPast) }, allStoresLoaded: true)
    }

    func setArchive(objectIds: [String], _ isArchived: Bool) async throws { archiveCalls += 1 }
    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey, shouldDeleteEmptyObject: Bool, shouldSelectType: Bool, shouldSelectTemplate: Bool, spaceId: String, origin: ObjectOrigin, templateId: String?, createdInContext: String, createdInContextRef: String, additionalDetails: [BundledDetails]) async throws -> ObjectDetails {
        createdCalls += 1
        guard let createdDraft else { throw CaptureTestError.unavailable }
        if cancelsOnCreate { withUnsafeCurrentTask { $0?.cancel() } }
        return createdDraft
    }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { throw CaptureTestError.unavailable }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { throw CaptureTestError.unavailable }
    func updateLayout(contextID: String, value: Int) async throws { throw CaptureTestError.unavailable }
    func duplicate(objectId: String) async throws -> String { throw CaptureTestError.unavailable }
    func applyTemplate(objectId: String, templateId: String) async throws { throw CaptureTestError.unavailable }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { throw CaptureTestError.unavailable }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { throw CaptureTestError.unavailable }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { throw CaptureTestError.unavailable }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { throw CaptureTestError.unavailable }
    func setObjectSetType(objectId: String) async throws { throw CaptureTestError.unavailable }
    func setObjectCollectionType(objectId: String) async throws { throw CaptureTestError.unavailable }
    func setSource(objectId: String, source: [String]) async throws { throw CaptureTestError.unavailable }
    func undo(objectId: String) async throws { throw CaptureTestError.unavailable }
    func redo(objectId: String) async throws { throw CaptureTestError.unavailable }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String, position: Anytype_Model_Block.Position) async throws { throw CaptureTestError.unavailable }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String, spaceId: String) async throws -> ObjectDetails { throw CaptureTestError.unavailable }
}


// These are the original service protocols at the existing App unit-test boundary.
// Controlled RPC readbacks exercise QuickCaptureService itself; they do not qualify
// a live middleware clone, cross-device transaction or the full application.
private final class CaptureActiveSpaceStub: ActiveSpaceManagerProtocol, Sendable {
    let prepares = AtomicStorage(0)
    let cancelsAfterPrepare = AtomicStorage(false)
    private let stream = AsyncToManyStream<AccountInfo?>()
    var workspaceInfoStream: AnyAsyncSequence<AccountInfo?> { stream.eraseToAnyAsyncSequence() }
    var workspaceInfo: AccountInfo? { nil }
    func setActiveSpace(spaceId: String?) async throws -> AccountInfo? { nil }
    func prepareSpaceForPreview(spaceId: String) async {
        prepares.access { $0 += 1 }
        if cancelsAfterPrepare.value { withUnsafeCurrentTask { $0?.cancel() } }
    }
    func prepareWidgets() async { }
    func startSubscription() async { }
    func stopSubscription() async { }
}

private final class CaptureTypeProviderStub: ObjectTypeProviderProtocol, Sendable {
    let failTargetMapping = AtomicStorage(false)
    var syncPublisher: AnyPublisher<Void, Never> { Just(()).eraseToAnyPublisher() }
    func setDefaultObjectType(type: ObjectType, spaceId: String, route: AnalyticsDefaultObjectTypeChangeRoute) { }
    func defaultObjectType(spaceId: String) throws -> ObjectType { type(spaceId: spaceId) }
    func defaultObjectTypePublisher(spaceId: String) -> AnyPublisher<ObjectType, Never> {
        Just(type(spaceId: spaceId)).eraseToAnyPublisher()
    }
    func objectType(id: String) throws -> ObjectType { type(spaceId: id == "source-type" ? "space" : "target-space") }
    func objectType(recommendedLayout: DetailsLayout, spaceId: String) throws -> ObjectType { type(spaceId: spaceId) }
    func objectType(uniqueKey: ObjectTypeUniqueKey, spaceId: String) throws -> ObjectType {
        if failTargetMapping.value { throw CaptureTestError.unavailable }
        return type(spaceId: spaceId)
    }
    func objectTypes(spaceId: String) -> [ObjectType] { [type(spaceId: spaceId)] }
    func deletedObjectType(id: String) -> ObjectType { type(spaceId: "space") }
    func startSubscription(spaceId: String) async { }
    func stopSubscription() async { }
    func prepareData(spaceId: String) async { }
    private func type(spaceId: String) -> ObjectType {
        ObjectType(details: ObjectDetails(id: spaceId == "space" ? "source-type" : "target-type", values: [
            "uniqueKey": "ot-note".protobufValue, "spaceId": spaceId.protobufValue
        ]))
    }
}

extension CaptureMiddlewareStub: PasteboardMiddlewareServiceProtocol, BlockServiceProtocol {
    func copy(blockInformations: [BlockInformation], objectId: String, selectedTextRange: NSRange) async throws -> PasteboardCopyResult? {
        if cancelsOnCopy { withUnsafeCurrentTask { $0?.cancel() } }
        let blocks = try blockInformations.map { information in
            guard let block = BlockInformationConverter.convert(information: information) else {
                throw CaptureTestError.unavailable
            }
            return try block.jsonString()
        }
        return PasteboardCopyResult(textSlot: "", htmlSlot: "", blockSlot: blocks)
    }
    func pasteBlock(_ blocks: [String], objectId: String, context: PasteboardActionContext) async throws -> PasteboardPasteResult {
        if cancelsOnPaste { withUnsafeCurrentTask { $0?.cancel() } }
        return PasteboardPasteResult(caretPosition: 0, isSameBlockCaret: false, blockIds: ["copy-body"])
    }
    func addFirstBlock(contextId: String, info: BlockInformation) async throws -> String { "paste-focus" }

    func pasteText(_ text: String, objectId: String, context: PasteboardActionContext) async throws -> PasteboardPasteResult { throw CaptureTestError.unavailable }
    func pasteHTML(_ html: String, objectId: String, context: PasteboardActionContext) async throws -> PasteboardPasteResult { throw CaptureTestError.unavailable }
    func pasteFiles(_ files: [PasteboardFile], objectId: String, context: PasteboardActionContext) async throws -> PasteboardPasteResult { throw CaptureTestError.unavailable }
    func cut(blockInformations: [BlockInformation], objectId: String, selectedTextRange: NSRange) async throws -> PasteboardCopyResult? { throw CaptureTestError.unavailable }
    func add(contextId: String, targetId: String, info: BlockInformation, position: BlockPosition) async throws -> String { throw CaptureTestError.unavailable }
    func delete(contextId: String, blockIds: [String]) async throws { throw CaptureTestError.unavailable }
    func duplicate(contextId: String, targetId: String, blockIds: [String], position: BlockPosition) async throws { throw CaptureTestError.unavailable }
    func move(contextId: String, blockIds: [String], targetContextID: String, dropTargetID: String, position: BlockPosition) async throws { throw CaptureTestError.unavailable }
    func setAlign(objectId: String, blockIds: [String], alignment: LayoutAlignment) async throws { throw CaptureTestError.unavailable }
    func setBackgroundColor(objectId: String, blockIds: [String], color: MiddlewareColor) async throws { throw CaptureTestError.unavailable }
    func setFields(objectId: String, blockId: String, fields: BlockFields) async throws { throw CaptureTestError.unavailable }
    func setBlockColor(objectId: String, blockIds: [String], color: MiddlewareColor) async throws { throw CaptureTestError.unavailable }
    func replace(objectId: String, blockIds: [String], targetId: String) async throws { throw CaptureTestError.unavailable }
    func replaceBlock(contextId: String, blockId: String, info: BlockInformation) async throws -> String { throw CaptureTestError.unavailable }
    func move(objectId: String, blockId: String, targetId: String, position: Anytype_Model_Block.Position) async throws { throw CaptureTestError.unavailable }
    func moveToPage(objectId: String, blockIds: [String], pageId: String) async throws { throw CaptureTestError.unavailable }
    func setLinkAppearance(objectId: String, blockIds: [String], appearance: BlockLink.Appearance) async throws { throw CaptureTestError.unavailable }
    func changeMarkup(objectId: String, blockIds: [String], markType: MarkupType) async throws { throw CaptureTestError.unavailable }
    func lastBlockId(from objectId: String, spaceId: String) async throws -> String { throw CaptureTestError.unavailable }
    func convertChildrenToObjects(contextId: String, blocksIds: [String], typeUniqueKey: ObjectTypeUniqueKey, templateId: String) async throws -> [String] { throw CaptureTestError.unavailable }
    func createBlockLink(contextId: String, targetId: String, spaceId: String, details: [BundledDetails], typeUniqueKey: ObjectTypeUniqueKey, position: BlockPosition, templateId: String) async throws -> String { throw CaptureTestError.unavailable }
}
