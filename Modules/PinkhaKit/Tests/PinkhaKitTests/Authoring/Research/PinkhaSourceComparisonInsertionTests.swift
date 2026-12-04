import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// These are new consumer request/lifetime checks. The async operations below
/// are controlled continuations, not native-owner or App insertion substitutes.
@MainActor
final class PinkhaSourceComparisonInsertionTests: XCTestCase {
    private typealias Insertion = PinkhaSourceComparisonInsertion

    private struct Fixture: Decodable {
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private func fixture() throws -> Fixture {
        let name = "PinkhaSefariaGenesis126Miqra20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(),
                       "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114")
        return try JSONDecoder().decode(Fixture.self, from: data)
    }

    private func capture(_ transfer: TorahSourceTransfer, id: UUID = UUID(),
                         context: TorahSourceReference? = nil) throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(kind: .ref, role: .context,
            providerID: transfer.providerID, externalID: transfer.canonicalRef,
            canonicalKey: transfer.canonicalRef, labelHe: transfer.hebrewRef ?? "",
            labelEn: transfer.canonicalRef)
        return try .init(id: id, association: association, excerpt: transfer,
                         permitsExcerptRetention: true, sourceContext: context ?? transfer.sourceContext)
    }

    private func replacing(_ original: TorahSourceTransfer, fields: [String: Any]) throws -> TorahSourceTransfer {
        var value = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(original))
            as? [String: Any])
        for (key, field) in fields { value[key] = field }
        return try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]))
    }

    private func bytes(_ value: TorahSourceTransfer) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testRequestRetainsOriginalTransferAndCaptureIdentity() throws {
        let original = try fixture()
        let source = try capture(original.transfer, context: original.requestedSource)
        let before = try bytes(try source.transferForInsertion())
        let request = try Insertion.Request(source: source)
        XCTAssertEqual(request.sourceID, source.id)
        XCTAssertEqual(try bytes(request.transfer), before)
        XCTAssertTrue(request.matches(source))
        XCTAssertFalse(request.matches(try capture(original.transfer, context: original.requestedSource)),
                       "Identical text in a different capture is not the chosen capture")
        var regrouped = source
        regrouped.group = "סוגיה אחרת"
        XCTAssertTrue(request.matches(regrouped), "Display grouping is not transferred source content")
        XCTAssertEqual(try bytes(try source.transferForInsertion()), before)
    }

    func testCurrentCaptureMustMatchEveryOriginalPayloadByteAndTimestamp() throws {
        let original = try fixture().transfer
        let id = UUID()
        let composed = try replacing(original, fields: ["text": "מקור é"])
        let decomposed = try replacing(original, fields: ["text": "מקור e\u{0301}"])
        XCTAssertEqual(composed.text, decomposed.text)
        XCTAssertFalse(composed.text.utf8.elementsEqual(decomposed.text.utf8))
        let source = try capture(composed, id: id)
        let request = try Insertion.Request(source: source)
        XCTAssertFalse(request.matches(try capture(decomposed, id: id)))
        let date = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(composed))
            as? [String: Any])["retrievedAt"]
        let oldTimestamp = try XCTUnwrap(date as? NSNumber).doubleValue
        let changes: [[String: Any]] = [
            ["hebrewRef": "תווית מקור שונה"],
            ["versionTitle": "Other captured edition title"],
            ["license": "Different recorded license"],
            ["direction": "ltr"],
            ["rawProviderPayload": composed.rawProviderPayload + " "],
            ["retrievedAt": oldTimestamp + 1]
        ]
        for fields in changes {
            let changed = try replacing(composed, fields: fields)
            XCTAssertFalse(request.matches(try capture(changed, id: id)), String(describing: fields.keys))
        }
        var context = try XCTUnwrap(JSONSerialization.jsonObject(
            with: JSONEncoder().encode(try XCTUnwrap(composed.sourceContext))) as? [String: Any])
        context["generationID"] = "different-generation"
        let changedContext = try replacing(composed, fields: ["sourceContext": context])
        XCTAssertFalse(request.matches(try capture(changedContext, id: id)))
        XCTAssertEqual(request.transfer.text.utf8.count, composed.text.utf8.count)
    }

    func testLinkOnlyAndUnqualifiedLegacyCapturesCannotBecomeTransferRequests() throws {
        let original = try fixture()
        let source = try capture(original.transfer, context: original.requestedSource)
        let linkOnly = try PinkhaCollectedSource(id: source.id, association: source.association,
                                                sourceContext: original.requestedSource)
        XCTAssertNil(linkOnly.excerpt)
        XCTAssertThrowsError(try Insertion.Request(source: linkOnly))
        let legacyTransfer = try replacing(original.transfer, fields: ["sourceContext": NSNull()])
        let legacy = try capture(legacyTransfer)
        XCTAssertNotNil(legacy.capturedDocument, "The original reader may still display a legacy excerpt")
        XCTAssertThrowsError(try Insertion.Request(source: legacy)) { error in
            guard case .sourceEditionUnavailable? = error as? PinkhaResearchError else {
                return XCTFail("Expected the original missing-edition refusal")
            }
        }
    }

    func testSynchronousAdmissionAndDuplicatePerformDispatchOnlyOnce() async throws {
        let request = try Insertion.Request(source: capture(fixture().transfer))
        let another = try Insertion.Request(source: capture(fixture().transfer))
        let state = Insertion()
        let gate = Gate()
        let operations = Calls()
        XCTAssertTrue(state.begin(request))
        XCTAssertEqual(state.phase, .queued)
        XCTAssertTrue(state.isInFlight)
        XCTAssertFalse(state.begin(another))
        let task = Task { @MainActor in
            await state.perform(request) { accepted in
                XCTAssertEqual(accepted.id, request.id)
                operations.count += 1
                await gate.pause()
            }
        }
        await gate.waitUntilEntered()
        XCTAssertEqual(state.phase, .inserting)
        let duplicate = await state.perform(request) { _ in operations.count += 1 }
        XCTAssertFalse(duplicate)
        XCTAssertFalse(state.begin(another))
        await gate.release()
        let accepted = await task.value
        XCTAssertTrue(accepted)
        XCTAssertEqual(operations.count, 1)
        XCTAssertEqual(state.phase, .succeeded)
        XCTAssertFalse(state.isInFlight)
        XCTAssertFalse(state.begin(another), "Success is acknowledged once before the sheet dismisses")
    }

    func testCancellationBeforeDispatchDoesNotInvokeTheOperation() async throws {
        let request = try Insertion.Request(source: capture(fixture().transfer))
        let state = Insertion()
        let gate = Gate()
        let operations = Calls()
        XCTAssertTrue(state.begin(request))
        let task = Task { @MainActor in
            await gate.pause()
            return await state.perform(request) { _ in operations.count += 1 }
        }
        await gate.waitUntilEntered()
        task.cancel()
        await gate.release()
        let accepted = await task.value
        XCTAssertFalse(accepted)
        XCTAssertEqual(operations.count, 0)
        XCTAssertEqual(state.phase, .failed)
        XCTAssertTrue(state.error is CancellationError)
        XCTAssertEqual(state.request?.id, request.id)
        XCTAssertFalse(state.isInFlight)
    }

    func testOriginalOperationAcknowledgementSurvivesPostDispatchCancellation() async throws {
        let request = try Insertion.Request(source: capture(fixture().transfer))
        let state = Insertion()
        let gate = Gate()
        let operations = Calls()
        XCTAssertTrue(state.begin(request))
        let task = Task { @MainActor in
            await state.perform(request) { _ in
                operations.count += 1
                await gate.pause()
                XCTAssertTrue(Task.isCancelled)
                // Controlled acknowledgement returned by the operation; the
                // actual App supplies its original native insertion receipt.
            }
        }
        await gate.waitUntilEntered()
        task.cancel()
        await gate.release()
        let accepted = await task.value
        XCTAssertTrue(accepted)
        XCTAssertEqual(operations.count, 1)
        XCTAssertEqual(state.phase, .succeeded)
        XCTAssertNil(state.error)
    }

    func testUncertainFailureAndRetiredPresentationNeverRetryOrPublishLate() async throws {
        enum Failure: Error { case uncertain }
        let request = try Insertion.Request(source: capture(fixture().transfer))
        let state = Insertion()
        let operations = Calls()
        XCTAssertTrue(state.begin(request))
        let accepted = await state.perform(request) { _ in
            operations.count += 1
            throw Failure.uncertain
        }
        XCTAssertFalse(accepted)
        XCTAssertEqual(state.phase, .failed)
        XCTAssertNotNil(state.error as? Failure)
        XCTAssertEqual(state.request?.id, request.id)
        XCTAssertFalse(state.begin(request))
        let retry = await state.perform(request) { _ in operations.count += 1 }
        XCTAssertFalse(retry)
        XCTAssertEqual(operations.count, 1)

        let oldPresentation = Insertion()
        let gate = Gate()
        XCTAssertTrue(oldPresentation.begin(request))
        let oldTask = Task { @MainActor in
            await oldPresentation.perform(request) { _ in await gate.pause() }
        }
        await gate.waitUntilEntered()
        oldPresentation.retire()
        let replacement = Insertion()
        let replacementRequest = try Insertion.Request(source: capture(fixture().transfer))
        XCTAssertTrue(replacement.begin(replacementRequest))
        await gate.release()
        let oldResult = await oldTask.value
        XCTAssertFalse(oldResult, "A late acknowledgement must not dismiss a newer sheet")
        XCTAssertEqual(oldPresentation.phase, .retired)
        XCTAssertNil(oldPresentation.request)
        XCTAssertNil(oldPresentation.error)
        XCTAssertFalse(oldPresentation.begin(request))
        XCTAssertEqual(replacement.phase, .queued)
        XCTAssertEqual(replacement.request?.id, replacementRequest.id)
        replacement.retire()
    }

    @MainActor
    private final class Calls {
        var count = 0
    }

    private actor Gate {
        private var entered = false
        private var released = false
        private var arrival: CheckedContinuation<Void, Never>?
        private var departure: CheckedContinuation<Void, Never>?

        func pause() async {
            entered = true
            arrival?.resume()
            arrival = nil
            if released { return }
            await withCheckedContinuation { departure = $0 }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { arrival = $0 }
        }

        func release() {
            released = true
            departure?.resume()
            departure = nil
        }
    }
}
