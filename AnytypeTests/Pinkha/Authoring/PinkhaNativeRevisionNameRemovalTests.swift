import XCTest
import PinkhaKit
import Services
@testable import Anytype

/// These use the ACTUAL original controller, owner, and canonical MockBaseDocument.
/// No successful native writer/source binding, global service override, RPC permit,
/// account, or host authority is manufactured. Mounted positive acceptance is separate.
@MainActor
final class PinkhaNativeRevisionNameRemovalTests: XCTestCase {
    func testMissingNativeOwnerRefusesPreparationBeforeAnyMetadataAccess() {
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata)
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.enterEditionNameRemovalPresentation(presentation)

        XCTAssertFalse(model.canPrepareEditionNameRemoval)
        XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch))
        }
        XCTAssertNil(model.editionNameRemoval.review)
        XCTAssertFalse(model.isEditionNameRemovalActive)
        XCTAssertFalse(model.busy)
        XCTAssertEqual(model.editions, [bookmark])
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
        XCTAssertEqual(metadata.liveReads, 0)
    }

    func testActualBareOwnerCannotManufactureTheRequiredOriginalChildBinding() throws {
        let document = MockBaseDocument(objectId: "o", details: nil)
        document.mockSpaceId = "s"
        let owner = try unqualifiedOwner(document)
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata, owner: owner)
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.enterEditionNameRemovalPresentation(presentation)

        XCTAssertNoThrow(try owner.validateOwnership(), "Document identity alone is not original dispatch authority")
        XCTAssertThrowsError(try owner.childSourceBinding()) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch))
        }
        XCTAssertFalse(model.canPrepareEditionNameRemoval)
        XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch))
        }
        XCTAssertNil(model.editionNameRemoval.review)
        XCTAssertFalse(model.busy)
        XCTAssertEqual(owner.pendingOperationCount, 0)
        XCTAssertTrue(owner.isDrained)
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
    }

    func testExistingHostEditingPermissionRemainsRequiredBeforeChildAdmission() throws {
        let document = MockBaseDocument(objectId: "o", details: nil)
        document.mockSpaceId = "s"
        let owner = try unqualifiedOwner(document)
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata, owner: owner, canEdit: { false })
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.enterEditionNameRemovalPresentation(presentation)

        XCTAssertFalse(model.canPrepareEditionNameRemoval)
        XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)) {
            XCTAssertEqual($0 as? PinkhaRevisionError, .permissionDenied)
        }
        XCTAssertNil(model.editionNameRemoval.review)
        XCTAssertEqual(owner.pendingOperationCount, 0)
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
    }

    func testRetiredOriginalOwnerIsNotRevivedByReopeningTheConsumer() throws {
        let document = MockBaseDocument(objectId: "o", details: nil)
        document.mockSpaceId = "s"
        let owner = try unqualifiedOwner(document)
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata, owner: owner)
        let bookmark = row()
        model.editions = [bookmark]
        let first = UUID(), next = UUID()
        model.enterEditionNameRemovalPresentation(first)
        owner.retire()
        model.leaveEditionNameRemovalPresentation(first)
        model.enterEditionNameRemovalPresentation(next)

        XCTAssertTrue(owner.isRetired)
        XCTAssertFalse(model.canPrepareEditionNameRemoval)
        XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: next)) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.retired))
        }
        XCTAssertEqual(owner.pendingOperationCount, 0)
        XCTAssertFalse(model.isEditionNameRemovalActive)
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
    }

    func testActualOriginalOwnerRejectsByteChangedDocumentAndSpaceBeforeRemoval() throws {
        for changesObject in [true, false] {
            let document = MockBaseDocument(objectId: "\u{00E9}", details: nil)
            document.mockSpaceId = "\u{00E9}"
            let owner = try unqualifiedOwner(document)
            let metadata = NativeNameRemovalMetadataProbe()
            let model = PinkhaNativeRevisionController(
                objectID: document.objectId, spaceID: document.spaceId,
                metadata: metadata, canEdit: { true }, nativeOwner: owner)
            let bookmark = row()
            model.editions = [bookmark]
            let presentation = UUID()
            model.enterEditionNameRemovalPresentation(presentation)
            if changesObject { document.mockObjectId = "e\u{0301}" }
            else { document.mockSpaceId = "e\u{0301}" }

            XCTAssertFalse(model.canPrepareEditionNameRemoval)
            XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)) {
                XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.documentChanged))
            }
            XCTAssertNil(model.editionNameRemoval.review)
            XCTAssertEqual(model.editions, [bookmark])
            XCTAssertEqual(owner.pendingOperationCount, 0)
            XCTAssertEqual(metadata.reads, 0)
            XCTAssertEqual(metadata.casCalls, 0)
        }
    }

    func testAnUnregisteredOrReplacedPresentationCannotPrepareOrCloseTheCurrentOne() {
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata)
        let bookmark = row()
        model.editions = [bookmark]
        let first = UUID(), second = UUID()
        assertChangedReview {
            try model.prepareEditionNameRemoval(bookmark, presentationID: first)
        }
        model.enterEditionNameRemovalPresentation(first)
        model.enterEditionNameRemovalPresentation(second)
        assertChangedReview {
            try model.prepareEditionNameRemoval(bookmark, presentationID: first)
        }
        model.leaveEditionNameRemovalPresentation(first)
        // A stale departure must not close the new consumer. It therefore gets
        // as far as the real missing-owner rejection, not a missing presentation.
        XCTAssertThrowsError(try model.prepareEditionNameRemoval(bookmark, presentationID: second)) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch))
        }
        model.leaveEditionNameRemovalPresentation(second)
        assertChangedReview {
            try model.prepareEditionNameRemoval(bookmark, presentationID: second)
        }
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
        XCTAssertFalse(model.busy)
    }

    func testAStandaloneCoreReviewDoesNotGrantControllerRemovalOrRefreshAuthority() throws {
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata)
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.enterEditionNameRemovalPresentation(presentation)
        var transient = PinkhaRevisionNameRemovalPresentation()
        let scope = PinkhaRevisionNameRemovalPresentation.Scope(
            controllerID: UUID(), presentationID: presentation,
            historyGeneration: model.editionNameRemovalHistoryGeneration, objectID: "o", spaceID: "s")
        let review = try XCTUnwrap(transient.present(bookmark, scope: scope, displayedBookmarks: [bookmark]))

        for _ in 0..<2 {
            assertChangedReview { try model.removeEditionName(review, presentationID: presentation) }
            assertChangedReview {
                try model.refreshEditionNamesAfterRemoval(review, presentationID: presentation)
            }
        }
        model.cancelEditionNameRemovalConfirmation(review, presentationID: presentation)
        XCTAssertNil(model.editionNameRemoval.review)
        XCTAssertNil(model.editionNameRemoval.outcome)
        XCTAssertFalse(model.isEditionNameRemovalActive)
        XCTAssertFalse(model.busy)
        XCTAssertEqual(model.editions, [bookmark])
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
        XCTAssertEqual(metadata.liveReads, 0)
    }

    func testConsumerDepartureAndRejectedEntryNeverClearAnOriginalBusyOperation() {
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata)
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.busy = true
        model.enterEditionNameRemovalPresentation(presentation)

        XCTAssertFalse(model.canPrepareEditionNameRemoval)
        assertChangedReview {
            try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)
        }
        model.retireEditionNameRemovalIfHistoryChanged(presentation)
        model.leaveEditionNameRemovalPresentation(presentation)
        XCTAssertTrue(model.busy, "Only the original operation may release its original flag")
        XCTAssertFalse(model.isEditionNameRemovalActive)
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
        model.busy = false
        XCTAssertFalse(model.busy)
    }

    func testCancelledActualTaskCannotPrepareAReviewOrTouchMetadata() async throws {
        let document = MockBaseDocument(objectId: "o", details: nil)
        document.mockSpaceId = "s"
        let owner = try unqualifiedOwner(document)
        let metadata = NativeNameRemovalMetadataProbe()
        let model = controller(metadata: metadata, owner: owner)
        let bookmark = row()
        model.editions = [bookmark]
        let presentation = UUID()
        model.enterEditionNameRemovalPresentation(presentation)
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            do {
                try model.prepareEditionNameRemoval(bookmark, presentationID: presentation)
                return false
            } catch is CancellationError {
                return true
            } catch {
                return false
            }
        }
        let rejectedCancellation = await task.value
        XCTAssertTrue(rejectedCancellation)
        XCTAssertNil(model.editionNameRemoval.review)
        XCTAssertFalse(model.busy)
        XCTAssertFalse(model.isEditionNameRemovalActive)
        XCTAssertEqual(owner.pendingOperationCount, 0)
        XCTAssertEqual(metadata.reads, 0)
        XCTAssertEqual(metadata.casCalls, 0)
    }

    private func controller(metadata: NativeNameRemovalMetadataProbe,
                            owner: EditorDocumentWriteOwner? = nil,
                            canEdit: @escaping @MainActor () -> Bool = { true })
        -> PinkhaNativeRevisionController {
        .init(objectID: "o", spaceID: "s", metadata: metadata, canEdit: canEdit, nativeOwner: owner)
    }

    private func unqualifiedOwner(_ document: MockBaseDocument) throws -> EditorDocumentWriteOwner {
        let data = EditorPageObject(objectId: document.objectId, spaceId: document.spaceId,
                                    mode: .handling, blockId: nil, usecase: .embedded)
        // Deliberately use only the real document initializer. No source binding
        // is constructed: successful native ownership cannot be synthesized here.
        return try EditorDocumentWriteOwner(data: data, document: document)
    }

    private func row() -> PinkhaRevisionBookmark {
        .init(id: "legacy:א", nativeRevisionID: "native:מקור", name: "שם מהדורה",
              createdAt: Date(timeIntervalSinceReferenceDate: 42))
    }

    private func assertChangedReview(_ action: () throws -> Void,
                                     file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertThrowsError(try action(), file: file, line: line) { error in
            guard case .changedReview? = error as? PinkhaNativeRevisionController.EditionNameRemovalFailure else {
                XCTFail("Expected exact consumer review rejection, got \(error)", file: file, line: line)
                return
            }
        }
    }
}

@MainActor
private final class NativeNameRemovalMetadataProbe: PinkhaResearchMetadataStore {
    enum Failure: Error { case unexpectedMetadataAccess }
    var reads = 0
    var casCalls = 0
    var liveReads = 0

    func read(blockID: String, key: String) async throws -> String? {
        reads += 1
        throw Failure.unexpectedMetadataAccess
    }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        casCalls += 1
        throw Failure.unexpectedMetadataAccess
    }

    func liveBlockIDs() async throws -> Set<String> {
        liveReads += 1
        throw Failure.unexpectedMetadataAccess
    }
}
