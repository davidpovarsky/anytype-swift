import UIKit
import Services
import ProtobufMessages
import PinkhaKit

/// Reuse Anytype's original native color names and asset-backed foregrounds.
/// Export has white paper, so a dynamic color is resolved for light appearance
/// instead of the device's transient dark mode. No palette is copied here.
@MainActor
enum PinkhaNativeExportTextColor {
    static func resolve(_ value: String) throws -> PinkhaAuthoringTextColor {
        guard let native = MiddlewareColor(rawValue: value) else { throw unsupported() }
        return try project(UIColor.Dark.uiColor(from: native))
    }

    /// TextBlockTextViewStyler supplies this original primaryColor for checked
    /// checkboxes. TextBlockLayoutManager gives it precedence over both inline
    /// foregrounds and the block color; the independent checkbox icon is intact.
    static func overrideColor(for text: Anytype_Model_Block.Content.Text) throws -> PinkhaAuthoringTextColor? {
        guard text.style == .checkbox, text.checked else { return nil }
        return try project(UIColor.Text.secondary)
    }

    private static func project(_ original: UIColor) throws -> PinkhaAuthoringTextColor {
        guard let space = CGColorSpace(name: CGColorSpace.sRGB),
              let color = original
                .resolvedColor(with: UITraitCollection(userInterfaceStyle: .light))
                .cgColor.converted(to: space, intent: .defaultIntent, options: nil),
              let channels = color.components, channels.count == 4,
              channels.allSatisfy({ $0.isFinite && (0...1).contains($0) }),
              channels[3] == 1 else { throw unsupported() }
        return .init(red: UInt8((channels[0] * 255).rounded()),
                     green: UInt8((channels[1] * 255).rounded()),
                     blue: UInt8((channels[2] * 255).rounded()))
    }

    private static func unsupported() -> PinkhaNativeExportSnapshot.Failure {
        .unsupportedContent(String(localized: "unrecognized or non-opaque text color"))
    }
}
