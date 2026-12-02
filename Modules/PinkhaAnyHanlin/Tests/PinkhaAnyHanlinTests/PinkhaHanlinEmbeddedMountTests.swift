#if canImport(UIKit)
import Foundation
import UIKit
import XCTest
import HanlinHostContracts
import HanlinPlatformContracts
import PinkhaHanlinCore
@testable import PinkhaHanlinUI

/// Real UIKit child containment with a no-effect original host. These verify
/// the dismissal join; foreground-scene/model/native-write acceptance is a
/// separate application run and is not inferred from this fixture.
@MainActor
final class PinkhaHanlinEmbeddedMountTests: XCTestCase {
    func testChildDetachmentDoesNotAcknowledgeContainingSheetDismissal() async throws {
        let fixture = try Fixture()
        let closeRequests = Counter()
        let completions = Counter()
        let mount = try fixture.mount { closeRequests.value += 1 }
        fixture.attach()
        mount.close { completions.value += 1 }
        XCTAssertEqual(closeRequests.value, 1)
        fixture.detach()
        mount.didDetach()
        XCTAssertEqual(completions.value, 0)
        mount.containingSurfaceDidDismiss()
        XCTAssertEqual(completions.value, 1)
        mount.didDetach()
        mount.containingSurfaceDidDismiss()
        XCTAssertEqual(completions.value, 1)
        await fixture.presentation.revokeAndDrain()
    }

    func testContainingDismissalDoesNotAcknowledgeStillAttachedChild() async throws {
        let fixture = try Fixture()
        let completions = Counter()
        let mount = try fixture.mount {}
        fixture.attach()
        mount.close { completions.value += 1 }
        mount.containingSurfaceDidDismiss()
        mount.didDetach()
        XCTAssertEqual(completions.value, 0)
        fixture.detach()
        mount.didDetach()
        XCTAssertEqual(completions.value, 1)
        await fixture.presentation.revokeAndDrain()
    }

    func testRemovedControllerWithAttachedViewCannotFinishDismissal() async throws {
        let fixture = try Fixture()
        let completions = Counter()
        let mount = try fixture.mount {}
        fixture.attach()
        mount.close { completions.value += 1 }
        mount.containingSurfaceDidDismiss()
        fixture.child.willMove(toParent: nil)
        fixture.child.removeFromParent()
        mount.didDetach()
        XCTAssertEqual(completions.value, 0)
        fixture.child.view.removeFromSuperview()
        mount.didDetach()
        XCTAssertEqual(completions.value, 1)
        await fixture.presentation.revokeAndDrain()
    }

    func testAlreadyAttachedChildCannotBeReboundToNewMount() async throws {
        let fixture = try Fixture()
        fixture.attach()
        XCTAssertThrowsError(try fixture.mount {})
        fixture.detach()
        await fixture.presentation.revokeAndDrain()
    }

    func testRetirementSynchronouslyRevokesExactInjectedLeaseOnce() async throws {
        let revocations = Counter()
        let fixture = try Fixture(persistenceRevoke: { revocations.value += 1 })
        fixture.presentation.ownerWillDisappear()
        XCTAssertEqual(revocations.value, 1)
        await fixture.presentation.revokeAndDrain()
        XCTAssertEqual(revocations.value, 1)
    }

    func testPersistenceFromAnotherOriginalSessionIsRefusedBeforeMount() async throws {
        let fixture = try Fixture()
        let actual = fixture.presentation.session
        let foreign = HanlinHostSession(conversationID: UUID(), context: actual.context)
        let revocations = Counter()
        let persistence = PinkhaHanlinConversationPersistence(session: foreign,
            store: NoEffectStore(), revokeAccess: { revocations.value += 1 })
        XCTAssertThrowsError(try PinkhaHanlinChatPresentation(host: NoEffectHost(session: actual),
            presenter: fixture.parent, conversationPersistence: persistence))
        XCTAssertEqual(revocations.value, 0) // This caller never owned the foreign lease.
        await fixture.presentation.revokeAndDrain()
    }

    func testHandoffWaitsForOriginalNativeDrainAndPropagatesFailure() async throws {
        let gate = DrainGate()
        let fixture = try Fixture(nativeDrain: { try await gate.wait() })
        let completions = Counter()
        let handoff = Task { @MainActor in
            try await fixture.presentation.revokeAndDrainForHandoff()
            completions.value += 1
        }
        await gate.started()
        XCTAssertEqual(completions.value, 0)
        gate.fail()
        do {
            try await handoff.value
            XCTFail("An unresolved original native drain must block a successor.")
        } catch {
            XCTAssertEqual(error as? HanlinHostError, .unresolvedWrite)
        }
        XCTAssertEqual(completions.value, 0)
    }

    @MainActor
    private final class DrainGate {
        private var entered = false
        private var starting: CheckedContinuation<Void, Never>?
        private var continuation: CheckedContinuation<Void, any Error>?
        func wait() async throws {
            entered = true
            starting?.resume()
            starting = nil
            try await withCheckedThrowingContinuation { continuation = $0 }
        }
        func started() async {
            if entered { return }
            await withCheckedContinuation { starting = $0 }
        }
        func fail() {
            continuation?.resume(throwing: HanlinHostError.unresolvedWrite)
            continuation = nil
        }
    }

    @MainActor
    private final class Counter { var value = 0 }

    @MainActor
    private final class Fixture {
        let parent = UIViewController()
        let presentation: PinkhaHanlinChatPresentation
        let child: PinkhaHanlinChatController

        init(persistenceRevoke: (@MainActor @Sendable () -> Void)? = nil,
             nativeDrain: (@MainActor @Sendable () async throws -> Void)? = nil) throws {
            let namespace = try HanlinConversationNamespace(app: "anytype",
                account: "mount-test-" + UUID().uuidString, workspace: "test", space: "test")
            let context = HanlinHostContext(namespace: namespace, sceneID: UUID(), generation: UUID(),
                objectReference: nil, selectionReferences: [], sourceRevision: nil, localeIdentifier: "en")
            let session = HanlinHostSession(conversationID: UUID(), context: context)
            if let persistenceRevoke {
                presentation = try PinkhaHanlinChatPresentation(host: NoEffectHost(session: session, nativeDrain: nativeDrain),
                    presenter: parent, conversationPersistence: .init(session: session,
                        store: NoEffectStore(), revokeAccess: persistenceRevoke))
            } else {
                presentation = try PinkhaHanlinChatPresentation(host: NoEffectHost(session: session, nativeDrain: nativeDrain), presenter: parent)
            }
            child = PinkhaHanlinChatController(presentation: presentation)
        }

        func mount(requestClose: @escaping @MainActor () -> Void) throws -> PinkhaHanlinEmbeddedMount {
            try .init(scopeID: UUID(), parent: parent, child: child,
                      validateScope: {}, requestClose: requestClose)
        }

        func attach() {
            parent.addChild(child)
            parent.view.addSubview(child.view)
            child.didMove(toParent: parent)
        }

        func detach() {
            child.willMove(toParent: nil)
            child.viewIfLoaded?.removeFromSuperview()
            child.removeFromParent()
        }
    }

    @MainActor
    private final class NoEffectHost: PinkhaHanlinPresentationHost {
        let session: HanlinHostSession
        private let nativeDrain: (@MainActor @Sendable () async throws -> Void)?
        init(session: HanlinHostSession,
             nativeDrain: (@MainActor @Sendable () async throws -> Void)? = nil) {
            self.session = session
            self.nativeDrain = nativeDrain
        }
        var integration: any HanlinHostIntegration { NoEffectIntegration(session: session) }
        func install(_ presentation: PinkhaHanlinChatPresentation,
                     controller: PinkhaHanlinChatController) throws {
            try presentation.validateInstallation(for: session)
        }
        func observeInvalidation(_ callback: @escaping @MainActor () -> Void) {}
        func requestContextReadConsent() async throws { throw HanlinHostError.denied }
        func makeReturnHandoff(_ destination: HanlinHostDestination,
                               controller: PinkhaHanlinChatController) throws -> PinkhaHanlinNavigationHandoff {
            throw HanlinHostError.denied
        }
        func revokePresentation() {}
        func invalidate() async {}
        func invalidateAndDrainForHandoff() async throws {
            guard let nativeDrain else { throw HanlinHostError.unresolvedWrite }
            try await nativeDrain()
        }
    }

    private struct NoEffectIntegration: HanlinHostIntegration {
        let session: HanlinHostSession
        var apiVersion: HanlinAPIVersion { .init(major: 1, minor: 0) }
        func context(for session: HanlinHostSession) async throws -> HanlinHostContext {
            guard session == self.session else { throw HanlinHostError.staleContext }
            return session.context
        }
        func catalog(for context: HanlinHostContext) async throws -> HanlinHostCatalog {
            guard context == session.context else { throw HanlinHostError.staleContext }
            return .init(revision: .init(1), context: context, tools: [])
        }
        func execute(_ invocation: HanlinHostInvocation,
                     progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult {
            throw HanlinHostError.unknownTool
        }
        func cancel(_ invocation: HanlinToolInvocationID) async {}
        func open(_ destination: HanlinHostDestination) async throws -> HanlinHostNavigationResult {
            throw HanlinHostError.denied
        }
    }

    private struct NoEffectStore: HanlinConversationStore {
        func load(_ id: UUID, namespace: HanlinConversationNamespace) async throws -> HanlinConversationRecord? { nil }
        func save(_ record: HanlinConversationRecord, replacing revision: UInt64?) async throws {
            throw HanlinHostError.denied
        }
        func delete(_ id: UUID, namespace: HanlinConversationNamespace, replacing revision: UInt64) async throws {
            throw HanlinHostError.denied
        }
    }
}
#endif
