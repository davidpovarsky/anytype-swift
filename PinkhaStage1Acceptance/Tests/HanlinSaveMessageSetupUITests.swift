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

@MainActor
final class HanlinCatalogModelPickerAcceptanceUITests: XCTestCase {
    private let app = XCUIApplication()

    private struct CatalogFixture: Decodable {
        let spaceID: String
        let objectID: String
        let providerModelID: String
        let providerName: String
        let labels: [String]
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

        let labels = fixture.labels
        try require(fixture.providerModelID == "pinkha-hanlin-acceptance-v1"
            && !fixture.spaceID.isEmpty && !fixture.objectID.isEmpty
            && labels.count == 2 && labels.allSatisfy { !$0.isEmpty && $0.utf8.count <= 96 }
            && !labels[0].contains(labels[1]) && !labels[1].contains(labels[0]),
            "expected two unambiguous disposable catalog labels")
        let endpoint = try XCTUnwrap(environment["PINKHA_HANLIN_FIXTURE_URL"])
        let url = try XCTUnwrap(URLComponents(string: endpoint))
        try require(url.scheme == "https" && url.host == "127.0.0.1" && url.port != nil && url.path == "/v1"
            && url.user == nil && url.password == nil && url.query == nil && url.fragment == nil
            && environment["PINKHA_HANLIN_FIXTURE_PASTEBOARD_PREPARED"] == "1"
            && environment["PINKHA_HANLIN_FIXTURE_KEY"] == nil,
            "expected an owned loopback fixture with a simulator-only paste")
        try openSettings()
        try prepareProvider(named: fixture.providerName, endpoint: endpoint)
        try tap("pinkha.hanlin.settings.close")
        let models = try openOriginalModels()
        try addModels(labels, provider: fixture.providerName, modelID: fixture.providerModelID)
        let ids = try readOriginalCatalogIDs(for: labels, in: models)
        try tap("hanlin-models-done")
        try require(models.waitForNonExistence(timeout: 10), "the prepared catalog did not close")

        // Bind each display label to the UUID actually assigned by the SDK across a cold launch.
        try openSettings()
        let catalog = try openOriginalModels()
        let nativeIDs = try readOriginalCatalogIDs(for: labels, in: catalog)
        try require(nativeIDs == ids, "the original catalog UUIDs changed after reopening")
        try tap("hanlin-models-done")
        try require(app.descendants(matching: .any)["hanlin-models-list"].firstMatch
            .waitForNonExistence(timeout: 10), "the original Settings catalog did not dismiss")

        try openHome()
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

        // Every cycle must change the selected model, including the first.
        let first = picker.label.contains(labels[0]) ? 1 : 0
        for cycle in 0..<50 {
            let step = "cycle \(cycle + 1)"
            let index = (cycle + first) % 2
            let model = labels[index]
            let other = labels[1 - index]
            try require(!popup.exists, "\(step): the previous picker is still mounted")
            try tap(pickerID)
            try waitForExistence(popup, "\(step): the original picker did not open")
            try tap("hanlin-model-picker-all-models-button", in: popup.buttons)

            // Picker IDs are positional. Match the labels verified against the catalog UUIDs.
            let option = try originalPickerOption(named: model, excluding: other,
                in: popup, step: step)
            option.tap()
            try require(popup.waitForNonExistence(timeout: 10),
                "\(step): the SDK picker did not dismiss after selection")
            let selected = NSPredicate(format: "exists == true AND label CONTAINS %@ AND NOT (label CONTAINS %@)",
                                       model, other)
            try wait(selected, on: picker, timeout: 10,
                     message: "\(step): the composer did not select catalog row \(index + 1)")
        }
        try require(app.state == .runningForeground, "the original application left the foreground")
    }

    private func openHome() throws {
        if app.state != .notRunning { app.terminate() }
        app.launchEnvironment = ["PINKHA_UI27_ROUTE_OBSERVATION": "1"]
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        try require(app.wait(for: .runningForeground, timeout: 30), "the original app failed to reopen")
        let settings = app.buttons["pinkha.heart.settings"].firstMatch
        let warning = app.alerts["Warning"].firstMatch
        let deadline = Date().addingTimeInterval(45)
        while Date() < deadline {
            if warning.exists {
                let text = "You launch app with a unstable middleware. Don't use your production vault. Your vault may be broken."
                try require(app.alerts.count == 1 && warning.staticTexts[text].exists
                    && warning.buttons.count == 2 && warning.buttons["Logout from current vault"].exists,
                    "unexpected startup alert")
                try tap("Continue with current vault", in: warning.buttons)
                try require(warning.waitForNonExistence(timeout: 10), "the startup warning remained visible")
            }
            if app.alerts.count == 0 && settings.exists && settings.isEnabled { return }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw CatalogError.unavailable("the original settings button was unavailable")
    }

    private func openSettings() throws {
        try openHome()
        try tap("pinkha.heart.settings")
    }

    private func prepareProvider(named name: String, endpoint: String) throws {
        try tap("pinkha.hanlin.settings.providers", in: app.descendants(matching: .any))

        let bar = app.navigationBars["Model Vendors"].firstMatch
        try waitForExistence(bar, "the original SDK vendor navigation bar did not open")
        let candidates = bar.buttons.matching(NSPredicate(
            format: "identifier != %@", "pinkha.hanlin.settings.close"))
        let add = candidates.firstMatch
        try waitForReady(add, "the original provider Add action was unavailable")
        try require(candidates.count == 1, "the original provider Add action was ambiguous")
        add.tap()

        let form = app.navigationBars["Add Custom Supplier"].firstMatch
        try waitForExistence(form, "the original Add Custom Supplier form did not open")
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
        try tap("Save", in: form.buttons)
        try require(form.waitForNonExistence(timeout: 10), "the original provider form did not confirm its save")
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
        throw CatalogError.unavailable("the exact original request URL field was not reachable")
    }

    private func pasteIntoOriginalProviderKey(_ key: XCUIElement) throws {
        key.tap()
        key.press(forDuration: 1)
        let paste = NSPredicate(format: "label == %@", "Paste")
        let deadline = Date().addingTimeInterval(10)
        while Date() < deadline {
            let candidates = (app.buttons.matching(paste).allElementsBoundByIndex
                + app.menuItems.matching(paste).allElementsBoundByIndex).filter {
                    $0.isEnabled && $0.isHittable && key.frame.insetBy(dx: -80, dy: -180).intersects($0.frame)
                }
            try require(candidates.count <= 1, "the secure field Paste action is ambiguous")
            if let action = candidates.first {
                action.tap()
                let system = XCUIApplication(bundleIdentifier: "com.apple.springboard")
                let permission = system.alerts.buttons["Allow Paste"].firstMatch
                if permission.waitForExistence(timeout: 3) {
                    try tap("Allow Paste", in: system.alerts.buttons)
                } else if app.alerts.buttons["Allow Paste"].firstMatch.exists {
                    try tap("Allow Paste", in: app.alerts.buttons)
                }
                return
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw CatalogError.unavailable("the native secure field Paste action is unavailable")
    }

    private func addModels(_ labels: [String], provider name: String, modelID: String) throws {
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
            systemName.typeText(modelID)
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
    }

    private func openOriginalModels() throws -> XCUIElement {
        try tap("pinkha.hanlin.settings.models", in: app.descendants(matching: .any))
        let list = app.descendants(matching: .any)["hanlin-models-list"].firstMatch
        try waitForExistence(list, "the original SDK Models screen did not open")
        return list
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
        throw CatalogError.unavailable("the original model catalog Search Model field was not revealed")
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
            let identifiers = Set(matches.map { $0.identifier })
            try require(identifiers.allSatisfy {
                let suffix = String($0.dropFirst(prefix.count))
                return $0.hasPrefix(prefix) && UUID(uuidString: suffix)?.uuidString.lowercased() == suffix
            }, "the prepared label matched a model row without a canonical UUID")
            try require(identifiers.count <= 1,
                "the prepared label matched \(identifiers.count) distinct original model UUIDs")
            if let row = matches.first(where: { $0.isHittable }) { return row }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        throw CatalogError.unavailable("one prepared label did not identify a visible original model row")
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
        throw CatalogError.unavailable("\(step): the embedded SDK model option was not reachable")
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

    private enum CatalogError: Error { case unavailable(String) }

    private func require(_ condition: Bool, _ message: String) throws {
        if !condition { throw CatalogError.unavailable(message) }
    }
}
