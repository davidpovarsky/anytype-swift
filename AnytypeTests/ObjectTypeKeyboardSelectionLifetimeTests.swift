import Foundation
import SwiftUI
import XCTest
import Services
import AnytypeCore
@testable import Anytype

/// These cases use the original controlled service continuations and task
/// lifetimes. Cleanup is not used as evidence that an admitted write drained.
@MainActor
final class ObjectTypeKeyboardSelectionLifetimeTests: XCTestCase {
    func testReturnSelectsAnInstalledReadonlyTypeExactlyOnce() async throws {
        try await withObjectTypeManagementFixture(settings: .queryInSet, editable: false) { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertTrue(h.send(.return, snapshot: snapshot))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.model().hasCompletedSelection)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(f.completions.count, 1)
            guard case .objectType(let selected) = try XCTUnwrap(f.completions.first) else {
                return XCTFail("Expected original installed-type selection")
            }
            XCTAssertEqual(selected, snapshot.rows[0].type)
            XCTAssertFalse(f.model().participantCanEdit)
            let installs = await f.workspace.requestCount
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(installs, 0)
            XCTAssertEqual(deletes, 0)
            XCTAssertTrue(f.provider.writes.isEmpty)
        }
    }

    func testLibraryReturnWaitsForTheOriginalInstallAndUsesItsActualReturnedType() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            var handled = false
            let attempt = f.capture { handled = h.send(.return, snapshot: snapshot) }
            let request = try await f.waitForInstall(0)
            XCTAssertTrue(handled)
            XCTAssertEqual(request.objectID, "type-source")
            XCTAssertEqual(Array(request.spaceID.utf8), Array(f.spaceID.utf8))
            XCTAssertTrue(f.model().isInstalling)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
            let returned = f.details("installed", id: "actual-installed-id")
            try await f.workspace.complete(0, with: returned)
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model().isInstalling)
            XCTAssertTrue(f.model().hasCompletedSelection)
            XCTAssertEqual(f.completions.count, 1)
            guard case .objectType(let selected) = try XCTUnwrap(f.completions.first) else {
                return XCTFail("Expected actual returned original type")
            }
            XCTAssertEqual(selected, ObjectType(details: returned))
            let cancelled = await f.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testRepeatedKeyboardCallbacksCannotAdmitASecondPendingInstall() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let first = f.capture { XCTAssertTrue(h.send(.return, snapshot: snapshot)) }
            _ = try await f.waitForInstall(0)
            let repeated = f.capture {
                XCTAssertFalse(h.send(.return, snapshot: snapshot))
                XCTAssertFalse(h.send(.downArrow, phase: .repeat, snapshot: snapshot))
            }
            try await f.waitForAttempt(repeated)
            let count = await f.workspace.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(f.completions.isEmpty)
            try await f.workspace.complete(0, with: f.details("installed"))
            try await f.waitForAttempt(first)
            XCTAssertEqual(f.completions.count, 1)
            XCTAssertNil(f.model().keyboardFocusID)
        }
    }

    func testOriginalPermissionRecheckRejectsLibraryActionAfterTheRenderedObservation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertTrue(f.model().participantCanEdit)
            f.participants.setEditable(false)
            // The key may be consumed; that is never a native success receipt.
            let attempt = f.capture { _ = h.send(.return, snapshot: snapshot) }
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model().isInstalling)
            XCTAssertFalse(f.model().hasCompletedSelection)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
            let count = await f.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testObservedReadonlyLibraryCannotAcquireAFocusTarget() async throws {
        try await withObjectTypeManagementFixture(editable: false) { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.upArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(h.scrolls.isEmpty)
            XCTAssertTrue(f.completions.isEmpty)
            let count = await f.workspace.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testWrongSpaceInstallReturnRemainsAVisibleOriginalFailure() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let attempt = f.capture { _ = h.send(.return, snapshot: snapshot) }
            _ = try await f.waitForInstall(0)
            try await f.workspace.complete(0, with: f.details("wrong", space: "other-space"))
            try await f.waitForAttempt(attempt)
            XCTAssertNotNil(f.model().selectionError)
            XCTAssertFalse(f.model().hasCompletedSelection)
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            let count = await f.workspace.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testOriginalInstallFailureDoesNotAutomaticallyReactivateOrRetry() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let attempt = f.capture { _ = h.send(.return, snapshot: snapshot) }
            _ = try await f.waitForInstall(0)
            try await f.workspace.fail(0, cancellation: true)
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model().isInstalling)
            XCTAssertNotNil(f.model().selectionError)
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            let first = await f.reads.requestCount
            let readOnlyRetry = f.capture { f.model().retrySearch() }
            try await f.finishSearch(readOnlyRetry, startingAt: first, query: "library",
                                     objects: [], library: [f.details("source", space: "original-library")])
            let count = await f.workspace.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testDisappearanceRetiresKeyboardPublicationButDrainsTheAdmittedInstall() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let attempt = f.capture { _ = h.send(.return, snapshot: snapshot) }
            _ = try await f.waitForInstall(0)
            f.model().onDisappear()
            XCTAssertTrue(f.model().isInstalling)
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            try await f.workspace.complete(0, with: f.details("installed"))
            try await f.waitForAttempt(attempt)
            let cancelled = await f.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertFalse(f.model().isInstalling)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testAReplacementSearchCannotPublishTheOlderKeyboardInstallResult() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", objects: [],
                             library: [f.details("source", space: "original-library")])
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: old))
            let attempt = f.capture { _ = h.send(.return, snapshot: old) }
            _ = try await f.waitForInstall(0)
            try await f.replaceQuery("new", objects: [f.details("new")])
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertFalse(h.send(.downArrow, snapshot: current))
            try await f.workspace.complete(0, with: f.details("older-installed"))
            try await f.waitForAttempt(attempt)
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertFalse(h.send(.return, snapshot: old))
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-new".utf8))
            let cancelled = await f.workspace.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testActualCreationCoverLifetimeRetiresKeyboardAndResumesOnlyANewRead() async throws {
        try await withObjectTypeManagementFixture(settings: .library) { f in
            try await f.load()
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: old))
            f.model().createType(name: "new type")
            let child = try XCTUnwrap(f.model().newTypeInfo)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: old))
            f.model().onDisappear()
            f.model().creationDidAppear(id: child.id)
            f.model().onAppear()
            f.model().creationDidDisappear(id: child.id)
            let first = await f.reads.requestCount
            let dismissal = f.capture { f.model().creationDidDismiss() }
            try await f.finishSearch(dismissal, startingAt: first, objects: [f.details("resumed")])
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertNil(f.model().newTypeInfo)
            XCTAssertNotEqual(current.requestID, old.requestID)
            XCTAssertFalse(h.send(.downArrow, snapshot: old))
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-resumed".utf8))
            XCTAssertTrue(f.completions.isEmpty)
            let installs = await f.workspace.requestCount
            XCTAssertEqual(installs, 0)
        }
    }

    func testOriginalDeleteConfirmationClearsAndBlocksKeyboardUntilCancelled() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot())
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            f.model().cancelTypeDeletion(id: prompt.id)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertTrue(f.completions.isEmpty)
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(deletes, 0)
        }
    }

    func testAnAdmittedDeleteKeepsItsOriginalReservationAgainstKeyboardActions() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("target"), f.details("other")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let deletion = try f.confirmDeletion(f.snapshot(id: "type-target"))
            _ = try await f.waitForDeletion(0)
            XCTAssertTrue(f.model().isManagingType)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            try await f.deletions.fail(0)
            try await f.waitForAttempt(deletion)
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(f.model().managementFailure?.deletionOutcomeIsUncertain == true)
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-other".utf8))
            XCTAssertTrue(f.completions.isEmpty)
            let deletes = await f.deletions.requestCount
            let installs = await f.workspace.requestCount
            XCTAssertEqual(deletes, 1)
            XCTAssertEqual(installs, 0)
        }
    }

    func testSearchAndFocusCannotClearAnUncertainOriginalDeletionTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            let a = f.details("target"), b = f.details("other")
            try await f.load(objects: [a, b])
            let old = try objectTypeKeyboardSnapshot(f)
            let deletion = try f.confirmDeletion(f.snapshot(id: "type-target"))
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0)
            try await f.waitForAttempt(deletion)
            let failure = try XCTUnwrap(f.model().managementFailure)
            try await f.replaceQuery("again", objects: [a, b])
            let current = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertFalse(h.send(.return, snapshot: old))
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-other".utf8))
            h.focused = false
            f.model().keyboardFocusDidChange(isFocused: false, snapshot: current)
            h.focused = true
            XCTAssertFalse(h.send(.return, snapshot: current))
            let retainedFailure = try XCTUnwrap(f.model().managementFailure)
            XCTAssertTrue(retainedFailure.deletionOutcomeIsUncertain)
            XCTAssertEqual(retainedFailure.snapshot.requestID, failure.snapshot.requestID)
            XCTAssertEqual(Array(retainedFailure.snapshot.type.id.utf8), Array(a.id.utf8))
            let target = try f.snapshot(id: "type-target")
            XCTAssertFalse(f.model().canSelectType(target.type, section: target.section,
                                                   requestID: target.requestID))
            XCTAssertTrue(f.completions.isEmpty)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testLoadingFailureAndEmptyReadHaveNoKeyboardResultTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: old))
            let first = await f.reads.requestCount
            f.model().searchText = "failure"
            let attempt = f.capture { f.model().search(text: "failure") }
            XCTAssertFalse(h.send(.downArrow, snapshot: old))
            XCTAssertNil(f.model().keyboardFocusID)
            _ = try await f.waitForRead(first)
            try await f.reads.fail(first)
            try await f.waitForAttempt(attempt)
            guard case .failed = f.model().state else {
                return XCTFail("Expected the original failed read")
            }
            XCTAssertFalse(h.send(.return, snapshot: old))
            try await f.replaceQuery("", objects: [])
            guard case .emptyScreen = f.model().state else {
                return XCTFail("Expected the original empty read")
            }
            XCTAssertFalse(h.send(.downArrow, snapshot: old))
            XCTAssertNil(f.model().keyboardSnapshot(renderedSections: []))
            XCTAssertTrue(f.completions.isEmpty)
            let installs = await f.workspace.requestCount
            XCTAssertEqual(installs, 0)
        }
    }

    func testRetainedKeyboardCallbackCannotCrossARealParentReappearance() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            let retained = h.retained(snapshot: old)
            XCTAssertTrue(retained(.downArrow))
            f.model().onDisappear()
            try await f.load()
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertNotEqual(old.presentationID, current.presentationID)
            XCTAssertFalse(retained(.return))
            XCTAssertFalse(retained(.downArrow))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            XCTAssertTrue(h.send(.return, snapshot: current))
            XCTAssertEqual(f.completions.count, 1)
        }
    }

    func testOriginalLocalPinRefreshCannotLendItsNewRowsToAnOldKeyClosure() async throws {
        try await withObjectTypeManagementFixture { f in
            let a = f.details("target"), b = f.details("other")
            try await f.load(objects: [a, b])
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: old))
            let row = try f.snapshot(id: "type-target")
            let first = await f.reads.requestCount
            let pin = f.capture { f.model().performTypeManagement(.pin, snapshot: row) }
            XCTAssertNil(f.model().keyboardFocusID)
            try await f.finishSearch(pin, startingAt: first, pinned: [a], objects: [b])
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertFalse(h.send(.return, snapshot: old))
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            XCTAssertEqual(f.model().keyboardFocusID?.sectionIndex, 0)
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testReentrantFocusReadPreventsSelectionAfterConsumingTheFocusTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            var reads = 0
            let result = ObjectTypeSearchView.handleKeyboardInput(
                key: .return, phase: .down, modifiers: [], snapshot: snapshot,
                model: f.model(), isFocused: {
                    reads += 1
                    if reads == 2 { f.model().searchText = "retired before original selection" }
                    return true
                }, scroll: { _ in XCTFail("Activation must not scroll") }
            )
            XCTAssertFalse(objectTypeKeyboardWasHandled(result))
            XCTAssertEqual(reads, 2)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(f.model().hasCompletedSelection)
            XCTAssertTrue(f.completions.isEmpty)
            let installs = await f.workspace.requestCount
            XCTAssertEqual(installs, 0)
        }
    }

    func testReentrantReturnFromFocusGetterCannotBorrowTheInFlightSelection() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            var reads = 0
            var nestedHandled: Bool?
            let result = ObjectTypeSearchView.handleKeyboardInput(
                key: .return, phase: .down, modifiers: [], snapshot: snapshot,
                model: f.model(), isFocused: {
                    reads += 1
                    if reads == 1 { nestedHandled = h.send(.return, snapshot: snapshot) }
                    return true
                }, scroll: { _ in XCTFail("Selection must not scroll") }
            )
            XCTAssertTrue(objectTypeKeyboardWasHandled(result))
            XCTAssertEqual(nestedHandled, false)
            XCTAssertEqual(reads, 2)
            XCTAssertEqual(f.completions.count, 1)
            XCTAssertTrue(f.model().hasCompletedSelection)
            XCTAssertNil(f.model().keyboardFocusID)
        }
    }

    func testRetainedScrollCannotRunAfterTheOriginalSelectionCallbackCompleted() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let target = try XCTUnwrap(f.model().keyboardFocusID)
            let retainedScroll = {
                f.model().scrollKeyboardFocus(target, snapshot: snapshot,
                                               isFocused: { h.focused },
                                               scroll: { h.scrolls.append($0) })
            }
            XCTAssertTrue(h.send(.return, snapshot: snapshot))
            XCTAssertFalse(retainedScroll())
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertEqual(f.completions.count, 1)
            XCTAssertTrue(f.model().hasCompletedSelection)
        }
    }
}
