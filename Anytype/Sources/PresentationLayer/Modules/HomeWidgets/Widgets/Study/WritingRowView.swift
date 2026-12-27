import SwiftUI
import DesignKit

/// The home screen's own row, 20 pt icon and semibold title, with a second line.
struct WritingRowView: View {

    let model: ListWidgetRowModel
    var titleStyle: AnytypeFont = .bodySemibold
    let showDivider: Bool

    var body: some View {
        Button {
            model.onTap()
        } label: {
            HStack(spacing: 12) {
                IconView(icon: model.icon)
                    .frame(width: 20, height: 20)

                VStack(alignment: .leading, spacing: 0) {
                    AnytypeText(model.title, style: titleStyle)
                        .foregroundStyle(Color.Text.primary)
                        .lineLimit(1)
                    if let description = model.description, description.isNotEmpty {
                        AnytypeText(description, style: .relation2Regular)
                            .foregroundStyle(Color.Widget.secondary)
                            .lineLimit(1)
                    }
                }

                Spacer(minLength: 0)
            }
            .padding(.horizontal, 16)
            .frame(height: 64)
            .fixTappableArea()
        }
        .buttonStyle(.plain)
        .if(showDivider, transform: {
            $0.newDivider(leadingPadding: 16, trailingPadding: 16, color: .Widget.divider)
        })
    }
}
