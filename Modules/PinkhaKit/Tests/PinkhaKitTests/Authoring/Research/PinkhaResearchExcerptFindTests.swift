import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Original capture values and genuine held Tasks. These tests do not qualify
/// an App mount, provider read, document database or native reader presentation.
final class PinkhaResearchExcerptFindTests: XCTestCase {
    private typealias Find = PinkhaResearchExcerptFind
    private typealias State = PinkhaResearchExcerptFindState
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "needle",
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
                       generation: UUID = UUID()) throws -> Find.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: generation)
    }

    private func context(_ input: Find.Input, query: String = "needle",
                         locale: String = "en_US") throws -> Find.Context {
        try .init(input: input, query: query, localeIdentifier: locale)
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
            XCTAssertNotNil(object[key], "Mutate an actual original encoded field")
            object[key] = value
        } else {
            var child = try XCTUnwrap(object[key] as? [String: Any])
            try set(value, at: Array(path.dropFirst()), in: &child)
            object[key] = child
        }
    }

    func testEveryOccurrencePreservesOriginalCaptureOrderDuplicatesEditionsAndReview() throws {
        let first = try source(0, text: "needle a needle")
        let link = try source(1, saved: false)
        let second = try source(2, edition: "edition-B")
        let repeated = try source(3, text: "needle needle")
        let unrelated = try source(4, group: "other")
        let captures = [first, link, second, repeated, unrelated]
        let reopened = try JSONDecoder().decode([PinkhaCollectedSource].self, from: bytes(captures))
        let accepted = try context(input(reopened))
        let find = try Find(context: accepted)
        XCTAssertEqual(find.matches.map(\.id.sourceID), [first.id, first.id, second.id, repeated.id, repeated.id])
        XCTAssertEqual(find.matches.map(\.id.occurrence), [0, 1, 0, 0, 1])
        XCTAssertEqual(find.matches.map(\.sourceIndex), [0, 0, 2, 3, 3])
        XCTAssertEqual(find.matches.map(\.range), [
            NSRange(location: 0, length: 6), NSRange(location: 9, length: 6),
            NSRange(location: 0, length: 6), NSRange(location: 0, length: 6),
            NSRange(location: 7, length: 6)
        ])
        XCTAssertEqual(Set(find.matches.map(\.id)).count, 5)
        XCTAssertEqual(find.savedSourceCount, 3)
        XCTAssertEqual(find.totalSourceCount, 4)
        XCTAssertEqual(find.linkOnlyCount, 1)
        XCTAssertFalse(find.isTruncated)
        for (index, expected) in [first, first, second, repeated, repeated].enumerated() {
            let actual = try find.source(at: index)
            XCTAssertEqual(try bytes(actual), try bytes(expected))
            let selected = try find.reviewInput(at: index)
            let review = try PinkhaCollectedSourceReview(input: selected, sources: accepted.input.sources,
                                                        spaceID: "space", objectID: "document")
            XCTAssertEqual(try bytes(review.document), try bytes(XCTUnwrap(expected.capturedDocument)))
            XCTAssertEqual(try actual.selection.sourceContext, expected.sourceContext)
        }
        XCTAssertEqual(try find.source(at: 2).sourceContext?.editionID, "edition-B")
        XCTAssertThrowsError(try find.match(at: -1))
        XCTAssertThrowsError(try find.source(at: 5))
    }

    func testUnicodeUTF16LiteralPhraseCaseAndDiacriticsUseUnmodifiedText() throws {
        let text = "📖 \u{00e9} e\u{0301} \u{00c9}"
        let original = try source(text: text)
        let find = try Find(context: context(input([original]), query: "\u{00e9}"))
        XCTAssertEqual(find.matches.map(\.range), [
            NSRange(location: 3, length: 1), NSRange(location: 5, length: 2), NSRange(location: 8, length: 1)
        ])
        XCTAssertEqual(find.matches.map { Data($0.snippet.matched.utf8) },
                       [Data("\u{00e9}".utf8), Data("e\u{0301}".utf8), Data("\u{00c9}".utf8)])
        for match in find.matches {
            let range = try XCTUnwrap(Range(match.range, in: text))
            XCTAssertEqual(Data(text[range].utf8), Data(match.snippet.matched.utf8))
            XCTAssertEqual(Data((match.snippet.before + match.snippet.matched + match.snippet.after).utf8),
                           Data(text.utf8))
            XCTAssertFalse(match.snippet.omittedBefore)
            XCTAssertFalse(match.snippet.omittedAfter)
        }
        let hebrew = try Find(context: context(input([source(text: "שלום שָׁלוֹם")]),
                                               query: "שלום", locale: "he_IL"))
        XCTAssertEqual(hebrew.matches.map(\.range), [NSRange(location: 0, length: 4), NSRange(location: 5, length: 7)])
        let literal = try Find(context: context(input([source(text: "one.* two .*")]), query: ".*"))
        XCTAssertEqual(literal.matches.map(\.range), [NSRange(location: 3, length: 2), NSRange(location: 10, length: 2)])
        let nonoverlapping = try Find(context: context(input([source(text: "aaaaa")]), query: " aa \n"))
        XCTAssertEqual(nonoverlapping.matches.map(\.range), [NSRange(location: 0, length: 2), NSRange(location: 2, length: 2)])
        let cases = try Find(context: context(input([source(text: "NEEDLE Needle needle")])))
        XCTAssertEqual(cases.matches.map(\.range), [
            NSRange(location: 0, length: 6), NSRange(location: 7, length: 6), NSRange(location: 14, length: 6)
        ])
        XCTAssertEqual(Data(try XCTUnwrap(try find.source(at: 0).excerpt).text.utf8), Data(text.utf8))
    }

    func testLinkOnlyEmptySavedAndLegacyEditionDoNotInventSearchTextOrReaderAuthority() throws {
        let link = try source(0, saved: false)
        let empty = try source(1, text: "")
        let legacy = try source(2, edition: nil)
        let metadata = try changed(source(3, text: "nothing here"),
                                   path: ["association", "customMetadata", "future-metadata"], value: "needle")
        let find = try Find(context: context(input([link, empty, legacy, metadata])))
        XCTAssertEqual(find.matches.map(\.id.sourceID), [legacy.id])
        XCTAssertEqual(find.savedSourceCount, 3)
        XCTAssertEqual(find.totalSourceCount, 4)
        XCTAssertNil(link.capturedDocument)
        let reviewInput = try find.reviewInput(at: 0)
        let review = try PinkhaCollectedSourceReview(input: reviewInput, sources: find.context.input.sources,
                                                    spaceID: "space", objectID: "document")
        XCTAssertNil(review.document.resolvedSource)
        XCTAssertThrowsError(try review.source.selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
        XCTAssertEqual(try bytes(review.document), try bytes(XCTUnwrap(legacy.capturedDocument)))
        XCTAssertThrowsError(try Find(context: context(input([link])))) {
            XCTAssertEqual($0 as? Find.Failure, .noSavedExcerpts)
        }
        XCTAssertThrowsError(try context(input([legacy]), query: " \n\t")) {
            XCTAssertEqual($0 as? Find.Failure, .emptyQuery)
        }
        XCTAssertThrowsError(try input([legacy, legacy]))
        let none = try Find(context: context(input([empty, metadata]), query: "absent"))
        XCTAssertTrue(none.matches.isEmpty)
        XCTAssertFalse(none.isTruncated)
        var state = State()
        let request = state.begin(none.context)
        XCTAssertTrue(try state.complete(none, for: request, current: none.context))
        XCTAssertNotNil(state.result)
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.isLoading)
    }

    func testFullGroupWitnessQueryLocaleScopeAndGenerationInvalidateRetainedResults() throws {
        let original = try source()
        let link = try source(1, saved: false)
        let generation = UUID()
        let accepted = try context(input([original, link], group: "", generation: generation))
        let find = try Find(context: accepted)
        let mutations: [([String], Any)] = [
            (["excerpt", "text"], "NEEDLE"),
            (["excerpt", "versionTitle"], "changed edition title"),
            (["excerpt", "license"], "changed license"),
            (["excerpt", "hebrewRef"], "תווית אחרת"),
            (["excerpt", "sectionRef"], "Genesis 2"),
            (["excerpt", "direction"], "ltr"),
            (["excerpt", "rawProviderPayload"], "{\"opaque\":\"changed\"}"),
            (["excerpt", "retrievedAt"], date.timeIntervalSinceReferenceDate + 1),
            (["collectedAt"], date.timeIntervalSinceReferenceDate + 1),
            (["group"], "another group"),
            (["association", "customMetadata", "future-metadata"], "changed"),
            (["association", "future-item"], ["kept": false, "value": 43])
        ]
        for (path, value) in mutations {
            let modified = try changed(original, path: path, value: value)
            XCTAssertNotEqual(try bytes(modified), try bytes(original))
            let current = try context(input([modified, link], group: "", generation: generation))
            XCTAssertThrowsError(try find.validate(current), path.joined(separator: "."))
        }
        let changedLink = try changed(link, path: ["association", "customMetadata", "future-metadata"], value: "changed link")
        let differentEdition = try source(id: original.id, edition: "edition-B")
        for captures in [[link, original], [original], [original, link, try source(2)],
                         [original, changedLink], [differentEdition, link], [try source(), link]] {
            XCTAssertThrowsError(try find.validate(context(input(captures, group: "", generation: generation))))
        }
        for current in [
            try context(accepted.input, query: "NEEDLE"),
            try context(accepted.input, query: " needle "),
            try context(accepted.input, locale: "en_GB"),
            try context(input([original, link], group: "", generation: UUID()))
        ] {
            var state = State()
            let request = state.begin(accepted)
            XCTAssertThrowsError(try state.complete(find, for: request, current: current))
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.result)
            XCTAssertFalse(try state.complete(find, for: request, current: accepted))
        }
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let capture = try source(text: composed, group: composed)
        let exact = try context(input([capture], group: composed, space: composed, object: composed,
                                      generation: generation), query: composed)
        let exactFind = try Find(context: exact)
        let alternatives = [
            try context(input([capture], group: decomposed, space: composed, object: composed, generation: generation), query: composed),
            try context(input([capture], group: composed, space: decomposed, object: composed, generation: generation), query: composed),
            try context(input([capture], group: composed, space: composed, object: decomposed, generation: generation), query: composed),
            try context(exact.input, query: decomposed),
            try context(exact.input, query: composed, locale: "en_us")
        ]
        for current in alternatives { XCTAssertThrowsError(try exactFind.validate(current)) }
        let scoped = try Find(context: context(input([original, link], generation: generation)))
        XCTAssertNoThrow(try scoped.validate(context(input([original, link, source(9, group: "other")],
                                                          generation: generation))))
    }

    func testPreviousNextRefreshRetireEvenAnotherOccurrenceInTheSameCaptureBeforeRead() throws {
        let captures = try [source(text: "needle needle"), source(1, saved: false), source(2)]
        let context = try self.context(input(captures))
        let find = try Find(context: context)
        var state = State()
        let search = state.begin(context)
        XCTAssertTrue(try state.complete(find, for: search, current: context))
        XCTAssertFalse(try state.complete(find, for: search, current: context))
        let first = try XCTUnwrap(state.presentation)
        XCTAssertFalse(first.canMovePrevious)
        XCTAssertTrue(first.canMoveNext)
        XCTAssertNil(try state.move(.previous, from: first.id, current: context))
        let next = try XCTUnwrap(try state.move(.next, from: first.id, current: context))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.isCurrent(presentationID: first.id, sourceID: first.source.id))
        XCTAssertNil(try state.move(.next, from: first.id, current: context))
        XCTAssertFalse(try state.consumeReader(from: first.id, current: context, selected: first.input))
        XCTAssertTrue(try state.complete(next, current: context))
        let second = try XCTUnwrap(state.presentation)
        XCTAssertEqual(second.source.id, first.source.id)
        XCTAssertNotEqual(second.match.id, first.match.id)
        XCTAssertNotEqual(second.id, first.id)
        XCTAssertEqual(second.input, first.input, "The full original capture is not rewritten to an occurrence")
        let refresh = try XCTUnwrap(try state.refresh(from: second.id, current: context))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.fail(URLError(.timedOut), for: next))
        XCTAssertTrue(try state.complete(refresh, current: context))
        let refreshed = try XCTUnwrap(state.presentation)
        XCTAssertEqual(refreshed.match.id, second.match.id)
        XCTAssertNotEqual(refreshed.id, second.id)
        let end = try XCTUnwrap(try state.move(.next, from: refreshed.id, current: context))
        XCTAssertTrue(try state.complete(end, current: context))
        let last = try XCTUnwrap(state.presentation)
        XCTAssertEqual(last.source.id, captures[2].id)
        XCTAssertFalse(last.canMoveNext)
        XCTAssertNil(try state.move(.next, from: last.id, current: context))
        let back = try XCTUnwrap(try state.move(.previous, from: last.id, current: context))
        XCTAssertTrue(try state.complete(back, current: context))
        XCTAssertEqual(state.presentation?.match.id, second.match.id)
    }

    func testReaderHandoffConsumesOnceAndRejectsChangedGroupQueryOrSelectedCapture() throws {
        let first = try source()
        let link = try source(1, saved: false)
        let second = try source(2)
        let context = try self.context(input([first, link, second]))
        let find = try Find(context: context)
        var state = State()
        let search = state.begin(context)
        XCTAssertTrue(try state.complete(find, for: search, current: context))
        let presentation = try XCTUnwrap(state.presentation)
        XCTAssertTrue(try state.consumeReader(from: presentation.id, current: context, selected: presentation.input))
        XCTAssertFalse(try state.consumeReader(from: presentation.id, current: context, selected: presentation.input))
        XCTAssertNil(state.result)
        let repeated = state.begin(context)
        XCTAssertTrue(try state.complete(find, for: repeated, current: context))
        let current = try XCTUnwrap(state.presentation)
        XCTAssertFalse(try state.consumeReader(from: current.id, current: context, selected: find.reviewInput(at: 1)))
        XCTAssertEqual(state.presentation?.id, current.id)
        let changedSource = try source(id: first.id, text: "different")
        let changedSelected = try PinkhaCollectedSourceReview.Input(source: changedSource,
            spaceID: "space", objectID: "document", sourceSnapshotID: context.input.sourceSnapshotID)
        XCTAssertThrowsError(try state.consumeReader(from: current.id, current: context, selected: changedSelected))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(try state.consumeReader(from: current.id, current: context, selected: current.input))
        let variants = [
            try self.context(input([first, second], generation: context.input.sourceSnapshotID)),
            try self.context(context.input, query: "NEEDLE")
        ]
        for changed in variants {
            let search = state.begin(context)
            XCTAssertTrue(try state.complete(find, for: search, current: context))
            let selected = try XCTUnwrap(state.presentation)
            XCTAssertThrowsError(try state.consumeReader(from: selected.id, current: changed, selected: selected.input))
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.result)
            XCTAssertFalse(try state.consumeReader(from: selected.id, current: context, selected: selected.input))
        }
    }

    func testFailuresCancellationAndLateCompletionsCannotReplaceNewSearch() throws {
        let context = try self.context(input([source()]))
        let find = try Find(context: context)
        var state = State()
        let first = state.begin(context)
        XCTAssertTrue(state.fail(URLError(.timedOut), for: first))
        XCTAssertEqual((state.error as? URLError)?.code, .timedOut)
        let replacement = state.begin(context)
        XCTAssertFalse(state.fail(URLError(.badServerResponse), for: first))
        XCTAssertFalse(try state.complete(find, for: first, current: context))
        XCTAssertTrue(state.isCurrent(replacement))
        XCTAssertTrue(try state.complete(find, for: replacement, current: context))
        let presentation = try XCTUnwrap(state.presentation)
        let read = try XCTUnwrap(try state.refresh(from: presentation.id, current: context))
        XCTAssertTrue(state.fail(CancellationError(), for: read))
        XCTAssertNil(state.result)
        XCTAssertNil(state.error)
        XCTAssertFalse(try state.complete(read, current: context))
        for error in [TorahRelatedDocumentsAccessError.denied, .invalidated] {
            let search = state.begin(context)
            XCTAssertTrue(state.fail(error, for: search))
            XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, error)
            XCTAssertNil(state.result)
            XCTAssertFalse(try state.complete(find, for: search, current: context))
        }
        let pending = state.begin(context)
        state.discard()
        XCTAssertFalse(try state.complete(find, for: pending, current: context))
    }

    @MainActor
    func testHeldSearchCannotPublishAfterReplacementOrActualTaskCancellation() async throws {
        let context = try self.context(input([source(text: "needle needle")]))
        for cancel in [false, true] {
            let holder = Holder()
            let request = holder.state.begin(context)
            let gate = HeldContext()
            let task = Task { @MainActor in
                let returned = await gate.read()
                do {
                    let result = try Find(context: returned)
                    return try holder.state.complete(result, for: request, current: returned)
                } catch {
                    _ = holder.state.fail(error, for: request)
                    return false
                }
            }
            await gate.waitUntilEntered()
            let replacement = cancel ? nil : holder.state.begin(context)
            if cancel { task.cancel() }
            await gate.release(context)
            let published = await task.value
            XCTAssertFalse(published)
            if let replacement {
                XCTAssertTrue(holder.state.isCurrent(replacement))
                XCTAssertTrue(try holder.state.complete(Find(context: context), for: replacement, current: context))
            } else {
                XCTAssertNil(holder.state.result)
                XCTAssertNil(holder.state.presentation)
            }
        }
    }

    @MainActor
    func testHeldReaderCannotOpenAfterNextQueryReplacementCloseOrCancellation() async throws {
        let context = try self.context(input([source(text: "needle needle"), source(1)]))
        let changedQuery = try self.context(context.input, query: "other")
        let find = try Find(context: context)
        for action in 0..<4 {
            let holder = Holder()
            let search = holder.state.begin(context)
            XCTAssertTrue(try holder.state.complete(find, for: search, current: context))
            let presentation = try XCTUnwrap(holder.state.presentation)
            let gate = HeldContext()
            let task = Task { @MainActor in
                let returned = await gate.read()
                guard !Task.isCancelled else { return false }
                return try holder.state.consumeReader(from: presentation.id, current: returned,
                                                       selected: presentation.input)
            }
            await gate.waitUntilEntered()
            var next: State.ReadRequest?
            var replacement: State.SearchRequest?
            switch action {
            case 0:
                next = try? holder.state.move(.next, from: presentation.id, current: context)
                XCTAssertNotNil(next)
            case 1:
                replacement = holder.state.begin(changedQuery)
            default:
                holder.state.discard()
                if action == 3 { task.cancel() }
            }
            // No throwing assertion or operation precedes gate release and join.
            await gate.release(context)
            let opened = try await task.value
            XCTAssertFalse(opened)
            if let next {
                XCTAssertTrue(try holder.state.complete(next, current: context))
                XCTAssertEqual(holder.state.presentation?.match.id.occurrence, 1)
            } else if let replacement {
                XCTAssertTrue(holder.state.isCurrent(replacement))
                XCTAssertEqual(holder.state.context, changedQuery)
            } else {
                XCTAssertNil(holder.state.result)
                XCTAssertNil(holder.state.presentation)
            }
        }
    }

    func testBoundedResultsReportOnlyObservedExtraHitAndKeepLongPreviewBounded() throws {
        let count = Find.maximumMatches
        XCTAssertEqual(count, 4096)
        let full = try source(text: String(repeating: "needle ", count: count))
        let exact = try Find(context: context(input([full, source(1, text: "nothing here")])))
        XCTAssertEqual(exact.matches.count, count)
        XCTAssertFalse(exact.isTruncated, "Hitting the limit is not proof of an extra occurrence")
        XCTAssertEqual(exact.matches.last?.range, NSRange(location: (count - 1) * 7, length: 6))
        XCTAssertEqual(Set(exact.matches.map(\.id)).count, count)
        let extraSame = try source(text: String(repeating: "needle ", count: count + 1))
        let truncated = try Find(context: context(input([extraSame])))
        XCTAssertEqual(truncated.matches.count, count)
        XCTAssertTrue(truncated.isTruncated)
        let extraCapture = try source(2)
        let across = try Find(context: context(input([full, extraCapture])))
        XCTAssertEqual(across.matches.count, count)
        XCTAssertTrue(across.isTruncated)
        XCTAssertTrue(across.matches.allSatisfy { $0.id.sourceID == full.id })
        XCTAssertEqual(across.savedSourceCount, 2)
        let longNeedle = String(repeating: "q", count: 300)
        let text = String(repeating: "p", count: 200) + longNeedle + String(repeating: "s", count: 200)
        let long = try Find(context: context(input([source(3, text: text)]), query: longNeedle))
        let hit = try XCTUnwrap(long.matches.first)
        XCTAssertEqual(hit.range, NSRange(location: 200, length: 300))
        XCTAssertEqual(hit.snippet.before, String(repeating: "p", count: 60))
        XCTAssertEqual(hit.snippet.matched, String(repeating: "q", count: 80))
        XCTAssertEqual(hit.snippet.after, "")
        XCTAssertTrue(hit.snippet.omittedBefore)
        XCTAssertTrue(hit.snippet.omittedAfter)
        XCTAssertEqual(Data(try XCTUnwrap(try long.source(at: 0).excerpt).text.utf8), Data(text.utf8))
    }

    @MainActor
    private final class Holder {
        var state = State()
    }

    private actor HeldContext {
        private var entered = false
        private var entryWaiter: CheckedContinuation<Void, Never>?
        private var result: CheckedContinuation<Find.Context, Never>?

        func read() async -> Find.Context {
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

        func release(_ context: Find.Context) {
            let pending = result
            result = nil
            pending?.resume(returning: context)
        }
    }
}
