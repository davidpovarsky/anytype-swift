import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// The original accepted document review and the production capture handoff.
/// These fixtures do not claim a native read, renderer mount or runtime result.
final class PinkhaResearchTopicDocumentCaptureReviewTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicDocuments
    private typealias State = PinkhaResearchTopicDocumentCaptureReview
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "בְּרֵאשִׁית e\u{0301} 📖",
                        group: String = "סוגיה", provider: String = "sefaria",
                        reference: String = "Genesis 1:1") throws -> PinkhaCollectedSource {
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "installation-\(index)",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        var association = TorahAssociationItem(id: "original-\(index)", kind: .ref, role: .sourceQuote,
            providerID: provider, externalID: reference, canonicalKey: reference,
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": "opaque-\(index)"]
        association.unknownFields = ["future-item": .object(["kept": .bool(true), "value": .number(42)])]
        let transfer = saved ? TorahSourceTransfer(providerID: provider, canonicalRef: reference,
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded display title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"provider-\(index)\"}", retrievedAt: date,
            sourceContext: context) : nil
        return try .init(id: id, association: association, excerpt: transfer,
            permitsExcerptRetention: saved, group: group, collectedAt: date, sourceContext: context)
    }

    private func record(_ reference: String, space: String = "space") -> TorahRelatedDocument {
        .init(id: "original-record", spaceID: space, objectID: "linked-document", title: "Original title",
              snippet: "full original passage", sourceReference: reference, kind: .note,
              blockID: "original-block", typeID: "original-type", iconEmoji: "📖",
              iconName: "original-icon", iconImageID: "original-image",
              updatedAt: date, canUnlink: true)
    }

    private func review(_ sources: [PinkhaCollectedSource], group: String = "סוגיה",
                        space: String = "space", object: String = "parent",
                        generation: UUID = UUID(),
                        snapshots supplied: [UUID: TorahRelatedDocumentsSnapshot]? = nil) throws -> Review {
        let input = try Review.Input(sources: sources, group: group, spaceID: space,
            objectID: object, sourceSnapshotID: generation)
        var snapshots = supplied ?? [:]
        if supplied == nil, let first = input.sources.first {
            snapshots[first.id] = .init(documents: [record(try input.selection(for: first.id).relationshipRef,
                                                         space: space)],
                coverage: .indexedTargetsOnly, limitations: [.indexFreshnessUnverified, .resultLimitReached])
            if input.sources.count > 1 {
                snapshots[input.sources[1].id] = .init(documents: [], coverage: .currentDocumentOnly,
                                                     limitations: [.blockAssociationsNotIndexed])
            }
        }
        return try Review(input: input, snapshots: snapshots)
    }

    private func state(_ review: Review, sourceID: UUID? = nil, visible: Bool = true) throws -> State {
        let selected: UUID
        if let sourceID { selected = sourceID }
        else { selected = try XCTUnwrap(review.input.sources.first).id }
        return try State(review: review, sourceID: selected, parentIsVisible: visible)
    }

    private func capture(_ state: State) throws -> PinkhaCollectedSourceReview {
        try .init(input: state.origin.captureInput, sources: state.origin.review.input.sources,
                  spaceID: state.origin.review.input.spaceID, objectID: state.origin.review.input.objectID)
    }

    private func present(_ state: inout State) throws -> State.Child {
        let request = try XCTUnwrap(state.beginEntry())
        let current = state.origin.review
        let read = try capture(state)
        XCTAssertTrue(try state.completeEntry(request, current: current, capture: read))
        return try XCTUnwrap(state.child)
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testOriginRetainsTheWholeOrderedGroupAndExactSelectedCapture() throws {
        let sources = try [source(0), source(1, saved: false), source(2, edition: "edition-B")]
        let accepted = try review(sources)
        let value = try state(accepted, sourceID: sources[2].id)
        XCTAssertEqual(value.origin.review.id, accepted.id)
        XCTAssertEqual(try bytes(value.origin.review.input.sources), try bytes(sources))
        XCTAssertEqual(try bytes(value.origin.source), try bytes(sources[2]))
        XCTAssertEqual(value.origin.captureInput.sourceID, sources[2].id)
        XCTAssertEqual(value.origin.captureInput.sourceSnapshotID, accepted.input.sourceSnapshotID)
        XCTAssertEqual(value.origin.source.sourceContext?.editionID, "edition-B")
    }

    func testOriginCannotSelectAnUnknownCapture() throws {
        let accepted = try review([source()])
        XCTAssertThrowsError(try state(accepted, sourceID: UUID()))
    }

    func testLinkOnlyCaptureDoesNotInventRetainedText() throws {
        let saved = try source(0)
        let linkOnly = try source(1, saved: false)
        let accepted = try review([saved, linkOnly])
        XCTAssertThrowsError(try state(accepted, sourceID: linkOnly.id))
        XCTAssertEqual(accepted.input.sources.count, 2)
        XCTAssertNil(linkOnly.excerpt)
        XCTAssertNoThrow(try state(accepted, sourceID: saved.id))
    }

    func testDuplicateCaptureIdentityIsRejectedByTheOriginalInput() throws {
        let original = try source()
        XCTAssertThrowsError(try review([original, original]))
    }

    func testSameReferenceAndDifferentEditionsRemainSeparateOrigins() throws {
        let sources = try [source(0), source(1, edition: "edition-B")]
        let accepted = try review(sources)
        let a = try state(accepted, sourceID: sources[0].id)
        let b = try state(accepted, sourceID: sources[1].id)
        XCTAssertNotEqual(a.origin.id, b.origin.id)
        XCTAssertNotEqual(a.origin.captureInput, b.origin.captureInput)
        XCTAssertEqual(a.origin.source.sourceContext?.editionID, "edition-A")
        XCTAssertEqual(b.origin.source.sourceContext?.editionID, "edition-B")
        XCTAssertEqual(a.origin.review.input.sources.map(\.id), sources.map(\.id))
    }

    func testOriginKeepsTheOriginalAllFieldRecordAndCoverage() throws {
        let accepted = try review([source(0), source(1), source(2)])
        let value = try state(accepted)
        let dto = try XCTUnwrap(value.origin.review.documents.first?.targets.first?.record)
        XCTAssertEqual(dto.id, "original-record")
        XCTAssertEqual(dto.spaceID, "space")
        XCTAssertEqual(dto.objectID, "linked-document")
        XCTAssertEqual(dto.title, "Original title")
        XCTAssertEqual(dto.snippet, "full original passage")
        XCTAssertEqual(dto.sourceReference, "Genesis 1:1")
        XCTAssertEqual(dto.kind, .note)
        XCTAssertEqual(dto.blockID, "original-block")
        XCTAssertEqual(dto.typeID, "original-type")
        XCTAssertEqual(dto.iconEmoji, "📖")
        XCTAssertEqual(dto.iconName, "original-icon")
        XCTAssertEqual(dto.iconImageID, "original-image")
        XCTAssertEqual(dto.updatedAt, date)
        XCTAssertTrue(dto.canUnlink)
        let first = try XCTUnwrap(value.origin.review.snapshots[accepted.input.sources[0].id])
        XCTAssertEqual(first.coverage, .indexedTargetsOnly)
        XCTAssertEqual(first.limitations, [.indexFreshnessUnverified, .resultLimitReached])
        XCTAssertEqual(value.origin.review.loadedSourceCount, 2)
        XCTAssertNotNil(value.origin.review.snapshots[accepted.input.sources[1].id])
        XCTAssertNil(value.origin.review.snapshots[accepted.input.sources[2].id])
    }

    func testAcceptedEmptyAndUnavailableReadsStayDifferentDuringCaptureReview() throws {
        let sources = try [source(0), source(1), source(2)]
        let accepted = try review(sources)
        var value = try state(accepted, sourceID: sources[2].id)
        _ = try present(&value)
        XCTAssertEqual(value.origin.review.snapshots[sources[1].id]?.documents.count, 0)
        XCTAssertNil(value.origin.review.snapshots[sources[2].id])
        XCTAssertEqual(value.origin.review.loadedSourceCount, 2)
        XCTAssertEqual(value.origin.review.documents.count, 1)
    }

    func testAllUnavailableLinkReadsDoNotPreventAnOtherwiseValidSavedCapture() throws {
        let saved = try source()
        let accepted = try review([saved], snapshots: [:])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertEqual(child.source.id, saved.id)
        XCTAssertEqual(value.origin.review.loadedSourceCount, 0)
        XCTAssertTrue(value.origin.review.documents.isEmpty)
    }

    func testFullHiddenPayloadMutationAndReorderRemainInTheOriginalWitness() throws {
        let sources = try [source(0), source(1, saved: false), source(2)]
        let value = try state(review(sources))
        let changed = try source(2, id: sources[2].id, text: "hidden text changed")
        for current in [[sources[0], sources[1], changed],
                        [sources[2], sources[1], sources[0]],
                        [sources[0], sources[1]]] {
            XCTAssertThrowsError(try value.origin.review.input.validateSources(current,
                spaceID: "space", objectID: "parent", group: "סוגיה"))
        }
        XCTAssertEqual(try bytes(value.origin.review.input.sources), try bytes(sources))
    }

    func testRawScopeAndGroupBytesRemainBound() throws {
        let saved = try source(group: "\u{00e9}")
        let accepted = try review([saved], group: "\u{00e9}", space: "\u{00e9}", object: "\u{00e9}")
        let value = try state(accepted)
        XCTAssertThrowsError(try value.origin.review.input.validateScope(
            spaceID: "e\u{0301}", objectID: "\u{00e9}", group: "\u{00e9}"))
        XCTAssertThrowsError(try value.origin.review.input.validateScope(
            spaceID: "\u{00e9}", objectID: "e\u{0301}", group: "\u{00e9}"))
        XCTAssertThrowsError(try value.origin.review.input.validateScope(
            spaceID: "\u{00e9}", objectID: "\u{00e9}", group: "e\u{0301}"))
        XCTAssertEqual(try bytes(value.origin.source), try bytes(saved))
    }

    func testAnotherReviewWithIdenticalInputCannotReplaceThisOrigin() throws {
        let accepted = try review([source()])
        let replacement = try Review(input: accepted.input, snapshots: accepted.snapshots)
        let value = try state(accepted)
        XCTAssertEqual(accepted.input, replacement.input)
        XCTAssertNotEqual(accepted.id, replacement.id)
        XCTAssertThrowsError(try value.origin.validate(replacement))
        XCTAssertNoThrow(try value.origin.validate(accepted))
    }

    func testAReadForAnotherCaptureCannotCompleteEntry() throws {
        let sources = try [source(0), source(1)]
        let accepted = try review(sources)
        var a = try state(accepted, sourceID: sources[0].id)
        let b = try state(accepted, sourceID: sources[1].id)
        let request = try XCTUnwrap(a.beginEntry())
        XCTAssertThrowsError(try a.completeEntry(request, current: accepted, capture: capture(b)))
        XCTAssertNil(a.child)
        XCTAssertTrue(a.isCurrent(request))
    }

    func testHiddenParentCannotBeginAnEntry() throws {
        var value = try state(review([source()]), visible: false)
        XCTAssertNil(value.beginEntry())
        value.parentDidAppear()
        XCTAssertNotNil(value.beginEntry())
        XCTAssertNil(value.beginEntry())
    }

    func testEntryUsesAUniqueRequestAndRetainsTheActualReadPayload() throws {
        let saved = try source()
        let accepted = try review([saved])
        var value = try state(accepted)
        let request = try XCTUnwrap(value.beginEntry())
        XCTAssertTrue(value.isLoading)
        XCTAssertNil(value.beginEntry())
        let read = try capture(value)
        XCTAssertTrue(try value.completeEntry(request, current: accepted, capture: read))
        XCTAssertFalse(value.isLoading)
        let child = try XCTUnwrap(value.presentedChild)
        XCTAssertEqual(child.originID, value.origin.id)
        XCTAssertEqual(child.input, read.input)
        XCTAssertEqual(try bytes(child.source), try bytes(read.source))
        XCTAssertFalse(try value.completeEntry(request, current: accepted, capture: read))
    }

    func testRequestFromAnotherHandoffCannotCompleteThisOne() throws {
        let accepted = try review([source()])
        var a = try state(accepted)
        var b = try state(accepted)
        let old = try XCTUnwrap(a.beginEntry())
        let current = try XCTUnwrap(b.beginEntry())
        let read = try capture(b)
        XCTAssertFalse(try b.completeEntry(old, current: accepted, capture: read))
        XCTAssertTrue(b.isCurrent(current))
        XCTAssertTrue(try b.completeEntry(current, current: accepted, capture: read))
    }

    func testFailedEntryRequiresExplicitRetryAndRejectsTheOldCompletion() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let old = try XCTUnwrap(value.beginEntry())
        XCTAssertTrue(value.fail(old, error: PinkhaResearchError.writeConflict))
        XCTAssertTrue(value.canRetry)
        XCTAssertNil(value.beginEntry())
        let current = try XCTUnwrap(value.beginEntry(explicitRetry: true))
        XCTAssertNotEqual(old.id, current.id)
        let read = try capture(value)
        XCTAssertFalse(try value.completeEntry(old, current: accepted, capture: read))
        XCTAssertTrue(try value.completeEntry(current, current: accepted, capture: read))
    }

    func testHideAloneCannotBecomeTheActualDismissalReceipt() throws {
        var value = try state(review([source()]))
        let child = try present(&value)
        XCTAssertTrue(value.hide(child.id))
        XCTAssertNil(value.presentedChild)
        XCTAssertNotNil(value.child)
        XCTAssertFalse(value.hasActuallyDismissed)
        XCTAssertNil(value.beginReturn())
        XCTAssertFalse(value.hide(child.id))
    }

    func testWrongAndRepeatedDismissalReceiptsCannotStartAnotherReturn() throws {
        var value = try state(review([source()]))
        let child = try present(&value)
        XCTAssertFalse(value.didDismiss(UUID()))
        XCTAssertFalse(value.hasActuallyDismissed)
        XCTAssertTrue(value.didDismiss(child.id))
        XCTAssertFalse(value.didDismiss(child.id))
        XCTAssertNotNil(value.beginReturn())
        XCTAssertNil(value.beginReturn())
    }

    func testDismissalBeforeParentAppearanceWaitsForActualVisibility() throws {
        var value = try state(review([source()]))
        let child = try present(&value)
        value.parentDidDisappear()
        XCTAssertTrue(value.holdsChildLifetime)
        XCTAssertFalse(value.isRetired)
        XCTAssertTrue(value.didDismiss(child.id))
        XCTAssertNil(value.beginReturn())
        value.parentDidAppear()
        XCTAssertNotNil(value.beginReturn())
    }

    func testParentAppearanceBeforeDismissalStillWaitsForTheReceipt() throws {
        var value = try state(review([source()]))
        let child = try present(&value)
        value.parentDidDisappear()
        value.parentDidAppear()
        XCTAssertNil(value.beginReturn())
        XCTAssertTrue(value.didDismiss(child.id))
        XCTAssertNotNil(value.beginReturn())
    }

    func testLosingParentDuringEntryRetiresThePendingRequest() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let request = try XCTUnwrap(value.beginEntry())
        let read = try capture(value)
        value.parentDidDisappear()
        XCTAssertTrue(value.isRetired)
        XCTAssertFalse(try value.completeEntry(request, current: accepted, capture: read))
        value.parentDidAppear()
        XCTAssertNil(value.beginEntry(explicitRetry: true))
    }

    func testLosingParentDuringReturnCannotRestoreTheOldReview() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertTrue(value.didDismiss(child.id))
        let request = try XCTUnwrap(value.beginReturn())
        value.parentDidDisappear()
        XCTAssertTrue(value.isRetired)
        XCTAssertNil(try value.completeReturn(request, current: accepted))
    }

    func testSuccessfulReturnConsumesTheSameOriginalReviewOnce() throws {
        let accepted = try review([source(0), source(1), source(2)])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertTrue(value.didDismiss(child.id))
        let request = try XCTUnwrap(value.beginReturn())
        let origin = try XCTUnwrap(value.completeReturn(request, current: accepted))
        XCTAssertEqual(origin.review.id, accepted.id)
        XCTAssertEqual(origin.review.input, accepted.input)
        XCTAssertEqual(origin.review.documents.map(\.id), accepted.documents.map(\.id))
        XCTAssertEqual(origin.review.snapshots.count, accepted.snapshots.count)
        XCTAssertTrue(value.isConsumed)
        XCTAssertNil(try value.completeReturn(request, current: accepted))
        XCTAssertNil(value.beginEntry())
        XCTAssertNil(value.beginReturn(explicitRetry: true))
    }

    func testReturnFailureCanRetryOnlyTheSameOriginWithANewRequest() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertTrue(value.didDismiss(child.id))
        let old = try XCTUnwrap(value.beginReturn())
        XCTAssertTrue(value.fail(old, error: PinkhaResearchError.writeConflict))
        XCTAssertTrue(value.canRetry)
        XCTAssertNil(value.beginReturn())
        let next = try XCTUnwrap(value.beginReturn(explicitRetry: true))
        XCTAssertNil(try value.completeReturn(old, current: accepted))
        XCTAssertNotNil(try value.completeReturn(next, current: accepted))
    }

    func testReturnRejectsAnIdenticalLookingReplacementUnion() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertTrue(value.didDismiss(child.id))
        let request = try XCTUnwrap(value.beginReturn())
        let replacement = try Review(input: accepted.input, snapshots: accepted.snapshots)
        XCTAssertThrowsError(try value.completeReturn(request, current: replacement))
        XCTAssertFalse(value.isConsumed)
        XCTAssertTrue(value.isCurrent(request))
    }

    func testRendererRetryKeepsSheetIdentityAndInvalidatesTheOldRendererToken() throws {
        var value = try state(review([source()]))
        let first = try present(&value)
        XCTAssertTrue(value.retryRenderer(childID: first.id, rendererID: first.rendererID))
        let second = try XCTUnwrap(value.presentedChild)
        XCTAssertEqual(first.id, second.id)
        XCTAssertEqual(first.originID, second.originID)
        XCTAssertEqual(first.input, second.input)
        XCTAssertNotEqual(first.rendererID, second.rendererID)
        XCTAssertEqual(try bytes(first.source), try bytes(second.source))
        XCTAssertFalse(value.isCurrent(childID: first.id, rendererID: first.rendererID))
        XCTAssertTrue(value.isCurrent(childID: second.id, rendererID: second.rendererID))
        XCTAssertFalse(value.retryRenderer(childID: first.id, rendererID: first.rendererID))
    }

    func testReaderConsumptionIsOneUseAndPrecludesLaterReturn() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let child = try present(&value)
        XCTAssertTrue(try value.consumeReader(childID: child.id, rendererID: child.rendererID,
                                             input: child.input, current: accepted))
        XCTAssertTrue(value.isConsumed)
        XCTAssertNil(value.presentedChild)
        XCTAssertFalse(try value.consumeReader(childID: child.id, rendererID: child.rendererID,
                                              input: child.input, current: accepted))
        XCTAssertFalse(value.didDismiss(child.id))
        XCTAssertNil(value.beginReturn())
    }

    func testWrongReaderInputCannotConsumeTheCurrentChild() throws {
        let sources = try [source(0), source(1)]
        let accepted = try review(sources)
        var value = try state(accepted, sourceID: sources[0].id)
        let child = try present(&value)
        let other = try State.Origin(review: accepted, sourceID: sources[1].id)
        XCTAssertThrowsError(try value.consumeReader(childID: child.id, rendererID: child.rendererID,
                                                    input: other.captureInput, current: accepted))
        XCTAssertFalse(value.isConsumed)
        XCTAssertTrue(value.isCurrent(childID: child.id, rendererID: child.rendererID))
    }

    func testRetirementRejectsEveryRetainedChildAndRequest() throws {
        let accepted = try review([source()])
        var value = try state(accepted)
        let child = try present(&value)
        value.retire()
        XCTAssertNil(value.child)
        XCTAssertNil(value.presentedChild)
        XCTAssertFalse(value.hide(child.id))
        XCTAssertFalse(value.didDismiss(child.id))
        XCTAssertFalse(try value.consumeReader(childID: child.id, rendererID: child.rendererID,
                                              input: child.input, current: accepted))
        XCTAssertNil(value.beginEntry(explicitRetry: true))
        XCTAssertNil(value.beginReturn(explicitRetry: true))
    }
}
