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
