import UIKit
import Testing

// Genuine UIKit API diagnosis only. This is not the original PropertyBlockView test target.
@MainActor
@Suite("UIKit UILabel attributed paragraph replacement API probe")
struct UILabelAttributedAlignmentProbeTests {
    @Test("Replacing attributed text after right alignment preserves a reliable equality guard")
    func attributedReplacementAfterRightAlignment() throws {
        for text in ["Source", "מָקוֹר"] {
            let label = UILabel(frame: CGRect(x: 0, y: 0, width: 200, height: 60))
            label.semanticContentAttribute = .forceRightToLeft
            label.numberOfLines = 1
            label.textColor = .black
            label.font = .systemFont(ofSize: 18)
            var observations: [Observation] = []

            label.attributedText = attributed(text, alignment: .left)
            observations.append(try observe(label, stage: "freshLeft"))

            label.textAlignment = .right
            let firstRight = try observe(label, stage: "setRight")
            observations.append(firstRight)
            #expect(firstRight.getter == NSTextAlignment.right.rawValue)
            #expect(firstRight.paragraph == NSTextAlignment.right.rawValue)
            #expect(firstRight.rightInkMargin < firstRight.leftInkMargin)

            // Mirrors AnytypeLabel.updateLabel assigning a new attributed paragraph with .left.
            label.attributedText = attributed(text + " 2", alignment: .left)
            observations.append(try observe(label, stage: "replaceWithFreshLeft"))

            // The production UI01 helper's equality guard, exercised against the real UILabel.
            let guardRequiresAssignment = label.textAlignment != .right
            if guardRequiresAssignment {
                label.textAlignment = .right
            }
            let guardedRight = try observe(label, stage: "afterEqualityGuard")
            observations.append(guardedRight)
            #expect(guardedRight.getter == NSTextAlignment.right.rawValue)
            #expect(guardedRight.paragraph == NSTextAlignment.right.rawValue)
            #expect(guardedRight.rightInkMargin < guardedRight.leftInkMargin)

            label.textAlignment = .right
            let unconditionalRight = try observe(label, stage: "afterUnconditionalRight")
            observations.append(unconditionalRight)
            #expect(unconditionalRight.getter == NSTextAlignment.right.rawValue)
            #expect(unconditionalRight.paragraph == NSTextAlignment.right.rawValue)
            #expect(unconditionalRight.rightInkMargin < unconditionalRight.leftInkMargin)

            let result = ProbeResult(text: text, guardRequiresAssignment: guardRequiresAssignment,
                                     observations: observations)
            let encoded = try JSONEncoder().encode(result)
            print("UIKIT_LABEL_PROBE_JSON " + String(decoding: encoded, as: UTF8.self))
        }
    }

    private struct ProbeResult: Codable {
        let text: String
        let guardRequiresAssignment: Bool
        let observations: [Observation]
    }

    private struct Observation: Codable {
        let stage: String
        let getter: Int
        let paragraph: Int
        let getterAfterDraw: Int
        let leftInkMargin: Int
        let rightInkMargin: Int
    }

    private func attributed(_ text: String, alignment: NSTextAlignment) -> NSAttributedString {
        let paragraph = NSMutableParagraphStyle()
        paragraph.alignment = alignment
        paragraph.lineBreakMode = .byTruncatingTail
        return NSAttributedString(string: text, attributes: [
            .paragraphStyle: paragraph,
            .font: UIFont.systemFont(ofSize: 18),
            .foregroundColor: UIColor.black
        ])
    }

    private func observe(_ label: UILabel, stage: String) throws -> Observation {
        let getter = label.textAlignment.rawValue
        let text = try #require(label.attributedText)
        let paragraph = try #require(text.attribute(.paragraphStyle, at: 0, effectiveRange: nil)
            as? NSParagraphStyle)
        let paragraphAlignment = paragraph.alignment.rawValue
        let margins = try renderedInkMargins(in: label)
        return Observation(stage: stage, getter: getter, paragraph: paragraphAlignment,
                           getterAfterDraw: label.textAlignment.rawValue,
                           leftInkMargin: margins.left, rightInkMargin: margins.right)
    }

    private func renderedInkMargins(in label: UILabel) throws -> (left: Int, right: Int) {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        let image = UIGraphicsImageRenderer(size: label.bounds.size, format: format).image { _ in
            label.drawText(in: label.bounds)
        }
        let cgImage = try #require(image.cgImage)
        let width = cgImage.width
        let height = cgImage.height
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        return try pixels.withUnsafeMutableBytes { bytes in
            let context = try #require(CGContext(
                data: bytes.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4,
                space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
            ))
            context.draw(cgImage, in: CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
            let rgba = bytes.bindMemory(to: UInt8.self)
            var left = width
            var right = -1
            for y in 0..<height {
                for x in 0..<width where rgba[(y * width + x) * 4 + 3] > 0 {
                    left = min(left, x)
                    right = max(right, x)
                }
            }
            #expect(right >= left, "The actual UILabel must render visible text")
            return (left, width - 1 - right)
        }
    }
}
