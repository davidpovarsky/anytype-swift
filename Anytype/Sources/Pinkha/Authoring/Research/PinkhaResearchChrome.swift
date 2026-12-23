import SwiftUI
import DesignKit

// Shared chrome of the study screens. Each piece composes an original Anytype
// component; metrics come from the original named in its comment.

extension ContainerValues {
    /// Rows carry their own height and divider, so a section adds no padding.
    @Entry var isPinkhaStudyRow: Bool = false
}

// MARK: - Sheet

extension View {
    /// Sheet header of the original modal screens: DragIndicator and NavigationHeader.
    func pinkhaStudyHeader<Leading: View, Trailing: View>(
        _ title: String,
        @ViewBuilder leading: () -> Leading,
        @ViewBuilder trailing: () -> Trailing
    ) -> some View {
        VStack(spacing: 0) {
            DragIndicator()
            NavigationHeader(enableBackgroundBlur: false, leftContent: leading, titleContent: {
                NavigationHeaderTitle(title: title)
                    .accessibilityAddTraits(.isHeader)
            }, rightContent: trailing)
            .padding(.bottom, 4)
            foregroundStyle(Color.Text.primary)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
        }
        .background(Color.Background.secondary)
        .toolbar(.hidden, for: .navigationBar)
    }

    func pinkhaStudyHeader<Leading: View>(
        _ title: String,
        @ViewBuilder leading: () -> Leading
    ) -> some View {
        pinkhaStudyHeader(title, leading: leading, trailing: { EmptyView() })
    }
}

/// Glyph button of NavigationHeader (see NavigationHeaderLeftButton), with a caller-owned action.
struct PinkhaStudyHeaderButton: View {
    let title: String
    let asset: ImageAsset
    let action: @MainActor () -> Void

    init(_ title: String, asset: ImageAsset = .X24.close, action: @escaping @MainActor () -> Void) {
        self.title = title
        self.asset = asset
        self.action = action
    }

    var body: some View {
        ExpandedTapAreaButton(action: action) {
            PinkhaStudyHeaderGlyph(asset: asset)
        }
        .accessibilityLabel(title)
    }
}

struct PinkhaStudyHeaderBack: View {
    let title: String
    let action: @MainActor () -> Void

    init(_ title: String, action: @escaping @MainActor () -> Void) {
        self.title = title
        self.action = action
    }

    var body: some View {
        PinkhaStudyHeaderButton(title, asset: .X24.back, action: action)
    }
}

struct PinkhaStudyHeaderGlyph: View {
    let asset: ImageAsset

    var body: some View {
        Image(asset: asset)
            .renderingMode(.template)
            .navPanelDynamicForegroundStyle()
            .frame(width: NavigationHeaderConstants.buttonSize, height: NavigationHeaderConstants.buttonSize)
            .glassEffectInteractiveIOS26(in: Circle())
    }
}

/// Text action of the original editing sheets (SettingsInfoEditingView).
struct PinkhaStudyHeaderTextButton: View {
    let title: String
    let action: @MainActor () -> Void

    init(_ title: String, action: @escaping @MainActor () -> Void) {
        self.title = title
        self.action = action
    }

    var body: some View {
        Button(action: action) {
            Text(title)
                .anytypeStyle(.previewTitle1Medium)
                .dynamicForegroundStyle(color: .Text.primary, disabledColor: .Text.tertiary)
        }
    }
}

/// Tab strip with the look of ViewWidgetTabsView, built from accessible buttons.
struct PinkhaStudyTabs: View {
    let titles: [String]
    @Binding var selection: Int

    var body: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 16) {
                ForEach(Array(titles.enumerated()), id: \.offset) { index, title in
                    Button { selection = index } label: {
                        AnytypeText(title, style: .previewTitle2Medium)
                            .foregroundStyle(index == selection ? Color.Text.primary : Color.Widget.inactiveTab)
                            .frame(height: 40)
                            .fixTappableArea()
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(index == selection ? .isSelected : [])
                    .accessibilityIdentifier("pinkha-study-tab-\(index)")
                }
            }
            .padding(.horizontal, 16)
        }
        .frame(height: 40)
    }
}

// MARK: - List

/// ScrollView and rows, as in the original search and settings lists.
struct PinkhaStudyList<Content: View>: View {
    @ViewBuilder let content: Content

    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 0) {
                content
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 32)
        }
        .scrollDismissesKeyboard(.interactively)
    }
}

private struct PinkhaStudySectionRow: Identifiable {
    struct ID: Hashable {
        let section: Namespace.ID
        let subview: Subview.ID
    }

    let section: Namespace.ID
    let subview: Subview

    var id: ID { ID(section: section, subview: subview.id) }
}

struct PinkhaStudySection<Content: View, Header: View, Footer: View>: View {
    let content: Content
    let header: Header
    let footer: Footer
    @Namespace private var sectionID

    init(@ViewBuilder content: () -> Content, @ViewBuilder header: () -> Header,
         @ViewBuilder footer: () -> Footer) {
        self.content = content()
        self.header = header()
        self.footer = footer()
    }

    var body: some View {
        Section {
            // Subview ids repeat between sections. Without the section in the id, the shared
            // LazyVStack kept rows of the previous tab in place of this section's first rows.
            Group(subviews: content) { subviews in
                ForEach(subviews.map { PinkhaStudySectionRow(section: sectionID, subview: $0) }) { row in
                    row.subview.padding(.vertical, row.subview.containerValues.isPinkhaStudyRow ? 0 : 6)
                }
            }
        } header: {
            header
        } footer: {
            footer
        }
    }
}

extension PinkhaStudySection where Header == EmptyView, Footer == EmptyView {
    init(@ViewBuilder content: () -> Content) {
        self.init(content: content, header: { EmptyView() }, footer: { EmptyView() })
    }
}

extension PinkhaStudySection where Footer == EmptyView {
    init(@ViewBuilder content: () -> Content, @ViewBuilder header: () -> Header) {
        self.init(content: content, header: header, footer: { EmptyView() })
    }
}

extension PinkhaStudySection where Header == PinkhaStudySectionTitle, Footer == EmptyView {
    init(_ title: String, @ViewBuilder content: () -> Content) {
        self.init(content: content, header: { PinkhaStudySectionTitle(title) }, footer: { EmptyView() })
    }
}

struct PinkhaStudySectionTitle: View {
    let title: String

    init(_ title: String) { self.title = title }

    var body: some View {
        ListSectionHeaderView(title: title)
            .accessibilityAddTraits(.isHeader)
    }
}

/// Secondary copy between rows.
struct PinkhaStudyNote: View {
    let text: String

    init(_ text: String) { self.text = text }

    var body: some View {
        AnytypeText(text, style: .caption1Regular)
            .foregroundStyle(Color.Text.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Empty list or an error in place of its rows.
struct PinkhaStudyMessage: View {
    let text: String

    init(_ text: String) { self.text = text }

    var body: some View {
        AnytypeText(text, style: .uxBodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, 6)
    }
}

struct PinkhaStudyLoading: View {
    let text: String?

    init(_ text: String? = nil) { self.text = text }

    var body: some View {
        HStack(spacing: 12) {
            CircleLoadingView()
                .frame(width: 24, height: 24)
            if let text {
                AnytypeText(text, style: .uxCalloutRegular)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
        .frame(maxWidth: .infinity, minHeight: 52, alignment: text == nil ? .center : .leading)
        .accessibilityElement(children: .combine)
        .containerValue(\.isPinkhaStudyRow, true)
    }
}

// MARK: - Rows

/// Row that opens another screen or starts an action (SettingsSectionItemView).
struct PinkhaStudyActionRow: View {
    let title: String
    let icon: ImageAsset
    let opensScreen: Bool
    let action: @MainActor () -> Void

    init(_ title: String, icon: ImageAsset, opensScreen: Bool = true,
         action: @escaping @MainActor () -> Void) {
        self.title = title
        self.icon = icon
        self.opensScreen = opensScreen
        self.action = action
    }

    var body: some View {
        SettingsSectionItemView(name: title, imageAsset: icon,
                                decoration: opensScreen ? .arrow() : nil, onTap: { action() })
            .containerValue(\.isPinkhaStudyRow, true)
    }
}

/// Inline command below or between rows.
struct PinkhaStudyButton: View {
    let title: String
    let style: StandardButtonStyle
    let action: @MainActor () -> Void

    init(_ title: String, style: StandardButtonStyle = .secondarySmall,
         action: @escaping @MainActor () -> Void) {
        self.title = title
        self.style = style
        self.action = action
    }

    var body: some View {
        StandardButton(title, style: style) { action() }
    }
}

/// Current value and a menu of choices, laid out like SettingsSectionItemView.
struct PinkhaStudyPicker<Selection: Hashable, Options: View>: View {
    let title: String
    let value: String
    @Binding var selection: Selection
    @ViewBuilder let options: Options

    init(_ title: String, value: String, selection: Binding<Selection>,
         @ViewBuilder options: () -> Options) {
        self.title = title
        self.value = value
        self._selection = selection
        self.options = options()
    }

    var body: some View {
        Menu {
            Picker(title, selection: $selection) { options }
                .pickerStyle(.inline)
                .labelsHidden()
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
                    .lineLimit(1)
                Image(asset: .RightAttribute.disclosure)
                    .renderingMode(.template)
                    .dynamicForegroundStyle(color: .Control.secondary, disabledColor: .Control.tertiary)
            }
            .frame(minHeight: 52)
            .newDivider()
            .fixTappableArea()
        }
        .accessibilityLabel(title)
        .accessibilityValue(value)
        .containerValue(\.isPinkhaStudyRow, true)
    }
}

/// AnytypeToggle copies its initial value, while these filters are also reset
/// from outside; the same style is therefore applied to a bound Toggle.
struct PinkhaStudyToggle: View {
    let title: String
    @Binding var isOn: Bool

    init(_ title: String, isOn: Binding<Bool>) {
        self.title = title
        self._isOn = isOn
    }

    var body: some View {
        Toggle(isOn: $isOn) {
            AnytypeText(title, style: .uxBodyRegular)
                .foregroundStyle(Color.Text.primary)
        }
        .toggleStyle(SwitchToggleStyle(tint: .Control.accent50))
        .frame(minHeight: 52)
        .newDivider()
        .containerValue(\.isPinkhaStudyRow, true)
    }
}

/// Multiple choice with the original check circle in place of a switch.
struct PinkhaStudyCheckRow<Label: View>: View {
    @Binding var isOn: Bool
    @ViewBuilder let label: Label

    var body: some View {
        Button { isOn.toggle() } label: {
            HStack(alignment: .center, spacing: 12) {
                AnytypeCircleCheckbox(checked: isOn)
                label
            }
            .pinkhaStudyCell()
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(isOn ? .isSelected : [])
        .containerValue(\.isPinkhaStudyRow, true)
    }
}

struct PinkhaStudySearchField: View {
    let placeholder: String
    @Binding var text: String
    let identifier: String?

    init(_ placeholder: String, text: Binding<String>, identifier: String? = nil) {
        self.placeholder = placeholder
        self._text = text
        self.identifier = identifier
    }

    var body: some View {
        // SearchBar brings the 16pt screen margin that the list already applies.
        SearchBar(text: $text, focused: false, placeholder: placeholder, shouldShowDivider: false,
                  textFieldAccessibilityIdentifier: identifier)
            .padding(.horizontal, -16)
            .containerValue(\.isPinkhaStudyRow, true)
    }
}

/// FramedTextField frame around a TextEditor, which keeps paragraph editing.
struct PinkhaStudyTextEditor: View {
    let title: String
    @Binding var text: String
    let minHeight: CGFloat
    @FocusState private var isFocused: Bool

    init(_ title: String, text: Binding<String>, minHeight: CGFloat) {
        self.title = title
        self._text = text
        self.minHeight = minHeight
    }

    var body: some View {
        TextEditor(text: $text)
            .font(AnytypeFontBuilder.font(anytypeFont: .bodyRegular))
            .foregroundStyle(Color.Text.primary)
            .scrollContentBackground(.hidden)
            .focused($isFocused)
            .frame(minHeight: minHeight)
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(
                RoundedRectangle(cornerRadius: 16)
                    .fill(isFocused ? Color.Shape.transparentSecondary : Color.Shape.transparentTertiary)
            )
            .accessibilityLabel(title)
    }
}

// MARK: - Object rows

extension View {
    /// Multi-line variant of the SearchCell row: same divider and leading layout.
    func pinkhaStudyCell() -> some View {
        frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
            .padding(.vertical, 12)
            .newDivider()
            .fixTappableArea()
            .pinkhaStudyRow()
    }

    /// Needed again on a Button around a cell: values do not leave its label.
    func pinkhaStudyRow() -> some View {
        containerValue(\.isPinkhaStudyRow, true)
    }
}

/// Title and metadata lines with the SearchCell typography.
struct PinkhaStudyRowText: View {
    let title: String
    let details: [String]
    let snippet: String?
    let titleLineLimit: Int?

    init(_ title: String, details: [String?] = [], snippet: String? = nil, titleLineLimit: Int? = nil) {
        self.title = title
        self.details = details.compactMap { $0 }.filter { !$0.isEmpty }
        self.snippet = snippet
        self.titleLineLimit = titleLineLimit
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            AnytypeText(title, style: .previewTitle2Medium)
                .foregroundStyle(Color.Text.primary)
                .lineLimit(titleLineLimit)
                .fixedSize(horizontal: false, vertical: true)
            if let snippet, !snippet.isEmpty {
                AnytypeText(snippet, style: .previewTitle2Regular)
                    .foregroundStyle(Color.Text.primary)
                    .lineLimit(3)
                    .accessibilityLabel(String(snippet.prefix(180)))
            }
            ForEach(Array(details.enumerated()), id: \.offset) { _, detail in
                AnytypeText(detail, style: .relation2Regular)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
        .multilineTextAlignment(.leading)
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Trailing actions of a row, with the original "more" glyph.
struct PinkhaStudyRowMenu<Content: View>: View {
    let title: String
    @ViewBuilder let content: Content

    init(_ title: String, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = content()
    }

    var body: some View {
        Menu { content } label: {
            Image(asset: .X24.more)
                .renderingMode(.template)
                .buttonDynamicForegroundStyle()
                .frame(width: 44, height: 44)
                .fixTappableArea()
        }
        .accessibilityLabel(title)
    }
}

struct PinkhaStudyDisclosure: View {
    var body: some View {
        Image(asset: .RightAttribute.disclosure)
            .renderingMode(.template)
            .buttonDynamicForegroundStyle()
            .accessibilityHidden(true)
    }
}

struct PinkhaStudyCheckmark: View {
    var body: some View {
        Image(asset: .X24.tick)
            .renderingMode(.template)
            .foregroundStyle(Color.Control.primary)
            .accessibilityHidden(true)
    }
}

/// Folding block inside a panel.
struct PinkhaStudyDisclosureGroup<Content: View>: View {
    let title: String
    @Binding var isExpanded: Bool
    @ViewBuilder let content: Content

    init(_ title: String, isExpanded: Binding<Bool>, @ViewBuilder content: () -> Content) {
        self.title = title
        self._isExpanded = isExpanded
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Button {
                withAnimation { isExpanded.toggle() }
            } label: {
                HStack(spacing: 8) {
                    AnytypeText(title, style: .caption1Medium)
                        .foregroundStyle(Color.Text.secondary)
                    Image(asset: isExpanded ? .X18.Disclosure.up : .X18.Disclosure.down)
                        .renderingMode(.template)
                        .foregroundStyle(Color.Control.secondary)
                    Spacer(minLength: 0)
                }
                .frame(minHeight: 36)
                .fixTappableArea()
            }
            .buttonStyle(.plain)
            .accessibilityAddTraits(.isHeader)
            if isExpanded { content }
        }
    }
}
