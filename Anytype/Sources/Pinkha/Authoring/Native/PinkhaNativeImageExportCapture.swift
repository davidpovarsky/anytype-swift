import Foundation
import UIKit
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf

/// Read-only image acquisition over the ORIGINAL export owner's fenced blocks.
/// The caller supplies the original authorized provider; this helper owns no
/// account, URL, cache, document, persistence or download implementation.
@MainActor
enum PinkhaNativeImageExportCapture {
    struct ProviderImage {
        let image: UIImage
        let fileName: String
        /// Called only after the provider's actual UIImage is admitted. A cache
        /// hit may serialize here; retain exactly these returned bytes thereafter.
        let data: @MainActor () -> Data?
    }

    struct CapturedImage {
        let image: PinkhaAuthoringImage
        let alignment: PinkhaAuthoringAlignment
    }

    private struct Request {
        let blockID: String
        let file: BlockFile
        let alignment: PinkhaAuthoringAlignment
    }

    static func capture(
        blocks: [Anytype_Model_Block], rootID: String, forNavigation: Bool,
        validate: @MainActor () throws -> Void,
        read: @MainActor (BlockFile) async throws -> ProviderImage?
    ) async throws -> [String: CapturedImage] {
        try Task.checkCancellation()
        // Navigation never reads image bytes or turns unavailable media into
        // an exportable placeholder. The existing projection keeps restrictions.
        guard !forNavigation else { return [:] }
        try validate()
        let requests = try requests(in: blocks, rootID: rootID)
        var result: [String: CapturedImage] = [:]
        for request in requests {
            try Task.checkCancellation()
            try validate()
            let supplied = try await read(request.file)
            // The original downloader returns nil on cancellation. Preserve the
            // cancellation/owner failure before interpreting a missing result.
            try Task.checkCancellation()
            try validate()
            guard let supplied else { throw PinkhaNativeExportSnapshot.Failure.unavailableDocument }
            let image = supplied.image
            guard let nativeOrientation = orientation(image.imageOrientation),
                  image.images == nil, image.duration == 0,
                  let pixels = image.cgImage, pixels.width > 0, pixels.height > 0,
                  !pixels.width.multipliedReportingOverflow(by: pixels.height).overflow,
                  !pixels.bytesPerRow.multipliedReportingOverflow(by: pixels.height).overflow else {
                throw unsupported("animated, unknown-orientation or undecodable native image")
            }
            guard let data = supplied.data() else {
                throw PinkhaNativeExportSnapshot.Failure.unavailableDocument
            }
            let captured = try PinkhaAuthoringImage(
                nativeObjectID: request.file.metadata.targetObjectId,
                fileName: supplied.fileName, data: data)
            guard pixels.width == captured.pixelWidth, pixels.height == captured.pixelHeight,
                  nativeOrientation == captured.orientation else {
                throw unsupported("native image pixels or orientation do not match the supplied image data")
            }
            try Task.checkCancellation()
            try validate()
            result[request.blockID] = .init(image: captured, alignment: request.alignment)
        }
        return result
    }

    /// UIKit and TIFF/Exif use different raw integers for the same names.
    /// Never reinterpret UIKit's rawValue as the encoded ImageIO orientation.
    private static func orientation(_ value: UIImage.Orientation) -> PinkhaAuthoringImage.Orientation? {
        switch value {
        case .up: return .up
        case .upMirrored: return .upMirrored
        case .down: return .down
        case .downMirrored: return .downMirrored
        case .leftMirrored: return .leftMirrored
        case .right: return .right
        case .rightMirrored: return .rightMirrored
        case .left: return .left
        @unknown default: return nil
        }
    }

    /// Preflight the complete ORIGINAL tree before fetching any image. Keep
    /// source order, distinct block identity, the existing depth bound and
    /// repeated references to the same native file object.
    private static func requests(in blocks: [Anytype_Model_Block], rootID: String) throws -> [Request] {
        guard !rootID.isEmpty, Set(blocks.map(\.id)).count == blocks.count else {
            throw PinkhaNativeExportSnapshot.Failure.invalidStructure
        }
        let byID = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
        var stack: [(id: String, depth: Int, inTable: Bool)] = [(rootID, 0, false)]
        var seen = Set<String>()
        var result: [Request] = []
        while let next = stack.popLast() {
            try Task.checkCancellation()
            guard next.depth < 256, !next.id.isEmpty, seen.insert(next.id).inserted,
                  let block = byID[next.id], block.id.utf8.elementsEqual(next.id.utf8),
                  let content = block.content else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
            let inTable: Bool
            if case .table = content { inTable = true }
            else { inTable = next.inTable }
            if case .file(let raw) = content {
                guard !inTable else { throw unsupported("an image stored inside a native table") }
                guard raw.type == .image, raw.state == .done, raw.style == .auto,
                      !raw.targetObjectID.isEmpty, raw.unknownFields.data.isEmpty,
                      block.unknownFields.data.isEmpty, block.fields.unknownFields.data.isEmpty,
                      block.backgroundColor.isEmpty, block.verticalAlign == .top,
                      block.fields.fields.keys.allSatisfy({ $0 == PinkhaFootnoteMetadata.key }) else {
                    throw unsupported("unrepresented native image state, style, color or metadata")
                }
                let alignment: PinkhaAuthoringAlignment
                switch block.align {
                case .left: alignment = .left
                case .center: alignment = .center
                case .right: alignment = .right
                case .justify, .UNRECOGNIZED:
                    throw unsupported("unrepresented native image alignment")
                }
                guard case .file(let file)? = raw.blockContent, file.contentType == .image,
                      file.metadata.targetObjectId.utf8.elementsEqual(raw.targetObjectID.utf8) else {
                    throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                }
                result.append(.init(blockID: block.id, file: file, alignment: alignment))
            }
            stack.append(contentsOf: block.childrenIds.reversed().map {
                ($0, next.depth + 1, inTable)
            })
        }
        guard seen.count == blocks.count else { throw PinkhaNativeExportSnapshot.Failure.invalidStructure }
        return result
    }

    private static func unsupported(_ detail: String) -> PinkhaNativeExportSnapshot.Failure {
        .unsupportedContent(detail)
    }
}
