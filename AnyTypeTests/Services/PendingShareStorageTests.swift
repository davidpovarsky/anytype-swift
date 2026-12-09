import XCTest
import Foundation
#if canImport(OriginalPendingShareValidation)
@testable import OriginalPendingShareValidation
#else
@testable import Anytype
#endif

@MainActor
final class PendingShareStorageTests: XCTestCase {
    func testProgressUsesCurrentMembersAndKeepsTheOriginalSchema() async throws {
        try await withOwnedDefaults { defaults, first, _ in
            first.savePendingState(state("space-a", ["a", "b"], make: true, invite: true))
            first.savePendingState(state("space-other", ["unrelated"], make: true, invite: false))
            // The current record was reduced after the service captured its input.
            first.savePendingState(state("space-a", ["b"], make: true, invite: true))
            let updated = try XCTUnwrap(first.applyProgress(.madeShareable, for: "space-a"))
            XCTAssertEqual(updated.identities.map(\.identity), ["b"])
            XCTAssertFalse(updated.needsMakeShareable)
            XCTAssertTrue(updated.needsGenerateInvite)
            XCTAssertEqual(first.pendingState(for: "space-other"), state("space-other", ["unrelated"], make: true, invite: false))

            let raw = try XCTUnwrap(defaults.data(forKey: "PendingShareStates"))
            let records = try XCTUnwrap(JSONSerialization.jsonObject(with: raw) as? [[String: Any]])
            for record in records {
                XCTAssertEqual(Set(record.keys), ["spaceId", "identities", "needsMakeShareable", "needsGenerateInvite"])
            }
        }
    }

    func testProgressNeverCreatesOrRestoresAnAbsentRecord() async throws {
        try await withOwnedDefaults { defaults, first, _ in
            XCTAssertNil(defaults.data(forKey: "PendingShareStates"))
            XCTAssertNil(first.applyProgress(.madeShareable, for: "missing"))
            XCTAssertNil(first.applyProgress(.inviteAvailable, for: "missing"))
            XCTAssertNil(first.applyProgress(.confirmedIdentities(["a"]), for: "missing"))
            XCTAssertNil(defaults.data(forKey: "PendingShareStates"))

            first.savePendingState(state("removed", ["a"], make: true, invite: true))
            first.removePendingState(for: "removed")
            let bytes = try XCTUnwrap(defaults.data(forKey: "PendingShareStates"))
            XCTAssertNil(first.applyProgress(.inviteAvailable, for: "removed"))
            XCTAssertEqual(defaults.data(forKey: "PendingShareStates"), bytes)
        }
    }

    func testConfirmedIdentityUsesExactBytesAndPreservesRemainingOrderAndMetadata() async throws {
        try await withOwnedDefaults { _, first, _ in
            let composed = "\u{00e9}"
            let decomposed = "e\u{0301}"
            let original = PendingShareState(
                spaceId: "exact",
                identities: [
                    PendingIdentity(identity: composed, name: "first", globalName: "first-global", icon: nil),
                    PendingIdentity(identity: decomposed, name: "שֵׁם שני", globalName: "second-global", icon: nil),
                    PendingIdentity(identity: "last", name: "third", globalName: "third-global", icon: nil)
                ],
                needsMakeShareable: false, needsGenerateInvite: false
            )
            first.savePendingState(original)
            let remaining = try XCTUnwrap(first.applyProgress(.confirmedIdentities([composed]), for: "exact"))
            XCTAssertEqual(remaining.identities.count, 2)
            XCTAssertEqual(Data(remaining.identities[0].identity.utf8), Data(decomposed.utf8))
            XCTAssertEqual(remaining.identities[0].name, "שֵׁם שני")
            XCTAssertEqual(remaining.identities[0].globalName, "second-global")
            XCTAssertNil(remaining.identities[0].icon)
            XCTAssertEqual(remaining.identities[1].identity, "last")
        }
    }

    func testConcurrentOriginalInstancesPreserveAllSpacesAndKnownProgress() async throws {
        try await withOwnedDefaults { _, first, second in
            // Real UserDefaults and original storage instances share the same
            // owned suite. This proves only process-local transactions.
            await withTaskGroup(of: Void.self) { group in
                for writer in 0..<2 {
                    let storage = writer == 0 ? first : second
                    group.addTask {
                        for index in 0..<32 {
                            let id = "space-\(writer)-\(index)"
                            storage.savePendingState(PendingShareState(
                                spaceId: id,
                                identities: [PendingIdentity(identity: "member-\(id)", name: id, globalName: id, icon: nil)],
                                needsMakeShareable: true, needsGenerateInvite: true
                            ))
                            _ = storage.applyProgress(.madeShareable, for: id)
                        }
                    }
                }
            }
            for writer in 0..<2 {
                for index in 0..<32 {
                    let id = "space-\(writer)-\(index)"
                    let current = try XCTUnwrap(first.pendingState(for: id))
                    XCTAssertEqual(current.identities.map(\.identity), ["member-\(id)"])
                    XCTAssertFalse(current.needsMakeShareable)
                    XCTAssertTrue(current.needsGenerateInvite)
                    XCTAssertEqual(second.pendingState(for: id), current)
                }
            }
        }
    }

    func testIndependentStepAndMemberProgressOnlyRemoveACompletedCurrentRecord() async throws {
        try await withOwnedDefaults { _, first, second in
            first.savePendingState(state("space", ["a", "b"], make: true, invite: true))
            XCTAssertNotNil(first.applyProgress(.confirmedIdentities(["a"]), for: "space"))
            XCTAssertNotNil(second.applyProgress(.inviteAvailable, for: "space"))
            let pending = try XCTUnwrap(first.pendingState(for: "space"))
            XCTAssertEqual(pending.identities.map(\.identity), ["b"])
            XCTAssertTrue(pending.needsMakeShareable)
            XCTAssertFalse(pending.needsGenerateInvite)
            XCTAssertNotNil(first.applyProgress(.confirmedIdentities(["b"]), for: "space"))
            XCTAssertNotNil(second.applyProgress(.confirmedIdentities([]), for: "space"))
            XCTAssertNil(first.applyProgress(.madeShareable, for: "space"))
            XCTAssertNil(second.pendingState(for: "space"))
        }
    }

    private func state(_ id: String, _ identities: [String], make: Bool, invite: Bool) -> PendingShareState {
        PendingShareState(
            spaceId: id,
            identities: identities.map { PendingIdentity(identity: $0, name: $0, globalName: $0, icon: nil) },
            needsMakeShareable: make, needsGenerateInvite: invite
        )
    }

    private func withOwnedDefaults(
        body: (UserDefaults, PendingShareStorage, PendingShareStorage) async throws -> Void
    ) async throws {
        let suite = "Pinkha.PendingShare.Storage.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        let reopened = try XCTUnwrap(UserDefaults(suiteName: suite))
        defaults.set(suite, forKey: "PinkhaPendingShareFixtureOwner")
        let first = PendingShareStorage(defaults: defaults)
        let second = PendingShareStorage(defaults: reopened)
        let failures = testRun?.failureCount ?? 0
        do {
            try await body(defaults, first, second)
            if (testRun?.failureCount ?? 0) == failures {
                guard defaults.string(forKey: "PinkhaPendingShareFixtureOwner") == suite else {
                    XCTFail("Owned defaults marker changed")
                    return
                }
                defaults.removePersistentDomain(forName: suite)
            } else {
                print("RETAINED_PENDING_SHARE_STORAGE_FIXTURE \(suite)")
            }
        } catch {
            print("RETAINED_PENDING_SHARE_STORAGE_FIXTURE \(suite)")
            throw error
        }
    }
}
