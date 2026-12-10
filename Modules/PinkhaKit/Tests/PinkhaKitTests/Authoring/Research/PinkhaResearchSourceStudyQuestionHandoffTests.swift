import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Actual original capture and handoff values; no provider, compiler or runtime substitute.
final class PinkhaResearchSourceStudyQuestionHandoffTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias State = PinkhaResearchSourceStudyQuestionHandoff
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


    private struct Fixture {
        let input: Study.Input
        let study: Study
        let card: Parent.Presentation
        var parent: Parent
        var handoff: State
    }

    private func fixture(_ captures: [PinkhaCollectedSource], originIndex: Int = 0,
                         group: String = "סוגיה", space: String = "space",
                         object: String = "document") throws -> Fixture {
        let accepted = try input(captures, group: group, space: space, object: object)
        let study = try Study(input: accepted)
        var parent = Parent()
        let initial = parent.begin(study)
        XCTAssertTrue(try parent.complete(initial, current: accepted))
        for _ in 0..<originIndex {
            let old = try XCTUnwrap(parent.presentation)
            let next = try XCTUnwrap(parent.move(.next, from: old.id))
            XCTAssertTrue(try parent.complete(next, current: accepted))
        }
        let card = try XCTUnwrap(parent.presentation)
        let handoff = try State(study: study, presentation: card, parentIsVisible: true)
        parent.discard()
        return Fixture(input: accepted, study: study, card: card, parent: parent, handoff: handoff)
    }

    private func present(_ f: inout Fixture) throws -> State.Child {
        let request = try XCTUnwrap(f.handoff.beginEntry())
        XCTAssertTrue(try f.handoff.completeEntry(request, current: f.input))
        return try XCTUnwrap(f.handoff.child)
    }

    private func returning(_ f: inout Fixture) throws -> State.Request {
        let child = try present(&f)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        return try XCTUnwrap(f.handoff.beginReturn())
    }

    func testOriginKeepsExactSavedPositionAndCompleteUnfilteredGroup() throws {
        let captures = try [source(0), source(1, saved: false), source(2), source(3, saved: false)]
        let f = try fixture(captures, originIndex: 1)
        XCTAssertEqual(f.handoff.origin.source.id, captures[2].id)
        XCTAssertEqual(f.handoff.origin.index, 1)
        XCTAssertEqual(try bytes(f.handoff.origin.study.input.sources), try bytes(captures))
        XCTAssertEqual(f.handoff.origin.study.savedCount, 2)
        XCTAssertEqual(f.handoff.origin.study.totalCount, 4)
        XCTAssertEqual(f.handoff.origin.study.linkOnlyCount, 2)
        XCTAssertNil(f.parent.study)
        XCTAssertNil(f.parent.presentation)
        XCTAssertEqual(f.handoff.origin.presentationID, f.card.id)
    }

    func testEntryRequiresItsOriginalGenerationAndPublishesOneOriginalChild() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let request = try XCTUnwrap(f.handoff.beginEntry())
        let newGeneration = try input(captures)
        XCTAssertThrowsError(try f.handoff.completeEntry(request, current: newGeneration))
        XCTAssertNil(f.handoff.child)
        XCTAssertTrue(f.handoff.isCurrent(request))
        XCTAssertTrue(try f.handoff.completeEntry(request, current: f.input))
        let child = try XCTUnwrap(f.handoff.presentedChild)
        XCTAssertEqual(try bytes(child.source), try bytes(captures[0]))
        XCTAssertFalse(try f.handoff.completeEntry(request, current: f.input))
        XCTAssertNil(f.handoff.beginEntry())
        XCTAssertEqual(f.handoff.child?.id, child.id)
    }

    func testForeignStudyOrRequestCannotAcquireTheRetainedCapture() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let otherStudy = try Study(input: input([source(2)]))
        XCTAssertThrowsError(try State(study: otherStudy, presentation: f.card, parentIsVisible: true))
        var other = try State(study: f.study, presentation: f.card, parentIsVisible: true)
        let foreign = try XCTUnwrap(other.beginEntry())
        let current = try XCTUnwrap(f.handoff.beginEntry())
        XCTAssertFalse(try f.handoff.completeEntry(foreign, current: f.input))
        XCTAssertTrue(f.handoff.isCurrent(current))
        XCTAssertNil(f.handoff.child)
        XCTAssertTrue(try f.handoff.completeEntry(current, current: f.input))
    }

    func testHideIntentRetainsChildAndCannotStartReturn() throws {
        var f = try fixture([source(0), source(1)])
        let child = try present(&f)
        f.handoff.hide(child.id)
        XCTAssertNil(f.handoff.presentedChild)
        XCTAssertEqual(f.handoff.child?.id, child.id)
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertNil(f.parent.presentation)
    }

    func testOnlyMatchingActualDismissalCanBeConsumedOnce() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        XCTAssertFalse(f.handoff.didDismiss(UUID()))
        XCTAssertNotNil(f.handoff.presentedChild)
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertFalse(f.handoff.didDismiss(child.id))
        XCTAssertNil(f.handoff.presentedChild)
        XCTAssertEqual(f.handoff.child?.id, child.id)
        let request = try XCTUnwrap(f.handoff.beginReturn())
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.isCurrent(request))
    }

    func testActualDismissalWhileCoveredStillNeedsIndependentParentAppearance() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.parentDidDisappear()
        XCTAssertFalse(f.handoff.parentIsVisible)
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
        f.handoff.parentDidAppear()
        XCTAssertNotNil(f.handoff.beginReturn())
    }

    func testParentAppearanceAloneDoesNotManufactureChildDismissal() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.parentDidDisappear()
        f.handoff.hide(child.id)
        f.handoff.parentDidAppear()
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertNotNil(f.handoff.beginReturn())
    }

    func testSameGenerationReturnCreatesFreshCardAtOriginalUUIDAndIndex() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        var f = try fixture(captures, originIndex: 1)
        let request = try returning(&f)
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: f.input))
        XCTAssertTrue(f.handoff.isConsumed)
        let fresh = try f.parent.beginQuestionReturn(origin, current: f.input)
        XCTAssertTrue(try f.parent.complete(fresh, current: f.input))
        let card = try XCTUnwrap(f.parent.presentation)
        XCTAssertEqual(card.source.id, captures[2].id)
        XCTAssertEqual(card.index, 1)
        XCTAssertNotEqual(card.id, f.card.id)
        XCTAssertFalse(f.parent.isCurrent(presentationID: f.card.id, sourceID: f.card.source.id))
        XCTAssertEqual(card.savedCount, 2)
        XCTAssertEqual(card.linkOnlyCount, 1)
    }

    func testNewGenerationRequiresNewStudyWhileOldValidationStaysStrict() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures, originIndex: 1)
        let request = try returning(&f)
        let current = try input(captures)
        XCTAssertNotEqual(current.sourceSnapshotID, f.input.sourceSnapshotID)
        XCTAssertThrowsError(try f.study.validate(current))
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        let fresh = try f.parent.beginQuestionReturn(origin, current: current)
        XCTAssertThrowsError(try f.parent.complete(fresh, current: f.input))
        // A refused old input must not be treated as the accepted new generation.
        XCTAssertNil(f.parent.presentation)
        var nextParent = Parent()
        let accepted = try nextParent.beginQuestionReturn(origin, current: current)
        XCTAssertTrue(try nextParent.complete(accepted, current: current))
        XCTAssertEqual(nextParent.study?.input, current)
        XCTAssertEqual(nextParent.presentation?.source.id, captures[1].id)
        XCTAssertNotEqual(nextParent.presentation?.id, f.card.id)
        XCTAssertThrowsError(try f.study.validate(current))
    }

    func testHiddenAdditionRemovalReorderAndMissingOriginRefuseReturn() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let variants = [
            Array(captures.prefix(2)),
            [captures[0], captures[2]],
            [captures[2], captures[1], captures[0]],
            captures + [try source(3, saved: false)],
            [captures[1], captures[2]]
        ]
        for variant in variants {
            var f = try fixture(captures)
            let request = try returning(&f)
            let current = try input(variant)
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: current))
            XCTAssertFalse(f.handoff.isConsumed)
            XCTAssertNil(f.parent.study)
            XCTAssertNil(f.parent.presentation)
        }
    }

    func testOpaqueCanonicalPayloadAndEditionChangesCannotRideNewGeneration() throws {
        let captures = try [source(0), source(1, saved: false)]
        let changedMetadata = try changed(captures[1],
            path: ["association", "customMetadata", "future-metadata"], value: "new-hidden-value")
        let changedPayload = try changed(captures[0],
            path: ["excerpt", "rawProviderPayload"], value: "{\"opaque\":\"different\"}")
        let changedEdition = try source(0, id: captures[0].id, edition: "edition-B")
        let variants = [[captures[0], changedMetadata], [changedPayload, captures[1]],
                        [changedEdition, captures[1]]]
        for variant in variants {
            var f = try fixture(captures)
            let request = try returning(&f)
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: input(variant)))
            XCTAssertFalse(f.handoff.isConsumed)
            XCTAssertNil(f.parent.presentation)
        }
    }

    func testRawUTF8SpaceObjectAndGroupRemainOriginalAuthority() throws {
        let captures = try [source(0)]
        let acceptedSpace = "spac\u{00E9}"
        let acceptedObject = "docum\u{00E9}nt"
        var f = try fixture(captures, space: acceptedSpace, object: acceptedObject)
        let request = try returning(&f)
        let variants = [
            try input(captures, space: "space\u{0301}", object: acceptedObject),
            try input(captures, space: acceptedSpace, object: "docume\u{0301}nt"),
            try input(captures, group: "", space: acceptedSpace, object: acceptedObject)
        ]
        for current in variants {
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: current))
        }
        XCTAssertFalse(f.handoff.isConsumed)
        XCTAssertNil(f.parent.presentation)
    }

    func testOriginLosingSavedTextCannotBecomeAReaderOrFreshCard() throws {
        let saved = try source(0)
        let linkOnly = try source(0, id: saved.id, saved: false)
        let other = try source(1)
        var f = try fixture([saved, other])
        let request = try returning(&f)
        XCTAssertThrowsError(try f.handoff.completeReturn(request, current: input([linkOnly, other])))
        XCTAssertFalse(f.handoff.isConsumed)
        XCTAssertNil(f.parent.presentation)
        XCTAssertNil(f.parent.study)
    }

    func testEntryFailureIsUnavailableNotAnAcceptedEmptyQuestionChild() throws {
        var f = try fixture([source(0)])
        let request = try XCTUnwrap(f.handoff.beginEntry())
        XCTAssertTrue(f.handoff.fail(request, error: URLError(.cannotConnectToHost)))
        XCTAssertEqual((f.handoff.error as? URLError)?.code, .cannotConnectToHost)
        XCTAssertNil(f.handoff.child)
        XCTAssertFalse(f.handoff.isLoading)
        XCTAssertNil(f.handoff.beginEntry())
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertFalse(try f.handoff.completeEntry(request, current: f.input))
        XCTAssertNil(f.parent.presentation)
    }

    func testParentDepartureRetiresPendingEntryAndItsLateResult() throws {
        var f = try fixture([source(0)])
        let request = try XCTUnwrap(f.handoff.beginEntry())
        f.handoff.parentDidDisappear()
        XCTAssertTrue(f.handoff.isRetired)
        f.handoff.parentDidAppear()
        XCTAssertFalse(f.handoff.parentIsVisible)
        XCTAssertFalse(try f.handoff.completeEntry(request, current: f.input))
        XCTAssertFalse(f.handoff.fail(request, error: URLError(.timedOut)))
        XCTAssertNil(f.handoff.child)
    }

    func testInterruptedReturnNeedsExplicitNewReadAfterParentReappears() throws {
        var f = try fixture([source(0)])
        let first = try returning(&f)
        f.handoff.parentDidDisappear()
        XCTAssertFalse(f.handoff.isCurrent(first))
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        f.handoff.parentDidAppear()
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.canRetryReturn)
        let second = try XCTUnwrap(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertNil(try f.handoff.completeReturn(first, current: f.input))
        XCTAssertNotNil(try f.handoff.completeReturn(second, current: f.input))
        XCTAssertTrue(f.handoff.isConsumed)
    }

    func testFailedReturnNeedsExplicitRetryAndCannotRearmOldRequests() throws {
        var f = try fixture([source(0)])
        let first = try returning(&f)
        XCTAssertTrue(f.handoff.fail(first, error: URLError(.timedOut)))
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.canRetryReturn)
        let retry = try XCTUnwrap(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertFalse(f.handoff.fail(first, error: CancellationError()))
        XCTAssertTrue(f.handoff.isCurrent(retry))
        XCTAssertNotNil(try f.handoff.completeReturn(retry, current: f.input))
        XCTAssertFalse(f.handoff.canRetryReturn)
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
    }

    func testConsumedReturnCannotBeReplayedEvenAfterAReportedCallbackFailure() throws {
        var f = try fixture([source(0)])
        let request = try returning(&f)
        let childID = try XCTUnwrap(f.handoff.child?.id)
        XCTAssertNotNil(try f.handoff.completeReturn(request, current: f.input))
        XCTAssertTrue(f.handoff.isConsumed)
        f.handoff.retire(error: URLError(.unknown))
        XCTAssertNil(try f.handoff.completeReturn(request, current: f.input))
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertFalse(f.handoff.didDismiss(childID))
        XCTAssertNil(f.handoff.presentedChild)
    }

    func testFreshReturnedStudyKeepsOriginalIndexComparisonAndReaderGenerationChecks() throws {
        let captures = try [source(0), source(1), source(2, saved: false)]
        var f = try fixture(captures)
        let request = try returning(&f)
        let current = try input(captures)
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        let initial = try f.parent.beginQuestionReturn(origin, current: current)
        XCTAssertTrue(try f.parent.complete(initial, current: current))
        let card = try XCTUnwrap(f.parent.presentation)
        let index = try XCTUnwrap(f.parent.beginIndex(from: card.id))
        let selected = try XCTUnwrap(f.parent.select(sourceID: captures[1].id, from: index.id))
        XCTAssertTrue(try f.parent.complete(selected, current: current))
        let second = try XCTUnwrap(f.parent.presentation)
        let comparison = try XCTUnwrap(f.parent.beginComparison(from: second.id))
        XCTAssertTrue(try f.parent.completeComparisonReturn(comparison.id, current: current))
        let returned = try XCTUnwrap(f.parent.presentation)
        XCTAssertThrowsError(try f.parent.consumeReader(from: returned.id, current: f.input,
                                                        selected: returned.input))
        XCTAssertNil(f.parent.presentation)
        XCTAssertNil(f.parent.study)
    }

    func testLargeFullGroupRetainsHiddenMembersAndOriginalLastSavedPosition() throws {
        let captures = try (0..<512).map { try source($0, saved: !$0.isMultiple(of: 4)) }
        var f = try fixture(captures, originIndex: 383)
        let request = try returning(&f)
        let current = try input(captures)
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        let fresh = try f.parent.beginQuestionReturn(origin, current: current)
        XCTAssertTrue(try f.parent.complete(fresh, current: current))
        let card = try XCTUnwrap(f.parent.presentation)
        XCTAssertEqual(card.source.id, captures[511].id)
        XCTAssertEqual(card.index, 383)
        XCTAssertEqual(card.totalCount, 512)
        XCTAssertEqual(card.savedCount, 384)
        XCTAssertEqual(card.linkOnlyCount, 128)
        XCTAssertEqual(try bytes(f.parent.study?.input.sources), try bytes(captures))
    }
}
