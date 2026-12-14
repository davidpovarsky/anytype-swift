import Combine
import Services
import UIKit
import XCTest
@testable import Anytype

final class TextBlockLeadingActionLifetimeTests: XCTestCase {
    @MainActor
    func testCheckboxUsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .checkbox)
    }

    @MainActor
    func testCheckableTitleUsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .title)
    }

    @MainActor
    func testToggleUsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .toggle)
    }

    @MainActor
    func testToggleHeaderUsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .toggleHeader)
    }

    @MainActor
    func testToggleHeader2UsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .toggleHeader2)
    }

    @MainActor
    func testToggleHeader3UsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .toggleHeader3)
    }

    @MainActor
    func testCalloutUsesTheReplacementOwnerForTheSameBlockAndStyle() throws {
        try assertReplacementOwnerReceivesAction(style: .callout)
    }

    @MainActor
    func testSameOwnerModelEchoKeepsEachOriginalMountedControl() throws {
        let styles: [BlockText.Style] = [.checkbox, .title, .toggle, .toggleHeader, .toggleHeader2, .toggleHeader3, .callout]
        for style in styles {
            let fixture = try LeadingActionMountedRow()
            defer { fixture.close() }
            let owner = LeadingActionOwner()
            fixture.update(configuration(style: style, owner: owner))
            let previous = try fixture.mountedControl(style: style)
            previous.sendActions(for: .touchUpInside)

            var echo = configuration(style: style, owner: owner)
            echo.attributedString = NSAttributedString(string: "עדכון טקסט באותה שורה")
            fixture.update(echo)
            let current = try fixture.mountedControl(style: style)

            XCTAssertTrue(current === previous, "An unchanged action owner must retain its existing control for \(style)")
            current.sendActions(for: .touchUpInside)
            XCTAssertEqual(owner.actions, [actionName(for: style), actionName(for: style)])
        }
    }

    @MainActor
    func testReleasedPreviousOwnerDoesNotMakeTheCurrentMountedActionDisappear() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        var previousOwner: LeadingActionOwner? = LeadingActionOwner()
        weak var releasedOwner = previousOwner
        fixture.update(configuration(style: .checkbox, owner: try XCTUnwrap(previousOwner)))
        let incomingOwner = LeadingActionOwner()
        fixture.update(configuration(style: .checkbox, owner: incomingOwner))
        previousOwner = nil

        XCTAssertNil(releasedOwner, "The configuration and original UIAction must not retain a retired owner")
        try fixture.mountedControl(style: .checkbox).sendActions(for: .touchUpInside)
        XCTAssertEqual(incomingOwner.actions, ["check"])
    }

    @MainActor
    func testTransitionsToAndFromLegacyNilIdentityRefreshTheCurrentAction() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let identifiedOwner = LeadingActionOwner()
        let legacyOwner = LeadingActionOwner()
        let nextIdentifiedOwner = LeadingActionOwner()

        fixture.update(configuration(style: .callout, owner: identifiedOwner))
        try fixture.mountedControl(style: .callout).sendActions(for: .touchUpInside)
        fixture.update(configuration(style: .callout, owner: legacyOwner, recordsOwnerIdentity: false))
        try fixture.mountedControl(style: .callout).sendActions(for: .touchUpInside)
        fixture.update(configuration(style: .callout, owner: nextIdentifiedOwner))
        try fixture.mountedControl(style: .callout).sendActions(for: .touchUpInside)

        XCTAssertEqual(identifiedOwner.actions, ["callout"])
        XCTAssertEqual(legacyOwner.actions, ["callout"])
        XCTAssertEqual(nextIdentifiedOwner.actions, ["callout"])
    }

    @MainActor
    func testLegacyNilIdentityUsesTheOriginalEditorContextBoundary() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let previousOwner = LeadingActionOwner()
        let incomingOwner = LeadingActionOwner()
        let previousContext = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())
        let incomingContext = EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())

        fixture.update(configuration(
            style: .toggle, owner: previousOwner, recordsOwnerIdentity: false, focusContext: previousContext
        ))
        let previousControl = try fixture.mountedControl(style: .toggle)
        fixture.update(configuration(
            style: .toggle, owner: incomingOwner, recordsOwnerIdentity: false, focusContext: incomingContext
        ))
        let currentControl = try fixture.mountedControl(style: .toggle)
        XCTAssertFalse(currentControl === previousControl)
        currentControl.sendActions(for: .touchUpInside)

        XCTAssertTrue(previousOwner.actions.isEmpty)
        XCTAssertEqual(incomingOwner.actions, ["toggle"])
    }

    @MainActor
    func testRepeatedOwnerReplacementUsesOnlyTheCurrentlyMountedAction() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let firstOwner = LeadingActionOwner()
        let secondOwner = LeadingActionOwner()

        for owner in [firstOwner, secondOwner, firstOwner, secondOwner] {
            fixture.update(configuration(style: .title, owner: owner))
            try fixture.mountedControl(style: .title).sendActions(for: .touchUpInside)
        }

        XCTAssertEqual(firstOwner.actions, ["check", "check"])
        XCTAssertEqual(secondOwner.actions, ["check", "check"])
    }

    @MainActor
    func testOriginalResetPublisherRefreshesTheReplacementOwnersMountedAction() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let reset = PassthroughSubject<TextBlockContentConfiguration?, Never>()
        let previousOwner = LeadingActionOwner()
        let incomingOwner = LeadingActionOwner()
        let publisher = reset.eraseToAnyPublisher()

        fixture.update(configuration(style: .checkbox, owner: previousOwner, resetPublisher: publisher))
        let previousControl = try fixture.mountedControl(style: .checkbox)
        reset.send(configuration(style: .checkbox, owner: incomingOwner, resetPublisher: publisher))
        fixture.layout()
        let currentControl = try fixture.mountedControl(style: .checkbox)
        XCTAssertFalse(currentControl === previousControl)
        currentControl.sendActions(for: .touchUpInside)

        XCTAssertTrue(previousOwner.actions.isEmpty)
        XCTAssertEqual(incomingOwner.actions, ["check"])
    }

    @MainActor
    func testSameOwnerChangedVisualStateStillRebuildsTheOriginalCheckbox() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let owner = LeadingActionOwner()
        fixture.update(configuration(style: .checkbox, owner: owner))
        let previous = try XCTUnwrap(try fixture.mountedControl(style: .checkbox) as? UIButton)
        XCTAssertFalse(previous.isSelected)

        var checked = configuration(style: .checkbox, owner: owner)
        checked.isChecked = true
        fixture.update(checked)
        let current = try XCTUnwrap(try fixture.mountedControl(style: .checkbox) as? UIButton)
        XCTAssertFalse(current === previous)
        XCTAssertTrue(current.isSelected)
        current.sendActions(for: .touchUpInside)
        XCTAssertEqual(owner.actions, ["check"])
    }

    @MainActor
    func testDifferentBlockIDStillRefreshesTheOriginalActionForTheSameOwner() throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let owner = LeadingActionOwner()
        fixture.update(configuration(style: .toggle, owner: owner))
        let previous = try fixture.mountedControl(style: .toggle)

        var differentBlock = configuration(style: .toggle, owner: owner)
        differentBlock.blockId = "replacement-block"
        fixture.update(differentBlock)
        let current = try fixture.mountedControl(style: .toggle)
        XCTAssertFalse(current === previous)
        current.sendActions(for: .touchUpInside)
        XCTAssertEqual(owner.actions, ["toggle"])
    }
}

@MainActor
private extension TextBlockLeadingActionLifetimeTests {
    func assertReplacementOwnerReceivesAction(
        style: BlockText.Style,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws {
        let fixture = try LeadingActionMountedRow()
        defer { fixture.close() }
        let previousOwner = LeadingActionOwner()
        let incomingOwner = LeadingActionOwner()
        let previousConfiguration = configuration(style: style, owner: previousOwner)
        let incomingConfiguration = configuration(style: style, owner: incomingOwner)

        XCTAssertEqual(previousConfiguration.blockId, incomingConfiguration.blockId, file: file, line: line)
        XCTAssertEqual(
            TextBlockLeadingStyle(with: previousConfiguration),
            TextBlockLeadingStyle(with: incomingConfiguration),
            "The regression requires equal visual styles despite different action owners",
            file: file, line: line
        )
        XCTAssertNotEqual(
            previousConfiguration.inputOwnerIdentity,
            incomingConfiguration.inputOwnerIdentity,
            file: file, line: line
        )

        fixture.update(previousConfiguration)
        let previousControl = try fixture.mountedControl(style: style)
        previousControl.sendActions(for: .touchUpInside)
        XCTAssertEqual(previousOwner.actions, [actionName(for: style)], file: file, line: line)

        fixture.update(incomingConfiguration)
        let currentControl = try fixture.mountedControl(style: style)
        XCTAssertFalse(currentControl === previousControl, file: file, line: line)
        XCTAssertFalse(previousControl.isDescendant(of: fixture.row), file: file, line: line)
        currentControl.sendActions(for: .touchUpInside)

        XCTAssertEqual(previousOwner.actions, [actionName(for: style)], file: file, line: line)
        XCTAssertEqual(incomingOwner.actions, [actionName(for: style)], file: file, line: line)
    }

    func configuration(
        style: BlockText.Style,
        owner: LeadingActionOwner,
        recordsOwnerIdentity: Bool = true,
        focusContext: EditorCursorManager? = nil,
        resetPublisher: AnyPublisher<TextBlockContentConfiguration?, Never>? = nil
    ) -> TextBlockContentConfiguration {
        let defaults = TextBlockContentConfiguration.empty
        let original = defaults.actions
        let actions = TextBlockContentConfiguration.Actions(
            shouldPaste: original.shouldPaste,
            copy: original.copy,
            cut: original.cut,
            createEmptyBlock: original.createEmptyBlock,
            showObject: original.showObject,
            openURL: original.openURL,
            handleKeyboardAction: original.handleKeyboardAction,
            becomeFirstResponder: original.becomeFirstResponder,
            resignFirstResponder: original.resignFirstResponder,
            textBlockSetNeedsLayout: original.textBlockSetNeedsLayout,
            textViewDidChangeText: original.textViewDidChangeText,
            textViewWillBeginEditing: original.textViewWillBeginEditing,
            textViewDidBeginEditing: original.textViewDidBeginEditing,
            textViewDidEndEditing: original.textViewDidEndEditing,
            textViewDidChangeCaretPosition: original.textViewDidChangeCaretPosition,
            textViewShouldReplaceText: original.textViewShouldReplaceText,
            toggleCheckBox: { [weak owner] in owner?.actions.append("check") },
            toggleDropDown: { [weak owner] in owner?.actions.append("toggle") },
            tapOnCalloutIcon: { [weak owner] in owner?.actions.append("callout") },
            escalateToBlockSelection: original.escalateToBlockSelection
        )
        let text = "סעיף מקורי"
        let font = UIFont.preferredFont(forTextStyle: .body)
        return TextBlockContentConfiguration(
            blockId: "same-original-leading-action-block",
            content: .plain(text, contentType: style),
            attributedString: NSAttributedString(string: text, attributes: [.font: font]),
            placeholderAttributes: [:],
            typingAttributes: { _ in [.font: font] },
            textContainerInsets: .zero,
            alignment: .natural,
            isCheckable: style == .title,
            isToggled: false,
            isChecked: false,
            shouldDisplayPlaceholder: false,
            initialBlockFocusPosition: nil,
            focusContext: focusContext,
            focusPublisher: defaults.focusPublisher,
            resetPublisher: resetPublisher ?? defaults.resetPublisher,
            actions: actions,
            inputOwnerIdentity: recordsOwnerIdentity ? ObjectIdentifier(owner) : nil
        )
    }

    func actionName(for style: BlockText.Style) -> String {
        switch style {
        case .title, .checkbox:
            return "check"
        case .toggle, .toggleHeader, .toggleHeader2, .toggleHeader3:
            return "toggle"
        case .callout:
            return "callout"
        default:
            preconditionFailure("This fixture only exercises original actionable leading styles")
        }
    }
}

private final class LeadingActionOwner {
    var actions = [String]()
}

@MainActor
private final class LeadingActionMountedRow {
    let row: TextBlockContentView
    let window: UIWindow
    private let controller: UIViewController
    private weak var previousKeyWindow: UIWindow?
    private var closed = false

    init() throws {
        let scene = try XCTUnwrap(
            UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
                .first { $0.activationState == .foregroundActive },
            "The existing Anytype.app test host must provide a real active UIWindowScene"
        )
        previousKeyWindow = scene.windows.first { $0.isKeyWindow }
        let window = UIWindow(windowScene: scene)
        let controller = UIViewController()
        let row = TextBlockContentView(frame: .zero)
        self.window = window
        self.controller = controller
        self.row = row
        window.frame = scene.coordinateSpace.bounds
        window.rootViewController = controller
        window.makeKeyAndVisible()
        row.frame = CGRect(x: 20, y: 80, width: max(1, min(320, window.bounds.width - 40)), height: 120)
        controller.view.addSubview(row)
        layout()
    }

    func update(_ configuration: TextBlockContentConfiguration) {
        row.update(with: configuration)
        var state = UICellConfigurationState(traitCollection: UITraitCollection())
        state.isEditing = true
        state.isLocked = false
        row.update(with: state)
        layout()
    }

    func layout() {
        controller.view.layoutIfNeeded()
        row.layoutIfNeeded()
    }

    func mountedControl(style: BlockText.Style) throws -> UIControl {
        let leading = try XCTUnwrap(descendant(TextBlockLeadingView.self, in: row))
        XCTAssertFalse(leading.isHidden)
        let control: UIControl
        switch style {
        case .title:
            control = try XCTUnwrap(descendant(UIControl.self, in: try XCTUnwrap(leading.titleView)))
        case .checkbox:
            control = try XCTUnwrap(descendant(UIControl.self, in: try XCTUnwrap(leading.checkboxView)))
        case .toggle, .toggleHeader, .toggleHeader2, .toggleHeader3:
            control = try XCTUnwrap(descendant(UIControl.self, in: try XCTUnwrap(leading.toogleView)))
        case .callout:
            let controls = leading.subviews.compactMap { $0 as? UIControl }
            XCTAssertEqual(controls.count, 1, "The original callout uses its existing overlaid action button")
            control = try XCTUnwrap(controls.first)
        default:
            throw LeadingActionFixtureError.unsupportedStyle
        }
        XCTAssertTrue(control.window === window)
        XCTAssertTrue(control.isDescendant(of: leading))
        XCTAssertTrue(control.isDescendant(of: row))
        XCTAssertTrue(control.isEnabled)
        return control
    }

    func close() {
        guard !closed else { return }
        closed = true
        window.endEditing(true)
        row.removeFromSuperview()
        window.isHidden = true
        window.rootViewController = nil
        previousKeyWindow?.makeKeyAndVisible()
    }

    private func descendant<T: UIView>(_ type: T.Type, in view: UIView) -> T? {
        if let match = view as? T { return match }
        return view.subviews.lazy.compactMap { self.descendant(type, in: $0) }.first
    }
}

private enum LeadingActionFixtureError: Error {
    case unsupportedStyle
}
