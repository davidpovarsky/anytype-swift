import Foundation

/// A temporary view of the ORIGINAL live outline, never a document search index.
/// Matching headings retain their original ancestors and order. Filtering does
/// not change either the outline's saved collapse state or native chapter folds.
public struct PinkhaDocumentOutlineFilter: Sendable, Equatable {
    public let rows: [PinkhaDocumentOutline.Row]
    public let isFiltering: Bool
    public let matchCount: Int
    private let matchedIDs: Set<Data>

    public init(outline: PinkhaDocumentOutline?, query: String, collapsed: Set<String> = []) {
        let query = query.trimmingCharacters(in: .whitespacesAndNewlines)
        let isFiltering = !query.isEmpty
        self.isFiltering = isFiltering
        guard let outline else {
            rows = []; matchCount = 0; matchedIDs = []
            return
        }
        guard isFiltering else {
            rows = outline.visibleRows(collapsed: collapsed)
            matchCount = 0; matchedIDs = []
            return
        }

        var included = [Bool](repeating: false, count: outline.rows.count)
        var ancestors: [Int] = []
        var matches = Set<Data>()
        for (index, row) in outline.rows.enumerated() {
            while let last = ancestors.last, outline.rows[last].depth >= row.depth {
                ancestors.removeLast()
            }
            if let range = row.heading.title.range(of: query,
                    options: [.caseInsensitive, .diacriticInsensitive]), !range.isEmpty {
                included[index] = true
                matches.insert(Data(row.id.utf8))
                // Original headings have at most four levels. This walk is
                // bounded by that original hierarchy, not by document length.
                for ancestor in ancestors { included[ancestor] = true }
            }
            ancestors.append(index)
        }
        rows = outline.rows.enumerated().compactMap { included[$0.offset] ? $0.element : nil }
        matchedIDs = matches
        matchCount = matches.count
    }

    /// IDs are compared byte-for-byte; title matching never rewrites an identity.
    public func isMatch(_ id: String) -> Bool {
        matchedIDs.contains(Data(id.utf8))
    }
}
