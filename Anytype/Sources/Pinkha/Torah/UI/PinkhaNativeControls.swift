import SwiftUI

/// Same metrics as the section tabs in the original GlobalSearchView.sectionView.
struct PinkhaScopeTab: View {
    let title: String
    let isSelected: Bool
    let onTap: () -> Void

    var body: some View {
        Button {
            guard !isSelected else { return }
            UISelectionFeedbackGenerator().selectionChanged()
            onTap()
        } label: {
            AnytypeText(title, style: .uxTitle2Medium)
                .foregroundStyle(isSelected ? Color.Text.inversion : Color.Text.secondary)
                .lineLimit(1)
                .padding(.vertical, 6)
                .padding(.horizontal, 10)
                .background(isSelected ? Color.Control.secondary : .clear)
                .clipShape(.rect(cornerRadius: 16))
                .fixTappableArea()
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

/// Same spinner and text as the original UploadStatusBannerView, without its floating capsule.
struct PinkhaInlineProgress: View {
    let text: String

    var body: some View {
        HStack(spacing: 6) {
            CircleLoadingView(Color.Control.primary)
                .frame(width: 18, height: 18)
                .accessibilityHidden(true)
            AnytypeText(text, style: .caption1Medium)
                .foregroundStyle(Color.Text.secondary)
        }
        .accessibilityElement(children: .combine)
    }
}
