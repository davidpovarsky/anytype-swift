import SwiftUI

extension View {
    func authOverlayCircle(show: Bool) -> some View {
        modifier(AuthOverlayCircleModifier(showCircle: show))
    }
}

struct AuthOverlayCircleModifier: ViewModifier {
    
    let showCircle: Bool
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @State private var curcleYOffset: CGFloat = 0
    @State private var safeArea = EdgeInsets()
    
    func body(content: Content) -> some View {
        content
            .alignmentGuide(.authCircle) { _ in
                MainActor.assumeIsolated {
                    curcleYOffset - safeArea.top
                }
            }
            .overlay(alignment: Alignment(horizontal: .center, vertical: .authCircle)) {
                if Self.isVisible(show: showCircle, textSize: dynamicTypeSize) {
                    AuthCircle()
                        .transition(.asymmetric(insertion: .opacity, removal: .scale(scale: 15).combined(with: .opacity)))
                }
            }
            .readSafeArea {
                safeArea = $0
            }
            .environment(\.authCircleCenterVerticalOffset, $curcleYOffset)
    }

    /// The circle is only decoration and lies over the headline. At the accessibility text sizes it hid whole letters.
    static func isVisible(show: Bool, textSize: DynamicTypeSize) -> Bool {
        show && !textSize.isAccessibilitySize
    }
}
