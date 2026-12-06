import XCTest
import Foundation
import UIKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import AnytypeCore
@testable import SharedContentManager

/// Actual UIImage, native image decoding and the original shared storage.
/// UIImage serialization preserves rendered image content; file-backed inputs
/// are separately required to retain their original encoded bytes.
@MainActor
final class SharedImagePreservationTests: XCTestCase {
    func testTransparentPixelsAndAlphaSurviveOriginalImageStorage() throws {
        try withFixture { fixture in
            let input = try image(width: 19, height: 13, transparent: true)
            let expected = try raster(input)
            XCTAssertTrue(expected.pixels.enumerated().contains { $0.offset % 4 == 3 && $0.element == 0 })
            XCTAssertTrue(expected.pixels.enumerated().contains { $0.offset % 4 == 3 && $0.element == 128 })
            let output = try fixture.storage.saveImageToGroup(image: input, name: "transparent")
            let actual = try raster(try decoded(output))
            assertEqual(actual, expected)
            XCTAssertEqual(try Data(contentsOf: fixture.neighbor), fixture.neighborBytes)
        }
    }

    func testOpaqueHighFrequencyColorsAreNotLossilyRecompressed() throws {
        try withFixture { fixture in
            let input = try image(width: 37, height: 23, transparent: false, seed: 3)
            let expected = try raster(input)
            XCTAssertTrue(expected.pixels.enumerated().filter { $0.offset % 4 == 3 }.allSatisfy { $0.element == 255 })
            let output = try fixture.storage.saveImageToGroup(image: input, name: "fine-color-detail")
            assertEqual(try raster(try decoded(output)), expected)
        }
    }

    func testAllEightOriginalUIImageOrientationsKeepVisualContent() throws {
        try withFixture { fixture in
            let orientations: [UIImage.Orientation] = [
                .up, .down, .left, .right,
                .upMirrored, .downMirrored, .leftMirrored, .rightMirrored
            ]
            for orientation in orientations {
                let input = try image(width: 17, height: 11, transparent: true, seed: 5, orientation: orientation)
                let expected = try raster(input)
                let output = try fixture.storage.saveImageToGroup(image: input, name: "orientation-\(orientation.rawValue)")
                assertEqual(try raster(try decoded(output)), expected, message: "orientation \(orientation.rawValue)")
            }
        }
    }

    func testDisplayP3ImageKeepsNativeRenderedColorAndAlpha() throws {
        try withFixture { fixture in
            let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.displayP3))
            let input = try image(width: 23, height: 17, transparent: true, seed: 11, colorSpace: colorSpace)
            XCTAssertEqual(input.cgImage?.colorSpace?.name, CGColorSpace.displayP3)
            let expected = try raster(input)
            let output = try fixture.storage.saveImageToGroup(image: input, name: "display-p3")
            assertEqual(try raster(try decoded(output)), expected)
        }
    }

    func testUIImageScaleDoesNotReduceEncodedPixelDimensions() throws {
        try withFixture { fixture in
            let input = try image(width: 39, height: 27, transparent: true, seed: 7, scale: 3)
            XCTAssertEqual(input.scale, 3)
            XCTAssertEqual(input.cgImage?.width, 39)
            XCTAssertEqual(input.cgImage?.height, 27)
            let output = try fixture.storage.saveImageToGroup(image: input, name: "scale-three")
            let source = try XCTUnwrap(CGImageSourceCreateWithURL(output as CFURL, nil))
            let frame = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
            XCTAssertEqual(frame.width, 39)
            XCTAssertEqual(frame.height, 27)
            assertEqual(try raster(try decoded(output)), try raster(input))
        }
    }

    func testPNGContainerAndUnicodeFilenameReopenFromWrittenFile() throws {
        try withFixture { fixture in
            let name = "עִיּוּן-👩🏽‍💻.מקור"
            let input = try image(width: 29, height: 19, transparent: true, seed: 17)
            let output = try fixture.storage.saveImageToGroup(image: input, name: name)
            XCTAssertEqual(Array(output.lastPathComponent.utf8), Array((name + ".png").utf8))
            let encoded = try Data(contentsOf: output)
            XCTAssertEqual(Array(encoded.prefix(8)), [137, 80, 78, 71, 13, 10, 26, 10])
            let reopenedSource = try XCTUnwrap(CGImageSourceCreateWithData(encoded as CFData, nil))
            XCTAssertEqual(CGImageSourceGetType(reopenedSource) as String?, UTType.png.identifier)
            XCTAssertEqual(CGImageSourceGetCount(reopenedSource), 1)
            let reopenedImage = try XCTUnwrap(UIImage(data: try Data(contentsOf: output)))
            assertEqual(try raster(reopenedImage), try raster(input))
            XCTAssertEqual(try Data(contentsOf: output), encoded)
        }
    }

    func testConcurrentEqualImageNamesRetainEachImageAndOwnedDirectory() async throws {
        try await withFixture { fixture in
            let inputs = try (0..<12).map { index in
                SafeSendable(value: try image(width: 21, height: 15, transparent: true, seed: index))
            }
            let storage = fixture.storage
            let outputs = try await withThrowingTaskGroup(of: (Int, URL).self) { group in
                for (index, input) in inputs.enumerated() {
                    group.addTask {
                        let output = try storage.saveImageToGroup(image: input.value, name: "SAME")
                        return (index, output)
                    }
                }
                var values: [(Int, URL)] = []
                for try await value in group { values.append(value) }
                return values
            }
            XCTAssertEqual(outputs.count, inputs.count)
            XCTAssertEqual(Set(outputs.map(\.1)).count, inputs.count)
            XCTAssertEqual(Set(outputs.map { $0.1.deletingLastPathComponent() }).count, inputs.count)
            for (index, output) in outputs {
                XCTAssertEqual(output.lastPathComponent, "SAME.png")
                XCTAssertNotNil(UUID(uuidString: output.deletingLastPathComponent().lastPathComponent))
                assertEqual(try raster(try decoded(output)), try raster(inputs[index].value), message: "input \(index)")
            }
            XCTAssertEqual(try Data(contentsOf: fixture.neighbor), fixture.neighborBytes)
        }
    }

    func testAlreadyCancelledImageWriteCreatesNoStagingOrHandoff() async throws {
        try await withFixture { fixture in
            let input = try image(width: 11, height: 9, transparent: true)
            let task = Task { @MainActor in
                withUnsafeCurrentTask { $0?.cancel() }
                do {
                    _ = try fixture.storage.saveImageToGroup(image: input, name: "cancelled")
                    return false
                } catch is CancellationError {
                    return true
                } catch {
                    XCTFail("Unexpected original storage error: \(error)")
                    return false
                }
            }
            let cancelled = await task.value
            XCTAssertTrue(cancelled)
            XCTAssertFalse(FileManager.default.fileExists(atPath: fixture.attachmentRoot.path))
            XCTAssertEqual(try Data(contentsOf: fixture.neighbor), fixture.neighborBytes)
        }
    }

    func testActualStorageFailurePreservesOccupiedPathAndUnrelatedBytes() throws {
        try withFixture { fixture in
            let occupied = fixture.root.appendingPathComponent("occupied-group", isDirectory: false)
            let retained = Data("keep the original occupied path".utf8)
            try retained.write(to: occupied, options: .withoutOverwriting)
            let storage = SharedFileStorage(groupContainerURL: occupied)
            let input = try image(width: 13, height: 7, transparent: true)
            XCTAssertThrowsError(try storage.saveImageToGroup(image: input, name: "unwritable"))
            XCTAssertEqual(try Data(contentsOf: occupied), retained)
            XCTAssertFalse(FileManager.default.fileExists(atPath: fixture.attachmentRoot.path))
            XCTAssertEqual(try Data(contentsOf: fixture.neighbor), fixture.neighborBytes)
        }
    }

    func testFileBackedPNGAndJPEGKeepEveryOriginalEncodedByteAndName() throws {
        try withFixture { fixture in
            let input = try image(width: 31, height: 17, transparent: true, seed: 13)
            let files: [(String, Data)] = [
                ("original.png", try XCTUnwrap(input.pngData())),
                ("original.jpg", try XCTUnwrap(input.jpegData(compressionQuality: 0.91)))
            ]
            for (name, bytes) in files {
                let source = fixture.root.appendingPathComponent(name, isDirectory: false)
                try bytes.write(to: source, options: .withoutOverwriting)
                let output = try fixture.storage.saveFileToGroup(url: source)
                XCTAssertEqual(output.lastPathComponent, name)
                XCTAssertEqual(try Data(contentsOf: output), bytes)
                XCTAssertEqual(try Data(contentsOf: source), bytes)
            }
            XCTAssertEqual(try Data(contentsOf: fixture.neighbor), fixture.neighborBytes)
        }
    }

    // MARK: - Native image fixtures

    private struct Raster: Equatable {
        let width: Int
        let height: Int
        let pixels: [UInt8]
    }

    private func image(
        width: Int,
        height: Int,
        transparent: Bool,
        seed: Int = 0,
        scale: CGFloat = 1,
        orientation: UIImage.Orientation = .up,
        colorSpace: CGColorSpace? = nil
    ) throws -> UIImage {
        let space = try XCTUnwrap(colorSpace ?? CGColorSpace(name: CGColorSpace.sRGB))
        var pixels: [UInt8] = []
        pixels.reserveCapacity(width * height * 4)
        for y in 0..<height {
            for x in 0..<width {
                let alpha: Int = transparent ? [0, 128, 255][(x + y + seed) % 3] : 255
                let color = [
                    (x * 73 + y * 31 + seed * 17) % 256,
                    (x * 17 + y * 97 + seed * 29) % 256,
                    (x * 109 + y * 13 + seed * 43) % 256
                ]
                pixels.append(contentsOf: color.map { UInt8(($0 * alpha + 127) / 255) })
                pixels.append(UInt8(alpha))
            }
        }
        let provider = try XCTUnwrap(CGDataProvider(data: Data(pixels) as CFData))
        let bitmap = CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue)
            .union(.byteOrder32Big)
        let cgImage = try XCTUnwrap(CGImage(
            width: width, height: height,
            bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: width * 4,
            space: space, bitmapInfo: bitmap, provider: provider,
            decode: nil, shouldInterpolate: false, intent: .defaultIntent
        ))
        return UIImage(cgImage: cgImage, scale: scale, orientation: orientation)
    }

    /// Independent UIKit drawing gives the visible UIImage orientation/color
    /// contract. Both images are drawn at their native pixel dimensions into
    /// an explicit sRGB/RGBA8 context; no encoder output is the expected value.
    private func raster(_ image: UIImage) throws -> Raster {
        let original = try XCTUnwrap(image.cgImage)
        let quarterTurn: Bool
        switch image.imageOrientation {
        case .left, .right, .leftMirrored, .rightMirrored: quarterTurn = true
        default: quarterTurn = false
        }
        let width = quarterTurn ? original.height : original.width
        let height = quarterTurn ? original.width : original.height
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        try pixels.withUnsafeMutableBytes { buffer in
            let context = try XCTUnwrap(CGContext(
                data: buffer.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
            ))
            context.interpolationQuality = .none
            context.setBlendMode(.copy)
            context.translateBy(x: 0, y: CGFloat(height))
            context.scaleBy(x: 1, y: -1)
            UIGraphicsPushContext(context)
            defer { UIGraphicsPopContext() }
            image.draw(in: CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
        }
        return Raster(width: width, height: height, pixels: pixels)
    }

    private func decoded(_ url: URL) throws -> UIImage {
        let bytes = try Data(contentsOf: url)
        let attachment = XCTAttachment(data: bytes, uniformTypeIdentifier: UTType.data.identifier)
        attachment.name = url.lastPathComponent
        attachment.lifetime = .keepAlways
        add(attachment)
        let source = try XCTUnwrap(CGImageSourceCreateWithURL(url as CFURL, nil))
        XCTAssertEqual(CGImageSourceGetCount(source), 1)
        XCTAssertNotNil(CGImageSourceCreateImageAtIndex(source, 0, nil))
        return try XCTUnwrap(UIImage(contentsOfFile: url.path))
    }

    private func assertEqual(
        _ actual: Raster, _ expected: Raster, message: String = "",
        file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(actual.width, expected.width, message, file: file, line: line)
        XCTAssertEqual(actual.height, expected.height, message, file: file, line: line)
        XCTAssertEqual(actual.pixels, expected.pixels, message, file: file, line: line)
    }

    private func withFixture(_ body: (Fixture) throws -> Void) throws {
        let run = try XCTUnwrap(testRun)
        let before = run.failureCount
        let fixture = try Fixture()
        var returned = false
        defer { fixture.close(retain: !returned || run.failureCount != before) }
        try body(fixture)
        returned = true
    }

    private func withFixture(_ body: (Fixture) async throws -> Void) async throws {
        let run = try XCTUnwrap(testRun)
        let before = run.failureCount
        let fixture = try Fixture()
        var returned = false
        defer { fixture.close(retain: !returned || run.failureCount != before) }
        try await body(fixture)
        returned = true
    }

    private final class Fixture {
        let root: URL
        let storage: SharedFileStorage
        let attachmentRoot: URL
        let neighbor: URL
        let neighborBytes = Data("unrelated original shared-cache bytes".utf8)
        private let marker: URL
        private let markerBytes: Data

        init() throws {
            let path = FileManager.default.temporaryDirectory
                .appendingPathComponent("pinkha-uiimage-\(UUID().uuidString)", isDirectory: true)
            try FileManager.default.createDirectory(
                at: path, withIntermediateDirectories: false,
                attributes: [.posixPermissions: 0o700]
            )
            root = path.resolvingSymlinksInPath()
            marker = root.appendingPathComponent("fixture-owner", isDirectory: false)
            markerBytes = Data(UUID().uuidString.utf8)
            try markerBytes.write(to: marker, options: .withoutOverwriting)
            let group = root.appendingPathComponent("group", isDirectory: true)
            let caches = group.appendingPathComponent("Library/Caches", isDirectory: true)
            try FileManager.default.createDirectory(at: caches, withIntermediateDirectories: true)
            neighbor = caches.appendingPathComponent("another-feature.dat", isDirectory: false)
            try neighborBytes.write(to: neighbor, options: .withoutOverwriting)
            attachmentRoot = caches.appendingPathComponent("SharedContent", isDirectory: true)
            storage = SharedFileStorage(groupContainerURL: group)
        }

        @MainActor
        func close(retain: Bool) {
            if retain {
                print("PINKHA_SHARED_IMAGE_RETAINED " + root.path)
                return
            }
            do {
                guard try Data(contentsOf: marker) == markerBytes else {
                    XCTFail("Fixture ownership changed; retaining \(root.path)")
                    return
                }
                // All storage calls are synchronous. Async methods above join
                // structured children / the actual Task before reaching here.
                try FileManager.default.removeItem(at: root)
            } catch {
                XCTFail("Could not close only this owned fixture: \(error); path \(root.path)")
            }
        }
    }
}
