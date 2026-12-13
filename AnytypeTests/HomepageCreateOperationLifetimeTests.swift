import XCTest
import Foundation
import Services
import SwiftProtobuf
@testable import Anytype

@MainActor
final class HomepageCreateOperationLifetimeTests: XCTestCase {

    func testOriginalThreeChoicesAndDefaultAreRetained() {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        XCTAssertEqual(model.options, [.object(.chat), .object(.page), .object(.collection)])
        XCTAssertEqual(model.selectedOption, .object(.chat))
        XCTAssertEqual(model.phase, .idle)
        XCTAssertNil(model.actualResult)
        XCTAssertFalse(model.dismiss)
        XCTAssertTrue(service.calls.isEmpty)
    }

    func testChatUsesOriginalCreateAndExactSpace() async throws {
        try await checkOriginalChoice(.object(.chat))
    }

    func testPageUsesOriginalCreateAndExactSpace() async throws {
        try await checkOriginalChoice(.object(.page))
    }

    func testCollectionUsesOriginalCreateAndExactSpace() async throws {
        try await checkOriginalChoice(.object(.collection))
    }

    func testNotNowUsesOriginalWidgetsWithoutCreatingObject() async throws {
        let service = HomepageCreationServiceProbe()
        var results = 0
        let model = makeModel(service) { result in
            guard case .later = result else { return XCTFail("Expected original .later") }
            results += 1
        }
        let task = Task { try await model.onNotNow() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertEqual(service.calls.map(\.kind), ["widgets"])
        XCTAssertEqual(service.calls.map(\.space), ["space-A"])
        XCTAssertNil(model.admittedOption)
        XCTAssertTrue(service.finishWidgets())
        try await task.value
        XCTAssertEqual(results, 1)
        XCTAssertEqual(model.phase, .returned)
        XCTAssertTrue(model.dismiss)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testNoMutationBeforeActualPickerAppearance() async {
        let service = HomepageCreationServiceProbe()
        let model = HomepageCreatePickerViewModel(spaceId: "space-A", service: service) { _ in
            XCTFail("Unpresented picker cannot finish")
        }
        await expectFailure { try await model.onCreate() }
        XCTAssertEqual(model.notice, .contextChanged)
        XCTAssertFalse(model.canSubmit)
        XCTAssertTrue(service.calls.isEmpty)
    }

    func testEmptySpaceCannotAdmit() async {
        let service = HomepageCreationServiceProbe()
        let model = HomepageCreatePickerViewModel(spaceId: "", service: service) { _ in
            XCTFail("Empty Space cannot finish")
        }
        model.presentationDidAppear()
        await expectFailure { try await model.onCreate() }
        XCTAssertTrue(service.calls.isEmpty)
        XCTAssertEqual(model.phase, .idle)
    }

    func testAlreadyCancelledEntryDoesNotClaimWorkflow() async {
        let service = HomepageCreationServiceProbe()
        var admissions = 0
        let workflow = workflow(admit: { admissions += 1; return true })
        let model = makeModel(service, workflow: workflow)
        let task = Task { try await model.onCreate() }
        task.cancel()
        await expectFailure { try await task.value }
        XCTAssertEqual(admissions, 0)
        XCTAssertTrue(service.calls.isEmpty)
        XCTAssertEqual(model.phase, .idle)
        XCTAssertNil(model.notice)
    }

    func testCancelledSecondEntryCannotRetireCurrentOperation() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let first = Task { try await model.onCreate() }
        defer { service.failAll(); first.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        let second = Task { try await model.onNotNow() }
        second.cancel()
        await expectFailure { try await second.value }
        XCTAssertEqual(model.phase, .running)
        XCTAssertEqual(service.calls.count, 1)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await first.value
        XCTAssertEqual(service.activeCount, 0)
        XCTAssertTrue(model.dismiss)
    }

    func testOverlappingCreatesHaveOnlyOneOriginalServiceCall() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let first = Task { try await model.onCreate() }
        defer { service.failAll(); first.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        try await model.onCreate()
        XCTAssertEqual(service.calls.count, 1)
        XCTAssertEqual(service.activeCount, 1)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await first.value
        XCTAssertEqual(service.activeCount, 0)
    }

    func testCreateBlocksNotNowUntilAndAfterReturn() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        try await model.onNotNow()
        XCTAssertEqual(service.calls.map(\.kind), ["create"])
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        try await model.onNotNow()
        XCTAssertEqual(service.calls.map(\.kind), ["create"])
        XCTAssertEqual(service.activeCount, 0)
    }

    func testNotNowBlocksCreateWhileOriginalSetIsPending() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onNotNow() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        try await model.onCreate()
        XCTAssertEqual(service.calls.map(\.kind), ["widgets"])
        XCTAssertTrue(service.finishWidgets())
        try await task.value
        XCTAssertEqual(service.activeCount, 0)
    }

    func testOptionIsFrozenBeforeSuspension() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        model.selectedOption = .object(.collection)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        model.selectedOption = .object(.page)
        XCTAssertEqual(service.calls.first?.option, "collection")
        XCTAssertEqual(model.admittedOption, .object(.collection))
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(service.activeCount, 0)
    }

    func testRetainedOperationInheritsActualCallerTaskLocal() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task {
            try await HomepageCreationTestContext.$value.withValue("actual-caller-context") {
                try await model.onCreate()
            }
        }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertEqual(service.calls.first?.context, "actual-caller-context")
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(service.activeCount, 0)
    }

    func testCancellingAwaitingCallerDoesNotCancelAdmittedService() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        task.cancel()
        XCTAssertEqual(service.activeCount, 1)
        XCTAssertEqual(model.phase, .running)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(service.cancellationAtReturn, [false])
        XCTAssertEqual(service.activeCount, 0)
        XCTAssertEqual(model.phase, .returned)
    }

    func testRetirementRetainsReturnButSuppressesFinishAndDismiss() async throws {
        let service = HomepageCreationServiceProbe()
        var finishes = 0
        var settlement: HomepagePickerResult?
        let model = makeModel(service, workflow: workflow(settle: { settlement = $0 })) { _ in finishes += 1 }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        model.presentationDidDisappear()
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(finishes, 0)
        XCTAssertNotNil(model.actualResult)
        XCTAssertNotNil(settlement)
        XCTAssertEqual(model.notice, .completionUnavailable)
        XCTAssertFalse(model.dismiss)
        XCTAssertEqual(service.cancellationAtReturn, [false])
        XCTAssertEqual(service.activeCount, 0)
    }

    func testWorkflowCanRejectWithoutOriginalMutation() async {
        let service = HomepageCreationServiceProbe()
        var admissions = 0
        let model = makeModel(service, workflow: workflow(
            canAdmit: { false },
            admit: { admissions += 1; return true }
        ))
        await expectFailure { try await model.onCreate() }
        XCTAssertEqual(admissions, 0)
        XCTAssertTrue(service.calls.isEmpty)
        XCTAssertEqual(model.notice, .contextChanged)
    }

    func testFinalSynchronousAdmissionCanRejectChangedContext() async {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service, workflow: workflow(admit: { false }))
        await expectFailure { try await model.onCreate() }
        XCTAssertEqual(model.phase, .idle)
        XCTAssertTrue(service.calls.isEmpty)
        XCTAssertNil(model.admittedOption)
    }

    func testOriginalThrownCreateRemainsUncertainAndRetainsDraft() async {
        let service = HomepageCreationServiceProbe()
        var uncertainSettlements = 0
        let model = makeModel(service, workflow: workflow(settle: {
            if $0 == nil { uncertainSettlements += 1 }
        }))
        model.selectedOption = .object(.page)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.failCreate(HomepageCreationProbeError.failed))
        await expectFailure { try await task.value }
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(model.notice, .uncertain)
        XCTAssertEqual(model.selectedOption, .object(.page))
        XCTAssertEqual(uncertainSettlements, 1)
        XCTAssertNil(model.actualResult)
        XCTAssertFalse(model.canSubmit)
        XCTAssertTrue(model.canClose)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testCancellationErrorFromServiceIsNotRollbackOrDrainProof() async {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.failCreate(CancellationError()))
        await expectFailure { try await task.value }
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(model.notice, .uncertain)
        XCTAssertFalse(model.dismiss)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testUncertainCreateCannotRetryOrWriteWidgets() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.failCreate(HomepageCreationProbeError.failed))
        await expectFailure { try await task.value }
        try await model.onCreate()
        try await model.onNotNow()
        XCTAssertEqual(service.calls.map(\.kind), ["create"])
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testUncertainWidgetsCannotCreateOrRetryWidgets() async throws {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        let task = Task { try await model.onNotNow() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.failWidgets())
        await expectFailure { try await task.value }
        try await model.onCreate()
        try await model.onNotNow()
        XCTAssertEqual(service.calls.map(\.kind), ["widgets"])
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testUncertaintyCloseDoesNotSendFakeLaterOrAnotherWrite() async {
        let service = HomepageCreationServiceProbe()
        var closes = 0
        var finishes = 0
        let model = makeModel(service, workflow: workflow(close: { closes += 1 })) { _ in finishes += 1 }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.failCreate(HomepageCreationProbeError.failed))
        await expectFailure { try await task.value }
        model.closeWithoutChangingHomepage()
        XCTAssertEqual(closes, 1)
        XCTAssertEqual(finishes, 0)
        XCTAssertTrue(model.dismiss)
        XCTAssertEqual(service.calls.map(\.kind), ["create"])
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testCloseCannotCancelPendingService() async throws {
        let service = HomepageCreationServiceProbe()
        var closes = 0
        let model = makeModel(service, workflow: workflow(close: { closes += 1 }))
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        model.closeWithoutChangingHomepage()
        XCTAssertEqual(closes, 0)
        XCTAssertFalse(model.dismiss)
        XCTAssertEqual(service.activeCount, 1)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(service.cancellationAtReturn, [false])
        XCTAssertEqual(service.activeCount, 0)
    }

    func testKnownReturnSurvivesThrowingCompletionWithoutRecreation() async throws {
        let service = HomepageCreationServiceProbe()
        var finishes = 0
        let model = makeModel(service) { _ in
            finishes += 1
            throw HomepageCreationProbeError.failed
        }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        await expectFailure { try await task.value }
        XCTAssertNotNil(model.actualResult)
        XCTAssertEqual(model.phase, .returned)
        XCTAssertEqual(model.notice, .completionUnavailable)
        try await model.onCreate()
        try await model.onNotNow()
        XCTAssertEqual(service.calls.count, 1)
        XCTAssertEqual(finishes, 1)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testWrongSpaceReturnIsRetainedWithoutNavigation() async {
        await checkRejectedReturn(.object(details: details(space: "space-B")))
    }

    func testEmptyObjectIDReturnIsRetainedWithoutNavigation() async {
        await checkRejectedReturn(.object(details: details(id: "")))
    }

    func testWidgetsReturnFromObjectCreationIsNotObjectSuccess() async {
        await checkRejectedReturn(.widgets)
    }

    func testRawSpaceIdentityIsNotUnicodeNormalizedForPublication() async {
        let service = HomepageCreationServiceProbe()
        var finishes = 0
        let model = HomepageCreatePickerViewModel(spaceId: "s-e\u{301}", service: service) { _ in finishes += 1 }
        model.presentationDidAppear()
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.finishCreate(.object(details: details(space: "s-\u{e9}"))))
        await expectFailure { try await task.value }
        XCTAssertEqual(finishes, 0)
        XCTAssertEqual(model.notice, .unexpectedResult)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testCurrentWorkflowLossSuppressesPublicationAfterKnownReturn() async throws {
        let service = HomepageCreationServiceProbe()
        var current = true
        var finishes = 0
        let model = makeModel(service, workflow: workflow(canPublish: { current })) { _ in finishes += 1 }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        current = false
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        XCTAssertEqual(finishes, 0)
        XCTAssertNotNil(model.actualResult)
        XCTAssertFalse(model.dismiss)
        XCTAssertEqual(model.notice, .completionUnavailable)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testRetiredPickerCannotReappearAndStartAnotherMutation() async {
        let service = HomepageCreationServiceProbe()
        let model = makeModel(service)
        model.presentationDidDisappear()
        model.presentationDidAppear()
        XCTAssertFalse(model.isVisible)
        await expectFailure { try await model.onCreate() }
        XCTAssertTrue(service.calls.isEmpty)
    }

    func testSettlementPrecedesOriginalCompletionAndCompletionIsOnce() async throws {
        let service = HomepageCreationServiceProbe()
        var events: [String] = []
        let model = makeModel(service, workflow: workflow(settle: { result in
            XCTAssertNotNil(result)
            events.append("original-return")
        })) { _ in events.append("completion") }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(events.isEmpty)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        try await model.onCreate()
        XCTAssertEqual(events, ["original-return", "completion"])
        XCTAssertTrue(model.dismiss)
        XCTAssertEqual(service.activeCount, 0)
    }

    func testRetirementDuringCompletionDoesNotDismissReplacement() async throws {
        let service = HomepageCreationServiceProbe()
        var completionEntered = false
        var resumeCompletion: CheckedContinuation<Void, Never>?
        let model = makeModel(service) { _ in
            completionEntered = true
            await withCheckedContinuation { resumeCompletion = $0 }
        }
        let task = Task { try await model.onCreate() }
        defer { resumeCompletion?.resume(); resumeCompletion = nil; service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        guard await waitFor({ completionEntered }) else { return }
        XCTAssertNotNil(model.actualResult)
        model.presentationDidDisappear()
        let continuation = resumeCompletion
        resumeCompletion = nil
        continuation?.resume()
        try await task.value
        XCTAssertFalse(model.dismiss)
        XCTAssertEqual(model.notice, .completionUnavailable)
        XCTAssertEqual(service.activeCount, 0)
    }


    func testPartialCreationRetainsObjectWithoutSuccessOrRecreation() async throws {
        let service = HomepageCreationServiceProbe()
        var events: [String] = []
        var retained: HomepageCreationFailure?
        var flow = workflow(settle: { result in
            XCTAssertNil(result)
            events.append("settle")
        })
        flow.didRetainCreation = { failure in retained = failure; events.append("retain") }
        let model = makeModel(service, workflow: flow) { _ in XCTFail("Partial creation must not finish") }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        let failure = HomepageCreationFailure(
            spaceId: "space-A", createdObject: details(), underlyingError: HomepageCreationProbeError.failed
        )
        XCTAssertTrue(service.failCreate(failure))
        await expectFailure { try await task.value }
        XCTAssertEqual(model.creationFailure?.createdObject, failure.createdObject)
        XCTAssertEqual(retained?.createdObject, failure.createdObject)
        XCTAssertEqual(events, ["retain", "settle"])
        XCTAssertNil(model.actualResult)
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(model.notice, .homepageUnconfirmed)
        XCTAssertFalse(model.dismiss)
        XCTAssertFalse(model.canSubmit)
        try await model.onCreate()
        try await model.onNotNow()
        XCTAssertEqual(service.calls.map(\.kind), ["create"])
        XCTAssertEqual(service.activeCount, 0)
    }

    func testPartialCreationSurvivesOriginalPickerRetirement() async {
        let service = HomepageCreationServiceProbe()
        var retained: HomepageCreationFailure?
        var flow = workflow()
        flow.didRetainCreation = { retained = $0 }
        let model = makeModel(service, workflow: flow) { _ in XCTFail("Retired picker cannot finish") }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        model.presentationDidDisappear()
        let failure = HomepageCreationFailure(
            spaceId: "space-A", createdObject: details(), underlyingError: CancellationError()
        )
        XCTAssertTrue(service.failCreate(failure))
        await expectFailure { try await task.value }
        XCTAssertEqual(retained?.createdObject, failure.createdObject)
        XCTAssertEqual(model.creationFailure?.createdObject, failure.createdObject)
        XCTAssertNil(model.actualResult)
        XCTAssertFalse(model.dismiss)
        XCTAssertFalse(model.canSubmit)
        XCTAssertEqual(service.cancellationAtReturn, [false])
        XCTAssertEqual(service.activeCount, 0)
    }

    func testPartialCreationRejectsWrongEmptyOrNormalizedScope() async {
        let decomposed = "space-e\u{301}"
        let cases: [(String, String, ObjectDetails)] = [
            ("space-A", "wrong-request", details()),
            ("space-A", "space-A", details(space: "wrong-object-space")),
            ("space-A", "space-A", details(id: "")),
            (decomposed, "space-\u{e9}", details(space: decomposed)),
            (decomposed, decomposed, details(space: "space-\u{e9}"))
        ]
        for (space, requestSpace, object) in cases {
            let service = HomepageCreationServiceProbe()
            let model = HomepageCreatePickerViewModel(spaceId: space, service: service) { _ in
                XCTFail("Unqualified partial return must not navigate")
            }
            model.presentationDidAppear()
            let task = Task { try await model.onCreate() }
            defer { service.failAll(); task.cancel() }
            guard await waitFor({ service.calls.count == 1 }) else { return }
            XCTAssertTrue(service.failCreate(HomepageCreationFailure(
                spaceId: requestSpace, createdObject: object, underlyingError: HomepageCreationProbeError.failed
            )))
            await expectFailure { try await task.value }
            XCTAssertEqual(model.creationFailure?.createdObject, object)
            XCTAssertEqual(model.notice, .unexpectedResult)
            XCTAssertEqual(model.phase, .uncertain)
            XCTAssertNil(model.actualResult)
            XCTAssertFalse(model.dismiss)
            XCTAssertFalse(model.canSubmit)
            XCTAssertEqual(service.activeCount, 0)
        }
    }

    // These fixtures use the actual production VM and original service protocol.
    // Continuations control responses only; no replacement producer is installed.
    private func makeModel(
        _ service: HomepageCreationServiceProbe,
        workflow: HomepageCreatePickerWorkflow? = nil,
        finish: @escaping (HomepagePickerResult) async throws -> Void = { _ in }
    ) -> HomepageCreatePickerViewModel {
        let model = HomepageCreatePickerViewModel(
            spaceId: "space-A", service: service, workflow: workflow, onFinish: finish
        )
        model.presentationDidAppear()
        return model
    }

    private func workflow(
        canAdmit: @escaping () -> Bool = { true },
        admit: @escaping () -> Bool = { true },
        canPublish: @escaping () -> Bool = { true },
        settle: @escaping (HomepagePickerResult?) -> Void = { _ in },
        close: @escaping () -> Void = {}
    ) -> HomepageCreatePickerWorkflow {
        HomepageCreatePickerWorkflow(
            canAdmit: canAdmit, admit: admit, canPublish: canPublish, didSettle: settle, close: close
        )
    }

    private func details(id: String = "created-home", space: String = "space-A") -> ObjectDetails {
        ObjectDetails(id: id, values: ["spaceId": Google_Protobuf_Value(stringValue: space)])
    }

    private func checkOriginalChoice(_ option: HomepagePickerOption) async throws {
        let service = HomepageCreationServiceProbe()
        var actual: HomepagePickerResult?
        let model = makeModel(service) { actual = $0 }
        model.selectedOption = option
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertEqual(service.calls.first?.kind, "create")
        XCTAssertEqual(service.calls.first?.space, "space-A")
        XCTAssertEqual(service.calls.first?.option, option.id)
        XCTAssertEqual(model.phase, .running)
        XCTAssertFalse(model.canSubmit)
        XCTAssertTrue(service.finishCreate(.object(details: details())))
        try await task.value
        guard case .homepageSet(.object(let returned)) = actual else {
            return XCTFail("Actual original typed result missing")
        }
        XCTAssertEqual(returned.id, "created-home")
        XCTAssertEqual(returned.spaceId, "space-A")
        XCTAssertTrue(model.dismiss)
        XCTAssertEqual(service.calls.count, 1)
        XCTAssertEqual(service.activeCount, 0)
    }

    private func checkRejectedReturn(_ value: HomepageValue) async {
        let service = HomepageCreationServiceProbe()
        var finishes = 0
        let model = makeModel(service) { _ in finishes += 1 }
        let task = Task { try await model.onCreate() }
        defer { service.failAll(); task.cancel() }
        guard await waitFor({ service.calls.count == 1 }) else { return }
        XCTAssertTrue(service.finishCreate(value))
        await expectFailure { try await task.value }
        XCTAssertEqual(finishes, 0)
        XCTAssertNotNil(model.actualResult)
        XCTAssertEqual(model.phase, .returned)
        XCTAssertEqual(model.notice, .unexpectedResult)
        XCTAssertFalse(model.dismiss)
        XCTAssertFalse(model.canSubmit)
        XCTAssertEqual(service.activeCount, 0)
    }

    private func expectFailure(
        file: StaticString = #filePath, line: UInt = #line,
        _ body: () async throws -> Void
    ) async {
        do { try await body(); XCTFail("Expected failure", file: file, line: line) }
        catch {}
    }

    @discardableResult
    private func waitFor(
        file: StaticString = #filePath, line: UInt = #line,
        _ condition: () -> Bool
    ) async -> Bool {
        for _ in 0..<5_000 {
            if condition() { return true }
            await Task.yield()
        }
        XCTFail("Controlled boundary was not reached", file: file, line: line)
        return false
    }
}

private enum HomepageCreationProbeError: Error { case failed }
private enum HomepageCreationTestContext {
    @TaskLocal static var value: String?
}

private final class HomepageCreationServiceProbe: HomepagePickerServiceProtocol, @unchecked Sendable {
    struct Call {
        let kind: String
        let space: String
        let option: String?
        let context: String?
    }
    private let lock = NSLock()
    private var recorded: [Call] = []
    private var creates: [CheckedContinuation<HomepageValue, Error>] = []
    private var widgets: [CheckedContinuation<Void, Error>] = []
    private var returnedCancellation: [Bool] = []

    var calls: [Call] { locked { recorded } }
    var activeCount: Int { locked { creates.count + widgets.count } }
    var cancellationAtReturn: [Bool] { locked { returnedCancellation } }

    func createHomepage(spaceId: String, option: HomepagePickerOption) async throws -> HomepageValue {
        do {
            let result: HomepageValue = try await withCheckedThrowingContinuation { continuation in
                locked {
                    recorded.append(Call(kind: "create", space: spaceId, option: option.id,
                                         context: HomepageCreationTestContext.value))
                    creates.append(continuation)
                }
            }
            locked { returnedCancellation.append(Task.isCancelled) }
            return result
        } catch {
            locked { returnedCancellation.append(Task.isCancelled) }
            throw error
        }
    }

    func setHomepage(spaceId: String, homepage: SpaceHomepage) async throws {
        XCTAssertEqual(homepage, .widgets)
        do {
            try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
                locked {
                    recorded.append(Call(kind: "widgets", space: spaceId, option: nil,
                                         context: HomepageCreationTestContext.value))
                    widgets.append(continuation)
                }
            }
            locked { returnedCancellation.append(Task.isCancelled) }
        } catch {
            locked { returnedCancellation.append(Task.isCancelled) }
            throw error
        }
    }

    @discardableResult
    func finishCreate(_ value: HomepageValue) -> Bool {
        let continuation = locked { creates.isEmpty ? nil : creates.removeFirst() }
        continuation?.resume(returning: value)
        return continuation != nil
    }

    @discardableResult
    func failCreate(_ error: Error) -> Bool {
        let continuation = locked { creates.isEmpty ? nil : creates.removeFirst() }
        continuation?.resume(throwing: error)
        return continuation != nil
    }

    @discardableResult
    func finishWidgets() -> Bool {
        let continuation = locked { widgets.isEmpty ? nil : widgets.removeFirst() }
        continuation?.resume()
        return continuation != nil
    }

    @discardableResult
    func failWidgets() -> Bool {
        let continuation = locked { widgets.isEmpty ? nil : widgets.removeFirst() }
        continuation?.resume(throwing: HomepageCreationProbeError.failed)
        return continuation != nil
    }

    func failAll() {
        while failCreate(HomepageCreationProbeError.failed) {}
        while failWidgets() {}
    }

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}
