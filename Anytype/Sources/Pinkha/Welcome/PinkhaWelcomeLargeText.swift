import SwiftUI

/// The welcome screen at the largest text sizes. The original's files only call in here, at the lines marked "Fork"
/// (docs/FORK_DECISIONS.md, 2026-12-27), so that its updates merge easily.
extension View {
    /// All the headline's lines, whatever height the spacers leave: an equal share left one line of it, "Encrypted…".
    /// The terms under it are of a fixed height too, so they are not cut instead.
    func welcomeHeadlineAtLargeText() -> some View {
        fixedSize(horizontal: false, vertical: true)
            // Any larger, and its longest word is wider than a small iPhone and breaks in the middle.
            .dynamicTypeSize(...DynamicTypeSize.accessibility1)
            .layoutPriority(1)
    }

    /// Keep the spacers where everything fits. On a short phone the terms can otherwise fall off the bottom.
    func welcomeLayoutAtLargeText() -> some View {
        ViewThatFits(in: .vertical) {
            self
            ScrollView { self }
        }
        .environment(\.pinkhaWelcomeButtons, true)
    }

    /// The original's circle, `authOverlayCircle`, where there is room for it.
    func welcomeCircle(show: Bool) -> some View {
        modifier(PinkhaWelcomeCircle(show: show))
    }
}

struct PinkhaWelcomeCircle: ViewModifier {
    let show: Bool
    @Environment(\.dynamicTypeSize) private var textSize

    func body(content: Content) -> some View {
        content.authOverlayCircle(show: Self.isVisible(show: show, textSize: textSize))
    }

    /// It is only decoration and lies over the headline. At the accessibility text sizes it hid whole letters.
    static func isVisible(show: Bool, textSize: DynamicTypeSize) -> Bool {
        show && !textSize.isAccessibilitySize
    }
}
