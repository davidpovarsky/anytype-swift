import Foundation
import XCTest
import SwiftUI
import Combine
import Services
import SwiftProtobuf
@testable import Anytype

@MainActor
final class PropertyCalendarOperationLifetimeTests: XCTestCase {
    func testInitialMissingValueIsOnlyABrowsingCursorAndDoesNotWrite() async throws {
        try await withCalendarFixture(date: nil) { f in
            XCTAssertNil(f.model.incomingDate)
            XCTAssertNil(f.model.lastCompletedValue)
            XCTAssertTrue(f.model.date.timeIntervalSince1970.isFinite)
            XCTAssertTrue(f.model.canMutate)
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testUnopenedOriginalConsumerCannotWriteOrNavigate() async throws {
        try await withCalendarFixture(appear: false) { f in
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            XCTAssertNil(f.coordinator.dateObjectData)
        }
    }

    func testReadonlyInputBlocksMutationButKeepsOriginalDateNavigation() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(editable: false)) { f in
            let initial = f.model.date
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertEqual(f.model.date, initial)
            XCTAssertTrue(f.model.onOpenCurrentDateSelected())
            let child = try XCTUnwrap(f.coordinator.dateObjectData)
            XCTAssertEqual(child.data.date, initial)
            XCTAssertEqual(child.data.spaceId, "space-A")
            f.coordinator.dateDidDismiss(id: child.id)
        }
    }

    func testEmptyObjectIdentityRefusesBeforeOriginalService() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(objectID: "")) { f in
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertNotNil(f.model.contextMessage)
        }
    }

    func testEmptySpaceIdentityRefusesBeforeOriginalService() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(spaceID: "")) { f in
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
        }
    }

    func testEmptyPropertyIdentityRefusesBeforeOriginalService() async throws {
        try await withCalendarFixture(configuration: calendarConfiguration(propertyKey: "")) { f in
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertNotNil(f.model.contextMessage)
        }
    }

    func testSelectionUsesOriginalTrimTimeNumericPayloadAndExactIdentity() async throws {
        let config = calendarConfiguration(objectID: "object-e\u{0301}", spaceID: "space-עברית", propertyKey: "date-e\u{0301}")
        try await withCalendarFixture(configuration: config) { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            let call = try await f.service.waitForCall(0)
            XCTAssertEqual(Array(call.objectID.utf8), Array(config.objectId.utf8))
            XCTAssertEqual(Array(call.key.utf8), Array(config.relationKey.utf8))
            XCTAssertEqual(call.number, (calendarNextDate.trimTime() ?? calendarNextDate).timeIntervalSince1970)
            XCTAssertTrue(call.numeric)
            XCTAssertEqual(f.model.date, calendarNextDate)
            XCTAssertNil(f.model.lastCompletedValue)
            XCTAssertTrue(f.model.isPending)
            try await f.succeed(0)
            XCTAssertEqual(f.model.lastCompletedValue, call.number)
            XCTAssertFalse(f.model.dismiss)
        }
    }

    func testClearKeepsOriginalNumericZeroAndWaitsForActualReturn() async throws {
        try await withCalendarFixture { f in
            let draft = f.model.date
            XCTAssertTrue(f.model.clear())
            XCTAssertTrue(f.model.isPending)
            XCTAssertFalse(f.model.dismiss)
            XCTAssertFalse(f.model.shouldDismiss(context: f.model.context))
            let call = try await f.service.waitForCall(0)
            XCTAssertTrue(call.numeric)
            XCTAssertEqual(call.number, 0)
            XCTAssertEqual(f.model.date, draft)
            try await f.succeed(0)
            XCTAssertEqual(f.model.lastCompletedValue, 0)
            XCTAssertTrue(f.model.dismiss)
            XCTAssertTrue(f.model.shouldDismiss(context: f.model.context))
        }
    }

    func testTwoSelectionsReserveBeforeFirstSuspensionAndRetainAcceptedDraft() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            let originalID = f.model.calendarID
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate))
            XCTAssertEqual(f.model.date, calendarNextDate)
            XCTAssertNotEqual(f.model.calendarID, originalID)
            _ = try await f.service.waitForCall(0)
            let count = await f.service.count
            XCTAssertEqual(count, 1)
            try await f.succeed(0)
        }
    }

    func testReconstructedCalendarCallbackCannotWriteAfterOriginalRequestReturns() async throws {
        try await withCalendarFixture { f in
            let firstCalendarID = f.model.calendarID
            XCTAssertTrue(f.model.dateChanged(calendarNextDate, calendarID: firstCalendarID))
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate, calendarID: firstCalendarID))
            let currentCalendarID = f.model.calendarID
            XCTAssertNotEqual(currentCalendarID, firstCalendarID)
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate, calendarID: firstCalendarID))
            XCTAssertEqual(f.model.calendarID, currentCalendarID)
            XCTAssertEqual(f.model.date, calendarNextDate)
            let count = await f.service.count
            XCTAssertEqual(count, 1)
        }
    }

    func testCurrentReconstructedCalendarMayStartTheNextExplicitRequest() async throws {
        try await withCalendarFixture { f in
            let originalID = f.model.calendarID
            XCTAssertTrue(f.model.dateChanged(calendarNextDate, calendarID: originalID))
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate, calendarID: originalID))
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertTrue(f.model.dateChanged(calendarLaterDate, calendarID: f.model.calendarID))
            _ = try await f.service.waitForCall(1)
            try await f.succeed(1)
            let count = await f.service.count
            let peak = await f.service.maximumActive
            XCTAssertEqual(count, 2)
            XCTAssertEqual(peak, 1)
        }
    }

    func testClearCannotOverlapASelectionStillAwaitingOriginalService() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.dismiss)
            try await f.succeed(0)
            let peak = await f.service.maximumActive
            XCTAssertEqual(peak, 1)
        }
    }

    func testSelectionCannotOverlapClearAndCannotChangeItsDisplayedDraft() async throws {
        try await withCalendarFixture { f in
            let original = f.model.date
            XCTAssertTrue(f.model.clear())
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertEqual(f.model.date, original)
            let call = try await f.service.waitForCall(0)
            XCTAssertEqual(call.number, 0)
            try await f.succeed(0)
        }
    }

    func testCompletedSelectionAllowsTheNextExplicitSerialSelection() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertTrue(f.model.dateChanged(calendarLaterDate))
            _ = try await f.service.waitForCall(1)
            try await f.succeed(1)
            let peak = await f.service.maximumActive
            let count = await f.service.count
            XCTAssertEqual(peak, 1)
            XCTAssertEqual(count, 2)
            XCTAssertEqual(f.model.lastCompletedValue, (calendarLaterDate.trimTime() ?? calendarLaterDate).timeIntervalSince1970)
        }
    }

    func testNativeFailureRetainsDraftAndBlocksUnsafeReplay() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.fail(0)
            XCTAssertEqual(f.model.date, calendarNextDate)
            XCTAssertNotNil(f.model.error)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertNil(f.model.lastCompletedValue)
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.dismiss)
            XCTAssertTrue(f.storage.lookups.isEmpty)
        }
    }

    func testClearFailureDoesNotFabricateEmptyValueOrDismiss() async throws {
        try await withCalendarFixture { f in
            let original = f.model.date
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            try await f.fail(0)
            XCTAssertEqual(f.model.date, original)
            XCTAssertEqual(f.model.incomingDate, calendarInitialDate)
            XCTAssertNil(f.model.lastCompletedValue)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertFalse(f.model.dismiss)
            XCTAssertFalse(f.model.shouldDismiss(context: f.model.context))
        }
    }

    func testCancellationShapedServiceFailureRemainsUnconfirmedWithoutRetry() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.fail(0, cancellation: true)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertNotNil(f.model.error)
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate))
            let callerWasCancelled = await f.service.cancelledAtReturn(0)
            XCTAssertEqual(callerWasCancelled, false)
        }
    }

    func testDisappearanceDoesNotCancelAdmittedWriteOrDismissItsReplacement() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            f.model.onDisappear()
            XCTAssertTrue(f.model.isPending)
            XCTAssertNotNil(f.model.writeTask)
            try await withCalendarFixture(configuration: calendarConfiguration(objectID: "replacement")) { replacement in
                try await f.succeed(0)
                XCTAssertFalse(f.model.dismiss)
                XCTAssertNil(f.model.lastCompletedValue)
                XCTAssertFalse(replacement.model.dismiss)
                XCTAssertTrue(replacement.model.canMutate)
            }
            let cancelled = await f.service.cancelledAtReturn(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testLateFailureAfterDisposalDoesNotWriteIntoNewParentState() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            f.model.onDisappear()
            try await withCalendarFixture { replacement in
                try await f.fail(0)
                XCTAssertNil(f.model.error)
                XCTAssertTrue(f.model.outcomeUnconfirmed)
                XCTAssertNil(replacement.model.error)
                XCTAssertFalse(replacement.model.outcomeUnconfirmed)
                XCTAssertEqual(replacement.model.date, calendarInitialDate)
            }
        }
    }

    func testRepeatedAppearanceCannotReleasePendingWrite() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            f.model.onAppear(context: f.model.context)
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.isPending)
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.onOpenCurrentDateSelected())
            try await f.succeed(0)
        }
    }

    func testRepeatedAppearanceCannotPretendRecoveryFromUnconfirmedOutcome() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.dateChanged(calendarNextDate))
            _ = try await f.service.waitForCall(0)
            try await f.fail(0)
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertFalse(f.model.dateChanged(calendarLaterDate))
            XCTAssertTrue(f.model.canOpenDate)
        }
    }

    func testMetadataFailureAfterNativeReturnIsNotReportedAsWriteFailure() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertEqual(f.storage.lookups, [.init(key: "property-A", spaceID: "space-A")])
            XCTAssertEqual(f.model.lastCompletedValue, 0)
            XCTAssertNil(f.model.error)
            XCTAssertFalse(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.model.dismiss)
        }
    }

    func testChangedObjectInputFencesLateSuccessAndFurtherActions() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            let next = PropertyCalendarPresentation.Context(calendarConfiguration(objectID: "object-B"))
            f.model.inputContextChanged(next)
            XCTAssertTrue(f.model.isPending)
            try await f.succeed(0)
            XCTAssertNil(f.model.lastCompletedValue)
            XCTAssertFalse(f.model.dismiss)
            XCTAssertFalse(f.model.clear(context: next))
            XCTAssertFalse(f.model.onOpenCurrentDateSelected(context: next))
        }
    }

    func testChangedSpaceInputCannotBorrowOriginalPresentation() async throws {
        try await withCalendarFixture { f in
            let incoming = PropertyCalendarPresentation.Context(calendarConfiguration(spaceID: "space-B"))
            f.model.inputContextChanged(incoming)
            XCTAssertFalse(f.model.dateChanged(calendarNextDate, context: incoming))
            XCTAssertFalse(f.model.clear())
            XCTAssertFalse(f.model.canOpenDate)
        }
    }

    func testChangedPropertyInputCannotBorrowOriginalPresentation() async throws {
        try await withCalendarFixture { f in
            let incoming = PropertyCalendarPresentation.Context(calendarConfiguration(propertyKey: "property-B"))
            f.model.inputContextChanged(incoming)
            XCTAssertFalse(f.model.clear(context: incoming))
            XCTAssertFalse(f.model.dateChanged(calendarNextDate))
        }
    }

    func testChangedEditabilityCannotBeReenabledByAnOldAppearance() async throws {
        try await withCalendarFixture { f in
            f.model.inputContextChanged(.init(calendarConfiguration(editable: false)))
            f.model.onAppear(context: f.model.context)
            XCTAssertTrue(f.model.presentation.retired)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(f.model.clear())
        }
    }

    func testStaleDirectCallbackIsRejectedBeforeAnyOriginalServiceCall() async throws {
        try await withCalendarFixture { f in
            let stale = PropertyCalendarPresentation.Context(calendarConfiguration(objectID: "other"))
            let initial = f.model.date
            XCTAssertFalse(f.model.dateChanged(calendarNextDate, context: stale))
            XCTAssertFalse(f.model.clear(context: stale))
            XCTAssertEqual(f.model.date, initial)
            XCTAssertNil(f.model.writeTask)
        }
    }

    func testNonFiniteCalendarCallbackIsRejectedWithoutChangingDraft() async throws {
        try await withCalendarFixture { f in
            let initial = f.model.date
            XCTAssertFalse(f.model.dateChanged(Date(timeIntervalSince1970: .infinity)))
            XCTAssertEqual(f.model.date, initial)
            XCTAssertNil(f.model.writeTask)
        }
    }

    func testDismissalRequestCannotBeReusedAfterContextReplacement() async throws {
        try await withCalendarFixture { f in
            XCTAssertTrue(f.model.clear())
            _ = try await f.service.waitForCall(0)
            try await f.succeed(0)
            XCTAssertTrue(f.model.shouldDismiss(context: f.model.context))
            let replacement = PropertyCalendarPresentation.Context(calendarConfiguration(objectID: "next"))
            f.model.inputContextChanged(replacement)
            XCTAssertFalse(f.model.shouldDismiss(context: replacement))
            XCTAssertFalse(f.model.shouldDismiss(context: f.model.context))
        }
    }

    func testAStandaloneOriginalModelUsesTheSameRetainedSuccessBoundary() async throws {
        let service = CalendarPropertiesProbe()
        let storage = CalendarMetadataProbe()
        let output = CalendarOutputProbe()
        let model = PropertyCalendarViewModel(
            date: calendarInitialDate, configuration: calendarConfiguration(), output: output,
            propertiesService: service, propertyDetailsStorage: storage
        )
        model.onAppear(context: model.context)
        do {
            XCTAssertTrue(model.dateChanged(calendarNextDate))
            let task = try XCTUnwrap(model.writeTask)
            _ = try await service.waitForCall(0)
            XCTAssertFalse(model.onOpenCurrentDateSelected())
            try await service.complete(0)
            await task.value
            XCTAssertNil(model.writeTask)
            XCTAssertTrue(model.onOpenCurrentDateSelected())
            XCTAssertEqual(output.dates, [calendarNextDate])
            XCTAssertFalse(model.dismiss)
            let active = await service.active
            let pending = await service.pendingCount
            XCTAssertEqual(active, 0)
            XCTAssertEqual(pending, 0)
        } catch {
            model.onDisappear()
            let pendingTask = model.writeTask
            await service.close()
            await pendingTask?.value
            throw error
        }
        model.onDisappear()
    }
}

let calendarInitialDate = Date(timeIntervalSince1970: 1_780_006_789)
let calendarNextDate = Date(timeIntervalSince1970: 1_780_192_345)
let calendarLaterDate = Date(timeIntervalSince1970: 1_780_291_234)

enum CalendarFixtureError: Error {
    case timeout(String)
    case missingCall(Int)
    case nativeFailure
    case unexpectedMethod
    case cleanup
}

@MainActor
func calendarConfiguration(
    editable: Bool = true, objectID: String = "object-A",
    spaceID: String = "space-A", propertyKey: String = "property-A"
) -> PropertyModuleConfiguration {
    PropertyModuleConfiguration(
        title: "תאריך — e\u{0301} 👩🏽‍💻", isEditable: editable,
        relationKey: propertyKey, objectId: objectID, spaceId: spaceID, analyticsType: .block
    )
}

@MainActor
func withCalendarFixture(
    date: Date? = calendarInitialDate, configuration: PropertyModuleConfiguration? = nil,
    appear: Bool = true, _ body: @MainActor (CalendarFixture) async throws -> Void
) async throws {
    let fixture = CalendarFixture(date: date, configuration: configuration ?? calendarConfiguration())
    if appear { fixture.model.onAppear(context: fixture.model.context) }
    do {
        try await body(fixture)
        // Check actual operation return before any emergency cleanup. Cleanup is
        // never evidence that the consumer drained its own retained operation.
        let active = await fixture.service.active
        let pending = await fixture.service.pendingCount
        XCTAssertEqual(active, 0)
        XCTAssertEqual(pending, 0)
        XCTAssertNil(fixture.model.writeTask)
        XCTAssertFalse(fixture.model.isPending)
        if active != 0 || pending != 0 || fixture.model.writeTask != nil {
            await fixture.emergencyClose()
        }
    } catch {
        await fixture.emergencyClose()
        throw error
    }
    fixture.model.onDisappear()
}

@MainActor
final class CalendarFixture {
    let service: CalendarPropertiesProbe
    let storage: CalendarMetadataProbe
    let coordinator: PropertyCalendarCoordinatorViewModel
    let model: PropertyCalendarViewModel

    init(date: Date?, configuration: PropertyModuleConfiguration) {
        let service = CalendarPropertiesProbe()
        let storage = CalendarMetadataProbe()
        self.service = service
        self.storage = storage
        let coordinator = PropertyCalendarCoordinatorViewModel(date: date, configuration: configuration)
        self.coordinator = coordinator
        model = PropertyCalendarViewModel(
            date: date, configuration: configuration, output: coordinator,
            presentation: coordinator.presentation,
            propertiesService: service, propertyDetailsStorage: storage
        )
    }

    func succeed(_ index: Int) async throws {
        let task = try XCTUnwrap(model.writeTask)
        try await service.complete(index)
        await task.value
        XCTAssertNil(model.writeTask)
        XCTAssertFalse(model.isPending)
        let active = await service.active
        XCTAssertEqual(active, 0)
    }

    func fail(_ index: Int, cancellation: Bool = false) async throws {
        let task = try XCTUnwrap(model.writeTask)
        try await service.fail(index, cancellation: cancellation)
        await task.value
        XCTAssertNil(model.writeTask)
        XCTAssertFalse(model.isPending)
        let active = await service.active
        XCTAssertEqual(active, 0)
    }

    func emergencyClose() async {
        model.onDisappear()
        let task = model.writeTask
        await service.close()
        await task?.value
    }
}

@MainActor
final class CalendarOutputProbe: PropertyCalendarOutput {
    private(set) var dates: [Date] = []
    func onOpenDateSelected(date: Date) { dates.append(date) }
}

actor CalendarPropertiesProbe: PropertiesServiceProtocol {
    struct Call: Equatable, Sendable {
        let objectID: String
        let key: String
        let number: Double?
        let numeric: Bool
    }

    private var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<Void, Error>] = [:]
    private var returnedCancelled: [Int: Bool] = [:]
    private var closed = false
    private(set) var active = 0
    private(set) var maximumActive = 0

    var count: Int { calls.count }
    var pendingCount: Int { pending.count }
    func cancelledAtReturn(_ index: Int) -> Bool? { returnedCancelled[index] }

    func updateProperty(objectId: String, propertyKey: String, value: Google_Protobuf_Value) async throws {
        guard !closed else { throw CalendarFixtureError.cleanup }
        let number: Double?
        if case .numberValue(let numeric)? = value.kind { number = numeric }
        else { number = nil }
        let index = calls.count
        calls.append(Call(objectID: objectId, key: propertyKey, number: number, numeric: number != nil))
        active += 1
        maximumActive = max(maximumActive, active)
        defer {
            active -= 1
            returnedCancelled[index] = Task.isCancelled
        }
        try await withCheckedThrowingContinuation { pending[index] = $0 }
    }

    func waitForCall(_ index: Int) async throws -> Call {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !calls.indices.contains(index) {
            guard clock.now < deadline else { throw CalendarFixtureError.timeout("original property call \(index)") }
            try Task.checkCancellation()
            await Task.yield()
        }
        return calls[index]
    }

    func complete(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw CalendarFixtureError.missingCall(index) }
        continuation.resume()
    }

    func fail(_ index: Int, cancellation: Bool) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw CalendarFixtureError.missingCall(index) }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: CalendarFixtureError.nativeFailure) }
    }

    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: CalendarFixtureError.cleanup) }
    }

    func setFeaturedProperty(objectId: String, featuredPropertyIds: [String]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func updateProperty(objectId: String, fields: [String: Google_Protobuf_Value]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func updatePropertyOption(id: String, text: String, color: String?) async throws { throw CalendarFixtureError.unexpectedMethod }
    func createProperty(spaceId: String, propertyDetails: PropertyDetails) async throws -> PropertyDetails { throw CalendarFixtureError.unexpectedMethod }
    func addProperties(objectId: String, propertiesDetails: [PropertyDetails]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func addProperties(objectId: String, propertyKeys: [String]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func removeProperty(objectId: String, propertyKey: String) async throws { throw CalendarFixtureError.unexpectedMethod }
    func removeProperties(objectId: String, propertyKeys: [String]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func addPropertyOption(spaceId: String, propertyKey: String, optionText: String, color: String?) async throws -> String? { throw CalendarFixtureError.unexpectedMethod }
    func removePropertyOptions(ids: [String]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func updateTypeProperties(typeId: String, dataviewId: String, recommendedProperties: [PropertyDetails], recommendedFeaturedProperties: [PropertyDetails], recommendedHiddenProperties: [PropertyDetails]) async throws { throw CalendarFixtureError.unexpectedMethod }
    func getConflictPropertiesForType(typeId: String, spaceId: String) async throws -> [String] { throw CalendarFixtureError.unexpectedMethod }
    func toggleDescription(objectId: String, isOn: Bool) async throws { throw CalendarFixtureError.unexpectedMethod }
}

final class CalendarMetadataProbe: PropertyDetailsStorageProtocol, @unchecked Sendable {
    struct Lookup: Equatable {
        let key: String
        let spaceID: String
    }
    private let lock = NSLock()
    private var values: [Lookup] = []
    var lookups: [Lookup] { lock.withLock { values } }

    func relationsDetails(key: String, spaceId: String) throws -> PropertyDetails {
        lock.withLock { values.append(Lookup(key: key, spaceID: spaceId)) }
        throw PropertyDetailsStorageError.relationNotFound
    }
    func relationsDetails(bundledKey: BundledPropertyKey, spaceId: String) throws -> PropertyDetails {
        throw CalendarFixtureError.unexpectedMethod
    }
    func relationsDetails(keys: [String], spaceId: String) -> [PropertyDetails] { [] }
    func relationsDetails(ids: [String], spaceId: String) -> [PropertyDetails] { [] }
    func relationsDetails(spaceId: String) -> [PropertyDetails] { [] }
    var syncPublisher: AnyPublisher<Void, Never> { Empty<Void, Never>().eraseToAnyPublisher() }
    func startSubscription(spaceId: String) async {}
    func stopSubscription() async {}
    func prepareData(spaceId: String) async {}
}
