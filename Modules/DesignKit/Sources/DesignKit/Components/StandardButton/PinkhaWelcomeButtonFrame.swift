import SwiftUI

public extension EnvironmentValues {
    @Entry var pinkhaWelcomeButtons: Bool = false
}

struct PinkhaWelcomeButtonFrame: ViewModifier {
    let height: CGFloat
    @Environment(\.pinkhaWelcomeButtons) private var isWelcome

    func body(content: Content) -> some View {
        if isWelcome {
            // Reserve space inside the original background and border, even for a single tall line.
            content
                .padding(.vertical, 8)
                .frame(minHeight: height)
                .fixedSize(horizontal: false, vertical: true)
        } else {
            content.frame(height: height)
        }
    }
}
