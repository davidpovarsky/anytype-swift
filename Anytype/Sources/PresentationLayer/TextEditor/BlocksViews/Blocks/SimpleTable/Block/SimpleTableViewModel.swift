import UIKit
import Combine
import Services

@MainActor
final class SimpleTableViewModel {
    let stateManager: any SimpleTableStateManagerProtocol
    weak var dataSource: SpreadsheetViewDataSource? {
        didSet {
            forceUpdate(shouldApplyFocus: true)
        }
    }

    private let document: any BaseDocumentProtocol
    private let cellBuilder: SimpleTableCellsBuilder
    private let cursorManager: EditorCursorManager
    private var tableBlockInfoProvider: BlockModelInfomationProvider

    @Published var widths = [CGFloat]()

    private var cancellables = [AnyCancellable]()

    init(
        document: some BaseDocumentProtocol,
        tableBlockInfoProvider: BlockModelInfomationProvider,
        cellBuilder: SimpleTableCellsBuilder,
        stateManager: some SimpleTableStateManagerProtocol,
        cursorManager: EditorCursorManager
    ) {
        self.document = document
        self.tableBlockInfoProvider = tableBlockInfoProvider
        self.cellBuilder = cellBuilder
        self.stateManager = stateManager
        self.cursorManager = cursorManager

        forceUpdate(shouldApplyFocus: false)
        stateManager.checkOpenedState()
        setupHandlers()
    }

    private func setupHandlers() {
        document.resetBlocksPublisher
            .receiveOnMain()
            .sink { [weak self] blockIds in
                guard let self else { return }

                let computedTable = ComputedTable(blockInformation: tableBlockInfoProvider.info, infoContainer: document.infoContainer)
                guard computedTable.isNotNil else { return }

                let allRelatedIds = [tableBlockInfoProvider.info.id] + document.infoContainer.recursiveChildren(of: tableBlockInfoProvider.info.id).map { $0.id }

                if Set(allRelatedIds).intersection(blockIds).count > 0 {
                    forceUpdate(shouldApplyFocus: true)
                    stateManager.checkOpenedState()
                }
            }.store(in: &cancellables)

        document.permissionsPublisher
            .receiveOnMain()
            .sink { [weak self] _ in
                self?.stateManager.checkOpenedState()
            }.store(in: &cancellables)
    }

    private func updateDifference(newItems: [[EditorItem]]) {
        let newItems = cellBuilder.buildItems(from: tableBlockInfoProvider.info)

        var itemsToUpdate = [EditorItem]()
        zip(newItems, dataSource!.allModels).forEach { newSections, currentSections in
            zip(newSections, currentSections).forEach { newItem, currentItem in
                if newItem.hashValue != currentItem.hashValue {
                    itemsToUpdate.append(newItem)
                }
            }
        }

        dataSource?.update(changes: newItems.flatMap { $0 }, allModels: newItems)
    }

    private func forceUpdate(shouldApplyFocus: Bool) {
        let cells = cellBuilder.buildItems(from: tableBlockInfoProvider.info)
        let numberOfColumns = cells.first?.count ?? 0

        let widths = [CGFloat](repeating: 170, count: numberOfColumns)

        if self.widths != widths { self.widths = widths }

        dataSource?.update(
            changes: cells.flatMap { $0 },
            allModels: cells
        )

        // Only for a cell of this table that the update already had. A cell that is still on its way takes its
        // request when it appears, and sending it earlier would throw it away.
        if shouldApplyFocus, let focus = cursorManager.blockFocus,
           cells.contains(where: { $0.contains { $0.blockId == focus.id } }) {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { [weak self] in
                guard let self, cursorManager.blockFocus?.requestId == focus.requestId else { return }
                cursorManager.applyCurrentFocus()
            }
        }
    }
}
