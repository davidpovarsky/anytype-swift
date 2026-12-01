import Foundation
import Darwin
import PinkhaAnyRuntime
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaAnyIntegration
import UnifiedDocumentsSDK

/// Source-v1 acceptance through public products and one original native owner.
/// This driver is synthetic; its checkpoints are test evidence, not a production
/// importer journal, content store, credential provider or multi-app acceptance.
@main
struct MacOSSourceAcceptance {
    struct Failure: Error, CustomStringConvertible {
        let description: String
        init(_ description: String) { self.description = description }
    }

    struct RunnerInput: Decodable {
        let nativeSourceCommit: String
        let nativeLibrarySHA256: String
        let swiftSourceCommit: String
        let toolchain: String
        let swiftVersion: String
    }

    struct Mounted: Sendable {
        let session: AnyApplicationSession
        let journal: AnyProtectedCreationJournal
        let service: AnyManagedWorkspaceService
        let client: AnyHTTPClient
        let sdk: ManagedDocumentsAdapter
    }

    /// Atomic, flushed synthetic driver evidence. Native operation durability is
    /// independently exercised in the ORIGINAL native database on owner reopen.
    actor Checkpoints {
        let directory: URL
        init(directory: URL) { self.directory = directory }

        func retain(_ operation: AnyManagedSourceOperation, named name: String) throws {
            let data = try operation.serialized()
            let path = directory.appendingPathComponent(name)
            if FileManager.default.fileExists(atPath: path.path) {
                try MacOSSourceAcceptance.require(try Data(contentsOf: path) == data,
                    "A synthetic original-operation checkpoint changed.")
            } else {
                try MacOSSourceAcceptance.writeFlushed(data, to: path)
            }
        }

        func restore(named name: String) throws -> AnyManagedSourceOperation {
            try .init(restoring: Data(contentsOf: directory.appendingPathComponent(name)))
        }

        func retain(_ outcome: AnyManagedSourceOutcome, named name: String) throws {
            try MacOSSourceAcceptance.writeFlushed(
                MacOSSourceAcceptance.encode(MacOSSourceAcceptance.outcomeJSON(outcome)),
                to: directory.appendingPathComponent(name))
        }
    }

    static func require(_ condition: Bool, _ reason: String) throws {
        if !condition { throw Failure(reason) }
    }

    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count == 3 else {
            throw Failure("A fresh evidence JSON path and exact runner-input JSON path are required.")
        }
        let evidence = URL(fileURLWithPath: args[1])
        let runnerInputURL = URL(fileURLWithPath: args[2])
        try require(evidence.path.hasPrefix("/Users/m1/validation/") &&
            !FileManager.default.fileExists(atPath: evidence.path), "Fresh owned evidence path required.")
        let runnerBytes = try Data(contentsOf: runnerInputURL)
        try require(runnerBytes.count <= 16_384, "Runner input is bounded.")
        let runner = try JSONDecoder().decode(RunnerInput.self, from: runnerBytes)
        try require(isHex(runner.nativeSourceCommit, bytes: 40) &&
            isHex(runner.swiftSourceCommit, bytes: 40) &&
            isHex(runner.nativeLibrarySHA256, bytes: 64) &&
            !runner.toolchain.isEmpty && !runner.swiftVersion.isEmpty,
            "The runner must record the exact frozen source, native binary and toolchain.")
        let checkpointsURL = evidence.deletingPathExtension().appendingPathExtension("source-checkpoints")
        try require(!FileManager.default.fileExists(atPath: checkpointsURL.path),
                    "Synthetic evidence checkpoints must be fresh.")
        try FileManager.default.createDirectory(at: checkpointsURL, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        let checkpoint = Checkpoints(directory: checkpointsURL)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pro02-source-macos-" + UUID().uuidString, isDirectory: true)
        let runtime = AnyEmbeddedRuntime.shared
        var mounted: Mounted?
        var accountID: String?
        var checks: [String] = []
        var phase = "native-start"
        var proof: [String: AnyJSON] = [
            "schema": .string("pinkha-managed-source-macos-native-acceptance-v1"),
            "status": .string("FAIL"), "independentGoRuntimes": .integer(1),
            "nativeSource": .string(runner.nativeSourceCommit),
            "nativeLibrarySHA256": .string(runner.nativeLibrarySHA256),
            "swiftSource": .string(runner.swiftSourceCommit),
            "runnerInputSHA256": .string(AnyContentDigest.sha256(runnerBytes)),
            "binaryProvenance": .string("exact frozen artifact supplied and verified by the sole Apple runner"),
            "toolchain": .string(runner.toolchain), "swiftVersion": .string(runner.swiftVersion),
            "declaredMacOSFloor": .string("14.0"),
            "observedOS": .string(ProcessInfo.processInfo.operatingSystemVersionString),
            "uiPort": .string("none-headless-original-owner"),
            "reopenBoundary": .string("native-runtime-stop-start-same-process"),
            "consumerCheckpoint": .string("synthetic test-driver archive; not NotesSync/Annotation Exchange acceptance"),
            "realUserData": .bool(false)
        ]
        do {
            try require(AnyEmbeddedBuild.linked == .pinkhaUnifiedManagedSourceV1,
                "The separately qualified source-v1 original native artifact is required.")
            try require(runner.nativeSourceCommit == "061dde6aa875bd275e1f45ce0763bee6de0d59b1",
                "Runner provenance must identify the exact qualified source-v1 native freeze.")
            let first = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: offlineNetwork), build: .linked)
            proof["runtimeVersion"] = .string(first.engineVersion)
            phase = "native-authenticate"
            let auth = try await authenticate(runtime, boot: first)
            accountID = auth.id
            proof["accountID"] = .string(auth.id)
            phase = "native-space-and-owner"
            let http = try first.dataClient(expectedAccountID: auth.id)
            let value = try await http.requestJSON(method: "POST", path: ["v1", "spaces"],
                body: .object(["name": .string("Disposable source-v1 macOS acceptance")]))
            guard let spaceID = value["id"]?.string else { throw Failure("Original native Space response missing.") }
            let workspace = try AnyTorahWorkspace(accountID: auth.id, spaceID: spaceID)
            let key = try AnyManagedSourceKey(providerID: "pro02-native-source-acceptance/v1",
                workspaceID: "shared/workspace/נִקּוּד-e\u{301}",
                sourceNamespace: "synthetic-account/" + auth.id,
                sourceID: "note/בְּרֵאשִׁית-e\u{301}/" + UUID().uuidString.lowercased())
            let owner = try await mount(first, workspace: workspace, workspaceID: key.workspaceID)
            mounted = owner
            phase = "source-capability-routes"
            try await owner.service.validate()
            let globalCapabilities = try await owner.session.perform { lease in
                try await owner.client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"],
                    maximumResponseBytes: 65_536, authorize: { try await lease.validate() })
            }
            let boundCapabilities = try await owner.service.unifiedManagedCapabilities()
            var asserted: [String: AnyJSON] = [:]
            for field in ["managedSourceBinding", "managedSourceIdentityAdmission",
                          "managedSourceAssets", "managedSourceOverflowReads"] {
                try require(globalCapabilities[field]?.integer == 1 && boundCapabilities[field]?.integer == 1,
                    "Original global/bound source capability mismatch: " + field)
                asserted[field] = .integer(1)
            }
            proof["sourceCapabilityAssertions"] = .object(asserted)
            proof["hostCapabilityRoute"] = .string("/v1/pinkha/capabilities")
            proof["boundCapabilityRouteAlsoVerified"] = .bool(true)
            phase = "source-signed-create-and-replay"
            let firstText = "בְּרֵאשִׁית — e\u{301} / é — מקור מקורי"
            let createInput = try input(key: key, operationID: "synthetic/create/" + UUID().uuidString.lowercased(),
                title: "מסמך מקור מקורי", paragraph: firstText)
            let create = try owner.service.prepareManagedSource(createInput, serverReadableConsent: true)
            try await checkpoint.retain(create, named: "create-operation.json")
            proof["originalOperationFingerprint"] = .string(create.fingerprint)
            let created = try await owner.service.commitManagedSource(create, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "create-outcome.json")
            }
            try require(created.state == .committed && created.acknowledgement == .signedLocalCommit &&
                created.changeID != nil && created.evidenceChangeID == nil &&
                created.operationID == create.input.operationID && created.fingerprint == create.fingerprint,
                "Source creation lacks the exact original signed local receipt.")
            try require(created.identity.source == key && created.identity.accountID == auth.id &&
                created.identity.spaceID == spaceID && created.identity.networkID == owner.service.networkID,
                "Actual source account/network/Space binding differs.")
            let replay = try await owner.service.commitManagedSource(create, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "create-replay.json")
            }
            try require(replay.replayed && replay.changeID == created.changeID &&
                replay.reference == created.reference && replay.fingerprint == create.fingerprint,
                "Exact source retry changed its original identity or signed receipt.")
            proof["nativeObjectID"] = .string(created.reference.objectID)
            proof["logicalID"] = .string(created.reference.logicalID.uuidString.lowercased())
            let reference = try await owner.sdk.resolve(nativeObjectID: created.reference.objectID)
            let original = try await owner.sdk.read(reference)
            try require(reference.logicalID == created.reference.logicalID &&
                reference.scope.workspaceID.utf8.elementsEqual(key.workspaceID.utf8) &&
                original.blocks.filter { $0.id == created.reference.projectionID }.count == 1 &&
                hasText(original, blockID: created.reference.projectionID, equalTo: firstText),
                "Common SDK source admission lost identity, projection or exact Hebrew bytes.")
            let inspected = try await owner.service.inspectManagedSource(
                objectID: reference.nativeObjectID, workspaceID: key.workspaceID)
            try require(inspected.state == .inspected && inspected.acknowledgement == nil &&
                inspected.changeID == nil && inspected.identity.source == key,
                "Inspection was upgraded to an operation acknowledgement.")
            checks.append("source-signed-create-exact-replay-common-sdk-identity-hebrew")

            phase = "source-local-adoption"
            let adoptionInput = try input(key: key,
                operationID: "synthetic/adopt/" + UUID().uuidString.lowercased(),
                title: createInput.title, paragraph: firstText)
            let adoption = try owner.service.prepareManagedSource(adoptionInput, serverReadableConsent: true)
            try await checkpoint.retain(adoption, named: "adoption-operation.json")
            let adopted = try await owner.service.commitManagedSource(adoption, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "adoption-outcome.json")
            }
            try require(adopted.state == .unchanged && adopted.acknowledgement == .durableLocalReadback &&
                adopted.changeID == nil && adopted.evidenceChangeID != nil &&
                adopted.reference.objectID == reference.nativeObjectID,
                "Local source adoption minted a signed change or another document.")
            checks.append("source-local-adoption-is-distinct-from-signed-commit")

            phase = "source-update"
            let resolved = try await owner.service.resolveManagedSource(key)
            guard let previous = resolved.currentReference else { throw Failure("Current source import reference missing.") }
            let nextText = firstText + " — עדכון מקור"
            let updateInput = try input(key: key,
                operationID: "synthetic/update/" + UUID().uuidString.lowercased(),
                title: "מסמך מקור מעודכן", paragraph: nextText, previous: previous)
            let update = try owner.service.prepareManagedSource(updateInput, serverReadableConsent: true)
            try await checkpoint.retain(update, named: "update-operation.json")
            proof["originalOperationFingerprint"] = .string(update.fingerprint)
            let updateBytes = try update.serialized()
            let updated = try await owner.service.commitManagedSource(update, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "update-outcome.json")
            }
            try require(updated.state == .committed && updated.acknowledgement == .signedLocalCommit &&
                updated.changeID != nil && updated.reference.logicalID == reference.logicalID &&
                updated.reference.objectID == reference.nativeObjectID &&
                updated.reference.projectionID == created.reference.projectionID,
                "Source update changed its deterministic document or omitted the signed receipt.")
            phase = "later-native-edit-and-historical-source-recovery"
            let beforeLaterEdit = try await owner.sdk.read(reference)
            let laterText = nextText + " — עריכה מאוחרת במנוע המקורי"
            let laterEdit = try owner.sdk.prepareTextEdit(in: beforeLaterEdit,
                blockID: created.reference.projectionID, text: laterText, operationID: UUID())
            let laterResult = try await owner.sdk.apply(laterEdit)
            try require(laterResult.acknowledgement.strength == .historicalMutation,
                        "Original generic editor did not accept a source-v1 block mutation.")
            let historical = try await owner.service.recoverManagedSource(update, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "update-historical-recovery.json")
            }
            try verifyHistorical(historical, original: updated, operation: update)
            let afterHistorical = try await owner.sdk.read(reference)
            try require(hasText(afterHistorical, blockID: created.reference.projectionID, equalTo: laterText), "Historical source recovery replayed old text.")
            checks.append("source-historical-operation-and-cas-survive-later-native-edit")

            phase = "source-native-asset"
            let assetBytes = Data((0..<65_537).map { UInt8(truncatingIfNeeded: ($0 &* 73) ^ ($0 >> 3)) })
            let file = directory.appendingPathComponent("source-native.bin")
            try writeFlushed(assetBytes, to: file)
            let uploadID = UUID()
            let asset = try await owner.sdk.attachAsset(to: afterHistorical, operationID: uploadID,
                fileURL: file, name: "מקור-native.bin", mime: "application/octet-stream",
                serverReadableConsent: true)
            // Preserve the original upload CAS; generic snapshot freshness is not
            // a replacement for native lost-ACK reconciliation.
            let repeatedAsset = try await owner.service.attachManagedAsset(objectID: reference.nativeObjectID,
                ifVersion: afterHistorical.nativeVersion, mutationID: uploadID, fileURL: file,
                name: "מקור-native.bin", mime: "application/octet-stream", consent: true)
            let page = try await owner.sdk.assets(in: reference)
            let fetched = try await owner.sdk.readAsset(asset, in: reference)
            try require(asset == repeatedAsset && page.nextCursor == nil &&
                page.assets.filter { $0.fileID == asset.fileID }.count == 1 &&
                fetched == assetBytes && asset.sha256 == AnyContentDigest.sha256(assetBytes),
                "Source-specific native asset proof/replay differs.")
            checks.append("source-native-asset-exact-readback-and-same-upload-replay")

            phase = "native-owner-stop-and-reopen"
            await owner.session.revokeAndDrain()
            await owner.journal.close()
            mounted = nil
            await runtime.stop(expectedGeneration: first.generation)
            let second = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: offlineNetwork), build: .linked)
            let sameAuth = try await authenticate(runtime, boot: second, mnemonic: auth.mnemonic)
            try require(sameAuth.id == auth.id && second.generation != first.generation,
                "Original runtime reopen did not preserve account or replace generation.")
            let reopened = try await mount(second, workspace: workspace, workspaceID: key.workspaceID)
            mounted = reopened
            phase = "cold-native-source-journal-recovery"
            let restored = try await checkpoint.restore(named: "update-operation.json")
            try require(try restored.serialized() == updateBytes &&
                restored.input.previous == previous && restored.engineStartedAt == update.engineStartedAt &&
                restored.fingerprint == update.fingerprint,
                "The original caller operation/CAS was regenerated on reopen.")
            let recovered = try await reopened.service.recoverManagedSource(restored, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "update-cold-recovery.json")
            }
            try verifyHistorical(recovered, original: updated, operation: restored)
            let restoredAdoption = try await checkpoint.restore(named: "adoption-operation.json")
            let localRecovery = try await reopened.service.recoverManagedSource(
                restoredAdoption, serverReadableConsent: true) {
                try await checkpoint.retain($0, named: "adoption-cold-recovery.json")
            }
            try require(localRecovery.state == .unchanged &&
                localRecovery.acknowledgement == .durableLocalReadback &&
                localRecovery.changeID == nil && localRecovery.evidenceChangeID == adopted.evidenceChangeID &&
                localRecovery.reference == adopted.reference &&
                localRecovery.fingerprint == restoredAdoption.fingerprint,
                "Local adoption did not retain its original native observation after reopen.")
            let final = try await reopened.sdk.read(reference)
            let coldAsset = try await reopened.sdk.readAsset(asset, in: reference)
            let finalIdentity = try await reopened.service.inspectManagedSource(
                objectID: reference.nativeObjectID, workspaceID: key.workspaceID)
            try require(final.reference == reference &&
                hasText(final, blockID: created.reference.projectionID, equalTo: laterText) &&
                coldAsset == assetBytes && finalIdentity.identity.source == key &&
                finalIdentity.reference.logicalID == created.reference.logicalID &&
                finalIdentity.acknowledgement == nil,
                "Cold owner recovery lost the source identity, latest content or original asset.")
            checks.append("cold-original-owner-native-journal-recovery-keeps-latest-content")
            proof["logicalID"] = .string(reference.logicalID.uuidString.lowercased())
            proof["nativeObjectID"] = .string(reference.nativeObjectID)
            proof["projectionID"] = .string(created.reference.projectionID)
            proof["workspaceID"] = .string(key.workspaceID)
            proof["accountID"] = .string(auth.id); proof["spaceID"] = .string(spaceID)
            proof["sourceOperationFingerprint"] = .string(update.fingerprint)
            proof["historicalChangeID"] = .string(updated.changeID!)
            proof["historicalRevision"] = .string(updated.reference.revision)
            proof["currentRevisionAfterReopen"] = .string(finalIdentity.reference.revision)
            proof["assetSHA256"] = .string(asset.sha256)
            proof["sourceOperationArchiveSHA256"] = .string(AnyContentDigest.sha256(updateBytes))
            phase = "synthetic-success-cleanup"
            await reopened.session.revokeAndDrain()
            await reopened.journal.close()
            mounted = nil
            await runtime.stop(expectedGeneration: second.generation)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: auth.id)
            try FileManager.default.removeItem(at: directory)
            proof["syntheticNativeCleanupComplete"] = .bool(true)
            proof["status"] = .string("PASS")
            proof["checks"] = .array(checks.map(AnyJSON.string))
            try writeFlushed(encode(.object(proof)), to: evidence)
            print("PRO02_MACOS_SOURCE_NATIVE_PASS")
        } catch {
            if let mounted {
                await mounted.session.revokeAndDrain()
                await mounted.journal.close()
            }
            await runtime.stop()
            // Retain failed synthetic native state for the sole runner's diagnosis.
            // No recovery phrase, auth token or Keychain secret is written to evidence.
            proof["failurePhase"] = .string(phase)
            proof["syntheticNativeDirectory"] = .string(directory.path)
            proof["syntheticNativeDataRetained"] = .bool(FileManager.default.fileExists(atPath: directory.path))
            proof["consumerCheckpointDirectory"] = .string(checkpointsURL.path)
            if let accountID { proof["syntheticJournalAccountID"] = .string(accountID) }
            proof["failureCleanupPolicy"] = .string("No additional deletion on failure; sole runner cleans exact synthetic state after diagnosis.")
            if let engine = error as? AnyEngineError, case .http(let status, let code) = engine {
                proof["httpStatus"] = .integer(Int64(status))
                proof["httpCode"] = .string(String(code.prefix(256)))
            }
            proof["checks"] = .array(checks.map(AnyJSON.string))
            proof["failureType"] = .string(String(reflecting: type(of: error)))
            try writeFlushed(encode(.object(proof)), to: evidence)
            throw error
        }
    }

    static func hasText(_ snapshot: UnifiedDocumentSnapshot, blockID: String, equalTo text: String) -> Bool {
        guard let block = snapshot.blocks.first(where: { $0.id == blockID }) else { return false }
        return block.text.utf8.elementsEqual(text.utf8)
    }

    static func verifyHistorical(_ result: AnyManagedSourceOutcome, original: AnyManagedSourceOutcome,
                                 operation: AnyManagedSourceOperation) throws {
        try require(result.state == .committed && result.acknowledgement == .signedLocalCommit &&
            result.changeID == original.changeID && result.reference == original.reference &&
            result.operationID == operation.input.operationID && result.fingerprint == operation.fingerprint &&
            result.currentReference != nil && result.currentReference!.revision != result.reference.revision,
            "Historical source receipt was replaced by a current value or new CAS.")
    }

    static func input(key: AnyManagedSourceKey, operationID: String, title: String, paragraph: String,
                      previous: AnyManagedSourceReference? = nil) throws -> AnyManagedSourceInput {
        // This is the complete synthetic driver's manifest, not copied native
        // request JSON. The native SDK independently fingerprints the exact input.
        var manifest: [String: AnyJSON] = ["fixture": .string("pro02-source-native/v1"),
            "provider": .string(key.providerID), "workspace": .string(key.workspaceID),
            "namespace": .string(key.sourceNamespace), "source": .string(key.sourceID),
            "operation": .string(operationID), "title": .string(title), "paragraph": .string(paragraph)]
        if let previous { manifest["previous"] = referenceJSON(previous) }
        return try .init(source: key, operationID: operationID,
            payloadHash: AnyContentDigest.sha256(encode(.object(manifest))),
            sourceHash: AnyContentDigest.sha256(Data(paragraph.utf8)),
            title: title, paragraph: paragraph, previous: previous)
    }

    static func referenceJSON(_ reference: AnyManagedSourceReference) -> AnyJSON {
        .object(["logicalID": .string(reference.logicalID.uuidString.lowercased()),
            "objectID": .string(reference.objectID), "projectionID": .string(reference.projectionID),
            "revision": .string(reference.revision)])
    }

    static func outcomeJSON(_ outcome: AnyManagedSourceOutcome) -> AnyJSON {
        var data: [String: AnyJSON] = ["state": .string(outcome.state.rawValue),
            "reference": referenceJSON(outcome.reference), "replayed": .bool(outcome.replayed),
            "currentState": .string(outcome.currentState)]
        if let value = outcome.operationID { data["operationID"] = .string(value) }
        if let value = outcome.fingerprint { data["fingerprint"] = .string(value) }
        if let value = outcome.acknowledgement { data["acknowledgement"] = .string(value.rawValue) }
        if let value = outcome.changeID { data["changeID"] = .string(value) }
        if let value = outcome.evidenceChangeID { data["evidenceChangeID"] = .string(value) }
        if let value = outcome.currentReference { data["currentReference"] = referenceJSON(value) }
        return .object(data)
    }

    static func encode(_ value: AnyJSON) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return try encoder.encode(value)
    }

    static func writeFlushed(_ data: Data, to url: URL) throws {
        try data.write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        let handle = try FileHandle(forWritingTo: url)
        do { try handle.synchronize(); try handle.close() }
        catch { try? handle.close(); throw error }
        let descriptor = Darwin.open(url.deletingLastPathComponent().path, O_RDONLY)
        guard descriptor >= 0 else { throw Failure("Synthetic checkpoint parent cannot be opened.") }
        defer { _ = Darwin.close(descriptor) }
        try require(Darwin.fsync(descriptor) == 0, "Synthetic checkpoint directory did not synchronize.")
        try require(try Data(contentsOf: url) == data, "Synthetic checkpoint exact readback differs.")
    }

    static func isHex(_ value: String, bytes: Int) -> Bool {
        value.utf8.count == bytes && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    static func authenticate(_ runtime: AnyEmbeddedRuntime, boot: AnyEmbeddedSession,
                             mnemonic: String? = nil) async throws -> (id: String, mnemonic: String) {
        let fields: [String: AnyJSON] = mnemonic.map { ["mnemonic": .string($0)] } ?? [:]
        let bytes = try await runtime.executeControl(.authenticate,
            jsonBody: JSONEncoder().encode(AnyJSON.object(fields)), expectedGeneration: boot.generation)
        let value = try JSONDecoder().decode(AnyJSON.self, from: bytes)
        guard let id = value["accountId"]?.string, !id.isEmpty,
              let recovery = mnemonic ?? value["mnemonic"]?.string, !recovery.isEmpty
            else { throw Failure("Original native authentication was incomplete.") }
        return (id, recovery)
    }

    static func mount(_ boot: AnyEmbeddedSession, workspace: AnyTorahWorkspace,
                      workspaceID: String) async throws -> Mounted {
        let client = try boot.dataClient(expectedAccountID: workspace.accountID)
        let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        var journal: AnyProtectedCreationJournal?
        do {
            let opened = try await AnyProtectedCreationJournal.open(workspace: workspace)
            journal = opened
            let objects = try AnyNativeObjectCreator(client: client, workspace: workspace, journal: opened)
            let blocks = try AnyNativeBlockCreator(client: client, workspace: workspace, journal: opened,
                allowedTypeIDs: ["page"], documentTypePolicy: .nativeCanonicalEditorV1)
            let service = try await AnyManagedWorkspaceService.attach(client: client, session: session,
                journal: opened, objects: objects, blocks: blocks, expectedNetworkID: boot.expectedNetworkID)
            let sdk = try ManagedDocumentsAdapter(service: service, workspaceID: workspaceID)
            return .init(session: session, journal: opened, service: service, client: client, sdk: sdk)
        } catch {
            await session.revokeAndDrain()
            await journal?.close()
            throw error
        }
    }

    static let offlineNetwork = """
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
