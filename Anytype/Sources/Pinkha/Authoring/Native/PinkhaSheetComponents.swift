import SwiftUI

/// Original sheet chrome: DragIndicator + TitleView, with the text actions styled
/// like the ones PropertyListContainerView places in the same header.
struct PinkhaSheetHeader<Trailing: View>: View {
    let title: String
    let closeTitle: String
    let closeIdentifier: String
    let isCloseDisabled: Bool
    let onClose: () -> Void
    let trailing: Trailing

    init(
        title: String,
        closeTitle: String,
        closeIdentifier: String,
        isCloseDisabled: Bool = false,
        onClose: @escaping () -> Void,
        @ViewBuilder trailing: () -> Trailing = { EmptyView() }
    ) {
        self.title = title
        self.closeTitle = closeTitle
        self.closeIdentifier = closeIdentifier
        self.isCloseDisabled = isCloseDisabled
        self.onClose = onClose
        self.trailing = trailing()
    }

    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            TitleView(title: title) {
                Button(action: onClose) {
                    PinkhaSheetHeaderActionLabel(title: closeTitle)
                }
                .buttonStyle(.plain)
                .disabled(isCloseDisabled)
                .accessibilityIdentifier(closeIdentifier)
            } rightButton: {
                trailing
            }
        }
    }
}

struct PinkhaSheetHeaderActionLabel: View {
    let title: String

    var body: some View {
        Text(title)
            .anytypeStyle(.uxBodyRegular)
            .dynamicForegroundStyle(color: .Control.secondary, disabledColor: .Control.tertiary)
            .frame(minHeight: 44)
            .fixTappableArea()
    }
}

/// The asset catalog has no reload glyph, so this is the one SF Symbol in the header.
struct PinkhaSheetRefreshButton: View {
    let accessibilityTitle: String
    let accessibilityIdentifier: String
    let isLoading: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            ZStack {
                if isLoading {
                    CircleLoadingView()
                } else {
                    Image(systemName: "arrow.clockwise")
                        .buttonDynamicForegroundStyle()
                }
            }
            .frame(width: 24, height: 24)
            .frame(minWidth: 44, minHeight: 44, alignment: .trailing)
            .fixTappableArea()
        }
        .buttonStyle(.plain)
        .accessibilityLabel(accessibilityTitle)
        .accessibilityIdentifier(accessibilityIdentifier)
    }
}

struct PinkhaSheetMessage: View {
    let text: String

    var body: some View {
        AnytypeText(text, style: .uxCalloutRegular)
            .foregroundStyle(Color.Text.secondary)
            .multilineTextAlignment(.leading)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, 8)
    }
}

struct PinkhaSheetProgressRow: View {
    let text: String

    var body: some View {
        HStack(spacing: 8) {
            CircleLoadingView()
                .frame(width: 24, height: 24)
            AnytypeText(text, style: .uxCalloutRegular)
                .foregroundStyle(Color.Text.secondary)
            Spacer(minLength: 0)
        }
        .padding(.vertical, 8)
        .accessibilityElement(children: .combine)
    }
}

/// SettingsSectionItemView geometry with the disclosure SpaceShareParticipantView uses for menus.
struct PinkhaSheetMenuRow<MenuContent: View>: View {
    let title: String
    let value: String
    @ViewBuilder let menuContent: MenuContent

    var body: some View {
        Menu {
            menuContent
        } label: {
            HStack(spacing: 12) {
                Text(title)
                    .anytypeStyle(.uxBodyRegular)
                    .dynamicForegroundStyle(color: .Text.primary, disabledColor: .Text.tertiary)
                    .layoutPriority(1)
                Spacer(minLength: 0)
                Text(value)
                    .anytypeStyle(.bodyRegular)
                    .dynamicForegroundStyle(color: .Text.secondary, disabledColor: .Text.tertiary)
                Image(asset: .X18.Disclosure.down)
                    .buttonDynamicForegroundStyle()
            }
            .lineLimit(1)
            .frame(height: 52)
            .newDivider()
            .fixTappableArea()
        }
        .accessibilityLabel(title)
        .accessibilityValue(value)
    }
}

extension View {
    /// FramedTextField's field background, for inputs that need their own focus or a TextEditor.
    func pinkhaFramedInput(isFocused: Bool) -> some View {
        padding(.horizontal, 16)
            .padding(.vertical, 14)
            .background(
                RoundedRectangle(cornerRadius: 16)
                    .fill(isFocused ? Color.Shape.transparentSecondary : Color.Shape.transparentTertiary)
            )
    }
}

/// Read-only counterpart of SettingsSectionItemView.
struct PinkhaSheetInfoRow: View {
    let title: String
    let value: String

    var body: some View {
        HStack(spacing: 12) {
            AnytypeText(title, style: .uxBodyRegular)
                .foregroundStyle(Color.Text.primary)
                .layoutPriority(1)
            Spacer(minLength: 0)
            AnytypeText(value, style: .bodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .truncationMode(.middle)
                .textSelection(.enabled)
        }
        .lineLimit(1)
        .frame(height: 52)
        .newDivider()
        .accessibilityElement(children: .combine)
    }
}
