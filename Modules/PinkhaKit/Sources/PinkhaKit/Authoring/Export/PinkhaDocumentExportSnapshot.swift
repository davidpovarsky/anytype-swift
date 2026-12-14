import Foundation

/// A read-only projection of an authorized, current native block snapshot.
/// This is deliberately not Codable and is never a second document store.
public struct PinkhaDocumentExportSnapshot: Sendable {
    public let spaceID: String
    public let objectID: String
    public let title: String
    public let localeIdentifier: String
    public let blocks: [PinkhaAuthoringBlock]
    public let citationStyle: TorahReferenceFormatStyle
    /// Unsupported native content retained for navigation. Export must reject it,
    /// so a navigation projection can never silently become a partial export.
    public let exportRestrictions: [String]

    public init(spaceID: String, objectID: String, title: String, localeIdentifier: String,
                blocks: [PinkhaAuthoringBlock], citationStyle: TorahReferenceFormatStyle = .localized,
                exportRestrictions: [String] = []) {
        self.spaceID = spaceID
        self.objectID = objectID
        self.title = title
        self.localeIdentifier = localeIdentifier
        self.blocks = blocks
        self.citationStyle = citationStyle
        self.exportRestrictions = exportRestrictions
    }

    public var locale: Locale { Locale(identifier: localeIdentifier) }

    public func validated(requireExportable: Bool = true, supportsImages: Bool = false, supportsTextColors: Bool = false,
                          supportsCallouts: Bool = false) throws -> Self {
        guard !spaceID.isEmpty, !objectID.isEmpty,
              Set(blocks.map(\.id)).count == blocks.count else {
            throw PinkhaDocumentExportError.invalidSnapshot
        }
        // Native block IDs are opaque byte identities. Canonically equivalent
        // Unicode must not attach another body block as a footnote descendant.
        let ids = Set(blocks.map { Data($0.id.utf8) })
        for block in blocks {
            guard !block.id.isEmpty, block.children.allSatisfy({ ids.contains(Data($0.utf8)) }),
                  block.indentationLevel >= 0, block.indentationPoints >= 0,
                  block.indentationPoints.isFinite else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            if block.textColor != nil, block.style == .divider {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            if !block.inlineStyles.isEmpty {
                let ranges = PinkhaSemanticText.UTF16RangeValidator(block.text.text)
                for span in block.inlineStyles {
                    // Preserve the original per-span range-then-URL failure order.
                    try ranges.validate(span.range, nonempty: true)
                    if let url = span.link, !["https", "http", "mailto", "anytype", "pinkha-anchor"].contains(url.scheme?.lowercased() ?? "") {
                        throw PinkhaDocumentExportError.unsupportedLink
                    }
                }
            }
            if let anchor = block.footnoteAnchor,
               !anchor.belongsTo(spaceID: spaceID, objectID: objectID) {
                throw PinkhaSemanticTextAnchorError.wrongDocument
            }
            for mark in block.text.marks where !mark.anchor.belongsTo(spaceID: spaceID, objectID: objectID) {
                throw PinkhaSemanticTextAnchorError.wrongDocument
            }
        }
        try PinkhaAuthoringTable.validate(in: blocks)
        try PinkhaAuthoringImage.validate(in: blocks)
        try PinkhaAuthoringCallout.validate(in: blocks)
        if requireExportable, !exportRestrictions.isEmpty {
            throw PinkhaDocumentExportError.unsupportedBlock(exportRestrictions.joined(separator: "; "))
        }
        if requireExportable, !supportsImages, blocks.contains(where: { $0.image != nil }) {
            throw PinkhaDocumentExportError.unsupportedBlock("This export format has not enabled native images")
        }
        // Each exporter opts in only after it can preserve the new metadata.
        // Navigation and footnote resolution still validate the same structure.
        if requireExportable, !supportsTextColors,
           blocks.contains(where: { $0.textColor != nil || $0.inlineStyles.contains(where: { $0.textColor != nil }) }) {
            throw PinkhaDocumentExportError.unsupportedBlock("text color")
        }
        if requireExportable, !supportsCallouts, blocks.contains(where: { $0.callout != nil }) {
            throw PinkhaDocumentExportError.unsupportedBlock("native callout")
        }
        return self
    }
}

public enum PinkhaDocumentExportError: Error, Sendable, Equatable {
    case invalidSnapshot
    case unresolvedFootnotes
    case unsupportedLink
    case unsupportedBlock(String)
    case emptyDocument
    case exportFailed
}

/// A transient projection of the ORIGINAL native Callout presentation.
/// The native adapter resolves Emoji.value (including its lamp fallback) and
/// the original background into opaque sRGB for the same white export page.
/// This is neither Codable nor a second document or icon store.
public struct PinkhaAuthoringCallout: Sendable, Equatable {
    public enum Icon: Sendable, Equatable {
        /// Already resolved by the original Emoji initializer; not a new
        /// Unicode emoji validator. Preserve every supplied scalar unchanged.
        case emoji(String)
        /// The original iconImage is an image ID, not a file-block object ID.
        /// Retain that identity until an exporter supports its native provider.
        case imageID(String)
    }

    public let icon: Icon
    /// Reuse the original opaque sRGB channel projection, without a new palette.
    public let backgroundColor: PinkhaAuthoringTextColor

    public init(icon: Icon, backgroundColor: PinkhaAuthoringTextColor) {
        self.icon = icon
        self.backgroundColor = backgroundColor
    }

    static func validate(in blocks: [PinkhaAuthoringBlock]) throws {
        for block in blocks {
            guard let callout = block.callout else { continue }
            try Task.checkCancellation()
            guard block.style == .paragraph, block.table == nil, block.image == nil else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            switch callout.icon {
            case .emoji(let value):
                guard !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
            case .imageID(let value):
                guard !value.isEmpty else { throw PinkhaDocumentExportError.invalidSnapshot }
            }
        }
    }
}

public enum PinkhaAuthoringBlockStyle: Sendable, Equatable {
    case paragraph
    case title
    case heading(Int)
    case bullet
    case numbered(Int)
    /// Original native task completion, independent from text and inline formatting.
    case checkbox(Bool)
    case quote
    case code
    case divider
}

public enum PinkhaAuthoringDirection: Sendable, Equatable {
    case automatic
    case rightToLeft
    case leftToRight

    public func isRightToLeft(locale: Locale) -> Bool {
        switch self {
        case .automatic: TorahAssociationDisplayFormatter.prefersHebrew(locale)
        case .rightToLeft: true
        case .leftToRight: false
        }
    }
}

/// Paragraph alignment is independent from the bidi base direction.
public enum PinkhaAuthoringAlignment: Sendable, Equatable {
    case automatic
    case left
    case center
    case right
    case justified
}

public struct PinkhaAuthoringInlineStyle: OptionSet, Sendable, Hashable {
    public let rawValue: Int
    public init(rawValue: Int) { self.rawValue = rawValue }
    public static let bold = Self(rawValue: 1 << 0)
    public static let italic = Self(rawValue: 1 << 1)
    public static let underline = Self(rawValue: 1 << 2)
    public static let strikethrough = Self(rawValue: 1 << 3)
    public static let code = Self(rawValue: 1 << 4)
}

public struct PinkhaAuthoringSpan: Sendable, Equatable {
    public let range: NSRange
    public let styles: PinkhaAuthoringInlineStyle
    public let link: URL?
    /// Original native mark order determines precedence for overlapping colors.
    public let textColor: PinkhaAuthoringTextColor?
    public init(range: NSRange, styles: PinkhaAuthoringInlineStyle = [], link: URL? = nil,
                textColor: PinkhaAuthoringTextColor? = nil) {
        self.range = range; self.styles = styles; self.link = link; self.textColor = textColor
    }
}

public struct PinkhaAuthoringBlock: Sendable {
    public let id: String
    public let text: PinkhaSemanticText
    public let style: PinkhaAuthoringBlockStyle
    public let inlineStyles: [PinkhaAuthoringSpan]
    public let children: [String]
    public let direction: PinkhaAuthoringDirection
    public let alignment: PinkhaAuthoringAlignment
    /// Original native content ancestors and their actual leading inset.
    /// Quote ancestors have different padding from ordinary ancestors.
    public let indentationLevel: Int
    public let indentationPoints: Double
    public let footnoteAnchor: PinkhaSemanticTextAnchor?
    public let citations: [TorahAssociationItem]
    /// Original ordered table cells; nil for every existing ordinary block.
    public let table: PinkhaAuthoringTable?
    /// Original provider bytes and native file identity; nil for ordinary blocks.
    public let image: PinkhaAuthoringImage?
    /// Foreground of the original text, resolved for the export's white paper.
    public let textColor: PinkhaAuthoringTextColor?
    /// Original Callout presentation, separate from its unmodified text/anchors.
    public let callout: PinkhaAuthoringCallout?

    public init(id: String, text: PinkhaSemanticText, style: PinkhaAuthoringBlockStyle = .paragraph,
                inlineStyles: [PinkhaAuthoringSpan] = [], children: [String] = [],
                direction: PinkhaAuthoringDirection = .automatic,
                alignment: PinkhaAuthoringAlignment = .automatic,
                indentationLevel: Int = 0, indentationPoints: Double = 0,
                footnoteAnchor: PinkhaSemanticTextAnchor? = nil, citations: [TorahAssociationItem] = [],
                table: PinkhaAuthoringTable? = nil, image: PinkhaAuthoringImage? = nil,
                textColor: PinkhaAuthoringTextColor? = nil, callout: PinkhaAuthoringCallout? = nil) {
        self.id = id; self.text = text; self.style = style; self.inlineStyles = inlineStyles
        self.children = children; self.direction = direction; self.alignment = alignment; self.footnoteAnchor = footnoteAnchor
        self.indentationLevel = indentationLevel; self.indentationPoints = indentationPoints
        self.citations = citations
        self.table = table
        self.image = image
        self.textColor = textColor
        self.callout = callout
    }

    /// Both original exporters call this after snapshot validation. A footnote
    /// starts a new layout context; native meta-parent resets can put a child
    /// shallower than the note root, so the relative inset has a zero floor.
    func exportIndentation(relativeTo root: Self? = nil) -> (level: Int, points: Double) {
        guard let root else { return (indentationLevel, indentationPoints) }
        return (max(0, indentationLevel - root.indentationLevel),
                max(0, indentationPoints - root.indentationPoints))
    }
}
