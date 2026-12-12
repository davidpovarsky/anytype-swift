import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Calls the production card-action, outer-dismiss and original QuotePlan
/// factories. Visit is only the retained presentation identity supplied to those
/// consumers; these fixtures do not construct a native owner or prove persistence.
@MainActor
final class PinkhaResearchSourceStudyQuotePreparationLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias State = PinkhaResearchSourceStudyState
    private typealias Origin = PinkhaResearchSourceStudyQuotePreparation
    private typealias CardAction = PinkhaResearchSourceStudyQuoteAction
    private typealias Handoff = PinkhaResearchSourceStudyQuoteHandoff
    private typealias Presentation = PinkhaResearchQuotePlanPresentation
    private typealias Plan = PinkhaResearchQuotePlan

    private func source(_ number: Int = 0, id: UUID = UUID(), text: String = "needle",
                        linkOnly: Bool = false, qualified: Bool = true) throws -> PinkhaCollectedSource {
        let edition = qualified
            ? #"{"family":"hebrew","language":"he","title":"Miqra according to the Masorah"}"#
            : "legacy-unqualified"
        let context: [String: Any] = ["canonicalRef": "Genesis 1:26", "editionID": edition,
            "providerID": "sefaria", "sectionRef": "Genesis 1", "stableBookID": "Genesis"]
        let fields: [String: Any] = ["providerID": "sefaria", "canonicalRef": "Genesis 1:26",
            "hebrewRef": "בראשית א:כו", "sectionRef": "Genesis 1", "text": text,
            "versionTitle": "Miqra according to the Masorah", "license": "CC-BY-SA", "direction": "rtl",
            "rawProviderPayload": "{\"fixture\":\"explicit consumer boundary\"}",
            "retrievedAt": 818055230.268865, "sourceContext": context]
        let transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys]))
        let association = TorahAssociationItem(kind: .ref, role: .context, providerID: transfer.providerID,
            externalID: transfer.canonicalRef, canonicalKey: transfer.canonicalRef,
            labelHe: transfer.hebrewRef ?? "", labelEn: transfer.canonicalRef)
        return try .init(id: id, association: association, excerpt: linkOnly ? nil : transfer,
            permitsExcerptRetention: true, collectedAt: Date(timeIntervalSince1970: Double(number)),
            sourceContext: transfer.sourceContext)
    }

    private enum Refusal: Error { case snapshot, read, write }
    private final class Owner {}

    @MainActor
    private final class Visit {
        let id = UUID()
        var state = State()
        var closed = false
    }

    @MainActor
    private final class Harness {
        let presentation = Presentation()
        let handoff = Handoff()
        var owner = Owner()
        var sources: [PinkhaCollectedSource]
        var snapshot: UUID? = UUID()
        var space = "é"
        var object = "é"
        var group = ""
        var target: String? = "é"
        var editable = true
        var loading = false
        var saving = false
        var parentVisible = true
        var competingModal = false
        var currentStudy: Visit?
        var refuseRetirement = false
        var refuseSnapshot = false
        var cardRetirements = 0
        var outerRetirements = 0
        var outerClears = 0
        var reads: [Plan.Input] = []
        var liveReads = 0
        var writes: [Plan.Request] = []
        var liveWrites = 0
        var readHook: ((Plan.Input) async throws -> Void)?
        var writeHook: ((Plan.Request) async throws -> Void)?

        init(_ sources: [PinkhaCollectedSource]) { self.sources = sources }

        var context: Presentation.Context {
            .init(owner: owner, spaceID: space, objectID: object, group: group,
                  targetBlockID: target, snapshotID: snapshot, canEdit: editable,
                  isLoading: loading, isSaving: saving,
                  modalFree: currentStudy == nil && !competingModal)
        }

        func input() throws -> Plan.Input {
            guard let snapshot else { throw Refusal.snapshot }
            return try .init(sources: sources, group: group, spaceID: space,
                             objectID: object, sourceSnapshotID: snapshot)
        }

        func validate(_ input: Plan.Input) throws {
            guard !refuseSnapshot, editable, !loading, !saving,
                  input.sourceSnapshotID == snapshot else { throw Refusal.snapshot }
            try input.validateScope(spaceID: space, objectID: object, group: group)
        }

        var binding: Presentation.Binding {
            .init(context: { self.context }, input: { try self.input() },
                  validateSnapshot: { try self.validate($0) }, read: { input in
                self.reads.append(input)
                self.liveReads += 1
                defer { self.liveReads -= 1 }
                try self.validate(input)
                try input.validateSources(self.sources, spaceID: self.space, objectID: self.object, group: self.group)
                try await self.readHook?(input)
                // The production consumer must independently rebind full input
                // after this suspension; the test adapter does not do it for it.
                try self.validate(input)
            }, insert: { request in
                self.writes.append(request)
                self.liveWrites += 1
                defer { self.liveWrites -= 1 }
                try await self.writeHook?(request)
                self.snapshot = UUID()
            })
        }

        func appear() {
            parentVisible = true
            presentation.appear(binding)
            handoff.observe(context, study: currentStudy, studyID: currentStudy?.id)
        }

        func observe() {
            presentation.observe(context)
            handoff.observe(context, study: currentStudy, studyID: currentStudy?.id)
        }

        func disappear() {
            parentVisible = false
            handoff.retire()
            presentation.disappear()
            currentStudy?.closed = true
            currentStudy?.state.discard()
        }

        func beginStudy(focus: String? = nil, observeEntry: Bool = true) throws -> Visit {
            let visit = Visit()
            let current = try input()
            let request = visit.state.begin(try Study(input: current))
            guard try visit.state.complete(request, current: current) else { throw Refusal.read }
            if let focus {
                let card = try XCTUnwrap(visit.state.presentation)
                let index = try XCTUnwrap(visit.state.beginIndex(from: card.id))
                let request = try XCTUnwrap(visit.state.focus(matching: focus, from: index.id))
                guard try visit.state.complete(request, current: current) else { throw Refusal.read }
            }
            currentStudy = visit
            if observeEntry { observe() }
            return visit
        }

        func admits(_ visit: Visit) -> Bool {
            parentVisible && currentStudy === visit && !visit.closed
                && !competingModal && !presentation.isActive
        }

        func stage(_ visit: Visit) -> CardAction.Stage {
            handoff.stageAction(study: visit, studyID: visit.id, presentation: presentation,
                binding: binding, isCurrentStudy: { [weak self, weak visit] in
                    guard let self, let visit else { return false }
                    return self.admits(visit)
                })
        }

        func cardAction(_ visit: Visit, _ selection: Origin.Selection = .currentCapture) throws -> CardAction {
            let card = try XCTUnwrap(visit.state.presentation)
            return try XCTUnwrap(CardAction.make(selection, from: card,
                state: { [weak visit] in visit?.state },
                isCurrent: { [weak self, weak visit] in
                    guard let self, let visit else { return false }
                    return self.admits(visit)
                }, retire: { [weak self, weak visit] in
                    guard let self, let visit, !self.refuseRetirement else { return false }
                    self.cardRetirements += 1
                    visit.state.discard()
                    visit.closed = true
                    return true
                }, stage: stage(visit)))
        }

        func outer(_ visit: Visit) -> () -> Void {
            handoff.outerDismissAction(study: visit, studyID: visit.id,
                currentStudy: { self.currentStudy },
                retire: {
                    self.outerRetirements += 1
                    visit.closed = true
                    visit.state.discard()
                }, clear: {
                    self.outerClears += 1
                    self.currentStudy = nil
                }, presentation: presentation, binding: binding)
        }

        func cardDisappeared(_ visit: Visit) {
            visit.closed = true
            visit.state.discard()
        }

        func nilCardBinding(_ visit: Visit) {
            guard currentStudy === visit else { return }
            visit.closed = true
            visit.state.discard()
        }

        func action(_ command: Presentation.Command) -> () -> Void {
            presentation.action(command, binding: binding)
        }
    }

    private actor Gate {
        var entered = false
        var released = false
        var continuation: CheckedContinuation<Void, Never>?
        func pause() async {
            guard !released else { return }
            await withCheckedContinuation { value in continuation = value; entered = true }
        }
        func waitUntilEntered() async -> Bool {
            for _ in 0..<2_000 {
                if entered { return true }
                await Task.yield()
            }
            return false
        }
        func release() { released = true; continuation?.resume(); continuation = nil }
    }

    private func settled(_ condition: @MainActor () -> Bool) async -> Bool {
        for _ in 0..<2_000 {
            if condition() { return true }
            await Task.yield()
        }
        return false
    }

    private func preparedByStudy(_ h: Harness, focus: String? = nil) async throws -> Plan {
        h.appear()
        let visit = try h.beginStudy(focus: focus)
        let action = try h.cardAction(visit, focus == nil ? .currentCapture : .focusedCaptures)
        let outer = h.outer(visit)
        XCTAssertTrue(action.invoke())
        outer()
        let finished = await settled { !h.presentation.isPreparing && h.liveReads == 0 }
        XCTAssertTrue(finished)
        return try XCTUnwrap(h.presentation.plan)
    }

    private func preparedOrdinarily(_ h: Harness) async throws -> Plan {
        h.appear()
        h.presentation.prepareAction(h.binding)()
        let finished = await settled { !h.presentation.isPreparing && h.liveReads == 0 }
        XCTAssertTrue(finished)
        return try XCTUnwrap(h.presentation.plan)
    }

    func testActualCardButtonStagesBeforeRetirementWithoutReadingOrWriting() throws {
        let a = try source(), hidden = try source(1, text: "elsewhere"), link = try source(2, linkOnly: true)
        let h = Harness([a, hidden, link])
        h.appear()
        let visit = try h.beginStudy()
        let complete = try h.input()
        let action = try h.cardAction(visit)
        XCTAssertTrue(action.invoke())
        XCTAssertEqual(action.origin.input, complete)
        XCTAssertEqual(h.handoff.pendingID, action.origin.id)
        XCTAssertEqual(h.handoff.pendingRequestedIDs, [a.id])
        XCTAssertTrue(h.currentStudy === visit)
        XCTAssertNil(visit.state.presentation)
        XCTAssertFalse(h.context.modalFree)
        XCTAssertEqual(h.cardRetirements, 1)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
        XCTAssertNil(h.presentation.plan)
        XCTAssertFalse(h.presentation.isPreparing)
    }

    func testNilBindingAndCardDisappearanceDoNotReplaceTheRealOuterDismissReceipt() async throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        let outer = h.outer(visit)
        let action = try h.cardAction(visit)
        XCTAssertTrue(action.invoke())
        h.nilCardBinding(visit)
        h.cardDisappeared(visit)
        h.observe()
        XCTAssertTrue(h.currentStudy === visit)
        XCTAssertFalse(h.context.ready)
        XCTAssertEqual(h.handoff.pendingID, action.origin.id)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertFalse(h.presentation.isPreparing)
        outer()
        let finished = await settled { !h.presentation.isPreparing && h.liveReads == 0 }
        XCTAssertTrue(finished)
        XCTAssertNil(h.currentStudy)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertEqual(h.presentation.plan?.selectedIDs, action.origin.requestedIDs)
        XCTAssertEqual(h.presentation.plan?.phase, .selecting)
        outer()
        XCTAssertEqual(h.outerClears, 1)
        XCTAssertEqual(h.outerRetirements, 1)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testOuterDismissFirstThenLateOldCallbacksCannotClearTheNextStudy() async throws {
        let h = Harness([try source(), try source(1)])
        h.appear()
        let a = try h.beginStudy()
        let outerA = h.outer(a)
        XCTAssertTrue(try h.cardAction(a).invoke())
        outerA()
        let finished = await settled { !h.presentation.isPreparing && h.liveReads == 0 }
        XCTAssertTrue(finished)
        h.presentation.closeAction(h.binding)()
        let b = try h.beginStudy()
        let bCard = try XCTUnwrap(b.state.presentation)
        h.nilCardBinding(a)
        h.cardDisappeared(a)
        outerA()
        XCTAssertTrue(h.currentStudy === b)
        XCTAssertEqual(b.state.presentation?.id, bCard.id)
        XCTAssertFalse(b.closed)
        XCTAssertEqual(h.outerClears, 1)
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.handoff.pendingID)
    }

    func testTwoRenderedButtonsAndRepeatedInvocationCreateOnlyOnePendingIntent() throws {
        let h = Harness([try source(), try source(1)])
        h.appear()
        let visit = try h.beginStudy(focus: "needle")
        let current = try h.cardAction(visit)
        let focused = try h.cardAction(visit, .focusedCaptures)
        XCTAssertTrue(current.invoke())
        XCTAssertFalse(current.invoke())
        XCTAssertFalse(focused.invoke())
        XCTAssertEqual(h.handoff.pendingID, current.origin.id)
        XCTAssertEqual(h.handoff.pendingRequestedIDs, current.origin.requestedIDs)
        XCTAssertEqual(h.cardRetirements, 1)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testSavedCardButtonCannotAdoptMoveRefreshOrFocusReplacement() throws {
        for replacement in 0..<3 {
            let h = Harness([try source(), try source(1)])
            h.appear()
            let visit = try h.beginStudy()
            let old = try h.cardAction(visit)
            let card = try XCTUnwrap(visit.state.presentation)
            let request: State.Request
            if replacement == 0 {
                request = try XCTUnwrap(visit.state.move(.next, from: card.id))
            } else if replacement == 1 {
                request = try XCTUnwrap(visit.state.refresh(from: card.id))
            } else {
                let index = try XCTUnwrap(visit.state.beginIndex(from: card.id))
                request = try XCTUnwrap(visit.state.focus(matching: "needle", from: index.id))
            }
            XCTAssertFalse(old.invoke())
            XCTAssertTrue(try visit.state.complete(request, current: h.input()))
            XCTAssertFalse(old.invoke())
            XCTAssertFalse(visit.closed)
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertEqual(h.cardRetirements, 0)
            XCTAssertTrue(h.reads.isEmpty)
        }
    }

    func testSavedCardFromClosedStudyCannotAdoptASecondVisitWithIdenticalInput() throws {
        let h = Harness([try source()])
        h.appear()
        let a = try h.beginStudy()
        let old = try h.cardAction(a)
        h.outer(a)()
        let b = try h.beginStudy()
        let bCard = try XCTUnwrap(b.state.presentation)
        XCTAssertFalse(old.invoke())
        XCTAssertTrue(h.currentStudy === b)
        XCTAssertEqual(b.state.presentation?.id, bCard.id)
        XCTAssertFalse(b.closed)
        XCTAssertEqual(h.cardRetirements, 0)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testSavedParentStageCannotResampleAReplacementStudyOrigin() throws {
        let h = Harness([try source()])
        h.appear()
        let a = try h.beginStudy()
        let savedStage = h.stage(a)
        h.outer(a)()
        let b = try h.beginStudy()
        let bCard = try XCTUnwrap(b.state.presentation)
        let bOrigin = try XCTUnwrap(Origin(state: b.state, from: bCard.id, selection: .currentCapture))
        var retireCalls = 0
        XCTAssertFalse(savedStage(bOrigin, { retireCalls += 1; return true }))
        XCTAssertEqual(retireCalls, 0)
        XCTAssertTrue(h.currentStudy === b)
        XCTAssertEqual(b.state.presentation?.id, bCard.id)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testSavedOuterDismissCannotConsumeTheNextStudyPendingIntent() throws {
        let h = Harness([try source()])
        h.appear()
        let a = try h.beginStudy()
        let oldOuter = h.outer(a)
        oldOuter()
        let b = try h.beginStudy()
        let actionB = try h.cardAction(b)
        XCTAssertTrue(actionB.invoke())
        oldOuter()
        XCTAssertTrue(h.currentStudy === b)
        XCTAssertEqual(h.handoff.pendingID, actionB.origin.id)
        XCTAssertEqual(h.outerClears, 1)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testOrdinaryStudyCloseCreatesNoPlanAndLeavesOriginalPreparationAvailable() async throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        h.nilCardBinding(visit)
        h.outer(visit)()
        h.observe()
        XCTAssertNil(h.currentStudy)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertNil(h.presentation.plan)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.presentation.canStart)
        let plan = try await preparedOrdinarily(h)
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertTrue(plan.selectedIDs.isEmpty)
        XCTAssertTrue(h.presentation.preparationRequestedIDs.isEmpty)
        XCTAssertTrue(h.presentation.unavailablePreparationIDs.isEmpty)
        XCTAssertEqual(h.reads.count, 1)
    }

    func testRefusedCardRetirementClearsOnlyItsIntentAndStartsNoPreparation() throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        let card = try XCTUnwrap(visit.state.presentation)
        let action = try h.cardAction(visit)
        h.refuseRetirement = true
        XCTAssertFalse(action.invoke())
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertEqual(visit.state.presentation?.id, card.id)
        XCTAssertFalse(visit.closed)
        XCTAssertTrue(h.currentStudy === visit)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertEqual(h.cardRetirements, 0)
        XCTAssertFalse(action.invoke())
    }

    func testRenderedActionRejectsReadOnlyLoadingSavingAndCompetingModalBeforeAdmission() throws {
        let changes: [(Harness) -> Void] = [
            { $0.editable = false }, { $0.loading = true },
            { $0.saving = true }, { $0.competingModal = true }
        ]
        for change in changes {
            let h = Harness([try source()])
            h.appear()
            let visit = try h.beginStudy()
            let card = try XCTUnwrap(visit.state.presentation)
            let action = try h.cardAction(visit)
            change(h)
            XCTAssertFalse(action.invoke())
            XCTAssertEqual(visit.state.presentation?.id, card.id)
            XCTAssertFalse(visit.closed)
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertTrue(h.reads.isEmpty)
            XCTAssertTrue(h.writes.isEmpty)
        }
    }

    func testRenderedActionRejectsOwnerRawScopeTargetAndSnapshotReplacementWithoutObservation() throws {
        let changes: [(Harness) -> Void] = [
            { $0.owner = Owner() }, { $0.space = "e\u{301}" },
            { $0.object = "e\u{301}" }, { $0.target = "e\u{301}" },
            { $0.snapshot = UUID() }
        ]
        for change in changes {
            let h = Harness([try source()])
            h.appear()
            let visit = try h.beginStudy()
            let action = try h.cardAction(visit)
            change(h)
            XCTAssertFalse(action.invoke())
            XCTAssertFalse(visit.closed)
            XCTAssertEqual(h.cardRetirements, 0)
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertTrue(h.reads.isEmpty)
        }
    }

    func testHiddenFullGroupChangeBeforeAdmissionLeavesTheRenderedCardUntouched() throws {
        let a = try source(), hidden = try source(1, text: "hidden")
        let h = Harness([a, hidden])
        h.appear()
        let visit = try h.beginStudy()
        let card = try XCTUnwrap(visit.state.presentation)
        let action = try h.cardAction(visit)
        h.sources[1] = try source(1, id: hidden.id, text: "changed outside the requested capture")
        XCTAssertFalse(action.invoke())
        XCTAssertEqual(visit.state.presentation?.id, card.id)
        XCTAssertFalse(visit.closed)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertNotNil(h.handoff.error)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testHiddenFullGroupChangeBetweenStageAndOuterDismissRejectsPreparation() throws {
        let a = try source(), hidden = try source(1, text: "hidden")
        let h = Harness([a, hidden])
        h.appear()
        let visit = try h.beginStudy()
        let outer = h.outer(visit)
        XCTAssertTrue(try h.cardAction(visit).invoke())
        h.sources[1] = try source(1, id: hidden.id, text: "changed after staging")
        outer()
        XCTAssertNil(h.currentStudy)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertNotNil(h.handoff.error)
        XCTAssertNil(h.presentation.plan)
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testOuterReceiptRejectsReplacedOwnerTargetSnapshotAndNewModal() throws {
        let changes: [(Harness) -> Void] = [
            { $0.owner = Owner() }, { $0.target = "another target" },
            { $0.snapshot = UUID() }, { $0.competingModal = true },
            { $0.editable = false }, { $0.loading = true }, { $0.saving = true }
        ]
        for change in changes {
            let h = Harness([try source()])
            h.appear()
            let visit = try h.beginStudy()
            let outer = h.outer(visit)
            XCTAssertTrue(try h.cardAction(visit).invoke())
            change(h)
            outer()
            XCTAssertNil(h.currentStudy)
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertNotNil(h.handoff.error)
            XCTAssertFalse(h.presentation.isPreparing)
            XCTAssertNil(h.presentation.plan)
            XCTAssertTrue(h.reads.isEmpty)
            XCTAssertTrue(h.writes.isEmpty)
        }
    }

    func testParentRetirementAndDisappearanceInvalidatePendingPreparation() throws {
        for disappear in [false, true] {
            let h = Harness([try source()])
            h.appear()
            let visit = try h.beginStudy()
            let outer = h.outer(visit)
            XCTAssertTrue(try h.cardAction(visit).invoke())
            if disappear { h.disappear() }
            else { h.handoff.retire(); h.presentation.retire() }
            outer()
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertNil(h.presentation.plan)
            XCTAssertFalse(h.presentation.isPreparing)
            XCTAssertTrue(h.reads.isEmpty)
            XCTAssertTrue(h.writes.isEmpty)
        }
    }

    func testObservedTargetAwayAndBackCannotReviveAcceptedPendingIntent() throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        let outer = h.outer(visit)
        XCTAssertTrue(try h.cardAction(visit).invoke())
        let originalTarget = h.target
        h.target = "temporary replacement"
        h.observe()
        h.target = originalTarget
        h.observe()
        XCTAssertNil(h.handoff.pendingID)
        outer()
        XCTAssertNil(h.presentation.plan)
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testFocusedPreparationUsesOriginalEligibilityAndKeepsHiddenCompleteWitness() async throws {
        let a = try source(), hidden = try source(1, text: "elsewhere")
        let legacy = try source(2, qualified: false), link = try source(3, linkOnly: true)
        let b = try source(4, text: "NEEDLE")
        let h = Harness([a, hidden, legacy, link, b])
        let full = try h.input()
        let plan = try await preparedByStudy(h, focus: "needle")
        XCTAssertEqual(h.reads, [full])
        XCTAssertEqual(plan.input, full)
        XCTAssertEqual(plan.selectedIDs, [a.id, b.id])
        XCTAssertEqual(h.presentation.preparationRequestedIDs, [a.id, legacy.id, b.id])
        XCTAssertEqual(h.presentation.unavailablePreparationIDs, [legacy.id])
        XCTAssertTrue(plan.canSelect(a.id))
        XCTAssertFalse(plan.canSelect(legacy.id))
        XCTAssertEqual(plan.input.sources.map(\.id), [a.id, hidden.id, legacy.id, link.id, b.id])
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertNil(plan.currentID)
        XCTAssertNil(plan.activeAttemptID)
        XCTAssertTrue(plan.outcomes.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testUnavailableCurrentCaptureIsReportedWithoutSelectingAnotherCapture() async throws {
        let legacy = try source(qualified: false), eligible = try source(1)
        let h = Harness([legacy, eligible])
        let plan = try await preparedByStudy(h)
        XCTAssertEqual(h.presentation.preparationRequestedIDs, [legacy.id])
        XCTAssertEqual(h.presentation.unavailablePreparationIDs, [legacy.id])
        XCTAssertTrue(plan.selectedIDs.isEmpty)
        XCTAssertTrue(plan.canSelect(eligible.id))
        XCTAssertEqual(plan.input.sources.map(\.id), [legacy.id, eligible.id])
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testCurrentCapturePreparationSelectsOnlyThatCaptureFromTheWholeGroup() async throws {
        let a = try source(), b = try source(1), link = try source(2, linkOnly: true)
        let h = Harness([a, b, link])
        let plan = try await preparedByStudy(h)
        XCTAssertEqual(plan.selectedIDs, [a.id])
        XCTAssertEqual(h.presentation.preparationRequestedIDs, [a.id])
        XCTAssertTrue(h.presentation.unavailablePreparationIDs.isEmpty)
        XCTAssertEqual(plan.input.sources.map(\.id), [a.id, b.id, link.id])
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testSuspendedPreparationRejectsChangedAuthorityAndReadinessWithoutReopening() async throws {
        let changes: [(Harness) -> Void] = [
            { $0.owner = Owner() }, { $0.target = "replacement" },
            { $0.snapshot = UUID() }, { $0.competingModal = true },
            { $0.editable = false }, { $0.loading = true }, { $0.saving = true }
        ]
        for change in changes {
            let h = Harness([try source()])
            let gate = Gate()
            h.readHook = { _ in await gate.pause() }
            h.appear()
            let visit = try h.beginStudy()
            let outer = h.outer(visit)
            XCTAssertTrue(try h.cardAction(visit).invoke())
            outer()
            let entered = await gate.waitUntilEntered()
            XCTAssertTrue(entered)
            change(h)
            await gate.release()
            let drained = await settled { h.liveReads == 0 && !h.presentation.isPreparing }
            XCTAssertTrue(drained)
            XCTAssertNil(h.presentation.plan)
            XCTAssertNil(h.handoff.pendingID)
            XCTAssertTrue(h.writes.isEmpty)
            outer()
            XCTAssertEqual(h.reads.count, 1)
        }
    }

    func testConsumerRevalidatesHiddenPayloadAndCompleteOrderAfterSuspendedRead() async throws {
        for reorder in [false, true] {
            let a = try source(), hidden = try source(1, text: "hidden")
            let h = Harness([a, hidden])
            let complete = try h.input()
            let gate = Gate()
            h.readHook = { _ in await gate.pause() }
            h.appear()
            let visit = try h.beginStudy()
            XCTAssertTrue(try h.cardAction(visit).invoke())
            h.outer(visit)()
            let entered = await gate.waitUntilEntered()
            XCTAssertTrue(entered)
            if reorder { h.sources.swapAt(0, 1) }
            else { h.sources[1] = try source(1, id: hidden.id, text: "changed during original read") }
            XCTAssertEqual(h.snapshot, complete.sourceSnapshotID)
            await gate.release()
            let drained = await settled { h.liveReads == 0 && !h.presentation.isPreparing }
            XCTAssertTrue(drained)
            XCTAssertEqual(h.reads, [complete])
            XCTAssertNil(h.presentation.plan)
            XCTAssertNotNil(h.presentation.error)
            XCTAssertTrue(h.presentation.preparationRequestedIDs.isEmpty)
            XCTAssertTrue(h.writes.isEmpty)
        }
    }

    func testReadFailureConsumesTheOuterReceiptAndDoesNotRetryAutomatically() async throws {
        let h = Harness([try source()])
        h.readHook = { _ in throw Refusal.read }
        h.appear()
        let visit = try h.beginStudy()
        let action = try h.cardAction(visit)
        let outer = h.outer(visit)
        XCTAssertTrue(action.invoke())
        outer()
        let drained = await settled { h.liveReads == 0 && !h.presentation.isPreparing }
        XCTAssertTrue(drained)
        XCTAssertNil(h.presentation.plan)
        XCTAssertNotNil(h.presentation.error)
        XCTAssertNil(h.handoff.pendingID)
        h.readHook = nil
        XCTAssertFalse(action.invoke())
        outer()
        h.observe()
        XCTAssertEqual(h.reads.count, 1)
        XCTAssertNil(h.presentation.plan)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testRetiredSuspendedTransferCannotOverwriteANewOrdinaryPlan() async throws {
        let h = Harness([try source()])
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.appear()
        let visit = try h.beginStudy()
        XCTAssertTrue(try h.cardAction(visit).invoke())
        h.outer(visit)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.handoff.retire()
        h.presentation.retire()
        h.readHook = nil
        h.presentation.prepareAction(h.binding)()
        let prepared = await settled { h.presentation.plan != nil && !h.presentation.isPreparing }
        XCTAssertTrue(prepared)
        let replacement = h.presentation.plan
        await gate.release()
        let drained = await settled { h.liveReads == 0 }
        XCTAssertTrue(drained)
        let plan = try XCTUnwrap(replacement)
        XCTAssertTrue(h.presentation.plan === plan)
        XCTAssertTrue(plan.selectedIDs.isEmpty)
        XCTAssertTrue(h.presentation.preparationRequestedIDs.isEmpty)
        XCTAssertTrue(h.presentation.unavailablePreparationIDs.isEmpty)
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testOriginalAdmittedWriteReservationSurvivesCloseAndBlocksStudyTransferUntilActualReturn() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await preparedOrdinarily(h)
        h.action(.toggle(a.id))()
        h.action(.beginReview)()
        let gate = Gate()
        h.writeHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.presentation.closeAction(h.binding)()
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertTrue(plan.isBusy)
        let visit = try h.beginStudy()
        let action = try h.cardAction(visit)
        XCTAssertFalse(action.invoke())
        XCTAssertFalse(visit.closed)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertTrue(h.presentation.plan === plan)
        XCTAssertEqual(h.writes.count, 1)
        await gate.release()
        let drained = await settled { h.liveWrites == 0 && !plan.isBusy }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertTrue(h.presentation.plan === plan)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertEqual(h.writes.count, 1)
    }

    func testUnconfirmedOriginalWriteRemainsABarrierAfterCloseAndStudyReentry() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await preparedOrdinarily(h)
        h.action(.toggle(a.id))()
        h.action(.beginReview)()
        h.writeHook = { _ in throw Refusal.write }
        h.action(.insert)()
        let drained = await settled { h.liveWrites == 0 && !plan.isBusy }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .unconfirmed)
        h.presentation.closeAction(h.binding)()
        XCTAssertTrue(h.presentation.hasUnconfirmedInsertion)
        let visit = try h.beginStudy()
        XCTAssertFalse(try h.cardAction(visit).invoke())
        XCTAssertFalse(visit.closed)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertTrue(h.presentation.hasUnconfirmedInsertion)
        XCTAssertTrue(h.presentation.plan === plan)
        XCTAssertEqual(h.writes.count, 1)
    }

    func testTransferredOrderRequiresExplicitReviewAndExactlyOneUserInsertionPerCapture() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await preparedByStudy(h, focus: "needle")
        h.action(.insert)()
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertTrue(h.writes.isEmpty)
        h.action(.beginReview)()
        XCTAssertEqual(plan.phase, .reviewing)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertTrue(h.writes.isEmpty)
        h.action(.insert)()
        let drained = await settled { !plan.isBusy && h.liveWrites == 0 && h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(h.writes.map(\.sourceID), [a.id])
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.outcomes[b.id], .pending)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertEqual(plan.phase, .reviewing)
        h.action(.insert)()
        XCTAssertEqual(h.writes.count, 1)
        h.action(.step(1))()
        XCTAssertEqual(plan.currentID, b.id)
        XCTAssertEqual(h.writes.count, 1)
        XCTAssertEqual(plan.input.sourceSnapshotID, h.snapshot)
    }

    func testOriginalReorderAndToggleRemainAvailableAfterTransferredSelection() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await preparedByStudy(h, focus: "needle")
        let complete = plan.input
        h.action(.move(b.id, -1))()
        XCTAssertEqual(plan.selectedIDs, [b.id, a.id])
        h.action(.toggle(a.id))()
        XCTAssertEqual(plan.selectedIDs, [b.id])
        h.action(.toggle(a.id))()
        XCTAssertEqual(plan.selectedIDs, [b.id, a.id])
        XCTAssertEqual(plan.input, complete)
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testCancelledActualCardActionIsConsumedWithoutStagingOrRetiring() async throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        let card = try XCTUnwrap(visit.state.presentation)
        let action = try h.cardAction(visit)
        let gate = Gate()
        let task = Task { @MainActor in
            await gate.pause()
            return action.invoke()
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        task.cancel()
        await gate.release()
        let accepted = await task.value
        XCTAssertFalse(accepted)
        XCTAssertTrue(action.hasBeenInvoked)
        XCTAssertFalse(action.invoke())
        XCTAssertEqual(visit.state.presentation?.id, card.id)
        XCTAssertFalse(visit.closed)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertEqual(h.cardRetirements, 0)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testFirstActualStudyObservationDoesNotInvalidateItsAlreadyRenderedFreshAction() throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy(observeEntry: false)
        let action = try h.cardAction(visit)
        h.observe()
        XCTAssertTrue(action.invoke())
        XCTAssertEqual(h.handoff.pendingID, action.origin.id)
        XCTAssertTrue(h.currentStudy === visit)
        XCTAssertTrue(h.reads.isEmpty)
        XCTAssertTrue(h.writes.isEmpty)
    }

    func testOriginalSnapshotValidationFailureDoesNotCloseTheCurrentCard() throws {
        let h = Harness([try source()])
        h.appear()
        let visit = try h.beginStudy()
        let card = try XCTUnwrap(visit.state.presentation)
        let action = try h.cardAction(visit)
        h.refuseSnapshot = true
        XCTAssertFalse(action.invoke())
        XCTAssertNotNil(h.handoff.error)
        XCTAssertNil(h.handoff.pendingID)
        XCTAssertEqual(visit.state.presentation?.id, card.id)
        XCTAssertFalse(visit.closed)
        XCTAssertEqual(h.cardRetirements, 0)
        XCTAssertTrue(h.reads.isEmpty)
    }

    func testOrdinaryPreparationAfterClosingTransferredPlanClearsTransferMetadata() async throws {
        let legacy = try source(qualified: false), eligible = try source(1)
        let h = Harness([legacy, eligible])
        let transferred = try await preparedByStudy(h)
        XCTAssertEqual(h.presentation.unavailablePreparationIDs, [legacy.id])
        h.presentation.closeAction(h.binding)()
        let ordinary = try await preparedOrdinarily(h)
        XCTAssertFalse(ordinary === transferred)
        XCTAssertEqual(transferred.phase, .retired)
        XCTAssertTrue(ordinary.selectedIDs.isEmpty)
        XCTAssertTrue(h.presentation.preparationRequestedIDs.isEmpty)
        XCTAssertTrue(h.presentation.unavailablePreparationIDs.isEmpty)
        XCTAssertEqual(ordinary.input.sources.map(\.id), [legacy.id, eligible.id])
        XCTAssertEqual(h.reads.count, 2)
        XCTAssertTrue(h.writes.isEmpty)
    }
}
