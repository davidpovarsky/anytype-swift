import Foundation

/// Ephemeral display data for the ORIGINAL text renderer. This is not Codable,
/// never changes text/marks, and must not be persisted as document content.
public struct PinkhaFootnoteDisplayV1: Sendable {
    public static let schemaVersion = 1

    public struct Mark: Sendable {
        public let anchor: PinkhaSemanticTextAnchor
        public let number: Int
        /// The final live native fragment of the reference, not a stored offset.
        public let referenceRange: NSRange
        public var referenceUTF16Offset: Int { NSMaxRange(referenceRange) }
        public let bodyBlockID: String
    }

    public let spaceID: String
    public let objectID: String
    public let blockID: String
    public let text: String
    public let marks: [Mark]

    /// Swift String equality normalizes Unicode. Rendering offsets require the
    /// exact original byte sequence, including niqqud and presentation forms.
    public func matches(blockID: String, currentText: String) -> Bool {
        self.blockID.utf8.elementsEqual(blockID.utf8) && text.utf8.elementsEqual(currentText.utf8)
    }

    /// One existing footnote projection, mapped to original renderer inputs.
    /// Invalid/orphaned notes retain their existing issue path and gain no glyph.
    public static func make(snapshot: PinkhaDocumentExportSnapshot) throws -> [String: Self] {
        try Task.checkCancellation()
        let projection = try PinkhaFootnoteProjection(snapshot: snapshot)
        let blocks = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) })
        var marks: [String: [Mark]] = [:]
        for entry in projection.entries {
            try Task.checkCancellation()
            guard let fragment = entry.fragments.last, let block = blocks[fragment.blockID],
                  let body = entry.bodyBlocks.first, projection.bodyBlockIDs.contains(body.id),
                  let range = Range(fragment.range, in: block.text.text),
                  block.text.text[range].utf8.elementsEqual(fragment.text.utf8),
                  block.text.marks.contains(where: { $0.anchor == entry.anchor && $0.range == fragment.range }) else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            marks[block.id, default: []].append(.init(anchor: entry.anchor, number: entry.number,
                referenceRange: fragment.range, bodyBlockID: body.id))
        }
        var result: [String: Self] = [:]
        for (id, references) in marks {
            try Task.checkCancellation()
            guard let block = blocks[id] else { throw PinkhaDocumentExportError.invalidSnapshot }
            result[id] = .init(spaceID: snapshot.spaceID, objectID: snapshot.objectID,
                blockID: id, text: block.text.text, marks: references)
        }
        return result
    }
}
