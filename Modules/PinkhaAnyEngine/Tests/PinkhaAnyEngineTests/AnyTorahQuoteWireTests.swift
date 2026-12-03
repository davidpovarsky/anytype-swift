import Foundation
import XCTest
import PinkhaAnyEngine

/// Consumer DATA tests. Valid native reads come only from the separately
/// qualified, hash-pinned native export. Local source-wrapper inputs and all
/// deliberate edits below are synthetic DATA, never signed/native authority.
final class AnyTorahQuoteWireTests: XCTestCase {
    func testExactSourceVariantsPreserveUTF8AndOpaqueBytes() throws {
        let corpus = try NativeTorahVectorCorpus()
        let capture = try corpus.value("capture")
        let originalSource = try AnyTorahQuoteSourceCapture(native: XCTUnwrap(capture["Compound"]?["Source"]))
        let actualRead = try AnyTorahQuoteNativeRead(native: corpus.value("read"))
        XCTAssertEqual(try XCTUnwrap(actualRead.effects.first).source, originalSource)
        XCTAssertNil(originalSource.annotation, "A quote-only reference must not acquire an annotation UUID")

        // These are explicit wrapper-constructor DATA, not an Otzaria/Pinkha
        // parser fixture or a claim that these sources exist in a corpus.
        let provider = "מקור/e\u{0301}/provider"
        let carrier = Data("{\"original\":\"שָׁ/🧭/e\\u0301\",\"future\":99}".utf8)
        let anchor = Data([0, 255, 7, 0, 128])
        let revision = Data("{\"catalog\":\"e\u{0301}\",\"data\":\"opaque/7\"}".utf8)
        let envelope = Data([0, 255, 128, 65, 0, 1])
        let aliases = Data("{\"originalAlias\":\"שָׁ/e\u{0301}\"}".utf8)
        let cloudRecord = Data([19, 0, 255, 32])
        let annotation = try AnyTorahQuoteAnnotationCapture(
            identityNamespace: "annotation/test/e\u{0301}",
            annotationUUID: "00112233-4455-6677-8899-AABBCCDDEEFF",
            originalEnvelope: envelope, originalAliases: aliases, originalCloudKitRecord: cloudRecord)
        let encodings: [AnyTorahQuoteSourceEncoding] = [
            .pinkhaSourceQuotePayload, .otzariaTextLocator, .otzariaActionTextRef
        ]
        for encoding in encodings {
            let value = try AnyTorahQuoteSourceCapture(providerID: provider, encoding: encoding,
                originalCarrier: carrier, originalAnchorCapture: anchor,
                originalProviderRevision: revision, annotation: annotation)
            let reopened = try AnyTorahQuoteSourceCapture(native: JSONDecoder().decode(
                AnyJSON.self, from: JSONEncoder().encode(value.nativeJSON)))
            XCTAssertEqual(reopened, value)
            XCTAssertEqual(Data(reopened.providerID.utf8), Data(provider.utf8))
            XCTAssertEqual(reopened.originalCarrier, carrier)
            XCTAssertEqual(reopened.originalAnchorCapture, anchor)
            XCTAssertEqual(reopened.originalProviderRevision, revision)
            XCTAssertEqual(reopened.annotation?.originalEnvelope, envelope)
            XCTAssertEqual(reopened.annotation?.originalAliases, aliases)
            XCTAssertEqual(reopened.annotation?.originalCloudKitRecord, cloudRecord)
            XCTAssertEqual(reopened.annotation?.annotationUUID, "00112233-4455-6677-8899-AABBCCDDEEFF")
            let composed = try AnyTorahQuoteSourceCapture(providerID: "מקור/é/provider", encoding: encoding,
                originalCarrier: carrier, originalAnchorCapture: anchor,
                originalProviderRevision: revision, annotation: annotation)
            XCTAssertNotEqual(value, composed, "Swift canonical equivalence must not replace exact source identity bytes")
            let quoteOnly = try AnyTorahQuoteSourceCapture(providerID: provider, encoding: encoding,
                originalCarrier: carrier)
            XCTAssertNil(try AnyTorahQuoteSourceCapture(native: quoteOnly.nativeJSON).annotation)
        }

        // A future encoding is retained as unsupported DATA, not silently
        // coerced into a known source format or a canonical association.
        let future = try AnyTorahQuoteSourceCapture(native: torahVectorReplacing(
            originalSource.nativeJSON, "Encoding", with: .string("future.source.v9")))
        XCTAssertNil(future.knownEncoding)
        XCTAssertEqual(future.originalCarrier, originalSource.originalCarrier)
        XCTAssertEqual(future.originalAnchorCapture, originalSource.originalAnchorCapture)

        let maximumCarrier = AnyTorahQuoteContract.maximumSourceBytes - provider.utf8.count
        _ = try AnyTorahQuoteSourceCapture(providerID: provider, encoding: .otzariaActionTextRef,
            originalCarrier: Data(repeating: 65, count: maximumCarrier))
        XCTAssertThrowsError(try AnyTorahQuoteSourceCapture(providerID: provider, encoding: .otzariaActionTextRef,
            originalCarrier: Data(repeating: 65, count: maximumCarrier + 1))) {
            XCTAssertEqual($0 as? AnyTorahQuoteError, .sourceLimit)
        }
        XCTAssertThrowsError(try AnyTorahQuoteSourceCapture(providerID: "bad\0identity", encoding: .otzariaTextLocator,
            originalCarrier: carrier))
        XCTAssertThrowsError(try AnyTorahQuoteAnnotationCapture(identityNamespace: "test", annotationUUID: "not-a-uuid",
            originalEnvelope: envelope))
        for invalidBase64 in ["Zg", "Zg==\n", "not base64"] {
            XCTAssertThrowsError(try AnyTorahQuoteSourceCapture(native: torahVectorReplacing(
                originalSource.nativeJSON, "OriginalCarrier", with: .string(invalidBase64))))
        }
        XCTAssertThrowsError(try AnyTorahQuoteSourceCapture(native: torahVectorReplacing(
            originalSource.nativeJSON, "unrecognizedOuterField", with: .bool(true))))
    }

    func testCompleteNativeEffectsRetainVariantsAndRejectBrokenClosure() throws {
        let corpus = try NativeTorahVectorCorpus()
        let single = try AnyTorahQuoteNativeRead(native: corpus.value("read"))
        let collisionValue = try corpus.value("collisionRead")
        let collision = try AnyTorahQuoteNativeRead(native: collisionValue)
        let capturedOperation = try corpus.value("capture")["Binding"]?.requireString("OperationID")
        XCTAssertEqual(single.effects.count, 1)
        XCTAssertEqual(collision.effects.count, 3, "The genuine export must include all three signed operation candidates")
        XCTAssertEqual(Set(collision.effects.map { Data($0.operationID.utf8) }), [Data(try XCTUnwrap(capturedOperation).utf8)])
        XCTAssertEqual(Set(collision.effects.map(\.inputSHA256)).count, 2,
            "The native collision includes both duplicate intent and different intent, not three unrelated operations")
        XCTAssertEqual(Set(collision.effects.map { Data($0.changeID.utf8) }).count, 3)
        for effect in collision.effects {
            XCTAssertEqual(effect.currentOutcome.status, .conflict)
            XCTAssertEqual(effect.currentTargetState, .notApplied)
            XCTAssertEqual(effect.birthOrdinal, 0)
            XCTAssertEqual(AnyContentDigest.sha256(effect.sourceCaptureBytes), effect.sourceSHA256)
            XCTAssertEqual(effect.sourceCaptureBytes, try torahVectorBytes(effect.original["SourceCaptureBytes"]))
            XCTAssertEqual(try AnyTorahQuoteSourceCapture(native: JSONDecoder().decode(
                AnyJSON.self, from: effect.sourceCaptureBytes)), effect.source)
            XCTAssertEqual(Data(effect.currentOutcome.changeID.utf8), Data(effect.changeID.utf8))
        }

        XCTAssertThrowsError(try AnyTorahQuoteNativeRead(native: torahVectorReplacing(
            collisionValue, "CompleteOperationClosureVerified", with: .bool(false))))
        XCTAssertThrowsError(try AnyTorahQuoteNativeRead(native: torahVectorReplacing(
            collisionValue, "unrecognizedOuterField", with: .bool(true))))
        let originals = try XCTUnwrap(collisionValue["Effects"]?.array)
        XCTAssertThrowsError(try AnyTorahQuoteNativeRead(native: torahVectorReplacing(
            collisionValue, "Effects", with: .array(originals + [try XCTUnwrap(originals.first)]))))

        let first = try XCTUnwrap(originals.first)
        let source = try XCTUnwrap(first["Source"])
        let outcome = try XCTUnwrap(first["CurrentOutcome"])
        let wrongSources: [AnyJSON] = [
            try torahVectorReplacing(first, "SourceSHA256", with: .string(String(repeating: "0", count: 64))),
            try torahVectorReplacing(first, "SourceCaptureBytes", with: .string(Data("{}".utf8).base64EncodedString())),
            try torahVectorReplacing(first, "Source", with: torahVectorReplacing(source, "ProviderID", with: .string("synthetic-different-provider"))),
            try torahVectorReplacing(first, "QuoteDirection", with: .string("rtl")),
            try torahVectorReplacing(first, "QuoteUTF8", with: .string(Data([255]).base64EncodedString())),
            try torahVectorReplacing(first, "CurrentOutcome", with: torahVectorReplacing(outcome,
                "ChangeID", with: .string(collision.effects[1].changeID)))
        ]
        // These malformed DATA copies deliberately fail the consumer parser;
        // none is exported, signed, sent to native, or called a native receipt.
        for invalid in wrongSources {
            XCTAssertThrowsError(try AnyTorahQuoteNativeRead(native: torahVectorReplacing(
                collisionValue, "Effects", with: .array([invalid] + Array(originals.dropFirst())))))
        }
    }
}
