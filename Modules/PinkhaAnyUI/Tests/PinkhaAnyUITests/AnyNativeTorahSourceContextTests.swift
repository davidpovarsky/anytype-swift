#if canImport(SwiftUI)
import Foundation
import Testing
import PinkhaAnyIntegration
import PinkhaSharedTorah
import TorahInspectorCore
@testable import PinkhaAnyHost
@testable import PinkhaAnyUI

/// Executes the production consumer, shared service and registry with a
/// controlled provider. It does not certify a corpus, network or mounted UI.
@MainActor
@Suite("Native Inspector source ownership", .timeLimit(.minutes(1)))
struct AnyNativeTorahSourceContextTests {
    @Test(arguments: [false, true])
    func coldOriginalProviderPreparationRespectsMountedLifetime(retired: Bool) async throws {
        let workspace = try AnyTorahWorkspace(accountID: "cold-account", spaceID: "cold-space")
        let session = AnyApplicationSession(workspace: workspace, engineStartedAt: "cold-run",
                                            verifyRun: { "cold-run" })
        let sources = try PinkhaSharedTorahService(localRuntime: nil)
        let lifetime = AnyUIPresentationLifetime()
        let context = try AnyNativeTorahSourceContext(sources: sources, session: session, lifetime: lifetime)
        #expect(await sources.registry.descriptors().isEmpty)
        if retired {
            lifetime.revoke()
            await #expect(throws: AnyHostError.sessionClosed) { try await context.prepare() }
            #expect(await sources.registry.descriptors().isEmpty)
        } else {
            try await context.prepare()
            #expect(await sources.registry.descriptors().contains { $0.id == "sefaria" })
        }
        await lifetime.drain()
        await session.revokeAndDrain()
        await sources.retire()
    }

    @Test(arguments: [false, true])
    func exactAndAdjacentSourcesPreserveEditionAndStrictRead(adjacent: Bool) async throws {
        let original = nativeInspectorSource(reference: "Book 1:1")
        let target = adjacent ? nativeInspectorSource(reference: "Book 1:2") : original
        let requests = NativeInspectorReadRecorder()
        let fixture = try await NativeInspectorSourceFixture { request in
            await requests.record(request)
            return nativeInspectorText(target)
        }
        let context = try fixture.context()
        #expect(context.registry === fixture.sources.registry)
        let selection = adjacent
            ? TorahInspectorSelection(providerID: original.providerID, canonicalRef: original.canonicalRef,
                preferredSegmentRef: target.canonicalRef, scope: .segment, expectedSource: original)
            : TorahInspectorSelection(source: original)
        let resolved = try await context.resolver(selection)
        #expect(resolved == target)
        let request = try #require(await requests.last)
        #expect(request.reference == target.canonicalRef)
        #expect(!request.textRequest.fillInMissingSegments)
        #expect(request.expectedSource == (adjacent ? nil : original))
        #expect(request.sourceContext == (adjacent ? original : nil))
        await fixture.close()
    }

    @Test
    func changedEditionIsRejectedByTheOriginalRegistry() async throws {
        let original = nativeInspectorSource(reference: "Book 1:1")
        let different = nativeInspectorSource(reference: "Book 1:1", edition: "different-edition")
        let fixture = try await NativeInspectorSourceFixture { _ in nativeInspectorText(different) }
        let context = try fixture.context()
        await #expect(throws: TorahProviderError.staleSource) {
            try await context.resolver(.init(source: original))
        }
        await fixture.close()
    }

    @Test
    func closedUILifetimeRejectsALateSourceRead() async throws {
        let gate = NativeInspectorSuspendedRead()
        let fixture = try await NativeInspectorSourceFixture { request in try await gate.read(request) }
        let context = try fixture.context()
        let source = nativeInspectorSource(reference: "Book 1:1")
        let read = Task { try await context.resolver(.init(source: source)) }
        await gate.waitUntilStarted()
        fixture.lifetime.revoke()
        await gate.finish(nativeInspectorText(source))
        await #expect(throws: AnyHostError.sessionClosed) { try await read.value }
        await fixture.close()
    }

    @Test
    func changedNativeRunRejectsALateSourceRead() async throws {
        let run = NativeInspectorRun()
        let gate = NativeInspectorSuspendedRead()
        let fixture = try await NativeInspectorSourceFixture(verifyRun: { await run.value }) {
            request in try await gate.read(request)
        }
        let context = try fixture.context()
        let source = nativeInspectorSource(reference: "Book 1:1")
        let read = Task { try await context.resolver(.init(source: source)) }
        await gate.waitUntilStarted()
        await run.replace()
        await gate.finish(nativeInspectorText(source))
        await #expect(throws: AnyHostError.engineRestarted) { try await read.value }
        await fixture.close()
    }

    @Test
    func sameWorkspaceReopenCannotReviveSearchOwnership() async throws {
        let fixture = try await NativeInspectorSourceFixture { _ in
            throw TorahProviderError.providerFailure("unused")
        }
        let original = try fixture.context()
        fixture.lifetime.revoke()
        let reopened = try AnyNativeTorahSourceContext(sources: fixture.sources,
            session: fixture.session, lifetime: AnyUIPresentationLifetime())
        #expect(original.ownerID != reopened.ownerID)
        #expect(throws: AnyHostError.sessionClosed) { try original.validation() }
        try reopened.validation()
        await fixture.close()
    }

    @Test
    func offlinePolicyRejectsOnlineProviderBeforeDispatch() async throws {
        let requests = NativeInspectorReadRecorder()
        let source = nativeInspectorSource(reference: "Book 1:1")
        let fixture = try await NativeInspectorSourceFixture(connectivity: .online) { request in
            await requests.record(request)
            return nativeInspectorText(source)
        }
        let context = try fixture.context(allowNetwork: false)
        await #expect(throws: TorahProviderError.networkDisabled(source.providerID)) {
            try await context.resolver(.init(source: source))
        }
        #expect(await requests.last == nil)
        await fixture.close()
    }
}

@MainActor
private struct NativeInspectorSourceFixture {
    let sources: PinkhaSharedTorahService
    let session: AnyApplicationSession
    let lifetime = AnyUIPresentationLifetime()

    init(connectivity: TorahProviderConnectivity = .local,
         verifyRun: @escaping @Sendable () async throws -> String = { "native-inspector-run" },
         read: @escaping TorahProviderRegistration.Read) async throws {
        let workspace = try AnyTorahWorkspace(accountID: "native-inspector-account", spaceID: "native-inspector-space")
        session = AnyApplicationSession(workspace: workspace, engineStartedAt: "native-inspector-run",
                                        verifyRun: verifyRun)
        sources = try PinkhaSharedTorahService(localRuntime: nil)
        _ = try await sources.prepare()
        try await sources.registry.register(.init(descriptor: .init(
            id: "native-consumer-fixture", displayName: "Controlled consumer provider",
            connectivity: connectivity, capabilities: [.text], attribution: .init(title: "Consumer test")),
            read: read))
    }

    func context(allowNetwork: Bool = true) throws -> AnyNativeTorahSourceContext {
        try .init(sources: sources, session: session, lifetime: lifetime, allowNetwork: allowNetwork)
    }

    func close() async {
        await lifetime.drain()
        await session.revokeAndDrain()
        await sources.retire()
    }
}

private actor NativeInspectorReadRecorder {
    private(set) var last: TorahReadRequest?
    func record(_ request: TorahReadRequest) { last = request }
}

private actor NativeInspectorRun {
    private(set) var value = "native-inspector-run"
    func replace() { value = "replacement-run" }
}

private actor NativeInspectorSuspendedRead {
    private var didStart = false
    private var startWaiter: CheckedContinuation<Void, Never>?
    private var pending: CheckedContinuation<TorahResolvedText, any Error>?

    func read(_ request: TorahReadRequest) async throws -> TorahResolvedText {
        try await withCheckedThrowingContinuation { continuation in
            pending = continuation
            didStart = true
            let waiter = startWaiter
            startWaiter = nil
            waiter?.resume()
        }
    }

    func waitUntilStarted() async {
        if didStart { return }
        await withCheckedContinuation { startWaiter = $0 }
    }

    func finish(_ result: TorahResolvedText) {
        let continuation = pending
        pending = nil
        continuation?.resume(returning: result)
    }
}

private func nativeInspectorSource(reference: String, edition: String = "original-edition") -> TorahSourceReference {
    .init(providerID: "native-consumer-fixture", stableBookID: "stable-book", editionID: edition,
          profileID: "original-profile", generationID: "original-generation",
          canonicalRef: reference, sectionRef: "Book 1")
}

private func nativeInspectorText(_ source: TorahSourceReference) -> TorahResolvedText {
    .init(source: source, document: .init(providerID: source.providerID,
        requestedRef: source.canonicalRef, canonicalRef: source.canonicalRef,
        sectionRef: source.sectionRef ?? source.canonicalRef,
        segments: [.init(canonicalRef: source.canonicalRef, text: "טקסט מקור לבדיקה", ordinal: 1)],
        version: .init(language: "hebrew", versionTitle: "Original edition"),
        resolvedSource: source))
}
#endif
