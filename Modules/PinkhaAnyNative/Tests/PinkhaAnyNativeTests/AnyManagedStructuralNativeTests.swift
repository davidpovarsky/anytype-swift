#if DEBUG && PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE
import Foundation
import CoreGraphics
import ImageIO
import XCTest
import ProtobufMessages
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyRuntime
import UnifiedDocumentsSDK
@testable import PinkhaAnyHost
@testable import PinkhaAnyNative

/// One real embedded runtime, one synthetic account and the original protected
/// journals. Integration requires the original 4f0feaef/8b1f9e68 scope/drain,
/// 0857131b acceptance hook, and unchanged bf808952 structural runtime profile.
/// The source carrier's 976d3eef evidence ancestry is not that code dependency.
///
/// This is native Swift/HTTP/journal acceptance, not a mounted editor, remote ACK,
/// account-sharing, process-crash or raw-peer confidentiality qualification.
/// Production capability flags stay false; its public entry must still refuse.
@MainActor
final class AnyManagedStructuralNativeTests: XCTestCase {
    func testOriginalManagedSourceStructuralKeyboardAndProtectedOwnerReopen() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(
            "managed-structural-native-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.structural.synthetic." + UUID().uuidString
        let evidence = try ManagedStructuralNativeEvidence(directory: directory,
                                                            credentialService: credentialService)
        let application = try AnyNativeApplication(dataDirectory: directory,
                                                   credentialService: credentialService)
        do {
            try Self.requireLinkedProfile()
            try await evidence.stage("original-account-space")
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let account = try await application.createAccount()
            try await evidence.bind(accountID: account.id, spaceID: "")
            // Disposable synthetic account only. The original recovery guard,
            // native credential vault and OS protection remain enabled.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Synthetic structural acceptance")
            try await evidence.bind(accountID: account.id, spaceID: spaceID)
            let owner = try await application.connectSpace(id: spaceID)
            let retained = try await Self.createAndEdit(application: application, owner: owner,
                                                       evidence: evidence)

            try await evidence.stage("await-first-original-owner-stop")
            await application.stop()
            guard await AnyEmbeddedRuntime.shared.currentSession() == nil else {
                throw ManagedStructuralNativeFailure.ownerDidNotStop
            }
            try await evidence.stage("restore-original-protected-owner")
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let restored = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(Data(restored.id.utf8), Data(account.id.utf8))
            let reopened = try await application.connectSpace(id: spaceID)
            XCTAssertNotEqual(reopened.session.generation, retained.ownerGeneration)
            try await Self.verifyReopen(application: application, owner: reopened,
                                        retained: retained, evidence: evidence)
            try await evidence.stage("await-final-original-owner-stop")
            await application.stop()
            guard await AnyEmbeddedRuntime.shared.currentSession() == nil else {
                throw ManagedStructuralNativeFailure.ownerDidNotStop
            }
            // A nonthrowing XCTest failure must preserve the same evidence as a
            // thrown error; a completed native call is not a passed test.
            guard let run = testRun, run.totalFailureCount == 0 else {
                throw ManagedStructuralNativeFailure.recordedAssertion
            }
            try await evidence.stage("success-cleanup")
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            try await evidence.cleanupCompleted("synthetic-credential")
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try await evidence.cleanupCompleted("original-creation-journal")
            try await AnyStructuralIntentJournal.removeAccountData(accountID: account.id)
            try await evidence.cleanupCompleted("original-structural-journal")
            try FileManager.default.removeItem(at: directory)
            try await evidence.cleanupCompleted("synthetic-native-directory")
            let receipt = try await evidence.finish(status: "passed", errorType: nil,
                                                    assertionCount: run.totalFailureCount)
            Self.attach(receipt, to: self)
        } catch {
            // Stop only this actual application's owner. Never export its seed,
            // control token, vault contents, request headers or arbitrary error.
            await application.stop()
            let receipt = try? await evidence.finish(status: "failed-retained",
                errorType: String(reflecting: type(of: error)),
                assertionCount: testRun?.totalFailureCount ?? 0)
            if let receipt { Self.attach(receipt, to: self) }
            // The original synthetic credential, native DB and protected
            // journals remain in place, except explicitly recorded cleanup
            // steps if the failure itself happened during success cleanup.
            throw ManagedStructuralNativeFailure.failedRetained
        }
    }

    private nonisolated static func createAndEdit(application: AnyNativeApplication,
        owner: AnyNativeWorkspaceOwner, evidence: ManagedStructuralNativeEvidence
    ) async throws -> ManagedStructuralNativeRetained {
        let runtime = try await currentProfileRuntime()
        let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
            session: owner.session, journal: owner.journal, objects: owner.objects,
            blocks: owner.blocks, expectedNetworkID: runtime.expectedNetworkID)
        let fence = ManagedStructuralNativeFence(application: application, owner: owner,
                                                 service: service, runtime: runtime)
        try await fence.validate()
        let source = try AnyManagedSourceKey(providerID: "pro02-native-structural-acceptance",
            workspaceID: "סביבת מקור/e\u{301}", sourceNamespace: "synthetic-original-source",
            sourceID: "document/" + UUID().uuidString)
        let title = "מסמך מבני מקורי"
        let paragraph = "בראשית שלום 🌱"
        let input = try AnyManagedSourceInput(source: source,
            operationID: "synthetic-batch/" + UUID().uuidString,
            payloadHash: AnyContentDigest.sha256(Data((title + "\n" + paragraph).utf8)),
            sourceHash: AnyContentDigest.sha256(Data(paragraph.utf8)),
            title: title, paragraph: paragraph)
        let operation = try service.prepareManagedSource(input, serverReadableConsent: true)
        let operationBytes = try operation.serialized()
        // This private fixture evidence is not a replacement authority journal.
        // The native source importer retains its original durable signed receipt.
        try await evidence.retain(operationBytes, name: "source-operation.json")
        try await evidence.stage("original-source-commit")
        let created = try await service.commitManagedSource(operation, serverReadableConsent: true) {
            try await evidence.retainSourceOutcome($0, name: "source-commit.json")
        }
        guard created.state == .committed, created.acknowledgement == .signedLocalCommit,
              let sourceChange = created.changeID else {
            throw ManagedStructuralNativeFailure.sourceReceipt
        }
        XCTAssertEqual(created.identity.source, source)
        XCTAssertEqual(created.currentReference, created.reference)
        XCTAssertEqual(created.currentState, "ready")
        XCTAssertFalse(created.replayed)
        let sdk = try ManagedDocumentsAdapter(service: service, workspaceID: source.workspaceID)
        let reference = try await sdk.resolve(nativeObjectID: created.reference.objectID)
        XCTAssertEqual(reference.logicalID, created.reference.logicalID)
        XCTAssertEqual(Data(reference.scope.workspaceID.utf8), Data(source.workspaceID.utf8))
        let snapshot = try await sdk.read(reference)
        XCTAssertEqual(snapshot.blocks.map(\.id), [created.reference.projectionID])
        XCTAssertEqual(Data((snapshot.singleParagraphSource ?? "").utf8), Data(paragraph.utf8))

        try await evidence.stage("original-managed-png")
        let png = try tinyPNG()
        let assetURL = await evidence.fixtureURL(name: "structural-fixture.png")
        try ManagedStructuralNativeEvidence.writePrivate(png, to: assetURL)
        let asset = try await sdk.attachAsset(to: snapshot, operationID: UUID(), fileURL: assetURL,
            name: "structural-fixture.png", mime: "image/png", serverReadableConsent: true)
        XCTAssertEqual(asset.sha256, AnyContentDigest.sha256(png))
        XCTAssertEqual(asset.size, Int64(png.count))
        let initialAssetBytes = try await sdk.readAsset(asset, in: reference)
        XCTAssertEqual(initialAssetBytes, png)

        // This is the sole structural journal in this lifetime. It opens the
        // real protected original path, never openForTesting or a second store.
        let journal = try await AnyStructuralIntentJournal.open(workspace: owner.workspace,
                                                                 networkID: runtime.expectedNetworkID)
        try await assertProductionRefusal(service: service, journal: journal,
                                           objectID: reference.nativeObjectID, fence: fence)
        let nonce = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        let result = try await service.withManagedStructuralNativeAcceptance(
            objectID: reference.nativeObjectID, journal: journal, nonce: nonce,
            authorize: { try await fence.validate() }) { store in
                try await evidence.stage("original-structural-activation")
                guard case .absent = try await store.open() else {
                    throw ManagedStructuralNativeFailure.unexpectedStructuralState
                }
                let activated = try verified(try await store.activate())
                XCTAssertEqual(activated.read.blocks.map(\.id), [created.reference.projectionID])
                XCTAssertEqual(activated.read.block(created.reference.projectionID)?.rawText, paragraph)
                XCTAssertTrue(activated.read.provisional)
                XCTAssertFalse(activated.read.seedCID.isEmpty)
                XCTAssertEqual(activated.changeID, activated.read.epochCID)
                let activationEntry = try journal.entry(activated.operationID)
                XCTAssertEqual(activationEntry.kind, "activation")
                XCTAssertEqual(activationEntry.state, "verified-provisional")
                XCTAssertEqual(Set(activationEntry.inputs.keys), ["seed", "epoch"])

                try await evidence.stage("original-keyboard-edit")
                let draft = paragraph + " המשך"
                let edit = try AnyStructuralKeyboardInput(read: activated.read,
                    objectID: reference.nativeObjectID, blockID: created.reference.projectionID,
                    action: .edit, draft: draft, selection: NSRange(location: draft.utf16.count, length: 0),
                    revision: 1, isComposing: false)
                let edited = try verified(try await store.apply(edit), operationID: edit.operationID)
                XCTAssertEqual(edited.read.blocks.map(\.id), activated.read.blocks.map(\.id))
                XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(edited.read,
                    request: edit.request, focusID: edited.focusID))
                let editEntry = try journal.entry(edit.operationID)
                try assertKeyboardReceipt(editEntry, input: edit, result: edited)

                try await evidence.stage("original-keyboard-split")
                let left = "בראשית "
                let split = try AnyStructuralKeyboardInput(read: edited.read,
                    objectID: reference.nativeObjectID, blockID: created.reference.projectionID,
                    action: .returnKey, draft: draft, selection: NSRange(location: left.utf16.count, length: 0),
                    revision: 2, isComposing: false)
                let divided = try verified(try await store.apply(split), operationID: split.operationID)
                guard let rightID = divided.focusID, rightID != created.reference.projectionID else {
                    throw ManagedStructuralNativeFailure.nativeBirthIdentity
                }
                XCTAssertEqual(divided.read.blocks.map(\.id), [created.reference.projectionID, rightID])
                XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(divided.read,
                    request: split.request, focusID: rightID))
                XCTAssertEqual(divided.focusUTF16, 0)
                let splitEntry = try journal.entry(split.operationID)
                try assertKeyboardReceipt(splitEntry, input: split, result: divided)
                let pending = try await store.retainedPendingOperation()
                XCTAssertNil(pending)
                let entries = try [activationEntry, editEntry, splitEntry].map(journalBytes)
                for (index, bytes) in entries.enumerated() {
                    try await evidence.retain(bytes, name: "original-journal-\(index).json")
                }
                try await evidence.retain(exactJSON(divided.read.original), name: "first-native-read.json")
                return ManagedStructuralNativeRetained(reference: reference, source: created.reference,
                    identity: created.identity, sourceChangeID: sourceChange, operationBytes: operationBytes,
                    asset: asset, assetBytes: png, read: divided.read,
                    activationOperationID: activated.operationID, edit: edit, split: split,
                    editChangeID: edited.changeID, splitChangeID: divided.changeID,
                    journalEntries: entries, ownerGeneration: owner.session.generation,
                    runtimeGeneration: runtime.generation)
            }
        // This new scoped callback has drained; the borrowed application remains
        // the same actual owner, and immutable asset reads still work.
        try await fence.validate()
        let afterControls = try await service.inspectManagedSource(objectID: reference.nativeObjectID,
                                                                   workspaceID: source.workspaceID)
        try assertSourceIdentity(afterControls, retained: result)
        let bytesAfterControls = try await sdk.readAsset(asset, in: reference)
        XCTAssertEqual(bytesAfterControls, png)
        return result
    }

    private nonisolated static func verifyReopen(application: AnyNativeApplication,
        owner: AnyNativeWorkspaceOwner, retained: ManagedStructuralNativeRetained,
        evidence: ManagedStructuralNativeEvidence) async throws {
        let runtime = try await currentProfileRuntime()
        XCTAssertNotEqual(runtime.generation, retained.runtimeGeneration)
        let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
            session: owner.session, journal: owner.journal, objects: owner.objects,
            blocks: owner.blocks, expectedNetworkID: runtime.expectedNetworkID)
        let fence = ManagedStructuralNativeFence(application: application, owner: owner,
                                                 service: service, runtime: runtime)
        try await fence.validate()
        try await evidence.stage("reopened-signed-source-and-asset")
        let inspected = try await service.inspectManagedSource(objectID: retained.reference.nativeObjectID,
            workspaceID: retained.reference.scope.workspaceID)
        try assertSourceIdentity(inspected, retained: retained)
        let exactOperationBytes = try await evidence.readRetained(name: "source-operation.json")
        XCTAssertEqual(exactOperationBytes, retained.operationBytes)
        let operation = try AnyManagedSourceOperation(restoring: exactOperationBytes)
        XCTAssertEqual(try operation.serialized(), exactOperationBytes)
        // Exact original signed source receipt, through this new authenticated
        // owner. This is read-only recovery, not a new import or fresh revision.
        let recovered = try await service.recoverManagedSource(operation, serverReadableConsent: true) {
            try await evidence.retainSourceOutcome($0, name: "source-recovered.json")
        }
        XCTAssertEqual(recovered.acknowledgement, .signedLocalCommit)
        XCTAssertEqual(recovered.state, .committed)
        XCTAssertEqual(recovered.changeID, retained.sourceChangeID)
        XCTAssertEqual(recovered.reference, retained.source)
        XCTAssertEqual(recovered.currentState, "unavailable")
        XCTAssertNil(recovered.currentReference)
        XCTAssertTrue(recovered.replayed)
        let sdk = try ManagedDocumentsAdapter(service: service,
                                               workspaceID: retained.reference.scope.workspaceID)
        let sameReference = try await sdk.resolve(nativeObjectID: retained.reference.nativeObjectID)
        XCTAssertEqual(sameReference, retained.reference)
        let bytes = try await sdk.readAsset(retained.asset, in: sameReference)
        XCTAssertEqual(bytes, retained.assetBytes)
        let assets = try await sdk.assets(in: sameReference)
        XCTAssertEqual(assets.assets, [retained.asset])
        XCTAssertNil(assets.nextCursor)

        let journal = try await AnyStructuralIntentJournal.open(workspace: owner.workspace,
                                                                 networkID: runtime.expectedNetworkID)
        try await assertProductionRefusal(service: service, journal: journal,
            objectID: sameReference.nativeObjectID, fence: fence)
        let ids = [retained.activationOperationID, retained.edit.operationID, retained.split.operationID]
        for (index, operationID) in ids.enumerated() {
            XCTAssertEqual(try journalBytes(journal.entry(operationID)), retained.journalEntries[index])
        }
        let nonce = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        try await service.withManagedStructuralNativeAcceptance(objectID: sameReference.nativeObjectID,
            journal: journal, nonce: nonce, authorize: { try await fence.validate() }) { store in
                try await evidence.stage("reopened-structural-current-read")
                let current = try currentRead(try await store.open())
                // Only these documented host-local counters are excluded from
                // the cross-owner comparison. Order, unknown fields, canonical
                // anyenc bytes, identities, signed history and frontier stay exact.
                XCTAssertEqual(try sharedReadBytes(current), try sharedReadBytes(retained.read))
                XCTAssertEqual(current.blocks.map(\.canonicalContent), retained.read.blocks.map(\.canonicalContent))
                XCTAssertEqual(current.blocks.map(\.id), retained.read.blocks.map(\.id))
                XCTAssertEqual(current.frontier, retained.read.frontier)
                XCTAssertEqual(current.historySHA256, retained.read.historySHA256)
                try assertApplied(current, changeID: retained.editChangeID)
                try assertApplied(current, changeID: retained.splitChangeID)
                let originalSplit = try await store.retainedKeyboardRequest(operationID: retained.split.operationID)
                XCTAssertEqual(try exactJSON(originalSplit ?? .null), try exactJSON(retained.split.request))
                let pending = try await store.retainedPendingOperation()
                XCTAssertNil(pending)

                try await evidence.stage("same-owner-read-only-reconcile-and-stale-intent")
                let before = try exactJSON(current.original)
                let reconciled = try currentRead(try await store.reconcile())
                XCTAssertEqual(try exactJSON(reconciled.original), before)
                do {
                    _ = try await store.apply(retained.split)
                    XCTFail("An old captured keyboard intent was dispatched against a later projection.")
                } catch AnyStructuralEditorError.staleInput {}
                let after = try currentRead(try await store.open())
                XCTAssertEqual(try exactJSON(after.original), before)
                for (index, operationID) in ids.enumerated() {
                    XCTAssertEqual(try journalBytes(journal.entry(operationID)), retained.journalEntries[index])
                }
                try await evidence.retain(before, name: "reopened-native-read.json")
            }
        try await fence.validate()
    }

    private nonisolated static func assertProductionRefusal(service: AnyManagedWorkspaceService,
        journal: AnyStructuralIntentJournal, objectID: String, fence: ManagedStructuralNativeFence) async throws {
        do {
            let _: Void = try await service.withStructuralDocument(objectID: objectID, journal: journal,
                authorize: { try await fence.validate() }) { _ in
                    throw ManagedStructuralNativeFailure.productionGateOpened
                }
            throw ManagedStructuralNativeFailure.productionGateOpened
        } catch AnyStructuralEditorError.unqualifiedRuntime {
            // The separately compiled hook never changes production admission.
        }
    }

    private nonisolated static func assertSourceIdentity(_ value: AnyManagedSourceOutcome,
        retained: ManagedStructuralNativeRetained) throws {
        XCTAssertEqual(value.state, .inspected)
        XCTAssertNil(value.acknowledgement)
        XCTAssertNil(value.changeID)
        XCTAssertNotNil(value.evidenceChangeID)
        XCTAssertEqual(value.currentState, "unavailable")
        XCTAssertNil(value.currentReference)
        XCTAssertEqual(value.identity.source, retained.identity.source)
        XCTAssertEqual(Data(value.identity.accountID.utf8), Data(retained.identity.accountID.utf8))
        XCTAssertEqual(Data(value.identity.networkID.utf8), Data(retained.identity.networkID.utf8))
        XCTAssertEqual(Data(value.identity.spaceID.utf8), Data(retained.identity.spaceID.utf8))
        XCTAssertEqual(value.identity.digest, retained.identity.digest)
        XCTAssertEqual(value.reference.logicalID, retained.source.logicalID)
        XCTAssertEqual(value.reference.objectID, retained.source.objectID)
        XCTAssertEqual(value.reference.projectionID, retained.source.projectionID)
    }

    private nonisolated static func assertKeyboardReceipt(_ entry: AnyStructuralJournalEntry,
        input: AnyStructuralKeyboardInput, result: ManagedStructuralNativeVerified) throws {
        XCTAssertEqual(entry.kind, "keyboard")
        XCTAssertEqual(entry.state, "verified-provisional")
        XCTAssertEqual(entry.operationID, input.operationID)
        XCTAssertEqual(try exactJSON(entry.request), try exactJSON(input.request))
        XCTAssertNotNil(entry.inputs["group"])
        let committed = entry.observations.filter { $0.role == "group/commit" }
        XCTAssertEqual(committed.count, 1)
        let envelope = try XCTUnwrap(committed.first?.body)
        XCTAssertEqual(envelope["error"], .null)
        let receipt = try XCTUnwrap(envelope["result"])
        XCTAssertEqual(receipt["ChangeID"]?.string, result.changeID)
        XCTAssertEqual(receipt["NativeRecordObserved"]?.bool, true)
        XCTAssertEqual(receipt["GlobalConflictAcceptanceFinal"]?.bool, false)
        XCTAssertEqual(receipt["CurrentWriterLeaseGranted"]?.bool, false)
        XCTAssertEqual(receipt["ProjectionQualified"]?.bool, false)
        try assertApplied(result.read, changeID: result.changeID)
    }

    private nonisolated static func assertApplied(_ read: AnyStructuralRead, changeID: String) throws {
        let matching = read.outcomes.filter { $0["ChangeID"]?.string?.utf8.elementsEqual(changeID.utf8) == true }
        XCTAssertEqual(matching.count, 1)
        XCTAssertEqual(matching.first?["Status"]?.string, "applied-provisionally")
        XCTAssertTrue(read.provisional)
    }

    private nonisolated static func verified(_ state: AnyStructuralOperationState,
        operationID: String? = nil) throws -> ManagedStructuralNativeVerified {
        guard case let .verifiedProvisional(operation, change, read, focus, offset) = state,
              !operation.isEmpty, !change.isEmpty,
              operationID.map({ $0.utf8.elementsEqual(operation.utf8) }) ?? true else {
            throw ManagedStructuralNativeFailure.unexpectedStructuralState
        }
        return .init(operationID: operation, changeID: change, read: read, focusID: focus, focusUTF16: offset)
    }

    private nonisolated static func currentRead(_ state: AnyStructuralOperationState) throws -> AnyStructuralRead {
        guard case .current(let read) = state else { throw ManagedStructuralNativeFailure.unexpectedStructuralState }
        return read
    }

    private nonisolated static func sharedReadBytes(_ read: AnyStructuralRead) throws -> Data {
        guard var fields = read.original.object,
              fields["LocalAddSeq"]?.integer != nil, fields["LocalApplySeq"]?.integer != nil else {
            throw ManagedStructuralNativeFailure.missingNativeCounters
        }
        fields["LocalAddSeq"] = .integer(0)
        fields["LocalApplySeq"] = .integer(0)
        return try exactJSON(.object(fields))
    }

    private nonisolated static func exactJSON(_ value: AnyJSON) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private nonisolated static func journalBytes(_ entry: AnyStructuralJournalEntry) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(entry)
    }

    fileprivate nonisolated static func requireLinkedProfile() throws {
        guard AnyEmbeddedBuild.linked == .pinkhaUnifiedManagedStructuralV1 else {
            throw ManagedStructuralNativeFailure.profile
        }
    }

    fileprivate nonisolated static func currentProfileRuntime() async throws -> AnyEmbeddedSession {
        try requireLinkedProfile()
        guard let runtime = await AnyEmbeddedRuntime.shared.currentSession(),
              runtime.engineVersion == PinkhaUnifiedManagedStructuralRuntimeProfile.anyRuntimeVersion,
              runtime.expectedNetworkID.utf8.elementsEqual(offlineNetworkID.utf8),
              runtime.baseURL.scheme == "http", runtime.baseURL.host == "127.0.0.1",
              runtime.baseURL.port != nil else { throw ManagedStructuralNativeFailure.profile }
        return runtime
    }

    private nonisolated static func tinyPNG() throws -> Data {
        guard let bytes = Data(base64Encoded:
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="),
              let source = CGImageSourceCreateWithData(bytes as CFData, nil),
              CGImageSourceGetCount(source) == 1,
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil), image.width == 1, image.height == 1 else {
            throw ManagedStructuralNativeFailure.invalidPNG
        }
        return bytes
    }

    private static func attach(_ receipt: Data, to test: XCTestCase) {
        let attachment = XCTAttachment(data: receipt, uniformTypeIdentifier: "public.json")
        attachment.name = "managed-structural-native-public-receipt"
        attachment.lifetime = .keepAlways
        test.add(attachment)
    }

    fileprivate nonisolated static let offlineNetworkID = "N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD"
    private static let offlineNodeConfiguration = """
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

private struct ManagedStructuralNativeFence: Sendable {
    let application: AnyNativeApplication
    let owner: AnyNativeWorkspaceOwner
    let service: AnyManagedWorkspaceService
    let runtime: AnyEmbeddedSession

    func validate() async throws {
        try Task.checkCancellation()
        let selected = await application.currentWorkspace()
        let actual = try await AnyManagedStructuralNativeTests.currentProfileRuntime()
        guard selected?.session === owner.session,
              actual.generation == runtime.generation, actual.baseURL == runtime.baseURL,
              actual.engineVersion.utf8.elementsEqual(runtime.engineVersion.utf8),
              actual.expectedNetworkID.utf8.elementsEqual(runtime.expectedNetworkID.utf8),
              owner.client.baseURL == actual.baseURL,
              service.scope.generation == owner.session.generation,
              service.scope.engineStartedAt.utf8.elementsEqual(owner.session.engineStartedAt.utf8),
              service.scope.accountID.utf8.elementsEqual(owner.workspace.accountID.utf8),
              service.scope.spaceID.utf8.elementsEqual(owner.workspace.spaceID.utf8),
              service.networkID.utf8.elementsEqual(actual.expectedNetworkID.utf8) else {
            throw ManagedStructuralNativeFailure.ownerScope
        }
        // The Host helper independently rechecks original native account/run,
        // current managed identity/class and the original application lease.
        try Task.checkCancellation()
    }
}

private struct ManagedStructuralNativeVerified: Sendable {
    let operationID: String
    let changeID: String
    let read: AnyStructuralRead
    let focusID: String?
    let focusUTF16: Int?
}

private struct ManagedStructuralNativeRetained: Sendable {
    let reference: UnifiedDocumentReference
    let source: AnyManagedSourceReference
    let identity: AnyManagedSourceIdentity
    let sourceChangeID: String
    let operationBytes: Data
    let asset: AnyManagedAssetReference
    let assetBytes: Data
    let read: AnyStructuralRead
    let activationOperationID: String
    let edit: AnyStructuralKeyboardInput
    let split: AnyStructuralKeyboardInput
    let editChangeID: String
    let splitChangeID: String
    let journalEntries: [Data]
    let ownerGeneration: UUID
    let runtimeGeneration: UUID
}

private enum ManagedStructuralNativeFailure: Error {
    case profile, ownerScope, ownerDidNotStop, sourceReceipt, productionGateOpened
    case unexpectedStructuralState, nativeBirthIdentity, missingNativeCounters, invalidPNG
    case recordedAssertion, evidenceMismatch, failedRetained
}

/// Bounded private test evidence only. This actor owns no SDK, credential, native
/// store or operation authority; original journals remain in their original paths.
private actor ManagedStructuralNativeEvidence {
    private let directory: URL
    private let privateDirectory: URL
    private let receiptURL: URL
    private let credentialService: String
    private var currentStage = "initialization"
    private var hashes: [String: String] = [:]
    private var completedCleanup: [String] = []

    init(directory: URL, credentialService: String) throws {
        self.directory = directory
        self.privateDirectory = directory.appendingPathComponent("private-evidence", isDirectory: true)
        self.receiptURL = directory.deletingLastPathComponent().appendingPathComponent(
            directory.lastPathComponent + "-public-receipt.json")
        self.credentialService = credentialService
        try FileManager.default.createDirectory(at: privateDirectory, withIntermediateDirectories: true,
            attributes: [.posixPermissions: 0o700,
                         .protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
        let locator = try JSONSerialization.data(withJSONObject: ["credentialService": credentialService],
                                                 options: [.sortedKeys])
        try Self.writePrivate(locator, to: privateDirectory.appendingPathComponent("synthetic-vault-locator.json"))
        hashes["synthetic-vault-locator.json"] = AnyContentDigest.sha256(locator)
    }

    func stage(_ value: String) throws {
        currentStage = value
        let bytes = try JSONSerialization.data(withJSONObject: ["stage": value], options: [.sortedKeys])
        try Self.writePrivate(bytes, to: privateDirectory.appendingPathComponent("stage.json"))
    }

    func bind(accountID: String, spaceID: String) throws {
        let bytes = try JSONSerialization.data(withJSONObject: ["credentialService": credentialService,
            "accountID": accountID, "spaceID": spaceID], options: [.sortedKeys])
        try retain(bytes, name: spaceID.isEmpty ? "synthetic-account-locator.json" : "synthetic-space-locator.json")
    }

    func fixtureURL(name: String) -> URL { privateDirectory.appendingPathComponent(name) }

    func retain(_ bytes: Data, name: String) throws {
        guard bytes.count <= 16 << 20, !name.contains("/"), name != ".", name != ".." else {
            throw ManagedStructuralNativeFailure.evidenceMismatch
        }
        let path = privateDirectory.appendingPathComponent(name)
        if FileManager.default.fileExists(atPath: path.path) {
            guard try Data(contentsOf: path) == bytes else { throw ManagedStructuralNativeFailure.evidenceMismatch }
        } else { try Self.writePrivate(bytes, to: path) }
        hashes[name] = AnyContentDigest.sha256(bytes)
    }

    func readRetained(name: String) throws -> Data {
        let bytes = try Data(contentsOf: privateDirectory.appendingPathComponent(name))
        guard hashes[name] == AnyContentDigest.sha256(bytes) else {
            throw ManagedStructuralNativeFailure.evidenceMismatch
        }
        return bytes
    }

    func retainSourceOutcome(_ value: AnyManagedSourceOutcome, name: String) throws {
        // Explicit public receipt fields; no introspection of service/session,
        // control capabilities, account keys or credential objects.
        let body: [String: String] = ["state": value.state.rawValue,
            "acknowledgement": value.acknowledgement?.rawValue ?? "",
            "operationID": value.operationID ?? "", "fingerprint": value.fingerprint ?? "",
            "changeID": value.changeID ?? "", "evidenceChangeID": value.evidenceChangeID ?? "",
            "logicalID": value.reference.logicalID.uuidString,
            "objectID": value.reference.objectID, "projectionID": value.reference.projectionID,
            "revision": value.reference.revision, "currentState": value.currentState,
            "replayed": String(value.replayed)]
        try retain(JSONSerialization.data(withJSONObject: body, options: [.sortedKeys]), name: name)
    }

    func cleanupCompleted(_ name: String) throws {
        completedCleanup.append(name)
        _ = try finish(status: "cleanup-in-progress", errorType: nil, assertionCount: 0)
    }

    func finish(status: String, errorType: String?, assertionCount: Int) throws -> Data {
        var body: [String: Any] = ["contract": "pro02-managed-structural-native-acceptance-v1",
            "status": status, "stage": currentStage, "assertionFailures": assertionCount,
            "nativeCommit": PinkhaUnifiedManagedStructuralRuntimeProfile.anyCommit,
            "sourceManifestSHA256": PinkhaUnifiedManagedStructuralRuntimeProfile.sourceManifestSHA256,
            "evidenceHashes": hashes, "completedCleanup": completedCleanup,
            "fixtureDirectoryExists": FileManager.default.fileExists(atPath: directory.path),
            "privateEvidenceDirectoryExists": FileManager.default.fileExists(atPath: privateDirectory.path),
            "privateEvidenceFilesExist": Dictionary(uniqueKeysWithValues: hashes.keys.sorted().map {
                ($0, FileManager.default.fileExists(atPath: privateDirectory.appendingPathComponent($0).path))
            }),
            "fixtureDirectory": directory.path, "retentionPolicy": "preserve-original-synthetic-owner-on-failure",
            "productionRuntimeQualified": false, "productionKeyboardActivated": false,
            "remoteAcknowledgement": false, "threeApplicationAcceptance": false,
            "crashRecoveryAcceptance": false, "rawPeerAuthorizationAcceptance": false]
        if let errorType { body["errorType"] = errorType }
        let bytes = try JSONSerialization.data(withJSONObject: body, options: [.sortedKeys])
        try Self.writePrivate(bytes, to: receiptURL)
        return bytes
    }

    nonisolated static func writePrivate(_ bytes: Data, to url: URL) throws {
        try bytes.write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600,
            .protectionKey: FileProtectionType.completeUntilFirstUserAuthentication], ofItemAtPath: url.path)
        let handle = try FileHandle(forWritingTo: url)
        defer { try? handle.close() }
        try handle.synchronize()
        guard try Data(contentsOf: url) == bytes else { throw ManagedStructuralNativeFailure.evidenceMismatch }
    }
}
#endif
