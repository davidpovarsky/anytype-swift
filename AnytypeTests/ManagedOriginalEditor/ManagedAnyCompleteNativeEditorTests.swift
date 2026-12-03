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

    /// Uses only the actual original UITextInput key route and the original
    /// protected native fixture. All six declarations remain false. NOT_RUN
    /// until the matching artifact and the separate exact Debug action guard
    /// are admitted; local source checks cannot credit this journey.
    func testActualOriginalCompleteParagraphReturnAndBackspace() async throws {
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previousKey = scene.windows.first(where: \.isKeyWindow)
        var window: UIWindow?
        var fixture: ManagedAnyCompleteNativeAcceptance?
        var mount: AnyManagedCompleteOriginalEditorMount?
        var saved: [AnyManagedCompleteEditorSaved] = []
        var hostErrors: [String] = [], unsupported: [String] = []
        var stage = "keyboard-fresh-original-owner"
        defer { window?.isHidden = true; previousKey?.makeKeyAndVisible() }
        do {
            let actual = try await ManagedAnyCompleteNativeAcceptance.create()
            fixture = actual
            let seed = try XCTUnwrap(actual.seed)
            let host = AnyManagedOriginalEditorHost(onCloseRequested: { unsupported.append("unexpectedClose") },
                onUnsupportedAction: { unsupported.append($0) }, onMessage: { _ in },
                onOpenURL: { _ in unsupported.append("unexpectedURL") },
                onError: { hostErrors.append(String(reflecting: type(of: $0))) })
            try await actual.requirePublicMountRefusal(host: host)
            let original = try await actual.openEditor(host: host, onSaved: { saved.append($0) })
            mount = original
            XCTAssertTrue(original.viewController is EditorPageController)
            let actualWindow = UIWindow(windowScene: scene)
            actualWindow.frame = scene.coordinateSpace.bounds
            actualWindow.rootViewController = UINavigationController(rootViewController: original.viewController)
            actualWindow.makeKeyAndVisible(); window = actualWindow
            original.viewController.loadViewIfNeeded(); actualWindow.layoutIfNeeded()
            try await waitUntil("Original paragraph did not mount for Return") {
                actualWindow.layoutIfNeeded()
                guard let row = Self.row(in: original.viewController.view, id: seed.paragraphID) else { return false }
                return row.window === actualWindow && row.textView.textView.isEditable
            }
            let before = try await actual.currentRead()
            let paragraph = try XCTUnwrap(before.editor.block(seed.paragraphID))
            XCTAssertEqual(paragraph.type, "paragraph")
            XCTAssertTrue(paragraph.supportsPlainKeyboard)
            let bindingValue = try XCTUnwrap(before.editor.original["Bindings"])
            let bindings: [AnyJSON] = bindingValue == .null ? [] : try XCTUnwrap(bindingValue.array)
            for binding in bindings {
                let targetValue = try XCTUnwrap(binding["Targets"])
                let targets: [AnyJSON] = targetValue == .null ? [] : try XCTUnwrap(targetValue.array)
                XCTAssertFalse(targets.contains(.string(seed.paragraphID)),
                    "The actual fixture must expose an unbound paragraph; no bypass is permitted")
            }
            stage = "queued-body-before-return"
            let queuedRow = try XCTUnwrap(Self.row(in: original.viewController.view, id: seed.paragraphID))
            let queuedInput = queuedRow.textView.textView
            XCTAssertTrue(queuedInput.becomeFirstResponder())
            queuedInput.selectedRange = NSRange(location: paragraph.rawText.utf16.count, length: 0)
            let suffix = " — queued e\u{0301}"
            queuedInput.insertText(suffix)
            let bodyText = paragraph.rawText + suffix
            XCTAssertEqual(Data(queuedInput.text.utf8), Data(bodyText.utf8))
            let bodyState = try original.retainedState()
            XCTAssertEqual(bodyState.drafts.count, 1)
            let bodyCapture = try XCTUnwrap(bodyState.drafts.first)
            XCTAssertEqual(bodyCapture.action, .edit)
            XCTAssertEqual(Data(bodyCapture.text.utf8), Data(bodyText.utf8))
            XCTAssertFalse(bodyCapture.isComposing)
            XCTAssertNil(bodyState.pendingRequest)
            XCTAssertTrue(saved.isEmpty)
            // No await/yield between the real body callback and this real key:
            // mandatory ordering must preserve the first body's captured input.
            queuedInput.selectedRange = (bodyText as NSString).range(of: "😀")
            queuedInput.insertText("\n")
            let afterRefusedKey = try original.retainedState()
            XCTAssertEqual(afterRefusedKey.drafts.count, 1)
            let retainedBody = try XCTUnwrap(afterRefusedKey.drafts.first)
            XCTAssertEqual(retainedBody.revision, bodyCapture.revision)
            XCTAssertEqual(retainedBody.action, .edit)
            XCTAssertEqual(Data(retainedBody.nativeBlockID.utf8), Data(bodyCapture.nativeBlockID.utf8))
            XCTAssertEqual(Data(retainedBody.text.utf8), Data(bodyCapture.text.utf8))
            XCTAssertEqual(retainedBody.originalMarks, bodyCapture.originalMarks)
            XCTAssertEqual(retainedBody.selectionUTF16, bodyCapture.selectionUTF16)
            XCTAssertEqual(retainedBody.isComposing, bodyCapture.isComposing)
            XCTAssertEqual(try Self.stableWindow(retainedBody.base), try Self.stableWindow(bodyCapture.base))
            XCTAssertNil(afterRefusedKey.pendingRequest)
            XCTAssertTrue(saved.isEmpty)
            XCTAssertEqual(unsupported, ["completeKeyboard.requiresEligibleParagraph"])
            try await waitUntil("The original queued body did not save after the refused Return") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return saved.count == 1 && original.pendingOperationID == nil && !original.hasUndispatchedDraft
            }
            let bodySaved = saved[0]
            let bodyWitness = try await actual.savedWitness(bodySaved)
            try assertSaved(bodySaved, witness: bodyWitness, blockID: seed.paragraphID,
                text: bodyText, selection: bodyCapture.selectionUTF16)
            XCTAssertEqual(bodyWitness.retained.request["Request"]?["ExpectedProjectionSHA256"]?.string,
                bodyCapture.base.editor.projectionSHA256)
            XCTAssertEqual(Data(try XCTUnwrap(bodyWitness.retained.request["Request"]).requireString("RawText").utf8),
                Data(paragraph.rawText.utf8))
            // A later mutation could succeed even with failedWrite latched.
            // This original exclusive read is the direct regression boundary.
            let exclusiveBody = try await original.retainedStateThroughExclusiveNativeAcceptanceRead()
            XCTAssertNil(exclusiveBody.pendingRequest); XCTAssertTrue(exclusiveBody.drafts.isEmpty)
            XCTAssertEqual(exclusiveBody.lastNativeObservation?.historicalChangeID, bodySaved.historicalChangeID)
            let keyboardRead = try XCTUnwrap(exclusiveBody.currentRead)
            let keyboardParagraph = try XCTUnwrap(keyboardRead.editor.block(seed.paragraphID))
            XCTAssertEqual(Data(keyboardParagraph.rawText.utf8), Data(bodyText.utf8))
            XCTAssertEqual(saved.count, 1, "The refusal and exclusive read do not fabricate another save")

            let row = try XCTUnwrap(Self.row(in: original.viewController.view, id: seed.paragraphID))
            let input = row.textView.textView
            XCTAssertTrue(input.becomeFirstResponder())
            let selection = (keyboardParagraph.rawText as NSString).range(of: "😀")
            XCTAssertNotEqual(selection.location, NSNotFound)
            XCTAssertEqual(selection.length, 2)
            input.selectedRange = selection
            stage = "actual-captured-paragraph-return"
            input.insertText("\n")
            XCTAssertEqual(Data(input.text.utf8), Data(keyboardParagraph.rawText.utf8),
                "The original UIKit buffer is not a local split or native ACK")
            let queued = try original.retainedState()
            let firstCapture = try XCTUnwrap(queued.drafts.first)
            XCTAssertEqual(firstCapture.action, .returnKey)
            XCTAssertEqual(firstCapture.selectionUTF16, selection)
            XCTAssertEqual(Data(firstCapture.text.utf8), Data(keyboardParagraph.rawText.utf8))
            // A second real key and actual defocus cannot replace the retained
            // first intent or recapture its pre-split buffer as a body edit.
            input.insertText("\n")
            _ = input.resignFirstResponder()
            let stillQueued = try original.retainedState()
            XCTAssertEqual(stillQueued.drafts.count, 1)
            XCTAssertEqual(stillQueued.drafts.first?.revision, firstCapture.revision)
            XCTAssertEqual(stillQueued.drafts.first?.action, .returnKey)
            XCTAssertEqual(unsupported, ["completeKeyboard.requiresEligibleParagraph", "completeBodyWrite.keyboardRowNotReady"])
            try await waitUntil("Captured Return did not produce a verified native save") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return saved.count == 2 && original.pendingOperationID == nil && !original.hasUndispatchedDraft
            }
            let splitSaved = saved[1]
            let splitWitness = try await actual.savedWitness(splitSaved)
            try assertKeyboardSaved(splitSaved, witness: splitWitness, action: "return")
            let splitRequest = try XCTUnwrap(splitWitness.retained.request["Request"])
            XCTAssertEqual(splitRequest["SelectionUTF16"]?.integer, Int64(selection.location))
            XCTAssertEqual(splitRequest["SelectionLengthUTF16"]?.integer, Int64(selection.length))
            XCTAssertEqual(Data(try splitRequest.requireString("DraftText").utf8), Data(keyboardParagraph.rawText.utf8))
            let bornID = try XCTUnwrap(splitWitness.observation.focusID)
            XCTAssertNotEqual(Data(bornID.utf8), Data(seed.paragraphID.utf8))
            let splitProposal = try XCTUnwrap(splitWitness.retained.proposal)
            XCTAssertEqual(splitProposal["FocusBirth"]?.integer, 0)
            XCTAssertEqual(splitProposal["FocusUTF16"]?.integer, 0)
            let nativeIDs = try XCTUnwrap(splitSaved.nativeReceipt["Record"]?["NativeRecordIDs"]?.array)
            XCTAssertGreaterThan(nativeIDs.count, 1)
            XCTAssertEqual(nativeIDs.dropFirst().first?.string, bornID,
                "Only the actual signed native birth record supplies the new row ID")
            let full = keyboardParagraph.rawText as NSString
            let expectedLeft = full.substring(to: selection.location)
            let expectedRight = full.substring(from: selection.location + selection.length)
            XCTAssertEqual(Data(try XCTUnwrap(splitSaved.currentRead.editor.block(seed.paragraphID)).rawText.utf8),
                           Data(expectedLeft.utf8))
            XCTAssertEqual(Data(try XCTUnwrap(splitSaved.currentRead.editor.block(bornID)).rawText.utf8),
                           Data(expectedRight.utf8))
            assertEffect(before, retainedIn: splitSaved.currentRead)
            try await waitUntil("Actual native birth did not receive the original cursor focus") {
                actualWindow.layoutIfNeeded()
                guard let born = Self.row(in: original.viewController.view, id: bornID) else { return false }
                return born.textView.textView.isFirstResponder && born.textView.textView.isEditable &&
                    born.textView.textView.selectedRange == NSRange(location: 0, length: 0)
            }
            let born = try XCTUnwrap(Self.row(in: original.viewController.view, id: bornID))
            stage = "actual-captured-paragraph-backspace"
            born.textView.textView.deleteBackward()
            let merging = try original.retainedState()
            XCTAssertEqual(merging.drafts.count, 1)
            XCTAssertEqual(merging.drafts.first?.action, .backspace)
            XCTAssertEqual(merging.drafts.first?.selectionUTF16, NSRange(location: 0, length: 0))
            try await waitUntil("Captured Backspace did not produce a verified native merge") {
                if !hostErrors.isEmpty { throw JourneyFailure.hostError }
                return saved.count == 3 && original.pendingOperationID == nil && !original.hasUndispatchedDraft
            }
            let mergedSaved = saved[2]
            let mergedWitness = try await actual.savedWitness(mergedSaved)
            try assertKeyboardSaved(mergedSaved, witness: mergedWitness, action: "backspace")
            let mergeRequest = try XCTUnwrap(mergedWitness.retained.request["Request"])
            XCTAssertEqual(mergeRequest["BlockID"]?.string, bornID)
            XCTAssertEqual(mergeRequest["PreviousID"]?.string, seed.paragraphID)
            XCTAssertEqual(Data(try mergeRequest.requireString("PreviousRawText").utf8), Data(expectedLeft.utf8))
            XCTAssertEqual(Data(try mergeRequest.requireString("PreviousDraftText").utf8), Data(expectedLeft.utf8))
            XCTAssertEqual(mergedWitness.observation.focusID, seed.paragraphID)
            XCTAssertEqual(mergedWitness.observation.focusUTF16, expectedLeft.utf16.count)
            XCTAssertNil(mergedSaved.currentRead.editor.block(bornID))
            XCTAssertEqual(Data(try XCTUnwrap(mergedSaved.currentRead.editor.block(seed.paragraphID)).rawText.utf8),
                           Data((expectedLeft + expectedRight).utf8))
            XCTAssertNotEqual(splitSaved.operationID, mergedSaved.operationID)
            XCTAssertNotEqual(splitSaved.historicalChangeID, mergedSaved.historicalChangeID)
            try await waitUntil("Original cursor did not return to the actual previous paragraph") {
                actualWindow.layoutIfNeeded()
                guard let previous = Self.row(in: original.viewController.view, id: seed.paragraphID) else { return false }
                return previous.textView.textView.isFirstResponder &&
                    previous.textView.textView.selectedRange == NSRange(location: expectedLeft.utf16.count, length: 0)
            }
            let finalRead = try await actual.currentRead()
            assertEffect(before, retainedIn: finalRead)
            for old in before.editor.blocks where old.id != seed.paragraphID {
                let retained = try XCTUnwrap(finalRead.editor.block(old.id))
                XCTAssertEqual(retained.canonicalContent, old.canonicalContent)
                XCTAssertEqual(try ManagedAnyCompleteNativeAcceptance.json(retained.original),
                               try ManagedAnyCompleteNativeAcceptance.json(old.original))
            }
            let finalState = try await original.retainedStateThroughExclusiveNativeAcceptanceRead()
            XCTAssertNil(finalState.pendingRequest); XCTAssertTrue(finalState.drafts.isEmpty)
            try ManagedAnyCompleteNativeAdmission.requireFalseDeclarations(
                try XCTUnwrap(finalState.nativeCapabilities).original)
            try await actual.verifyAssetsAndClosedPhase()
            try await actual.requirePublicMountRefusal(host: host)
            XCTAssertTrue(hostErrors.isEmpty)
            XCTAssertEqual(unsupported, ["completeKeyboard.requiresEligibleParagraph", "completeBodyWrite.keyboardRowNotReady"])
            try screenshot(actualWindow, name: "original-complete-native-keyboard", directory: actual.directory)
            try await original.close(); mount = nil
            try await actual.stopAndRetain()
            guard let run = testRun, run.totalFailureCount == 0 else { throw JourneyFailure.assertions }
            stage = "keyboard-passed-synthetic-only-retained"
            attach(try actual.receipt(stage: stage, passed: true, assertionCount: run.totalFailureCount,
                                     saved: saved, errorType: nil))
        } catch {
            if let fixture {
                try? await fixture.stopAndRetain()
                if let receipt = try? fixture.receipt(stage: stage, passed: false,
                    assertionCount: testRun?.totalFailureCount ?? 0, saved: saved,
                    errorType: String(reflecting: type(of: error))) { attach(receipt) }
            }
            _ = mount
            XCTFail("Original complete keyboard journey failed at \(stage); private owner retained")
            throw JourneyFailure.failedRetained
        }
    }

    private func assertKeyboardSaved(_ saved: AnyManagedCompleteEditorSaved,
        witness: ManagedAnyCompleteNativeSavedWitness, action: String
    ) throws {
        XCTAssertEqual(witness.observation.phase, .verifiedProvisional)
        XCTAssertNil(witness.observation.nativeFailure)
        XCTAssertNil(witness.observation.currentReadError)
        let proposal = try XCTUnwrap(witness.retained.proposal)
        let changeID = try ManagedAnyCompleteEvidence.requireRecordReadback(
            request: witness.retained.request, proposal: proposal, receipt: saved.nativeReceipt,
            read: saved.currentRead, reference: saved.reference, focusID: witness.observation.focusID)
        XCTAssertEqual(changeID, saved.historicalChangeID)
        XCTAssertEqual(witness.retained.operationID, saved.operationID)
        XCTAssertEqual(witness.retained.request["Request"]?["Action"]?.string, action)
        XCTAssertFalse(witness.retained.nativeObservations.isEmpty)
        XCTAssertFalse(saved.hasUndispatchedInput)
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
