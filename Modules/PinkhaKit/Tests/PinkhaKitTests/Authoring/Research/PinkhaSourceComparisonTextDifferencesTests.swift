import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// These tests qualify the read-only original-package display projection.
/// Original-provider fixture bytes are reused; synthetic text cases are explicitly
/// Unicode, ordering and performance controls, not new provider or App acceptance.
final class PinkhaSourceComparisonTextDifferencesTests: XCTestCase {
    private typealias Changes = PinkhaSourceComparisonTextDifferences

    private func assertPreserved(_ text: String, _ runs: [Changes.Run],
                                 file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(Data(runs.map(\.text).joined().utf8), Data(text.utf8), file: file, line: line)
        var boundaries: Set<Int> = [0]
        var offset = 0
        for character in text {
            offset += String(character).utf8.count
            boundaries.insert(offset)
        }
        offset = 0
        for run in runs {
            XCTAssertFalse(run.text.isEmpty, file: file, line: line)
            XCTAssertTrue(boundaries.contains(offset), file: file, line: line)
            offset += run.text.utf8.count
            XCTAssertTrue(boundaries.contains(offset), file: file, line: line)
        }
        for pair in zip(runs, runs.dropFirst()) {
            XCTAssertNotEqual(pair.0.isChanged, pair.1.isChanged, file: file, line: line)
        }
    }

    func testMultipleSeparatedChangedPassagesKeepOriginalUnchangedWordsAndWhitespace() {
        let a = "The slow fox waits in rain.\nסוף"
        let b = "The quick fox waits in sun.\nסוף"
        let result = Changes(left: a, right: b)
        assertPreserved(a, result.left)
        assertPreserved(b, result.right)
        XCTAssertEqual(result.left.filter(\.isChanged).map(\.text), ["slow", "rain"])
        XCTAssertEqual(result.right.filter(\.isChanged).map(\.text), ["quick", "sun"])
        XCTAssertTrue(result.left.contains { !$0.isChanged && $0.text.contains("fox waits in") })
        let identical = Changes(left: a, right: a)
        XCTAssertEqual(identical.left, identical.right)
        XCTAssertEqual(identical.left.count, 1)
        XCTAssertFalse(identical.left[0].isChanged)
        XCTAssertTrue(Changes(left: "", right: "").left.isEmpty)
    }

    func testInsertDeleteAndWhitespaceChangesNeverSynthesizeOrDropText() {
        let cases = [
            ("first word last", "first small word last"),
            ("first small word last", "first word last"),
            ("אחד\tשניים\nשלוש", "אחד שניים\r\nשלוש"),
            ("", "מילה"),
            ("מילה", ""),
            ("ab,cd!", "ab;cd?")
        ]
        for (a, b) in cases {
            let result = Changes(left: a, right: b)
            assertPreserved(a, result.left)
            assertPreserved(b, result.right)
            XCTAssertTrue(result.left.contains(where: \.isChanged) || result.right.contains(where: \.isChanged))
        }
        let inserted = Changes(left: cases[0].0, right: cases[0].1)
        XCTAssertFalse(inserted.left.contains(where: \.isChanged), "An insertion does not fabricate a removed word")
        XCTAssertEqual(inserted.right.filter(\.isChanged).map(\.text), ["small "])
    }

    func testCanonicalUnicodeNiqqudEmojiAndBidiRemainExactWholeGraphemes() {
        let a = "שלום e\u{301} 👩🏽‍💻 סוף"
        let b = "שָׁלוֹם \u{00E9} 👨🏽‍💻 סוף"
        let result = Changes(left: a, right: b)
        assertPreserved(a, result.left)
        assertPreserved(b, result.right)
        XCTAssertTrue(result.left.filter(\.isChanged).map(\.text).joined().contains("👩🏽‍💻"))
        XCTAssertTrue(result.right.filter(\.isChanged).map(\.text).joined().contains("👨🏽‍💻"))
        let canonicallyEqual = Changes(left: "e\u{301}", right: "\u{00E9}")
        XCTAssertTrue(canonicallyEqual.left[0].isChanged)
        XCTAssertTrue(canonicallyEqual.right[0].isChanged)
        XCTAssertNotEqual(canonicallyEqual.left, canonicallyEqual.right,
                          "Run equality is byte exact, unlike Swift String canonical equality")
        let bidi = Changes(left: "אב\u{2067}12\u{2069} ג", right: "אב\u{2067}13\u{2069} ג")
        assertPreserved("אב\u{2067}12\u{2069} ג", bidi.left)
        assertPreserved("אב\u{2067}13\u{2069} ג", bidi.right)
    }

    func testRepeatedAndReorderedWordsUseConservativeOrderedAlignment() {
        let cases = [
            ("א א א ב א א א", "א א א ג א א א"),
            ("alpha beta gamma delta", "alpha gamma beta delta"),
            ("repeat repeat repeat", "different different different"),
            ("same same END same", "same END same same")
        ]
        for (a, b) in cases {
            let result = Changes(left: a, right: b)
            assertPreserved(a, result.left)
            assertPreserved(b, result.right)
            let sharedLeft = result.left.filter { !$0.isChanged }.map(\.text).joined()
            let sharedRight = result.right.filter { !$0.isChanged }.map(\.text).joined()
            XCTAssertEqual(Data(sharedLeft.utf8), Data(sharedRight.utf8))
            XCTAssertTrue(result.left.contains(where: \.isChanged) || result.right.contains(where: \.isChanged))
        }
        let repeats = Changes(left: cases[0].0, right: cases[0].1)
        XCTAssertEqual(repeats.left.filter(\.isChanged).map(\.text), ["ב"])
        XCTAssertEqual(repeats.right.filter(\.isChanged).map(\.text), ["ג"])
    }

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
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

    private func capture(_ fixture: Fixture) throws -> PinkhaCollectedSource {
        let source = fixture.requestedSource
        let item = TorahAssociationItem(id: source.canonicalRef, kind: .ref, role: .context,
            providerID: source.providerID, externalID: source.canonicalRef, canonicalKey: source.canonicalRef,
            labelHe: fixture.document.hebrewRef ?? source.canonicalRef, labelEn: source.canonicalRef)
        return try .init(association: item, excerpt: fixture.transfer, permitsExcerptRetention: true,
                         sourceContext: source)
    }

    func testOriginalCapturedEditionsCacheExactTextRunsWithoutChangingDocuments() throws {
        let (a, b) = try editions()
        let left = try XCTUnwrap(try capture(a).capturedDocument)
        let right = try XCTUnwrap(try capture(b).capturedDocument)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let leftBefore = try encoder.encode(left), rightBefore = try encoder.encode(right)
        let comparison = PinkhaSourceComparisonDifferences(left: left, right: right)
        XCTAssertEqual(comparison.languageContext, .unspecified, "No language is inferred from Hebrew text")
        let changes = try XCTUnwrap(comparison.textDifferences(at: "Genesis 1:26"))
        assertPreserved(left.segments[0].text, changes.left)
        assertPreserved(right.segments[0].text, changes.right)
        XCTAssertTrue(changes.left.contains(where: \.isChanged) || changes.right.contains(where: \.isChanged))
        XCTAssertNil(comparison.textDifferences(at: "Genesis 1:27"))
        XCTAssertEqual(try encoder.encode(left), leftBefore)
        XCTAssertEqual(try encoder.encode(right), rightBefore)
        let same = PinkhaSourceComparisonDifferences(left: left, right: left)
        XCTAssertNil(same.textDifferences(at: "Genesis 1:26"), "Equal segments keep their original single text view")
    }

    func testInlineCacheUsesOriginalAdmissionAndRetiresWithPairGeneration() throws {
        let (a, b) = try editions()
        let capturedA = try capture(a), capturedB = try capture(b)
        let firstPair = PinkhaSourceComparisonDifferences.Pair(
            left: .init(capturedA), right: .init(capturedB), leftRetry: 0, rightRetry: 0)
        let retryPair = PinkhaSourceComparisonDifferences.Pair(
            left: .init(capturedA), right: .init(capturedB), leftRetry: 1, rightRetry: 0)
        var state = PinkhaSourceComparisonDifferences.Presentation()
        let first = try XCTUnwrap(state.begin(firstPair))
        XCTAssertTrue(state.complete(first, left: a.document, right: b.document))
        XCTAssertNotNil(state.result(for: firstPair)?.textDifferences(at: "Genesis 1:26"))
        let retry = try XCTUnwrap(state.begin(retryPair))
        XCTAssertNil(state.result(for: firstPair))
        XCTAssertNil(state.result(for: retryPair))
        XCTAssertFalse(state.complete(first, left: a.document, right: b.document))
        let invalid = TorahTextDocument(providerID: a.document.providerID,
            requestedRef: a.document.requestedRef, canonicalRef: a.document.canonicalRef,
            hebrewRef: a.document.hebrewRef, sectionRef: a.document.sectionRef,
            hebrewSectionRef: a.document.hebrewSectionRef, segments: a.document.segments,
            previousSectionRef: a.document.previousSectionRef, nextSectionRef: a.document.nextSectionRef,
            version: a.document.version, rawProviderPayload: a.document.rawProviderPayload,
            resolvedSource: nil)
        XCTAssertTrue(state.complete(retry, left: invalid, right: b.document))
        XCTAssertEqual(state.result(for: retryPair)?.unavailableReason, .missingProvenance)
        XCTAssertNil(state.result(for: retryPair)?.textDifferences(at: "Genesis 1:26"))
        state.invalidate()
        XCTAssertNil(state.result(for: retryPair))
    }

    func testLongTextAndRepeatedAdversarialTextKeepEveryByteWithBoundedAlignment() {
        let words = (0..<16_384).map { "word\($0)" }
        var edited = words
        for index in [17, 4_097, 8_201, 16_001] { edited[index] = "changed\(index)" }
        let a = words.joined(separator: " "), b = edited.joined(separator: " ")
        let start = ContinuousClock.now
        let result = Changes(left: a, right: b)
        let duration = start.duration(to: .now)
        assertPreserved(a, result.left)
        assertPreserved(b, result.right)
        XCTAssertEqual(result.left.filter(\.isChanged).count, 4)
        XCTAssertEqual(result.right.filter(\.isChanged).count, 4)
        print("PINKHA_INLINE_DIFF uniqueTokens=16384 elapsed=\(duration)")
        let repeatedA = String(repeating: "repeat ", count: 16_384)
        let repeatedB = String(repeating: "different ", count: 16_384)
        let repeated = Changes(left: repeatedA, right: repeatedB)
        assertPreserved(repeatedA, repeated.left)
        assertPreserved(repeatedB, repeated.right)
        XCTAssertEqual(repeated.left.filter(\.isChanged).count, 1)
        XCTAssertEqual(repeated.right.filter(\.isChanged).count, 1)
    }
}
