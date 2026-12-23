import SwiftUI
import Services
import TorahInspectorCore
import TorahInspectorUI

extension TorahInspectorTheme {
    @MainActor
    static let anytype = TorahInspectorTheme(
        primaryText: Color.Text.primary,
        secondaryText: Color.Text.secondary,
        accent: Color.Control.accent100,
        // Sheet colour of the original app; the page colour is black in dark mode.
        background: Color.Background.secondary,
        elevatedSurface: Color.Background.secondary,
        divider: Color.Shape.secondary,
        components: .anytype
    ) { value, role in
        let style: AnytypeFont = switch role {
        case .heading: .uxTitle2Semibold
        case .body: .bodyRegular
        case .sourceBody: .uxBodyRegular
        case .caption: .caption1Regular
        case .button: .bodySemibold
        }
        return AnyView(AnytypeText(value, style: style))
    }
}

private extension TorahInspectorComponents {
    @MainActor
    static let anytype = TorahInspectorComponents(
        text: { context in
            // AnytypeText sets its own color, so an outer foregroundStyle would be ignored.
            AnyView(
                AnytypeText(context.value, style: context.style.anytypeFont)
                    .foregroundStyle(context.color)
            )
        },
        icon: { icon in icon.anytypeView },
        toolTabs: { context in AnyView(TorahInspectorAnytypeTabs(context: context)) },
        button: { context in
            AnyView(
                StandardButton(
                    .text(context.title),
                    style: context.prominence == .primary ? .primaryMedium : .secondarySmall,
                    action: { context.action() }
                )
            )
        },
        container: { context in AnyView(TorahInspectorAnytypeContainer(context: context)) },
        searchField: { context in
            AnyView(
                SearchBar(
                    text: context.text,
                    focused: false,
                    placeholder: context.placeholder,
                    shouldShowDivider: false,
                    textFieldAccessibilityIdentifier: context.accessibilityIdentifier
                )
                // SearchBar adds the same side inset as the screen that holds it.
                .padding(.horizontal, -16)
            )
        },
        rowSpacing: 0,
        contentInsets: EdgeInsets(top: 0, leading: 16, bottom: 16, trailing: 16)
    )
}

private struct TorahInspectorAnytypeTabs: View {
    let context: TorahInspectorToolTabsContext

    var body: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 0) {
                ForEach(context.items) { item in
                    PinkhaScopeTab(
                        title: item.title,
                        isSelected: context.selection.wrappedValue == item.id
                    ) {
                        context.selection.wrappedValue = item.id
                    }
                }
            }
            .padding(.vertical, 10)
            .padding(.horizontal, 6)
        }
    }
}

private struct TorahInspectorAnytypeContainer: View {
    let context: TorahInspectorContainerContext

    var body: some View {
        switch context.kind {
        case .source where context.isNested:
            // The commentary group already draws the divider.
            context.content
                .padding(.vertical, 8)
        case .topic:
            context.content
                .padding(.horizontal, 10)
                .padding(.vertical, 7)
                .background(Color.Shape.transparentSecondary)
                .clipShape(.rect(cornerRadius: 10))
        case .selectedSegment:
            context.content
                .padding(12)
                .background(Color.Shape.transparentSecondary)
                .clipShape(.rect(cornerRadius: 10))
        case .notice:
            context.content
                .padding(.vertical, 12)
        default:
            context.content
                .padding(.vertical, 12)
                .newDivider()
        }
    }
}

private extension TorahInspectorTextStyle {
    var anytypeFont: AnytypeFont {
        switch self {
        case .navigationTitle, .panelTitle: .uxTitle1Semibold
        case .heading, .emptyTitle: .uxTitle2Semibold
        case .rowTitle: .previewTitle2Medium
        case .sourceBody: .uxBodyRegular
        case .body, .expandedSource, .commentary, .message, .emptyMessage: .uxCalloutRegular
        case .notice, .caption: .relation2Regular
        case .captionStrong, .footnoteStrong: .caption1Medium
        case .footnote: .relation3Regular
        case .button: .bodySemibold
        case .action: .uxCalloutMedium
        }
    }
}

private extension TorahInspectorIcon {
    var anytypeView: AnyView {
        AnyView(
            Image(asset: asset)
                .renderingMode(.template)
                .resizable()
                .scaledToFit()
                .frame(width: size, height: size)
                .foregroundStyle(color)
        )
    }

    private var asset: ImageAsset {
        switch self {
        case .add: .X24.plus
        case .close: .X24.close
        case .search: .X24.search
        case .showTools: .CustomIcons.options
        case .fullSource, .reference: .CustomIcons.book
        case .enlarge: .CustomIcons.expand
        case .expand: .X18.Disclosure.down
        case .collapse: .X18.Disclosure.up
        case .topic: .CustomIcons.pricetag
        case .document(let document):
            document.iconName.flatMap { CustomIcon(fromString: $0) }?.imageAsset
                ?? (document.kind == .note ? .CustomIcons.documentText : .CustomIcons.document)
        case .openInNewTab: .X24.open
        case .viewDetails: .X18.Disclosure.right
        case .info: .CustomIcons.informationCircle
        case .warning: .CustomIcons.alertCircle
        case .libraryReady: .CustomIcons.checkmarkCircle
        case .library: .CustomIcons.library
        }
    }

    private var size: CGFloat {
        switch self {
        case .close, .search, .showTools, .fullSource, .enlarge, .add: 24
        case .reference, .document: 20
        case .expand, .collapse, .viewDetails, .openInNewTab, .topic, .info, .warning, .libraryReady, .library: 18
        }
    }

    private var color: Color {
        switch self {
        case .close, .search, .showTools, .fullSource, .enlarge, .add: Color.Control.primary
        case .openInNewTab, .viewDetails: Color.Control.accent100
        default: Color.Control.secondary
        }
    }
}
