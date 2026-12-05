import Foundation
import UIKit
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// ORIGINAL raw protobuf, original BlockFile converter and Apple image values.
/// These checks require the original qualified Anytype App graph. A supplied
/// image closure checks the consumer boundary, not live provider/cache access.
@MainActor
final class PinkhaNativeImageExportSnapshotTests: XCTestCase {
    func testOriginalBytesAlignmentAndRepeatedFileIdentitySurviveCapture() async throws {
        let supplied = try provider()
        var raw = fixture(twoImages: true)
        raw[1].align = .right
        raw[2].align = .center
        let before = try raw.map { try $0.serializedData() }
        var reads: [String] = []
        let result = try await PinkhaNativeImageExportCapture.capture(
            blocks: raw, rootID: "document", forNavigation: false, validate: {},
            read: { file in reads.append(file.metadata.targetObjectId); return supplied })
        XCTAssertEqual(reads, ["original-file", "original-file"])
        XCTAssertEqual(Set(result.keys), ["image-a", "image-b"])
        for id in ["image-a", "image-b"] {
            let captured = try XCTUnwrap(result[id])
            XCTAssertEqual(captured.image.nativeObjectID, "original-file")
            XCTAssertEqual(Data(captured.image.fileName.utf8), Data("מָקוֹר e\u{0301}.png".utf8))
            XCTAssertEqual(captured.image.data, supplied.data())
            XCTAssertEqual(captured.image.pixelWidth, 4)
            XCTAssertEqual(captured.image.pixelHeight, 3)
        }
        XCTAssertEqual(result["image-a"]?.alignment, .right)
        XCTAssertEqual(result["image-b"]?.alignment, .center)
        XCTAssertEqual(try raw.map { try $0.serializedData() }, before)
    }

    func testNavigationNeverReadsUnavailableImages() async throws {
        var raw = fixture()
        raw[1].file.state = .uploading
        raw[1].file.style = .link
        var validations = 0
        var reads = 0
        let result = try await PinkhaNativeImageExportCapture.capture(
            blocks: raw, rootID: "document", forNavigation: true,
            validate: { validations += 1 },
            read: { _ in reads += 1; return nil })
        XCTAssertTrue(result.isEmpty)
        XCTAssertEqual(validations, 0)
        XCTAssertEqual(reads, 0)
    }

    func testUnrepresentedRawMetadataIsRefusedBeforeAnyProviderRead() async throws {
        var variants: [[Anytype_Model_Block]] = []
        let changes: [(inout Anytype_Model_Block) -> Void] = [
            { $0.file.type = .video }, { $0.file.state = .uploading },
            { $0.file.style = .link }, { $0.file.style = .embed },
            { $0.file.targetObjectID = "" }, { $0.backgroundColor = "red" },
            { $0.verticalAlign = .middle }, { $0.align = .justify },
            { $0.align = .UNRECOGNIZED(999) },
            { $0.fields.fields["unrepresented-width"] = .with { $0.numberValue = 120 } }
        ]
        for change in changes {
            var raw = fixture(twoImages: true)
            change(&raw[2])
            variants.append(raw)
        }
        var raw = fixture(twoImages: true)
        raw[2].file = try .init(serializedData:
            raw[2].file.serializedData() + Data([0xa0, 0x06, 0x01]))
        variants.append(raw)
        raw = fixture(twoImages: true)
        raw[2] = try .init(serializedData:
            raw[2].serializedData() + Data([0xa0, 0x06, 0x01]))
        variants.append(raw)
        raw = fixture(twoImages: true)
        raw[0].content = .table(.init())
        variants.append(raw)
        for variant in variants {
            var reads = 0
            await assertFailure {
                try await PinkhaNativeImageExportCapture.capture(
                    blocks: variant, rootID: "document", forNavigation: false, validate: {},
                    read: { _ in reads += 1; return try self.provider() })
            }
            XCTAssertEqual(reads, 0, "Preflight all native blocks before acquiring any image.")
        }
    }

    func testMalformedTreeAndCanonicalEquivalentIDDoNotFetch() async throws {
        var variants: [[Anytype_Model_Block]] = []
        var raw = fixture()
        raw[1].childrenIds = ["document"]
        variants.append(raw)
        raw = fixture()
        raw[0].childrenIds = ["image-a", "image-a"]
        variants.append(raw)
        raw = fixture()
        raw.append(.with { $0.id = "orphan"; $0.content = .text(.init()) })
        variants.append(raw)
        raw = fixture()
        raw[0].childrenIds = ["image-\u{00e9}"]
        raw[1].id = "image-e\u{0301}"
        variants.append(raw)
        raw = fixture()
        raw[0].childrenIds = ["absent"]
        variants.append(raw)
        for variant in variants {
            var reads = 0
            await assertFailure {
                try await PinkhaNativeImageExportCapture.capture(
                    blocks: variant, rootID: "document", forNavigation: false, validate: {},
                    read: { _ in reads += 1; return try self.provider() })
            }
            XCTAssertEqual(reads, 0)
        }
    }

    func testUnsupportedUIImageIsRefusedBeforeProviderSerializesData() async throws {
        let ordinary = try provider()
        let pixels = try XCTUnwrap(ordinary.image.cgImage)
        let rotated = UIImage(cgImage: pixels, scale: 1, orientation: .right)
        let animated = try XCTUnwrap(UIImage.animatedImage(
            with: [ordinary.image, ordinary.image], duration: 1))
        for image in [rotated, animated, UIImage()] {
            var dataReads = 0
            await assertFailure {
                try await PinkhaNativeImageExportCapture.capture(
                    blocks: self.fixture(), rootID: "document", forNavigation: false, validate: {},
                    read: { _ in
                        .init(image: image, fileName: ordinary.fileName,
                              data: { dataReads += 1; return ordinary.data() })
                    })
            }
            XCTAssertEqual(dataReads, 0)
        }
    }

    func testMissingOrDifferentProviderDataCannotBecomeAnImage() async throws {
        let ordinary = try provider()
        let larger = try provider(width: 9, height: 7)
        let variants: [PinkhaNativeImageExportCapture.ProviderImage?] = [
            nil,
            .init(image: ordinary.image, fileName: ordinary.fileName, data: { nil }),
            .init(image: larger.image, fileName: ordinary.fileName, data: ordinary.data),
            .init(image: ordinary.image, fileName: ordinary.fileName, data: { Data("not an image".utf8) })
        ]
        for supplied in variants {
            await assertFailure {
                try await PinkhaNativeImageExportCapture.capture(
                    blocks: self.fixture(), rootID: "document", forNavigation: false,
                    validate: {}, read: { _ in supplied })
            }
        }
    }

    func testRetiredContextAfterAwaitStopsBeforeDataAccess() async throws {
        var valid = true
        var dataReads = 0
        let ordinary = try provider()
        do {
            _ = try await PinkhaNativeImageExportCapture.capture(
                blocks: fixture(), rootID: "document", forNavigation: false,
                validate: { if !valid { throw Rejected.retired } },
                read: { _ in
                    valid = false
                    return .init(image: ordinary.image, fileName: ordinary.fileName,
                                 data: { dataReads += 1; return ordinary.data() })
                })
            XCTFail("A retired original owner must prevent publication.")
        } catch {
            XCTAssertEqual(error as? Rejected, .retired)
        }
        XCTAssertEqual(dataReads, 0)
    }

    func testCancelledNilResultRemainsCancellation() async throws {
        var reads = 0
        let task = Task { @MainActor in
            try await PinkhaNativeImageExportCapture.capture(
                blocks: fixture(), rootID: "document", forNavigation: false, validate: {},
                read: { _ in
                    reads += 1
                    withUnsafeCurrentTask { $0?.cancel() }
                    return nil
                })
        }
        do {
            _ = try await task.value
            XCTFail("Cancellation cannot become an unavailable image or a successful empty export.")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
        XCTAssertEqual(reads, 1)
    }

    func testOriginalProviderFailureStopsRemainingAcquisitions() async throws {
        var reads = 0
        do {
            _ = try await PinkhaNativeImageExportCapture.capture(
                blocks: fixture(twoImages: true), rootID: "document", forNavigation: false,
                validate: {}, read: { _ in reads += 1; throw Rejected.original })
            XCTFail("The original provider's error must be preserved.")
        } catch {
            XCTAssertEqual(error as? Rejected, .original)
        }
        XCTAssertEqual(reads, 1)
    }

    private enum Rejected: Error, Equatable { case retired, original }

    private func assertFailure(
        file: StaticString = #filePath, line: UInt = #line,
        _ operation: @MainActor () async throws -> [String: PinkhaNativeImageExportCapture.CapturedImage]
    ) async {
        do {
            _ = try await operation()
            XCTFail("Expected refusal; no partial image snapshot is valid.", file: file, line: line)
        } catch { }
    }

    private func fixture(twoImages: Bool = false) -> [Anytype_Model_Block] {
        let ids = twoImages ? ["image-a", "image-b"] : ["image-a"]
        return [.with { $0.id = "document"; $0.content = .smartblock(.init()); $0.childrenIds = ids }] +
            ids.map { id in
                .with {
                    $0.id = id
                    $0.content = .file(.with {
                        $0.type = .image; $0.state = .done; $0.style = .auto
                        $0.targetObjectID = "original-file"
                    })
                }
            }
    }

    private func provider(width: Int = 4, height: Int = 3)
        throws -> PinkhaNativeImageExportCapture.ProviderImage {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let renderer = UIGraphicsImageRenderer(size: CGSize(width: CGFloat(width), height: CGFloat(height)), format: format)
        let image = renderer.image { context in
            UIColor.red.setFill()
            context.fill(CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
        }
        let data = try XCTUnwrap(image.pngData())
        return .init(image: image, fileName: "מָקוֹר e\u{0301}.png", data: { data })
    }
}
