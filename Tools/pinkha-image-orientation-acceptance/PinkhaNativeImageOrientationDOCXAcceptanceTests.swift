import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import CoreGraphics
import ImageIO
import Darwin
import XCTest
import CryptoKit
import PinkhaKit
import ZIPFoundation

/// The real original NativeDocumentExporter is compiled byte-for-byte beside
/// this fixture. Inputs are the sealed ImageIO PNG/JPEG files from the accepted
/// native orientation/corner phase, not a replacement provider or image codec.
final class PinkhaNativeImageOrientationDOCXAcceptanceTests: XCTestCase {
    func testOriginalNativeAdapterWritesEveryOrientationAsACompleteDOCX() throws {
        let inputRoot = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_ORIENTATION_ENCODED_INPUTS"]))
        let artifactRoot = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_NATIVE_EXPORT_ARTIFACTS"]))
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for orientation in 1...8 {
                let ext = type == "public.png" ? "png" : "jpg"
                let input = inputRoot.appendingPathComponent("\(type)-\(orientation)-96x48.\(ext)")
                let data = try Data(contentsOf: input)
                let image = try PinkhaAuthoringImage(nativeObjectID: "original-image-e\u{0301}",
                    fileName: "מָקוֹר e\u{0301}-\(orientation).\(ext)", data: data)
                XCTAssertEqual(image.orientation.rawValue, orientation)
                XCTAssertEqual(image.data, data)
                XCTAssertEqual(image.pixelWidth, 96)
                XCTAssertEqual(image.pixelHeight, 48)
                XCTAssertEqual(image.displayPixelWidth, orientation >= 5 ? 48 : 96)
                XCTAssertEqual(image.displayPixelHeight, orientation >= 5 ? 96 : 48)
                let value = PinkhaDocumentExportSnapshot(spaceID: "image-space", objectID: "image-document",
                    title: "", localeIdentifier: "he_IL", blocks: [
                        .init(id: "before", text: try .init(text: "ORIENTSTART"), direction: .leftToRight),
                        .init(id: "image", text: try .init(text: ""), image: image),
                        .init(id: "after", text: try .init(text: "ORIENTEND"), direction: .leftToRight)
                    ])
                let expected = try PinkhaDOCXExport.parts(for: value)
                let output = try PinkhaNativeDocumentExporter.export(value, format: .docx)
                defer { try? FileManager.default.removeItem(at: output.deletingLastPathComponent()) }
                XCTAssertEqual(output.lastPathComponent, "Pinkha.docx")
                XCTAssertFalse(FileManager.default.fileExists(atPath:
                    output.deletingLastPathComponent().appendingPathComponent("package").path))
                let archive = try Archive(url: output, accessMode: .read)
                var actual: [String: Data] = [:]
                for entry in archive {
                    XCTAssertFalse(entry.path.hasPrefix("/") || entry.path.split(separator: "/").contains(".."))
                    if entry.type == .directory { continue }
                    XCTAssertTrue(entry.type == .file)
                    var bytes = Data()
                    let checksum = try archive.extract(entry, consumer: { bytes.append($0) })
                    XCTAssertEqual(checksum, entry.checksum)
                    XCTAssertNil(actual.updateValue(bytes, forKey: entry.path), "Duplicate native ZIP member")
                }
                XCTAssertEqual(actual, expected, "Every original document part must survive the actual ZIP adapter.")
                XCTAssertEqual(actual.count, orientation == 1 ? 11 : 12)
                XCTAssertEqual(actual["word/media/image1." + ext], data)
                let body = try XCTUnwrap(actual["word/document.xml"])
                XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("ORIENTSTART"))
                XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("ORIENTEND"))
                let outputName = "\(type)-\(orientation).docx"
                try FileManager.default.copyItem(at: output, to: artifactRoot.appendingPathComponent(outputName))
                let memberHashes = actual.mapValues { SHA256.hash(data: $0).map { String(format: "%02x", $0) }.joined() }
                observations.append(["type": type, "orientation": orientation, "nativeFile": outputName,
                    "encodedImageSHA256": digest(data), "nativeDOCXSHA256": digest(try Data(contentsOf: output)),
                    "members": memberHashes, "visualConsumerAcceptance": false])
            }
        }
        let json = try JSONSerialization.data(withJSONObject: observations, options: [.sortedKeys])
        try json.write(to: artifactRoot.appendingPathComponent("native-docx-orientation.json"))
    }


    func testNativeDisplayPartsPreserveAllDecodedPixelsAndOriginalRelationships() throws {
        let inputRoot = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_ORIENTATION_ENCODED_INPUTS"]))
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for orientation in 1...8 {
                let ext = type == "public.png" ? "png" : "jpg"
                let original = try Data(contentsOf: inputRoot.appendingPathComponent(
                    "\(type)-\(orientation)-96x48.\(ext)"))
                let image = try PinkhaAuthoringImage(nativeObjectID: "source-e\u{0301}",
                    fileName: "../../מָקוֹר & \(orientation).\(ext)", data: original)
                let parts = try PinkhaDOCXExport.parts(for: snapshot(image))
                XCTAssertEqual(parts["word/media/image1." + ext], original)
                let doc = try XMLDocument(data: XCTUnwrap(parts["word/document.xml"]), options: [])
                let transform = try only(doc, "xfrm")
                XCTAssertTrue(transform.attributes?.isEmpty ?? true)
                let offset = try only(doc, "off")
                XCTAssertEqual(offset.attribute(forName: "x")?.stringValue, "0")
                XCTAssertEqual(offset.attribute(forName: "y")?.stringValue, "0")
                let inline = try only(doc, "extent")
                XCTAssertEqual(inline.attribute(forName: "cx")?.stringValue,
                    String(image.displayPixelWidth * 9525))
                XCTAssertEqual(inline.attribute(forName: "cy")?.stringValue,
                    String(image.displayPixelHeight * 9525))
                let source = try XCTUnwrap(CGImageSourceCreateWithData(original as CFData, nil))
                let raw = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
                let space = try XCTUnwrap(raw.colorSpace)
                let metadata = try XMLDocument(data: XCTUnwrap(parts["customXml/item1.xml"]), options: [])
                let originalMetadata = try only(metadata, "image")
                XCTAssertEqual(originalMetadata.attribute(forName: "mediaPart")?.stringValue,
                    "word/media/image1." + ext)
                XCTAssertEqual(originalMetadata.attribute(forName: "dataProvenance")?.stringValue,
                    "native-provider-returned")
                if orientation == 1 {
                    XCTAssertEqual(parts.count, 11)
                    XCTAssertNil(parts["word/media/image1-display.png"])
                    XCTAssertEqual(try doc.nodes(forXPath: "//*[local-name()='imgProps']").count, 0)
                    XCTAssertNil(originalMetadata.attribute(forName: "displayMediaPart"))
                    continue
                }
                let displayData = try XCTUnwrap(parts["word/media/image1-display.png"])
                let display = try decodeDisplay(displayData, original: raw, image: image)
                let reference = try nativeOrientationReference(source, width: image.pixelWidth, height: image.pixelHeight)
                XCTAssertEqual(display.width, reference.width)
                XCTAssertEqual(display.height, reference.height)
                XCTAssertEqual(try rgba(display, space: space), try rgba(reference, space: space),
                    "Every decoded visible color and alpha byte must match independent original ImageIO orientation.")
                let blip = try only(doc, "blip")
                XCTAssertEqual(blip.attribute(forName: "r:embed")?.stringValue, "image1Display")
                let properties = try only(doc, "imgProps")
                XCTAssertEqual(properties.uri, "http://schemas.microsoft.com/office/drawing/2010/main")
                let layer = try only(doc, "imgLayer")
                XCTAssertEqual(layer.attribute(forName: "r:embed")?.stringValue, "image1")
                XCTAssertEqual(try doc.nodes(forXPath: "//*[local-name()='imgEffect']").count, 0)
                let extensionElement = try XCTUnwrap(properties.parent as? XMLElement)
                XCTAssertEqual(extensionElement.attribute(forName: "uri")?.stringValue,
                    "{BEBA8EAE-BF5A-486c-A8C5-ECC9F3942E4B}")
                for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
                    let rels = try XMLDocument(data: XCTUnwrap(parts[path]), options: [])
                    let values = try rels.nodes(forXPath:
                        "//*[local-name()='Relationship'][contains(@Type, '/image')]")
                    XCTAssertEqual(values.count, 2)
                    let pairs = try values.map { node -> (String, String) in
                        let element = try XCTUnwrap(node as? XMLElement)
                        XCTAssertNil(element.attribute(forName: "TargetMode"))
                        return (try XCTUnwrap(element.attribute(forName: "Id")?.stringValue),
                                try XCTUnwrap(element.attribute(forName: "Target")?.stringValue))
                    }
                    XCTAssertEqual(Dictionary(uniqueKeysWithValues: pairs),
                        ["image1": "media/image1." + (type == "public.png" ? "png" : "jpg"),
                         "image1Display": "media/image1-display.png"])
                }
                XCTAssertEqual(originalMetadata.attribute(forName: "displayMediaPart")?.stringValue,
                    "word/media/image1-display.png")
                XCTAssertEqual(originalMetadata.attribute(forName: "displayOrientation")?.stringValue, "1")
                XCTAssertEqual(originalMetadata.attribute(forName: "displayDerivation")?.stringValue,
                    "native-CGContext-ImageIO-orientation")
                XCTAssertEqual(image.data, original)
                observations.append(["type": type, "orientation": orientation,
                    "sourceSHA256": digest(original), "displaySHA256": digest(displayData),
                    "fullDecodedPixelsEqual": true, "profileAndDepthEqual": true,
                    "originalNativeIdentityPreserved": true])
            }
        }
        try artifact(observations, "native-display-pixel-preservation.json")
    }

    func testTransparentWideColorNativeDisplayPreservesEveryAlphaAndColorValue() throws {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.displayP3))
        var observations: [[String: Any]] = []
        for orientation in 1...8 {
            let original = try pattern(space: space, bits: 8, orientation: orientation, alpha: true)
            let image = try PinkhaAuthoringImage(nativeObjectID: "wide-alpha", fileName: "מקור.png", data: original)
            let parts = try PinkhaDOCXExport.parts(for: snapshot(image))
            XCTAssertEqual(parts["word/media/image1.png"], original)
            let source = try XCTUnwrap(CGImageSourceCreateWithData(original as CFData, nil))
            let raw = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
            let rawSpace = try XCTUnwrap(raw.colorSpace)
            let data = orientation == 1 ? original : try XCTUnwrap(parts["word/media/image1-display.png"])
            let decoded = orientation == 1 ? raw : try decodeDisplay(data, original: raw, image: image)
            let reference = try nativeOrientationReference(source, width: image.pixelWidth, height: image.pixelHeight)
            XCTAssertEqual(try rgba(decoded, space: rawSpace), try rgba(reference, space: rawSpace))
            let samples = try rgba(decoded, space: rawSpace)
            let alpha = stride(from: 3, to: samples.count, by: 4).map { samples[$0] }
            XCTAssertTrue(alpha.contains { $0 > 0 && $0 < 255 })
            observations.append(["orientation": orientation, "fullColorAndAlphaEqual": true,
                "profileSHA256": digest(try XCTUnwrap(rawSpace.copyICCData() as Data?)),
                "sourceSHA256": digest(original), "displaySHA256": digest(data)])
        }
        try artifact(observations, "native-display-wide-alpha.json")
    }

    func testNativeSixteenBitDisplayPreservesLowBitsWithoutAnEightBitFallback() throws {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.displayP3))
        let original = try pattern(space: space, bits: 16, orientation: 2, alpha: false)
        let source = try XCTUnwrap(CGImageSourceCreateWithData(original as CFData, nil))
        let raw = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
        XCTAssertEqual(raw.bitsPerComponent, 16, "The original ImageIO fixture must actually be sixteen bit.")
        let image = try PinkhaAuthoringImage(nativeObjectID: "sixteen-bit", fileName: "wide16.png", data: original)
        let parts = try PinkhaDOCXExport.parts(for: snapshot(image))
        XCTAssertEqual(parts["word/media/image1.png"], original)
        let displayData = try XCTUnwrap(parts["word/media/image1-display.png"])
        let display = try decodeDisplay(displayData, original: raw, image: image)
        XCTAssertEqual(display.bitsPerComponent, 16)
        let sourcePixels = try rgba(raw, space: XCTUnwrap(raw.colorSpace), bits: 16)
        let actualPixels = try rgba(display, space: XCTUnwrap(raw.colorSpace), bits: 16)
        var expected = Data()
        for y in 0..<raw.height {
            for x in (0..<raw.width).reversed() {
                let start = (y * raw.width + x) * 8
                expected.append(sourcePixels[start..<(start + 8)])
            }
        }
        XCTAssertEqual(actualPixels, expected,
            "An exact horizontal reflection must retain every low sixteen-bit color component.")
        try artifact(["bitsPerComponent": display.bitsPerComponent,
                      "sourceSHA256": digest(original), "displaySHA256": digest(displayData),
                      "allLowBitsAndProfilePreserved": true], "native-display-sixteen-bit.json")
    }



    func testNativeGrayDisplayPreservesOriginalDepthAndProfile() throws {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.genericGrayGamma2_2))
        var observations: [[String: Any]] = []
        for bits in [8, 16] {
            for orientation in [3, 6] {
                let original = try pattern(space: space, bits: bits, orientation: orientation, alpha: false)
                let source = try XCTUnwrap(CGImageSourceCreateWithData(original as CFData, nil))
                let raw = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
                XCTAssertEqual(raw.bitsPerComponent, bits)
                XCTAssertEqual(raw.colorSpace?.model, .monochrome)
                let image = try PinkhaAuthoringImage(nativeObjectID: "gray-\(bits)", fileName: "gray.png", data: original)
                let parts = try PinkhaDOCXExport.parts(for: snapshot(image))
                XCTAssertEqual(parts["word/media/image1.png"], original)
                let display = try decodeDisplay(XCTUnwrap(parts["word/media/image1-display.png"]),
                    original: raw, image: image)
                XCTAssertEqual(display.colorSpace?.model, .monochrome)
                observations.append(["bits": bits, "orientation": orientation,
                    "width": display.width, "height": display.height,
                    "sourceBytesPreserved": true, "nativeProfileAndDepthPreserved": true])
            }
        }
        try artifact(observations, "native-display-gray-depth.json")
    }

    func testLargeOriginalImageDocumentMeasuresNativeWorkAndHonorsCancellation() async throws {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.displayP3))
        let canvas = try XCTUnwrap(CGContext(data: nil, width: 2048, height: 1536,
            bitsPerComponent: 8, bytesPerRow: 2048 * 4, space: space,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        for index in 0..<4 {
            let values: [CGFloat] = index % 2 == 0 ? [0.8, 0.2, 0.1, 0.75] : [0.1, 0.6, 0.8, 1]
            canvas.setFillColor(try XCTUnwrap(CGColor(colorSpace: space, components: values)))
            canvas.fill(CGRect(x: index % 2 * 1024, y: index / 2 * 768, width: 1024, height: 768))
        }
        let encoded = NSMutableData()
        let output = try XCTUnwrap(CGImageDestinationCreateWithData(encoded as CFMutableData, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(output, try XCTUnwrap(canvas.makeImage()),
            [kCGImagePropertyOrientation as String: 6] as CFDictionary)
        XCTAssertTrue(CGImageDestinationFinalize(output))
        let original = encoded as Data
        let image = try PinkhaAuthoringImage(nativeObjectID: "large-original", fileName: "large-source.png", data: original)
        var blocks: [PinkhaAuthoringBlock] = []
        for index in 0..<512 {
            let token = "PARA\(String(format: "%04d", index)) English עִיּוּן \(index) END"
            blocks.append(.init(id: "paragraph-\(index)", text: try .init(text: token), direction: .leftToRight))
            if [0, 171, 342].contains(index) {
                blocks.append(.init(id: "image-\(index)", text: try .init(text: ""), image: image))
            }
        }
        let value = PinkhaDocumentExportSnapshot(spaceID: "image-space", objectID: "large-document",
            title: "", localeIdentifier: "he_IL", blocks: blocks)
        var before = rusage(), after = rusage(), cancelledUsage = rusage()
        XCTAssertEqual(getrusage(RUSAGE_SELF, &before), 0)
        let began = DispatchTime.now().uptimeNanoseconds
        let parts = try PinkhaDOCXExport.parts(for: value)
        let finished = DispatchTime.now().uptimeNanoseconds
        XCTAssertEqual(getrusage(RUSAGE_SELF, &after), 0)
        XCTAssertEqual(parts.count, 16)
        for number in 1...3 {
            XCTAssertEqual(parts["word/media/image\(number).png"], original)
            XCTAssertNotNil(parts["word/media/image\(number)-display.png"])
        }
        let document = try XMLDocument(data: XCTUnwrap(parts["word/document.xml"]), options: [])
        let runs = try document.nodes(forXPath: "//*[local-name()='t']").map(\.stringValue)
        XCTAssertEqual(runs, (0..<512).map {
            Optional("PARA\(String(format: "%04d", $0)) English עִיּוּן \($0) END")
        })
        XCTAssertEqual(try document.nodes(forXPath: "//*[local-name()='imgLayer']").count, 3)
        let (stream, signal) = AsyncStream<Void>.makeStream(bufferingPolicy: .bufferingNewest(1))
        let task = Task.detached(priority: .utility) {
            signal.yield(())
            defer { signal.finish() }
            return try PinkhaDOCXExport.parts(for: value)
        }
        for await _ in stream { break }
        try await Task.sleep(for: .milliseconds(1))
        let requested = DispatchTime.now().uptimeNanoseconds
        task.cancel()
        var cancellationObserved = false
        do {
            _ = try await task.value
            XCTFail("A cancelled large native export must not return complete document parts.")
        } catch {
            cancellationObserved = error is CancellationError
            XCTAssertTrue(cancellationObserved, "Expected cancellation, got \(error)")
        }
        let cancellationFinished = DispatchTime.now().uptimeNanoseconds
        XCTAssertEqual(getrusage(RUSAGE_SELF, &cancelledUsage), 0)
        try artifact([
            "originalParagraphs": 512, "originalImageBlocks": 3, "encodedPixelsPerImage": [2048, 1536],
            "originalBytesSHA256": digest(original), "completePartCount": parts.count,
            "nativeExportNanoseconds": finished - began,
            "testProcessPeakRSSBefore": before.ru_maxrss, "testProcessPeakRSSAfter": after.ru_maxrss,
            "testProcessPeakRSSAfterCancellation": cancelledUsage.ru_maxrss,
            "peakMeasurementScope": "Darwin native test process lifetime peak, including fixture setup; not an isolated allocation counter.",
            "cancellationObserved": cancellationObserved,
            "cancelRequestToReturnNanoseconds": cancellationFinished - requested,
            "cancellationBoundary": "Cancellation requested after the export task signalled invocation start and one millisecond elapsed; no claim of an interrupt inside ImageIO."
        ], "native-display-large-and-cancellation.json")
    }

    private func snapshot(_ image: PinkhaAuthoringImage) throws -> PinkhaDocumentExportSnapshot {
        PinkhaDocumentExportSnapshot(spaceID: "image-space", objectID: "image-document",
            title: "", localeIdentifier: "he_IL",
            blocks: [.init(id: "image", text: try .init(text: ""), image: image)])
    }

    private func only(_ document: XMLDocument, _ local: String) throws -> XMLElement {
        let nodes = try document.nodes(forXPath: "//*[local-name()='\(local)']")
        XCTAssertEqual(nodes.count, 1, local)
        return try XCTUnwrap(nodes.first as? XMLElement)
    }

    private func decodeDisplay(_ data: Data, original: CGImage, image: PinkhaAuthoringImage) throws -> CGImage {
        let source = try XCTUnwrap(CGImageSourceCreateWithData(data as CFData, nil))
        XCTAssertEqual(CGImageSourceGetType(source) as String?, "public.png")
        XCTAssertEqual(CGImageSourceGetCount(source), 1)
        XCTAssertEqual(CGImageSourceGetStatus(source), .statusComplete)
        let properties = try XCTUnwrap(CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [String: Any])
        XCTAssertEqual((properties[kCGImagePropertyOrientation as String] as? NSNumber)?.intValue ?? 1, 1)
        let output = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
        XCTAssertEqual(output.width, image.displayPixelWidth)
        XCTAssertEqual(output.height, image.displayPixelHeight)
        XCTAssertEqual(output.bitsPerComponent, original.bitsPerComponent)
        let expectedSpace = try XCTUnwrap(original.colorSpace), actualSpace = try XCTUnwrap(output.colorSpace)
        XCTAssertTrue(CFEqual(expectedSpace, actualSpace))
        XCTAssertEqual(expectedSpace.copyICCData() as Data?, actualSpace.copyICCData() as Data?)
        return output
    }

    private func nativeOrientationReference(_ source: CGImageSource, width: Int, height: Int) throws -> CGImage {
        try XCTUnwrap(CGImageSourceCreateThumbnailAtIndex(source, 0, [
            kCGImageSourceCreateThumbnailFromImageAlways as String: true,
            kCGImageSourceCreateThumbnailWithTransform as String: true,
            kCGImageSourceThumbnailMaxPixelSize as String: max(width, height),
            kCGImageSourceShouldCacheImmediately as String: true
        ] as CFDictionary))
    }

    private func rgba(_ image: CGImage, space: CGColorSpace, bits: Int = 8) throws -> Data {
        let stride = image.width * 4 * bits / 8
        let order: CGBitmapInfo = bits == 16 ? .byteOrder16Little : .byteOrder32Big
        let context = try XCTUnwrap(CGContext(data: nil, width: image.width, height: image.height,
            bitsPerComponent: bits, bytesPerRow: stride, space: space,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | order.rawValue))
        context.setBlendMode(.copy)
        context.interpolationQuality = .none
        context.draw(image, in: CGRect(x: 0, y: 0, width: image.width, height: image.height))
        return Data(bytes: try XCTUnwrap(context.data), count: stride * image.height)
    }

    private func pattern(space: CGColorSpace, bits: Int, orientation: Int, alpha: Bool) throws -> Data {
        let width = 9, height = 5, components = space.numberOfComponents + (alpha ? 1 : 0)
        var pixels = Data()
        for y in 0..<height {
            for x in 0..<width {
                let i = y * width + x
                let values = bits == 8
                    ? [32 + i * 3 % 200, 211 - i * 7 % 180, 43 + i * 11 % 190, [64, 128, 192, 255][i % 4]]
                    : [1031 + i * 991, 63001 - i * 757, 20013 + i * 431, 65535]
                let channels = space.numberOfComponents == 1
                    ? [values[0]] + (alpha ? [values[3]] : []) : Array(values.prefix(components))
                for value in channels {
                    if bits == 8 { pixels.append(UInt8(value)) }
                    else { var word = UInt16(value).bigEndian; withUnsafeBytes(of: &word) { pixels.append(contentsOf: $0) } }
                }
            }
        }
        let provider = try XCTUnwrap(CGDataProvider(data: pixels as CFData))
        let order: CGBitmapInfo = bits == 16 ? .byteOrder16Big : []
        let image = try XCTUnwrap(CGImage(width: width, height: height, bitsPerComponent: bits,
            bitsPerPixel: bits * components, bytesPerRow: width * components * bits / 8, space: space,
            bitmapInfo: CGBitmapInfo(rawValue: (alpha ? CGImageAlphaInfo.last : .none).rawValue | order.rawValue),
            provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent))
        let result = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(result as CFMutableData, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, [kCGImagePropertyOrientation as String: orientation] as CFDictionary)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        let data = result as Data
        let source = try XCTUnwrap(CGImageSourceCreateWithData(data as CFData, nil))
        let decoded = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
        XCTAssertEqual(decoded.bitsPerComponent, bits)
        return data
    }

    private func artifact(_ value: Any, _ name: String) throws {
        let root = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_NATIVE_EXPORT_ARTIFACTS"]))
        try JSONSerialization.data(withJSONObject: value, options: [.prettyPrinted, .sortedKeys])
            .write(to: root.appendingPathComponent(name))
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
}
