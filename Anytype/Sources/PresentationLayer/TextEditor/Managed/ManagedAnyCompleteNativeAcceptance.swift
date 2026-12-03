#if PINKHA_MANAGED_ORIGINAL_EDITOR && DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
import Foundation
import CoreGraphics
import ImageIO
import PinkhaAnyEngine
import PinkhaAnyIntegration
#if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
@_spi(ManagedCompleteNativeAcceptance) @_spi(ManagedCompleteRichNativeAcceptance) import PinkhaAnyHost
#else
@_spi(ManagedCompleteNativeAcceptance) import PinkhaAnyHost
#endif
import PinkhaAnyNative
import PinkhaAnyRuntime
import PinkhaAnyUI
import PinkhaKit
import ProtobufMessages
import UnifiedDocumentsSDK

#if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
private typealias ManagedCompleteFixtureProfile = PinkhaUnifiedManagedCompleteRichRuntimeProfile
#else
private typealias ManagedCompleteFixtureProfile = PinkhaUnifiedManagedCompleteRuntimeProfile
#endif

enum ManagedAnyCompleteNativeAcceptanceFailure: Error {
    case profile, occupiedRuntime, scope, retired, bootstrap, productionGateOpened
    case incompleteReceipt, pendingInput, stoppedOwnerRequired, privateEvidence, invalidPNG
}

/// Local cancellation only. It is neither a native binding nor a capability.
private final class ManagedAnyCompleteNativePermit: @unchecked Sendable {
    private let lock = NSLock()
    private var active = true
    var isActive: Bool { lock.lock(); defer { lock.unlock() }; return active }
    func retire() { lock.lock(); defer { lock.unlock() }; active = false }
}

/// Only the fresh fixture below can construct this value. There is no public
/// client/sender/capability/receipt injection point. Native authority is still
/// checked by the original service, account/run binding and mutation handlers.
struct ManagedAnyCompleteNativeAdmission: Sendable {
    private let reference: UnifiedDocumentReference
    private let phase: AnyManagedCompleteNativeAcceptancePhase
    private let nonce: String
    private let permit: ManagedAnyCompleteNativePermit
    private let fence: ManagedAnyCompleteNativeFence
    private let rich: Bool

    fileprivate init(reference: UnifiedDocumentReference,
                     phase: AnyManagedCompleteNativeAcceptancePhase,
                     fence: ManagedAnyCompleteNativeFence, rich: Bool = false) {
        self.reference = reference; self.phase = phase; self.fence = fence
        self.rich = rich
        nonce = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        permit = ManagedAnyCompleteNativePermit()
    }

    var isActive: Bool { permit.isActive }
    func retire() { permit.retire() }

    @MainActor
    func requireScope(reference expected: UnifiedDocumentReference,
                      workspace: AnyNativeManagedWorkspace) throws {
        guard !rich, phase == .body, permit.isActive, expected == reference,
              workspace.isCurrent, workspace.scope.generation == fence.ownerGeneration,
              Data(workspace.scope.engineStartedAt.utf8) == Data(fence.engineStartedAt.utf8),
              Data(workspace.scope.accountID.utf8) == Data(reference.scope.accountID.utf8),
              Data(workspace.scope.spaceID.utf8) == Data(reference.scope.spaceID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
    }

    /// A row may be editable only inside the live fixture. The actual native
    /// declaration remains false; it is never rewritten or reported as true.
    func requireCapabilities(_ actual: AnyStructuralCompleteWindowCapabilities,
                             reference expected: UnifiedDocumentReference) throws {
        guard !rich, permit.isActive, phase == .body, expected == reference,
              actual.serviceAvailable, actual.quoteReadServiceAvailable else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.retired
        }
        try Self.requireFalseDeclarations(actual.original)
    }

    func validate() async throws {
        guard permit.isActive else { throw ManagedAnyCompleteNativeAcceptanceFailure.retired }
        try await fence.validate()
        guard permit.isActive else { throw ManagedAnyCompleteNativeAcceptanceFailure.retired }
    }

    /// The production capability guard remains unchanged. This closed Debug branch
    /// reuses its exact DATA/receipt/readback joins and requires the actual six
    /// declarations to remain false instead of fabricating qualified DATA.
    func requireSaved(_ value: ManagedAnyCompleteWriteObservation, request: AnyJSON,
                      reference expected: UnifiedDocumentReference) throws -> (String, AnyJSON, AnyTorahQuoteRead) {
        try ManagedAnyCompleteEvidence.requireRetained(value.retained, request: request)
        guard permit.isActive, phase == .body, expected == reference,
              value.native.phase == .verifiedProvisional,
              value.native.nativeFailure == nil, value.native.currentReadError == nil,
              ManagedAnyCompleteEvidence.exact(value.native.operationID, value.retained.operationID),
              let current = value.current, current.reference == reference,
              let nativeCurrent = value.native.current,
              try ManagedAnyCompleteEvidence.sameBase(current.read, nativeCurrent),
              let receipt = value.native.receipt, let proposal = value.retained.proposal else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireCapabilities(current.capabilities, reference: reference)
        let changeID = try ManagedAnyCompleteEvidence.requireRecordReadback(
            request: request, proposal: proposal, receipt: receipt, read: current.read,
            reference: reference, focusID: value.native.focusID)
        guard value.native.historicalChangeID.map({ ManagedAnyCompleteEvidence.exact($0, changeID) }) == true,
              let expectedOutcome = try current.read.editor.outcome(changeID),
              let observed = value.native.outcome,
              try ManagedAnyCompleteEvidence.same(expectedOutcome, observed) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        return (changeID, receipt, current.read)
    }

    func borrow<Value: Sendable>(service: AnyManagedWorkspaceService,
        journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        guard !rich else { throw ManagedAnyCompleteNativeAcceptanceFailure.scope }
        try await validate()
        guard service.scope.generation == fence.ownerGeneration,
              Data(service.scope.engineStartedAt.utf8) == Data(fence.engineStartedAt.utf8),
              Data(service.scope.accountID.utf8) == Data(reference.scope.accountID.utf8),
              Data(service.scope.spaceID.utf8) == Data(reference.scope.spaceID.utf8),
              Data(service.networkID.utf8) == Data(fence.runtime.expectedNetworkID.utf8),
              journal.workspace == fence.owner.workspace,
              Data(journal.networkID.utf8) == Data(service.networkID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        return try await service.withManagedCompleteNativeAcceptance(
            objectID: reference.nativeObjectID, journal: journal, nonce: nonce, phase: phase,
            authorize: { try await service.validate(); try await self.validate() }, body)
    }

    #if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    @MainActor
    func requireRichScope(reference expected: UnifiedDocumentReference,
                          workspace: AnyNativeManagedWorkspace) throws {
        guard rich, phase == .body, permit.isActive, expected == reference,
              workspace.isCurrent, workspace.scope.generation == fence.ownerGeneration,
              Data(workspace.scope.engineStartedAt.utf8) == Data(fence.engineStartedAt.utf8),
              Data(workspace.scope.accountID.utf8) == Data(reference.scope.accountID.utf8),
              Data(workspace.scope.spaceID.utf8) == Data(reference.scope.spaceID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
    }

    func requireRichCapabilities(_ actual: AnyStructuralRichCapabilities,
                                 complete: AnyStructuralCompleteWindowCapabilities,
                                 reference expected: UnifiedDocumentReference) throws {
        guard rich, permit.isActive, phase == .body, expected == reference,
              actual.serviceAvailable, complete.serviceAvailable, complete.quoteReadServiceAvailable,
              !actual.runtimeQualified, !actual.activated, !actual.semanticMarkerEditing,
              actual.original["completeRichReadServiceAvailable"]?.bool == true,
              actual.original["completeRichReadContract"]?.string == "pinkha-structural-editor-complete-rich-read-v1",
              actual.original["completeRichStyleContract"]?.string == "pinkha-structural-rich-style-v1" else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.profile
        }
        try Self.requireFalseDeclarations(actual.original)
        try Self.requireFalseDeclarations(complete.original)
    }

    func requireRichSaved(_ value: ManagedAnyCompleteRichWriteObservation,
                          capture: ManagedAnyCompleteRichCapture,
                          reference expected: UnifiedDocumentReference) throws -> (String, AnyJSON, AnyTorahQuoteRead) {
        guard let current = value.current, let capabilities = current.richCapabilities else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireRichCapabilities(capabilities, complete: current.capabilities, reference: expected)
        return try ManagedAnyCompleteRichEvidence.requireSavedRecord(value, capture: capture, reference: expected)
    }

    func borrowRich<Value: Sendable>(service: AnyManagedWorkspaceService,
        journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        guard rich, phase == .body else { throw ManagedAnyCompleteNativeAcceptanceFailure.scope }
        try await validate()
        guard service.scope.generation == fence.ownerGeneration,
              Data(service.scope.engineStartedAt.utf8) == Data(fence.engineStartedAt.utf8),
              Data(service.scope.accountID.utf8) == Data(reference.scope.accountID.utf8),
              Data(service.scope.spaceID.utf8) == Data(reference.scope.spaceID.utf8),
              Data(service.networkID.utf8) == Data(fence.runtime.expectedNetworkID.utf8),
              journal.workspace == fence.owner.workspace,
              Data(journal.networkID.utf8) == Data(service.networkID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        return try await service.withManagedCompleteRichNativeAcceptance(
            objectID: reference.nativeObjectID, journal: journal, nonce: nonce,
            authorize: { try await service.validate(); try await self.validate() }, body)
    }
    #endif

    static func requireFalseDeclarations(_ value: AnyJSON) throws {
        for key in ["runtimeQualified", "keyboardActivated", "torahQuoteRuntimeQualified",
                    "torahQuoteActivated", "completeWindowRuntimeQualified", "completeWindowActivated"] {
            guard value[key]?.bool == false else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.profile
            }
        }
    }
}

fileprivate struct ManagedAnyCompleteNativeFence: Sendable {
    let application: AnyNativeApplication
    let owner: AnyNativeWorkspaceOwner
    let runtime: AnyEmbeddedSession
    var ownerGeneration: UUID { owner.session.generation }
    var engineStartedAt: String { owner.session.engineStartedAt }

    func validate() async throws {
        try Task.checkCancellation()
        let actual = try await ManagedAnyCompleteNativeAcceptance.currentRuntime()
        let selected = await application.currentWorkspace()
        guard selected?.session === owner.session,
              actual.generation == runtime.generation, actual.baseURL == runtime.baseURL,
              actual.engineVersion.utf8.elementsEqual(runtime.engineVersion.utf8),
              actual.expectedNetworkID.utf8.elementsEqual(runtime.expectedNetworkID.utf8),
              actual.managedReadPolicy == .accountACLv1,
              owner.client.hasManagedAuthorization, owner.client.baseURL == actual.baseURL,
              owner.client.expectedAccountID.utf8.elementsEqual(owner.workspace.accountID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        try Task.checkCancellation()
    }
}

struct ManagedAnyCompleteNativeSeed: Sendable {
    let reference: UnifiedDocumentReference
    let paragraphID: String
    let quoteID: String
    let sourceOperation: Data
    let sourceChangeID: String
    let activationOperationID: String
    let quoteOperationID: String
    let quoteChangeID: String
    let asset: AnyManagedAssetReference
    let assetBytes: Data
    let read: AnyTorahQuoteRead
}

struct ManagedAnyCompleteNativeSavedWitness: Sendable {
    let retained: AnyStructuralCompleteRetainedInput
    let observation: AnyStructuralCompleteOperationObservation
}

#if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
struct ManagedAnyCompleteRichNativeSavedWitness: Sendable {
    let retained: AnyStructuralRichRetainedInput
    let observation: AnyStructuralRichOperationObservation
    let read: AnyStructuralRichReadObservation
}
#endif

/// One fresh synthetic application, protected credential service and account.
/// It can only create its own original source/Space. Reopen uses that same
/// application and protected recovery owner; no corpus, surrogate engine or
/// alternate HTTP transport can enter this constructor.
@MainActor
final class ManagedAnyCompleteNativeAcceptance {
    let directory: URL
    private let credentialService: String
    private let application: AnyNativeApplication
    private var accountID = ""
    private var spaceID = ""
    private var owner: AnyNativeWorkspaceOwner?
    private var runtime: AnyEmbeddedSession?
    private var lifetime: AnyUIPresentationLifetime?
    private var recovery: AnyNativeLibraryRecovery?
    private var workspace: AnyNativeManagedWorkspace?
    private var admissions: [ManagedAnyCompleteNativeAdmission] = []
    private(set) var seed: ManagedAnyCompleteNativeSeed?
    private(set) var runtimeGenerations: [UUID] = []
    private(set) var ownerGenerations: [UUID] = []
    private var shutdownStage = "not-started"

    private init(directory: URL, credentialService: String,
                 application: AnyNativeApplication) {
        self.directory = directory; self.credentialService = credentialService
        self.application = application
    }

    static func create() async throws -> ManagedAnyCompleteNativeAcceptance {
        try requireLinkedProfile()
        guard await AnyEmbeddedRuntime.shared.currentSession() == nil else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.occupiedRuntime
        }
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(
            "pro02-original-complete-native-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700,
                         .protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
        let credentialService = "io.pinkha.original-complete.synthetic." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory,
                                                   credentialService: credentialService)
        let fixture = ManagedAnyCompleteNativeAcceptance(directory: directory,
            credentialService: credentialService, application: application)
        do {
            try writePrivate(try JSONSerialization.data(withJSONObject: [
                "credentialService": credentialService, "dataDirectory": directory.path
            ], options: [.sortedKeys]), to: directory.appendingPathComponent("private-owner-locator.json"))
            try await application.start(network: .custom(nodeconfYAML: offlineNodeConfiguration),
                                        managedReadPolicy: .accountACLv1)
            _ = try await currentRuntime()
            let account = try await application.createAccount()
            fixture.accountID = account.id
            // This acknowledgement belongs only to the newly generated,
            // disposable fixture account. No recovery phrase is exported.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            fixture.spaceID = try await application.createSpace(name: "Synthetic original complete editor")
            try await fixture.attachOwner()
            fixture.seed = try await fixture.bootstrap()
            return fixture
        } catch {
            try? await fixture.stopAndRetain()
            _ = try? fixture.receipt(stage: "bootstrap-failed-retained", passed: false,
                assertionCount: 0, saved: [], errorType: String(reflecting: type(of: error)))
            throw error
        }
    }

    private func attachOwner() async throws {
        let runtime = try await Self.currentRuntime()
        let owner = try await application.connectSpace(id: spaceID)
        guard owner.workspace.accountID.utf8.elementsEqual(accountID.utf8),
              owner.workspace.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        let recovery = recovery ?? AnyNativeLibraryRecovery(workspace: owner.workspace)
        try recovery.requireWorkspace(owner.workspace)
        let lifetime = AnyUIPresentationLifetime(), application = application
        let workspace = try await AnyNativeManagedWorkspace.attach(owner: owner, recovery: recovery,
            lifetime: lifetime, expectedNetworkID: runtime.expectedNetworkID,
            displayName: "Synthetic original complete editor", closeWorkspace: {
                guard let current = await application.currentWorkspace(),
                      current.session === owner.session else { return }
                lifetime.revoke(); await lifetime.drain()
                try? await application.closeSpace()
            })
        self.owner = owner; self.runtime = runtime; self.lifetime = lifetime
        self.recovery = recovery; self.workspace = workspace
        shutdownStage = "active-original-owner"
        runtimeGenerations.append(runtime.generation); ownerGenerations.append(owner.session.generation)
        try await currentFence().validate()
    }

    private func currentFence() throws -> ManagedAnyCompleteNativeFence {
        guard let owner, let runtime, let workspace, workspace.isCurrent,
              let lifetime, lifetime.isActive else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.retired
        }
        return .init(application: application, owner: owner, runtime: runtime)
    }

    private func admission(reference: UnifiedDocumentReference,
                           phase: AnyManagedCompleteNativeAcceptancePhase) throws -> ManagedAnyCompleteNativeAdmission {
        let fence = try currentFence()
        guard reference.scope.accountID.utf8.elementsEqual(accountID.utf8),
              reference.scope.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        let value = ManagedAnyCompleteNativeAdmission(reference: reference, phase: phase, fence: fence)
        admissions.append(value)
        return value
    }

    private func bootstrap() async throws -> ManagedAnyCompleteNativeSeed {
        guard let workspace else { throw ManagedAnyCompleteNativeAcceptanceFailure.scope }
        let fence = try currentFence(), directory = directory
        let source = try AnyManagedSourceKey(providerID: "pro02-original-complete-synthetic",
            workspaceID: "synthetic-complete/e\u{301}", sourceNamespace: "original-native-source",
            sourceID: "document/" + UUID().uuidString)
        let title = "עורך מקורי — בדיקה סינתטית"
        let paragraph = "בראשית א😀ב e\u{301} / é"
        let created = try await workspace.performEditorOperation { service, _ in
            try await fence.validate()
            let input = try AnyManagedSourceInput(source: source,
                operationID: "synthetic-original-complete/" + UUID().uuidString,
                payloadHash: AnyContentDigest.sha256(Data((title + "\n" + paragraph).utf8)),
                sourceHash: AnyContentDigest.sha256(Data(paragraph.utf8)), title: title, paragraph: paragraph)
            let operation = try service.prepareManagedSource(input, serverReadableConsent: true)
            let operationBytes = try operation.serialized()
            try Self.writePrivate(operationBytes, to: directory.appendingPathComponent("source-operation.json"))
            let created = try await service.commitManagedSource(operation, serverReadableConsent: true) { _ in }
            guard created.state == .committed, created.acknowledgement == .signedLocalCommit,
                  let changeID = created.changeID, created.identity.source == source,
                  created.currentReference == created.reference, created.currentState == "ready" else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
            }
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: source.workspaceID)
            let reference = try await adapter.resolve(nativeObjectID: created.reference.objectID)
            guard reference.logicalID == created.reference.logicalID else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.scope
            }
            let snapshot = try await adapter.read(reference)
            guard snapshot.blocks.map(\.id) == [created.reference.projectionID],
                  Data((snapshot.singleParagraphSource ?? "").utf8) == Data(paragraph.utf8) else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap
            }
            let png = try Self.tinyPNG(), url = directory.appendingPathComponent("synthetic-asset.png")
            try Self.writePrivate(png, to: url)
            let asset = try await adapter.attachAsset(to: snapshot, operationID: UUID(), fileURL: url,
                name: "synthetic-asset.png", mime: "image/png", serverReadableConsent: true)
            guard asset.sha256 == AnyContentDigest.sha256(png), asset.size == Int64(png.count),
                  try await adapter.readAsset(asset, in: reference) == png else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap
            }
            try await fence.validate()
            return (reference, created.reference.projectionID, operationBytes, changeID, asset, png)
        }
        let reference = created.0, paragraphID = created.1
        let bootstrapAdmission = try admission(reference: reference, phase: .bootstrap)
        defer { bootstrapAdmission.retire() }
        return try await workspace.performEditorOperation { service, journal in
            try await Self.requireProductionRefusal(service: service, journal: journal, reference: reference)
            return try await bootstrapAdmission.borrow(service: service, journal: journal) { store in
                guard case .absent = try await store.open() else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap
                }
                guard case let .verifiedProvisional(activationID, activationCID, activated, _, _) =
                        try await store.activate(),
                      activated.block(paragraphID).map({ Data($0.rawText.utf8) }) == Data(paragraph.utf8),
                      activated.epochCID == activationCID else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                }
                // The original payload codec retains exact opaque source data.
                // This label is synthetic; it asserts no external source truth.
                let payload = TorahSourceQuotePayload(providerID: "pro02-synthetic-source",
                    externalID: "fixture/e\u{301}", canonicalKey: "synthetic:original-complete",
                    labelHe: "מקור סינתטי", snapshotText: "ציטוט סינתטי e\u{301} 😀", readOnly: true,
                    unknownFields: ["syntheticOpaqueExtension": .string("NFD:e\u{301};NFC:é")])
                let carrier = try TorahAssociationPayloadCodec().encodeSourceQuote(payload)
                let source = try AnyTorahQuoteSourceCapture(providerID: payload.providerID,
                    encoding: .pinkhaSourceQuotePayload, originalCarrier: carrier,
                    originalAnchorCapture: Data("synthetic-anchor/e\u{301}".utf8),
                    originalProviderRevision: Data("synthetic-provider-revision/1".utf8))
                try Self.writePrivate(carrier, to: directory.appendingPathComponent("original-source-carrier.json"))
                let quoteOperation = AnyContentDigest.sha256(Data(UUID().uuidString.utf8))
                let quote = try AnyTorahQuoteInsertionCapture(read: activated,
                    objectID: reference.nativeObjectID, selectedBlockID: paragraphID,
                    selection: NSRange(location: paragraph.utf16.count, length: 0),
                    placement: .afterLastVisible, quoteUTF8: Data((payload.snapshotText ?? "").utf8),
                    direction: .natural, source: source, operationID: quoteOperation)
                let prepared = try await store.prepareTorahQuoteInsertion(quote)
                let frozenQuote = try await store.retainedTorahQuoteInput(operationID: quote.operationID)
                guard prepared.operationID == quote.operationID, prepared.nativeFailure == nil,
                      prepared.receipt?["Record"]?["State"]?.string == "prepared",
                      prepared.receipt?["Record"]?["NativeRecordObserved"]?.bool == false,
                      prepared.historicalChangeID == nil, frozenQuote.input != nil,
                      try Self.json(frozenQuote.request) == Self.json(quote.request) else {
                    // An unknown/refused prepare remains retained. This
                    // constructor never recaptures or blindly continues it.
                    throw ManagedAnyCompleteNativeAcceptanceFailure.pendingInput
                }
                let committed = try await store.commitTorahQuoteInsertion(operationID: quote.operationID)
                let read = try await store.readTorahQuoteInsertions()
                guard committed.nativeFailure == nil, committed.currentState == "ready",
                      committed.current?["Outcome"]?["Status"]?.string == "applied-provisionally",
                      let receipt = committed.receipt, let changeID = committed.historicalChangeID,
                      let effect = read.native.effects.first(where: { $0.changeID == changeID }),
                      read.native.effects.count == 1, read.editor.block(effect.finalBlockID)?.type == "quote",
                      read.editor.block(effect.finalBlockID).map({ Data($0.rawText.utf8) }) == Data((payload.snapshotText ?? "").utf8),
                      effect.quoteUTF8 == Data((payload.snapshotText ?? "").utf8),
                      try await store.retainedPendingOperation() == nil else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                }
                let quoteEntry = try await store.retainedTorahQuoteInput(operationID: quote.operationID)
                guard quoteEntry.request["Contract"]?.string == AnyTorahQuoteContract.contract,
                      !quoteEntry.nativeObservations.isEmpty else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                }
                try Self.writePrivate(try Self.json(receipt), to: directory.appendingPathComponent("quote-receipt.json"))
                try Self.writePrivate(try Self.json(read.native.original), to: directory.appendingPathComponent("bootstrap-native-read.json"))
                return .init(reference: reference, paragraphID: paragraphID, quoteID: effect.finalBlockID,
                    sourceOperation: created.2, sourceChangeID: created.3,
                    activationOperationID: activationID, quoteOperationID: quote.operationID,
                    quoteChangeID: changeID, asset: created.4, assetBytes: created.5, read: read)
            }
        }
    }

    func openEditor(host: AnyManagedOriginalEditorHost,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let admission = try admission(reference: seed.reference, phase: .body)
        return try await AnyManagedCompleteOriginalEditorMount.openForManagedCompleteNativeAcceptance(
            reference: seed.reference, workspace: workspace, admission: admission,
            host: host, displayTitle: "עורך מקורי — בדיקה סינתטית", onSaved: onSaved)
    }

    #if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    private func richAdmission() throws -> ManagedAnyCompleteNativeAdmission {
        guard let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let fence = try currentFence()
        guard seed.reference.scope.accountID.utf8.elementsEqual(accountID.utf8),
              seed.reference.scope.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        let value = ManagedAnyCompleteNativeAdmission(reference: seed.reference,
            phase: .body, fence: fence, rich: true)
        admissions.append(value)
        return value
    }

    func openRichEditor(host: AnyManagedOriginalEditorHost,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let admission = try richAdmission()
        return try await AnyManagedCompleteOriginalEditorMount.openForManagedCompleteRichNativeAcceptance(
            reference: seed.reference, workspace: workspace, admission: admission,
            host: host, displayTitle: "עורך עשיר מקורי — בדיקה סינתטית", onSaved: onSaved)
    }

    func currentRichRead() async throws -> AnyStructuralRichReadObservation {
        guard let workspace else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let admission = try richAdmission(); defer { admission.retire() }
        return try await workspace.performEditorOperation { service, journal in
            try await admission.borrowRich(service: service, journal: journal) { store in
                try await store.readRich()
            }
        }
    }

    func requirePublicRichMountRefusal(host: AnyManagedOriginalEditorHost) async throws {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        do {
            let mount = try await AnyManagedCompleteOriginalEditorMount.openRich(
                reference: seed.reference, workspace: workspace, host: host,
                displayTitle: "Synthetic rich refusal control", onSaved: { _ in })
            try await mount.close()
        } catch AnyStructuralEditorError.unqualifiedRuntime { return }
        throw ManagedAnyCompleteNativeAcceptanceFailure.productionGateOpened
    }

    /// Read-only proof for a save already delivered by the actual UI. The
    /// fixture cannot prepare/commit or supply a synthetic native observation.
    func richSavedWitness(_ saved: AnyManagedCompleteEditorSaved) async throws -> ManagedAnyCompleteRichNativeSavedWitness {
        guard let workspace, let seed, saved.reference == seed.reference else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        let admission = try richAdmission(); defer { admission.retire() }
        return try await workspace.performEditorOperation { service, journal in
            try await admission.borrowRich(service: service, journal: journal) { store in
                let before = try await store.retainedRichInput(operationID: saved.operationID)
                let observed = try await store.richStatus(operationID: saved.operationID)
                let after = try await store.retainedRichInput(operationID: saved.operationID)
                let read = try await store.readRich(epochCID: saved.currentRead.editor.epochCID)
                guard before.operationID == after.operationID,
                      try Self.json(before.request) == Self.json(after.request),
                      try Self.json(before.proposal ?? .null) == Self.json(after.proposal ?? .null),
                      observed.phase == .verifiedProvisional,
                      observed.historicalChangeID == saved.historicalChangeID,
                      observed.nativeFailure == nil, observed.currentReadError == nil,
                      let current = observed.current, let receipt = observed.receipt,
                      receipt["Contract"] == saved.nativeReceipt["Contract"],
                      receipt["Record"]?["NativeRecordObserved"]?.bool == true else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                }
                try read.requireSameWindow(current)
                try read.requireSameWindow(saved.currentRead)
                for key in ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                            "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256",
                            "NativeParents", "NativeRecordIDs"] {
                    guard let actual = receipt["Record"]?[key], let original = saved.nativeReceipt["Record"]?[key],
                          try Self.json(actual) == Self.json(original) else {
                        throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                    }
                }
                return .init(retained: after, observation: observed, read: read)
            }
        }
    }
    #endif

    func currentRead() async throws -> AnyTorahQuoteRead {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let admission = try admission(reference: seed.reference, phase: .body)
        defer { admission.retire() }
        return try await workspace.performEditorOperation { service, journal in
            try await admission.borrow(service: service, journal: journal) { store in
                try await store.readTorahQuoteInsertions()
            }
        }
    }

    func requirePublicMountRefusal(host: AnyManagedOriginalEditorHost) async throws {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        do {
            let opened = try await AnyManagedCompleteOriginalEditorMount.open(
                reference: seed.reference, workspace: workspace, host: host,
                displayTitle: "Synthetic refusal control", onSaved: { _ in })
            try await opened.close()
        } catch AnyStructuralEditorError.unqualifiedRuntime { return }
        throw ManagedAnyCompleteNativeAcceptanceFailure.productionGateOpened
    }

    /// Uses only the operation produced by the real editor callback and the
    /// original protected input/status worker. It cannot prepare or commit.
    func savedWitness(_ saved: AnyManagedCompleteEditorSaved) async throws -> ManagedAnyCompleteNativeSavedWitness {
        guard let workspace, let seed, saved.reference == seed.reference else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        let admission = try admission(reference: seed.reference, phase: .body)
        defer { admission.retire() }
        return try await workspace.performEditorOperation { service, journal in
            try await admission.borrow(service: service, journal: journal) { store in
                let before = try await store.retainedCompleteKeyboardInput(operationID: saved.operationID)
                let observed = try await store.completeKeyboardStatus(operationID: saved.operationID)
                let after = try await store.retainedCompleteKeyboardInput(operationID: saved.operationID)
                guard before.operationID == after.operationID,
                      try Self.json(before.request) == Self.json(after.request),
                      try Self.json(before.proposal ?? .null) == Self.json(after.proposal ?? .null),
                      observed.phase == .verifiedProvisional,
                      observed.historicalChangeID == saved.historicalChangeID,
                      let receipt = observed.receipt,
                      receipt["Contract"] == saved.nativeReceipt["Contract"],
                      receipt["Record"]?["NativeRecordObserved"]?.bool == true else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                }
                // State/current observations can change on status/reopen. The
                // signed record identity is the original Store's immutable set.
                for key in ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                            "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256",
                            "NativeParents", "NativeRecordIDs"] {
                    guard let current = receipt["Record"]?[key], let original = saved.nativeReceipt["Record"]?[key],
                          try Self.json(current) == Self.json(original) else {
                        throw ManagedAnyCompleteNativeAcceptanceFailure.incompleteReceipt
                    }
                }
                return .init(retained: after, observation: observed)
            }
        }
    }

    func verifyAssetsAndClosedPhase() async throws {
        guard let workspace, let seed else { throw ManagedAnyCompleteNativeAcceptanceFailure.bootstrap }
        let admission = try admission(reference: seed.reference, phase: .body)
        defer { admission.retire() }
        try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: seed.reference.scope.workspaceID)
            guard try await adapter.resolve(nativeObjectID: seed.reference.nativeObjectID) == seed.reference,
                  try await adapter.readAsset(seed.asset, in: seed.reference) == seed.assetBytes else {
                throw ManagedAnyCompleteNativeAcceptanceFailure.scope
            }
            try await Self.requireProductionRefusal(service: service, journal: journal, reference: seed.reference)
            try await admission.borrow(service: service, journal: journal) { store in
                guard try await store.retainedPendingOperation() == nil else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.pendingInput
                }
                do { _ = try await store.activate(); throw ManagedAnyCompleteNativeAcceptanceFailure.productionGateOpened }
                catch AnyStructuralEditorError.unqualifiedRuntime { }
                do { _ = try await store.resumePending(); throw ManagedAnyCompleteNativeAcceptanceFailure.productionGateOpened }
                catch AnyStructuralEditorError.unqualifiedRuntime { }
                guard try await store.retainedPendingOperation() == nil else {
                    throw ManagedAnyCompleteNativeAcceptanceFailure.pendingInput
                }
            }
        }
    }

    func reopen() async throws {
        guard !accountID.isEmpty, !spaceID.isEmpty,
              admissions.allSatisfy({ !$0.isActive }),
              let oldRuntime = runtime, let oldOwner = owner else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.stoppedOwnerRequired
        }
        try await stopAndRetain()
        owner = nil; workspace = nil; lifetime = nil; runtime = nil
        try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration),
                                    managedReadPolicy: .accountACLv1)
        let restored = try await application.openSavedAccount(id: accountID)
        guard restored.id.utf8.elementsEqual(accountID.utf8) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
        try await attachOwner()
        guard runtime?.generation != oldRuntime.generation,
              owner?.session.generation != oldOwner.session.generation else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.scope
        }
    }

    func stopAndRetain() async throws {
        shutdownStage = "retiring-original-presentation"
        for value in admissions { value.retire() }
        lifetime?.revoke()
        if let lifetime { await lifetime.drain() }
        shutdownStage = "original-presentation-drained"
        await application.stop()
        guard await AnyEmbeddedRuntime.shared.currentSession() == nil else {
            shutdownStage = "original-presentation-drained-native-stop-not-observed"
            throw ManagedAnyCompleteNativeAcceptanceFailure.stoppedOwnerRequired
        }
        shutdownStage = "original-presentation-and-native-owner-stopped"
    }

    func receipt(stage: String, passed: Bool, assertionCount: Int,
                 saved: [AnyManagedCompleteEditorSaved], errorType: String?) throws -> Data {
        var value: [String: Any] = [
            "schema": "pinkha-original-complete-native-ui-acceptance-v1",
            "status": passed ? "passed-synthetic-only" : "failed-retained",
            "stage": stage, "assertionFailures": assertionCount, "shutdownStage": shutdownStage,
            "privateDirectoryExists": FileManager.default.fileExists(atPath: directory.path),
            "nativeSourceCommit": ManagedCompleteFixtureProfile.anyCommit,
            "sourceManifestSHA256": ManagedCompleteFixtureProfile.sourceManifestSHA256,
            "runtimeGenerations": runtimeGenerations.map(\.uuidString),
            "ownerGenerations": ownerGenerations.map(\.uuidString),
            "accountIDSHA256": AnyContentDigest.sha256(Data(accountID.utf8)),
            "spaceIDSHA256": AnyContentDigest.sha256(Data(spaceID.utf8)),
            "savedOperationIDs": saved.map(\.operationID),
            "savedChangeIDs": saved.map(\.historicalChangeID),
            "fixtureDirectory": directory.path,
            "retention": "original-synthetic-native-data-and-protected-credential-journals-retained",
            "publicProductionMountQualified": false, "nativeDeclarationsChanged": false,
            "remoteAcknowledgement": false, "processCrashAcceptance": false,
            "fullTorahInsertionUIAcceptance": false, "threeInstalledHostsAccepted": false
        ]
        if let seed {
            value["logicalID"] = seed.reference.logicalID.uuidString
            value["nativeObjectID"] = seed.reference.nativeObjectID
            value["bootstrapReadSHA256"] = AnyContentDigest.sha256(try Self.json(seed.read.native.original))
        }
        if let errorType { value["errorType"] = errorType }
        let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
        try Self.writePrivate(data, to: directory.appendingPathComponent("receipt-" + UUID().uuidString + ".json"))
        return data
    }

    private nonisolated static func requireProductionRefusal(service: AnyManagedWorkspaceService,
        journal: AnyStructuralIntentJournal, reference: UnifiedDocumentReference
    ) async throws {
        do {
            _ = try await service.withStructuralDocument(objectID: reference.nativeObjectID,
                journal: journal, authorize: { try await service.validate() }) { _ in true }
        } catch AnyStructuralEditorError.unqualifiedRuntime { return }
        throw ManagedAnyCompleteNativeAcceptanceFailure.productionGateOpened
    }

    private nonisolated static func requireLinkedProfile() throws {
        #if PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        // Distinct source tuple; this assertion supplies no Apple artifact or
        // runtime qualification. Every actual borrow rechecks linked identity.
        guard AnyEmbeddedBuild.linked == .pinkhaUnifiedManagedCompleteRichV1,
              ManagedCompleteFixtureProfile.anyCommit == "7fa218901fd30d56931903bb315c35dce34517b5",
              ManagedCompleteFixtureProfile.sourceManifestSHA256 ==
                "1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7",
              ManagedCompleteFixtureProfile.heartVersion ==
                "pinkha-unified-managed-complete-rich-v1-1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7",
              ManagedCompleteFixtureProfile.anyVersion ==
                "v0.6.0-pinkha.unified.managed.complete.rich.1-1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7",
              ManagedCompleteFixtureProfile.anyBuildDate == "2026-12-03",
              ManagedCompleteFixtureProfile.anyRuntimeVersion ==
                "any v0.6.0-pinkha.unified.managed.complete.rich.1-1c6acffd0185350a20be86e2d1c0991fc976336b70ec074899fd47623e40e1d7 (commit 7fa218901fd30d56931903bb315c35dce34517b5, built 2026-12-03)",
              ManagedCompleteFixtureProfile.nativeEntryPoint == "MobileStartBoundWithManagedReadPolicy",
              ManagedCompleteFixtureProfile.managedReadPolicy == "pinkha-managed-read-acl-v1" else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.profile
        }
        #else
        guard AnyEmbeddedBuild.linked == .pinkhaUnifiedManagedCompleteV1,
              PinkhaUnifiedManagedCompleteRuntimeProfile.anyCommit == "884f17a5450f3d2a384a9572fafb6a0f2a36ad61",
              PinkhaUnifiedManagedCompleteRuntimeProfile.sourceManifestSHA256 ==
                "9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f",
              PinkhaUnifiedManagedCompleteRuntimeProfile.nativeEntryPoint == "MobileStartBoundWithManagedReadPolicy",
              PinkhaUnifiedManagedCompleteRuntimeProfile.managedReadPolicy == "pinkha-managed-read-acl-v1" else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.profile
        }
        #endif
    }

    fileprivate nonisolated static func currentRuntime() async throws -> AnyEmbeddedSession {
        try requireLinkedProfile()
        guard let runtime = await AnyEmbeddedRuntime.shared.currentSession(),
              runtime.engineVersion.utf8.elementsEqual(ManagedCompleteFixtureProfile.anyRuntimeVersion.utf8),
              runtime.managedReadPolicy == .accountACLv1,
              runtime.expectedNetworkID == offlineNetworkID,
              runtime.baseURL.scheme == "http", runtime.baseURL.host == "127.0.0.1",
              runtime.baseURL.port != nil else { throw ManagedAnyCompleteNativeAcceptanceFailure.profile }
        return runtime
    }

    nonisolated static func json(_ value: AnyJSON) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private nonisolated static func tinyPNG() throws -> Data {
        guard let bytes = Data(base64Encoded:
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="),
              let source = CGImageSourceCreateWithData(bytes as CFData, nil),
              CGImageSourceGetCount(source) == 1,
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
              image.width == 1, image.height == 1 else { throw ManagedAnyCompleteNativeAcceptanceFailure.invalidPNG }
        return bytes
    }

    nonisolated static func writePrivate(_ bytes: Data, to url: URL) throws {
        guard bytes.count <= 16 << 20, !FileManager.default.fileExists(atPath: url.path) else {
            throw ManagedAnyCompleteNativeAcceptanceFailure.privateEvidence
        }
        try bytes.write(to: url, options: .withoutOverwriting)
        try FileManager.default.setAttributes([.posixPermissions: 0o600,
            .protectionKey: FileProtectionType.completeUntilFirstUserAuthentication], ofItemAtPath: url.path)
        let handle = try FileHandle(forWritingTo: url); defer { try? handle.close() }
        try handle.synchronize()
        guard try Data(contentsOf: url) == bytes else { throw ManagedAnyCompleteNativeAcceptanceFailure.privateEvidence }
    }

    // Byte-for-byte node data from the original embedded offline fixture. No
    // live coordinator, cross-peer ACL or network-availability claim is made.
    private nonisolated static let offlineNetworkID = "N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD"
    private nonisolated static let offlineNodeConfiguration = """
    networkId: N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD
    nodes:
      - peerId: FAKE_PEER_ID1
        addresses: [lol1-any-sync-node1.somefakesite.com:6666]
        types: [tree]
      - peerId: FAKE_PEER_ID2
        addresses: [lol1-file13.somefakesite.com:6666]
        types: [file]
      - peerId: FAKE_PEER_ID3
        addresses: [lol1-coord1.somefakesite.com:6666]
        types: [coordinator]
      - peerId: FAKE_PEER_ID4
        addresses: [lol1-cons1.somefakesite.com:6666]
        types: [consensus]
    """
}
#endif
