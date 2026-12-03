import Foundation
import CoreGraphics
import PinkhaAnyRuntime
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaAnyIntegration
import UnifiedDocumentsSDK

/// A disposable public consumer of the original runtime. No UIKit/NativeApp,
/// replacement server, in-memory store, copied SDK request JSON or second Go
/// owner is involved. Recovery material is used in memory and never reported.
@main
struct MacOSNativeAcceptance {
    struct Failure: Error, CustomStringConvertible {
        let description: String
        init(_ description: String) { self.description = description }
    }
    struct Mounted: Sendable {
        let session: AnyApplicationSession
        let journal: AnyProtectedCreationJournal
        let sdk: ManagedDocumentsAdapter
    }

    static func require(_ condition: Bool, _ reason: String) throws {
        if !condition { throw Failure(reason) }
    }

    static func main() async throws {
        let arguments = CommandLine.arguments
        guard arguments.count == 2 else { throw Failure("One fresh evidence JSON path is required.") }
        let evidence = URL(fileURLWithPath: arguments[1])
        try require(evidence.path.hasPrefix("/Users/m1/validation/") &&
            !FileManager.default.fileExists(atPath: evidence.path), "Fresh owned evidence path required.")
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pro02-unified-macos-" + UUID().uuidString, isDirectory: true)
        let runtime = AnyEmbeddedRuntime.shared
        var mounted: Mounted?
        var accountID: String?
        var proof: [String: AnyJSON] = [
            "schema": .string("pinkha-unified-documents-macos-native-acceptance-v1"),
            "status": .string("FAIL"), "independentGoRuntimes": .integer(1),
            "nativeSource": .string("d5279d963e2ae43d554956981fd7e484e19bdfe4"),
            "uiPort": .string("none-headless-original-owner"),
            "reopenBoundary": .string("native-runtime-stop-start-same-process"),
            "realUserData": .bool(false), "checks": .array([])
        ]
        var checks: [String] = []
        func record(_ value: String) { checks.append(value) }
        defer {
            proof["checks"] = .array(checks.map(AnyJSON.string))
            let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
            if let data = try? encoder.encode(AnyJSON.object(proof)) {
                try? data.write(to: evidence, options: .atomic)
                try? FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: evidence.path)
            }
        }
        do {
            try require(AnyEmbeddedBuild.linked == .pinkhaUnifiedV1, "Original unified binary selection required.")
            let first = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: offlineNetwork), build: .linked)
            proof["runtimeVersion"] = .string(first.engineVersion)
            let auth = try await authenticate(runtime, boot: first)
            accountID = auth.id
            let http = try first.dataClient(expectedAccountID: auth.id)
            let space = try await http.requestJSON(method: "POST", path: ["v1", "spaces"],
                body: .object(["name": .string("Disposable PRO-02 macOS SDK acceptance")]))
            guard let spaceID = space["id"]?.string else { throw Failure("Native Space response missing.") }
            let workspace = try AnyTorahWorkspace(accountID: auth.id, spaceID: spaceID)
            let firstOwner = try await mount(first, workspace: workspace)
            mounted = firstOwner
            let sdk = firstOwner.sdk
            let capabilities = try await sdk.capabilities()
            for operation: UnifiedDocumentOperation in [.create, .editText, .editMetadata,
                    .history, .search, .delete, .restore, .attachAsset, .readAsset, .uncertainWriteReconciliation] {
                try require(capabilities.supports(operation), "Native capability missing: " + operation.rawValue)
            }
            try require(capabilities.contentIsServerReadable, "Managed server-readable disclosure missing.")
            record("original-owner-native-capabilities")
            let logicalID = UUID()
            let originalText = "בְּרֵאשִׁית — e\u{301} / é — macOS SDK"
            let creation = UnifiedDocumentCreationIntent(logicalID: logicalID,
                title: "מסמך SDK במנוע המקורי", initialParagraph: originalText)
            let created = try await sdk.create(creation)
            let reference = created.snapshot.reference
            try require(reference.logicalID == logicalID && reference.scope.accountID == auth.id
                && reference.scope.workspaceID == spaceID && reference.scope.spaceID == spaceID,
                "Native logical/account/workspace/Space identity changed.")
            guard let paragraph = created.snapshot.editableTextBlocks.first(where: { $0.type == "paragraph" })
                else { throw Failure("Native paragraph missing.") }
            try require(Data(paragraph.text.utf8) == Data(originalText.utf8), "Original Hebrew bytes changed.")
            record("native-create-read-stable-identity-hebrew")
            let changedText = originalText + " — עריכה שמורה דרך SDK"
            let originalEdit = try sdk.prepareTextEdit(in: created.snapshot, blockID: paragraph.id,
                                                       text: changedText, operationID: UUID())
            let stale = try sdk.prepareTextEdit(in: created.snapshot, blockID: paragraph.id,
                                                text: "must not commit", operationID: UUID())
            let edited = try await sdk.apply(originalEdit)
            try require(edited.acknowledgement.strength == .historicalMutation, "Signed mutation receipt missing.")
            var staleRefused = false
            do { _ = try await sdk.apply(stale) }
            catch UnifiedDocumentFailure.conflict { staleRefused = true }
            try require(staleRefused, "Stale native CAS was accepted.")
            record("native-text-cas-signed-ack-stale-refusal")
            let afterEdit = try await sdk.read(reference)
            let metadata = try sdk.prepareMetadataEdit(in: afterEdit,
                patch: .init(name: "מסמך SDK שמור", tags: ["macos-native", "תורה"]), operationID: UUID())
            _ = try await sdk.apply(metadata)
            let named = try await sdk.read(reference)
            try require(named.title == "מסמך SDK שמור", "Metadata did not persist.")
            let pdfBytes = tinyPDF()
            guard let provider = CGDataProvider(data: pdfBytes as CFData),
                  let pdf = CGPDFDocument(provider), pdf.numberOfPages == 1
                else { throw Failure("PDF fixture is not a valid one-page file.") }
            let file = directory.appendingPathComponent("sdk-native.pdf")
            try pdfBytes.write(to: file, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: file.path)
            let asset = try await sdk.attachAsset(to: named, operationID: UUID(), fileURL: file,
                name: "sdk-native.pdf", mime: "application/pdf", serverReadableConsent: true)
            let readPDF = try await sdk.readAsset(asset, in: reference)
            try require(readPDF == pdfBytes && asset.sha256 == AnyContentDigest.sha256(pdfBytes),
                        "Native asset bytes/digest differ.")
            record("native-metadata-tags-valid-pdf-exact-roundtrip")
            let history = try await sdk.historyPage(of: reference, dataset: "editor_blocks")
            guard let version = edited.acknowledgement.nativeVersionID else { throw Failure("Signed version missing.") }
            try require(history.entries.contains { $0.nativeRevisionID == version }, "Native history lost mutation.")
            let beforeTrash = try await sdk.read(reference)
            _ = try await sdk.apply(sdk.prepareDeletion(in: beforeTrash, operationID: UUID()))
            let trashed = try await sdk.read(reference)
            let trash = try await sdk.list(.init(tags: ["macos-native"], state: .trash))
            try require(trash.documents.contains { $0.reference == reference }, "Native query omitted trashed document.")
            _ = try await sdk.apply(sdk.prepareRestoration(in: trashed, operationID: UUID()))
            record("native-history-bin-query-restore")

            await firstOwner.session.revokeAndDrain()
            await firstOwner.journal.close()
            mounted = nil
            await runtime.stop(expectedGeneration: first.generation)
            var staleOwnerRefused = false
            do { _ = try await sdk.read(reference) }
            catch let error as AnyHostError { staleOwnerRefused = error == .sessionClosed }
            try require(staleOwnerRefused, "A closed original owner revived.")
            let reopened = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: offlineNetwork), build: .linked)
            let sameAuth = try await authenticate(runtime, boot: reopened, mnemonic: auth.mnemonic)
            try require(sameAuth.id == auth.id && reopened.generation != first.generation,
                        "Reopen changed account or reused native generation.")
            let secondOwner = try await mount(reopened, workspace: workspace)
            mounted = secondOwner
            let restored = try await secondOwner.sdk.read(reference)
            try require(restored.reference == reference && restored.title == "מסמך SDK שמור"
                && Data((restored.blocks.first { $0.id == paragraph.id }?.text ?? "").utf8) == Data(changedText.utf8),
                "Native document did not survive reopen.")
            let reopenedPDF = try await secondOwner.sdk.readAsset(asset, in: reference)
            try require(reopenedPDF == pdfBytes, "Native PDF did not survive reopen.")
            let reconcile = try await secondOwner.sdk.reconcileTextEdit(originalEdit)
            try require(reconcile.acknowledgement.strength == .historicalMutation
                && reconcile.acknowledgement.nativeVersionID == version
                && reconcile.acknowledgement.observedEditorVersion == nil,
                "Typed historical reconciliation failed.")
            let replayed = try await secondOwner.sdk.create(creation)
            try require(replayed.snapshot.reference == reference && replayed.snapshot.title == restored.title,
                        "Creation replay duplicated or overwrote the document.")
            record("same-account-native-reopen-typed-reconcile-no-duplicate")
            proof["logicalID"] = .string(logicalID.uuidString.lowercased())
            proof["nativeObjectID"] = .string(reference.nativeObjectID)
            proof["accountID"] = .string(auth.id); proof["spaceID"] = .string(spaceID)
            proof["assetSHA256"] = .string(asset.sha256)
            await secondOwner.session.revokeAndDrain()
            await secondOwner.journal.close(); mounted = nil
            await runtime.stop(expectedGeneration: reopened.generation)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: auth.id)
            try FileManager.default.removeItem(at: directory)
            proof["syntheticCleanupComplete"] = .bool(true)
            proof["status"] = .string("PASS")
            print("PRO02_MACOS_ORIGINAL_NATIVE_SDK_PASS")
        } catch {
            if let mounted {
                await mounted.session.revokeAndDrain()
                await mounted.journal.close()
            }
            await runtime.stop()
            if let accountID { try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID) }
            try? FileManager.default.removeItem(at: directory)
            proof["failureType"] = .string(String(reflecting: type(of: error)))
            throw error
        }
    }

    static func authenticate(_ runtime: AnyEmbeddedRuntime, boot: AnyEmbeddedSession,
                             mnemonic: String? = nil) async throws -> (id: String, mnemonic: String) {
        let fields: [String: AnyJSON] = mnemonic.map { ["mnemonic": .string($0)] } ?? [:]
        let bytes = try await runtime.executeControl(.authenticate,
            jsonBody: JSONEncoder().encode(AnyJSON.object(fields)), expectedGeneration: boot.generation)
        let value = try JSONDecoder().decode(AnyJSON.self, from: bytes)
        guard let id = value["accountId"]?.string, !id.isEmpty,
              let recovery = mnemonic ?? value["mnemonic"]?.string, !recovery.isEmpty
            else { throw Failure("Native authentication was incomplete.") }
        return (id, recovery)
    }

    static func mount(_ boot: AnyEmbeddedSession, workspace: AnyTorahWorkspace) async throws -> Mounted {
        let client = try boot.dataClient(expectedAccountID: workspace.accountID)
        let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        var journal: AnyProtectedCreationJournal?
        do {
            let openedJournal = try await AnyProtectedCreationJournal.open(workspace: workspace)
            journal = openedJournal
            let objects = try AnyNativeObjectCreator(client: client, workspace: workspace, journal: openedJournal)
            let blocks = try AnyNativeBlockCreator(client: client, workspace: workspace, journal: openedJournal,
                allowedTypeIDs: ["page"], documentTypePolicy: .nativeCanonicalEditorV1)
            let service = try await AnyManagedWorkspaceService.attach(client: client, session: session,
                journal: openedJournal, objects: objects, blocks: blocks, expectedNetworkID: boot.expectedNetworkID)
            let sdk = try ManagedDocumentsAdapter(service: service, workspaceID: workspace.spaceID)
            return .init(session: session, journal: openedJournal, sdk: sdk)
        } catch {
            await session.revokeAndDrain(); await journal?.close()
            throw error
        }
    }

    static func tinyPDF() -> Data {
        let stream = "BT /F1 8 Tf 8 36 Td (Original native macOS SDK) Tj ET\n"
        let objects = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 160 80] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
            "<< /Length \(Data(stream.utf8).count) >>\nstream\n\(stream)endstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
        ]
        var bytes = Data("%PDF-1.4\n".utf8), offsets = [0]
        for (index, object) in objects.enumerated() {
            offsets.append(bytes.count)
            bytes.append(contentsOf: "\(index + 1) 0 obj\n\(object)\nendobj\n".utf8)
        }
        let xref = bytes.count
        bytes.append(contentsOf: "xref\n0 \(objects.count + 1)\n0000000000 65535 f \n".utf8)
        for offset in offsets.dropFirst() {
            bytes.append(contentsOf: String(format: "%010lld 00000 n \n", Int64(offset)).utf8)
        }
        bytes.append(contentsOf: "trailer\n<< /Size \(objects.count + 1) /Root 1 0 R >>\nstartxref\n\(xref)\n%%EOF\n".utf8)
        return bytes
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
