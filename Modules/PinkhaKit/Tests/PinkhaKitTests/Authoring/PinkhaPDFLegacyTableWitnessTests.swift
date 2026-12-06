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


    func testFootnoteTableContinuationRetainsEachCanonicalTable() throws {
        let bodyTokens = (0..<70).map { String(format: "BodyCanonical%03d", $0) }
        let noteTokens = (0..<80).map { String(format: "NoteCanonical%03d", $0) }
        let bodyText = bodyTokens.joined(separator: "\n"), noteText = noteTokens.joined(separator: "\n")
        let reference = bodyTokens[5]
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "multi-space", objectID: "multi-object",
            id: XCTUnwrap(UUID(uuidString: "77000000-0000-0000-0000-000000000071")))
        let marked = try PinkhaSemanticText(text: bodyText).capturing(anchor,
            range: (bodyText as NSString).range(of: reference)).after
        let bodyTable = PinkhaAuthoringTable(columnIDs: ["body-left", "body-right"], rows: [
            .init(id: "body-long-row", isHeader: true, cellBlockIDs: ["body-long", nil]),
            .init(id: "body-footer-row", isHeader: false, cellBlockIDs: ["body-footer", nil])
        ])
        let noteTable = PinkhaAuthoringTable(columnIDs: ["note-left", "note-right"], rows: [
            .init(id: "note-long-row", isHeader: false, cellBlockIDs: ["note-long", nil])
        ])
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "multi-space", objectID: "multi-object", title: "",
            localeIdentifier: "he_IL", blocks: [
                try .init(id: "body-table", text: .init(text: ""), children: bodyTable.materializedCellBlockIDs,
                          direction: .leftToRight, table: bodyTable),
                .init(id: "body-long", text: marked, direction: .leftToRight),
                try .init(id: "body-footer", text: .init(text: "BodyCanonicalFooter"), direction: .leftToRight),
                try .init(id: "note-table", text: .init(text: ""), children: noteTable.materializedCellBlockIDs,
                          direction: .leftToRight, footnoteAnchor: anchor, table: noteTable),
                try .init(id: "note-long", text: .init(text: noteText), direction: .leftToRight)
            ])
        let source = snapshot.blocks
        let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: true)
        let witness = try XCTUnwrap(generated.tables)
        XCTAssertEqual(witness.originals.map(\.id), ["body-table", "note-table"])
        for identity in [("body-table", "body-long-row"), ("note-table", "note-long-row")] {
            let fragments = witness.fragments.filter { $0.tableID == identity.0 && $0.rowID == identity.1 }
            XCTAssertGreaterThan(fragments.count, 1, identity.0)
            XCTAssertGreaterThan(Set(fragments.map(\.page)).count, 1, identity.0)
        }
        let data = try PinkhaPDFLegacyStructure.complete(generated.data, tables: witness)
        try PinkhaPDFExport.validateGeneratedStructure(data)
        try save(generated.data, "multiple-footnote-tables-raw.pdf")
        try save(data, "multiple-footnote-tables-completed.pdf")
        XCTAssertTrue(data.starts(with: generated.data))
        XCTAssertEqual(try pixels(generated.data), try pixels(data))
        let pdf = try XCTUnwrap(PDFDocument(data: data)), rawPDF = try XCTUnwrap(PDFDocument(data: generated.data))
        XCTAssertTrue((pdf.string ?? "").utf8.elementsEqual((rawPDF.string ?? "").utf8))
        XCTAssertGreaterThan(pdf.pageCount, 3); XCTAssertLessThan(pdf.pageCount, 14)
        for marker in bodyTokens + noteTokens + ["BodyCanonicalFooter"] {
            let matches = pdf.findString(marker, withOptions: [])
            XCTAssertEqual(matches.count, 1, marker)
            let match = try XCTUnwrap(matches.first), page = try XCTUnwrap(match.pages.first)
            XCTAssertEqual(match.pages.count, 1)
            let bounds = match.bounds(for: page)
            XCTAssertFalse(bounds.isEmpty || bounds.isNull)
            XCTAssertTrue(CGRect(x: 53, y: 59, width: 246, height: 724).contains(bounds), marker)
        }

        let cg = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let catalog = try XCTUnwrap(cg.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var visited: [CGPDFDictionaryRef] = [], tables: [CGPDFDictionaryRef] = []
        var roles: [String] = []
        func children(_ dictionary: CGPDFDictionaryRef) throws -> [CGPDFDictionaryRef] {
            var object: CGPDFObjectRef?
            guard CGPDFDictionaryGetObject(dictionary, "K", &object), let object else { return [] }
            if CGPDFObjectGetType(object) == .integer { return [] }
            if CGPDFObjectGetType(object) == .dictionary {
                var child: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFObjectGetValue(object, .dictionary, &child))
                return [try XCTUnwrap(child)]
            }
            var array: CGPDFArrayRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .array, &array))
            let values = try XCTUnwrap(array)
            return try (0..<CGPDFArrayGetCount(values)).map { index in
                var child: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFArrayGetDictionary(values, index, &child))
                return try XCTUnwrap(child)
            }
        }
        func role(_ dictionary: CGPDFDictionaryRef) throws -> String {
            var value: UnsafePointer<CChar>?
            XCTAssertTrue(CGPDFDictionaryGetName(dictionary, "S", &value))
            return String(cString: try XCTUnwrap(value))
        }
        func walk(_ dictionary: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 12, !visited.contains(where: { $0 == dictionary }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            visited.append(dictionary)
            var actualParent: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFDictionaryGetDictionary(dictionary, "P", &actualParent))
            XCTAssertTrue(actualParent == parent)
            let kind = try role(dictionary); roles.append(kind)
            if kind == "Table" { tables.append(dictionary); XCTAssertEqual(try role(parent), "Document") }
            for child in try children(dictionary) { try walk(child, parent: dictionary, depth: depth + 1) }
        }
        for child in try children(root) { try walk(child, parent: root, depth: 0) }
        XCTAssertEqual(tables.count, 2)
        XCTAssertEqual(roles.filter { $0 == "TR" }.count, 3)
        XCTAssertEqual(roles.filter { $0 == "TH" }.count, 2)
        XCTAssertEqual(roles.filter { $0 == "TD" }.count, 4)
        let expected = [
            [bodyText.replacingOccurrences(of: reference, with: reference + "1") + "\n", "", "BodyCanonicalFooter\n", ""],
            [noteText + "\n", ""]
        ]
        var actualTables: [[String]] = []
        for (tableIndex, table) in tables.enumerated() {
            let rows = try children(table)
            XCTAssertEqual(rows.count, tableIndex == 0 ? 2 : 1)
            var actualCells: [String] = []
            for (rowIndex, row) in rows.enumerated() {
                XCTAssertEqual(try role(row), "TR")
                let cells = try children(row); XCTAssertEqual(cells.count, 2)
                for cell in cells {
                    XCTAssertEqual(try role(cell), tableIndex == 0 && rowIndex == 0 ? "TH" : "TD")
                    var actual = ""
                    for span in try children(cell) {
                        XCTAssertEqual(try role(span), "Span")
                        var text: CGPDFStringRef?
                        XCTAssertTrue(CGPDFDictionaryGetString(span, "ActualText", &text))
                        actual += try XCTUnwrap(CGPDFStringCopyTextString(XCTUnwrap(text)) as String?)
                    }
                    actualCells.append(actual)
                }
            }
            actualTables.append(actualCells)
            XCTAssertEqual(actualCells.count, expected[tableIndex].count)
            for (actual, expectedCell) in zip(actualCells, expected[tableIndex]) {
                XCTAssertTrue(actual.utf8.elementsEqual(expectedCell.utf8))
            }
        }
        var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                if let target = annotation.destination {
                    links.append((page, annotation, target))
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
            }
        }
        XCTAssertEqual(links.count, 2)
        for (page, annotation, target) in links {
            let returns = links.filter { $0.0 === target.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.point) }
            XCTAssertEqual(returns.count, 1)
            let returning = try XCTUnwrap(returns.first)
            XCTAssertTrue(returning.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(returning.2.point))
        }
        XCTAssertEqual(snapshot.blocks.map(\.id), source.map(\.id))
        XCTAssertEqual(snapshot.blocks.map(\.text), source.map(\.text))
        XCTAssertEqual(snapshot.blocks.map(\.table), source.map(\.table))
        XCTAssertEqual(snapshot.blocks.map(\.children), source.map(\.children))
        let record: [String: Any] = ["pages": pdf.pageCount, "roles": roles, "cellActualText": actualTables,
            "fragments": witness.fragments.map { ["table": $0.tableID, "row": $0.rowID, "page": $0.page] as [String: Any] },
            "originalPrefix": data.starts(with: generated.data), "reciprocalLinks": links.count]
        try save(try JSONSerialization.data(withJSONObject: record, options: [.prettyPrinted, .sortedKeys]),
                 "multiple-footnote-tables-structure.json")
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
