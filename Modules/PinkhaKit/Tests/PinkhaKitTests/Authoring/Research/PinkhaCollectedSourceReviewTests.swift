import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Component evidence for the real retained-capture model and presentation
/// lifetime. Codable reopening is not an SDK/database or mounted-App test.
final class PinkhaCollectedSourceReviewTests: XCTestCase {
    private let retrieved = Date(timeIntervalSince1970: 100)
    private let collected = Date(timeIntervalSince1970: 200)

    private func source(id: UUID = UUID(), text: String = "בְּרֵאשִׁית\nקטע מלא 📖",
                        legacy: Bool = false) throws -> PinkhaCollectedSource {
        let context: TorahSourceReference? = legacy ? nil : .init(providerID: "sefaria",
            stableBookID: "Genesis", editionID: "edition-A", profileID: "original-profile",
            generationID: "installation-1", canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1",
            startLine: 7, endLine: 9)
        var item = TorahAssociationItem(id: "original-association", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: retrieved)
        item.customMetadata = ["future-metadata": "opaque preserved value"]
        item.unknownFields = ["future-item": .object(["value": .number(42), "kept": .bool(true)])]
        let transfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded edition", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"original provider bytes\"}", retrievedAt: retrieved,
            sourceContext: context)
        return try .init(id: id, association: item, excerpt: transfer, permitsExcerptRetention: true,
                         group: "סוגיה", collectedAt: collected, sourceContext: context)
    }

    private func input(_ source: PinkhaCollectedSource, space: String = "space", object: String = "document",
                       snapshot: UUID = UUID()) throws -> PinkhaCollectedSourceReview.Input {
        try .init(source: source, spaceID: space, objectID: object, sourceSnapshotID: snapshot)
    }

    private func review(_ source: PinkhaCollectedSource,
                        input: PinkhaCollectedSourceReview.Input? = nil) throws -> PinkhaCollectedSourceReview {
        try .init(input: input ?? self.input(source), sources: [source], spaceID: "space", objectID: "document")
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testReopenedRetainedCapturePreservesExactTextEditionLicenseAndOriginalProvenance() throws {
        let original = try source()
        let originalBytes = try bytes(original)
        let reopened = try JSONDecoder().decode(PinkhaCollectedSource.self, from: originalBytes)
        let readInput = try input(reopened)
        let result = try review(reopened, input: readInput)
        XCTAssertEqual(try bytes(result.source), originalBytes)
        XCTAssertEqual(try bytes(result.document), try bytes(XCTUnwrap(original.capturedDocument)))
        XCTAssertEqual(result.source.id, original.id)
        XCTAssertEqual(result.source.association.unknownFields, original.association.unknownFields)
        XCTAssertEqual(result.source.association.customMetadata, original.association.customMetadata)
        XCTAssertEqual(result.source.collectedAt, collected)
        XCTAssertEqual(result.source.excerpt?.retrievedAt, retrieved)
        XCTAssertEqual(result.document.providerID, "sefaria")
        XCTAssertEqual(result.document.canonicalRef, "Genesis 1:1")
        XCTAssertEqual(result.document.sectionRef, "Genesis 1")
        XCTAssertEqual(result.document.segments.count, 1)
        XCTAssertEqual(Data(try XCTUnwrap(result.document.segments.first).text.utf8),
                       Data(try XCTUnwrap(original.excerpt).text.utf8))
        XCTAssertEqual(result.document.version.versionTitle, "Recorded edition")
        XCTAssertEqual(result.document.version.license, "CC-BY")
        XCTAssertEqual(result.document.version.direction, "rtl")
        XCTAssertEqual(result.document.resolvedSource?.editionID, "edition-A")
        XCTAssertEqual(result.document.resolvedSource?.generationID, "installation-1")
        XCTAssertEqual(result.document.resolvedSource?.startLine, 7)
        XCTAssertEqual(result.document.resolvedSource?.endLine, 9)
        XCTAssertEqual(result.document.rawProviderPayload, original.excerpt?.rawProviderPayload)
        XCTAssertEqual(try result.source.selection.sourceContext, original.sourceContext)
    }

    func testScopeAndCaptureAreByteExactAndMissingDuplicateOrRecapturedSourcesAreRejected() throws {
        let original = try source()
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        let generation = UUID()
        let readInput = try input(original, space: composed, object: composed, snapshot: generation)
        XCTAssertEqual(composed, decomposed)
        XCTAssertNoThrow(try readInput.validateScope(spaceID: composed, objectID: composed))
        XCTAssertThrowsError(try readInput.validateScope(spaceID: decomposed, objectID: composed))
        XCTAssertThrowsError(try readInput.validateScope(spaceID: composed, objectID: decomposed))
        XCTAssertThrowsError(try input(original, space: ""))
        XCTAssertThrowsError(try input(original, object: ""))
        XCTAssertEqual(readInput, try input(original, space: composed, object: composed, snapshot: generation))
        XCTAssertEqual(Set([readInput, try input(original, space: decomposed, object: composed,
                                                snapshot: generation)]).count, 2)
        XCTAssertNotEqual(readInput, try input(original, space: composed, object: composed, snapshot: UUID()))
        for current in [[], [original, original], [try source()]] {
            XCTAssertThrowsError(try readInput.source(in: current, spaceID: composed, objectID: composed))
        }
        let unrelated = try source(text: "another capture")
        XCTAssertEqual(try bytes(readInput.source(in: [unrelated, original], spaceID: composed, objectID: composed)),
                       try bytes(original))
    }

    func testEveryChangedCaptureFieldAndUnicodeEquivalentPayloadRequiresANewReview() throws {
        let original = try source(text: "\u{00e9}")
        let readInput = try input(original)
        let encoded = try bytes(original)
        // These changes remain valid original Codable values; the review must
        // reject them because they differ from the exact accepted capture.
        let mutations: [([String], Any)] = [
            (["excerpt", "text"], "e\u{0301}"),
            (["excerpt", "versionTitle"], "Other edition"),
            (["excerpt", "license"], "Other license"),
            (["excerpt", "sectionRef"], "Genesis 2"),
            (["excerpt", "hebrewRef"], "תווית חדשה"),
            (["excerpt", "direction"], "ltr"),
            (["excerpt", "rawProviderPayload"], "{\"opaque\":\"changed\"}"),
            (["excerpt", "retrievedAt"], retrieved.timeIntervalSinceReferenceDate + 1),
            (["collectedAt"], collected.timeIntervalSinceReferenceDate + 1),
            (["group"], "changed"),
            (["association", "customMetadata", "future-metadata"], "changed"),
            (["association", "unknownFields", "future-item"], ["kept": false])
        ]
        for (path, value) in mutations {
            var payload = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
            // Unknown association fields are encoded at their original top level.
            let actualPath = path.contains("unknownFields") ? path.filter { $0 != "unknownFields" } : path
            set(value, at: actualPath, in: &payload)
            let changed = try JSONDecoder().decode(PinkhaCollectedSource.self,
                from: JSONSerialization.data(withJSONObject: payload))
            XCTAssertNotEqual(try bytes(changed), encoded, path.joined(separator: "."))
            XCTAssertThrowsError(try review(changed, input: readInput), path.joined(separator: ".")) {
                XCTAssertEqual($0 as? PinkhaResearchError, .writeConflict)
            }
        }
        let otherContext = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "edition-B", profileID: "original-profile", generationID: "installation-2",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let old = try XCTUnwrap(original.excerpt)
        let differentEdition = TorahSourceTransfer(providerID: old.providerID, canonicalRef: old.canonicalRef,
            hebrewRef: old.hebrewRef, sectionRef: old.sectionRef, text: old.text,
            versionTitle: old.versionTitle, license: old.license, direction: old.direction,
            rawProviderPayload: old.rawProviderPayload, retrievedAt: old.retrievedAt, sourceContext: otherContext)
        let changed = try PinkhaCollectedSource(id: original.id, association: original.association,
            excerpt: differentEdition, permitsExcerptRetention: true, group: original.group,
            collectedAt: original.collectedAt, sourceContext: otherContext)
        XCTAssertThrowsError(try review(changed, input: readInput))
        XCTAssertNotEqual(try input(changed, snapshot: readInput.sourceSnapshotID), readInput)
    }

    func testLegacySavedTextRemainsReadableWithoutInventingAReaderEditionOrLinkOnlyText() throws {
        let legacy = try source(legacy: true)
        XCTAssertThrowsError(try legacy.selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
        let result = try review(legacy)
        XCTAssertEqual(try bytes(result.document), try bytes(XCTUnwrap(legacy.capturedDocument)))
        XCTAssertNil(result.document.resolvedSource)
        XCTAssertEqual(result.document.version.versionTitle, "Recorded edition")
        XCTAssertThrowsError(try result.source.selection)
        let linkOnly = try PinkhaCollectedSource(association: legacy.association, collectedAt: collected)
        XCTAssertNil(linkOnly.capturedDocument)
        XCTAssertThrowsError(try input(linkOnly)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .missingItem)
        }
        XCTAssertThrowsError(try PinkhaCollectedSource(association: legacy.association,
                                                      excerpt: legacy.excerpt, collectedAt: collected)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .excerptRetentionNotAllowed)
        }
        let empty = try review(source(text: ""))
        XCTAssertEqual(empty.document.segments.first?.text, "")
    }

    func testOnlyLatestMatchingRequestCompletesOnceAndNewSnapshotCannotAcceptOldReview() throws {
        let capture = try source()
        let readInput = try input(capture)
        let result = try review(capture, input: readInput)
        var state = PinkhaCollectedSourceReviewLoadState()
        let old = state.begin(readInput)
        let current = state.begin(readInput)
        XCTAssertFalse(state.complete(old, review: result))
        XCTAssertFalse(state.fail(old, error: PinkhaResearchError.invalidScope))
        XCTAssertTrue(state.isLoading)
        let foreign = try review(capture)
        XCTAssertFalse(state.complete(current, review: foreign))
        XCTAssertTrue(state.complete(current, review: result))
        XCTAssertFalse(state.complete(current, review: result))
        XCTAssertFalse(state.fail(current, error: PinkhaResearchError.invalidScope))
        XCTAssertEqual(try bytes(XCTUnwrap(state.review).source), try bytes(capture))
        let nextInput = try input(capture)
        let next = state.begin(nextInput)
        XCTAssertNil(state.review)
        XCTAssertTrue(state.isLoading)
        XCTAssertFalse(state.complete(next, review: result))
        XCTAssertTrue(state.complete(next, review: try review(capture, input: nextInput)))
        XCTAssertFalse(state.isLoading)
    }

    func testFailureCancellationAndAccessRetirementClearTextAndRejectLateSuccess() throws {
        let capture = try source()
        let readInput = try input(capture)
        let result = try review(capture, input: readInput)
        var state = PinkhaCollectedSourceReviewLoadState()
        let accepted = state.begin(readInput)
        XCTAssertTrue(state.complete(accepted, review: result))
        let failed = state.begin(readInput)
        XCTAssertNil(state.review)
        XCTAssertTrue(state.fail(failed, error: TorahAssociationRepositoryError.permissionDenied))
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .permissionDenied)
        XCTAssertNil(state.review)
        XCTAssertFalse(state.complete(failed, review: result))
        let cancelled = state.begin(readInput)
        XCTAssertTrue(state.fail(cancelled, error: nil))
        XCTAssertNil(state.error)
        XCTAssertNil(state.review)
        XCTAssertFalse(state.complete(cancelled, review: result))
        let pending = state.begin(readInput)
        state.discard(for: readInput, error: TorahAssociationRepositoryError.targetOutsideSpace)
        XCTAssertNil(state.review)
        XCTAssertFalse(state.isLoading)
        XCTAssertFalse(state.complete(pending, review: result))
        XCTAssertFalse(state.fail(pending, error: PinkhaResearchError.invalidScope))
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .targetOutsideSpace)
        state.discard()
        XCTAssertNil(state.input)
        XCTAssertNil(state.error)
        XCTAssertNil(state.review)
    }

    func testLongHebrewCaptureRetainsEveryByteWithoutTruncatingOrNormalizing() throws {
        let text = (0..<4096).map { "שורה \($0): בְּרֵאשִׁית e\u{0301} \u{00e9} 👨‍👩‍👧‍👦 📖\n" }.joined()
            + "סוף הקטע — exact ending"
        let capture = try source(text: text)
        let reopened = try JSONDecoder().decode(PinkhaCollectedSource.self, from: bytes(capture))
        let result = try review(reopened)
        let displayed = try XCTUnwrap(result.document.segments.first).text
        XCTAssertEqual(Data(displayed.utf8), Data(text.utf8))
        XCTAssertEqual(displayed.utf16.count, text.utf16.count)
        XCTAssertTrue(displayed.hasSuffix("סוף הקטע — exact ending"))
        XCTAssertEqual(result.document.segments.count, 1)
        XCTAssertEqual(try bytes(result.source), try bytes(capture))
    }

    private func set(_ value: Any, at path: [String], in object: inout [String: Any]) {
        precondition(!path.isEmpty)
        if path.count == 1 {
            object[path[0]] = value
        } else {
            var child = object[path[0]] as? [String: Any] ?? [:]
            set(value, at: Array(path.dropFirst()), in: &child)
            object[path[0]] = child
        }
    }
}
