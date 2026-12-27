import SwiftUI

struct NewWritingTileModel: Identifiable {
    let id: String
    let icon: Icon
    let title: String
    let onTap: @MainActor () async -> Void
}

struct NewWritingTileView: View {

    let model: NewWritingTileModel

    var body: some View {
        AsyncButton {
            await model.onTap()
        } label: {
            VStack(spacing: 6) {
                IconView(icon: model.icon)
                    .frame(width: 24, height: 24)
                AnytypeText(model.title, style: .previewTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .lineLimit(1)
            }
            .padding(.horizontal, 4)
            .frame(maxWidth: .infinity)
            .frame(height: 76)
            .fixTappableArea()
        }
        .buttonStyle(.plain)
        .background(Color.Background.widget)
        .clipShape(.rect(cornerRadius: 24, style: .continuous))
    }
}
