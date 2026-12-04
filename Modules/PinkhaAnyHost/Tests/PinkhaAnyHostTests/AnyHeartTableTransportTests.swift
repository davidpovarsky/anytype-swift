import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

/// Synthetic closed carrier DATA only. No native command, protobuf event
/// delivery, signature, owner permission or Apple qualification is fabricated.
final class AnyHeartTableTransportTests: XCTestCase {
    func testLaterResultRefusalCannotEraseIndependentSuccessfulCommandEvent() throws {
        let fixture = try HeartTableTransportTestData()
        let retained = try fixture.retainedRequest()
        var packet = fixture.packet(action: .apply, exactInput: retained)
        packet["attemptState"] = "attempted-succeeded"
        packet["responseEventState"] = "included"
        let opaqueEvent = Data([8, 1, 18, 0])
        packet["responseEvent"] = opaqueEvent.base64EncodedString()
        packet["otherSessionsState"] = "attempted"
        packet["errors"] = [["stage": "operation", "code": "native-refused"]]
        // An invalid result component remains explicitly refused, not native null.
        packet["result"] = ["unknown-result-field": true]
        let raw = try HeartTableTransportTestData.encode(packet)
        let decoded = try fixture.decode(raw, action: .apply, exactInput: retained)
        guard case .refused(.invalidResult) = decoded.result else { return XCTFail("Result refusal must remain visible") }
        XCTAssertTrue(decoded.hasFreshSuccessfulCommandEvent)
        XCTAssertEqual(decoded.responseEventBytes, opaqueEvent)
        XCTAssertEqual(decoded.originalBytes, raw)
        XCTAssertEqual(decoded.otherSessionsState, .attempted)
        XCTAssertFalse(decoded.runtimeQualified)
        XCTAssertFalse(decoded.activated)
        let text = try XCTUnwrap(String(data: raw, encoding: .utf8))
        let duplicatedResult = text.replacingOccurrences(of: "\"unknown-result-field\":true",
            with: "\"unknown-result-field\":true,\"unknown-result-field\":true")
        XCTAssertNotEqual(text, duplicatedResult)
        let second = try fixture.decode(Data(duplicatedResult.utf8), action: .apply, exactInput: retained)
        guard case .refused(.invalidResult) = second.result else { return XCTFail("Nested result duplicates remain a component refusal") }
        XCTAssertEqual(second.responseEventBytes, opaqueEvent)
    }

    func testStatusAndFailedOrUncorrelatedApplyCannotOfferAnOriginEvent() throws {
        let fixture = try HeartTableTransportTestData()
        let retained = try fixture.retainedRequest()
        for action in [HeartTableAction.status, .discardCapture] {
            var packet = fixture.packet(action: action, exactInput: retained)
            packet["attemptState"] = "attempted-succeeded"
            packet["responseEventState"] = "included"
            packet["responseEvent"] = Data([8, 1]).base64EncodedString()
            XCTAssertThrowsError(try fixture.decode(HeartTableTransportTestData.encode(packet), action: action, exactInput: retained))
        }
        var packet = fixture.packet(action: .apply, exactInput: retained)
        packet["attemptState"] = "attempted-failed"
        packet["responseEventState"] = "included"
        packet["responseEvent"] = Data([8, 1]).base64EncodedString()
        XCTAssertThrowsError(try fixture.decode(HeartTableTransportTestData.encode(packet), action: .apply, exactInput: retained))
        packet["attemptState"] = "attempted-succeeded"
        packet["inputSHA256"] = String(repeating: "f", count: 64)
        XCTAssertThrowsError(try fixture.decode(HeartTableTransportTestData.encode(packet), action: .apply, exactInput: retained))
    }

    func testClosedDuplicateKeysErrorsAndBase64AreRefusedBeforeUse() throws {
        let fixture = try HeartTableTransportTestData()
        let raw = try HeartTableTransportTestData.encode(fixture.packet(action: .capture, exactInput: fixture.capture.originalBytes))
        let text = try XCTUnwrap(String(data: raw, encoding: .utf8))
        let duplicate = text.replacingOccurrences(of: "\"action\":\"capture\"", with: "\"action\":\"capture\",\"action\":\"capture\"")
        XCTAssertNotEqual(duplicate, text)
        XCTAssertThrowsError(try fixture.decode(Data(duplicate.utf8), action: .capture, exactInput: fixture.capture.originalBytes))
        var packet = fixture.packet(action: .capture, exactInput: fixture.capture.originalBytes)
        packet["errors"] = [["stage": "operation", "code": "native-refused"], ["stage": "operation", "code": "canceled"]]
        XCTAssertThrowsError(try fixture.decode(HeartTableTransportTestData.encode(packet), action: .capture, exactInput: fixture.capture.originalBytes))
        packet["errors"] = [["stage": "operation", "code": "arbitrary-dynamic-message"]]
        XCTAssertThrowsError(try fixture.decode(HeartTableTransportTestData.encode(packet), action: .capture, exactInput: fixture.capture.originalBytes))
        XCTAssertThrowsError(try HeartTableOperationID(UUID().uuidString))
        XCTAssertThrowsError(try HeartTableOperationID(String(repeating: "A", count: 64)))
        XCTAssertThrowsError(try HeartTableWire.base64("AQ==\n", maximum: 8, allowEmpty: false))
    }

    func testCapturedNativeRequestBytesAndScopeAreNeverReencoded() throws {
        let fixture = try HeartTableTransportTestData()
        let exact = Data(" \n".utf8) + (try fixture.retainedRequest()) + Data("\n ".utf8)
        let raw = try fixture.captureReply(retained: exact)
        let observation = try fixture.decode(raw, action: .capture, exactInput: fixture.capture.originalBytes)
        guard case .decoded(let result) = observation.result else { return XCTFail("Valid capture DATA expected") }
        XCTAssertEqual(result.retainedInput?.requestBytes, exact)
        XCTAssertEqual(result.requestSHA256, AnyContentDigest.sha256(exact))
        let foreign = try HeartTableScope(networkID: fixture.scope.networkID, accountID: fixture.scope.accountID,
            spaceID: "another-space", objectID: fixture.scope.objectID, tableID: fixture.scope.tableID)
        XCTAssertThrowsError(try HeartTableTransportObservation(originalBytes: raw, action: .capture,
            operationID: fixture.capture.operationID, exactInput: fixture.capture.originalBytes, expectedScope: foreign))
        XCTAssertFalse(observation.hasFreshSuccessfulCommandEvent)
    }
}

/// Pure DTO/retention fixtures, deliberately NOT an original native fixture.
/// Opaque comparison payloads are not installed or interpreted as Heart models.
struct HeartTableTransportTestData {
    let scope: HeartTableScope
    let capture: HeartTableCaptureInput
    init(operation: String = String(repeating: "a", count: 64), objectID: String = "fixture-object") throws {
        scope = try .init(networkID: "component-only-network", accountID: "fixture-account", spaceID: "fixture-space",
            objectID: objectID, tableID: "fixture-table")
        capture = try .init(operationID: HeartTableOperationID(operation), scope: scope, rowID: "fixture-row", isHeader: true)
    }
    func retainedRequest(models: Int = 1, modelBytes: Int = 16) throws -> Data {
        let opaque = Data(repeating: 8, count: modelBytes)
        let comparisons: [[String: Any]] = (0..<models).map { index in
            ["id": "opaque-fixture-\(index)", "parentID": "", "childrenIDs": [String](),
             "modelProto": opaque.base64EncodedString(), "modelSHA256": AnyContentDigest.sha256(opaque)]
        }
        return try Self.encode([
            "contract": "pinkha-heart-owned-table-row-header-v1", "operationID": capture.operationID.rawValue,
            "accountID": scope.accountID, "spaceID": scope.spaceID, "objectID": scope.objectID,
            "rootID": scope.objectID, "rootSHA256": String(repeating: "b", count: 64), "expectedHeadIDs": ["fixture-head"],
            "tableID": scope.tableID, "operation": ["kind": "set-existing-row-header", "rowID": capture.rowID, "isHeader": capture.isHeader],
            "knownModelComparisons": comparisons
        ])
    }
    func packet(action: HeartTableAction, exactInput: Data) -> [String: Any] {
        ["contract": "pinkha-heart-owned-table-row-header-transport-v1", "action": action.rawValue,
         "operationID": capture.operationID.rawValue, "inputSHA256": AnyContentDigest.sha256(exactInput),
         "attemptState": "not-attempted", "result": NSNull(), "responseEvent": NSNull(),
         "responseEventState": "none", "otherSessionsState": "not-attempted", "errors": [[String: String]](),
         "runtimeQualified": false, "activated": false]
    }
    func captureReply(retained: Data) throws -> Data {
        var value = packet(action: .capture, exactInput: capture.originalBytes)
        value["result"] = ["contract": "pinkha-heart-owned-table-row-header-result-v1", "state": "captured",
            "operationID": capture.operationID.rawValue, "requestSHA256": AnyContentDigest.sha256(retained),
            "retainedRequest": retained.base64EncodedString(), "signedRecord": NSNull(), "currentEffect": NSNull(),
            "historyCompatibilityVerified": false, "matchedRecordEffectVerified": false, "verifiedACK": false,
            "nativeOwnerAuthorized": true, "runtimeQualified": false, "activated": false]
        return try Self.encode(value)
    }
    func decode(_ raw: Data, action: HeartTableAction, exactInput: Data) throws -> HeartTableTransportObservation {
        try .init(originalBytes: raw, action: action, operationID: capture.operationID,
            exactInput: exactInput, expectedScope: scope)
    }
    static func encode(_ value: [String: Any]) throws -> Data {
        try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .withoutEscapingSlashes])
    }
}
