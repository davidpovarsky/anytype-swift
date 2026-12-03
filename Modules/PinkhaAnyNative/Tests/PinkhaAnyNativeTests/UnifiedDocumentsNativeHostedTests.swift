#if PINKHA_MANAGED_UNIFIED_ACCEPTANCE && PINKHA_UNIFIED_SDK_HOSTED_ACCEPTANCE
import Foundation
import XCTest
import CoreGraphics
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaAnyRuntime
import UnifiedDocumentsSDK
@testable import PinkhaAnyNative

/// Actual Swift SDK -> original hosted native owner/HTTP/store acceptance.
/// Uses one disposable application and one runtime at a time. It is neither
/// a protocol fixture nor a claim of three mounted applications/peer sync.
@MainActor
final class UnifiedDocumentsNativeHostedTests: XCTestCase {
    func testUnifiedDocumentsUseOriginalOwnerAndSurviveNativeReopen() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("unified-sdk-native-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.unified.sdk.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
        var accountID: String?
        var stage = "runtime-account-space"
        var diagnosticService: AnyManagedWorkspaceService?
        var diagnosticDocument: UnifiedDocumentReference?
        var diagnosticRequest: AnyJSON?
        do {
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let account = try await application.createAccount()
            accountID = account.id
            // Disposable QA account only; no product recovery guard is removed.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Disposable Unified SDK acceptance")
            let owner = try await application.connectSpace(id: spaceID)
            let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
            let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
                session: owner.session, journal: owner.journal, objects: owner.objects,
                blocks: owner.blocks, expectedNetworkID: networkID)
            // The fixture's existing workspace is its native Space in this account.
            let sdk = try ManagedDocumentsAdapter(service: service, workspaceID: spaceID)
            diagnosticService = service
            stage = "capabilities"
            let capabilities = try await sdk.capabilities()
            let required: [UnifiedDocumentOperation] = [.create, .editText, .editMetadata, .history,
                .search, .delete, .restore, .attachAsset, .readAsset, .uncertainWriteReconciliation]
            for operation in required {
                XCTAssertTrue(capabilities.supports(operation), "Missing native SDK capability: \(operation)")
            }
            XCTAssertTrue(capabilities.contentIsServerReadable)
            XCTAssertEqual(capabilities.maximumAssetBytes, 4 * 1024 * 1024)

            let logicalID = UUID()
            let originalTitle = "מסמך משותף — SDK מקורי"
            let originalText = "**בְּרֵאשִׁית** — e\u{301} / é — מקור עברי"
            let creation = UnifiedDocumentCreationIntent(logicalID: logicalID, title: originalTitle,
                                                         initialParagraph: originalText)
            stage = "managed-creation"
            let created = try await sdk.create(creation)
            let reference = created.snapshot.reference
            diagnosticDocument = reference
            XCTAssertEqual(reference.logicalID, logicalID)
            XCTAssertEqual(reference.scope.accountID, account.id)
            XCTAssertEqual(reference.scope.workspaceID, spaceID)
            XCTAssertEqual(reference.scope.spaceID, spaceID)
            XCTAssertEqual(created.acknowledgement.strength, .historicalCreation)
            let paragraph = try XCTUnwrap(created.snapshot.editableTextBlocks.first { $0.type == "paragraph" })
            XCTAssertEqual(Data(paragraph.text.utf8), Data(originalText.utf8))
            let borrowedOwner = await application.currentWorkspace()
            XCTAssertTrue(borrowedOwner?.session === owner.session)

            // Preserve real native RTL/style fields through the SDK's narrower
            // text projection, using the original editor writer to set them.
            stage = "original-native-rtl-style"
            let nativeDocuments = try AnyEditorDocumentStore(client: owner.client, workspace: owner.workspace,
                                                              allowedTypeIDs: ["page"])
            let nativeRead = try await owner.session.perform { lease in
                try await nativeDocuments.read(objectID: reference.nativeObjectID, lease: lease)
            }
            let nativeStyle = try nativeDocuments.prepareWritingStyle(nativeRead, blockID: paragraph.id,
                                                                      direction: .rightToLeft, alignment: .right)
            _ = try await owner.session.perform { lease in
                try await nativeDocuments.apply(nativeStyle, lease: lease)
            }
            stage = "sdk-projection-read"
            let beforeEdit = try await sdk.read(reference)
            let styledBlock = try XCTUnwrap(beforeEdit.blocks.first { $0.id == paragraph.id })
            let retainedStyle = try XCTUnwrap(styledBlock.native["style"])
            XCTAssertEqual(styledBlock.direction, .rightToLeft)
            let projection = try sdk.editorProjection(in: beforeEdit, blockID: paragraph.id)
            let roundTrip = try sdk.editorProjection(opaqueState: projection.opaqueState)
            XCTAssertEqual(roundTrip.document, reference)
            XCTAssertEqual(roundTrip.projectionID, paragraph.id)
            XCTAssertEqual(roundTrip.opaqueState, projection.opaqueState)

            let stale = try sdk.prepareTextEdit(in: beforeEdit, blockID: paragraph.id,
                                                text: "must not overwrite", operationID: UUID())
            let editedText = originalText + " — נשמר דרך UnifiedDocumentsSDK 🌱"
            let textOperationID = UUID()
            let originalTextEdit = try sdk.prepareTextEdit(from: roundTrip, source: editedText,
                                                          operationID: textOperationID)
            stage = "sdk-text-mutation"
            diagnosticRequest = Self.originalRequest(originalTextEdit)
            let edited = try await sdk.apply(originalTextEdit)
            XCTAssertEqual(edited.acknowledgement.operationID, textOperationID)
            XCTAssertEqual(edited.acknowledgement.strength, .historicalMutation)
            let textChangeID = try XCTUnwrap(edited.acknowledgement.nativeVersionID)
            stage = "sdk-text-readback-and-stale-cas"
            let afterEdit = try await sdk.read(reference)
            let editedBlock = try XCTUnwrap(afterEdit.blocks.first { $0.id == paragraph.id })
            XCTAssertEqual(Data(editedBlock.text.utf8), Data(editedText.utf8))
            XCTAssertEqual(try Self.exactJSON(editedBlock.native["style"]), try Self.exactJSON(retainedStyle))
            XCTAssertEqual(Set(afterEdit.blocks.map(\.id)), Set(beforeEdit.blocks.map(\.id)))
            XCTAssertEqual(afterEdit.reference, reference)
            do {
                _ = try await sdk.apply(stale)
                XCTFail("Stale source projection overwrote the current native document.")
            } catch UnifiedDocumentFailure.conflict {}

            let renamedTitle = "מסמך SDK — כותרת מעודכנת"
            let metadataOperationID = UUID()
            let metadata = try sdk.prepareMetadataEdit(in: afterEdit,
                patch: .init(name: renamedTitle, tags: ["תורה", "unified-sdk"]),
                operationID: metadataOperationID)
            stage = "sdk-metadata-mutation"
            diagnosticRequest = try JSONDecoder().decode(AnyJSON.self, from: metadata.originalNativeRequest)
            let metadataACK = try await sdk.apply(metadata)
            XCTAssertEqual(metadataACK.strength, .historicalMutation)
            let named = try await sdk.read(reference)
            XCTAssertEqual(named.title, renamedTitle)
            XCTAssertEqual(named.nativeObject["any"]?["tags"], .array([.string("תורה"), .string("unified-sdk")]))

            // A valid one-page PDF fixture, not arbitrary text with a PDF MIME.
            stage = "sdk-pdf-asset"
            let pdfBytes = Self.tinyPDF()
            let pdfProvider = try XCTUnwrap(CGDataProvider(data: pdfBytes as CFData))
            let pdf = try XCTUnwrap(CGPDFDocument(pdfProvider))
            XCTAssertEqual(pdf.numberOfPages, 1)
            let fileURL = directory.appendingPathComponent("unified-fixture.pdf")
            try pdfBytes.write(to: fileURL, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: fileURL.path)
            let asset = try await sdk.attachAsset(to: named, operationID: UUID(),
                fileURL: fileURL, name: "unified-fixture.pdf", mime: "application/pdf",
                serverReadableConsent: true)
            XCTAssertEqual(asset.objectID, reference.nativeObjectID)
            XCTAssertEqual(asset.size, Int64(pdfBytes.count))
            XCTAssertEqual(asset.sha256, AnyContentDigest.sha256(pdfBytes))
            XCTAssertEqual(asset.mime, "application/pdf")
            let downloaded = try await sdk.readAsset(asset, in: reference)
            XCTAssertEqual(downloaded, pdfBytes)
            let assetPage = try await sdk.assets(in: reference)
            XCTAssertEqual(assetPage.assets, [asset])
            XCTAssertNil(assetPage.nextCursor)

            stage = "sdk-history"
            let history = try await sdk.historyPage(of: reference, dataset: "editor_blocks")
            XCTAssertTrue(history.entries.contains { $0.nativeRevisionID == textChangeID })
            let historical = try await sdk.historicalProjection(of: reference, revision: textChangeID,
                                                                dataset: "editor_blocks")
            let historicalJSON = try JSONDecoder().decode(AnyJSON.self, from: historical.bytes)
            let historicalBlock = try XCTUnwrap(historicalJSON["records"]?.array?.first { $0["id"]?.string == paragraph.id })
            XCTAssertEqual(Data((historicalBlock["text"]?.string ?? "").utf8), Data(editedText.utf8))
            XCTAssertEqual(try Self.exactJSON(historicalBlock["style"]), try Self.exactJSON(retainedStyle))

            let beforeTrash = try await sdk.read(reference)
            stage = "sdk-trash"
            let deletion = try sdk.prepareDeletion(in: beforeTrash, operationID: UUID())
            diagnosticRequest = try JSONDecoder().decode(AnyJSON.self, from: deletion.originalNativeRequest)
            _ = try await sdk.apply(deletion)
            let inTrash = try await sdk.read(reference)
            XCTAssertEqual(inTrash.reference, reference)
            XCTAssertEqual(inTrash.title, renamedTitle)
            stage = "sdk-trash-query"
            let active = try await sdk.list()
            XCTAssertFalse(active.documents.contains { $0.nativeObjectID == reference.nativeObjectID })
            let trash = try await sdk.list(.init(text: renamedTitle, tags: ["unified-sdk"], state: .trash))
            XCTAssertTrue(trash.documents.contains { $0.reference == reference })
            stage = "sdk-restore"
            let restoration = try sdk.prepareRestoration(in: inTrash, operationID: UUID())
            diagnosticRequest = try JSONDecoder().decode(AnyJSON.self, from: restoration.originalNativeRequest)
            _ = try await sdk.apply(restoration)
            let restored = try await sdk.read(reference)
            XCTAssertEqual(restored.reference, reference)
            XCTAssertEqual(Data((restored.blocks.first { $0.id == paragraph.id }?.text ?? "").utf8), Data(editedText.utf8))
            stage = "sdk-creation-replay"
            let replayedCreation = try await sdk.create(creation)
            XCTAssertEqual(replayedCreation.snapshot.reference, reference)
            XCTAssertEqual(replayedCreation.snapshot.title, renamedTitle, "Creation replay must not reapply an old title.")
            XCTAssertEqual(Data((replayedCreation.snapshot.blocks.first { $0.id == paragraph.id }?.text ?? "").utf8),
                           Data(editedText.utf8), "Creation replay must not reapply original paragraph content.")

            try await application.closeSpace()
            await application.stop()
            do {
                _ = try await sdk.read(reference)
                XCTFail("The closed original owner returned old-session content.")
            } catch let error as AnyHostError {
                XCTAssertEqual(error, .sessionClosed)
            }

            stage = "native-reopen"
            // Reuse this same application/runtime boundary after it is stopped.
            // The source logical ID, native object and asset remain unchanged.
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let savedAccount = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(savedAccount.id, account.id)
            let reopenedOwner = try await application.connectSpace(id: spaceID)
            let reopenedNetwork = try await application.selectedDestinationNetworkID(expectedSession: reopenedOwner.session)
            let reopenedService = try await AnyManagedWorkspaceService.attach(client: reopenedOwner.client,
                session: reopenedOwner.session, journal: reopenedOwner.journal, objects: reopenedOwner.objects,
                blocks: reopenedOwner.blocks, expectedNetworkID: reopenedNetwork)
            let reopenedSDK = try ManagedDocumentsAdapter(service: reopenedService, workspaceID: spaceID)
            diagnosticService = reopenedService
            stage = "sdk-reopened-read"
            let reopened = try await reopenedSDK.read(reference)
            XCTAssertNotEqual(reopened.ownerGeneration, beforeEdit.ownerGeneration)
            XCTAssertEqual(reopened.reference, reference)
            XCTAssertEqual(reopened.title, renamedTitle)
            XCTAssertEqual(Data((reopened.blocks.first { $0.id == paragraph.id }?.text ?? "").utf8), Data(editedText.utf8))
            let reopenedPDF = try await reopenedSDK.readAsset(asset, in: reference)
            XCTAssertEqual(reopenedPDF, pdfBytes)

            // The old timestamp/CAS stay unchanged. This is historical signed
            // reconciliation through the new owner, never a second write.
            stage = "sdk-original-text-reconciliation"
            diagnosticRequest = Self.originalRequest(originalTextEdit)
            let reconciledText = try await reopenedSDK.reconcileTextEdit(originalTextEdit)
            let historicalACK = reconciledText.acknowledgement
            XCTAssertEqual(historicalACK.strength, .historicalMutation)
            XCTAssertEqual(historicalACK.operationID, textOperationID)
            XCTAssertEqual(historicalACK.nativeVersionID, edited.acknowledgement.nativeVersionID)
            XCTAssertNil(historicalACK.observedEditorVersion)
            XCTAssertEqual(reconciledText.currentSnapshot?.reference, reference)
            let receiptJSON = try JSONDecoder().decode(AnyJSON.self, from: historicalACK.nativeResponse)
            XCTAssertEqual(receiptJSON["replayed"], .bool(true))
            let currentOwner = await application.currentWorkspace()
            XCTAssertTrue(currentOwner?.session === reopenedOwner.session)

            try await application.closeSpace()
            await application.stop()
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            await Self.retainFailure(stage: stage, error: error, directory: directory,
                service: diagnosticService, document: diagnosticDocument, originalRequest: diagnosticRequest,
                credentialService: credentialService, accountID: accountID)
            try? await application.closeSpace()
            await application.stop()
            // Preserve ONLY this synthetic fixture and its original protected
            // operation journal for diagnosis. Success still cleans both.
            // The isolated credential service is not printed or exported.
            throw error
        }
    }


    /// Diagnostic representation of the ORIGINAL typed text intent only. Used
    /// solely for read-only native status on a failed synthetic acceptance run.
    private static func originalRequest(_ edit: UnifiedTextEdit) -> AnyJSON {
        .object(["operationId": .string(edit.operationID.uuidString.lowercased()),
                 "logicalId": .string(edit.original.reference.logicalID.uuidString.lowercased()),
                 "action": .string("text"), "blockId": .string(edit.blockID), "text": .string(edit.text),
                 "ifVersion": .string(edit.original.nativeVersion),
                 "ifStartedAt": .string(edit.original.engineStartedAt)])
    }

    private static func retainFailure(stage: String, error: any Error, directory: URL,
        service: AnyManagedWorkspaceService?, document: UnifiedDocumentReference?,
        originalRequest: AnyJSON?, credentialService: String, accountID: String?) async {
        var summary: [String: String] = ["stage": stage, "fixtureDirectory": directory.path,
                                       "errorType": String(reflecting: type(of: error))]
        if let value = error as? UnifiedDocumentFailure { summary["sdkFailure"] = String(describing: value) }
        if let nativeError = error as? AnyEngineError, case .http(let status, let code) = nativeError {
            summary["httpStatus"] = String(status); summary["nativeCode"] = code
        }
        let evidence = directory.appendingPathComponent("failure-evidence", isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: evidence, withIntermediateDirectories: true,
                                                    attributes: [.posixPermissions: 0o700])
            let ownerDescriptor = ["credentialService": credentialService,
                "accountID": accountID ?? "", "spaceID": document?.scope.spaceID ?? ""]
            let ownerPath = evidence.appendingPathComponent("synthetic-owner.json")
            try JSONSerialization.data(withJSONObject: ownerDescriptor, options: [.sortedKeys])
                .write(to: ownerPath, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: ownerPath.path)
            if let originalRequest {
                let requestBytes = try exactJSON(originalRequest)
                try requestBytes.write(to: evidence.appendingPathComponent("original-request.json"), options: .atomic)
                try FileManager.default.setAttributes([.posixPermissions: 0o600],
                    ofItemAtPath: evidence.appendingPathComponent("original-request.json").path)
                summary["requestSHA256"] = AnyContentDigest.sha256(requestBytes)
                summary["operationID"] = originalRequest["operationId"]?.string
                if let service, let document, var fields = originalRequest.object {
                    // This native flag forbids a missing operation from being
                    // applied. No new ID, current CAS or .apply call is used.
                    fields["reconcileOnly"] = .bool(true)
                    do {
                        let response = try await service.unifiedManagedMutate(
                            objectID: document.nativeObjectID, body: .object(fields))
                        let bytes = try exactJSON(response)
                        let path = evidence.appendingPathComponent("native-status-response.json")
                        try bytes.write(to: path, options: .atomic)
                        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: path.path)
                        summary["statusResponseSHA256"] = AnyContentDigest.sha256(bytes)
                        for key in ["contract", "operationId", "logicalId", "objectId", "fingerprint",
                                    "changeId", "dataset", "recordId", "state"] {
                            summary["native." + key] = response[key]?.string
                        }
                        summary["native.replayed"] = response["replayed"]?.bool.map(String.init)
                    } catch AnyEngineError.http(let status, let code) {
                        summary["statusHTTPStatus"] = String(status); summary["statusNativeCode"] = code
                    } catch {
                        summary["statusErrorType"] = String(reflecting: type(of: error))
                    }
                }
            }
            let bytes = try JSONSerialization.data(withJSONObject: summary, options: [.sortedKeys])
            let path = evidence.appendingPathComponent("summary.json")
            try bytes.write(to: path, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: path.path)
            let attachment = XCTAttachment(data: bytes, uniformTypeIdentifier: "public.json")
            attachment.name = "Unified SDK native failure stage"; attachment.lifetime = .keepAlways
            XCTContext.runActivity(named: "Retained synthetic native failure evidence") { $0.add(attachment) }
        } catch {
            print("Unified SDK failure evidence could not be fully persisted: \(String(reflecting: type(of: error)))")
        }
        // Metadata only; never recovery phrases, HTTP/control tokens or keys.
        print("Unified SDK failed at \(stage); retained synthetic fixture: \(directory.path)")
    }

    private static func exactJSON(_ value: AnyJSON?) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private static func tinyPDF() -> Data {
        let stream = "BT /F1 8 Tf 8 36 Td (Unified SDK asset) Tj ET\n"
        let objects = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 160 80] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
            "<< /Length \(Data(stream.utf8).count) >>\nstream\n\(stream)endstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
        ]
        var bytes = Data("%PDF-1.4\n".utf8)
        var offsets: [Int] = [0]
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

    // Same native placeholder network as the existing original owner cohort.
    // No second server, runtime binary or real-user account is introduced.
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
#endif
