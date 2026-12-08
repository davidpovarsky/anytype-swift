import XCTest
@testable import PinkhaKit

@MainActor
final class PinkhaRevisionBookmarksTests: XCTestCase {
    func testNativeRevisionNamesSurviveStoreRecreation() async throws {
        let metadata = RevisionMetadataFixture()
        let first = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let name = try await first.save(nativeRevisionID: "native-revision-17", name: "לפני שינוי המהלך")
        let reopened = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let entries = try await reopened.list()
        XCTAssertEqual(entries, [name])
        XCTAssertEqual(entries.first?.nativeRevisionID, "native-revision-17")
        XCTAssertFalse(metadata.value?.contains("documentBody") ?? true)
    }

    func testUnknownMetadataRemainsUntouched() async throws {
        let raw = "{\"schema\":2,\"bookmarks\":[],\"future\":true}"
        let metadata = RevisionMetadataFixture(value: raw)
        do { _ = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").save(nativeRevisionID: "r1", name: "first"); XCTFail() }
        catch { XCTAssertEqual(error as? PinkhaRevisionError, .unsupportedMetadata) }
        XCTAssertEqual(metadata.value, raw)
        XCTAssertEqual(metadata.writes, 0)
    }

    func testConcurrentMetadataMutationIsNotOverwritten() async throws {
        let metadata = RevisionMetadataFixture()
        metadata.rejectNextWrite = true
        do { _ = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").save(nativeRevisionID: "r1", name: "first"); XCTFail() }
        catch { XCTAssertEqual(error as? RevisionMetadataFixture.Failure, .conflict) }
        XCTAssertNil(metadata.value)
        XCTAssertEqual(metadata.writes, 0)
    }

    func testRecoveryNamesMergeAfterNativeRestoreWithoutRemovingExistingNames() async throws {
        let metadata = RevisionMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let old = try await store.save(nativeRevisionID: "old", name: "מקורי")
        let restoredMetadata = metadata.value
        let recovery = try await store.save(nativeRevisionID: "current", name: "לפני שחזור")
        metadata.value = restoredMetadata
        try await store.merge([old, recovery])
        try await store.merge([old, recovery])
        let entries = try await store.list()
        XCTAssertEqual(entries, [old, recovery])
    }

    func testBlankEditionAndMissingNativeRevisionAreRejectedWithoutWrites() async throws {
        let metadata = RevisionMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        do { _ = try await store.save(nativeRevisionID: "r", name: "   "); XCTFail() }
        catch { XCTAssertEqual(error as? PinkhaRevisionError, .invalidName) }
        do { _ = try await store.save(nativeRevisionID: "", name: "x"); XCTFail() }
        catch { XCTAssertEqual(error as? PinkhaRevisionError, .invalidRevision) }
        XCTAssertEqual(metadata.writes, 0)
    }

    func testRevisionComparisonRetainsHebrewAndDetectsMoveEditRemoval() throws {
        let before: [PinkhaRevisionTextBlock] = [.init(id: "a", text: "בְּרֵאשִׁית"), .init(id: "b", text: "שאלה"), .init(id: "c", text: "remove")]
        let after: [PinkhaRevisionTextBlock] = [.init(id: "b", text: "תשובה"), .init(id: "a", text: "בְּרֵאשִׁית"), .init(id: "d", text: "English")]
        let changes = try PinkhaRevisionComparison.changes(before: before, after: after)
        XCTAssertEqual(changes.count, 4)
        XCTAssertEqual(changes.first(where: { $0.id == "a" })?.before, "בְּרֵאשִׁית")
        XCTAssertTrue(changes.first(where: { $0.id == "b" })?.moved ?? false)
        XCTAssertNil(changes.first(where: { $0.id == "c" })?.after)
        XCTAssertNil(changes.first(where: { $0.id == "d" })?.before)
    }

    func testDuplicateNativeBlockIDsAreRejected() {
        XCTAssertThrowsError(try PinkhaRevisionComparison.changes(before: [.init(id: "a", text: "1"), .init(id: "a", text: "2")], after: []))
    }

    func testSaveRejectsUnreadableMetadataBudgetWithoutMutation() async throws {
        let input = try metadataBudgetFixture()
        let metadata = RevisionMetadataFixture(value: input.raw)
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let before = try await store.list()
        XCTAssertEqual(before.map(\.id), input.bookmarks.map(\.id))
        do {
            _ = try await store.save(nativeRevisionID: "native-revision-new", name: input.addition.name)
            XCTFail("A save must refuse bytes that the same store cannot reopen")
        } catch {
            XCTAssertEqual(error as? PinkhaRevisionError, .unsupportedMetadata)
        }
        XCTAssertEqual(metadata.writes, 0)
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(input.raw.utf8) == true,
                      "Rejected saves must preserve the original metadata bytes")
        XCTAssertLessThanOrEqual(metadata.value?.utf8.count ?? 0, 262_144)
        let reopened = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        XCTAssertEqual(reopened.map(\.id), before.map(\.id))
    }

    func testMergeRejectsUnreadableMetadataBudgetWithoutMutation() async throws {
        let input = try metadataBudgetFixture()
        let metadata = RevisionMetadataFixture(value: input.raw)
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        do {
            try await store.merge([input.addition])
            XCTFail("A merge must refuse bytes that the same store cannot reopen")
        } catch {
            XCTAssertEqual(error as? PinkhaRevisionError, .unsupportedMetadata)
        }
        XCTAssertEqual(metadata.writes, 0)
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(input.raw.utf8) == true)
        let reopened = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        XCTAssertEqual(reopened.map(\.id), input.bookmarks.map(\.id))
    }

    func testUnderMetadataBudgetPreservesMultiscalarNamesAcrossReopenAndRemove() async throws {
        let input = try metadataBudgetFixture()
        let starting = Array(input.bookmarks.dropLast(2))
        let raw = try metadataWire(starting)
        let metadata = RevisionMetadataFixture(value: raw)
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let added = try await store.save(nativeRevisionID: "native-revision-new", name: input.addition.name)
        XCTAssertEqual(metadata.writes, 1)
        XCTAssertLessThanOrEqual(try XCTUnwrap(metadata.value).utf8.count, 262_144)
        let reopened = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let entries = try await reopened.list()
        XCTAssertEqual(entries.map(\.id), starting.map(\.id) + [added.id])
        XCTAssertTrue(try XCTUnwrap(entries.last).name.utf8.elementsEqual(input.addition.name.utf8))
        try await reopened.remove(id: added.id)
        XCTAssertEqual(metadata.writes, 2)
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(raw.utf8) == true,
                      "A normal removal must preserve the exact prior names and native revisions")
    }


    func testRevisionComparisonDetectsByteDistinctCanonicalText() throws {
        let cases: [(String, String, String)] = [
            ("Hebrew presentation form", "\u{fb2a}", "\u{05e9}\u{05c1}"),
            ("Hebrew niqqud order", "\u{05e9}\u{05c1}\u{05b8}", "\u{05e9}\u{05b8}\u{05c1}"),
            ("Latin composed accent", "\u{00e9}", "e\u{0301}")
        ]
        for (label, previous, current) in cases {
            XCTAssertEqual(previous, current, label + ": these are canonically equivalent Swift strings")
            XCTAssertFalse(previous.utf8.elementsEqual(current.utf8), label + ": native bytes differ")
            let before = [PinkhaRevisionTextBlock(id: "native-block", text: previous)]
            let after = [PinkhaRevisionTextBlock(id: "native-block", text: current)]
            let changes = try PinkhaRevisionComparison.changes(before: before, after: after)
            XCTAssertEqual(changes.count, 1, label + ": byte-distinct native revision text must be visible")
            if let change = changes.first {
                XCTAssertEqual(change.id, "native-block")
                XCTAssertTrue(change.before?.utf8.elementsEqual(previous.utf8) == true)
                XCTAssertTrue(change.after?.utf8.elementsEqual(current.utf8) == true)
                XCTAssertFalse(change.moved)
            }
            XCTAssertTrue(try PinkhaRevisionComparison.changes(before: before, after: before).isEmpty,
                          label + ": byte-identical text is unchanged")
            XCTAssertTrue(before[0].text.utf8.elementsEqual(previous.utf8))
            XCTAssertTrue(after[0].text.utf8.elementsEqual(current.utf8))
        }
    }

    func testRevisionComparisonPreservesEmptyAndMovedNativeChanges() throws {
        let previous = "\u{fb2a}", current = "\u{05e9}\u{05c1}"
        let before: [PinkhaRevisionTextBlock] = [
            .init(id: "removed-empty", text: ""),
            .init(id: "a", text: previous),
            .init(id: "b", text: "שָׁלוֹם 📖"),
            .init(id: "unchanged-empty", text: "")
        ]
        let after: [PinkhaRevisionTextBlock] = [
            .init(id: "added-empty", text: ""),
            .init(id: "b", text: "שָׁלוֹם 📖"),
            .init(id: "a", text: current),
            .init(id: "unchanged-empty", text: "")
        ]
        let changes = try PinkhaRevisionComparison.changes(before: before, after: after)
        XCTAssertEqual(changes.map(\.id), ["added-empty", "b", "a", "removed-empty"])
        let added = try XCTUnwrap(changes.first)
        XCTAssertNil(added.before)
        XCTAssertEqual(added.after, "")
        XCTAssertFalse(added.moved)
        let removed = try XCTUnwrap(changes.last)
        XCTAssertEqual(removed.before, "")
        XCTAssertNil(removed.after)
        XCTAssertFalse(removed.moved)
        let changed = try XCTUnwrap(changes.first { $0.id == "a" })
        XCTAssertTrue(changed.before?.utf8.elementsEqual(previous.utf8) == true)
        XCTAssertTrue(changed.after?.utf8.elementsEqual(current.utf8) == true)
        XCTAssertTrue(changed.moved)
        XCTAssertTrue(try XCTUnwrap(changes.first { $0.id == "b" }).moved)
        XCTAssertFalse(changes.contains { $0.id == "unchanged-empty" })
    }

    func testMergeRejectsEmptyBookmarkIDBeforeFirstMetadataWrite() async throws {
        let metadata = RevisionMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let invalid = PinkhaRevisionBookmark(
            id: "", nativeRevisionID: "native-revision-recovery", name: "לפני שחזור",
            createdAt: Date(timeIntervalSinceReferenceDate: 17))

        do {
            try await store.merge([invalid])
            XCTFail("A successful merge must never make the original metadata unreadable")
        } catch {
            XCTAssertEqual(error as? PinkhaRevisionError, .invalidRevision)
        }

        XCTAssertEqual(metadata.writes, 0)
        XCTAssertNil(metadata.value, "Refusing an invalid recovery identity must not create metadata")
        let reopened = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        XCTAssertTrue(reopened.isEmpty)
    }

    func testMergeRejectsEmptyBookmarkIDWithoutChangingRecoveryBytes() async throws {
        let original = PinkhaRevisionBookmark(
            id: "recovery-existing", nativeRevisionID: "native-before-restore",
            name: "שָׁלוֹם — מקור 📖", createdAt: Date(timeIntervalSinceReferenceDate: 23))
        let accepted = PinkhaRevisionBookmark(
            id: "recovery-new", nativeRevisionID: "native-current",
            name: "אחרי שינוי", createdAt: Date(timeIntervalSinceReferenceDate: 29))
        let invalid = PinkhaRevisionBookmark(
            id: "", nativeRevisionID: "native-current",
            name: "שם תקין", createdAt: Date(timeIntervalSinceReferenceDate: 31))
        let originalBytes = try metadataWire([original])

        // Neither an earlier nor a later valid addition may be partially persisted.
        for additions in [[invalid, accepted], [accepted, invalid]] {
            let metadata = RevisionMetadataFixture(value: originalBytes)
            let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
            let before = try await store.list()
            XCTAssertEqual(before, [original])

            do {
                try await store.merge(additions)
                XCTFail("The complete recovery merge must be refused before the original CAS")
            } catch {
                XCTAssertEqual(error as? PinkhaRevisionError, .invalidRevision)
            }

            XCTAssertEqual(metadata.writes, 0)
            XCTAssertTrue(metadata.value?.utf8.elementsEqual(originalBytes.utf8) == true)
            let reopened = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
            XCTAssertEqual(reopened, [original])
            XCTAssertTrue(try XCTUnwrap(reopened.first).name.utf8.elementsEqual(original.name.utf8))
        }
    }

    func testMergeKeepsOpaqueNonemptyBookmarkIDsAcrossReopenRetryAndRemove() async throws {
        let metadata = RevisionMetadataFixture()
        let first = PinkhaRevisionBookmark(
            id: "legacy:מהדורה/א", nativeRevisionID: "native-revision-before",
            name: "מָקוֹר 📖", createdAt: Date(timeIntervalSinceReferenceDate: 41))
        let recovery = PinkhaRevisionBookmark(
            id: "recovery/ב:42", nativeRevisionID: "native-revision-current",
            name: "לפני השחזור", createdAt: Date(timeIntervalSinceReferenceDate: 43))
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")

        try await store.merge([first, recovery])
        let acknowledgedBytes = try XCTUnwrap(metadata.value)
        let reopened = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let initialEntries = try await reopened.list()
        XCTAssertEqual(initialEntries, [first, recovery])
        XCTAssertEqual(metadata.writes, 1)

        // Keep original opaque IDs and retry semantics; do not impose a UUID format.
        try await reopened.merge([first, recovery])
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(acknowledgedBytes.utf8) == true)
        let retriedEntries = try await reopened.list()
        XCTAssertEqual(retriedEntries, [first, recovery])
        XCTAssertEqual(metadata.writes, 2)

        try await reopened.remove(id: recovery.id)
        let remaining = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        XCTAssertEqual(remaining, [first])
        XCTAssertTrue(try XCTUnwrap(remaining.first).id.utf8.elementsEqual(first.id.utf8))
        XCTAssertTrue(try XCTUnwrap(remaining.first).name.utf8.elementsEqual(first.name.utf8))
        XCTAssertEqual(metadata.writes, 3)
    }

    private struct MetadataBudgetFixture {
        let bookmarks: [PinkhaRevisionBookmark]
        let addition: PinkhaRevisionBookmark
        let raw: String
    }

    private func metadataBudgetFixture() throws -> MetadataBudgetFixture {
        let name = String(repeating: "👨‍👩‍👧‍👦", count: 120)
        XCTAssertEqual(name.count, 120)
        var bookmarks: [PinkhaRevisionBookmark] = []
        for index in 0..<256 {
            let addition = PinkhaRevisionBookmark(
                id: "bookmark-\(index)", nativeRevisionID: "native-revision-\(index)",
                name: name, createdAt: Date(timeIntervalSinceReferenceDate: 0))
            let candidate = try metadataWire(bookmarks + [addition])
            if candidate.utf8.count > 262_144 {
                XCTAssertGreaterThan(bookmarks.count, 2)
                XCTAssertLessThan(bookmarks.count + 1, 256)
                let raw = try metadataWire(bookmarks)
                XCTAssertLessThanOrEqual(raw.utf8.count, 262_144)
                return .init(bookmarks: bookmarks, addition: addition, raw: raw)
            }
            bookmarks.append(addition)
        }
        throw PinkhaRevisionError.tooManyBookmarks
    }

    private func metadataWire(_ bookmarks: [PinkhaRevisionBookmark]) throws -> String {
        let rows: [[String: Any]] = bookmarks.map {
            ["id": $0.id, "nativeRevisionID": $0.nativeRevisionID,
             "name": $0.name, "createdAt": $0.createdAt.timeIntervalSinceReferenceDate]
        }
        let data = try JSONSerialization.data(withJSONObject: ["schema": 1, "bookmarks": rows],
                                               options: [.sortedKeys])
        return String(decoding: data, as: UTF8.self)
    }
}

@MainActor
private final class RevisionMetadataFixture: PinkhaResearchMetadataStore {
    enum Failure: Error, Equatable { case conflict }
    var value: String?
    var writes = 0
    var rejectNextWrite = false
    init(value: String? = nil) { self.value = value }
    func read(blockID: String, key: String) async throws -> String? { value }
    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        guard !rejectNextWrite, value == expected else { throw Failure.conflict }
        value = replacement; writes += 1
    }
    func liveBlockIDs() async throws -> Set<String> { ["o"] }
}
