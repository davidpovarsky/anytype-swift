import Foundation
import SwiftUI

// Alternative for readableContentGuide in UIKit

struct ReadableContentGuide: ViewModifier {

    static let maxWidth: CGFloat = 670
    
    @ViewBuilder
    func body(content: Content) -> some View {
        if UIDevice.isPad {
            HStack(spacing: 0) {
                Spacer()
                content
                    .frame(maxWidth: Self.maxWidth)
                Spacer()
            }
        } else {
            content
        }
    }
}

extension View {
    func fitIPadToReadableContentGuide() -> some View {
        modifier(ReadableContentGuide())
    }
}
