import SwiftUI
import Testing
import UIKit
@testable import Anytype

/// The headline and both welcome actions must keep all their lines under height pressure.
@MainActor
struct PrimaryAuthLargeTextTests {

    @Test func theCircleLeavesTheHeadlineFreeAtAccessibilitySizes() {
        for size in DynamicTypeSize.allCases {
            #expect(PinkhaWelcomeCircle.isVisible(show: true, textSize: size) == !size.isAccessibilitySize)
            #expect(!PinkhaWelcomeCircle.isVisible(show: false, textSize: size))
        }
    }

    @Test func welcomeButtonsFitTheirFullLabels() throws {
        let actions: [(String, StandardButtonStyle)] = [
            ("I am new here", .primaryLarge), ("I already have a key", .secondaryLarge),
            ("אני חדש כאן", .primaryLarge), ("כבר יש לי מפתח", .secondaryLarge)
        ]
        for (title, style) in actions {
            let config = style.config
            for width: CGFloat in [335, 362] {
                let button = StandardButton(title, style: style, action: {})
                for size in DynamicTypeSize.allCases {
                    let label = AnytypeText(title, style: config.textFont)
                        .padding(.horizontal, config.horizontalPadding)
                        .environment(\.dynamicTypeSize, size)
                    let reference = ImageRenderer(content: label)
                    reference.proposedSize = ProposedViewSize(width: width, height: nil)
                    let fullHeight = try #require(reference.uiImage).size.height

                    // Propose the old height to catch a frame that still clips a wrapping label.
                    let renderer = ImageRenderer(content: button
                        .environment(\.pinkhaWelcomeButtons, true)
                        .environment(\.dynamicTypeSize, size))
                    renderer.proposedSize = ProposedViewSize(width: width, height: config.height)
                    let height = try #require(renderer.uiImage).size.height
                    #expect(height >= fullHeight + 16, "\(title), \(width), \(size)")
                    if !size.isAccessibilitySize {
                        #expect(height == CGFloat(config.height), "\(title), \(size), \(height)")
                    }
                }
            }
        }
    }

    /// Whole, the headline takes several lines at a large size. Cut, it was one line about 75 points high.
    @Test func theHeadlineWrapsAtTheLargestSize() async throws {
        let scene = try #require(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let window = UIWindow(windowScene: scene)
        window.frame = CGRect(x: 0, y: 0, width: 402, height: 874)
        window.overrideUserInterfaceStyle = .dark
        window.rootViewController = UIHostingController(rootView: PrimaryAuthView(output: nil).environment(\.dynamicTypeSize, .accessibility5))
        window.isHidden = false
        defer { window.isHidden = true }
        window.layoutIfNeeded()
        try await Task.sleep(for: .milliseconds(500))
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        let picture = UIGraphicsImageRenderer(bounds: window.bounds, format: format).image { _ in
            window.drawHierarchy(in: window.bounds, afterScreenUpdates: true)
        }
        // Between the header and the buttons there is only the headline, light on black.
        let rows = try lightRows(of: #require(picture.cgImage), from: 120, to: 500)
        let height = (rows.last ?? 0) - (rows.first ?? 0)
        #expect(height > 130, "it is \(height) points high")
    }

    private func lightRows(of image: CGImage, from top: Int, to bottom: Int) throws -> [Int] {
        var pixels = [UInt8](repeating: 0, count: image.width * image.height)
        let context = try #require(CGContext(data: &pixels, width: image.width, height: image.height, bitsPerComponent: 8,
                                             bytesPerRow: image.width, space: CGColorSpaceCreateDeviceGray(),
                                             bitmapInfo: CGImageAlphaInfo.none.rawValue))
        context.draw(image, in: CGRect(x: 0, y: 0, width: image.width, height: image.height))
        return (top..<bottom).filter { row in
            pixels[(row * image.width)..<((row + 1) * image.width)].contains { $0 > 100 }
        }
    }
}
