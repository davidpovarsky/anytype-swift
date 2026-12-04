import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// These tests use the original repository and pane. They do not mount the sheet.
@MainActor
final class PinkhaSourceComparisonIdentityTests: XCTestCase {
    private let captureID = UUID(uuidString: "00000000-0000-0000-0000-000000000061")!

    func testOneCaptureCanChangeItsCanonicalReadWithoutExposingTheOldPane() async throws {
        let gate = ComparisonIdentityReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let old = try source("Genesis 1")
        let current = try source("Exodus 1")
        XCTAssertEqual(old.id, current.id)
        XCTAssertNotEqual(PinkhaSourceComparisonInput(old), PinkhaSourceComparisonInput(current))
        let first = Task { await pane.load(old) }
        await gate.waitFor("Genesis 1")
        await gate.complete("Genesis 1", with: document("Genesis 1"))
        await first.value
        XCTAssertTrue(pane.matches(old))
        XCTAssertFalse(pane.matches(current), "The consumer must hide/refuse this already-loaded document")

        let second = Task { await pane.load(current) }
        await gate.waitFor("Exodus 1")
        XCTAssertTrue(pane.matches(current))
        XCTAssertFalse(pane.matches(old))
        XCTAssertNil(pane.document)
        XCTAssertTrue(pane.isLoading)
        await gate.complete("Exodus 1", with: document("Exodus 1"))
        await second.value
        XCTAssertEqual(pane.document?.canonicalRef, "Exodus 1")
        XCTAssertFalse(pane.isLoading)
        let calls = await gate.totalCalls
        XCTAssertEqual(calls, 2)
    }

    func testSameUUIDReplacementRejectsLateReadAndCancelledOldAdmission() async throws {
        let gate = ComparisonIdentityReadGate()
        let repository = TorahInspectorRepository(textFetcher: { ref, _ in try await gate.read(ref) })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let old = try source("Genesis 1")
        let current = try source("Exodus 1")
        let obsolete = Task { await pane.load(old) }
        await gate.waitFor("Genesis 1")
        let active = Task { await pane.load(current) }
        await gate.waitFor("Exodus 1")
        let expected = document("Exodus 1")
        await gate.complete("Exodus 1", with: expected)
        await active.value
        await gate.complete("Genesis 1", with: document("Genesis 1"))
        await obsolete.value
        XCTAssertEqual(pane.document, expected)
        XCTAssertTrue(pane.matches(current))
        XCTAssertFalse(pane.matches(old))

        // Model a superseded SwiftUI task that starts after it was cancelled.
        let alreadyCancelled = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            await pane.load(old)
        }
        await alreadyCancelled.value
        XCTAssertEqual(pane.document, expected)
        XCTAssertTrue(pane.matches(current))
        XCTAssertFalse(pane.matches(old))
        XCTAssertNil(pane.error)
        XCTAssertFalse(pane.isLoading)
        let calls = await gate.totalCalls
        XCTAssertEqual(calls, 2)
    }

    func testCapturedInputUsesExactPayloadAndOriginalEditionIdentity() async throws {
        let reads = ComparisonIdentityUnexpectedReads()
        let repository = TorahInspectorRepository(textFetcher: { _, _ in try await reads.fail() })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let original = try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}"))
        let variants = [
            try source("Genesis 1:1", excerpt: capture(text: "e\u{0301}")),
            try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", version: "Another recorded title")),
            try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", license: "Another recorded license")),
            try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", direction: "ltr")),
            try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", payload: "{\"source\":\"new\"}")),
            try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", generation: "generation-2"))
        ]
        XCTAssertEqual(original.excerpt?.text, variants[0].excerpt?.text,
                       "The regression deliberately uses canonically equal Swift strings")
        await pane.load(original)
        for current in variants {
            XCTAssertEqual(current.id, original.id)
            XCTAssertNotEqual(PinkhaSourceComparisonInput(current), PinkhaSourceComparisonInput(original))
            XCTAssertFalse(pane.matches(current))
        }
        let changed = variants[0]
        await pane.load(changed)
        XCTAssertTrue(pane.matches(changed))
        XCTAssertFalse(pane.matches(original))
        XCTAssertEqual(Data(try XCTUnwrap(pane.document?.segments.first?.text).utf8),
                       Data(try XCTUnwrap(changed.excerpt?.text).utf8))

        let legacyA = try source("Genesis 1:1", excerpt: capture(text: "\u{00E9}", generation: nil))
        let legacyB = try source("Genesis 1:1", excerpt: capture(text: "e\u{0301}", generation: nil))
        XCTAssertThrowsError(try legacyA.selection)
        XCTAssertThrowsError(try legacyB.selection)
        XCTAssertNotEqual(PinkhaSourceComparisonInput(legacyA), PinkhaSourceComparisonInput(legacyB),
                          "Unqualified retained excerpts still need distinct display identities")
        let calls = await reads.count
        XCTAssertEqual(calls, 0)
    }

    func testDisplayOnlyLabelsGroupsAndCollectionDatesKeepTheReadIdentity() async throws {
        let reads = ComparisonIdentityUnexpectedReads()
        let repository = TorahInspectorRepository(textFetcher: { _, _ in try await reads.fail() })
        let pane = PinkhaSourceComparisonPane(repository: repository)
        let original = try source("Genesis 1:1", excerpt: capture(text: "קטע מקורי"))
        let edited = try source("Genesis 1:1", excerpt: capture(text: "קטע מקורי",
            retrievedAt: Date(timeIntervalSince1970: 999)), group: "סוגיה אחרת", label: "שם תצוגה אחר",
            collectedAt: Date(timeIntervalSince1970: 456))
        XCTAssertNotEqual(original.group, edited.group)
        XCTAssertNotEqual(original.association.labelHe, edited.association.labelHe)
        XCTAssertNotEqual(original.collectedAt, edited.collectedAt)
        XCTAssertEqual(PinkhaSourceComparisonInput(original), PinkhaSourceComparisonInput(edited))
        await pane.load(original)
        XCTAssertTrue(pane.matches(edited), "A label edit must not trigger a source reread or reset scrolling")
        XCTAssertEqual(pane.document, original.capturedDocument)
        let calls = await reads.count
        XCTAssertEqual(calls, 0)
        await pane.load(nil)
        XCTAssertTrue(pane.matches(nil))
        XCTAssertFalse(pane.matches(edited))
        XCTAssertNil(pane.input)
        XCTAssertNil(pane.document)
    }

    private func source(_ reference: String, excerpt: TorahSourceTransfer? = nil,
                        group: String = "", label: String? = nil,
                        collectedAt: Date = Date(timeIntervalSince1970: 123)) throws -> PinkhaCollectedSource {
        try .init(id: captureID, association: .init(id: "original-relation", kind: .ref, role: .context,
            providerID: "sefaria", externalID: reference, canonicalKey: reference,
            labelHe: label ?? reference, labelEn: label ?? reference),
            excerpt: excerpt, permitsExcerptRetention: excerpt != nil,
            group: group, collectedAt: collectedAt)
    }

    private func capture(text: String, version: String = "Recorded edition", license: String = "CC-BY",
                         direction: String = "rtl", payload: String = "{}",
                         generation: String? = "generation-1",
                         retrievedAt: Date = Date(timeIntervalSince1970: 123)) -> TorahSourceTransfer {
        let context = generation.map {
            TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: "edition-1",
                profileID: "profile-1", generationID: $0, canonicalRef: "Genesis 1", sectionRef: "Genesis 1")
        }
        return .init(providerID: "sefaria", canonicalRef: "Genesis 1:1", hebrewRef: "בראשית א:א",
            sectionRef: "Genesis 1", text: text, versionTitle: version, license: license,
            direction: direction, rawProviderPayload: payload, retrievedAt: retrievedAt, sourceContext: context)
    }

    private func document(_ reference: String) -> TorahTextDocument {
        .init(providerID: "sefaria", requestedRef: reference, canonicalRef: reference, sectionRef: reference,
            segments: [.init(canonicalRef: "\(reference):1", text: "מקור \(reference)", ordinal: 0)],
            version: .init(language: "he", versionTitle: "Original edition", license: "CC-BY", direction: "rtl"))
    }
}

private actor ComparisonIdentityUnexpectedReads {
    enum Failure: Error { case unexpectedRead }
    private(set) var count = 0
    func fail() throws -> TorahTextDocument {
        count += 1
        throw Failure.unexpectedRead
    }
}

private actor ComparisonIdentityReadGate {
    private var pending: [Data: CheckedContinuation<TorahTextDocument, Error>] = [:]
    private var entered: Set<Data> = []
    private var waiters: [Data: [CheckedContinuation<Void, Never>]] = [:]
    private(set) var totalCalls = 0

    func read(_ ref: String) async throws -> TorahTextDocument {
        let key = Data(ref.utf8)
        return try await withCheckedThrowingContinuation { continuation in
            pending[key] = continuation
            totalCalls += 1
            entered.insert(key)
            for waiter in waiters.removeValue(forKey: key) ?? [] { waiter.resume() }
        }
    }

    func waitFor(_ ref: String) async {
        let key = Data(ref.utf8)
        if entered.contains(key) { return }
        await withCheckedContinuation { continuation in
            waiters[key, default: []].append(continuation)
        }
    }

    func complete(_ ref: String, with document: TorahTextDocument) {
        pending.removeValue(forKey: Data(ref.utf8))?.resume(returning: document)
    }
}
