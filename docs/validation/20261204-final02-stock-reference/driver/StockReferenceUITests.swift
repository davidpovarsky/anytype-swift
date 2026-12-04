import XCTest
import UIKit

/// External automation of the installed, unchanged official Anytype application.
/// A passing command reports only that automation completed; it is not product acceptance.
final class StockReferenceUITests: XCTestCase {
    struct Command: Decodable {
        let action: String
        let label: String?
        let kind: String?
        let index: Int?
        let text: String?
        let x: Double?
        let y: Double?
        let toX: Double?
        let toY: Double?
        let capture: Bool?
        let inspect: Bool?
        let expectedLabel: String?
        let language: String?
        let name: String?
    }

    @MainActor
    func testCommand() throws {
        continueAfterFailure = false
        let raw = ProcessInfo.processInfo.environment["STOCK_REFERENCE_COMMAND"] ?? "{\"action\":\"inspect\"}"
        let command = try JSONDecoder().decode(Command.self, from: Data(raw.utf8))
        let app = XCUIApplication(bundleIdentifier: "io.anytype.app.dev")
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30), "The installed official App must be running.")
        switch command.action {
        case "inspect":
            break
        case "tap":
            let query = query(in: app, kind: command.kind)
            let target = command.label.map {
                query.matching(NSPredicate(format: "label == %@ OR identifier == %@", $0, $0))
            } ?? query
            let element = target.element(boundBy: command.index ?? 0)
            XCTAssertTrue(element.waitForExistence(timeout: 20), "Observed native control must exist.")
            XCTAssertTrue(element.isHittable, "Observed native control must be hittable.")
            element.tap()
        case "tapPoint":
            let point = try normalizedPoint(command.x, command.y)
            app.coordinate(withNormalizedOffset: point).tap()
        case "type":
            let value = try XCTUnwrap(command.text)
            let target = query(in: app, kind: command.kind ?? "textView").element(boundBy: command.index ?? 0)
            XCTAssertTrue(target.waitForExistence(timeout: 20))
            target.tap()
            target.typeText(value)
        case "typeFocused":
            app.typeText(try XCTUnwrap(command.text))
        case "drag":
            let from = app.coordinate(withNormalizedOffset: try normalizedPoint(command.x, command.y))
            let to = app.coordinate(withNormalizedOffset: try normalizedPoint(command.toX, command.toY))
            from.press(forDuration: 0.15, thenDragTo: to)
        case "swipeUp":
            app.swipeUp()
        case "swipeDown":
            app.swipeDown()
        case "backgroundAndReturn":
            XCUIDevice.shared.press(.home)
            XCTAssertTrue(app.wait(for: .runningBackground, timeout: 15) || app.state == .runningBackgroundSuspended)
            app.activate()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        case "relaunch":
            app.terminate()
            let language = command.language ?? "en"
            app.launchArguments = ["-AppleLanguages", "(\(language))", "-AppleLocale", language == "he" ? "he_IL" : "en_US"]
            app.launchEnvironment["ANYTYPE_LOG_LEVEL"] = "*=fatal;anytype*=error"
            app.launchEnvironment["GODEBUG"] = "asyncpreemptoff=1"
            app.launch()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        default:
            XCTFail("Unknown external automation command")
        }
        if let label = command.expectedLabel {
            let target = app.descendants(matching: .any)
                .matching(NSPredicate(format: "label == %@ OR identifier == %@", label, label)).firstMatch
            XCTAssertTrue(target.waitForExistence(timeout: 30), "The expected original UI must become available.")
        }
        print("STOCK_REFERENCE_APP bundle=io.anytype.app.dev state=\(app.state.rawValue) frame=\(app.frame)")
        if command.inspect ?? true {
            print("STOCK_REFERENCE_TREE_BEGIN")
            print(app.debugDescription)
            print("STOCK_REFERENCE_TREE_END")
        }
        if command.capture ?? true {
            let attachment = XCTAttachment(screenshot: app.screenshot())
            attachment.name = command.name ?? "official-anytype-native-screen"
            attachment.lifetime = .keepAlways
            add(attachment)
        }
        print("STOCK_REFERENCE_COMMAND_COMPLETED action=\(command.action)")
    }

    @MainActor
    private func query(in app: XCUIApplication, kind: String?) -> XCUIElementQuery {
        switch kind {
        case "textView": return app.textViews
        case "textField": return app.textFields
        case "staticText": return app.staticTexts
        case "cell": return app.cells
        case "other": return app.otherElements
        default: return app.buttons
        }
    }

    private func normalizedPoint(_ x: Double?, _ y: Double?) throws -> CGVector {
        let x = try XCTUnwrap(x), y = try XCTUnwrap(y)
        XCTAssertTrue(x.isFinite && y.isFinite && (0...1).contains(x) && (0...1).contains(y))
        return CGVector(dx: x, dy: y)
    }
}

extension StockReferenceUITests {
    /// One live external automation session. Commands/results belong only to
    /// this XCTest runner's Documents directory, never the tested App's data.
    @MainActor
    func testInteractiveSession() async throws {
        continueAfterFailure = false
        let sessionID = try XCTUnwrap(ProcessInfo.processInfo.environment["STOCK_REFERENCE_SESSION"])
        XCTAssertNotNil(sessionID.range(of: "^[A-Za-z0-9-]{1,64}$", options: .regularExpression))
        let documents = try XCTUnwrap(FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first)
        let root = documents.appendingPathComponent("StockReferenceSession-" + sessionID, isDirectory: true)
        let pending = root.appendingPathComponent("pending", isDirectory: true)
        let delivered = root.appendingPathComponent("delivered", isDirectory: true)
        let results = root.appendingPathComponent("results", isDirectory: true)
        for directory in [pending, delivered, results] {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        }
        let app = XCUIApplication(bundleIdentifier: "io.anytype.app.dev")
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launchEnvironment["ANYTYPE_LOG_LEVEL"] = "*=fatal;anytype*=error"
        app.launchEnvironment["GODEBUG"] = "asyncpreemptoff=1"
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        let ready: [String: Any] = ["session": sessionID, "runnerDocuments": documents.path,
            "targetBundle": "io.anytype.app.dev", "scope": "External native UI automation only"]
        try JSONSerialization.data(withJSONObject: ready, options: [.prettyPrinted, .sortedKeys])
            .write(to: root.appendingPathComponent("ready.json"), options: .atomic)
        print("STOCK_REFERENCE_SESSION_READY \(root.path)")
        let started = Date()
        while Date().timeIntervalSince(started) < 1200 {
            let commands = try FileManager.default.contentsOfDirectory(at: pending, includingPropertiesForKeys: nil)
                .filter { $0.pathExtension == "json" }.sorted { $0.lastPathComponent < $1.lastPathComponent }
            guard let file = commands.first else {
                try await Task.sleep(for: .milliseconds(250))
                continue
            }
            let id = file.deletingPathExtension().lastPathComponent
            XCTAssertNotNil(id.range(of: "^[0-9]{3}-[a-z0-9-]+$", options: .regularExpression))
            let command = try JSONDecoder().decode(Command.self, from: Data(contentsOf: file))
            try FileManager.default.moveItem(at: file, to: delivered.appendingPathComponent(file.lastPathComponent))
            print("STOCK_REFERENCE_SESSION_ACTION \(id) \(command.action)")
            if command.action == "finish" {
                try JSONSerialization.data(withJSONObject: ["id": id, "action": "finish", "completed": true], options: [.prettyPrinted, .sortedKeys])
                    .write(to: results.appendingPathComponent(id + ".json"), options: .atomic)
                print("STOCK_REFERENCE_SESSION_FINISHED")
                return
            }
            try performSessionCommand(command, app: app)
            if let label = command.expectedLabel {
                let target = app.descendants(matching: .any)
                    .matching(NSPredicate(format: "label == %@ OR identifier == %@", label, label)).firstMatch
                XCTAssertTrue(target.waitForExistence(timeout: 30), "The expected original UI must become available.")
            }
            var result: [String: Any] = ["id": id, "action": command.action, "completed": true,
                "appBundle": "io.anytype.app.dev", "appState": app.state.rawValue,
                "sourceCommit": "7f4faf14b1d14274564a182c223d408527ce028f", "launchArguments": app.launchArguments,
                "frame": NSCoder.string(for: app.frame), "observedUTC": ISO8601DateFormatter().string(from: Date())]
            if command.inspect ?? true { result["accessibilityTree"] = app.debugDescription }
            if command.capture ?? true {
                let screenshot = app.screenshot()
                let imageName = id + ".png"
                try screenshot.pngRepresentation.write(to: results.appendingPathComponent(imageName), options: .atomic)
                result["nativeScreenshot"] = imageName
                let attachment = XCTAttachment(screenshot: screenshot)
                attachment.name = command.name ?? id
                attachment.lifetime = .keepAlways
                add(attachment)
            }
            try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
                .write(to: results.appendingPathComponent(id + ".json"), options: .atomic)
            print("STOCK_REFERENCE_SESSION_COMPLETED \(id)")
        }
        XCTFail("The bounded external automation session reached its controller deadline.")
    }

    @MainActor
    private func performSessionCommand(_ command: Command, app: XCUIApplication) throws {
        switch command.action {
        case "inspect": break
        case "tap":
            let query = query(in: app, kind: command.kind)
            let target = command.label.map { query.matching(NSPredicate(format: "label == %@ OR identifier == %@", $0, $0)) } ?? query
            let element = target.element(boundBy: command.index ?? 0)
            XCTAssertTrue(element.waitForExistence(timeout: 20))
            XCTAssertTrue(element.isHittable)
            element.tap()
        case "tapPoint":
            app.coordinate(withNormalizedOffset: try normalizedPoint(command.x, command.y)).tap()
        case "type":
            let target = query(in: app, kind: command.kind ?? "textView").element(boundBy: command.index ?? 0)
            XCTAssertTrue(target.waitForExistence(timeout: 20))
            target.tap()
            target.typeText(try XCTUnwrap(command.text))
        case "typeFocused":
            app.typeText(try XCTUnwrap(command.text))
        case "drag":
            app.coordinate(withNormalizedOffset: try normalizedPoint(command.x, command.y))
                .press(forDuration: 0.15, thenDragTo: app.coordinate(withNormalizedOffset: try normalizedPoint(command.toX, command.toY)))
        case "swipeUp": app.swipeUp()
        case "swipeDown": app.swipeDown()
        case "backgroundAndReturn":
            XCUIDevice.shared.press(.home)
            XCTAssertTrue(app.wait(for: .runningBackground, timeout: 15) || app.state == .runningBackgroundSuspended)
            app.activate()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        case "relaunch":
            app.terminate()
            let language = command.language ?? "en"
            app.launchArguments = ["-AppleLanguages", "(\(language))", "-AppleLocale", language == "he" ? "he_IL" : "en_US"]
            app.launchEnvironment["ANYTYPE_LOG_LEVEL"] = "*=fatal;anytype*=error"
            app.launchEnvironment["GODEBUG"] = "asyncpreemptoff=1"
            app.launch()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        default: XCTFail("Unknown external automation command")
        }
    }
}
