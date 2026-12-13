import SwiftUI

struct PageNavigationBackButton: View {

    private let useExpandedTapArea: Bool
    private let onBack: (() -> Void)?
    private let onBackToRoot: (() -> Void)?

    @Environment(\.pageNavigation) private var pageNavigation
    @Environment(\.pageNavigationHiddenBackButton) private var pageNavigationHiddenBackButton

    init(useExpandedTapArea: Bool = true,
         onBack: (() -> Void)? = nil,
         onBackToRoot: (() -> Void)? = nil) {
        self.useExpandedTapArea = useExpandedTapArea
        self.onBack = onBack
        self.onBackToRoot = onBackToRoot
    }

    var body: some View {
        ExpandedTapAreaButton(insets: useExpandedTapArea ? ExpandedTapAreaButtonConstants.defaultInsets : EdgeInsets()) {
            if let onBack { onBack() }
            else { pageNavigation.pop() }
        } label: {
            Image(asset: .X24.back)
                .navPanelDynamicForegroundStyle()
        }
        .simultaneousGesture(
            LongPressGesture(minimumDuration: 0.3)
                .onEnded { _ in
                    if let onBackToRoot { onBackToRoot() }
                    else { pageNavigation.popToFirstInSpace() }
                }
        )
        .if(pageNavigationHiddenBackButton, transform: {
            $0.hidden()
        })
        .accessibilityLabel(Loc.back)
        .accessibilityIdentifier("pinkha.heart.navigation.back")
    }
}

extension EnvironmentValues {
    @Entry var pageNavigationHiddenBackButton = false
}

extension View {
    func pageNavigationHiddenBackButton(_ value: Bool) -> some View {
        environment(\.pageNavigationHiddenBackButton, value)
    }
}
