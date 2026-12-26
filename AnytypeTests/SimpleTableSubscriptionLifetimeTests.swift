import Services
import UIKit
import XCTest
@testable import Anytype

/// Exercises the original mounted table, builder, state manager and collection.
/// A previous real owner is retained only to deliver a publication across reuse.
/// These component fixtures do not claim a full-App or device acceptance result.
@MainActor
final class SimpleTableSubscriptionLifetimeTests: XCTestCase {
    func testRebindingRetiresPreviousEditingAndLockPublications() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }

        let previous = try await fixture.bind(table: "a")
        let current = try await fixture.bind(table: "b")
        let collection = try fixture.collection()
        XCTAssertFalse(previous === current)
        XCTAssertTrue(collection.isEditing)
        XCTAssertFalse(collection.isLocked)

        previous.editingState = .readonly
        XCTAssertFalse(collection.isLocked, "The replaced table must not lock its successor")
        previous.editingState = .selecting(blocks: [], allSelected: false)
        XCTAssertTrue(collection.isEditing, "The replaced owner must not change current editing mode")

        current.editingState = .readonly
        XCTAssertTrue(collection.isLocked, "The current owner's subscription must remain active")
        previous.didSelectEditingMode()
        XCTAssertTrue(collection.isLocked, "An old editing event must not unlock the current table")
        current.didSelectEditingMode()
        XCTAssertTrue(collection.isEditing)
        XCTAssertFalse(collection.isLocked)
        fixture.assertOriginalModelsUnchanged()
    }

    func testRebindingRetiresPreviousCellSelectionPublications() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }

        let previous = try await fixture.bind(table: "a")
        previous.didSelectEditingState(info: try fixture.cell(table: "a", row: 0, column: 0))
        XCTAssertEqual(try fixture.selection(), [IndexPath(item: 0, section: 0)])

        let current = try await fixture.bind(table: "b")
        current.didSelectEditingState(info: try fixture.cell(table: "b", row: 1, column: 1))
        let currentSelection: Set<IndexPath> = [IndexPath(item: 1, section: 1)]
        XCTAssertEqual(try fixture.selection(), currentSelection)

        previous.didSelectEditingState(info: try fixture.cell(table: "a", row: 0, column: 0))
        XCTAssertEqual(try fixture.selection(), currentSelection,
                       "A previous table selection must not replace the current cell")
        previous.didSelectTab(tab: .row)
        XCTAssertEqual(try fixture.selection(), currentSelection,
                       "A previous menu publication must not expand the successor's selection")

        current.didSelectTab(tab: .column)
        XCTAssertEqual(try fixture.selection(),
                       [IndexPath(item: 1, section: 0), IndexPath(item: 1, section: 1)])
        fixture.assertOriginalModelsUnchanged()
    }

    func testSameTableReconfigurationRetiresItsPreviousOwner() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }

        let first = try await fixture.bind(table: "a")
        let current = try await fixture.bind(table: "a")
        let collection = try fixture.collection()
        XCTAssertFalse(first === current, "The original builder creates a new owner on every update")
        XCTAssertTrue(fixture.view.window === fixture.window)
        XCTAssertEqual(fixture.view.spreadsheetLayout.itemWidths, [170, 170])

        current.editingState = .readonly
        first.didSelectEditingMode()
        XCTAssertTrue(collection.isLocked)
        current.didSelectEditingMode()
        XCTAssertFalse(collection.isLocked)
        current.didSelectEditingState(info: try fixture.cell(table: "a", row: 1, column: 1))
        let expected: Set<IndexPath> = [IndexPath(item: 1, section: 1)]
        XCTAssertEqual(try fixture.selection(), expected)

        first.didSelectEditingState(info: try fixture.cell(table: "a", row: 0, column: 0))
        XCTAssertEqual(try fixture.selection(), expected)
        fixture.assertOriginalModelsUnchanged()
    }

    func testRepeatedOwnerChangesAndReturningTableKeepCurrentOwnership() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }

        var retired: [SimpleTableStateManager] = []
        for index in 0..<6 {
            retired.append(try await fixture.bind(table: index.isMultiple(of: 2) ? "a" : "b"))
        }
        let current = try await fixture.bind(table: "a")
        let collection = try fixture.collection()
        current.editingState = .readonly
        for previous in retired {
            XCTAssertFalse(previous === current)
            previous.didSelectEditingMode()
            XCTAssertTrue(collection.isLocked)
        }

        current.didSelectEditingState(info: try fixture.cell(table: "a", row: 1, column: 0))
        let expected: Set<IndexPath> = [IndexPath(item: 0, section: 1)]
        XCTAssertEqual(try fixture.selection(), expected)
        for (index, previous) in retired.enumerated() {
            let table = index.isMultiple(of: 2) ? "a" : "b"
            previous.didSelectEditingState(info: try fixture.cell(table: table, row: 0, column: 1))
            XCTAssertEqual(try fixture.selection(), expected)
        }
        current.didSelectEditingMode()
        XCTAssertTrue(collection.isEditing)
        XCTAssertFalse(collection.isLocked)
        fixture.assertOriginalModelsUnchanged()
    }

    func testCurrentOwnerKeepsOriginalRowColumnAndCellSelectionAfterReuse() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }

        _ = try await fixture.bind(table: "a")
        let current = try await fixture.bind(table: "b")
        let collection = try fixture.collection()
        current.didSelectEditingState(info: try fixture.cell(table: "b", row: 0, column: 0))
        XCTAssertFalse(collection.isEditing)
        XCTAssertFalse(collection.isLocked)
        XCTAssertEqual(try fixture.selection(), [IndexPath(item: 0, section: 0)])

        current.didSelectTab(tab: .row)
        XCTAssertEqual(try fixture.selection(),
                       [IndexPath(item: 0, section: 0), IndexPath(item: 1, section: 0)])
        current.didSelectTab(tab: .column)
        XCTAssertEqual(try fixture.selection(),
                       [IndexPath(item: 0, section: 0), IndexPath(item: 0, section: 1)])
        current.didSelectTab(tab: .cell)
        XCTAssertEqual(try fixture.selection(), [IndexPath(item: 0, section: 0)])

        current.didSelectEditingMode()
        XCTAssertTrue(collection.isEditing)
        XCTAssertFalse(collection.isLocked)
        XCTAssertEqual(fixture.view.spreadsheetLayout.itemWidths, [170, 170])
        fixture.assertOriginalModelsUnchanged()
    }

    /// Without this the first column of a Hebrew table is its left one.
    func testHebrewTableStartsOnTheRightAndEnglishTableIsUnchanged() async throws {
        let fixture = try TableSubscriptionLifetimeFixture()
        defer { fixture.close() }
        let collection = try fixture.collection()
        func frame(_ column: Int) throws -> CGRect {
            try XCTUnwrap(collection.layoutAttributesForItem(at: IndexPath(item: column, section: 0))).frame
        }

        _ = try await fixture.bind(table: "a")
        XCTAssertEqual(try frame(0).minX, 2)
        XCTAssertEqual(try frame(1).minX, 172)
        XCTAssertEqual(collection.contentSize.width, 344)

        _ = try await fixture.bind(table: "hebrew")
        XCTAssertEqual(try frame(1).maxX, try frame(0).minX)
        XCTAssertEqual(try frame(0).maxX, collection.contentSize.width - 2)
        let right = collection.convert(try frame(0), to: fixture.view).maxX
        XCTAssertEqual(right, fixture.view.bounds.width - 22, accuracy: 1, "It rests against the right edge")

        // Wider than the screen: it opens at the first column and stays with the reader.
        let width = fixture.view.frame.width
        fixture.view.frame.size.width = 240
        fixture.layout()
        XCTAssertEqual(collection.convert(try frame(0), to: fixture.view).maxX, 218, accuracy: 1)
        collection.contentOffset.x -= 60
        fixture.layout()
        fixture.view.frame.size.width = 260
        fixture.layout()
        XCTAssertEqual(collection.convert(try frame(0), to: fixture.view).maxX, 298, accuracy: 1)
        fixture.view.frame.size.width = width
        fixture.layout()

        _ = try await fixture.bind(table: "a")
        XCTAssertEqual(try frame(0).minX, 2)
        XCTAssertEqual(collection.contentOffset.x, -20, accuracy: 1)
        fixture.assertOriginalModelsUnchanged()
    }

    func testColumnMenuNamesTheSidesOfTheScreen() {
        let sides: [SimpleTableColumnMenuItem] = [.insertLeft, .insertRight, .moveLeft, .moveRight]
        XCTAssertEqual(sides.map { $0.inStoredOrder(isRightToLeft: false) }, sides)
        XCTAssertEqual(sides.map { $0.inStoredOrder(isRightToLeft: true) },
                       [.insertRight, .insertLeft, .moveRight, .moveLeft])
        for item in SimpleTableColumnMenuItem.allCases where !sides.contains(item) {
            XCTAssertEqual(item.inStoredOrder(isRightToLeft: true), item)
        }
    }
}

@MainActor
private final class TableSubscriptionLifetimeFixture {
    let window: UIWindow
    let view: SimpleTableBlockView

    private let controller: UIViewController
    private let container: InfoContainer
    private let document: MockBaseDocument
    private let builder: SimpleTableDependenciesBuilder
    private let originalModels: [BlockInformation]
    private weak var previousKeyWindow: UIWindow?
    private var closed = false

    init() throws {
        let scene = try XCTUnwrap(
            UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
                .first { $0.activationState == .foregroundActive },
            "The existing Anytype.app test host must provide a real active UIWindowScene"
        )
        previousKeyWindow = scene.windows.first { $0.isKeyWindow }
        let controller = UIViewController()
        controller.loadViewIfNeeded()
        let window = UIWindow(windowScene: scene)
        let view = SimpleTableBlockView(frame: .zero)
        let container = InfoContainer()
        let models = Self.models(table: "a") + Self.models(table: "b")
            + Self.models(table: "hebrew", text: "שיטת רש״י")
        models.forEach { container.add($0) }

        let document = MockBaseDocument(
            objectId: "table-subscription-document",
            details: ObjectDetails(id: "table-subscription-document", values: [:]))
        document.mockSpaceId = "table-subscription-space"
        document.mockInfoContainer = container
        document.mockChildren = models.filter { ["table-a", "table-b", "table-hebrew"].contains($0.id) }
        document.mockPermissions.canEditBlocks = true
        document.mockPermissions.editBlocks = .edit

        let router = EditorRouter(viewController: controller, document: document, output: nil)
        let builder = SimpleTableDependenciesBuilder(
            document: document,
            router: router,
            handler: BlockActionHandlerMock(),
            markdownListener: MarkdownListenerImpl(internalListeners: []),
            focusSubjectHolder: FocusSubjectsHolder(),
            mainEditorSelectionManager: nil,
            responderScrollViewHelper: ResponderScrollViewHelper(scrollView: UIScrollView()),
            accessoryStateManager: TableSubscriptionLifetimeAccessory(),
            moduleOutput: nil)

        self.window = window
        self.view = view
        self.controller = controller
        self.container = container
        self.document = document
        self.builder = builder
        self.originalModels = models

        window.frame = scene.coordinateSpace.bounds
        window.rootViewController = controller
        window.makeKeyAndVisible()
        view.frame = CGRect(
            x: 20, y: 40,
            width: max(1, min(680, window.bounds.width - 40)),
            height: max(1, min(520, window.bounds.height - 80)))
        controller.view.addSubview(view)
        XCTAssertTrue(window.windowScene === scene)
        window.layoutIfNeeded()
        controller.view.layoutIfNeeded()
    }

    func bind(table: String) async throws -> SimpleTableStateManager {
        let info = try XCTUnwrap(container.get(id: "table-\(table)"))
        view.update(with: SimpleTableBlockContentConfiguration(
            info: info, dependenciesBuilder: builder, onChangeHeight: {}))
        let state = try XCTUnwrap(view.viewModel?.stateManager as? SimpleTableStateManager)
        let collection = try self.collection()
        let lastCellID = Self.cellID(table: table, row: 1, column: 1)
        let lastPath = IndexPath(item: 1, section: 1)

        // Wait for the original animated diffable snapshot and actual mounted
        // cells. Do not replace its data source or disable its animation.
        for _ in 0..<200 {
            window.layoutIfNeeded()
            controller.view.layoutIfNeeded()
            view.layoutIfNeeded()
            collection.layoutIfNeeded()
            if collection.numberOfSections == 2,
               collection.numberOfItems(inSection: 0) == 2,
               collection.numberOfItems(inSection: 1) == 2,
               view.dataSource.indexPath(for: lastCellID) == lastPath,
               collection.cellForItem(at: lastPath) != nil {
                XCTAssertTrue(view.window === window)
                XCTAssertEqual(window.windowScene?.activationState, .foregroundActive)
                return state
            }
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTFail("The original table snapshot did not produce its actual mounted cells")
        throw TableSubscriptionLifetimeFailure.originalTableNotMounted
    }

    func layout() {
        view.setNeedsLayout()
        for _ in 0..<3 {
            view.layoutIfNeeded()
            (try? collection())?.layoutIfNeeded()
        }
    }

    func collection() throws -> EditorCollectionView {
        try XCTUnwrap(descendant(EditorCollectionView.self, in: view))
    }

    func selection() throws -> Set<IndexPath> {
        Set(try collection().indexPathsForSelectedItems ?? [])
    }

    func cell(table: String, row: Int, column: Int) throws -> BlockInformation {
        try XCTUnwrap(container.get(id: Self.cellID(table: table, row: row, column: column)))
    }

    func assertOriginalModelsUnchanged(file: StaticString = #filePath, line: UInt = #line) {
        for before in originalModels {
            guard let after = container.get(id: before.id) else {
                XCTFail("Original table model disappeared: \(before.id)", file: file, line: line)
                continue
            }
            XCTAssertEqual(Array(after.id.utf8), Array(before.id.utf8), file: file, line: line)
            XCTAssertEqual(after.content, before.content, file: file, line: line)
            XCTAssertEqual(after.childrenIds, before.childrenIds, file: file, line: line)
            XCTAssertEqual(after.fields, before.fields, file: file, line: line)
        }
    }

    func close() {
        guard !closed else { return }
        closed = true
        window.endEditing(true)
        view.removeFromSuperview()
        window.isHidden = true
        window.rootViewController = nil
        previousKeyWindow?.makeKeyAndVisible()
    }

    private func descendant<T: UIView>(_ type: T.Type, in view: UIView) -> T? {
        if let match = view as? T { return match }
        for child in view.subviews {
            if let match = descendant(type, in: child) { return match }
        }
        return nil
    }

    private static func cellID(table: String, row: Int, column: Int) -> String {
        "table-\(table)-row-\(row)-table-\(table)-column-\(column)"
    }

    private static func models(table: String, text: String? = nil) -> [BlockInformation] {
        let tableID = "table-\(table)"
        let columnsID = "\(tableID)-columns"
        let rowsID = "\(tableID)-rows"
        let columnIDs = (0..<2).map { "\(tableID)-column-\($0)" }
        let rowIDs = (0..<2).map { "\(tableID)-row-\($0)" }
        var result = [
            block(tableID, .table, children: [columnsID, rowsID]),
            block(columnsID, .layout(.init(style: .tableColumns)), children: columnIDs),
            block(rowsID, .layout(.init(style: .tableRows)), children: rowIDs)
        ]
        result += columnIDs.map { block($0, .tableColumn) }
        for row in 0..<2 {
            let cellIDs = (0..<2).map { cellID(table: table, row: row, column: $0) }
            result.append(block(rowIDs[row], .tableRow(.init(isHeader: row == 0)), children: cellIDs))
            for (column, id) in cellIDs.enumerated() {
                result.append(block(id, .text(.plain(
                    text ?? "\(tableID) \(row)/\(column) מָקוֹר English 👩🏽‍💻", contentType: .text))))
            }
        }
        return result
    }

    private static func block(
        _ id: String, _ content: BlockContent, children: [String] = []
    ) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(backgroundColor: nil), fields: [:])
    }
}

private enum TableSubscriptionLifetimeFailure: Error {
    case originalTableNotMounted
}

@MainActor
private final class TableSubscriptionLifetimeAccessory: AccessoryViewStateManager {
    func willBeginEditing(with configuration: TextViewAccessoryConfiguration) {}
    func didBeginEdition(with configuration: TextViewAccessoryConfiguration) {}
    func didEndEditing(with configuration: TextViewAccessoryConfiguration) {}
    func textDidChange(changeType: TextChangeType) {}
    func selectionDidChange(range: NSRange) {}
}
