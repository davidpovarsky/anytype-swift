#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import UIKit
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import PinkhaAnyRuntime
import PinkhaAnyUI
import UnifiedDocumentsSDK
@testable import PinkhaAnyOriginalEditor

/// One real original UIKit paragraph input -> existing durable SDK queue ->
/// signed native receipt. This is not a fake document backend, a structural
/// keyboard gate, or acceptance of the three installed consumer applications.
@MainActor
final class ManagedAnyOriginalNativeEditorTests: XCTestCase {
    #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
    func testBoardLinksAreExactReferencesAndNeverExternalNavigation() throws {
        let id = UUID()
        let address = "itorah://board/\(id.uuidString.lowercased())"
        var opened: [UUID] = []
        var external: [URL] = []
        var unsupported: [String] = []
        let host = AnyManagedOriginalEditorHost(onCloseRequested: {},
            onUnsupportedAction: { unsupported.append($0) }, onMessage: { _ in },
            onOpenURL: { external.append($0) }, onError: { XCTFail(String(describing: $0)) })
        let ui = ManagedAnyHostUI(host: host)
        ui.openUrl(try XCTUnwrap(URL(string: address)))
        XCTAssertEqual(unsupported.count, 1)
        ui.openBoard = { opened.append($0) }
        ui.openUrl(try XCTUnwrap(URL(string: address)))
        for invalid in [address + "?account=other", address + "#fragment", address + "/",
                        "itorah://user@board/\(id)", "itorah://board:80/\(id)", "itorah://board/not-a-uuid"] {
            ui.openUrl(try XCTUnwrap(URL(string: invalid)))
        }
        let ordinary = try XCTUnwrap(URL(string: "https://example.org"))
        ui.openUrl(ordinary)
        XCTAssertEqual(opened, [id])
        XCTAssertEqual(external, [ordinary])
        XCTAssertEqual(unsupported.count, 7)
    }
    #endif

    func testOriginalUIKitParagraphUsesOneNativeOwnerAndReopensAfterSave() async throws {
        guard AnyEmbeddedBuild.linked == .pinkhaUnifiedV1 else {
            XCTFail("This immutable acceptance input requires the original d527 artifact.")
            throw JourneyFailure.wrongNativeProfile
        }
        // Use the real hosted application's foreground scene. A detached
        // UIWindow must not stand in for a UIKit scene/first-responder lifetime.
        try await waitUntil("The original test host has no active UIKit scene.") {
            Self.foregroundHostScene() != nil
        }
        let hostScene = try XCTUnwrap(Self.foregroundHostScene())
        let previousKeyWindow = try XCTUnwrap(hostScene.windows.first { $0.isKeyWindow })
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(
            "original-anytype-native-ui-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
        let credentialService = "io.pinkha.original.native.ui.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory,
                                                    credentialService: credentialService)
        let lifetime = AnyUIPresentationLifetime()
        var accountID: String?
        var spaceID: String?
        var reference: UnifiedDocumentReference?
        var mount: AnyManagedOriginalEditorMount?
        var window: UIWindow?
        var stage = "native-start"
        var acknowledgements: [UnifiedAcknowledgement] = []
        var hostErrors: [String] = []
        var unsupportedRoutes: [String] = []
        var rtlObservations: [[String: Any]] = []
        do {
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            stage = "native-account-create"
            let account = try await application.createAccount()
            accountID = account.id
            // Disposable QA identity only. No product recovery/consent guard changes.
            stage = "native-recovery-acknowledge"
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            stage = "native-space-create"
            let actualSpaceID = try await application.createSpace(name: "Original renderer QA only")
            spaceID = actualSpaceID
            stage = "native-space-connect"
            let owner = try await application.connectSpace(id: actualSpaceID)
            // Expected fixture network only; public attach independently verifies
            // the actual original owner/run network before returning a service.
            let networkID = Self.offlineNetworkID
            let recovery = AnyNativeLibraryRecovery(workspace: owner.workspace)
            stage = "native-managed-owner-attach"
            let workspace = try await AnyNativeManagedWorkspace.attach(
                owner: owner, recovery: recovery, lifetime: lifetime,
                expectedNetworkID: networkID, displayName: "Original renderer QA",
                closeWorkspace: {
                    guard let current = await application.currentWorkspace(),
                          current.session === owner.session else { return }
                    lifetime.revoke()
                    await lifetime.drain()
                    try? await application.closeSpace()
                })

            stage = "create-through-borrowed-sdk"
            let logicalID = UUID()
            let initialText = "בְּרֵאשִׁית — e\u{301} / é 🌱"
            let created = try await workspace.performEditorOperation { service, _ in
                let sdk = try ManagedDocumentsAdapter(service: service, workspaceID: actualSpaceID)
                return try await sdk.create(.init(logicalID: logicalID,
                    title: "עורך Anytype מקורי — בדיקה סינתטית", initialParagraph: initialText))
            }
            let document = created.snapshot.reference
            reference = document
            let paragraph = try XCTUnwrap(created.snapshot.blocks.first { $0.type == "paragraph" })
            XCTAssertEqual(document.logicalID, logicalID)
            XCTAssertEqual(document.scope.accountID, account.id)
            XCTAssertEqual(document.scope.spaceID, actualSpaceID)
            XCTAssertEqual(created.acknowledgement.strength, .historicalCreation)

            let host = AnyManagedOriginalEditorHost(
                onCloseRequested: { unsupportedRoutes.append("unexpectedClose") },
                onUnsupportedAction: { unsupportedRoutes.append($0) },
                onMessage: { _ in },
                onOpenURL: { _ in unsupportedRoutes.append("unexpectedURL") },
                onError: { hostErrors.append(String(reflecting: type(of: $0))) })
            stage = "mount-genuine-original-controller"
            let original = try await AnyManagedOriginalEditorMount.open(
                reference: document, workspace: workspace, host: host,
                onSaved: { acknowledgements.append($0) })
            mount = original
            XCTAssertTrue(original.viewController is EditorPageController)
            XCTAssertEqual(original.reference, document)
            XCTAssertTrue(original.editableNativeBlockIDs.contains(paragraph.id))
            let actualWindow = UIWindow(windowScene: hostScene)
            actualWindow.frame = hostScene.coordinateSpace.bounds
            let navigation = UINavigationController(rootViewController: original.viewController)
            // The host supplies its application interface direction. Leave the
            // original populated text view and native stored style untouched.
            navigation.view.semanticContentAttribute = .forceRightToLeft
            actualWindow.rootViewController = navigation
            actualWindow.makeKeyAndVisible()
            window = actualWindow
            original.viewController.loadViewIfNeeded()
            actualWindow.layoutIfNeeded()

            try await waitUntil("Original native text row did not mount.") {
                actualWindow.layoutIfNeeded()
                guard let row = Self.row(in: original.viewController.view, blockID: paragraph.id) else { return false }
                return row.window === actualWindow && row.textView.textView.bounds.width > 0
                    && Data(row.textView.textView.text.utf8) == Data(initialText.utf8)
            }
            let row = try XCTUnwrap(Self.row(in: original.viewController.view, blockID: paragraph.id))
            let input: UITextView = row.textView.textView
            XCTAssertTrue(input.isEditable)
            XCTAssertTrue(input.isUserInteractionEnabled)
            XCTAssertEqual(row.pinkhaMiniAppsBlockID, paragraph.id)
            XCTAssertTrue(input.becomeFirstResponder(), "The original UIKit input must own first response.")
            XCTAssertTrue(input.isFirstResponder)
            input.selectedRange = NSRange(location: 0, length: 4)
            XCTAssertEqual(input.selectedRange, NSRange(location: 0, length: 4))
            rtlObservations.append(try observeOriginalRTLLayout(
                input: input, text: initialText, phase: "mounted-before-input"))

            stage = "actual-uikit-input-and-signed-save"
            let suffix = " — נשמר דרך המקור"
            let editedText = initialText + suffix
            input.selectedRange = NSRange(location: initialText.utf16.count, length: 0)
            // Exercise the real original UITextInput/delegate/serial queue.
            // Do not call the model, text service or SDK mutation from this test.
            input.insertText(suffix)
            XCTAssertEqual(Data(input.text.utf8), Data(editedText.utf8))
            _ = input.resignFirstResponder()
            try await waitUntil("Original UIKit edit did not receive its native acknowledgement.") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return acknowledgements.count == 1 && original.pendingOperationID == nil
                    && !original.hasUndispatchedDraft
            }
            let acknowledgement = try XCTUnwrap(acknowledgements.first)
            XCTAssertEqual(acknowledgement.strength, .historicalMutation)
            XCTAssertNotNil(acknowledgement.nativeVersionID)
            let retained = try original.retainedState()
            XCTAssertEqual(retained.lastAcknowledgement?.operationID, acknowledgement.operationID)
            XCTAssertTrue(retained.undispatchedDrafts.isEmpty)
            XCTAssertNil(retained.pendingEdit)
            let stored = try await workspace.performEditorOperation { service, _ in
                try await ManagedDocumentsAdapter(service: service, workspaceID: actualSpaceID).read(document)
            }
            let savedParagraph = try XCTUnwrap(stored.blocks.first { $0.id == paragraph.id })
            XCTAssertEqual(Data(savedParagraph.text.utf8), Data(editedText.utf8))
            XCTAssertEqual(stored.reference, document)
            XCTAssertEqual(Set(stored.blocks.map(\.id)), Set(created.snapshot.blocks.map(\.id)))
            XCTAssertEqual(savedParagraph.native["style"], paragraph.native["style"])
            XCTAssertNotEqual(stored.nativeVersion, created.snapshot.nativeVersion)
            XCTAssertTrue(hostErrors.isEmpty)
            XCTAssertTrue(unsupportedRoutes.isEmpty)
            try retainScreenshot(window: actualWindow, name: "original-uikit-native-saved", directory: directory)

            stage = "close-child-and-reopen-original-renderer"
            try await original.close()
            XCTAssertFalse(original.isCurrent)
            XCTAssertTrue(workspace.isCurrent)
            try await workspace.validate()
            let sameOwner = await application.currentWorkspace()
            XCTAssertTrue(sameOwner?.session === owner.session)
            let reopened = try await AnyManagedOriginalEditorMount.open(
                reference: document, workspace: workspace, host: host,
                onSaved: { acknowledgements.append($0) })
            mount = reopened
            XCTAssertFalse(reopened.viewController === original.viewController)
            let reopenedNavigation = UINavigationController(rootViewController: reopened.viewController)
            reopenedNavigation.view.semanticContentAttribute = .forceRightToLeft
            actualWindow.rootViewController = reopenedNavigation
            actualWindow.layoutIfNeeded()
            try await waitUntil("Reopened original row did not display the native saved bytes.") {
                guard let row = Self.row(in: reopened.viewController.view, blockID: paragraph.id) else { return false }
                return Data(row.textView.textView.text.utf8) == Data(editedText.utf8)
            }
            let reopenedRow = try XCTUnwrap(Self.row(in: reopened.viewController.view, blockID: paragraph.id))
            rtlObservations.append(try observeOriginalRTLLayout(
                input: reopenedRow.textView.textView, text: editedText, phase: "reopened-after-native-save"))
            try retainScreenshot(window: actualWindow, name: "original-uikit-native-reopened", directory: directory)
            XCTAssertEqual(reopened.reference, document)
            XCTAssertEqual(acknowledgements.count, 1, "Mount/reopen must not echo a new native write.")
            lifetime.revoke()
            XCTAssertFalse(reopened.isCurrent)
            XCTAssertFalse(reopened.viewController.view.isUserInteractionEnabled)
            await lifetime.drain()
            window?.isHidden = true
            window?.rootViewController = nil
            previousKeyWindow.makeKeyAndVisible()
            try await application.closeSpace()
            await application.stop()
            stage = "completed-awaiting-XCTest-result"
            try retainReceipt(directory: directory, stage: stage, credentialService: credentialService,
                accountID: accountID, spaceID: spaceID, reference: reference,
                acknowledgements: acknowledgements, hostErrors: hostErrors,
                rtlObservations: rtlObservations, error: nil)
            // Keep this isolated synthetic DB/journal for evidence custody and
            // later scoped cleanup. Never export credentials or mnemonic data.
        } catch {
            if let window { try? retainScreenshot(window: window, name: "original-uikit-native-failure", directory: directory) }
            try? retainReceipt(directory: directory, stage: stage, credentialService: credentialService,
                accountID: accountID, spaceID: spaceID, reference: reference,
                acknowledgements: acknowledgements, hostErrors: hostErrors,
                rtlObservations: rtlObservations, error: error)
            lifetime.revoke()
            await lifetime.drain()
            window?.isHidden = true
            window?.rootViewController = nil
            previousKeyWindow.makeKeyAndVisible()
            try? await application.closeSpace()
            await application.stop()
            _ = mount // Retain the original child until forced owner drain finishes.
            throw error
        }
    }

    private func observeOriginalRTLLayout(
        input: UITextView, text: String, phase: String
    ) throws -> [String: Any] {
        input.layoutIfNeeded()
        XCTAssertEqual(input.effectiveUserInterfaceLayoutDirection, .rightToLeft,
                       "The real text row must inherit the host's RTL interface context.")
        XCTAssertEqual(input.textAlignment, .right,
                       "The original renderer must apply its RTL host alignment policy.")
        let firstCluster = try XCTUnwrap(text.first)
        let firstClusterUTF16 = String(firstCluster).utf16.count
        let afterFirstCluster = try XCTUnwrap(input.position(
            from: input.beginningOfDocument, offset: firstClusterUTF16))
        let leadingCaret = input.caretRect(for: input.beginningOfDocument)
        let followingCaret = input.caretRect(for: afterFirstCluster)
        XCTAssertTrue([leadingCaret.midX, followingCaret.midX, leadingCaret.height,
                       followingCaret.height, input.bounds.midX, input.bounds.width].allSatisfy { $0.isFinite })
        XCTAssertGreaterThan(leadingCaret.height, 0)
        XCTAssertGreaterThan(followingCaret.height, 0)
        XCTAssertGreaterThan(leadingCaret.midX, followingCaret.midX,
                             "The actual Hebrew-prefix caret must advance to the left.")
        XCTAssertGreaterThan(leadingCaret.midX, input.bounds.midX,
                             "The original paragraph must begin on the RTL side of its real input bounds.")
        // A populated paragraph uses UIKit's natural bidi resolution. The
        // original adapter writes explicit base direction only for empty rows.
        func coordinate(_ value: CGFloat) -> Any {
            if value.isFinite { return Double(value) }
            return String(describing: value) // Keep failure evidence JSON writable.
        }
        return ["phase": phase,
                "interfaceDirection": input.effectiveUserInterfaceLayoutDirection.rawValue,
                "textAlignment": input.textAlignment.rawValue,
                "reportedBaseWritingDirection": input.baseWritingDirection(
                    for: input.beginningOfDocument, in: .forward).rawValue,
                "firstClusterUTF16": firstClusterUTF16,
                "storageUTF16Length": input.text.utf16.count,
                "inputBoundsWidth": coordinate(input.bounds.width),
                "inputBoundsMidX": coordinate(input.bounds.midX),
                "leadingCaretMidX": coordinate(leadingCaret.midX),
                "followingCaretMidX": coordinate(followingCaret.midX),
                "leadingCaretHeight": coordinate(leadingCaret.height),
                "followingCaretHeight": coordinate(followingCaret.height)]
    }

    private enum JourneyFailure: Error { case deadline, hostError, wrongNativeProfile }

    private static func foregroundHostScene() -> UIWindowScene? {
        let candidates = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
            .filter { $0.activationState == .foregroundActive && $0.windows.contains { $0.isKeyWindow } }
        return candidates.count == 1 ? candidates[0] : nil
    }

    private func waitUntil(_ message: String, _ condition: @MainActor () throws -> Bool) async throws {
        for _ in 0..<400 {
            try Task.checkCancellation()
            if try condition() { return }
            try await Task.sleep(for: .milliseconds(50))
        }
        XCTFail(message)
        throw JourneyFailure.deadline
    }

    private static func row(in view: UIView, blockID: String) -> TextBlockContentView? {
        if let row = view as? TextBlockContentView, row.pinkhaMiniAppsBlockID == blockID { return row }
        for child in view.subviews {
            if let result = row(in: child, blockID: blockID) { return result }
        }
        return nil
    }

    private func retainScreenshot(window: UIWindow, name: String, directory: URL) throws {
        let image = UIGraphicsImageRenderer(bounds: window.bounds).image { context in
            window.layer.render(in: context.cgContext)
        }
        let attachment = XCTAttachment(image: image)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
        let data = try XCTUnwrap(image.pngData())
        let url = directory.appendingPathComponent(name + ".png")
        try data.write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
    }

    private func retainReceipt(directory: URL, stage: String, credentialService: String,
        accountID: String?, spaceID: String?, reference: UnifiedDocumentReference?,
        acknowledgements: [UnifiedAcknowledgement], hostErrors: [String],
        rtlObservations: [[String: Any]], error: (any Error)?) throws {
        var values: [String: Any] = ["schema": "pinkha-original-uikit-native-paragraph/1",
            "stage": stage, "fixtureDirectory": directory.path,
            "credentialServiceIdentifier": credentialService,
            "nativeSourceCommit": "d5279d963e2ae43d554956981fd7e484e19bdfe4",
            "singleOriginalOwner": true, "structuralKeyboardAccepted": false,
            "threeInstalledHostsAccepted": false, "hostErrorTypes": hostErrors,
            "rtlObservations": rtlObservations,
            "acknowledgementOperationIDs": acknowledgements.map { $0.operationID.uuidString.lowercased() },
            "nativeVersionIDs": acknowledgements.compactMap(\.nativeVersionID)]
        if let accountID { values["accountID"] = accountID }
        if let spaceID { values["spaceID"] = spaceID }
        if let reference {
            values["logicalDocumentID"] = reference.logicalID.uuidString.lowercased()
            values["nativeObjectID"] = reference.nativeObjectID
        }
        if let error { values["errorType"] = String(reflecting: type(of: error)) }
        let data = try JSONSerialization.data(withJSONObject: values, options: [.prettyPrinted, .sortedKeys])
        let url = directory.appendingPathComponent("original-ui-native-receipt.json")
        try data.write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
        attachment.name = "original-ui-native-receipt"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    /// Existing original-owner offline fixture configuration; real local native
    /// storage/signatures are used. This test makes no cross-peer network claim.
    private static let offlineNetworkID = "N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD"
    private static let offlineNodeConfiguration = """
    networkId: \(offlineNetworkID)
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
