import Foundation
import XCTest
import PinkhaKit
@testable import Anytype

/// Exercises the exact production index callback factories. The boundary stores
/// the original Core Action and controls its read response; it does not create a
/// native owner, run a repository, or claim native persistence or UI execution.
@MainActor
final class PinkhaResearchQuestionStudyFilterLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy
    private typealias Presentation = PinkhaResearchQuestionStudyFilterPresentation
    private typealias Filter = Study.NavigationFilter

    private func question(_ n: Int, text: String? = nil, kind: PinkhaQuestionKind = .needsStudy,
                          state: PinkhaQuestionState = .open, resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", n))!,
                  spaceID: "space", objectID: "document", blockID: "block-\(n)",
                  text: text ?? "קושיה \(n) — Question", kind: kind, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(n)))
    }

    @MainActor
    private final class Harness {
        var state: Study
        var current = true
        var refusesAdmission = false
        var attempts: [(UUID, UUID)] = []
        var pending: Study.Action?
        var reentrantAdmission: (() -> Void)?
        var boundarySawAdmission = false

        lazy var presentation: Presentation = Presentation(boundary: .init(
            study: { [weak self] in self?.state },
            isCurrent: { [weak self] in self?.current == true },
            select: { [weak self] id, index in
                guard let self else { return false }
                self.attempts.append((id, index.id))
                self.boundarySawAdmission = self.presentation.isAdmitting
                self.reentrantAdmission?()
                guard !self.refusesAdmission,
                      let request = self.state.beginSelection(id, from: index) else { return false }
                self.pending = request
                return true
            }))

        init(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil) throws {
            state = try .init(questions: questions, spaceID: "space", objectID: "document",
                              snapshotID: UUID(), startingAt: id)
        }

        func openIndex() throws -> Study.NavigationIndex {
            let index = try XCTUnwrap(state.beginNavigationIndex())
            presentation.activate(index)
            return index
        }

        func accept(_ questions: [PinkhaOpenQuestion]) throws -> Bool {
            let request = try XCTUnwrap(pending)
            try request.validate(questions: questions, spaceID: state.scope.spaceID,
                                 objectID: state.scope.objectID)
            pending = nil
            return state.accept(request)
        }

        func refresh(_ questions: [PinkhaOpenQuestion]) throws {
            let request = try XCTUnwrap(state.beginRefresh())
            XCTAssertTrue(try state.complete(request, questions: questions, snapshotID: UUID(),
                                             spaceID: state.scope.spaceID, objectID: state.scope.objectID))
        }
    }

    private actor SuspendedRead {
        private var started = false
        private var startWaiters: [CheckedContinuation<Void, Never>] = []
        private var response: CheckedContinuation<[PinkhaOpenQuestion], Never>?

        func read() async -> [PinkhaOpenQuestion] {
            started = true
            let waiters = startWaiters
            startWaiters.removeAll()
            waiters.forEach { $0.resume() }
            return await withCheckedContinuation { response = $0 }
        }

        func waitUntilStarted() async {
            if started { return }
            await withCheckedContinuation { startWaiters.append($0) }
        }

        func resume(_ questions: [PinkhaOpenQuestion]) {
            let waiting = response
            response = nil
            waiting?.resume(returning: questions)
        }
    }

    func testActivationShowsCapturedOrderWithoutStartingARead() throws {
        let a = try question(8), b = try question(2), c = try question(5)
        let h = try Harness([a, b, c], at: b.id)
        let outer = h.state.reviewID
        let index = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        XCTAssertEqual(rendered.entries.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(rendered.index.id, index.id)
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertEqual(h.state.reviewID, outer)
        XCTAssertTrue(h.presentation.canEditFilter)
        XCTAssertFalse(h.presentation.isRetired)
        XCTAssertFalse(h.presentation.isAdmitting)
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testActualQueryBindingUsesOriginalBoardMatchingWithoutNativeAdmission() throws {
        let a = try question(1, text: "Café", resolution: "proof אבג")
        let b = try question(2, text: "other", resolution: "proof")
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let change = h.presentation.queryChangeAction(in: index)
        change("CAFE proof")
        let rendered = try XCTUnwrap(h.presentation.projection)
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [], questions: [a, b],
            related: nil, query: "CAFE proof", includesResolved: true, questionKind: nil)
        XCTAssertEqual(rendered.entries.map(\.question), board.questions)
        XCTAssertEqual(rendered.entries.map(\.id), [a.id])
        XCTAssertEqual(h.state.entries.map(\.id), [a.id, b.id])
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertNil(h.pending)
    }

    func testCoalescedTextEditsFromOneActualBindingKeepTheLatestQuery() throws {
        let a = try question(1, text: "alpha beta"), b = try question(2, text: "alpha")
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let edit = h.presentation.queryChangeAction(in: index)
        let first = try XCTUnwrap(h.presentation.projection).id
        edit("a")
        let second = try XCTUnwrap(h.presentation.projection).id
        edit("alpha")
        edit("alpha beta")
        XCTAssertEqual(h.presentation.filter.query, "alpha beta")
        XCTAssertEqual(h.presentation.projection?.entries.map(\.id), [a.id])
        XCTAssertNotEqual(first, second)
        XCTAssertNotEqual(second, h.presentation.projection?.id)
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testActualKindStateAndAvailabilityBindingsComposeOnTheSameVisit() throws {
        let shown = try question(1, kind: .proofToCheck)
        let resolved = try question(2, kind: .proofToCheck, state: .resolved)
        let other = try question(3, kind: .question)
        let absent = try question(4, kind: .proofToCheck)
        let h = try Harness([shown, resolved, other, absent])
        try h.refresh([shown, resolved, other])
        let index = try h.openIndex()
        h.presentation.kindChangeAction(in: index)(.proofToCheck)
        h.presentation.includesResolvedChangeAction(in: index)(false)
        h.presentation.availabilityChangeAction(in: index)(.available)
        XCTAssertEqual(h.presentation.projection?.entries.map(\.id), [shown.id])
        XCTAssertEqual(h.presentation.projection?.capturedCount, 4)
        XCTAssertEqual(h.presentation.projection?.capturedMissingCount, 1)
        h.presentation.availabilityChangeAction(in: index)(.missing)
        XCTAssertEqual(h.presentation.projection?.entries.map(\.id), [absent.id])
        XCTAssertTrue(h.presentation.projection?.entries[0].isMissing == true)
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testSavedRowBeforeQueryChangeCannotAdoptTheNewProjection() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let original = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.question(a.id), from: original)
        h.presentation.queryChangeAction(in: index)("beta")
        saved()
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertEqual(h.state.phase, .selecting)
        let current = try XCTUnwrap(h.presentation.projection)
        h.presentation.selectionAction(.question(b.id), from: current)()
        XCTAssertEqual(h.attempts.map { $0.0 }, [b.id])
        XCTAssertEqual(h.state.phase, .checking)
    }

    func testQueryABAAndClearCannotReviveAnOldRenderedRow() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.question(b.id), from: old)
        h.presentation.queryChangeAction(in: index)("alpha")
        let narrowed = try XCTUnwrap(h.presentation.projection)
        h.presentation.resetAction(from: narrowed)()
        XCTAssertEqual(h.presentation.filter, Filter())
        XCTAssertEqual(h.presentation.projection?.entries.map(\.id), [a.id, b.id])
        XCTAssertNotEqual(h.presentation.projection?.id, old.id)
        saved()
        XCTAssertTrue(h.attempts.isEmpty)
        let fresh = try XCTUnwrap(h.presentation.projection)
        h.presentation.selectionAction(.question(b.id), from: fresh)()
        XCTAssertEqual(h.attempts.count, 1)
    }

    func testSavedClearCannotEraseANewerQuery() throws {
        let h = try Harness([question(1, text: "alpha beta")])
        let index = try h.openIndex()
        let edit = h.presentation.queryChangeAction(in: index)
        edit("alpha")
        let old = try XCTUnwrap(h.presentation.projection)
        let clear = h.presentation.resetAction(from: old)
        edit("beta")
        let current = try XCTUnwrap(h.presentation.projection).id
        clear()
        XCTAssertEqual(h.presentation.filter.query, "beta")
        XCTAssertEqual(h.presentation.projection?.id, current)
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testClearFactoryIsOneUseAndKeepsTheCompleteOriginalWorkingSet() throws {
        let questions = try [question(1), question(2, kind: .question, state: .resolved)]
        let h = try Harness(questions)
        let index = try h.openIndex()
        h.presentation.queryChangeAction(in: index)("no-match")
        h.presentation.kindChangeAction(in: index)(.proofToCheck)
        h.presentation.includesResolvedChangeAction(in: index)(false)
        h.presentation.availabilityChangeAction(in: index)(.missing)
        let rendered = try XCTUnwrap(h.presentation.projection)
        XCTAssertTrue(rendered.entries.isEmpty)
        let clear = h.presentation.resetAction(from: rendered)
        clear()
        let cleared = try XCTUnwrap(h.presentation.projection).id
        clear()
        XCTAssertEqual(h.presentation.filter, Filter())
        XCTAssertEqual(h.presentation.projection?.id, cleared)
        XCTAssertEqual(h.presentation.projection?.entries.map(\.id), questions.map(\.id))
        XCTAssertEqual(h.state.entries.map(\.question), questions)
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testReturnFactoryFromEmptyFilterUsesTheOriginalOriginAndRead() throws {
        let a = try question(1), origin = try question(2)
        let h = try Harness([a, origin], at: origin.id)
        let outer = h.state.reviewID
        let index = try h.openIndex()
        h.presentation.queryChangeAction(in: index)("not-present")
        let rendered = try XCTUnwrap(h.presentation.projection)
        XCTAssertTrue(rendered.entries.isEmpty)
        h.presentation.selectionAction(.origin, from: rendered)()
        XCTAssertEqual(h.attempts.map { $0.0 }, [origin.id])
        let request = try XCTUnwrap(h.pending)
        XCTAssertEqual(request.source.id, origin.id)
        XCTAssertEqual(request.target.id, origin.id)
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertTrue(try h.accept([origin, a]))
        XCTAssertEqual(h.state.current.id, origin.id)
        XCTAssertEqual(h.state.reviewID, outer)
        XCTAssertEqual(h.state.entries.map(\.id), [a.id, origin.id])
    }

    func testSavedReturnCannotBorrowAChangedFilter() throws {
        let h = try Harness([question(1), question(2)])
        let index = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.origin, from: old)
        h.presentation.includesResolvedChangeAction(in: index)(false)
        saved()
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(h.state.phase, .selecting)
        XCTAssertFalse(h.presentation.isAdmitting)
    }

    func testDisplayedUUIDGateRejectsAFilteredOutTargetBeforeOriginalAdmission() throws {
        let shown = try question(1, text: "shown"), hidden = try question(2, text: "hidden")
        let h = try Harness([shown, hidden])
        let index = try h.openIndex()
        h.presentation.queryChangeAction(in: index)("shown")
        let rendered = try XCTUnwrap(h.presentation.projection)
        h.presentation.selectionAction(.question(hidden.id), from: rendered)()
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertNotNil(h.presentation.error)
        XCTAssertFalse(h.presentation.isAdmitting)
        XCTAssertEqual(h.state.navigationIndex?.id, index.id)
    }

    func testRenderedSelectionRetainsEveryHiddenPayloadForTheOriginalRead() throws {
        let shown = try question(1, text: "shown"), hidden = try question(2, text: "é hidden")
        let h = try Harness([shown, hidden])
        let index = try h.openIndex()
        h.presentation.queryChangeAction(in: index)("shown")
        let rendered = try XCTUnwrap(h.presentation.projection)
        h.presentation.selectionAction(.question(shown.id), from: rendered)()
        let request = try XCTUnwrap(h.pending)
        var changed = hidden; changed.text = "e\u{301} hidden"
        XCTAssertThrowsError(try request.validate(questions: [shown, changed],
                                                 spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [shown, hidden, hidden],
                                                 spaceID: "space", objectID: "document"))
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertTrue(h.presentation.isAdmitting)
        XCTAssertTrue(h.state.fail(request))
        XCTAssertTrue(h.state.needsRefresh)
        XCTAssertNil(h.state.navigationIndex)
        XCTAssertFalse(h.presentation.canEditFilter)
        XCTAssertEqual(h.state.entries.map(\.id), [shown.id, hidden.id])
    }

    func testTwoRenderedRowsAndReturnCannotQueueMoreThanOneOriginalAdmission() throws {
        let a = try question(1), b = try question(2), c = try question(3)
        let h = try Harness([a, b, c])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let first = h.presentation.selectionAction(.question(b.id), from: rendered)
        let second = h.presentation.selectionAction(.question(c.id), from: rendered)
        let back = h.presentation.selectionAction(.origin, from: rendered)
        first(); second(); back(); first()
        XCTAssertEqual(h.attempts.map { $0.0 }, [b.id])
        XCTAssertEqual(h.pending?.target.id, b.id)
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertTrue(h.presentation.isAdmitting)
        XCTAssertTrue(h.boundarySawAdmission)
    }

    func testAdmissionIsConsumedBeforeAReentrantOriginalBoundaryCallback() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let second = h.presentation.selectionAction(.origin, from: rendered)
        h.reentrantAdmission = { second() }
        h.presentation.selectionAction(.question(b.id), from: rendered)()
        XCTAssertTrue(h.boundarySawAdmission)
        XCTAssertEqual(h.attempts.count, 1)
        XCTAssertEqual(h.pending?.target.id, b.id)
        XCTAssertEqual(h.state.phase, .checking)
    }

    func testSuspendedReadKeepsFiltersAndOtherRowsDisabledUntilOriginalAcceptance() async throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let edit = h.presentation.queryChangeAction(in: index)
        let second = h.presentation.selectionAction(.origin, from: rendered)
        h.presentation.selectionAction(.question(b.id), from: rendered)()
        let gate = SuspendedRead()
        let completion = Task { @MainActor in
            let response = await gate.read()
            return try h.accept(response)
        }
        await gate.waitUntilStarted()
        edit("alpha")
        h.presentation.resetAction(from: rendered)()
        second()
        XCTAssertEqual(h.presentation.filter, Filter())
        XCTAssertEqual(h.presentation.projection?.id, rendered.id)
        XCTAssertEqual(h.attempts.count, 1)
        XCTAssertFalse(h.presentation.canEditFilter)
        XCTAssertEqual(h.state.current.id, a.id)
        await gate.resume([b, a])
        let accepted = try await completion.value
        XCTAssertTrue(accepted)
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertNil(h.state.navigationIndex)
    }

    func testCloseDuringSuspendedReadUsesRealDismissCallbackAndRejectsLateAcceptance() async throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let review = h.state.reviewID
        var dismissals = 0
        let close = h.presentation.closeAction(from: rendered) {
            dismissals += 1
            h.state.hideReview(review)
        }
        h.presentation.selectionAction(.question(b.id), from: rendered)()
        let gate = SuspendedRead()
        let completion = Task { @MainActor in
            let response = await gate.read()
            return try h.accept(response)
        }
        await gate.waitUntilStarted()
        close()
        XCTAssertEqual(dismissals, 1)
        XCTAssertTrue(h.presentation.isRetired)
        XCTAssertEqual(h.state.phase, .retired)
        XCTAssertNil(h.state.reviewDidDismiss(review))
        await gate.resume([a, b])
        let accepted = try await completion.value
        XCTAssertFalse(accepted)
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertEqual(h.attempts.count, 1)
    }

    func testAuthorityLossBeforeRenderedActionDoesNotStartARead() throws {
        let h = try Harness([question(1), question(2)])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.origin, from: rendered)
        h.current = false
        saved()
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(h.state.phase, .selecting)
        XCTAssertFalse(h.presentation.canEditFilter)
        XCTAssertFalse(h.presentation.isAdmitting)
    }

    func testRefusedSavedActionCannotRetryWhenAuthorityLaterReturns() throws {
        let h = try Harness([question(1), question(2)])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.origin, from: rendered)
        h.current = false; saved()
        h.current = true; saved()
        XCTAssertTrue(h.attempts.isEmpty)
        h.presentation.selectionAction(.origin, from: rendered)()
        XCTAssertEqual(h.attempts.count, 1)
        XCTAssertEqual(h.state.phase, .checking)
    }

    func testCloseRemainsAvailableAfterAuthorityLossWithoutAcknowledgingARead() throws {
        let h = try Harness([question(1)])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        var closes = 0
        let close = h.presentation.closeAction(from: rendered) { closes += 1 }
        h.current = false
        close(); close()
        XCTAssertEqual(closes, 1)
        XCTAssertTrue(h.presentation.isRetired)
        XCTAssertNil(h.presentation.projection)
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(h.state.phase, .selecting, "Only the real sheet lifecycle retires the original study.")
    }

    func testSavedContinuousBindingsCannotBorrowAReappearedVisitWithTheSameIndex() throws {
        let h = try Harness([question(1), question(2)])
        let index = try h.openIndex()
        let query = h.presentation.queryChangeAction(in: index)
        let kind = h.presentation.kindChangeAction(in: index)
        let state = h.presentation.includesResolvedChangeAction(in: index)
        let availability = h.presentation.availabilityChangeAction(in: index)
        h.presentation.retire(in: index)
        h.presentation.activate(index)
        let current = try XCTUnwrap(h.presentation.projection).id
        query("stale"); kind(.question); state(false); availability(.missing)
        XCTAssertEqual(h.presentation.filter, Filter())
        XCTAssertEqual(h.presentation.projection?.id, current)
        h.presentation.queryChangeAction(in: index)("fresh")
        XCTAssertEqual(h.presentation.filter.query, "fresh")
        XCTAssertTrue(h.attempts.isEmpty)
    }

    func testRepeatedAppearanceDoesNotRenewOrInvalidateCurrentRenderedAction() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let index = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let action = h.presentation.selectionAction(.question(b.id), from: rendered)
        h.presentation.activate(index)
        h.presentation.activate(index)
        XCTAssertEqual(h.presentation.projection?.id, rendered.id)
        action()
        XCTAssertEqual(h.attempts.map { $0.0 }, [b.id])
        XCTAssertTrue(h.presentation.isAdmitting)
    }

    func testOldRenderedActionCannotAffectSameOriginAfterReturnAndNewIndex() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let first = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.question(b.id), from: old)
        h.presentation.selectionAction(.origin, from: old)()
        XCTAssertTrue(try h.accept([a, b]))
        let second = try h.openIndex()
        let current = try XCTUnwrap(h.presentation.projection)
        XCTAssertEqual(first.originQuestionID, second.originQuestionID)
        XCTAssertNotEqual(first.id, second.id)
        saved()
        XCTAssertEqual(h.attempts.count, 1)
        XCTAssertEqual(h.state.phase, .selecting)
        XCTAssertEqual(h.presentation.projection?.id, current.id)
        h.presentation.selectionAction(.question(b.id), from: current)()
        XCTAssertEqual(h.attempts.count, 2)
    }

    func testRetainedCloseFromIndexACannotCloseIndexBAfterReturn() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        _ = try h.openIndex()
        let first = try XCTUnwrap(h.presentation.projection)
        var closedA = 0, closedB = 0
        let savedClose = h.presentation.closeAction(from: first) { closedA += 1 }
        h.presentation.selectionAction(.origin, from: first)()
        XCTAssertTrue(try h.accept([a, b]))
        _ = try h.openIndex()
        let second = try XCTUnwrap(h.presentation.projection)
        savedClose()
        XCTAssertEqual(closedA, 0)
        XCTAssertFalse(h.presentation.isRetired)
        XCTAssertEqual(h.presentation.projection?.id, second.id)
        let freshClose = h.presentation.closeAction(from: second) { closedB += 1 }
        freshClose(); freshClose()
        XCTAssertEqual(closedB, 1)
        XCTAssertEqual(closedA, 0)
        XCTAssertTrue(h.presentation.isRetired)
    }

    func testRetainedCloseFromAFormerQueryCannotCloseTheNewRenderedProjection() throws {
        let h = try Harness([question(1)])
        let index = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        var closes = 0
        let saved = h.presentation.closeAction(from: old) { closes += 1 }
        h.presentation.queryChangeAction(in: index)("new query")
        saved()
        XCTAssertEqual(closes, 0)
        XCTAssertFalse(h.presentation.isRetired)
        XCTAssertNotNil(h.presentation.projection)
    }

    func testReplacementStudyWithSameQuestionsCannotBorrowOldRenderedCallbacks() throws {
        let questions = try [question(1), question(2)]
        let h = try Harness(questions)
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let row = h.presentation.selectionAction(.origin, from: rendered)
        var closes = 0
        let close = h.presentation.closeAction(from: rendered) { closes += 1 }
        h.state = try Study(questions: questions, spaceID: "space", objectID: "document",
                            snapshotID: h.state.snapshotID)
        let replacement = try XCTUnwrap(h.state.beginNavigationIndex())
        row(); close()
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(closes, 0)
        XCTAssertEqual(h.state.navigationIndex?.id, replacement.id)
        XCTAssertEqual(h.state.phase, .selecting)
        h.presentation.activate(replacement)
        XCTAssertEqual(h.presentation.projection?.index.id, replacement.id)
    }

    func testOriginalAdmissionRefusalIsVisibleAndNeverAutomaticallyRetried() throws {
        let h = try Harness([question(1), question(2)])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.origin, from: rendered)
        h.refusesAdmission = true
        saved(); saved()
        XCTAssertEqual(h.attempts.count, 1)
        XCTAssertNotNil(h.presentation.error)
        XCTAssertFalse(h.presentation.isAdmitting)
        XCTAssertEqual(h.state.phase, .selecting)
        XCTAssertNil(h.pending)
        h.refusesAdmission = false
        saved()
        XCTAssertEqual(h.attempts.count, 1)
        h.presentation.selectionAction(.origin, from: rendered)()
        XCTAssertEqual(h.attempts.count, 2)
        XCTAssertNil(h.presentation.error)
        XCTAssertTrue(h.presentation.isAdmitting)
    }

    func testCancellationBeforeActualFactoryInvocationCannotAdmitSelection() async throws {
        let h = try Harness([question(1), question(2)])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.origin, from: rendered)
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            saved()
        }
        await task.value
        XCTAssertTrue(h.attempts.isEmpty)
        XCTAssertEqual(h.state.phase, .selecting)
        saved()
        XCTAssertTrue(h.attempts.isEmpty, "A cancelled saved action does not become a retry ticket.")
    }

    func testMissingRowsRemainSelectableOnlyThroughTheOriginalMissingReadWitness() throws {
        let missing = try question(1, text: "retained"), present = try question(2)
        let h = try Harness([missing, present], at: present.id)
        try h.refresh([present])
        let index = try h.openIndex()
        h.presentation.availabilityChangeAction(in: index)(.missing)
        let rendered = try XCTUnwrap(h.presentation.projection)
        XCTAssertEqual(rendered.entries.map(\.id), [missing.id])
        XCTAssertTrue(rendered.entries[0].isMissing)
        h.presentation.selectionAction(.question(missing.id), from: rendered)()
        let request = try XCTUnwrap(h.pending)
        XCTAssertThrowsError(try request.validate(questions: [missing, present],
                                                 spaceID: "space", objectID: "document"))
        XCTAssertTrue(try h.accept([present]))
        XCTAssertTrue(h.state.current.isMissing)
        XCTAssertEqual(h.state.current.id, missing.id)
        XCTAssertNil(h.state.begin(.open))
        XCTAssertNil(h.state.begin(.edit))
    }

    func testRawQueryNormalizationCannotReviveAnEarlierRenderedAction() throws {
        let q = try question(1, text: "café")
        let h = try Harness([q])
        let index = try h.openIndex()
        let edit = h.presentation.queryChangeAction(in: index)
        edit("é")
        let old = try XCTUnwrap(h.presentation.projection)
        let saved = h.presentation.selectionAction(.question(q.id), from: old)
        edit("e\u{301}")
        let current = try XCTUnwrap(h.presentation.projection)
        XCTAssertEqual(old.entries, current.entries)
        XCTAssertNotEqual(old.filter, current.filter)
        XCTAssertNotEqual(old.id, current.id)
        saved()
        XCTAssertTrue(h.attempts.isEmpty)
        h.presentation.selectionAction(.question(q.id), from: current)()
        XCTAssertEqual(h.attempts.count, 1)
    }

    func testFailedOriginalReadRequiresOriginalRefreshBeforeAnotherFilterVisit() throws {
        let questions = try [question(1), question(2)]
        let h = try Harness(questions)
        let oldIndex = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        let edit = h.presentation.queryChangeAction(in: oldIndex)
        h.presentation.selectionAction(.origin, from: old)()
        let pending = try XCTUnwrap(h.pending)
        XCTAssertTrue(h.state.fail(pending))
        XCTAssertTrue(h.state.needsRefresh)
        XCTAssertNil(h.state.beginNavigationIndex())
        edit("cannot adopt failed read")
        XCTAssertEqual(h.presentation.filter, Filter())
        try h.refresh(questions)
        let newIndex = try h.openIndex()
        XCTAssertNotEqual(newIndex.snapshotID, oldIndex.snapshotID)
        edit("still stale")
        XCTAssertEqual(h.presentation.filter, Filter())
        h.presentation.queryChangeAction(in: newIndex)("current")
        XCTAssertEqual(h.presentation.filter.query, "current")
        XCTAssertEqual(h.attempts.count, 1)
    }

    func testRetiringAnOldIndexCannotRetireTheCurrentReplacement() throws {
        let questions = try [question(1), question(2)]
        let h = try Harness(questions)
        let oldIndex = try h.openIndex()
        let old = try XCTUnwrap(h.presentation.projection)
        h.presentation.selectionAction(.origin, from: old)()
        XCTAssertTrue(try h.accept(questions))
        let current = try h.openIndex()
        let projection = try XCTUnwrap(h.presentation.projection).id
        h.presentation.retire(in: oldIndex)
        XCTAssertFalse(h.presentation.isRetired)
        XCTAssertEqual(h.presentation.projection?.id, projection)
        XCTAssertEqual(h.presentation.projection?.index.id, current.id)
        XCTAssertTrue(h.presentation.canEditFilter)
    }
}
