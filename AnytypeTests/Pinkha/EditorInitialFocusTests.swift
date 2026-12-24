import Combine
import Services
import Testing
import UIKit
@testable import Anytype

@Suite("A new page starts with a caret in its title")
@MainActor
struct EditorInitialFocusTests {
    enum Step: CaseIterable { case appear, rows, editing }

    /// After a launch these three can finish in any order.
    static let orders: [[Step]] = [
        [.appear, .rows, .editing], [.appear, .editing, .rows], [.rows, .appear, .editing],
        [.rows, .editing, .appear], [.editing, .appear, .rows], [.editing, .rows, .appear]
    ]

    @Test("The caret is requested once, when the last condition is met", arguments: orders)
    func deliversOnceInEveryOrder(order: [Step]) {
        let page = Page(title: "")
        for step in order.dropLast() {
            page.run(step)
            #expect(page.received == 0, "\(step) is not enough on its own")
            #expect(page.cursor.awaitsInitialFocus)
        }
        page.run(order[2])
        #expect(page.received == 1)
        #expect(!page.cursor.awaitsInitialFocus)

        page.run(.rows)
        page.run(.editing)
        #expect(page.received == 1, "Later updates must not move the caret back to the title")
    }

    @Test("Loading and read-only states do not use up the request")
    func waitsUntilEditingIsAllowed() {
        let page = Page(title: "")
        page.run(.appear)
        page.run(.rows)
        page.cursor.didApplyEditing(false, with: page.items)
        page.cursor.didApplyEditing(false, with: page.items)
        #expect(page.received == 0)
        page.run(.editing)
        #expect(page.received == 1)
    }

    @Test("A row configured after the request still receives it")
    func laterRowReceivesTheRequest() throws {
        let page = Page(title: "")
        page.subscription = nil
        Step.allCases.forEach(page.run)
        let focus = try #require(page.cursor.consumeBlockFocus(for: page.titleId))
        #expect(focus.requestId == page.cursor.focusRequestId)
        #expect(page.cursor.consumeBlockFocus(for: page.titleId) == nil)
    }

    @Test("A page that already has a title opens without a caret")
    func existingPageStaysUnfocused() {
        let page = Page(title: "קיים")
        Step.allCases.forEach(page.run)
        #expect(page.received == 0)
        #expect(page.cursor.focusRequestId == nil)
    }

    @Test("A caret the person already placed is not moved")
    func keepsAnEarlierChoice() {
        let page = Page(title: "")
        page.run(.appear)
        page.run(.rows)
        let chosen = page.cursor.registerFocusRequest()
        page.run(.editing)
        #expect(page.received == 0)
        #expect(page.cursor.focusRequestId == chosen)
    }

    @Test("Changing the page type still returns to the empty title")
    func typeChangeRequestsAgain() {
        let page = Page(title: "")
        Step.allCases.forEach(page.run)
        page.cursor.handleGeneralUpdate(with: page.items, type: "another")
        #expect(page.received == 2)
    }
}

@MainActor
private final class Page {
    let titleId = "title"
    let cursor: EditorCursorManager
    var items = [EditorItem]()
    var received = 0
    var subscription: AnyCancellable?
    private let rows: [EditorItem]

    init(title: String) {
        let subjects = FocusSubjectsHolder()
        cursor = EditorCursorManager(focusSubjectHolder: subjects)
        rows = [.block(InitialFocusRowModel(id: titleId, text: title))]
        subscription = subjects.focusSubject(for: titleId).sink { [weak self] _ in self?.received += 1 }
    }

    func run(_ step: EditorInitialFocusTests.Step) {
        switch step {
        case .appear:
            cursor.didAppeared(with: items, type: "page")
        case .rows:
            items = rows
            cursor.handleGeneralUpdate(with: items, type: "page")
        case .editing:
            cursor.didApplyEditing(true, with: items)
        }
    }
}

private struct InitialFocusRowModel: BlockViewModelProtocol {
    let info: BlockInformation
    let className = "InitialFocusRowModel"

    init(id: String, text: String) {
        info = .empty(id: id, content: .text(.plain(text, contentType: .title)))
    }

    func makeContentConfiguration(maxWidth: CGFloat) -> any UIContentConfiguration {
        UIListContentConfiguration.cell()
    }

    func didSelectRowInTableView(editorEditingState: EditorEditingState) {}
}
