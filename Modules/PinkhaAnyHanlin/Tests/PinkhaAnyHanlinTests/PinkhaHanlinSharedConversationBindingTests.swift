#if canImport(HanlinPersistenceAdapters)
import Foundation
import XCTest
import HanlinHostContracts
import HanlinPersistenceAdapters
@testable import PinkhaHanlinCore

/// Real original SQLite and execution adapter; no mock storage.
final class PinkhaHanlinSharedConversationBindingTests: XCTestCase {
    @MainActor private final class SourceGate {
        var live = true
        var checks = 0
        var onCheck: ((Int) -> Void)?
        func validate() throws {
            checks += 1
            onCheck?(checks)
            guard live else { throw HanlinHostError.staleContext }
        }
    }

    @MainActor private struct Fixture {
        let directory: URL
        let session: HanlinHostSession
        let access: HanlinSharedConversationAccess
        let store: HanlinSQLiteConversationStore
        let gate: SourceGate
        let binding: PinkhaHanlinSharedConversationBinding

        init() throws {
            directory = FileManager.default.temporaryDirectory
                .appendingPathComponent("pinkha-original-shared-binding-" + UUID().uuidString, isDirectory: true)
            let namespace = try HanlinConversationNamespace(app: "anytype", account: "verified-account",
                workspace: "verified-workspace", space: "space-a")
            session = HanlinHostSession(conversationID: UUID(), context: HanlinHostContext(
                namespace: namespace, sceneID: UUID(), generation: UUID()))
            access = try HanlinSharedConversationAccess(verifiedContext: session.context,
                isTemporary: false, isPrivate: false)
            store = try HanlinSQLiteConversationStore(directory: directory, access: access)
            gate = SourceGate()
            binding = try PinkhaHanlinSharedConversationBinding(session: session, store: store,
                access: access, validateSource: { [gate] in try gate.validate() })
        }

        func createConversation() async throws {
            _ = try await store.createConversation(id: session.conversationID, title: "Original conversation", createdAt: Date(timeIntervalSince1970: 1))
        }

        func record(revision: UInt64 = 0, draft: String = "טיוטה מקורית") -> HanlinConversationRecord {
            HanlinConversationRecord(namespace: session.context.namespace, conversationID: session.conversationID,
                revision: revision, model: .init(provider: "original", modelID: "native-model"), draft: draft)
        }

        func reopenedStore() throws -> HanlinSQLiteConversationStore {
            let lease = try HanlinSharedConversationAccess(verifiedContext: session.context,
                isTemporary: false, isPrivate: false)
            return try HanlinSQLiteConversationStore(directory: directory, access: lease)
        }

        func removeOwnedFixture() {
            binding.revoke()
            try? FileManager.default.removeItem(at: directory)
        }
    }

    @MainActor func testOriginalSQLiteReopensSameConversationAndRevision() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        try await f.binding.save(f.record(), replacing: nil)
        try await f.binding.save(f.record(revision: 1, draft: "עברית • English"), replacing: 0)
        let reopened = try f.reopenedStore()
        let record = try await reopened.loadExecutionRecord(f.session.conversationID)
        XCTAssertEqual(record?.conversationID, f.session.conversationID)
        XCTAssertEqual(record?.revision, 1)
        XCTAssertEqual(record?.draft, "עברית • English")
        XCTAssertEqual(record?.namespace, f.session.context.namespace)
    }

    @MainActor func testRejectsEqualButDifferentLeaseWithoutRevokingActualStore() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        let otherLease = try HanlinSharedConversationAccess(verifiedContext: f.session.context,
            isTemporary: false, isPrivate: false)
        XCTAssertThrowsError(try PinkhaHanlinSharedConversationBinding(session: f.session,
            store: f.store, access: otherLease, validateSource: {})) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        try await f.createConversation()
        let original = try await f.store.conversation(f.session.conversationID)
        XCTAssertEqual(original?.id, f.session.conversationID)
    }

    @MainActor func testRejectsChangedAuthenticatedContext() throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        let otherNamespace = try HanlinConversationNamespace(app: "anytype", account: "another-account",
            workspace: "verified-workspace", space: "space-a")
        let other = HanlinHostSession(conversationID: f.session.conversationID,
            context: HanlinHostContext(namespace: otherNamespace, sceneID: UUID(), generation: UUID()))
        XCTAssertThrowsError(try PinkhaHanlinSharedConversationBinding(session: other,
            store: f.store, access: f.access, validateSource: {})) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
    }

    @MainActor func testRejectsAnotherConversationAndSpaceBeforeDispatch() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        let otherID = UUID()
        _ = try await f.store.createConversation(id: otherID, title: "Another conversation", createdAt: Date(timeIntervalSince1970: 2))
        let otherRecord = HanlinConversationRecord(namespace: f.session.context.namespace,
            conversationID: otherID, revision: 0, model: .init(provider: "original", modelID: "native-model"))
        do { try await f.binding.save(otherRecord, replacing: nil); XCTFail("Wrong UUID dispatched") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        do { _ = try await f.binding.load(otherID, namespace: f.session.context.namespace); XCTFail("Wrong UUID disclosed") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        do { try await f.binding.delete(otherID, namespace: f.session.context.namespace, replacing: 0); XCTFail("Wrong UUID deleted") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        let otherSpace = try HanlinConversationNamespace(app: "anytype", account: "verified-account",
            workspace: "verified-workspace", space: "space-b")
        do { _ = try await f.binding.load(f.session.conversationID, namespace: otherSpace); XCTFail("Wrong Space disclosed") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        let untouched = try await f.store.loadExecutionRecord(otherID)
        XCTAssertNil(untouched)
    }

    @MainActor func testRetiredNativeSourceCannotWriteOriginalDatabase() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        try await f.binding.save(f.record(), replacing: nil)
        f.gate.live = false
        do { try await f.binding.save(f.record(revision: 1, draft: "stale"), replacing: 0); XCTFail("Retired owner wrote") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        let unchanged = try await f.reopenedStore().loadExecutionRecord(f.session.conversationID)
        XCTAssertEqual(unchanged?.revision, 0)
        XCTAssertEqual(unchanged?.draft, "טיוטה מקורית")
    }

    @MainActor func testSynchronousRevokeDuringValidationClosesExactLease() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        f.gate.onCheck = { [weak binding = f.binding] _ in binding?.revoke() }
        do { try await f.binding.save(f.record(), replacing: nil); XCTFail("Reentrant revoke admitted write") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        do { _ = try await f.store.conversation(f.session.conversationID); XCTFail("Actual store lease stayed live") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        let unchanged = try await f.reopenedStore().loadExecutionRecord(f.session.conversationID)
        XCTAssertNil(unchanged)
    }

    @MainActor func testRetirementAfterOriginalReadDoesNotPublishPayload() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        try await f.binding.save(f.record(), replacing: nil)
        let postReadCheck = f.gate.checks + 2
        f.gate.onCheck = { [weak binding = f.binding] check in
            if check == postReadCheck { binding?.revoke() }
        }
        do { _ = try await f.binding.load(f.session.conversationID, namespace: f.session.context.namespace)
            XCTFail("Retired read returned payload") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        XCTAssertEqual(f.gate.checks, postReadCheck)
    }

    @MainActor func testOriginalCASAndDeleteTombstoneArePreserved() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        try await f.binding.save(f.record(), replacing: nil)
        do { try await f.binding.save(f.record(revision: 2), replacing: 1); XCTFail("Stale revision overwrote") }
        catch { XCTAssertEqual(error as? HanlinHostError, .storeConflict) }
        try await f.binding.delete(f.session.conversationID, namespace: f.session.context.namespace, replacing: 0)
        let deleted = try await f.binding.load(f.session.conversationID, namespace: f.session.context.namespace)
        XCTAssertNil(deleted)
        do { try await f.binding.save(f.record(), replacing: nil); XCTFail("Deleted execution resurrected") }
        catch { XCTAssertEqual(error as? HanlinHostError, .storeConflict) }
    }

    @MainActor func testCancelledCallerCannotDispatchSave() async throws {
        let f = try Fixture()
        defer { f.removeOwnedFixture() }
        try await f.createConversation()
        let task = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            do { try await f.binding.save(f.record(), replacing: nil); return false }
            catch is CancellationError { return true }
            catch { return false }
        }
        let cancelled = await task.value
        XCTAssertTrue(cancelled)
        let unchanged = try await f.store.loadExecutionRecord(f.session.conversationID)
        XCTAssertNil(unchanged)
    }
}
#endif
