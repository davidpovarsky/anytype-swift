import SwiftUI

struct ContinueWritingCardModel {
    let icon: Icon
    let caption: String
    let title: String
    let snippet: String
    let tags: [String]
    let onTap: @MainActor () -> Void
}

struct ContinueWritingCardView: View {

    let model: ContinueWritingCardModel

    var body: some View {
        Button {
            model.onTap()
        } label: {
            VStack(alignment: .leading, spacing: 6) {
                HStack(spacing: 6) {
                    IconView(icon: model.icon)
                        .frame(width: 18, height: 18)
                    AnytypeText(model.caption, style: .relation2Regular)
                        .foregroundStyle(Color.Widget.secondary)
                        .lineLimit(1)
                }
                AnytypeText(model.title, style: .heading)
                    .foregroundStyle(Color.Text.primary)
                    .lineLimit(2)
                if model.snippet.isNotEmpty {
                    AnytypeText(model.snippet, style: .calloutRegular)
                        .foregroundStyle(Color.Text.primary)
                        .lineLimit(2)
                }
                if model.tags.isNotEmpty {
                    tags
                }
            }
            .multilineTextAlignment(.leading)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
            .fixTappableArea()
        }
        .buttonStyle(.plain)
        .background(Color.Background.widget)
        .clipShape(.rect(cornerRadius: 24, style: .continuous))
    }

    private var tags: some View {
        HStack(spacing: 6) {
            ForEach(model.tags, id: \.self) { text in
                TagView(config: TagView.Config(
                    text: text,
                    textColor: Color.Dark.purple,
                    backgroundColor: Color.Light.purple,
                    textFont: .relation2Regular,
                    guidlines: TagView.Guidlines(textPadding: 5, cornerRadius: 6, tagHeight: 20)
                ))
            }
        }
        .padding(.top, 4)
    }
}
