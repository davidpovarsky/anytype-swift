import Foundation
import XCTest
@testable import PinkhaKit

@MainActor
final class PinkhaRevisionComparisonPresentationTests: XCTestCase {
    typealias Presentation = PinkhaRevisionComparisonPresentation

    func testChangingPairHidesAndRetiresAcceptedOriginalText() throws {
        var state = Presentation()
        let first = pair("revision-a", "revision-b")
        let second = pair("revision-c", "revision-d")
        let request = try XCTUnwrap(state.begin(for: first))
        var nativeChanges = try changes(before: "שָׁלוֹם e\u{0301}", after: "שָׁלוֹם é 👩🏽‍💻")
        XCTAssertTrue(state.complete(request, changes: nativeChanges, selected: first))
        let accepted = try XCTUnwrap(state.changes(for: first)?.first)
        XCTAssertTrue(accepted.before?.utf8.elementsEqual("שָׁלוֹם e\u{0301}".utf8) == true)
        XCTAssertTrue(accepted.after?.utf8.elementsEqual("שָׁלוֹם é 👩🏽‍💻".utf8) == true)

        // Native controller values may later change. This accepted pair owns
        // its immutable presentation value, not the controller's current array.
        nativeChanges.removeAll()
        XCTAssertEqual(state.changes(for: first)?.count, 1)
        // A new selection hides old rows even before an invalidation callback.
        XCTAssertNil(state.changes(for: second))
        XCTAssertEqual(state.phase(for: second), .notCompared)
        state.invalidate()
        XCTAssertNil(state.changes(for: first))
        XCTAssertNil(state.changes(for: second))
    }

    func testLateCompletionCannotReplaceANewerSelectedPair() async throws {
        let harness = PresentationHarness()
        let first = pair("old-before", "old-after")
        let second = pair("new-before", "new-after")
        let oldGate = ComparisonGate()
        let newGate = ComparisonGate()
        let oldRows = try changes(before: "old", after: "obsolete")
        let newRows = try changes(before: "חדש", after: "חדש ומאומת")

        harness.select(first)
        let oldTask = try XCTUnwrap(harness.submit(using: oldGate))
        await oldGate.waitForRequest()
        harness.select(second)
        let newTask = try XCTUnwrap(harness.submit(using: newGate))
        await newGate.waitForRequest()

        await newGate.finish(newRows)
        await newTask.value
        XCTAssertEqual(harness.state.changes(for: second), newRows)
        XCTAssertEqual(harness.acceptedCompletions, 1)

        await oldGate.finish(oldRows)
        await oldTask.value
        XCTAssertEqual(harness.state.changes(for: second), newRows)
        XCTAssertNil(harness.state.changes(for: first))
        XCTAssertEqual(harness.acceptedCompletions, 1)
        XCTAssertEqual(harness.state.phase(for: second), .completed)
    }

    func testFailureCancellationAndLateErrorCannotRetainOrReplaceRows() throws {
        var state = Presentation()
        let first = pair("a", "b")
        let second = pair("c", "d")
        let accepted = try XCTUnwrap(state.begin(for: first))
        XCTAssertTrue(state.complete(accepted, changes: try changes(before: "before", after: "after"),
                                     selected: first))
        let failed = try XCTUnwrap(state.begin(for: second))
        XCTAssertNil(state.changes(for: first))
        XCTAssertNil(state.changes(for: second))
        XCTAssertTrue(state.fail(failed, selected: second))
        XCTAssertEqual(state.phase(for: second), .failed)
        XCTAssertNil(state.changes(for: second))

        let cancelled = try XCTUnwrap(state.begin(for: second))
        XCTAssertTrue(state.cancel(cancelled))
        XCTAssertEqual(state.phase(for: second), .notCompared)
        XCTAssertFalse(state.complete(cancelled, changes: [], selected: second))
        let latest = try XCTUnwrap(state.begin(for: second))
        XCTAssertFalse(state.fail(failed, selected: second))
        XCTAssertFalse(state.cancel(cancelled))
        XCTAssertEqual(state.activeRequest, latest)
        XCTAssertTrue(state.complete(latest, changes: [], selected: second))
        XCTAssertFalse(state.fail(cancelled, selected: second))
        XCTAssertEqual(state.phase(for: second), .completed)
        XCTAssertEqual(state.changes(for: second), [])
    }

    func testAcceptedEmptyComparisonIsDistinctFromNeverComparedAndDuplicateAdmission() throws {
        var state = Presentation()
        let selected = pair("first", "second")
        XCTAssertNil(state.begin(for: pair("", "second")))
        XCTAssertNil(state.begin(for: pair("first", "first")))
        XCTAssertEqual(state.phase(for: selected), .notCompared)
        XCTAssertNil(state.changes(for: selected))
        let request = try XCTUnwrap(state.begin(for: selected))
        XCTAssertEqual(state.phase(for: selected), .loading)
        XCTAssertNil(state.begin(for: selected))
        XCTAssertNil(state.changes(for: selected))
        let unchanged = try changes(before: "אותו נוסח 👩🏽‍💻", after: "אותו נוסח 👩🏽‍💻")
        XCTAssertTrue(unchanged.isEmpty)
        XCTAssertTrue(state.complete(request, changes: unchanged, selected: selected))
        XCTAssertEqual(state.phase(for: selected), .completed)
        XCTAssertNotNil(state.changes(for: selected))
        XCTAssertEqual(state.changes(for: selected), [])

        // A completion bound to another selection cannot become its empty ack.
        let retry = try XCTUnwrap(state.begin(for: selected))
        XCTAssertFalse(state.complete(retry, changes: [], selected: pair("third", "fourth")))
        XCTAssertEqual(state.phase(for: selected), .notCompared)
        XCTAssertNil(state.changes(for: selected))
    }

    func testPairPreservesExactNativeIDBytesAndComparisonDirection() throws {
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let first = pair(composed, "target")
        let changed = pair(decomposed, "target")
        let reversed = pair("target", composed)
        XCTAssertNotEqual(first, changed)
        XCTAssertNotEqual(first, reversed)
        var state = Presentation()
        let request = try XCTUnwrap(state.begin(for: first))
        XCTAssertTrue(request.pair.previous.utf8.elementsEqual(composed.utf8))
        XCTAssertTrue(state.complete(request, changes: [], selected: first))
        XCTAssertNil(state.changes(for: changed))
        XCTAssertNil(state.changes(for: reversed))
        XCTAssertEqual(state.phase(for: changed), .notCompared)
        let byteDistinctPair = pair(composed, decomposed)
        state.invalidate()
        XCTAssertNotNil(state.begin(for: byteDistinctPair))
        // This is the presentation contract only. The original controller's
        // separate native read admission and equality guard are not changed.
    }

    private func pair(_ previous: String, _ current: String) -> Presentation.Pair {
        .init(previous: previous, current: current)
    }

    private func changes(before: String, after: String) throws -> [PinkhaRevisionTextChange] {
        try PinkhaRevisionComparison.changes(
            before: [.init(id: "original-block", text: before)],
            after: [.init(id: "original-block", text: after)])
    }
}

@MainActor
private final class PresentationHarness {
    private(set) var state = PinkhaRevisionComparisonPresentation()
    private var selected = PinkhaRevisionComparisonPresentation.Pair(previous: "", current: "")
    private(set) var acceptedCompletions = 0

    func select(_ pair: PinkhaRevisionComparisonPresentation.Pair) {
        state.invalidate()
        selected = pair
    }

    func submit(using gate: ComparisonGate) -> Task<Void, Never>? {
        guard let request = state.begin(for: selected) else { return nil }
        return Task { @MainActor in
            let rows = await gate.read()
            if state.complete(request, changes: rows, selected: selected) {
                acceptedCompletions += 1
            }
        }
    }
}

private actor ComparisonGate {
    private var pending: CheckedContinuation<[PinkhaRevisionTextChange], Never>?
    private var arrived: CheckedContinuation<Void, Never>?

    func read() async -> [PinkhaRevisionTextChange] {
        await withCheckedContinuation { continuation in
            precondition(pending == nil)
            pending = continuation
            arrived?.resume()
            arrived = nil
        }
    }

    func waitForRequest() async {
        if pending != nil { return }
        await withCheckedContinuation { continuation in arrived = continuation }
    }

    func finish(_ rows: [PinkhaRevisionTextChange]) {
        let continuation = pending
        pending = nil
        continuation?.resume(returning: rows)
    }
}
