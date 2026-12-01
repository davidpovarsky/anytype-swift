#if DEBUG && PINKHA_STRUCTURAL_HTTP_ACCEPTANCE && canImport(Darwin)
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// One actual original Store commit whose response is held by the selected Go
/// fixture. This proves Store retirement/drain and journal retention only. The
/// public managed wrapper still refuses the unqualified native capabilities.
final class NativeStructuralDrainHTTPTests: XCTestCase, @unchecked Sendable {
    func testActualNativeLateACKRetainedWhileStoreDrains() async throws {
        let environment = ProcessInfo.processInfo.environment
        let inputPath = try XCTUnwrap(environment["PINKHA_STRUCTURAL_DRAIN_HANDSHAKE"])
        let outputPath = try XCTUnwrap(environment["PINKHA_STRUCTURAL_DRAIN_RESULT"])
        try Self.require(inputPath.hasPrefix("/") && outputPath.hasPrefix("/") && inputPath != outputPath,
                         "distinct owned absolute handshake/result paths are required")
        try Self.require(!FileManager.default.fileExists(atPath: outputPath), "a stale result cannot be replaced")
        let input = try Data(contentsOf: URL(fileURLWithPath: inputPath))
        try Self.require(!input.isEmpty && input.count <= 8192, "whole bounded handshake required")
        let handshake = try JSONDecoder().decode(Handshake.self, from: input)
        try Self.require(handshake.protocolName == Self.protocolName && !handshake.runtimeQualified && !handshake.keyboardActivated,
                         "fixture availability cannot qualify the production runtime")
        try Self.require(AnyNativeCreationIdentity.isHex(handshake.nonce, count: 32), "original random nonce required")
        let url = try XCTUnwrap(URL(string: handshake.baseURL))
        try Self.require(url.scheme == "http" && url.host == "127.0.0.1" && url.port != nil &&
                         url.user == nil && url.password == nil && url.query == nil && url.fragment == nil &&
                         (url.path.isEmpty || url.path == "/"), "exact owned loopback required")
        try Self.require(handshake.controlPath == "/__pinkha_structural_drain/" + handshake.nonce,
                         "test control path must bind the same owned nonce")
        let control = Control(baseURL: url, path: handshake.controlPath, nonce: handshake.nonce)
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("structural-drain-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        var completed = false
        // Failure keeps the synthetic protected journal for diagnosis.
        defer { if completed { try? FileManager.default.removeItem(at: parent) } }
        var phase = "original-session-connect"
        var owner: AnyApplicationSession?
        let output = URL(fileURLWithPath: outputPath)
        var result: [String: AnyJSON] = [
            "Protocol": .string(handshake.protocolName), "Nonce": .string(handshake.nonce),
            "HandshakeSHA256": .string(AnyContentDigest.sha256(input)), "JournalPath": .string(parent.path),
            "Completed": .bool(false), "ProductionActivation": .bool(false)
        ]
        do {
            let workspace = try AnyTorahWorkspace(accountID: handshake.accountID, spaceID: handshake.spaceID)
            let client = try AnyHTTPClient(baseURL: url, expectedAccountID: workspace.accountID)
            let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
            owner = session
            phase = "held-original-response-and-store-drain"
            // Reuse the original owner lease across the whole editor lifetime.
            // The test-only constructor retains its original nonce/loopback and
            // false-capability guards; no managed production guard is changed.
            let observed = try await session.perform { lease in
                try await Self.exercise(client: client, session: session, workspace: workspace,
                    handshake: handshake, journalParent: parent, control: control,
                    authorize: { try await lease.validate() })
            }
            phase = "reopen-original-protected-journal"
            // exercise has returned and released its original journal owner.
            // Reopening the same protected files proves more than an in-memory
            // observation. It neither creates a replacement journal nor a Store.
            let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
                networkID: handshake.networkID, parent: parent)
            let reopened = try journal.entry(observed.operationID)
            try Self.require(try AnyStructuralContract.same(reopened.request, observed.request), "reopened original request changed")
            try Self.require(try AnyStructuralContract.same(reopened.inputs["group"] ?? .null, observed.groupInput), "reopened original CAS changed")
            let acknowledgements = reopened.observations.filter { $0.role == "group/commit" }
            try Self.require(acknowledgements.count == 1, "one actual late native ACK must be durable")
            try Self.require(try AnyStructuralContract.same(acknowledgements[0].body, observed.acknowledgement), "durable native ACK changed")
            phase = "read-only-reconciliation-with-same-application-owner"
            let recovered = try await AnyStructuralDocumentStore.connectForOwnedNativeAcceptance(client: client,
                session: session, objectID: handshake.objectID, networkID: handshake.networkID,
                journal: journal, nonce: handshake.nonce, authorize: {})
            let current: AnyStructuralRead
            do {
                guard case .pending(let retained, _, _) = try await recovered.open(), retained == observed.operationID else {
                    throw Failure("retired operation must remain unresolved until original reconciliation")
                }
                guard case .verifiedProvisional(let operation, let change, let read, _, _) = try await recovered.reconcile() else {
                    throw Failure("original read-only status/read did not verify the native group")
                }
                try Self.require(operation == observed.operationID && change == observed.changeID,
                                 "reconciliation replaced the original operation or signed CID")
                try Self.require(read.blocks.count == 2 && read.blocks[0].id == handshake.blockID &&
                                 read.blocks[0].rawText == "אב 🌱" && read.blocks[1].rawText == " tail",
                                 "the one genuine native Return was not read back")
                current = read
                await recovered.revokeAndDrain()
            } catch {
                await recovered.revokeAndDrain()
                throw error
            }
            try Self.require(await session.isActive, "document retirement must not revoke its borrowed application owner")
            try await session.perform { lease in try await lease.validate() }
            let status = try await control.status()
            try Self.require(status["commitRequests"]?.integer == 1 && status["responseWritten"]?.bool == true,
                             "reconciliation sent another commit or did not receive the held response")
            result.merge([
                "Completed": .bool(true), "Phase": .string("complete"),
                "OperationID": .string(observed.operationID), "Acknowledgement": observed.acknowledgement,
                "GroupInput": observed.groupInput, "RetainedRequest": observed.request,
                "ResponseSHA256": .string(observed.responseSHA256), "Projection": current.original,
                "WaitingObservedBeforeRelease": .bool(true), "RetiredStoreRefused": .bool(true),
                "RetiredOperationDidNotDeliver": .bool(true), "OriginalOwnerActive": .bool(true),
                "JournalReopenedWithAcknowledgement": .bool(true)
            ], uniquingKeysWith: { _, new in new })
            await session.revokeAndDrain()
            try Self.write(.object(result), to: output)
            completed = true
        } catch {
            // Release only this fixture response. Original uncertainty/evidence
            // remains; cleanup never invents an ACK or deletes the journal.
            try? await control.release()
            if let owner { await owner.revokeAndDrain() }
            result["Completed"] = .bool(false)
            result["Phase"] = .string(phase)
            try? Self.write(.object(result), to: output)
            throw error
        }
    }

    private static func exercise(client: AnyHTTPClient, session: AnyApplicationSession,
        workspace: AnyTorahWorkspace, handshake: Handshake, journalParent: URL, control: Control,
        authorize: @escaping @Sendable () async throws -> Void) async throws -> Observation {
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
            networkID: handshake.networkID, parent: journalParent)
        var productionRefused = false
        do {
            _ = try await AnyStructuralDocumentStore.connect(client: client, session: session,
                objectID: handshake.objectID, networkID: handshake.networkID, journal: journal, authorize: authorize)
        } catch AnyStructuralEditorError.unqualifiedRuntime { productionRefused = true }
        try require(productionRefused, "the original public production capability guard must still refuse")
        let store = try await AnyStructuralDocumentStore.connectForOwnedNativeAcceptance(client: client,
            session: session, objectID: handshake.objectID, networkID: handshake.networkID,
            journal: journal, nonce: handshake.nonce, authorize: authorize)
        var operation: Task<AnyStructuralOperationState, Error>?
        var retirement: Task<Void, Never>?
        do {
            guard case .absent = try await store.open() else { throw Failure("fixture already has an epoch") }
            guard case .verifiedProvisional(_, _, let initial, _, _) = try await store.activate() else {
                throw Failure("original activation did not produce an independent read")
            }
            try require(initial.blocks.count == 1 && initial.blocks[0].id == handshake.blockID &&
                        initial.blocks[0].rawText == "אב 🌱 tail", "original native fixture content required")
            let split = try AnyStructuralKeyboardInput(read: initial, objectID: handshake.objectID,
                blockID: handshake.blockID, action: .returnKey, draft: "אב 🌱 tail",
                selection: .init(location: 5, length: 0), revision: 1, isComposing: false)
            let progress = Progress()
            let pending = Task<AnyStructuralOperationState, Error> {
                do {
                    let value = try await store.apply(split)
                    await progress.operationFinished()
                    return value
                } catch {
                    await progress.operationFinished()
                    throw error
                }
            }
            operation = pending
            let held = try await control.waitUntilWaiting()
            try require(held["status"]?.integer == 200 && held["commitRequests"]?.integer == 1 &&
                        held["released"]?.bool == false && held["responseWritten"]?.bool == false,
                        "one actually accepted native response must still be held")
            let acknowledgement = try XCTUnwrap(held["response"])
            let groupInput = try XCTUnwrap(held["input"])
            let receipt = try XCTUnwrap(acknowledgement["result"])
            let changeID = try receipt.requireString("ChangeID")
            let responseSHA256 = try AnyStructuralContract.digest(held.requireString("responseSHA256"))
            let draining = Task {
                await store.revokeAndDrain()
                await progress.drainFinished()
            }
            retirement = draining
            // Only revokeAndDrain can retire this Store. Before it enters the
            // actor, open may refuse the still-busy operation; sessionClosed
            // proves that the method itself has marked the owner inactive.
            var refused = false
            let retirementDeadline = Date().addingTimeInterval(5)
            while Date() < retirementDeadline {
                do {
                    _ = try await store.open()
                    throw Failure("busy or retired Store unexpectedly admitted another operation")
                } catch AnyStructuralEditorError.sessionClosed {
                    refused = true
                    break
                } catch AnyStructuralEditorError.unresolvedOperation {
                    try await Task.sleep(nanoseconds: 25_000_000)
                }
            }
            try require(refused, "revokeAndDrain did not mark the Store inactive before waiting")
            // A bounded observation while the server independently confirms
            // its accepted response is still withheld. No synthetic ACK exists.
            try await Task.sleep(nanoseconds: 200_000_000)
            let waiting = await progress.snapshot()
            try require(!waiting.drained && !waiting.operationDone,
                        "retirement returned before its admitted native operation ended")
            let stillHeld = try await control.status()
            try require(stillHeld["phase"]?.string == "waiting" && stillHeld["released"]?.bool == false,
                        "waiting must be observed BEFORE release")
            let before = try journal.entry(split.operationID)
            try require(before.observations.allSatisfy { $0.role != "group/commit" }, "held ACK arrived before release")
            try await control.release()
            var deliveryRefused = false
            do { _ = try await pending.value }
            catch AnyStructuralEditorError.sessionClosed { deliveryRefused = true }
            try require(deliveryRefused, "retired UI cannot receive a successful native operation result")
            await draining.value
            let ended = await progress.snapshot()
            try require(ended.drained && ended.operationDone, "drain did not join the whole operation")
            let entry = try journal.entry(split.operationID)
            try require(try AnyStructuralContract.same(entry.request, split.request), "original keyboard intent changed")
            try require(try AnyStructuralContract.same(entry.inputs["group"] ?? .null, groupInput), "original group/CAS changed")
            let saved = entry.observations.filter { $0.role == "group/commit" }
            try require(saved.count == 1, "the original late ACK must be retained exactly once")
            try require(try AnyStructuralContract.same(saved[0].body, acknowledgement),
                        "complete original late ACK was not retained before the retirement fence")
            try require(try await store.retainedPendingOperation() == split.operationID,
                        "retirement cannot discard the retained operation")
            try require(await session.isActive, "document drain revoked the original application owner")
            return Observation(operationID: split.operationID, changeID: changeID,
                request: split.request, groupInput: groupInput, acknowledgement: acknowledgement, responseSHA256: responseSHA256)
        } catch {
            try? await control.release()
            operation?.cancel()
            if let operation { _ = try? await operation.value }
            await store.revokeAndDrain()
            if let retirement { await retirement.value }
            throw error
        }
    }

    private static let protocolName = "pinkha-native-structural-drain-http-v1"
    private struct Handshake: Decodable, Sendable {
        let protocolName, nonce, baseURL, controlPath, accountID, networkID, spaceID, objectID, blockID: String
        let runtimeQualified, keyboardActivated: Bool
        enum CodingKeys: String, CodingKey {
            case protocolName = "protocol"
            case nonce, baseURL, controlPath, accountID, networkID, spaceID, objectID, blockID, runtimeQualified, keyboardActivated
        }
    }
    private struct Observation: Sendable {
        let operationID, changeID: String
        let request, groupInput, acknowledgement: AnyJSON
        let responseSHA256: String
    }
    private actor Progress {
        private var drained = false
        private var operationDone = false
        func drainFinished() { drained = true }
        func operationFinished() { operationDone = true }
        func snapshot() -> (drained: Bool, operationDone: Bool) { (drained, operationDone) }
    }
    private struct Control: Sendable {
        let baseURL: URL
        let path, nonce: String
        func status() async throws -> AnyJSON { try await request(method: "GET", role: "status", expected: 200) }
        func release() async throws { _ = try await request(method: "POST", role: "release", expected: 204) }
        func waitUntilWaiting() async throws -> AnyJSON {
            let deadline = Date().addingTimeInterval(20)
            while Date() < deadline {
                let value = try await status()
                if value["phase"]?.string == "waiting" { return value }
                try NativeStructuralDrainHTTPTests.require(value["failure"]?.string == "", "original native fixture refused before waiting")
                try await Task.sleep(nanoseconds: 25_000_000)
            }
            throw Failure("real accepted request did not reach the owned response barrier")
        }
        private func request(method: String, role: String, expected: Int) async throws -> AnyJSON {
            var components = URLComponents(url: baseURL, resolvingAgainstBaseURL: false)!
            components.path = path + "/" + role
            let url = try XCTUnwrap(components.url)
            var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 10)
            request.httpMethod = method
            request.setValue(nonce, forHTTPHeaderField: "X-Pinkha-Structural-Drain-Nonce")
            let configuration = URLSessionConfiguration.ephemeral
            configuration.httpShouldSetCookies = false; configuration.urlCache = nil
            let session = URLSession(configuration: configuration)
            defer { session.invalidateAndCancel() }
            let (data, response) = try await session.data(for: request)
            let http = try XCTUnwrap(response as? HTTPURLResponse)
            try NativeStructuralDrainHTTPTests.require(http.statusCode == expected && response.url == url && data.count <= 65536,
                                                       "owned bounded fixture control failed")
            if expected == 204 { return .null }
            let value = try JSONDecoder().decode(AnyJSON.self, from: data)
            try NativeStructuralDrainHTTPTests.require(value["protocol"]?.string == NativeStructuralDrainHTTPTests.protocolName &&
                                                       value["nonce"]?.string == nonce, "control response belongs to another fixture")
            return value
        }
    }
    private struct Failure: Error { let message: String; init(_ message: String) { self.message = message } }
    private static func require(_ value: Bool, _ message: String) throws { if !value { throw Failure(message) } }
    private static func write(_ value: AnyJSON, to output: URL) throws {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(value)
        try require(!bytes.isEmpty && bytes.count <= 65536, "bounded complete fixture result required")
        let temporary = output.deletingLastPathComponent().appendingPathComponent(".structural-drain-" + UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: temporary) }
        try bytes.write(to: temporary, options: .withoutOverwriting)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: temporary.path)
        try FileManager.default.linkItem(at: temporary, to: output)
    }
}
#endif
