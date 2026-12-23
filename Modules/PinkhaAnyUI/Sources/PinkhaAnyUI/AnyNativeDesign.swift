#if canImport(UIKit) && canImport(SwiftUI)
import SwiftUI
import UIKit
import DesignKit
import Assets

// The app target owns the original row, header and empty-state components, so a
// package cannot import them. Each port below names the original it mirrors.

/// Port of PlainList.swift. It stays a List because row reordering, folder
/// drops and pull-to-refresh of these screens depend on List cells.
/// No background here: pages and sheets have different ones in dark mode.
public struct AnyNativePlainList<Content: View>: View {
    private let content: Content

    public init(@ViewBuilder content: () -> Content) { self.content = content() }

    public var body: some View {
        List {
            content
                .listRowSeparator(.hidden)
                .listRowInsets(EdgeInsets())
                .listRowBackground(Color.clear)
        }
        .listStyle(.plain)
        .scrollContentBackground(.hidden)
        .scrollIndicators(.never)
    }
}

/// Same chips as the Heart source search (PinkhaScopeTab), so both engines match.
struct AnyNativeScopeTabs<Scope: Identifiable & Equatable>: View {
    let scopes: [Scope]
    let title: KeyPath<Scope, String>
    @Binding var selection: Scope

    var body: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 0) {
                ForEach(scopes) { scope in
                    let isSelected = scope == selection
                    Button { selection = scope } label: {
                        AnytypeText(scope[keyPath: title], style: .uxTitle2Medium)
                            .foregroundStyle(isSelected ? Color.Text.inversion : Color.Text.secondary)
                            .lineLimit(1)
                            .padding(.vertical, 6)
                            .padding(.horizontal, 10)
                            .background(isSelected ? Color.Control.secondary : .clear)
                            .clipShape(.rect(cornerRadius: 16))
                            .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(isSelected ? .isSelected : [])
                }
            }
            .padding(.vertical, 10)
            .padding(.horizontal, 6)
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("any-native-source-scopes")
    }
}

/// Port of ListSectionHeaderView.swift.
public struct AnyNativeSectionHeader: View {
    private let title: String

    public init(_ title: String) { self.title = title }

    public var body: some View {
        AnytypeText(title, style: .uxTitle2Medium)
            .foregroundStyle(Color.Text.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.top, 22)
            .padding(.bottom, 12)
            .padding(.horizontal, 16)
            .accessibilityAddTraits(.isHeader)
    }
}

/// A header followed by its rows; the header scrolls with them as in the original lists.
public struct AnyNativeSection<Content: View>: View {
    private let title: String?
    private let content: Content

    public init(_ title: String? = nil, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = content()
    }

    public var body: some View {
        if let title { AnyNativeSectionHeader(title) }
        content
    }
}

/// Port of ObjectSettingRow.swift. This is the label only: callers keep their
/// own Button or Menu together with its accessibility identifier.
public struct AnyNativeRow<Trailing: View>: View {
    private let title: String
    private let icon: ImageAsset?
    private let titleColor: Color
    private let trailing: Trailing
    @Environment(\.isEnabled) private var isEnabled

    public init(_ title: String, icon: ImageAsset? = nil, titleColor: Color = .Text.primary,
                @ViewBuilder trailing: () -> Trailing) {
        self.title = title
        self.icon = icon
        self.titleColor = titleColor
        self.trailing = trailing()
    }

    public var body: some View {
        HStack(spacing: 12) {
            if let icon { AnyNativeRowIcon(icon) }
            AnytypeText(title, style: .previewTitle1Regular)
                .foregroundStyle(isEnabled ? titleColor : Color.Text.tertiary)
                .lineLimit(2)
                .multilineTextAlignment(.leading)
            Spacer(minLength: 0)
            trailing
        }
        .frame(minHeight: 52)
        .anyNativeDivider()
        .padding(.horizontal, 16)
        .fixTappableArea()
    }
}

public extension AnyNativeRow where Trailing == EmptyView {
    init(_ title: String, icon: ImageAsset? = nil, titleColor: Color = .Text.primary) {
        self.init(title, icon: icon, titleColor: titleColor) { EmptyView() }
    }
}

public struct AnyNativeRowIcon: View {
    private let asset: ImageAsset
    @Environment(\.isEnabled) private var isEnabled

    public init(_ asset: ImageAsset) { self.asset = asset }

    public var body: some View {
        Image(asset: asset)
            .renderingMode(.template)
            .resizable()
            .scaledToFit()
            .frame(width: 24, height: 24)
            .foregroundStyle(isEnabled ? Color.Control.primary : Color.Control.tertiary)
            .accessibilityHidden(true)
    }
}

public struct AnyNativeDisclosureIndicator: View {
    public init() {}

    public var body: some View {
        Image(asset: .RightAttribute.disclosure)
            .renderingMode(.template)
            .foregroundStyle(Color.Control.secondary)
            .accessibilityHidden(true)
    }
}

/// Port of WidgetObjectListCommonRowView.swift with the placeholder icon of CustomIconView.swift.
public struct AnyNativeObjectRow<Trailing: View>: View {
    private let title: String
    private let description: String?
    private let icon: ImageAsset
    private let trailing: Trailing

    public init(_ title: String, description: String? = nil, icon: ImageAsset,
                @ViewBuilder trailing: () -> Trailing) {
        self.title = title
        self.description = description
        self.icon = icon
        self.trailing = trailing()
    }

    public var body: some View {
        HStack(spacing: 12) {
            Image(asset: icon)
                .renderingMode(.template)
                .resizable()
                .scaledToFit()
                .padding(9)
                .frame(width: 48, height: 48)
                .foregroundStyle(Color.Shape.transparentPrimary)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 1) {
                AnytypeText(title, style: .previewTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .lineLimit(1)
                if let description, !description.isEmpty {
                    AnytypeText(description, style: .relation3Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .lineLimit(1)
                }
            }
            Spacer(minLength: 0)
            trailing
        }
        .frame(height: 72)
        .anyNativeDivider()
        .padding(.horizontal, 16)
        .fixTappableArea()
    }
}

public extension AnyNativeObjectRow where Trailing == EmptyView {
    init(_ title: String, description: String? = nil, icon: ImageAsset) {
        self.init(title, description: description, icon: icon) { EmptyView() }
    }
}

/// Port of the icon-free SearchCell.swift layout, sharing the row with trailing actions.
public struct AnyNativeTextRow: View {
    private let title: String
    private let subtitle: String?
    private let titleColor: Color

    public init(_ title: String, subtitle: String? = nil, titleColor: Color = .Text.primary) {
        self.title = title
        self.subtitle = subtitle
        self.titleColor = titleColor
    }

    public var body: some View {
        VStack(alignment: .leading, spacing: 1) {
            AnytypeText(title, style: .previewTitle2Medium)
                .foregroundStyle(titleColor)
                .lineLimit(2)
            if let subtitle, !subtitle.isEmpty {
                AnytypeText(subtitle, style: .relation3Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .lineLimit(2)
            }
        }
        .multilineTextAlignment(.leading)
        .padding(.vertical, 9)
        .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
        .fixTappableArea()
    }
}

/// Port of PropertiesListRowView.swift: name column of 40%, then the value.
public struct AnyNativeValueRow: View {
    private let title: String
    private let value: String
    private let isPlaceholder: Bool
    @State private var width: CGFloat = 0

    public init(_ title: String, value: String, isPlaceholder: Bool = false) {
        self.title = title
        self.value = value
        self.isPlaceholder = isPlaceholder
    }

    public var body: some View {
        HStack(spacing: 8) {
            AnytypeText(title, style: .relation1Regular)
                .foregroundStyle(Color.Text.secondary)
                .lineLimit(2)
                .multilineTextAlignment(.leading)
                .frame(width: width * 0.4, alignment: .leading)
            AnytypeText(value, style: isPlaceholder ? .calloutRegular : .relation1Regular)
                .foregroundStyle(isPlaceholder ? Color.Text.tertiary : Color.Text.primary)
                .lineLimit(3)
                .multilineTextAlignment(.leading)
            Spacer(minLength: 0)
        }
        .padding(.vertical, 4)
        .frame(maxWidth: .infinity, minHeight: 48, alignment: .leading)
        .readSize { width = $0.width }
        .anyNativeDivider()
        .padding(.horizontal, 16)
        .fixTappableArea()
    }
}

/// Name above a long selectable value, for identifiers that do not fit a column.
public struct AnyNativeStackedRow: View {
    private let title: String
    private let value: String

    public init(_ title: String, value: String) {
        self.title = title
        self.value = value
    }

    public var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            AnytypeText(title, style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            AnytypeText(value, style: .relation2Regular)
                .foregroundStyle(Color.Text.primary)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(.vertical, 9)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 16)
    }
}

public struct AnyNativeNote: View {
    private let text: String
    private let color: Color

    public init(_ text: String, color: Color = .Text.secondary) {
        self.text = text
        self.color = color
    }

    public var body: some View {
        AnytypeText(text, style: .relation2Regular)
            .foregroundStyle(color)
            .multilineTextAlignment(.leading)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, 8)
            .padding(.horizontal, 16)
    }
}

/// Port of the expandable section header in ObjectPropertiesView.swift.
public struct AnyNativeDisclosure<Content: View>: View {
    private let title: String
    private let subtitle: String?
    private let identifier: String
    private let content: Content
    @State private var isExpanded = false

    public init(_ title: String, subtitle: String? = nil, identifier: String = "",
                @ViewBuilder content: () -> Content) {
        self.title = title
        self.subtitle = subtitle
        self.identifier = identifier
        self.content = content()
    }

    public var body: some View {
        VStack(spacing: 0) {
            Button { withAnimation { isExpanded.toggle() } } label: {
                HStack(spacing: 10) {
                    Image(asset: isExpanded ? .X18.Disclosure.down : .X18.Disclosure.right)
                        .foregroundStyle(Color.Control.secondary)
                        .accessibilityHidden(true)
                    VStack(alignment: .leading, spacing: 0) {
                        AnytypeText(title, style: .previewTitle1Regular)
                            .foregroundStyle(Color.Text.primary)
                            .multilineTextAlignment(.leading)
                        if let subtitle {
                            AnytypeText(subtitle, style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                                .multilineTextAlignment(.leading)
                        }
                    }
                    Spacer(minLength: 0)
                }
                .padding(.vertical, 4)
                .frame(minHeight: 52)
                .anyNativeDivider()
                .padding(.horizontal, 16)
                .fixTappableArea()
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier(identifier)
            if isExpanded { content }
        }
    }
}

/// Port of AnytypeToggle.swift. The original keeps a private copy of the value;
/// here the binding is the acknowledged native value and must win.
public struct AnyNativeToggle: View {
    private let title: String
    @Binding private var isOn: Bool

    public init(_ title: String, isOn: Binding<Bool>) {
        self.title = title
        _isOn = isOn
    }

    public var body: some View {
        Toggle(isOn: $isOn) {
            AnytypeText(title, style: .uxBodyRegular)
                .foregroundStyle(Color.Text.primary)
                .multilineTextAlignment(.leading)
        }
        .toggleStyle(SwitchToggleStyle(tint: .Control.accent50))
        .padding(.vertical, 8)
        .frame(minHeight: 52)
        .anyNativeDivider()
        .padding(.horizontal, 16)
    }
}

/// Port of EmptyStateView.swift, without its artwork-specific styles.
public struct AnyNativeEmptyState<Actions: View>: View {
    private let title: String
    private let subtitle: String
    private let isError: Bool
    private let actions: Actions

    public init(_ title: String, subtitle: String = "", isError: Bool = false,
                @ViewBuilder actions: () -> Actions) {
        self.title = title
        self.subtitle = subtitle
        self.isError = isError
        self.actions = actions()
    }

    public var body: some View {
        VStack(spacing: 0) {
            Image(asset: isError ? .Dialog.duck : .Dialog.coffee)
                .foregroundStyle(Color.Control.primary)
                .accessibilityHidden(true)
            Spacer.fixedHeight(12)
            AnytypeText(title, style: .uxBodyRegular)
                .foregroundStyle(Color.Text.primary)
                .multilineTextAlignment(.center)
            if !subtitle.isEmpty {
                AnytypeText(subtitle, style: .uxBodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .multilineTextAlignment(.center)
            }
            Spacer.fixedHeight(12)
            actions
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 48)
        .frame(maxWidth: .infinity)
    }
}

public extension AnyNativeEmptyState where Actions == EmptyView {
    init(_ title: String, subtitle: String = "", isError: Bool = false) {
        self.init(title, subtitle: subtitle, isError: isError) { EmptyView() }
    }
}

public struct AnyNativeLoading: View {
    private let title: String?

    public init(_ title: String? = nil) { self.title = title }

    public var body: some View {
        VStack(spacing: 12) {
            DotsView()
                .foregroundStyle(Color.Control.secondary)
                .frame(width: 50, height: 6)
            if let title {
                AnytypeText(title, style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity)
        .accessibilityElement(children: .combine)
    }
}

public struct AnyNativeRowProgress: View {
    public init() {}

    public var body: some View {
        DotsView().foregroundStyle(Color.Control.secondary).frame(width: 30, height: 6)
    }
}

/// Port of MoreIndicator.swift with a full-size touch target.
public struct AnyNativeMoreIcon: View {
    @Environment(\.isEnabled) private var isEnabled

    public init() {}

    public var body: some View {
        Image(asset: .X24.more)
            .renderingMode(.template)
            .foregroundStyle(isEnabled ? Color.Control.secondary : Color.Control.tertiary)
            .frame(width: 44, height: 44)
            .fixTappableArea()
    }
}

/// Icon of a navigation bar item, coloured as navPanelDynamicForegroundStyle.
public struct AnyNativeBarIcon: View {
    private let asset: ImageAsset
    @Environment(\.isEnabled) private var isEnabled

    public init(_ asset: ImageAsset) { self.asset = asset }

    public var body: some View {
        Image(asset: asset)
            .renderingMode(.template)
            .foregroundStyle(isEnabled ? Color.Control.primary : Color.Control.transparentTertiary)
    }
}

public struct AnyNativeBarText: View {
    private let text: String
    @Environment(\.isEnabled) private var isEnabled

    public init(_ text: String) { self.text = text }

    public var body: some View {
        AnytypeText(text, style: .uxBodyRegular)
            .foregroundStyle(isEnabled ? Color.Text.primary : Color.Text.tertiary)
            .lineLimit(1)
    }
}

/// AnytypeTextField on the row grid; it restores the label that AnytypeTextField hides.
public struct AnyNativeTextFieldRow: View {
    private let title: String
    private let axis: Axis
    @Binding private var text: String

    public init(_ title: String, text: Binding<String>, axis: Axis = .horizontal) {
        self.title = title
        self.axis = axis
        _text = text
    }

    public var body: some View {
        AnytypeTextField(placeholder: title, font: .uxBodyRegular, axis: axis, text: $text)
            .foregroundStyle(Color.Text.primary)
            .accessibilityLabel(title)
            .padding(.vertical, 12)
            .frame(minHeight: 52)
            .anyNativeDivider()
            .padding(.horizontal, 16)
    }
}

public extension View {
    /// Port of newDivider in Divider.swift.
    func anyNativeDivider() -> some View {
        overlay(alignment: .bottom) {
            Color.Shape.primary.frame(height: 1 / UIScreen.main.scale)
        }
    }

    /// NavigationHeaderTitle typography over the system bar. The bar itself is
    /// kept: it owns the back button, search drawer and accessibility identity.
    func anyNativeScreenTitle(_ title: String) -> some View {
        navigationTitle(title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    AnytypeText(title, style: .uxTitle1Semibold)
                        .foregroundStyle(Color.Text.primary)
                        .lineLimit(1)
                }
            }
    }
}
#endif
