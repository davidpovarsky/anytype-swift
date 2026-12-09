import Foundation
import XCTest
import SwiftUI
@testable import Anytype

@MainActor
final class PropertyCalendarPresentationLifetimeTests: XCTestCase {
    func testOriginalDateScreenReceivesSelectedDateAndExactSpace() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(spaceID: "space-עברית")) { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertEqual(data.data.date, calendarNextDate)
            XCTAssertEqual(Array(data.data.spaceId.utf8), Array("space-עברית".utf8))
            XCTAssertEqual(f.coordinator.datePresentationID, data.id)
            f.coordinator.dateDidDismiss(id: data.id)
        }
    }

    func testMissingIncomingDateCanOpenItsOriginalBrowsingDayWithoutWriting() async throws {
        try await withCalendarFixture(date: nil) { f in
            let cursor = f.model.date
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertEqual(data.data.date, cursor)
            XCTAssertNil(f.model.incomingDate)
            XCTAssertNil(f.model.lastCompletedValue)
            let calls = await f.service.count
            XCTAssertEqual(calls, 0)
            f.coordinator.dateDidDismiss(id: data.id)
        }
    }

    func testRepeatedOpenKeepsOnlyOneActualOriginalChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let original = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            f.coordinator.onOpenDateSelected(date: calendarLaterDate)
            XCTAssertEqual(f.coordinator.dateObjectData?.id, original.id)
            XCTAssertEqual(f.coordinator.dateObjectData?.data.date, calendarInitialDate)
            f.coordinator.dateDidDismiss(id: original.id)
        }
    }

    func testBindingNilKeepsTheCoverUntilActualMatchingDismissal() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            f.coordinator.dateBinding(expectedID: data.id).wrappedValue = nil
            XCTAssertNil(f.coordinator.dateObjectData)
            XCTAssertEqual(f.coordinator.datePresentationID, data.id)
            XCTAssertNotNil(f.coordinator.presentation.child)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            f.coordinator.dateDidDismiss(id: data.id)
            XCTAssertNil(f.coordinator.datePresentationID)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testRequestedCloseAloneCannotReleaseTheOriginalDateCover() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            f.coordinator.requestDateDismissal(id: data.id)
            XCTAssertTrue(f.coordinator.presentation.child?.closing == true)
            XCTAssertFalse(f.model.canMutate)
            f.coordinator.dateDidDismiss(id: data.id)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testChildContentDisappearanceIsNotSheetDismissal() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertTrue(f.coordinator.presentation.childDidAppear(id: data.id))
            f.coordinator.presentation.childDidDisappear(id: data.id)
            XCTAssertFalse(f.coordinator.presentation.child?.visible == true)
            XCTAssertEqual(f.coordinator.datePresentationID, data.id)
            XCTAssertFalse(f.model.clear())
            f.coordinator.dateDidDismiss(id: data.id)
        }
    }

    func testParentReturnBeforeChildDismissalCannotAdmitAWrite() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            f.model.onDisappear()
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.coordinator.presentation.parentVisible)
            XCTAssertFalse(f.model.clear())
            f.coordinator.dateBinding(expectedID: data.id).wrappedValue = nil
            XCTAssertFalse(f.model.canMutate)
            f.coordinator.dateDidDismiss(id: data.id)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testActualDismissBeforeParentReturnRequiresTheRealParentAppearance() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            f.model.onDisappear()
            f.coordinator.dateDidDismiss(id: data.id)
            XCTAssertFalse(f.coordinator.presentation.parentVisible)
            XCTAssertFalse(f.coordinator.presentation.retired)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.canMutate)
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
        }
    }

    func testAlreadyMountedParentNeedsNoInventedSecondAppearanceAfterDismissal() async throws {
        try await withCalendarFixture { f in
            let parentID = f.coordinator.presentation.parentID
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertTrue(f.coordinator.presentation.parentVisible)
            XCTAssertTrue(f.coordinator.presentation.childDidAppear(id: data.id))
            f.coordinator.dateDidDismiss(id: data.id)
            XCTAssertEqual(f.coordinator.presentation.parentID, parentID)
            XCTAssertTrue(f.coordinator.presentation.parentVisible)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testWrongDismissalIDCannotClearTheCurrentChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let data = try XCTUnwrap(f.coordinator.dateObjectData)
            f.coordinator.dateDidDismiss(id: UUID())
            f.coordinator.dateDidDismiss(id: nil)
            XCTAssertEqual(f.coordinator.dateObjectData?.id, data.id)
            XCTAssertEqual(f.coordinator.datePresentationID, data.id)
            XCTAssertFalse(f.model.canMutate)
            f.coordinator.dateDidDismiss(id: data.id)
        }
    }

    func testOldDismissalCallbackCannotRetireReplacementChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let first = try XCTUnwrap(f.coordinator.dateObjectData)
            f.coordinator.dateDidDismiss(id: first.id)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let second = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertNotEqual(first.id, second.id)
            f.coordinator.dateDidDismiss(id: first.id)
            XCTAssertEqual(f.coordinator.dateObjectData?.id, second.id)
            XCTAssertFalse(f.model.canMutate)
            f.coordinator.dateDidDismiss(id: second.id)
        }
    }

    func testOldBindingSetterCannotRequestDismissalOfAReplacementChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let first = try XCTUnwrap(f.coordinator.dateObjectData)
            let oldBinding = f.coordinator.dateBinding(expectedID: first.id)
            f.coordinator.dateDidDismiss(id: first.id)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let second = try XCTUnwrap(f.coordinator.dateObjectData)
            oldBinding.wrappedValue = nil
            XCTAssertEqual(f.coordinator.dateObjectData?.id, second.id)
            XCTAssertFalse(f.coordinator.presentation.child?.closing == true)
            f.coordinator.dateDidDismiss(id: second.id)
        }
    }

    func testOldBindingGetterCannotExposeTheReplacementChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let first = try XCTUnwrap(f.coordinator.dateObjectData)
            let oldBinding = f.coordinator.dateBinding(expectedID: first.id)
            f.coordinator.dateDidDismiss(id: first.id)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let second = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertNil(oldBinding.wrappedValue)
            XCTAssertEqual(f.coordinator.dateBinding(expectedID: second.id).wrappedValue?.id, second.id)
            f.coordinator.dateDidDismiss(id: second.id)
        }
    }

    func testBindingCannotInjectAnUnreservedOriginalDateObject() async throws {
        try await withCalendarFixture { f in
            let binding = f.coordinator.dateBinding(expectedID: nil)
            let forged = PropertyCalendarCoordinatorViewModel.DateObjectData(
                data: EditorDateObject(date: calendarLaterDate, spaceId: "other")
            )
            binding.wrappedValue = forged
            XCTAssertNil(f.coordinator.dateObjectData)
            XCTAssertNil(f.coordinator.datePresentationID)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testForeignAppearanceAndDisappearanceCannotChangeTheHeldChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertTrue(f.coordinator.presentation.childDidAppear(id: child.id))
            XCTAssertFalse(f.coordinator.presentation.childDidAppear(id: UUID()))
            f.coordinator.presentation.childDidDisappear(id: UUID())
            XCTAssertTrue(f.coordinator.presentation.child?.visible == true)
            f.coordinator.dateDidDismiss(id: child.id)
        }
    }

    func testChangedContextClosesOnlyTheHeldBindingAndNeverReopensItsParent() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            let changed = PropertyCalendarPresentation.Context(calendarConfiguration(spaceID: "space-B"))
            f.coordinator.inputContextChanged(changed)
            XCTAssertNil(f.coordinator.dateObjectData)
            XCTAssertEqual(f.coordinator.datePresentationID, child.id)
            XCTAssertTrue(f.coordinator.presentation.retired)
            f.coordinator.dateDidDismiss(id: child.id)
            f.model.onAppear(context: f.model.context)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(f.model.canOpenDate)
            XCTAssertFalse(f.coordinator.presentation.parentVisible)
        }
    }

    func testReadonlyParentReturnsToBrowsingWithoutAnEditGate() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(editable: false)) { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            f.model.onDisappear()
            f.coordinator.dateDidDismiss(id: child.id)
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.canOpenDate)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(f.model.clear())
        }
    }

    func testPendingOriginalWriteBlocksBothViewAndDirectCoordinatorOpen() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            f.coordinator.onOpenDateSelected(date: calendarLaterDate)
            XCTAssertNil(f.coordinator.dateObjectData)
            XCTAssertNil(f.coordinator.datePresentationID)
            XCTAssertTrue(f.model.isPending)
            try await f.succeed(0)
        }
    }

    func testUnconfirmedOutcomeSurvivesOriginalChildDismissAndParentReturn() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.fail(0)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertTrue(f.coordinator.presentation.childDidAppear(id: child.id))
            f.model.onDisappear()
            f.coordinator.presentation.childDidDisappear(id: child.id)
            f.coordinator.dateBinding(expectedID: child.id).wrappedValue = nil
            f.coordinator.dateDidDismiss(id: child.id)
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertNotNil(f.model.error)
            XCTAssertEqual(f.model.date, calendarNextDate)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate))
            XCTAssertTrue(f.model.canOpenDate)
        }
    }

    func testUncoveredParentRetirementCannotBeResetByReappearance() async throws {
        try await withCalendarFixture { f in
            f.model.onDisappear()
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.coordinator.presentation.retired)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
        }
    }

    func testAConsumerCannotBorrowPresentationFromAnotherOriginalObject() async throws {
        let service = CalendarPropertiesProbe()
        let storage = CalendarMetadataProbe()
        let coordinator = PropertyCalendarCoordinatorViewModel(
            date: calendarInitialDate, configuration: calendarConfiguration(objectID: "original")
        )
        let model = PropertyCalendarViewModel(
            date: calendarInitialDate, configuration: calendarConfiguration(objectID: "foreign"),
            output: coordinator, presentation: coordinator.presentation,
            propertiesService: service, propertyDetailsStorage: storage
        )
        model.onAppear(context: model.context)
        XCTAssertFalse(model.clear())
        XCTAssertFalse(model.dateChanged(calendarNextDate))
        XCTAssertFalse(model.onOpenCurrentDateSelected())
        XCTAssertNil(coordinator.dateObjectData)
        let calls = await service.count
        XCTAssertEqual(calls, 0)
    }

    func testCanonicalEquivalentButDifferentIdentityBytesInvalidateTheConsumer() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(propertyKey: "e\u{0301}")) { f in
            let composed = PropertyCalendarPresentation.Context(calendarConfiguration(propertyKey: "\u{00e9}"))
            XCTAssertNotEqual(f.model.context, composed)
            f.model.inputContextChanged(composed)
            XCTAssertFalse(f.model.clear(context: composed))
            XCTAssertTrue(f.coordinator.presentation.retired)
        }
    }

    func testSameSourceContextValidationDoesNotReleaseAnOwnedChild() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            f.coordinator.inputContextChanged(f.model.context)
            f.model.inputContextChanged(f.model.context)
            XCTAssertEqual(f.coordinator.dateObjectData?.id, child.id)
            XCTAssertFalse(f.model.canMutate)
            f.coordinator.dateDidDismiss(id: child.id)
            XCTAssertTrue(f.model.canMutate)
        }
    }

    func testClearAfterARealChildReturnStillWaitsForItsOwnNativeCompletion() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            f.model.onDisappear()
            f.coordinator.dateBinding(expectedID: child.id).wrappedValue = nil
            f.coordinator.dateDidDismiss(id: child.id)
            XCTAssertFalse(f.model.clear())
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            XCTAssertFalse(f.model.dismiss)
            try await f.succeed(0)
            XCTAssertTrue(f.model.shouldDismiss(context: f.model.context))
        }
    }
}
