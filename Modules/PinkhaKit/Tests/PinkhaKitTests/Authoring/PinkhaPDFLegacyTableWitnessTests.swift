#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(CoreText)
import Foundation
import CoreGraphics
import CoreText
import CryptoKit
import PDFKit
import XCTest
@testable import PinkhaKit

final class PinkhaPDFLegacyTableWitnessTests: XCTestCase {
    func testWriterWitnessKeepsEveryOriginalByteAndRejectsIdentityCorruption() throws {
        let generated = try PinkhaPDFExport.generatedData(for: snapshot(long: true), legacyTags: true)
        let witness = try XCTUnwrap(generated.tables)
        try save(generated.data, "genuine-balanced-writer-raw.pdf")
        let record: [String: Any] = ["fragments": witness.fragments.map { row in
            ["page": row.page, "table": row.tableID, "row": row.rowID, "header": row.header,
             "columns": row.columnIDs, "cells": row.cells.map { cell in
                ["id": cell.sourceID ?? "", "range": [cell.range.lowerBound, cell.range.upperBound],
                 "source": cell.original ?? ""] as [String: Any]
             }] as [String: Any]
        }, "items": witness.items.map { String(describing: $0) }]
        try save(try JSONSerialization.data(withJSONObject: record, options: [.prettyPrinted, .sortedKeys]),
                 "genuine-balanced-writer-witness.json")
        XCTAssertGreaterThan(witness.fragments.count, 2)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data),
                             "Unwitnessed balanced table input must not enter the old flat allowlist.")
        let completed = try PinkhaPDFLegacyStructure.complete(generated.data, tables: witness)
        try save(completed, "genuine-balanced-writer-completed.pdf")
        XCTAssertTrue(completed.starts(with: generated.data))
        XCTAssertEqual(try pixels(generated.data), try pixels(completed))
        XCTAssertEqual(PDFDocument(data: generated.data)?.string, PDFDocument(data: completed)?.string)

        var wrongColumn = witness
        let spanIndex = try XCTUnwrap(wrongColumn.items.firstIndex {
            if case .span(_, _, .some, .some(0)) = $0 { return true }; return false
        })
        if case .span(let page, let text, let fragment, _) = wrongColumn.items[spanIndex] {
            wrongColumn.items[spanIndex] = .span(page: page, actual: text, fragment: fragment, column: 1)
        }
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: wrongColumn))

        var missing = witness
        missing.items.remove(at: spanIndex)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: missing))
        var extra = witness
        extra.items.insert(extra.items[spanIndex], at: spanIndex)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: extra))

        var reordered = witness
        let later = try XCTUnwrap(reordered.items.indices.dropFirst(spanIndex + 1).first {
            if case .span(_, _, .some, .some) = reordered.items[$0] { return true }; return false
        })
        reordered.items.swapAt(spanIndex, later)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: reordered))

        var duplicate = witness
        let old = try XCTUnwrap(witness.fragments.last)
        duplicate.fragments.append(old); duplicate.items.append(.row(duplicate.fragments.count - 1))
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: duplicate))

        var wrongHeader = witness
        let first = witness.fragments[0]
        wrongHeader.fragments[0] = .init(page: first.page, tableID: first.tableID, rowID: first.rowID,
            header: !first.header, columnIDs: first.columnIDs, cells: first.cells)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: wrongHeader))
        var wrongIdentity = witness
        wrongIdentity.fragments[0] = .init(page: first.page, tableID: first.tableID, rowID: "different-original-row",
            header: first.header, columnIDs: first.columnIDs, cells: first.cells)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: wrongIdentity))
        var wrongOrder = witness
        wrongOrder.fragments[0] = .init(page: first.page, tableID: first.tableID, rowID: first.rowID,
            header: first.header, columnIDs: Array(first.columnIDs.reversed()), cells: first.cells)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: wrongOrder))

        var rawChanged = generated.data; rawChanged.append(10)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(rawChanged, tables: witness),
                             "The captured file digest rejects even a harmless byte change; streams cannot be substituted.")
        var badDigest = witness; badDigest.rawDigest = Data()
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: badDigest))
    }

    func testBalancedNativeScaffoldRejectsPaintBeforeNullParentEntries() throws {
        let original = try PinkhaPDFExport.generatedData(for: snapshot(long: false), legacyTags: true)
        let originalWitness = try XCTUnwrap(original.tables)
        XCTAssertEqual(originalWitness.fragments.count, 1)
        // Deliberately adversarial native helper grammar, separate from the
        // genuine Writer product fixture: both variants use the same original
        // captured source/cell witness. Only the marked empty scaffold paint changes.
        for painted in [false, true] {
            let raw = try nativeScaffold(originalWitness, paintInsideEmptyCell: painted)
            try save(raw, "native-scaffold-paint-\(painted).pdf")
            var witness = originalWitness
            witness.rawDigest = Data(SHA256.hash(data: raw))
            if painted {
                XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(raw, tables: witness))
            } else {
                let completed = try PinkhaPDFLegacyStructure.complete(raw, tables: witness)
                XCTAssertTrue(completed.starts(with: raw))
                XCTAssertEqual(try pixels(raw), try pixels(completed))
            }
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(raw),
                                 "No table input enters the unchanged default flat path.")
        }
    }


    func testCanonicalUnicodeAliasesCannotReplaceExactWriterEvidence() throws {
        let source = "ByteExact a\u{0301}\u{0323} original"
        let alias = "ByteExact a\u{0323}\u{0301} original"
        XCTAssertEqual(source, alias, "This fixture deliberately exercises Swift canonical equality.")
        XCTAssertEqual(source.utf16.count, alias.utf16.count)
        XCTAssertFalse(source.utf8.elementsEqual(alias.utf8))
        let tableID = "tablé", rowID = "rangée", columnID = "gauchè", cellID = "cellé"
        let table = PinkhaAuthoringTable(columnIDs: [columnID, "right"], rows: [
            .init(id: rowID, isHeader: true, cellBlockIDs: [cellID, "right-cell"])
        ])
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "exact-space", objectID: "exact-object", title: "",
            localeIdentifier: "he_IL", blocks: [
                try .init(id: tableID, text: .init(text: ""), children: table.materializedCellBlockIDs, table: table),
                try .init(id: cellID, text: .init(text: source), direction: .leftToRight),
                try .init(id: "right-cell", text: .init(text: "ExactRight"), direction: .leftToRight)
            ])
        let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: true)
        let original = try XCTUnwrap(generated.tables)
        try save(generated.data, "exact-unicode-writer-raw.pdf")
        let completed = try PinkhaPDFLegacyStructure.complete(generated.data, tables: original)
        XCTAssertTrue(completed.starts(with: generated.data))
        try save(completed, "exact-unicode-writer-completed.pdf")
        let first = try XCTUnwrap(original.fragments.first)
        XCTAssertEqual(original.fragments.count, 1)

        var wrongActual = original
        let itemIndex = try XCTUnwrap(wrongActual.items.firstIndex {
            if case .span(_, _, .some(0), .some(0)) = $0 { return true }; return false
        })
        if case .span(let page, let actual, let fragment, let column) = wrongActual.items[itemIndex] {
            XCTAssertEqual(actual, source + "\n")
            XCTAssertTrue(actual.utf8.elementsEqual((source + "\n").utf8))
            wrongActual.items[itemIndex] = .span(page: page, actual: alias + "\n", fragment: fragment, column: column)
        }
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: wrongActual), "actual UTF8")

        var changedCells = first.cells
        changedCells[0] = .init(sourceID: first.cells[0].sourceID, original: alias + "\n", range: first.cells[0].range)
        var changedIDCells = first.cells
        changedIDCells[0] = .init(sourceID: cellID.decomposedStringWithCanonicalMapping,
            original: first.cells[0].original, range: first.cells[0].range)
        let replacements: [(String, PinkhaPDFLegacyStructure.TableWitness.Fragment)] = [
            ("cell source UTF8", .init(page: first.page, tableID: first.tableID, rowID: first.rowID, header: first.header,
                                      columnIDs: first.columnIDs, cells: changedCells)),
            ("table identity UTF8", .init(page: first.page, tableID: tableID.decomposedStringWithCanonicalMapping,
                                         rowID: first.rowID, header: first.header, columnIDs: first.columnIDs, cells: first.cells)),
            ("row identity UTF8", .init(page: first.page, tableID: first.tableID,
                                       rowID: rowID.decomposedStringWithCanonicalMapping, header: first.header,
                                       columnIDs: first.columnIDs, cells: first.cells)),
            ("column identity UTF8", .init(page: first.page, tableID: first.tableID, rowID: first.rowID, header: first.header,
                                          columnIDs: [columnID.decomposedStringWithCanonicalMapping, "right"], cells: first.cells)),
            ("cell identity UTF8", .init(page: first.page, tableID: first.tableID, rowID: first.rowID, header: first.header,
                                        columnIDs: first.columnIDs, cells: changedIDCells))
        ]
        for (name, replacement) in replacements {
            var changed = original; changed.fragments[0] = replacement
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(generated.data, tables: changed), name)
        }
    }

    private func snapshot(long: Bool) throws -> PinkhaDocumentExportSnapshot {
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"], rows: [
            .init(id: "original-row", isHeader: true, cellBlockIDs: ["original-left", "original-right"])
        ])
        let left = long ? (0..<80).map { String(format: "WitnessLeft%03d", $0) }.joined(separator: "\n") : "WitnessLeft"
        let right = long ? (0..<45).map { String(format: "WitnessRight%03d", $0) }.joined(separator: "\n") : "WitnessRight"
        return PinkhaDocumentExportSnapshot(spaceID: "witness-space", objectID: "witness-object", title: "",
            localeIdentifier: "he_IL", blocks: [
                try .init(id: "original-table", text: .init(text: ""), children: table.materializedCellBlockIDs, table: table),
                try .init(id: "original-left", text: .init(text: left), direction: .leftToRight),
                try .init(id: "original-right", text: .init(text: right), direction: .leftToRight)
            ])
    }

    private func nativeScaffold(_ witness: PinkhaPDFLegacyStructure.TableWitness,
                                paintInsideEmptyCell: Bool) throws -> Data {
        let data = NSMutableData(), consumer = try XCTUnwrap(CGDataConsumer(data: data as CFMutableData))
        var page = CGRect(x: 0, y: 0, width: 595.28, height: 841.89)
        let context = try XCTUnwrap(CGContext(consumer: consumer, mediaBox: &page, nil))
        context.beginPDFPage(nil)
        var y: CGFloat = 700
        for item in witness.items {
            switch item {
            case .row(let index):
                let row = witness.fragments[index]
                XCTAssertEqual(row.page, 1)
                CGPDFContextBeginTag(context, .table, [:] as CFDictionary)
                CGPDFContextBeginTag(context, .tableRow, [:] as CFDictionary)
                for column in row.cells.indices {
                    CGPDFContextBeginTag(context, row.header ? .tableHeaderCell : .tableDataCell, [:] as CFDictionary)
                    if paintInsideEmptyCell && column == 0 {
                        context.setFillColor(CGColor(gray: 0, alpha: 1))
                        context.fill(CGRect(x: 30, y: 30, width: 10, height: 10))
                    }
                    CGPDFContextEndTag(context)
                }
                CGPDFContextEndTag(context); CGPDFContextEndTag(context)
            case .span(let number, let actual, _, _):
                XCTAssertEqual(number, 1)
                CGPDFContextBeginTag(context, .span, [CGPDFTagProperty.actualText.rawValue: actual] as CFDictionary)
                let font = CTFontCreateWithName("Helvetica" as CFString, 12, nil)
                let line = CTLineCreateWithAttributedString(NSAttributedString(string: actual,
                    attributes: [.init(kCTFontAttributeName as String): font]))
                context.textPosition = CGPoint(x: 60, y: y)
                CTLineDraw(line, context)
                CGPDFContextEndTag(context); y -= 20
            case .figure: XCTFail("This focused native negative grammar has no image.")
            }
        }
        context.endPDFPage(); context.closePDF()
        return data as Data
    }

    private func pixels(_ data: Data) throws -> [Data] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData)), pdf = try XCTUnwrap(CGPDFDocument(provider))
        return try (1...pdf.numberOfPages).map { number in
            let page = try XCTUnwrap(pdf.page(at: number)), box = page.getBoxRect(.mediaBox)
            let width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bytes = Data(count: width * height * 4)
            try bytes.withUnsafeMutableBytes { buffer in
                let context = try XCTUnwrap(CGContext(data: buffer.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1)); context.fill(box); context.drawPDFPage(page)
            }
            return bytes
        }
    }

    private func save(_ data: Data, _ name: String) throws {
        guard let path = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let root = URL(fileURLWithPath: path)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try data.write(to: root.appendingPathComponent(name))
    }
}
#endif
