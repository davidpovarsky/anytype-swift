import Foundation
import XCTest
import CryptoKit
import ZIPFoundation

/// Diagnostic only. Reads the 16 sealed files made by the unchanged original
/// NativeDocumentExporter, changes only DrawingML transform metadata, and uses
/// the ORIGINAL pinned ZIPFoundation to create distinct temporary probe files.
/// No provider bytes, product source or acceptance expectations are changed.
final class PinkhaRawMediaIdentityDOCXProbe: XCTestCase {
    func testIdentityTransformOnOriginalRawMediaIsAReaderDiagnostic() throws {
        let sourceRoot = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_ORIENTATION_ORIGINAL_DOCX_INPUTS"]))
        let artifactRoot = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_NATIVE_EXPORT_ARTIFACTS"]))
        let extent = try NSRegularExpression(pattern: #"<wp:extent cx="([0-9]+)" cy="([0-9]+)"/>"#)
        let transform = try NSRegularExpression(pattern:
            #"<a:xfrm(?: (?:rot|flipH|flipV)="[0-9]+")*><a:off x="-?[0-9]+" y="-?[0-9]+"/><a:ext cx="[0-9]+" cy="[0-9]+"/></a:xfrm>"#)
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for orientation in 1...8 {
                let name = "\(type)-\(orientation).docx"
                let input = sourceRoot.appendingPathComponent(name)
                let originalData = try Data(contentsOf: input)
                let original = try read(input)
                XCTAssertEqual(original.count, 11)
                let xmlData = try XCTUnwrap(original["word/document.xml"])
                let xml = try XCTUnwrap(String(data: xmlData, encoding: .utf8))
                let value = xml as NSString
                let full = NSRange(location: 0, length: value.length)
                let extents = extent.matches(in: xml, range: full)
                let transforms = transform.matches(in: xml, range: full)
                XCTAssertEqual(extents.count, 1)
                XCTAssertEqual(transforms.count, 1)
                let e = try XCTUnwrap(extents.first), t = try XCTUnwrap(transforms.first)
                let width = value.substring(with: e.range(at: 1))
                let height = value.substring(with: e.range(at: 2))
                let identity = "<a:xfrm><a:off x=\"0\" y=\"0\"/><a:ext cx=\"\(width)\" cy=\"\(height)\"/></a:xfrm>"
                let changed = value.replacingCharacters(in: t.range, with: identity)
                var expected = original
                expected["word/document.xml"] = Data(changed.utf8)
                let package = artifactRoot.appendingPathComponent("package-\(type)-\(orientation)", isDirectory: true)
                try FileManager.default.createDirectory(at: package, withIntermediateDirectories: false)
                for (path, bytes) in expected {
                    let file = package.appendingPathComponent(path)
                    try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
                    try bytes.write(to: file)
                }
                let output = artifactRoot.appendingPathComponent(name)
                try FileManager.default.zipItem(at: package, to: output, shouldKeepParent: false)
                try FileManager.default.removeItem(at: package)
                let actual = try read(output)
                XCTAssertEqual(actual, expected, "Every byte of every intended package member must survive original ZIPFoundation.")
                let changes = original.keys.filter { original[$0] != actual[$0] }.sorted()
                XCTAssertEqual(changes, orientation == 1 ? [] : ["word/document.xml"])
                let mediaPart = "word/media/image1." + (type == "public.png" ? "png" : "jpg")
                XCTAssertEqual(actual[mediaPart], original[mediaPart])
                XCTAssertEqual(try Data(contentsOf: input), originalData)
                observations.append([
                    "type": type, "orientation": orientation, "sourceDOCXSHA256": digest(originalData),
                    "probeDOCXSHA256": digest(try Data(contentsOf: output)),
                    "originalMediaSHA256": digest(try XCTUnwrap(original[mediaPart])),
                    "originalTransform": value.substring(with: t.range),
                    "diagnosticTransform": identity, "changedMembers": changes,
                    "allOtherPartsByteExact": true, "readerAcceptance": false,
                    "purpose": "Measure raw EXIF interpretation using an identity DrawingML transform and existing display extents."
                ])
            }
        }
        try JSONSerialization.data(withJSONObject: observations, options: [.prettyPrinted, .sortedKeys])
            .write(to: artifactRoot.appendingPathComponent("identity-raw-media-probe.json"))
    }

    private func read(_ url: URL) throws -> [String: Data] {
        let archive = try Archive(url: url, accessMode: .read)
        var parts: [String: Data] = [:]
        for entry in archive {
            XCTAssertFalse(entry.path.hasPrefix("/") || entry.path.split(separator: "/").contains(".."))
            if entry.type == .directory { continue }
            XCTAssertTrue(entry.type == .file)
            var data = Data()
            let checksum = try archive.extract(entry, consumer: { data.append($0) })
            XCTAssertEqual(checksum, entry.checksum)
            XCTAssertNil(parts.updateValue(data, forKey: entry.path))
        }
        return parts
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
}
