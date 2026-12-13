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

    override func setUpWithError() throws {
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
        try requireStage("open-preparation")
        try require(!app.buttons["pinkha.hanlin.close"].exists, "a Hanlin sheet is already open")
        try tapUniqueButton(openIdentifier)
        try waitForUniqueButton("pinkha.hanlin.close")
        // Preparation may still be awaiting the original native read. The
        // controller retains that actual file before invoking dismiss below.
        try require(app.state == .runningForeground, "foreground ownership changed")
    }

    func testDismissOriginalPreparationSheet() throws {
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

    nonisolated private func require(_ condition: Bool, _ message: String) throws {
        if !condition { throw setupError(message) }
    }

    nonisolated private func setupError(_ message: String) -> NSError {
        NSError(domain: "HanlinSaveMessageSetupOnly", code: 1,
            userInfo: [NSLocalizedDescriptionKey: message])
    }
}
