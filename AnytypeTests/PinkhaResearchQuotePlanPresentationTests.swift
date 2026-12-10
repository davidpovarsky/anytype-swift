import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Exercises the exact production callback factory and presentation adapter.
/// Dependencies return original DTOs and controlled ACK/errors. These fixtures
/// do not create an EditorDocumentWriteOwner or claim native persistence.
@MainActor
final class PinkhaResearchQuotePlanPresentationTests: XCTestCase {
    private typealias Presentation = PinkhaResearchQuotePlanPresentation
    private typealias Plan = PinkhaResearchQuotePlan

    private func source(_ number: Int = 0, text: String = "לכידה é",
                        linkOnly: Bool = false) throws -> PinkhaCollectedSource {
        let edition = #"{"family":"hebrew","language":"he","title":"Miqra according to the Masorah"}"#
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
        return try PinkhaCollectedSource(association: association, excerpt: linkOnly ? nil : transfer,
            permitsExcerptRetention: true, collectedAt: Date(timeIntervalSince1970: Double(number)),
            sourceContext: transfer.sourceContext)
    }

    private enum Refusal: Error { case snapshot, read, write }
    private final class Owner {}

    @MainActor
    private final class Harness {
        let presentation = Presentation()
        var owner = Owner()
        var sources: [PinkhaCollectedSource]
        var snapshot: UUID? = UUID()
        var space = "space"
        var object = "object"
        var group = ""
        var target: String? = "target"
        var editable = true
        var loading = false
        var saving = false
        var modalFree = true
        var reads = 0
        var liveReads = 0
        var writes: [Plan.Request] = []
        var liveWrites = 0
        var readHook: ((Plan.Input) async throws -> Void)?
        var writeHook: ((Plan.Request) async throws -> Void)?

        init(_ sources: [PinkhaCollectedSource]) { self.sources = sources }

        var context: Presentation.Context {
            .init(owner: owner, spaceID: space, objectID: object, group: group,
                  targetBlockID: target, snapshotID: snapshot, canEdit: editable,
                  isLoading: loading, isSaving: saving, modalFree: modalFree)
        }

        func input() throws -> Plan.Input {
            guard let snapshot else { throw Refusal.snapshot }
            return try .init(sources: sources, group: group, spaceID: space,
                             objectID: object, sourceSnapshotID: snapshot)
        }

        func validate(_ input: Plan.Input) throws {
            guard editable, !loading, !saving, input.sourceSnapshotID == snapshot else { throw Refusal.snapshot }
            try input.validateScope(spaceID: space, objectID: object, group: group)
        }

        var binding: Presentation.Binding {
            .init(context: { self.context }, input: { try self.input() },
                  validateSnapshot: { try self.validate($0) }, read: { input in
                self.reads += 1
                self.liveReads += 1
                defer { self.liveReads -= 1 }
                try self.validate(input)
                try input.validateSources(self.sources, spaceID: self.space, objectID: self.object, group: self.group)
                try await self.readHook?(input)
                try self.validate(input)
                try input.validateSources(self.sources, spaceID: self.space, objectID: self.object, group: self.group)
            }, insert: { request in
                self.writes.append(request)
                self.liveWrites += 1
                defer { self.liveWrites -= 1 }
                try await self.writeHook?(request)
                self.snapshot = UUID()
            })
        }

        func appear() { presentation.appear(binding) }
        func observe() { presentation.observe(context) }
        func action(_ command: Presentation.Command) -> () -> Void { presentation.action(command, binding: binding) }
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

    private func prepared(_ harness: Harness) async throws -> Plan {
        harness.appear()
        harness.presentation.prepareAction(harness.binding)()
        let finished = await settled { !harness.presentation.isPreparing && harness.liveReads == 0 }
        XCTAssertTrue(finished)
        return try XCTUnwrap(harness.presentation.plan)
    }

    private func reviewing(_ harness: Harness) async throws -> Plan {
        let plan = try await prepared(harness)
        for source in harness.sources where plan.canSelect(source.id) { harness.action(.toggle(source.id))() }
        harness.action(.beginReview)()
        XCTAssertEqual(plan.phase, .reviewing)
        return plan
    }

    func testPrepareButtonUsesTheCompleteOriginalInputIncludingLinkOnlyCaptures() async throws {
        let a = try source(), link = try source(1, linkOnly: true)
        let h = Harness([a, link])
        let plan = try await prepared(h)
        XCTAssertEqual(h.reads, 1)
        XCTAssertEqual(plan.input.sources.map(\.id), [a.id, link.id])
        XCTAssertEqual(plan.eligibleCount, 1)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testRetainedPrepareButtonCannotAdmitAfterCloseAndReopenWithIdenticalInput() throws {
        let h = Harness([try source()])
        h.appear()
        let old = h.presentation.prepareAction(h.binding)
        h.presentation.disappear()
        h.appear()
        old()
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertNil(h.presentation.plan)
        XCTAssertEqual(h.reads, 0)
    }

    func testPrepareActionRejectsAReplacedModelBeforeAnyRead() throws {
        let h = Harness([try source()])
        h.appear()
        let old = h.presentation.prepareAction(h.binding)
        h.owner = Owner()
        old()
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertEqual(h.reads, 0)
    }

    func testSuspendedPreparationCannotReopenARetiredVisit() async throws {
        let h = Harness([try source()])
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.appear()
        h.presentation.prepareAction(h.binding)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.presentation.disappear()
        h.appear()
        await gate.release()
        let drained = await settled { h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertNil(h.presentation.plan)
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testRepeatedAppearWhileAlreadyVisibleDoesNotReplaceAcceptedPlan() async throws {
        let h = Harness([try source()])
        let plan = try await prepared(h)
        h.appear()
        XCTAssertTrue(h.presentation.plan === plan)
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertEqual(h.reads, 1)
    }

    func testActualSelectionAndReorderFactoriesChangeOnlyLocalOrder() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await prepared(h)
        let original = plan.input
        h.action(.toggle(a.id))()
        h.action(.toggle(b.id))()
        h.action(.move(b.id, -1))()
        h.action(.beginReview)()
        XCTAssertEqual(plan.selectedIDs, [b.id, a.id])
        XCTAssertEqual(plan.currentID, b.id)
        XCTAssertEqual(plan.input, original)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testRetainedInsertButtonCannotResampleANewDirectSelection() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await reviewing(h)
        let retained = h.action(.insert)
        h.action(.select(b.id))()
        retained()
        XCTAssertFalse(plan.isBusy)
        XCTAssertEqual(plan.currentID, b.id)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testRetainedInsertButtonCannotAdmitIntoAReplacementVisit() async throws {
        let h = Harness([try source()])
        let oldPlan = try await reviewing(h)
        let retained = h.action(.insert)
        h.presentation.disappear()
        h.appear()
        retained()
        XCTAssertEqual(oldPlan.phase, .retired)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertFalse(oldPlan.isBusy)
    }

    func testRawUTF8InsertionLocationChangeRefusesTheSavedActionBeforeAdmission() async throws {
        let h = Harness([try source()])
        h.target = "café"
        let plan = try await reviewing(h)
        let retained = h.action(.insert)
        h.target = "cafe\u{0301}"
        XCTAssertEqual("café", "cafe\u{0301}")
        retained()
        XCTAssertFalse(plan.isBusy)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testPermissionOrCompetingModalChangeIsCheckedAtActualButtonAdmission() async throws {
        for readOnly in [true, false] {
            let h = Harness([try source()])
            let plan = try await reviewing(h)
            let retained = h.action(.insert)
            if readOnly { h.editable = false } else { h.modalFree = false }
            retained()
            XCTAssertFalse(plan.isBusy)
            XCTAssertEqual(h.writes.count, 0)
        }
    }

    func testRetirementDuringActualSuspendedPreInsertReadHoldsSlotAndPreventsWrite() async throws {
        let h = Harness([try source()])
        let plan = try await reviewing(h)
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.presentation.retire()
        XCTAssertTrue(plan.isBusy)
        XCTAssertFalse(h.presentation.canStart)
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertEqual(plan.phase, .retired)
    }

    func testForeignSnapshotDuringReadCannotReachTheOriginalWriteClosure() async throws {
        let h = Harness([try source()])
        let plan = try await reviewing(h)
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.snapshot = UUID()
        h.observe()
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertEqual(plan.phase, .retired)
    }

    func testOwnSavingAndNewOriginalSnapshotRebindAfterACKWithoutAutomaticNext() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await reviewing(h)
        let oldSnapshot = plan.input.sourceSnapshotID
        h.writeHook = { _ in
            h.saving = true
            h.snapshot = nil
            h.observe()
            XCTAssertEqual(plan.phase, .inserting)
            XCTAssertTrue(plan.isBusy)
            h.saving = false
        }
        h.action(.insert)()
        let drained = await settled { !plan.isBusy }
        XCTAssertTrue(drained)
        h.observe()
        XCTAssertEqual(plan.phase, .reviewing)
        XCTAssertNotEqual(plan.input.sourceSnapshotID, oldSnapshot)
        XCTAssertEqual(plan.input.sourceSnapshotID, h.snapshot)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.outcomes[b.id], .pending)
        XCTAssertEqual(h.writes.count, 1)
        h.action(.step(1))()
        XCTAssertEqual(plan.currentID, b.id)
        XCTAssertEqual(h.writes.count, 1)
    }

    func testCloseDuringAdmittedWriteKeepsReservationUntilRealACKAndNeverReopens() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        let gate = Gate()
        h.writeHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.presentation.retire()
        XCTAssertTrue(plan.isBusy)
        XCTAssertFalse(h.presentation.canStart)
        h.presentation.prepareAction(h.binding)()
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertEqual(h.writes.count, 1)
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveWrites == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertTrue(h.presentation.plan === plan)
    }

    func testUncertainOriginalWriteIsShownAndCannotBeResubmitted() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        h.writeHook = { _ in throw Refusal.write }
        let action = h.action(.insert)
        action()
        let drained = await settled { !plan.isBusy }
        XCTAssertTrue(drained)
        action()
        h.action(.insert)()
        XCTAssertEqual(h.writes.count, 1)
        XCTAssertEqual(plan.outcomes[a.id], .unconfirmed)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertNotNil(h.presentation.error)
        h.presentation.retire()
        XCTAssertTrue(h.presentation.hasUnconfirmedInsertion)
        XCTAssertFalse(h.presentation.canStart)
        h.presentation.prepareAction(h.binding)()
        XCTAssertFalse(h.presentation.isPreparing)
        XCTAssertEqual(h.writes.count, 1, "Closing the local plan is not authoritative recovery")
    }

    func testPostACKHiddenCaptureChangeKeepsACKButStopsTheRemainingPlan() async throws {
        let a = try source(), b = try source(1), link = try source(2, linkOnly: true)
        let h = Harness([a, b, link])
        let plan = try await reviewing(h)
        h.writeHook = { _ in h.sources.removeLast() }
        h.action(.insert)()
        let drained = await settled { !plan.isBusy }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertEqual(plan.input.sources.count, 3)
        XCTAssertEqual(h.writes.count, 1)
        h.action(.select(b.id))()
        h.action(.insert)()
        XCTAssertEqual(h.writes.count, 1)
    }

    func testActualSavedPreviewCarriesOriginalSourceAndBlocksInsertionUntilMatchingDismissal() async throws {
        let a = try source(0, text: "complete original retained body")
        let h = Harness([a])
        let plan = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        XCTAssertEqual(child.source, a)
        XCTAssertEqual(child.input, plan.input)
        XCTAssertFalse(h.presentation.canAct)
        h.action(.insert)()
        XCTAssertEqual(h.writes.count, 0)
        h.presentation.closePreview(child)
        h.presentation.previewDidDismiss(UUID(), binding: h.binding)
        XCTAssertEqual(h.presentation.dismissingPreviewID, child.id)
        XCTAssertFalse(h.presentation.canAct)
        let readsBeforeReturn = h.reads
        h.presentation.previewDidDismiss(child.id, binding: h.binding)
        let returned = await settled { !h.presentation.isReturning && h.liveReads == 0 }
        XCTAssertTrue(returned)
        XCTAssertEqual(h.reads, readsBeforeReturn + 1)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertEqual(plan.outcomes[a.id], .pending)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertTrue(h.presentation.canAct)
    }

    func testRealChildReturnRechecksFullGroupAcrossASuspension() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        h.presentation.closePreview(child)
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.presentation.previewDidDismiss(child.id, binding: h.binding)
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.sources.removeLast()
        await gate.release()
        let drained = await settled { h.liveReads == 0 && !h.presentation.isReturning }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertFalse(h.presentation.canAct)
    }

    func testRetriedChildRejectsOldRenderedRetireAndValidationCallbacks() async throws {
        let a = try source()
        let h = Harness([a])
        _ = try await reviewing(h)
        h.action(.preview(a.id))()
        let old = try XCTUnwrap(h.presentation.preview)
        h.presentation.retryPreview(old, binding: h.binding)
        let fresh = try XCTUnwrap(h.presentation.preview)
        XCTAssertEqual(fresh.id, old.id)
        XCTAssertNotEqual(fresh.renderID, old.renderID)
        h.presentation.closePreview(old)
        XCTAssertEqual(h.presentation.preview?.renderID, fresh.renderID)
        XCTAssertFalse(h.presentation.previewIsCurrent(old, binding: h.binding))
        XCTAssertTrue(h.presentation.previewIsCurrent(fresh, binding: h.binding))
        do {
            try await h.presentation.validatePreview(old, binding: h.binding)
            XCTFail("Retired render must not validate through a newer child")
        } catch {}
        h.presentation.closePreview(fresh)
        h.presentation.previewDidDismiss(fresh.id, binding: h.binding)
        let returned = await settled { !h.presentation.isReturning && h.liveReads == 0 }
        XCTAssertTrue(returned)
    }

    func testOriginalReaderHookConsumesTheCurrentPreviewBeforeTheCallerRouteOnce() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        let input = try PinkhaCollectedSourceReview.Input(source: a, spaceID: h.space, objectID: h.object,
                                                         sourceSnapshotID: try XCTUnwrap(h.snapshot))
        try await h.presentation.validatePreview(child, binding: h.binding)
        var callbackCount = 0
        try h.presentation.readerWillOpen(child, input: input, binding: h.binding)
        XCTAssertEqual(plan.phase, .retired, "Retirement must precede the original reader callback")
        callbackCount += 1
        XCTAssertThrowsError(try h.presentation.readerWillOpen(child, input: input, binding: h.binding))
        XCTAssertEqual(callbackCount, 1)
        XCTAssertNil(h.presentation.preview)
        XCTAssertEqual(h.writes.count, 0)
        h.presentation.previewDidDismiss(child.id, binding: h.binding)
        XCTAssertEqual(plan.phase, .retired)
    }

    func testReaderHookRejectsSameCaptureUUIDWithChangedOriginalPayload() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        let changed = try PinkhaCollectedSource(id: a.id, association: a.association, excerpt: a.excerpt,
            permitsExcerptRetention: true, group: a.group, collectedAt: a.collectedAt.addingTimeInterval(1),
            sourceContext: a.sourceContext)
        let input = try PinkhaCollectedSourceReview.Input(source: changed, spaceID: h.space, objectID: h.object,
                                                         sourceSnapshotID: try XCTUnwrap(h.snapshot))
        XCTAssertThrowsError(try h.presentation.readerWillOpen(child, input: input, binding: h.binding))
        XCTAssertEqual(plan.phase, .reviewing)
        XCTAssertNotNil(h.presentation.preview)
        h.presentation.retire()
    }

    func testAHiddenGroupMemberChangeInvalidatesPreviewValidation() async throws {
        let a = try source(), link = try source(1, linkOnly: true)
        let h = Harness([a, link])
        _ = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        h.sources.removeLast()
        do {
            try await h.presentation.validatePreview(child, binding: h.binding)
            XCTFail("Full group, including link-only records, is still required")
        } catch {}
        XCTAssertEqual(h.writes.count, 0)
        h.presentation.closePreview(child)
        h.presentation.previewDidDismiss(child.id, binding: h.binding)
        let returned = await settled { !h.presentation.isReturning && h.liveReads == 0 }
        XCTAssertTrue(returned)
        XCTAssertEqual(h.presentation.plan?.phase, .retired)
    }

    func testPrepareFailureSettlesItsReadSlotWithoutCreatingAPlan() async throws {
        let h = Harness([try source()])
        h.readHook = { _ in throw Refusal.read }
        h.appear()
        h.presentation.prepareAction(h.binding)()
        let drained = await settled { !h.presentation.isPreparing && h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertNil(h.presentation.plan)
        XCTAssertNotNil(h.presentation.error)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertTrue(h.presentation.canStart)
    }

    func testACompetingModalDuringActualWriteRetiresUIButPreservesLaterACK() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        let gate = Gate()
        h.writeHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.modalFree = false
        h.observe()
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertTrue(plan.isBusy)
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveWrites == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(h.writes.count, 1)
    }

    func testMatchedDismissalCannotRestoreARetiredParentOrAdvanceAnotherCapture() async throws {
        let a = try source(), b = try source(1)
        let h = Harness([a, b])
        let plan = try await reviewing(h)
        h.action(.preview(a.id))()
        let child = try XCTUnwrap(h.presentation.preview)
        h.presentation.disappear()
        h.presentation.previewDidDismiss(child.id, binding: h.binding)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertFalse(h.presentation.isReturning)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testScopeReplacementDuringReadCannotBeAcknowledgedByANewPresentationUUID() async throws {
        let h = Harness([try source()])
        let plan = try await reviewing(h)
        let gate = Gate()
        h.readHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        h.object = "another-object"
        h.snapshot = UUID()
        h.observe()
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveReads == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(h.writes.count, 0)
        XCTAssertEqual(plan.confirmedCount, 0)
    }
    func testRetainedProductionCloseCannotRetireAReplacementPreparationPlan() async throws {
        let a = try source()
        let h = Harness([a])
        let first = try await reviewing(h)
        let savedClose = h.presentation.closeAction(h.binding)
        h.presentation.closeAction(h.binding)()
        XCTAssertEqual(first.phase, .retired)
        let replacement = try await prepared(h)
        XCTAssertFalse(first === replacement)
        XCTAssertEqual(replacement.phase, .selecting)
        savedClose()
        XCTAssertTrue(h.presentation.plan === replacement)
        XCTAssertEqual(replacement.phase, .selecting)
        XCTAssertEqual(h.writes.count, 0)
    }

    func testProductionCloseDuringAdmittedWriteRetiresOnlyUIAndRetainsReservationUntilACK() async throws {
        let a = try source()
        let h = Harness([a])
        let plan = try await reviewing(h)
        let close = h.presentation.closeAction(h.binding)
        let gate = Gate()
        h.writeHook = { _ in await gate.pause() }
        h.action(.insert)()
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        close()
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertTrue(plan.isBusy)
        XCTAssertFalse(h.presentation.canStart)
        XCTAssertEqual(h.writes.count, 1)
        await gate.release()
        let drained = await settled { !plan.isBusy && h.liveWrites == 0 }
        XCTAssertTrue(drained)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(h.writes.count, 1)
    }

}
