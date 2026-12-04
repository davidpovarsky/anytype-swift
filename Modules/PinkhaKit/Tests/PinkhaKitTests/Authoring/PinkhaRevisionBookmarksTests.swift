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
