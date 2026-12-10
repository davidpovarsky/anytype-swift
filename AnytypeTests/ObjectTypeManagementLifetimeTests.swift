import Foundation
import XCTest
import Combine
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

/// Real original selector at its existing service boundaries. These are App
/// component fixtures, not native deletion, rollback or storage acceptance.
@MainActor
final class ObjectTypeManagementLifetimeTests: XCTestCase {
    func testDeleteRequiresExplicitConfirmationBeforeTheOriginalService() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            f.model().performTypeManagement(.delete, snapshot: row)
            let confirmation = try XCTUnwrap(f.model().deleteConfirmation)
            XCTAssertEqual(confirmation.snapshot.type, row.type)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertFalse(f.model().canBeginSelection)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            f.model().cancelTypeDeletion(id: confirmation.id)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.model().canBeginSelection)
        }
    }

    func testConfirmedDeleteUsesExactOriginalIdentityAndRefreshesOnlyAfterReturn() async throws {
        try await withObjectTypeManagementFixture { f in
            let detail = f.details("שָׁלוֹם 👩🏽‍💻", id: "type-e\u{0301}")
            try await f.load(objects: [detail])
            let row = try f.snapshot()
            let attempt = try f.confirmDeletion(row)
            XCTAssertTrue(f.model().isManagingType)
            XCTAssertEqual(Array(try XCTUnwrap(f.model().managingTypeID).utf8), Array(detail.id.utf8))
            XCTAssertNil(f.model().deleteConfirmation)
            let request = try await f.waitForDeletion(0)
            XCTAssertEqual(Array(request.typeID.utf8), Array(detail.id.utf8))
            XCTAssertEqual(Array(request.spaceID.utf8), Array(f.spaceID.utf8))
            XCTAssertEqual(try f.snapshot().type, row.type)
            XCTAssertTrue(f.completions.isEmpty)
            let first = await f.reads.requestCount
            try await f.deletions.complete(0)
            try await f.finishSearch(attempt, startingAt: first, objects: [])
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertNil(f.model().managementFailure)
            XCTAssertFalse(f.model().hasCompletedSelection)
            guard case .emptyScreen = f.model().state else { return XCTFail("Expected actual empty read") }
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            let active = await f.deletions.activeCount
            XCTAssertEqual(cancelled, false)
            XCTAssertEqual(active, 0)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testPendingDeleteExcludesDuplicateMutationSelectionClipboardAndCreation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(pinned: [f.details("pinned")])
            let row = try f.snapshot()
            let pin = try f.snapshot(.pins)
            f.model().performTypeManagement(.delete, snapshot: row)
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            let attempt = f.capture { f.model().confirmTypeDeletion(prompt) }
            let duplicate = f.capture { f.model().confirmTypeDeletion(prompt) }
            _ = try await f.waitForDeletion(0)
            f.model().performTypeManagement(.pin, snapshot: row)
            f.model().performTypeManagement(.unpin, snapshot: pin)
            f.model().performTypeManagement(.setDefault, snapshot: row)
            f.model().performTypeManagement(.delete, snapshot: row)
            f.model().didSelectType(row.type, section: row.section, requestID: row.requestID)
            f.pasteboard.setSlots(true)
            let paste = f.capture { f.model().createObjectFromClipboard() }
            f.model().createType(name: "no competing creation")
            try await f.waitForAttempt(duplicate)
            try await f.waitForAttempt(paste)
            XCTAssertNil(f.model().newTypeInfo)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertEqual(f.pasteboard.emptyReadCount, 0)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 1)
            let first = await f.reads.requestCount
            try await f.deletions.complete(0)
            try await f.finishSearch(attempt, startingAt: first, objects: [])
        }
    }

    func testQueryReplacementWhileDeleteDrainsDoesNotCancelOrPublishOldRows() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let old = try f.snapshot()
            let attempt = try f.confirmDeletion(old)
            _ = try await f.waitForDeletion(0)
            try await f.replaceQuery("new query", objects: [f.details("current")])
            XCTAssertTrue(f.model().isManagingType)
            XCTAssertEqual(try f.snapshot().type.id, "type-current")
            let first = await f.reads.requestCount
            try await f.deletions.complete(0)
            try await f.finishSearch(attempt, startingAt: first, query: "new query",
                                     objects: [f.details("current-after-return")])
            XCTAssertEqual(try f.snapshot().type.id, "type-current-after-return")
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testDisappearAndReappearKeepDeleteBusyUntilTheOriginalReturn() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            _ = try await f.waitForDeletion(0)
            f.model().onDisappear()
            XCTAssertTrue(f.model().isManagingType)
            try await f.load(query: "returned", objects: [f.details("returned")])
            let current = try f.snapshot()
            f.model().performTypeManagement(.delete, snapshot: current)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertFalse(f.model().canSelectType(current.type, section: current.section,
                                                   requestID: current.requestID))
            let first = await f.reads.requestCount
            try await f.deletions.complete(0)
            try await f.finishSearch(attempt, startingAt: first, query: "returned",
                                     objects: [f.details("returned")])
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertTrue(f.model().canBeginSelection)
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testReleasedOwnerDoesNotCancelAnAdmittedDeleteOrReceiveItsResult() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            _ = try await f.waitForDeletion(0)
            weak var owner = f.model()
            let readsBefore = await f.reads.requestCount
            f.release()
            XCTAssertNil(owner)
            try await f.deletions.complete(0)
            try await f.waitForAttempt(attempt)
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            let readsAfter = await f.reads.requestCount
            let active = await f.deletions.activeCount
            XCTAssertEqual(cancelled, false)
            XCTAssertEqual(readsAfter, readsBefore)
            XCTAssertEqual(active, 0)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testDisappearanceBeforeTaskEntryRetiresTheDeleteWithoutDispatch() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            f.model().onDisappear()
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertNil(f.model().managementFailure)
        }
    }

    func testReleasedOwnerBeforeTaskEntryDoesNotDispatchDelete() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            weak var owner = f.model()
            f.release()
            XCTAssertNil(owner)
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testPermissionRemovalAfterRenderingIsReadAgainAtConfirmation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            f.model().performTypeManagement(.delete, snapshot: row)
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            f.participants.removeParticipant()
            XCTAssertTrue(f.model().participantCanEdit)
            let attempt = f.capture { f.model().confirmTypeDeletion(prompt) }
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertNil(f.model().deleteConfirmation)
        }
    }

    func testPermissionRemovalBeforeTaskEntryPreventsTheNativeCall() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            f.participants.removeParticipant()
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertNil(f.model().managementFailure)
        }
    }

    func testDeleteFailureRetainsTargetUncertaintyAcrossExplicitReadRefresh() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("target"), f.details("other")])
            let row = try f.snapshot(id: "type-target")
            let attempt = try f.confirmDeletion(row)
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0)
            try await f.waitForAttempt(attempt)
            let failure = try XCTUnwrap(f.model().managementFailure)
            XCTAssertTrue(failure.deletionOutcomeIsUncertain)
            XCTAssertEqual(failure.snapshot.type, row.type)
            XCTAssertEqual(failure.message, ObjectTypeManagementFixtureError.serviceFailure.localizedDescription)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertFalse(f.model().canSelectType(row.type, section: row.section, requestID: row.requestID))
            let first = await f.reads.requestCount
            let refresh = f.capture { f.model().retrySearch() }
            try await f.finishSearch(refresh, startingAt: first,
                                     objects: [f.details("target"), f.details("other")])
            let current = try f.snapshot(id: "type-target")
            let other = try f.snapshot(id: "type-other")
            XCTAssertTrue(try XCTUnwrap(f.model().managementFailure).deletionOutcomeIsUncertain)
            XCTAssertFalse(f.model().canManageType(.delete, snapshot: current))
            XCTAssertFalse(f.model().canManageType(.delete, snapshot: other))
            XCTAssertFalse(f.model().canSelectType(current.type, section: current.section,
                                                   requestID: current.requestID))
            XCTAssertTrue(f.model().canSelectType(other.type, section: other.section, requestID: other.requestID))
            f.model().performTypeManagement(.delete, snapshot: current)
            XCTAssertNil(f.model().deleteConfirmation)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testProviderCancellationErrorIsNotTreatedAsAnUnappliedDeletion() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0, cancellation: true)
            try await f.waitForAttempt(attempt)
            let cancelled = await f.deletions.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(try XCTUnwrap(f.model().managementFailure).deletionOutcomeIsUncertain)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testLateFailureRetainsItsSafetyRecordAcrossANewAppearance() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("old")])
            let old = try f.snapshot()
            let attempt = try f.confirmDeletion(old)
            _ = try await f.waitForDeletion(0)
            f.model().onDisappear()
            try await f.load(query: "new", objects: [f.details("current")])
            try await f.deletions.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(try XCTUnwrap(f.model().managementFailure).snapshot.type, old.type)
            XCTAssertEqual(try f.snapshot().type.id, "type-current")
            f.model().onDisappear()
            try await f.load(query: "old again", objects: [f.details("old")])
            let returned = try f.snapshot()
            XCTAssertFalse(f.model().canSelectType(returned.type, section: returned.section,
                                                   requestID: returned.requestID))
            XCTAssertTrue(try XCTUnwrap(f.model().managementFailure).deletionOutcomeIsUncertain)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testSuccessfulDeleteWithFailedRefreshReportsReadFailureWithoutInventingRows() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let attempt = try f.confirmDeletion(try f.snapshot())
            _ = try await f.waitForDeletion(0)
            let first = await f.reads.requestCount
            try await f.deletions.complete(0)
            _ = try await f.waitForRead(first)
            try await f.reads.fail(first)
            try await f.waitForAttempt(attempt)
            guard case .failed(let query, _) = f.model().state else { return XCTFail("Expected genuine read failure") }
            XCTAssertEqual(query, "")
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertNil(f.model().managementFailure)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testPinFailureIsVisibleAndRetrySearchDoesNotReplayTheMutation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            f.preferences.setFailure(true)
            f.model().performTypeManagement(.pin, snapshot: row)
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertEqual(f.model().managementFailure?.action, .pin)
            XCTAssertEqual(f.model().managementFailure?.message,
                           ObjectTypeManagementFixtureError.serviceFailure.localizedDescription)
            XCTAssertFalse(f.model().isManagingType)
            XCTAssertEqual(try f.snapshot().type, row.type)
            let first = await f.reads.requestCount
            let refresh = f.capture { f.model().retrySearch() }
            try await f.finishSearch(refresh, startingAt: first, objects: [f.details("target")])
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertNotNil(f.model().managementFailure)
            f.preferences.setFailure(false)
            let current = try f.snapshot()
            let secondRead = await f.reads.requestCount
            let retry = f.capture { f.model().performTypeManagement(.pin, snapshot: current) }
            try await f.finishSearch(retry, startingAt: secondRead, pinned: [f.details("target")], objects: [])
            XCTAssertEqual(f.preferences.calls.count, 2)
            XCTAssertNil(f.model().managementFailure)
            XCTAssertEqual(try f.snapshot(.pins).type.id, "type-target")
        }
    }

    func testUnpinFailureDoesNotOptimisticallyRemoveTheOriginalPinnedRow() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(pinned: [f.details("pinned")])
            let row = try f.snapshot(.pins)
            f.preferences.setFailure(true)
            f.model().performTypeManagement(.unpin, snapshot: row)
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertEqual(f.preferences.calls.first?.kind, "unpin")
            XCTAssertEqual(try f.snapshot(.pins).type, row.type)
            XCTAssertEqual(f.model().managementFailure?.action, .unpin)
            XCTAssertFalse(f.model().isManagingType)
        }
    }

    func testReadOnlyParticipantCanUseLocalPinAndDefaultPreferences() async throws {
        try await withObjectTypeManagementFixture(editable: false) { f in
            try await f.load()
            var row = try f.snapshot()
            XCTAssertFalse(f.model().canManageType(.delete, snapshot: row))
            XCTAssertTrue(f.model().canManageType(.pin, snapshot: row))
            XCTAssertTrue(f.model().canManageType(.setDefault, snapshot: row))
            var first = await f.reads.requestCount
            var attempt = f.capture { f.model().performTypeManagement(.pin, snapshot: row) }
            try await f.finishSearch(attempt, startingAt: first, pinned: [f.details("target")], objects: [])
            row = try f.snapshot(.pins)
            first = await f.reads.requestCount
            attempt = f.capture { f.model().performTypeManagement(.setDefault, snapshot: row) }
            XCTAssertEqual(f.provider.writes.count, 1)
            XCTAssertEqual(f.provider.writes.first?.type, row.type)
            XCTAssertEqual(f.provider.writes.first?.spaceID, f.spaceID)
            XCTAssertEqual(f.provider.writes.first?.isNavigation, true)
            guard case .loading = f.model().state else { return XCTFail("Expected original read after preference return") }
            try await f.finishSearch(attempt, startingAt: first, pinned: [f.details("target")], objects: [])
            XCTAssertTrue(try f.snapshot(.pins).isDefault)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testSynchronousPinReentryCannotStartAnotherManagementOperation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            f.preferences.setHook { [weak f] in
                MainActor.assumeIsolated {
                    guard let f else { return }
                    XCTAssertTrue(f.model().isManagingType)
                    f.model().performTypeManagement(.pin, snapshot: row)
                    f.model().performTypeManagement(.delete, snapshot: row)
                    f.model().performTypeManagement(.setDefault, snapshot: row)
                    f.model().didSelectType(row.type, section: row.section, requestID: row.requestID)
                }
            }
            let first = await f.reads.requestCount
            let attempt = f.capture { f.model().performTypeManagement(.pin, snapshot: row) }
            try await f.finishSearch(attempt, startingAt: first, pinned: [f.details("target")], objects: [])
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testPendingOriginalInstallExcludesEveryManagementAction() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "library", library: [f.details("source", space: "original-library")])
            let installed = try f.snapshot()
            let library = try f.snapshot(.library)
            let attempt = f.capture {
                f.model().didSelectType(library.type, section: library.section, requestID: library.requestID)
            }
            _ = try await f.waitForInstall(0)
            f.model().performTypeManagement(.delete, snapshot: installed)
            f.model().performTypeManagement(.pin, snapshot: installed)
            f.model().performTypeManagement(.setDefault, snapshot: installed)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(deletes, 0)
            try await f.workspace.complete(0, with: f.details("installed"))
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.completions.count, 1)
        }
    }

    func testLocalPreferenceOnAnotherTypeCannotEraseAnUncertainDeletion() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("target"), f.details("other")])
            let target = try f.snapshot(id: "type-target")
            let deletion = try f.confirmDeletion(target)
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0)
            try await f.waitForAttempt(deletion)
            let other = try f.snapshot(id: "type-other")
            let first = await f.reads.requestCount
            let pin = f.capture { f.model().performTypeManagement(.pin, snapshot: other) }
            try await f.finishSearch(pin, startingAt: first, pinned: [f.details("other")],
                                     objects: [f.details("target")])
            XCTAssertEqual(f.preferences.calls.count, 1)
            let failure = try XCTUnwrap(f.model().managementFailure)
            XCTAssertTrue(failure.deletionOutcomeIsUncertain)
            XCTAssertEqual(failure.snapshot.type, target.type)
            XCTAssertFalse(f.model().canSelectType(try f.snapshot().type, section: .objects,
                                                   requestID: try f.snapshot().requestID))
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 1)
        }
    }
    func testLaterPreferenceFailureIsVisibleWithoutReplacingUncertainDeletion() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("target"), f.details("other")])
            let target = try f.snapshot(id: "type-target")
            let deletion = try f.confirmDeletion(target)
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0)
            try await f.waitForAttempt(deletion)
            let other = try f.snapshot(id: "type-other")
            f.preferences.setFailure(true)
            f.model().performTypeManagement(.pin, snapshot: other)
            let unresolved = try XCTUnwrap(f.model().managementFailure)
            let local = try XCTUnwrap(f.model().additionalManagementFailure)
            XCTAssertTrue(unresolved.deletionOutcomeIsUncertain)
            XCTAssertEqual(unresolved.snapshot.type, target.type)
            XCTAssertEqual(local.snapshot.type, other.type)
            XCTAssertEqual(local.action, .pin)
            XCTAssertEqual(local.message, ObjectTypeManagementFixtureError.serviceFailure.localizedDescription)
            XCTAssertFalse(local.deletionOutcomeIsUncertain)
            XCTAssertFalse(f.model().canSelectType(target.type, section: target.section,
                                                   requestID: target.requestID))
            XCTAssertFalse(f.model().canManageType(.delete, snapshot: other))
            XCTAssertEqual(f.preferences.calls.count, 1)
            f.preferences.setFailure(false)
            let first = await f.reads.requestCount
            let retry = f.capture { f.model().performTypeManagement(.pin, snapshot: other) }
            try await f.finishSearch(retry, startingAt: first, pinned: [f.details("other")],
                                     objects: [f.details("target")])
            XCTAssertNil(f.model().additionalManagementFailure)
            XCTAssertTrue(try XCTUnwrap(f.model().managementFailure).deletionOutcomeIsUncertain)
            let current = try f.snapshot()
            XCTAssertFalse(f.model().canSelectType(current.type, section: current.section,
                                                   requestID: current.requestID))
            XCTAssertEqual(f.preferences.calls.count, 2)
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(deletes, 1)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }
}

enum ObjectTypeManagementFixtureError: LocalizedError {
    case serviceFailure
    case timeout(String)
    case unknownRequest(Int)
    case missingRow
    case unexpectedMethod
    var errorDescription: String? {
        switch self {
        case .serviceFailure: "Original management provider failure"
        case .timeout(let context): "Timed out: \(context)"
        case .unknownRequest(let value): "Unknown request: \(value)"
        case .missingRow: "Missing original result row"
        case .unexpectedMethod: "Unexpected original service method"
        }
    }
}

private enum ObjectTypeManagementTaskScope {
    @TaskLocal static var lifetime: ObjectTypeManagementTaskLifetime?
}
private final class ObjectTypeManagementTaskLifetime: Sendable {
    private let completion: ObjectTypeManagementTaskCompletion
    init(_ completion: ObjectTypeManagementTaskCompletion) { self.completion = completion }
    deinit { completion.finish() }
}
private final class ObjectTypeManagementTaskCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool {
        lock.lock()
        defer { lock.unlock() }
        return finished
    }
    func finish() {
        lock.lock()
        defer { lock.unlock() }
        finished = true
    }
}

@MainActor
func withObjectTypeManagementFixture(
    settings: ObjectTypeSearchViewSettings = .newObjectCreation,
    editable: Bool = true,
    _ body: @MainActor (ObjectTypeManagementFixture) async throws -> Void
) async throws {
    let fixture = ObjectTypeManagementFixture(settings: settings, editable: editable)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Original management fixture cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class ObjectTypeManagementFixture {
    typealias Snapshot = ObjectTypeSearchViewModel.ManagementSnapshot
    let spaceID = "original-management-\u{05D0}\u{05B8}-" + UUID().uuidString
    let reads = ObjectTypeSelectorControlledTypes()
    let deletions = ObjectTypeManagementControlledDeletions()
    let preferences = ObjectTypeManagementControlledPreferences()
    let workspace = ObjectTypeSelectorControlledWorkspace()
    let pasteboard = ObjectTypeSelectorControlledPasteboard()
    let participants: ObjectTypeSelectorControlledParticipants
    let spaces: ObjectTypeSelectorControlledSpaces
    let provider: ObjectTypeManagementControlledProvider
    let settings: ObjectTypeSearchViewSettings
    var completions: [TypeSelectionResult] = []
    private var owner: ObjectTypeSearchViewModel?
    private var attempts: [ObjectTypeManagementTaskCompletion] = []
    private var closed = false

    init(settings: ObjectTypeSearchViewSettings, editable: Bool) {
        self.settings = settings
        participants = ObjectTypeSelectorControlledParticipants(spaceID: spaceID, editable: editable)
        spaces = ObjectTypeSelectorControlledSpaces(spaceID: spaceID)
        provider = ObjectTypeManagementControlledProvider(defaultType: ObjectType(details: ObjectDetails(
            id: "original-default", values: [
                BundledPropertyKey.name.rawValue: "Default".protobufValue,
                BundledPropertyKey.spaceId.rawValue: spaceID.protobufValue,
                BundledPropertyKey.recommendedLayout.rawValue: DetailsLayout.basic.rawValue.protobufValue
            ]
        )))
        let service = ObjectTypeManagementControlledTypes(reads: reads, deletions: deletions,
                                                         preferences: preferences)
        let workspace = workspace, pasteboard = pasteboard, participants = participants
        let spaces = spaces, provider = provider
        Container.shared.manager.push()
        Container.shared.typesService.register { service }
        Container.shared.workspaceService.register { workspace }
        Container.shared.objectTypeProvider.register { provider }
        Container.shared.participantsStorage.register { participants }
        Container.shared.spaceViewsStorage.register { spaces }
        Container.shared.pasteboardHelper.register { pasteboard }
        owner = ObjectTypeSearchViewModel(spaceId: spaceID, settings: settings) { [weak self] in
            self?.completions.append($0)
        }
    }

    func model() -> ObjectTypeSearchViewModel {
        precondition(!closed)
        return owner!
    }
    func release() { owner = nil }

    func details(_ suffix: String, id: String? = nil, space: String? = nil,
                 layout: DetailsLayout = .basic, restrictions: [ObjectRestriction] = [],
                 uniqueKey: String = "") -> ObjectDetails {
        ObjectDetails(id: id ?? "type-" + suffix, values: [
            BundledPropertyKey.name.rawValue: ("סוּג e\u{0301} " + suffix).protobufValue,
            BundledPropertyKey.pluralName.rawValue: ("סוגים " + suffix).protobufValue,
            BundledPropertyKey.description.rawValue: ("original <&> " + suffix).protobufValue,
            BundledPropertyKey.spaceId.rawValue: (space ?? spaceID).protobufValue,
            BundledPropertyKey.recommendedLayout.rawValue: layout.rawValue.protobufValue,
            BundledPropertyKey.restrictions.rawValue: restrictions.map(\.rawValue).protobufValue,
            BundledPropertyKey.uniqueKey.rawValue: uniqueKey.protobufValue
        ])
    }

    @discardableResult
    func capture(_ action: () -> Void) -> Int {
        let id = attempts.count
        let completion = ObjectTypeManagementTaskCompletion()
        attempts.append(completion)
        ObjectTypeManagementTaskScope.$lifetime.withValue(ObjectTypeManagementTaskLifetime(completion),
                                                         operation: action)
        return id
    }

    func load(query: String = "", pinned: [ObjectDetails] = [], objects: [ObjectDetails]? = nil,
              lists: [ObjectDetails] = [], library: [ObjectDetails] = []) async throws {
        let first = await reads.requestCount
        model().searchText = query
        let attempt = capture { model().onAppear() }
        try await finishSearch(attempt, startingAt: first, query: query, pinned: pinned,
                               objects: objects ?? [details("target")], lists: lists, library: library)
    }

    func replaceQuery(_ query: String, pinned: [ObjectDetails] = [], objects: [ObjectDetails],
                      lists: [ObjectDetails] = [], library: [ObjectDetails] = []) async throws {
        let first = await reads.requestCount
        model().searchText = query
        let attempt = capture { model().search(text: query) }
        try await finishSearch(attempt, startingAt: first, query: query, pinned: pinned,
                               objects: objects, lists: lists, library: library)
    }

    func snapshot(_ section: ObjectTypeSearchViewModel.SectionType = .objects,
                  id: String? = nil) throws -> Snapshot {
        guard case .searchResults(let sections) = model().state,
              let data = sections.first(where: { $0.section == section }),
              let row = data.types.first(where: { id == nil || $0.type.id == id }) else {
            throw ObjectTypeManagementFixtureError.missingRow
        }
        return Snapshot(type: row.type, section: data.section, requestID: data.requestID,
                        isDefault: row.isDefault)
    }

    func confirmDeletion(_ snapshot: Snapshot) throws -> Int {
        model().performTypeManagement(.delete, snapshot: snapshot)
        let prompt = try XCTUnwrap(model().deleteConfirmation)
        return capture { model().confirmTypeDeletion(prompt) }
    }

    func finishSearch(_ attempt: Int, startingAt first: Int, query: String = "",
                      pinned: [ObjectDetails] = [], objects: [ObjectDetails],
                      lists: [ObjectDetails] = [], library: [ObjectDetails] = []) async throws {
        var phases: [(ObjectTypeSelectorControlledTypes.Phase, [ObjectDetails])] = []
        if settings.showPins { phases.append((.pins, pinned)) }
        if settings.showLists { phases.append((.lists, lists)) }
        phases.append((.objects, objects))
        if !query.isEmpty { phases.append((.library, library)) }
        for (offset, phase) in phases.enumerated() {
            let request = try await waitForRead(first + offset)
            XCTAssertEqual(request.phase, phase.0)
            XCTAssertEqual(Array(request.text.utf8), Array(query.utf8))
            XCTAssertEqual(Array(request.spaceID.utf8), Array(spaceID.utf8))
            try await reads.complete(first + offset, with: phase.1)
        }
        try await waitForAttempt(attempt)
    }

    func waitForRead(_ index: Int) async throws -> ObjectTypeSelectorControlledTypes.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let value = await reads.request(index) { return value }
            guard clock.now < deadline else { throw ObjectTypeManagementFixtureError.timeout("read \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForDeletion(_ index: Int) async throws -> ObjectTypeManagementControlledDeletions.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let value = await deletions.request(index) { return value }
            guard clock.now < deadline else { throw ObjectTypeManagementFixtureError.timeout("delete \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForInstall(_ index: Int) async throws -> ObjectTypeSelectorControlledWorkspace.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let value = await workspace.request(index) { return value }
            guard clock.now < deadline else { throw ObjectTypeManagementFixtureError.timeout("install \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !attempts[index].isFinished {
            guard clock.now < deadline else { throw ObjectTypeManagementFixtureError.timeout("attempt \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func close() async throws {
        guard !closed else { return }
        owner?.onDisappear()
        owner = nil
        closed = true
        defer { Container.shared.manager.pop() }
        preferences.setHook(nil)
        participants.finish()
        await reads.retire()
        await deletions.retire()
        await workspace.retire()
        for index in attempts.indices { try await waitForAttempt(index) }
    }
}

actor ObjectTypeManagementControlledDeletions {
    struct Request: Sendable { let typeID: String; let spaceID: String }
    private var requests: [Request] = []
    private var pending: [Int: CheckedContinuation<Void, Error>] = [:]
    private var returnedCancelled: [Int: Bool] = [:]
    private var retired = false
    var requestCount: Int { requests.count }
    var activeCount: Int { pending.count }
    func request(_ index: Int) -> Request? { requests.indices.contains(index) ? requests[index] : nil }
    func wasCancelledOnReturn(_ index: Int) -> Bool? { returnedCancelled[index] }

    func delete(typeID: String, spaceID: String) async throws {
        guard !retired else { throw CancellationError() }
        let index = requests.count
        requests.append(Request(typeID: typeID, spaceID: spaceID))
        defer { returnedCancelled[index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { pending[index] = $0 }
    }
    func complete(_ index: Int) throws {
        guard let value = pending.removeValue(forKey: index) else {
            throw ObjectTypeManagementFixtureError.unknownRequest(index)
        }
        value.resume(returning: ())
    }
    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let value = pending.removeValue(forKey: index) else {
            throw ObjectTypeManagementFixtureError.unknownRequest(index)
        }
        if cancellation { value.resume(throwing: CancellationError()) }
        else { value.resume(throwing: ObjectTypeManagementFixtureError.serviceFailure) }
    }
    func retire() {
        retired = true
        let values = Array(pending.values)
        pending.removeAll()
        for value in values { value.resume(throwing: CancellationError()) }
    }
}

final class ObjectTypeManagementControlledPreferences: @unchecked Sendable {
    struct Call { let kind: String; let typeID: String; let spaceID: String }
    private let lock = NSLock()
    private var recorded: [Call] = []
    private var failure = false
    private var hook: (() -> Void)?
    var calls: [Call] {
        lock.lock()
        defer { lock.unlock() }
        return recorded
    }
    func setFailure(_ value: Bool) {
        lock.lock()
        defer { lock.unlock() }
        failure = value
    }
    func setHook(_ value: (() -> Void)?) {
        lock.lock()
        defer { lock.unlock() }
        hook = value
    }
    func apply(kind: String, typeID: String, spaceID: String) throws {
        lock.lock()
        recorded.append(Call(kind: kind, typeID: typeID, spaceID: spaceID))
        let failure = failure
        let hook = hook
        lock.unlock()
        hook?()
        if failure { throw ObjectTypeManagementFixtureError.serviceFailure }
    }
}

final class ObjectTypeManagementControlledTypes: TypesServiceProtocol, @unchecked Sendable {
    let reads: ObjectTypeSelectorControlledTypes
    let deletions: ObjectTypeManagementControlledDeletions
    let preferences: ObjectTypeManagementControlledPreferences
    init(reads: ObjectTypeSelectorControlledTypes, deletions: ObjectTypeManagementControlledDeletions,
         preferences: ObjectTypeManagementControlledPreferences) {
        self.reads = reads; self.deletions = deletions; self.preferences = preferences
    }
    func searchPinnedTypes(text: String, spaceId: String) async throws -> [ObjectType] {
        try await reads.searchPinnedTypes(text: text, spaceId: spaceId)
    }
    func searchListTypes(text: String, includePins: Bool, spaceId: String) async throws -> [ObjectType] {
        try await reads.searchListTypes(text: text, includePins: includePins, spaceId: spaceId)
    }
    func searchObjectTypes(text: String, includePins: Bool, includeLists: Bool, includeBookmarks: Bool,
                           includeFiles: Bool, includeChat: Bool, includeTemplates: Bool,
                           incudeNotForCreation: Bool, spaceId: String) async throws -> [ObjectDetails] {
        try await reads.searchObjectTypes(
            text: text, includePins: includePins, includeLists: includeLists,
            includeBookmarks: includeBookmarks, includeFiles: includeFiles, includeChat: includeChat,
            includeTemplates: includeTemplates, incudeNotForCreation: incudeNotForCreation, spaceId: spaceId
        )
    }
    func searchLibraryObjectTypes(text: String, includeInstalledTypes: Bool,
                                  spaceId: String) async throws -> [ObjectDetails] {
        try await reads.searchLibraryObjectTypes(text: text, includeInstalledTypes: includeInstalledTypes,
                                                 spaceId: spaceId)
    }
    func deleteType(typeId: String, spaceId: String) async throws {
        try await deletions.delete(typeID: typeId, spaceID: spaceId)
    }
    func addPinedType(_ type: ObjectType, spaceId: String) throws {
        try preferences.apply(kind: "pin", typeID: type.id, spaceID: spaceId)
    }
    func removePinedType(typeId: String, spaceId: String) throws {
        try preferences.apply(kind: "unpin", typeID: typeId, spaceID: spaceId)
    }
    func getPinnedTypes(spaceId: String) throws -> [ObjectType] {
        throw ObjectTypeManagementFixtureError.unexpectedMethod
    }
    func createType(name: String, pluralName: String, icon: CustomIcon?, color: CustomIconColor?,
                    spaceId: String) async throws -> ObjectType {
        throw ObjectTypeManagementFixtureError.unexpectedMethod
    }
}

final class ObjectTypeManagementControlledProvider: ObjectTypeProviderProtocol, @unchecked Sendable {
    struct Write {
        let type: ObjectType
        let spaceID: String
        let isNavigation: Bool
    }
    private let lock = NSLock()
    private var current: ObjectType
    private var recorded: [Write] = []
    init(defaultType: ObjectType) { current = defaultType }
    var writes: [Write] {
        lock.lock()
        defer { lock.unlock() }
        return recorded
    }
    var syncPublisher: AnyPublisher<Void, Never> { Empty().eraseToAnyPublisher() }
    private func currentValue() -> ObjectType {
        lock.lock()
        defer { lock.unlock() }
        return current
    }
    func defaultObjectType(spaceId: String) throws -> ObjectType { currentValue() }
    func setDefaultObjectType(type: ObjectType, spaceId: String, route: AnalyticsDefaultObjectTypeChangeRoute) {
        lock.lock()
        defer { lock.unlock() }
        let isNavigation: Bool
        if case .navigation = route { isNavigation = true } else { isNavigation = false }
        recorded.append(Write(type: type, spaceID: spaceId, isNavigation: isNavigation))
        current = type
    }
    func defaultObjectTypePublisher(spaceId: String) -> AnyPublisher<ObjectType, Never> {
        Just(currentValue()).eraseToAnyPublisher()
    }
    func objectType(id: String) throws -> ObjectType { throw ObjectTypeManagementFixtureError.unexpectedMethod }
    func objectType(recommendedLayout: DetailsLayout, spaceId: String) throws -> ObjectType {
        throw ObjectTypeManagementFixtureError.unexpectedMethod
    }
    func objectType(uniqueKey: ObjectTypeUniqueKey, spaceId: String) throws -> ObjectType {
        throw ObjectTypeManagementFixtureError.unexpectedMethod
    }
    func objectTypes(spaceId: String) -> [ObjectType] { [] }
    func deletedObjectType(id: String) -> ObjectType {
        XCTFail("Unexpected deleted-type producer use")
        return currentValue()
    }
    func startSubscription(spaceId: String) async { XCTFail("Unexpected provider subscription") }
    func stopSubscription() async { XCTFail("Unexpected provider subscription stop") }
    func prepareData(spaceId: String) async { XCTFail("Unexpected provider preparation") }
}
