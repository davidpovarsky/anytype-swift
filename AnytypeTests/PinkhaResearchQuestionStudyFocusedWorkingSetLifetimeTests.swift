import Foundation
import XCTest
import PinkhaKit
@testable import Anytype

/// Exercises the actual production index and card factories against original
/// Core requests. Controlled read responses model the boundary; they do not
/// claim native persistence, a rendered SwiftUI run, or a save/dismissal ACK.
@MainActor
final class PinkhaResearchQuestionStudyFocusedWorkingSetLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy
    private typealias Filter = Study.NavigationFilter
    private typealias Index = PinkhaResearchQuestionStudyFilterPresentation
    private typealias Cards = PinkhaResearchQuestionStudyCardActions

    private func question(_ n: Int, text: String? = nil, kind: PinkhaQuestionKind = .needsStudy,
                          state: PinkhaQuestionState = .open, resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", n))!,
                  spaceID: "space", objectID: "document", blockID: "block-\(n)",
                  text: text ?? "Question \(n) — קושיה", kind: kind, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(n)))
    }

    @MainActor
    private final class Harness {
        var state: Study
        var present = true
        var current = true
        var editable = true
        var refusesFocus = false
        var pending: Study.Action?
        var pendingRefresh: Study.Refresh?
        var focusAttempts = 0
        var ordinarySelections = 0
        var commands: [Study.ActionKind] = []
        var contents: [UUID] = []
        var refreshCalls = 0
        var stateChangeCalls = 0
        var indexCalls = 0
        var removalCallbacks = 0
        var clearCalls = 0
        var boundarySawAdmission = false
        var reentrantFocus: (() -> Void)?

        var isCurrent: Bool { current && !state.needsRefresh && state.phase != .retired }

        lazy var index: Index = Index(boundary: .init(
            study: { [weak self] in
                guard let self, self.present else { return nil }
                return self.state
            },
            isCurrent: { [weak self] in self?.isCurrent == true },
            select: { [weak self] id, ticket in
                guard let self else { return false }
                self.ordinarySelections += 1
                self.pending = self.state.beginSelection(id, from: ticket)
                return self.pending != nil
            },
            beginFocusedStudy: { [weak self] projection, filter in
                guard let self else { return false }
                self.focusAttempts += 1
                self.boundarySawAdmission = self.index.isAdmitting
                self.reentrantFocus?()
                guard !self.refusesFocus else { return false }
                do {
                    self.pending = try self.state.beginFocusedStudy(from: projection, currentFilter: filter)
                    return self.pending != nil
                } catch { return false }
            }))

        var cards: Cards {
            Cards(boundary: .init(
                study: { [weak self] in
                    guard let self, self.present else { return nil }
                    return self.state
                },
                isCurrent: { [weak self] in self?.isCurrent == true },
                canEdit: { [weak self] in self?.editable == true },
                perform: { [weak self] kind, content in
                    guard let self else { return }
                    self.commands.append(kind)
                    self.contents.append(content)
                    self.pending = self.state.begin(kind)
                },
                refresh: { [weak self] content in
                    guard let self else { return }
                    self.refreshCalls += 1
                    self.contents.append(content)
                    self.pendingRefresh = self.state.beginRefresh()
                },
                changeState: { [weak self] content in
                    guard let self else { return }
                    self.stateChangeCalls += 1
                    self.contents.append(content)
                    self.pending = self.state.beginStateChange(from: content)
                },
                showIndex: { [weak self] content in
                    guard let self else { return }
                    self.indexCalls += 1
                    self.contents.append(content)
                    _ = self.state.beginNavigationIndex()
                },
                removalCompleted: { [weak self] entry, content in
                    guard let self else { return }
                    self.removalCallbacks += 1
                    self.contents.append(content)
                    self.pendingRefresh = self.state.beginRefreshAfterRemoval(of: entry, from: content)
                },
                clearFocus: { [weak self] card in
                    guard let self else { return }
                    self.clearCalls += 1
                    _ = self.state.clearFocusedWorkingSet(from: card)
                }))
        }

        init(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil) throws {
            state = try .init(questions: questions, spaceID: "space", objectID: "document",
                              snapshotID: UUID(), startingAt: id)
        }

        func openIndex() throws -> Study.NavigationIndex {
            let ticket = try XCTUnwrap(state.beginNavigationIndex())
            index.activate(ticket)
            return ticket
        }

        func setFilter(_ filter: Filter, ticket: Study.NavigationIndex) {
            index.queryChangeAction(in: ticket)(filter.query)
            index.kindChangeAction(in: ticket)(filter.questionKind)
            index.includesResolvedChangeAction(in: ticket)(filter.includesResolved)
            index.availabilityChangeAction(in: ticket)(filter.availability)
        }

        @discardableResult
        func accept(_ questions: [PinkhaOpenQuestion]) throws -> Bool {
            let request = try XCTUnwrap(pending)
            try request.validate(questions: questions, spaceID: "space", objectID: "document")
            pending = nil
            return state.accept(request)
        }

        func completeRefresh(_ questions: [PinkhaOpenQuestion]) throws {
            let request = try XCTUnwrap(pendingRefresh)
            XCTAssertTrue(try state.complete(request, questions: questions, snapshotID: UUID(),
                                             spaceID: "space", objectID: "document"))
            pendingRefresh = nil
        }

        func focus(_ filter: Filter, questions: [PinkhaOpenQuestion]) throws {
            let ticket = try openIndex()
            setFilter(filter, ticket: ticket)
            let rendered = try XCTUnwrap(index.projection)
            index.focusedStudyAction(from: rendered)()
            XCTAssertTrue(try accept(questions))
            index.retire(in: ticket)
        }

        var totalCardCalls: Int {
            commands.count + refreshCalls + stateChangeCalls + indexCalls + removalCallbacks + clearCalls
        }
    }

    private actor SuspendedRead {
        private var started = false
        private var waiters: [CheckedContinuation<Void, Never>] = []
        private var response: CheckedContinuation<[PinkhaOpenQuestion], Never>?

        func read() async -> [PinkhaOpenQuestion] {
            started = true
            let pending = waiters
            waiters.removeAll()
            pending.forEach { $0.resume() }
            return await withCheckedContinuation { response = $0 }
        }

        func waitUntilStarted() async {
            if started { return }
            await withCheckedContinuation { waiters.append($0) }
        }

        func resume(_ questions: [PinkhaOpenQuestion]) {
            let pending = response
            response = nil
            pending?.resume(returning: questions)
        }
    }

    func testActualFocusButtonConsumesAdmissionBeforeTheOriginalReadBoundary() throws {
        let a = try question(1, text: "match"), b = try question(2, text: "hidden")
        let h = try Harness([a, b])
        let ticket = try h.openIndex()
        h.setFilter(.init(query: "match"), ticket: ticket)
        let rendered = try XCTUnwrap(h.index.projection)
        let action = h.index.focusedStudyAction(from: rendered)
        action()
        action()
        XCTAssertEqual(h.focusAttempts, 1)
        XCTAssertTrue(h.boundarySawAdmission)
        XCTAssertTrue(h.index.isAdmitting)
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.pending?.target.id, a.id)
        XCTAssertEqual(h.ordinarySelections, 0)
        XCTAssertTrue(try h.accept([a, b]))
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [a.id])
    }

    func testReentrantActualFocusCallbackCannotAdmitASecondRead() throws {
        let questions = try [question(1), question(2)]
        let h = try Harness(questions)
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.index.projection)
        let second = h.index.focusedStudyAction(from: rendered)
        h.reentrantFocus = second
        h.index.focusedStudyAction(from: rendered)()
        XCTAssertEqual(h.focusAttempts, 1)
        XCTAssertTrue(h.boundarySawAdmission)
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertNotNil(h.pending)
        XCTAssertTrue(try h.accept(questions))
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, questions.map(\.id))
    }

    func testSavedFocusCannotAdoptAChangedQueryKindStateOrAvailability() throws {
        let questions = try [question(1, text: "alpha", kind: .proofToCheck),
                             question(2, text: "beta")]
        for change in 0..<4 {
            let h = try Harness(questions)
            let ticket = try h.openIndex()
            let old = try XCTUnwrap(h.index.projection)
            let saved = h.index.focusedStudyAction(from: old)
            switch change {
            case 0: h.index.queryChangeAction(in: ticket)("alpha")
            case 1: h.index.kindChangeAction(in: ticket)(.proofToCheck)
            case 2: h.index.includesResolvedChangeAction(in: ticket)(false)
            default: h.index.availabilityChangeAction(in: ticket)(.available)
            }
            saved()
            XCTAssertEqual(h.focusAttempts, 0)
            XCTAssertNil(h.pending)
            XCTAssertFalse(h.index.isAdmitting)
            XCTAssertNil(h.state.focusedWorkingSet)
            XCTAssertNotEqual(h.index.projection?.id, old.id)
        }
    }

    func testQueryABARoundTripAndResetDoNotReviveSavedFocusButton() throws {
        let h = try Harness([question(1, text: "alpha")])
        let ticket = try h.openIndex()
        let old = try XCTUnwrap(h.index.projection)
        let saved = h.index.focusedStudyAction(from: old)
        h.index.queryChangeAction(in: ticket)("alpha")
        let narrowed = try XCTUnwrap(h.index.projection)
        h.index.resetAction(from: narrowed)()
        XCTAssertEqual(h.index.filter, Filter())
        XCTAssertNotEqual(h.index.projection?.id, old.id)
        saved()
        XCTAssertEqual(h.focusAttempts, 0)
        let fresh = try XCTUnwrap(h.index.projection)
        h.index.focusedStudyAction(from: fresh)()
        XCTAssertEqual(h.focusAttempts, 1)
    }

    func testSavedFocusAfterIndexRetirementCannotAdoptTheNextVisit() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let oldTicket = try h.openIndex()
        let old = try XCTUnwrap(h.index.projection)
        let saved = h.index.focusedStudyAction(from: old)
        h.index.selectionAction(.origin, from: old)()
        XCTAssertTrue(try h.accept([a, b]))
        h.index.retire(in: oldTicket)
        let newTicket = try h.openIndex()
        XCTAssertNotEqual(oldTicket.id, newTicket.id)
        saved()
        XCTAssertEqual(h.focusAttempts, 0)
        XCTAssertEqual(h.state.navigationIndex?.id, newTicket.id)
        h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))()
        XCTAssertEqual(h.focusAttempts, 1)
    }

    func testActualEmptyMatchButtonDoesNotCallOriginalAdmission() throws {
        let h = try Harness([question(1, text: "present")])
        let ticket = try h.openIndex()
        h.index.queryChangeAction(in: ticket)("absent")
        let rendered = try XCTUnwrap(h.index.projection)
        XCTAssertTrue(rendered.entries.isEmpty)
        h.index.focusedStudyAction(from: rendered)()
        XCTAssertEqual(h.focusAttempts, 0)
        XCTAssertNil(h.pending)
        XCTAssertFalse(h.index.isAdmitting)
        XCTAssertEqual(h.state.phase, .selecting)
    }

    func testRefusedFocusAdmissionRemainsVisibleAndDoesNotClaimAReadSuccess() throws {
        let h = try Harness([question(1)])
        _ = try h.openIndex()
        h.refusesFocus = true
        let action = h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))
        action()
        XCTAssertEqual(h.focusAttempts, 1)
        XCTAssertFalse(h.index.isAdmitting)
        XCTAssertNotNil(h.index.error)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.phase, .selecting)
        h.refusesFocus = false
        action()
        XCTAssertEqual(h.focusAttempts, 1)
        h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))()
        XCTAssertEqual(h.focusAttempts, 2)
        XCTAssertEqual(h.state.phase, .checking)
    }

    func testMissingOrStaleParentCannotAdmitFocusFromSavedOriginalButton() throws {
        for missing in [false, true] {
            let h = try Harness([question(1)])
            _ = try h.openIndex()
            let saved = h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))
            if missing { h.present = false } else { h.current = false }
            saved()
            XCTAssertEqual(h.focusAttempts, 0)
            XCTAssertNil(h.pending)
            XCTAssertNil(h.state.focusedWorkingSet)
            h.present = true
            h.current = true
            saved()
            XCTAssertEqual(h.focusAttempts, 0)
        }
    }

    func testCancelledActualFocusButtonNeverBeginsTheOriginalRead() async throws {
        let h = try Harness([question(1)])
        _ = try h.openIndex()
        let action = h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            action()
        }
        await task.value
        XCTAssertEqual(h.focusAttempts, 0)
        XCTAssertNil(h.pending)
        XCTAssertEqual(h.state.phase, .selecting)
        action()
        XCTAssertEqual(h.focusAttempts, 0)
    }

    func testFocusedPreviousNextButtonsUseOriginalFullActionAndCapturedOrder() throws {
        let a = try question(9, text: "match"), b = try question(1, text: "hidden")
        let c = try question(7, text: "match")
        let questions = [a, b, c]
        let h = try Harness(questions)
        try h.focus(.init(query: "match"), questions: questions)
        let next = h.cards.action(.perform(.next), from: h.state.renderedCard)
        next()
        XCTAssertEqual(h.commands, [.next])
        XCTAssertEqual(h.pending?.source.id, a.id)
        XCTAssertEqual(h.pending?.target.id, c.id)
        XCTAssertTrue(try h.accept(questions))
        XCTAssertEqual(h.state.index, 2)
        h.cards.action(.perform(.previous), from: h.state.renderedCard)()
        XCTAssertEqual(h.pending?.target.id, a.id)
        XCTAssertTrue(try h.accept(questions))
        XCTAssertEqual(h.state.entries.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [a.id, c.id])
    }

    func testEverySavedActualCardCallbackFromACannotOperateOnB() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let card = h.state.renderedCard
        let commands: [Cards.Command] = [
            .perform(.previous), .perform(.next), .perform(.open), .perform(.edit),
            .refresh, .changeState, .showIndex, .removalCompleted(h.state.current), .clearFocus
        ]
        let saved = commands.map { h.cards.action($0, from: card) }
        h.cards.action(.perform(.next), from: card)()
        XCTAssertTrue(try h.accept([a, b]))
        let count = h.totalCardCalls, current = h.state.current
        saved.forEach { $0() }
        XCTAssertEqual(h.totalCardCalls, count)
        XCTAssertEqual(h.state.current, current)
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertEqual(h.state.phase, .reviewing)
        XCTAssertNil(h.pending)
        XCTAssertNil(h.pendingRefresh)
    }

    func testSavedAActionDoesNotReviveAfterSuccessfulAToBToA() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let original = h.state.renderedCard
        let savedOpen = h.cards.action(.perform(.open), from: original)
        h.cards.action(.perform(.next), from: original)()
        XCTAssertTrue(try h.accept([a, b]))
        h.cards.action(.perform(.previous), from: h.state.renderedCard)()
        XCTAssertTrue(try h.accept([a, b]))
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertEqual(h.state.reviewContentID, original.contentID)
        let count = h.totalCardCalls
        savedOpen()
        XCTAssertEqual(h.totalCardCalls, count)
        let freshOpen = h.cards.action(.perform(.open), from: h.state.renderedCard)
        freshOpen()
        freshOpen()
        XCTAssertEqual(h.commands, [.next, .previous, .open])
        XCTAssertEqual(h.pending?.target.question, a)
    }

    func testSavedCardCannotActAfterAcceptedRefreshOfTheSameUUID() throws {
        let a = try question(1)
        let h = try Harness([a])
        let card = h.state.renderedCard
        let open = h.cards.action(.perform(.open), from: card)
        let edit = h.cards.action(.perform(.edit), from: card)
        let stateChange = h.cards.action(.changeState, from: card)
        let showIndex = h.cards.action(.showIndex, from: card)
        h.cards.action(.refresh, from: card)()
        try h.completeRefresh([a])
        XCTAssertEqual(h.state.current.id, card.questionID)
        XCTAssertNotEqual(h.state.snapshotID, card.snapshotID)
        let count = h.totalCardCalls
        [open, edit, stateChange, showIndex].forEach { $0() }
        XCTAssertEqual(h.totalCardCalls, count)
        h.cards.action(.perform(.open), from: h.state.renderedCard)()
        XCTAssertEqual(h.pending?.target.id, a.id)
    }

    func testSavedCardCannotActAfterRealEditorDismissalAndAcceptedReturn() throws {
        let a = try question(1, text: "match"), b = try question(2, text: "match")
        let h = try Harness([a, b])
        try h.focus(.init(query: "match"), questions: [a, b])
        let card = h.state.renderedCard
        let staleOpen = h.cards.action(.perform(.open), from: card)
        let staleRefresh = h.cards.action(.refresh, from: card)
        h.cards.action(.perform(.edit), from: card)()
        let edit = try XCTUnwrap(h.pending)
        XCTAssertTrue(try h.accept([a, b]))
        XCTAssertNil(h.state.admitEditor(edit))
        let afterDismiss = try XCTUnwrap(h.state.reviewDidDismiss(card.reviewID))
        try afterDismiss.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(h.state.admitEditor(afterDismiss))
        h.pendingRefresh = try XCTUnwrap(h.state.editorDidDismiss(editor.id))
        try h.completeRefresh([a, b])
        XCTAssertNotEqual(h.state.reviewID, card.reviewID)
        let count = h.totalCardCalls
        staleOpen()
        staleRefresh()
        XCTAssertEqual(h.totalCardCalls, count)
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [a.id, b.id])
        h.cards.action(.perform(.open), from: h.state.renderedCard)()
        XCTAssertEqual(h.pending?.target.id, a.id)
    }

    func testSavedCardCannotAdoptReplacementSessionWithSameScopeUUIDAndSnapshot() throws {
        let a = try question(1)
        let h = try Harness([a])
        let card = h.state.renderedCard
        let saved = h.cards.action(.perform(.open), from: card)
        h.state = try Study(questions: [a], spaceID: "space", objectID: "document", snapshotID: card.snapshotID)
        saved()
        XCTAssertTrue(h.commands.isEmpty)
        XCTAssertNil(h.pending)
        XCTAssertNotEqual(h.state.id, card.sessionID)
        h.cards.action(.perform(.open), from: h.state.renderedCard)()
        XCTAssertEqual(h.commands, [.open])
    }

    func testActualIndexRoundTripRetiresCardActionsEvenForTheSameQuestion() throws {
        let a = try question(1)
        let h = try Harness([a])
        let old = h.state.renderedCard
        let saved = h.cards.action(.changeState, from: old)
        h.cards.action(.showIndex, from: old)()
        let ticket = try XCTUnwrap(h.state.navigationIndex)
        h.index.activate(ticket)
        let rendered = try XCTUnwrap(h.index.projection)
        h.index.selectionAction(.origin, from: rendered)()
        XCTAssertTrue(try h.accept([a]))
        h.index.retire(in: ticket)
        saved()
        XCTAssertEqual(h.stateChangeCalls, 0)
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertNotEqual(h.state.reviewContentID, old.contentID)
        h.cards.action(.changeState, from: h.state.renderedCard)()
        XCTAssertEqual(h.stateChangeCalls, 1)
    }

    func testActualClearKeepsCurrentQuestionAndRestoresOriginalNeighborsOnce() throws {
        let a = try question(1, text: "no"), b = try question(2, text: "yes"), c = try question(3, text: "no")
        let h = try Harness([a, b, c])
        try h.focus(.init(query: "yes"), questions: [a, b, c])
        let entries = h.state.entries, card = h.state.renderedCard
        let clear = h.cards.action(.clearFocus, from: card)
        clear()
        clear()
        XCTAssertEqual(h.clearCalls, 1)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertEqual(h.state.entries, entries)
        XCTAssertTrue(h.state.hasPrevious)
        XCTAssertTrue(h.state.hasNext)
        XCTAssertNil(h.pending)
        XCTAssertNil(h.pendingRefresh)
    }

    func testSavedClearCannotClearASecondFocusAfterOriginalIndexTransition() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        let h = try Harness([a, b])
        try h.focus(.init(query: "alpha"), questions: [a, b])
        let clear = h.cards.action(.clearFocus, from: h.state.renderedCard)
        try h.focus(.init(query: "beta"), questions: [a, b])
        let second = h.state.focusedWorkingSet?.id
        clear()
        XCTAssertEqual(h.clearCalls, 0)
        XCTAssertEqual(h.state.focusedWorkingSet?.id, second)
        XCTAssertEqual(h.state.focusedWorkingSet?.filter.query, "beta")
        XCTAssertEqual(h.state.current.id, b.id)
    }

    func testBusyActualCardCallbacksCannotChangeFocusOrStartAnotherOperation() throws {
        let questions = try [question(1), question(2)]
        let h = try Harness(questions)
        try h.focus(.init(), questions: questions)
        let card = h.state.renderedCard
        let next = h.cards.action(.perform(.next), from: card)
        let clear = h.cards.action(.clearFocus, from: card)
        let refresh = h.cards.action(.refresh, from: card)
        let change = h.cards.action(.changeState, from: card)
        next()
        clear()
        refresh()
        change()
        XCTAssertEqual(h.commands, [.next])
        XCTAssertEqual(h.clearCalls, 0)
        XCTAssertEqual(h.refreshCalls, 0)
        XCTAssertEqual(h.stateChangeCalls, 0)
        XCTAssertEqual(h.state.phase, .checking)
        XCTAssertNotNil(h.state.focusedWorkingSet)
    }

    func testSeparatelyRenderedSameCardActionsCannotDoubleAdmitBeforeAwait() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let card = h.state.renderedCard
        let first = h.cards.action(.perform(.next), from: card)
        let second = h.cards.action(.perform(.open), from: card)
        first()
        second()
        XCTAssertEqual(h.commands, [.next])
        XCTAssertEqual(h.pending?.target.id, b.id)
        XCTAssertTrue(try h.accept([a, b]))
        second()
        XCTAssertEqual(h.commands, [.next])
        XCTAssertNil(h.pending)
    }

    func testReadOnlyBlocksActualEditAndStateWriteButPreservesOriginalOpen() throws {
        let a = try question(1)
        let h = try Harness([a])
        h.editable = false
        let card = h.state.renderedCard
        let edit = h.cards.action(.perform(.edit), from: card)
        let change = h.cards.action(.changeState, from: card)
        edit()
        change()
        XCTAssertTrue(h.commands.isEmpty)
        XCTAssertEqual(h.stateChangeCalls, 0)
        h.cards.action(.perform(.open), from: card)()
        XCTAssertEqual(h.commands, [.open])
        XCTAssertTrue(try h.accept([a]))
        h.editable = true
        edit()
        change()
        XCTAssertEqual(h.commands, [.open])
        XCTAssertEqual(h.stateChangeCalls, 0)
        h.cards.action(.changeState, from: h.state.renderedCard)()
        XCTAssertEqual(h.stateChangeCalls, 1)
    }

    func testStaleAuthorityBlocksCardAdmissionButAllowsOriginalRefreshRequest() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        h.current = false
        let card = h.state.renderedCard
        let savedOpen = h.cards.action(.perform(.open), from: card)
        savedOpen()
        h.cards.action(.showIndex, from: card)()
        h.cards.action(.changeState, from: card)()
        XCTAssertTrue(h.commands.isEmpty)
        XCTAssertEqual(h.indexCalls, 0)
        XCTAssertEqual(h.stateChangeCalls, 0)
        h.cards.action(.refresh, from: card)()
        XCTAssertEqual(h.refreshCalls, 1)
        XCTAssertEqual(h.state.phase, .refreshing)
        h.current = true
        try h.completeRefresh([a, b])
        savedOpen()
        XCTAssertTrue(h.commands.isEmpty)
        h.cards.action(.perform(.open), from: h.state.renderedCard)()
        XCTAssertEqual(h.commands, [.open])
    }

    func testCancelledNewCardCommandDoesNotStartAnOperation() async throws {
        let h = try Harness([question(1)])
        let action = h.cards.action(.perform(.open), from: h.state.renderedCard)
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            action()
        }
        await task.value
        XCTAssertTrue(h.commands.isEmpty)
        XCTAssertNil(h.pending)
        action()
        XCTAssertTrue(h.commands.isEmpty)
    }

    func testOriginalAcknowledgedRemovalIsNotReinterpretedAsCancellation() async throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let action = h.cards.action(.removalCompleted(h.state.current), from: h.state.renderedCard)
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            action()
        }
        await task.value
        XCTAssertEqual(h.removalCallbacks, 1)
        XCTAssertNotNil(h.pendingRefresh)
        XCTAssertEqual(h.state.phase, .refreshing)
        XCTAssertEqual(h.state.entries.map(\.question), [a, b])
        try h.completeRefresh([b])
        XCTAssertTrue(h.state.current.isMissing)
        XCTAssertEqual(h.state.current.id, a.id)
        action()
        XCTAssertEqual(h.removalCallbacks, 1)
    }

    func testSavedAcknowledgementCannotRefreshANewerAcceptedCard() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let old = h.cards.action(.removalCompleted(h.state.current), from: h.state.renderedCard)
        h.cards.action(.perform(.next), from: h.state.renderedCard)()
        XCTAssertTrue(try h.accept([a, b]))
        old()
        XCTAssertEqual(h.removalCallbacks, 0)
        XCTAssertNil(h.pendingRefresh)
        XCTAssertEqual(h.state.current.id, b.id)
    }

    func testActualCardFactoryRejectsDepartureWithoutSamplingAReplacementParent() throws {
        let h = try Harness([question(1)])
        let saved = h.cards.action(.perform(.open), from: h.state.renderedCard)
        h.present = false
        saved()
        h.present = true
        saved()
        XCTAssertTrue(h.commands.isEmpty)
        XCTAssertNil(h.pending)
        h.cards.action(.perform(.open), from: h.state.renderedCard)()
        XCTAssertEqual(h.commands, [.open])
    }

    func testActualShowIndexRestoresAcceptedFocusCriteriaInOriginalPresentation() throws {
        let a = try question(1, text: "alpha", kind: .proofToCheck)
        let b = try question(2, text: "beta")
        let filter = Filter(query: "alpha", questionKind: .proofToCheck,
                            includesResolved: false, availability: .available)
        let h = try Harness([a, b])
        try h.focus(filter, questions: [a, b])
        h.cards.action(.showIndex, from: h.state.renderedCard)()
        let ticket = try XCTUnwrap(h.state.navigationIndex)
        h.index.activate(ticket)
        XCTAssertEqual(h.index.filter, filter)
        XCTAssertEqual(h.index.projection?.entries.map(\.id), [a.id])
        XCTAssertEqual(h.index.projection?.capturedCount, 2)
        XCTAssertEqual(h.state.entries.map(\.id), [a.id, b.id])
    }

    func testActualOrdinaryRowSelectionKeepsFocusInsteadOfSilentlyStudyingNewMatches() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        let h = try Harness([a, b])
        try h.focus(.init(query: "alpha"), questions: [a, b])
        let focusID = h.state.focusedWorkingSet?.id
        let ticket = try h.openIndex()
        h.index.queryChangeAction(in: ticket)("beta")
        let rendered = try XCTUnwrap(h.index.projection)
        h.index.selectionAction(.question(b.id), from: rendered)()
        XCTAssertTrue(try h.accept([a, b]))
        XCTAssertEqual(h.ordinarySelections, 1)
        XCTAssertEqual(h.focusAttempts, 1)
        XCTAssertEqual(h.state.focusedWorkingSet?.id, focusID)
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [a.id])
        XCTAssertEqual(h.state.current.id, b.id)
    }

    func testActualRefreshLeavesZeroMatchesHonestAndClearKeepsTheCurrentQuestion() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b], at: b.id)
        try h.focus(.init(includesResolved: false), questions: [a, b])
        var ra = a, rb = b
        ra.state = .resolved
        rb.state = .resolved
        h.cards.action(.refresh, from: h.state.renderedCard)()
        try h.completeRefresh([ra, rb])
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [])
        XCTAssertFalse(h.state.hasPrevious)
        XCTAssertFalse(h.state.hasNext)
        XCTAssertFalse(h.state.needsRefresh)
        h.cards.action(.clearFocus, from: h.state.renderedCard)()
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.current.id, b.id)
        XCTAssertTrue(h.state.hasPrevious)
        XCTAssertEqual(h.state.entries.map(\.id), [a.id, b.id])
    }

    func testActualStateWriteUsesOriginalReadWriteAcknowledgementAndRefreshBoundaries() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        try h.focus(.init(includesResolved: false), questions: [a, b])
        let before = h.state.focusedWorkingSet?.id
        let change = h.cards.action(.changeState, from: h.state.renderedCard)
        change()
        let request = try XCTUnwrap(h.pending)
        XCTAssertEqual(request.kind, .changeState)
        try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let updated = try XCTUnwrap(h.state.beginStateWrite(request, at: Date(timeIntervalSince1970: 555)))
        XCTAssertEqual(h.state.focusedWorkingSet?.id, before)
        XCTAssertEqual(h.state.current.question.state, .open)
        h.pendingRefresh = try XCTUnwrap(h.state.completeStateWrite(request))
        XCTAssertEqual(h.state.focusedWorkingSet?.id, before)
        try h.completeRefresh([updated, b])
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertEqual(h.state.current.question.state, .resolved)
        XCTAssertEqual(h.state.focusedWorkingSet?.questionIDs, [b.id])
        change()
        XCTAssertEqual(h.stateChangeCalls, 1)
    }

    func testSuspendedActualFocusReadRejectsRetirementBeforeLateSuccess() async throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        _ = try h.openIndex()
        h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))()
        let request = try XCTUnwrap(h.pending)
        let gate = SuspendedRead()
        let operation = Task { @MainActor in
            let rows = await gate.read()
            try request.validate(questions: rows, spaceID: "space", objectID: "document")
            try Task.checkCancellation()
            return h.state.accept(request)
        }
        await gate.waitUntilStarted()
        h.state.retire()
        await gate.resume([a, b])
        let accepted = try await operation.value
        XCTAssertFalse(accepted)
        XCTAssertEqual(h.state.phase, .retired)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertNil(h.state.visibleReviewID)
    }

    func testSuspendedFocusReadChecksHiddenPayloadBeforeAdoptingDisplayedTarget() async throws {
        let a = try question(1, text: "match"), hidden = try question(2, text: "hidden")
        let h = try Harness([a, hidden])
        let ticket = try h.openIndex()
        h.index.queryChangeAction(in: ticket)("match")
        h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))()
        let request = try XCTUnwrap(h.pending)
        let gate = SuspendedRead()
        let operation = Task { @MainActor in
            let rows = await gate.read()
            do {
                try request.validate(questions: rows, spaceID: "space", objectID: "document")
                try Task.checkCancellation()
                return h.state.accept(request)
            } catch {
                _ = h.state.fail(request)
                return false
            }
        }
        await gate.waitUntilStarted()
        var changed = hidden
        changed.resolution = "new native payload outside the focus"
        await gate.resume([a, changed])
        let accepted = await operation.value
        XCTAssertFalse(accepted)
        XCTAssertTrue(h.state.needsRefresh)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.current.question, a)
        XCTAssertEqual(h.state.entries.map(\.question), [a, hidden])
    }

    func testCancelledAdmittedFocusReadDoesNotClaimAcceptance() async throws {
        let a = try question(1)
        let h = try Harness([a])
        _ = try h.openIndex()
        h.index.focusedStudyAction(from: try XCTUnwrap(h.index.projection))()
        let request = try XCTUnwrap(h.pending)
        let gate = SuspendedRead()
        let operation = Task { @MainActor in
            let rows = await gate.read()
            do {
                try request.validate(questions: rows, spaceID: "space", objectID: "document")
                try Task.checkCancellation()
                return h.state.accept(request)
            } catch {
                _ = h.state.fail(request)
                return false
            }
        }
        await gate.waitUntilStarted()
        operation.cancel()
        await gate.resume([a])
        let accepted = await operation.value
        XCTAssertFalse(accepted)
        XCTAssertTrue(h.state.needsRefresh)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.phase, .reviewing)
    }

    func testActualIndexCloseWhileFocusReadIsPendingRetiresOnlyItsMatchingVisit() async throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        _ = try h.openIndex()
        let rendered = try XCTUnwrap(h.index.projection)
        var dismissals = 0
        let close = h.index.closeAction(from: rendered) {
            dismissals += 1
            h.state.hideReview(h.state.reviewID)
        }
        h.index.focusedStudyAction(from: rendered)()
        let request = try XCTUnwrap(h.pending)
        let gate = SuspendedRead()
        let operation = Task { @MainActor in
            let rows = await gate.read()
            try request.validate(questions: rows, spaceID: "space", objectID: "document")
            return h.state.accept(request)
        }
        await gate.waitUntilStarted()
        close()
        close()
        XCTAssertEqual(dismissals, 1)
        XCTAssertTrue(h.index.isRetired)
        XCTAssertEqual(h.state.phase, .retired)
        await gate.resume([a, b])
        let accepted = try await operation.value
        XCTAssertFalse(accepted)
        XCTAssertNil(h.state.focusedWorkingSet)
    }

    func testSavedIndexCloseCannotDismissAReplacementFocusedIndex() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let first = try h.openIndex()
        let rendered = try XCTUnwrap(h.index.projection)
        var dismissals = 0
        let savedClose = h.index.closeAction(from: rendered) { dismissals += 1 }
        h.index.focusedStudyAction(from: rendered)()
        XCTAssertTrue(try h.accept([a, b]))
        h.index.retire(in: first)
        let second = try h.openIndex()
        savedClose()
        XCTAssertEqual(dismissals, 0)
        XCTAssertFalse(h.index.isRetired)
        XCTAssertEqual(h.state.navigationIndex?.id, second.id)
        let currentClose = h.index.closeAction(from: try XCTUnwrap(h.index.projection)) { dismissals += 1 }
        currentClose()
        XCTAssertEqual(dismissals, 1)
    }

    func testSuspendedFocusedNeighborCannotAcceptIntoAReplacementOriginalSession() async throws {
        let a = try question(1, text: "match"), hidden = try question(2, text: "hidden")
        let b = try question(3, text: "match")
        let questions = [a, hidden, b]
        let h = try Harness(questions)
        try h.focus(.init(query: "match"), questions: questions)
        h.cards.action(.perform(.next), from: h.state.renderedCard)()
        let request = try XCTUnwrap(h.pending)
        let gate = SuspendedRead()
        let operation = Task { @MainActor in
            let rows = await gate.read()
            try request.validate(questions: rows, spaceID: "space", objectID: "document")
            return h.state.accept(request)
        }
        await gate.waitUntilStarted()
        h.state = try Study(questions: questions, spaceID: "space", objectID: "document", snapshotID: UUID())
        let replacement = h.state.id
        await gate.resume(questions)
        let accepted = try await operation.value
        XCTAssertFalse(accepted)
        XCTAssertEqual(h.state.id, replacement)
        XCTAssertEqual(h.state.current.id, a.id)
        XCTAssertNil(h.state.focusedWorkingSet)
        XCTAssertEqual(h.state.phase, .reviewing)
    }

    func testSavedPriorAndBusyRefreshCallbacksCannotBorrowTheFailedReadCard() throws {
        let a = try question(1), b = try question(2)
        let h = try Harness([a, b])
        let oldRefresh = h.cards.action(.refresh, from: h.state.renderedCard)
        h.cards.action(.perform(.next), from: h.state.renderedCard)()
        let request = try XCTUnwrap(h.pending)
        let busyRefresh = h.cards.action(.refresh, from: h.state.renderedCard)
        XCTAssertTrue(h.state.fail(request))
        h.pending = nil
        oldRefresh()
        busyRefresh()
        XCTAssertEqual(h.refreshCalls, 0)
        XCTAssertTrue(h.state.needsRefresh)
        h.cards.action(.refresh, from: h.state.renderedCard)()
        XCTAssertEqual(h.refreshCalls, 1)
        try h.completeRefresh([a, b])
        XCTAssertFalse(h.state.needsRefresh)
        XCTAssertEqual(h.state.current.id, a.id)
    }
}
