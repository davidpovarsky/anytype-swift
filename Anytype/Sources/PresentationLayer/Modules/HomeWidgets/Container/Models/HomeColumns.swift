import SwiftUI

enum HomeColumn: Sendable {
    case study
    case list
}

extension HomeSection {
    /// The column of the section where the home screen has two of them.
    var column: HomeColumn {
        switch self {
        case .pinned, .unread, .myFavorites, .continueWriting, .newWriting, .openQuestions: .study
        case .recentlyEdited, .objects, .allWritings, .bin: .list
        }
    }
}

enum HomeColumnsMetrics {
    static let spacing: CGFloat = 24
    private static let minWidth: CGFloat = 900

    /// An iPad in landscape has room for the study beside the list. A narrow window, a portrait
    /// iPad and a choice of sections that would leave one column empty keep a single column.
    static func usesTwoColumns(size: CGSize, isPad: Bool, sections: [HomeSection]) -> Bool {
        guard isPad, size.width >= minWidth, size.width > size.height else { return false }
        let columns = Set(sections.filter { $0 != .bin }.map(\.column))
        return columns.count == 2
    }
}

/// One stack or two columns over the same views, so rotating the iPad keeps their state.
struct HomeColumnsLayout: Layout {

    let twoColumns: Bool

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.replacingUnspecifiedDimensions().width
        var heights: [HomeColumn: CGFloat] = [:]
        for subview in subviews {
            heights[column(of: subview), default: 0] += height(of: subview, width: width)
        }
        return CGSize(width: width, height: heights.values.max() ?? 0)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let itemWidth = columnWidth(width: bounds.width)
        var heights: [HomeColumn: CGFloat] = [:]
        for subview in subviews {
            let target = column(of: subview)
            let top = heights[target, default: 0]
            // SwiftUI mirrors the positions in a right-to-left layout.
            let x = target == .study ? bounds.minX : bounds.minX + itemWidth + HomeColumnsMetrics.spacing
            subview.place(
                at: CGPoint(x: x, y: bounds.minY + top),
                anchor: .topLeading,
                proposal: ProposedViewSize(width: itemWidth, height: nil)
            )
            heights[target] = top + height(of: subview, width: bounds.width)
        }
    }

    private func column(of subview: LayoutSubview) -> HomeColumn {
        twoColumns ? subview[HomeColumnLayoutKey.self] : .study
    }

    private func columnWidth(width: CGFloat) -> CGFloat {
        twoColumns ? max(0, (width - HomeColumnsMetrics.spacing) / 2) : width
    }

    private func height(of subview: LayoutSubview, width: CGFloat) -> CGFloat {
        subview.sizeThatFits(ProposedViewSize(width: columnWidth(width: width), height: nil)).height
    }
}

private struct HomeColumnLayoutKey: LayoutValueKey {
    static let defaultValue = HomeColumn.study
}

extension View {
    func homeColumn(_ column: HomeColumn) -> some View {
        layoutValue(key: HomeColumnLayoutKey.self, value: column)
    }
}
