import Foundation
import XCTest

/// New setup automation only. These methods do not replace either original
/// HanlinSaveMessageAcceptanceUITests method or establish save acceptance.
/// The owner supplies an already running, admitted app and retained editor.
/// No method launches, activates, logs in, creates an account, or supplies a
/// host/native result. The controller awaits the real preparation export
/// between the first two invocations, then binds it before the third.
@MainActor
final class HanlinSaveMessageSetupUITests: XCTestCase {
    private var app: XCUIApplication!
    private var environment: [String: String] = [:]
    private var openIdentifier = ""

    private func prepareTest() throws {
        continueAfterFailure = false
        environment = ProcessInfo.processInfo.environment
        try require(environment["PINKHA_HANLIN_SAVE_SETUP_UI_TESTING"] == "1"
            && environment["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1", "setup not admitted")
        let bundleID = try XCTUnwrap(environment["PINKHA_HANLIN_SAVE_BUNDLE_ID"])
        try require(!bundleID.isEmpty && bundleID.utf8.count <= 256
            && bundleID.utf8.allSatisfy({ (65...90).contains($0) || (97...122).contains($0)
                || (48...57).contains($0) || $0 == 45 || $0 == 46 }), "invalid bundle")
        let fixtureID = try XCTUnwrap(environment["PINKHA_HANLIN_SAVE_FIXTURE_ID"])
        try require(UUID(uuidString: fixtureID)?.uuidString == fixtureID, "invalid fixture identity")
        switch environment["PINKHA_HANLIN_SAVE_ENGINE"] {
        case "heart": openIdentifier = "pinkha.hanlin.open"
        case "any": openIdentifier = "any-native-hanlin"
        default: throw setupError("invalid engine")
        }
        app = XCUIApplication(bundleIdentifier: bundleID)
        try require(app.state == .runningForeground, "the admitted app must already be foreground")
    }

    func testOpenOriginalPreparationSheet() throws {
        try prepareTest()
        try requireStage("open-preparation")
        try require(!app.buttons["pinkha.hanlin.close"].exists, "a Hanlin sheet is already open")
        try tapUniqueButton(openIdentifier)
        try waitForUniqueButton("pinkha.hanlin.close")
        // Preparation may still be awaiting the original native read. The
        // controller retains that actual file before invoking dismiss below.
        try require(app.state == .runningForeground, "foreground ownership changed")
    }

    func testDismissOriginalPreparationSheet() throws {
        try prepareTest()
        try requireStage("dismiss-preparation")
        // This is a controller sequencing witness, not a replacement for its
        // whole preparation-file hash and same-process custody validation.
        let digest = try XCTUnwrap(environment["PINKHA_HANLIN_SAVE_PREPARATION_SHA256"])
        try require(digest.utf8.count == 64
            && digest.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
            "preparation must have been retained")
        try tapUniqueButton("pinkha.hanlin.close")
        try waitForUniqueButton(openIdentifier)
        try require(!app.buttons["pinkha.hanlin.close"].exists, "preparation sheet did not close")
        try require(app.state == .runningForeground, "foreground ownership changed")
    }

    func testReopenOriginalFixtureBoundSheet() throws {
        try prepareTest()
        try requireStage("reopen-fixture")
        let expected: String
        switch environment["PINKHA_HANLIN_SAVE_SCENARIO"] {
        case nil: expected = "AWAIT_SEND_CANCEL"
        case "stopAfterDurableRoot": expected = "AWAIT_SEND_STOP"
        default: throw setupError("invalid scenario")
        }
        try require(!app.buttons["pinkha.hanlin.close"].exists, "a Hanlin sheet is already open")
        try tapUniqueButton(openIdentifier)
        let status = app.staticTexts["pinkha.hanlin.save-acceptance-status"].firstMatch
        let predicate = NSPredicate(format: "exists == true AND label IN %@",
            [expected, "NATIVE_SAVE_ACCEPTANCE_FAIL", "NATIVE_SAVE_EVIDENCE_WRITE_FAILED"])
        let expectation = XCTNSPredicateExpectation(predicate: predicate, object: status)
        try require(XCTWaiter.wait(for: [expectation], timeout: 30) == .completed
            && status.label == expected, "the original driver did not publish its initial phase")
        try waitForUniqueButton("pinkha.hanlin.close")
        try require(app.state == .runningForeground, "foreground ownership changed")
        // Leave the real sheet open for the separately selected original test.
    }

    private func requireStage(_ stage: String) throws {
        try require(environment["PINKHA_HANLIN_SAVE_SETUP_STAGE"] == stage,
            "wrong setup stage was selected")
    }

    private func tapUniqueButton(_ identifier: String) throws {
        try waitForUniqueButton(identifier)
        app.buttons.matching(identifier: identifier).firstMatch.tap()
    }

    private func waitForUniqueButton(_ identifier: String) throws {
        let buttons = app.buttons.matching(identifier: identifier)
        let button = buttons.firstMatch
        let predicate = NSPredicate(format: "exists == true AND enabled == true AND hittable == true")
        let expectation = XCTNSPredicateExpectation(predicate: predicate, object: button)
        try require(XCTWaiter.wait(for: [expectation], timeout: 15) == .completed
            && buttons.count == 1, "the unique original control is unavailable: " + identifier)
    }

    private func require(_ condition: Bool, _ message: String) throws {
        if !condition { throw setupError(message) }
    }

    private func setupError(_ message: String) -> NSError {
        NSError(domain: "HanlinSaveMessageSetupOnly", code: 1,
            userInfo: [NSLocalizedDescriptionKey: message])
    }
}


/// Starts on the original Heart Home of an admitted disposable simulator. Before
/// the test, use the SDK's Providers and Models panels to add the already-owned
/// HanlinProviderFixture endpoint and two distinctly labeled enabled catalog
/// rows for its real `pinkha-hanlin-acceptance-v1` routing model. Use the two
/// SDK-assigned row UUIDs and their display labels in the runner's fixture JSON.
/// The test opens neither the credential form nor a provider request.
@MainActor
final class HanlinCatalogModelPickerAcceptanceUITests: XCTestCase {
    private let app = XCUIApplication(bundleIdentifier: "io.anytype.app")

    private struct CatalogFixture: Decodable {
        struct Model: Codable {
            let catalogID: UUID
            let displayName: String
        }

        let spaceID: String
        let objectID: String
        let providerModelID: String
        let models: [Model]
    }

    func testObserveOriginalProviderAddControls() throws {
        _ = try openOriginalProviderForm()
    }

    func testPrepareOriginalFixtureProviderFromOwnedClipboard() throws {
        let environment = ProcessInfo.processInfo.environment
        try require(environment["PINKHA_HANLIN_FIXTURE_PASTEBOARD_PREPARED"] == "1"
            && environment["PINKHA_HANLIN_FIXTURE_KEY"] == nil,
            "the owned launcher must provide the synthetic key only through simulator Paste")
        let name = try fixtureProviderName()
        let endpoint = try XCTUnwrap(environment["PINKHA_HANLIN_FIXTURE_URL"])
        let form = try openOriginalProviderForm()
        let nameField = app.textFields["Please enter the supplier name."].firstMatch
        try waitForReady(nameField, "the original supplier name field is unavailable")
        nameField.tap()
        nameField.typeText(name)
        let requestURL = try revealOriginalProviderURLField()
        requestURL.tap()
        let expectedURL = endpoint + "/chat/completions"
        requestURL.typeText(expectedURL)
        try require(nameField.value as? String == name, "the original supplier name field did not retain its input")
        try require(requestURL.value as? String == expectedURL, "the original request URL field did not retain its input")
        let key = app.secureTextFields["Please enter the API key."].firstMatch
        try waitForReady(key, "the original secure fixture field is unavailable")
        try pasteIntoOriginalProviderKey(key)
        try tapOriginalProviderSave(in: form)
        try require(form.waitForNonExistence(timeout: 10), "the original provider form did not confirm its save")
        try verifyOriginalVendorRow(named: name)
    }

    private func verifyOriginalVendorRow(named name: String) throws {
        let bar = app.navigationBars["Model Vendors"].firstMatch
        try waitForExistence(bar, "the original SDK vendor list did not return after Save")
        let instructions = "Click the name or key to set the manufacturer's key, and turn on the manufacturer switch to use the manufacturer's model."
        let vendorLists = app.collectionViews.allElementsBoundByIndex.filter {
            $0.staticTexts.matching(NSPredicate(format: "label == %@", instructions)).firstMatch.exists
        }
        try require(vendorLists.count == 1, "the original SDK vendor list was missing or ambiguous")
        let list = vendorLists[0]
        let exactName = NSPredicate(format: "label == %@", name)
        for attempt in 0...12 {
            try require(bar.exists && list.exists, "the original SDK vendor list changed during readback")
            let matchingRows = list.buttons.allElementsBoundByIndex.filter {
                ($0.label == name || $0.staticTexts.matching(exactName).firstMatch.exists)
                    && !list.frame.intersection($0.frame).isEmpty
            }
            try require(matchingRows.count <= 1, "the fixture provider name matched multiple visible vendor buttons")
            if matchingRows.count == 1 { return }
            guard attempt < 12 else { break }
            list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.8))
                .press(forDuration: 0.05, thenDragTo:
                    list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)))
        }
        try require(false, "the fixture provider was not found after scrolling the original SDK vendor list")
    }

    private func pasteIntoOriginalProviderKey(_ key: XCUIElement) throws {
        let paste = NSPredicate(format: "label == %@", "Paste")
        let buttons = app.buttons.matching(paste)
        let menuItems = app.menuItems.matching(paste)
        let keyboard = app.keyboards.firstMatch
        let previousFrames = (buttons.allElementsBoundByIndex + menuItems.allElementsBoundByIndex).map(\.frame)
        key.tap()
        let pasteDeadline = Date().addingTimeInterval(10)
        var openedEditMenu = false
        var action: XCUIElement?
        while Date() < pasteDeadline {
            let keyArea = key.frame.insetBy(dx: -80, dy: -180)
            let keyboardFrame = keyboard.exists ? keyboard.frame : .null
            let appFrame = app.frame
            let candidates = (buttons.allElementsBoundByIndex + menuItems.allElementsBoundByIndex).filter {
                let frame = $0.frame
                return $0.exists && $0.isEnabled && !frame.isEmpty && !frame.isInfinite
                    && appFrame.contains(frame) && keyArea.intersects(frame)
                    && !keyboardFrame.intersects(frame)
                    && (openedEditMenu || !previousFrames.contains(frame))
            }
            try require(candidates.count <= 1, "the native secure field Paste action is ambiguous")
            if let candidate = candidates.first {
                action = candidate
                break
            }
            if !openedEditMenu {
                key.press(forDuration: 1)
                openedEditMenu = true
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        guard let action, action.exists, action.isEnabled else {
            throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "the native secure field Paste action is unavailable"])
        }
        if action.isHittable {
            action.tap()
        } else {
            let frame = action.frame
            let appFrame = app.frame
            try require(!frame.isEmpty && !frame.isInfinite && appFrame.contains(frame),
                "the native secure field Paste action has no visible frame")
            app.coordinate(withNormalizedOffset: .zero)
                .withOffset(CGVector(dx: frame.midX - appFrame.minX, dy: frame.midY - appFrame.minY))
                .tap()
        }

        // Confirm Apple's paste permission only if its explicit choice appears.
        // Never query the field value or record the credential form.
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let allow = NSPredicate(format: "label == %@", "Allow Paste")
        let systemChoices = springboard.alerts.buttons.matching(allow)
        let appChoices = app.alerts.buttons.matching(allow)
        let permissionDeadline = Date().addingTimeInterval(4)
        while Date() < permissionDeadline {
            let choices = systemChoices.count > 0 ? systemChoices : appChoices
            if choices.count > 0 {
                let button = choices.firstMatch
                try require(choices.count == 1 && button.exists && button.isEnabled && button.isHittable,
                    "the system Allow Paste choice is unavailable or ambiguous")
                button.tap()
                return
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
    }

    private func tapOriginalProviderSave(in form: XCUIElement) throws {
        let matches = form.descendants(matching: .button).matching(NSPredicate(format: "label == %@", "Save"))
        let save = matches.firstMatch
        try require(save.waitForExistence(timeout: 10), "Save is missing from the original provider toolbar")
        try require(matches.count == 1, "Save is ambiguous in the original provider toolbar")
        try wait(NSPredicate(format: "exists == true AND enabled == true"), on: save, timeout: 10,
            message: "the original provider toolbar did not enable Save after fixture paste")
        try require(matches.count == 1 && save.exists && save.isEnabled,
            "the original provider Save changed before the tap")
        if save.isHittable {
            save.tap()
            return
        }
        let frame = save.frame
        let appFrame = app.frame
        try require(!frame.isEmpty && !frame.isInfinite && form.frame.contains(frame) && appFrame.contains(frame),
            "the enabled original provider Save has no visible toolbar frame")
        app.coordinate(withNormalizedOffset: .zero)
            .withOffset(CGVector(dx: frame.midX - appFrame.minX, dy: frame.midY - appFrame.minY))
            .tap()
    }

    private func openOriginalProviderForm() throws -> XCUIElement {
        try requireCatalogPreparation()
        try tapOriginalChannelsSettings()
        try tap("pinkha.hanlin.settings.providers", in: app.descendants(matching: .any))

        let bar = app.navigationBars["Model Vendors"].firstMatch
        try waitForExistence(bar, "the original SDK vendor navigation bar did not open")
        let candidates = bar.buttons.allElementsBoundByIndex.filter {
            $0.exists && $0.isEnabled && $0.isHittable && $0.identifier != "pinkha.hanlin.settings.close"
        }
        // Retain only button metadata from the original provider toolbar.
        // Do not capture the app hierarchy, provider list or credential form.
        let metadata = candidates.prefix(8).map {
            ["identifier": String($0.identifier.prefix(96)), "label": String($0.label.prefix(96))]
        }
        let evidence = XCTAttachment(data: try JSONEncoder().encode(metadata), uniformTypeIdentifier: "public.json")
        evidence.name = "hanlin-original-provider-toolbar-controls"
        evidence.lifetime = .keepAlways
        add(evidence)
        try require(candidates.count == 1, "the original provider Add action was ambiguous")
        candidates[0].tap()

        let form = app.navigationBars["Add Custom Supplier"].firstMatch
        try waitForExistence(form, "the original Add Custom Supplier form did not open")
        try waitForExistence(app.textFields["Please enter the supplier name."].firstMatch,
            "the original supplier name field was unavailable")
        try waitForExistence(app.secureTextFields["Please enter the API key."].firstMatch,
            "the original secure API key field was unavailable")
        try waitForExistence(app.staticTexts["Request URLs"].firstMatch,
            "the original request URL section was unavailable")
        return form
    }

    private func revealOriginalProviderURLField() throws -> XCUIElement {
        // The original form virtualizes rows below its Request URLs header.
        // Reveal the exact SDK placeholder within that form, not a different URL field.
        let forms = app.collectionViews.containing(.staticText, identifier: "Request URLs")
        let form = forms.firstMatch
        try waitForReady(form, "the original request URL form did not become available")
        try require(forms.count == 1, "the original request URL form was ambiguous")
        let fields = form.textFields.matching(NSPredicate(
            format: "placeholderValue == %@", "Please enter the request URLs"))
        for attempt in 0...3 {
            let field = fields.firstMatch
            if field.exists && field.isEnabled && field.isHittable {
                try require(fields.count == 1, "the original request URL field was ambiguous")
                return field
            }
            guard attempt < 3 else { break }
            form.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.8))
                .press(forDuration: 0.05, thenDragTo:
                    form.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.45)))
        }
        throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "the exact original request URL field was not reachable"])
    }

    func testPrepareAndExportOriginalFixtureModelRows() throws {
        try requireCatalogPreparation()
        let name = try fixtureProviderName()
        let labels = try fixtureCatalogLabels()
        let list = try openOriginalModels()
        for label in labels {
            try require(!app.staticTexts.matching(NSPredicate(format: "label == %@", label)).firstMatch.exists,
                "a fixture model display label already exists in the visible original catalog")
            try tap("hanlin-models-add-menu")
            try tap("Add Online Model")
            let form = app.navigationBars["Add Online Model"].firstMatch
            try waitForExistence(form, "the original online model form did not open")
            let systemName = app.textFields["System Name (For API Requests, Refer to Official API)"].firstMatch
            try waitForReady(systemName, "the original system model identifier field is unavailable")
            systemName.tap()
            systemName.typeText("pinkha-hanlin-acceptance-v1")
            let displayName = app.textFields["Display Name (Custom)"].firstMatch
            try waitForReady(displayName, "the original model display name field is unavailable")
            displayName.tap()
            displayName.typeText(label)
            let vendors = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Model Vendors"))
            let vendor = vendors.firstMatch
            try waitForReady(vendor, "the original model vendor picker is unavailable")
            try require(vendors.count == 1, "the original model vendor picker is ambiguous")
            vendor.tap()
            try tap(name)
            let selected = NSPredicate(format: "label CONTAINS %@ OR value == %@", name, name)
            try wait(selected, on: vendor, timeout: 10, message: "the original model vendor selection did not settle")
            try tap("Save", in: form.buttons)
            try require(form.waitForNonExistence(timeout: 10), "the original model form did not confirm its save")
        }
        try exportFixtureCatalogRows(labels, list: list)
    }

    func testExportPreparedOriginalCatalogRows() throws {
        try requireCatalogPreparation()
        try exportFixtureCatalogRows(try fixtureCatalogLabels(), list: try openOriginalModels())
    }

    private func fixtureProviderName() throws -> String {
        let name = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_HANLIN_CATALOG_PROVIDER_NAME"])
        try require(name.hasPrefix("Pinkha Fixture "), "expected the owned disposable provider display name")
        try require(UUID(uuidString: String(name.dropFirst("Pinkha Fixture ".count))) != nil,
            "expected a uniquely named per-run fixture provider")
        return name
    }

    private func fixtureCatalogLabels() throws -> [String] {
        let raw = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_HANLIN_CATALOG_LABELS_JSON"])
        try require(raw.utf8.count <= 512, "invalid approved label input")
        let labels = try JSONDecoder().decode([String].self, from: Data(raw.utf8))
        try require(labels.count == 2 && Set(labels).count == 2
            && labels.allSatisfy { !$0.isEmpty && $0.utf8.count <= 96 },
            "expected two distinct disposable fixture display labels")
        return labels
    }

    private func openOriginalModels() throws -> XCUIElement {
        try tapOriginalChannelsSettings()
        try tap("pinkha.hanlin.settings.models", in: app.descendants(matching: .any))
        let list = app.descendants(matching: .any)["hanlin-models-list"].firstMatch
        try waitForExistence(list, "the original SDK Models screen did not open")
        return list
    }

    private func exportFixtureCatalogRows(_ labels: [String], list: XCUIElement) throws {
        var records: [[String: String]] = []
        let ids = try readOriginalCatalogIDs(for: labels, in: list)
        for (label, id) in zip(labels, ids) {
            records.append(["catalogID": id.uuidString, "displayName": label])
        }
        try tap("hanlin-models-done")
        let evidence = XCTAttachment(data: try JSONEncoder().encode(records), uniformTypeIdentifier: "public.json")
        evidence.name = "hanlin-original-catalog-fixture-models"
        evidence.lifetime = .keepAlways
        add(evidence)
    }

    private func readOriginalCatalogIDs(for labels: [String], in list: XCUIElement) throws -> [UUID] {
        let prefix = "hanlin-model-row-"
        var ids: [UUID] = []
        for (index, label) in labels.enumerated() {
            let search = try revealOriginalModelCatalogSearch(in: list)
            search.tap()
            if index > 0 {
                let previousLabel = labels[index - 1]
                try require(search.value as? String == previousLabel,
                    "the original model catalog search did not retain its previous filter")
                search.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: previousLabel.count))
            }
            search.typeText(label)
            try require(search.value as? String == label,
                "the original model catalog search did not receive the exact filter")
            let row = try visibleOriginalCatalogRow(named: label, prefix: prefix, in: list)
            let suffix = String(row.identifier.dropFirst(prefix.count))
            let identifier = try XCTUnwrap(UUID(uuidString: suffix))
            try require(suffix == identifier.uuidString.lowercased(),
                "the SDK row did not expose its original canonical UUID")
            ids.append(identifier)
        }
        try require(Set(ids).count == 2,
            "the visible catalog records did not have distinct original UUIDs")
        return ids
    }

    private func revealOriginalModelCatalogSearch(in list: XCUIElement) throws -> XCUIElement {
        // ModelsView attaches searchable to the navigation content. UIKit can
        // expose the search field above the list's own accessibility container.
        let matches = app.searchFields.matching(NSPredicate(
            format: "placeholderValue == %@ OR label == %@", "Search Model", "Search Model"))
        for attempt in 0...3 {
            try require(list.exists, "the original Models list closed before revealing Search")
            let search = matches.firstMatch
            if search.exists && search.isEnabled && search.isHittable {
                try require(matches.count == 1, "the original model catalog Search is ambiguous")
                return search
            }
            if attempt < 3 { list.swipeDown() }
        }
        throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "the original model catalog Search Model field was not revealed"])
    }

    private func visibleOriginalCatalogRow(named label: String, prefix: String, in list: XCUIElement) throws -> XCUIElement {
        let rows = list.descendants(matching: .any).matching(NSPredicate(
            format: "identifier BEGINSWITH %@", prefix))
        let exactLabel = NSPredicate(format: "label == %@", label)
        let deadline = Date().addingTimeInterval(10)
        while Date() < deadline {
            let matches = rows.allElementsBoundByIndex.filter {
                $0.label == label || $0.staticTexts.matching(exactLabel).firstMatch.exists
            }
            let identifiers = Set(matches.map(\.identifier))
            try require(identifiers.allSatisfy {
                let suffix = String($0.dropFirst(prefix.count))
                return $0.hasPrefix(prefix) && UUID(uuidString: suffix)?.uuidString.lowercased() == suffix
            }, "the prepared label matched a model row without a canonical UUID")
            try require(identifiers.count <= 1,
                "the prepared label matched \(identifiers.count) distinct original model UUIDs")
            if let row = matches.first(where: \.isHittable) { return row }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "one prepared label did not identify a visible original model row"])
    }

    private func tapOriginalChannelsSettings() throws {
        let button = try originalChannelsSettings()
        if button.isHittable {
            button.tap()
        } else {
            let point = try XCTUnwrap(verifiedChannelsTouchPoint(for: button),
                "the original Channels Settings button frame changed before tap")
            point.tap()
        }
    }

    private func verifiedChannelsTouchPoint(for button: XCUIElement) -> XCUICoordinate? {
        let window = app.windows.firstMatch
        guard window.exists else { return nil }
        let bounds = window.frame
        let frame = button.frame
        guard [bounds.minX, bounds.minY, bounds.width, bounds.height,
               frame.minX, frame.minY, frame.width, frame.height].allSatisfy({ $0.isFinite }),
              !bounds.isEmpty, !frame.isEmpty, bounds.contains(frame) else { return nil }
        return window.coordinate(withNormalizedOffset: CGVector(
            dx: (frame.midX - bounds.minX) / bounds.width,
            dy: (frame.midY - bounds.minY) / bounds.height))
    }

    private func originalChannelsSettings() throws -> XCUIElement {
        // This helper is called only before entering Settings and any credential form.
        // The bounded attachments describe the current native startup/Channels screen.
        defer {
            if !app.secureTextFields.firstMatch.exists && !app.navigationBars["Add Custom Supplier"].exists {
                let hierarchy = XCTAttachment(string: String(app.debugDescription.prefix(65_536)))
                hierarchy.name = "hanlin-original-channels-startup-ax"
                hierarchy.lifetime = .keepAlways
                add(hierarchy)
                if app.state == .runningForeground {
                    let screenshot = XCTAttachment(screenshot: app.screenshot())
                    screenshot.name = "hanlin-original-channels-startup"
                    screenshot.lifetime = .keepAlways
                    add(screenshot)
                }
            }
        }

        let environment = ProcessInfo.processInfo.environment
        try require(environment["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1",
            "startup authorization requires the owned disposable profile")
        let deadline = ProcessInfo.processInfo.systemUptime + 45
        let buttons = app.navigationBars["Channels"].buttons.matching(identifier: "pinkha.heart.settings")
        let warning = app.alerts["Warning"].firstMatch

        func settingsControl() -> XCUIElement? {
            guard app.state == .runningForeground, app.alerts.count == 0,
                  buttons.count == 1 else { return nil }
            let button = buttons.firstMatch
            guard button.exists, button.isEnabled, verifiedChannelsTouchPoint(for: button) != nil else { return nil }
            return button
        }

        let startup = NSPredicate { _, _ in warning.exists || settingsControl() != nil }
        try wait(startup, on: app, timeout: max(0, deadline - ProcessInfo.processInfo.systemUptime),
            message: "original Heart Channels Settings did not become ready within 45 seconds")
        if warning.exists {
            let text = "You launch app with a unstable middleware. Don't use your production vault. Your vault may be broken."
            let proceed = warning.buttons["Continue with current vault"]
            let logout = warning.buttons["Logout from current vault"]
            try require(app.alerts.count == 1 && warning.staticTexts[text].exists
                && warning.buttons.count == 2 && proceed.exists && logout.exists
                && proceed.isEnabled && proceed.isHittable,
                "the current warning does not match the admitted unstable middleware warning")
            proceed.tap()
            let dismissed = NSPredicate { _, _ in !warning.exists && settingsControl() != nil }
            try wait(dismissed, on: app, timeout: max(0, deadline - ProcessInfo.processInfo.systemUptime),
                message: "original Heart Channels Settings did not become ready after the warning")
        }
        return try XCTUnwrap(settingsControl(), "original Channels Settings is missing or ambiguous")
    }

    private func requireCatalogPreparation() throws {
        continueAfterFailure = false
        let environment = ProcessInfo.processInfo.environment
        try require(environment["PINKHA_HANLIN_CATALOG_UI_TESTING"] == "1"
            && environment["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1",
            "catalog preparation was not admitted")
        let endpoint = try XCTUnwrap(environment["PINKHA_HANLIN_FIXTURE_URL"])
        let url = URLComponents(string: endpoint)
        try require(url?.scheme == "https" && url?.host == "127.0.0.1"
            && url?.port != nil && url?.path == "/v1"
            && url?.query == nil && url?.fragment == nil && url?.user == nil && url?.password == nil
            && environment["PINKHA_HANLIN_FIXTURE_MODEL"] == "pinkha-hanlin-acceptance-v1",
            "expected the original owned loopback fixture configuration")
        try require(app.state == .runningForeground, "the prepared original app must already be foreground")
    }

    func testOriginalCatalogModelPickerSelectsAndDismissesFiftyTimes() throws {
        continueAfterFailure = false
        executionTimeAllowance = 1_800
        let environment = ProcessInfo.processInfo.environment
        try require(environment["PINKHA_HANLIN_CATALOG_UI_TESTING"] == "1"
            && environment["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1", "catalog acceptance was not admitted")
        let json = try XCTUnwrap(environment["PINKHA_HANLIN_CATALOG_FIXTURE_JSON"])
        try require(json.utf8.count <= 8_192, "invalid catalog fixture size")
        let fixture = try JSONDecoder().decode(CatalogFixture.self, from: Data(json.utf8))
        let labels = fixture.models.map(\.displayName)
        try require(fixture.providerModelID == "pinkha-hanlin-acceptance-v1"
            && !fixture.spaceID.isEmpty && !fixture.objectID.isEmpty
            && fixture.models.count == 2 && Set(fixture.models.map(\.catalogID)).count == 2
            && labels.allSatisfy { !$0.isEmpty && $0 == $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            && Set(labels).count == 2 && !labels[0].contains(labels[1]) && !labels[1].contains(labels[0]),
            "expected two unambiguous, original catalog records for the admitted fixture model")
        try require(app.state == .runningForeground, "the prepared original app must already be foreground")

        let catalog = try openOriginalModels()
        let nativeIDs = try readOriginalCatalogIDs(for: labels, in: catalog)
        try require(nativeIDs == fixture.models.map(\.catalogID),
            "the exact catalog display labels did not resolve to their supplied native UUIDs")
        try tap("hanlin-models-done")
        try require(app.descendants(matching: .any)["hanlin-models-list"].firstMatch
            .waitForNonExistence(timeout: 10), "the original Settings catalog did not dismiss")

        // A cold launch leaves Settings through the original app lifecycle and
        // tests that the catalog comes from original persistent storage.
        app.terminate()
        app.launchEnvironment = ["PINKHA_UI27_ROUTE_OBSERVATION": "1"]
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        try require(app.wait(for: .runningForeground, timeout: 30), "the original app failed to reopen")
        _ = try originalChannelsSettings()
        var route = URLComponents()
        route.scheme = "anytype"
        route.host = "object"
        route.queryItems = [URLQueryItem(name: "spaceId", value: fixture.spaceID),
                            URLQueryItem(name: "objectId", value: fixture.objectID)]
        XCUIDevice.shared.system.open(try XCTUnwrap(route.url))
        let editorID = "pinkha-ui27-editor:\(fixture.spaceID):\(fixture.objectID)"
        let editor = app.otherElements.matching(NSPredicate(format: "identifier == %@", editorID)).firstMatch
        try waitForReady(editor, "the original fixture document did not mount", timeout: 45)
        try tap("pinkha.hanlin.open")

        let pickerID = "hanlin-composer-model-picker"
        let popup = app.descendants(matching: .any)["hanlin-model-picker-popover"].firstMatch
        let picker = app.buttons[pickerID].firstMatch
        try waitForReady(picker, "the original SDK composer did not expose its model picker", timeout: 30)

        // Pick the other label first when the initial model is already one of
        // the two records. Alternate on every subsequent cycle.
        let first = picker.label.contains(labels[0]) ? 1 : 0
        for cycle in 0..<50 {
            let step = "cycle \(cycle + 1)"
            let model = fixture.models[(cycle + first) % 2]
            let other = fixture.models[(cycle + first + 1) % 2]
            try require(!popup.exists, "\(step): the previous picker is still mounted")
            try tap(pickerID)
            try waitForExistence(popup, "\(step): the original picker did not open")
            try tap("hanlin-model-picker-all-models-button", in: popup.buttons)

            // The original picker exposes a positional row identifier, not a
            // UUID. Its unique label is bound to the UUID witnessed above in
            // the original Settings catalog. The composer then reflects the
            // selected model label, not merely the state of the search field.
            let option = try originalPickerOption(named: model.displayName, excluding: other.displayName,
                in: popup, step: step)
            option.tap()
            try require(popup.waitForNonExistence(timeout: 10),
                "\(step): the SDK picker did not dismiss after selection")
            let selected = NSPredicate(format: "exists == true AND label CONTAINS %@ AND NOT (label CONTAINS %@)",
                                       model.displayName, other.displayName)
            try wait(selected, on: picker, timeout: 10,
                     message: "\(step): the composer did not select catalog row \(model.catalogID)")
        }
        try require(app.state == .runningForeground, "the original application left the foreground")
    }

    func testPrepareAndExportOwnedToolModel() throws {
        continueAfterFailure = false
        let (fixture, label) = try ownedToolFixture()
        let provider = try fixtureProviderName()
        let list = try openOriginalModels()
        try verifyOwnedCatalog(fixture, in: list)
        try filterOwnedCatalog(label, knownLabels: fixture.models.map(\.displayName) + [label], in: list)
        let rows = list.descendants(matching: .any).matching(NSPredicate(
            format: "identifier BEGINSWITH %@", "hanlin-model-row-"))
        let empty = NSPredicate(format: "exists == false")
        try wait(empty, on: rows.firstMatch, timeout: 10,
                 message: "a matching catalog row already exists; refusing to create another")

        try tap("hanlin-models-add-menu")
        try tap("Add Online Model")
        let form = app.navigationBars["Add Online Model"].firstMatch
        try waitForExistence(form, "the original online model form did not open")
        let systemName = app.textFields["System Name (For API Requests, Refer to Official API)"].firstMatch
        try waitForReady(systemName, "the original system model identifier field is unavailable")
        systemName.tap()
        systemName.typeText(fixture.providerModelID)
        let displayName = app.textFields["Display Name (Custom)"].firstMatch
        try waitForReady(displayName, "the original model display name field is unavailable")
        displayName.tap()
        displayName.typeText(label)
        let vendors = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Model Vendors"))
        let vendor = vendors.firstMatch
        try waitForReady(vendor, "the original model vendor picker is unavailable")
        try require(vendors.count == 1, "the original model vendor picker is ambiguous")
        vendor.tap()
        try tap(provider)
        try wait(NSPredicate(format: "label CONTAINS %@ OR value == %@", provider, provider),
                 on: vendor, timeout: 10, message: "the owned vendor selection did not settle")
        let toggle = try originalToolToggle()
        let initialValue = toggle.value as? String
        try require(initialValue == "0" || initialValue == "1", "the native switch state is unreadable")
        if initialValue == "0" {
            // The SwiftUI Switch element includes the label. Its default
            // midpoint tap can miss the trailing UIKit switch in this English form.
            let frame = toggle.frame
            let window = app.windows.firstMatch
            try require(window.exists && frame.width >= 44 && frame.height > 0 && window.frame.contains(frame),
                        "the native tool switch frame is not safely tappable")
            toggle.coordinate(withNormalizedOffset: CGVector(dx: 1 - 22 / frame.width, dy: 0.5)).tap()
        }
        try wait(NSPredicate(format: "value == %@", "1"), on: toggle, timeout: 10,
                 message: "the native Add form did not enable tool usage")
        try tap("Save", in: form.buttons)
        try require(form.waitForNonExistence(timeout: 10), "the native Add form did not confirm its save")
        try exportOwnedToolModelAfterRelaunch(fixture, label: label)
    }

    func testExportPreparedOwnedToolModel() throws {
        continueAfterFailure = false
        let (fixture, label) = try ownedToolFixture()
        try exportOwnedToolModelAfterRelaunch(fixture, label: label)
    }

    func testCaptureOwnedNativeLightAndDarkAppearance() throws {
        let env = ProcessInfo.processInfo.environment
        try require(env["PINKHA_VISUAL_OWNED_APPEARANCE"] == "1"
                    && env["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1",
                    "native appearance capture requires the admitted disposable simulator")
        let restore = try XCTUnwrap(env["PINKHA_VISUAL_RESTORE_APPEARANCE"])
        let choices = ["Light", "Dark", "System"]
        try require(choices.contains(restore), "restore appearance must name an original English mode")
        try require(app.state == .runningForeground, "the owned app must already be foreground")
        try tapOriginalChannelsSettings()
        try tap("Appearance")
        func selectAppearance(_ title: String) throws {
            let matches = app.buttons.matching(NSPredicate(format: "label == %@", title))
            let control = matches.firstMatch
            try waitForReady(control, "the original Appearance mode is unavailable: " + title)
            try require(matches.count == 1, "the original Appearance mode is ambiguous: " + title)
            control.tap()
        }
        for choice in choices {
            let controls = app.buttons.matching(NSPredicate(format: "label == %@", choice))
            try waitForReady(controls.firstMatch, "the original Appearance sheet is missing " + choice)
            try require(controls.count == 1, "the original Appearance sheet has duplicate " + choice)
        }
        defer {
            do {
                try selectAppearance(restore)
            } catch {
                XCTFail("Could not restore the original owned appearance setting: \(error)")
            }
        }
        for mode in ["Light", "Dark"] {
            try selectAppearance(mode)
            let attachment = XCTAttachment(screenshot: app.screenshot())
            attachment.name = "pinkha-original-appearance-" + mode.lowercased()
            attachment.lifetime = .keepAlways
            add(attachment)
        }
    }

    private func exportOwnedToolModelAfterRelaunch(_ fixture: CatalogFixture, label: String) throws {
        app.terminate()
        app.launchEnvironment = ["PINKHA_UI27_ROUTE_OBSERVATION": "1"]
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        try require(app.wait(for: .runningForeground, timeout: 30), "the original app failed to reopen")
        let reopened = try openOriginalModels()
        try filterOwnedCatalog(label, knownLabels: fixture.models.map(\.displayName) + [label], in: reopened)
        let row = try visibleOriginalCatalogRow(named: label, prefix: "hanlin-model-row-", in: reopened)
        let id = try XCTUnwrap(UUID(uuidString: String(row.identifier.dropFirst("hanlin-model-row-".count))))
        try require(!fixture.models.contains { $0.catalogID == id }, "the tool model reused an original fixture UUID")
        try verifyCatalogToolsBadge(row, in: reopened, expected: true)
        try verifyOwnedCatalog(fixture, in: reopened, additionalLabel: label)
        try tap("hanlin-models-done")
        let evidence = XCTAttachment(data: try JSONEncoder().encode(CatalogFixture.Model(
            catalogID: id, displayName: label)), uniformTypeIdentifier: "public.json")
        evidence.name = "hanlin-original-catalog-fixture-tool-model"
        evidence.lifetime = .keepAlways
        add(evidence)
    }
    func testOwnedFixtureModelCompletesFirstDeniedReadRound() throws {
        continueAfterFailure = false
        let (fixture, label) = try ownedToolFixture()
        let uuid = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_HANLIN_OWNED_TOOL_MODEL_ID"])
        let id = try XCTUnwrap(UUID(uuidString: uuid))
        try require(uuid == id.uuidString.lowercased() && !fixture.models.contains { $0.catalogID == id },
                    "the designated tool model must be the separately exported native UUID")
        let catalog = try openOriginalModels()
        try verifyOwnedCatalog(fixture, in: catalog, additionalLabel: label)
        try filterOwnedCatalog(label, knownLabels: fixture.models.map(\.displayName) + [label], in: catalog)
        let row = try visibleOriginalCatalogRow(named: label, prefix: "hanlin-model-row-", in: catalog)
        try require(row.identifier == "hanlin-model-row-" + uuid, "the tool model's native UUID changed")
        try verifyCatalogToolsBadge(row, in: catalog, expected: true)
        try tap("hanlin-models-done")
        app.terminate()
        app.launchEnvironment = ["PINKHA_UI27_ROUTE_OBSERVATION": "1"]
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        try require(app.wait(for: .runningForeground, timeout: 30), "the original app failed to reopen")
        _ = try originalChannelsSettings()
        var route = URLComponents()
        route.scheme = "anytype"
        route.host = "object"
        route.queryItems = [URLQueryItem(name: "spaceId", value: fixture.spaceID),
                            URLQueryItem(name: "objectId", value: fixture.objectID)]
        XCUIDevice.shared.system.open(try XCTUnwrap(route.url))
        let editorID = "pinkha-ui27-editor:\(fixture.spaceID):\(fixture.objectID)"
        let editor = app.otherElements.matching(NSPredicate(format: "identifier == %@", editorID)).firstMatch
        try waitForReady(editor, "the owned fixture editor did not mount", timeout: 45)
        try tap("pinkha.hanlin.open")
        let pickerID = "hanlin-composer-model-picker"
        let picker = app.buttons[pickerID].firstMatch
        let popup = app.descendants(matching: .any)["hanlin-model-picker-popover"].firstMatch
        try tap(pickerID)
        try waitForExistence(popup, "the original SDK picker did not open")
        try tap("hanlin-model-picker-all-models-button", in: popup.buttons)
        try ownedToolPickerOption(named: label, in: popup).tap()
        try require(popup.waitForNonExistence(timeout: 10), "the selected model did not dismiss the picker")
        try wait(NSPredicate(format: "exists == true AND label CONTAINS %@ AND NOT (label CONTAINS %@) AND NOT (label CONTAINS %@)",
                             label, fixture.models[0].displayName, fixture.models[1].displayName), on: picker, timeout: 10,
                 message: "the composer did not confirm the designated owned model")

        let share = app.buttons["pinkha.hanlin.share-context"].firstMatch
        if share.exists && share.isEnabled {
            try tap("pinkha.hanlin.share-context")
            try tap("pinkha.hanlin.consent.read-context.cancel")
        }
        let cancelID = "pinkha.hanlin.consent.read-context.cancel"
        if app.buttons[cancelID].firstMatch.exists { try tap(cancelID) }
        let inputs = app.textViews.matching(identifier: "hanlin-chat-input")
        let input = inputs.firstMatch
        try waitForReady(input, "the SDK composer did not expose its input")
        try require(inputs.count == 1, "the SDK composer input is ambiguous")
        let marker = app.staticTexts.matching(NSPredicate(format: "label == %@", "PINKHA_HANLIN_DENIED_READ_CHECKED"))
        try require(marker.count == 0, "the denied-read reply already exists before this prompt")
        input.tap()
        input.typeText("Check the available actions without reading source text.")
        try tap("hanlin-chat-send")
        let deadline = ProcessInfo.processInfo.systemUptime + 45
        while marker.count == 0 && ProcessInfo.processInfo.systemUptime < deadline {
            if app.buttons[cancelID].firstMatch.exists { try tap(cancelID) }
            _ = marker.firstMatch.waitForExistence(timeout: 1)
        }
        if app.buttons[cancelID].firstMatch.exists { try tap(cancelID) }
        try require(marker.count > 0, "the exact denied-read reply marker did not arrive")
        try require(marker.count == 1, "the denied-read reply marker is ambiguous")
    }

    private func ownedToolPickerOption(named label: String, in popup: XCUIElement) throws -> XCUIElement {
        let searchID = "hanlin-model-picker-search"
        let roles = NSPredicate(format: "elementType == %d OR elementType == %d",
                                XCUIElement.ElementType.textField.rawValue,
                                XCUIElement.ElementType.searchField.rawValue)
        let fields = app.descendants(matching: .any).matching(identifier: searchID).matching(roles)
        let search = fields.firstMatch
        try waitForReady(search, "the original expanded model picker search is unavailable")
        try require(fields.count == 1 && popup.frame.contains(search.frame),
                    "the original expanded picker search is ambiguous")
        search.tap()
        search.typeText(label)
        try require(search.value as? String == label, "the picker search did not retain the exact tool model name")
        let buttons = popup.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@", "hanlin-model-picker-option-"))
        let exact = NSPredicate(format: "label == %@", label)
        let deadline = ProcessInfo.processInfo.systemUptime + 10
        while ProcessInfo.processInfo.systemUptime < deadline {
            let visible = buttons.allElementsBoundByAccessibilityElement.filter {
                $0.isEnabled && $0.isHittable && !$0.frame.isEmpty && popup.frame.contains($0.frame)
                    && ($0.label == label || $0.label.hasPrefix(label + ", ")
                        || $0.staticTexts.matching(exact).firstMatch.exists)
            }
            try require(visible.count <= 1, "the filtered picker exposes more than one hittable exact tool model")
            if let option = visible.first { return option }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
                      userInfo: [NSLocalizedDescriptionKey: "the filtered native picker did not expose the exact tool model"])
    }

    private func ownedToolFixture() throws -> (CatalogFixture, String) {
        let env = ProcessInfo.processInfo.environment
        try require(env["PINKHA_HANLIN_OWNED_TOOLS_UI_TESTING"] == "1"
            && env["PINKHA_HANLIN_CATALOG_UI_TESTING"] == "1"
            && env["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1", "owned tool acceptance was not admitted")
        let json = try XCTUnwrap(env["PINKHA_HANLIN_CATALOG_FIXTURE_JSON"])
        try require(json.utf8.count <= 8_192, "invalid catalog fixture size")
        let fixture = try JSONDecoder().decode(CatalogFixture.self, from: Data(json.utf8))
        let label = try XCTUnwrap(env["PINKHA_HANLIN_OWNED_TOOL_MODEL_LABEL"])
        let labels = fixture.models.map(\.displayName)
        try require(fixture.providerModelID == "pinkha-hanlin-acceptance-v1"
            && !fixture.spaceID.isEmpty && !fixture.objectID.isEmpty
            && fixture.models.count == 2 && Set(fixture.models.map(\.catalogID)).count == 2
            && (labels + [label]).allSatisfy { !$0.isEmpty && $0 == $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            && !labels[0].contains(labels[1]) && !labels[1].contains(labels[0])
            && labels.allSatisfy { !$0.contains(label) && !label.contains($0) },
            "expected a distinct third label for the owned tool model")
        try require(app.state == .runningForeground, "the prepared original app must already be foreground")
        return (fixture, label)
    }

    private func verifyOwnedCatalog(_ fixture: CatalogFixture, in list: XCUIElement,
                                    additionalLabel: String? = nil) throws {
        let labels = fixture.models.map(\.displayName) + (additionalLabel.map { [$0] } ?? [])
        for model in fixture.models {
            try filterOwnedCatalog(model.displayName, knownLabels: labels, in: list)
            let row = try visibleOriginalCatalogRow(named: model.displayName, prefix: "hanlin-model-row-", in: list)
            try require(row.identifier == "hanlin-model-row-" + model.catalogID.uuidString.lowercased(),
                        "an original fixture row's native UUID changed")
            try verifyCatalogToolsBadge(row, in: list, expected: false)
        }
    }

    private func filterOwnedCatalog(_ label: String, knownLabels: [String], in list: XCUIElement) throws {
        let search = try revealOriginalModelCatalogSearch(in: list)
        let filter = try XCTUnwrap(search.value as? String, "the SDK model search value is unavailable")
        if filter != label {
            let placeholder = search.placeholderValue ?? "Search Model"
            try require(filter.isEmpty || filter == placeholder || knownLabels.contains(filter),
                        "the model search contains an unexpected filter")
            search.tap()
            if !filter.isEmpty && filter != placeholder {
                search.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: filter.count))
            }
            search.typeText(label)
        }
        try require(search.value as? String == label, "the original SDK search did not receive the exact filter")
    }

    private func verifyCatalogToolsBadge(_ row: XCUIElement, in list: XCUIElement, expected: Bool) throws {
        let cells = list.cells.allElementsBoundByIndex.filter {
            $0.identifier == row.identifier || $0.descendants(matching: .any)[row.identifier].firstMatch.exists
        }
        try require(cells.count == 1, "the owned model did not resolve to one original List cell")
        let cell = try XCTUnwrap(cells.first)
        try require(cell.frame.contains(row.frame), "the owned model identity is outside its List cell")
        let badge = cell.staticTexts.matching(NSPredicate(format: "label == %@", "Tools"))
        try require(badge.count == (expected ? 1 : 0), "the original catalog's persisted Tools badge was unexpected")
    }

    private func originalToolToggle() throws -> XCUIElement {
        let matches = app.switches.matching(NSPredicate(format: "label == %@", "Support Tool Usage"))
        let toggle = matches.firstMatch
        for _ in 0..<6 {
            if toggle.exists && toggle.isHittable { break }
            app.swipeUp()
        }
        try waitForReady(toggle, "the SDK Add model form did not expose Support Tool Usage")
        try require(matches.count == 1, "the SDK tool toggle is ambiguous")
        return toggle
    }
    private func originalPickerOption(named label: String, excluding other: String,
                                      in popup: XCUIElement, step: String) throws -> XCUIElement {
        let buttons = popup.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@", "hanlin-model-picker-option-"))
        let exact = NSPredicate(format: "label == %@", label)
        func visibleOption() throws -> XCUIElement? {
            let matches = buttons.allElementsBoundByIndex.filter {
                !$0.label.contains(other)
                    && ($0.label.contains(label) || $0.staticTexts.matching(exact).firstMatch.exists)
            }
            try require(matches.count <= 1, "\(step): the picker label matched multiple model buttons")
            return matches.first(where: { $0.isEnabled && $0.isHittable })
        }
        if let option = try visibleOption() { return option }

        // Embedded HanlinSearchField is UIKit-backed. SDK tests address it as
        // a TextField on the app, while some SDK hosts expose a SearchField.
        let id = "hanlin-model-picker-search"
        let deadline = Date().addingTimeInterval(10)
        while Date() < deadline {
            let fields = app.textFields.matching(identifier: id).allElementsBoundByIndex
                + app.searchFields.matching(identifier: id).allElementsBoundByIndex
            let candidates = fields.filter {
                $0.isEnabled && !$0.frame.isEmpty && popup.frame.contains($0.frame)
            }
            try require(candidates.count <= 1, "\(step): the embedded SDK search field is ambiguous")
            if let search = candidates.first, search.isHittable {
                search.tap()
                search.typeText(label)
                try require(search.value as? String == label, "\(step): the embedded SDK search did not retain its filter")
                let optionsDeadline = Date().addingTimeInterval(10)
                while Date() < optionsDeadline {
                    if let option = try visibleOption() { return option }
                    RunLoop.current.run(until: Date().addingTimeInterval(0.2))
                }
                break
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "\(step): the embedded SDK model option was not reachable"])
    }

    private func tap(_ identifier: String, in query: XCUIElementQuery? = nil) throws {
        let hits = (query ?? app.buttons).matching(identifier: identifier)
        let target = hits.firstMatch
        try waitForReady(target, "the original control is unavailable: " + identifier)
        try require(hits.count == 1, "the original control is ambiguous: " + identifier)
        target.tap()
    }

    private func waitForReady(_ target: XCUIElement, _ message: String, timeout: TimeInterval = 10) throws {
        try wait(NSPredicate(format: "exists == true AND enabled == true AND hittable == true"),
                 on: target, timeout: timeout, message: message)
    }

    private func waitForExistence(_ target: XCUIElement, _ message: String) throws {
        try require(target.waitForExistence(timeout: 15), message)
    }

    private func wait(_ predicate: NSPredicate, on target: XCUIElement,
                      timeout: TimeInterval, message: String) throws {
        let waiting = XCTNSPredicateExpectation(predicate: predicate, object: target)
        try require(XCTWaiter.wait(for: [waiting], timeout: timeout) == .completed, message)
    }

    private func require(_ condition: Bool, _ message: String) throws {
        if !condition {
            throw NSError(domain: "HanlinCatalogModelPickerAcceptance", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: message])
        }
    }
}
