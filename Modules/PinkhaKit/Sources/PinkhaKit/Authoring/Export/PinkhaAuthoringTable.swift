import Foundation

/// A read-only matrix of the ORIGINAL native table. Cells refer to the existing
/// text blocks in the same export snapshot; absent cells have no invented ID.
/// This projection is never Codable and is never a second document store.
public struct PinkhaAuthoringTable: Sendable, Equatable {
    public struct Row: Sendable, Equatable {
        public let id: String
        public let isHeader: Bool
        public let cellBlockIDs: [String?]

        public init(id: String, isHeader: Bool, cellBlockIDs: [String?]) {
            self.id = id
            self.isHeader = isHeader
            self.cellBlockIDs = cellBlockIDs
        }
    }

    /// Preserve the original column order independently of each cell's bidi text.
    public let columnIDs: [String]
    public let rows: [Row]
    /// The first column is painted on the right. `columnIDs` and `rows` keep the stored order.
    public let isRightToLeft: Bool

    public init(columnIDs: [String], rows: [Row], isRightToLeft: Bool = false) {
        self.columnIDs = columnIDs
        self.rows = rows
        self.isRightToLeft = isRightToLeft
    }

    var materializedCellBlockIDs: [String] {
        rows.flatMap { $0.cellBlockIDs.compactMap { $0 } }
    }

    /// Called after the existing snapshot's block/range/anchor validation.
    /// The original cells remain visible to semantic/footnote resolution. The
    /// exporters skip their standalone paragraphs and render them in this grid.
    static func validate(in blocks: [PinkhaAuthoringBlock]) throws {
        let tables = blocks.enumerated().filter { $0.element.table != nil }
        guard !tables.isEmpty else { return }
        var byID: [String: PinkhaAuthoringBlock] = [:]
        for block in blocks {
            guard byID.updateValue(block, forKey: block.id) == nil else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
        }
        var metadataIDs = Set(blocks.map(\.id))
        var cellOwners: [String: String] = [:]
        for (index, block) in tables {
            try Task.checkCancellation()
            guard let table = block.table, !table.columnIDs.isEmpty, !table.rows.isEmpty,
                  table.columnIDs.allSatisfy({ !$0.isEmpty }),
                  Set(table.columnIDs).count == table.columnIDs.count,
                  block.text.text.isEmpty, block.text.marks.isEmpty,
                  block.inlineStyles.isEmpty, block.textColor == nil, block.style == .paragraph else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            for id in table.columnIDs {
                guard metadataIDs.insert(id).inserted else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
            }
            for row in table.rows {
                guard !row.id.isEmpty, metadataIDs.insert(row.id).inserted,
                      row.cellBlockIDs.count == table.columnIDs.count else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
            }
            let cells = table.materializedCellBlockIDs
            guard cells.count == block.children.count,
                  zip(cells, block.children).allSatisfy({ exact($0, $1) }),
                  cells.count <= blocks.count - index - 1 else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            for (offset, id) in cells.enumerated() {
                try Task.checkCancellation()
                guard !id.isEmpty, let cell = byID[id], exact(cell.id, id),
                      exact(blocks[index + offset + 1].id, id),
                      cell.table == nil, cell.children.isEmpty,
                      cell.footnoteAnchor == nil, cell.style != .divider,
                      cellOwners.updateValue(block.id, forKey: id) == nil else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
            }
        }
        // A table cell has exactly one native projected parent. A second parent
        // would make note ownership or standalone rendering ambiguous.
        for block in blocks {
            for child in block.children {
                if let owner = cellOwners[child], !exact(owner, block.id) {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
            }
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}
