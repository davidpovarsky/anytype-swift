import XCTest
import Foundation
import Dispatch
import Darwin
import AnytypeCore

/// Exercises the original public type. Reflection observes only the original
/// private lock; it never substitutes storage, a lock, or a production method.
final class SynchronizedArrayThrowingIterationTests: XCTestCase {
    override func setUp() {
        super.setUp()
        // A failing baseline release witness must be recorded before the
        // synchronous, same-thread cleanup below can make the fixture drain.
        continueAfterFailure = true
    }

    func testEmptyIterationDoesNotCallThrowingBodyAndReleasesLock() throws {
        let array = SynchronizedArray<Int>()
        let failure = VisitFailure(0)
        var calls = 0

        let result = try observeIteration(array) { _ in
            calls += 1
            throw failure
        }

        XCTAssertNil(result.error)
        XCTAssertEqual(calls, 0)
        XCTAssertEqual(array.array, [])
        XCTAssertEqual(array.count, 0)
        array.append(9)
        XCTAssertEqual(array.first, 9)
    }

    func testNonthrowingIterationPreservesOrderDuplicatesAndStorage() throws {
        let values = [7, 2, 7, 0, -4]
        let array = SynchronizedArray(array: values)
        var visited: [Int] = []

        let result = try observeIteration(array) { visited.append($0) }

        XCTAssertNil(result.error)
        XCTAssertEqual(visited, values)
        XCTAssertEqual(array.array, values)
        XCTAssertEqual(array.count, values.count)
        array.append(contentsOf: [3, 3])
        XCTAssertEqual(array.array, values + [3, 3])
    }

    func testThrowAtFirstElementPreservesExactErrorAndStopsVisiting() throws {
        let values = [11, 22, 33, 44]
        let array = SynchronizedArray(array: values)
        let failure = VisitFailure(11)
        var visited: [Int] = []

        let result = try observeIteration(array) { value in
            visited.append(value)
            throw failure
        }

        XCTAssertTrue((result.error as? VisitFailure) === failure)
        XCTAssertEqual(visited, [11])
        XCTAssertEqual(array.array, values)
        array.append(55)
        XCTAssertEqual(array.array, values + [55])
    }

    func testThrowInMiddleStopsAtExactOccurrenceAmongDuplicates() throws {
        let values = [4, 4, 8, 4, 12]
        let array = SynchronizedArray(array: values)
        let failure = VisitFailure(8)
        var visited: [Int] = []

        let result = try observeIteration(array) { value in
            visited.append(value)
            if visited.count == 3 { throw failure }
        }

        XCTAssertTrue((result.error as? VisitFailure) === failure)
        XCTAssertEqual(visited, [4, 4, 8])
        XCTAssertEqual(array.array, values)
        XCTAssertEqual(array.removeFirst(), 4)
        XCTAssertEqual(array.array, [4, 8, 4, 12])
    }

    func testThrowAtLastElementStillReleasesLock() throws {
        let values = [2, 5, 9]
        let array = SynchronizedArray(array: values)
        let failure = VisitFailure(9)
        var visited: [Int] = []

        let result = try observeIteration(array) { value in
            visited.append(value)
            if value == 9 { throw failure }
        }

        XCTAssertTrue((result.error as? VisitFailure) === failure)
        XCTAssertEqual(visited, values)
        XCTAssertEqual(array.array, values)
        array[1] = 6
        XCTAssertEqual(array.array, [2, 6, 9])
    }

    func testRepeatedThrowsOnSameInstanceRetainIndependentErrorAndRelease() throws {
        let values = Array(0..<8)
        let array = SynchronizedArray(array: values)
        var previousError: VisitFailure?

        for stop in values {
            let failure = VisitFailure(stop)
            XCTAssertFalse(failure === previousError)
            var visited: [Int] = []
            let result = try observeIteration(array) { value in
                visited.append(value)
                if value == stop { throw failure }
            }

            XCTAssertTrue((result.error as? VisitFailure) === failure)
            XCTAssertEqual(visited, Array(0...stop))
            XCTAssertEqual(array.array, values)
            XCTAssertEqual(array.count, values.count)
            previousError = failure
        }

        var after: [Int] = []
        let finalResult = try observeIteration(array) { after.append($0) }
        XCTAssertNil(finalResult.error)
        XCTAssertEqual(after, values)
    }

    func testErrorCaughtInsideCallbackDoesNotEscapeOrStopIteration() throws {
        let values = [3, 6, 9]
        let array = SynchronizedArray(array: values)
        let failure = VisitFailure(6)
        var visited: [Int] = []
        var caught = 0

        let result = try observeIteration(array) { value in
            visited.append(value)
            do {
                if value == 6 { throw failure }
            } catch {
                XCTAssertTrue((error as? VisitFailure) === failure)
                caught += 1
            }
        }

        XCTAssertNil(result.error)
        XCTAssertEqual(caught, 1)
        XCTAssertEqual(visited, values)
        XCTAssertEqual(array.array, values)
    }

    func testCallbackStillRunsUnderOriginalNonrecursiveLock() throws {
        let array = SynchronizedArray(array: [1, 2, 3])
        let lock = try originalLock(of: array)
        let failure = VisitFailure(2)
        var lockUnavailableDuringCallback: [Bool] = []

        let result = try observeIteration(array) { value in
            // Nonblocking observation, not a reentrant call to the array API.
            // If the invariant fails, release only the lock this try acquired.
            let acquired = lock.try()
            lockUnavailableDuringCallback.append(!acquired)
            if acquired { lock.unlock() }
            if value == 2 { throw failure }
        }

        XCTAssertTrue((result.error as? VisitFailure) === failure)
        XCTAssertEqual(lockUnavailableDuringCallback, [true, true])
        XCTAssertEqual(array.array, [1, 2, 3])
    }

    func testOriginalReadsAndMutationsWorkAfterThrowingIteration() throws {
        let array = SynchronizedArray(array: [10, 20, 30])
        let failure = VisitFailure(20)
        let result = try observeIteration(array) { value in
            if value == 20 { throw failure }
        }
        XCTAssertTrue((result.error as? VisitFailure) === failure)

        XCTAssertEqual(array.count, 3)
        XCTAssertEqual(array.first, 10)
        XCTAssertEqual(array[1], 20)
        array[1] = 21
        array.append(40)
        array.append(contentsOf: [50, 60])
        XCTAssertEqual(array.removeFirst(), 10)
        array.removeAll { $0 == 30 || $0 == 50 }
        array.mutate { $0.reverse() }
        XCTAssertEqual(array.array, [60, 40, 21])
        array.removeAll()
        XCTAssertEqual(array.count, 0)
        XCTAssertNil(array.first)
        XCTAssertEqual(array.array, [])
    }

    func testBoundedParallelAppendsDrainAfterThrowReleaseWitness() throws {
        let array = SynchronizedArray(array: [-1])
        let failure = VisitFailure(-1)
        let result = try observeIteration(array) { _ in throw failure }
        XCTAssertTrue((result.error as? VisitFailure) === failure)

        // No contender exists until observeIteration has recorded the actual
        // release result and completed any explicit failing-baseline cleanup.
        let queue = DispatchQueue(
            label: "SynchronizedArrayThrowingIterationTests.append",
            attributes: .concurrent
        )
        let group = DispatchGroup()
        for worker in 0..<8 {
            group.enter()
            queue.async {
                defer { group.leave() }
                for value in 0..<16 {
                    array.append(worker * 16 + value)
                }
            }
        }

        let operationsDrained = group.wait(timeout: .now() + 5) == .success
        record("parallel append operation drain = \(operationsDrained)")
        XCTAssertTrue(operationsDrained, "All original array operations must finish")
        guard operationsDrained else {
            // Never claim a drain or destroy an object still used by a worker.
            Self.retained.keep(array, queue, group)
            return
        }

        // A second group of queue fences observes completion of the submitted
        // append blocks. This is queue-work completion, not closure deallocation.
        let fence = DispatchGroup()
        fence.enter()
        queue.async(flags: .barrier) { fence.leave() }
        let queueDrained = fence.wait(timeout: .now() + 5) == .success
        record("parallel append queue fence = \(queueDrained)")
        XCTAssertTrue(queueDrained, "Submitted queue work must drain")
        guard queueDrained else {
            Self.retained.keep(array, queue, group, fence)
            return
        }

        XCTAssertEqual(array.count, 129)
        XCTAssertEqual(array.array.sorted(), [-1] + Array(0..<128))
        array.removeAll { $0 >= 0 }
        XCTAssertEqual(array.array, [-1])
    }

    // MARK: - Exact original-type witness and bounded baseline cleanup

    private struct IterationResult {
        let error: (any Error)?
        let releasedBeforeCleanup: Bool
        let failingBaselineCleanupPerformed: Bool
    }

    private final class VisitFailure: Error {
        let value: Int
        init(_ value: Int) { self.value = value }
    }

    private enum FixtureFailure: Error {
        case unexpectedOriginalLayout
        case unexpectedThreadChange
        case unprovedLockOwnership
    }

    private static let retained = RetainedFixtureObjects()

    private func originalLock<T>(
        of array: SynchronizedArray<T>,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws -> NSLock {
        let mirror = Mirror(reflecting: array)
        let fields = Array(mirror.children)
        guard mirror.displayStyle == .class,
              mirror.superclassMirror == nil,
              fields.count == 2,
              fields[0].label == "storage",
              fields[0].value is [T],
              fields[1].label == "lock",
              let lock = fields[1].value as? NSLock,
              Swift.type(of: lock) == NSLock.self else {
            record("REFUSED: exact original storage/sole NSLock shape not proved")
            Self.retained.keep(array)
            XCTFail("Exact original SynchronizedArray layout is required", file: file, line: line)
            throw FixtureFailure.unexpectedOriginalLayout
        }
        return lock
    }

    /// This entire helper is synchronous. The fixture exclusively owns the array
    /// and does not start a contender or suspend before its release witness.
    private func observeIteration<T>(
        _ array: SynchronizedArray<T>,
        file: StaticString = #filePath,
        line: UInt = #line,
        body: (T) throws -> Void
    ) throws -> IterationResult {
        let lock = try originalLock(of: array, file: file, line: line)
        let originalThread = pthread_self()
        var error: (any Error)?
        do {
            try array.forEach(body)
        } catch let thrown {
            error = thrown
        }

        guard pthread_equal(originalThread, pthread_self()) != 0 else {
            record("REFUSED: synchronous original lock owner thread changed")
            Self.retained.keep(array)
            XCTFail("Cleanup may only run on the original locking thread", file: file, line: line)
            throw FixtureFailure.unexpectedThreadChange
        }

        let released = lock.try()
        record("before cleanup: forEach threw = \(error != nil); original lock released = \(released)")
        // This assertion precedes all cleanup. A leaked lock always fails the
        // baseline; recovery below cannot convert that failure into acceptance.
        XCTAssertTrue(released, "forEach must release its original lock when it returns or throws",
                      file: file, line: line)

        let recovered: Bool
        if released {
            lock.unlock() // Only the successful try acquisition above.
            recovered = false
        } else if error != nil {
            // The original source has acquired this exact private lock on this
            // same thread; no other thread or escaped callback can own it here.
            lock.unlock()
            recovered = true
        } else {
            record("REFUSED: unavailable lock without the original throwing path")
            Self.retained.keep(array)
            throw FixtureFailure.unprovedLockOwnership
        }

        record("after witness: failing-baseline same-thread cleanup = \(recovered)")
        return IterationResult(
            error: error,
            releasedBeforeCleanup: released,
            failingBaselineCleanupPerformed: recovered
        )
    }

    private func record(_ text: String) {
        let attachment = XCTAttachment(string: text)
        attachment.name = "Original SynchronizedArray release witness"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    private final class RetainedFixtureObjects: @unchecked Sendable {
        private let lock = NSLock()
        private var values: [AnyObject] = []

        func keep(_ objects: AnyObject...) {
            lock.lock()
            defer { lock.unlock() }
            values.append(contentsOf: objects)
        }
    }
}
