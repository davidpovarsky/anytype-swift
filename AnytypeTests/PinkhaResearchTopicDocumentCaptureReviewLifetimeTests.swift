import Foundation
import SwiftUI
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// The actual row action, consumer controller, original renderer hooks and R54
/// entry. Controlled closures suspend the same production read boundaries.
/// This is source-fixture coverage, not a mounted/native acceptance claim.
@MainActor
final class PinkhaResearchTopicDocumentCaptureReviewLifetimeTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicDocuments
    private typealias State = PinkhaResearchTopicDocumentCaptureReview
    private typealias Consumer = PinkhaResearchTopicDocumentCaptureController
    private typealias Entry = PinkhaResearchTopicDocumentsStudyEntry
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "בְּרֵאשִׁית e\u{0301} 📖",
                        group: String = "סוגיה", reference: String = "Genesis 1:1") throws -> PinkhaCollectedSource {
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

    private func review(_ sources: [PinkhaCollectedSource],
                        generation: UUID = UUID()) throws -> Review {
        let input = try Review.Input(sources: sources, group: "סוגיה", spaceID: "space",
                                     objectID: "parent", sourceSnapshotID: generation)
        var snapshots: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (index, source) in input.sources.enumerated() where index < 2 {
            let reference = try input.selection(for: source.id).relationshipRef
            let records: [TorahRelatedDocument] = index == 0 ? [
                .init(id: "original-record", spaceID: "space", objectID: "linked",
                      title: "Original document", snippet: "Exact original passage", sourceReference: reference,
                      kind: .note, blockID: "block", typeID: "type", iconEmoji: "📖",
                      iconName: "icon", iconImageID: "image", updatedAt: date, canUnlink: true)
            ] : []
            snapshots[source.id] = .init(documents: records, coverage: .indexedTargetsOnly,
                                        limitations: [.indexFreshnessUnverified, .resultLimitReached])
        }
        return try Review(input: input, snapshots: snapshots)
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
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
        let accepted: Review
        let controller = Consumer()
        var currentReview: Review?
        var nativeSources: [PinkhaCollectedSource]
        var space = "space"
        var object = "parent"
        var group = "סוגיה"
        var snapshotID: UUID
        var generation = UUID()
        var live = true
        var isLoading = false
        var isSaving = false
        var snapshotFailure: Error?
        var captureFailure: Error?
        var groupFailure: Error?
        var beforeNativeFailure: Error?
        var readOverride: PinkhaCollectedSourceReview?
        var captureGates: [Gate] = []
        var groupGates: [Gate] = []
        var captureReads: [PinkhaCollectedSourceReview.Input] = []
        var groupReads: [Review.Input] = []
        var events: [String] = []
        var query = "original passage"
        var facet: UUID?
        var overlap = PinkhaResearchTopicDocumentOverlapPresentation()
        var nativeDepartures = 0
        var parentRetirements = 0
        var retirementErrors: [Error] = []
        var closedParent = 0
        var beforeNativeReentry: (() -> Void)?
        var entry: Entry?
        var embeddedLive = true
        var embeddedDepartures = 0

        init(_ review: Review) {
            accepted = review
            currentReview = review
            nativeSources = review.input.sources
            snapshotID = review.input.sourceSnapshotID
            facet = review.input.sources.first?.id
            overlap.accept(review)
            _ = overlap.setMode(.connections, reviewID: review.id)
            for source in overlap.sources.prefix(2) {
                _ = overlap.setSelected(true, sourceID: source.id, reviewID: review.id)
            }
            _ = controller.parentDidAppear()
        }

        func validateSnapshot(_ input: Review.Input) throws {
            guard live, !isLoading, !isSaving, snapshotID == input.sourceSnapshotID else {
                throw PinkhaResearchError.missingItem
            }
            if let snapshotFailure { throw snapshotFailure }
            try input.validateScope(spaceID: space, objectID: object, group: group)
            try entry?.validate(input)
        }

        func boundary() -> PinkhaResearchTopicDocumentCaptureBoundary {
            .init(
                currentReview: { [weak self] in
                    guard let self, let currentReview else { throw CancellationError() }
                    return currentReview
                },
                validateSnapshot: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    try validateSnapshot(input)
                },
                readCapture: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    events.append("capture-read")
                    captureReads.append(input)
                    if !captureGates.isEmpty { try await captureGates.removeFirst().read() }
                    if let captureFailure { throw captureFailure }
                    if let readOverride { return readOverride }
                    return try .init(input: input, sources: nativeSources, spaceID: space, objectID: object)
                },
                validateGroup: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    events.append("group-read")
                    groupReads.append(input)
                    if !groupGates.isEmpty { try await groupGates.removeFirst().read() }
                    if let groupFailure { throw groupFailure }
                    try input.validateSources(nativeSources, spaceID: space, objectID: object, group: group)
                },
                beforeNativeOpen: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    XCTAssertTrue(controller.handoff?.isConsumed == true)
                    events.append("before-native")
                    beforeNativeReentry?()
                    if let beforeNativeFailure { throw beforeNativeFailure }
                    try entry?.consumeNativeOpen(input)
                    nativeDepartures += 1
                },
                retireParent: { [weak self] error in
                    guard let self else { return }
                    events.append("retire-parent")
                    parentRetirements += 1
                    if let error { retirementErrors.append(error) }
                    currentReview = nil
                    generation = UUID()
                    controller.retire()
                })
        }

        func action(sourceID: UUID? = nil) throws -> PinkhaResearchTopicDocumentCaptureAction {
            let review = try XCTUnwrap(currentReview)
            let selected: UUID
            if let sourceID { selected = sourceID }
            else { selected = try XCTUnwrap(review.input.sources.first).id }
            let renderedGeneration = generation
            return controller.action(review: review, sourceID: selected, parentIsCurrent: { [weak self] in
                guard let self else { return false }
                return live && generation == renderedGeneration && currentReview?.id == review.id
                    && entry?.isCurrent != false
            }, boundary: boundary())
        }

        func queryAction() -> @MainActor (String) -> Void {
            let renderedGeneration = generation
            return controller.valueAction(whileCurrent: { [weak self] in
                self?.live == true && self?.generation == renderedGeneration
            }, perform: { [weak self] in self?.query = $0 })
        }

        func facetAction() -> @MainActor (UUID?) -> Void {
            let renderedGeneration = generation
            return controller.valueAction(whileCurrent: { [weak self] in
                self?.live == true && self?.generation == renderedGeneration
            }, perform: { [weak self] in self?.facet = $0 })
        }

        func modeAction() -> @MainActor (PinkhaResearchTopicDocumentOverlapPresentation.Mode) -> Void {
            let renderedGeneration = generation
            return controller.valueAction(whileCurrent: { [weak self] in
                self?.live == true && self?.generation == renderedGeneration
            }, perform: { [weak self] mode in
                guard let self, let currentReview else { return }
                _ = overlap.setMode(mode, reviewID: currentReview.id)
            })
        }

        func attachOriginalEntry() throws {
            let sourceID = try XCTUnwrap(accepted.input.sources.first?.id)
            entry = Entry(id: UUID(), input: accepted.input, sourceID: sourceID,
                whileOwned: { [weak self] in self?.embeddedLive == true },
                validateOriginal: { [weak self] input in
                    guard let self, live, input == accepted.input else { throw CancellationError() }
                },
                requestClose: { _ in },
                beforeNativeOpen: { [weak self] _, input in
                    guard let self, input == accepted.input else { throw CancellationError() }
                    XCTAssertTrue(controller.handoff?.isConsumed == true)
                    events.append("embedded-native")
                    embeddedDepartures += 1
                    embeddedLive = false
                })
        }
    }

    private func harness(_ sources: [PinkhaCollectedSource]) throws -> Harness {
        Harness(try review(sources))
    }

    private func waitForRead(_ gate: Gate, file: StaticString = #filePath, line: UInt = #line) async {
        for _ in 0..<2_000 {
            if gate.entered { return }
            await Task.yield()
        }
        XCTFail("The actual production consumer did not reach its controlled read", file: file, line: line)
    }

    private func waitUntil(_ predicate: @MainActor () -> Bool,
                           file: StaticString = #filePath, line: UInt = #line) async {
        for _ in 0..<2_000 {
            if predicate() { return }
            await Task.yield()
        }
        XCTFail("The actual production operation did not finish", file: file, line: line)
    }

    private func present(_ h: Harness, sourceID: UUID? = nil) async throws -> State.Child {
        let action = try h.action(sourceID: sourceID)
        let pending = try XCTUnwrap(action.invoke())
        await pending.value
        return try XCTUnwrap(h.controller.presentedChild)
    }

    private func hooks(_ h: Harness, _ child: State.Child) throws
        -> PinkhaCollectedSourceReviewView.PresentationHooks {
        try XCTUnwrap(h.controller.hooks(for: child, controls: AnyView(EmptyView())))
    }

    private func returnToDocuments(_ h: Harness, child: State.Child) async throws {
        try hooks(h, child).retire()
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertNil(h.controller.handoff)
    }

    func testRenderingTheActualActionDoesNotReadOrOpenAnything() throws {
        let h = try harness([source()])
        _ = try h.action()
        XCTAssertTrue(h.captureReads.isEmpty)
        XCTAssertTrue(h.groupReads.isEmpty)
        XCTAssertNil(h.controller.handoff)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testActualAdmissionOwnsTheReviewBeforeTheSuspendedCaptureRead() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures)
        let gate = Gate()
        h.captureGates = [gate]
        let action = try h.action(sourceID: captures[2].id)
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        XCTAssertTrue(h.controller.hasHandoff)
        XCTAssertTrue(h.controller.handoff?.isLoading == true)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertEqual(h.captureReads.map(\.sourceID), [captures[2].id])
        XCTAssertTrue(h.groupReads.isEmpty)
        XCTAssertNil(action.invoke())
        gate.finish()
        await pending.value
        let child = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(child.source.id, captures[2].id)
        XCTAssertEqual(h.events, ["capture-read", "group-read"])
        XCTAssertEqual(try bytes(h.groupReads[0].sources), try bytes(captures))
    }

    func testSavedActionCannotAdoptTheSameReviewAfterCloseAndReappear() throws {
        let h = try harness([source()])
        let old = try h.action()
        XCTAssertFalse(h.controller.parentDidDisappear())
        _ = h.controller.parentDidAppear()
        XCTAssertNil(old.invoke())
        XCTAssertTrue(h.captureReads.isEmpty)
        XCTAssertNil(h.controller.handoff)
    }

    func testSavedActionCannotAdoptAnIdenticalLookingReplacementReview() throws {
        let h = try harness([source()])
        let old = try h.action()
        let replacement = try Review(input: h.accepted.input, snapshots: h.accepted.snapshots)
        h.currentReview = replacement
        XCTAssertNil(old.invoke())
        XCTAssertEqual(h.currentReview?.id, replacement.id)
        XCTAssertTrue(h.captureReads.isEmpty)
    }

    func testRepeatedAndNewActionsCannotStartASecondPendingEntry() async throws {
        let h = try harness([source()])
        let gate = Gate()
        h.groupGates = [gate]
        let action = try h.action()
        let pending = try XCTUnwrap(action.invoke())
        await waitForRead(gate)
        XCTAssertNil(action.invoke())
        XCTAssertNil(try h.action().invoke())
        XCTAssertEqual(h.captureReads.count, 1)
        XCTAssertEqual(h.groupReads.count, 1)
        gate.finish()
        await pending.value
        XCTAssertNotNil(h.controller.presentedChild)
    }

    func testChosenHiddenCaptureKeepsTheWholeGroupDespiteQueryAndFacet() async throws {
        let captures = try [source(0), source(1, saved: false), source(2, edition: "edition-B")]
        let h = try harness(captures)
        h.query = "does not match a visible document"
        h.facet = captures[0].id
        let child = try await present(h, sourceID: captures[2].id)
        XCTAssertEqual(child.source.id, captures[2].id)
        XCTAssertEqual(try bytes(h.controller.handoff?.origin.review.input.sources), try bytes(Optional(captures)))
        XCTAssertEqual(h.query, "does not match a visible document")
        XCTAssertEqual(h.facet, captures[0].id)
        XCTAssertEqual(h.groupReads.first?.sources.map(\.id), captures.map(\.id))
    }

    func testHiddenMutationDuringCaptureReadCannotPresentAChild() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let gate = Gate()
        h.captureGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        h.nativeSources[1] = try source(1, id: captures[1].id, text: "changed hidden excerpt")
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.captureReads.count, 1)
        XCTAssertEqual(h.groupReads.count, 1)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testFullNativeGroupReorderIsRejectedAfterItsSuspendedRead() async throws {
        let captures = try [source(0), source(1), source(2)]
        let h = try harness(captures)
        let gate = Gate()
        h.groupGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        h.nativeSources.reverse()
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.currentReview?.id, h.accepted.id)
    }

    func testReplacementWhileReadIsHeldCannotBeClearedByTheOldBoundary() async throws {
        let h = try harness([source()])
        let gate = Gate()
        h.captureGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        let replacement = try Review(input: h.accepted.input, snapshots: h.accepted.snapshots)
        h.generation = UUID()
        h.currentReview = replacement
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.handoff)
        XCTAssertEqual(h.currentReview?.id, replacement.id)
        XCTAssertEqual(h.parentRetirements, 0)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testRetiredControllerRejectsAnUncooperativeLateCaptureRead() async throws {
        let h = try harness([source()])
        let gate = Gate()
        h.captureGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        h.controller.retire()
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.handoff)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertTrue(h.groupReads.isEmpty)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testSnapshotReplacementAfterAwaitCannotPresentOldText() async throws {
        let h = try harness([source()])
        let gate = Gate()
        h.groupGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        h.snapshotID = UUID()
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testLoadingAndSavingInvalidateTheOriginalSnapshotBoundary() async throws {
        for loading in [true, false] {
            let h = try harness([source()])
            let gate = Gate()
            h.groupGates = [gate]
            let pending = try XCTUnwrap(try h.action().invoke())
            await waitForRead(gate)
            h.isLoading = loading
            h.isSaving = !loading
            gate.finish()
            await pending.value
            XCTAssertNil(h.controller.presentedChild)
            XCTAssertNotNil(h.controller.handoff?.error)
            XCTAssertEqual(h.nativeDepartures, 0)
        }
    }

    func testSnapshotRejectionBeforeAdmissionStartsNoRead() throws {
        let h = try harness([source()])
        h.snapshotFailure = PinkhaResearchError.invalidScope
        XCTAssertNil(try h.action().invoke())
        XCTAssertTrue(h.captureReads.isEmpty)
        XCTAssertTrue(h.groupReads.isEmpty)
        XCTAssertNil(h.controller.handoff)
    }

    func testActualActionForLinkOnlyCaptureCannotCreateARenderer() throws {
        let capture = try source(saved: false)
        let h = try harness([capture])
        XCTAssertNil(try h.action(sourceID: capture.id).invoke())
        XCTAssertTrue(h.captureReads.isEmpty)
        XCTAssertNil(h.controller.presentedChild)
    }

    func testWrongNativeCaptureResultCannotCompleteTheOrigin() async throws {
        let captures = try [source(0), source(1)]
        let h = try harness(captures)
        let other = try State.Origin(review: h.accepted, sourceID: captures[1].id)
        h.readOverride = try .init(input: other.captureInput, sources: captures,
                                   spaceID: "space", objectID: "parent")
        let pending = try XCTUnwrap(try h.action(sourceID: captures[0].id).invoke())
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testRealRendererValidationUsesAnotherCompleteOriginalGroupRead() async throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let h = try harness(captures)
        let child = try await present(h)
        let renderer = try hooks(h, child)
        XCTAssertTrue(renderer.isCurrent())
        try await renderer.validate()
        XCTAssertEqual(h.captureReads.count, 1)
        XCTAssertEqual(h.groupReads.count, 2)
        XCTAssertEqual(try bytes(h.groupReads[1].sources), try bytes(captures))
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testOldRendererValidationCannotReenterAfterExplicitRendererRetry() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let old = try hooks(h, child)
        let gate = Gate()
        h.groupGates = [gate]
        let validation = Task { @MainActor in try await old.validate() }
        await waitForRead(gate)
        old.retry()
        let replacement = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(replacement.id, child.id)
        XCTAssertNotEqual(replacement.rendererID, child.rendererID)
        gate.finish()
        do { try await validation.value; XCTFail("Old renderer validation must be rejected") }
        catch { XCTAssertTrue(error is CancellationError) }
        XCTAssertTrue(try hooks(h, replacement).isCurrent())
    }

    func testRendererCloseRequestAloneCannotRestoreTheDocuments() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        renderer.retire()
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertNotNil(h.controller.handoff)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.groupReads.count, 1)
        XCTAssertFalse(renderer.isCurrent())
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertNil(h.controller.handoff)
    }

    func testActualDismissalBeforeAppearanceRestoresOnlyAfterVisibilityAndRead() async throws {
        let captures = try [source(0), source(1, reference: "Genesis 1:2"), source(2)]
        let h = try harness(captures)
        let originalQuery = h.query
        let originalFacet = h.facet
        let originalSelection = h.overlap.selectedSourceIDs
        let originalMode = h.overlap.mode
        let child = try await present(h, sourceID: captures[1].id)
        let dismissal = h.controller.dismissAction()
        XCTAssertTrue(h.controller.parentDidDisappear())
        try hooks(h, child).retire()
        dismissal()
        XCTAssertTrue(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.groupReads.count, 1)
        let gate = Gate()
        h.groupGates = [gate]
        let pending = try XCTUnwrap(h.controller.parentDidAppear())
        await waitForRead(gate)
        XCTAssertNotNil(h.controller.handoff)
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.handoff)
        XCTAssertEqual(h.currentReview?.id, h.accepted.id)
        XCTAssertEqual(h.query, originalQuery)
        XCTAssertEqual(h.facet, originalFacet)
        XCTAssertEqual(h.overlap.selectedSourceIDs, originalSelection)
        XCTAssertEqual(h.overlap.mode, originalMode)
        XCTAssertEqual(h.currentReview?.snapshots.count, h.accepted.snapshots.count)
        XCTAssertEqual(h.captureReads.count, 1)
        XCTAssertEqual(h.groupReads.count, 2)
    }

    func testAppearanceBeforeDismissalDoesNotInventAReceipt() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        XCTAssertTrue(h.controller.parentDidDisappear())
        XCTAssertNil(h.controller.parentDidAppear())
        XCTAssertEqual(h.groupReads.count, 1)
        XCTAssertNotNil(h.controller.presentedChild)
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertNil(h.controller.handoff)
        XCTAssertEqual(h.groupReads.count, 2)
    }

    func testWrongAndDuplicateActualDismissalsCannotConsumeAnotherVisit() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        XCTAssertNil(h.controller.childDidDismiss(UUID()))
        XCTAssertNotNil(h.controller.presentedChild)
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertEqual(h.groupReads.count, 2)
    }

    func testSavedCloseAAfterReturnAndSecondAdmissionCannotRetireB() async throws {
        let h = try harness([source()])
        let a = try await present(h)
        let closeA = try hooks(h, a).retire
        try await returnToDocuments(h, child: a)
        let b = try await present(h)
        let groupCount = h.groupReads.count
        closeA()
        XCTAssertEqual(h.controller.presentedChild?.id, b.id)
        XCTAssertEqual(h.controller.handoff?.origin.id, b.originID)
        XCTAssertEqual(h.groupReads.count, groupCount)
        XCTAssertEqual(h.parentRetirements, 0)
        let closeB = try hooks(h, b).retire
        closeB()
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.controller.handoff?.child?.id, b.id)
    }

    func testSavedBindingAndDismissalAAfterBDoNotHideOrRestoreB() async throws {
        let h = try harness([source()])
        let a = try await present(h)
        let hideA = h.controller.hideAction()
        let dismissA = h.controller.dismissAction()
        try await returnToDocuments(h, child: a)
        let b = try await present(h)
        let groupCount = h.groupReads.count
        hideA()
        dismissA()
        XCTAssertEqual(h.controller.presentedChild?.id, b.id)
        XCTAssertFalse(h.controller.handoff?.hasActuallyDismissed == true)
        XCTAssertEqual(h.groupReads.count, groupCount)
    }

    func testRendererRetryCannotLetOldDisappearCloseTheNewRenderer() async throws {
        let h = try harness([source()])
        let a = try await present(h)
        let old = try hooks(h, a)
        old.retry()
        let b = try XCTUnwrap(h.controller.presentedChild)
        XCTAssertEqual(a.id, b.id)
        XCTAssertNotEqual(a.rendererID, b.rendererID)
        old.retire()
        XCTAssertEqual(h.controller.presentedChild?.rendererID, b.rendererID)
        XCTAssertThrowsError(try old.readerWillOpen(a.input))
        XCTAssertEqual(h.nativeDepartures, 0)
        XCTAssertTrue(try hooks(h, b).isCurrent())
    }

    func testRealParentQueryFacetAndModeFactoriesAreFencedAcrossChildOwnership() async throws {
        let captures = try [source(0), source(1, reference: "Genesis 1:2")]
        let h = try harness(captures)
        let queryA = h.queryAction()
        let facetA = h.facetAction()
        let modeA = h.modeAction()
        let expectedQuery = h.query
        let expectedFacet = h.facet
        let child = try await present(h)
        queryA("old callback")
        facetA(captures[1].id)
        modeA(.allDocuments)
        h.queryAction()("callback rendered while busy")
        XCTAssertEqual(h.query, expectedQuery)
        XCTAssertEqual(h.facet, expectedFacet)
        XCTAssertEqual(h.overlap.mode, .connections)
        try await returnToDocuments(h, child: child)
        queryA("late callback after return")
        XCTAssertEqual(h.query, expectedQuery)
        h.queryAction()("fresh query")
        h.facetAction()(captures[1].id)
        h.modeAction()(.allDocuments)
        XCTAssertEqual(h.query, "fresh query")
        XCTAssertEqual(h.facet, captures[1].id)
        XCTAssertEqual(h.overlap.mode, .allDocuments)
    }

    func testSavedParentDoneCannotCloseAfterChildReturnRotatesTheVisit() async throws {
        let h = try harness([source()])
        let old = h.controller.closeParentAction { h.closedParent += 1 }
        let child = try await present(h)
        try await returnToDocuments(h, child: child)
        old()
        XCTAssertEqual(h.closedParent, 0)
        h.controller.closeParentAction { h.closedParent += 1 }()
        XCTAssertEqual(h.closedParent, 1)
    }

    func testCurrentParentDoneCancelsAdmissionBeforeLateReadCompletes() async throws {
        let h = try harness([source()])
        let gate = Gate()
        h.captureGates = [gate]
        let pending = try XCTUnwrap(try h.action().invoke())
        await waitForRead(gate)
        h.controller.closeParentAction { h.closedParent += 1 }()
        XCTAssertEqual(h.closedParent, 1)
        XCTAssertNil(h.controller.handoff)
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testExplicitEntryRetryUsesTheSameOriginAndOriginalReadAgain() async throws {
        let h = try harness([source()])
        h.captureFailure = PinkhaResearchError.writeConflict
        let pending = try XCTUnwrap(try h.action().invoke())
        await pending.value
        let origin = try XCTUnwrap(h.controller.handoff?.origin.id)
        XCTAssertTrue(h.controller.canRetry)
        XCTAssertNil(h.controller.presentedChild)
        h.captureFailure = nil
        h.controller.retryAction()()
        await waitUntil { h.controller.presentedChild != nil }
        XCTAssertEqual(h.controller.handoff?.origin.id, origin)
        XCTAssertEqual(h.captureReads.count, 2)
        XCTAssertEqual(h.groupReads.count, 1)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testReturnFailureRetainsTheOriginUntilExplicitFullGroupRetry() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        h.groupFailure = PinkhaResearchError.writeConflict
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertEqual(h.controller.handoff?.origin.id, child.originID)
        XCTAssertTrue(h.controller.canRetry)
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertEqual(h.currentReview?.id, h.accepted.id)
        h.groupFailure = nil
        h.controller.retryAction()()
        await waitUntil { h.controller.handoff == nil }
        XCTAssertEqual(h.captureReads.count, 1)
        XCTAssertEqual(h.groupReads.count, 3)
        XCTAssertEqual(h.currentReview?.id, h.accepted.id)
    }

    func testHiddenSourceChangeOnReturnIsNotAcceptedAsTheOldReview() async throws {
        let sources = try [source(0), source(1)]
        let h = try harness(sources)
        let child = try await present(h)
        h.nativeSources[1] = try source(1, id: sources[1].id, text: "changed after child opened")
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await pending.value
        XCTAssertNotNil(h.controller.handoff?.error)
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertTrue(h.controller.canRetry)
        XCTAssertEqual(try bytes(h.currentReview?.input.sources), try bytes(Optional(sources)))
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testOldRetryAndDiscardCannotAdoptAnotherAdmittedOrigin() async throws {
        let h = try harness([source()])
        h.captureFailure = PinkhaResearchError.writeConflict
        let pending = try XCTUnwrap(try h.action().invoke())
        await pending.value
        let retryA = h.controller.retryAction()
        let discardA = h.controller.discardAction()
        h.controller.retire()
        h.captureFailure = nil
        let b = try await present(h)
        let count = h.captureReads.count
        retryA()
        discardA()
        XCTAssertEqual(h.controller.presentedChild?.id, b.id)
        XCTAssertEqual(h.captureReads.count, count)
        XCTAssertEqual(h.parentRetirements, 0)
    }

    func testParentLossDuringReturnRetiresBeforeTheLateReadFinishes() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let gate = Gate()
        h.groupGates = [gate]
        let pending = try XCTUnwrap(h.controller.childDidDismiss(child.id))
        await waitForRead(gate)
        XCTAssertFalse(h.controller.parentDidDisappear())
        gate.finish()
        await pending.value
        XCTAssertNil(h.controller.handoff)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testReaderHookConsumesBeforeExternalBoundaryAndRejectsReentry() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        try await renderer.validate()
        func checkNativeReentry() {
            XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
            XCTAssertTrue(h.controller.handoff?.isConsumed == true)
        }
        h.beforeNativeReentry = checkNativeReentry
        try renderer.readerWillOpen(child.input)
        XCTAssertEqual(h.nativeDepartures, 1)
        XCTAssertEqual(h.parentRetirements, 1)
        XCTAssertNil(h.controller.handoff)
        XCTAssertNil(h.currentReview)
        XCTAssertEqual(Array(h.events.suffix(2)), ["before-native", "retire-parent"])
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
        XCTAssertEqual(h.nativeDepartures, 1)
    }

    func testWrongReaderCaptureInputCannotConsumeTheCurrentOrigin() async throws {
        let sources = try [source(0), source(1)]
        let h = try harness(sources)
        let child = try await present(h, sourceID: sources[0].id)
        let other = try State.Origin(review: h.accepted, sourceID: sources[1].id)
        let renderer = try hooks(h, child)
        XCTAssertThrowsError(try renderer.readerWillOpen(other.captureInput))
        XCTAssertEqual(h.controller.presentedChild?.id, child.id)
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertEqual(h.nativeDepartures, 0)
    }

    func testReaderSnapshotFailureOccursBeforeConsumptionOrCallback() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        h.snapshotFailure = PinkhaResearchError.invalidScope
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
        XCTAssertFalse(h.controller.handoff?.isConsumed == true)
        XCTAssertEqual(h.nativeDepartures, 0)
        XCTAssertEqual(h.parentRetirements, 0)
    }

    func testNativeBoundaryFailureStillCannotRestoreOrRetryTheConsumedChild() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        h.beforeNativeFailure = PinkhaResearchError.invalidScope
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
        XCTAssertEqual(h.nativeDepartures, 0)
        XCTAssertEqual(h.parentRetirements, 1)
        XCTAssertEqual(h.retirementErrors.count, 1)
        XCTAssertNil(h.controller.handoff)
        XCTAssertNil(h.controller.childDidDismiss(child.id))
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
    }

    func testEmbeddedR54EntryIsConsumedBeforeParentRetirementThroughItsRealAPI() async throws {
        let h = try harness([source()])
        try h.attachOriginalEntry()
        let entry = try XCTUnwrap(h.entry)
        let child = try await present(h)
        let renderer = try hooks(h, child)
        try await renderer.validate()
        try renderer.readerWillOpen(child.input)
        XCTAssertTrue(entry.wasConsumed)
        XCTAssertFalse(entry.isCurrent)
        XCTAssertEqual(h.embeddedDepartures, 1)
        XCTAssertEqual(h.nativeDepartures, 1)
        XCTAssertEqual(h.parentRetirements, 1)
        XCTAssertEqual(Array(h.events.suffix(3)), ["before-native", "embedded-native", "retire-parent"])
        XCTAssertThrowsError(try entry.consumeNativeOpen(h.accepted.input))
    }

    func testRetiredOriginalEmbeddedEntryRejectsAdmissionBeforeAnyRead() throws {
        let h = try harness([source()])
        try h.attachOriginalEntry()
        let action = try h.action()
        h.embeddedLive = false
        XCTAssertNil(action.invoke())
        XCTAssertTrue(h.captureReads.isEmpty)
        XCTAssertTrue(h.groupReads.isEmpty)
        XCTAssertNil(h.controller.handoff)
    }

    func testFullOriginalScopeChangeDuringChildValidationCannotReachReader() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        let gate = Gate()
        h.groupGates = [gate]
        let validation = Task { @MainActor in try await renderer.validate() }
        await waitForRead(gate)
        h.space = "another-space"
        gate.finish()
        do { try await validation.value; XCTFail("Changed original scope must fail") }
        catch { XCTAssertNotNil(error as? PinkhaResearchError) }
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
        XCTAssertEqual(h.nativeDepartures, 0)
        XCTAssertEqual(h.parentRetirements, 0)
    }

    func testGenuineParentRetirementClearsTheRetainedCaptureAndOldHooks() async throws {
        let h = try harness([source()])
        let child = try await present(h)
        let renderer = try hooks(h, child)
        h.live = false
        h.controller.retire()
        XCTAssertNil(h.controller.handoff)
        XCTAssertNil(h.controller.presentedChild)
        XCTAssertFalse(renderer.isCurrent())
        renderer.retry()
        renderer.retire()
        XCTAssertThrowsError(try renderer.readerWillOpen(child.input))
        XCTAssertEqual(h.nativeDepartures, 0)
    }
}
