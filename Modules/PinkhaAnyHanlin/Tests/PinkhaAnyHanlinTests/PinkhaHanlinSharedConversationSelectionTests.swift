#if canImport(HanlinPersistenceAdapters)
import Foundation
import XCTest
import HanlinHostContracts
import HanlinPersistenceAdapters
@testable import PinkhaHanlinCore

/// Exercises the original SQLite adapter under actual selected-store leases.
final class PinkhaHanlinSharedConversationSelectionTests: XCTestCase {
    @MainActor private final class Owner {
        let directory: URL
        let session: HanlinHostSession
        let access: HanlinSharedConversationAccess
        let store: HanlinSQLiteConversationStore
        let binding: PinkhaHanlinSharedConversationBinding
        var live = true
        var factoryCalls = 0
        weak var selection: PinkhaHanlinSharedConversationSelection?

        init() throws {
            directory = FileManager.default.temporaryDirectory
                .appendingPathComponent("pinkha-original-history-selection-" + UUID().uuidString, isDirectory: true)
            let namespace = try HanlinConversationNamespace(app: "anytype", account: "verified-account",
                workspace: "verified-workspace", space: "space-a")
            session = HanlinHostSession(conversationID: UUID(), context: HanlinHostContext(
                namespace: namespace, sceneID: UUID(), generation: UUID()))
            access = try HanlinSharedConversationAccess(verifiedContext: session.context,
                isTemporary: false, isPrivate: false)
            store = try HanlinSQLiteConversationStore(directory: directory, access: access)
            binding = try PinkhaHanlinSharedConversationBinding(session: session, store: store,
                access: access, validateSource: {})
        }

        func validate() throws {
            guard live else { throw HanlinHostError.staleContext }
        }

        func createConversation() async throws {
            _ = try await store.createConversation(id: session.conversationID, title: "Shared original",
                                                   createdAt: Date(timeIntervalSince1970: 1))
        }

        func record() -> HanlinConversationRecord {
            .init(namespace: session.context.namespace, conversationID: session.conversationID,
                  revision: 0, model: .init(provider: "original", modelID: "native-model"),
                  draft: "אותה שיחה • same canonical UUID")
        }

        func removeOwnedFixture() {
            binding.revoke()
            try? FileManager.default.removeItem(at: directory)
        }
    }

    @MainActor func testSelectedCanonicalUUIDReopensOriginalSQLiteInFreshHostContext() async throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        try await owner.createConversation()
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { session in
                owner.factoryCalls += 1
                let access = try HanlinSharedConversationAccess(verifiedContext: session.context,
                    isTemporary: false, isPrivate: false)
                let store = try HanlinSQLiteConversationStore(directory: owner.directory, access: access)
                return try PinkhaHanlinSharedConversationBinding(session: session, store: store,
                    access: access, validateSource: { try owner.validate() })
            })
        defer { selection.retire() }
        let first = try selection.binding(for: owner.session)
        try await first.save(owner.record(), replacing: nil)
        first.revoke()
        let reopenedSession = HanlinHostSession(conversationID: selection.conversationID,
            context: .init(namespace: owner.session.context.namespace, sceneID: UUID(), generation: UUID()))
        let reopened = try selection.binding(for: reopenedSession)
        let record = try await reopened.load(selection.conversationID, namespace: reopenedSession.context.namespace)
        XCTAssertEqual(record?.conversationID, owner.session.conversationID)
        XCTAssertEqual(record?.revision, 0)
        XCTAssertEqual(record?.draft, owner.record().draft)
        XCTAssertEqual(owner.factoryCalls, 2)
    }

    @MainActor func testDifferentUUIDCannotAcquireSelectedConversationLease() throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { _ in
                owner.factoryCalls += 1
                return owner.binding
            })
        let other = HanlinHostSession(conversationID: UUID(), context: owner.session.context)
        XCTAssertThrowsError(try selection.binding(for: other)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        XCTAssertEqual(owner.factoryCalls, 0)
        try owner.binding.validate(for: owner.session)
    }

    @MainActor func testUnavailableAuthenticatedSelectionDoesNotFallBackOrCallFactory() throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { _ in
                owner.factoryCalls += 1
                return owner.binding
            })
        owner.live = false
        XCTAssertThrowsError(try selection.binding(for: owner.session)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        XCTAssertEqual(owner.factoryCalls, 0)
    }

    @MainActor func testRetiringSelectionRevokesTheOriginalStoreLease() async throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        try await owner.createConversation()
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { _ in owner.binding })
        let binding = try selection.binding(for: owner.session)
        selection.retire()
        do { try await binding.save(owner.record(), replacing: nil); XCTFail("Retired selection wrote") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        do { _ = try await owner.store.conversation(owner.session.conversationID); XCTFail("Original lease survived") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        XCTAssertThrowsError(try selection.binding(for: owner.session))
    }

    @MainActor func testFactoryReentryRetirementRevokesTheReturnedOriginalLease() async throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        try await owner.createConversation()
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { _ in
                owner.selection?.retire()
                return owner.binding
            })
        owner.selection = selection
        XCTAssertThrowsError(try selection.binding(for: owner.session)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        do { _ = try await owner.store.conversation(owner.session.conversationID); XCTFail("Rejected lease survived") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
    }

    @MainActor func testFactoryCannotSubstituteAnEqualNamespaceFromAnotherHostLifetime() async throws {
        let owner = try Owner()
        defer { owner.removeOwnedFixture() }
        try await owner.createConversation()
        let selection = PinkhaHanlinSharedConversationSelection(conversationID: owner.session.conversationID,
            validate: { try owner.validate() }, binding: { _ in owner.binding })
        let anotherLifetime = HanlinHostSession(conversationID: selection.conversationID,
            context: .init(namespace: owner.session.context.namespace, sceneID: UUID(), generation: UUID()))
        XCTAssertThrowsError(try selection.binding(for: anotherLifetime)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        do { _ = try await owner.store.conversation(owner.session.conversationID); XCTFail("Mismatched lease survived") }
        catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
    }
}
#endif
