import Foundation
import XCTest
import AnytypeCore
#if canImport(Anytype)
@testable import Anytype
#else
@testable import OriginalQuickCaptureStorageValidation
#endif

final class QuickCaptureDraftStorageTests: XCTestCase {
    func testConcurrentSpacesKeepEveryDraftPointer() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let storage = fixture.makeStorage()
        let expected = Dictionary(uniqueKeysWithValues: (0..<256).map {
            ("space-\($0)", "draft-\($0)-שָׁלוֹם")
        })

        DispatchQueue.concurrentPerform(iterations: 8) { worker in
            for offset in 0..<32 {
                let index = worker * 32 + offset
                storage.setDraftObjectId("draft-\(index)-שָׁלוֹם", spaceId: "space-\(index)")
            }
        }

        XCTAssertEqual(Set(storage.draftObjectIds()), Set(expected.values))
        XCTAssertEqual(try fixture.persistedDrafts(), expected)
        for (space, object) in expected {
            XCTAssertEqual(storage.draftObjectId(spaceId: space), object)
        }
    }

    func testIndependentInstancesPreserveEachOthersSpaceUpdates() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let first = fixture.makeStorage()
        let second = fixture.makeStorage()

        first.setDraftObjectId("draft-a", spaceId: "space-a")
        second.setDraftObjectId("draft-b", spaceId: "space-b")

        let expected = ["space-a": "draft-a", "space-b": "draft-b"]
        XCTAssertEqual(Set(first.draftObjectIds()), Set(expected.values))
        XCTAssertEqual(Set(second.draftObjectIds()), Set(expected.values))
        XCTAssertEqual(try fixture.persistedDrafts(), expected)
    }

    func testIndependentInstanceReadsCurrentReplacement() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let first = fixture.makeStorage()
        let second = fixture.makeStorage()

        first.setDraftObjectId("old-native-id", spaceId: "same-space")
        XCTAssertEqual(second.draftObjectId(spaceId: "same-space"), "old-native-id")
        first.setDraftObjectId("new-native-id", spaceId: "same-space")
        XCTAssertEqual(second.draftObjectId(spaceId: "same-space"), "new-native-id")
        XCTAssertEqual(try fixture.persistedDrafts(), ["same-space": "new-native-id"])
    }

    func testIntentionalNilOnlyRemovesItsRequestedSpace() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let storage = fixture.makeStorage()

        storage.setDraftObjectId("draft-a", spaceId: "space-a")
        storage.setDraftObjectId("draft-b", spaceId: "space-b")
        let priorSnapshot = Set(storage.draftObjectIds())
        storage.setDraftObjectId(nil, spaceId: "space-a")

        XCTAssertNil(storage.draftObjectId(spaceId: "space-a"))
        XCTAssertEqual(storage.draftObjectId(spaceId: "space-b"), "draft-b")
        XCTAssertEqual(priorSnapshot, ["draft-a", "draft-b"])
        XCTAssertEqual(try fixture.persistedDrafts(), ["space-b": "draft-b"])
    }

    func testOriginalCodablePointersSurviveFreshWrapperReopen() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let storage = fixture.makeStorage()
        let pairs = [
            "space-אב": "object-%2F-👩🏽‍💻",
            "space-%25": "object-cafe\u{0301}",
            "space-ג": "object-with-exact-case-Aa"
        ]
        for (space, object) in pairs {
            storage.setDraftObjectId(object, spaceId: space)
        }

        let reopened = fixture.makeStorage()
        XCTAssertEqual(Set(reopened.draftObjectIds()), Set(pairs.values))
        XCTAssertEqual(try fixture.persistedDrafts(), pairs)
        for (space, object) in pairs {
            XCTAssertEqual(
                Array(reopened.draftObjectId(spaceId: space)!.utf8),
                Array(object.utf8)
            )
        }
    }

    func testDefaultsResetDoesNotResurrectEarlierSessionPointers() throws {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let earlier = fixture.makeStorage()
        earlier.setDraftObjectId("retired-draft", spaceId: "retired-space")

        UserDefaults.standard.removeObject(forKey: fixture.draftsKey)
        let current = fixture.makeStorage()
        XCTAssertNil(current.draftObjectId(spaceId: "retired-space"))
        XCTAssertNil(earlier.draftObjectId(spaceId: "retired-space"))
        current.setDraftObjectId("new-draft", spaceId: "new-space")
        earlier.setDraftObjectId("other-current-draft", spaceId: "other-space")

        XCTAssertEqual(try fixture.persistedDrafts(), [
            "new-space": "new-draft", "other-space": "other-current-draft"
        ])
    }

    func testLastCaptureSpaceReadsThePersistedIdentityAfterReset() {
        let fixture = DraftPointerPreferences()
        defer { fixture.removeOwnedKeys() }
        let first = fixture.makeStorage()
        let second = fixture.makeStorage()
        XCTAssertNil(first.lastCaptureSpaceId())

        let identity = "space-%2F-שָׁלוֹם"
        first.setLastCaptureSpaceId(identity)
        XCTAssertEqual(second.lastCaptureSpaceId(), identity)
        UserDefaults.standard.removeObject(forKey: fixture.lastSpaceKey)
        XCTAssertNil(first.lastCaptureSpaceId())
        XCTAssertNil(second.lastCaptureSpaceId())
    }
}

private struct DraftPointerPreferences: Sendable {
    let draftsKey = "NEXT.QuickCaptureDraftTests.\(UUID().uuidString).drafts"
    let lastSpaceKey = "NEXT.QuickCaptureDraftTests.\(UUID().uuidString).lastSpace"

    func makeStorage() -> QuickCaptureDraftStorage {
        QuickCaptureDraftStorage(draftsKey: draftsKey, lastSpaceKey: lastSpaceKey)
    }

    func persistedDrafts() throws -> [String: String] {
        guard let bytes = UserDefaults.standard.data(forKey: draftsKey) else { return [:] }
        return try JSONDecoder().decode([String: String].self, from: bytes)
    }

    func removeOwnedKeys() {
        UserDefaults.standard.removeObject(forKey: draftsKey)
        UserDefaults.standard.removeObject(forKey: lastSpaceKey)
    }
}
