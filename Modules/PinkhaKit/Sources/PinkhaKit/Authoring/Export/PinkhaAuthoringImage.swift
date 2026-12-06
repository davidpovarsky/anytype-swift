import Foundation
#if canImport(ImageIO) && canImport(CoreGraphics)
import ImageIO
import CoreGraphics
#endif

/// An immutable, read-only capture from the ORIGINAL native image provider.
/// Data is exactly what that provider returned. A cache hit may have serialized
/// its image, so this is not a claim about the original uploaded file's bytes.
/// No URL, credentials, local path, image codec or second store is introduced.
public struct PinkhaAuthoringImage: Sendable, Equatable {
    public enum Format: String, Sendable, Equatable {
        case png
        case jpeg

        public var fileExtension: String {
            switch self { case .png: "png"; case .jpeg: "jpg" }
        }

        public var mimeType: String {
            switch self { case .png: "image/png"; case .jpeg: "image/jpeg" }
        }
    }

    /// TIFF/Exif orientation names use the ImageIO values. UIKit has the same
    /// names with different numeric values, so callers must map by case.
    public enum Orientation: Int, CaseIterable, Sendable, Equatable {
        case up = 1
        case upMirrored = 2
        case down = 3
        case downMirrored = 4
        case leftMirrored = 5
        case right = 6
        case rightMirrored = 7
        case left = 8

        public var swapsDimensions: Bool { rawValue >= 5 }
    }

    /// The original native file object's identity, independent of the block ID.
    /// Several valid blocks can refer to the same file object.
    public let nativeObjectID: String
    /// Original display metadata. Exporters must never interpret it as a path.
    public let fileName: String
    public let data: Data
    public let format: Format
    public let pixelWidth: Int
    public let pixelHeight: Int
    public let orientation: Orientation

    /// Display dimensions account for the native orientation; encoded pixel
    /// dimensions and provider-returned data always retain their original values.
    public var displayPixelWidth: Int { orientation.swapsDimensions ? pixelHeight : pixelWidth }
    public var displayPixelHeight: Int { orientation.swapsDimensions ? pixelWidth : pixelHeight }

    public init(nativeObjectID: String, fileName: String, data: Data) throws {
        try Task.checkCancellation()
        guard !nativeObjectID.isEmpty, !data.isEmpty else {
            throw PinkhaDocumentExportError.invalidSnapshot
        }
        #if canImport(ImageIO) && canImport(CoreGraphics)
        let options = [kCGImageSourceShouldCache as String: false] as CFDictionary
        guard let source = CGImageSourceCreateWithData(data as CFData, options),
              let sourceType = CGImageSourceGetType(source) as String?,
              CGImageSourceGetCount(source) == 1,
              CGImageSourceGetStatus(source) == .statusComplete,
              CGImageSourceGetStatusAtIndex(source, 0) == .statusComplete,
              let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [String: Any] else {
            throw PinkhaDocumentExportError.unsupportedBlock("Image export requires one complete PNG or JPEG image")
        }
        let format: Format
        switch sourceType {
        case "public.png": format = .png
        case "public.jpeg": format = .jpeg
        default:
            throw PinkhaDocumentExportError.unsupportedBlock("Image export supports PNG and JPEG")
        }
        // ImageIO can report a decoded PNG as complete after its final chunk
        // was truncated. Retain the native decoder, but require the format's
        // terminal framing before admitting bytes into a complete document.
        // These fixed end markers neither decode nor transform image content.
        let hasCompleteFraming: Bool
        switch format {
        case .png:
            hasCompleteFraming = data.suffix(12).elementsEqual(
                [0, 0, 0, 0, 0x49, 0x45, 0x4e, 0x44, 0xae, 0x42, 0x60, 0x82])
        case .jpeg:
            hasCompleteFraming = data.suffix(2).elementsEqual([0xff, 0xd9])
        }
        guard hasCompleteFraming else {
            throw PinkhaDocumentExportError.unsupportedBlock("Image export requires complete image framing")
        }
        let orientation: Orientation
        if let property = properties[kCGImagePropertyOrientation as String] {
            guard let value = property as? NSNumber,
                  value.doubleValue == Double(value.intValue),
                  let recognized = Orientation(rawValue: value.intValue) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Image export requires a recognized native orientation")
            }
            orientation = recognized
        } else {
            orientation = .up
        }
        // Contract-only checkpoint: preserve upright admission until the native
        // PDF, DOCX and capture consumers are qualified together.
        guard orientation == .up else {
            throw PinkhaDocumentExportError.unsupportedBlock("Image export requires upright encoded pixels")
        }
        guard let width = (properties[kCGImagePropertyPixelWidth as String] as? NSNumber)?.intValue,
              let height = (properties[kCGImagePropertyPixelHeight as String] as? NSNumber)?.intValue,
              width > 0, height > 0 else {
            throw PinkhaDocumentExportError.invalidSnapshot
        }
        // Refuse arithmetic overflow, without inventing a numeric image-size
        // policy or reusing the unrelated background-download preference.
        let pixels = width.multipliedReportingOverflow(by: height)
        guard !pixels.overflow, !pixels.partialValue.multipliedReportingOverflow(by: 4).overflow else {
            throw PinkhaDocumentExportError.invalidSnapshot
        }
        let decodeOptions = [
            kCGImageSourceShouldCache as String: true,
            kCGImageSourceShouldCacheImmediately as String: true
        ] as CFDictionary
        guard let image = CGImageSourceCreateImageAtIndex(source, 0, decodeOptions),
              image.width == width, image.height == height,
              CGImageSourceGetStatus(source) == .statusComplete,
              CGImageSourceGetStatusAtIndex(source, 0) == .statusComplete else {
            throw PinkhaDocumentExportError.unsupportedBlock("Image data could not be decoded completely")
        }
        try Task.checkCancellation()
        self.nativeObjectID = nativeObjectID
        self.fileName = fileName
        self.data = data
        self.format = format
        self.pixelWidth = width
        self.pixelHeight = height
        self.orientation = orientation
        #else
        throw PinkhaDocumentExportError.unsupportedBlock("Image export requires the original Apple ImageIO decoder")
        #endif
    }

    /// Structural checks apply even to navigation/footnote projections. A format
    /// must additionally opt into rendering images at its export entry point.
    static func validate(in blocks: [PinkhaAuthoringBlock]) throws {
        let cellIDs = Set(blocks.flatMap { $0.table?.materializedCellBlockIDs ?? [] })
        for block in blocks where block.image != nil {
            try Task.checkCancellation()
            guard block.table == nil, block.style == .paragraph,
                  block.text.text.isEmpty, block.text.marks.isEmpty,
                  block.inlineStyles.isEmpty, block.textColor == nil, !cellIDs.contains(block.id) else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
        }
    }
}
