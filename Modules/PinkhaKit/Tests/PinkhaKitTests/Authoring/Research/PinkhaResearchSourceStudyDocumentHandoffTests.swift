import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Real original group/capture values and the production document-handoff state.
/// Runtime acceptance is separate; no provider or native authority is manufactured.
final class PinkhaResearchSourceStudyDocumentHandoffTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias State = PinkhaResearchSourceStudyDocumentHandoff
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


    func testDocumentChildKeepsExactOriginAndAllHiddenGroupPayloads() throws {
        let captures = try [source(0), source(1, saved: false), source(2, edition: "edition-B"),
                            source(3, saved: false)]
        var f = try fixture(captures, originIndex: 1)
        let child = try present(&f)
        XCTAssertEqual(f.handoff.origin.index, 1)
        XCTAssertEqual(f.handoff.origin.presentationID, f.card.id)
        XCTAssertEqual(child.source.id, captures[2].id)
        XCTAssertEqual(try bytes(child.source), try bytes(captures[2]))
        XCTAssertEqual(try bytes(child.input.sources), try bytes(captures))
        XCTAssertEqual(child.input, f.input)
        XCTAssertEqual(f.handoff.origin.study.savedCount, 2)
        XCTAssertEqual(f.handoff.origin.study.linkOnlyCount, 2)
        XCTAssertNil(f.parent.presentation)
    }

    func testRepeatedReferenceAndEditionRemainDistinctOriginalCaptures() throws {
        let captures = try [source(0, edition: "edition-A"), source(1, edition: "edition-B"),
                            source(2, saved: false)]
        var f = try fixture(captures, originIndex: 1)
        let child = try present(&f)
        XCTAssertNotEqual(captures[0].id, captures[1].id)
        XCTAssertEqual(child.source.id, captures[1].id)
        XCTAssertEqual(child.input.sources.map(\.id), captures.map(\.id))
        XCTAssertEqual(child.input.sources.count, 3)
        XCTAssertEqual(try bytes(child.input.sources[0]), try bytes(captures[0]))
        XCTAssertEqual(try bytes(child.input.sources[2]), try bytes(captures[2]))
    }

    func testEntryRequiresVisibleParentAndPublishesOnlyOnce() throws {
        var f = try fixture([source(0)])
        f.handoff.parentDidDisappear()
        XCTAssertNil(f.handoff.beginEntry())
        XCTAssertNil(f.handoff.child)
        f.handoff.parentDidAppear()
        let request = try XCTUnwrap(f.handoff.beginEntry())
        XCTAssertTrue(try f.handoff.completeEntry(request, current: f.input))
        let childID = try XCTUnwrap(f.handoff.child?.id)
        XCTAssertFalse(try f.handoff.completeEntry(request, current: f.input))
        XCTAssertNil(f.handoff.beginEntry())
        XCTAssertEqual(f.handoff.presentedChild?.id, childID)
    }

    func testEntryRejectsARefreshedGenerationWithoutReinterpretingTheOldCard() throws {
        let captures = try [source(0), source(1, saved: false)]
        var f = try fixture(captures)
        let request = try XCTUnwrap(f.handoff.beginEntry())
        let refreshed = try input(captures)
        XCTAssertThrowsError(try f.handoff.completeEntry(request, current: refreshed))
        XCTAssertTrue(f.handoff.isCurrent(request))
        XCTAssertNil(f.handoff.child)
        XCTAssertTrue(try f.handoff.completeEntry(request, current: f.input))
        XCTAssertEqual(f.handoff.child?.input.sourceSnapshotID, f.input.sourceSnapshotID)
    }

    func testForeignCardAndRequestCannotAcquireAnotherStudy() throws {
        let a = try fixture([source(0)])
        var b = try fixture([source(1)])
        XCTAssertThrowsError(try State(study: a.study, presentation: b.card, parentIsVisible: true))
        var old = a.handoff
        let foreign = try XCTUnwrap(old.beginEntry())
        let current = try XCTUnwrap(b.handoff.beginEntry())
        XCTAssertFalse(try b.handoff.completeEntry(foreign, current: b.input))
        XCTAssertTrue(b.handoff.isCurrent(current))
        XCTAssertTrue(try b.handoff.completeEntry(current, current: b.input))
        XCTAssertEqual(b.handoff.child?.source.id, b.card.source.id)
    }

    func testHideIsNotDismissalAndWrongChildCannotSupplyReceipt() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.hide(UUID())
        XCTAssertEqual(f.handoff.presentedChild?.id, child.id)
        XCTAssertFalse(f.handoff.didDismiss(UUID()))
        f.handoff.hide(child.id)
        XCTAssertNil(f.handoff.presentedChild)
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertFalse(f.handoff.didDismiss(child.id))
        XCTAssertNotNil(f.handoff.beginReturn())
    }

    func testMatchingDismissalCannotManufactureParentVisibility() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.parentDidDisappear()
        XCTAssertFalse(f.handoff.parentIsVisible)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        f.handoff.parentDidAppear()
        XCTAssertNotNil(f.handoff.beginReturn())
    }

    func testParentAppearanceBeforeActualDismissalDoesNotReturnEarly() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.parentDidDisappear()
        f.handoff.parentDidAppear()
        f.handoff.hide(child.id)
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertNotNil(f.handoff.beginReturn())
    }

    func testFullAuthorizedReturnCreatesNewStudyAtExactSavedIndex() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        var f = try fixture(captures, originIndex: 1)
        let request = try returning(&f)
        let current = try input(captures)
        XCTAssertThrowsError(try f.study.validate(current))
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        XCTAssertTrue(f.handoff.isConsumed)
        let restore = try f.parent.beginDocumentReturn(origin, current: current)
        XCTAssertTrue(try f.parent.complete(restore, current: current))
        let card = try XCTUnwrap(f.parent.presentation)
        XCTAssertEqual(card.source.id, captures[2].id)
        XCTAssertEqual(card.index, 1)
        XCTAssertEqual(card.savedCount, 2)
        XCTAssertEqual(card.totalCount, 3)
        XCTAssertEqual(card.linkOnlyCount, 1)
        XCTAssertNotEqual(card.id, f.card.id)
        XCTAssertEqual(f.parent.study?.input, current)
        XCTAssertThrowsError(try f.study.validate(current))
    }

    func testHiddenAdditionRemovalReorderingOrMissingOriginRefusesReturn() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        let variants = [Array(captures.prefix(2)), [captures[0], captures[2]],
                        [captures[2], captures[1], captures[0]],
                        captures + [try source(3, saved: false)], [captures[1], captures[2]]]
        for variant in variants {
            var f = try fixture(captures)
            let request = try returning(&f)
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: input(variant)))
            XCTAssertFalse(f.handoff.isConsumed)
            XCTAssertNil(f.parent.presentation)
        }
    }

    func testOpaqueMetadataProviderPayloadAndEditionChangesRefuseReturn() throws {
        let captures = try [source(0), source(1, saved: false)]
        let hidden = try changed(captures[1],
            path: ["association", "customMetadata", "future-metadata"], value: "changed")
        let payload = try changed(captures[0], path: ["excerpt", "rawProviderPayload"],
                                  value: "{\"opaque\":\"changed\"}")
        let edition = try source(0, id: captures[0].id, edition: "edition-B")
        for variant in [[captures[0], hidden], [payload, captures[1]], [edition, captures[1]]] {
            var f = try fixture(captures)
            let request = try returning(&f)
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: input(variant)))
            XCTAssertFalse(f.handoff.isConsumed)
        }
    }

    func testRawUTF8ScopeAndGroupIdentityAreNotNormalizedIntoAuthority() throws {
        let captures = try [source(0)]
        let space = "spac\u{00E9}"
        let object = "docum\u{00E9}nt"
        var f = try fixture(captures, space: space, object: object)
        let request = try returning(&f)
        for current in [try input(captures, space: "space\u{0301}", object: object),
                        try input(captures, space: space, object: "docume\u{0301}nt"),
                        try input(captures, group: "", space: space, object: object)] {
            XCTAssertThrowsError(try f.handoff.completeReturn(request, current: current))
        }
        XCTAssertFalse(f.handoff.isConsumed)
        XCTAssertNil(f.parent.presentation)
    }

    func testOtherGroupsDoNotBecomePartOfTheOriginalSelectedGroup() throws {
        let selected = try [source(0), source(1, saved: false)]
        let unrelated = try source(2, group: "other")
        var f = try fixture(selected + [unrelated])
        let request = try returning(&f)
        let differentOther = try source(3, group: "other")
        let current = try input(selected + [differentOther])
        XCTAssertEqual(current.sources.map(\.id), selected.map(\.id))
        XCTAssertNotNil(try f.handoff.completeReturn(request, current: current))
        XCTAssertTrue(f.handoff.isConsumed)
    }

    func testLossOfRetainedTextCannotRestoreAnOriginalSavedCapture() throws {
        let saved = try source(0)
        let other = try source(1)
        var f = try fixture([saved, other])
        let request = try returning(&f)
        let link = try source(0, id: saved.id, saved: false)
        XCTAssertThrowsError(try f.handoff.completeReturn(request, current: input([link, other])))
        XCTAssertFalse(f.handoff.isConsumed)
        XCTAssertNil(f.parent.presentation)
    }

    func testNativeOpeningConsumesExactChildOnceBeforeAnyDismissalReceipt() throws {
        var f = try fixture([source(0), source(1, saved: false)])
        let child = try present(&f)
        XCTAssertTrue(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        XCTAssertTrue(f.handoff.isConsumed)
        XCTAssertFalse(f.handoff.isPresented)
        XCTAssertFalse(f.handoff.holdsChildLifetime)
        XCTAssertFalse(f.handoff.hasActuallyDismissed)
        XCTAssertFalse(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        XCTAssertFalse(f.handoff.didDismiss(child.id))
        f.handoff.parentDidAppear()
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertNil(f.parent.presentation)
    }

    func testNativeOpeningAllowsCoveredParentButRequiresLiveChild() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        f.handoff.parentDidDisappear()
        XCTAssertFalse(f.handoff.parentIsVisible)
        XCTAssertTrue(f.handoff.isCurrent(childID: child.id))
        XCTAssertTrue(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        XCTAssertTrue(f.handoff.isConsumed)
    }

    func testNativeOpeningRejectsWrongHiddenDismissedAndRetiredChildren() throws {
        var f = try fixture([source(0)])
        let child = try present(&f)
        XCTAssertFalse(try f.handoff.consumeNativeOpen(childID: UUID(), current: f.input))
        XCTAssertFalse(f.handoff.isConsumed)
        f.handoff.hide(child.id)
        XCTAssertFalse(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        XCTAssertFalse(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        f.handoff.retire()
        XCTAssertFalse(try f.handoff.consumeNativeOpen(childID: child.id, current: f.input))
        XCTAssertFalse(f.handoff.isConsumed)
    }

    func testStaleNativeOpenDoesNotConsumeTheAvailableCloseAndReturnRoute() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let child = try present(&f)
        let refreshed = try input(captures)
        XCTAssertThrowsError(try f.handoff.consumeNativeOpen(childID: child.id, current: refreshed))
        XCTAssertFalse(f.handoff.isConsumed)
        XCTAssertTrue(f.handoff.isCurrent(childID: child.id))
        f.handoff.hide(child.id)
        XCTAssertTrue(f.handoff.didDismiss(child.id))
        let request = try XCTUnwrap(f.handoff.beginReturn())
        XCTAssertNotNil(try f.handoff.completeReturn(request, current: refreshed))
    }

    func testFailedEntryDoesNotPublishAnEmptyDocumentChildOrAutomaticRetry() throws {
        var f = try fixture([source(0)])
        let request = try XCTUnwrap(f.handoff.beginEntry())
        XCTAssertTrue(f.handoff.fail(request, error: URLError(.cannotConnectToHost)))
        XCTAssertEqual((f.handoff.error as? URLError)?.code, .cannotConnectToHost)
        XCTAssertNil(f.handoff.child)
        XCTAssertFalse(f.handoff.isLoading)
        XCTAssertNil(f.handoff.beginEntry())
        XCTAssertNil(f.handoff.beginReturn())
        XCTAssertFalse(try f.handoff.completeEntry(request, current: f.input))
    }

    func testFailedReturnRequiresExplicitFreshRequestAndConsumesOnlySuccess() throws {
        var f = try fixture([source(0)])
        let first = try returning(&f)
        XCTAssertTrue(f.handoff.fail(first, error: URLError(.timedOut)))
        XCTAssertTrue(f.handoff.canRetryReturn)
        XCTAssertFalse(f.handoff.isConsumed)
        f.handoff.parentDidAppear()
        XCTAssertNil(f.handoff.beginReturn())
        let retry = try XCTUnwrap(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertNotEqual(retry.id, first.id)
        XCTAssertNil(try f.handoff.completeReturn(first, current: f.input))
        XCTAssertNotNil(try f.handoff.completeReturn(retry, current: f.input))
        XCTAssertNil(f.handoff.beginReturn(explicitRetry: true))
    }

    func testParentDepartureRetiresPendingEntryAndRejectsItsLateResult() throws {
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

    func testParentDepartureDuringReturnRequiresExplicitNewRead() throws {
        var f = try fixture([source(0)])
        let first = try returning(&f)
        f.handoff.parentDidDisappear()
        XCTAssertFalse(f.handoff.isCurrent(first))
        XCTAssertTrue(f.handoff.holdsChildLifetime)
        f.handoff.parentDidAppear()
        XCTAssertNil(f.handoff.beginReturn())
        let retry = try XCTUnwrap(f.handoff.beginReturn(explicitRetry: true))
        XCTAssertNil(try f.handoff.completeReturn(first, current: f.input))
        XCTAssertNotNil(try f.handoff.completeReturn(retry, current: f.input))
    }

    func testReturnKeepsOriginalIndexComparisonNavigationAndReaderRules() throws {
        let captures = try [source(0), source(1), source(2, saved: false)]
        var f = try fixture(captures)
        let request = try returning(&f)
        let current = try input(captures)
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        let restore = try f.parent.beginDocumentReturn(origin, current: current)
        XCTAssertTrue(try f.parent.complete(restore, current: current))
        let card = try XCTUnwrap(f.parent.presentation)
        let index = try XCTUnwrap(f.parent.beginIndex(from: card.id))
        let select = try XCTUnwrap(f.parent.select(sourceID: captures[1].id, from: index.id))
        XCTAssertTrue(try f.parent.complete(select, current: current))
        let selected = try XCTUnwrap(f.parent.presentation)
        let comparison = try XCTUnwrap(f.parent.beginComparison(from: selected.id))
        XCTAssertTrue(try f.parent.completeComparisonReturn(comparison.id, current: current))
        let returned = try XCTUnwrap(f.parent.presentation)
        XCTAssertThrowsError(try f.parent.consumeReader(from: returned.id, current: f.input,
                                                        selected: returned.input))
        XCTAssertNil(f.parent.study)
    }

    func testDocumentReturnCanEnterUnchangedQuestionsHandoffAtSameCapture() throws {
        let captures = try [source(0), source(1, saved: false), source(2)]
        var f = try fixture(captures, originIndex: 1)
        let request = try returning(&f)
        let current = try input(captures)
        let origin = try XCTUnwrap(f.handoff.completeReturn(request, current: current))
        let restore = try f.parent.beginDocumentReturn(origin, current: current)
        XCTAssertTrue(try f.parent.complete(restore, current: current))
        var questions = try PinkhaResearchSourceStudyQuestionHandoff(
            study: XCTUnwrap(f.parent.study), presentation: XCTUnwrap(f.parent.presentation),
            parentIsVisible: true)
        let entry = try XCTUnwrap(questions.beginEntry())
        XCTAssertTrue(try questions.completeEntry(entry, current: current))
        XCTAssertEqual(questions.child?.source.id, captures[2].id)
        XCTAssertEqual(questions.origin.index, 1)
        XCTAssertEqual(try bytes(questions.origin.study.input.sources), try bytes(captures))
    }

    func testUnchangedQuestionsReturnCanEnterDocumentChildWithoutResettingPosition() throws {
        let captures = try [source(0), source(1), source(2, saved: false)]
        var f = try fixture(captures, originIndex: 1)
        var questions = try PinkhaResearchSourceStudyQuestionHandoff(study: f.study,
            presentation: f.card, parentIsVisible: true)
        let entry = try XCTUnwrap(questions.beginEntry())
        XCTAssertTrue(try questions.completeEntry(entry, current: f.input))
        let child = try XCTUnwrap(questions.child)
        XCTAssertTrue(questions.didDismiss(child.id))
        let back = try XCTUnwrap(questions.beginReturn())
        let origin = try XCTUnwrap(questions.completeReturn(back, current: f.input))
        let restore = try f.parent.beginQuestionReturn(origin, current: f.input)
        XCTAssertTrue(try f.parent.complete(restore, current: f.input))
        var documents = try State(study: XCTUnwrap(f.parent.study),
            presentation: XCTUnwrap(f.parent.presentation), parentIsVisible: true)
        let documentRead = try XCTUnwrap(documents.beginEntry())
        XCTAssertTrue(try documents.completeEntry(documentRead, current: f.input))
        XCTAssertEqual(documents.child?.source.id, captures[1].id)
        XCTAssertEqual(documents.origin.index, 1)
    }
}
