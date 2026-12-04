import XCTest
@testable import PinkhaKit
import TorahInspectorCore

/// Exercises the production pane state with the original Inspector repository.
/// Mounted comparison layout and device interaction remain separate acceptance.
@MainActor
final class PinkhaSourceComparisonPaneTests: XCTestCase {
    private func source(_ ref: String) throws -> PinkhaCollectedSource {
        try PinkhaCollectedSource(association: .init(
            id: ref, kind: .ref, role: .context, providerID: "sefaria",
            externalID: ref, canonicalKey: ref, labelHe: ref, labelEn: ref))
    }

    private func document(_ ref: String) -> TorahTextDocument {
        .init(providerID: "sefaria", requestedRef: ref, canonicalRef: ref,
              sectionRef: ref,
              segments: [.init(canonicalRef: "\(ref):1", text: "טקסט \(ref)", ordinal: 0)],
              version: .init(language: "he", versionTitle: "Original edition",
                             license: "CC-BY", direction: "rtl"))
    }

    func testOneFailedPaneRetainsOtherSourceAndRetriesOnlyFailure() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let left = PinkhaSourceComparisonPane(repository: repository)
        let right = PinkhaSourceComparisonPane(repository: repository)
        let first = try source("Genesis 1")
        let second = try source("Exodus 1")
        let firstDocument = document("Genesis 1")
        let secondDocument = document("Exodus 1")

        let firstRead = Task { await left.load(first) }
        let secondRead = Task { await right.load(second) }
        await gate.waitForRequest("Genesis 1")
        await gate.waitForRequest("Exodus 1")
        await gate.succeed("Genesis 1", with: firstDocument)
        await gate.fail("Exodus 1")
        await firstRead.value
        await secondRead.value

        XCTAssertEqual(left.document, firstDocument)
        XCTAssertNil(left.error)
        XCTAssertFalse(left.isLoading)
        XCTAssertNil(right.document)
        XCTAssertEqual(right.error as? ComparisonReadFailure, .unavailable)
        XCTAssertFalse(right.isLoading)

        let retry = Task { await right.load(second) }
        await gate.waitForRequest("Exodus 1", count: 2)
        XCTAssertEqual(left.document, firstDocument)
        XCTAssertFalse(left.isLoading)
        XCTAssertNil(right.error)
        XCTAssertTrue(right.isLoading)
        await gate.succeed("Exodus 1", with: secondDocument)
        await retry.value

        XCTAssertEqual(left.document, firstDocument)
        XCTAssertEqual(right.document, secondDocument)
        XCTAssertNil(right.error)
        let firstCalls = await gate.callCount("Genesis 1")
        let secondCalls = await gate.callCount("Exodus 1")
        XCTAssertEqual(firstCalls, 1)
        XCTAssertEqual(secondCalls, 2)
    }

    func testSupersededSuccessCannotReplaceCurrentSource() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let old = try source("Genesis 1")
        let current = try source("Exodus 1")
        let oldRead = Task { await pane.load(old) }
        await gate.waitForRequest("Genesis 1")
        let currentRead = Task { await pane.load(current) }
        await gate.waitForRequest("Exodus 1")
        let currentDocument = document("Exodus 1")
        await gate.succeed("Exodus 1", with: currentDocument)
        await currentRead.value
        await gate.succeed("Genesis 1", with: document("Genesis 1"))
        await oldRead.value

        XCTAssertEqual(pane.sourceID, current.id)
        XCTAssertEqual(pane.document, currentDocument)
        XCTAssertNil(pane.error)
        XCTAssertFalse(pane.isLoading)
    }

    func testSupersededFailureCannotEndCurrentLoadingOrShowOldError() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let old = try source("Genesis 1")
        let current = try source("Exodus 1")
        let oldRead = Task { await pane.load(old) }
        await gate.waitForRequest("Genesis 1")
        let currentRead = Task { await pane.load(current) }
        await gate.waitForRequest("Exodus 1")
        await gate.fail("Genesis 1")
        await oldRead.value

        XCTAssertEqual(pane.sourceID, current.id)
        XCTAssertTrue(pane.isLoading)
        XCTAssertNil(pane.error)
        XCTAssertNil(pane.document)
        await gate.succeed("Exodus 1", with: document("Exodus 1"))
        await currentRead.value
        XCTAssertEqual(pane.document?.canonicalRef, "Exodus 1")
        XCTAssertFalse(pane.isLoading)
    }

    func testCancellingOnePaneDoesNotCancelOriginalSharedRead() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let first = PinkhaSourceComparisonPane(repository: repository)
        let second = PinkhaSourceComparisonPane(repository: repository)
        let item = try source("Genesis 1")
        let firstRead = Task { await first.load(item) }
        await gate.waitForRequest("Genesis 1")
        let secondEntered = expectation(description: "Second pane begins original shared read")
        let secondRead = Task {
            secondEntered.fulfill()
            await second.load(item)
        }
        await fulfillment(of: [secondEntered], timeout: 2)
        XCTAssertTrue(second.isLoading)
        firstRead.cancel()
        let expected = document("Genesis 1")
        await gate.succeed("Genesis 1", with: expected)
        await firstRead.value
        await secondRead.value

        XCTAssertNil(first.document)
        XCTAssertNil(first.error)
        XCTAssertFalse(first.isLoading)
        XCTAssertEqual(second.document, expected)
        XCTAssertNil(second.error)
        XCTAssertFalse(second.isLoading)
        let calls = await gate.callCount("Genesis 1")
        XCTAssertEqual(calls, 1)
    }

    func testLeavingOrClearingPaneRejectsPendingPresentation() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let item = try source("Genesis 1")
        let read = Task { await pane.load(item) }
        await gate.waitForRequest("Genesis 1")
        pane.invalidate()
        XCTAssertFalse(pane.isLoading)
        await pane.load(nil)
        await gate.succeed("Genesis 1", with: document("Genesis 1"))
        await read.value

        XCTAssertNil(pane.sourceID)
        XCTAssertNil(pane.document)
        XCTAssertNil(pane.error)
        XCTAssertFalse(pane.isLoading)
    }

    func testCapturedEditionsAndLegacyExcerptDisplayWithoutReplacementFetch() async throws {
        let gate = ComparisonReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let left = PinkhaSourceComparisonPane(repository: repository)
        let right = PinkhaSourceComparisonPane(repository: repository)
        func captured(edition: String?, text: String) throws -> PinkhaCollectedSource {
            let context = edition.map {
                TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
                    editionID: $0, profileID: "original-profile", generationID: "installation-1",
                    canonicalRef: "Genesis 1", sectionRef: "Genesis 1")
            }
            let original = try source("Genesis 1:1")
            let excerpt = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
                hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
                versionTitle: "Same displayed title", license: "CC-BY", direction: "rtl",
                rawProviderPayload: "original payload \(edition ?? "legacy")", sourceContext: context)
            return try PinkhaCollectedSource(association: original.association, excerpt: excerpt,
                                             permitsExcerptRetention: true)
        }
        let first = try captured(edition: "edition-A", text: "נוסח א")
        let second = try captured(edition: "edition-B", text: "נוסח ב")
        await left.load(first)
        await right.load(second)
        XCTAssertEqual(left.document, first.capturedDocument)
        XCTAssertEqual(right.document, second.capturedDocument)
        XCTAssertNotEqual(left.document?.resolvedSource, right.document?.resolvedSource)
        XCTAssertEqual(left.document?.version.license, "CC-BY")
        XCTAssertEqual(right.document?.version.direction, "rtl")
        XCTAssertEqual(try second.readingSelection(document: right.document,
                       preferredSegmentRef: "Genesis 1:1").sourceContext, second.sourceContext)

        let legacy = try captured(edition: nil, text: "קטע שנשמר")
        await right.load(legacy)
        XCTAssertEqual(right.document, legacy.capturedDocument)
        XCTAssertNil(right.error)
        XCTAssertThrowsError(try legacy.readingSelection(document: right.document)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
        let calls = await gate.totalCalls
        XCTAssertEqual(calls, 0)
    }
}

private enum ComparisonReadFailure: Error {
    case unavailable
}

/// Each provider reply is controlled independently; no clock or network polling.
private actor ComparisonReadGate {
    private var pending: [String: [CheckedContinuation<TorahTextDocument, Error>]] = [:]
    private var counts: [String: Int] = [:]
    private var waiting: [String: [(Int, CheckedContinuation<Void, Never>)]] = [:]

    var totalCalls: Int { counts.values.reduce(0, +) }

    func callCount(_ ref: String) -> Int { counts[ref, default: 0] }

    func read(_ ref: String) async throws -> TorahTextDocument {
        try await withCheckedThrowingContinuation { continuation in
            pending[ref, default: []].append(continuation)
            counts[ref, default: 0] += 1
            let count = counts[ref, default: 0]
            let ready = waiting[ref, default: []].filter { $0.0 <= count }
            waiting[ref] = waiting[ref, default: []].filter { $0.0 > count }
            for (_, waiter) in ready { waiter.resume() }
        }
    }

    func waitForRequest(_ ref: String, count: Int = 1) async {
        if counts[ref, default: 0] >= count { return }
        await withCheckedContinuation { continuation in
            waiting[ref, default: []].append((count, continuation))
        }
    }

    func succeed(_ ref: String, with document: TorahTextDocument) {
        pending[ref]?.removeFirst().resume(returning: document)
    }

    func fail(_ ref: String) {
        pending[ref]?.removeFirst().resume(throwing: ComparisonReadFailure.unavailable)
    }
}
