import CryptoKit
import PDFKit
import XCTest

/// Runs against the original Anytype app and the original disposable source fixture.
/// These selectors require the original UI27 controller's authoring lane and its
/// authentic source preparation. No fixture, storage service, owner or startup binding is mocked.
/// Tests are NOT_RUN until the controller runs the exact integrated app candidate.
/// The original UI27 controller admits the disposable Debug bundle io.anytype.app.
/// These tests do not change or qualify the separate signed TestFlight bundle.
@MainActor
final class PinkhaAuthoringAcceptanceUITests: XCTestCase {
    private struct Fixture: Decodable {
        let spaceId: String
        let universalDocuments: [String: String]
        let manySourcesDocument: String
    }

    private let app = XCUIApplication(bundleIdentifier: "io.anytype.app")
    private let bodyPrefix = "pinkha.stage1.body."
    private var fixture: Fixture!

    override func setUpWithError() throws {
        continueAfterFailure = false
        let env = ProcessInfo.processInfo.environment
        try require(env["PINKHA_NATIVE_UI_DISPOSABLE"] == "1", "An original disposable native fixture is required")
        try require(env["PINKHA_UI27_APP_LANGUAGE"] == "en", "These selectors prove English controls with mixed-language content")
        fixture = try JSONDecoder().decode(Fixture.self, from: Data(try XCTUnwrap(env["PINKHA_NATIVE_UI_FIXTURE_JSON"]).utf8))
        try require(!fixture.spaceId.isEmpty && !fixture.manySourcesDocument.isEmpty, "Native fixture identity is missing")
        try require(fixture.universalDocuments["page"] != fixture.manySourcesDocument,
                    "The original source fixture must be distinct from the blank Page")
        app.launchEnvironment["PINKHA_STAGE1_ACCEPTANCE"] = "1"
        app.launchEnvironment["PINKHA_ACCEPTANCE_DOCUMENT_KIND"] = "pinkha"
        app.launchEnvironment["PINKHA_UI27_ROUTE_OBSERVATION"] = "1"
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
    }

    override func tearDownWithError() throws {
        attachEvidence("authoring-final-state")
    }

    func testBasketAndAnchoredQuestionSurviveColdRelaunch() throws {
        try launchSourceDocument()
        let anchorText = "Study anchor " + UUID().uuidString
        let anchorID = try createBody(anchorText)
        try openTool("research")
        try tap("pinkha-research-add")
        try tap("pinkha-research-collect")
        let choice = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "pinkha-research-source-choice-", "Genesis 1:1"
        )).firstMatch
        try require(choice.waitForExistence(timeout: 30) && choice.isHittable, "The original canonical fixture source is missing")
        choice.tap()
        try require(choice.waitForNonExistence(timeout: 30), "Source collection did not acknowledge its native save")
        let source = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "pinkha-source-basket-", "Genesis 1:1"
        ))
        try require(source.firstMatch.waitForExistence(timeout: 30) && source.count == 1,
                    "The canonical source must have exactly one collected native basket identity")
        let sourceID = source.firstMatch.identifier

        try tap("pinkha-research-add")
        try tap("pinkha-research-new-question")
        let questionText = "צריך עיון — native question " + UUID().uuidString
        let editor = app.textViews["pinkha-question-text"]
        try require(editor.waitForExistence(timeout: 20) && editor.isHittable, "The real question editor did not open")
        editor.tap(); editor.typeText(questionText)
        try tap("pinkha-question-save")
        try require(editor.waitForNonExistence(timeout: 30), "The question save did not acknowledge its native metadata")
        let question = questionRows(questionText)
        try require(question.firstMatch.waitForExistence(timeout: 30) && question.count == 1,
                    "One confirmed question must have one stable native metadata identity")
        let questionID = question.firstMatch.identifier
        try require(question.firstMatch.value as? String == "Open", "The newly saved question is not open")
        try tap("pinkha-research-include-resolved")
        try questionAction(questionID, label: "Resolve")
        try expectValue(questionID, "Resolved")
        try questionAction(questionID, label: "Reopen")
        try expectValue(questionID, "Open")
        attachEvidence("authoring-basket-question-reopened-state")

        try tap(questionID)
        try requireCurrentDocument()
        try requireBody(anchorID, text: anchorText, hittable: true)
        attachEvidence("authoring-question-original-block-navigation")

        try launchSourceDocument()
        try requireBody(anchorID, text: anchorText)
        try openTool("research")
        try require(element(sourceID).waitForExistence(timeout: 30), "Cold relaunch lost the collected source identity")
        try tap("pinkha-study-tab-1")
        try require(element(questionID).waitForExistence(timeout: 30), "Cold relaunch lost the question identity")
        try require(questionRows(questionText).count == 1, "Cold relaunch duplicated the saved question")
        try expectValue(questionID, "Open")
        attachEvidence("authoring-native-basket-question-cold-reopen")
        try tap(questionID)
        try requireCurrentDocument()
        try requireBody(anchorID, text: anchorText, hittable: true)
    }

    func testReferenceRecognitionDisplaysOnlySelectionAndCancelsConsent() throws {
        try launchSourceDocument()
        let privateText = "Unpublished native draft " + UUID().uuidString
        let privateID = try createBody(privateText)
        let excerptText = "Genesis"
        let excerptID = try createBody(excerptText)
        body(excerptID).doubleTap()
        // Use the original UITextView selection gesture; do not inject a range.
        try openTool("references")
        let excerpt = app.staticTexts.matching(NSPredicate(format: "label == %@", excerptText)).firstMatch
        try require(excerpt.waitForExistence(timeout: 30) && excerpt.isHittable,
                    "The References sheet did not display the actual selected word")
        let privateLabels = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", privateText))
        try require(privateLabels.allElementsBoundByIndex.allSatisfy { !$0.isHittable },
                    "A neighboring unpublished paragraph leaked into the selected excerpt display")
        try tap("pinkha.recognition.discover")
        let consent = app.staticTexts["Send the selected excerpt to Sefaria?"]
        let send = app.buttons["Send this excerpt"]
        try require(consent.waitForExistence(timeout: 20) && send.waitForExistence(timeout: 20)
                    && send.isHittable && send.isEnabled,
                    "Recognition did not require the original explicit external-service consent")
        attachEvidence("authoring-recognition-excerpt-consent")
        try tapLabel("Cancel")
        try require(send.waitForNonExistence(timeout: 20), "The original consent dialog did not cancel")
        let candidates = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@", "pinkha.recognition.candidate."
        ))
        try require(candidates.count == 0, "Cancelling consent must not display a recognized candidate")
        try require(app.buttons["pinkha.recognition.discover"].isEnabled,
                    "Cancelling consent left the original recognition control busy")
        attachEvidence("authoring-recognition-cancelled")
        try closeTool("pinkha.recognition.close")
        try requireBody(privateID, text: privateText)
        try requireBody(excerptID, text: excerptText)
        try launchSourceDocument()
        try requireBody(privateID, text: privateText)
        try requireBody(excerptID, text: excerptText)
        attachEvidence("authoring-recognition-cancelled-cold-reopen")
        // This proves the real selection/consent/cancel UI and original block persistence.
        // Live API traffic, candidate confirmation and native link receipts are separate gates.
    }

    func testFootnoteNavigationAndNativeUndo() throws {
        try launchSourceDocument()
        let anchorText = "Footnote reference " + UUID().uuidString
        let anchorID = try createBody(anchorText)
        let anchor = body(anchorID)
        anchor.doubleTap()
        // Selection is made by the original UITextView gesture; no range injection.
        try openTool("footnotes")
        let noteText = "הערת שוליים שָׁלוֹם — Native note " + UUID().uuidString
        let editor = app.textViews["pinkha.footnotes.body"]
        try require(editor.waitForExistence(timeout: 20) && editor.isHittable, "The native footnote form is missing")
        editor.tap(); editor.typeText(noteText)
        try tap("pinkha.footnotes.create")
        let displayedNote = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", noteText)).firstMatch
        try require(displayedNote.waitForExistence(timeout: 40), "The native note was not saved and projected")
        let noteIDs = footnoteIdentities()
        try require(noteIDs.count == 1, "This disposable test requires exactly one native footnote anchor")
        let noteID = try XCTUnwrap(noteIDs.first)
        attachEvidence("authoring-footnote-confirmed-original-anchor")
        try tapLabel("Return to reference")
        try requireCurrentDocument()
        try requireBody(anchorID, text: anchorText, hittable: true)

        try openTool("footnotes", selecting: anchorID)
        try require(element(noteID).waitForExistence(timeout: 30), "Reopening changed the native footnote anchor")
        try tapLabel("Edit in document")
        try requireCurrentDocument()
        let notes = bodyRows(noteText)
        try require(notes.firstMatch.waitForExistence(timeout: 30) && notes.count == 1,
                    "The footnote must open exactly one original note body")
        let noteBodyID = notes.firstMatch.identifier
        try require(noteBodyID != anchorID && notes.firstMatch.isHittable, "The footnote route did not reach its separate native block")
        attachEvidence("authoring-footnote-native-body-navigation")

        // The original history records semantic anchoring and note creation as
        // separate actions. Only undo the last block creation; do not claim an
        // atomic multi-operation footnote write or rewrite the original text.
        try performHistoryAction("editor-undo")
        try require(body(noteBodyID).waitForNonExistence(timeout: 30), "Native Undo did not remove the created note body")
        try requireBody(anchorID, text: anchorText)
        attachEvidence("authoring-footnote-native-undo")
        try performHistoryAction("editor-redo")
        try requireBody(noteBodyID, text: noteText)
        try requireBody(anchorID, text: anchorText)

        try launchSourceDocument()
        try openTool("footnotes", selecting: anchorID)
        try require(element(noteID).waitForExistence(timeout: 30), "Cold relaunch lost the redone footnote anchor")
        try require(displayedNote.waitForExistence(timeout: 30), "Cold relaunch changed the note's mixed-language text")
        try tapLabel("Edit in document")
        try requireCurrentDocument()
        try requireBody(noteBodyID, text: noteText, hittable: true)
        try requireBody(anchorID, text: anchorText)
        attachEvidence("authoring-footnote-redone-cold-reopen")
    }

    /// A word with a footnote opens its note without focusing the row. The board must
    /// still attach a new question to that row, not to the note and not to nothing.
    func testQuestionAfterFootnoteTapKeepsItsRow() throws {
        try launchSourceDocument()
        let anchorText = "Footnote question " + UUID().uuidString
        let anchorID = try createBody(anchorText)
        // Empty rows push the note off the first screen, so the row and its note are never
        // visible together and returning from the question has to scroll back.
        body(anchorID).typeText(String(repeating: "\n", count: 40))
        for _ in 0..<12 where !body(anchorID).isHittable { app.swipeDown() }
        // A row that stops right under the navigation bar does not get the double tap.
        for _ in 0..<4 where body(anchorID).frame.minY < 200 {
            let middle = app.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.35))
            middle.press(forDuration: 0.1, thenDragTo: middle.withOffset(CGVector(dx: 0, dy: 160)))
        }
        body(anchorID).doubleTap()
        try openTool("footnotes")
        let editor = app.textViews["pinkha.footnotes.body"]
        try require(editor.waitForExistence(timeout: 20) && editor.isHittable, "The native footnote form is missing")
        let noteText = "Note " + UUID().uuidString
        editor.tap(); editor.typeText(noteText)
        try tap("pinkha.footnotes.create")
        let displayedNote = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", noteText)).firstMatch
        try require(displayedNote.waitForExistence(timeout: 40), "The native note was not saved")

        // A cold start leaves no focused or selected row behind.
        try launchSourceDocument()
        try waitHittable(body(anchorID), "The marked row is not reachable")
        try require(!bodyRows(noteText).firstMatch.isHittable, "The note is already visible, so opening it proves nothing")
        body(anchorID).tap()
        try waitHittable(bodyRows(noteText).firstMatch, "Tapping the marked word did not open its note")
        try require(!body(anchorID).isHittable, "The marked row is still visible, so returning to it proves nothing")
        let focused = app.textViews.matching(NSPredicate(format: "label CONTAINS %@", "first-responder-true"))
        try require(focused.count == 0, "The tap focused a row, so this run does not test the reported case")

        try openTool("research")
        // The board's own identifier hides the ones of its header, so its menu is found by label.
        for label in ["Add to study board", "New question"] {
            let control = app.descendants(matching: .any).matching(NSPredicate(
                format: "label == %@ AND elementType IN %@", label,
                [XCUIElement.ElementType.button.rawValue, XCUIElement.ElementType.menuItem.rawValue])).firstMatch
            try waitHittable(control, "The study board does not offer: " + label)
            try require(control.isEnabled, "Disabled, so the row was not kept: " + label)
            control.tap()
        }
        let question = app.textViews["pinkha-question-text"]
        try require(question.waitForExistence(timeout: 20) && question.isHittable, "The question editor did not open")
        let questionText = "Question " + UUID().uuidString
        question.tap(); question.typeText(questionText)
        try tap("pinkha-question-save")
        let saved = questionRows(questionText)
        try require(saved.firstMatch.waitForExistence(timeout: 30) && saved.count == 1, "The question was not saved once")
        attachEvidence("authoring-question-after-footnote-tap")
        try tap(saved.firstMatch.identifier)
        try requireCurrentDocument()
        try requireBody(anchorID, text: anchorText, hittable: true)
    }

    /// A separate successor selector; the original six-test authoring lane is
    /// unchanged. Requires the actual app with the original host bridge wired.
    func testFootnoteNavigatorBodyReferenceCloseAndColdRelaunch() throws {
        try launchSourceDocument()
        let anchorText = "Navigator reference " + UUID().uuidString
        let anchorID = try createBody(anchorText)
        body(anchorID).doubleTap()
        try openTool("footnotes")
        let noteText = "שָׁלוֹם — Navigator note " + UUID().uuidString
        let editor = app.textViews["pinkha.footnotes.body"]
        try require(editor.waitForExistence(timeout: 20) && editor.isHittable,
                    "The original note creation form is missing")
        editor.tap(); editor.typeText(noteText)
        try tap("pinkha.footnotes.create")
        let displayed = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", noteText))
        try require(displayed.firstMatch.waitForExistence(timeout: 40),
                    "The original native save did not project the new note")
        let prefix = "pinkha.footnotes.note."
        let originalRows = app.descendants(matching: .any)
            .matching(NSPredicate(format: "identifier BEGINSWITH %@", prefix))
            .allElementsBoundByIndex.filter {
                $0.label.contains(noteText)
                    || $0.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", noteText)).firstMatch.exists
            }
        let identities = Set(originalRows.map(\.identifier))
        try require(identities.count == 1, "The saved note must expose one original canonical anchor")
        let originalID = try XCTUnwrap(identities.first)
        let anchorUUID = String(originalID.dropFirst(prefix.count))
        try require(UUID(uuidString: anchorUUID)?.uuidString == anchorUUID,
                    "The original anchor identifier is not canonical")
        let rowID = "pinkha-footnote-navigator-row-" + anchorUUID
        let bar = app.buttons["pinkha-footnote-navigator-close"]
        try closeTool("pinkha.footnotes.close")

        try openTool("footnoteNavigator")
        try tap(rowID)
        try require(element("pinkha-footnote-navigator-detail").waitForExistence(timeout: 30),
                    "The new entry did not present the selected original note")
        attachEvidence("authoring-footnote-navigator-original-row")
        try tap("pinkha-footnote-navigator-open-body-0")
        try require(bar.waitForNonExistence(timeout: 30), "Body navigation did not dismiss its actual sheet")
        try requireCurrentDocument()
        let bodies = bodyRows(noteText)
        try require(bodies.firstMatch.waitForExistence(timeout: 30) && bodies.count == 1 && bodies.firstMatch.isHittable,
                    "The navigator did not reveal the one original native note body")
        let noteBodyID = bodies.firstMatch.identifier
        try require(noteBodyID != anchorID, "The note body was replaced by its reference block")
        try requireBody(anchorID, text: anchorText)
        attachEvidence("authoring-footnote-navigator-body-handoff")

        try openTool("footnoteNavigator")
        try tap(rowID)
        try tap("pinkha-footnote-navigator-open-reference")
        try require(bar.waitForNonExistence(timeout: 30), "Reference navigation did not dismiss its actual sheet")
        try requireCurrentDocument()
        try requireBody(anchorID, text: anchorText, hittable: true)
        try requireBody(noteBodyID, text: noteText)
        attachEvidence("authoring-footnote-navigator-reference-handoff")

        try openTool("footnoteNavigator")
        try tap(rowID)
        try tap("pinkha-footnote-navigator-close")
        try require(bar.waitForNonExistence(timeout: 20), "Explicit Close did not retire the navigator sheet")
        try requireCurrentDocument()
        try openTool("footnoteNavigator")
        try require(element("pinkha-footnote-navigator-select-prompt").waitForExistence(timeout: 30)
                    && !element("pinkha-footnote-navigator-detail").exists,
                    "Reopening retained the closed session's selection")
        try tap(rowID)
        try tap("pinkha-footnote-navigator-close")
        try require(bar.waitForNonExistence(timeout: 20), "The replacement navigator did not close")
        try requireCurrentDocument()

        try launchSourceDocument()
        try requireBody(anchorID, text: anchorText)
        try requireBody(noteBodyID, text: noteText)
        try openTool("footnoteNavigator")
        try tap(rowID)
        try tap("pinkha-footnote-navigator-open-body-0")
        try require(bar.waitForNonExistence(timeout: 30), "Cold-reopened body navigation did not finish dismissal")
        try requireCurrentDocument()
        try requireBody(noteBodyID, text: noteText, hittable: true)
        try requireBody(anchorID, text: anchorText)
        attachEvidence("authoring-footnote-navigator-cold-original-identities")
    }

    func testOriginalQuickCaptureDraftSurvivesColdRelaunch() throws {
        try launchSourceDocument()
        try openTool("quickIdeas")
        try tap("pinkha.capture.openNative")
        let draftRoute = try visibleOriginalEditor(excluding: fixture.manySourcesDocument)
        let draftText = "קושיה מהירה — original draft " + UUID().uuidString
        let draftBodyID = try createBody(draftText, inCapture: true)
        attachEvidence("authoring-original-capture-draft")
        try dismissCapture(editor: draftRoute)
        try tap("pinkha.capture.openNative")
        try require(try visibleOriginalEditor(excluding: fixture.manySourcesDocument).identifier == draftRoute.identifier,
                    "Reopening capture created a replacement native draft")
        try requireBody(draftBodyID, text: draftText, hittable: true)
        try dismissCapture(editor: draftRoute)
        try closeTool("pinkha.capture.close")

        try launchSourceDocument()
        try openTool("quickIdeas")
        try tap("pinkha.capture.openNative")
        let restored = try visibleOriginalEditor(excluding: fixture.manySourcesDocument)
        try require(restored.identifier == draftRoute.identifier, "Cold relaunch replaced the original saved draft identity")
        try requireBody(draftBodyID, text: draftText, hittable: true)
        attachEvidence("authoring-original-capture-cold-reopen")
        try dismissCapture(editor: restored)
        // Native publication/classification is a separate gate: the original send
        // control currently has no stable accessible label or identifier.
    }

    func testNativeExportFilesAndShareControls() throws {
        try launchSourceDocument()
        let container = try controllerBoundAppContainer()
        let marker = "NativeExport" + UUID().uuidString.replacingOccurrences(of: "-", with: "")
        let original = "שָׁלוֹם ובְּרָכָה — " + marker + " — Hebrew / English"
        let originalID = try createBody(original)
        for format in ["docx", "pdf"] {
            let previous = try exportedFiles(in: container, suffix: format)
            try openTool("export")
            try tap("pinkha.authoring.export." + format)
            let share = app.buttons["Save or share"]
            try require(share.waitForExistence(timeout: 60) && share.isHittable,
                        "Export did not produce the original share control for " + format)
            let created = try exportedFiles(in: container, suffix: format).subtracting(previous)
            try require(created.count == 1, "One export gesture must produce exactly one new real file")
            let url = try XCTUnwrap(created.first)
            let data = try Data(contentsOf: url)
            try require(data.count > 128, "The native export file is empty or truncated")
            if format == "pdf" {
                let pdf = try XCTUnwrap(PDFDocument(data: data), "The actual native PDF is unreadable")
                try require(pdf.pageCount > 0 && (pdf.string ?? "").contains(marker),
                            "The native PDF lost the exact user-typed Latin marker")
            } else {
                try require(Array(data.prefix(4)) == [0x50, 0x4b, 0x03, 0x04], "The actual DOCX is not a ZIP package")
                // Validate real package entry names without adding a second ZIP
                // codec or dependency to the UI target. Full OpenXML/footnote
                // validation belongs to the existing original export suite.
                for part in ["[Content_Types].xml", "word/document.xml", "_rels/.rels"] {
                    try require(data.range(of: Data(part.utf8)) != nil, "The native DOCX package is missing " + part)
                }
            }
            let attachment = XCTAttachment(data: data, uniformTypeIdentifier:
                format == "pdf" ? "com.adobe.pdf" : "org.openxmlformats.wordprocessingml.document")
            attachment.name = "native-authoring-" + marker + "." + format
            attachment.lifetime = .keepAlways
            add(attachment)
            let digest = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
            let receipt = XCTAttachment(string: "format=\(format)\nsha256=\(digest)\nbytes=\(data.count)\nfile=\(url.lastPathComponent)\n")
            receipt.name = "native-authoring-" + format + "-file-receipt"; receipt.lifetime = .keepAlways; add(receipt)
            share.tap()
            let save = app.buttons["Save to Files"]
            try require(save.waitForExistence(timeout: 30) && save.isHittable,
                        "The actual system activity controller does not offer Save to Files")
            attachEvidence("authoring-native-" + format + "-share-controls")
            // Termination closes only this disposable app's presentation. Do not
            // automate an unobserved system Save destination or invent a file.
            try launchSourceDocument()
            try requireBody(originalID, text: original)
        }
    }

    func testNativeLockDisablesResearchWrites() throws {
        try launchSourceDocument()
        let original = "Lock protection " + UUID().uuidString
        let originalID = try createBody(original)
        try openTool("research")
        let add = app.buttons["pinkha-research-add"]
        try require(add.waitForExistence(timeout: 30) && add.isEnabled, "The original fixture is not initially editable")
        try dismissResearch()
        try nativeAction("editor-object-action-locked")
        try launchSourceDocument()
        try openTool("research")
        try require(add.waitForExistence(timeout: 30) && !add.isEnabled,
                    "The study workspace did not observe the original document lock")
        attachEvidence("authoring-original-lock-write-denial")
        try dismissResearch()
        try nativeAction("editor-object-action-locked")
        try launchSourceDocument()
        try requireBody(originalID, text: original)
        try openTool("research")
        try require(add.waitForExistence(timeout: 30) && add.isEnabled,
                    "Unlocking the original document did not restore workspace editability")
        attachEvidence("authoring-original-unlock-restored")
        // This proves the native lock, not cross-account ACL or multi-client CAS.
    }

    private func launchSourceDocument() throws {
        if app.state != .notRunning { app.terminate() }
        app.launch()
        try PinkhaDisposableStartupWarning.waitForNavigation(
            app, testCase: self, spaceID: fixture.spaceId, allowedLanes: ["authoring"]
        )
        var url = URLComponents(); url.scheme = "anytype"; url.host = "object"
        url.queryItems = [URLQueryItem(name: "spaceId", value: fixture.spaceId),
                          URLQueryItem(name: "objectId", value: fixture.manySourcesDocument)]
        XCUIDevice.shared.system.open(try XCTUnwrap(url.url))
        try requireCurrentDocument()
        try require(app.buttons["torah-document-sources-add"].waitForExistence(timeout: 30),
                    "The original fixture's Sources property is missing")
    }

    private func requireCurrentDocument() throws {
        let id = "pinkha-ui27-editor:\(fixture.spaceId):\(fixture.manySourcesDocument)"
        let rows = app.descendants(matching: .any).matching(NSPredicate(format: "identifier == %@", id))
        try require(rows.firstMatch.waitForExistence(timeout: 45) && rows.count == 1,
                    "The intended original Space/document must be the sole visible target editor")
        try waitHittable(rows.firstMatch, "The intended original editor remained obscured")
    }

    /// Study, capture and export sit directly in the original document menu; footnotes and
    /// references need selected text; the footnote navigator is a row of the contents sheet.
    private func openTool(_ name: String, selecting bodyID: String? = nil) throws {
        try requireCurrentDocument()
        switch name {
        case "footnotes", "references":
            try selectionAction(name == "footnotes" ? "Footnotes" : "Recognize references", in: bodyID)
        case "footnoteNavigator":
            try nativeAction("pinkha.authoring.open.sidebar")
            try tap("pinkha.authoring.open.footnoteNavigator")
        default:
            try nativeAction("pinkha.authoring.open." + name)
        }
    }

    private func selectionAction(_ label: String, in bodyID: String?) throws {
        if let bodyID {
            try waitHittable(body(bodyID), "The text to select is not reachable")
            body(bodyID).doubleTap()
        }
        let item = app.descendants(matching: .any).matching(NSPredicate(
            format: "label == %@ AND (elementType == %d OR elementType == %d)",
            label, XCUIElement.ElementType.menuItem.rawValue, XCUIElement.ElementType.button.rawValue
        )).firstMatch
        try require(item.waitForExistence(timeout: 20) && item.isHittable,
                    "The original selection menu does not offer " + label)
        item.tap()
    }

    /// Our sheets use the original sheet header, which is not a UINavigationBar.
    private func closeTool(_ closeID: String) throws {
        let close = app.buttons[closeID]
        try require(close.waitForExistence(timeout: 20) && close.isHittable, "The close control is missing: " + closeID)
        close.tap()
        try require(close.waitForNonExistence(timeout: 20), "The tool did not close")
        try requireCurrentDocument()
    }

    private func dismissResearch() throws {
        let title = app.staticTexts["Study workspace"]
        try require(title.waitForExistence(timeout: 20) && title.isHittable, "The study sheet header is not reachable")
        let destination = app.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.95))
        title.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.1))
            .press(forDuration: 0.1, thenDragTo: destination)
        try require(title.waitForNonExistence(timeout: 20), "The real study sheet did not dismiss after a native gesture")
    }

    private func createBody(_ text: String, inCapture: Bool = false) throws -> String {
        // An empty row without focus has no accessibility value, so the app's own marker finds it.
        let emptyRows = app.textViews.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND identifier != %@ AND label CONTAINS %@",
            bodyPrefix, bodyPrefix + "description", "text-empty-true"))
        let empty = emptyRows.allElementsBoundByIndex.first(where: \.isHittable)
        if let empty { empty.tap() }
        else {
            let editors = inCapture ? app.collectionViews : app.collectionViews.containing(.button, identifier: "torah-document-sources-add")
            let candidates = editors.allElementsBoundByIndex.filter(\.isHittable)
            try require(candidates.count == 1, "A unique visible original editor collection is required")
            let editor = try XCTUnwrap(candidates.first)
            let bottom = editor.cells.allElementsBoundByIndex.map { $0.frame.maxY }.max() ?? editor.frame.minY
            let keyboard = app.keyboards.firstMatch
            let visibleBottom = keyboard.exists ? min(editor.frame.maxY, keyboard.frame.minY) : editor.frame.maxY
            try require(visibleBottom - bottom > 24, "There is no observed native trailing-block insertion area")
            editor.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(
                dx: editor.frame.width * 0.5, dy: bottom + (visibleBottom - bottom) * 0.5 - editor.frame.minY
            )).tap()
        }
        let focused = app.textViews.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label CONTAINS %@ AND label CONTAINS %@",
            bodyPrefix, "first-responder-true", "text-empty-true"
        )).firstMatch
        try require(focused.waitForExistence(timeout: 20) && focused.isHittable, "The original empty UITextView did not focus")
        focused.typeText(text)
        let created = bodyRows(text)
        try require(created.firstMatch.waitForExistence(timeout: 30) && created.count == 1,
                    "Typing must create exactly one original native body")
        let id = created.firstMatch.identifier
        try require(id.count > bodyPrefix.count, "The real body has no stable block identity")
        return id
    }

    private func visibleOriginalEditor(excluding objectID: String) throws -> XCUIElement {
        let prefix = "pinkha-ui27-editor:\(fixture.spaceId):"
        let rows = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND identifier != %@", prefix, prefix + objectID
        ))
        try require(rows.firstMatch.waitForExistence(timeout: 45), "The original capture editor did not load in the same Space")
        try waitHittable(rows.firstMatch, "The original capture editor remained obscured")
        let visible = rows.allElementsBoundByIndex.filter(\.isHittable)
        try require(visible.count == 1, "Exactly one original capture editor must be visible")
        return try XCTUnwrap(visible.first)
    }

    private func dismissCapture(editor: XCUIElement) throws {
        let start = editor.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.02))
        let end = app.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.95))
        start.press(forDuration: 0.1, thenDragTo: end)
        let resumed = app.buttons["pinkha.capture.openNative"]
        try waitHittable(resumed, "The original capture sheet did not finish dismissal")
    }

    private func openNativeMore() throws {
        let more = app.buttons.matching(NSPredicate(format: "label == %@ OR label == %@", "More", "x24/More")).firstMatch
        try require(more.waitForExistence(timeout: 20) && more.isHittable, "The original native document menu is missing")
        more.tap()
    }

    private func openNestedMore() throws {
        let nested = app.buttons.matching(NSPredicate(format: "label == %@", "More"))
            .allElementsBoundByIndex.first(where: \.isHittable)
        try require(nested != nil, "The existing native More submenu is unavailable")
        nested?.tap()
    }

    private func nativeAction(_ id: String) throws {
        try openNativeMore()
        if !app.buttons[id].waitForExistence(timeout: 5) { try openNestedMore() }
        try tap(id)
    }

    private func performHistoryAction(_ id: String) throws {
        try nativeAction("editor-object-action-undoredo")
        let action = app.buttons[id]
        try tap(id)
        let window = app.windows.firstMatch
        let top = window.frame.minY + 80
        try require(action.frame.minY > top + 40, "The original history sheet has no safe observed dismissal area")
        window.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(
            dx: window.frame.width * 0.5, dy: (top + action.frame.minY) * 0.5 - window.frame.minY
        )).tap()
        try require(action.waitForNonExistence(timeout: 20), "The native history sheet did not close")
        try requireCurrentDocument()
    }

    private func questionAction(_ id: String, label: String) throws {
        let row = element(id)
        try require(row.waitForExistence(timeout: 20) && row.isHittable, "The saved question is not reachable")
        row.press(forDuration: 1)
        try tapLabel(label)
    }

    private func expectValue(_ id: String, _ value: String) throws {
        let wait = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", value), object: element(id))
        try require(XCTWaiter.wait(for: [wait], timeout: 30) == .completed, "The original question did not reach state " + value)
    }

    private func controllerBoundAppContainer() throws -> URL {
        let env = ProcessInfo.processInfo.environment
        let raw = try XCTUnwrap(env["PINKHA_UI27_STARTUP_BINDING_JSON"])
        let binding = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: Any])
        let bound = try XCTUnwrap(binding["uiEnvironment"] as? [String: String])
        let path = try XCTUnwrap(env["PINKHA_AUTHORING_APP_DATA_CONTAINER"],
                                "The UI27 controller must attest the real disposable app container for binary export acceptance")
        try require(bound["PINKHA_AUTHORING_APP_DATA_CONTAINER"] == path,
                    "An unbound caller-supplied export directory is not acceptance evidence")
        let udid = try XCTUnwrap(env["PINKHA_UI27_STARTUP_SIMULATOR_UDID"])
        let url = URL(fileURLWithPath: path, isDirectory: true).standardizedFileURL.resolvingSymlinksInPath()
        let components = url.pathComponents
        let suffix = ["CoreSimulator", "Devices", udid, "data", "Containers", "Data", "Application"]
        try require(path.hasPrefix("/") && components.count >= suffix.count + 1,
                    "The observed app container is not an absolute Simulator container")
        try require(Array(components.suffix(suffix.count + 1).dropLast()) == suffix && UUID(uuidString: url.lastPathComponent) != nil,
                    "The app container does not belong to the attested disposable Simulator")
        let identityURL = url.appendingPathComponent(".com.apple.mobile_container_manager.metadata.plist")
        let identity = try XCTUnwrap(PropertyListSerialization.propertyList(from: Data(contentsOf: identityURL), format: nil) as? [String: Any])
        try require(identity["MCMMetadataIdentifier"] as? String == "io.anytype.app",
                    "The attested data container does not belong to the original tested app")
        return url
    }

    private func exportedFiles(in container: URL, suffix fileExtension: String) throws -> Set<URL> {
        let temporary = container.appendingPathComponent("tmp", isDirectory: true)
        let roots = try FileManager.default.contentsOfDirectory(at: temporary, includingPropertiesForKeys: [.isDirectoryKey])
        var result = Set<URL>()
        for root in roots where root.lastPathComponent.hasPrefix("pinkha-export-") {
            let actual = root.resolvingSymlinksInPath()
            try require(actual.deletingLastPathComponent() == temporary.resolvingSymlinksInPath(), "An export directory escaped the attested app container")
            guard try actual.resourceValues(forKeys: [.isDirectoryKey]).isDirectory == true else { continue }
            let file = actual.appendingPathComponent("Pinkha." + fileExtension)
            if FileManager.default.fileExists(atPath: file.path) {
                try require(file.resolvingSymlinksInPath().deletingLastPathComponent() == actual,
                            "An export file escaped its original output directory")
                result.insert(file)
            }
        }
        return result
    }

    private func bodyRows(_ text: String) -> XCUIElementQuery {
        app.textViews.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND value == %@", bodyPrefix, text))
    }

    private func questionRows(_ text: String) -> XCUIElementQuery {
        app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "pinkha-open-question-", text))
    }

    private func footnoteIdentities() -> Set<String> {
        Set(app.descendants(matching: .any).matching(NSPredicate(format: "identifier BEGINSWITH %@", "pinkha.footnotes.note."))
            .allElementsBoundByIndex.map(\.identifier))
    }

    private func requireBody(_ id: String, text: String, hittable: Bool = false) throws {
        let row = body(id)
        try require(row.waitForExistence(timeout: 30) && row.value as? String == text && (!hittable || row.isHittable),
                    "The original block identity, exact text or native navigation changed")
    }

    private func body(_ id: String) -> XCUIElement { app.textViews.matching(NSPredicate(format: "identifier == %@", id)).firstMatch }
    private func element(_ id: String) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: "identifier == %@", id)).firstMatch }

    private func tap(_ id: String) throws {
        let control = element(id)
        try require(control.waitForExistence(timeout: 20) && control.isHittable && control.isEnabled, "The real enabled control is unavailable: " + id)
        control.tap()
    }

    private func tapLabel(_ label: String) throws {
        let controls = app.buttons.matching(NSPredicate(format: "label == %@", label))
        try require(controls.firstMatch.waitForExistence(timeout: 20), "The original action is unavailable: " + label)
        let visible = controls.allElementsBoundByIndex.filter(\.isHittable)
        try require(visible.count == 1 && visible[0].isEnabled, "The original action must have one enabled visible target: " + label)
        visible[0].tap()
    }

    private func waitHittable(_ target: XCUIElement, _ message: String) throws {
        let wait = XCTNSPredicateExpectation(predicate: NSPredicate(format: "exists == true AND hittable == true"), object: target)
        try require(XCTWaiter.wait(for: [wait], timeout: 30) == .completed, message)
    }

    nonisolated private func require(_ condition: Bool, _ message: String) throws {
        guard condition else { throw NSError(domain: "PinkhaNativeAuthoringAcceptance", code: 1,
                                            userInfo: [NSLocalizedDescriptionKey: message]) }
    }

    private func attachEvidence(_ name: String) {
        let hierarchy = XCTAttachment(string: app.debugDescription)
        hierarchy.name = name + "-accessibility"; hierarchy.lifetime = .keepAlways; add(hierarchy)
        if app.state == .runningForeground {
            let screenshot = XCTAttachment(screenshot: app.screenshot())
            screenshot.name = name; screenshot.lifetime = .keepAlways; add(screenshot)
        }
    }
}
