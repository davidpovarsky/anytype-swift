import XCTest
import UIKit
import SwiftUI
import AnytypeCore
@testable import Anytype

@MainActor
final class TemplateEditingMenuContainmentTests: XCTestCase {
    func testOriginalMenuIsContainedAlongsideTheEmbeddedEditor() throws {
        let spaces = ObjectTypeSelectorControlledSpaces(spaceID: "template-menu-containment-space")
        Container.shared.manager.push()
        defer { Container.shared.manager.pop() }
        Container.shared.spaceViewsStorage.register { spaces }

        let editor = UIViewController()
        let output = TemplateEditingContainmentOutput()
        let controller = TemplateEditingViewController(
            editorViewController: editor,
            objectId: "template-menu-containment",
            spaceId: "template-menu-containment-space",
            output: output,
            onSelectTemplateTap: nil
        )

        controller.loadViewIfNeeded()

        typealias OriginalMenu = ObjectSettingsMenuContainer<AnyView, EmptyView>
        let menu = try XCTUnwrap(
            controller.children.compactMap { $0 as? UIHostingController<OriginalMenu> }.first
        )
        XCTAssertEqual(controller.children.count, 2)
        XCTAssertTrue(editor.parent === controller)
        XCTAssertTrue(menu.parent === controller)
        XCTAssertTrue(editor.view.isDescendant(of: controller.view))
        XCTAssertTrue(menu.view.isDescendant(of: controller.view))

        controller.loadViewIfNeeded()
        XCTAssertEqual(controller.children.count, 2)
        XCTAssertTrue(controller.children.contains { $0 === menu })
        withExtendedLifetime(output) {}
    }

    func testReleasedOutputKeepsTheOriginalEditorWithoutAnEmptyMenuChild() throws {
        let editor = UIViewController()
        var output: TemplateEditingContainmentOutput? = TemplateEditingContainmentOutput()
        weak var weakOutput = output
        let controller = TemplateEditingViewController(
            editorViewController: editor,
            objectId: "template-menu-no-output",
            spaceId: "template-menu-containment-space",
            output: try XCTUnwrap(output),
            onSelectTemplateTap: nil
        )
        output = nil
        XCTAssertNil(weakOutput, "The original output remains weak")

        controller.loadViewIfNeeded()

        XCTAssertEqual(controller.children.count, 1)
        XCTAssertTrue(controller.children.first === editor)
        XCTAssertTrue(editor.parent === controller)
        XCTAssertTrue(editor.view.isDescendant(of: controller.view))
    }
}

@MainActor
private final class TemplateEditingContainmentOutput: ObjectSettingsCoordinatorOutput {
    func closeEditor() { unexpectedAction() }
    func showEditorScreen(data: ScreenData) { unexpectedAction() }
    func didCreateLinkToItself(selfName: String, data: ScreenData) { unexpectedAction() }
    func didCreateTemplate(templateId: String) { unexpectedAction() }
    func didTapUseTemplateAsDefault(templateId: String) { unexpectedAction() }
    func didUndoRedo() { unexpectedAction() }
    func versionRestored(_ text: String) { unexpectedAction() }
    func showInviteMembers(spaceId: String) { unexpectedAction() }

    private func unexpectedAction(file: StaticString = #filePath, line: UInt = #line) {
        XCTFail("Loading the original template container must not invoke an editor action", file: file, line: line)
    }
}
