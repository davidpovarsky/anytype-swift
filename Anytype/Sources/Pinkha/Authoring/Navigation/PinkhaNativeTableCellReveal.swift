import Foundation
import UIKit
import Services
import PinkhaKit

/// Read-only reveal through the existing table renderer. It never constructs a
/// cell/configuration, changes focus, fills an empty cell, or owns a document.
@MainActor
enum PinkhaNativeTableCellReveal {
    private static let firstLineHeight: CGFloat = 44

    /// The caller supplies the original, already validated native edge path.
    /// ComputedTable remains the authority for which real blocks are table cells.
    static func tableID(blockID: String, path: [String],
                        container: any InfoContainerProtocol) throws -> String? {
        guard path.last?.utf8.elementsEqual(blockID.utf8) == true else {
            throw PinkhaNativeBlockNavigationError.changedStructure
        }
        var tables: [BlockInformation] = []
        for id in path.dropLast() {
            guard let block = container.get(id: id), block.id.utf8.elementsEqual(id.utf8) else {
                throw PinkhaNativeBlockNavigationError.missingBlock
            }
            if case .table = block.content { tables.append(block) }
        }
        guard !tables.isEmpty else { return nil }
        guard tables.count == 1, let table = tables.first,
              let target = container.get(id: blockID), target.id.utf8.elementsEqual(blockID.utf8),
              case .text = target.content,
              let computed = ComputedTable(blockInformation: table, infoContainer: container) else {
            throw PinkhaNativeBlockNavigationError.rowUnavailable
        }
        let matches = computed.cells.joined().filter {
            $0.blockId.utf8.elementsEqual(blockID.utf8)
                && $0.blockInformation?.id.utf8.elementsEqual(blockID.utf8) == true
        }
        guard matches.count == 1 else { throw PinkhaNativeBlockNavigationError.rowUnavailable }
        return table.id
    }

    static func reveal(blockID: String, tableID: String, path: [String],
                       context: PinkhaNativeBlockNavigation.Context,
                       deadline: ContinuousClock.Instant) async throws {
        while true {
            let editor = try validate(blockID: blockID, tableID: tableID, path: path,
                                      context: context, deadline: deadline)
            if let target = liveTarget(blockID: blockID, tableID: tableID, editor: editor) {
                _ = try validate(blockID: blockID, tableID: tableID, path: path,
                                 context: context, deadline: deadline)
                UIView.performWithoutAnimation {
                    target.collection.scrollRectToVisible(target.frame, animated: false)
                }
                _ = try validate(blockID: blockID, tableID: tableID, path: path,
                                 context: context, deadline: deadline)

                // Layout/scroll callbacks may replace a cell. Resolve its actual
                // original configuration and diffable identity again each time.
                if let current = liveTarget(blockID: blockID, tableID: tableID, editor: editor) {
                    let tablePart = current.frame.intersection(visibleRect(current.collection))
                    if PinkhaTableCellVisibility.hasFinitePositiveArea(tablePart) {
                        let inEditor = current.collection.convert(tablePart, to: editor.collectionView)
                        // Without the title bar: a cell behind it is inside the list, but cannot be read.
                        let viewport = editor.uncoveredRect
                        guard PinkhaTableCellVisibility.hasFinitePositiveArea(inEditor) else {
                            throw PinkhaNativeBlockNavigationError.rowUnavailable
                        }
                        // The outer native editor scrolls vertically. Keep its
                        // current horizontal viewport, including physical RTL offsets.
                        // All cells in a row are as tall as the tallest one, and the text is at the top.
                        let verticalTarget = CGRect(x: viewport.minX, y: inEditor.minY,
                            width: viewport.width, height: min(inEditor.height, firstLineHeight))
                        _ = try validate(blockID: blockID, tableID: tableID, path: path,
                                         context: context, deadline: deadline)
                        editor.revealRect(verticalTarget)
                        _ = try validate(blockID: blockID, tableID: tableID, path: path,
                                         context: context, deadline: deadline)

                        if let displayed = liveTarget(blockID: blockID, tableID: tableID,
                                                      editor: editor, requireRenderedCell: true) {
                            let editorInTable = displayed.collection.convert(
                                editor.uncoveredRect, from: editor.collectionView)
                            var firstLine = displayed.frame
                            firstLine.size.height = min(firstLine.height, firstLineHeight)
                            if PinkhaTableCellVisibility.visibleIntersection(cell: firstLine,
                                tableViewport: visibleRect(displayed.collection),
                                editorViewport: editorInTable) != nil {
                                _ = try validate(blockID: blockID, tableID: tableID, path: path,
                                                 context: context, deadline: deadline)
                                return
                            }
                        }
                    }
                }
            }
            // An absent/stale native row is never success. Use the parent's same
            // bounded deadline and revalidate owner/selection/path on every wake.
            try await Task.sleep(for: .milliseconds(16))
        }
    }

    private struct LiveTarget {
        let collection: UICollectionView
        let frame: CGRect
    }

    private static func liveTarget(blockID: String, tableID: String,
                                   editor: EditorPageController,
                                   requireRenderedCell: Bool = false) -> LiveTarget? {
        let outer = editor.collectionView
        outer.layoutIfNeeded()
        guard let window = editor.viewIfLoaded?.window, outer.window === window,
              let item = editor.dataSourceItem(for: tableID), case .block(let model) = item,
              model is SimpleTableBlockViewModel, model.info.id.utf8.elementsEqual(tableID.utf8),
              item.blockId.utf8.elementsEqual(tableID.utf8),
              let outerIndex = editor.dataSource.indexPath(for: item),
              valid(outerIndex, in: outer),
              let outerCell = outer.cellForItem(at: outerIndex), outerCell.window === window,
              !outerCell.isHidden, outerCell.alpha > 0,
              let content = outerCell.contentView as? EditorContentView<SimpleTableBlockView>,
              let configuration = content.configuration
                as? CellBlockConfiguration<SimpleTableBlockContentConfiguration>,
              configuration.blockConfiguration.info.id.utf8.elementsEqual(tableID.utf8),
              !content.isHidden, content.alpha > 0 else { return nil }
        // This is the original content view's direct native block child.
        let tables = content.subviews.compactMap { $0 as? SimpleTableBlockView }
        guard tables.count == 1, let table = tables.first,
              !table.isHidden, table.alpha > 0,
              let collection = table.spreadsheetLayout.collectionView,
              collection.window === window, collection.isDescendant(of: content),
              collection.collectionViewLayout === table.spreadsheetLayout,
              table.viewModel?.dataSource === table.dataSource,
              !collection.isHidden, collection.alpha > 0 else { return nil }
        collection.layoutIfNeeded()
        guard let index = table.dataSource.indexPath(for: blockID), valid(index, in: collection),
              let nativeItem = table.dataSource.item(for: index), case .block(let nativeModel) = nativeItem,
              nativeModel is TextBlockViewModel, nativeModel.info.id.utf8.elementsEqual(blockID.utf8),
              nativeItem.blockId.utf8.elementsEqual(blockID.utf8),
              let frame = collection.layoutAttributesForItem(at: index)?.frame,
              PinkhaTableCellVisibility.hasFinitePositiveArea(frame),
              PinkhaTableCellVisibility.hasFinitePositiveArea(visibleRect(collection)),
              PinkhaTableCellVisibility.hasFinitePositiveArea(visibleRect(outer)) else { return nil }
        if requireRenderedCell {
            guard outer.indexPathsForVisibleItems.contains(outerIndex),
                  collection.indexPathsForVisibleItems.contains(index),
                  let cell = collection.cellForItem(at: index), cell.window === window,
                  !cell.isHidden, cell.alpha > 0,
                  let textView = cell.contentView as? SpreadsheetBlockView<TextBlockContentView>,
                  let textConfiguration = textView.configuration
                    as? SpreadsheetBlockConfiguration<TextBlockContentConfiguration>,
                  textConfiguration.blockConfiguration.blockId.utf8.elementsEqual(blockID.utf8),
                  !textView.isHidden, textView.alpha > 0 else { return nil }
        }
        return .init(collection: collection, frame: frame)
    }

    private static func validate(blockID: String, tableID: String, path: [String],
                                 context: PinkhaNativeBlockNavigation.Context,
                                 deadline: ContinuousClock.Instant) throws -> EditorPageController {
        try context.validate(path: path)
        guard ContinuousClock().now < deadline else { throw PinkhaNativeBlockNavigationError.timedOut }
        let currentTableID = try self.tableID(blockID: blockID, path: path,
                                             container: context.document.infoContainer)
        guard currentTableID?.utf8.elementsEqual(tableID.utf8) == true else {
            throw PinkhaNativeBlockNavigationError.changedStructure
        }
        guard ContinuousClock().now < deadline else { throw PinkhaNativeBlockNavigationError.timedOut }
        return try context.validate()
    }

    private static func valid(_ index: IndexPath, in collection: UICollectionView) -> Bool {
        index.section >= 0 && index.section < collection.numberOfSections
            && index.item >= 0 && index.item < collection.numberOfItems(inSection: index.section)
    }

    private static func visibleRect(_ collection: UICollectionView) -> CGRect {
        let inset = collection.adjustedContentInset
        return CGRect(x: collection.contentOffset.x + inset.left, y: collection.contentOffset.y + inset.top,
            width: max(0, collection.bounds.width - inset.left - inset.right),
            height: max(0, collection.bounds.height - inset.top - inset.bottom))
    }
}
