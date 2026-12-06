import Foundation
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
                XCTAssertEqual(actual.count, 11)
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

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
}
