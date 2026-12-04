import Foundation

/// Physical rectangles supplied by the original UIKit views, all expressed in
/// the table collection's coordinate space. This owns no layout or scroll state.
public enum PinkhaTableCellVisibility {
    public static func hasFinitePositiveArea(_ rect: CGRect) -> Bool {
        !rect.isNull && !rect.isInfinite
            && rect.size.width > 0 && rect.size.height > 0
            && [rect.origin.x, rect.origin.y, rect.size.width, rect.size.height,
                rect.maxX, rect.maxY].allSatisfy(\.isFinite)
    }

    /// A cell must have one common visible area through BOTH nested viewports.
    /// Separate intersections can describe disjoint, entirely clipped regions.
    public static func visibleIntersection(cell: CGRect, tableViewport: CGRect,
                                           editorViewport: CGRect) -> CGRect? {
        guard hasFinitePositiveArea(cell), hasFinitePositiveArea(tableViewport),
              hasFinitePositiveArea(editorViewport) else { return nil }
        let visible = cell.intersection(tableViewport).intersection(editorViewport)
        return hasFinitePositiveArea(visible) ? visible : nil
    }
}
