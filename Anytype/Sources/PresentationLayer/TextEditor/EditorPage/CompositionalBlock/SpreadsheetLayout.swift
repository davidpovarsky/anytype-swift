import UIKit
import Combine
import AnytypeCore

final class SpreadsheetLayout: UICollectionViewLayout {
    weak var dataSource: SpreadsheetViewDataSource?
    var itemWidths = [CGFloat]() {
        didSet {
            reset()
        }
    }

    /// The first column is on the right. Index paths keep the stored column order.
    /// UIKit's own mirroring is not used: it follows the application's language rather
    /// than the table's, and would leave the selection outline on the unmirrored side.
    var isRightToLeft = false {
        didSet {
            guard isRightToLeft != oldValue else { return }
            scrollAnchor = nil
            prepare()
            invalidateLayout()
        }
    }
    private var scrollAnchor: ScrollAnchor?

    private var cachedSectionHeights = [Int: CGFloat]()
    private var attributes: [UICollectionViewLayoutAttributes] = []
    private var contentSize = CGSize.zero
    private lazy var selectionAttributes = SelectionDecorationAttributes(
        forSupplementaryViewOfKind: SelectionDecorationView.reusableIdentifier,
        with: IndexPath(row: 0, section: 0)
    )

    override var collectionViewContentSize: CGSize { contentSize }
    private var cancellables = [AnyCancellable]()

    private var lastSelectedAttributes = [UICollectionViewLayoutAttributes]()

    func invalidateEverything() {
        dataSource = nil
        cancellables.removeAll()
        attributes.removeAll()
        invalidateCachedHeights()
        contentSize = .zero
        lastSelectedAttributes.removeAll()
        scrollAnchor = nil
    }

    /// A right-to-left table narrower than the page rests against its right edge.
    override func shouldInvalidateLayout(forBoundsChange newBounds: CGRect) -> Bool {
        isRightToLeft && newBounds.width != collectionView?.bounds.width
    }

    override func invalidateLayout() {
        super.invalidateLayout()
        attributes.removeAll()
    }

    override func layoutAttributesForElements(
        in rect: CGRect
    ) -> [UICollectionViewLayoutAttributes]? {
        guard dataSource?.allModels.count ?? 0 > 0 else {
            return nil
        }

        let attributes = (attributes + [selectionAttributes])

        return attributes
    }
    
    func reselectSelectedCells() {
        guard let collectionView = collectionView else { return }
        let selectedIndexPaths = collectionView.indexPathsForSelectedItems ?? []

        let selectedAttributes = attributes.filter { selectedIndexPaths.contains($0.indexPath) }
        let unionIndexPaths = SpreadsheetSelectionHelper.groupSelected(indexPaths: selectedIndexPaths)

        guard lastSelectedAttributes != selectedAttributes else {
            return
        }

        selectionAttributes.selectedRects = unionIndexPaths.map { indexPaths in // It could be slow. Need improvements.
            indexPaths.compactMap { indexPath in
                let attribute = attributes.first(where: { $0.indexPath == indexPath })

                return attribute?.frame ?? .zero
            }
        }

        lastSelectedAttributes = selectedAttributes
    }

    override func prepare() {
        guard let dataSource = dataSource else {
            return
        }

        for sectionIndex in 0..<dataSource.allModels.count {
            // Re-measure only sections whose cached height was invalidated
            // (a single-cell edit nils one section; `reset()`/`invalidateEverything()`
            // clear the whole cache). Avoids re-measuring the entire table on every
            // attribute-only invalidation.
            if cachedSectionHeights[sectionIndex] != nil { continue }

            var sectionMaxHeight: CGFloat = 0

            for rowIndex in 0..<dataSource.allModels[sectionIndex].count {
                let indexPath = IndexPath(row: rowIndex, section: sectionIndex)

                guard let columnWidth = itemWidths[safe: rowIndex] else {
                    continue
                }

                let cell = dataSource.templateCell(at: indexPath)
                
                let maxSize = CGSize(
                    width: columnWidth,
                    height: .greatestFiniteMagnitude
                )
                let size = cell.systemLayoutSizeFitting(
                    maxSize,
                    withHorizontalFittingPriority: .required,
                    verticalFittingPriority: .fittingSizeLevel
                )

                sectionMaxHeight = size.height > sectionMaxHeight ? size.height : sectionMaxHeight
            }

            cachedSectionHeights[sectionIndex] = sectionMaxHeight
        }

        reloadAttributesCache()
    }

    private func reset() {
        // Column widths changed: every cached height is stale (width drives text wrapping).
        invalidateCachedHeights()
        prepare()
    }

    private func reloadAttributesCache() {
        attributes.removeAll()

        guard let dataSource = dataSource else {
            return
        }

        let columnsWidth = itemWidths.reduce(0, +) + 4
        let contentWidth = isRightToLeft ? max(columnsWidth, visibleWidth) : columnsWidth
        var fullHeight: CGFloat = 0
        var originY: CGFloat = 2
        for sectionIndex in 0..<dataSource.allModels.count {
            guard let maxSectionHeight = cachedSectionHeights[sectionIndex] else {
                        anytypeAssertionFailure("Reload attributes cache broken logic")
                        return
                    }

            var originX: CGFloat = isRightToLeft ? contentWidth - 2 : 2
            fullHeight = fullHeight + maxSectionHeight

            for row in 0..<dataSource.allModels[sectionIndex].count {
                guard let rowWidth = itemWidths[safe: row] else { continue }
                let indexPath = IndexPath(row: row, section: sectionIndex)

                if isRightToLeft { originX = originX - rowWidth }

                let rowLayoutAttributes = UICollectionViewLayoutAttributes(forCellWith: indexPath)
                rowLayoutAttributes.frame = .init(
                    origin: .init(x: originX, y: originY),
                    size: .init(width: rowWidth, height: maxSectionHeight)
                )

                attributes.append(rowLayoutAttributes)

                if !isRightToLeft { originX = originX + rowWidth }
            }

            originY = originY + maxSectionHeight
        }

        // Before the outline, which has to cover the columns as they are now.
        contentSize = .init(width: contentWidth, height: fullHeight + 10 + 2)
        selectionAttributes.frame = .init(origin: .zero, size: contentSize)
        selectionAttributes.zIndex = 14

        reselectSelectedCells()
    }

    private var visibleWidth: CGFloat {
        guard let collectionView else { return 0 }
        let inset = collectionView.adjustedContentInset
        return max(0, collectionView.bounds.width - inset.left - inset.right)
    }
}

// MARK: - Opening a wide right-to-left table at its first column

extension SpreadsheetLayout {
    private struct ScrollAnchor {
        let contentWidth: CGFloat
        let viewportWidth: CGFloat
        /// How far the reader has scrolled from the first column.
        let distance: CGFloat
    }

    /// UIKit measures scrolling from the left, so a wide table would open at its last
    /// column, and a new column or a rotation would move the text being read. Called on
    /// every layout pass, because UIKit clamps the offset before a resize reaches here.
    func keepRightToLeftPosition() {
        guard isRightToLeft, let collectionView, collectionView.bounds.width > 0,
              !itemWidths.isEmpty else { return }
        let inset = collectionView.adjustedContentInset
        let viewportWidth = collectionView.bounds.width
        let start = max(-inset.left, contentSize.width + inset.right - viewportWidth)
        if let scrollAnchor, scrollAnchor.contentWidth == contentSize.width,
           scrollAnchor.viewportWidth == viewportWidth {
            self.scrollAnchor = .init(contentWidth: contentSize.width, viewportWidth: viewportWidth,
                                      distance: start - collectionView.contentOffset.x)
            return
        }
        let distance = min(max(0, scrollAnchor?.distance ?? 0), start + inset.left)
        scrollAnchor = .init(contentWidth: contentSize.width, viewportWidth: viewportWidth, distance: distance)
        collectionView.contentOffset.x = start - distance
    }
}

extension SpreadsheetLayout {
    // Drop all memoized section heights: content/structure of `allModels` changed,
    // so every section must be re-measured on the next `prepare()`.
    func invalidateCachedHeights() {
        cachedSectionHeights.removeAll()
    }

    func setNeedsLayout(indexPath: IndexPath) {
        guard let dataSource = dataSource,
              dataSource.contentConfigurationProvider(at: indexPath).isNotNil else { return }
        cachedSectionHeights[indexPath.section] = nil
        
        prepare()
        invalidateLayout()
    }
}
