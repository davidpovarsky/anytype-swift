import Foundation
import XCTest
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

/// Actual original VM callbacks with the same immutable snapshots used by the
/// View. Full mounted menus, confirmation layout, RTL/VoiceOver remain NOT_RUN.
@MainActor
final class ObjectTypeManagementPresentationTests: XCTestCase {
    func testRetainedMenuRejectsChangedTextBeforeTheNextSearchStarts() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let rendered = try f.snapshot()
            let retainedAction = { f.model().performTypeManagement(.pin, snapshot: rendered) }
            f.model().searchText = "changed before onChange"
            retainedAction()
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertFalse(f.model().isManagingType)
        }
    }

    func testRetainedMenuCannotBorrowANewRequestForTheSameType() async throws {
        try await withObjectTypeManagementFixture { f in
            let detail = f.details("target")
            try await f.load(objects: [detail])
            let rendered = try f.snapshot()
            let retainedAction = { f.model().performTypeManagement(.pin, snapshot: rendered) }
            try await f.replaceQuery("same object new read", objects: [detail])
            let current = try f.snapshot()
            XCTAssertEqual(current.type, rendered.type)
            XCTAssertNotEqual(current.requestID, rendered.requestID)
            retainedAction()
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.model().canManageType(.pin, snapshot: current))
        }
    }

    func testRetainedMenuCannotCrossARealParentAppearance() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let rendered = try f.snapshot()
            let retainedAction = { f.model().performTypeManagement(.delete, snapshot: rendered) }
            f.model().onDisappear()
            try await f.load()
            retainedAction()
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.model().canManageType(.delete, snapshot: try f.snapshot()))
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testAChangedFullTypeCannotUseTheRenderedRequestAndID() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let rendered = try f.snapshot()
            let changed = ObjectTypeSearchViewModel.ManagementSnapshot(
                type: ObjectType(details: f.details("different full type", id: rendered.type.id)),
                section: rendered.section, requestID: rendered.requestID, isDefault: rendered.isDefault
            )
            for action in actions {
                XCTAssertFalse(f.model().canManageType(action, snapshot: changed))
                f.model().performTypeManagement(action, snapshot: changed)
            }
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
        }
    }

    func testOriginalSearchResultFromAnotherSpaceCannotBecomeAManagementTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("foreign", space: "another-space")])
            let row = try f.snapshot()
            for action in actions {
                XCTAssertFalse(f.model().canManageType(action, snapshot: row))
                f.model().performTypeManagement(action, snapshot: row)
            }
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testLibraryResultKeepsInstallationRouteAndCannotUseManagementActions() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "source", library: [f.details("library", space: "original-library")])
            let row = try f.snapshot(.library)
            for action in actions {
                XCTAssertFalse(f.model().canManageType(action, snapshot: row))
                f.model().performTypeManagement(action, snapshot: row)
            }
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.model().canSelectType(row.type, section: row.section, requestID: row.requestID))
        }
    }

    func testMenuCannotRelabelItsSectionToBorrowAnOriginalPinAction() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            let forged = ObjectTypeSearchViewModel.ManagementSnapshot(
                type: row.type, section: .pins, requestID: row.requestID, isDefault: row.isDefault
            )
            f.model().performTypeManagement(.unpin, snapshot: forged)
            f.model().performTypeManagement(.delete, snapshot: forged)
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
        }
    }

    func testChangedDefaultMarkCannotBorrowTheOriginalCompletedSnapshot() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            XCTAssertFalse(row.isDefault)
            let forged = ObjectTypeSearchViewModel.ManagementSnapshot(
                type: row.type, section: row.section, requestID: row.requestID, isDefault: true
            )
            f.model().performTypeManagement(.pin, snapshot: forged)
            f.model().performTypeManagement(.delete, snapshot: forged)
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertNil(f.model().deleteConfirmation)
        }
    }

    func testRetainedCancelButtonCannotDismissANewerConfirmation() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("second")])
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot(id: "type-first"))
            let first = try XCTUnwrap(f.model().deleteConfirmation)
            let retainedCancel = { f.model().cancelTypeDeletion(id: first.id) }
            retainedCancel()
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot(id: "type-second"))
            let second = try XCTUnwrap(f.model().deleteConfirmation)
            XCTAssertNotEqual(first.id, second.id)
            retainedCancel()
            XCTAssertEqual(f.model().deleteConfirmation?.id, second.id)
            XCTAssertEqual(f.model().deleteConfirmation?.snapshot.type.id, "type-second")
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testRetainedConfirmButtonCannotApproveADifferentNewPrompt() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("second")])
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot(id: "type-first"))
            let first = try XCTUnwrap(f.model().deleteConfirmation)
            let retainedConfirm = { f.model().confirmTypeDeletion(first) }
            f.model().cancelTypeDeletion(id: first.id)
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot(id: "type-second"))
            let second = try XCTUnwrap(f.model().deleteConfirmation)
            let staleAttempt = f.capture(retainedConfirm)
            try await f.waitForAttempt(staleAttempt)
            XCTAssertEqual(f.model().deleteConfirmation?.id, second.id)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            let actual = f.capture { f.model().confirmTypeDeletion(second) }
            let request = try await f.waitForDeletion(0)
            XCTAssertEqual(request.typeID, "type-second")
            let next = await f.reads.requestCount
            try await f.deletions.complete(0)
            try await f.finishSearch(actual, startingAt: next, objects: [f.details("first")])
        }
    }

    func testSearchRetiresTheExactConfirmationBeforeAStaleConfirmCallback() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot())
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            let retained = { f.model().confirmTypeDeletion(prompt) }
            try await f.replaceQuery("replacement", objects: [f.details("target")])
            XCTAssertNil(f.model().deleteConfirmation)
            let attempt = f.capture(retained)
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model().isManagingType)
        }
    }

    func testDisappearanceRetiresTheConfirmationAndItsRetainedButton() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            f.model().performTypeManagement(.delete, snapshot: try f.snapshot())
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            f.model().onDisappear()
            XCTAssertNil(f.model().deleteConfirmation)
            try await f.load()
            let attempt = f.capture { f.model().confirmTypeDeletion(prompt) }
            try await f.waitForAttempt(attempt)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testNativeDeleteRestrictionIsPreservedByTheConsumer() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("restricted", restrictions: [.delete])])
            let row = try f.snapshot()
            XCTAssertFalse(row.type.isDeletable)
            XCTAssertFalse(f.model().canManageType(.delete, snapshot: row))
            f.model().performTypeManagement(.delete, snapshot: row)
            XCTAssertNil(f.model().deleteConfirmation)
            let count = await f.deletions.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalDefaultEligibilityRemainsUnchangedForListsChatAndRestrictedTypes() async throws {
        try await withObjectTypeManagementFixture { f in
            let details = [
                f.details("list", layout: .set),
                f.details("chat", uniqueKey: ObjectTypeUniqueKey.chatDerived.value),
                f.details("no creation", restrictions: [.createObjectOfThisType])
            ]
            try await f.load(objects: details)
            for detail in details {
                let row = try f.snapshot(id: detail.id)
                XCTAssertFalse(f.model().canManageType(.setDefault, snapshot: row))
                f.model().performTypeManagement(.setDefault, snapshot: row)
            }
            XCTAssertTrue(f.provider.writes.isEmpty)
            XCTAssertFalse(f.model().isManagingType)
        }
    }

    func testOriginalProfilesWithoutPinsDoNotAcquirePinOrUnpinCommands() async throws {
        for settings in [ObjectTypeSearchViewSettings.library, .queryInSet, .editorChangeType] {
            try await withObjectTypeManagementFixture(settings: settings) { f in
                try await f.load()
                let row = try f.snapshot()
                XCTAssertFalse(f.model().canManageType(.pin, snapshot: row))
                XCTAssertFalse(f.model().canManageType(.unpin, snapshot: row))
                f.model().performTypeManagement(.pin, snapshot: row)
                f.model().performTypeManagement(.unpin, snapshot: row)
                XCTAssertTrue(f.preferences.calls.isEmpty)
            }
        }
    }

    func testReadOnlyInstalledSelectionRemainsSynchronousAfterRejectedDelete() async throws {
        try await withObjectTypeManagementFixture(settings: .queryInSet, editable: false) { f in
            try await f.load()
            let row = try f.snapshot()
            f.model().performTypeManagement(.delete, snapshot: row)
            XCTAssertNil(f.model().deleteConfirmation)
            XCTAssertTrue(f.model().canSelectType(row.type, section: row.section, requestID: row.requestID))
            f.model().didSelectType(row.type, section: row.section, requestID: row.requestID)
            XCTAssertEqual(f.completions.count, 1)
            guard case .objectType(let selected) = try XCTUnwrap(f.completions.first) else {
                return XCTFail("Expected original installed type route")
            }
            XCTAssertEqual(selected, row.type)
            let deletes = await f.deletions.requestCount
            let installs = await f.workspace.requestCount
            XCTAssertEqual(deletes, 0)
            XCTAssertEqual(installs, 0)
        }
    }

    func testFailureRetainsFullHebrewMixedTypeIdentityWithoutTranslatingUserData() async throws {
        try await withObjectTypeManagementFixture { f in
            let original = f.details("שָׁלוֹם / e\u{0301} 👩🏽‍💻", id: "id-e\u{0301}")
            try await f.load(objects: [original])
            let row = try f.snapshot()
            let attempt = try f.confirmDeletion(row)
            _ = try await f.waitForDeletion(0)
            try await f.deletions.fail(0)
            try await f.waitForAttempt(attempt)
            let failure = try XCTUnwrap(f.model().managementFailure)
            XCTAssertEqual(Array(failure.snapshot.type.id.utf8), Array(original.id.utf8))
            XCTAssertEqual(Array(failure.snapshot.type.spaceId.utf8), Array(f.spaceID.utf8))
            XCTAssertEqual(Array(failure.snapshot.type.name.utf8), Array(row.type.name.utf8))
            XCTAssertEqual(Array(failure.snapshot.type.pluralName.utf8), Array(row.type.pluralName.utf8))
            XCTAssertEqual(failure.snapshot.requestID, row.requestID)
            XCTAssertTrue(failure.deletionOutcomeIsUncertain)
        }
    }

    func testOriginalCompatibilityAdaptersKeepTheCurrentTypeAndConfirmationRoute() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let row = try f.snapshot()
            f.model().deleteType(row.type)
            let prompt = try XCTUnwrap(f.model().deleteConfirmation)
            XCTAssertEqual(prompt.snapshot.type, row.type)
            f.model().cancelTypeDeletion(id: prompt.id)
            let first = await f.reads.requestCount
            let pin = f.capture { f.model().addPinedType(row.type) }
            try await f.finishSearch(pin, startingAt: first, pinned: [f.details("target")], objects: [])
            XCTAssertEqual(f.preferences.calls.count, 1)
            XCTAssertEqual(f.preferences.calls.first?.typeID, row.type.id)
            let pinned = try f.snapshot(.pins)
            let next = await f.reads.requestCount
            let unpin = f.capture { f.model().removePinedType(pinned.type) }
            try await f.finishSearch(unpin, startingAt: next, objects: [f.details("target")])
            XCTAssertEqual(f.preferences.calls.count, 2)
            XCTAssertEqual(f.preferences.calls.last?.kind, "unpin")
            let current = try f.snapshot()
            let finalRead = await f.reads.requestCount
            let setDefault = f.capture { f.model().setDefaultType(current.type) }
            try await f.finishSearch(setDefault, startingAt: finalRead, objects: [f.details("target")])
            XCTAssertTrue(try f.snapshot().isDefault)
            XCTAssertEqual(f.provider.writes.count, 1)
            XCTAssertTrue(f.completions.isEmpty)
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(deletes, 0)
        }
    }

    private var actions: [ObjectTypeSearchViewModel.ManagementAction] {
        [.pin, .unpin, .setDefault, .delete]
    }
}
