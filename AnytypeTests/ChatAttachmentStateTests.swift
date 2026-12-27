import Combine
import Foundation
import UniformTypeIdentifiers
import XCTest
@testable import Anytype

@MainActor
final class ChatAttachmentStateTests: XCTestCase {
    func testRetiredSuccessCannotOverwriteReplacement() async throws {
        try await checkReplacement(after: .success("retired"))
    }

    func testRetiredFailureCannotCancelReplacement() async throws {
        try await checkReplacement(after: .failure(PreloadError.rejected))
    }

    func testRetiredCancellationCannotCancelReplacement() async throws {
        try await checkReplacement(after: .failure(CancellationError()))
    }

    private func checkReplacement(after result: Result<String, any Error>) async throws {
        let gate = PreloadGate()
        let state = gate.makeState()
        let original = photo("first")
        let replacement = photo("second")
        state.addLinkedObject(original)
        let retired = try await gate.nextRequest(in: state, for: original)

        state.updateLinkedObject(at: 0, with: replacement)
        let current = try await gate.nextRequest(in: state, for: replacement)
        XCTAssertTrue(retired.task.isCancelled)
        await retired.finish(result)

        XCTAssertEqual(state.linkedObjects, [replacement])
        XCTAssertFalse(current.task.isCancelled)
        XCTAssertEqual(state.preloadTask(for: replacement.id), current.task)
        await current.finish(.success("current"))
        XCTAssertEqual(state.linkedObjects.first?.preloadFileId, "current")
        XCTAssertNil(state.preloadTask(for: replacement.id))
    }

    func testRemovalSubscriberCanImmediatelyReaddSamePhoto() async throws {
        let gate = PreloadGate()
        let state = gate.makeState()
        let item = photo("same")
        state.addLinkedObject(item)
        let retired = try await gate.nextRequest(in: state, for: item)
        let subscription = state.linkedObjectsPublisher.sink { objects in
            if objects.isEmpty { state.addLinkedObject(item) }
        }
        defer { subscription.cancel() }
        state.removeLinkedObject(with: item.id)
        let current = try await gate.nextRequest(in: state, for: item)
        await retired.finish(.success("retired"))

        XCTAssertTrue(retired.task.isCancelled)
        XCTAssertFalse(current.task.isCancelled)
        XCTAssertEqual(state.linkedObjects, [item])
        await current.finish(.success("current"))
        XCTAssertEqual(state.linkedObjects.first?.preloadFileId, "current")
    }

    func testClearAndReaddSameBinaryKeepsCompletedReplacement() async throws {
        let gate = PreloadGate()
        let state = gate.makeState()
        let binary = ChatLinkedObject.localBinaryFile(.init(data: file("same")))
        state.addLinkedObject(binary)
        let retired = try await gate.nextRequest(in: state, for: binary)
        state.clearState()
        state.addLinkedObject(binary)
        let current = try await gate.nextRequest(in: state, for: binary)
        await current.finish(.success("current"))
        await retired.finish(.success("retired"))

        XCTAssertEqual(state.linkedObjects.first?.preloadFileId, "current")
        XCTAssertNil(state.preloadTask(for: binary.id))
    }

    func testBulkReplacementRetiresDifferentPathWithSameHashAndEquivalentSpelling() async throws {
        let gate = PreloadGate()
        let state = gate.makeState()
        let original = photo("caf\u{E9}")
        let replacement = photo("cafe\u{301}")
        state.addLinkedObject(original)
        let retired = try await gate.nextRequest(in: state, for: original)
        state.setLinkedObjects([replacement])
        await retired.finish(.success("retired"))

        XCTAssertTrue(retired.task.isCancelled)
        XCTAssertNil(state.linkedObjects.first?.preloadFileId)
        XCTAssertNil(state.preloadTask(for: replacement.id))
    }

    private func photo(_ path: String) -> ChatLinkedObject {
        .localPhotosFile(.init(data: .init(data: file(path)), photosPickerItemHash: 42))
    }

    private func file(_ path: String) -> FileData {
        FileData(path: path, type: .data, sizeInBytes: 12, isTemporary: false)
    }

    private enum PreloadError: Error {
        case rejected
    }

    @MainActor
    private final class PreloadGate {
        private var started = XCTestExpectation(description: "Preload started")
        private var pending: CheckedContinuation<String, any Error>?

        func makeState() -> ChatAttachmentState {
            ChatAttachmentState(spaceId: "space", preloadFile: { _ in
                // A cancelled service call can still return a value.
                try await withCheckedThrowingContinuation { continuation in
                    self.pending = continuation
                    self.started.fulfill()
                }
            }, discardFile: { _ in XCTFail("Unexpected discard") })
        }

        func nextRequest(in state: ChatAttachmentState, for object: ChatLinkedObject) async throws -> Request {
            let task = try XCTUnwrap(state.preloadTask(for: object.id))
            let result = await XCTWaiter.fulfillment(of: [started], timeout: 2)
            XCTAssertEqual(result, .completed)
            let continuation = try XCTUnwrap(pending)
            pending = nil
            started = XCTestExpectation(description: "Preload started")
            return Request(task: task, continuation: continuation)
        }

        struct Request {
            let task: Task<Void, Never>
            let continuation: CheckedContinuation<String, any Error>

            func finish(_ result: Result<String, any Error>) async {
                continuation.resume(with: result)
                await task.value
            }
        }
    }
}
