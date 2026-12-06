import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// The unchanged edition receipts exercise original text/metadata. Synthetic
/// documents below are ordering/lifetime controls, not provider or App acceptance.
final class PinkhaSourceComparisonFindTests: XCTestCase {
    private typealias Find = PinkhaSourceComparisonFind

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private func fixture(_ name: String, sha256: String) throws -> Fixture {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let bytes = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: bytes)
    }

    private func editions() throws -> (Fixture, Fixture) {
        (try fixture("PinkhaSefariaGenesis126Miqra20261204",
                     sha256: "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114"),
         try fixture("PinkhaSefariaGenesis126Taamei20261204",
                     sha256: "f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f"))
    }

    private func capture(_ fixture: Fixture, id: UUID = UUID(), text: String? = nil) throws -> PinkhaCollectedSource {
        var transfer = fixture.transfer
        if let text {
            var object = try XCTUnwrap(JSONSerialization.jsonObject(
                with: JSONEncoder().encode(transfer)) as? [String: Any])
            object["text"] = text
            transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
                from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
        }
        let source = fixture.requestedSource
        let item = TorahAssociationItem(id: source.canonicalRef, kind: .ref, role: .context,
            providerID: source.providerID, externalID: source.canonicalRef, canonicalKey: source.canonicalRef,
            labelHe: fixture.document.hebrewRef ?? source.canonicalRef, labelEn: source.canonicalRef)
        return try .init(id: id, association: item, excerpt: transfer, permitsExcerptRetention: true,
                         sourceContext: source)
    }

    private func context(_ left: PinkhaCollectedSource?, _ right: PinkhaCollectedSource?,
                         generation: UUID = UUID(), leftRetry: Int = 0, rightRetry: Int = 0,
                         locale: String = "he") -> Find.Context {
        .init(left: left.map(PinkhaSourceComparisonInput.init),
              right: right.map(PinkhaSourceComparisonInput.init),
              leftRetry: leftRetry, rightRetry: rightRetry,
              generation: generation, localeIdentifier: locale)
    }

    private func copy(_ value: TorahTextDocument, segments: [TorahTextSegment]? = nil,
                      version: TorahTextVersionMetadata? = nil,
                      rawPayload: String? = nil) -> TorahTextDocument {
        .init(providerID: value.providerID, requestedRef: value.requestedRef,
              canonicalRef: value.canonicalRef, hebrewRef: value.hebrewRef,
              sectionRef: value.sectionRef, hebrewSectionRef: value.hebrewSectionRef,
              segments: segments ?? value.segments, previousSectionRef: value.previousSectionRef,
              nextSectionRef: value.nextSectionRef, version: version ?? value.version,
              rawProviderPayload: rawPayload ?? value.rawProviderPayload,
              resolvedSource: value.resolvedSource)
    }

    private func bytes(_ document: TorahTextDocument) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(document)
    }

    func testOriginalHebrewEditionTextFindsBothPanesWithoutChangingSourceBytes() throws {
        let (a, b) = try editions()
        let beforeA = try bytes(a.document), beforeB = try bytes(b.document)
        let current = try context(capture(a), capture(b))
        let result = try Find(query: "  נעשה\n", context: current, left: a.document, right: b.document)

        XCTAssertEqual(result.query, "נעשה")
        XCTAssertEqual(result.matches.map(\.side), [.first, .second])
        XCTAssertEqual(result.availability(for: .first), .searched(1))
        XCTAssertEqual(result.availability(for: .second), .searched(1))
        XCTAssertEqual(result.document(for: .first)?.version.versionTitle, "Miqra according to the Masorah")
        XCTAssertEqual(result.document(for: .second)?.version.versionTitle, "Tanach with Ta'amei Hamikra")
        XCTAssertEqual(result.document(for: .first)?.version.license, "CC-BY-SA")
        XCTAssertEqual(result.document(for: .second)?.version.license, "Public Domain")
        for match in result.matches {
            let document = match.side == .first ? a.document : b.document
            XCTAssertEqual(Data(match.segment.text.utf8), Data(document.segments[0].text.utf8))
            XCTAssertEqual(Data(match.segment.id.utf8), Data(document.segments[0].id.utf8))
            let hit = (match.segment.text as NSString).substring(with: match.range)
            // Fixed coordinates/bytes from both unchanged, SHA-bound original receipts.
            // Foundation folding does not strip Hebrew marks on the native toolchain.
            XCTAssertEqual(match.range, NSRange(location: 21, length: 10))
            XCTAssertEqual(Data(hit.utf8), Data("נַֽעֲשֶׂ֥ה".utf8))
            XCTAssertTrue(match.snippet.hasPrefix(hit))
            let opened = try result.validatedMatch(match.id, context: current, query: "נעשה",
                                                  left: a.document, right: b.document)
            XCTAssertEqual(Data(opened.segment.text.utf8), Data(match.segment.text.utf8))
        }
        XCTAssertEqual(try bytes(a.document), beforeA)
        XCTAssertEqual(try bytes(b.document), beforeB)
    }

    func testCoverageDistinguishesUnloadedEmptyAndSearchedPanes() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let partial = try Find(query: "אדם", context: current, left: a.document, right: nil)
        XCTAssertEqual(partial.matches.map(\.side), [.first])
        XCTAssertEqual(partial.availability(for: .first), .searched(1))
        XCTAssertEqual(partial.availability(for: .second), .notLoaded)
        XCTAssertNil(partial.document(for: .second))

        let empty = copy(b.document, segments: [])
        let noHits = try Find(query: "ביטוי שאינו כאן", context: current, left: a.document, right: empty)
        XCTAssertTrue(noHits.matches.isEmpty)
        XCTAssertEqual(noHits.availability(for: .first), .searched(1))
        XCTAssertEqual(noHits.availability(for: .second), .noSegments)
        XCTAssertNil(noHits.moving(.next, after: nil))
        XCTAssertNil(noHits.moving(.previous, after: nil))
        let missingInput = try context(capture(a), nil)
        XCTAssertThrowsError(try Find(query: "אדם", context: missingInput,
                                      left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Find.Failure, .changedInput)
        }
    }

    func testAmbiguousNativeScrollIDsCannotMergeDistinctCanonicalTargets() throws {
        let (a, _) = try editions()
        let current = try context(capture(a), nil)
        let composed = "source-\u{00E9}", decomposed = "source-e\u{301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Data(composed.utf8), Data(decomposed.utf8))
        let first = TorahTextSegment(canonicalRef: composed, text: "שלום", ordinal: 1)
        let second = TorahTextSegment(canonicalRef: decomposed, text: "שלום", ordinal: 2)
        let duplicate = copy(a.document, segments: [first, first])
        let aliases = copy(a.document, segments: [first, second])
        for document in [duplicate, aliases] {
            let result = try Find(query: "שלום", context: current, left: document, right: nil)
            XCTAssertEqual(result.availability(for: .first), .ambiguousTargets)
            XCTAssertTrue(result.matches.isEmpty)
        }
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(a.document)) as? [String: Any])
        var segments = try XCTUnwrap(object["segments"] as? [[String: Any]])
        segments[0]["id"] = "wrong-native-id"
        object["segments"] = segments
        let wrongID = try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
        XCTAssertEqual(try Find(query: "אדם", context: current, left: wrongID, right: nil)
            .availability(for: .first), .ambiguousTargets)

        let single = copy(a.document, segments: [first])
        let otherBytes = copy(a.document, segments: [second])
        let accepted = try Find(query: "שלום", context: current, left: single, right: nil)
        let match = try XCTUnwrap(accepted.matches.first)
        XCTAssertThrowsError(try accepted.validatedMatch(match.id, context: current, query: "שלום",
                                                         left: otherBytes, right: nil)) {
            XCTAssertEqual($0 as? Find.Failure, .changedDocument)
        }
    }

    func testGenerationRetryEditionCaptureAndQueryChangesRejectStaleNavigation() throws {
        let (a, b) = try editions()
        let left = try capture(a), right = try capture(b)
        let generation = UUID()
        let current = context(left, right, generation: generation)
        let result = try Find(query: "אדם", context: current, left: a.document, right: b.document)
        let match = try XCTUnwrap(result.matches.first)
        let edited = try capture(a, id: left.id, text: a.transfer.text + " נוסף")
        let otherEdition = try capture(b, id: left.id)
        let controls = [
            context(left, right),
            context(left, right, generation: generation, leftRetry: 1),
            context(left, right, generation: generation, rightRetry: 1),
            context(left, right, generation: generation, locale: "en"),
            context(edited, right, generation: generation),
            context(otherEdition, right, generation: generation),
            context(right, left, generation: generation)
        ]
        for changed in controls {
            XCTAssertNotEqual(changed, current)
            XCTAssertThrowsError(try result.validatedMatch(match.id, context: changed, query: "אדם",
                                                            left: a.document, right: b.document)) {
                XCTAssertEqual($0 as? Find.Failure, .changedInput)
            }
        }
        XCTAssertThrowsError(try result.validatedMatch(match.id, context: current, query: "נעשה",
                                                       left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Find.Failure, .changedInput)
        }
        XCTAssertThrowsError(try result.validatedMatch("not-a-result", context: current, query: "אדם",
                                                       left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Find.Failure, .missingMatch)
        }
        // Text search may fold diacritics; it does not normalize request identity.
        let text = copy(a.document, segments: [.init(canonicalRef: "Genesis 1:26",
            text: "é", ordinal: 26)])
        let accent = try Find(query: "\u{00E9}", context: current, left: text, right: nil)
        XCTAssertThrowsError(try accent.validatedMatch(try XCTUnwrap(accent.matches.first).id,
            context: current, query: "e\u{301}", left: text, right: nil)) {
            XCTAssertEqual($0 as? Find.Failure, .changedInput)
        }
    }

    func testActionRechecksCompleteEditionProvenanceAndBothPaneDocuments() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let result = try Find(query: "אדם", context: current, left: a.document, right: b.document)
        let match = try XCTUnwrap(result.matches.first)
        let version = TorahTextVersionMetadata(language: a.document.version.language,
            versionTitle: "changed title", license: a.document.version.license,
            direction: a.document.version.direction)
        let changedText = copy(a.document, segments: [.init(canonicalRef: "Genesis 1:26",
            text: a.document.segments[0].text + " שינוי", ordinal: 26)])
        for changed in [changedText, copy(a.document, version: version),
                        copy(a.document, rawPayload: a.document.rawProviderPayload + " ")] {
            XCTAssertThrowsError(try result.validatedMatch(match.id, context: current, query: "אדם",
                                                            left: changed, right: b.document)) {
                XCTAssertEqual($0 as? Find.Failure, .changedDocument)
            }
        }
        XCTAssertThrowsError(try result.validatedMatch(match.id, context: current, query: "אדם",
                                                       left: a.document, right: nil)) {
            XCTAssertEqual($0 as? Find.Failure, .changedDocument)
        }
        XCTAssertThrowsError(try result.validatedMatch(match.id, context: current, query: "אדם",
            left: a.document, right: copy(b.document, rawPayload: b.document.rawProviderPayload + " "))) {
            XCTAssertEqual($0 as? Find.Failure, .changedDocument)
        }
        XCTAssertEqual(try result.validatedMatch(match.id, context: current, query: " אדם ",
            left: a.document, right: b.document).id, match.id)
    }

    func testPresentationFencesLateCompletionErrorCancellationAndReload() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let result = try Find(query: "אדם", context: current, left: a.document, right: b.document)
        var state = Find.Presentation()
        let first = state.begin(context: current, query: "אדם")
        XCTAssertTrue(state.isSearching(context: current, query: "אדם"))
        let second = state.begin(context: current, query: "אדם")
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertFalse(state.complete(result, for: first))
        XCTAssertFalse(state.fail(Find.Failure.changedDocument, for: first))
        XCTAssertTrue(state.complete(result, for: second))
        XCTAssertFalse(state.complete(result, for: second))
        XCTAssertFalse(state.isSearching(context: current, query: "אדם"))
        XCTAssertEqual(state.result(context: current, query: "אדם")?.id, result.id)
        XCTAssertNil(state.result(context: current, query: "נעשה"))

        let third = state.begin(context: current, query: "אדם")
        XCTAssertNil(state.result(context: current, query: "אדם"))
        XCTAssertTrue(state.fail(Find.Failure.changedDocument, for: third))
        XCTAssertEqual(state.failure(context: current, query: "אדם") as? Find.Failure, .changedDocument)
        XCTAssertNil(state.failure(context: current, query: "נעשה"))
        XCTAssertFalse(state.complete(result, for: third))
        let fourth = state.begin(context: current, query: "אדם")
        XCTAssertTrue(state.fail(CancellationError(), for: fourth))
        XCTAssertNil(state.failure(context: current, query: "אדם"))
        XCTAssertFalse(state.isSearching(context: current, query: "אדם"))
        XCTAssertFalse(state.complete(result, for: fourth))

        let reloaded = try context(capture(a), capture(b))
        let fifth = state.begin(context: reloaded, query: "אדם")
        XCTAssertFalse(state.complete(result, for: fifth), "Previous loaded-pane generation is not accepted")
        state.invalidate()
        XCTAssertFalse(state.complete(try Find(query: "אדם", context: reloaded,
                                               left: a.document, right: nil), for: fifth))
    }

    func testLongRepeatedPassagesNavigateAllOriginalTargetsInPaneOrderAndWrap() throws {
        let (a, b) = try editions()
        let leftSegments = (0..<2_048).map {
            TorahTextSegment(canonicalRef: "loaded-left:\($0)", text: "🕯️ שָׁלוֹם שלום END", ordinal: $0)
        }
        let rightSegments = (0..<2_048).map {
            TorahTextSegment(canonicalRef: "loaded-right:\($0)", text: "פתיחה שָׁלוֹם סוף", ordinal: $0)
        }
        let left = copy(a.document, segments: leftSegments), right = copy(b.document, segments: rightSegments)
        let current = try context(capture(a), capture(b))
        let result = try Find(query: "שלום", context: current, left: left, right: right)
        XCTAssertEqual(result.matches.count, 4_096, "Count passages, not repeated occurrences in one passage")
        XCTAssertEqual(Set(result.matches.map(\.id)).count, 4_096)
        XCTAssertEqual(result.matches.prefix(2_048).map { Data($0.segment.id.utf8) },
                       leftSegments.map { Data($0.id.utf8) })
        XCTAssertEqual(result.matches.suffix(2_048).map { Data($0.segment.id.utf8) },
                       rightSegments.map { Data($0.id.utf8) })
        var selected: String?
        var visited: [String] = []
        for _ in result.matches.indices {
            let next = try XCTUnwrap(result.moving(.next, after: selected))
            visited.append(next.id); selected = next.id
        }
        XCTAssertEqual(visited, result.matches.map(\.id))
        XCTAssertEqual(result.moving(.next, after: selected)?.id, result.matches.first?.id)
        XCTAssertEqual(result.moving(.previous, after: result.matches.first?.id)?.id, result.matches.last?.id)
        XCTAssertEqual(result.moving(.previous, after: "missing")?.id, result.matches.last?.id)
        XCTAssertEqual(result.moving(.next, after: "missing")?.id, result.matches.first?.id)
        let latin = try Find(query: "end", context: current, left: left, right: right)
        XCTAssertEqual(latin.matches.count, 2_048)
        XCTAssertTrue(latin.matches.allSatisfy { $0.side == .first })
        let first = try XCTUnwrap(result.matches.first)
        XCTAssertGreaterThan(first.range.location, 0, "Original UTF-16 range accounts for the emoji prefix")
        XCTAssertEqual(first.range, NSRange(location: 4, length: 7))
        XCTAssertEqual(Data((first.segment.text as NSString).substring(with: first.range).utf8),
                       Data("שָׁלוֹם".utf8))
    }

    func testEmptyQueryAndCancelledLocalWorkerDoNotPublishMatches() async throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        XCTAssertThrowsError(try Find(query: " \n\t ", context: current, left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Find.Failure, .emptyQuery)
        }
        let gate = AsyncStream<Void>.makeStream()
        let worker = Task.detached {
            for await _ in gate.stream { break }
            return try Find(query: "אדם", context: current, left: a.document, right: b.document)
        }
        worker.cancel()
        gate.continuation.yield(())
        gate.continuation.finish()
        do {
            _ = try await worker.value
            XCTFail("A cancelled local-only scan must not return an accepted projection")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
    }
}
