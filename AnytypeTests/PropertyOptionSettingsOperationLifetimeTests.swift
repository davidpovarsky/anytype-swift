import Foundation
import XCTest
import SwiftUI
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

@MainActor
final class PropertyOptionSettingsOperationLifetimeTests: XCTestCase {
    func testCreateCapturesOriginalUnicodeColorSpaceAndKeyBeforeSuspension() async throws {
        try await withStatusTagSettings { f in
            let text = f.model.text
            let color = f.model.selectedColor
            let nativeColor = color.middlewareString()
            XCTAssertTrue(f.model.onButtonTap())
            f.model.text = "new draft after admission"
            f.model.selectedColor = .blue
            let call = try await f.service.waitForCall(0)
            XCTAssertEqual(call, .create(spaceID: "space-A", key: "property-A", text: text, color: nativeColor))
            XCTAssertTrue(f.result.values.isEmpty)
            try await f.service.complete(0, id: "native-created")
            try await f.waitForIdle()
            let result = try XCTUnwrap(f.result.values.first)
            XCTAssertEqual(result.id, "native-created")
            XCTAssertEqual(Array(result.text.utf8), Array(text.utf8))
            XCTAssertEqual(result.color, color)
        }
    }

    func testRepeatedSubmitAdmitsOnlyOneOriginalCreate() async throws {
        try await withStatusTagSettings { f in
            XCTAssertTrue(f.model.onButtonTap())
            XCTAssertFalse(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 1)
            try await f.service.complete(0, id: "native")
            try await f.waitForIdle()
            XCTAssertFalse(f.model.onButtonTap())
        }
    }

    func testNilCreateResultPreservesDraftAndBlocksUnsafeDuplicateCreation() async throws {
        try await withStatusTagSettings { f in
            let draft = f.model.text
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.complete(0, id: nil)
            try await f.waitForIdle()
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertEqual(f.model.text, draft)
            XCTAssertNil(f.model.returnedOption)
            XCTAssertTrue(f.result.values.isEmpty)
            XCTAssertFalse(f.model.onButtonTap())
        }
    }

    func testEmptyNativeIDIsUnconfirmedAndNeverUsesDraftPlaceholderID() async throws {
        try await withStatusTagSettings { f in
            XCTAssertEqual(f.model.configuration.option.id, "draft-placeholder")
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.complete(0, id: "")
            try await f.waitForIdle()
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.result.values.isEmpty)
            XCTAssertNil(f.model.returnedOption)
        }
    }

    func testThrownCreateFailurePreservesUserDraftAndDoesNotDeliverSuccess() async throws {
        try await withStatusTagSettings { f in
            let draft = f.model.text
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.fail(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.model.text, draft)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.result.values.isEmpty)
            XCTAssertFalse(f.model.canSubmit)
        }
    }

    func testCancellationErrorDoesNotClaimNativeDrainOrEnableRetry() async throws {
        try await withStatusTagSettings { f in
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.fail(0, cancellation: true)
            try await f.waitForIdle()
            let cancelled = await f.service.wasCancelled(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertFalse(f.model.onButtonTap())
        }
    }

    func testEditUsesOriginalIDAndCapturedPayloadWithoutCreatingAnotherOption() async throws {
        let configuration = PropertyOptionSettingsConfiguration(
            option: PropertyOptionParameters(id: "existing-native", text: "מקור", color: .blue),
            mode: .edit
        )
        try await withStatusTagSettings(configuration: configuration) { f in
            f.model.text = "עריכה e\u{0301}"
            let text = f.model.text
            let color = f.model.selectedColor
            XCTAssertTrue(f.model.onButtonTap())
            f.model.text = "later draft"
            let call = try await f.service.waitForCall(0)
            XCTAssertEqual(call, .edit(id: "existing-native", text: text, color: color.middlewareString()))
            try await f.service.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.result.values.first?.id, "existing-native")
            XCTAssertEqual(f.result.values.first?.text, text)
        }
    }

    func testFailedEditKeepsDraftAndDoesNotPretendOriginalMetadataWasRestored() async throws {
        let configuration = PropertyOptionSettingsConfiguration(
            option: PropertyOptionParameters(id: "existing", text: "old", color: .red),
            mode: .edit
        )
        try await withStatusTagSettings(configuration: configuration) { f in
            f.model.text = "new"
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.fail(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.model.text, "new")
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.result.values.isEmpty)
        }
    }

    func testEmptyTextOrMissingNativeScopeCannotEnterOriginalService() async throws {
        try await withStatusTagSettings(configuration: statusTagCreateConfiguration(text: "")) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
        try await withStatusTagSettings(configuration: statusTagCreateConfiguration(space: "")) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testChildNotActuallyVisibleCannotSubmit() async throws {
        try await withStatusTagSettings(appear: false) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testRetiredBeforeTaskEntryDoesNotEnterNativeCreate() async throws {
        try await withStatusTagSettings { f in
            XCTAssertTrue(f.model.onButtonTap())
            f.model.onDisappear()
            try await f.waitForIdle()
            let count = await f.service.count
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model.outcomeUnconfirmed)
        }
    }

    func testRetiredAfterNativeEntryDrainsAndRetainsReturnedIDWithoutLateCallback() async throws {
        try await withStatusTagSettings { f in
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            f.model.onDisappear()
            XCTAssertTrue(f.model.isSubmitting)
            try await f.service.complete(0, id: "native-created")
            try await f.waitForIdle()
            XCTAssertEqual(f.model.returnedOption?.id, "native-created")
            XCTAssertTrue(f.result.values.isEmpty)
            let cancelled = await f.service.wasCancelled(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testReappearingSameChildCannotReplayOldCreateOrReceiveItsOldCallback() async throws {
        try await withStatusTagSettings { f in
            let firstID = f.model.presentationID
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            f.model.onDisappear()
            f.model.onAppear()
            XCTAssertNotEqual(f.model.presentationID, firstID)
            XCTAssertFalse(f.model.onButtonTap())
            try await f.service.complete(0, id: "created-once")
            try await f.waitForIdle()
            XCTAssertTrue(f.result.values.isEmpty)
            XCTAssertEqual(f.model.returnedOption?.id, "created-once")
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 1)
        }
    }

    func testUnconfirmedChildOutcomeSurvivesReappearance() async throws {
        try await withStatusTagSettings { f in
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.fail(0)
            try await f.waitForIdle()
            f.model.onDisappear()
            f.model.onAppear()
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertFalse(f.model.onButtonTap())
        }
    }

    func testResultCallbackCannotReenterOriginalSubmitBeforeReservationEnds() async throws {
        try await withStatusTagSettings { f in
            var reentered: Bool?
            f.result.onResult = { _ in reentered = f.model.onButtonTap() }
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.complete(0, id: "native")
            try await f.waitForIdle()
            XCTAssertEqual(reentered, false)
            XCTAssertEqual(f.result.values.count, 1)
        }
    }

    func testWrongOwnedChildIDCannotEnterNativeService() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        try await withStatusTagSettings(
            configuration: data.configuration, workflow: coordinator.workflow, childID: UUID()
        ) { f in
            XCTAssertFalse(f.model.isVisible)
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testChangedChildCreateSpaceCannotBorrowOriginalPresentation() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        let changed = PropertyOptionSettingsConfiguration(
            option: data.configuration.option,
            mode: .create(PropertyOptionSettingsMode.CreateData(relationKey: "property-A", spaceId: "other-space"))
        )
        try await withStatusTagSettings(
            configuration: changed, workflow: coordinator.workflow, childID: data.id
        ) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testChangedEditIDCannotBorrowOriginalOwnedChild() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onEditTap(option: SelectPropertyOption(id: "original", text: "x", color: .red), completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        let changed = PropertyOptionSettingsConfiguration(
            option: PropertyOptionParameters(id: "foreign", text: "x", color: .red), mode: .edit
        )
        try await withStatusTagSettings(
            configuration: changed, workflow: coordinator.workflow, childID: data.id
        ) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalChildAndParentShareReservationUntilRealNativeReturn() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        try await withStatusTagSettings(
            configuration: data.configuration, workflow: coordinator.workflow, childID: data.id
        ) { f in
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            let parentID = try XCTUnwrap(coordinator.workflow.parentID)
            XCTAssertNil(coordinator.workflow.reserveParent(parentID))
            f.model.onDisappear()
            coordinator.requestPropertyDismissal(id: data.id)
            coordinator.propertyDidDismiss(id: data.id)
            XCTAssertNotNil(coordinator.workflow.operation)
            XCTAssertNotNil(coordinator.workflow.child)
            try await f.service.complete(0, id: "native")
            try await f.waitForIdle()
            XCTAssertNil(coordinator.workflow.operation)
            XCTAssertNil(coordinator.workflow.child)
        }
    }

    func testCreateContinuationRequiresActualDismissAndSameVisibleReadyParent() async throws {
        let coordinator = makeStatusTagCoordinator()
        var delivered: [String] = []
        coordinator.onCreateTap(text: "new", color: .red) { delivered.append($0.id) }
        let data = try XCTUnwrap(coordinator.propertyData)
        try await withStatusTagSettings(
            configuration: data.configuration, workflow: coordinator.workflow, childID: data.id
        ) { f in
            f.result.onResult = data.completion
            coordinator.workflow.parentDidDisappear()
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.complete(0, id: "native-created")
            try await f.waitForIdle()
            XCTAssertNil(coordinator.propertyData)
            XCTAssertEqual(coordinator.propertyPresentationID, data.id)
            XCTAssertTrue(delivered.isEmpty)
            coordinator.propertyDidDismiss(id: UUID())
            XCTAssertTrue(delivered.isEmpty)
            coordinator.propertyDidDismiss(id: data.id)
            XCTAssertTrue(delivered.isEmpty)
            coordinator.workflow.parentDidAppear()
            XCTAssertTrue(delivered.isEmpty)
            coordinator.workflow.updateParentReadiness(true, parentID: coordinator.workflow.parentID)
            XCTAssertEqual(delivered, ["native-created"])
        }
    }

    func testOnDismissBeforeChildWriteDrainCannotReleaseParentReservation() async throws {
        let coordinator = makeStatusTagCoordinator()
        var delivered = 0
        coordinator.onCreateTap(text: "new", color: .red) { _ in delivered += 1 }
        let data = try XCTUnwrap(coordinator.propertyData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        let operation = try XCTUnwrap(coordinator.workflow.reserveChild(data.id))
        data.completion(PropertyOptionParameters(id: "native", text: "new", color: .red))
        coordinator.propertyDidDismiss(id: data.id)
        XCTAssertEqual(delivered, 0)
        XCTAssertNotNil(coordinator.workflow.operation)
        coordinator.workflow.finish(operation)
        XCTAssertEqual(delivered, 1)
    }

    func testAbsentParentNeverReceivesSyntheticAppearanceOrCreatedSelection() throws {
        let coordinator = makeStatusTagCoordinator()
        var delivered = 0
        coordinator.onCreateTap(text: "new", color: .red) { _ in delivered += 1 }
        let data = try XCTUnwrap(coordinator.propertyData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        coordinator.workflow.parentDidDisappear()
        data.completion(PropertyOptionParameters(id: "native", text: "new", color: .red))
        coordinator.propertyDidDismiss(id: data.id)
        XCTAssertEqual(delivered, 0)
        XCTAssertFalse(coordinator.workflow.parentVisible)
        XCTAssertNotNil(coordinator.workflow.child)
    }

    func testStalePropertyCallbackAndDismissCannotClearReplacementChild() throws {
        let coordinator = makeStatusTagCoordinator()
        var firstResults = 0
        coordinator.onCreateTap(text: "first", color: .red) { _ in firstResults += 1 }
        let first = try XCTUnwrap(coordinator.propertyData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: first.id))
        coordinator.requestPropertyDismissal(id: first.id)
        coordinator.propertyDidDismiss(id: first.id)
        coordinator.onCreateTap(text: "second", color: .blue, completion: { _ in })
        let second = try XCTUnwrap(coordinator.propertyData)
        XCTAssertNotEqual(first.id, second.id)
        first.completion(PropertyOptionParameters(id: "old", text: "first", color: .red))
        coordinator.propertyDidDismiss(id: first.id)
        XCTAssertEqual(coordinator.propertyData?.id, second.id)
        XCTAssertEqual(firstResults, 0)
    }

    func testBindingDismissalDoesNotPretendActualOnDismiss() throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        coordinator.propertyBinding(expectedID: data.id).wrappedValue = nil
        XCTAssertNil(coordinator.propertyData)
        XCTAssertEqual(coordinator.propertyPresentationID, data.id)
        XCTAssertNotNil(coordinator.workflow.child)
        coordinator.propertyDidDismiss(id: data.id)
        XCTAssertNil(coordinator.propertyPresentationID)
        XCTAssertNil(coordinator.workflow.child)
    }

    func testDeleteConfirmationWaitsForRealCoverDismissalAndParentReturn() throws {
        let coordinator = makeStatusTagCoordinator()
        var answers: [Bool] = []
        coordinator.onDeleteTap { answers.append($0) }
        let data = try XCTUnwrap(coordinator.deletionAlertData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        coordinator.workflow.parentDidDisappear()
        coordinator.resolveDeletion(id: data.id, confirmed: true)
        XCTAssertNil(coordinator.deletionAlertData)
        XCTAssertTrue(answers.isEmpty)
        coordinator.deletionDidDismiss(id: data.id)
        XCTAssertTrue(answers.isEmpty)
        coordinator.workflow.parentDidAppear()
        coordinator.workflow.updateParentReadiness(true, parentID: coordinator.workflow.parentID)
        XCTAssertEqual(answers, [true])
    }

    func testDeleteCancelCannotBePromotedByLaterConfirmOrStaleDismissal() throws {
        let coordinator = makeStatusTagCoordinator()
        var answers: [Bool] = []
        coordinator.onDeleteTap { answers.append($0) }
        let data = try XCTUnwrap(coordinator.deletionAlertData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        coordinator.resolveDeletion(id: data.id, confirmed: false)
        coordinator.resolveDeletion(id: data.id, confirmed: true)
        coordinator.deletionDidDismiss(id: UUID())
        XCTAssertTrue(answers.isEmpty)
        coordinator.deletionDidDismiss(id: data.id)
        XCTAssertEqual(answers, [false])
        coordinator.deletionDidDismiss(id: data.id)
        XCTAssertEqual(answers, [false])
    }

    func testInteractiveDeleteCoverCanRetireAfterItsContentDisappears() throws {
        let coordinator = makeStatusTagCoordinator()
        var answers: [Bool] = []
        coordinator.onDeleteTap { answers.append($0) }
        let data = try XCTUnwrap(coordinator.deletionAlertData)
        XCTAssertTrue(coordinator.workflow.childDidAppear(id: data.id))
        coordinator.workflow.childDidDisappear(id: data.id)
        coordinator.deletionBinding(expectedID: data.id).wrappedValue = nil
        XCTAssertNil(coordinator.deletionAlertData)
        XCTAssertEqual(coordinator.deletionPresentationID, data.id)
        coordinator.deletionDidDismiss(id: data.id)
        XCTAssertFalse(answers.contains(true))
        XCTAssertNil(coordinator.workflow.child)
    }

    func testChildNativeFailureLocksTheSameParentWorkflowWithoutInventedRecovery() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in XCTFail("Unexpected success") })
        let data = try XCTUnwrap(coordinator.propertyData)
        try await withStatusTagSettings(
            configuration: data.configuration, workflow: coordinator.workflow, childID: data.id
        ) { f in
            f.result.onResult = data.completion
            XCTAssertTrue(f.model.onButtonTap())
            _ = try await f.service.waitForCall(0)
            try await f.service.fail(0)
            try await f.waitForIdle()
            coordinator.requestPropertyDismissal(id: data.id)
            coordinator.propertyDidDismiss(id: data.id)
            coordinator.workflow.parentDidAppear()
            coordinator.workflow.updateParentReadiness(true, parentID: coordinator.workflow.parentID)
            XCTAssertTrue(coordinator.workflow.outcomeUnconfirmed)
            XCTAssertFalse(coordinator.workflow.canMutateParent)
            coordinator.onCreateTap(text: "retry", color: .red, completion: { _ in })
            XCTAssertNil(coordinator.propertyData)
        }
    }

    func testChangedChildModeCannotBorrowAnotherOriginalOperation() async throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "new", color: .red, completion: { _ in })
        let data = try XCTUnwrap(coordinator.propertyData)
        let wrong = PropertyOptionSettingsConfiguration(option: data.configuration.option, mode: .edit)
        try await withStatusTagSettings(
            configuration: wrong, workflow: coordinator.workflow, childID: data.id
        ) { f in
            XCTAssertFalse(f.model.onButtonTap())
            let count = await f.service.count
            XCTAssertEqual(count, 0)
        }
    }

    func testParentCannotPresentAnotherChildWhileCurrentCoverIsClosing() throws {
        let coordinator = makeStatusTagCoordinator()
        coordinator.onCreateTap(text: "first", color: .red, completion: { _ in })
        let first = try XCTUnwrap(coordinator.propertyData)
        coordinator.requestPropertyDismissal(id: first.id)
        coordinator.onDeleteTap { _ in }
        coordinator.onCreateTap(text: "replacement", color: .blue, completion: { _ in })
        XCTAssertNil(coordinator.propertyData)
        XCTAssertNil(coordinator.deletionAlertData)
        XCTAssertEqual(coordinator.propertyPresentationID, first.id)
        coordinator.propertyDidDismiss(id: first.id)
        XCTAssertNil(coordinator.workflow.child)
    }
}

@MainActor
final class StatusTagSettingsResult {
    var values: [PropertyOptionParameters] = []
    var onResult: ((PropertyOptionParameters) -> Void)?
    func receive(_ value: PropertyOptionParameters) {
        values.append(value)
        onResult?(value)
    }
}

@MainActor
final class StatusTagSettingsFixture {
    let service: StatusTagPropertiesService
    let result: StatusTagSettingsResult
    let model: PropertyOptionSettingsViewModel

    init(
        configuration: PropertyOptionSettingsConfiguration,
        workflow: SelectPropertyWorkflow? = nil,
        childID: UUID? = nil
    ) {
        let service = StatusTagPropertiesService()
        let result = StatusTagSettingsResult()
        self.service = service
        self.result = result
        model = PropertyOptionSettingsViewModel(
            configuration: configuration,
            propertiesService: service,
            completion: { result.receive($0) },
            workflow: workflow,
            childID: childID
        )
    }

    func waitForIdle() async throws {
        try await waitForStatusTag("settings original method returned") { !self.model.isSubmitting }
    }

    func close() async throws {
        model.onDisappear()
        await service.close()
        try await waitForIdle()
        let pending = await service.pendingCount
        XCTAssertEqual(pending, 0)
    }
}

@MainActor
func statusTagCreateConfiguration(
    text: String = "  מקור e\u{0301} 👩🏽‍💻  ",
    key: String = "property-A",
    space: String = "space-A"
) -> PropertyOptionSettingsConfiguration {
    PropertyOptionSettingsConfiguration(
        option: PropertyOptionParameters(id: "draft-placeholder", text: text, color: .red),
        mode: .create(PropertyOptionSettingsMode.CreateData(relationKey: key, spaceId: space))
    )
}

@MainActor
func withStatusTagSettings(
    configuration: PropertyOptionSettingsConfiguration? = nil,
    workflow: SelectPropertyWorkflow? = nil,
    childID: UUID? = nil,
    appear: Bool = true,
    _ body: @MainActor (StatusTagSettingsFixture) async throws -> Void
) async throws {
    let fixture = StatusTagSettingsFixture(
        configuration: configuration ?? statusTagCreateConfiguration(),
        workflow: workflow,
        childID: childID
    )
    if appear { fixture.model.onAppear() }
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Original settings fixture cleanup failed: \(error)") }
        throw error
    }
}

actor StatusTagPropertiesService: PropertiesServiceProtocol {
    enum Call: Equatable, Sendable {
        case create(spaceID: String, key: String, text: String, color: String?)
        case edit(id: String, text: String, color: String?)
    }
    private var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<String?, Error>] = [:]
    private var cancelledAtReturn: [Int: Bool] = [:]
    private var closed = false

    var count: Int { calls.count }
    var pendingCount: Int { pending.count }
    func wasCancelled(_ index: Int) -> Bool? { cancelledAtReturn[index] }

    func addPropertyOption(spaceId: String, propertyKey: String, optionText: String, color: String?) async throws -> String? {
        try await enter(.create(spaceID: spaceId, key: propertyKey, text: optionText, color: color))
    }

    func updatePropertyOption(id: String, text: String, color: String?) async throws {
        _ = try await enter(.edit(id: id, text: text, color: color))
    }

    private func enter(_ call: Call) async throws -> String? {
        guard !closed else { throw StatusTagFixtureError.closed }
        let index = calls.count
        calls.append(call)
        do {
            let result = try await withCheckedThrowingContinuation { pending[index] = $0 }
            cancelledAtReturn[index] = Task.isCancelled
            return result
        } catch {
            cancelledAtReturn[index] = Task.isCancelled
            throw error
        }
    }

    func waitForCall(_ index: Int) async throws -> Call {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !calls.indices.contains(index) {
            guard clock.now < deadline else { throw StatusTagFixtureError.timeout("settings call \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
        return calls[index]
    }

    func complete(_ index: Int, id: String? = nil) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        continuation.resume(returning: id)
    }

    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: StatusTagFixtureError.nativeFailure) }
    }

    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: StatusTagFixtureError.closed) }
    }

    func setFeaturedProperty(objectId: String, featuredPropertyIds: [String]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func updateProperty(objectId: String, propertyKey: String, value: Google_Protobuf_Value) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func updateProperty(objectId: String, fields: [String: Google_Protobuf_Value]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func createProperty(spaceId: String, propertyDetails: PropertyDetails) async throws -> PropertyDetails { throw StatusTagFixtureError.unexpectedMethod }
    func addProperties(objectId: String, propertiesDetails: [PropertyDetails]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func addProperties(objectId: String, propertyKeys: [String]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func removeProperty(objectId: String, propertyKey: String) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func removeProperties(objectId: String, propertyKeys: [String]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func removePropertyOptions(ids: [String]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func updateTypeProperties(typeId: String, dataviewId: String, recommendedProperties: [PropertyDetails], recommendedFeaturedProperties: [PropertyDetails], recommendedHiddenProperties: [PropertyDetails]) async throws { throw StatusTagFixtureError.unexpectedMethod }
    func getConflictPropertiesForType(typeId: String, spaceId: String) async throws -> [String] { throw StatusTagFixtureError.unexpectedMethod }
    func toggleDescription(objectId: String, isOn: Bool) async throws { throw StatusTagFixtureError.unexpectedMethod }
}
