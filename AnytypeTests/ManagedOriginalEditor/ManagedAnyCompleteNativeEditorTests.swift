#if PINKHA_MANAGED_ORIGINAL_EDITOR && DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
import Foundation
import UIKit
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK
@testable import PinkhaAnyOriginalEditor

/// One actual embedded-884 original UIKit journey. The separately compiled
/// synthetic admission does not change the six false native declarations.
/// This source is NOT_RUN until the owner admits the exact Apple artifact.
@MainActor
final class ManagedAnyCompleteNativeEditorTests: XCTestCase {
    func testActualOriginalCompleteBodyIMEAndProtectedOwnerReopen() async throws {
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previousKey = scene.windows.first(where: \.isKeyWindow)
        var window: UIWindow?
        var fixture: ManagedAnyCompleteNativeAcceptance?
        var mount: AnyManagedCompleteOriginalEditorMount?
        var saved: [AnyManagedCompleteEditorSaved] = []
        var hostErrors: [String] = [], unsupported: [String] = []
        var stage = "fresh-original-owner"
        defer { window?.isHidden = true; previousKey?.makeKeyAndVisible() }
        do {
            let actual = try await ManagedAnyCompleteNativeAcceptance.create()
            fixture = actual
            let seed = try XCTUnwrap(actual.seed)
            let host = AnyManagedOriginalEditorHost(
                onCloseRequested: { unsupported.append("unexpectedClose") },
                onUnsupportedAction: { unsupported.append($0) }, onMessage: { _ in },
                onOpenURL: { _ in unsupported.append("unexpectedURL") },
                onError: { hostErrors.append(String(reflecting: type(of: $0))) })
            try await actual.requirePublicMountRefusal(host: host)
            stage = "original-editor-mounted"
            let original = try await actual.openEditor(host: host, onSaved: { saved.append($0) })
            mount = original
            XCTAssertTrue(original.viewController is EditorPageController)
            XCTAssertEqual(original.reference, seed.reference)
            XCTAssertTrue(original.editableNativeBlockIDs.contains(seed.paragraphID))
            XCTAssertTrue(original.editableNativeBlockIDs.contains(seed.quoteID))
            let actualWindow = UIWindow(windowScene: scene)
            actualWindow.frame = scene.coordinateSpace.bounds
            let navigation = UINavigationController(rootViewController: original.viewController)
            navigation.view.semanticContentAttribute = .forceRightToLeft
            actualWindow.rootViewController = navigation; actualWindow.makeKeyAndVisible()
            window = actualWindow
            original.viewController.loadViewIfNeeded(); actualWindow.layoutIfNeeded()
            try await waitUntil("Original complete paragraph did not mount") {
                actualWindow.layoutIfNeeded()
                guard let row = Self.row(in: original.viewController.view, id: seed.paragraphID),
                      let expected = seed.read.editor.block(seed.paragraphID) else { return false }
                return row.window === actualWindow && row.textView.textView.bounds.width > 0 &&
                    Data(row.textView.textView.text.utf8) == Data(expected.rawText.utf8)
            }
            let firstState = try original.retainedState()
            let capabilities = try XCTUnwrap(firstState.nativeCapabilities)
            try ManagedAnyCompleteNativeAdmission.requireFalseDeclarations(capabilities.original)
            XCTAssertFalse(capabilities.runtimeQualified)
            XCTAssertFalse(capabilities.activated)
            XCTAssertNil(firstState.pendingRequest)
            XCTAssertTrue(saved.isEmpty)
            try screenshot(actualWindow, name: "original-complete-before-input", directory: actual.directory)

            stage = "actual-marked-uikit-input"
            let paragraphRow = try XCTUnwrap(Self.row(in: original.viewController.view, id: seed.paragraphID))
            let paragraphInput = paragraphRow.textView.textView
            XCTAssertTrue(paragraphInput.isEditable)
            XCTAssertTrue(paragraphInput.becomeFirstResponder())
            let initialParagraph = try XCTUnwrap(seed.read.editor.block(seed.paragraphID)).rawText
            let scalarRange = (initialParagraph as NSString).range(of: "😀")
            XCTAssertNotEqual(scalarRange.location, NSNotFound)
            XCTAssertEqual(scalarRange.length, 2)
            paragraphInput.selectedRange = scalarRange
            XCTAssertEqual(paragraphInput.selectedRange, scalarRange)
            paragraphInput.setMarkedText("文", selectedRange: NSRange(location: 1, length: 0))
            XCTAssertNotNil(paragraphInput.markedTextRange)
            // Only observe UIKit here. The test never invokes a captured-input
            // receiver, row queue, Store writer or manual journal observation.
            let marked = EditorCapturedTextInput.capture(contextID: seed.reference.nativeObjectID,
                blockID: seed.paragraphID, textView: paragraphInput)
            XCTAssertTrue(marked.isComposing)
            XCTAssertEqual(marked.selection, paragraphInput.selectedRange)
            for _ in 0..<6 { try await Task.sleep(for: .milliseconds(50)) }
            XCTAssertTrue(saved.isEmpty, "A real marked buffer cannot deliver a native saved callback")
            XCTAssertTrue(hostErrors.isEmpty)
            let whileMarked = try await actual.currentRead()
            XCTAssertEqual(try Self.stableWindow(whileMarked), try Self.stableWindow(seed.read))
            XCTAssertNil(original.pendingOperationID)

            stage = "actual-ime-commit-and-native-saved"
            // UITextInput commits its actual marked range. No synthetic
            // isComposing toggle or direct document mutation is used.
            paragraphInput.insertText("文")
            XCTAssertNil(paragraphInput.markedTextRange)
            let paragraphText = paragraphInput.text ?? ""
            let paragraphSelection = paragraphInput.selectedRange
            XCTAssertEqual(Data(paragraphText.utf8),
                Data((initialParagraph as NSString).replacingCharacters(in: scalarRange, with: "文").utf8))
            try await waitUntil("Original IME commit did not complete a verified native save") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return saved.count == 1 && original.pendingOperationID == nil &&
                    !original.hasUndispatchedDraft && !saved[0].hasUndispatchedInput
            }
            let paragraphSaved = saved[0]
            let paragraphWitness = try await actual.savedWitness(paragraphSaved)
            try assertSaved(paragraphSaved, witness: paragraphWitness, blockID: seed.paragraphID,
                            text: paragraphText, selection: paragraphSelection)
            _ = paragraphInput.resignFirstResponder()
            let afterParagraph = try await actual.currentRead()
            XCTAssertEqual(Data(try XCTUnwrap(afterParagraph.editor.block(seed.paragraphID)).rawText.utf8),
                           Data(paragraphText.utf8))
            assertEffect(seed.read, retainedIn: afterParagraph)

            stage = "original-quote-body-and-caret"
            try await waitUntil("Original native quote row did not mount") {
                actualWindow.layoutIfNeeded()
                guard let row = Self.row(in: original.viewController.view, id: seed.quoteID) else { return false }
                return row.window === actualWindow && row.textView.textView.bounds.width > 0
            }
            let quoteRow = try XCTUnwrap(Self.row(in: original.viewController.view, id: seed.quoteID))
            let quoteInput = quoteRow.textView.textView
            let originalQuote = try XCTUnwrap(afterParagraph.editor.block(seed.quoteID)).rawText
            XCTAssertEqual(Data(quoteInput.text.utf8), Data(originalQuote.utf8))
            XCTAssertTrue(quoteInput.isEditable)
            XCTAssertTrue(quoteInput.becomeFirstResponder())
            let quoteRange = NSRange(location: originalQuote.utf16.count, length: 0)
            quoteInput.selectedRange = quoteRange
            let suffix = " — גוף שמור"
            quoteInput.insertText(suffix)
            let quoteText = quoteInput.text ?? "", quoteSelection = quoteInput.selectedRange
            XCTAssertEqual(Data(quoteText.utf8), Data((originalQuote + suffix).utf8))
            XCTAssertEqual(quoteSelection, NSRange(location: quoteText.utf16.count, length: 0))
            try await waitUntil("Original quote body did not receive its verified native save") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return saved.count == 2 && original.pendingOperationID == nil &&
                    !original.hasUndispatchedDraft && !saved[1].hasUndispatchedInput
            }
            let quoteSaved = saved[1]
            let quoteWitness = try await actual.savedWitness(quoteSaved)
            try assertSaved(quoteSaved, witness: quoteWitness, blockID: seed.quoteID,
                            text: quoteText, selection: quoteSelection)
            _ = quoteInput.resignFirstResponder()
            XCTAssertNotEqual(paragraphSaved.operationID, quoteSaved.operationID)
            XCTAssertNotEqual(paragraphSaved.historicalChangeID, quoteSaved.historicalChangeID)
            let finalRead = try await actual.currentRead()
            assertEffect(seed.read, retainedIn: finalRead)
            XCTAssertEqual(finalRead.editor.blocks.map(\.id), seed.read.editor.blocks.map(\.id))
            for old in seed.read.editor.blocks {
                let current = try XCTUnwrap(finalRead.editor.block(old.id))
                for key in ["ID", "OriginID", "BirthCID", "StateWriter", "Type", "ParentID", "Position"] {
                    XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(old.original[key] ?? .null),
                                   try ManagedAnyCompleteNativeAcceptance.json(current.original[key] ?? .null))
                }
                if old.id != seed.paragraphID && old.id != seed.quoteID {
                    XCTAssertEqual(current.canonicalContent, old.canonicalContent)
                    XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(current.original),
                                   try ManagedAnyCompleteNativeAcceptance.json(old.original))
                }
            }
            let retained = try original.retainedState()
            XCTAssertNil(retained.pendingRequest)
            XCTAssertTrue(retained.drafts.isEmpty)
            XCTAssertEqual(retained.lastNativeObservation?.phase, .verifiedProvisional)
            XCTAssertEqual(retained.lastNativeObservation?.historicalChangeID, quoteSaved.historicalChangeID)
            try ManagedAnyCompleteNativeAdmission.requireFalseDeclarations(
                try XCTUnwrap(retained.nativeCapabilities).original)
            try await actual.verifyAssetsAndClosedPhase()
            XCTAssertTrue(hostErrors.isEmpty); XCTAssertTrue(unsupported.isEmpty)
            try screenshot(actualWindow, name: "original-complete-after-native-saves", directory: actual.directory)
            try ManagedAnyCompleteNativeAcceptance.writePrivate(
                try ManagedAnyCompleteNativeAcceptance.json(finalRead.native.original),
                to: actual.directory.appendingPathComponent("before-reopen-native-read.json"))

            stage = "same-protected-owner-reopen"
            try await original.close()
            XCTAssertFalse(original.isCurrent)
            try await actual.reopen()
            do { try await original.refresh(); XCTFail("Retired mount accepted a new generation"); throw JourneyFailure.retirement }
            catch AnyManagedCompleteEditorFailure.retired { }
            let reopened = try await actual.openEditor(host: host, onSaved: { saved.append($0) })
            mount = reopened
            let reopenedNavigation = UINavigationController(rootViewController: reopened.viewController)
            reopenedNavigation.view.semanticContentAttribute = .forceRightToLeft
            actualWindow.rootViewController = reopenedNavigation
            reopened.viewController.loadViewIfNeeded(); actualWindow.layoutIfNeeded()
            try await waitUntil("Original quote did not remount after protected-owner reopen") {
                actualWindow.layoutIfNeeded()
                guard let row = Self.row(in: reopened.viewController.view, id: seed.quoteID) else { return false }
                return Data(row.textView.textView.text.utf8) == Data(quoteText.utf8)
            }
            let reopenedRead = try await actual.currentRead()
            XCTAssertEqual(try Self.stableWindow(reopenedRead), try Self.stableWindow(finalRead))
            XCTAssertEqual(reopened.reference, seed.reference)
            XCTAssertEqual(actual.runtimeGenerations.count, 2)
            XCTAssertEqual(actual.ownerGenerations.count, 2)
            XCTAssertNotEqual(actual.runtimeGenerations[0], actual.runtimeGenerations[1])
            XCTAssertNotEqual(actual.ownerGenerations[0], actual.ownerGenerations[1])
            // Status only on both ACTUAL editor operation IDs: no new capture,
            // prepare, commit, local ACK, or new native mutation is requested.
            let firstReopened = try await actual.savedWitness(paragraphSaved)
            let secondReopened = try await actual.savedWitness(quoteSaved)
            XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(firstReopened.retained.request),
                           try ManagedAnyCompleteNativeAcceptance.json(paragraphWitness.retained.request))
            XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(secondReopened.retained.request),
                           try ManagedAnyCompleteNativeAcceptance.json(quoteWitness.retained.request))
            XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(firstReopened.retained.proposal ?? .null),
                           try ManagedAnyCompleteNativeAcceptance.json(paragraphWitness.retained.proposal ?? .null))
            XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(secondReopened.retained.proposal ?? .null),
                           try ManagedAnyCompleteNativeAcceptance.json(quoteWitness.retained.proposal ?? .null))
            XCTAssertEqual(saved.count, 2, "Reads/status/reopen cannot invent another saved callback")
            try await actual.verifyAssetsAndClosedPhase()
            try await actual.requirePublicMountRefusal(host: host)
            XCTAssertTrue(hostErrors.isEmpty); XCTAssertTrue(unsupported.isEmpty)
            try screenshot(actualWindow, name: "original-complete-protected-owner-reopened", directory: actual.directory)
            try await reopened.close(); mount = nil
            try await actual.stopAndRetain()
            guard let run = testRun, run.totalFailureCount == 0 else { throw JourneyFailure.assertions }
            stage = "passed-synthetic-only-retained"
            attach(try actual.receipt(stage: stage, passed: true, assertionCount: run.totalFailureCount,
                                     saved: saved, errorType: nil))
        } catch {
            // Forced retirement drains only this original presentation/runtime.
            // Unresolved inputs, native data, vault and protected journals stay.
            if let fixture {
                try? await fixture.stopAndRetain()
                if let receipt = try? fixture.receipt(stage: stage, passed: false,
                    assertionCount: testRun?.totalFailureCount ?? 0, saved: saved,
                    errorType: String(reflecting: type(of: error))) { attach(receipt) }
            }
            _ = mount // Retain the original failure context through drain.
            XCTFail("Original complete native journey failed at \(stage); private owner retained")
            throw JourneyFailure.failedRetained
        }
    }

    private func assertSaved(_ saved: AnyManagedCompleteEditorSaved,
        witness: ManagedAnyCompleteNativeSavedWitness, blockID: String, text: String, selection: NSRange
    ) throws {
        XCTAssertEqual(witness.observation.phase, .verifiedProvisional)
        XCTAssertNil(witness.observation.nativeFailure)
        XCTAssertNil(witness.observation.currentReadError)
        let proposal = try XCTUnwrap(witness.retained.proposal)
        let changeID = try ManagedAnyCompleteEvidence.requireRecordReadback(
            request: witness.retained.request, proposal: proposal, receipt: saved.nativeReceipt,
            read: saved.currentRead, reference: saved.reference)
        XCTAssertEqual(changeID, saved.historicalChangeID)
        XCTAssertEqual(witness.retained.operationID, saved.operationID)
        XCTAssertFalse(witness.retained.nativeObservations.isEmpty)
        let input = try XCTUnwrap(witness.retained.request["Request"])
        XCTAssertEqual(input["Action"]?.string, "edit")
        XCTAssertEqual(input["BlockID"]?.string, blockID)
        XCTAssertEqual(Data(try input.requireString("DraftText").utf8), Data(text.utf8))
        XCTAssertEqual(input["SelectionUTF16"]?.integer, Int64(selection.location))
        XCTAssertEqual(input["SelectionLengthUTF16"]?.integer, Int64(selection.length))
        XCTAssertEqual(Data(try XCTUnwrap(saved.currentRead.editor.block(blockID)).rawText.utf8), Data(text.utf8))
        XCTAssertFalse(saved.hasUndispatchedInput)
    }

    private func assertEffect(_ original: AnyTorahQuoteRead, retainedIn current: AnyTorahQuoteRead) {
        do {
            XCTAssertEqual(original.native.effects.count, 1)
            XCTAssertEqual(current.native.effects.count, 1)
            let before = try XCTUnwrap(original.native.effects.first)
            let after = try XCTUnwrap(current.native.effects.first)
            XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(before.original),
                           try ManagedAnyCompleteNativeAcceptance.json(after.original))
            XCTAssertEqual(before.sourceCaptureBytes, after.sourceCaptureBytes)
            XCTAssertEqual(Data(before.sourceSHA256.utf8), Data(after.sourceSHA256.utf8))
            XCTAssertEqual(before.quoteUTF8, after.quoteUTF8)
            XCTAssertEqual(before.changeID, after.changeID)
            XCTAssertEqual(before.finalBlockID, after.finalBlockID)
        } catch { XCTFail("Original quote/source effect did not remain exact") }
    }

    private static func stableWindow(_ read: AnyTorahQuoteRead) throws -> Data {
        var root = try XCTUnwrap(read.native.original.object)
        var editor = try XCTUnwrap(root["Editor"]?.object)
        XCTAssertNotNil(editor["LocalAddSeq"]?.integer)
        XCTAssertNotNil(editor["LocalApplySeq"]?.integer)
        editor.removeValue(forKey: "LocalAddSeq"); editor.removeValue(forKey: "LocalApplySeq")
        root["Editor"] = .object(editor)
        return try ManagedAnyCompleteNativeAcceptance.json(.object(root))
    }

    private func waitUntil(_ message: String, _ condition: @MainActor () throws -> Bool) async throws {
        for _ in 0..<400 {
            try Task.checkCancellation()
            if try condition() { return }
            try await Task.sleep(for: .milliseconds(50))
        }
        XCTFail(message); throw JourneyFailure.deadline
    }

    private static func row(in view: UIView, id: String) -> TextBlockContentView? {
        if let row = view as? TextBlockContentView, row.pinkhaMiniAppsBlockID == id { return row }
        for child in view.subviews { if let row = row(in: child, id: id) { return row } }
        return nil
    }

    private func screenshot(_ window: UIWindow, name: String, directory: URL) throws {
        let image = UIGraphicsImageRenderer(bounds: window.bounds).image { context in
            window.layer.render(in: context.cgContext)
        }
        let attachment = XCTAttachment(image: image); attachment.name = name
        attachment.lifetime = .keepAlways; add(attachment)
        try ManagedAnyCompleteNativeAcceptance.writePrivate(try XCTUnwrap(image.pngData()),
            to: directory.appendingPathComponent(name + ".png"))
    }

    private func attach(_ receipt: Data) {
        let attachment = XCTAttachment(data: receipt, uniformTypeIdentifier: "public.json")
        attachment.name = "original-complete-native-ui-public-receipt"
        attachment.lifetime = .keepAlways; add(attachment)
    }

    private enum JourneyFailure: Error { case hostError, deadline, retirement, assertions, failedRetained }
}
#endif
