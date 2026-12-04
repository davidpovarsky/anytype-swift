#if canImport(PDFKit) && canImport(CoreGraphics)
import Foundation
import CoreGraphics
import PDFKit
import XCTest
@testable import PinkhaKit

final class PinkhaPDFEmptyTableTests: XCTestCase {
    func testEmptyNativeTablesKeepRealGridAndValidTaggedStructure() throws {
        for rowCount in [1, 30] {
            let table = PinkhaAuthoringTable(columnIDs: ["left", "right"], rows: (0..<rowCount).map {
                .init(id: "empty-row-\($0)", isHeader: $0 == 0, cellBlockIDs: [nil, nil])
            })
            let block = try PinkhaAuthoringBlock(id: "empty-table", text: .init(text: ""),
                                                 direction: .rightToLeft, table: table)
            let snapshot = PinkhaDocumentExportSnapshot(spaceID: "empty-table-space",
                objectID: "empty-table-object", title: "", localeIdentifier: "he_IL", blocks: [block])
            _ = try snapshot.validated()
            for legacy in [false, true] {
                let mode = "rows=\(rowCount) legacy=\(legacy)"
                let data: Data
                do {
                    data = try PinkhaPDFExport.data(for: snapshot, legacyTags: legacy)
                } catch {
                    XCTFail("A valid original all-empty table must retain its real grid and valid structure: \(mode), \(error)")
                    continue
                }
                if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
                    let directory = URL(fileURLWithPath: root)
                    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                    try data.write(to: directory.appendingPathComponent("empty-table-\(rowCount)-\(legacy ? "legacy" : "modern").pdf"))
                }
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertEqual(pdf.pageCount, rowCount == 1 ? 1 : 2)
                let visibleText = (pdf.string ?? "").filter { !$0.isWhitespace && !$0.isNumber }
                XCTAssertTrue(visibleText.isEmpty, "No invented cell/source text; only the existing page number is drawn.")
                let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
                let native = try XCTUnwrap(CGPDFDocument(provider))
                let catalog = try XCTUnwrap(native.catalog)
                var structure: CGPDFDictionaryRef?, parents: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &structure))
                let tree = try XCTUnwrap(structure)
                XCTAssertTrue(CGPDFDictionaryGetDictionary(tree, "ParentTree", &parents))
                var nums: CGPDFArrayRef?
                XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(parents), "Nums", &nums))
                let mappings = try XCTUnwrap(nums)
                XCTAssertEqual(CGPDFArrayGetCount(mappings), native.numberOfPages * 2)
                var children: CGPDFObjectRef?
                XCTAssertTrue(CGPDFDictionaryGetObject(tree, "K", &children))
                XCTAssertEqual(try logicalText(try XCTUnwrap(children)), "",
                               "Structure must not substitute invented text for the original empty cells.")
                for index in 0..<native.numberOfPages {
                    let page = try XCTUnwrap(native.page(at: index + 1))
                    let dictionary = try XCTUnwrap(page.dictionary)
                    var key = CGPDFInteger(-1), mapKey = CGPDFInteger(-1), row: CGPDFArrayRef?
                    XCTAssertTrue(CGPDFDictionaryGetInteger(dictionary, "StructParents", &key))
                    XCTAssertTrue(CGPDFArrayGetInteger(mappings, index * 2, &mapKey))
                    XCTAssertEqual(key, mapKey)
                    XCTAssertTrue(CGPDFArrayGetArray(mappings, index * 2 + 1, &row))
                    let entries = try XCTUnwrap(row)
                    XCTAssertGreaterThan(CGPDFArrayGetCount(entries), 0)
                    for mcid in 0..<CGPDFArrayGetCount(entries) {
                        var object: CGPDFObjectRef?
                        XCTAssertTrue(CGPDFArrayGetObject(entries, mcid, &object))
                        if CGPDFObjectGetType(try XCTUnwrap(object)) == .null { continue }
                        var entry: CGPDFDictionaryRef?, owner: CGPDFDictionaryRef?, value = CGPDFInteger(-1)
                        XCTAssertTrue(CGPDFArrayGetDictionary(entries, mcid, &entry))
                        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(entry), "Pg", &owner))
                        XCTAssertEqual(owner, dictionary)
                        XCTAssertTrue(CGPDFDictionaryGetInteger(try XCTUnwrap(entry), "K", &value))
                        XCTAssertEqual(value, mcid)
                    }
                    // Verify genuine vector painting inside actual marked content,
                    // not an empty text span added merely to satisfy a dictionary gate.
                    XCTAssertGreaterThan(try markedGridPaints(page), 0)
                }
                XCTAssertEqual(snapshot.blocks.count, 1)
                XCTAssertTrue(snapshot.blocks[0].children.isEmpty)
                XCTAssertTrue(snapshot.blocks[0].text.text.isEmpty)
                XCTAssertEqual(snapshot.blocks[0].table, table)
                XCTAssertTrue(table.rows.allSatisfy { $0.cellBlockIDs.allSatisfy { $0 == nil } })
                print("PDF_EMPTY_NATIVE_TABLE \(mode) pages=\(pdf.pageCount) sourceCells=0 realMarkedGrid=true")
            }
        }
    }

    private final class PaintWitness {
        var depth = 0
        var paints = 0
        var invalid = false
    }

    private func markedGridPaints(_ page: CGPDFPage) throws -> Int {
        let operators = try XCTUnwrap(CGPDFOperatorTableCreate())
        defer { CGPDFOperatorTableRelease(operators) }
        let witness = PaintWitness()
        CGPDFOperatorTableSetCallback(operators, "BDC") { _, info in
            guard let info else { return }
            Unmanaged<PaintWitness>.fromOpaque(info).takeUnretainedValue().depth += 1
        }
        CGPDFOperatorTableSetCallback(operators, "EMC") { _, info in
            guard let info else { return }
            let state = Unmanaged<PaintWitness>.fromOpaque(info).takeUnretainedValue()
            state.depth -= 1
            if state.depth < 0 { state.invalid = true }
        }
        for name in ["S", "s", "f", "f*", "B", "B*", "b", "b*"] {
            name.withCString { pointer in
                CGPDFOperatorTableSetCallback(operators, pointer) { _, info in
                    guard let info else { return }
                    let state = Unmanaged<PaintWitness>.fromOpaque(info).takeUnretainedValue()
                    if state.depth > 0 { state.paints += 1 }
                }
            }
        }
        let stream = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(stream) }
        let scanner = CGPDFScannerCreate(stream, operators, Unmanaged.passUnretained(witness).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        XCTAssertTrue(CGPDFScannerScan(scanner))
        XCTAssertFalse(witness.invalid)
        XCTAssertEqual(witness.depth, 0)
        return witness.paints
    }

    private func logicalText(_ object: CGPDFObjectRef, depth: Int = 0) throws -> String {
        guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
        switch CGPDFObjectGetType(object) {
        case .dictionary:
            var value: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .dictionary, &value))
            let dictionary = try XCTUnwrap(value)
            var actual: CGPDFStringRef?
            if CGPDFDictionaryGetString(dictionary, "ActualText", &actual) {
                return try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
            }
            var child: CGPDFObjectRef?
            if CGPDFDictionaryGetObject(dictionary, "K", &child) {
                return try logicalText(try XCTUnwrap(child), depth: depth + 1)
            }
            return ""
        case .array:
            var value: CGPDFArrayRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .array, &value))
            let array = try XCTUnwrap(value)
            var result = ""
            for index in 0..<CGPDFArrayGetCount(array) {
                var child: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(array, index, &child))
                result += try logicalText(try XCTUnwrap(child), depth: depth + 1)
            }
            return result
        default: return ""
        }
    }
}
#endif
