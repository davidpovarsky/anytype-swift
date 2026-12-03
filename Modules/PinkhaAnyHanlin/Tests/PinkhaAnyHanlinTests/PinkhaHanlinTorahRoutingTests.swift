import Foundation
import XCTest
import HanlinAgentCore
import HanlinHostContracts
import HanlinPlatformContracts
import TorahInspectorCore
@testable import PinkhaHanlinCore

/// Original router + original contributor + actual Core registry. The native
/// access/provider fixtures exercise authority and routing only; they are not
/// corpus bytes, editor mutations, device UI or a real-model acceptance claim.
final class PinkhaHanlinTorahRoutingTests: XCTestCase {
    @MainActor
    func testCatalogRequiresOriginalConsentAndKeepsOneOriginalCatalog() async throws {
        let fixture = try await DomainFixture.make()
        let denied = try await fixture.router.catalog(for: fixture.access.session.context)
        XCTAssertTrue(denied.tools.isEmpty)
        fixture.access.consented = true
        let catalog = try await fixture.router.catalog(for: fixture.access.session.context)
        XCTAssertEqual(Set(catalog.tools.map(\.route.alias)),
            ["anytype_read_context_text", "torah_get_section", "torah_search_text", "torah_cite"])
        XCTAssertEqual(catalog.revision, HanlinCatalogRevision(1))
        XCTAssertTrue(catalog.tools.allSatisfy { $0.writeGuarantee == .readOnly })
        XCTAssertFalse(catalog.tools.contains { $0.route.alias == "torah_insert_quote" })
        XCTAssertEqual(fixture.access.documentReads, 0)
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 0)
    }

    @MainActor
    func testInstallationCannotRebindOrChangeAnAlreadyPublishedCatalog() async throws {
        let fixture = try await DomainFixture.make()
        XCTAssertThrowsError(try fixture.router.installReadOnlyTorah(fixture.installation)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        let fresh = try PinkhaHanlinHostRouter(read: .init(access: fixture.access),
            session: fixture.access.session, write: nil)
        _ = try await fresh.catalog(for: fixture.access.session.context)
        XCTAssertThrowsError(try fresh.installReadOnlyTorah(fixture.installation)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        XCTAssertThrowsError(try PinkhaHanlinTorahInstallation(registry: fixture.registry,
            providerIDs: ["invalid/provider"], validateSource: {}))
    }

    @MainActor
    func testOriginalDispatcherRunsReadSearchAndCiteThroughSameRouter() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let dispatcher = HanlinHostDispatcher(host: fixture.router)
        let requests: [(String, Data)] = [
            ("torah_get_section", try DomainFixture.readArguments()),
            ("torah_search_text", Data(#"{"query":"בראשית","providerIDs":["otzaria"],"limitPerProvider":1}"#.utf8)),
            ("torah_cite", try DomainFixture.citationArguments())
        ]
        for (alias, arguments) in requests {
            let catalog = try await fixture.router.catalog(for: fixture.access.session.context)
            let result = try await dispatcher.dispatch(alias: alias,
                argumentsJSON: String(decoding: arguments, as: UTF8.self),
                providerCallID: UUID().uuidString, runID: UUID(), step: 0,
                session: fixture.access.session, catalog: catalog, limits: .init())
            XCTAssertEqual(result.effectState, .confirmedNoEffect)
            guard case .completed(let contents) = result.result.outcome else {
                XCTFail("Original router failed the admitted Torah operation"); return
            }
            XCTAssertFalse(contents.isEmpty)
            let metadata = fixture.router.metadataReceipt(for: result.result.invocationID)
            XCTAssertEqual(metadata?.context, fixture.access.session.context)
            guard case .completed(let retained)? = metadata?.result.outcome else {
                XCTFail("Missing original-scope metadata"); return
            }
            XCTAssertTrue(retained.isEmpty)
        }
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 2)
        XCTAssertEqual(counts.searches, 1)
        XCTAssertEqual(fixture.access.documentReads, 0)
    }

    @MainActor
    func testSourceRetirementAfterProviderAwaitSuppressesTextButKeepsOriginalMetadata() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let invocation = try await fixture.invocation(alias: "torah_get_section",
                                                      arguments: DomainFixture.readArguments())
        let access = fixture.access
        await fixture.probe.setAfterRead { await MainActor.run { access.sourceCurrent = false } }
        do {
            _ = try await fixture.router.execute(invocation) { _ in }
            XCTFail("Retired Inspector source published provider text")
        } catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id)?.effectState, .confirmedNoEffect)
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id)?.context, invocation.session.context)
        do {
            _ = try await fixture.router.execute(invocation) { _ in }
            XCTFail("Known call was dispatched again after source retirement")
        } catch { XCTAssertEqual(error as? HanlinHostError, .duplicateInvocation) }
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 1)
    }

    @MainActor
    func testOriginalConsentIsRecheckedAfterProviderAwait() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let invocation = try await fixture.invocation(alias: "torah_get_section",
                                                      arguments: DomainFixture.readArguments())
        let access = fixture.access
        await fixture.probe.setAfterRead { await MainActor.run { access.consented = false } }
        do {
            _ = try await fixture.router.execute(invocation) { _ in }
            XCTFail("Revoked native consent published provider text")
        } catch { XCTAssertEqual(error as? HanlinHostError, .denied) }
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id)?.effectState, .confirmedNoEffect)
        let catalog = try await fixture.router.catalog(for: fixture.access.session.context)
        XCTAssertTrue(catalog.tools.isEmpty)
    }

    @MainActor
    func testCancellationReachesActualProviderAndDrainsItsOriginalTask() async throws {
        let fixture = try await DomainFixture.make(consented: true, suspendRead: true)
        let invocation = try await fixture.invocation(alias: "torah_get_section",
                                                      arguments: DomainFixture.readArguments())
        let execution = Task { try await fixture.router.execute(invocation) { _ in } }
        await fixture.probe.waitForRead()
        await fixture.router.cancel(invocation.request.id)
        let retained = await fixture.router.drainCancelledInvocation(invocation.request.id)
        do { _ = try await execution.value; XCTFail("Cancelled text was published") }
        catch { XCTAssertEqual(error as? HanlinHostError, .cancelled) }
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 1)
        XCTAssertEqual(counts.cancellations, 1)
        XCTAssertEqual(retained?.context, invocation.session.context)
        XCTAssertEqual(retained?.effectState, .confirmedNoEffect)
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id), retained)
    }

    @MainActor
    func testDomainReservationAlsoRejectsReplayThroughOriginalDocumentRoute() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let invocation = try await fixture.invocation(alias: "torah_get_section",
                                                      arguments: DomainFixture.readArguments())
        _ = try await fixture.router.execute(invocation) { _ in }
        let conflicting = try await fixture.invocation(alias: "anytype_read_context_text", arguments: Data("{}".utf8),
            runID: invocation.runID, providerCallID: invocation.providerCallID)
        do {
            _ = try await fixture.router.execute(conflicting) { _ in }
            XCTFail("A reminted call crossed the original reservation ledger")
        } catch { XCTAssertEqual(error as? HanlinHostError, .idempotencyConflict) }
        await fixture.router.invalidate()
        do {
            _ = try await fixture.router.execute(invocation) { _ in }
            XCTFail("Exact replay after invalidation changed original disposition")
        } catch { XCTAssertEqual(error as? HanlinHostError, .duplicateInvocation) }
        XCTAssertEqual(fixture.access.documentReads, 0)
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id)?.effectState, .confirmedNoEffect)
    }

    @MainActor
    func testMissingOrDifferentOriginalArgumentsCannotReachProvider() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let base = try await fixture.invocation(alias: "torah_get_section", arguments: DomainFixture.readArguments())
        let missing = HanlinHostInvocation(request: base.request, session: base.session,
            runID: base.runID, step: base.step, providerCallID: base.providerCallID,
            writeGuarantee: base.writeGuarantee, expectedRevision: nil)
        let refusal = try await fixture.router.execute(missing) { _ in }
        XCTAssertEqual(refusal.effectState, .notDispatched)
        let different = HanlinHostInvocation(request: base.request, session: base.session,
            runID: base.runID, step: base.step, providerCallID: base.providerCallID,
            writeGuarantee: base.writeGuarantee, expectedRevision: nil,
            originalArgumentsJSON: Data(#"{"providerID":"otzaria","reference":"different"}"#.utf8))
        let mismatch = try await fixture.router.execute(different) { _ in }
        XCTAssertEqual(mismatch.effectState, .notDispatched)
        XCTAssertNil(fixture.router.metadataReceipt(for: base.request.id))
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 0)
    }
    @MainActor
    func testSynchronousSourceRevocationCannotCompleteInstallation() async throws {
        let access = try DomainReadAccess(consented: true)
        let registry = TorahInspectorCore.TorahProviderRegistry()
        let router = try PinkhaHanlinHostRouter(read: .init(access: access), session: access.session, write: nil)
        let installation = try PinkhaHanlinTorahInstallation(registry: registry, providerIDs: ["otzaria"],
            validateSource: { router.revokePresentation() })
        XCTAssertThrowsError(try router.installReadOnlyTorah(installation)) {
            XCTAssertEqual($0 as? HanlinHostError, .staleContext)
        }
        do {
            _ = try await router.catalog(for: access.session.context)
            XCTFail("A synchronously retired installation published tools")
        } catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
    }

    @MainActor
    func testAnyEnteredCatalogSourceCallbackCannotRevokeAndPublishTools() async throws {
        // Exercise revocation at successive original source checks without
        // requiring a particular number of callbacks from the contributor.
        for trigger in 1...4 {
            let fixture = try await DomainFixture.make(consented: true)
            let access = fixture.access
            let router = fixture.router
            access.onSourceValidation = { [weak access, weak router] in
                guard let access, let router else { return }
                access.sourceValidationCount += 1
                if access.sourceValidationCount == trigger {
                    access.sourceDidRevoke = true
                    router.revokePresentation()
                }
            }
            do {
                _ = try await router.catalog(for: access.session.context)
                XCTAssertFalse(access.sourceDidRevoke, "A revoked original source published a catalog")
            } catch {
                guard access.sourceDidRevoke else { throw error }
                XCTAssertEqual(error as? HanlinHostError, .staleContext)
            }
        }
    }

    @MainActor
    func testSynchronousRevocationAfterReceiptRetentionCannotPublishCompletedText() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let invocation = try await fixture.invocation(alias: "torah_get_section",
                                                      arguments: DomainFixture.readArguments())
        let access = fixture.access
        let router = fixture.router
        access.onSourceValidation = { [weak access, weak router] in
            guard let access, let router,
                  router.metadataReceipt(for: invocation.request.id) != nil else { return }
            access.sourceDidRevoke = true
            router.revokePresentation()
        }
        do {
            _ = try await router.execute(invocation) { _ in }
            XCTFail("Final source callback revoked the router but completed text escaped")
        } catch { XCTAssertEqual(error as? HanlinHostError, .staleContext) }
        XCTAssertTrue(access.sourceDidRevoke)
        let metadata = router.metadataReceipt(for: invocation.request.id)
        XCTAssertEqual(metadata?.effectState, .confirmedNoEffect)
        XCTAssertEqual(metadata?.context, invocation.session.context)
        guard case .completed(let contents)? = metadata?.result.outcome else {
            XCTFail("Original completed metadata was lost during synchronous retirement"); return
        }
        XCTAssertTrue(contents.isEmpty)
        let counts = await fixture.probe.counts()
        XCTAssertEqual(counts.reads, 1)
    }

    @MainActor
    func testHandoffJoinsNativeReadAfterOrdinaryCancellationAlreadyReturned() async throws {
        let fixture = try await DomainFixture.make(consented: true)
        let gate = DomainNativeReadGate()
        fixture.access.nativeReadGate = gate
        let invocation = try await fixture.invocation(alias: "anytype_read_context_text", arguments: Data("{}".utf8))
        let execution = Task { try await fixture.router.execute(invocation) { _ in } }
        await gate.waitUntilEntered()
        var handoffReturned = false
        let handoff = Task {
            try await fixture.router.invalidateAndDrainForHandoff()
            handoffReturned = true
        }
        // The original read timeout/cancellation contract still returns promptly;
        // the separate handoff must keep waiting for the actual native callback.
        _ = await execution.result
        XCTAssertFalse(handoffReturned)
        XCTAssertEqual(fixture.router.metadataReceipt(for: invocation.request.id)?.effectState, .confirmedNoEffect)
        await gate.release()
        try await handoff.value
        XCTAssertTrue(handoffReturned)
        try await fixture.router.invalidateAndDrainForHandoff()
        XCTAssertEqual(fixture.access.documentReads, 1)
    }

    @MainActor
    func testHandoffRequiresOriginalSettledWriteReceipt() async throws {
        for disposition in DomainReceiptBinding.Disposition.allCases {
            let fixture = try await DomainFixture.make(consented: true)
            let binding = DomainReceiptBinding(disposition: disposition)
            let router = try PinkhaHanlinHostRouter(read: .init(access: fixture.access),
                session: fixture.access.session, write: binding)
            let routed = DomainFixture(access: fixture.access, registry: fixture.registry,
                probe: fixture.probe, installation: fixture.installation, router: router)
            let invocation = try await routed.invocation(alias: PinkhaHanlinCreatePagePlan.alias,
                arguments: Data(#"{"title":"Receipt boundary fixture"}"#.utf8))
            _ = try await router.execute(invocation) { _ in }
            for _ in 0..<2 {
                do {
                    try await router.invalidateAndDrainForHandoff()
                    XCTAssertEqual(disposition, .settled)
                } catch {
                    let expected: PinkhaHanlinHandoffError
                    switch disposition {
                    case .missing: expected = .pendingNativeOperation
                    case .uncertain: expected = .uncertainNativeEffect
                    case .mismatch: expected = .mismatchedOriginalReceipt
                    case .settled: throw error
                    }
                    XCTAssertEqual(error as? PinkhaHanlinHandoffError, expected)
                }
            }
            XCTAssertEqual(binding.executions, 1) // Reconciliation never reruns the effect.
        }
    }
}

@MainActor
private final class DomainReadAccess: PinkhaHanlinHostAccess {
    let session: HanlinHostSession
    var consented: Bool
    var sourceCurrent = true
    var sourceValidationCount = 0
    var sourceDidRevoke = false
    var onSourceValidation: (@MainActor @Sendable () -> Void)?
    var documentReads = 0
    var nativeReadGate: DomainNativeReadGate?

    init(consented: Bool) throws {
        self.consented = consented
        session = HanlinHostSession(conversationID: UUID(), context: .init(
            namespace: try .init(app: "anytype", account: "account", workspace: "space", space: "space"),
            sceneID: UUID(), generation: UUID(), objectReference: "document",
            selectionReferences: ["native-block"], sourceRevision: "revision", localeIdentifier: "he"))
    }
    func validate(_ context: HanlinHostContext) throws {
        guard context == session.context else { throw HanlinHostError.staleContext }
    }
    func validateRead(_ context: HanlinHostContext) throws {
        try validate(context)
        guard consented else { throw HanlinHostError.denied }
    }
    func read(_ context: HanlinHostContext) async throws -> PinkhaHanlinTextSnapshot {
        try validateRead(context)
        documentReads += 1
        if let nativeReadGate { await nativeReadGate.pause() }
        return .init(objectReference: "document", spaceReference: "space", sourceRevision: "revision",
            title: "Document", blocks: [.init(reference: "native-block", text: "Document text")],
            coverage: "selectedTextBlocksOnly")
    }
    func navigate(_ destination: HanlinHostDestination) throws -> HanlinHostNavigationResult {
        try validate(destination.context)
        return .queued(requestID: destination.requestID, context: destination.context)
    }
}

/// A native callback that deliberately ignores cancellation. The production read
/// race owns its only worker; this fixture supplies no execution/permission engine.
private actor DomainNativeReadGate {
    private var entered = false
    private var enterWaiters: [CheckedContinuation<Void, Never>] = []
    private var releaseWaiter: CheckedContinuation<Void, Never>?
    func pause() async {
        entered = true
        enterWaiters.forEach { $0.resume() }; enterWaiters.removeAll()
        await withCheckedContinuation { releaseWaiter = $0 }
    }
    func waitUntilEntered() async {
        if entered { return }
        await withCheckedContinuation { enterWaiters.append($0) }
    }
    func release() { releaseWaiter?.resume(); releaseWaiter = nil }
}

/// Result-contract fixture only. It does not perform an editor write or claim a
/// durable receipt; the original router must reject absent/uncertain/wrong IDs.
@MainActor private final class DomainReceiptBinding: PinkhaHanlinWriteBinding {
    enum Disposition: CaseIterable, Equatable { case missing, uncertain, mismatch, settled }
    let disposition: Disposition
    private(set) var executions = 0
    private var receipt: HanlinHostExecutionResult?
    init(disposition: Disposition) { self.disposition = disposition }
    var missingInstallation: [PinkhaHanlinWriteInstallationRequirement] { [] }
    func observeInvalidation(_ callback: @escaping @MainActor () -> Void) { }
    func catalogTool() async throws -> HanlinHostTool? { try PinkhaHanlinCreatePageTool.make() }
    func execute(_ invocation: HanlinHostInvocation, cancellation: PinkhaHanlinRevocationFence,
                 progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult {
        executions += 1
        let result = HanlinHostExecutionResult(result: .init(invocationID: invocation.request.id,
            logicalToolID: invocation.request.logicalToolID, outcome: .completed([]), completedAt: .now),
            effectState: disposition == .uncertain ? .uncertain : .confirmedNoEffect,
            context: invocation.session.context)
        switch disposition {
        case .missing: receipt = nil
        case .mismatch:
            receipt = .init(result: .init(invocationID: try .init(validating: UUID().uuidString.lowercased()),
                logicalToolID: invocation.request.logicalToolID, outcome: .completed([]), completedAt: .now),
                effectState: .confirmedNoEffect, context: invocation.session.context)
        case .uncertain, .settled: receipt = result.metadataReceipt()
        }
        return result
    }
    func cancel(_ id: HanlinToolInvocationID) async { }
    func drainCancelledInvocation(_ id: HanlinToolInvocationID) async -> HanlinHostExecutionResult? { receipt }
    func invalidate() { }
    func requestContextReadConsent() async throws { throw HanlinHostError.denied }
    func metadataReceipt(for id: HanlinToolInvocationID) -> HanlinHostExecutionResult? { receipt }
}

@MainActor
private struct DomainFixture: Sendable {
    nonisolated static let source = TorahSourceReference(providerID: "otzaria", stableBookID: "book-א",
        editionID: "otzaria:base-line-content", profileID: "miniTest10", generationID: "fixture",
        canonicalRef: "otzaria:v1:1:0", sectionRef: "otzaria:v1:1:0", startLine: 0, endLine: 0)
    let access: DomainReadAccess
    let registry: TorahInspectorCore.TorahProviderRegistry
    let probe: DomainProviderProbe
    let installation: PinkhaHanlinTorahInstallation
    let router: PinkhaHanlinHostRouter

    static func make(consented: Bool = false, suspendRead: Bool = false) async throws -> Self {
        let access = try DomainReadAccess(consented: consented)
        let registry = TorahInspectorCore.TorahProviderRegistry()
        let probe = DomainProviderProbe(suspendRead: suspendRead)
        try await registry.register(.init(descriptor: .init(id: "otzaria", displayName: "Fixture",
            connectivity: .local, capabilities: [.text, .search], attribution: .init(title: "Fixture"), corpusID: "otzaria"),
            read: { try await probe.read($0) }, search: { try await probe.search($0) }))
        let installation = try PinkhaHanlinTorahInstallation(registry: registry, providerIDs: ["otzaria"],
            validateSource: {
                guard access.sourceCurrent else { throw HanlinHostError.staleContext }
                access.onSourceValidation?()
            })
        let router = try PinkhaHanlinHostRouter(read: .init(access: access), session: access.session, write: nil)
        try router.installReadOnlyTorah(installation)
        return .init(access: access, registry: registry, probe: probe, installation: installation, router: router)
    }

    static func readArguments() throws -> Data {
        try HanlinJSONValue.object(["providerID": .string(source.providerID),
            "reference": .string(source.canonicalRef),
            "expectedSource": HanlinJSONValue.decodeCanonicalJSON(JSONEncoder().encode(source))]).canonicalJSONData()
    }
    static func citationArguments() throws -> Data {
        try HanlinJSONValue.object([
            "source": HanlinJSONValue.decodeCanonicalJSON(JSONEncoder().encode(source))]).canonicalJSONData()
    }
    func invocation(alias: String, arguments: Data, runID: UUID = UUID(),
                    providerCallID: String = UUID().uuidString) async throws -> HanlinHostInvocation {
        let catalog = try await router.catalog(for: access.session.context)
        let tool = try XCTUnwrap(catalog.tools.first { $0.route.alias == alias })
        return .init(request: .init(id: try .init(validating: UUID().uuidString.lowercased()),
            logicalToolID: tool.route.logicalToolID, aliasUsed: alias,
            descriptorRevision: tool.route.descriptorRevision, routingTableRevision: catalog.revision,
            arguments: try HanlinJSONValue.decodeCanonicalJSON(arguments), origin: .assistantModel,
            deadline: Date().addingTimeInterval(30), limits: try .init()),
            session: access.session, runID: runID, step: 0, providerCallID: providerCallID,
            writeGuarantee: tool.writeGuarantee, expectedRevision: nil, originalArgumentsJSON: arguments)
    }
}

private actor DomainProviderProbe {
    private var reads = 0
    private var searches = 0
    private var cancellations = 0
    private let suspendRead: Bool
    private var afterRead: (@Sendable () async -> Void)?
    private var readWaiters: [CheckedContinuation<Void, Never>] = []

    init(suspendRead: Bool) { self.suspendRead = suspendRead }
    func setAfterRead(_ callback: @escaping @Sendable () async -> Void) { afterRead = callback }
    func counts() -> (reads: Int, searches: Int, cancellations: Int) { (reads, searches, cancellations) }
    func waitForRead() async {
        if reads > 0 { return }
        await withCheckedContinuation { readWaiters.append($0) }
    }
    func read(_ request: TorahReadRequest) async throws -> TorahResolvedText {
        reads += 1
        readWaiters.forEach { $0.resume() }
        readWaiters.removeAll()
        if suspendRead {
            do { try await Task.sleep(for: .seconds(30)) }
            catch { cancellations += 1; throw error }
        }
        await afterRead?()
        let source = DomainFixture.source
        return .init(source: source, document: .init(providerID: source.providerID,
            requestedRef: request.reference, canonicalRef: source.canonicalRef, sectionRef: source.canonicalRef,
            segments: [.init(canonicalRef: source.canonicalRef, text: "בְּרֵאשִׁית בָּרָא", ordinal: 0)],
            version: .init(language: "he", versionTitle: source.editionID, license: "Fixture")))
    }
    func search(_ request: TorahProviderSearchRequest) throws -> TorahProviderSearchPage {
        try Task.checkCancellation()
        searches += 1
        return .init(hits: [.init(searchProviderID: "otzaria", source: DomainFixture.source,
            title: "Fixture", snippet: "בְּרֵאשִׁית")])
    }
}
