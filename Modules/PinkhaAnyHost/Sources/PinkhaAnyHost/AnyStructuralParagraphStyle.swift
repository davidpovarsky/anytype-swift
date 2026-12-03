import Foundation
import PinkhaAnyEngine

/// Complete, bounded display DATA from the original native current-row reader.
/// It does not grant editability, a writer lease, or permission to replace the
/// canonical row. Unknown native fields remain in AnyStructuralBlock.original
/// and canonicalContent; this value must never be serialized as a native write.
public struct AnyStructuralParagraphStyle: Sendable {
    public static let contract = "pinkha-structural-paragraph-style-v1"

    public let direction: AnyWritingDirection?
    public let alignment: AnyTextAlignment?
    public let alignmentWasExplicit: Bool?
    public let original: AnyJSON

    fileprivate init(direction: AnyWritingDirection?, alignment: AnyTextAlignment?,
                     alignmentWasExplicit: Bool?, original: AnyJSON) {
        self.direction = direction
        self.alignment = alignment
        self.alignmentWasExplicit = alignmentWasExplicit
        self.original = original
    }
}

public extension AnyStructuralBlock {
    /// Missing/unknown contracts, null, unknown keys, and invalid values remain
    /// unsupported. Only a native explicitly observed absent/empty style is {}.
    /// The renderer still owns its supported block, inline and direction checks.
    var paragraphStyle: AnyStructuralParagraphStyle? {
        guard AnyStructuralContract.exact(type, "paragraph"),
              let contract = original["StyleProjectionContract"]?.string,
              AnyStructuralContract.exact(contract, AnyStructuralParagraphStyle.contract),
              let style = original["Style"], let fields = style.object,
              fields.count <= 3,
              Set(fields.keys).isSubset(of: ["pinkhaWritingDirection", "pinkhaTextAlignment",
                                            "pinkhaAlignmentWasExplicit"]) else { return nil }

        let direction: AnyWritingDirection?
        if let value = fields["pinkhaWritingDirection"] {
            guard let raw = value.string, raw.utf8.count <= 64,
                  let decoded = AnyWritingDirection(rawValue: raw) else { return nil }
            direction = decoded
        } else { direction = nil }

        let alignment: AnyTextAlignment?
        if let value = fields["pinkhaTextAlignment"] {
            guard let raw = value.string, raw.utf8.count <= 64,
                  let decoded = AnyTextAlignment(rawValue: raw) else { return nil }
            alignment = decoded
        } else { alignment = nil }

        let explicit: Bool?
        if let value = fields["pinkhaAlignmentWasExplicit"] {
            guard let decoded = value.bool else { return nil }
            explicit = decoded
        } else { explicit = nil }

        return .init(direction: direction, alignment: alignment,
                     alignmentWasExplicit: explicit, original: style)
    }
}
