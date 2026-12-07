import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Original captured values and real suspended Tasks. These component tests do
/// not qualify an App presenter, provider, database, clipboard or native reader.
final class PinkhaResearchSourceStudyTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias State = PinkhaResearchSourceStudyState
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

    func testOriginalOrderRepeatedReferencesEditionsAndLinkOnlyCoverageSurviveReopening() throws {
        let first = try source(1, edition: "edition-A")
        let link = try source(2, saved: false)
        let second = try source(3, edition: "edition-B")
        let repeated = try source(4, edition: "edition-A")
        let unrelated = try source(5, group: "other")
        let original = [first, link, second, repeated, unrelated]
        let reopened = try JSONDecoder().decode([PinkhaCollectedSource].self, from: bytes(original))
        let accepted = try input(reopened)
        let study = try Study(input: accepted)
        XCTAssertEqual(study.input.sources.map(\.id), [first.id, link.id, second.id, repeated.id])
        XCTAssertEqual(study.savedSourceIDs, [first.id, second.id, repeated.id])
        XCTAssertEqual(study.totalCount, 4)
        XCTAssertEqual(study.savedCount, 3)
        XCTAssertEqual(study.linkOnlyCount, 1)
        for (index, expected) in [first, second, repeated].enumerated() {
            let actual = try study.source(at: index)
            XCTAssertEqual(try bytes(actual), try bytes(expected))
            let selected = try study.reviewInput(at: index)
            let review = try PinkhaCollectedSourceReview(input: selected, sources: accepted.sources,
                                                        spaceID: "space", objectID: "document")
            XCTAssertEqual(try bytes(review.document), try bytes(XCTUnwrap(expected.capturedDocument)))
            XCTAssertEqual(try actual.selection.sourceContext, expected.sourceContext)
        }
        XCTAssertEqual(try study.source(at: 1).sourceContext?.editionID, "edition-B")
        XCTAssertThrowsError(try study.source(at: -1))
        XCTAssertThrowsError(try study.source(at: 3))
    }

    func testNoSavedTextIsInventedAndOriginalLegacyReaderRefusalRemainsIntact() throws {
        let link = try source(saved: false)
        XCTAssertNil(link.capturedDocument)
        XCTAssertThrowsError(try Study(input: input([link]))) {
            XCTAssertEqual($0 as? Study.Failure, .noSavedExcerpts)
        }
        XCTAssertThrowsError(try input([]))
        let legacy = try source(1, edition: nil)
        let empty = try source(2, text: "")
        let study = try Study(input: input([link, legacy, empty]))
        XCTAssertEqual(study.savedSourceIDs, [legacy.id, empty.id])
        let legacyInput = try study.reviewInput(at: 0)
        let review = try PinkhaCollectedSourceReview(input: legacyInput, sources: study.input.sources,
                                                    spaceID: "space", objectID: "document")
        XCTAssertEqual(try bytes(review.document), try bytes(XCTUnwrap(legacy.capturedDocument)))
        XCTAssertNil(review.document.resolvedSource)
        XCTAssertThrowsError(try review.source.selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
        XCTAssertEqual(try study.source(at: 1).capturedDocument?.segments.first?.text, "")
        XCTAssertThrowsError(try PinkhaCollectedSourceReview.Input(source: link,
            spaceID: "space", objectID: "document", sourceSnapshotID: study.input.sourceSnapshotID))
        XCTAssertThrowsError(try input([legacy, legacy]))
    }

    func testExactUTF8ScopeGroupAndGenerationCannotAuthorizeRetainedPresentation() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let capture = try source(group: composed)
        let generation = UUID()
        let accepted = try input([capture], group: composed, space: composed, object: composed,
                                 generation: generation)
        let study = try Study(input: accepted)
        XCTAssertNoThrow(try study.validate(input([capture], group: composed, space: composed,
                                                 object: composed, generation: generation)))
        let alternatives = [
            try input([capture], group: decomposed, space: composed, object: composed, generation: generation),
            try input([capture], group: composed, space: decomposed, object: composed, generation: generation),
            try input([capture], group: composed, space: composed, object: decomposed, generation: generation),
            try input([capture], group: composed, space: composed, object: composed, generation: UUID())
        ]
        for current in alternatives {
            var state = State()
            let request = state.begin(study)
            XCTAssertThrowsError(try state.complete(request, current: current))
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.study)
            XCTAssertFalse(try state.complete(request, current: accepted))
        }
    }

    func testCompletePayloadAndLinkOnlyMembershipAreRequiredForEveryGroupRead() throws {
        let original = try source(text: "\u{00e9}")
        let link = try source(1, saved: false)
        let generation = UUID()
        let accepted = try input([original, link], group: "", generation: generation)
        let study = try Study(input: accepted)
        let mutations: [([String], Any)] = [
            (["excerpt", "text"], "e\u{0301}"),
            (["excerpt", "versionTitle"], "different title"),
            (["excerpt", "license"], "different license"),
            (["excerpt", "hebrewRef"], "תווית אחרת"),
            (["excerpt", "sectionRef"], "Genesis 2"),
            (["excerpt", "direction"], "ltr"),
            (["excerpt", "rawProviderPayload"], "{\"opaque\":\"changed\"}"),
            (["excerpt", "retrievedAt"], date.timeIntervalSinceReferenceDate + 1),
            (["collectedAt"], date.timeIntervalSinceReferenceDate + 1),
            (["group"], "another group"),
            (["association", "customMetadata", "future-metadata"], "different"),
            (["association", "future-item"], ["kept": false, "value": 43])
        ]
        for (path, value) in mutations {
            let modified = try changed(original, path: path, value: value)
            XCTAssertNotEqual(try bytes(modified), try bytes(original))
            XCTAssertThrowsError(try study.validate(input([modified, link], group: "",
                                                         generation: generation)), path.joined(separator: "."))
        }
        let modifiedLink = try changed(link, path: ["association", "customMetadata", "future-metadata"],
                                       value: "link metadata changed")
        let differentEdition = try source(id: original.id, edition: "edition-B", text: "\u{00e9}")
        let recaptured = try source(text: "\u{00e9}")
        for current in [[link, original], [original], [original, link, try source(2)],
                        [original, modifiedLink], [differentEdition, link], [recaptured, link]] {
            XCTAssertThrowsError(try study.validate(input(current, group: "", generation: generation)))
        }
        // Existing group semantics still exclude unrelated groups from a scoped session.
        let scoped = try Study(input: input([original, link], generation: generation))
        XCTAssertNoThrow(try scoped.validate(input([original, link, source(9, group: "other")],
                                                  generation: generation)))
    }

    func testPreviousNextRefreshAndRequestTokensRetireAuthorityBeforeAwaitedWork() throws {
        let sources = try [source(0), source(1, saved: false), source(2), source(3)]
        let accepted = try input(sources)
        var state = State()
        let firstRead = state.begin(try Study(input: accepted))
        XCTAssertNil(state.presentation)
        XCTAssertTrue(try state.complete(firstRead, current: accepted))
        XCTAssertFalse(try state.complete(firstRead, current: accepted))
        let first = try XCTUnwrap(state.presentation)
        XCTAssertFalse(first.canMovePrevious)
        XCTAssertTrue(first.canMoveNext)
        XCTAssertNil(state.move(.previous, from: first.id))
        XCTAssertEqual(state.presentation?.id, first.id)
        let forward = try XCTUnwrap(state.move(.next, from: first.id))
        XCTAssertNil(state.presentation, "Retirement is synchronous before an external read begins")
        XCTAssertFalse(state.isCurrent(presentationID: first.id, sourceID: first.source.id))
        XCTAssertNil(state.move(.next, from: first.id))
        XCTAssertTrue(try state.complete(forward, current: accepted))
        let middle = try XCTUnwrap(state.presentation)
        XCTAssertEqual(middle.source.id, sources[2].id)
        let refresh = try XCTUnwrap(state.refresh(from: middle.id))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.fail(URLError(.timedOut), for: forward))
        XCTAssertTrue(try state.complete(refresh, current: accepted))
        let refreshed = try XCTUnwrap(state.presentation)
        XCTAssertNotEqual(refreshed.id, middle.id)
        let finalRead = try XCTUnwrap(state.move(.next, from: refreshed.id))
        XCTAssertTrue(try state.complete(finalRead, current: accepted))
        let last = try XCTUnwrap(state.presentation)
        XCTAssertFalse(last.canMoveNext)
        XCTAssertNil(state.move(.next, from: last.id))
        let back = try XCTUnwrap(state.move(.previous, from: last.id))
        XCTAssertTrue(try state.complete(back, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[2].id)
    }

    func testReaderHandoffConsumesOnceAndRequiresBothFullGroupAndSelectedInput() throws {
        let first = try source()
        let link = try source(1, saved: false)
        let second = try source(2)
        let accepted = try input([first, link, second])
        let study = try Study(input: accepted)
        var state = State()
        let read = state.begin(study)
        XCTAssertTrue(try state.complete(read, current: accepted))
        let presentation = try XCTUnwrap(state.presentation)
        XCTAssertTrue(try state.consumeReader(from: presentation.id, current: accepted,
                                              selected: presentation.input))
        XCTAssertFalse(try state.consumeReader(from: presentation.id, current: accepted,
                                               selected: presentation.input))
        XCTAssertNil(state.study)
        XCTAssertNil(state.presentation)
        let otherSelection = try study.reviewInput(at: 1)
        let repeated = state.begin(study)
        XCTAssertTrue(try state.complete(repeated, current: accepted))
        let current = try XCTUnwrap(state.presentation)
        XCTAssertFalse(try state.consumeReader(from: current.id, current: accepted, selected: otherSelection))
        XCTAssertEqual(state.presentation?.id, current.id, "A foreign source cannot consume the current card")
        let changedText = try source(id: first.id, text: "changed")
        let changedSelected = try PinkhaCollectedSourceReview.Input(source: changedText,
            spaceID: accepted.spaceID, objectID: accepted.objectID, sourceSnapshotID: accepted.sourceSnapshotID)
        XCTAssertThrowsError(try state.consumeReader(from: current.id, current: accepted, selected: changedSelected))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(try state.consumeReader(from: current.id, current: accepted, selected: current.input))
        let lastRead = state.begin(study)
        XCTAssertTrue(try state.complete(lastRead, current: accepted))
        let last = try XCTUnwrap(state.presentation)
        let changedGroup = try input([first, second], generation: accepted.sourceSnapshotID)
        XCTAssertThrowsError(try state.consumeReader(from: last.id, current: changedGroup, selected: last.input))
        XCTAssertNil(state.presentation, "Removing a link-only member also consumes and retires the stale intent")
    }

    func testFailureRetryCancellationAndAccessRetirementDoNotResurrectOldCards() throws {
        let accepted = try input([source()])
        let study = try Study(input: accepted)
        var state = State()
        let failed = state.begin(study)
        XCTAssertTrue(state.fail(URLError(.timedOut), for: failed))
        XCTAssertTrue(state.canRetry)
        XCTAssertEqual((state.error as? URLError)?.code, .timedOut)
        let retry = try XCTUnwrap(state.retry())
        XCTAssertNotEqual(retry, failed)
        XCTAssertFalse(state.fail(URLError(.badServerResponse), for: failed))
        XCTAssertFalse(try state.complete(failed, current: accepted))
        XCTAssertTrue(try state.complete(retry, current: accepted))
        let card = try XCTUnwrap(state.presentation)
        let cancelled = try XCTUnwrap(state.refresh(from: card.id))
        XCTAssertTrue(state.fail(CancellationError(), for: cancelled))
        XCTAssertNil(state.study)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.canRetry)
        for error in [TorahRelatedDocumentsAccessError.denied, .invalidated] {
            let request = state.begin(study)
            XCTAssertTrue(state.fail(error, for: request))
            XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, error)
            XCTAssertNil(state.presentation)
            XCTAssertFalse(try state.complete(request, current: accepted))
            XCTAssertNil(state.retry())
        }
    }

    @MainActor
    func testHeldOriginalInputReadCannotPublishAfterReplacementOrTaskCancellation() async throws {
        let accepted = try input([source(), source(1)])
        let study = try Study(input: accepted)
        for cancel in [false, true] {
            let holder = Holder()
            let request = holder.state.begin(study)
            let gate = HeldInput()
            let task = Task { @MainActor in
                let returned = await gate.read()
                if Task.isCancelled {
                    _ = holder.state.fail(CancellationError(), for: request)
                    return false
                }
                return try holder.state.complete(request, current: returned)
            }
            await gate.waitUntilEntered()
            let replacement = cancel ? nil : holder.state.begin(study)
            if cancel { task.cancel() }
            await gate.release(accepted)
            let published = try await task.value
            XCTAssertFalse(published)
            if let replacement {
                XCTAssertTrue(holder.state.isCurrent(replacement))
                XCTAssertTrue(try holder.state.complete(replacement, current: accepted))
                XCTAssertNotNil(holder.state.presentation)
            } else {
                XCTAssertNil(holder.state.study)
                XCTAssertNil(holder.state.presentation)
            }
        }
    }

    @MainActor
    func testHeldReaderReadCannotOpenAfterNextOrCloseEvenWithIdenticalReturnedInput() async throws {
        let accepted = try input([source(), source(1)])
        let study = try Study(input: accepted)
        for close in [false, true] {
            let holder = Holder()
            let request = holder.state.begin(study)
            XCTAssertTrue(try holder.state.complete(request, current: accepted))
            let presentation = try XCTUnwrap(holder.state.presentation)
            let gate = HeldInput()
            let task = Task { @MainActor in
                let returned = await gate.read()
                return try holder.state.consumeReader(from: presentation.id, current: returned,
                                                       selected: presentation.input)
            }
            await gate.waitUntilEntered()
            let next: State.Request?
            if close {
                holder.state.discard()
                next = nil
            } else {
                next = holder.state.move(.next, from: presentation.id)
            }
            await gate.release(accepted)
            let opened = try await task.value
            XCTAssertFalse(opened)
            if let next {
                XCTAssertTrue(try holder.state.complete(next, current: accepted))
                XCTAssertEqual(holder.state.presentation?.source.id, accepted.sources[1].id)
            } else {
                XCTAssertNil(holder.state.presentation)
                XCTAssertNil(holder.state.study)
            }
        }
    }

    func testLargeOriginalGroupPreservesEveryOccurrenceWithoutChangingSavedText() throws {
        let captures = try (0..<4096).map {
            try source($0, saved: !$0.isMultiple(of: 4), edition: "edition-\($0 % 7)",
                       text: "שורה \($0): בְּרֵאשִׁית e\u{0301} \u{00e9} 👨‍👩‍👧‍👦\nסוף")
        }
        let accepted = try input(captures)
        let study = try Study(input: accepted)
        let expected = captures.filter { $0.excerpt != nil }
        XCTAssertEqual(study.totalCount, 4096)
        XCTAssertEqual(study.savedCount, 3072)
        XCTAssertEqual(study.linkOnlyCount, 1024)
        XCTAssertEqual(study.savedSourceIDs, expected.map(\.id))
        XCTAssertEqual(Set(study.savedSourceIDs).count, expected.count)
        for (index, source) in expected.enumerated() {
            let actual = try study.source(at: index)
            XCTAssertEqual(actual.id, source.id)
            XCTAssertEqual(Data(try XCTUnwrap(actual.excerpt).text.utf8),
                           Data(try XCTUnwrap(source.excerpt).text.utf8))
            XCTAssertEqual(actual.sourceContext, source.sourceContext)
        }
        let reopened = try JSONDecoder().decode([PinkhaCollectedSource].self, from: bytes(captures))
        XCTAssertNoThrow(try study.validate(input(reopened, generation: accepted.sourceSnapshotID)))
        var changedOrder = captures
        changedOrder.swapAt(4094, 4095)
        XCTAssertThrowsError(try study.validate(input(changedOrder, generation: accepted.sourceSnapshotID)))
        var state = State()
        let request = state.begin(study)
        XCTAssertTrue(try state.complete(request, current: accepted))
        let first = try XCTUnwrap(state.presentation)
        XCTAssertEqual(first.source.id, captures[1].id)
        XCTAssertTrue(try state.consumeReader(from: first.id, current: accepted, selected: first.input))
    }

    @MainActor
    private final class Holder {
        var state = State()
    }

    private actor HeldInput {
        private var entered = false
        private var entryWaiter: CheckedContinuation<Void, Never>?
        private var result: CheckedContinuation<Study.Input, Never>?

        func read() async -> Study.Input {
            await withCheckedContinuation { continuation in
                precondition(result == nil && !entered)
                result = continuation
                entered = true
                entryWaiter?.resume()
                entryWaiter = nil
            }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { continuation in
                precondition(entryWaiter == nil)
                entryWaiter = continuation
            }
        }

        func release(_ input: Study.Input) {
            let pending = result
            result = nil
            pending?.resume(returning: input)
        }
    }
}
