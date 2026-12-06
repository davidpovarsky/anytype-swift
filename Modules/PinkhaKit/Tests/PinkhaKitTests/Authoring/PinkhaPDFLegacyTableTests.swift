#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(CoreText) && canImport(ImageIO)
import Foundation
import CoreGraphics
import CoreText
import CryptoKit
import ImageIO
import PDFKit
import XCTest
@testable import PinkhaKit

/// Genuine original Writer output, including one logical row continued over pages.
/// The retained baseline records complete paint/copy/annotation signatures before
/// legacy structure is changed. General mixed-copy and RGB gates stay separate.
final class PinkhaPDFLegacyTableTests: XCTestCase {
    func testLegacyTablesOwnEveryOriginalCellAcrossPages() throws {
        for fixture in try fixtures() {
            let original = fixture.snapshot.blocks
            let data = try PinkhaPDFExport.data(for: fixture.snapshot, legacyTags: true)
            try save(data, fixture.name + ".pdf")
            let graph = try inspect(data)
            try save(try JSONSerialization.data(withJSONObject: graph.record, options: [.prettyPrinted, .sortedKeys]),
                     fixture.name + "-structure.json")
            let fidelity = try signature(data, physicalActualText: graph.physicalActualText)
            try save(try JSONSerialization.data(withJSONObject: fidelity, options: [.prettyPrinted, .sortedKeys]),
                     fixture.name + "-fidelity.json")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThanOrEqual(pdf.pageCount, fixture.minimumPages)
            XCTAssertLessThan(pdf.pageCount, 14)
            XCTAssertEqual(graph.tables.count, 1, fixture.name)
            XCTAssertEqual(graph.rows.count, fixture.expectedCells.count, fixture.name)
            XCTAssertEqual(graph.cells.map(\.count), fixture.expectedCells.map(\.count), fixture.name)
            XCTAssertEqual(graph.cells.map { $0.map(\.actual) }, fixture.expectedCells, fixture.name)
            XCTAssertEqual(graph.cells.map { $0.map(\.role) }, fixture.expectedCells.enumerated().map {
                Array(repeating: $0.offset == 0 ? "TH" : "TD", count: $0.element.count)
            }, fixture.name)
            XCTAssertTrue(graph.parentsValid, fixture.name)
            XCTAssertTrue(graph.parentTreeValid, fixture.name)
            XCTAssertEqual(graph.figures, fixture.figures, fixture.name)
            if fixture.minimumPages > 1 {
                XCTAssertGreaterThan(graph.rows.last?.pages.count ?? 0, 1,
                                     "All physical continuations retain one original logical row.")
            }
            for marker in fixture.markers {
                let matches = pdf.findString(marker, withOptions: [])
                XCTAssertEqual(matches.count, 1, marker)
                if let match = matches.first, let page = match.pages.first {
                    let box = match.bounds(for: page)
                    XCTAssertGreaterThan(box.width, 0); XCTAssertGreaterThan(box.height, 0)
                    XCTAssertGreaterThanOrEqual(box.minX, 53); XCTAssertLessThanOrEqual(box.maxX, 543)
                    XCTAssertGreaterThanOrEqual(box.minY, 59); XCTAssertLessThanOrEqual(box.maxY, 783)
                }
            }
            var reciprocal: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                for annotation in page.annotations {
                    if let destination = annotation.destination { reciprocal.append((page, annotation, destination)) }
                }
            }
            XCTAssertEqual(reciprocal.count, fixture.noteCount * 2)
            for (page, annotation, destination) in reciprocal {
                XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                let returns = reciprocal.filter {
                    $0.0 === destination.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                }
                XCTAssertEqual(returns.count, 1)
                XCTAssertTrue(returns.first?.2.page === page)
            }
            XCTAssertEqual(fixture.snapshot.blocks.map(\.id), original.map(\.id))
            XCTAssertEqual(fixture.snapshot.blocks.map(\.text), original.map(\.text))
            XCTAssertEqual(fixture.snapshot.blocks.map(\.children), original.map(\.children))
            XCTAssertEqual(fixture.snapshot.blocks.map(\.inlineStyles), original.map(\.inlineStyles))
            XCTAssertEqual(fixture.snapshot.blocks.map(\.table), original.map(\.table))
            XCTAssertEqual(fixture.snapshot.blocks.map(\.image), original.map(\.image))
            print("LEGACY_TABLE_PRODUCT \(fixture.name) pages=\(pdf.pageCount) tables=\(graph.tables.count) logicalRows=\(graph.rows.count) unusedEmptyMCIDs=\(graph.emptyMCIDs)")
        }
    }

    private struct Fixture {
        let name: String
        let snapshot: PinkhaDocumentExportSnapshot
        let expectedCells: [[String]]
        let minimumPages: Int
        let figures: [String]
        let markers: [String]
        let noteCount: Int
    }

    private func fixtures() throws -> [Fixture] {
        let leftTokens = (0..<70).map { String(format: "LegacyLeft%03d", $0) }
        let rightTokens = (0..<45).map { String(format: "LegacyRight%03d", $0) }
        let left = (["מָקוֹר שְׂמָאלִי"] + leftTokens + ["LegacyLeftEnd e\u{301}"]).joined(separator: "\n")
        let right = (["מָקוֹר יְמָנִי"] + rightTokens + ["LegacyRightEnd"]).joined(separator: "\n")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "legacy-table-space", objectID: "legacy-table-object",
            id: XCTUnwrap(UUID(uuidString: "77000000-0000-0000-0000-000000000001")))
        let reference = leftTokens[40]
        let marked = try PinkhaSemanticText(text: left).capturing(anchor, range: (left as NSString).range(of: reference)).after
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right", "empty", "missing"], rows: [
            .init(id: "source-header-row", isHeader: true, cellBlockIDs: ["header-left", "header-right", nil, nil]),
            .init(id: "source-long-row", isHeader: false, cellBlockIDs: ["left-cell", "right-cell", "empty-cell", nil])
        ])
        let png = try image()
        let blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "before", text: .init(text: "LegacyBefore"), direction: .leftToRight),
            try .init(id: "image", text: .init(text: ""), direction: .leftToRight, image: png),
            try .init(id: "table", text: .init(text: ""), children: table.materializedCellBlockIDs,
                      direction: .rightToLeft, table: table),
            try .init(id: "header-left", text: .init(text: "LegacyHeaderLeft"), direction: .leftToRight),
            try .init(id: "header-right", text: .init(text: "LegacyHeaderRight"), direction: .leftToRight),
            .init(id: "left-cell", text: marked, direction: .leftToRight),
            try .init(id: "right-cell", text: .init(text: right), direction: .leftToRight),
            try .init(id: "empty-cell", text: .init(text: ""), direction: .rightToLeft),
            try .init(id: "after", text: .init(text: "LegacyAfter"), direction: .leftToRight),
            try .init(id: "note", text: .init(text: "LegacyNote מָקוֹר"), direction: .leftToRight, footnoteAnchor: anchor)
        ]
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "legacy-table-space", objectID: "legacy-table-object",
            title: "", localeIdentifier: "he_IL", blocks: blocks)
        _ = try snapshot.validated(supportsImages: true)
        let emptyTable = PinkhaAuthoringTable(columnIDs: ["a", "b"], rows: [
            .init(id: "nil-header", isHeader: true, cellBlockIDs: [nil, nil]),
            .init(id: "mixed-empty-row", isHeader: false, cellBlockIDs: ["materialized-empty", nil])
        ])
        let empty = PinkhaDocumentExportSnapshot(spaceID: "empty-space", objectID: "empty-object",
            title: "", localeIdentifier: "he_IL", blocks: [
                try .init(id: "empty-table", text: .init(text: ""), children: emptyTable.materializedCellBlockIDs,
                          direction: .rightToLeft, table: emptyTable),
                try .init(id: "materialized-empty", text: .init(text: ""), direction: .rightToLeft)
            ])
        _ = try empty.validated(supportsImages: true)
        return [
            .init(name: "legacy-paged-original", snapshot: snapshot,
                  expectedCells: [["LegacyHeaderLeft\n", "LegacyHeaderRight\n", "", ""],
                                  [left.replacingOccurrences(of: reference, with: reference + "1") + "\n", right + "\n", "\n", ""]],
                  minimumPages: 3, figures: [png.fileName],
                  markers: ["LegacyBefore", "LegacyAfter", "LegacyHeaderLeft", "LegacyHeaderRight", "LegacyNote"] +
                    leftTokens + rightTokens + ["LegacyLeftEnd", "LegacyRightEnd"], noteCount: 1),
            .init(name: "legacy-empty-original", snapshot: empty, expectedCells: [["", ""], ["\n", ""]],
                  minimumPages: 1, figures: [], markers: [], noteCount: 0)
        ]
    }

    private func image() throws -> PinkhaAuthoringImage {
        let context = try XCTUnwrap(CGContext(data: nil, width: 40, height: 20, bitsPerComponent: 8,
            bytesPerRow: 160, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(red: 0.8, green: 0.1, blue: 0.2, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 40, height: 20))
        let image = try XCTUnwrap(context.makeImage())
        let data = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(data, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return try PinkhaAuthoringImage(nativeObjectID: "original-native-image", fileName: "original-table-neighbor.png", data: data as Data)
    }

    private struct Node {
        let dictionary: CGPDFDictionaryRef
        let role: String
        let parent: CGPDFDictionaryRef
        let children: [CGPDFDictionaryRef]
        let actual: String
        let page: Int?
        let mcid: Int?
    }
    private struct Cell { let role: String; let actual: String }
    private struct Row { let pages: Set<Int> }
    private struct Graph {
        let tables: [CGPDFDictionaryRef]
        let rows: [Row]
        let cells: [[Cell]]
        let parentsValid: Bool
        let parentTreeValid: Bool
        let figures: [String]
        let physicalActualText: [String]
        let emptyMCIDs: Int
        let record: [String: Any]
    }

    private func inspect(_ data: Data) throws -> Graph {
        let document = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [Node] = [], visited: [CGPDFDictionaryRef] = [], valid = true
        func references(_ dictionary: CGPDFDictionaryRef) throws -> [CGPDFDictionaryRef] {
            var object: CGPDFObjectRef?
            guard CGPDFDictionaryGetObject(dictionary, "K", &object), let object else { return [] }
            if CGPDFObjectGetType(object) == .integer { return [] }
            if CGPDFObjectGetType(object) == .dictionary {
                var child: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &child), let child else { throw PinkhaDocumentExportError.exportFailed }
                return [child]
            }
            var array: CGPDFArrayRef?
            guard CGPDFObjectGetValue(object, .array, &array), let array else { throw PinkhaDocumentExportError.exportFailed }
            return try (0..<CGPDFArrayGetCount(array)).map { index in
                var child: CGPDFDictionaryRef?
                guard CGPDFArrayGetDictionary(array, index, &child), let child else { throw PinkhaDocumentExportError.exportFailed }
                return child
            }
        }
        func text(_ dictionary: CGPDFDictionaryRef, _ key: String) -> String? {
            var value: CGPDFStringRef?
            guard CGPDFDictionaryGetString(dictionary, key, &value), let value else { return nil }
            return CGPDFStringCopyTextString(value) as String?
        }
        func walk(_ dictionary: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 12, !visited.contains(where: { $0 == dictionary }) else { throw PinkhaDocumentExportError.exportFailed }
            visited.append(dictionary)
            var name: UnsafePointer<CChar>?, actualParent: CGPDFDictionaryRef?, pg: CGPDFDictionaryRef?, id = CGPDFInteger(-1)
            guard CGPDFDictionaryGetName(dictionary, "S", &name), let name else { throw PinkhaDocumentExportError.exportFailed }
            let role = String(cString: name), children = try references(dictionary)
            valid = valid && CGPDFDictionaryGetDictionary(dictionary, "P", &actualParent) && actualParent == parent
            _ = CGPDFDictionaryGetDictionary(dictionary, "Pg", &pg)
            let page = (1...document.numberOfPages).first { document.page(at: $0)?.dictionary == pg }
            let hasID = CGPDFDictionaryGetInteger(dictionary, "K", &id)
            nodes.append(.init(dictionary: dictionary, role: role, parent: parent, children: children,
                actual: text(dictionary, role == "Figure" ? "Alt" : "ActualText") ?? "", page: page, mcid: hasID ? Int(id) : nil))
            for child in children { try walk(child, parent: dictionary, depth: depth + 1) }
        }
        for child in try references(root) { try walk(child, parent: root, depth: 0) }
        func node(_ dictionary: CGPDFDictionaryRef) -> Node? { nodes.first { $0.dictionary == dictionary } }
        let tables = nodes.filter { $0.role == "Table" }
        let rowNodes = tables.flatMap(\.children).compactMap(node)
        let rows = rowNodes.map { row in
            Row(pages: Set(row.children.compactMap(node).flatMap(\.children).compactMap(node).compactMap(\.page)))
        }
        let cells = rowNodes.map { row in row.children.compactMap(node).map { cell in
            Cell(role: cell.role, actual: cell.children.compactMap(node).map(\.actual).joined())
        }}
        for table in tables {
            valid = valid && node(table.parent)?.role == "Document" && table.children.allSatisfy { node($0)?.role == "TR" }
        }
        for row in rowNodes {
            valid = valid && row.children.allSatisfy { ["TH", "TD"].contains(node($0)?.role ?? "") }
            for cell in row.children.compactMap(node) {
                valid = valid && cell.children.allSatisfy { node($0)?.role == "Span" }
            }
        }
        let leaves = nodes.filter { $0.role == "Span" || $0.role == "Figure" }
        var parentTree: CGPDFDictionaryRef?, nums: CGPDFArrayRef?
        var treeValid = CGPDFDictionaryGetDictionary(root, "ParentTree", &parentTree)
        var physical: [String] = [], mapped: [CGPDFDictionaryRef] = [], emptyCount = 0
        if let parentTree, CGPDFDictionaryGetArray(parentTree, "Nums", &nums), let nums,
           CGPDFArrayGetCount(nums) == 2 * document.numberOfPages {
            for index in 0..<document.numberOfPages {
                let page = try XCTUnwrap(document.page(at: index + 1))
                var pageKey = CGPDFInteger(-1), numberKey = CGPDFInteger(-2), entries: CGPDFArrayRef?
                let pageDictionary = try XCTUnwrap(page.dictionary)
                treeValid = treeValid && CGPDFDictionaryGetInteger(pageDictionary, "StructParents", &pageKey) &&
                    CGPDFArrayGetInteger(nums, 2 * index, &numberKey) && pageKey == numberKey
                guard CGPDFArrayGetArray(nums, 2 * index + 1, &entries), let entries else { treeValid = false; continue }
                let content = try contentIDs(page)
                var map: [Int: Node] = [:]
                for id in 0..<CGPDFArrayGetCount(entries) {
                    var object: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(entries, id, &object), let object else { treeValid = false; continue }
                    if CGPDFObjectGetType(object) == .null { continue }
                    var element: CGPDFDictionaryRef?
                    guard CGPDFObjectGetValue(object, .dictionary, &element), let element, let leaf = node(element) else {
                        treeValid = false; continue
                    }
                    let unique = !mapped.contains(where: { $0 == element })
                    mapped.append(element)
                    treeValid = treeValid && ["Span", "Figure"].contains(leaf.role) && leaf.page == index + 1 &&
                        leaf.mcid == id && unique
                    map[id] = leaf
                }
                let unused = Set(content.ids).subtracting(map.keys)
                treeValid = treeValid && content.valid && Set(map.keys).isSubset(of: Set(content.ids)) &&
                    unused.isDisjoint(with: content.painted)
                emptyCount += unused.count
                physical.append(content.ids.compactMap { map[$0] }.filter { $0.role == "Span" }.map(\.actual).joined())
            }
        } else { treeValid = false }
        treeValid = treeValid && mapped.count == leaves.count
        let record: [String: Any] = ["roles": nodes.map(\.role), "tableCount": tables.count,
            "logicalRows": rows.count, "cellActualText": cells.map { $0.map(\.actual) },
            "rowPages": rows.map { $0.pages.sorted() }, "parentLinksValid": valid, "parentTreeValid": treeValid,
            "figures": nodes.filter { $0.role == "Figure" }.map(\.actual), "physicalActualText": physical,
            "emptyScaffoldMCIDs": emptyCount]
        return .init(tables: tables.map(\.dictionary), rows: rows, cells: cells, parentsValid: valid,
                     parentTreeValid: treeValid, figures: nodes.filter { $0.role == "Figure" }.map(\.actual),
                     physicalActualText: physical, emptyMCIDs: emptyCount, record: record)
    }

    private final class Content {
        var ids: [Int] = [], stack: [Int?] = [], painted = Set<Int>(), valid = true
    }
    private func contentIDs(_ page: CGPDFPage) throws -> Content {
        let operators = try XCTUnwrap(CGPDFOperatorTableCreate())
        defer { CGPDFOperatorTableRelease(operators) }
        let stream = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(stream) }
        let state = Content()
        CGPDFOperatorTableSetCallback(operators, "BDC") { scanner, info in
            let state = Unmanaged<Content>.fromOpaque(info!).takeUnretainedValue()
            var dictionary: CGPDFDictionaryRef?, name: UnsafePointer<CChar>?, id = CGPDFInteger(-1)
            guard CGPDFScannerPopDictionary(scanner, &dictionary), let dictionary,
                  CGPDFScannerPopName(scanner, &name), name != nil else { state.valid = false; return }
            if CGPDFDictionaryGetInteger(dictionary, "MCID", &id) {
                if id < 0 || state.ids.contains(Int(id)) { state.valid = false }
                state.ids.append(Int(id)); state.stack.append(Int(id))
            } else { state.stack.append(nil) }
            if state.stack.count > 16 { state.valid = false }
        }
        CGPDFOperatorTableSetCallback(operators, "EMC") { _, info in
            let state = Unmanaged<Content>.fromOpaque(info!).takeUnretainedValue()
            if state.stack.isEmpty { state.valid = false } else { state.stack.removeLast() }
        }
        CGPDFOperatorTableSetCallback(operators, "BMC") { _, info in
            Unmanaged<Content>.fromOpaque(info!).takeUnretainedValue().valid = false
        }
        for op in ["Tj", "TJ", "'", "\"", "S", "s", "f", "F", "f*", "B", "B*", "b", "b*", "Do", "sh", "BI", "ID", "EI"] {
            CGPDFOperatorTableSetCallback(operators, op) { _, info in
                let state = Unmanaged<Content>.fromOpaque(info!).takeUnretainedValue()
                state.painted.formUnion(state.stack.compactMap { $0 })
            }
        }
        let scanner = CGPDFScannerCreate(stream, operators, Unmanaged.passUnretained(state).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        state.valid = CGPDFScannerScan(scanner) && state.valid && state.stack.isEmpty
        return state
    }

    private func signature(_ data: Data, physicalActualText: [String]) throws -> [String: Any] {
        let cg = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var pixels: [String] = [], annotations: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index)), native = try XCTUnwrap(cg.page(at: index + 1))
            let box = native.getBoxRect(.mediaBox), width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1)); context.fill(box); context.drawPDFPage(native)
            }
            pixels.append(SHA256.hash(data: bitmap).map { String(format: "%02x", $0) }.joined())
            for annotation in page.annotations {
                let destination = annotation.destination
                annotations.append(["page": index,
                    "bounds": [annotation.bounds.minX, annotation.bounds.minY, annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "", "destinationPage": destination?.page.map { pdf.index(for: $0) } ?? -1,
                    "destinationPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "selectedText": page.selection(for: annotation.bounds)?.string ?? ""])
            }
        }
        return ["pageCount": pdf.pageCount, "pixelSHA256": pixels, "pdfKitText": pdf.string ?? "",
                "physicalActualText": physicalActualText, "annotations": annotations]
    }
    private func save(_ data: Data, _ name: String) throws {
        guard let path = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let root = URL(fileURLWithPath: path)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try data.write(to: root.appendingPathComponent(name))
    }
}
#endif
