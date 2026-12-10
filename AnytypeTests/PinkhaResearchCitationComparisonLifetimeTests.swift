import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Drives the actual production consumer and its captured RenderedAction.
/// Read barriers are per-instance original API seams, not a replacement owner,
/// provider, sheet renderer or native reader. All real Tasks are joined.
@MainActor
final class PinkhaResearchCitationComparisonLifetimeTests: XCTestCase {
    private typealias Citation = PinkhaResearchCitationReview
    private typealias Consumer = PinkhaResearchCitationComparisonSession
    private let epoch = UUID(uuidString: "D04F2F89-394B-451B-BF02-6FB00279FC8C")!

    private func record(_ id: String, kind: TorahAssociationKind = .ref) -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: "space", target: .object(objectId: "document")),
            item: .init(id: id, kind: kind, role: .context, providerID: "sefaria",
                externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
                labelHe: "בראשית א׳:א׳", labelEn: "Genesis 1:1",
                rawInput: "בראשית א א", providerPayload: #"{"versionTitle":"original"}"#,
                createdAt: Date(timeIntervalSinceReferenceDate: 0),
                customMetadata: ["edition": "edition-A"]))
    }

    @MainActor
    private final class Gate {
        private(set) var entered = false
        private var pending: CheckedContinuation<Void, Error>?
        private var outcome: Result<Void, Error>?

        func wait() async throws {
            precondition(!entered)
            entered = true
            if let outcome { return try outcome.get() }
            try await withCheckedThrowingContinuation { pending = $0 }
        }

        func finish(_ result: Result<Void, Error> = .success(())) {
            guard outcome == nil else { return }
            outcome = result
            let saved = pending
            pending = nil
            saved?.resume(with: result)
        }
    }

    @MainActor
    private final class Harness {
        let accepted: Citation.Input
        let originalReviewID: UUID
        var scope: Citation.Scope
        var current: Citation.Input
        var review: Citation.Review?
        var selected = [0, 1]
        var locale = Locale(identifier: "he_IL")
        var style = TorahReferenceFormatStyle.localized
        var originalBusy = false
        var scopeError: Error?
        var openError: Error?
        var gates: [Gate] = []
        var reads: [Citation.Scope] = []
        var prepared = 0
        var applied: [Consumer.Restoration] = []
        var opened: [TorahInspectorSelection] = []
        var openSawConsumed: [Bool] = []
        var openSawCancelledTask: [Bool] = []
        var onPrepare: (() -> Void)?
        var onOpen: (() -> Void)?
        private(set) var session: Consumer!

        init(records: [TorahStoredAssociationRecord], generation: UUID) throws {
            let acceptedScope = try Citation.Scope(spaceID: "space", objectID: "document", snapshotID: generation)
            let acceptedInput = try Citation.Input(scope: acceptedScope, records: records)
            let first = try Citation.Review(input: acceptedInput, locale: Locale(identifier: "he_IL"), style: .localized)
            scope = acceptedScope
            accepted = acceptedInput
            current = acceptedInput
            review = first
            originalReviewID = first.id
            session = Consumer(currentScope: { [weak self] in
                guard let self else { throw CancellationError() }
                if let scopeError { throw scopeError }
                return scope
            }, readInput: { [weak self] requested in
                guard let self else { throw CancellationError() }
                reads.append(requested)
                if !gates.isEmpty { try await gates.removeFirst().wait() }
                return current
            }, openReader: { [weak self] selection, requested in
                guard let self else { throw CancellationError() }
                XCTAssertEqual(requested, scope)
                openSawConsumed.append(session.retainedChildID == nil
                    && session.sheet == nil && session.restoration == nil && !session.blocksParent)
                openSawCancelledTask.append(Task.isCancelled)
                if let openError { throw openError }
                opened.append(selection)
                onOpen?()
            })
            session.parentDidAppear()
        }

        func action() throws -> Consumer.RenderedAction {
            let displayed = try XCTUnwrap(review)
            return try XCTUnwrap(session.renderedAction(review: displayed, selectedRowIDs: selected,
                locale: locale, style: style, current: { [weak self] in
                    guard let self, let review else { return nil }
                    return .init(review: review, selectedRowIDs: selected, locale: locale,
                                 style: style, isBusy: originalBusy)
                }, prepareParent: { [weak self] in
                    guard let self else { return }
                    prepared += 1
                    review = nil
                    selected = []
                    onPrepare?()
                }))
        }

        func replaceReview() throws {
            review = try .init(input: current, locale: locale, style: style)
            selected = [0, 1]
        }

        func apply() throws {
            let value = try XCTUnwrap(session.restoration)
            session.applyRestoration(value.id) { restored in
                XCTAssertNil(session.restoration, "Consumed before the real View's install callback")
                review = restored.presentation.review
                selected = restored.selectedRowIDs
                applied.append(restored)
            }
        }
    }

    private func harness(_ records: [TorahStoredAssociationRecord]? = nil) throws -> Harness {
        try Harness(records: records ?? [record("first"), record("second"), record("hidden", kind: .topic)],
                    generation: epoch)
    }

    private func waitForRead(_ gate: Gate, file: StaticString = #filePath, line: UInt = #line) async {
        for _ in 0..<2_000 {
            if gate.entered { return }
            await Task.yield()
        }
        XCTFail("The actual consumer did not reach its held read", file: file, line: line)
    }

    private func present(_ h: Harness) async throws -> Consumer.Sheet {
        try h.action().invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        return try XCTUnwrap(h.session.sheet)
    }

    private func returning(_ h: Harness, sheet: Consumer.Sheet) throws -> Task<Void, Never> {
        h.session.hide(sheet.id)
        h.session.childDidDismiss(sheet.id)
        return try XCTUnwrap(h.session.pendingRead)
    }

    func testActualCapturedActionWaitsForTheCompleteOriginalReadBeforePresenting() async throws {
        let h = try harness()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let action = try h.action()
        action.invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await waitForRead(gate)
        XCTAssertTrue(h.session.isChecking)
        XCTAssertNil(h.session.sheet)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertEqual(h.prepared, 0)
        XCTAssertEqual(h.review?.id, h.originalReviewID)
        gate.finish()
        await pending.value
        let sheet = try XCTUnwrap(h.session.sheet)
        XCTAssertEqual(h.reads, [h.scope])
        XCTAssertTrue(sheet.pair.input.matches(h.accepted))
        XCTAssertEqual(sheet.pair.first.id, 0)
        XCTAssertEqual(sheet.pair.second.id, 1)
        XCTAssertNil(h.review)
        XCTAssertEqual(h.prepared, 1)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testRetainedProductionActionAfterCloseAndReopenCannotAdmit() throws {
        let h = try harness()
        let old = try h.action()
        h.session.parentDidDisappear()
        h.session.parentDidAppear()
        old.invoke()
        XCTAssertNil(h.session.pendingRead)
        XCTAssertNil(h.session.sheet)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertEqual(h.prepared, 0)
        XCTAssertNotNil(try h.action())
    }

    func testCapturedActionCannotOperateOnAReplacementReviewWithIdenticalBytes() throws {
        let h = try harness()
        let old = try h.action()
        try h.replaceReview()
        old.invoke()
        XCTAssertNil(h.session.pendingRead)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertNotEqual(h.review?.id, h.originalReviewID)
        XCTAssertNotNil(h.session.error)
        XCTAssertEqual(h.prepared, 0)
    }

    func testSelectionLocaleStyleAndBusyChangesBeforeAdmissionAreRejected() throws {
        for variant in 0..<4 {
            let h = try harness([record("a"), record("b"), record("c")])
            let action = try h.action()
            switch variant {
            case 0: h.selected = [0, 2]
            case 1: h.locale = Locale(identifier: "en_US")
            case 2: h.style = .canonical
            default: h.originalBusy = true
            }
            action.invoke()
            XCTAssertNil(h.session.pendingRead)
            XCTAssertTrue(h.reads.isEmpty)
            XCTAssertEqual(h.prepared, 0)
            XCTAssertNotNil(h.session.error)
        }
    }

    func testSameCapturedActionIsConsumedBeforeItsFirstAwait() async throws {
        let h = try harness()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let action = try h.action()
        action.invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        action.invoke()
        await waitForRead(gate)
        XCTAssertEqual(h.reads.count, 1)
        gate.finish()
        await pending.value
        action.invoke()
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.prepared, 1)
        XCTAssertNotNil(h.session.sheet)
    }

    func testAlreadyCancelledCallerCannotStartTheOriginalRead() async throws {
        let h = try harness()
        let action = try h.action()
        let caller = Task { @MainActor in action.invoke() }
        caller.cancel()
        await caller.value
        XCTAssertNil(h.session.pendingRead)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertEqual(h.prepared, 0)
        XCTAssertEqual(h.review?.id, h.originalReviewID)
    }

    func testParentDepartureFencesAnUncooperativePreparationRead() async throws {
        let h = try harness()
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        try h.action().invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await waitForRead(gate)
        h.session.parentDidDisappear()
        h.session.parentDidAppear()
        gate.finish()
        await pending.value
        XCTAssertNil(h.session.sheet)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertEqual(h.prepared, 0)
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertFalse(h.session.blocksParent)
    }

    func testReviewSelectionAndScopeAreCheckedAgainAfterTheAwait() async throws {
        for variant in 0..<3 {
            let h = try harness([record("a"), record("b"), record("c")])
            let gate = Gate()
            defer { gate.finish() }
            h.gates = [gate]
            try h.action().invoke()
            let pending = try XCTUnwrap(h.session.pendingRead)
            await waitForRead(gate)
            switch variant {
            case 0: try h.replaceReview()
            case 1: h.selected = [0, 2]
            default: h.scope = try .init(spaceID: "space", objectID: "document", snapshotID: UUID())
            }
            gate.finish()
            await pending.value
            XCTAssertNil(h.session.sheet)
            XCTAssertEqual(h.prepared, 0)
            XCTAssertNotNil(h.session.error)
            XCTAssertFalse(h.session.blocksParent)
        }
    }

    func testUnselectedOriginalRecordChangeRejectsPresentation() async throws {
        let h = try harness()
        var changed = h.accepted.records
        changed[2].item.providerPayload = "different hidden original payload"
        h.current = try .init(scope: h.scope, records: changed)
        try h.action().invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertNil(h.session.sheet)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertNotNil(h.session.error)
        XCTAssertEqual(h.prepared, 0)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testOriginalReadFailureAndCancellationNeverPublishPartialComparison() async throws {
        for failure in [URLError(.networkConnectionLost) as Error, CancellationError()] {
            let h = try harness()
            let gate = Gate()
            defer { gate.finish() }
            h.gates = [gate]
            try h.action().invoke()
            let pending = try XCTUnwrap(h.session.pendingRead)
            await waitForRead(gate)
            gate.finish(.failure(failure))
            await pending.value
            XCTAssertNil(h.session.sheet)
            XCTAssertNil(h.session.retainedChildID)
            XCTAssertFalse(h.session.blocksParent)
            XCTAssertEqual(h.prepared, 0)
            XCTAssertTrue(h.opened.isEmpty)
        }
    }

    func testReentrantParentPreparationCannotPublishAChildAfterInvalidation() async throws {
        let h = try harness()
        h.onPrepare = { [weak h] in h?.session.invalidate() }
        try h.action().invoke()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertEqual(h.prepared, 1)
        XCTAssertNil(h.session.sheet)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertFalse(h.session.blocksParent)
        XCTAssertNil(h.session.restoration)
    }

    func testBindingNilAndWrongDismissalAreNotReturnAuthority() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.session.childDidDismiss(sheet.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNotNil(h.session.sheet)
        h.session.hide(sheet.id)
        XCTAssertNil(h.session.sheet)
        XCTAssertEqual(h.session.retainedChildID, sheet.id)
        XCTAssertTrue(h.session.blocksParent)
        XCTAssertNil(h.session.pendingRead)
        h.session.childDidDismiss(UUID())
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.session.restoration)
        h.session.childDidDismiss(sheet.id)
        let returned = try XCTUnwrap(h.session.pendingRead)
        await returned.value
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNotNil(h.session.restoration)
    }

    func testRealDismissalWhileParentHiddenWaitsForIndependentAppearance() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.session.parentDidDisappear()
        h.session.hide(sheet.id)
        h.session.childDidDismiss(sheet.id)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.session.pendingRead)
        XCTAssertNil(h.session.restoration)
        XCTAssertEqual(h.session.retainedChildID, sheet.id)
        h.session.parentDidAppear()
        let returned = try XCTUnwrap(h.session.pendingRead)
        await returned.value
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNotNil(h.session.restoration)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testAppearanceBeforeActualDismissalDoesNotReadEarly() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.session.parentDidDisappear()
        h.session.parentDidAppear()
        h.session.hide(sheet.id)
        XCTAssertNil(h.session.pendingRead)
        XCTAssertEqual(h.reads.count, 1)
        h.session.childDidDismiss(sheet.id)
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNotNil(h.session.restoration)
    }

    func testReturnReadRejectsHiddenChangesAndNeverRevivesTheOldReview() async throws {
        let h = try harness()
        let sheet = try await present(h)
        var changed = h.current.records
        changed[2].item.unknownFields = ["opaque": .string("changed")]
        h.current = try .init(scope: h.scope, records: changed)
        let pending = try returning(h, sheet: sheet)
        await pending.value
        XCTAssertNil(h.session.restoration)
        XCTAssertNil(h.review, "The original Review was discarded before comparison appeared")
        XCTAssertTrue(h.applied.isEmpty)
        XCTAssertNotNil(h.session.error)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertFalse(h.session.blocksParent)
    }

    func testReturnReadLosingParentVisibilityCannotCompleteAndNextAppearanceRereads() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        let pending = try returning(h, sheet: sheet)
        await waitForRead(gate)
        h.session.parentDidDisappear()
        gate.finish()
        await pending.value
        XCTAssertNil(h.session.restoration)
        XCTAssertEqual(h.session.retainedChildID, sheet.id)
        XCTAssertFalse(h.session.isReturning)
        h.session.parentDidAppear()
        let fresh = try XCTUnwrap(h.session.pendingRead)
        await fresh.value
        XCTAssertEqual(h.reads.count, 3)
        XCTAssertNotNil(h.session.restoration)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testVerifiedReturnIsConsumedBeforeInstallAndRestoresANewOriginalReview() async throws {
        let h = try harness()
        let oldAction = try h.action()
        oldAction.invoke()
        let original = try XCTUnwrap(h.session.pendingRead)
        await original.value
        let sheet = try XCTUnwrap(h.session.sheet)
        let pending = try returning(h, sheet: sheet)
        await pending.value
        let savedID = try XCTUnwrap(h.session.restoration?.id)
        XCTAssertTrue(h.session.blocksParent)
        try h.apply()
        XCTAssertEqual(h.applied.count, 1)
        XCTAssertEqual(h.selected, [0, 1])
        XCTAssertNotEqual(h.review?.id, h.originalReviewID)
        XCTAssertTrue(try XCTUnwrap(h.review).input.matches(h.accepted))
        XCTAssertFalse(h.session.blocksParent)
        h.session.applyRestoration(savedID) { _ in XCTFail("Must not apply twice") }
        oldAction.invoke()
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNil(h.session.pendingRead)
        XCTAssertEqual(h.applied.count, 1)
    }

    func testStaleDismissalCannotReleaseOrReturnFromANewerComparison() async throws {
        let h = try harness()
        let first = try await present(h)
        let returned = try returning(h, sheet: first)
        await returned.value
        try h.apply()
        let second = try await present(h)
        h.session.childDidDismiss(first.id)
        h.session.hide(first.id)
        XCTAssertEqual(h.session.sheet?.id, second.id)
        XCTAssertEqual(h.session.retainedChildID, second.id)
        XCTAssertEqual(h.reads.count, 3)
        XCTAssertNil(h.session.restoration)
    }

    func testRetirementHoldsActualChildIdentityUntilItsMatchingDismissal() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.session.invalidate(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertNil(h.session.sheet)
        XCTAssertEqual(h.session.retainedChildID, sheet.id)
        XCTAssertTrue(h.session.blocksParent)
        h.session.parentDidAppear()
        h.session.childDidDismiss(UUID())
        XCTAssertEqual(h.session.retainedChildID, sheet.id)
        h.session.childDidDismiss(sheet.id)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertFalse(h.session.blocksParent)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.session.restoration)
        XCTAssertTrue(h.opened.isEmpty)
    }

    func testReaderUsesOriginalPairDismissalFreshReadAndConsumeBeforeNativeCallback() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let selection = try sheet.pair.sources[1].selection
        h.session.parentDidDisappear()
        h.session.requestReader(selection, childID: sheet.id, pairID: sheet.pair.id)
        XCTAssertNil(h.session.sheet)
        XCTAssertTrue(h.opened.isEmpty)
        h.session.childDidDismiss(sheet.id)
        XCTAssertNil(h.session.pendingRead)
        h.session.parentDidAppear()
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        let opened = try XCTUnwrap(h.opened.first)
        XCTAssertEqual(h.opened.count, 1)
        XCTAssertTrue(opened.canonicalRef.utf8.elementsEqual(selection.canonicalRef.utf8))
        XCTAssertEqual(opened.sourceContext, selection.sourceContext)
        XCTAssertEqual(opened.expectedSource, selection.expectedSource)
        XCTAssertEqual(opened.preferredSegmentRef, selection.preferredSegmentRef)
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertEqual(h.openSawConsumed, [true])
        XCTAssertEqual(h.openSawCancelledTask, [false])
        XCTAssertNil(h.session.restoration)
        h.session.childDidDismiss(sheet.id)
        XCTAssertEqual(h.opened.count, 1)
    }

    func testChangedFullGroupBlocksReaderEvenAfterRealDismissal() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let selection = try sheet.pair.sources[0].selection
        h.session.requestReader(selection, childID: sheet.id, pairID: sheet.pair.id)
        var changed = h.current.records
        changed[2].item.rawInput = "new invisible original value"
        h.current = try .init(scope: h.scope, records: changed)
        h.session.childDidDismiss(sheet.id)
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertTrue(h.openSawConsumed.isEmpty)
        XCTAssertNil(h.session.restoration)
        XCTAssertNotNil(h.session.error)
        XCTAssertFalse(h.session.blocksParent)
    }

    func testOriginalScopeDenialAtActualDismissalReleasesClosedIdentityWithoutOpening() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.session.requestReader(try sheet.pair.sources[0].selection,
                                childID: sheet.id, pairID: sheet.pair.id)
        h.scopeError = TorahRelatedDocumentsAccessError.denied
        h.session.childDidDismiss(sheet.id)
        XCTAssertNil(h.session.pendingRead)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertFalse(h.session.blocksParent)
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertNotNil(h.session.error)
        XCTAssertEqual(h.reads.count, 1)
    }

    func testLateUncooperativeReaderReadAfterRetirementCannotOpen() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let gate = Gate()
        defer { gate.finish() }
        h.gates = [gate]
        h.session.requestReader(try sheet.pair.sources[0].selection,
                                childID: sheet.id, pairID: sheet.pair.id)
        h.session.childDidDismiss(sheet.id)
        let pending = try XCTUnwrap(h.session.pendingRead)
        await waitForRead(gate)
        h.session.invalidate()
        gate.finish()
        await pending.value
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertNil(h.session.restoration)
        XCTAssertNil(h.session.retainedChildID)
        XCTAssertFalse(h.session.blocksParent)
    }

    func testOriginalOpenFailureDoesNotBecomeReturnOrAutomaticRetry() async throws {
        let h = try harness()
        let sheet = try await present(h)
        h.openError = URLError(.cannotOpenFile)
        h.session.requestReader(try sheet.pair.sources[0].selection,
                                childID: sheet.id, pairID: sheet.pair.id)
        h.session.childDidDismiss(sheet.id)
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertTrue(h.opened.isEmpty)
        XCTAssertEqual(h.openSawConsumed, [true])
        XCTAssertNil(h.session.restoration)
        XCTAssertNotNil(h.session.error)
        h.session.childDidDismiss(sheet.id)
        h.session.parentDidAppear()
        XCTAssertNil(h.session.pendingRead)
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNil(h.review)
    }

    func testReentrantNativeCallbackCannotReuseTheConsumedChild() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let selection = try sheet.pair.sources[0].selection
        h.onOpen = { [weak h] in
            guard let h else { return }
            h.session.childDidDismiss(sheet.id)
            h.session.requestReader(selection, childID: sheet.id, pairID: sheet.pair.id)
        }
        h.session.requestReader(selection, childID: sheet.id, pairID: sheet.pair.id)
        h.session.childDidDismiss(sheet.id)
        let pending = try XCTUnwrap(h.session.pendingRead)
        await pending.value
        XCTAssertEqual(h.opened.count, 1)
        XCTAssertEqual(h.openSawConsumed, [true])
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertNil(h.session.pendingRead)
        XCTAssertNil(h.session.restoration)
    }

    func testScopeReplacementBeforeRestorationInstallCannotReviveTheReview() async throws {
        let h = try harness()
        let sheet = try await present(h)
        let pending = try returning(h, sheet: sheet)
        await pending.value
        let restoration = try XCTUnwrap(h.session.restoration)
        h.scope = try .init(spaceID: "space", objectID: "document", snapshotID: UUID())
        h.session.applyRestoration(restoration.id) { _ in XCTFail("Stale scope must not install") }
        XCTAssertNil(h.session.restoration)
        XCTAssertNil(h.review)
        XCTAssertNotNil(h.session.error)
        XCTAssertFalse(h.session.blocksParent)
    }
}
