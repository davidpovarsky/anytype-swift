#if DEBUG && PINKHA_STRUCTURAL_HTTP_ACCEPTANCE && canImport(Darwin)
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Actual Swift Host -> original bound Go HTTP -> genuine disposable Store.
/// This opt-in cohort never enables the production capability and never skips
/// a missing fixture. Go independently verifies the final native projection.
final class NativeStructuralKeyboardHTTPTests: XCTestCase, @unchecked Sendable {
    func testActualNativeActivationLostACKInverseAndColdDiscovery() async throws {
        let environment = ProcessInfo.processInfo.environment
        let inputPath = try XCTUnwrap(environment["PINKHA_STRUCTURAL_HANDSHAKE"])
        let outputPath = try XCTUnwrap(environment["PINKHA_STRUCTURAL_RESULT"])
        try require(inputPath.hasPrefix("/") && outputPath.hasPrefix("/") && inputPath != outputPath,
                    "two exact owned absolute paths are required")
        let output = URL(fileURLWithPath: outputPath)
        try require(!FileManager.default.fileExists(atPath: outputPath), "a prior result cannot be replaced")
        let input = try Data(contentsOf: URL(fileURLWithPath: inputPath))
        try require(input.count > 0 && input.count <= 8192, "whole bounded handshake required")
        let handshake = try JSONDecoder().decode(Handshake.self, from: input)
        try require(handshake.protocolName == "pinkha-native-structural-keyboard-http-v1" &&
                    !handshake.runtimeQualified && !handshake.keyboardActivated,
                    "fixture availability cannot be promoted to production activation")
        try require(AnyNativeCreationIdentity.isHex(handshake.nonce, count: 32), "owned nonce required")
        let url = try XCTUnwrap(URL(string: handshake.baseURL))
        try require(url.scheme == "http" && url.host == "127.0.0.1" && url.port != nil &&
                    url.user == nil && url.password == nil && url.query == nil && url.fragment == nil &&
                    (url.path.isEmpty || url.path == "/"), "exact owned loopback required")
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
                                                 attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: handshake.accountID, spaceID: handshake.spaceID)
        let client = try AnyHTTPClient(baseURL: url, expectedAccountID: workspace.accountID)
        let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        var owner: AnyStructuralDocumentStore?
        var coldOwner: AnyStructuralDocumentStore?
        var coldSession: AnyApplicationSession?
        do {
            let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
                networkID: handshake.networkID, parent: parent)
            var productionRefused = false
            do {
                _ = try await AnyStructuralDocumentStore.connect(client: client, session: session,
                    objectID: handshake.objectID, networkID: handshake.networkID, journal: journal, authorize: {})
            } catch AnyStructuralEditorError.unqualifiedRuntime { productionRefused = true }
            try require(productionRefused, "the public production gate must still refuse this unqualified fixture")
            let store = try await AnyStructuralDocumentStore.connectForOwnedNativeAcceptance(client: client,
                session: session, objectID: handshake.objectID, networkID: handshake.networkID,
                journal: journal, nonce: handshake.nonce, authorize: {})
            owner = store
            guard case .absent = try await store.open() else { throw Failure("fixture object already had an epoch") }
            let activation = try verified(try await store.activate())
            let initial = activation.read
            try require(initial.blocks.count == 1 && initial.blocks[0].id == handshake.blockID &&
                        initial.blocks[0].rawText == "אב 🌱 tail", "actual activation read is required")

            let split = try AnyStructuralKeyboardInput(read: initial, objectID: handshake.objectID,
                blockID: handshake.blockID, action: .returnKey, draft: "אב 🌱 tail",
                selection: .init(location: 5, length: 0), revision: 1, isComposing: false)
            var lost = false
            do { _ = try await store.apply(split) }
            catch AnyEngineError.writeUncertain { lost = true }
            try require(lost, "the owned native fixture must actually lose its first successful commit ACK")
            try require(try await store.retainedPendingOperation() == split.operationID,
                        "unknown reply must retain the original operation")
            let retainedRequest = try await store.retainedPendingKeyboardRequest()
            let retained = try XCTUnwrap(retainedRequest)
            try require(try AnyStructuralContract.same(retained, split.request), "whole visible input changed")
            let reconciled = try verified(try await store.reconcile())
            try require(reconciled.operation == split.operationID, "reconciliation allocated another operation")
            try require(try AnyStructuralKeyboardInput.matchesReadback(reconciled.read,
                request: split.request, focusID: reconciled.focus), "fresh native birth/text are required")
            try require(reconciled.read.blocks.count == 2 &&
                        reconciled.read.blocks[0].rawText == "אב 🌱" &&
                        reconciled.read.blocks[1].rawText == " tail", "Return did not preserve both sides")

            let right = reconciled.read.blocks[1]
            let join = try AnyStructuralKeyboardInput(read: reconciled.read, objectID: handshake.objectID,
                blockID: right.id, action: .backspace, draft: " tail!", selection: .init(location: 0, length: 0),
                previousDraft: reconciled.read.blocks[0].rawText, revision: 2, isComposing: false)
            let joined = try verified(try await store.apply(join))
            try require(try AnyStructuralKeyboardInput.matchesReadback(joined.read, request: join.request,
                focusID: joined.focus), "boundary join was not read back")
            let undone = try verified(try await store.inverse(changeID: joined.change, redo: false))
            try require(undone.read.blocks.count == 2 &&
                        undone.read.blocks[0].rawText == "אב 🌱" &&
                        undone.read.blocks[1].rawText == " tail", "native receipt Undo must restore the original rows")
            let redone = try verified(try await store.inverse(changeID: undone.change, redo: true))
            try require(redone.read.blocks.count == 1 && redone.read.blocks[0].rawText == "אב 🌱 tail!",
                        "native receipt Redo must restore the joined text")

            // A fresh local client has no remembered seed/epoch intent. The
            // native optional capture must discover the genuine signed epoch.
            let coldParent = parent.appendingPathComponent("fresh-client", isDirectory: true)
            try FileManager.default.createDirectory(at: coldParent, withIntermediateDirectories: false,
                                                     attributes: [.posixPermissions: 0o700])
            let empty = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
                networkID: handshake.networkID, parent: coldParent)
            XCTAssertNil(try empty.unresolved(objectID: handshake.objectID))
            let nextSession = try await AnyApplicationSession.connect(client: client, workspace: workspace)
            coldSession = nextSession
            let next = try await AnyStructuralDocumentStore.connectForOwnedNativeAcceptance(client: client,
                session: nextSession, objectID: handshake.objectID, networkID: handshake.networkID,
                journal: empty, nonce: handshake.nonce, authorize: {})
            coldOwner = next
            guard case .current(let discovered) = try await next.open() else {
                throw Failure("fresh client failed unique signed epoch discovery")
            }
            try require(discovered.epochCID == redone.read.epochCID &&
                        discovered.projectionSHA256 == redone.read.projectionSHA256,
                        "fresh discovery did not preserve the actual current projection")
            await store.revoke(); await session.revokeAndDrain()
            var refused = false
            do { _ = try await store.open() }
            catch AnyStructuralEditorError.sessionClosed { refused = true }
            try require(refused, "revoked mounted owner must not deliver current content")
            await next.revoke(); await nextSession.revokeAndDrain()
            try write(.object([
                "Protocol": .string(handshake.protocolName), "Nonce": .string(handshake.nonce),
                "Completed": .bool(true), "HandshakeSHA256": .string(AnyContentDigest.sha256(input)),
                "Projection": discovered.original,
                "Changes": .array([reconciled.change, joined.change, undone.change, redone.change].map(AnyJSON.string)),
                "NoSecondCommitAfterLostACK": .bool(true), "ColdDiscoveryWithoutEpochIntent": .bool(true),
                "RevokedOwnerRefused": .bool(true), "ProductionActivation": .bool(false)
            ]), to: output)
        } catch {
            if let owner { await owner.revoke() }
            if let coldOwner { await coldOwner.revoke() }
            await session.revokeAndDrain()
            if let coldSession { await coldSession.revokeAndDrain() }
            try? write(.object([
                "Protocol": .string(handshake.protocolName), "Nonce": .string(handshake.nonce),
                "Completed": .bool(false), "ProductionActivation": .bool(false)
            ]), to: output)
            throw error
        }
    }

    private func verified(_ state: AnyStructuralOperationState) throws ->
        (operation: String, change: String, read: AnyStructuralRead, focus: String?) {
        guard case .verifiedProvisional(let operation, let change, let read, let focus, _) = state else {
            throw Failure("actual independent provisional read is required")
        }
        return (operation, change, read, focus)
    }
    private struct Handshake: Decodable {
        let protocolName, nonce, baseURL, accountID, networkID, spaceID, objectID, blockID: String
        let runtimeQualified, keyboardActivated: Bool
        enum CodingKeys: String, CodingKey {
            case protocolName = "protocol"
            case nonce, baseURL, accountID, networkID, spaceID, objectID, blockID, runtimeQualified, keyboardActivated
        }
    }
    private struct Failure: Error {
        let message: String
        init(_ message: String) { self.message = message }
    }
    private func require(_ condition: Bool, _ message: String) throws {
        guard condition else { throw Failure(message) }
    }
    private func write(_ value: AnyJSON, to output: URL) throws {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(value)
        try require(bytes.count > 0 && bytes.count <= 65536, "bounded complete original result required")
        let temporary = output.deletingLastPathComponent().appendingPathComponent(".structural-" + UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: temporary) }
        try bytes.write(to: temporary, options: .withoutOverwriting)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: temporary.path)
        try FileManager.default.linkItem(at: temporary, to: output)
    }
}
#endif
