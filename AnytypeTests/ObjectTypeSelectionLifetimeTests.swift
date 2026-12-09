import Foundation
import XCTest
import Services
@testable import Anytype

/// Canonical App component fixtures for the original selector, not native
/// installation acceptance. Controlled service returns do not certify rollback,
/// account/Space authorization, physical RPC drain or process-wide idempotency.
@MainActor
final class ObjectTypeSelectionLifetimeTests: XCTestCase {
    func testInstalledSelectionRemainsSynchronousAndPreservesTheOriginalType() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let row = try fixture.row()
            let attempt = fixture.select(row)
            XCTAssertEqual(fixture.completions.count, 1)
            XCTAssertEqual(fixture.completions.first?.type, row.type)
            XCTAssertTrue(fixture.model().hasCompletedSelection)
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testInstalledSelectionCanCompleteOnlyOnceBeforeRouting() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let row = try fixture.row()
            let first = fixture.select(row)
            let second = fixture.select(row)
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(second)
            XCTAssertEqual(fixture.completions.count, 1)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testSynchronousSelectionCallbackReentryCannotSelectAgain() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let row = try fixture.row()
            var reentrant: Int?
            fixture.onCompletion = { [weak fixture] _ in
                guard let fixture else { return }
                reentrant = fixture.select(row)
            }
            let first = fixture.select(row)
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(try XCTUnwrap(reentrant))
            XCTAssertEqual(fixture.completions.count, 1)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testReadOnlyLibraryAndSetQueryCanSelectInstalledTypesWithoutAWriteGate() async throws {
        for settings in [ObjectTypeSearchViewSettings.library, .queryInSet] {
            try await withObjectTypeSelectorFixture(settings: settings, editable: false) { fixture in
                try await load(fixture)
                let installed = try fixture.row()
                let library = try fixture.row(.library)
                XCTAssertFalse(fixture.model().participantCanEdit)
                XCTAssertTrue(fixture.model().canSelectType(installed.type, section: installed.section,
                                                            requestID: installed.requestID))
                XCTAssertFalse(fixture.model().canSelectType(library.type, section: library.section,
                                                             requestID: library.requestID))
                let attempt = fixture.select(installed)
                XCTAssertEqual(fixture.completions.first?.type, installed.type)
                try await fixture.waitForAttempt(attempt)
                let count = await fixture.workspace.requestCount
                XCTAssertEqual(count, 0)
            }
        }
    }

    func testLibrarySelectionWithoutOriginalParticipantEditObservationDoesNotInstall() async throws {
        try await withObjectTypeSelectorFixture(editable: false) { fixture in
            try await load(fixture)
            let attempt = fixture.select(try fixture.row(.library))
            try await fixture.waitForAttempt(attempt)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertTrue(fixture.completions.isEmpty)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testParticipantRemovalBetweenRenderAndTapIsReadAgainBeforeInstallation() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let row = try fixture.row(.library)
            XCTAssertTrue(fixture.model().canSelectType(row.type, section: row.section, requestID: row.requestID))
            fixture.participants.removeParticipant()
            // The published UI Boolean has not received its observer event yet.
            XCTAssertTrue(fixture.model().participantCanEdit)
            let attempt = fixture.select(row)
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(fixture.model().isInstalling)
        }
    }

    func testStaleRowCannotBorrowTheNewSnapshotEvenWhenItsTypeIsStillPresent() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let oldRow = try fixture.row()
            let read = fixture.search("replacement")
            try await fixture.finishSearch(read, startingAt: 2, query: "replacement",
                                           objects: [fixture.details("installed")])
            let newRow = try fixture.row()
            XCTAssertEqual(oldRow.type, newRow.type)
            XCTAssertNotEqual(oldRow.requestID, newRow.requestID)
            let rejected = fixture.select(oldRow)
            try await fixture.waitForAttempt(rejected)
            XCTAssertTrue(fixture.completions.isEmpty)
            let accepted = fixture.select(newRow)
            try await fixture.waitForAttempt(accepted)
            XCTAssertEqual(fixture.completions.first?.type, newRow.type)
        }
    }

    func testRowFromAFormerAppearanceCannotSelectInAReturnedLibraryScreen() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let oldRow = try fixture.row()
            fixture.model().onDisappear()
            let read = fixture.appear(query: "types")
            try await fixture.finishSearch(read, startingAt: 2, query: "types",
                                           objects: [fixture.details("installed")])
            let rejected = fixture.select(oldRow)
            try await fixture.waitForAttempt(rejected)
            XCTAssertTrue(fixture.completions.isEmpty)
            let accepted = fixture.select(try fixture.row())
            try await fixture.waitForAttempt(accepted)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testLibraryRowCannotBeRelabelledAsAnInstalledSection() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let library = try fixture.row(.library)
            let forgedSection = ObjectTypeSelectorFixture.Row(
                type: library.type, section: .objects, requestID: library.requestID
            )
            let attempt = fixture.select(forgedSection)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.completions.isEmpty)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalInstallReceivesExactSourceAndDestinationAndPublishesItsActualResult() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let library = try fixture.row(.library)
            let attempt = fixture.select(library)
            XCTAssertTrue(fixture.model().isInstalling)
            XCTAssertEqual(fixture.model().installingTypeID, library.type.id)
            let request = try await fixture.waitForInstall(0)
            XCTAssertEqual(Array(request.spaceID.utf8), Array(fixture.spaceID.utf8))
            XCTAssertEqual(Array(request.objectID.utf8), Array(library.type.id.utf8))
            XCTAssertEqual(library.type.spaceId, "original-library")
            XCTAssertTrue(fixture.completions.isEmpty)

            let returned = fixture.details("native-result", id: "actual-installed-id")
            try await fixture.workspace.complete(0, with: returned)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.completions.first?.type, ObjectType(details: returned))
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertNotNil(fixture.model().toastData)
            XCTAssertTrue(fixture.model().hasCompletedSelection)
            let cancelled = await fixture.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testDuplicateInstalledLibraryClipboardAndCreateActionsAreBlockedWhileInstallIsPending() async throws {
        try await withObjectTypeSelectorFixture(settings: .library) { fixture in
            try await load(fixture)
            let library = try fixture.row(.library)
            let first = fixture.select(library)
            _ = try await fixture.waitForInstall(0)
            let same = fixture.select(library)
            let installed = fixture.select(try fixture.row())
            fixture.pasteboard.setSlots(true)
            let paste = fixture.capture { fixture.model().createObjectFromClipboard() }
            fixture.model().createType(name: "must not start another selection")
            XCTAssertNil(fixture.model().newTypeInfo)
            try await fixture.waitForAttempt(same)
            try await fixture.waitForAttempt(installed)
            try await fixture.waitForAttempt(paste)
            XCTAssertEqual(fixture.pasteboard.emptyReadCount, 0)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(fixture.completions.isEmpty)
            try await fixture.workspace.complete(0, with: fixture.details("only"))
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testQueryReplacementSuppressesInstallPublicationWithoutCancellingItsTask() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let first = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            let read = fixture.search("new query")
            try await fixture.finishSearch(read, startingAt: 2, query: "new query",
                                           objects: [fixture.details("new")],
                                           library: [fixture.details("new-library", spaceID: "original-library")])
            XCTAssertTrue(fixture.model().isInstalling)
            let rejected = fixture.select(try fixture.row(.library))
            try await fixture.waitForAttempt(rejected)
            try await fixture.workspace.complete(0, with: fixture.details("old-result"))
            try await fixture.waitForAttempt(first)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertTrue(fixture.completions.isEmpty)
            XCTAssertNil(fixture.model().toastData)
            let count = await fixture.workspace.requestCount
            let cancelled = await fixture.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(count, 1)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testDisappearAndReappearKeepTheOldInstallBusyUntilItsOriginalReturn() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let old = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            fixture.model().onDisappear()
            XCTAssertTrue(fixture.model().isInstalling)
            let read = fixture.appear(query: "returned")
            try await fixture.finishSearch(read, startingAt: 2, query: "returned",
                                           library: [fixture.details("current-source", spaceID: "original-library")])
            let currentRow = try fixture.row(.library)
            let duplicate = fixture.select(currentRow)
            try await fixture.waitForAttempt(duplicate)
            let pendingCount = await fixture.workspace.requestCount
            XCTAssertEqual(pendingCount, 1)
            XCTAssertTrue(fixture.model().isInstalling)

            try await fixture.workspace.complete(0, with: fixture.details("old-result"))
            try await fixture.waitForAttempt(old)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertTrue(fixture.completions.isEmpty)
            XCTAssertNil(fixture.model().toastData)
            let cancelled = await fixture.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)

            let current = fixture.select(currentRow)
            _ = try await fixture.waitForInstall(1)
            try await fixture.workspace.complete(1, with: fixture.details("current-result"))
            try await fixture.waitForAttempt(current)
            XCTAssertEqual(fixture.completions.compactMap(\.type), [fixture.type("current-result")])
        }
    }

    func testLateInstallFailureCannotPublishIntoANewAppearance() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let old = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            fixture.model().onDisappear()
            let current = fixture.appear(query: "returned")
            try await fixture.finishSearch(current, startingAt: 2, query: "returned",
                                           objects: [fixture.details("current")])
            try await fixture.workspace.fail(0)
            try await fixture.waitForAttempt(old)
            XCTAssertNil(fixture.model().selectionError)
            XCTAssertNil(fixture.model().toastData)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertEqual(try fixture.row().type, fixture.type("current"))
        }
    }

    func testReleasedOwnerDoesNotCancelAnAdmittedOriginalInstallOrReceiveLateSuccess() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            weak var owner = fixture.model()
            let attempt = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            fixture.release()
            XCTAssertNil(owner)
            try await fixture.workspace.complete(0, with: fixture.details("late"))
            try await fixture.waitForAttempt(attempt)
            let cancelled = await fixture.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testReleasedOwnerBeforeInstallTaskEntryDoesNotDispatch() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            weak var owner = fixture.model()
            let attempt = fixture.select(try fixture.row(.library))
            fixture.release()
            XCTAssertNil(owner)
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testDisappearanceBeforeInstallTaskEntryRetiresTheReservationWithoutDispatch() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let attempt = fixture.select(try fixture.row(.library))
            fixture.model().onDisappear()
            try await fixture.waitForAttempt(attempt)
            XCTAssertFalse(fixture.model().isInstalling)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testQueryReplacementBeforeInstallTaskEntryDoesNotDispatchAStaleSelection() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let attempt = fixture.select(try fixture.row(.library))
            _ = fixture.search("replacement before admission")
            try await fixture.waitForAttempt(attempt)
            XCTAssertFalse(fixture.model().isInstalling)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalInstallFailureStaysVisibleAndRetryButtonOnlyRefreshesReads() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let old = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            try await fixture.workspace.fail(0)
            try await fixture.waitForAttempt(old)
            XCTAssertNotNil(fixture.model().selectionError)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertFalse(fixture.model().hasCompletedSelection)
            XCTAssertEqual(fixture.model().searchText, "types")
            let failedCount = await fixture.workspace.requestCount
            XCTAssertEqual(failedCount, 1)

            let read = fixture.retry()
            try await fixture.finishSearch(read, startingAt: 2, query: "types",
                                           library: [fixture.details("refreshed-source", spaceID: "original-library")])
            let afterRead = await fixture.workspace.requestCount
            XCTAssertEqual(afterRead, 1)
            XCTAssertNil(fixture.model().selectionError)
            let explicitSelection = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(1)
            try await fixture.workspace.complete(1, with: fixture.details("explicit-result"))
            try await fixture.waitForAttempt(explicitSelection)
            XCTAssertEqual(fixture.completions.compactMap(\.type), [fixture.type("explicit-result")])
        }
    }

    func testServiceCancellationIsVisibleWithoutAnAutomaticInstallRetry() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let attempt = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            try await fixture.workspace.fail(0, cancellation: true)
            try await fixture.waitForAttempt(attempt)
            XCTAssertNotNil(fixture.model().selectionError)
            XCTAssertFalse(fixture.model().isInstalling)
            XCTAssertTrue(fixture.completions.isEmpty)
            let count = await fixture.workspace.requestCount
            let cancelled = await fixture.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(count, 1)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testWrongDestinationSpaceIsNotRewrittenOrSelected() async throws {
        try await assertInvalidInstalledDetails(space: "different-space", id: "returned")
    }

    func testEmptyReturnedObjectIDDoesNotBecomeTheLibrarySourceID() async throws {
        try await assertInvalidInstalledDetails(space: nil, id: "")
    }

    func testInstallCompletionCallbackReentryCannotStartAnotherOriginalInstall() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let row = try fixture.row(.library)
            var reentrant: Int?
            fixture.onCompletion = { [weak fixture] _ in
                guard let fixture else { return }
                reentrant = fixture.select(row)
            }
            let first = fixture.select(row)
            _ = try await fixture.waitForInstall(0)
            try await fixture.workspace.complete(0, with: fixture.details("first"))
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(try XCTUnwrap(reentrant))
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testOriginalCreateCoverHasItsOwnMountedIdentityAndOneCompletion() async throws {
        try await withObjectTypeSelectorFixture(settings: .library) { fixture in
            try await load(fixture)
            fixture.model().createType(name: "טיוטה e\u{0301}")
            let child = try XCTUnwrap(fixture.model().newTypeInfo)
            XCTAssertEqual(child.data.spaceId, fixture.spaceID)
            XCTAssertEqual(Array(child.data.name.utf8), Array("טיוטה e\u{0301}".utf8))
            fixture.model().onDisappear()
            fixture.model().onCreateTypeSubmit(type: fixture.type("too-early"), presentationID: child.id)
            XCTAssertTrue(fixture.completions.isEmpty)
            fixture.model().creationDidAppear(id: UUID())
            fixture.model().onCreateTypeSubmit(type: fixture.type("wrong-child"), presentationID: child.id)
            XCTAssertTrue(fixture.completions.isEmpty)

            fixture.model().creationDidAppear(id: child.id)
            fixture.model().onCreateTypeSubmit(type: fixture.type("created"), presentationID: child.id)
            fixture.model().onCreateTypeSubmit(type: fixture.type("duplicate"), presentationID: child.id)
            XCTAssertEqual(fixture.completions.compactMap(\.type), [fixture.type("created")])
            fixture.model().creationDidDisappear(id: child.id)
            fixture.model().creationDidDismiss()
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testRequestedButNeverMountedCreateCoverCannotPublishAType() async throws {
        try await withObjectTypeSelectorFixture(settings: .library) { fixture in
            try await load(fixture)
            fixture.model().createType(name: "not mounted")
            let child = try XCTUnwrap(fixture.model().newTypeInfo)
            fixture.model().onDisappear()
            fixture.model().onCreateTypeSubmit(type: fixture.type("not accepted"), presentationID: child.id)
            fixture.model().creationDidDismiss()
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testDismissedCreateCoverCannotDeliverIntoReturnedSelectorOrANewChild() async throws {
        try await withObjectTypeSelectorFixture(settings: .library) { fixture in
            try await load(fixture)
            fixture.model().createType(name: "first")
            let first = try XCTUnwrap(fixture.model().newTypeInfo)
            fixture.model().onDisappear()
            fixture.model().creationDidAppear(id: first.id)
            fixture.model().creationDidDisappear(id: first.id)
            fixture.model().newTypeInfo = nil
            fixture.model().creationDidDismiss()
            let read = fixture.appear(query: "returned")
            try await fixture.finishSearch(read, startingAt: 3, query: "returned",
                                           objects: [fixture.details("current")])
            fixture.model().onCreateTypeSubmit(type: fixture.type("old"), presentationID: first.id)
            XCTAssertTrue(fixture.completions.isEmpty)
            XCTAssertTrue(fixture.model().canBeginSelection)

            fixture.model().createType(name: "second")
            let second = try XCTUnwrap(fixture.model().newTypeInfo)
            XCTAssertNotEqual(first.id, second.id)
            fixture.model().onDisappear()
            fixture.model().creationDidAppear(id: second.id)
            fixture.model().onCreateTypeSubmit(type: fixture.type("wrong"), presentationID: first.id)
            XCTAssertTrue(fixture.completions.isEmpty)
            fixture.model().onCreateTypeSubmit(type: fixture.type("second"), presentationID: second.id)
            XCTAssertEqual(fixture.completions.compactMap(\.type), [fixture.type("second")])
        }
    }

    func testOriginalCreationCompletionKeepsItsSynchronousDismissalHandoffUntilOnDismiss() async throws {
        try await withObjectTypeSelectorFixture(settings: .library) { fixture in
            try await load(fixture)
            fixture.model().createType(name: "handoff")
            let child = try XCTUnwrap(fixture.model().newTypeInfo)
            fixture.model().onDisappear()
            fixture.model().creationDidAppear(id: child.id)
            // The unchanged producer calls dismiss and then its completion in
            // one MainActor turn. A cover-disappearance notification alone is
            // not the completed fullScreenCover onDismiss acknowledgement.
            fixture.model().creationDidDisappear(id: child.id)
            fixture.model().onCreateTypeSubmit(type: fixture.type("created"), presentationID: child.id)
            fixture.model().creationDidDismiss()
            XCTAssertEqual(fixture.completions.compactMap(\.type), [fixture.type("created")])
            fixture.model().onCreateTypeSubmit(type: fixture.type("late"), presentationID: child.id)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testOriginalClipboardCallbackCompletesOnceWithoutInstallingAType() async throws {
        try await withObjectTypeSelectorFixture(settings: .quickCaptureObjectCreation) { fixture in
            fixture.pasteboard.setSlots(true)
            try await load(fixture)
            let first = fixture.capture { fixture.model().createObjectFromClipboard() }
            let duplicate = fixture.capture { fixture.model().createObjectFromClipboard() }
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(duplicate)
            XCTAssertEqual(fixture.completions.count, 1)
            guard case .createFromPasteboard = fixture.completions[0].result else {
                return XCTFail("Original clipboard result must remain unchanged")
            }
            XCTAssertEqual(fixture.pasteboard.emptyReadCount, 1)
            let count = await fixture.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    private func load(_ fixture: ObjectTypeSelectorFixture) async throws {
        let read = fixture.appear(query: "types")
        try await fixture.finishSearch(
            read, startingAt: 0, query: "types",
            objects: [fixture.details("installed")],
            library: [fixture.details("library", spaceID: "original-library")]
        )
    }

    private func assertInvalidInstalledDetails(space: String?, id: String) async throws {
        try await withObjectTypeSelectorFixture { fixture in
            try await load(fixture)
            let attempt = fixture.select(try fixture.row(.library))
            _ = try await fixture.waitForInstall(0)
            try await fixture.workspace.complete(0, with: fixture.details("invalid", spaceID: space, id: id))
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.completions.isEmpty)
            XCTAssertNotNil(fixture.model().selectionError)
            XCTAssertNil(fixture.model().toastData)
            XCTAssertFalse(fixture.model().isInstalling)
        }
    }
}
