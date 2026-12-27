import Foundation
import CryptoKit
import UIKit
import XCTest

/// Real UIKit selection/menu/UIAlert journey against a fresh native account.
/// No test code calls service.prepare/apply or sets a selection in the app process.
@MainActor
final class SemanticAnchorPage154MountedUITests: XCTestCase {
    private let app = XCUIApplication(bundleIdentifier: "io.anytype.app")
    private var fixture: Fixture!
    private var environment: [String: String] = [:]

    private func prepareTest() throws {
        continueAfterFailure = false
        let env = ProcessInfo.processInfo.environment
        XCTAssertEqual(env["PINKHA_SEMANTIC_MOUNTED_TESTING"], "1")
        XCTAssertEqual(env["PINKHA_SIMULATOR_UI_DISPOSABLE"], "1")
        guard env["PINKHA_SEMANTIC_MOUNTED_TESTING"] == "1",
              env["PINKHA_SIMULATOR_UI_DISPOSABLE"] == "1" else {
            throw Failure.invalidFixture
        }
        let raw = try XCTUnwrap(env["PINKHA_SEMANTIC_MOUNTED_FIXTURE_JSON"])
        XCTAssertLessThanOrEqual(raw.utf8.count, 65_536)
        fixture = try JSONDecoder().decode(Fixture.self, from: Data(raw.utf8))
        XCTAssertEqual(fixture.text, "Anchor")
        XCTAssertEqual(fixture.excludedText, "Unselected " + fixture.nonce)
        XCTAssertNotEqual(fixture.blockID, fixture.excludedBlockID)
        environment = ["PINKHA_SEMANTIC_MOUNTED_UI": "1", "PINKHA_SIMULATOR_UI_DISPOSABLE": "1",
            "PINKHA_UI27_ROUTE_OBSERVATION": "1"]
        for (key, value) in [
            ("SOURCE_SHA", fixture.sourceSHA), ("RUN_ID", fixture.runID),
            ("RUN_ATTEMPT", fixture.runAttempt), ("NONCE", fixture.nonce)
        ] {
            XCTAssertEqual(value, env["PINKHA_SEMANTIC_MOUNTED_" + key])
            environment["PINKHA_SEMANTIC_MOUNTED_" + key] = value
        }
        app.launchArguments = ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        XCUIDevice.shared.orientation = .portrait
    }

    func testActualTextSelectionCancelThenCreateAndColdReopen() throws {
        try prepareTest()
        try launchAndOpen(phase: "capture")
        try waitForPhase("READY")
        let initial = try currentReceipt()
        try verifyOwner(initial)
        XCTAssertEqual(initial.preparations, 0)
        XCTAssertEqual(initial.applyAttempts, 0)
        let originalPID = initial.processID
        let originalGeneration = try XCTUnwrap(initial.generation)
        XCTAssertNotEqual(originalPID, fixture.preparationProcessID)

        try selectRealWordAndChooseAnchor()
        try waitForPhase("CANCEL_CONFIRMATION_VISIBLE")
        let first = try currentReceipt()
        XCTAssertEqual(first.preparations, 1)
        XCTAssertEqual(first.applyAttempts, 0)
        try requireSelection(first)
        let confirmation = app.alerts.firstMatch
        try requireHittable(confirmation)
        XCTAssertTrue(confirmation.staticTexts["Create an anchor for this text?"].exists)
        attach("semantic-anchor-actual-selection-and-cancel-confirmation")
        try tap(confirmation.buttons["Cancel"])
        try waitForPhase("CANCELLED_UNCHANGED")
        let cancelled = try currentReceipt()
        try verifyOwner(cancelled)
        XCTAssertEqual(cancelled.cancellations, 1)
        XCTAssertEqual(cancelled.applyAttempts, 0)
        XCTAssertEqual(cancelled.documentPublications, 0)
        let before = try XCTUnwrap(Data(base64Encoded: fixture.beforeBlockBase64))
        XCTAssertEqual(cancelled.cancelNativeBlockSHA256, digest(before))

        try selectRealWordAndChooseAnchor()
        try waitForPhase("CREATE_CONFIRMATION_VISIBLE")
        let second = try currentReceipt()
        XCTAssertEqual(second.preparations, 2)
        XCTAssertEqual(second.applyAttempts, 0)
        try requireSelection(second)
        try requireHittable(confirmation)
        attach("semantic-anchor-actual-create-confirmation")
        try tap(confirmation.buttons["Create text anchor"])
        try waitForPhase("PASS_CAPTURE_MOUNTED")
        let captured = try currentReceipt()
        try verifyOwner(captured)
        XCTAssertEqual(captured.processID, originalPID)
        XCTAssertEqual(captured.generation, originalGeneration)
        XCTAssertEqual(captured.preparations, 2)
        XCTAssertEqual(captured.cancellations, 1)
        XCTAssertEqual(captured.applyAttempts, 1)
        XCTAssertEqual(captured.documentPublications, 1)
        XCTAssertEqual(captured.publicationGeneration, originalGeneration)
        XCTAssertEqual(Set(captured.checks.keys), [
            "actualEditorAndInputMounted", "actualUserSelection", "cancelNativeUnchanged", "explicitApplyOnce",
            "ordinaryDocumentPublication", "renderedBeforeIndependentReadback", "nativeReceiptVerified",
            "nonMarkAndExcludedBlockUnchanged", "middlewareLoggingDisabled"
        ])
        XCTAssertTrue(captured.checks.values.allSatisfy { $0 })
        let native = try XCTUnwrap(captured.native)
        XCTAssertNotEqual(native.marker, try XCTUnwrap(captured.cancelledMarker))
        XCTAssertFalse(native.changeID.isEmpty)
        for hash in [native.nativeChangeSHA256, native.beforeTextMarksSHA256, native.afterTextMarksSHA256] {
            XCTAssertNotNil(hash.range(of: "^[0-9a-f]{64}$", options: .regularExpression))
        }
        try requireRendered(captured, marker: native.marker)
        try tap(app.alerts.firstMatch.buttons["Done"])
        try requireHittable(sourceText)
        XCTAssertEqual(sourceText.value as? String, fixture.text)
        XCTAssertTrue(app.textViews.matching(NSPredicate(format: "value == %@", fixture.excludedText)).firstMatch.exists)
        attachReceipt("semantic-anchor-mounted-capture-receipt", captured)
        attach("semantic-anchor-created-in-actual-editor")

        // New app process, same persisted account/page. No new Create action.
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 20))
        try launchAndOpen(phase: "reopen")
        try waitForPhase("PASS_COLD_REOPEN_MOUNTED")
        let reopened = try currentReceipt()
        try verifyOwner(reopened)
        XCTAssertNotEqual(reopened.processID, originalPID)
        XCTAssertNotEqual(reopened.processID, fixture.preparationProcessID)
        XCTAssertEqual(reopened.captureProcessID, originalPID)
        XCTAssertNotEqual(reopened.generation, originalGeneration)
        XCTAssertEqual(reopened.native, native)
        XCTAssertEqual(reopened.afterBlockBase64, captured.afterBlockBase64)
        XCTAssertEqual(reopened.documentMarksBase64, captured.documentMarksBase64)
        XCTAssertEqual(reopened.preparations, 0)
        XCTAssertEqual(reopened.applyAttempts, 0)
        XCTAssertEqual(reopened.documentPublications, 0)
        XCTAssertNotNil(try XCTUnwrap(reopened.captureReceiptSHA256).range(of: "^[0-9a-f]{64}$", options: .regularExpression))
        XCTAssertEqual(Set(reopened.checks.keys), ["actualEditorAndInputMounted", "distinctColdProcessAndGeneration",
            "persistedNativeBlockIdentical", "renderedBeforeIndependentReadback", "excludedBlockUnchanged",
            "noNewApply", "middlewareLoggingDisabled"])
        XCTAssertTrue(reopened.checks.values.allSatisfy { $0 })
        try requireRendered(reopened, marker: native.marker)
        try requireHittable(sourceText)
        attachReceipt("semantic-anchor-mounted-cold-reopen-receipt", reopened)
        attach("semantic-anchor-persisted-in-cold-editor")
    }

    func testRecoveryAddSourceDismissalThenCopyPassageLink() throws {
        try prepareTest()
        try launchAndOpen(phase: "capture", recordStartup: false)
        try waitForPhase("READY")
        let initial = try currentReceipt()
        try verifyOwner(initial)
        XCTAssertEqual(initial.preparations, 0)
        XCTAssertEqual(initial.applyAttempts, 0)

        try selectRealWordAndChooseRecoveryAction("Add source")
        try waitForPhase("CANCEL_CONFIRMATION_VISIBLE")
        let prepared = try currentReceipt()
        try requireSelection(prepared)
        XCTAssertEqual(prepared.preparations, 1)
        XCTAssertEqual(prepared.applyAttempts, 0)

        let sheets = app.descendants(matching: .any).matching(identifier: "torah-sources-search-sheet")
        let sheet = sheets.firstMatch
        XCTAssertTrue(sheet.waitForExistence(timeout: 15))
        XCTAssertEqual(sheets.count, 1)
        XCTAssertFalse(app.alerts.staticTexts["Create an anchor for this text?"].exists)
        try dismissRecoverySourcePicker(sheet)
        XCTAssertTrue(sheet.waitForNonExistence(timeout: 15))
        try waitForPhase("CANCELLED_UNCHANGED")
        let cancelled = try currentReceipt()
        try verifyOwner(cancelled)
        XCTAssertEqual(cancelled.cancellations, 1)
        XCTAssertEqual(cancelled.applyAttempts, 0)
        XCTAssertEqual(cancelled.documentPublications, 0)
        let before = try XCTUnwrap(Data(base64Encoded: fixture.beforeBlockBase64))
        XCTAssertEqual(cancelled.cancelNativeBlockSHA256, digest(before))

        let previousChange = UIPasteboard.general.changeCount
        try selectRealWordAndChooseRecoveryAction("Copy link to passage")
        try waitForPhase("PASS_CAPTURE_MOUNTED")
        let captured = try currentReceipt()
        try verifyOwner(captured)
        try requireSelection(captured)
        XCTAssertFalse(app.alerts.staticTexts["Create an anchor for this text?"].exists)
        XCTAssertEqual(captured.processID, initial.processID)
        XCTAssertEqual(captured.generation, initial.generation)
        XCTAssertEqual(captured.preparations, 2)
        XCTAssertEqual(captured.cancellations, 1)
        XCTAssertEqual(captured.applyAttempts, 1)
        XCTAssertEqual(captured.documentPublications, 1)
        XCTAssertEqual(captured.publicationGeneration, initial.generation)
        XCTAssertEqual(captured.checks["nativeReceiptVerified"], true)
        XCTAssertEqual(captured.checks["nonMarkAndExcludedBlockUnchanged"], true)
        let native = try XCTUnwrap(captured.native)
        XCTAssertNotEqual(native.marker, try XCTUnwrap(captured.cancelledMarker))
        try requireRendered(captured, marker: native.marker)
        try requireCopiedPassage(native, after: previousChange)
    }

    private func requireCopiedPassage(_ native: Native, after change: Int) throws {
        // The UI runner does not link PinkhaKit. Check the canonical v1 wire form independently.
        func component(_ value: String) -> String {
            Data(value.utf8).base64EncodedString()
                .replacingOccurrences(of: "+", with: "-")
                .replacingOccurrences(of: "/", with: "_")
                .replacingOccurrences(of: "=", with: "")
        }
        let id = try XCTUnwrap(UUID(uuidString: native.anchorID))
        let expected = "pinkha-anchor://v1/\(component(fixture.spaceID))/\(component(fixture.objectID))/"
            + id.uuidString.lowercased()
        XCTAssertTrue(native.marker == expected, "The native marker targets a different passage")
        let board = UIPasteboard.general
        let deadline = Date().addingTimeInterval(5)
        while board.changeCount == change && Date() < deadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        guard board.changeCount != change else { return XCTFail("The copy action did not update the clipboard") }
        XCTAssertTrue(board.numberOfItems == 1 && board.url?.absoluteString == native.marker,
                      "The clipboard must contain the exact URL of the new passage")
    }

    private func dismissRecoverySourcePicker(_ sheet: XCUIElement) throws {
        let panel = sheet.frame
        let viewport = app.frame
        guard !panel.isEmpty, !panel.isInfinite, viewport.contains(panel) else {
            XCTFail("The native source picker has no valid frame inside the app")
            return
        }
        let leftMargin = panel.minX - viewport.minX
        let rightMargin = viewport.maxX - panel.maxX
        let outsideX = rightMargin >= leftMargin
            ? panel.maxX + rightMargin / 2
            : viewport.minX + leftMargin / 2
        let outside = CGPoint(x: outsideX, y: panel.midY)
        let dismissRegions = app.otherElements.matching(NSPredicate(
            format: "identifier == %@ AND label == %@", "PopoverDismissRegion", "dismiss popup"))
        // The centered iPad presentation exposes UIKit's outside dismissal area.
        if max(leftMargin, rightMargin) >= 44,
           viewport.contains(outside), !panel.contains(outside),
           dismissRegions.allElementsBoundByIndex.contains(where: { $0.exists && $0.frame.contains(outside) }) {
            app.coordinate(withNormalizedOffset: .zero)
                .withOffset(CGVector(dx: outside.x - viewport.minX, dy: outside.y - viewport.minY))
                .tap()
            if sheet.waitForNonExistence(timeout: 4) { return }
        }
        // A full-width sheet uses the same native pull-down as the source continuation.
        try dismissSemanticSourceSheet()
    }

    private func selectRealWordAndChooseRecoveryAction(_ title: String) throws {
        try requireHittable(sourceText)
        sourceText.tap()
        sourceText.doubleTap()
        let label = NSPredicate(format: "label == %@", title)
        // Standard Cut and Copy controls may be on a different menu page.
        let editMenus = app.collectionViews.containing(.button, identifier: title)
        let nextPages = app.buttons.matching(NSPredicate(format: "label == %@", "Next Page"))
        for page in 0..<4 {
            let menuItems = app.menuItems.matching(label)
            let item = menuItems.firstMatch
            if item.waitForExistence(timeout: 1), item.isHittable, item.isEnabled, menuItems.count == 1 {
                item.tap()
                return
            }
            let menu = editMenus.firstMatch
            let items = menu.cells.buttons.matching(label)
            let target = items.firstMatch
            if target.waitForExistence(timeout: 2), editMenus.count == 1, items.count == 1,
               target.isEnabled, let point = recoveryMenuTouchPoint(target, in: menu) {
                if target.isHittable { target.tap() }
                else { point.tap() }
                return
            }
            guard page < 3 else { break }
            let next = nextPages.firstMatch
            guard next.waitForExistence(timeout: 3), next.isHittable, nextPages.count == 1 else { break }
            try tap(next)
        }
        throw StartupFailure.admission("native-menu-action-not-hittable: " + title)
    }

    private func recoveryMenuTouchPoint(_ target: XCUIElement, in menu: XCUIElement) -> XCUICoordinate? {
        let window = app.windows.firstMatch
        guard window.exists else { return nil }
        let bounds = window.frame
        let frame = target.frame
        guard [bounds.minX, bounds.minY, bounds.width, bounds.height,
               frame.minX, frame.minY, frame.width, frame.height].allSatisfy({ $0.isFinite }),
              !bounds.isEmpty, !frame.isEmpty, bounds.contains(frame), menu.frame.contains(frame) else { return nil }
        return window.coordinate(withNormalizedOffset: CGVector(
            dx: (frame.midX - bounds.minX) / bounds.width,
            dy: (frame.midY - bounds.minY) / bounds.height))
    }

    private var sourceText: XCUIElement {
        app.textViews.matching(NSPredicate(format: "value == %@", fixture.text)).firstMatch
    }
    private var status: XCUIElement { app.staticTexts["pinkha.semanticAnchor.mounted-status"].firstMatch }

    private func launchAndOpen(phase: String, recordStartup: Bool = true) throws {
        if app.state != .notRunning { app.terminate() }
        app.launchEnvironment = environment.merging(["PINKHA_SEMANTIC_MOUNTED_PHASE": phase]) { _, next in next }
        app.launch()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        let home = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier == %@ OR label == %@ OR identifier == %@ OR label == %@",
            "SpaceHub", "SpaceHub", "NewSpaceButton", "NewSpaceButton")).firstMatch
        try admitNativeStartup(home: home, phase: phase, recordStartup: recordStartup)
        var route = URLComponents()
        route.scheme = "anytype"; route.host = "object"
        route.queryItems = [URLQueryItem(name: "objectId", value: fixture.objectID),
                            URLQueryItem(name: "spaceId", value: fixture.spaceID)]
        XCUIDevice.shared.system.open(try XCTUnwrap(route.url))
        try requireHittable(sourceText, timeout: 45)
    }


    // One original 60-second startup admission budget. Synchronous XCTest
    // queries may return later; every successful admission is checked again.
    private func admitNativeStartup(home: XCUIElement, phase: String, recordStartup: Bool = true) throws {
        let started = ProcessInfo.processInfo.systemUptime
        let deadline = started + 60
        var trace: [String: Any] = [
            "protocol": "pinkha-page154-native-startup-warning-v1",
            "phase": phase, "sourceSHA": fixture.sourceSHA, "runID": fixture.runID, "runAttempt": fixture.runAttempt,
            "nonce": fixture.nonce, "budgetSeconds": 60, "continueTaps": 0,
            "status": "STARTED"
        ]
        func remaining() throws -> TimeInterval {
            let value = deadline - ProcessInfo.processInfo.systemUptime
            guard value > 0 else { throw StartupFailure.admission("startup-deadline") }
            return value
        }
        func require(_ condition: Bool, _ name: String) throws {
            guard condition else { throw StartupFailure.admission(name) }
            _ = try remaining()
        }
        func attachTrace() {
            trace["elapsedSeconds"] = ProcessInfo.processInfo.systemUptime - started
            if let data = try? JSONSerialization.data(withJSONObject: trace, options: [.sortedKeys]) {
                let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
                attachment.name = "semantic-anchor-native-startup-" + phase
                attachment.lifetime = .keepAlways
                add(attachment)
            }
        }
        defer { if recordStartup { attachTrace() } }
        do {
            try require(phase == "capture" || phase == "reopen", "unexpected-startup-phase")
            let alerts = app.alerts.matching(NSPredicate(format: "label == %@", "Warning"))
            let warning = alerts.firstMatch
            if phase == "capture" {
                try require(warning.waitForExistence(timeout: remaining()), "native-warning-missing")
                try require(alerts.count == 1 && app.alerts.count == 1, "native-warning-not-unique")
                let text = "You launch app with a unstable middleware. Don't use your production vault. Your vault may be broken."
                let messages = warning.staticTexts.matching(NSPredicate(format: "label == %@", text))
                let proceed = warning.buttons.matching(NSPredicate(format: "label == %@", "Continue with current vault"))
                let logout = warning.buttons.matching(NSPredicate(format: "label == %@", "Logout from current vault"))
                try require(messages.count == 1 && messages.firstMatch.exists, "native-warning-message-differs")
                try require(warning.buttons.count == 2 && proceed.count == 1 && logout.count == 1,
                            "native-warning-actions-differ")
                let button = proceed.firstMatch
                try require(button.exists && button.isEnabled && button.isHittable, "native-continue-not-hittable")
                trace["exactWarningObserved"] = true
                if recordStartup {
                    let hierarchy = XCTAttachment(string: app.debugDescription)
                    hierarchy.name = "semantic-anchor-native-startup-warning-ax"
                    hierarchy.lifetime = .keepAlways
                    add(hierarchy)
                    attach("semantic-anchor-native-startup-warning")
                }
                _ = try remaining()
                button.tap()
                trace["continueTaps"] = 1
                _ = try remaining()
                try require(warning.waitForNonExistence(timeout: remaining()), "native-warning-not-dismissed")
            }
            try require(home.waitForExistence(timeout: remaining()), "home-not-ready")
            try require(!warning.exists, "native-warning-remained-or-returned")
            trace["admittedElapsedSeconds"] = 60 - (try remaining())
            trace["status"] = "HOME_READY"
        } catch {
            trace["status"] = "FAIL"
            trace["firstError"] = String(describing: error)
            throw error
        }
    }

    private enum StartupFailure: Error { case admission(String) }

    private func selectRealWordAndChooseAnchor() throws {
        try requireHittable(sourceText)
        // Native touch actions only. The observer independently requires the
        // actual selected UTF-16 range to cover exactly this single word.
        sourceText.tap()
        sourceText.doubleTap()
        let started = ProcessInfo.processInfo.systemUptime
        let deadline = started + 20
        let matches = app.descendants(matching: .menuItem).matching(
            NSPredicate(format: "label == %@", "Create text anchor"))
        enum MenuFailure: Error { case admission(String) }
        var trace: [String: Any] = [
            "protocol": "pinkha-page154-menu-selection-v1",
            "sourceSHA": fixture.sourceSHA, "runID": fixture.runID,
            "runAttempt": fixture.runAttempt, "nonce": fixture.nonce,
            "budgetSeconds": 20, "tapAttempts": 0, "status": "STARTED"
        ]
        var traceAttached = false
        func remaining() throws -> TimeInterval {
            let value = deadline - ProcessInfo.processInfo.systemUptime
            guard value > 0 else { throw MenuFailure.admission("menu-deadline") }
            return value
        }
        func actionable() -> [XCUIElement] {
            let all = matches.allElementsBoundByIndex
            let ready = all.filter { $0.exists && $0.isEnabled && $0.isHittable }
            trace["matchingElements"] = all.count
            trace["actionableElements"] = ready.count
            return ready
        }
        func attachTrace() {
            guard !traceAttached else { return }
            trace["elapsedSeconds"] = ProcessInfo.processInfo.systemUptime - started
            if let data = try? JSONSerialization.data(withJSONObject: trace, options: [.sortedKeys]) {
                let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
                attachment.name = "semantic-anchor-menu-selection"
                attachment.lifetime = .keepAlways
                add(attachment)
                traceAttached = true
            }
        }
        func attachMenu(_ phase: String) {
            let hierarchy = XCTAttachment(string: app.debugDescription)
            hierarchy.name = "semantic-anchor-menu-" + phase + "-ax"
            hierarchy.lifetime = .keepAlways
            add(hierarchy)
            attach("semantic-anchor-menu-" + phase)
        }
        defer { attachTrace() }
        do {
            var ambiguous = false
            let expected = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                let ready = actionable()
                if ready.count > 1 { ambiguous = true }
                return !ready.isEmpty
            }, object: app)
            let result = XCTWaiter.wait(for: [expected], timeout: try remaining())
            trace["waitResult"] = String(describing: result)
            guard result == .completed else { throw MenuFailure.admission("menu-not-ready") }
            guard !ambiguous else { throw MenuFailure.admission("menu-action-ambiguous") }
            _ = try remaining()
            attachMenu("before-tap")
            // Diagnostic queries share the original admission deadline. Re-read
            // the live exact-label candidates before the single native tap.
            let ready = actionable()
            guard ready.count == 1 else { throw MenuFailure.admission("menu-action-not-unique") }
            let create = ready[0]
            guard create.exists && create.isEnabled && create.isHittable else {
                throw MenuFailure.admission("menu-action-no-longer-hittable")
            }
            trace["elementType"] = String(describing: create.elementType)
            trace["frame"] = String(describing: create.frame)
            trace["identifier"] = create.identifier
            trace["label"] = create.label
            trace["admittedElapsedSeconds"] = 20 - (try remaining())
            trace["tapAttempts"] = 1
            create.tap()
            trace["tapReturned"] = true
            trace["status"] = "TAPPED"
        } catch {
            trace["status"] = "FAIL"
            trace["firstError"] = String(describing: error)
            // Preserve the admission failure before optional private diagnostics.
            attachTrace()
            attachMenu("failure")
            throw error
        }
    }

    private func tap(_ element: XCUIElement) throws {
        try requireHittable(element); element.tap()
    }
    private func requireHittable(_ element: XCUIElement, timeout: TimeInterval = 20) throws {
        let expected = XCTNSPredicateExpectation(predicate: NSPredicate(format: "exists == true AND hittable == true"), object: element)
        XCTAssertEqual(XCTWaiter.wait(for: [expected], timeout: timeout), .completed)
    }
    private func waitForPhase(_ value: String) throws {
        let expected = XCTNSPredicateExpectation(predicate: NSPredicate(format: "exists == true AND label IN %@", [value, "MOUNTED_FAIL"]), object: status)
        XCTAssertEqual(XCTWaiter.wait(for: [expected], timeout: 45), .completed)
        XCTAssertEqual(status.label, value)
    }
    private func currentReceipt() throws -> Receipt {
        let raw = try XCTUnwrap(status.value as? String)
        XCTAssertLessThanOrEqual(raw.utf8.count, 65_536)
        return try JSONDecoder().decode(Receipt.self, from: Data(raw.utf8))
    }
    private func verifyOwner(_ value: Receipt) throws {
        XCTAssertEqual(value.protocolName, "pinkha-semantic-page154-mounted-v1")
        XCTAssertEqual(value.sourceSHA, fixture.sourceSHA); XCTAssertEqual(value.runID, fixture.runID)
        XCTAssertEqual(value.runAttempt, fixture.runAttempt); XCTAssertEqual(value.nonce, fixture.nonce)
        XCTAssertEqual(value.accountID, fixture.accountID); XCTAssertEqual(value.spaceID, fixture.spaceID)
        XCTAssertEqual(value.objectID, fixture.objectID); XCTAssertEqual(value.blockID, fixture.blockID)
        XCTAssertEqual(value.excludedBlockID, fixture.excludedBlockID)
        XCTAssertEqual(value.preparationProcessID, fixture.preparationProcessID)
        XCTAssertGreaterThan(value.processID, 0); XCTAssertNil(value.failure)
    }
    private func requireSelection(_ value: Receipt) throws {
        let selected = try XCTUnwrap(value.selection)
        XCTAssertEqual(selected.blockID, fixture.blockID)
        XCTAssertEqual(selected.location, 0); XCTAssertEqual(selected.length, fixture.text.utf16.count)
        XCTAssertEqual(selected.visibleTextSHA256, digest(Data(fixture.text.utf8)))
    }
    private func requireRendered(_ value: Receipt, marker: String) throws {
        let links = try XCTUnwrap(value.renderedLinks)
        XCTAssertEqual(links, [Link(marker: marker, location: 0, length: fixture.text.utf16.count)])
    }
    private func digest(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
    private func attach(_ name: String) {
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name; attachment.lifetime = .keepAlways; add(attachment)
    }
    private func attachReceipt(_ name: String, _ receipt: Receipt) {
        do {
            let attachment = XCTAttachment(data: try JSONEncoder().encode(receipt), uniformTypeIdentifier: "public.json")
            attachment.name = name; attachment.lifetime = .keepAlways; add(attachment)
        } catch { XCTFail("Could not attach the observed receipt") }
    }
    private enum Failure: Error { case invalidFixture }
    private struct Fixture: Decodable {
        let sourceSHA: String; let runID: String; let runAttempt: String; let nonce: String
        let preparationProcessID: Int
        let accountID: String; let spaceID: String; let objectID: String; let blockID: String; let excludedBlockID: String
        let text: String; let excludedText: String; let beforeBlockBase64: String
    }
    private struct Selection: Codable {
        let blockID: String; let location: Int; let length: Int; let visibleTextSHA256: String
    }
    private struct Link: Codable, Equatable { let marker: String; let location: Int; let length: Int }
    private struct Native: Codable, Equatable {
        let anchorID: String; let marker: String; let changeID: String; let nativeChangeSHA256: String
        let beforeTextMarksSHA256: String; let afterTextMarksSHA256: String
    }
    private struct Receipt: Codable {
        let protocolName: String
        let phase: String; let sourceSHA: String; let runID: String; let runAttempt: String; let nonce: String
        let accountID: String; let spaceID: String; let objectID: String; let blockID: String; let excludedBlockID: String
        let processID: Int; let preparationProcessID: Int; let captureProcessID: Int?
        let generation: String?; let publicationGeneration: String?
        let preparations: Int; let cancellations: Int; let applyAttempts: Int; let documentPublications: Int
        let selection: Selection?; let cancelledMarker: String?; let cancelNativeBlockSHA256: String?
        let native: Native?; let afterBlockBase64: String?; let documentMarksBase64: String?
        let renderedLinks: [Link]?; let captureReceiptSHA256: String?
        let checks: [String: Bool]; let failure: String?
        enum CodingKeys: String, CodingKey {
            case protocolName = "protocol"
            case phase, sourceSHA, runID, runAttempt, nonce, accountID, spaceID, objectID, blockID, excludedBlockID
            case processID, preparationProcessID, captureProcessID, generation, publicationGeneration
            case preparations, cancellations, applyAttempts, documentPublications, selection, cancelledMarker
            case cancelNativeBlockSHA256, native, afterBlockBase64, documentMarksBase64, renderedLinks
            case captureReceiptSHA256, checks, failure
        }
    }
}


// A separate continuation of the accepted native fixture. The original mounted
// Cancel/Create/cold-open journey supplies the receipts. The controller
// must supply its original passed receipts; this test never creates another anchor.
extension SemanticAnchorPage154MountedUITests {
    /// Preparation diagnostic only. It changes no content or association and
    /// cannot stand in for the original link/edit/cold-open acceptance method.
    func testDiagnoseExistingSemanticAnchorFocusAfterSourceDismissal() throws {
        try prepareTest()
        _ = try admitSemanticSourceContinuation(phase: "linked")
        try launchSemanticSourceContinuation(expectedText: "Anchor")
        try openSelectedSemanticSources(text: "Anchor")
        try requireHittable(semanticSourceAssociation("Genesis 1:1"))
        XCTAssertEqual(semanticSourceAssociations("Genesis 1:1").count, 1)
        try dismissSemanticSourceSheet()
        let input = semanticText("Anchor")
        try requireHittable(input)
        input.doubleTap()
        let beforeKey = XCTAttachment(string: app.debugDescription)
        beforeKey.name = "heart-semantic-focus-before-real-key-ax"
        beforeKey.lifetime = .keepAlways; add(beforeKey)
        attach("heart-semantic-focus-before-real-key")
        input.typeKey(.rightArrow, modifierFlags: [])
        input.doubleTap()
        XCTAssertEqual(input.value as? String, "Anchor")
        XCTAssertFalse(semanticSourceSearch.exists)
        attach("heart-semantic-focus-after-real-reselection")
    }

    func testExistingSemanticAnchorSourceLinkEditAndColdReopen() throws {
        try prepareTest()
        let capture = try admitSemanticSourceContinuation(phase: "linked")
        try launchSemanticSourceContinuation(expectedText: "Anchor")
        try openSelectedSemanticSources(text: "Anchor")
        let reference = "Genesis 1:1"
        XCTAssertFalse(semanticSourceAssociation(reference).exists)
        let field = semanticSourceSearch
        try tap(field)
        field.typeText(reference)
        let results = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND label == %@",
            "torah-search-open-", reference))
        try requireHittable(results.firstMatch, timeout: 60)
        XCTAssertEqual(results.count, 1)
        let suffix = String(results.firstMatch.identifier.dropFirst("torah-search-open-".count))
        XCTAssertFalse(suffix.isEmpty)
        let link = app.buttons["torah-search-link-" + suffix]
        try requireHittable(link)
        XCTAssertEqual(link.label, "Link to anchored text")
        attach("heart-semantic-source-real-provider-result")
        try tap(link)
        try requireHittable(semanticSourceAssociation(reference), timeout: 60)
        XCTAssertEqual(semanticSourceAssociations(reference).count, 1)
        attach("heart-semantic-source-canonical-visible-link")
        try dismissSemanticSourceSheet()

        let input = semanticText("Anchor")
        try requireHittable(input)
        let selectionStarted = ProcessInfo.processInfo.systemUptime
        input.doubleTap()
        // Real keyboard Select All replaces the unreliable second double tap.
        // The independent collector requires this same input's passive native
        // full-range observation in the bounded interval before real typing.
        input.typeKey("a", modifierFlags: .command)
        XCTAssertEqual(input.value as? String, "Anchor")
        XCTAssertFalse(semanticSourceSearch.exists)
        let hierarchy = XCTAttachment(string: app.debugDescription)
        hierarchy.name = "heart-semantic-source-replacement-selection-ax"
        hierarchy.lifetime = .keepAlways; add(hierarchy)
        attach("heart-semantic-source-replacement-selection-visual")
        let selection: [String: Any] = [
            "protocol": "heart-semantic-source-real-replacement-selection-v1",
            "sourceSHA": fixture.sourceSHA, "runID": fixture.runID,
            "runAttempt": fixture.runAttempt, "nonce": fixture.nonce,
            "selectionStartedUptime": selectionStarted,
            "beforeTypingUptime": ProcessInfo.processInfo.systemUptime,
            "expectedUTF16Length": 6, "expectedTextSHA256": digest(Data("Anchor".utf8)),
            "realCommandA": true, "programmaticSelectionChanges": 0
        ]
        let evidence = XCTAttachment(data: try JSONSerialization.data(withJSONObject: selection, options: [.sortedKeys]),
                                     uniformTypeIdentifier: "public.json")
        evidence.name = "heart-semantic-source-replacement-selection"
        evidence.lifetime = .keepAlways; add(evidence)
        input.typeText("Changed")
        try requireHittable(semanticText("Changed"))
        XCTAssertEqual(semanticText("Changed").value as? String, "Changed")
        try tap(app.textViews.matching(NSPredicate(format: "value == %@", fixture.excludedText)).firstMatch)
        try openSelectedSemanticSources(text: "Changed", viaExistingLink: true)
        try requireHittable(semanticSourceAssociation(reference), timeout: 60)
        XCTAssertEqual(semanticSourceAssociations(reference).count, 1)
        attach("heart-semantic-source-after-actual-keyboard-edit")
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 20))

        try launchSemanticSourceContinuation(expectedText: "Changed")
        try openSelectedSemanticSources(text: "Changed", viaExistingLink: true)
        try requireHittable(semanticSourceAssociation(reference), timeout: 60)
        XCTAssertEqual(semanticSourceAssociations(reference).count, 1)
        attach("heart-semantic-source-cold-reopen")
        try attachSemanticSourceUIReceipt(phase: "linked", capture: capture)
    }

    func testExistingSemanticAnchorSourceUnlinkAndColdReopen() throws {
        try prepareTest()
        let capture = try admitSemanticSourceContinuation(phase: "unlinked")
        let env = ProcessInfo.processInfo.environment
        let previous = try XCTUnwrap(env["PINKHA_SEMANTIC_SOURCE_LINKED_READBACK_SHA256"])
        XCTAssertNotNil(previous.range(of: "^[0-9a-f]{64}$", options: .regularExpression))
        try launchSemanticSourceContinuation(expectedText: "Changed")
        try openSelectedSemanticSources(text: "Changed", viaExistingLink: true)
        let reference = "Genesis 1:1"
        try requireHittable(semanticSourceAssociation(reference), timeout: 60)
        XCTAssertEqual(semanticSourceAssociations(reference).count, 1)
        let strip = app.descendants(matching: .any).matching(identifier: "torah-existing-associations-strip").firstMatch
        let remove = strip.buttons.matching(NSPredicate(format: "label == %@", "Remove link"))
        try requireHittable(remove.firstMatch)
        XCTAssertEqual(remove.count, 1)
        try tap(remove.firstMatch)
        XCTAssertTrue(semanticSourceAssociation(reference).waitForNonExistence(timeout: 60))
        attach("heart-semantic-source-explicit-unlink")
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 20))
        try launchSemanticSourceContinuation(expectedText: "Changed")
        try openSelectedSemanticSources(text: "Changed", viaExistingLink: true)
        XCTAssertFalse(semanticSourceAssociation(reference).exists)
        XCTAssertTrue(semanticSourceSearch.exists)
        attach("heart-semantic-source-unlink-cold-reopen")
        try attachSemanticSourceUIReceipt(phase: "unlinked", capture: capture)
    }

    private func admitSemanticSourceContinuation(phase: String) throws -> Receipt {
        let env = ProcessInfo.processInfo.environment
        XCTAssertEqual(env["PINKHA_SEMANTIC_SOURCE_UI_PHASE"], phase)
        guard env["PINKHA_SEMANTIC_SOURCE_UI_PHASE"] == phase else { throw Failure.invalidFixture }
        var values: [Receipt] = []
        for (suffix, expectedPhase) in [("CAPTURE", "PASS_CAPTURE_MOUNTED"), ("REOPEN", "PASS_COLD_REOPEN_MOUNTED")] {
            let raw = try XCTUnwrap(env["PINKHA_SEMANTIC_SOURCE_" + suffix + "_JSON"])
            let expectedSHA = try XCTUnwrap(env["PINKHA_SEMANTIC_SOURCE_" + suffix + "_SHA256"])
            let bytes = Data(raw.utf8)
            XCTAssertLessThanOrEqual(bytes.count, 65_536)
            XCTAssertEqual(digest(bytes), expectedSHA)
            let value = try JSONDecoder().decode(Receipt.self, from: bytes)
            try verifyOwner(value)
            XCTAssertEqual(value.phase, expectedPhase)
            XCTAssertFalse(value.checks.isEmpty)
            XCTAssertTrue(value.checks.values.allSatisfy { $0 })
            values.append(value)
        }
        XCTAssertEqual(values[0].native, values[1].native)
        XCTAssertEqual(values[0].afterBlockBase64, values[1].afterBlockBase64)
        XCTAssertNotEqual(values[0].processID, values[1].processID)
        XCTAssertEqual(values[0].applyAttempts, 1)
        XCTAssertEqual(values[0].documentPublications, 1)
        XCTAssertEqual(values[1].applyAttempts, 0)
        XCTAssertEqual(values[1].documentPublications, 0)
        return values[0]
    }

    private func launchSemanticSourceContinuation(expectedText: String) throws {
        if app.state != .notRunning { app.terminate() }
        var launch = environment
        launch["PINKHA_SEMANTIC_MOUNTED_UI"] = "0"
        launch.removeValue(forKey: "PINKHA_SEMANTIC_MOUNTED_PHASE")
        app.launchEnvironment = launch
        app.launch()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30))
        let home = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier == %@ OR label == %@ OR identifier == %@ OR label == %@",
            "SpaceHub", "SpaceHub", "NewSpaceButton", "NewSpaceButton")).firstMatch
        try admitNativeStartup(home: home, phase: "reopen")
        var route = URLComponents()
        route.scheme = "anytype"; route.host = "object"
        route.queryItems = [URLQueryItem(name: "objectId", value: fixture.objectID),
                            URLQueryItem(name: "spaceId", value: fixture.spaceID)]
        XCUIDevice.shared.system.open(try XCTUnwrap(route.url))
        try requireHittable(semanticText(expectedText), timeout: 45)
        XCTAssertEqual(app.textViews.matching(NSPredicate(format: "value == %@", expectedText)).count, 1)
        XCTAssertTrue(app.textViews.matching(NSPredicate(format: "value == %@", fixture.excludedText)).firstMatch.exists)
        XCTAssertFalse(status.exists, "The original mounted observer and receipts must remain inactive and unchanged")
    }

    private func semanticText(_ value: String) -> XCUIElement {
        app.textViews.matching(NSPredicate(format: "value == %@", value)).firstMatch
    }
    private var semanticSourceSearch: XCUIElement {
        app.textFields.matching(identifier: "torah-sources-search-field").firstMatch
    }
    private func semanticSourceAssociations(_ reference: String) -> XCUIElementQuery {
        app.descendants(matching: .any).matching(identifier: "torah-existing-associations-strip").firstMatch
            .buttons.matching(NSPredicate(format: "label CONTAINS %@", reference))
    }
    private func semanticSourceAssociation(_ reference: String) -> XCUIElement {
        semanticSourceAssociations(reference).firstMatch
    }
    private func openSelectedSemanticSources(text: String, viaExistingLink: Bool = false) throws {
        let input = semanticText(text)
        if viaExistingLink {
            // The text view can include blank space outside its actual link.
            // Target the unique accessible semantic Link, including after a
            // cold launch; tapping the container is not a link activation.
            let links = input.links.matching(NSPredicate(format: "label == %@", text))
            guard links.count == 1 else { throw Failure.invalidFixture }
            let link = links.firstMatch
            try requireHittable(link)
            guard link.exists, link.isHittable, link.elementType == .link,
                  link.label == text else { throw Failure.invalidFixture }
            let target = XCTAttachment(string: link.debugDescription)
            target.name = "semantic-source-existing-link-target-ax"
            target.lifetime = .keepAlways; add(target)
            link.tap()
            try admitExistingSemanticLinkOpening()
            return
        }
        // The production link-selection interaction accepts only a real glyph
        // hit. Use its unique accessible Link, not the wide text view or row.
        // The original native menu action and every outcome remain required.
        try requireHittable(input)
        let selectionLinks = input.links.matching(NSPredicate(format: "label == %@", text))
        guard selectionLinks.count == 1 else { throw Failure.invalidFixture }
        let selectionLink = selectionLinks.firstMatch
        try requireHittable(selectionLink)
        let inputFrame = input.frame
        let linkFrame = selectionLink.frame
        guard selectionLink.exists, selectionLink.isEnabled, selectionLink.isHittable,
              selectionLink.elementType == .link, selectionLink.label == text,
              [inputFrame, linkFrame].allSatisfy({ frame in
                  frame.minX.isFinite && frame.minY.isFinite && frame.width.isFinite && frame.height.isFinite
                      && frame.width > 0 && frame.height > 0
              }), inputFrame.contains(linkFrame) else { throw Failure.invalidFixture }
        let selectionTarget = XCTAttachment(string: selectionLink.debugDescription)
        selectionTarget.name = "semantic-source-native-link-selection-target-ax"
        selectionTarget.lifetime = .keepAlways; add(selectionTarget)
        selectionLink.doubleTap()
        let started = ProcessInfo.processInfo.systemUptime
        let deadline = started + 20
        enum MenuFailure: Error { case admission(String) }
        var trace: [String: Any] = ["protocol": "pinkha-semantic-source-menu-v1",
            "budgetSeconds": 20, "sourceSHA": fixture.sourceSHA, "runID": fixture.runID,
            "runAttempt": fixture.runAttempt, "nonce": fixture.nonce, "nextPageTaps": 0,
            "sourceActionTaps": 0, "status": "STARTED"]
        func remaining() throws -> TimeInterval {
            let value = deadline - ProcessInfo.processInfo.systemUptime
            guard value > 0 else { throw MenuFailure.admission("menu-deadline") }
            return value
        }
        func visible(_ labels: [String]) -> [XCUIElement] {
            let predicate = NSPredicate(format: "label IN[c] %@", labels)
            return (app.buttons.matching(predicate).allElementsBoundByIndex
                + app.descendants(matching: .menuItem).matching(predicate).allElementsBoundByIndex)
                .filter { $0.exists && $0.isEnabled && $0.isHittable }
        }
        func attachMenu(_ phase: String) {
            let hierarchy = XCTAttachment(string: app.debugDescription)
            hierarchy.name = "semantic-source-menu-" + phase + "-ax"
            hierarchy.lifetime = .keepAlways
            add(hierarchy)
            attach("semantic-source-menu-" + phase)
        }
        defer {
            trace["elapsedSeconds"] = ProcessInfo.processInfo.systemUptime - started
            if let data = try? JSONSerialization.data(withJSONObject: trace, options: [.sortedKeys]) {
                let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
                attachment.name = "semantic-source-menu-navigation"
                attachment.lifetime = .keepAlways
                add(attachment)
            }
        }
        var action: XCUIElement?
        do {
            var pages = 0
            while action == nil {
                _ = try remaining()
                let sources = visible(["Sources for anchored text"])
                guard sources.count <= 1 else { throw MenuFailure.admission("source-action-ambiguous") }
                if let selected = sources.first { action = selected; break }
                // MiniApps and standard editing actions can occupy the first
                // native menu page. Use the real accessible UIKit next-page
                // control, observed as "Next Page" in the original AX witness.
                // The document toolbar's "More" is unrelated to menu paging.
                let next = visible(["Next Page"])
                guard next.count <= 1 else { throw MenuFailure.admission("next-page-ambiguous") }
                if let button = next.first {
                    guard pages < 3 else { throw MenuFailure.admission("source-action-not-found-in-menu") }
                    attachMenu("page-" + String(pages))
                    _ = try remaining()
                    button.tap()
                    pages += 1
                    trace["nextPageTaps"] = pages
                } else {
                    let ready = NSPredicate { _, _ in
                        !visible(["Sources for anchored text"]).isEmpty
                            || !visible(["Next Page"]).isEmpty
                    }
                    let wait = XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: ready, object: app)],
                                             timeout: try remaining())
                    guard wait == .completed else { throw MenuFailure.admission("source-menu-not-ready") }
                }
            }
            attachMenu("source-action")
            _ = try remaining()
            let admitted = visible(["Sources for anchored text"])
            guard admitted.count == 1 else { throw MenuFailure.admission("source-action-no-longer-unique") }
            action = admitted[0]
            trace["sourceActionTaps"] = 1
            try tap(XCTUnwrap(action))
            trace["status"] = "TAPPED_ORIGINAL_SOURCE_ACTION"
        } catch {
            trace["status"] = "FAIL"
            trace["firstError"] = String(describing: error)
            attachMenu("failure")
            throw error
        }
        try requireHittable(semanticSourceSearch, timeout: 45)
        XCTAssertTrue(app.staticTexts["Sources for anchored text"].exists)
    }
    /// A real tap on the persisted semantic link opens its Sources sheet.
    /// Do not send selection keys to the editor behind that already-open sheet.
    /// The first linking action still uses the original native edit-menu route.
    private func admitExistingSemanticLinkOpening() throws {
        let started = ProcessInfo.processInfo.systemUptime
        let deadline = started + 20
        enum LinkOpeningFailure: Error { case admission(String) }
        var trace: [String: Any] = [
            "protocol": "pinkha-semantic-existing-link-opening-v1",
            "sourceSHA": fixture.sourceSHA, "runID": fixture.runID,
            "runAttempt": fixture.runAttempt, "nonce": fixture.nonce,
            "budgetSeconds": 20, "realSemanticLinkTaps": 1,
            "nativeMenuActionTaps": 0, "selectionKeysSent": 0, "status": "STARTED"
        ]
        defer {
            trace["elapsedSeconds"] = ProcessInfo.processInfo.systemUptime - started
            if let data = try? JSONSerialization.data(withJSONObject: trace, options: [.sortedKeys]) {
                let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
                attachment.name = "semantic-source-existing-link-opening"
                attachment.lifetime = .keepAlways; add(attachment)
            }
        }
        do {
            let sheets = app.descendants(matching: .any).matching(identifier: "torah-sources-search-sheet")
            let titles = app.staticTexts.matching(NSPredicate(format: "label == %@", "Sources for anchored text"))
            let fields = app.textFields.matching(identifier: "torah-sources-search-field")
            let ready = NSPredicate { _, _ in
                guard sheets.count == 1, titles.count == 1, fields.count == 1 else { return false }
                let sheet = sheets.firstMatch, field = fields.firstMatch
                return sheet.exists && sheet.frame.width.isFinite && sheet.frame.height.isFinite
                    && sheet.frame.width > 0 && sheet.frame.height > 0
                    && titles.firstMatch.exists && field.exists && field.isEnabled && field.isHittable
            }
            let result = XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: ready, object: app)], timeout: 20)
            guard result == .completed, ProcessInfo.processInfo.systemUptime <= deadline else {
                throw LinkOpeningFailure.admission("exact-existing-semantic-source-sheet-not-ready")
            }
            XCTAssertTrue(app.staticTexts["Sources for anchored text"].exists)
            trace["admittedElapsedSeconds"] = ProcessInfo.processInfo.systemUptime - started
            trace["status"] = "OPENED_EXISTING_SEMANTIC_LINK"
            let hierarchy = XCTAttachment(string: app.debugDescription)
            hierarchy.name = "semantic-source-existing-link-opening-ax"
            hierarchy.lifetime = .keepAlways; add(hierarchy)
            attach("semantic-source-existing-link-opening")
        } catch {
            trace["status"] = "FAIL"
            trace["firstError"] = String(describing: error)
            let hierarchy = XCTAttachment(string: app.debugDescription)
            hierarchy.name = "semantic-source-existing-link-opening-failure-ax"
            hierarchy.lifetime = .keepAlways; add(hierarchy)
            attach("semantic-source-existing-link-opening-failure")
            throw error
        }
    }

    private func dismissSemanticSourceSheet() throws {
        let sheet = app.descendants(matching: .any).matching(identifier: "torah-sources-search-sheet").firstMatch
        XCTAssertTrue(sheet.exists && sheet.frame.height > 0)
        let handle = sheet.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.015))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.97))
        handle.press(forDuration: 0.1, thenDragTo: end)
        XCTAssertTrue(semanticSourceSearch.waitForNonExistence(timeout: 20))
    }
    private func attachSemanticSourceUIReceipt(phase: String, capture: Receipt) throws {
        let env = ProcessInfo.processInfo.environment
        let native = try XCTUnwrap(capture.native)
        let receipt: [String: Any] = [
            "protocol": "heart-semantic-source-ui-continuation-v1", "status": "PASS_UI",
            "phase": phase, "sourceSHA": fixture.sourceSHA, "runID": fixture.runID,
            "runAttempt": fixture.runAttempt, "nonce": fixture.nonce,
            "accountID": fixture.accountID, "spaceID": fixture.spaceID, "objectID": fixture.objectID,
            "blockID": fixture.blockID, "expectedText": "Changed", "reference": "Genesis 1:1",
            "markerSHA256": digest(Data(native.marker.utf8)),
            "captureReceiptSHA256": try XCTUnwrap(env["PINKHA_SEMANTIC_SOURCE_CAPTURE_SHA256"]),
            "reopenReceiptSHA256": try XCTUnwrap(env["PINKHA_SEMANTIC_SOURCE_REOPEN_SHA256"]),
            "realColdAppRelaunches": 1, "originalMountedObserverEnabled": false,
            "independentNativeReadback": "REQUIRED_SEPARATELY"
        ]
        let data = try JSONSerialization.data(withJSONObject: receipt, options: [.sortedKeys])
        let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
        attachment.name = "heart-semantic-source-ui-" + phase
        attachment.lifetime = .keepAlways; add(attachment)
    }
}
