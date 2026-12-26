import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf

/// Read-only validation over the export owner's already fenced native snapshot.
/// Never calls a table service, fills a missing cell, or reads a live document.
@MainActor
enum PinkhaNativeTableExportProjection {
    @MainActor
    struct Projection {
        var tables: [String: PinkhaAuthoringTable] = [:]
        var structuralIDs = Set<String>()
        var cellIDs = Set<String>()

        func orderedCellIDs(in tableID: String) -> [String] {
            tables[tableID]?.rows.flatMap { $0.cellBlockIDs.compactMap { $0 } } ?? []
        }

        /// Native row children can retain insertion order after columns move.
        /// Project cells in the ORIGINAL ComputedTable order, retaining every
        /// original block and byte identity. This never changes the source tree.
        func ordered(_ blocks: [Anytype_Model_Block]) throws -> [Anytype_Model_Block] {
            guard !tables.isEmpty else { return blocks }
            guard Set(blocks.map(\.id)).count == blocks.count else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
            let byID = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
            var result: [Anytype_Model_Block] = []
            for block in blocks {
                try Task.checkCancellation()
                if cellIDs.contains(block.id) { continue }
                result.append(block)
                for id in orderedCellIDs(in: block.id) {
                    guard let cell = byID[id], exact(cell.id, id) else {
                        throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                    }
                    result.append(cell)
                }
            }
            guard result.count == blocks.count else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
            return result
        }
    }

    static func build(blocks: [Anytype_Model_Block], container: any InfoContainerProtocol,
                      locale: Locale = .current) throws -> Projection {
        guard blocks.contains(where: { if case .some(.table) = $0.content { return true }; return false }) else {
            return Projection()
        }
        guard Set(blocks.map(\.id)).count == blocks.count else {
            throw PinkhaNativeExportSnapshot.Failure.invalidStructure
        }
        let byID = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
        func source(_ id: String) throws -> Anytype_Model_Block {
            guard let block = byID[id], exact(block.id, id) else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
            return block
        }
        var projection = Projection()
        func includeStructure(_ block: Anytype_Model_Block) throws {
            try requirePlainMetadata(block)
            guard projection.structuralIDs.insert(block.id).inserted else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
        }
        for block in blocks {
            guard case .some(.table(let tableContent)) = block.content else { continue }
            try Task.checkCancellation()
            try requirePlainMetadata(block, allowFootnote: true)
            guard tableContent.unknownFields.data.isEmpty else { throw unsupported("unrecognized table attributes") }
            guard block.childrenIds.count == 2, Set(block.childrenIds).count == 2 else {
                throw unsupported("native table structure")
            }
            var columns: Anytype_Model_Block?
            var rows: Anytype_Model_Block?
            for id in block.childrenIds {
                let child = try source(id)
                guard case .some(.layout(let layout)) = child.content,
                      layout.unknownFields.data.isEmpty else { throw unsupported("native table layout") }
                switch layout.style {
                case .tableColumns:
                    guard columns == nil else { throw unsupported("duplicate table column layout") }
                    columns = child
                case .tableRows:
                    guard rows == nil else { throw unsupported("duplicate table row layout") }
                    rows = child
                default: throw unsupported("native table layout")
                }
                try includeStructure(child)
            }
            guard let columns, let rows, !columns.childrenIds.isEmpty, !rows.childrenIds.isEmpty,
                  Set(columns.childrenIds).count == columns.childrenIds.count,
                  Set(rows.childrenIds).count == rows.childrenIds.count else {
                throw unsupported("empty or ambiguous native table dimensions")
            }
            for id in columns.childrenIds {
                let column = try source(id)
                guard case .some(.tableColumn(let content)) = column.content,
                      content.unknownFields.data.isEmpty, column.childrenIds.isEmpty else {
                    throw unsupported("native table column content")
                }
                try includeStructure(column)
            }
            var projectedRows: [PinkhaAuthoringTable.Row] = []
            for id in rows.childrenIds {
                try Task.checkCancellation()
                let row = try source(id)
                guard case .some(.tableRow(let content)) = row.content,
                      content.unknownFields.data.isEmpty,
                      Set(row.childrenIds).count == row.childrenIds.count else {
                    throw unsupported("native table row content")
                }
                try includeStructure(row)
                var remaining = Set(row.childrenIds.map { Data($0.utf8) })
                var cells: [String?] = []
                for columnID in columns.childrenIds {
                    let cellID = "\(row.id)-\(columnID)"
                    guard let cell = byID[cellID] else {
                        guard !remaining.contains(Data(cellID.utf8)) else {
                            throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                        }
                        cells.append(nil)
                        continue
                    }
                    guard exact(cell.id, cellID),
                          remaining.remove(Data(cellID.utf8)) != nil,
                          projection.cellIDs.insert(cellID).inserted else {
                        throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                    }
                    guard case .some(.text) = cell.content, cell.childrenIds.isEmpty else {
                        throw unsupported("non-text or nested native table cell")
                    }
                    if let marker = cell.fields.fields[PinkhaFootnoteMetadata.key] {
                        if case .nullValue = marker.kind { }
                        else { throw unsupported("a footnote body stored inside one table cell") }
                    }
                    cells.append(cellID)
                }
                guard remaining.isEmpty else {
                    throw unsupported("table row content outside its original columns")
                }
                projectedRows.append(.init(id: row.id, isHeader: content.isHeader, cellBlockIDs: cells))
            }
            // Call the ORIGINAL value projection only after strict checks above;
            // its permissive UI fallbacks must never silently omit export data.
            guard let info = container.get(id: block.id), exact(info.id, block.id),
                  let computed = ComputedTable(blockInformation: info, infoContainer: container),
                  computed.cells.count == projectedRows.count else {
                throw PinkhaNativeExportSnapshot.Failure.invalidStructure
            }
            for (rowIndex, row) in computed.cells.enumerated() {
                guard row.count == columns.childrenIds.count else {
                    throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                }
                for (columnIndex, cell) in row.enumerated() {
                    let expected = projectedRows[rowIndex]
                    guard exact(cell.rowId, expected.id),
                          exact(cell.columnId, columns.childrenIds[columnIndex]),
                          cell.isHeaderRow == expected.isHeader else {
                        throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                    }
                    if let expectedID = expected.cellBlockIDs[columnIndex] {
                        guard let native = cell.blockInformation, exact(native.id, expectedID),
                              case .text = native.content else {
                            throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                        }
                    } else if cell.blockInformation != nil {
                        throw PinkhaNativeExportSnapshot.Failure.invalidStructure
                    }
                }
            }
            projection.tables[block.id] = .init(columnIDs: columns.childrenIds, rows: projectedRows,
                                                 isRightToLeft: computed.isRightToLeft(locale: locale))
        }
        return projection
    }

    private static func requirePlainMetadata(_ block: Anytype_Model_Block,
                                             allowFootnote: Bool = false) throws {
        guard block.unknownFields.data.isEmpty, block.fields.unknownFields.data.isEmpty,
              block.backgroundColor.isEmpty,
              block.fields.fields.keys.allSatisfy({ allowFootnote && $0 == PinkhaFootnoteMetadata.key }) else {
            throw unsupported("unrepresented native table metadata or color")
        }
    }

    private static func unsupported(_ value: String) -> PinkhaNativeExportSnapshot.Failure {
        .unsupportedContent(value)
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}
