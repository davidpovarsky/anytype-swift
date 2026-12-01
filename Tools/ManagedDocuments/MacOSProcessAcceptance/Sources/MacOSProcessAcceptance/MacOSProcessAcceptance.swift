import Foundation
import Darwin
import PinkhaAnyRuntime
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaManagedIdentity
import UnifiedDocumentsSDK

/// Two separately executed processes use one original native directory.
/// Only non-secret synthetic evidence is written outside the native engine.
/// Protected recovery material is stored solely by the original Keychain provider.
@main
struct MacOSProcessAcceptance {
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
        let sdk: ManagedDocumentsAdapter
    }

    /// Public routing/proof metadata only. This contains no signing credential.
    struct Continuity: Codable {
        let schema: Int
        let runID: UUID
        let firstPID: Int32
        let firstInvocation: UUID
        let runnerInputSHA256: String
        let binding: AnyManagedIdentityBinding
        let spaceID: String
        let document: UnifiedDocumentReference
        let projectionID: String
        let operationSHA256: String
        let operationFingerprint: String
        let originalStartedAt: String
        let historicalChangeID: String
        let historicalRevision: String
        let latestText: String
        let assetFileID: String
        let assetSHA256: String
    }

    static func require(_ condition: Bool, _ reason: String) throws {
        if !condition { throw Failure(reason) }
    }

    static func main() async {
        do {
            try await execute()
        } catch {
            // Neither the original authenticate response nor recovery material
            // is interpolated into a failure or native acceptance receipt.
            print("PRO02_PROCESS_NATIVE_FAILED type=" + String(reflecting: type(of: error)))
            Darwin.exit(1)
        }
    }

    static func execute() async throws {
        let args = CommandLine.arguments
        guard args.count == 4, ["create", "reopen"].contains(args[1]) else {
            throw Failure("Expected create|reopen, a fresh owned run directory and runner-input JSON.")
        }
        let phase = args[1]
        let root = URL(fileURLWithPath: args[2], isDirectory: true).standardizedFileURL
        let prefix = "pro02-process-"
        try require(root.path.hasPrefix("/Users/m1/validation/") &&
                    root.lastPathComponent.hasPrefix(prefix) &&
                    root.resolvingSymlinksInPath().path == root.path,
                    "An exact owned validation directory is required.")
        guard let runID = UUID(uuidString: String(root.lastPathComponent.dropFirst(prefix.count))) else {
            throw Failure("The isolated process run directory must include its UUID.")
        }
        let runnerBytes = try Data(contentsOf: URL(fileURLWithPath: args[3]))
        try require(runnerBytes.count <= 16_384, "Bounded exact runner input required.")
        let runner = try JSONDecoder().decode(RunnerInput.self, from: runnerBytes)
        try require(isHex(runner.nativeSourceCommit, bytes: 40) &&
                    isHex(runner.swiftSourceCommit, bytes: 40) &&
                    isHex(runner.nativeLibrarySHA256, bytes: 64) &&
                    !runner.toolchain.isEmpty && !runner.swiftVersion.isEmpty,
                    "Exact source, artifact and toolchain provenance is required.")
        try require(runner.nativeSourceCommit == "061dde6aa875bd275e1f45ce0763bee6de0d59b1",
                    "This driver requires the exact qualified source-v1 native successor.")
        let fm = FileManager.default
        if phase == "create" {
            try require(!fm.fileExists(atPath: root.path), "The first process never reuses a run directory.")
            try fm.createDirectory(at: root, withIntermediateDirectories: false,
                                   attributes: [.posixPermissions: 0o700])
        } else {
            var isDirectory = ObjCBool(false)
            try require(fm.fileExists(atPath: root.path, isDirectory: &isDirectory) && isDirectory.boolValue,
                        "The original first-process directory is required.")
        }
        let evidence = root.appendingPathComponent(phase + "-result.json")
        try require(!fm.fileExists(atPath: evidence.path), "A phase never overwrites a prior result.")
        let nativeDirectory = root.appendingPathComponent("native", isDirectory: true)
        let operationFile = root.appendingPathComponent("source-operation.json")
        let stateFile = root.appendingPathComponent("continuity.json")
        let serviceName = "pro02.process." + runID.uuidString.lowercased()
        let provider = try AnyManagedKeychainIdentityRecovery(service: serviceName)
        let runtime = AnyEmbeddedRuntime.shared
        var mounted: Mounted?
        var phaseMarker = "native-start"
        let invocation = UUID()
        var checks: [String] = []
        var proof: [String: AnyJSON] = [
            "schema": .string("pro02.original-native-process-reopen/1"),
            "phase": .string(phase), "status": .string("FAIL"),
            "pid": .integer(Int64(getpid())), "invocation": .string(invocation.uuidString.lowercased()),
            "runID": .string(runID.uuidString.lowercased()),
            "nativeSourceCommit": .string(runner.nativeSourceCommit),
            "nativeLibrarySHA256": .string(runner.nativeLibrarySHA256),
            "swiftSourceCommit": .string(runner.swiftSourceCommit),
            "runnerInputSHA256": .string(AnyContentDigest.sha256(runnerBytes)),
            "toolchain": .string(runner.toolchain), "swiftVersion": .string(runner.swiftVersion),
            "observedOS": .string(ProcessInfo.processInfo.operatingSystemVersionString),
            "reopenBoundary": .string("separate-operating-system-processes"),
            "originalGoOwnersInThisProcess": .integer(1),
            "requiredNativeProfile": .string("pinkhaUnifiedManagedSourceV1"),
            "requiredArtifactSelector": .string("verified-unified-managed-source-v1"),
            "identityProvider": .string(provider.identifier),
            "identitySharingScope": .string("same signed host only; no cross-app or remote-replication claim"),
            "realUserData": .bool(false)
        ]
        do {
            try require(AnyEmbeddedBuild.linked == .pinkhaUnifiedManagedSourceV1, "Verified original native artifact selection required.")
            if phase == "reopen" {
                var originalDirectory = ObjCBool(false)
                try require(fm.fileExists(atPath: nativeDirectory.path, isDirectory: &originalDirectory) &&
                            originalDirectory.boolValue,
                            "Reopen requires the existing original native database directory.")
            }
            let boot = try await runtime.start(dataDirectory: nativeDirectory,
                network: .custom(nodeconfYAML: offlineNetwork), build: .linked)
            let scope = try AnyManagedIdentityScope(namespace: serviceName, networkID: boot.expectedNetworkID)
            let consent = try AnyManagedIdentityConsent(scope: scope, providerID: provider.identifier,
                serverReadableContentAcknowledged: true, protectedIdentityRecoveryAcknowledged: true)

            if phase == "create" {
                phaseMarker = "native-authenticate-and-protected-enrollment"
                let auth = try await authenticate(runtime, boot: boot)
                let binding = try AnyManagedIdentityBinding(providerID: provider.identifier,
                    scope: scope, accountID: auth.id, derivationIndex: 1)
                proof["accountID"] = .string(auth.id)
                proof["syntheticBindingRecordID"] = .string(binding.recordID)
                let credential = try AnyManagedIdentityCredential(binding: binding, recoveryMaterial: auth.mnemonic)
                let enrollment = try await AnyManagedIdentityRecovery.enroll(credential, consent: consent, provider: provider)
                try require(enrollment.binding == binding && !enrollment.provesCrossDeviceReplication,
                            "Protected identity enrollment was not exact local provider readback.")
                proof["protectedIdentityEnrolled"] = .bool(true)
                checks.append("original-keychain-enrollment-without-secret-checkpoint")
                let client = try boot.dataClient(expectedAccountID: auth.id)
                let value = try await client.requestJSON(method: "POST", path: ["v1", "spaces"],
                    body: .object(["name": .string("Disposable actual process-reopen acceptance")]))
                guard let spaceID = value["id"]?.string else { throw Failure("Original Space response missing.") }
                let workspace = try AnyTorahWorkspace(accountID: auth.id, spaceID: spaceID)
                let key = try AnyManagedSourceKey(providerID: "pro02-process-native/v1",
                    workspaceID: "shared/workspace/תהליך-e\u{301}",
                    sourceNamespace: "synthetic-account/" + auth.id,
                    sourceID: "process-source/" + runID.uuidString.lowercased())
                let owner = try await mount(boot, workspace: workspace, workspaceID: key.workspaceID)
                mounted = owner
                phaseMarker = "persist-original-operation-and-create"
                let firstText = "בְּרֵאשִׁית — מסמך לפני יציאת תהליך — e\u{301}"
                let createInput = try input(key: key, operationID: "synthetic/process-create/" + runID.uuidString.lowercased(),
                    title: "מקור הנשמר בין תהליכים", paragraph: firstText)
                let operation = try owner.service.prepareManagedSource(createInput, serverReadableConsent: true)
                let serialized = try operation.serialized()
                try writeFlushed(serialized, to: operationFile)
                let outcomeFile = root.appendingPathComponent("original-outcome.json")
                let created = try await owner.service.commitManagedSource(operation, serverReadableConsent: true) {
                    try writeFlushed(encode(outcomeJSON($0)), to: outcomeFile)
                }
                guard let changeID = created.changeID else { throw Failure("Original signed source commit missing.") }
                try require(created.state == .committed && created.acknowledgement == .signedLocalCommit &&
                    created.fingerprint == operation.fingerprint && created.operationID == operation.input.operationID,
                    "Original signed source receipt differs from the persisted operation.")
                let reference = try await owner.sdk.resolve(nativeObjectID: created.reference.objectID)
                let snapshot = try await owner.sdk.read(reference)
                try require(hasText(snapshot, blockID: created.reference.projectionID, equalTo: firstText),
                            "Original source body was not read through the common adapter.")
                phaseMarker = "later-native-edit-and-asset"
                let latestText = firstText + " — עריכה מאוחרת שאסור לשחזור לדרוס"
                let edit = try owner.sdk.prepareTextEdit(in: snapshot, blockID: created.reference.projectionID,
                                                        text: latestText, operationID: UUID())
                let edited = try await owner.sdk.apply(edit)
                try require(edited.acknowledgement.strength == .historicalMutation,
                            "Later native text mutation lacks its original acknowledgement.")
                let after = try await owner.sdk.read(reference)
                let bytes = expectedAssetBytes
                let file = root.appendingPathComponent("synthetic-asset.bin")
                try writeFlushed(bytes, to: file)
                let asset = try await owner.sdk.attachAsset(to: after, operationID: UUID(), fileURL: file,
                    name: "תהליך.bin", mime: "application/octet-stream", serverReadableConsent: true)
                let readback = try await owner.sdk.readAsset(asset, in: reference)
                try require(readback == bytes, "First process native asset readback differs.")
                let state = Continuity(schema: 1, runID: runID, firstPID: getpid(), firstInvocation: invocation,
                    runnerInputSHA256: AnyContentDigest.sha256(runnerBytes), binding: binding, spaceID: spaceID,
                    document: reference, projectionID: created.reference.projectionID,
                    operationSHA256: AnyContentDigest.sha256(serialized), operationFingerprint: operation.fingerprint,
                    originalStartedAt: operation.engineStartedAt, historicalChangeID: changeID,
                    historicalRevision: created.reference.revision, latestText: latestText,
                    assetFileID: asset.fileID, assetSHA256: asset.sha256)
                let stateEncoder = JSONEncoder()
                stateEncoder.outputFormatting = [.prettyPrinted, .sortedKeys]
                try writeFlushed(stateEncoder.encode(state), to: stateFile)
                checks.append("source-identity-original-operation-later-edit-and-asset-persisted")
                phaseMarker = "first-owner-drain-and-stop"
                await owner.session.revokeAndDrain()
                await owner.journal.close()
                mounted = nil
                await runtime.stop(expectedGeneration: boot.generation)
                // The executable now returns. The separate Python driver must
                // observe this PID's actual exit before launching process two.
                proof["continuitySHA256"] = .string(AnyContentDigest.sha256(try Data(contentsOf: stateFile)))
                proof["sourceOperationSHA256"] = .string(state.operationSHA256)
                proof["accountID"] = .string(auth.id)
                proof["logicalID"] = .string(reference.logicalID.uuidString.lowercased())
                proof["nativeObjectID"] = .string(reference.nativeObjectID)
                proof["originalOwnerStopped"] = .bool(true)
                proof["nativeStateRetainedForNextProcess"] = .bool(true)
            } else {
                phaseMarker = "validate-original-nonsecret-checkpoint"
                let stateBytes = try Data(contentsOf: stateFile)
                try require(stateBytes.count <= 65_536, "Bounded original continuity receipt required.")
                let state = try JSONDecoder().decode(Continuity.self, from: stateBytes)
                try state.binding.validate()
                try require(state.schema == 1 && state.runID == runID && state.firstPID != getpid() &&
                    state.firstInvocation != invocation && state.runnerInputSHA256 == AnyContentDigest.sha256(runnerBytes) &&
                    state.binding.scope == scope && state.binding.providerID == provider.identifier &&
                    state.binding.derivationIndex == 1,
                    "The second process must use the exact original provider/native/run binding.")
                let serialized = try Data(contentsOf: operationFile)
                try require(AnyContentDigest.sha256(serialized) == state.operationSHA256,
                            "Original serialized source operation changed between processes.")
                let operation = try AnyManagedSourceOperation(restoring: serialized)
                try require(try operation.serialized() == serialized &&
                    operation.engineStartedAt == state.originalStartedAt &&
                    operation.fingerprint == state.operationFingerprint,
                    "The original operation, native CAS or capture was regenerated.")
                phaseMarker = "protected-provider-restore-and-native-authenticate"
                let restoration = try await AnyManagedIdentityRecovery.restore(scope: scope,
                    accountID: state.binding.accountID, consent: consent, provider: provider)
                try require(restoration.credential.binding == state.binding &&
                    restoration.receipt.binding == state.binding && !restoration.receipt.provesCrossDeviceReplication,
                    "Protected recovery returned a different account binding.")
                let auth = try await authenticate(runtime, boot: boot,
                    mnemonic: restoration.credential.recoveryMaterial,
                    index: restoration.credential.binding.derivationIndex)
                try require(auth.id == state.binding.accountID, "Original native authentication returned another account.")
                let workspace = try AnyTorahWorkspace(accountID: auth.id, spaceID: state.spaceID)
                let owner = try await mount(boot, workspace: workspace, workspaceID: state.document.scope.workspaceID)
                mounted = owner
                checks.append("fresh-process-original-keychain-restoration-and-native-account-authentication")
                phaseMarker = "native-original-journal-historical-recovery"
                let recoveredFile = root.appendingPathComponent("recovered-outcome.json")
                let recovered = try await owner.service.recoverManagedSource(operation, serverReadableConsent: true) {
                    try writeFlushed(encode(outcomeJSON($0)), to: recoveredFile)
                }
                try require(recovered.state == .committed && recovered.acknowledgement == .signedLocalCommit &&
                    recovered.changeID == state.historicalChangeID &&
                    recovered.reference.revision == state.historicalRevision &&
                    recovered.reference.logicalID == state.document.logicalID &&
                    recovered.reference.objectID == state.document.nativeObjectID &&
                    recovered.reference.projectionID == state.projectionID &&
                    recovered.operationID == operation.input.operationID &&
                    recovered.fingerprint == state.operationFingerprint &&
                    recovered.currentReference != nil &&
                    recovered.currentReference!.revision != recovered.reference.revision,
                    "Cold process recovery did not retain the exact original signed historical result.")
                let resolved = try await owner.sdk.resolve(nativeObjectID: state.document.nativeObjectID)
                try require(resolved == state.document, "Logical document identity changed across processes.")
                let current = try await owner.sdk.read(resolved)
                try require(hasText(current, blockID: state.projectionID, equalTo: state.latestText),
                            "Cold historical recovery replayed an obsolete body.")
                let page = try await owner.sdk.assets(in: resolved)
                let matches = page.assets.filter { $0.fileID == state.assetFileID }
                try require(matches.count == 1 && page.nextCursor == nil,
                            "Native attachment identity was lost or duplicated.")
                let asset = matches[0]
                let bytes = try await owner.sdk.readAsset(asset, in: resolved)
                try require(asset.sha256 == state.assetSHA256 &&
                    AnyContentDigest.sha256(bytes) == state.assetSHA256 && bytes == expectedAssetBytes,
                    "Original native asset bytes changed across process exit.")
                checks.append("fresh-process-original-journal-recovery-preserves-later-body-and-asset")
                proof["firstPID"] = .integer(Int64(state.firstPID))
                proof["firstInvocation"] = .string(state.firstInvocation.uuidString.lowercased())
                proof["accountID"] = .string(auth.id)
                proof["logicalID"] = .string(resolved.logicalID.uuidString.lowercased())
                proof["nativeObjectID"] = .string(resolved.nativeObjectID)
                proof["historicalChangeID"] = .string(state.historicalChangeID)
                proof["sourceOperationSHA256"] = .string(state.operationSHA256)
                proof["assetSHA256"] = .string(state.assetSHA256)
                phaseMarker = "final-owner-drain-and-exact-synthetic-cleanup"
                await owner.session.revokeAndDrain()
                await owner.journal.close()
                mounted = nil
                await runtime.stop(expectedGeneration: boot.generation)
                try await provider.revoke(state.binding)
                try await AnyProtectedCreationJournal.removeAccountData(accountID: auth.id)
                try fm.removeItem(at: nativeDirectory)
                proof["originalOwnerStopped"] = .bool(true)
                proof["syntheticRecoveryTombstoned"] = .bool(true)
                proof["syntheticNativeCleanupComplete"] = .bool(true)
            }
            proof["status"] = .string("PASS")
            proof["phaseMarker"] = .string(phaseMarker)
            proof["checks"] = .array(checks.map(AnyJSON.string))
            try writeFlushed(encode(.object(proof)), to: evidence)
            print("PRO02_PROCESS_NATIVE_" + phase.uppercased() + "_PASS")
        } catch {
            if let mounted {
                await mounted.session.revokeAndDrain()
                await mounted.journal.close()
            }
            await runtime.stop()
            proof["phaseMarker"] = .string(phaseMarker)
            proof["checks"] = .array(checks.map(AnyJSON.string))
            proof["failureType"] = .string(String(reflecting: type(of: error)))
            proof["retainedSyntheticNativeDirectory"] = .string(nativeDirectory.path)
            proof["syntheticNativeDirectoryExists"] = .bool(fm.fileExists(atPath: nativeDirectory.path))
            proof["nonsecretContinuityExists"] = .bool(fm.fileExists(atPath: stateFile.path))
            proof["retainedNonsecretContinuityPath"] = .string(stateFile.path)
            if let identityError = error as? AnyManagedIdentityError,
               case .unavailable(let status) = identityError {
                proof["keychainStatus"] = .integer(Int64(status))
            }
            // Keep failed original state for diagnosis; no broad Keychain,
            // native database, simulator or user-directory cleanup is performed.
            try writeFlushed(encode(.object(proof)), to: evidence)
            throw error
        }
    }

    static var expectedAssetBytes: Data {
        Data((0..<32_769).map { UInt8(truncatingIfNeeded: ($0 &* 79) ^ ($0 >> 4)) })
    }

    static func authenticate(_ runtime: AnyEmbeddedRuntime, boot: AnyEmbeddedSession,
                             mnemonic: String? = nil, index: UInt32 = 1) async throws -> (id: String, mnemonic: String) {
        var fields: [String: AnyJSON] = [:]
        if let mnemonic {
            fields["mnemonic"] = .string(mnemonic)
            fields["index"] = .integer(Int64(index))
        }
        let bytes = try await runtime.executeControl(.authenticate,
            jsonBody: JSONEncoder().encode(AnyJSON.object(fields)), expectedGeneration: boot.generation)
        let value = try JSONDecoder().decode(AnyJSON.self, from: bytes)
        guard let id = value["accountId"]?.string, !id.isEmpty,
              let material = mnemonic ?? value["mnemonic"]?.string, !material.isEmpty else {
            throw Failure("Original native authentication was incomplete.")
        }
        return (id, material)
    }

    static func hasText(_ snapshot: UnifiedDocumentSnapshot, blockID: String, equalTo text: String) -> Bool {
        guard let block = snapshot.blocks.first(where: { $0.id == blockID }) else { return false }
        return block.text.utf8.elementsEqual(text.utf8)
    }

    static func input(key: AnyManagedSourceKey, operationID: String, title: String, paragraph: String,
                      previous: AnyManagedSourceReference? = nil) throws -> AnyManagedSourceInput {
        // This is the complete synthetic driver's manifest, not copied native
        // request JSON. The native SDK independently fingerprints the exact input.
        var manifest: [String: AnyJSON] = ["fixture": .string("pro02-process-native/v1"),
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
            return .init(session: session, journal: opened, service: service, sdk: sdk)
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
