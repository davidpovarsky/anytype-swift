import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// An opt-in typed observation of the ORIGINAL complete native window. This
/// does not change its paragraph grammar, canonical content or write authority.
public enum AnyStructuralRichReadContract {
    public static let contract = "pinkha-structural-editor-complete-rich-read-v1"
    public static let styleContract = "pinkha-structural-rich-style-v1"
}

public struct AnyStructuralRichReadCapabilities: Sendable {
    public let serviceAvailable: Bool
    public let original: AnyJSON

    init(_ value: AnyJSON) throws {
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["completeRichReadContract"]?.string == AnyStructuralRichReadContract.contract,
              value["completeRichStyleContract"]?.string == AnyStructuralRichReadContract.styleContract,
              let available = value["completeRichReadServiceAvailable"]?.bool else {
            throw AnyStructuralEditorError.unavailable
        }
        serviceAvailable = available; original = value
    }

    func requireService() throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(original)
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }
}

/// One original block's entire supported style, joined by exact native ID,
/// type and canonical content hash. Unsupported styles are unavailable as a
/// whole; the unmodified canonical row remains in `window.editor.blocks`.
public struct AnyStructuralRichBlockStyle: Sendable {
    public let blockID, type, contentSHA256: String
    public let supported: Bool
    public let style: AnyJSON?
    public let original: AnyJSON

    init(_ value: AnyJSON, block: AnyStructuralBlock) throws {
        guard let fields = value.object,
              Set(fields.keys) == Set(["BlockID", "Type", "ContentSHA256", "Supported", "Style"]),
              let blockID = value["BlockID"]?.string,
              let type = value["Type"]?.string,
              let digest = value["ContentSHA256"]?.string,
              AnyStructuralContract.exact(blockID, block.id),
              AnyStructuralContract.exact(type, block.type),
              AnyStructuralContract.exact(digest, block.contentSHA256),
              let supported = value["Supported"]?.bool,
              let style = value["Style"] else {
            throw AnyStructuralEditorError.invalidContract("rich style/native block join")
        }
        if supported {
            guard let knownType = AnyStructuralRichBlockType(rawValue: type),
                  let styleFields = style.object else {
                throw AnyStructuralEditorError.invalidContract("supported rich style")
            }
            try Self.validateStyle(styleFields, type: knownType)
            self.style = style
        } else {
            guard style == .null else {
                throw AnyStructuralEditorError.invalidContract("unsupported whole rich style")
            }
            self.style = nil
        }
        self.blockID = blockID; self.type = type; contentSHA256 = digest
        self.supported = supported; original = value
    }

    static func validateStyle(_ fields: [String: AnyJSON], type: AnyStructuralRichBlockType) throws {
        guard fields.count <= 8 else {
            throw AnyStructuralEditorError.invalidContract("bounded rich style")
        }
        _ = try AnyHostCanonical.bytes(.object(fields), maximumBytes: 1024)
        try AnyStructuralRichOperation.validateStyle(fields, allowNull: false)
        for key in fields.keys {
            let allowed: Bool
            switch key {
            case "level": allowed = type == .heading
            case "ordered", "number": allowed = type == .listItem
            case "checked": allowed = type == .checkListItem
            case "lang": allowed = type == .code
            case "pinkhaWritingDirection", "pinkhaTextAlignment", "pinkhaAlignmentWasExplicit": allowed = true
            default: allowed = false
            }
            guard allowed else {
                throw AnyStructuralEditorError.invalidContract("rich style/block type")
            }
        }
    }
}

public struct AnyStructuralRichReadObservation: Sendable {
    public let window: AnyTorahQuoteRead
    public let styles: [AnyStructuralRichBlockStyle]
    public let original: AnyJSON

    init(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String,
         expectedEpoch: String? = nil) throws {
        guard let fields = value.object,
              Set(fields.keys) == Set(["Contract", "StyleContract", "Window", "Styles"]),
              value["Contract"]?.string == AnyStructuralRichReadContract.contract,
              value["StyleContract"]?.string == AnyStructuralRichReadContract.styleContract,
              let nativeWindow = value["Window"], let rows = value["Styles"]?.array else {
            throw AnyStructuralEditorError.invalidContract("complete rich read")
        }
        // The original decoder verifies the full signed/provisional window,
        // effect closure, bounded canonical bytes, hashes and unique block IDs.
        window = try .init(nativeWindow, workspace: workspace, objectID: objectID,
                           expectedEpoch: expectedEpoch)
        guard rows.count == window.editor.blocks.count else {
            throw AnyStructuralEditorError.invalidContract("rich style cardinality")
        }
        styles = try zip(rows, window.editor.blocks).map { try AnyStructuralRichBlockStyle($0.0, block: $0.1) }
        original = value
    }

    public func style(for blockID: String) -> AnyStructuralRichBlockStyle? {
        styles.first { AnyStructuralContract.exact($0.blockID, blockID) }
    }

    /// A read after commit/status can race another writer. Do not combine a
    /// historical receipt with styles from a different current editor snapshot.
    /// Equality includes every original editor field, not just the epoch/hash.
    public func requireSameWindow(_ current: AnyTorahQuoteRead) throws {
        guard try AnyStructuralContract.same(window.editor.original, current.editor.original) else {
            throw AnyStructuralEditorError.staleInput
        }
    }

    /// Compare two typed reads, including their entire original observations.
    /// This also refuses inconsistent style observations for unchanged canonical
    /// block bytes; it does not introduce a second canonical-content decoder.
    public func requireSameWindow(_ current: AnyStructuralRichReadObservation) throws {
        try requireSameWindow(current.window)
        guard try AnyStructuralContract.same(original, current.original) else {
            throw AnyStructuralEditorError.staleInput
        }
    }
}
