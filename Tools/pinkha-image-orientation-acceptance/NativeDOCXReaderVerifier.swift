import Foundation
import CoreGraphics
import ImageIO
import CryptoKit
import Darwin

/// Reads the system Quick Look renderer's actual PNG output in a declared sRGB
/// bitmap. This is pixel analysis only: no document, image or renderer mutation.
@main
struct NativeDOCXReaderVerifier {
    static let colors = [[224, 32, 48], [16, 144, 48], [24, 64, 224], [224, 176, 24]]
    static let order = [
        [0, 1, 2, 3], [1, 0, 3, 2], [3, 2, 1, 0], [2, 3, 0, 1],
        [3, 1, 2, 0], [1, 3, 0, 2], [0, 2, 1, 3], [2, 0, 3, 1]
    ]

    static func main() throws {
        guard CommandLine.arguments.count == 3 else {
            throw failure("Expected owned thumbnail directory and result JSON path")
        }
        let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let output = URL(fileURLWithPath: CommandLine.arguments[2])
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for orientation in 1...8 {
                let name = "\(type)-\(orientation).docx.png"
                let path = root.appendingPathComponent(name)
                var record: [String: Any] = ["type": type, "orientation": orientation, "thumbnail": name]
                do {
                    let bytes = try Data(contentsOf: path)
                    guard let source = CGImageSourceCreateWithData(bytes as CFData, nil),
                          CGImageSourceGetCount(source) == 1,
                          CGImageSourceGetStatus(source) == .statusComplete,
                          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
                        throw failure("System reader did not produce one complete image")
                    }
                    let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [String: Any]
                    let thumbnailOrientation = (properties?[kCGImagePropertyOrientation as String] as? NSNumber)?.intValue ?? 1
                    guard thumbnailOrientation == 1 else {
                        throw failure("Reader thumbnail has a non-upright image tag; no implicit transform is permitted")
                    }
                    let width = image.width, height = image.height
                    guard width > 0, height > 0, width <= 2000, height <= 2000,
                          let space = CGColorSpace(name: CGColorSpace.sRGB),
                          let context = CGContext(data: nil, width: width, height: height,
                            bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue) else {
                        throw failure("Reader thumbnail cannot be inspected within the declared finite bitmap")
                    }
                    context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
                    context.fill(CGRect(x: 0, y: 0, width: width, height: height))
                    context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
                    guard let pointer = context.data else { throw failure("No native raster data") }
                    let data = Data(bytes: pointer, count: width * height * 4)
                    var minX = width, maxX = -1, minRow = height, maxRow = -1
                    data.withUnsafeBytes { (pixels: UnsafeRawBufferPointer) in
                        for row in 0..<height {
                            for x in 0..<width {
                                let i = (row * width + x) * 4
                                let rgb = [pixels[i], pixels[i + 1], pixels[i + 2]]
                                if pixels[i + 3] > 240, let hi = rgb.max(), let lo = rgb.min(),
                                   hi > 120, Int(hi) - Int(lo) > 80 {
                                    minX = min(minX, x); maxX = max(maxX, x)
                                    minRow = min(minRow, row); maxRow = max(maxRow, row)
                                }
                            }
                        }
                    }
                    guard maxX >= minX, maxRow >= minRow else {
                        throw failure("No original four-color image was rendered; a file icon is not document acceptance")
                    }
                    let w = maxX - minX + 1, h = maxRow - minRow + 1
                    let minY = height - 1 - maxRow
                    let points = [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]
                    let actual: [[Int]] = points.map { point in
                        let x = minX + Int(Double(w) * point.0)
                        let y = minY + Int(Double(h) * point.1)
                        let i = ((height - 1 - y) * width + x) * 4
                        return [Int(data[i]), Int(data[i + 1]), Int(data[i + 2])]
                    }
                    let expected = order[orientation - 1].map { colors[$0] }
                    let bound = type == "public.png" ? 3 : 12
                    let colorsMatch = zip(actual, expected).allSatisfy {
                        zip($0, $1).allSatisfy { abs($0 - $1) <= bound }
                    }
                    let expectedRatio = orientation >= 5 ? 0.5 : 2.0
                    let ratio = Double(w) / Double(h)
                    let ratioMatches = abs(ratio - expectedRatio) <= 0.04
                    record.merge([
                        "imagePixels": [width, height], "coloredBounds": [minX, minY, w, h],
                        "corners": actual, "expectedCorners": expected, "RGBBound": bound,
                        "aspectRatio": ratio, "expectedAspectRatio": expectedRatio,
                        "colorsMatch": colorsMatch, "aspectRatioMatches": ratioMatches,
                        "passed": colorsMatch && ratioMatches,
                        "thumbnailSHA256": digest(bytes), "measuredSRGBSHA256": digest(data)
                    ]) { _, new in new }
                } catch {
                    record["passed"] = false
                    record["error"] = String(describing: error)
                }
                observations.append(record)
            }
        }
        // Keep all original corner/RGB/aspect checks and additionally reject
        // the R6 quarter-turn half-scale defect against the actual upright view.
        for index in observations.indices {
            let type = observations[index]["type"] as? String
            let orientation = observations[index]["orientation"] as? Int ?? 0
            guard let upright = observations.first(where: {
                $0["type"] as? String == type && $0["orientation"] as? Int == 1
            }), let base = upright["coloredBounds"] as? [Int], base.count == 4,
               let bounds = observations[index]["coloredBounds"] as? [Int], bounds.count == 4 else {
                observations[index]["physicalSizeMatches"] = false
                observations[index]["passed"] = false
                continue
            }
            let expectedWidth = orientation >= 5 ? base[3] : base[2]
            let expectedHeight = orientation >= 5 ? base[2] : base[3]
            let sameSize = abs(bounds[2] - expectedWidth) <= 2 &&
                abs(bounds[3] - expectedHeight) <= 2
            observations[index]["expectedPhysicalPixelsFromUpright"] = [expectedWidth, expectedHeight]
            observations[index]["physicalSizeMatches"] = sameSize
            observations[index]["passed"] = observations[index]["passed"] as? Bool == true && sameSize
        }
        let accepted = observations.count == 16 && observations.allSatisfy { $0["passed"] as? Bool == true }
        let result: [String: Any] = [
            "nativeConsumer": "Installed Apple Quick Look; original qlmanage output",
            "cases": observations, "all16Passed": accepted,
            "MicrosoftWordAcceptance": false,
            "limits": ["This measures original image orientation and aspect ratio in one installed native reader. It does not qualify App capture, every Office consumer, document pagination, text-color selection, mixed-copy, or CoreText work limits."]
        ]
        let encoded = try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
        try encoded.write(to: output)
        print(String(decoding: encoded, as: UTF8.self))
        exit(accepted ? 0 : 1)
    }

    static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    static func failure(_ message: String) -> NSError {
        NSError(domain: "Pinkha.NativeDOCXReader", code: 1,
                userInfo: [NSLocalizedDescriptionKey: message])
    }
}
