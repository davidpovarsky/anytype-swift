import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Actual rendered-action/controller boundary with held reads and joined Tasks.
/// No native owner, Workspace/provider clone or runtime acceptance is manufactured.
@MainActor
final class PinkhaResearchSourceStudyQuestionLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias Consumer = PinkhaResearchSourceStudyQuestionsController
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "בְּרֵאשִׁית e\u{0301} 📖",
                        group: String = "סוגיה") throws -> PinkhaCollectedSource {
        let reference = "Genesis 1:1"
        let context = edition.map {
            TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "installation-\(index)",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        var association = TorahAssociationItem(id: "original-\(index)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: reference, canonicalKey: reference,
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": "opaque-\(index)"]
        association.unknownFields = ["future-item": .object(["kept": .bool(true), "value": .number(42)])]
        let transfer = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: reference,
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded display title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"provider-\(index)\"}", retrievedAt: date,
            sourceContext: context) : nil
        return try .init(id: id, association: association, excerpt: transfer,
            permitsExcerptRetention: saved, group: group, collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], group: String = "סוגיה",
                       space: String = "space", object: String = "document",
                       generation: UUID = UUID()) throws -> Study.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: generation)
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private func changed(_ source: PinkhaCollectedSource, path: [String], value: Any) throws
        -> PinkhaCollectedSource {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(source)) as? [String: Any])
        try set(value, at: path, in: &object)
        return try JSONDecoder().decode(PinkhaCollectedSource.self,
            from: JSONSerialization.data(withJSONObject: object))
    }

    private func set(_ value: Any, at path: [String], in object: inout [String: Any]) throws {
        let key = try XCTUnwrap(path.first)
        if path.count == 1 {
            XCTAssertNotNil(object[key], "Mutate an actual encoded original field")
            object[key] = value
        } else {
            var child = try XCTUnwrap(object[key] as? [String: Any])
            try set(value, at: Array(path.dropFirst()), in: &child)
            object[key] = child
        }
    }


    @MainActor
    private final class Gate {
        private(set) var entered = false
        private var pending: CheckedContinuation<Void, Error>?
        private var outcome: Result<Void, Error>?

        func read() async throws {
            precondition(!entered)
            entered = true
            if let outcome { return try outcome.get() }
            try await withCheckedThrowingContinuation { pending = $0 }
        }

        func finish(_ result: Result<Void, Error> = .success(())) {
            guard outcome == nil else { return }
            outcome = result
            let continuation = pending
            pending = nil
            continuation?.resume(with: result)
        }
    }

    @MainActor
    private final class Harness {
        let accepted: Study.Input
        let oldCard: Parent.Presentation
        var current: Study.Input?
        var parent: Parent
        var live = true
        var snapshotFailure: Error?
        var questionFailure: Error?
        var restoreFailure: Error?
        var gates: [Gate] = []
        var reads: [Study.Input] = []
        var queriedSources: [PinkhaCollectedSource] = []
        var restoredCards: [UUID] = []
        var restoreCalls = 0
        var retireCardCalls = 0
        var restorationFailures: [Error] = []
        private(set) var controller: Consumer!

        init(input: Study.Input, originIndex: Int = 0) throws {
            accepted = input
            current = input
            var state = Parent()
            let first = state.begin(try Study(input: input))
            _ = try state.complete(first, current: input)
            for _ in 0..<originIndex {
                let card = try XCTUnwrap(state.presentation)
                let next = try XCTUnwrap(state.move(.next, from: card.id))
                _ = try state.complete(next, current: input)
            }
            oldCard = try XCTUnwrap(state.presentation)
            parent = state
            controller = Consumer(boundary: .init(
                validateCard: { [weak self] study, card in
                    guard let self, live, parent.study?.input == study.input,
                          parent.isCurrent(presentationID: card.id, sourceID: card.source.id) else {
                        throw CancellationError()
                    }
                    if let snapshotFailure { throw snapshotFailure }
                },
                retireCard: { [weak self] presentationID, sourceID in
                    guard let self, live,
                          parent.isCurrent(presentationID: presentationID, sourceID: sourceID) else { return false }
                    retireCardCalls += 1
                    parent.discard()
                    return true
                },
                validateSnapshot: { [weak self] input in
                    guard let self, live else { throw CancellationError() }
                    if let snapshotFailure { throw snapshotFailure }
                    guard let current, current.sourceSnapshotID == input.sourceSnapshotID else {
                        throw PinkhaResearchError.missingItem
                    }
                    try input.validateScope(spaceID: current.spaceID,
                        objectID: current.objectID, group: current.group)
                },
                read: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    reads.append(input)
                    if !gates.isEmpty { try await gates.removeFirst().read() }
                },
                currentInput: { [weak self] in
                    guard let self, live, let current else { throw PinkhaResearchError.missingItem }
                    return current
                },
                validateQuestionsSource: { [weak self] source in
                    guard let self, live else { throw CancellationError() }
                    if let questionFailure { throw questionFailure }
                    queriedSources.append(source)
                },
                restore: { [weak self] origin, input in
                    guard let self, live else { throw CancellationError() }
                    restoreCalls += 1
                    XCTAssertTrue(controller.handoff?.isConsumed == true)
                    if let restoreFailure { throw restoreFailure }
                    let request = try parent.beginQuestionReturn(origin, current: input)
                    guard try parent.complete(request, current: input),
                          let card = parent.presentation else { throw CancellationError() }
                    restoredCards.append(card.id)
                },
                restorationFailed: { [weak self] error in
                    self?.restorationFailures.append(error)
                    self?.parent.discard(error: error)
                }))
            _ = controller.parentDidAppear()
        }

        func action() throws -> PinkhaResearchSourceStudyQuestionAction {
            let study = try XCTUnwrap(parent.study)
            let card = try XCTUnwrap(parent.presentation)
            return controller.action(study: study, presentation: card,
                                     parentIsCurrent: { [weak self] in self?.live == true })
        }

        func moveNext() throws -> UUID {
            let card = try XCTUnwrap(parent.presentation)
            let request = try XCTUnwrap(parent.move(.next, from: card.id))
            _ = try parent.complete(request, current: accepted)
            return try XCTUnwrap(parent.presentation?.id)
        }

        func close() {
            live = false
            parent.discard()
            controller.retire()
        }

        func replaceWhileReadIsHeld() throws -> UUID {
            live = false
            controller.retire()
            let request = parent.begin(try Study(input: accepted))
            _ = try parent.complete(request, current: accepted)
            return try XCTUnwrap(parent.presentation?.id)
        }
    }

    private func harness(_ captures: [PinkhaCollectedSource], originIndex: Int = 0) throws -> Harness {
        try Harness(input: input(captures), originIndex: originIndex)
    }

    private func waitForRead(_ gate: Gate, file: StaticString = #filePath, line: UInt = #line) async {
        for _ in 0..<2_000 {
            if gate.entered { return }
            await Task.yield()
        }
        XCTFail("The actual consumer read did not reach its controlled boundary", file: file, line: line)
    }

    private func present(_ h: Harness) async throws -> PinkhaResearchSourceStudyQuestionHandoff.Child {
        let action = try h.action()
        let pending = try XCTUnwrap(action.invoke())
        await pending.value
        return try XCTUnwrap(h.controller.presentedChild)
    }

    func testRenderedProductionActionRetiresCardBeforeAwaitAndPublishesOnlyAfterRead() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures, originIndex: 1)
        let action = try h.action()
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        XCTAssertNil(h.parent.presentation)
        XCTAssertNil(h.parent.study)
        XCTAssertEqual(h.retireCardCalls, 1)
        XCTAssertNil(h.controller.presentedChild)
        await waitForRead(gate)
        XCTAssertTrue(h.controller.handoff?.isLoading == true)
        XCTAssertTrue(h.queriedSources.isEmpty)
        gate.finish()
        await pending.value
        let child = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(try bytes(child.source), try bytes(captures[2]))
        XCTAssertEqual(h.reads, [h.accepted])
        XCTAssertEqual(h.queriedSources.map(\.id), [captures[2].id])
        XCTAssertEqual(h.retireCardCalls, 1)
        XCTAssertTrue(h.restoredCards.isEmpty)
    }

    func testSavedButtonActionCannotAdmitAfterTheRenderedCardMoves() async throws {
        let h = try harness([source(0), source(1)])
        let retained = try h.action()
        let newCardID = try h.moveNext()
        XCTAssertNil(retained.invoke())
        XCTAssertEqual(h.parent.presentation?.id, newCardID)
        XCTAssertEqual(h.retireCardCalls, 0)
        XCTAssertTrue(h.reads.isEmpty)
        let current = try h.action()
        let pending = try XCTUnwrap(current.invoke())
        await pending.value
        XCTAssertNotNil(h.controller.presentedChild)
        XCTAssertEqual(h.retireCardCalls, 1)
    }

    func testCapturedActionCannotCrossActualCloseAndAnotherLiveStudy() throws {
        let captures = try [source(0), source(1)]
        let old = try harness(captures)
        let retained = try old.action()
        old.close()
        let reopened = try harness(captures)
        let currentID = reopened.parent.presentation?.id
        XCTAssertNil(retained.invoke())
        XCTAssertEqual(reopened.parent.presentation?.id, currentID)
        XCTAssertTrue(old.reads.isEmpty)
        XCTAssertTrue(reopened.reads.isEmpty)
        XCTAssertEqual(old.retireCardCalls, 0)
        XCTAssertEqual(reopened.retireCardCalls, 0)
    }

    func testPreAdmissionVisitDepartureCannotBeRepairedBySamplingANewAppearance() throws {
        let h = try harness([source(0)])
        let retained = try h.action()
        XCTAssertFalse(h.controller.parentDidDisappear())
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertNil(retained.invoke())
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertEqual(h.retireCardCalls, 0)
    }

    func testRepeatedRenderedActionCannotCreateOverlappingQuestionReaders() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        XCTAssertNil(action.invoke())
        await waitForRead(gate)
        XCTAssertNil(action.invoke())
        XCTAssertEqual(h.retireCardCalls, 1)
        gate.finish()
        await pending.value
        let childID = h.controller.presentedChild?.id
        XCTAssertNil(action.invoke())
        XCTAssertEqual(h.controller.presentedChild?.id, childID)
        XCTAssertEqual(h.reads.count, 1)
    }

    func testAlreadyCancelledCallerCannotConsumeTheCurrentCard() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let oldID = h.parent.presentation?.id
        let caller = Task { @MainActor in action.invoke() != nil }
        caller.cancel()
        let admitted = await caller.value
        XCTAssertFalse(admitted)
        XCTAssertEqual(h.parent.presentation?.id, oldID)
        XCTAssertEqual(h.retireCardCalls, 0)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertNil(h.controller.handoff)
    }

    func testOriginalOwnerDenialBeforeAdmissionDoesNotStartARead() throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let oldID = h.parent.presentation?.id
        h.snapshotFailure = TorahRelatedDocumentsAccessError.denied
        XCTAssertNil(action.invoke())
        XCTAssertEqual(h.parent.presentation?.id, oldID)
        XCTAssertEqual(h.retireCardCalls, 0)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertNil(h.controller.handoff)
    }

    func testOnlyActualMatchingChildDismissalStartsOneReturnRead() async throws {
        let h = try harness([source(0), source(1)])
        let child = try await present(h)
        XCTAssertNil(h.controller.childDidDismiss(UUID()))
        h.controller.hideChild(child.id)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertEqual(h.controller.handoff?.child?.id, child.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.controller.retryReturn())
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCard.id)
        XCTAssertEqual(h.parent.presentation?.source.id, h.oldCard.source.id)
    }

    func testMatchingDismissalCannotManufactureCoveredParentVisibility() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        XCTAssertTrue(h.controller.parentDidDisappear())
        h.controller.hideChild(child.id)
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertFalse(h.controller.parentIsVisible)
        XCTAssertNil(h.parent.presentation)
        let pending = try XCTUnwrap(h.controller.parentDidAppear())
        await pending.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertNotNil(h.parent.presentation)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testActualParentAppearanceBeforeDismissalStillCannotResumeEarly() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        XCTAssertTrue(h.controller.parentDidDisappear())
        XCTAssertNil(h.controller.parentDidAppear())
        h.controller.hideChild(child.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.parent.presentation)
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testQuestionReloadReturnsThroughNewInputAndNewStudyAtTheOriginalUUID() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures, originIndex: 1)
        let child = try await present(h)
        let newer = try input(captures)
        h.current = newer
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        XCTAssertEqual(h.reads.last, newer)
        XCTAssertNil(h.parent.presentation)
        gate.finish()
        await pending.value
        XCTAssertEqual(h.parent.study?.input, newer)
        XCTAssertEqual(h.parent.presentation?.source.id, captures[2].id)
        XCTAssertEqual(h.parent.presentation?.index, 1)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCard.id)
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertThrowsError(try Study(input: h.accepted).validate(newer))
    }

    func testReloadChangingAgainDuringTheReturnReadCannotPublishACard() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let child = try await present(h)
        let beforeRead = try input(captures)
        let afterRead = try input(captures)
        h.current = beforeRead
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        h.current = afterRead
        gate.finish()
        await pending.value
        XCTAssertNil(h.parent.presentation)
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertTrue(h.controller.canRetryReturn)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testHiddenSourcePayloadOrOrderChangeRefusesReturnWithoutNativeDispatch() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let hidden = try changed(captures[1],
            path: ["association", "customMetadata", "future-metadata"], value: "changed")
        let variants = [[captures[0], hidden, captures[2]], [captures[2], captures[1], captures[0]],
                        [captures[0], captures[2]]]
        for variant in variants {
            let h = try harness(captures)
            let child = try await present(h)
            h.current = try input(variant)
            let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
            await pending.value
            XCTAssertNil(h.parent.presentation)
            XCTAssertEqual(h.restoreCalls, 0)
            XCTAssertTrue(h.controller.canRetryReturn)
            XCTAssertNotNil(h.controller.handoff?.error)
            XCTAssertEqual(h.reads.count, 1, "Refuse changed full group before another original read")
        }
    }

    func testOriginalQuestionInputFailureIsUnavailableRatherThanAnEmptyChild() async throws {
        let h = try harness([source(0)])
        h.questionFailure = PinkhaResearchError.missingItem
        let pending = try XCTUnwrap(try h.action().invoke())
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.controller.handoff?.child)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertTrue(h.queriedSources.isEmpty)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.parent.presentation)
    }

    func testRetiredParentFencesUncooperativeEntrySuccessAndError() async throws {
        for fails in [false, true] {
            let h = try harness([source(0)])
            let gate = Gate()
            h.gates = [gate]
            let pending = try XCTUnwrap(try h.action().invoke())
            await waitForRead(gate)
            let replacement = try h.replaceWhileReadIsHeld()
            gate.finish(fails ? .failure(URLError(.timedOut)) : .success(()))
            await pending.value
            XCTAssertEqual(h.parent.presentation?.id, replacement)
            XCTAssertNil(h.controller.presentedChild)
            XCTAssertEqual(h.restoreCalls, 0)
            XCTAssertTrue(h.queriedSources.isEmpty)
            XCTAssertTrue(h.restorationFailures.isEmpty)
        }
    }

    func testRetiredParentFencesUncooperativeReturnSuccessAndError() async throws {
        for fails in [false, true] {
            let h = try harness([source(0)])
            let child = try await present(h)
            let gate = Gate()
            h.gates = [gate]
            let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
            await waitForRead(gate)
            let replacement = try h.replaceWhileReadIsHeld()
            gate.finish(fails ? .failure(URLError(.cannotConnectToHost)) : .success(()))
            await pending.value
            XCTAssertEqual(h.parent.presentation?.id, replacement)
            XCTAssertEqual(h.restoreCalls, 0)
            XCTAssertTrue(h.restorationFailures.isEmpty)
        }
    }

    func testReturnFailureRequiresExplicitFreshRetryNotRepeatedLifecycleCallbacks() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let gate = Gate()
        h.gates = [gate]
        let first = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        gate.finish(.failure(URLError(.timedOut)))
        await first.value
        XCTAssertEqual((h.controller.handoff?.error as? URLError)?.code, .timedOut)
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNil(h.parent.presentation)
        let retry = try XCTUnwrap(h.controller.retryReturn())
        await retry.value
        XCTAssertEqual(h.reads.count, 3)
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertNotNil(h.parent.presentation)
        XCTAssertNil(h.controller.retryReturn())
    }

    func testCancelledReadCannotPublishUntilTheHeldBoundaryActuallyReturns() async throws {
        let h = try harness([source(0)])
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        pending.cancel()
        XCTAssertTrue(gate.entered)
        XCTAssertNil(h.controller.presentedChild)
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.parent.presentation)
        XCTAssertTrue(h.controller.handoff?.error is CancellationError)
        XCTAssertTrue(h.queriedSources.isEmpty)
    }

    func testParentDisappearanceDuringReturnRequiresVisibleExplicitRetry() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let gate = Gate()
        h.gates = [gate]
        let old = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        XCTAssertTrue(h.controller.parentDidDisappear())
        gate.finish()
        await old.value
        XCTAssertNil(h.parent.presentation)
        XCTAssertNil(h.controller.retryReturn())
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertTrue(h.controller.canRetryReturn)
        let current = try XCTUnwrap(h.controller.retryReturn())
        await current.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.reads.count, 3)
        XCTAssertNotNil(h.parent.presentation)
    }

    func testThrowingRestoreIsAlreadyConsumedAndCannotReplayTheCallback() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        h.restoreFailure = URLError(.unknown)
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.restorationFailures.count, 1)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertTrue(h.controller.handoff?.isConsumed == true)
        XCTAssertNil(h.controller.retryReturn())
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertNil(h.parent.presentation)
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testOriginalLocationDeparturePreventsQuestionDismissalFromRestoringStudy() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        // The unchanged original question route owns native dispatch. Its actual
        // parent departure is the only fact supplied to this read-only consumer.
        h.close()
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertNil(h.parent.presentation)
        XCTAssertTrue(h.controller.isRetired)
    }

    func testIncompleteReloadDoesNotInventSourceStateAndAllowsOnlyExplicitFreshReturn() async throws {
        let captures = try [source(0)]
        let h = try harness(captures)
        let child = try await present(h)
        h.current = nil
        let first = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await first.value
        XCTAssertNil(h.parent.presentation)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.controller.parentDidAppear())
        h.current = try input(captures)
        let retry = try XCTUnwrap(h.controller.retryReturn())
        await retry.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCard.id)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testRestoredCardKeepsOriginalNavigationAndRejectsTheOldRenderedAction() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let oldAction = try h.action()
        let entered = try XCTUnwrap(oldAction.invoke())
        await entered.value
        let child = try XCTUnwrap(h.controller.presentedChild)
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        let newCardID = try XCTUnwrap(h.parent.presentation?.id)
        XCTAssertNil(oldAction.invoke())
        XCTAssertEqual(h.parent.presentation?.id, newCardID)
        let next = try h.moveNext()
        XCTAssertNotEqual(next, newCardID)
        XCTAssertEqual(h.parent.presentation?.source.id, captures[1].id)
        let currentAction = try h.action()
        let enteredAgain = try XCTUnwrap(currentAction.invoke())
        await enteredAgain.value
        XCTAssertEqual(h.controller.presentedChild?.source.id, captures[1].id)
        XCTAssertEqual(h.retireCardCalls, 2)
        XCTAssertEqual(h.restoreCalls, 1)
    }
}
