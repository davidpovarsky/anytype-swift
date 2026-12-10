import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Actual rendered-action/controller boundary with held reads and joined Tasks.
/// No native owner, Workspace/provider clone or runtime acceptance is manufactured.
@MainActor
final class PinkhaResearchSourceStudyDocumentLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias Consumer = PinkhaResearchSourceStudyDocumentsController
    private typealias Entry = PinkhaResearchTopicDocumentsStudyEntry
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
        var restoreFailure: Error?
        var gates: [Gate] = []
        var reads: [Study.Input] = []
        var restoredCards: [UUID] = []
        var restoreCalls = 0
        var retireCardCalls = 0
        var nativeDepartures = 0
        var events: [String] = []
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
                    events.append("retire-card")
                    parent.discard()
                    return true
                },
                validateSnapshot: { [weak self] input in
                    guard let self, live else { throw CancellationError() }
                    if let snapshotFailure { throw snapshotFailure }
                    guard let current, current.sourceSnapshotID == input.sourceSnapshotID else {
                        throw PinkhaResearchError.missingItem
                    }
                    try input.validateScope(spaceID: current.spaceID, objectID: current.objectID, group: current.group)
                },
                read: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    events.append("read")
                    reads.append(input)
                    if !gates.isEmpty { try await gates.removeFirst().read() }
                },
                currentInput: { [weak self] in
                    guard let self, live, let current else { throw PinkhaResearchError.missingItem }
                    return current
                },
                restore: { [weak self] origin, input in
                    guard let self, live else { throw CancellationError() }
                    restoreCalls += 1
                    XCTAssertTrue(controller.handoff?.isConsumed == true)
                    events.append("restore")
                    if let restoreFailure { throw restoreFailure }
                    let request = try parent.beginDocumentReturn(origin, current: input)
                    guard try parent.complete(request, current: input),
                          let card = parent.presentation else { throw CancellationError() }
                    restoredCards.append(card.id)
                },
                restorationFailed: { [weak self] error in
                    self?.restorationFailures.append(error)
                    self?.parent.discard(error: error)
                },
                retireParentForNativeOpen: { [weak self] in
                    guard let self else { return }
                    XCTAssertTrue(controller.handoff?.isConsumed == true)
                    events.append("retire-for-native-open")
                    nativeDepartures += 1
                    live = false
                    parent.discard()
                    controller.retire()
                }))
            _ = controller.parentDidAppear()
        }

        func action() throws -> PinkhaResearchSourceStudyDocumentAction {
            controller.action(study: try XCTUnwrap(parent.study), presentation: try XCTUnwrap(parent.presentation),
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
        XCTFail("The actual consumer did not reach its controlled read", file: file, line: line)
    }

    private func present(_ h: Harness) async throws -> PinkhaResearchSourceStudyDocumentHandoff.Child {
        let action = try h.action()
        let pending = try XCTUnwrap(action.invoke())
        await pending.value
        return try XCTUnwrap(h.controller.presentedChild)
    }


    func testActualRenderedActionRetiresCardBeforeTheSuspendedFullGroupRead() async throws {
        let captures = try [source(0), source(1, saved: false), source(2, edition: "edition-B")]
        let h = try harness(captures, originIndex: 1)
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        XCTAssertNil(h.parent.presentation)
        XCTAssertNil(h.parent.study)
        XCTAssertEqual(h.retireCardCalls, 1)
        XCTAssertNil(h.controller.presentedChild)
        await waitForRead(gate)
        XCTAssertEqual(h.events, ["retire-card", "read"])
        XCTAssertTrue(h.controller.handoff?.isLoading == true)
        gate.finish()
        await pending.value
        let child = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(child.source.id, captures[2].id)
        XCTAssertEqual(try bytes(child.input.sources), try bytes(captures))
        XCTAssertEqual(h.reads, [h.accepted])
        XCTAssertEqual(h.controller.embeddedEntry?.sourceID, captures[2].id)
        XCTAssertEqual(h.controller.embeddedEntry?.input, h.accepted)
        XCTAssertTrue(h.restoredCards.isEmpty)
    }

    func testSavedActualButtonCannotRetireAReplacementCardBeforeAdmission() async throws {
        let h = try harness([source(0), source(1)])
        let saved = try h.action()
        let replacement = try h.moveNext()
        XCTAssertNil(saved.invoke())
        XCTAssertEqual(h.parent.presentation?.id, replacement)
        XCTAssertEqual(h.retireCardCalls, 0)
        XCTAssertTrue(h.restorationFailures.isEmpty)
        XCTAssertTrue(h.reads.isEmpty)
        let current = try h.action()
        let pending = try XCTUnwrap(current.invoke())
        await pending.value
        XCTAssertEqual(h.controller.presentedChild?.source.id, h.accepted.sources[1].id)
        XCTAssertEqual(h.retireCardCalls, 1)
    }

    func testSavedActualActionCannotCrossCloseAndReopenedStudy() throws {
        let captures = try [source(0), source(1)]
        let old = try harness(captures)
        let saved = try old.action()
        old.close()
        let reopened = try harness(captures)
        let newID = reopened.parent.presentation?.id
        XCTAssertNil(saved.invoke())
        XCTAssertEqual(reopened.parent.presentation?.id, newID)
        XCTAssertEqual(old.retireCardCalls, 0)
        XCTAssertTrue(old.reads.isEmpty)
        XCTAssertTrue(reopened.reads.isEmpty)
    }

    func testCancelledCallerDoesNotRetireOrReadThePresentedCard() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let caller = Task { @MainActor in action.invoke() }
        caller.cancel()
        let pending = await caller.value
        XCTAssertNil(pending)
        XCTAssertEqual(h.parent.presentation?.id, h.oldCard.id)
        XCTAssertEqual(h.retireCardCalls, 0)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testRapidRepeatedRenderedActionCreatesOnlyOneAdmittedRead() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        XCTAssertNil(action.invoke())
        await waitForRead(gate)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.retireCardCalls, 1)
        gate.finish()
        await pending.value
        XCTAssertNil(action.invoke())
        XCTAssertNotNil(h.controller.presentedChild)
    }

    func testHeldEntryCannotPublishAfterActualParentReplacement() async throws {
        let h = try harness([source(0), source(1)])
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        let replacementResult = Result { try h.replaceWhileReadIsHeld() }
        gate.finish()
        await pending.value
        let replacement = try replacementResult.get()
        XCTAssertEqual(h.parent.presentation?.id, replacement)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.controller.embeddedEntry)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertEqual(h.restoreCalls, 0)
    }

    func testEntryParentDepartureBeforeChildExistsCannotBeMistakenForCoverage() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        XCTAssertFalse(h.controller.parentDidDisappear())
        XCTAssertNil(h.controller.parentDidAppear())
        gate.finish()
        await pending.value
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertEqual(h.restoreCalls, 0)
    }

    func testHiddenGroupMutationDuringEntryReadRejectsTheWholeChild() async throws {
        let captures = try [source(0), source(1, saved: false)]
        let h = try harness(captures)
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        let changedInput = Result {
            let hidden = try changed(captures[1],
                path: ["association", "customMetadata", "future-metadata"], value: "changed")
            return try input([captures[0], hidden], generation: h.accepted.sourceSnapshotID)
        }
        h.current = try? changedInput.get()
        gate.finish()
        await pending.value
        _ = try changedInput.get()
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.controller.embeddedEntry)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertNil(h.parent.presentation)
    }

    func testNilBindingOnlyHidesAndActualMatchingDismissalStartsExactlyOneReturn() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        XCTAssertNil(h.controller.childDidDismiss(UUID()))
        h.controller.hideChild(child.id)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.controller.retryReturn())
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.parent.presentation?.source.id, h.oldCard.source.id)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCard.id)
    }

    func testRealDismissalWaitsForIndependentParentAppearance() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        XCTAssertTrue(h.controller.parentDidDisappear())
        h.controller.hideChild(child.id)
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertFalse(h.controller.parentIsVisible)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.parent.presentation)
        let returned = try XCTUnwrap(h.controller.parentDidAppear())
        await returned.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testActualParentAppearanceCannotSubstituteForChildDismissal() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        XCTAssertTrue(h.controller.parentDidDisappear())
        XCTAssertNil(h.controller.parentDidAppear())
        h.controller.hideChild(child.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.parent.presentation)
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testReturnRereadsNewGenerationAndRestoresExactOriginCaptureNotFirstRow() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures, originIndex: 1)
        let child = try await present(h)
        let newer = try input(captures)
        h.current = newer
        let gate = Gate()
        defer { gate.finish() }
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
    }

    func testChangedCompleteGroupRefusesReturnWithoutIssuingProviderRead() async throws {
        let captures = try [source(0), source(1, saved: false)]
        let h = try harness(captures)
        let child = try await present(h)
        h.current = try input([captures[0]])
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertNil(h.parent.presentation)
        XCTAssertNil(h.controller.parentDidAppear())
    }

    func testReturnReadFailureRequiresExplicitRetryAndKeepsOriginalCapture() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures, originIndex: 1)
        let child = try await present(h)
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let failed = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        gate.finish(.failure(URLError(.timedOut)))
        await failed.value
        XCTAssertTrue(h.controller.canRetryReturn)
        XCTAssertNil(h.parent.presentation)
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.reads.count, 2)
        let retry = try XCTUnwrap(h.controller.retryReturn())
        await retry.value
        XCTAssertEqual(h.reads.count, 3)
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.parent.presentation?.source.id, captures[1].id)
        XCTAssertNil(h.controller.retryReturn())
    }

    func testHeldReturnCannotOverwriteAReplacementStudy() async throws {
        let h = try harness([source(0), source(1)])
        let child = try await present(h)
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        let replacementResult = Result { try h.replaceWhileReadIsHeld() }
        gate.finish()
        await pending.value
        let replacement = try replacementResult.get()
        XCTAssertEqual(h.parent.presentation?.id, replacement)
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertNil(h.controller.parentDidAppear())
    }

    func testConsumedRestoreFailureCannotBeRetriedOrAcknowledgedTwice() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        h.restoreFailure = URLError(.unknown)
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.restoreCalls, 1)
        XCTAssertEqual(h.restorationFailures.count, 1)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertNil(h.controller.retryReturn())
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.parent.presentation)
    }

    func testActualDoneFactoryOnlyRequestsItsChildCloseAndDoesNotAcknowledgeDismissal() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        var localCloseCalls = 0
        let done = Entry.closeAction(for: entry) { localCloseCalls += 1 }
        done()
        XCTAssertEqual(localCloseCalls, 1)
        XCTAssertTrue(entry.closeRequested)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.reads.count, 1)
        done()
        XCTAssertEqual(localCloseCalls, 1)
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testSavedDoneAfterReturnCannotCloseTheReplacementCapture() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        var localCloseCalls = 0
        let done = Entry.closeAction(for: entry) { localCloseCalls += 1 }
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        let replacement = h.parent.presentation?.id
        done()
        XCTAssertEqual(localCloseCalls, 0)
        XCTAssertEqual(h.parent.presentation?.id, replacement)
        XCTAssertFalse(entry.isCurrent)
    }

    func testActualDoneRemainsAvailableAfterReadGenerationChanges() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        var generation = UUID()
        let rendered = generation
        var reads = 0
        var closes = 0
        let read = Entry.action(for: entry, whileCurrent: { generation == rendered }) { reads += 1 }
        let done = Entry.closeAction(for: entry) { closes += 1 }
        generation = UUID()
        read()
        done()
        XCTAssertEqual(reads, 0)
        XCTAssertEqual(closes, 1)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.controller.handoff?.child?.id, child.id)
    }

    func testActualReadFactoryRejectsTheRetainedGenerationWithoutResamplingIt() async throws {
        let h = try harness([source(0)])
        _ = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        var generation = UUID()
        let rendered = generation
        var calls = 0
        let saved = Entry.action(for: entry, whileCurrent: { generation == rendered }) { calls += 1 }
        saved()
        XCTAssertEqual(calls, 1)
        generation = UUID()
        saved()
        XCTAssertEqual(calls, 1)
        let next = generation
        let current = Entry.action(for: entry, whileCurrent: { generation == next }) { calls += 1 }
        current()
        XCTAssertEqual(calls, 2)
    }

    func testActualChildActionCannotAdmitAfterParentRetirement() async throws {
        let h = try harness([source(0)])
        _ = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        var calls = 0
        let saved = Entry.action(for: entry, whileCurrent: { true }) { calls += 1 }
        h.close()
        saved()
        XCTAssertEqual(calls, 0)
        XCTAssertFalse(entry.isCurrent)
        XCTAssertNil(h.controller.embeddedEntry)
    }

    func testOrdinaryBoardActionWithoutStudyEntryPreservesOriginalPath() {
        var calls = 0
        let original = Entry.action(for: nil, whileCurrent: { false }) { calls += 1 }
        original()
        original()
        XCTAssertEqual(calls, 2)
        var closes = 0
        let done = Entry.closeAction(for: nil) { closes += 1 }
        done()
        XCTAssertEqual(closes, 1)
    }

    func testNativeOpenConsumesChildAndRetiresStudyBeforeOriginalRouteReceivesControl() async throws {
        let h = try harness([source(0), source(1, saved: false)])
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        XCTAssertTrue(h.controller.parentDidDisappear())
        try entry.consumeNativeOpen(h.accepted)
        XCTAssertTrue(entry.wasConsumed)
        XCTAssertEqual(h.nativeDepartures, 1)
        XCTAssertEqual(h.events.last, "retire-for-native-open")
        XCTAssertTrue(h.controller.handoff?.isConsumed == true)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertFalse(h.live)
        XCTAssertNil(h.parent.presentation)
        XCTAssertThrowsError(try entry.consumeNativeOpen(h.accepted))
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertEqual(h.nativeDepartures, 1)
    }

    func testOriginalAuthorityFailureCannotConsumeNativeOpenOrDisableClosing() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        h.snapshotFailure = TorahRelatedDocumentsAccessError.invalidated
        XCTAssertThrowsError(try entry.consumeNativeOpen(h.accepted))
        XCTAssertFalse(entry.wasConsumed)
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertEqual(h.nativeDepartures, 0)
        var closes = 0
        let close = Entry.closeAction(for: entry) { closes += 1 }
        close()
        XCTAssertEqual(closes, 1)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        h.snapshotFailure = nil
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testRefreshedModelRejectsOldChildReadsButCloseReturnsThroughNewInput() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures, originIndex: 1)
        let child = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        let newer = try input(captures)
        h.current = newer
        XCTAssertThrowsError(try entry.validate(newer))
        XCTAssertThrowsError(try entry.validate(h.accepted))
        XCTAssertThrowsError(try entry.consumeNativeOpen(newer))
        XCTAssertEqual(h.nativeDepartures, 0)
        var closes = 0
        let close = Entry.closeAction(for: entry) { closes += 1 }
        close()
        XCTAssertEqual(closes, 1)
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        XCTAssertEqual(h.parent.study?.input, newer)
        XCTAssertEqual(h.parent.presentation?.source.id, captures[1].id)
    }

    func testSavedHandoffCloseCannotRetireACompletedReturn() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        var closeCalls = 0
        let savedClose = h.controller.closeStudyAction { closeCalls += 1; h.close() }
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        let replacement = h.parent.presentation?.id
        savedClose()
        XCTAssertEqual(closeCalls, 0)
        XCTAssertEqual(h.parent.presentation?.id, replacement)
        XCTAssertFalse(h.controller.isRetired)
    }

    func testActualHandoffCloseDuringHeldEntryPreventsLateChildAndReturn() async throws {
        let h = try harness([source(0)])
        let action = try h.action()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        var closes = 0
        let close = h.controller.closeStudyAction { closes += 1; h.close() }
        close()
        close()
        gate.finish()
        await pending.value
        XCTAssertEqual(closes, 1)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.parent.presentation)
        XCTAssertEqual(h.restoreCalls, 0)
    }

    func testInterruptedReturnNeedsExplicitRetryAfterRealParentReappearance() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        XCTAssertTrue(h.controller.parentDidDisappear())
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.restoreCalls, 0)
        XCTAssertTrue(h.controller.canRetryReturn)
        let retry = try XCTUnwrap(h.controller.retryReturn())
        await retry.value
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testOriginalNavigationAfterReturnCreatesNewActionAndRejectsTheSavedOne() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let oldAction = try h.action()
        let entryRead = try XCTUnwrap(oldAction.invoke())
        await entryRead.value
        let child = try XCTUnwrap(h.controller.presentedChild)
        let returned = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await returned.value
        let returnedID = h.parent.presentation?.id
        XCTAssertNil(oldAction.invoke())
        XCTAssertEqual(h.parent.presentation?.id, returnedID)
        XCTAssertTrue(h.restorationFailures.isEmpty)
        _ = try h.moveNext()
        let currentAction = try h.action()
        let enteredAgain = try XCTUnwrap(currentAction.invoke())
        await enteredAgain.value
        XCTAssertEqual(h.controller.presentedChild?.source.id, captures[1].id)
        XCTAssertEqual(h.retireCardCalls, 2)
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testFailedEntryShowsFailureWithoutCreatingAnAcceptedEmptyChild() async throws {
        let h = try harness([source(0)])
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let action = try h.action()
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        gate.finish(.failure(URLError(.cannotConnectToHost)))
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.controller.embeddedEntry)
        XCTAssertEqual((h.controller.handoff?.error as? URLError)?.code, .cannotConnectToHost)
        XCTAssertNil(action.invoke())
        XCTAssertNil(h.controller.retryReturn())
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.restoreCalls, 0)
    }

    func testCancelledReturnCallerCannotSpendTheExplicitRetry() async throws {
        let h = try harness([source(0)])
        let child = try await present(h)
        h.current = nil
        let failed = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await failed.value
        XCTAssertTrue(h.controller.canRetryReturn)
        h.current = h.accepted
        let caller = Task { @MainActor in h.controller.retryReturn() }
        caller.cancel()
        let result = await caller.value
        XCTAssertNil(result)
        XCTAssertTrue(h.controller.canRetryReturn)
        XCTAssertEqual(h.reads.count, 1)
        let retry = try XCTUnwrap(h.controller.retryReturn())
        await retry.value
        XCTAssertEqual(h.restoreCalls, 1)
    }

    func testChildEntryDoesNotAllowAnotherFullInputOrAnotherCapturedSource() async throws {
        let h = try harness([source(0), source(1, saved: false)])
        _ = try await present(h)
        let entry = try XCTUnwrap(h.controller.embeddedEntry)
        let other = try input([source(2)])
        XCTAssertThrowsError(try entry.validate(other))
        XCTAssertThrowsError(try entry.consumeNativeOpen(other))
        XCTAssertEqual(entry.input.sources.map(\.id), h.accepted.sources.map(\.id))
        XCTAssertEqual(entry.sourceID, h.oldCard.source.id)
        XCTAssertEqual(h.nativeDepartures, 0)
        XCTAssertTrue(entry.isCurrent)
    }

    func testSavedHandoffCloseCannotRetireASecondDocumentAdmissionOnSameController() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let firstChild = try await present(h)
        let controllerID = h.controller.id
        var oldCloseCalls = 0
        let closeA = h.controller.closeStudyAction { oldCloseCalls += 1; h.close() }
        let returned = try XCTUnwrap(h.controller.childDidDismiss(firstChild.id))
        await returned.value
        _ = try h.moveNext()
        let secondAction = try h.action()
        let secondRead = try XCTUnwrap(secondAction.invoke())
        await secondRead.value
        let secondChild = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(h.controller.id, controllerID)
        XCTAssertNotEqual(secondChild.id, firstChild.id)
        XCTAssertEqual(secondChild.source.id, captures[1].id)
        closeA()
        XCTAssertEqual(oldCloseCalls, 0)
        XCTAssertTrue(h.live)
        XCTAssertFalse(h.controller.isRetired)
        XCTAssertEqual(h.controller.presentedChild?.id, secondChild.id)
        XCTAssertEqual(h.retireCardCalls, 2)
        XCTAssertEqual(h.restoreCalls, 1)
        var currentCloseCalls = 0
        let closeB = h.controller.closeStudyAction { currentCloseCalls += 1; h.close() }
        closeB()
        closeB()
        XCTAssertEqual(currentCloseCalls, 1)
        XCTAssertTrue(h.controller.isRetired)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNil(h.controller.childDidDismiss(secondChild.id))
        XCTAssertEqual(h.restoreCalls, 1)
    }
}
