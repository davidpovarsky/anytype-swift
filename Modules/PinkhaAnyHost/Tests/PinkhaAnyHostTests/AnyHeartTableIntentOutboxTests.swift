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

    // Recovery-only additions. The nine earlier methods/helpers remain exact;
    // these five production-core component methods are also NOT_RUN.
    func testRecoverableCaptureReservesLossLookupAndDiscardBeforeDispatch() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let outbox = try open(parent, fixture)
            let capture = try outbox.reserveRecoverableCapture(fixture.capture)
            let beforeOther = try checkpoint(parent, fixture)
            let other = try HeartTableTransportTestData(operation: String(repeating: "c", count: 64), objectID: "other-original-object")
            XCTAssertThrowsError(try outbox.reserveRecoverableCapture(other.capture)) {
                XCTAssertEqual($0 as? HeartTableOutboxError, .full)
            }
            XCTAssertEqual(try checkpoint(parent, fixture), beforeOther,
                "Even the second local capture row must wait for its complete continuation forecast")
            try outbox.beginDispatch(capture)
            // Full bounded but invalid synthetic packet: retention cannot infer
            // whether the original native capture exists from malformed DATA.
            let firstBytes = Data(repeating: 32, count: HeartTableWriterLimits.captureOrStatusReply)
            try outbox.retainResponse(capture, originalBytes: firstBytes)
            XCTAssertThrowsError(try outbox.observation(capture))
            try outbox.withholdOriginOffer(capture, reason: .invalidEnvelope)
            let firstPrefix = try checkpoint(parent, fixture)
            let request = try fixture.retainedRequest(models: 16, modelBytes: 256 << 10)
            let lookup = try outbox.reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes)
            try outbox.beginCaptureRecovery(lookup)
            let recovered = try HeartCaptureRecoveryTestData.pad(
                HeartCaptureRecoveryTestData.reply(fixture, request: request), to: HeartTableCaptureRecoveryLimits.maximumReply)
            try outbox.retainResponse(lookup, originalBytes: recovered)
            XCTAssertEqual(try outbox.captureRecoveryObservation(lookup).inputForDiscardOrStatus?.requestBytes, request)
            try outbox.finishCaptureRecovery(lookup)
            let discard = try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .discardCapture, exactInput: request)
            try outbox.beginDispatch(discard)
            let reply = try HeartCaptureRecoveryTestData.discardReply(fixture, request: request)
            XCTAssertLessThanOrEqual(reply.count, 1_316)
            try outbox.retainResponse(discard, originalBytes: reply)
            guard case .decoded(let result) = try outbox.observation(discard).result else { return XCTFail("Expected closed discard DATA") }
            XCTAssertEqual(result.state, "capture-discarded"); XCTAssertFalse(result.verifiedACK)
            try outbox.withholdOriginOffer(discard, reason: .noEligibleEvent)
            XCTAssertTrue(try outbox.unresolved().isEmpty)
            let final = try checkpoint(parent, fixture)
            for (name, bytes) in firstPrefix { XCTAssertEqual(final[name], bytes) }
            XCTAssertLessThanOrEqual(final.values.reduce(0) { $0 + $1.count }, 32 << 20)
            for bytes in final.values { XCTAssertLessThanOrEqual(bytes.count, 1 << 20) }
            XCTAssertLessThanOrEqual(final.count, 58, "57 bounded operation rows plus the original scope row")
            withExtendedLifetime(outbox) {}
        }
    }

    func testRecoveryReopenPreservesFirstBytesAndStatusNeverEnablesApply() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let request = Data(" \n".utf8) + (try fixture.retainedRequest()) + Data("\n".utf8)
            var outbox: AnyHeartTableIntentOutbox? = try open(parent, fixture)
            let capture = try XCTUnwrap(outbox).reserveRecoverableCapture(fixture.capture)
            try XCTUnwrap(outbox).beginDispatch(capture)
            try XCTUnwrap(outbox).retainNoResponse(capture, reason: .nativeReturnedWithoutPacket)
            let first = try checkpoint(parent, fixture)
            outbox = nil; outbox = try open(parent, fixture)
            let lookup = try XCTUnwrap(outbox).reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes)
            try XCTUnwrap(outbox).beginCaptureRecovery(lookup)
            let raw = try HeartCaptureRecoveryTestData.reply(fixture, request: request)
            try XCTUnwrap(outbox).retainResponse(lookup, originalBytes: raw)
            try XCTUnwrap(outbox).finishCaptureRecovery(lookup)
            let retained = try checkpoint(parent, fixture)
            outbox = nil; outbox = try open(parent, fixture)
            XCTAssertEqual(try XCTUnwrap(outbox).inputForStatusOrDiscard(fixture.capture.operationID).requestBytes, request)
            XCTAssertThrowsError(try XCTUnwrap(outbox).retainedInput(fixture.capture.operationID))
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request))
            XCTAssertEqual(try checkpoint(parent, fixture), retained)
            let status = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .status, exactInput: request)
            try XCTUnwrap(outbox).beginDispatch(status)
            var packet = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture.captureReply(retained: request)) as? [String: Any])
            packet["action"] = "status"; packet["inputSHA256"] = AnyContentDigest.sha256(request)
            try XCTUnwrap(outbox).retainResponse(status, originalBytes: HeartTableTransportTestData.encode(packet))
            try XCTUnwrap(outbox).withholdOriginOffer(status, reason: .noEligibleEvent)
            let afterStatus = try checkpoint(parent, fixture)
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request),
                "A status result cannot promote the original retrieval provenance")
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveNotDispatchedCaptureRetry(operationID: fixture.capture.operationID,
                exactInput: fixture.capture.originalBytes))
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes), "No lookup replay after exact input is already retained")
            XCTAssertEqual(try checkpoint(parent, fixture), afterStatus)
            for (name, bytes) in first { XCTAssertEqual(afterStatus[name], bytes) }
            let state = try XCTUnwrap(try XCTUnwrap(outbox).unresolved().first)
            XCTAssertEqual(state.captureRecoveryState, .availableForDiscard)
            XCTAssertTrue(state.recoveredDiscardOnlyInputAvailable)
            XCTAssertEqual(state.originOfferState, "withheld")
            outbox = nil
        }
    }

    func testLegacyPartialRecoveryCapacityRefusalPreservesEveryPhysicalRow() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            var outbox: AnyHeartTableIntentOutbox? = try open(parent, fixture)
            for digit in ["b", "c"] {
                let filler = try HeartTableTransportTestData(operation: String(repeating: digit, count: 64), objectID: "retained-" + digit)
                let request = try filler.retainedRequest(models: 16, modelBytes: 256 << 10)
                try XCTUnwrap(outbox).capture(filler.capture)
                let ticket = try XCTUnwrap(outbox).reserveDispatch(operationID: filler.capture.operationID,
                    action: .capture, exactInput: filler.capture.originalBytes)
                try XCTUnwrap(outbox).beginDispatch(ticket)
                try XCTUnwrap(outbox).retainResponse(ticket, originalBytes: HeartCaptureRecoveryTestData.pad(
                    filler.captureReply(retained: request), to: 8_010_000))
                try XCTUnwrap(outbox).withholdOriginOffer(ticket, reason: .noEligibleEvent)
            }
            // The old one-reply reservation fits; the new lookup+discard plan
            // does not. Preserve this genuinely unfinished original entry.
            try XCTUnwrap(outbox).capture(fixture.capture)
            let old = try XCTUnwrap(outbox).reserveDispatch(operationID: fixture.capture.operationID,
                action: .capture, exactInput: fixture.capture.originalBytes)
            try XCTUnwrap(outbox).beginDispatch(old)
            let before = try checkpoint(parent, fixture)
            outbox = nil; outbox = try open(parent, fixture)
            XCTAssertThrowsError(try XCTUnwrap(outbox).reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes)) {
                XCTAssertEqual($0 as? HeartTableOutboxError, .full)
            }
            XCTAssertEqual(try checkpoint(parent, fixture), before, "No interruption row may precede a failed full forecast")
            XCTAssertEqual(try XCTUnwrap(outbox).captureInput(fixture.capture.operationID).originalBytes, fixture.capture.originalBytes)
            XCTAssertTrue(try XCTUnwrap(outbox).unresolved().contains { $0.operationID == fixture.capture.operationID && $0.nativeOutcomeMustBeRead })
            outbox = nil
        }
    }

    func testRecoveryRefusesReplacedOwnerAndRetainsPoisonedPrefix() throws {
        try withParent { parent in
            let fixture = try HeartTableTransportTestData()
            let first = try open(parent, fixture)
            let capture = try first.reserveRecoverableCapture(fixture.capture)
            try first.beginDispatch(capture)
            try first.retainNoResponse(capture, reason: .nativeReturnedWithoutPacket)
            let directory = try scopeDirectory(parent, fixture)
            try FileManager.default.removeItem(at: directory.appendingPathComponent("owner.lock"))
            let successor = try open(parent, fixture)
            let checkpointBeforeStale = try checkpoint(parent, fixture)
            XCTAssertThrowsError(try first.reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes), "The first new recovery operation checks its actual owner")
            XCTAssertEqual(try checkpoint(parent, fixture), checkpointBeforeStale)
            let ticket = try successor.reserveCaptureRecovery(operationID: fixture.capture.operationID,
                exactCaptureInput: fixture.capture.originalBytes)
            try successor.beginCaptureRecovery(ticket)
            let prefix = try checkpoint(parent, fixture)
            let sequence = try XCTUnwrap(prefix.keys.compactMap { Int($0.replacingOccurrences(of: ".json", with: "")) }.max()) + 1
            let collision = directory.appendingPathComponent(String(format: "%06d.json", sequence))
            let fault = Data("recovery-create-collision".utf8)
            try fault.write(to: collision, options: .withoutOverwriting)
            XCTAssertThrowsError(try successor.retainResponse(ticket,
                originalBytes: HeartCaptureRecoveryTestData.reply(fixture, request: fixture.retainedRequest())))
            XCTAssertThrowsError(try successor.finishCaptureRecovery(ticket))
            XCTAssertThrowsError(try successor.inputForStatusOrDiscard(fixture.capture.operationID))
            let after = try checkpoint(parent, fixture)
            for (name, bytes) in prefix { XCTAssertEqual(after[name], bytes) }
            XCTAssertEqual(try Data(contentsOf: collision), fault)
            withExtendedLifetime((first, successor)) {}
        }
    }

    func testOversizedOrMalformedDiscardRemainsUncertainWithoutCreditRecycling() throws {
        for oversized in [true, false] {
            try withParent { parent in
                let fixture = try HeartTableTransportTestData()
                let request = try fixture.retainedRequest()
                let outbox = try open(parent, fixture)
                let capture = try outbox.reserveRecoverableCapture(fixture.capture)
                try outbox.beginDispatch(capture); try outbox.retainNoResponse(capture, reason: .nativeReturnedWithoutPacket)
                let lookup = try outbox.reserveCaptureRecovery(operationID: fixture.capture.operationID,
                    exactCaptureInput: fixture.capture.originalBytes)
                try outbox.beginCaptureRecovery(lookup)
                try outbox.retainResponse(lookup, originalBytes: HeartCaptureRecoveryTestData.reply(fixture, request: request))
                try outbox.finishCaptureRecovery(lookup)
                let discard = try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .discardCapture, exactInput: request)
                try outbox.beginDispatch(discard)
                let before = try checkpoint(parent, fixture)
                if oversized {
                    let raw = Data(repeating: 32, count: HeartTableCaptureRecoveryLimits.fixedDiscardReply + 1)
                    XCTAssertThrowsError(try outbox.retainResponse(discard, originalBytes: raw))
                    XCTAssertEqual(try checkpoint(parent, fixture), before)
                    XCTAssertThrowsError(try outbox.retainNoResponse(discard, reason: .notDispatched))
                    // The original queue retains oversized returned bytes in its
                    // RetentionFailure; this backend-only case has no native call.
                } else {
                    // Valid wider WriterResult but not this exact discard branch.
                    var wrong = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture.captureReply(retained: request)) as? [String: Any])
                    wrong["action"] = "discard-capture"; wrong["inputSHA256"] = AnyContentDigest.sha256(request)
                    let raw = try HeartTableTransportTestData.encode(wrong)
                    XCTAssertLessThan(raw.count, HeartTableCaptureRecoveryLimits.fixedDiscardReply)
                    try outbox.retainResponse(discard, originalBytes: raw)
                    XCTAssertThrowsError(try outbox.observation(discard))
                    try outbox.withholdOriginOffer(discard, reason: .invalidEnvelope)
                    XCTAssertGreaterThan(try checkpoint(parent, fixture).values.reduce(0) { $0 + $1.count }, before.values.reduce(0) { $0 + $1.count })
                }
                let after = try checkpoint(parent, fixture)
                for (name, bytes) in before { XCTAssertEqual(after[name], bytes) }
                XCTAssertFalse(try outbox.unresolved().isEmpty)
                XCTAssertThrowsError(try outbox.retainedInput(fixture.capture.operationID))
                XCTAssertThrowsError(try outbox.reserveDispatch(operationID: fixture.capture.operationID, action: .apply, exactInput: request))
                XCTAssertEqual(try checkpoint(parent, fixture), after)
                withExtendedLifetime(outbox) {}
            }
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
