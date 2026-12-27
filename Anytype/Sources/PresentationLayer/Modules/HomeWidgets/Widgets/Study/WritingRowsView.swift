import SwiftUI
import DesignKit

struct WritingRowsView: View {

    let rows: [ListWidgetRowModel]
    var titleStyle: AnytypeFont = .bodySemibold
    let showsMoreButton: Bool
    let onTapMore: () -> Void

    var body: some View {
        WidgetContainerWithEmptyState(showEmpty: rows.isEmpty) {
            VStack(spacing: 0) {
                ForEach(rows) { row in
                    WritingRowView(model: row, titleStyle: titleStyle, showDivider: row.id != rows.last?.id)
                }
                if showsMoreButton {
                    WidgetSeeAllRow(onTap: onTapMore)
                }
            }
        }
    }
}
