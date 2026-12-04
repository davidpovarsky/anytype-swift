import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

/// Closed-carrier component DATA only. No native token, capture, signed result,
/// generator or Apple artifact is created. These three methods are NOT_RUN.
final class AnyHeartTableCaptureRecoveryTests: XCTestCase {
    func testAvailableRecoveryPreservesExactRequestButOnlyDiscardAndStatusAuthority() throws {
        let fixture = try HeartTableTransportTestData()
        let request = Data(" \n".utf8) + (try fixture.retainedRequest()) + Data("\n".utf8)
        let raw = try HeartCaptureRecoveryTestData.reply(fixture, request: request)
        let value = try HeartTableCaptureRecoveryObservation(originalBytes: raw, captureInput: fixture.capture)
        XCTAssertEqual(value.originalBytes, raw)
        XCTAssertEqual(value.operationID, fixture.capture.operationID)
        XCTAssertEqual(value.state, .availableForDiscard)
        XCTAssertFalse(value.applyEligible)
        XCTAssertFalse(value.verifiedACK)
        let input = try XCTUnwrap(value.inputForDiscardOrStatus)
        XCTAssertEqual(input.requestBytes, request)
        XCTAssertEqual(input.requestSHA256, AnyContentDigest.sha256(request))
        XCTAssertEqual(input.scope, fixture.scope)
        XCTAssertEqual(input.authority, "discard-and-status-only")
        XCTAssertEqual(input.rowID, fixture.capture.rowID)
        XCTAssertEqual(input.isHeader, fixture.capture.isHeader)
    }

    func testAbsentAndPendingRecoveryRequireNullRequestAndNoAuthorityPromotion() throws {
        let fixture = try HeartTableTransportTestData()
        for state in [HeartTableCaptureRecoveryState.unavailable, .pending] {
            var packet = HeartCaptureRecoveryTestData.packet(fixture, state: state)
            let raw = try HeartTableTransportTestData.encode(packet)
            let value = try HeartTableCaptureRecoveryObservation(originalBytes: raw, captureInput: fixture.capture)
            XCTAssertEqual(value.state, state)
            XCTAssertNil(value.inputForDiscardOrStatus)
            XCTAssertFalse(value.applyEligible)
            for field in ["applyEligible", "nativeMutationAttempted", "responseEventAvailable", "otherSessionsOffered",
                          "verifiedACK", "runtimeQualified", "activated"] {
                var bad = packet; bad[field] = true
                XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(
                    originalBytes: HeartTableTransportTestData.encode(bad), captureInput: fixture.capture))
            }
            packet["retainedRequest"] = ""
            XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(
                originalBytes: HeartTableTransportTestData.encode(packet), captureInput: fixture.capture))
        }
    }

    func testRecoveryRejectsCorrelationCanonicalWireAndClosedShapeViolations() throws {
        let fixture = try HeartTableTransportTestData()
        let request = try fixture.retainedRequest()
        let raw = try HeartCaptureRecoveryTestData.reply(fixture, request: request)
        let mutations: [(String, Any)] = [
            ("contract", "pinkha-heart-owned-table-row-header-transport-v1"),
            ("capability", "other-retrieval"), ("action", "capture"), ("authority", "apply"),
            ("operationID", String(repeating: "c", count: 64)), ("captureInputSHA256", String(repeating: "0", count: 64)),
            ("requestSHA256", String(repeating: "0", count: 64)), ("nativeOwnerAuthorized", false),
            ("retainedRequest", request.base64EncodedString() + "\n"), ("unrecognized", false)
        ]
        for (key, value) in mutations {
            var packet = try XCTUnwrap(JSONSerialization.jsonObject(with: raw) as? [String: Any]); packet[key] = value
            XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(
                originalBytes: HeartTableTransportTestData.encode(packet), captureInput: fixture.capture), key)
        }
        let text = try XCTUnwrap(String(data: raw, encoding: .utf8))
        let duplicate = "{\"applyEligible\":false," + String(text.dropFirst())
        XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(originalBytes: Data(duplicate.utf8), captureInput: fixture.capture))
        let numericBool = text.replacingOccurrences(of: "\"applyEligible\":false", with: "\"applyEligible\":0")
        XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(originalBytes: Data(numericBool.utf8), captureInput: fixture.capture))
        let encoded = request.base64EncodedString()
        let escaped = "\\u" + String(format: "%04x", Int(try XCTUnwrap(encoded.utf8.first))) + String(encoded.dropFirst())
        let noncanonical = text.replacingOccurrences(of: "\"retainedRequest\":\"" + encoded + "\"",
            with: "\"retainedRequest\":\"" + escaped + "\"")
        XCTAssertNotEqual(noncanonical, text)
        XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(originalBytes: Data(noncanonical.utf8), captureInput: fixture.capture))
        let other = try HeartTableTransportTestData(objectID: "different-original-object")
        XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(originalBytes: raw, captureInput: other.capture))
        XCTAssertThrowsError(try HeartTableCaptureRecoveryObservation(
            originalBytes: fixture.captureReply(retained: request), captureInput: fixture.capture), "The writer carrier is a different closed family")
    }
}

/// Shared synthetic carrier DATA used by the existing protected-backend tests.
/// No fixture value is presented as original native execution or authority.
enum HeartCaptureRecoveryTestData {
    static func packet(_ fixture: HeartTableTransportTestData, state: HeartTableCaptureRecoveryState) -> [String: Any] {
        ["contract": "pinkha-heart-owned-table-row-header-recovery-transport-v1",
         "capability": "pinkha-heart-owned-table-row-header-retrieval-v1", "action": "retrieve-capture-for-discard",
         "state": state.rawValue, "operationID": fixture.capture.operationID.rawValue,
         "captureInputSHA256": AnyContentDigest.sha256(fixture.capture.originalBytes), "authority": "discard-and-status-only",
         "retainedRequest": NSNull(), "requestSHA256": "", "nativeOwnerAuthorized": true,
         "applyEligible": false, "nativeMutationAttempted": false, "responseEventAvailable": false,
         "otherSessionsOffered": false, "verifiedACK": false, "runtimeQualified": false, "activated": false]
    }
    static func reply(_ fixture: HeartTableTransportTestData, request: Data) throws -> Data {
        var value = packet(fixture, state: .availableForDiscard)
        value["retainedRequest"] = request.base64EncodedString(); value["requestSHA256"] = AnyContentDigest.sha256(request)
        return try HeartTableTransportTestData.encode(value)
    }
    static func discardReply(_ fixture: HeartTableTransportTestData, request: Data) throws -> Data {
        var value = fixture.packet(action: .discardCapture, exactInput: request)
        value["result"] = ["contract": "pinkha-heart-owned-table-row-header-result-v1", "state": "capture-discarded",
            "operationID": fixture.capture.operationID.rawValue, "requestSHA256": AnyContentDigest.sha256(request),
            "retainedRequest": NSNull(), "signedRecord": NSNull(), "currentEffect": NSNull(),
            "historyCompatibilityVerified": false, "matchedRecordEffectVerified": false, "verifiedACK": false,
            "nativeOwnerAuthorized": true, "runtimeQualified": false, "activated": false]
        return try HeartTableTransportTestData.encode(value)
    }
    static func pad(_ bytes: Data, to count: Int) throws -> Data {
        guard bytes.count <= count else { throw HeartTableDataError.invalidShape }
        return bytes + Data(repeating: 32, count: count - bytes.count)
    }
}
