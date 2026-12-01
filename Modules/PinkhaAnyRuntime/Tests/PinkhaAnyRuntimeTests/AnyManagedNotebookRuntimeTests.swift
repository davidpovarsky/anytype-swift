#if PINKHA_MANAGED_DOCUMENT_ACCEPTANCE
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost
import NotebookManagedClient
@testable import PinkhaAnyRuntime

/// Real AnyLib + authenticated loopback HTTP + exact Notebook source.
/// This is a disposable host acceptance, separate from a shipped app workflow.
@MainActor
final class AnyManagedNotebookRuntimeTests: XCTestCase {
    func testExactNotebookClientControllerAndNativeReopen() async throws {
        #if PINKHA_MANAGED_UNIFIED_ACCEPTANCE
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        XCTAssertTrue(AnyEmbeddedBuild.linked.supportsNativeApplication)
        #else
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaManagedDocumentCandidateV1)
        XCTAssertFalse(AnyEmbeddedBuild.linked.supportsNativeApplication)
        #endif
        let runtime = AnyEmbeddedRuntime.shared
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("notebook-managed-acceptance-" + UUID().uuidString, isDirectory: true)
        let network = AnyEmbeddedNetwork.custom(nodeconfYAML: Self.offlineNodeConfiguration)
        var owner: AnyManagedDocumentTransport?
        var controller: ManagedNotebookDocumentController?
        do {
            let first = try await runtime.start(dataDirectory: directory, network: network, build: .linked)
            let account = try await authenticate(runtime, boot: first)
            let http = try first.dataClient(expectedAccountID: account.id)
            let space = try await http.requestJSON(method: "POST", path: ["v1", "spaces"],
                body: .object(["name": .string("Disposable Notebook host acceptance")]))
            let spaceID = try XCTUnwrap(space["id"]?.string)
            let workspace = try AnyTorahWorkspace(accountID: account.id, spaceID: spaceID)
            let transport = try await AnyManagedDocumentTransport.connect(
                client: http, workspace: workspace, expectedNetworkID: first.expectedNetworkID)
            owner = transport
            let binding = try await http.nativeAccountRunBinding(expectedNetworkID: first.expectedNetworkID)
            let base = ["v1", "pinkha", "bound", "spaces", spaceID, "managed-documents"]
            let created = try await http.requestManagedDocumentJSON(method: "POST", path: base,
                body: .object(["type": .string("page"), "managedPlaintext": .bool(true),
                    "initialProperties": .object(["any": .object(["name": .string("מסמך משותף לבדיקה")])])]),
                binding: binding, authorize: { try await transport.validate() })
            let objectID = try XCTUnwrap(created["objectId"]?.string)
            let added = try await http.requestManagedDocumentJSON(method: "POST",
                path: base + [objectID, "editor", "editor_blocks", "blocks"],
                body: .object(["type": .string("paragraph"), "text": .string("שלום Notebook ↔ Pinkha")]),
                binding: binding, authorize: { try await transport.validate() })
            let blockID = try XCTUnwrap(added["recordIds"]?.array?.first?.string)

            let client = try notebookClient(transport)
            let initial = try await client.read(objectID: objectID)
            XCTAssertEqual(initial.objectID, objectID)
            XCTAssertEqual(initial.scope.accountID, account.id)
            XCTAssertEqual(initial.scope.spaceID, spaceID)
            XCTAssertEqual(initial.title, "מסמך משותף לבדיקה")
            XCTAssertEqual(initial.blocks.count, 1)
            XCTAssertEqual(initial.blocks.first?.id, blockID)
            XCTAssertTrue(initial.markdown.contains("שלום Notebook ↔ Pinkha"))

            // Exercise rejection through the real transport, before dispatch.
            for invalid in ["..", "../auth", "x/y", "x\\y", "x?y", "x#y", "%2F", "%252F"] {
                do {
                    _ = try await transport.request(method: "GET",
                        path: ["v1", "spaces", spaceID, "objects", invalid], body: nil)
                    XCTFail("Ambiguous opaque component was accepted.")
                } catch let error as AnyEngineError {
                    XCTAssertEqual(error, .invalidOperation("managed document request"))
                }
            }
            do {
                _ = try await transport.request(method: "GET",
                    path: ["v1", "spaces", "foreign-space", "objects", objectID], body: nil)
                XCTFail("A foreign Space crossed the host boundary.")
            } catch let error as AnyHostError {
                XCTAssertEqual(error, .wrongWorkspace)
            }

            let invalidEdits: [[String: AnyJSON]] = [
                ["set": .object(["text": .string("must not commit")])],
                ["set": .object(["text": .string("must not commit"), "type": .string("code")]),
                 "unset": .array([]), "ifVersion": .string(initial.nativeVersion),
                 "ifStartedAt": .string(initial.scope.engineStartedAt)]
            ]
            for fields in invalidEdits {
                do {
                    _ = try await transport.request(method: "PATCH",
                        path: ["v1", "spaces", spaceID, "objects", objectID, "editor", "editor_blocks", "blocks", blockID],
                        body: JSONEncoder().encode(AnyJSON.object(fields)))
                    XCTFail("A request outside the paragraph CAS contract was forwarded.")
                } catch let error as AnyEngineError {
                    XCTAssertEqual(error, .invalidOperation("managed paragraph edit body"))
                }
            }
            let afterRefusals = try await client.read(objectID: objectID)
            XCTAssertEqual(afterRefusals, initial)

            let ordinary = try await http.requestJSON(method: "POST",
                path: ["v1", "spaces", spaceID, "pinkha", "objects"],
                body: .object(["type": .string("page"), "managedPlaintext": .bool(false)]))
            let ordinaryID = try XCTUnwrap(ordinary["objectId"]?.string)
            do {
                _ = try await client.read(objectID: ordinaryID)
                XCTFail("An ordinary encrypted root entered the managed editor.")
            } catch let error as ManagedNotebookDocumentClient.Failure {
                XCTAssertEqual(error, .notManaged)
            }

            let editor = ManagedNotebookDocumentController(client: client, objectID: objectID)
            controller = editor
            await editor.loadInitial()
            XCTAssertEqual(editor.phase, .ready)
            XCTAssertTrue(editor.beginEditing(blockID: blockID))
            editor.updateDraft("עריכה מתוך בקר Notebook")
            let saved = await editor.save()
            XCTAssertTrue(saved)
            XCTAssertEqual(editor.phase, .ready)
            XCTAssertNil(editor.draft)
            XCTAssertEqual(editor.snapshot?.blocks.first?.text, "עריכה מתוך בקר Notebook")

            // An independent native write advances the version under a draft.
            XCTAssertTrue(editor.beginEditing(blockID: blockID))
            editor.updateDraft("טיוטה שמורה לאחר התנגשות")
            let remoteBase = try await client.read(objectID: objectID)
            let remote = try await client.replaceParagraph(in: remoteBase, blockID: blockID,
                inlineMarkdown: "שינוי נוסף במנוע")
            XCTAssertNotEqual(remote.nativeVersion, remoteBase.nativeVersion)
            let conflicted = await editor.save()
            XCTAssertFalse(conflicted)
            XCTAssertEqual(editor.phase, .conflict(.changedDocument))
            XCTAssertEqual(editor.draft?.text, "טיוטה שמורה לאחר התנגשות")
            XCTAssertFalse(editor.canSave)
            await editor.reload(.keepDraft)
            XCTAssertEqual(editor.phase, .conflict(.reviewLatest))
            XCTAssertEqual(editor.latestParagraphText, "שינוי נוסף במנוע")
            XCTAssertFalse(editor.canSave)
            XCTAssertTrue(editor.continueWithRetainedDraft())
            let resolved = await editor.save()
            XCTAssertTrue(resolved)
            let final = try XCTUnwrap(editor.snapshot)
            XCTAssertEqual(final.blocks.first?.text, "טיוטה שמורה לאחר התנגשות")

            // Fence the UI synchronously, drain its transport, then change runtime.
            editor.invalidateSession()
            XCTAssertFalse(editor.isSessionActive)
            await transport.close()
            _ = try await runtime.executeControl(.signOut, expectedGeneration: first.generation)
            await runtime.stop(expectedGeneration: first.generation)

            let reopened = try await runtime.start(dataDirectory: directory, network: network, build: .linked)
            let sameAccount = try await authenticate(runtime, boot: reopened, mnemonic: account.mnemonic)
            XCTAssertEqual(sameAccount.id, account.id)
            XCTAssertNotEqual(reopened.generation, first.generation)
            let reopenedHTTP = try reopened.dataClient(expectedAccountID: sameAccount.id)
            let reopenedTransport = try await AnyManagedDocumentTransport.connect(
                client: reopenedHTTP, workspace: workspace, expectedNetworkID: reopened.expectedNetworkID)
            owner = reopenedTransport
            let reopenedClient = try notebookClient(reopenedTransport)
            let restored = try await reopenedClient.read(objectID: objectID)
            XCTAssertEqual(restored.objectID, final.objectID)
            XCTAssertEqual(restored.title, final.title)
            XCTAssertEqual(restored.blocks, final.blocks)
            XCTAssertEqual(restored.markdown, final.markdown)
            XCTAssertEqual(restored.nativeVersion, final.nativeVersion)
            XCTAssertNotEqual(restored.scope.generation, final.scope.generation)
            do {
                _ = try await client.read(objectID: objectID)
                XCTFail("A drained owner revived after same-account reopening.")
            } catch let error as AnyHostError {
                XCTAssertEqual(error, .sessionClosed)
            }
            let newEditor = ManagedNotebookDocumentController(client: reopenedClient, objectID: objectID)
            controller = newEditor
            await newEditor.loadInitial()
            XCTAssertEqual(newEditor.phase, .ready)
            XCTAssertEqual(newEditor.snapshot?.blocks, final.blocks)
            newEditor.invalidateSession()
            await reopenedTransport.close()
            await runtime.stop(expectedGeneration: reopened.generation)
            try FileManager.default.removeItem(at: directory)
        } catch {
            controller?.invalidateSession()
            await owner?.close()
            await runtime.stop()
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    private func notebookClient(_ transport: AnyManagedDocumentTransport) throws -> ManagedNotebookDocumentClient {
        let scope = transport.scope
        return try .init(scope: .init(accountID: scope.accountID, spaceID: scope.spaceID,
            engineStartedAt: scope.engineStartedAt, generation: scope.generation),
            validateLease: { try await transport.validate() },
            transport: { request in
                try await transport.request(method: request.method, path: request.path, body: request.body)
            })
    }

    private func authenticate(_ runtime: AnyEmbeddedRuntime, boot: AnyEmbeddedSession,
                              mnemonic: String? = nil) async throws -> (id: String, mnemonic: String) {
        let fields: [String: AnyJSON] = mnemonic.map { ["mnemonic": .string($0)] } ?? [:]
        let data = try await runtime.executeControl(.authenticate,
            jsonBody: JSONEncoder().encode(AnyJSON.object(fields)), expectedGeneration: boot.generation)
        let result = try JSONDecoder().decode(AnyJSON.self, from: data)
        let id = try XCTUnwrap(result["accountId"]?.string)
        let secret = try XCTUnwrap(mnemonic ?? result["mnemonic"]?.string)
        XCTAssertFalse(secret.isEmpty)
        // Synthetic recovery material remains only in memory and is never logged.
        return (id, secret)
    }

    // Native config.NodeconfPlaceholder: bootable without joining a real network.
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
