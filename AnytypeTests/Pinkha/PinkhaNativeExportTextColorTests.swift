import XCTest
import UIKit
import Services
import ProtobufMessages
import PinkhaKit
@testable import Anytype

/// These require the ORIGINAL App palette/assets. Core RGB fixtures do not
/// qualify this adapter, a mounted capture, or device appearance.
@MainActor
final class PinkhaNativeExportTextColorTests: XCTestCase {
    func testEveryOriginalNativePaletteValueMatchesItsLightPaperForeground() throws {
        for native in MiddlewareColor.allCases {
            let original = UIColor.Dark.uiColor(from: native)
                .resolvedColor(with: UITraitCollection(userInterfaceStyle: .light))
            var red: CGFloat = 0, green: CGFloat = 0, blue: CGFloat = 0, alpha: CGFloat = 0
            XCTAssertTrue(original.getRed(&red, green: &green, blue: &blue, alpha: &alpha), native.rawValue)
            XCTAssertEqual(alpha, 1)
            let exported = try PinkhaNativeExportTextColor.resolve(native.rawValue)
            let tolerance = 0.5 / 255.0 + 0.000001
            XCTAssertEqual(Double(exported.red) / 255, Double(red), accuracy: tolerance, native.rawValue)
            XCTAssertEqual(Double(exported.green) / 255, Double(green), accuracy: tolerance, native.rawValue)
            XCTAssertEqual(Double(exported.blue) / 255, Double(blue), accuracy: tolerance, native.rawValue)
        }
    }

    func testOriginalPaletteResolutionDoesNotFollowAmbientDarkMode() throws {
        for native in MiddlewareColor.allCases {
            let expected = try PinkhaNativeExportTextColor.resolve(native.rawValue)
            var observed: Result<PinkhaAuthoringTextColor, Error>?
            UITraitCollection(userInterfaceStyle: .dark).performAsCurrent {
                observed = Result { try PinkhaNativeExportTextColor.resolve(native.rawValue) }
            }
            XCTAssertEqual(try XCTUnwrap(observed).get(), expected, native.rawValue)
        }
    }

    func testCheckedNativeCheckboxUsesTheOriginalRendererForegroundOverride() throws {
        let checked = Anytype_Model_Block.Content.Text.with {
            $0.style = .checkbox
            $0.checked = true
            $0.color = MiddlewareColor.red.rawValue
        }
        let color = try XCTUnwrap(PinkhaNativeExportTextColor.overrideColor(for: checked))
        let native = UIColor.Text.secondary.resolvedColor(with: UITraitCollection(userInterfaceStyle: .light))
        var red: CGFloat = 0, green: CGFloat = 0, blue: CGFloat = 0, alpha: CGFloat = 0
        XCTAssertTrue(native.getRed(&red, green: &green, blue: &blue, alpha: &alpha))
        XCTAssertEqual(alpha, 1)
        let tolerance = 0.5 / 255.0 + 0.000001
        XCTAssertEqual(Double(color.red) / 255, Double(red), accuracy: tolerance)
        XCTAssertEqual(Double(color.green) / 255, Double(green), accuracy: tolerance)
        XCTAssertEqual(Double(color.blue) / 255, Double(blue), accuracy: tolerance)
        var unchecked = checked
        unchecked.checked = false
        XCTAssertNil(try PinkhaNativeExportTextColor.overrideColor(for: unchecked))
        var paragraph = checked
        paragraph.style = .paragraph
        XCTAssertNil(try PinkhaNativeExportTextColor.overrideColor(for: paragraph))
    }

    func testUnknownColorNamesCannotBeNormalizedOrSilentlyDropped() {
        for value in ["", "BLUE", " blue", "blue ", "#2040E0", "rgb(32,64,224)", "black", "sky", "green"] {
            XCTAssertThrowsError(try PinkhaNativeExportTextColor.resolve(value), value)
        }
    }
}
