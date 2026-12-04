import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

#if DEBUG && canImport(Darwin)
/// Actual protected backend/ledger component tests with synthetic carrier DATA.
/// They issue no native call and establish no session, signature, event delivery,
/// Apple artifact, or full editor acceptance. All authored methods are NOT_RUN.
@MainActor
final class AnyHeartTableIntentOutboxTests: XCTestCase {
    func testLegacyScopeAndRecordBytesStayExactBesideExplicitHeartScope() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let workspace = try AnyTorahWorkspace(accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
            let legacy = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
                networkID: fixture.scope.networkID, parent: parent)
            let request: AnyJSON = .object(["ObjectID": .string("legacy-object"), "DraftText": .string("original")])
            try legacy.reserve(objectID: "legacy-object", operationID: fixture.capture.operationID.rawValue, kind: "keyboard", request: request)
            let legacyScope = try HeartTableTransportTestData.encode([
                "networkID": fixture.scope.networkID,
                "workspace": ["accountID": fixture.scope.accountID, "spaceID": fixture.scope.spaceID]
            ])
            let directory = parent.appendingPathComponent("AnyStructuralEditingV1")
                .appendingPathComponent(AnyContentDigest.sha256(legacyScope))
            let expected = try HeartTableTransportTestData.encode([
                "version": 1, "sequence": 1, "previousSHA256": "",
                "entry": ["objectID": "legacy-object", "operationID": fixture.capture.operationID.rawValue,
                    "kind": "keyboard", "request": ["ObjectID": "legacy-object", "DraftText": "original"],
                    "inputs": [String: String](), "observations": [String](), "state": "captured"]
            ])
            XCTAssertEqual(try Data(contentsOf: directory.appendingPathComponent("workspace.json")), legacyScope)
            XCTAssertEqual(try Data(contentsOf: directory.appendingPathComponent("000001.json")), expected)
            let heart = try open(parent, fixture)
            try heart.capture(fixture.capture)
            let heartDirectory = try scopeDirectory(parent, fixture)
            XCTAssertNotEqual(heartDirectory, directory)
            XCTAssertEqual(try Data(contentsOf: directory.appendingPathComponent("000001.json")), expected)
            XCTAssertEqual(try heart.unresolved().first?.scope, fixture.scope)
            withExtendedLifetime((legacy, heart)) {}
        }
    }

    func testReopenRetainsExactFirstRequestAndAllowsStatusWithoutApplyReplay() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let request = Data(" \n".utf8) + (try fixture.retainedRequest()) + Data("\n".utf8)
            var outbox: AnyHeartTableIntentOutbox? = try open(parent, fixture)
            try retainCapture(try XCTUnwrap(outbox), fixture, request: request)
            let apply = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request)
            try XCTUnwrap(outbox).beginDispatch(apply)
            let originalPrefix = try checkpoint(parent, fixture)
            weak var prior = outbox
            outbox = nil
            XCTAssertNil(prior, "Component reopen releases the actual protected file owner")
            outbox = try open(parent, fixture)
            XCTAssertEqual(try XCTUnwrap(outbox).retainedInput(fixture.capture.operationID).requestBytes, request)
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request))
            XCTAssertEqual(try checkpoint(parent, fixture), originalPrefix)
            let status = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .status, exactInput: request)
            try XCTUnwrap(outbox).beginDispatch(status)
            try XCTUnwrap(outbox).retainNoResponse(status, reason: .nativeReturnedWithoutPacket)
            let after = try checkpoint(parent, fixture)
            for (name, bytes) in originalPrefix { XCTAssertEqual(after[name], bytes) }
            XCTAssertEqual(try XCTUnwrap(outbox).retainedInput(fixture.capture.operationID).requestBytes, request)
            XCTAssertTrue(try XCTUnwrap(outbox).unresolved().first?.nativeOutcomeMustBeRead == true)
            XCTAssertThrowsError(try XCTUnwrap(outbox).beginDispatch(apply), "A prior-process ticket is not reusable")
            outbox = nil
        }
    }

    func testCompleteReplyReservationRefusesLargeCaptureBeforeApplyAttempt() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            // Largest original comparison aggregate, still within the closed
            // request/capture DATA bounds. It leaves too little physical headroom
            // for a complete R4 Apply reply; no limit is raised or truncated.
            let request = try fixture.retainedRequest(models: 16, modelBytes: 256 << 10)
            let outbox = try open(parent, fixture)
            try retainCapture(outbox, fixture, request: request)
            let before = try checkpoint(parent, fixture)
            XCTAssertThrowsError(try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request)) {
                XCTAssertEqual($0 as? HeartTableOutboxError, .full)
            }
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            XCTAssertEqual(try outbox.retainedInput(fixture.capture.operationID).requestBytes, request)
            XCTAssertFalse(try outbox.unresolved().isEmpty, "Predictable refusal must not poison or erase the capture")
            for bytes in before.values { XCTAssertLessThanOrEqual(bytes.count, 1 << 20) }
            XCTAssertLessThanOrEqual(before.values.reduce(0) { $0 + $1.count }, 32 << 20)
            withExtendedLifetime(outbox) {}
        }
    }

    func testExplicitNotDispatchedCaptureRetryRetainsAuditAndRefusesUncertainty() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            var outbox: AnyHeartTableIntentOutbox? = try open(parent, fixture)
            try XCTUnwrap(outbox).capture(fixture.capture)
            let first = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID,
                action: .capture, exactInput: fixture.capture.originalBytes)
            // The real ledger permits this reason ONLY while still reserved.
            try XCTUnwrap(outbox).retainNoResponse(first, reason: .notDispatched)
            let prefix = try checkpoint(parent, fixture)
            outbox = nil
            outbox = try open(parent, fixture)
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID,
                action: .capture, exactInput: fixture.capture.originalBytes), "Ordinary dispatch never retries implicitly")
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveNotDispatchedCaptureRetry(operationID: fixture.capture.operationID,
                exactInput: fixture.capture.originalBytes + Data(" ".utf8)))
            XCTAssertEqual(try checkpoint(parent, fixture), prefix)
            let retry = try XCTUnwrap(outbox).reserveNotDispatchedCaptureRetry(operationID: fixture.capture.operationID,
                exactInput: fixture.capture.originalBytes)
            XCTAssertEqual(retry.operationID, first.operationID)
            let reserved = try checkpoint(parent, fixture)
            XCTAssertGreaterThan(reserved.values.reduce(0) { $0 + $1.count }, prefix.values.reduce(0) { $0 + $1.count })
            for (name, bytes) in prefix { XCTAssertEqual(reserved[name], bytes) }
            try XCTUnwrap(outbox).beginDispatch(retry)
            XCTAssertThrowsError(try XCTUnwrap(outbox).retainNoResponse(retry, reason: .notDispatched),
                "An admitted native interval cannot be relabeled as never dispatched")
            let request = try fixture.retainedRequest()
            try XCTUnwrap(outbox).retainResponse(retry, originalBytes: fixture.captureReply(retained: request))
            try XCTUnwrap(outbox).withholdOriginOffer(retry, reason: .noEligibleEvent)
            XCTAssertEqual(try XCTUnwrap(outbox).retainedInput(fixture.capture.operationID).requestBytes, request)

            let unknown = try HeartTableTransportTestData(operation: String(repeating: "c", count: 64), objectID: "unknown-capture-object")
            try XCTUnwrap(outbox).capture(unknown.capture)
            let attempted = try XCTUnwrap(outbox).reserveDispatch(operationID: unknown.capture.operationID,
                action: .capture, exactInput: unknown.capture.originalBytes)
            try XCTUnwrap(outbox).beginDispatch(attempted)
            try XCTUnwrap(outbox).retainNoResponse(attempted, reason: .nativeReturnedWithoutPacket)
            let uncertain = try checkpoint(parent, fixture)
            outbox = nil
            outbox = try open(parent, fixture)
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveNotDispatchedCaptureRetry(operationID: unknown.capture.operationID,
                exactInput: unknown.capture.originalBytes))
            XCTAssertEqual(try checkpoint(parent, fixture), uncertain)
            let retained = try XCTUnwrap(try XCTUnwrap(outbox).unresolved().first { $0.operationID == unknown.capture.operationID })
            XCTAssertFalse(retained.nativeRequestAvailable)
            XCTAssertTrue(retained.nativeOutcomeMustBeRead)
            outbox = nil
        }
    }

    func testCaptureInputRecoveryReadPreservesExactBytesAndPhysicalCheckpoint() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let outbox = try open(parent, fixture)
            try outbox.capture(fixture.capture)
            let first = try outbox.reserveDispatch(operationID: fixture.capture.operationID,
                action: .capture, exactInput: fixture.capture.originalBytes)
            try outbox.retainNoResponse(first, reason: .notDispatched)
            let before = try checkpoint(parent, fixture)
            let exact = try outbox.captureInput(fixture.capture.operationID)
            XCTAssertEqual(exact.originalBytes, fixture.capture.originalBytes)
            XCTAssertEqual(exact.operationID, fixture.capture.operationID)
            XCTAssertEqual(exact.scope, fixture.capture.scope)
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            XCTAssertThrowsError(try outbox.captureInput(HeartTableOperationID(String(repeating: "f", count: 64))))
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            XCTAssertFalse(try outbox.unresolved().first?.nativeRequestAvailable ?? true,
                "Reading local selection DATA does not manufacture retained native input")
            withExtendedLifetime(outbox) {}
        }
    }

    func testChunkedRawReplyAndOfferMarkerSurviveWithoutASecondOffer() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let request = try fixture.retainedRequest()
            var outbox: AnyHeartTableIntentOutbox? = try open(parent, fixture)
            try retainCapture(try XCTUnwrap(outbox), fixture, request: request)
            let ticket = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request)
            try XCTUnwrap(outbox).beginDispatch(ticket)
            var packet = fixture.packet(action: .apply, exactInput: request)
            packet["attemptState"] = "attempted-succeeded"
            packet["responseEventState"] = "included"
            packet["responseEvent"] = Data(repeating: 8, count: 768 << 10).base64EncodedString()
            let raw = try HeartTableTransportTestData.encode(packet)
            XCTAssertGreaterThan(raw.count, 1 << 20)
            try XCTUnwrap(outbox).retainResponse(ticket, originalBytes: raw)
            XCTAssertEqual(try XCTUnwrap(outbox).observation(ticket).originalBytes, raw)
            try XCTUnwrap(outbox).beginOriginOffer(ticket, responseSHA256: AnyContentDigest.sha256(raw))
            let before = try checkpoint(parent, fixture)
            XCTAssertThrowsError(try XCTUnwrap(outbox).beginOriginOffer(ticket, responseSHA256: AnyContentDigest.sha256(raw)))
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            weak var prior = outbox
            outbox = nil
            XCTAssertNil(prior)
            outbox = try open(parent, fixture)
            XCTAssertEqual(try XCTUnwrap(outbox).unresolved().first?.originOfferState, "indeterminate-after-start")
            XCTAssertThrowsError(try XCTUnwrap(outbox).beginOriginOffer(ticket, responseSHA256: AnyContentDigest.sha256(raw)))
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            for bytes in before.values { XCTAssertLessThanOrEqual(bytes.count, 1 << 20) }
            outbox = nil
        }
    }

    func testFirstCachedReadRefusesReplacedProtectedOwner() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let request = try fixture.retainedRequest()
            let first = try open(parent, fixture)
            try retainCapture(first, fixture, request: request)
            let directory = try scopeDirectory(parent, fixture)
            try FileManager.default.removeItem(at: directory.appendingPathComponent("owner.lock"))
            let successor = try open(parent, fixture)
            let before = try checkpoint(parent, fixture)
            XCTAssertThrowsError(try first.retainedInput(fixture.capture.operationID))
            XCTAssertThrowsError(try first.unresolved(), "The failed original owner stays poisoned")
            XCTAssertEqual(try successor.retainedInput(fixture.capture.operationID).requestBytes, request)
            XCTAssertEqual(try checkpoint(parent, fixture), before)
            withExtendedLifetime((first, successor)) {}
        }
    }

    func testPhysicalWriteFailureRetainsPrefixAndPoisonsWithoutRollback() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let outbox = try open(parent, fixture)
            try outbox.capture(fixture.capture)
            let ticket = try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .capture,
                exactInput: fixture.capture.originalBytes)
            try outbox.beginDispatch(ticket)
            let originalPrefix = try checkpoint(parent, fixture)
            let collision = try scopeDirectory(parent, fixture).appendingPathComponent("000004.json")
            let retainedFault = Data("component-only-create-collision".utf8)
            try retainedFault.write(to: collision, options: .withoutOverwriting)
            let reply = try fixture.captureReply(retained: fixture.retainedRequest())
            XCTAssertThrowsError(try outbox.retainResponse(ticket, originalBytes: reply))
            XCTAssertThrowsError(try outbox.retainNoResponse(ticket, reason: .nativeReturnedWithoutPacket))
            XCTAssertThrowsError(try outbox.unresolved())
            let after = try checkpoint(parent, fixture)
            for (name, bytes) in originalPrefix { XCTAssertEqual(after[name], bytes) }
            XCTAssertEqual(try Data(contentsOf: collision), retainedFault, "No overwrite or rollback of the failed row")
            withExtendedLifetime(outbox) {}
        }
    }

    private func open(_ parent: URL, _ fixture: HeartTableTransportTestData) throws -> AnyHeartTableIntentOutbox {
        try .openForTesting(scope: storageScope(fixture), parent: parent)
    }
    private func storageScope(_ fixture: HeartTableTransportTestData) throws -> HeartTableStorageScope {
        try .init(networkID: fixture.scope.networkID, accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
    }
    private func scopeDirectory(_ parent: URL, _ fixture: HeartTableTransportTestData) throws -> URL {
        let bytes = try HeartTableStorageEnvelope(scope: storageScope(fixture)).bytes()
        return parent.appendingPathComponent("AnyStructuralEditingV1").appendingPathComponent(AnyContentDigest.sha256(bytes))
    }
    private func checkpoint(_ parent: URL, _ fixture: HeartTableTransportTestData) throws -> [String: Data] {
        let directory = try scopeDirectory(parent, fixture)
        let files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        return try Dictionary(uniqueKeysWithValues: files.filter { $0.pathExtension == "json" }.map {
            ($0.lastPathComponent, try Data(contentsOf: $0))
        })
    }
    private func retainCapture(_ outbox: AnyHeartTableIntentOutbox, _ fixture: HeartTableTransportTestData, request: Data) throws {
        try outbox.capture(fixture.capture)
        let ticket = try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .capture,
            exactInput: fixture.capture.originalBytes)
        try outbox.beginDispatch(ticket)
        try outbox.retainResponse(ticket, originalBytes: fixture.captureReply(retained: request))
        try outbox.withholdOriginOffer(ticket, reason: .noEligibleEvent)
        XCTAssertEqual(try outbox.retainedInput(fixture.capture.operationID).requestBytes, request)
    }
    private func withParent(_ body: (URL) throws -> Void) throws {
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("heart-outbox-component-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        var completed = false
        defer {
            if completed && testRun?.failureCount == 0 { try? FileManager.default.removeItem(at: parent) }
            else { print("Heart component evidence retained: " + parent.path) }
        }
        try body(parent); completed = true
    }
}
#endif
