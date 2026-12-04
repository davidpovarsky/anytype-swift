import Foundation

/// An immutable foreground projection, not a palette, persisted field or codec.
/// The native adapter resolves ORIGINAL UIKit colors into opaque sRGB for the
/// existing white export page. Both exporters consume the same channel values.
public struct PinkhaAuthoringTextColor: Sendable, Equatable, Hashable {
    public let red: UInt8
    public let green: UInt8
    public let blue: UInt8

    public init(red: UInt8, green: UInt8, blue: UInt8) {
        self.red = red
        self.green = green
        self.blue = blue
    }

    public var hexRGB: String {
        String(format: "%02X%02X%02X", Int(red), Int(green), Int(blue))
    }
}
