import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// Exercises the actual accepted-difference review using unchanged provider
/// receipts and original DTOs. Modified DTOs are explicit control cases, not
/// claims about provider, mounted UI, or Native acceptance.
final class PinkhaSourceComparisonDifferenceReviewTests: XCTestCase {
    private typealias Differences = PinkhaSourceComparisonDifferences
    private typealias Review = Differences.Review

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private struct Sample {
        let pair: Differences.Pair
        let left: TorahTextDocument
        let right: TorahTextDocument
        let review: Review
    }

    private func fixture(_ name: String, sha256: String) throws -> Fixture {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: data)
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

    private func pair(_ left: PinkhaCollectedSource, _ right: PinkhaCollectedSource,
                      leftRetry: Int = 0, rightRetry: Int = 0) -> Differences.Pair {
        .init(left: .init(left), right: .init(right), leftRetry: leftRetry, rightRetry: rightRetry)
    }

    private func copy(_ document: TorahTextDocument, segments: [TorahTextSegment]) -> TorahTextDocument {
        .init(providerID: document.providerID, requestedRef: document.requestedRef,
              canonicalRef: document.canonicalRef, hebrewRef: document.hebrewRef,
              sectionRef: document.sectionRef, hebrewSectionRef: document.hebrewSectionRef,
              segments: segments, previousSectionRef: document.previousSectionRef,
              nextSectionRef: document.nextSectionRef, version: document.version,
              rawProviderPayload: document.rawProviderPayload, resolvedSource: document.resolvedSource)
    }

    private func patch(_ document: TorahTextDocument,
                       _ change: (inout [String: Any]) -> Void) throws -> TorahTextDocument {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(
            with: JSONEncoder().encode(document)) as? [String: Any])
        change(&object)
        return try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    private func accept(_ left: TorahTextDocument, _ right: TorahTextDocument,
                        pair: Differences.Pair? = nil) throws -> Sample {
        let actualPair: Differences.Pair
        if let pair { actualPair = pair }
        else {
            let (a, b) = try editions()
            actualPair = self.pair(try capture(a), try capture(b))
        }
        var presentation = Differences.Presentation()
        let request = try XCTUnwrap(presentation.begin(actualPair))
        XCTAssertTrue(presentation.complete(request, left: left, right: right))
        XCTAssertNil(presentation.reviewError(for: actualPair))
        return Sample(pair: actualPair, left: left, right: right,
                      review: try XCTUnwrap(presentation.review(for: actualPair)))
    }

    private func sample(_ leftTexts: [String] = ["ראשון", "שני", "קבוע", "אחרון"],
                        _ rightTexts: [String] = ["ראשון אחר", "שני אחר", "קבוע", "אחרון אחר"],
                        refs: [String]? = nil) throws -> Sample {
        let (a, b) = try editions()
        let refs = refs ?? leftTexts.indices.map { "Genesis 1:\($0 + 26)" }
        XCTAssertEqual(leftTexts.count, rightTexts.count)
        XCTAssertEqual(leftTexts.count, refs.count)
        let lhs = zip(refs, leftTexts).enumerated().map {
            TorahTextSegment(canonicalRef: $0.element.0, hebrewRef: "קטע \($0.offset)",
                             text: $0.element.1, ordinal: $0.offset + 26)
        }
        let rhs = zip(refs, rightTexts).enumerated().map {
            TorahTextSegment(canonicalRef: $0.element.0, hebrewRef: "קטע \($0.offset)",
                             text: $0.element.1, ordinal: $0.offset + 26)
        }
        return try accept(copy(a.document, segments: lhs), copy(b.document, segments: rhs))
    }

    private func payload(_ document: TorahTextDocument) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(document)
    }

    func testOriginalProviderReceiptsRetainBothCompleteTextsAndCachedRuns() throws {
        let (a, b) = try editions()
        let value = try accept(a.document, b.document)
        let row = try XCTUnwrap(value.review.rows.first)
        XCTAssertTrue(value.review.comparison.isAvailable)
        XCTAssertEqual(value.review.rows.count, 1)
        XCTAssertEqual(value.review.comparison.loadedSegmentCount, 1)
        XCTAssertEqual(row.loadedIndex, 0)
        XCTAssertEqual(row.first.canonicalRef, "Genesis 1:26")
        XCTAssertEqual(row.second.canonicalRef, row.first.canonicalRef)
        XCTAssertEqual(Data(row.first.text.utf8), Data(a.document.segments[0].text.utf8))
        XCTAssertEqual(Data(row.second.text.utf8), Data(b.document.segments[0].text.utf8))
        XCTAssertEqual(row.changes.left, try XCTUnwrap(value.review.comparison.textDifferences(at: row.first.canonicalRef)).left)
        XCTAssertEqual(row.changes.right, try XCTUnwrap(value.review.comparison.textDifferences(at: row.first.canonicalRef)).right)
        XCTAssertEqual(value.review.document(for: .first).version.versionTitle, "Miqra according to the Masorah")
        XCTAssertEqual(value.review.document(for: .second).version.versionTitle, "Tanach with Ta'amei Hamikra")
        XCTAssertEqual(value.review.document(for: .first).version.license, "CC-BY-SA")
        XCTAssertEqual(value.review.document(for: .second).version.license, "Public Domain")
        XCTAssertEqual(try payload(value.review.document(for: .first)), try payload(a.document))
        XCTAssertEqual(try payload(value.review.document(for: .second)), try payload(b.document))
    }

    func testAcceptedZeroUnavailableAndFilteredEmptyAreDistinct() throws {
        let (a, _) = try editions()
        let equal = try accept(a.document, a.document)
        XCTAssertTrue(equal.review.comparison.isAvailable)
        XCTAssertTrue(equal.review.rows.isEmpty)
        XCTAssertEqual(equal.review.comparison.loadedSegmentCount, 1)
        XCTAssertNoThrow(try equal.review.validate(pair: equal.pair, left: equal.left, right: equal.right))
        let missing = try patch(a.document) { $0.removeValue(forKey: "resolvedSource") }
        let unavailable = try accept(a.document, missing)
        XCTAssertFalse(unavailable.review.comparison.isAvailable)
        XCTAssertEqual(unavailable.review.comparison.unavailableReason, .missingProvenance)
        XCTAssertTrue(unavailable.review.rows.isEmpty)
        let changed = try sample()
        let navigation = Review.Navigation(review: changed.review, query: "no such passage 924",
                                           localeIdentifier: "he")
        XCTAssertTrue(changed.review.comparison.isAvailable)
        XCTAssertEqual(changed.review.rows.count, 3)
        XCTAssertTrue(navigation.rows.isEmpty)
        XCTAssertNil(navigation.position)
        XCTAssertNil(navigation.moving(.next))
        XCTAssertNil(navigation.moving(.previous))
    }

    func testOriginalSourceIdentityAndRangeAdmissionRemainUnavailable() throws {
        let (a, b) = try editions()
        let keys = ["providerID", "stableBookID", "canonicalRef", "profileID", "generationID"]
        for key in keys {
            let changed = try patch(b.document) { object in
                var source = object["resolvedSource"] as! [String: Any]
                source[key] = "different-\(key)"
                object["resolvedSource"] = source
            }
            let value = try accept(a.document, changed)
            XCTAssertFalse(value.review.comparison.isAvailable, key)
            XCTAssertTrue(value.review.rows.isEmpty, key)
        }
        let range = try patch(b.document) { object in
            var source = object["resolvedSource"] as! [String: Any]
            source["startLine"] = 1
            source["endLine"] = 2
            object["resolvedSource"] = source
        }
        XCTAssertFalse(try accept(a.document, range).review.comparison.isAvailable)
        XCTAssertEqual(a.document.resolvedSource, a.requestedSource)
    }

    func testExplicitActualLanguageAndUnspecifiedCapturedLanguageArePreserved() throws {
        let (a, b) = try editions()
        let otherLanguage = try patch(b.document) { object in
            var version = object["version"] as! [String: Any]
            version["actualLanguage"] = "fa"
            object["version"] = version
        }
        let refused = try accept(a.document, otherLanguage)
        XCTAssertEqual(refused.review.comparison.unavailableReason, .differentLanguages)
        XCTAssertTrue(refused.review.rows.isEmpty)
        let left = try XCTUnwrap(try capture(a).capturedDocument)
        let right = try XCTUnwrap(try capture(b).capturedDocument)
        let retained = try accept(left, right)
        XCTAssertEqual(retained.review.comparison.languageContext, .unspecified)
        XCTAssertNil(retained.review.document(for: .first).version.actualLanguage)
        XCTAssertNil(retained.review.document(for: .second).version.actualLanguage)
        XCTAssertEqual(retained.review.rows.count, 1)
    }

    func testDuplicateReorderedCollidingAndMissingSegmentsDoNotBecomeRows() throws {
        let s = try sample()
        let duplicate = copy(s.right, segments: [s.right.segments[0], s.right.segments[0]])
        let reordered = copy(s.right, segments: Array(s.right.segments.reversed()))
        let missing = copy(s.right, segments: [])
        for document in [duplicate, reordered, missing] {
            let review = try accept(s.left, document).review
            XCTAssertEqual(review.comparison.unavailableReason, .incompatibleSegments)
            XCTAssertTrue(review.rows.isEmpty)
        }
        let collision = [
            TorahTextSegment(canonicalRef: "source-\u{00E9}", text: "א", ordinal: 1),
            TorahTextSegment(canonicalRef: "source-e\u{301}", text: "ב", ordinal: 2)
        ]
        let collisionDocument = copy(s.left, segments: collision)
        XCTAssertEqual(try accept(collisionDocument, collisionDocument).review.comparison.unavailableReason,
                       .incompatibleSegments)
        let emptyText = copy(s.right, segments: s.right.segments.enumerated().map {
            .init(canonicalRef: $0.element.canonicalRef, text: $0.offset == 2 ? " \n\t" : $0.element.text,
                  ordinal: $0.element.ordinal)
        })
        XCTAssertEqual(try accept(s.left, emptyText).review.comparison.unavailableReason, .missingText)
    }

    func testPreviousNextAndDirectSelectionUseActualLoadedOrder() throws {
        let s = try sample()
        XCTAssertEqual(s.review.rows.map(\.loadedIndex), [0, 1, 3])
        XCTAssertEqual(s.review.rows.map { $0.first.canonicalRef }, ["Genesis 1:26", "Genesis 1:27", "Genesis 1:29"])
        var n = Review.Navigation(review: s.review, query: "", localeIdentifier: "he")
        XCTAssertEqual(n.position, 1)
        let last = try XCTUnwrap(n.moving(.previous))
        XCTAssertEqual(last.first.canonicalRef, "Genesis 1:29")
        XCTAssertTrue(n.select(last.id))
        XCTAssertEqual(n.position, 3)
        let first = try XCTUnwrap(n.moving(.next))
        XCTAssertEqual(first.first.canonicalRef, "Genesis 1:26")
        XCTAssertTrue(n.select(first.id))
        XCTAssertEqual(n.moving(.next)?.first.canonicalRef, "Genesis 1:27")
        XCTAssertEqual(n.moving(.previous)?.first.canonicalRef, "Genesis 1:29")
        XCTAssertEqual(try s.review.validatedRow(last.id, pair: s.pair, left: s.left, right: s.right).loadedIndex, 3)
    }

    func testDirectIdentityUsesRawBytesAndRejectsUnknownAliases() throws {
        let composed = "source-\u{00E9}"
        let decomposed = "source-e\u{301}"
        let s = try sample(["א"], ["ב"], refs: [composed])
        let row = try XCTUnwrap(s.review.rows.first)
        XCTAssertEqual(Data(row.first.canonicalRef.utf8), Data(composed.utf8))
        let alias = "difference:" + Data(decomposed.utf8).base64EncodedString()
        XCTAssertNotEqual(Data(alias.utf8), Data(row.id.utf8))
        var n = Review.Navigation(review: s.review, query: "", localeIdentifier: "he")
        XCTAssertFalse(n.select(alias))
        XCTAssertEqual(n.selectedID, row.id)
        XCTAssertThrowsError(try s.review.validatedRow(alias, pair: s.pair, left: s.left, right: s.right)) {
            XCTAssertEqual($0 as? Review.Failure, .missingRow)
        }
        XCTAssertThrowsError(try s.review.validatedRow("not-a-row", pair: s.pair, left: s.left, right: s.right))
        XCTAssertEqual(s.review.rows.count, 1)
    }

    func testQuerySearchesBothTextsAndReferencesWithoutChangingIdentity() throws {
        let s = try sample(["שָׁלוֹם CAFÉ", "שמאל"], ["שלום café אחרת", "RIGHT token"],
                           refs: ["Genesis 1:26", "Genesis 1:27"])
        let before = s.review.rows.map { Data($0.first.text.utf8) }
        XCTAssertEqual(s.review.filteredRows(query: "שלום", localeIdentifier: "he").count, 1)
        XCTAssertEqual(s.review.filteredRows(query: "cafe", localeIdentifier: "en").count, 1)
        XCTAssertEqual(s.review.filteredRows(query: "right", localeIdentifier: "en").first?.loadedIndex, 1)
        XCTAssertEqual(s.review.filteredRows(query: "1:27", localeIdentifier: "en").first?.loadedIndex, 1)
        XCTAssertEqual(s.review.filteredRows(query: "קטע 1", localeIdentifier: "he").first?.loadedIndex, 1)
        XCTAssertEqual(s.review.filteredRows(query: " \n ", localeIdentifier: "he").count, 2)
        XCTAssertEqual(s.review.rows.map { Data($0.first.text.utf8) }, before)
        XCTAssertEqual(s.review.rows.map { $0.first.canonicalRef }, ["Genesis 1:26", "Genesis 1:27"])
    }

    func testTextFoundOnlyInUnchangedPassagesNeverBecomesADifference() throws {
        let s = try sample(["א", "hidden same token", "ג"], ["ב", "hidden same token", "ד"])
        XCTAssertEqual(s.review.comparison.loadedSegmentCount, 3)
        XCTAssertEqual(s.review.rows.count, 2)
        XCTAssertTrue(s.review.filteredRows(query: "hidden", localeIdentifier: "en").isEmpty)
        XCTAssertTrue(s.review.filteredRows(query: "Genesis 1:27", localeIdentifier: "en").isEmpty)
        XCTAssertEqual(s.review.rows.map(\.loadedIndex), [0, 2])
        XCTAssertEqual(s.review.document(for: .first).segments.count, 3)
        XCTAssertEqual(s.review.document(for: .second).segments[1].text, "hidden same token")
    }

    func testFilteringRetainsVisibleSelectionAndResetsWithDeterministicFallback() throws {
        let s = try sample(["alpha", "beta", "same", "beta last"], ["alpha new", "beta new", "same", "beta final"])
        var all = Review.Navigation(review: s.review, query: "", localeIdentifier: "en")
        let last = try XCTUnwrap(all.rows.last)
        XCTAssertTrue(all.select(last.id))
        let filtered = Review.Navigation(review: s.review, query: "beta", localeIdentifier: "en", selectedID: all.selectedID)
        XCTAssertEqual(filtered.rows.count, 2)
        XCTAssertEqual(filtered.position, 2)
        XCTAssertEqual(filtered.selectedID, last.id)
        XCTAssertNotEqual(filtered.id, all.id)
        let fallback = Review.Navigation(review: s.review, query: "alpha", localeIdentifier: "en", selectedID: last.id)
        XCTAssertEqual(fallback.position, 1)
        XCTAssertEqual(fallback.selected?.loadedIndex, 0)
        let reset = Review.Navigation(review: s.review, query: "", localeIdentifier: "en", selectedID: fallback.selectedID)
        XCTAssertEqual(reset.rows.count, 3)
        XCTAssertEqual(reset.selectedID, fallback.selectedID)
    }

    func testAChangedHiddenUnchangedPassageInvalidatesCompleteWitness() throws {
        let s = try sample()
        let visible = try XCTUnwrap(s.review.rows.first)
        let changed = copy(s.left, segments: s.left.segments.enumerated().map {
            .init(canonicalRef: $0.element.canonicalRef, hebrewRef: $0.element.hebrewRef,
                  text: $0.offset == 2 ? "hidden changed" : $0.element.text, ordinal: $0.element.ordinal)
        })
        XCTAssertEqual(visible.first.text, changed.segments[0].text)
        XCTAssertThrowsError(try s.review.validatedRow(visible.id, pair: s.pair, left: changed, right: s.right)) {
            XCTAssertEqual($0 as? Review.Failure, .changedDocument)
        }
        XCTAssertNoThrow(try s.review.validatedRow(visible.id, pair: s.pair, left: s.left, right: s.right))
        XCTAssertEqual(s.review.document(for: .first).segments[2].text, "קבוע")
    }

    func testFullHiddenProviderVersionLicenseAndContextMetadataAreWitnessed() throws {
        let s = try sample()
        let row = try XCTUnwrap(s.review.rows.first)
        let variants: [TorahTextDocument] = [
            try patch(s.left) { $0["rawProviderPayload"] = "different raw receipt" },
            try patch(s.left) { $0["requestedRef"] = "different requested reference" },
            try patch(s.left) { $0["nextSectionRef"] = "Genesis 2" },
            try patch(s.left) { object in
                var version = object["version"] as! [String: Any]
                version["license"] = "different license"; object["version"] = version
            },
            try patch(s.left) { object in
                var version = object["version"] as! [String: Any]
                version["versionTitle"] = "different edition label"; object["version"] = version
            },
            try patch(s.left) { object in
                var source = object["resolvedSource"] as! [String: Any]
                source["generationID"] = "next-generation"; object["resolvedSource"] = source
            }
        ]
        for value in variants {
            XCTAssertEqual(Data(value.segments[0].text.utf8), Data(row.first.text.utf8))
            XCTAssertThrowsError(try s.review.validatedRow(row.id, pair: s.pair, left: value, right: s.right)) {
                XCTAssertEqual($0 as? Review.Failure, .changedDocument)
            }
        }
        XCTAssertEqual(try payload(s.review.document(for: .first)), try payload(s.left))
    }

    func testNilAndEmptyOptionalPayloadsRemainDifferentWitnesses() throws {
        let s = try sample()
        let absent = try patch(s.left) { $0.removeValue(forKey: "rawProviderPayload") }
        let empty = try patch(absent) { $0["rawProviderPayload"] = "" }
        XCTAssertNil(absent.rawProviderPayload)
        XCTAssertEqual(empty.rawProviderPayload, "")
        XCTAssertNotEqual(try payload(absent), try payload(empty))
        let accepted = try accept(absent, s.right, pair: s.pair)
        let row = try XCTUnwrap(accepted.review.rows.first)
        XCTAssertThrowsError(try accepted.review.validatedRow(row.id, pair: s.pair, left: empty, right: s.right))
        XCTAssertNoThrow(try accepted.review.validate(pair: s.pair, left: absent, right: s.right))
        XCTAssertThrowsError(try accepted.review.validate(pair: s.pair, left: nil, right: s.right))
    }

    func testSameCaptureUUIDInputRetryAndAcceptanceGenerationRemainDistinct() throws {
        let (a, b) = try editions()
        let id = UUID()
        let left = try capture(a, id: id), right = try capture(b)
        let originalPair = pair(left, right)
        let changed = try capture(a, id: id, text: a.transfer.text + " שינוי")
        let changedPair = pair(changed, right)
        let s = try accept(a.document, b.document, pair: originalPair)
        let row = try XCTUnwrap(s.review.rows.first)
        XCTAssertNotEqual(originalPair, changedPair)
        XCTAssertThrowsError(try s.review.validatedRow(row.id, pair: changedPair, left: s.left, right: s.right)) {
            XCTAssertEqual($0 as? Review.Failure, .changedPair)
        }
        let retry = pair(left, right, rightRetry: 1)
        XCTAssertThrowsError(try s.review.validate(pair: retry, left: s.left, right: s.right))
        var presentation = Differences.Presentation()
        let request = try XCTUnwrap(presentation.begin(originalPair))
        XCTAssertTrue(presentation.complete(request, left: s.left, right: s.right))
        let first = try XCTUnwrap(presentation.review(for: originalPair))
        _ = presentation.begin(originalPair)
        XCTAssertNil(presentation.review(for: originalPair))
        XCTAssertTrue(presentation.complete(request, left: s.left, right: s.right))
        XCTAssertNotEqual(first.id, try XCTUnwrap(presentation.review(for: originalPair)).id)
    }

    func testRetainedRowsDoNotSupplyCurrentPresentationAfterRetirement() throws {
        let s = try sample()
        var presentation = Differences.Presentation()
        let request = try XCTUnwrap(presentation.begin(s.pair))
        XCTAssertTrue(presentation.complete(request, left: s.left, right: s.right))
        let retained = try XCTUnwrap(presentation.review(for: s.pair))
        let row = try XCTUnwrap(retained.rows.first)
        presentation.invalidate()
        XCTAssertNil(presentation.review(for: s.pair))
        XCTAssertNil(presentation.request(for: s.pair))
        XCTAssertFalse(presentation.complete(request, left: s.left, right: s.right))
        XCTAssertEqual(row.loadedIndex, 0, "A row remains display data; it cannot reinstall itself")
        // Pure witness validation alone deliberately does not assert UI ownership.
        XCTAssertNoThrow(try retained.validate(pair: s.pair, left: s.left, right: s.right))
        let fresh = try XCTUnwrap(presentation.begin(s.pair))
        XCTAssertNotEqual(request, fresh)
        XCTAssertFalse(presentation.complete(request, left: s.left, right: s.right))
        XCTAssertTrue(presentation.complete(fresh, left: s.left, right: s.right))
        XCTAssertNotEqual(retained.id, try XCTUnwrap(presentation.review(for: s.pair)).id)
    }

    func testLongRepeatedMixedDirectionAndGraphemeTextRetainsEveryOriginalByte() throws {
        let prefix = String(repeating: "אב e\u{301} 👨‍👩‍👧‍👦  ", count: 240)
        let left = prefix + "שָׁלוֹם \u{00E9}\nend"
        let right = prefix + "שלום e\u{301}\nEND"
        let s = try sample([left], [right])
        let row = try XCTUnwrap(s.review.rows.first)
        XCTAssertEqual(Data(row.first.text.utf8), Data(left.utf8))
        XCTAssertEqual(Data(row.second.text.utf8), Data(right.utf8))
        XCTAssertEqual(Data(row.changes.left.map(\.text).joined().utf8), Data(left.utf8))
        XCTAssertEqual(Data(row.changes.right.map(\.text).joined().utf8), Data(right.utf8))
        XCTAssertTrue(row.changes.left.contains(where: \.isChanged))
        XCTAssertTrue(row.changes.right.contains(where: \.isChanged))
        XCTAssertEqual(s.review.filteredRows(query: "end", localeIdentifier: "en").count, 1)
        XCTAssertEqual(row.first.canonicalRef, "Genesis 1:26")
        XCTAssertNoThrow(try s.review.validate(pair: s.pair, left: s.left, right: s.right))
    }
}
