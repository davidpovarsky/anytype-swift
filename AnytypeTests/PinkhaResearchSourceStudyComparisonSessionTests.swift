import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Actual comparison consumer with held read boundaries and joined Tasks.
/// No Editor owner, Workspace/provider clone or mounted/runtime acceptance is supplied.
@MainActor
final class PinkhaResearchSourceStudyComparisonSessionTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias Consumer = PinkhaResearchSourceStudyComparisonSession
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

        func finish(_ outcome: Result<Void, Error> = .success(())) {
            self.outcome = outcome
            let continuation = pending
            pending = nil
            continuation?.resume(with: outcome)
        }
    }

    /// This fixture supplies the actual consumer's read/navigation boundary.
    /// It never constructs a WorkspaceModel, Editor owner, provider or native API.
    @MainActor
    private final class Harness {
        let accepted: Study.Input
        let study: Study
        let origin: Parent.ComparisonOrigin
        let oldCardID: UUID
        var current: Study.Input
        var parent: Parent
        var live = true
        var snapshotFailure: Error?
        var gates: [Gate] = []
        var reads: [Study.Input] = []
        var restoredCards: [UUID] = []
        var opened: [TorahInspectorSelection] = []
        var invalidations: [Error] = []
        private(set) var session: Consumer!

        init(input: Study.Input, originIndex: Int = 0) throws {
            accepted = input
            current = input
            study = try Study(input: input)
            var state = Parent()
            let initial = state.begin(study)
            _ = try state.complete(initial, current: input)
            for _ in 0..<originIndex {
                let card = try XCTUnwrap(state.presentation)
                let next = try XCTUnwrap(state.move(.next, from: card.id))
                _ = try state.complete(next, current: input)
            }
            let card = try XCTUnwrap(state.presentation)
            oldCardID = card.id
            origin = try XCTUnwrap(state.beginComparison(from: card.id))
            parent = state
            session = try Consumer(study: study, origin: origin, boundary: .init(
                isCurrent: { [weak self] in
                    guard let self else { return false }
                    return live && parent.isCurrent(comparisonID: origin.id)
                },
                validateSnapshot: { [weak self] _ in
                    guard let self else { throw CancellationError() }
                    if let snapshotFailure { throw snapshotFailure }
                },
                read: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    reads.append(input)
                    if !gates.isEmpty {
                        let gate = gates.removeFirst()
                        try await gate.read()
                    }
                },
                currentInput: { [weak self] in
                    guard let self else { throw CancellationError() }
                    return current
                },
                restore: { [weak self] input in
                    guard let self, live,
                          try parent.completeComparisonReturn(origin.id, current: input),
                          let card = parent.presentation else { throw CancellationError() }
                    restoredCards.append(card.id)
                },
                open: { [weak self] input, selection in
                    guard let self, live,
                          try parent.consumeComparisonReader(origin.id, current: input) else {
                        throw CancellationError()
                    }
                    opened.append(selection)
                },
                invalidate: { [weak self] error in
                    guard let self, parent.isCurrent(comparisonID: origin.id) else { return }
                    invalidations.append(error)
                    parent.discard(error: error)
                }))
        }

        func replace() -> UUID? {
            let next = parent.begin(study)
            do {
                _ = try parent.complete(next, current: accepted)
                return parent.presentation?.id
            } catch {
                XCTFail("Fixture replacement of its unchanged original input failed: \(error)")
                return nil
            }
        }

        func close() {
            live = false
            parent.discard()
            session.retire()
        }
    }

    private func waitForRead(_ gate: Gate, file: StaticString = #filePath, line: UInt = #line) async {
        // Finite scheduling bound, not a performance assertion. Every test
        // releases its gate and joins the returned real consumer Task afterward.
        for _ in 0..<2_000 {
            if gate.entered { return }
            await Task.yield()
        }
        XCTFail("The controlled original-read boundary was not entered", file: file, line: line)
    }

    private func harness(_ captures: [PinkhaCollectedSource], originIndex: Int = 0) throws -> Harness {
        try Harness(input: input(captures), originIndex: originIndex)
    }

    private func present(_ harness: Harness, partnerID: UUID) async throws
        -> PinkhaResearchSourceStudyComparisonState.Pair {
        let pending = try XCTUnwrap(harness.session.select(partnerID: partnerID))
        await pending.value
        return try XCTUnwrap(harness.session.state.pair)
    }

    func testActualConsumerWaitsForOriginalReadBeforePublishingCompletePair() async throws {
        let captures = try [source(0), source(1, edition: "edition-B"), source(2, saved: false)]
        let h = try harness(captures)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
        await waitForRead(gate)
        XCTAssertNil(h.session.state.pair)
        XCTAssertNil(h.parent.presentation)
        XCTAssertTrue(h.session.state.isLoading)
        gate.finish()
        await pending.value
        let pair = try XCTUnwrap(h.session.state.pair)
        XCTAssertEqual(try bytes(pair.sources), try bytes(Array(captures.prefix(2))))
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.reads.first, h.accepted)
        XCTAssertTrue(h.restoredCards.isEmpty)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testAlreadyCancelledCallerDoesNotRetireOrStartTheCurrentChooser() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let caller = Task { @MainActor in h.session.select(partnerID: captures[1].id) != nil }
        caller.cancel()
        let admitted = await caller.value
        XCTAssertFalse(admitted)
        XCTAssertTrue(h.session.state.canChoose)
        XCTAssertTrue(h.parent.isCurrent(comparisonID: h.origin.id))
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.invalidations.isEmpty)
    }

    func testClosingParentDuringUncooperativeReadPreventsPairAndReader() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
        await waitForRead(gate)
        h.close()
        gate.finish()
        await pending.value
        XCTAssertNil(h.session.state.pair)
        XCTAssertNil(h.parent.study)
        XCTAssertTrue(h.session.state.isRetired)
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertTrue(h.restoredCards.isEmpty)
    }

    func testLatePairResultOrErrorCannotReplaceNewStudyPresentation() async throws {
        let captures = try [source(0), source(1)]
        for fails in [false, true] {
            let h = try harness(captures)
            let gate = Gate()
            h.gates = [gate]
            let pending = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
            await waitForRead(gate)
            let replacement = h.replace()
            gate.finish(fails ? .failure(URLError(.timedOut)) : .success(()))
            await pending.value
            XCTAssertEqual(h.parent.presentation?.id, replacement)
            XCTAssertNotNil(replacement)
            XCTAssertNil(h.session.state.pair)
            XCTAssertTrue(h.invalidations.isEmpty)
            XCTAssertTrue(h.opened.isEmpty)
        }
    }

    func testReturnCanSupersedeHeldPairReadWithoutLatePublication() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let pairGate = Gate(), returnGate = Gate()
        h.gates = [pairGate, returnGate]
        let pairTask = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
        await waitForRead(pairGate)
        let returnTask = try XCTUnwrap(h.session.returnToExcerpt())
        await waitForRead(returnGate)
        returnGate.finish()
        await returnTask.value
        let restored = h.parent.presentation?.id
        pairGate.finish(.failure(URLError(.badServerResponse)))
        await pairTask.value
        XCTAssertNotNil(restored)
        XCTAssertNotEqual(restored, h.oldCardID)
        XCTAssertEqual(h.parent.presentation?.id, restored)
        XCTAssertEqual(h.restoredCards.count, 1)
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertTrue(h.invalidations.isEmpty)
        XCTAssertNil(h.session.state.pair)
    }

    func testOnlyActualMatchingDismissalStartsOneFreshOriginRead() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures, originIndex: 1)
        let pair = try await present(h, partnerID: captures[0].id)
        XCTAssertNil(h.session.childDidDismiss(UUID()))
        h.session.hideChild(pair.id)
        XCTAssertNil(h.parent.presentation)
        XCTAssertEqual(h.reads.count, 1)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.childDidDismiss(pair.id))
        XCTAssertNil(h.session.childDidDismiss(pair.id))
        await waitForRead(gate)
        XCTAssertNil(h.parent.presentation)
        gate.finish()
        await pending.value
        XCTAssertEqual(h.parent.presentation?.source.id, captures[2].id)
        XCTAssertEqual(h.parent.presentation?.index, 1)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCardID)
        XCTAssertEqual(h.restoredCards.count, 1)
        XCTAssertEqual(h.reads.count, 2)
    }

    func testFailedReturnShowsErrorUntilExplicitFreshReturnSucceeds() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let pair = try await present(h, partnerID: captures[1].id)
        let failureGate = Gate()
        h.gates = [failureGate]
        let failed = try XCTUnwrap(h.session.childDidDismiss(pair.id))
        await waitForRead(failureGate)
        failureGate.finish(.failure(URLError(.timedOut)))
        await failed.value
        XCTAssertNil(h.parent.presentation)
        XCTAssertTrue(h.session.state.canReturn)
        XCTAssertEqual((h.session.state.error as? URLError)?.code, .timedOut)
        XCTAssertTrue(h.restoredCards.isEmpty)
        let retryGate = Gate()
        h.gates = [retryGate]
        let retried = try XCTUnwrap(h.session.returnToExcerpt())
        await waitForRead(retryGate)
        retryGate.finish()
        await retried.value
        XCTAssertEqual(h.parent.presentation?.source.id, captures[0].id)
        XCTAssertNotEqual(h.parent.presentation?.id, h.oldCardID)
        XCTAssertEqual(h.restoredCards.count, 1)
        XCTAssertEqual(h.reads.count, 3)
    }

    func testLateReturnSuccessOrErrorCannotReplaceCurrentStudy() async throws {
        let captures = try [source(0), source(1)]
        for fails in [false, true] {
            let h = try harness(captures)
            let pair = try await present(h, partnerID: captures[1].id)
            let gate = Gate()
            h.gates = [gate]
            let pending = try XCTUnwrap(h.session.childDidDismiss(pair.id))
            await waitForRead(gate)
            let replacement = h.replace()
            gate.finish(fails ? .failure(URLError(.cannotConnectToHost)) : .success(()))
            await pending.value
            XCTAssertEqual(h.parent.presentation?.id, replacement)
            XCTAssertTrue(h.restoredCards.isEmpty)
            XCTAssertTrue(h.invalidations.isEmpty)
            XCTAssertTrue(h.opened.isEmpty)
        }
    }

    func testOriginalRendererIntentOpensOnceOnlyAfterDismissalAndFreshRead() async throws {
        let captures = try [source(0), source(1, edition: "edition-B")]
        let h = try harness(captures)
        let pair = try await present(h, partnerID: captures[1].id)
        let selection = try captures[1].readingSelection(document: captures[1].capturedDocument,
                                                         preferredSegmentRef: "Genesis 1:1")
        h.session.recordReader(selection, childID: pair.id)
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertNil(h.session.childDidDismiss(UUID()))
        h.session.hideChild(pair.id)
        h.session.recordReader(try captures[0].selection, childID: pair.id)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.childDidDismiss(pair.id))
        await waitForRead(gate)
        XCTAssertTrue(h.opened.isEmpty)
        gate.finish()
        await pending.value
        let opened = try XCTUnwrap(h.opened.first)
        XCTAssertEqual(h.opened.count, 1)
        XCTAssertTrue(opened.canonicalRef.utf8.elementsEqual(selection.canonicalRef.utf8))
        XCTAssertEqual(opened.sourceContext, selection.sourceContext)
        XCTAssertEqual(opened.expectedSource, selection.expectedSource)
        XCTAssertEqual(opened.preferredSegmentRef, selection.preferredSegmentRef)
        XCTAssertNil(h.parent.study)
        XCTAssertTrue(h.restoredCards.isEmpty)
        XCTAssertNil(h.session.childDidDismiss(pair.id))
        h.session.recordReader(selection, childID: pair.id)
        XCTAssertEqual(h.opened.count, 1)
    }

    func testParentInvalidationDuringReaderReadCannotOpenOrRestore() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let pair = try await present(h, partnerID: captures[1].id)
        h.session.recordReader(try captures[1].selection, childID: pair.id)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.childDidDismiss(pair.id))
        await waitForRead(gate)
        h.snapshotFailure = TorahRelatedDocumentsAccessError.denied
        h.close()
        gate.finish()
        await pending.value
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertTrue(h.restoredCards.isEmpty)
        XCTAssertNil(h.parent.study)
        XCTAssertNil(h.session.state.pair)
    }

    func testHiddenPayloadChangeAcrossAdmissionReturnAndReaderFailsClosed() async throws {
        let captures = try [source(0), source(1), source(2, saved: false)]
        for action in 0..<3 {
            let h = try harness(captures)
            let pair: PinkhaResearchSourceStudyComparisonState.Pair?
            if action == 0 { pair = nil }
            else { pair = try await present(h, partnerID: captures[1].id) }
            let hidden = try changed(captures[2], path: ["association", "customMetadata", "future-metadata"],
                                     value: "changed while hidden")
            let alteredInput = try input([captures[0], captures[1], hidden],
                                         generation: h.accepted.sourceSnapshotID)
            if action == 2, let pair {
                h.session.recordReader(try captures[1].selection, childID: pair.id)
            }
            let gate = Gate()
            h.gates = [gate]
            let pending: Task<Void, Never>
            if let pair {
                pending = try XCTUnwrap(h.session.childDidDismiss(pair.id))
            } else {
                pending = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
            }
            await waitForRead(gate)
            h.current = alteredInput
            gate.finish()
            await pending.value
            XCTAssertTrue(h.opened.isEmpty)
            XCTAssertTrue(h.restoredCards.isEmpty)
            XCTAssertNil(h.parent.study)
            XCTAssertEqual(h.invalidations.count, 1)
            XCTAssertTrue(h.session.state.isRetired)
        }
    }

    func testTaskCancellationFencesProviderCompletionWithoutClaimingDrain() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let gate = Gate()
        h.gates = [gate]
        let pending = try XCTUnwrap(h.session.select(partnerID: captures[1].id))
        await waitForRead(gate)
        pending.cancel()
        XCTAssertTrue(gate.entered)
        gate.finish()
        await pending.value
        XCTAssertNil(h.session.state.pair)
        XCTAssertNil(h.parent.study)
        XCTAssertTrue(h.session.state.isRetired)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testHebrewEnglishPositionAndLinkOnlyChoiceUseActualConsumerValues() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures, originIndex: 1)
        XCTAssertEqual(h.session.positionText(hebrew: true), "קטע שמור 2 מתוך 2")
        XCTAssertEqual(h.session.positionText(hebrew: false), "Saved excerpt 2 of 2")
        XCTAssertEqual(h.session.partnerDetail(captures[0], hebrew: true), "Recorded display title")
        XCTAssertEqual(h.session.partnerDetail(captures[1], hebrew: true),
                       "קישור ללא טקסט שמור — ייטען באמצעות הקורא המקורי")
        XCTAssertEqual(h.session.partnerDetail(captures[1], hebrew: false),
                       "Link without saved text — loaded by the original reader")
        XCTAssertEqual(h.session.state.candidates(matching: "").map(\.id), [captures[0].id, captures[1].id])
        XCTAssertEqual(h.session.state.origin.sourceID, captures[2].id)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testSnapshotDenialBeforeAdmissionRetiresWithoutReadOrFabricatedOwner() throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        h.snapshotFailure = TorahRelatedDocumentsAccessError.denied
        XCTAssertNil(h.session.select(partnerID: captures[1].id))
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertNil(h.parent.study)
        XCTAssertEqual(h.invalidations.count, 1)
        XCTAssertFalse(h.session.isLive)
    }

    func testForeignChoicesAndOldDismissalDoNotReadOrReplaceCurrentChoice() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        XCTAssertNil(h.session.select(partnerID: captures[0].id))
        XCTAssertNil(h.session.select(partnerID: UUID()))
        XCTAssertTrue(h.reads.isEmpty)
        let pair = try await present(h, partnerID: captures[1].id)
        XCTAssertNil(h.session.childDidDismiss(UUID()))
        XCTAssertEqual(h.session.state.pair?.id, pair.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.session.select(partnerID: captures[1].id))
        h.close()
        XCTAssertNil(h.session.childDidDismiss(pair.id))
        XCTAssertEqual(h.reads.count, 1)
    }

    func testReaderFailureNeverRetriesTheOpenWhenReturningToExcerpt() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let pair = try await present(h, partnerID: captures[1].id)
        h.session.recordReader(try captures[1].selection, childID: pair.id)
        let gate = Gate()
        h.gates = [gate]
        let failed = try XCTUnwrap(h.session.childDidDismiss(pair.id))
        await waitForRead(gate)
        gate.finish(.failure(URLError(.networkConnectionLost)))
        await failed.value
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertTrue(h.session.state.canReturn)
        let returned = try XCTUnwrap(h.session.returnToExcerpt())
        await returned.value
        XCTAssertEqual(h.parent.presentation?.source.id, captures[0].id)
        XCTAssertEqual(h.restoredCards.count, 1)
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertEqual(h.reads.count, 3)
    }
}
