import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// New display-projection assertions over unchanged original edition receipts.
/// Synthetic DTO controls below are negative/ordering fixtures, not provider or App acceptance.
final class PinkhaSourceComparisonDifferencesTests: XCTestCase {
    private typealias Differences = PinkhaSourceComparisonDifferences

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

    private func copy(_ value: TorahTextDocument, source: TorahSourceReference?,
                      version: TorahTextVersionMetadata? = nil, segments: [TorahTextSegment]? = nil,
                      provider: String? = nil, canonicalRef: String? = nil) -> TorahTextDocument {
        .init(providerID: provider ?? value.providerID, requestedRef: value.requestedRef,
              canonicalRef: canonicalRef ?? value.canonicalRef, hebrewRef: value.hebrewRef,
              sectionRef: value.sectionRef, hebrewSectionRef: value.hebrewSectionRef,
              segments: segments ?? value.segments, previousSectionRef: value.previousSectionRef,
              nextSectionRef: value.nextSectionRef, version: version ?? value.version,
              rawProviderPayload: value.rawProviderPayload, resolvedSource: source)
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

    func testOriginalTwoEditionFixturesIdentifyOneActualLoadedTextDifference() throws {
        let (left, right) = try editions()
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let beforeLeft = try encoder.encode(left.document)
        let beforeRight = try encoder.encode(right.document)
        XCTAssertEqual(left.document.version.versionTitle, "Miqra according to the Masorah")
        XCTAssertEqual(right.document.version.versionTitle, "Tanach with Ta'amei Hamikra")
        XCTAssertEqual(left.document.version.license, "CC-BY-SA")
        XCTAssertEqual(right.document.version.license, "Public Domain")

        let result = Differences(left: left.document, right: right.document)
        XCTAssertTrue(result.isAvailable)
        XCTAssertNil(result.unavailableReason)
        XCTAssertEqual(result.languageContext, .stated("he"))
        XCTAssertEqual(result.loadedSegmentCount, 1, "Scope is the actual loaded verse, not the chapter or book")
        XCTAssertEqual(result.changedSegmentCount, 1)
        XCTAssertEqual(result.changedSegmentReferences, ["Genesis 1:26"])
        XCTAssertTrue(result.hasDifference(at: "Genesis 1:26"))
        XCTAssertFalse(result.hasDifference(at: "Genesis 1:27"))
        XCTAssertEqual(result.nextDifference(after: nil), "Genesis 1:26")
        XCTAssertEqual(result.nextDifference(after: "Genesis 1:26"), "Genesis 1:26")
        XCTAssertEqual(try encoder.encode(left.document), beforeLeft)
        XCTAssertEqual(try encoder.encode(right.document), beforeRight)
        XCTAssertEqual(left.document.resolvedSource, left.requestedSource)
        XCTAssertEqual(right.document.resolvedSource, right.requestedSource)
    }

    func testEqualTextIsAcceptedZeroDifferencesRatherThanUnavailable() throws {
        let (fixture, _) = try editions()
        let result = Differences(left: fixture.document, right: fixture.document)
        XCTAssertTrue(result.isAvailable)
        XCTAssertEqual(result.loadedSegmentCount, 1)
        XCTAssertEqual(result.changedSegmentCount, 0)
        XCTAssertNil(result.nextDifference(after: nil))
        XCTAssertFalse(result.hasDifference(at: fixture.document.canonicalRef))
    }

    func testOriginalRetainedExcerptUsesExplicitUnspecifiedLanguageLiteralMode() throws {
        let (left, right) = try editions()
        let capturedLeft = try XCTUnwrap(try capture(left).capturedDocument)
        let capturedRight = try XCTUnwrap(try capture(right).capturedDocument)
        XCTAssertEqual(capturedLeft.version.language, "")
        XCTAssertNil(capturedLeft.version.actualLanguage)
        XCTAssertEqual(capturedRight.version.language, "")
        XCTAssertNil(capturedRight.version.actualLanguage)
        XCTAssertEqual(capturedLeft.resolvedSource, left.requestedSource)
        XCTAssertEqual(capturedRight.resolvedSource, right.requestedSource)
        let result = Differences(left: capturedLeft, right: capturedRight)
        XCTAssertNil(result.unavailableReason)
        XCTAssertTrue(result.isAvailable)
        XCTAssertEqual(result.languageContext, .unspecified)
        XCTAssertEqual(result.loadedSegmentCount, 1)
        XCTAssertEqual(result.changedSegmentReferences, ["Genesis 1:26"])
        XCTAssertEqual(result.nextDifference(after: nil), "Genesis 1:26")
        XCTAssertNil(capturedLeft.version.actualLanguage, "No language metadata is synthesized")
        XCTAssertNil(capturedRight.version.actualLanguage)
    }

    func testIncompleteOrIncompatibleSourceAndLanguageStayExplicitlyUnavailable() throws {
        let (fixture, _) = try editions()
        let document = fixture.document
        let source = fixture.requestedSource
        let otherBook = TorahSourceReference(providerID: source.providerID, stableBookID: "Other",
            editionID: source.editionID, canonicalRef: source.canonicalRef, sectionRef: source.sectionRef)
        let otherRange = TorahSourceReference(providerID: source.providerID, stableBookID: source.stableBookID,
            editionID: source.editionID, canonicalRef: "Genesis 1:27", sectionRef: source.sectionRef)
        let otherGeneration = TorahSourceReference(providerID: source.providerID, stableBookID: source.stableBookID,
            editionID: source.editionID, generationID: "different-installation",
            canonicalRef: source.canonicalRef, sectionRef: source.sectionRef)
        let otherProfile = TorahSourceReference(providerID: source.providerID, stableBookID: source.stableBookID,
            editionID: source.editionID, profileID: "different-profile",
            canonicalRef: source.canonicalRef, sectionRef: source.sectionRef)
        let legacyLanguage = TorahTextVersionMetadata(language: "he", versionTitle: document.version.versionTitle)
        let literal = Differences(left: document,
            right: copy(document, source: source, version: legacyLanguage))
        XCTAssertTrue(literal.isAvailable)
        XCTAssertEqual(literal.languageContext, .unspecified)
        XCTAssertEqual(literal.changedSegmentCount, 0)
        let otherLanguage = TorahTextVersionMetadata(language: "he", actualLanguage: "fa",
                                                     versionTitle: document.version.versionTitle)
        let controls: [(TorahTextDocument, Differences.UnavailableReason)] = [
            (copy(document, source: nil), .missingProvenance),
            (copy(document, source: otherBook), .incompatibleSources),
            (copy(document, source: source, provider: "other-provider"), .incompatibleSources),
            (copy(document, source: otherRange, canonicalRef: otherRange.canonicalRef), .incompatibleSources),
            (copy(document, source: otherGeneration), .incompatibleSources),
            (copy(document, source: otherProfile), .incompatibleSources),
            (copy(document, source: source, version: otherLanguage), .differentLanguages)
        ]
        for (other, reason) in controls {
            let result = Differences(left: document, right: other)
            XCTAssertFalse(result.isAvailable)
            XCTAssertEqual(result.unavailableReason, reason)
            XCTAssertEqual(result.loadedSegmentCount, 0)
            XCTAssertEqual(result.changedSegmentCount, 0)
            XCTAssertNil(result.nextDifference(after: document.canonicalRef))
        }
    }

    func testSegmentsMustAlignUniquelyInOrderAndContainActualText() throws {
        let (fixture, _) = try editions()
        let document = fixture.document
        let first = document.segments[0]
        let second = TorahTextSegment(canonicalRef: "Genesis 1:27", text: "קטע לבקרת סדר", ordinal: 27)
        let base = copy(document, source: document.resolvedSource, segments: [first, second])
        let controls = [
            copy(base, source: base.resolvedSource, segments: []),
            copy(base, source: base.resolvedSource, segments: [first]),
            copy(base, source: base.resolvedSource, segments: [second, first]),
            copy(base, source: base.resolvedSource, segments: [first, first])
        ]
        for other in controls {
            XCTAssertEqual(Differences(left: base, right: other).unavailableReason, .incompatibleSegments)
        }
        let duplicate = copy(base, source: base.resolvedSource, segments: [first, first])
        XCTAssertEqual(Differences(left: duplicate, right: duplicate).unavailableReason, .incompatibleSegments)

        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(base)) as? [String: Any])
        var segments = try XCTUnwrap(object["segments"] as? [[String: Any]])
        segments[0]["id"] = "not-the-canonical-reference"
        object["segments"] = segments
        let alias = try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
        XCTAssertEqual(Differences(left: base, right: alias).unavailableReason, .incompatibleSegments)

        let missing = TorahTextSegment(canonicalRef: second.canonicalRef, text: " \n\t", ordinal: 27)
        let missingText = copy(base, source: base.resolvedSource, segments: [first, missing])
        XCTAssertEqual(Differences(left: base, right: missingText).unavailableReason, .missingText)
    }

    func testExactUTF8AndNiqqudDifferencesRemainDistinctAndNavigationWrapsInLoadedOrder() throws {
        let (fixture, _) = try editions()
        let ref = fixture.document.canonicalRef
        let composed = "\u{00E9}", decomposed = "e\u{301}"
        XCTAssertEqual(composed, decomposed)
        let leftText = [composed, "שָׁלוֹם", "זהה", "סוף"]
        let rightText = [decomposed, "שלום", "זהה", "סיום"]
        let refs = [ref, "Genesis 1:27", "Genesis 1:28", "Genesis 1:29"]
        let left = copy(fixture.document, source: fixture.requestedSource,
            segments: zip(refs, leftText).enumerated().map {
                .init(canonicalRef: $0.element.0, text: $0.element.1, ordinal: $0.offset + 26)
            })
        let right = copy(fixture.document, source: fixture.requestedSource,
            segments: zip(refs, rightText).enumerated().map {
                .init(canonicalRef: $0.element.0, text: $0.element.1, ordinal: $0.offset + 26)
            })
        let result = Differences(left: left, right: right)
        XCTAssertEqual(result.changedSegmentReferences, [refs[0], refs[1], refs[3]])
        XCTAssertEqual(result.nextDifference(after: nil), refs[0])
        XCTAssertEqual(result.nextDifference(after: refs[0]), refs[1])
        XCTAssertEqual(result.nextDifference(after: refs[1]), refs[3])
        XCTAssertEqual(result.nextDifference(after: refs[2]), refs[3])
        XCTAssertEqual(result.nextDifference(after: refs[3]), refs[0])
        XCTAssertEqual(result.nextDifference(after: "not-loaded"), refs[0])

        let a = TorahTextSegment(canonicalRef: "source-" + composed, text: "א", ordinal: 1)
        let b = TorahTextSegment(canonicalRef: "source-" + decomposed, text: "ב", ordinal: 2)
        let one = copy(left, source: fixture.requestedSource, segments: [a])
        let normalizedAlias = copy(left, source: fixture.requestedSource, segments: [b])
        XCTAssertEqual(Differences(left: one, right: normalizedAlias).unavailableReason, .incompatibleSegments)
        let collidingBindings = copy(left, source: fixture.requestedSource, segments: [a, b])
        XCTAssertEqual(Differences(left: collidingBindings, right: collidingBindings).unavailableReason,
                       .incompatibleSegments, "Do not collapse byte identities through the existing String scroll binding")
    }

    func testPresentationRetiresChangedInputRetriesAndLateCompletionForSameCaptureUUID() throws {
        let (leftFixture, rightFixture) = try editions()
        let id = UUID()
        let left = try capture(leftFixture, id: id)
        let right = try capture(rightFixture)
        let original = pair(left, right)
        var state = Differences.Presentation()
        let first = try XCTUnwrap(state.begin(original))
        // Both pane tasks of one pair share a request rather than invalidating each other.
        XCTAssertEqual(try XCTUnwrap(state.begin(original)), first)
        XCTAssertNil(state.result(for: original))
        XCTAssertTrue(state.complete(first, left: leftFixture.document, right: rightFixture.document))
        XCTAssertEqual(state.result(for: original)?.changedSegmentCount, 1)

        let changed = try capture(leftFixture, id: id, text: leftFixture.transfer.text + " שינוי")
        let changedPair = pair(changed, right)
        XCTAssertNotEqual(changedPair, original)
        XCTAssertNil(state.result(for: changedPair), "Old markers disappear before the new read starts")
        let second = try XCTUnwrap(state.begin(changedPair))
        XCTAssertNil(state.result(for: original))
        XCTAssertNil(state.result(for: changedPair))
        XCTAssertFalse(state.complete(first, left: leftFixture.document, right: rightFixture.document))
        let newSegment = TorahTextSegment(canonicalRef: leftFixture.document.segments[0].canonicalRef,
            text: changed.excerpt!.text, ordinal: leftFixture.document.segments[0].ordinal)
        let newDocument = copy(leftFixture.document, source: leftFixture.requestedSource, segments: [newSegment])
        XCTAssertTrue(state.complete(second, left: newDocument, right: rightFixture.document))
        XCTAssertEqual(state.result(for: changedPair)?.changedSegmentCount, 1)

        let retry = pair(changed, right, rightRetry: 1)
        let third = try XCTUnwrap(state.begin(retry))
        XCTAssertNil(state.result(for: retry))
        XCTAssertFalse(state.complete(second, left: newDocument, right: rightFixture.document))
        // Failed/cancelled pane completion supplies no documents, leaving no prior result.
        XCTAssertNil(state.result(for: retry))
        XCTAssertTrue(state.complete(third, left: newDocument, right: rightFixture.document))
        state.invalidate()
        XCTAssertNil(state.request(for: retry))
        XCTAssertNil(state.result(for: retry))
        XCTAssertFalse(state.complete(third, left: newDocument, right: rightFixture.document))
    }
}
