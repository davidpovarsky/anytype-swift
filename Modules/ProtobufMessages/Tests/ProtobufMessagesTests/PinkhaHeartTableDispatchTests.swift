import Foundation
import SwiftProtobuf
@preconcurrency import XCTest
@_spi(HeartTableOriginalEditor) @testable import ProtobufMessages

/// Production queue/permit and raw-byte component coverage. The closures below
/// are explicitly synthetic DATA producers, not a native Heart fixture, token,
/// signature or artifact qualification. All six authored methods are NOT_RUN.
@MainActor
final class PinkhaHeartTableDispatchTests: XCTestCase {
    func testUnavailableGeneratedBindingRefusesBeforePrepareAndRecordsNoDispatch() async throws {
        let trace = HeartDispatchTrace()
        let binding = InvocationDispatchBinding { _ in
            trace.append("prepare")
            return InvocationDispatchPermit { throw HeartDispatchFixtureError.unexpected }
        }
        XCTAssertEqual(PinkhaHeartTableNative.availability, .missingQualifiedGeneratedBinding)
        do {
            _ = try await InvocationDispatchContext.$binding.withValue(binding) {
                try await PinkhaHeartTableNative.invoke(action: .capture,
                    fullSessionToken: "synthetic-unqualified-token", exactInput: Data("{}".utf8),
                    beforeNative: { trace.append("before-native") },
                    retainResponse: { _ in trace.append("response") },
                    retainNoResponse: { trace.append($0 == .notDispatched ? "not-dispatched" : "uncertain") })
            }
            XCTFail("Source alone must not activate a generated entry")
        } catch {
            XCTAssertEqual(error as? PinkhaHeartTableDispatchError, .unavailableGeneratedABI)
        }
        XCTAssertEqual(trace.values, ["not-dispatched"])
    }

    func testOriginalQueueRetainsBeforeFinishingAndReturnsCapturedCommittedBinding() async throws {
        let trace = HeartDispatchTrace()
        let packet = Data("exact original transport DATA\u{0}".utf8)
        let committed = InvocationDispatchBinding { _ in throw HeartDispatchFixtureError.unexpected }
        let permit = InvocationDispatchPermit {
            trace.append("begin")
            return InvocationDispatchCompletion(finish: { trace.append("finish") }, failed: { trace.append("failed") })
        }
        let reply = try await PinkhaHeartTableNative.dispatchOriginal(permit: permit,
            committedEventBinding: committed, maximumReply: 1_024,
            beforeNative: { trace.append("durable-attempt") },
            nativeCall: { trace.append("native-return"); return packet },
            retainResponse: { bytes in
                guard bytes == packet else { throw HeartDispatchFixtureError.unexpected }
                trace.append("retained")
            }, retainNoResponse: { _ in trace.append("missing") })
        trace.append("caller-return")
        XCTAssertEqual(reply.originalBytes, packet)
        XCTAssertEqual(reply.committedEventBinding?.contextIdentity, committed.contextIdentity)
        XCTAssertEqual(trace.values, ["begin", "durable-attempt", "native-return", "retained", "finish", "caller-return"])
    }

    func testReservationFailureBeforeNativeSettlesOriginalCompletionAsNotDispatched() async throws {
        let trace = HeartDispatchTrace()
        let permit = InvocationDispatchPermit {
            trace.append("begin")
            return InvocationDispatchCompletion(finish: { trace.append("finish") }, failed: { trace.append("failed") })
        }
        do {
            _ = try await PinkhaHeartTableNative.dispatchOriginal(permit: permit,
                committedEventBinding: nil, maximumReply: 1_024,
                beforeNative: { trace.append("reservation-refused"); throw HeartDispatchFixtureError.retention },
                nativeCall: { trace.append("native"); return Data([1]) },
                retainResponse: { _ in trace.append("response") },
                retainNoResponse: { trace.append($0 == .notDispatched ? "not-dispatched" : "uncertain") })
            XCTFail("No native command may follow a failed durable begin")
        } catch { XCTAssertEqual(error as? HeartDispatchFixtureError, .retention) }
        XCTAssertEqual(trace.values, ["begin", "reservation-refused", "not-dispatched", "failed", "finish"])
    }

    func testCancellationAfterNativeBeginStillRetainsExactReturnedBytesAndDrains() async throws {
        let trace = HeartDispatchTrace()
        let entered = expectation(description: "Actual original queue entered the DATA producer")
        let release = DispatchSemaphore(value: 0)
        let packet = Data("retained after cancellation".utf8)
        let permit = InvocationDispatchPermit {
            trace.append("begin")
            return InvocationDispatchCompletion(finish: { trace.append("finish") }, failed: { trace.append("failed") })
        }
        let task = Task {
            try await PinkhaHeartTableNative.dispatchOriginal(permit: permit,
                committedEventBinding: nil, maximumReply: 1_024,
                beforeNative: { trace.append("durable-attempt") },
                nativeCall: {
                    entered.fulfill()
                    guard release.wait(timeout: .now() + 5) == .success else { throw HeartDispatchFixtureError.timeout }
                    trace.append("native-return"); return packet
                }, retainResponse: { bytes in
                    guard bytes == packet else { throw HeartDispatchFixtureError.unexpected }
                    trace.append("retained")
                }, retainNoResponse: { _ in trace.append("missing") })
        }
        await fulfillment(of: [entered], timeout: 2)
        task.cancel()
        release.signal()
        let reply = try await task.value
        XCTAssertEqual(reply.originalBytes, packet)
        XCTAssertEqual(trace.values, ["begin", "durable-attempt", "native-return", "retained", "finish"])
    }

    func testActualReturnedBytesSurviveBothBoundsAndPhysicalRetentionFailure() async throws {
        for boundsFailure in [true, false] {
            let trace = HeartDispatchTrace()
            let packet = Data(repeating: 7, count: 32)
            let permit = InvocationDispatchPermit {
                InvocationDispatchCompletion(finish: { trace.append("finish") }, failed: { trace.append("failed") })
            }
            do {
                _ = try await PinkhaHeartTableNative.dispatchOriginal(permit: permit,
                    committedEventBinding: nil, maximumReply: boundsFailure ? 31 : 32,
                    beforeNative: {}, nativeCall: { packet },
                    retainResponse: { _ in trace.append("retention-refused"); throw HeartDispatchFixtureError.retention },
                    retainNoResponse: { _ in trace.append("incorrect-no-response") })
                XCTFail("Returned bytes must remain recoverable on refusal")
            } catch let retained as PinkhaHeartTableRetentionFailure {
                XCTAssertEqual(retained.originalBytes, packet)
                if boundsFailure {
                    XCTAssertEqual(retained.originalError as? PinkhaHeartTableDispatchError, .replyBounds)
                } else {
                    XCTAssertEqual(retained.originalError as? HeartDispatchFixtureError, .retention)
                }
            }
            XCTAssertEqual(trace.values, boundsFailure ? ["failed", "finish"] : ["retention-refused", "failed", "finish"])
        }
    }

    func testOriginalResponseEventDecoderPreservesUnknownWireData() throws {
        var event = Anytype_ResponseEvent(); event.contextID = "original-object"
        let unknown = Data([0xB8, 0x3E, 0x01]) // field999, varint1; not a synthetic native ACK
        let raw = try event.serializedData() + unknown
        let decoded = try PinkhaHeartTableNative.decodeOriginalResponseEvent(raw)
        XCTAssertEqual(decoded.contextID, event.contextID)
        XCTAssertEqual(decoded.unknownFields.data, unknown)
        XCTAssertEqual(try decoded.serializedData(), raw)
        XCTAssertThrowsError(try PinkhaHeartTableNative.decodeOriginalResponseEvent(Data()))
        XCTAssertThrowsError(try PinkhaHeartTableNative.decodeOriginalResponseEvent(Data([0x80])))
    }
    // The six original methods above stay exact. These two retrieval-only
    // component methods are NOT_RUN and do not supply native token authority.
    func testUnavailableRecoveryEntryNeverPreparesOrDispatches() async throws {
        let trace = HeartDispatchTrace()
        let binding = InvocationDispatchBinding { _ in
            trace.append("prepare")
            return InvocationDispatchPermit { throw HeartDispatchFixtureError.unexpected }
        }
        XCTAssertThrowsError(try PinkhaHeartTableNative.requireCaptureRecoveryAvailable())
        do {
            _ = try await InvocationDispatchContext.$binding.withValue(binding) {
                try await PinkhaHeartTableNative.invokeCaptureRecovery(fullSessionToken: "synthetic-unqualified-token",
                    exactCaptureInput: Data("{}".utf8), beforeNative: { trace.append("before-native") },
                    retainResponse: { _ in trace.append("response") },
                    retainNoResponse: { trace.append($0 == .notDispatched ? "not-dispatched" : "uncertain") })
            }
            XCTFail("A source-only retrieval contract cannot bind a generated Lib entry")
        } catch { XCTAssertEqual(error as? PinkhaHeartTableDispatchError, .unavailableGeneratedABI) }
        XCTAssertEqual(trace.values, ["not-dispatched"])
    }

    func testRecoveryQueueRetainsReturnedBytesAfterCancellationWithoutEventBinding() async throws {
        let trace = HeartDispatchTrace()
        let entered = expectation(description: "Original queue began the retrieval DATA producer")
        let release = DispatchSemaphore(value: 0)
        let raw = Data("exact retrieval carrier DATA".utf8)
        let permit = InvocationDispatchPermit {
            trace.append("begin")
            return InvocationDispatchCompletion(finish: { trace.append("finish") }, failed: { trace.append("failed") })
        }
        let task = Task {
            try await PinkhaHeartTableNative.dispatchCaptureRecovery(permit: permit,
                beforeNative: { trace.append("durable-retrieval-attempt") },
                nativeCall: {
                    entered.fulfill()
                    guard release.wait(timeout: .now() + 5) == .success else { throw HeartDispatchFixtureError.timeout }
                    trace.append("returned"); return raw
                }, retainResponse: { bytes in
                    guard bytes == raw else { throw HeartDispatchFixtureError.unexpected }
                    trace.append("retained")
                }, retainNoResponse: { _ in trace.append("missing") })
        }
        await fulfillment(of: [entered], timeout: 2)
        task.cancel(); release.signal()
        let reply = try await task.value
        XCTAssertEqual(reply.originalBytes, raw)
        XCTAssertNil(reply.committedEventBinding, "Retrieval never obtains an event-publication lineage")
        XCTAssertEqual(trace.values, ["begin", "durable-retrieval-attempt", "returned", "retained", "finish"])
    }
}

private enum HeartDispatchFixtureError: Error, Equatable { case unexpected, retention, timeout }

private final class HeartDispatchTrace: @unchecked Sendable {
    private let lock = NSLock()
    private var rows: [String] = []
    func append(_ value: String) { lock.lock(); rows.append(value); lock.unlock() }
    var values: [String] { lock.lock(); defer { lock.unlock() }; return rows }
}
