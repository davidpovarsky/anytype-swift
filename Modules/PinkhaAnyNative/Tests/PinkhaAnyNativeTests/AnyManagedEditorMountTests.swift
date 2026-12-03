#if PINKHA_MANAGED_UNIFIED_ACCEPTANCE
import Foundation
import XCTest
import SwiftUI
import UIKit
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyUI
import PinkhaAnyRuntime
@testable import PinkhaAnyNative

/// Exercises the public editor surface with a real original native owner and a
/// disposable managed document. It does not qualify a second installed app.
@MainActor
final class AnyManagedEditorMountTests: XCTestCase {
    func testOriginalEditorMountVerifiesIdentityAndClosesOnlyItsChild() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-editor-mount-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.managed.editor.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
        var accountID: String?
        let lifetime = AnyUIPresentationLifetime()
        var mountedWorkspace: AnyNativeManagedWorkspace?
        var mountedEditor: AnyNativeManagedDocumentMount?
        var window: UIWindow?
        do {
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let account = try await application.createAccount()
            accountID = account.id
            // Disposable QA identity only; the product's recovery guard stays intact.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Disposable original editor mount")
            let owner = try await application.connectSpace(id: spaceID)
            let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
            let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
                session: owner.session, journal: owner.journal, objects: owner.objects,
                blocks: owner.blocks, expectedNetworkID: networkID)
            let managed = try AnyNativeManagedWorkspace(service: service, displayName: "Editor mount",
                lifetime: lifetime, closeWorkspace: {
                    guard let current = await application.currentWorkspace(),
                          current.session === owner.session else { return }
                    lifetime.revoke()
                    await lifetime.drain()
                    try? await application.closeSpace()
                })
            mountedWorkspace = managed
            let library = AnyLibraryPresentation(client: owner.client, session: owner.session,
                objects: owner.objects, blocks: owner.blocks, capabilities: owner.capabilities,
                lifetime: lifetime, recovery: AnyNativeLibraryRecovery(workspace: owner.workspace),
                personalNavigation: owner.personalNavigation)
            await library.open()
            if library.requiresSetup { await library.installWorkspace() }
            XCTAssertTrue(library.isReady, library.message ?? "Original library did not become ready.")
            let creationID = UUID()
            let text = "בְּרֵאשִׁית — e\u{301} / é — קישור ומטא־נתונים"
            let receipt = try await managed.create(creationID: creationID,
                title: "מסמך מקורי משותף", initialParagraph: text)
            do {
                _ = try await AnyNativeManagedDocumentMount.open(workspace: managed, library: library,
                    objectID: receipt.objectID, expectedLogicalID: UUID())
                XCTFail("A locator must not open under a different logical document ID.")
            } catch AnyHostError.invalidDocument {}

            let mount = try await AnyNativeManagedDocumentMount.open(workspace: managed, library: library,
                objectID: receipt.objectID, expectedLogicalID: creationID)
            mountedEditor = mount
            XCTAssertEqual(mount.identity.logicalID, creationID)
            XCTAssertEqual(mount.identity.objectID, receipt.objectID)
            XCTAssertEqual(mount.identity.accountID, account.id)
            XCTAssertEqual(mount.identity.spaceID, spaceID)
            XCTAssertEqual(mount.identity.generation, owner.session.generation)
            let editor = try XCTUnwrap(mount.presentation)
            XCTAssertTrue(editor.nativeSession === owner.session)
            var events: [AnyNativeManagedEditorEvent] = []
            mount.onEvent = { events.append($0) }
            let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
            let actualWindow = UIWindow(windowScene: scene)
            actualWindow.rootViewController = UIHostingController(rootView:
                NavigationStack { AnyNativeManagedDocumentView(mount: mount) })
            actualWindow.makeKeyAndVisible()
            window = actualWindow
            for _ in 0..<200 {
                if editor.isMounted, editor.read != nil, events.contains(.opened(mount.identity)) { break }
                try await Task.sleep(for: .milliseconds(50))
            }
            XCTAssertTrue(editor.isMounted, "The original UIKit editor did not mount.")
            let read = try XCTUnwrap(editor.read, editor.message ?? "Original editor did not read the document.")
            let paragraph = try XCTUnwrap(read.snapshot.blocks.first { $0.id == receipt.firstParagraphID })
            XCTAssertEqual(Data(paragraph.text.utf8), Data(text.utf8))
            XCTAssertTrue(events.contains(.opened(mount.identity)))
            editor.select(blockIDs: [receipt.firstParagraphID], focusedBlockID: receipt.firstParagraphID,
                          range: NSRange(location: 0, length: 4))
            for _ in 0..<40 {
                if events.contains(.selectionChanged(blockIDs: [receipt.firstParagraphID],
                                                      range: NSRange(location: 0, length: 4))) { break }
                try await Task.sleep(for: .milliseconds(25))
            }
            XCTAssertTrue(events.contains(.selectionChanged(blockIDs: [receipt.firstParagraphID],
                                                            range: NSRange(location: 0, length: 4))))
            let editedText = text + " — נשמר בעורך המקורי"
            try editor.changeText(blockID: paragraph.id, source: editedText,
                displaySelection: NSRange(location: editedText.utf16.count, length: 0),
                renderedBlock: paragraph)
            await editor.flush()
            XCTAssertEqual(editor.writeState, .saved, editor.message ?? "Original editor did not verify its save.")
            let saved = try XCTUnwrap(editor.read)
            XCTAssertNotEqual(saved.nativeVersion, read.nativeVersion)
            let savedParagraph = try XCTUnwrap(saved.snapshot.blocks.first { $0.id == paragraph.id })
            XCTAssertEqual(Data(savedParagraph.text.utf8), Data(editedText.utf8))
            for _ in 0..<40 {
                if events.contains(.writeStateChanged(.saved, nativeVersion: saved.nativeVersion)) { break }
                try await Task.sleep(for: .milliseconds(25))
            }
            XCTAssertTrue(events.contains(.writeStateChanged(.saved, nativeVersion: saved.nativeVersion)))
            await mount.closeAndDrain()
            XCTAssertTrue(mount.isClosed)
            XCTAssertNil(mount.presentation)
            XCTAssertTrue(events.contains(.closed(mount.identity)))
            XCTAssertTrue(managed.isCurrent, "Closing an embedded editor must not close the shared native owner.")
            try await managed.validate()
            let current = await application.currentWorkspace()
            XCTAssertTrue(current?.session === owner.session)
            window?.isHidden = true
            window?.rootViewController = nil
            let reopened = try await AnyNativeManagedDocumentMount.open(workspace: managed, library: library,
                objectID: receipt.objectID, expectedLogicalID: creationID)
            mountedEditor = reopened
            XCTAssertEqual(reopened.identity, mount.identity)
            XCTAssertFalse(reopened.presentation === editor, "A new host must not receive a drained cached editor.")
            actualWindow.rootViewController = UIHostingController(rootView:
                NavigationStack { AnyNativeManagedDocumentView(mount: reopened) })
            actualWindow.makeKeyAndVisible()
            let reopenedEditor = try XCTUnwrap(reopened.presentation)
            for _ in 0..<200 {
                if reopenedEditor.isMounted, reopenedEditor.read != nil { break }
                try await Task.sleep(for: .milliseconds(50))
            }
            let reopenedRead = try XCTUnwrap(reopenedEditor.read)
            let reopenedParagraph = try XCTUnwrap(reopenedRead.snapshot.blocks.first { $0.id == paragraph.id })
            XCTAssertEqual(Data(reopenedParagraph.text.utf8), Data(editedText.utf8))
            lifetime.revoke()
            XCTAssertTrue(reopened.isClosed, "Parent revocation must remove the embedded child synchronously.")
            await lifetime.drain()
            await managed.requestClose()
            await application.stop()
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            window?.isHidden = true
            window?.rootViewController = nil
            await mountedEditor?.closeAndDrain()
            lifetime.revoke()
            await lifetime.drain()
            await mountedWorkspace?.requestClose()
            await application.stop()
            if let accountID {
                try? AnyNativeCredentialVault(service: credentialService).remove(accountID: accountID)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID)
            }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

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
