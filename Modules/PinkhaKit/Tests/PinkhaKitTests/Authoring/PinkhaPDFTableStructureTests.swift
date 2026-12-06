#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(CoreText)
import Foundation
import CoreGraphics
import CoreText
import CryptoKit
import PDFKit
import XCTest
@testable import PinkhaKit

/// Actual Writer output. The earlier native-API feasibility attempt is retained privately.
final class PinkhaPDFTableStructureTests: XCTestCase {
    func testModernNativeTableHierarchyPreservesSourceAndPaintAcrossPages() throws {
        #if compiler(>=6.4)
        guard #available(macOS 27.0, iOS 27.0, *) else {
            throw XCTSkip("Modern table hierarchy requires its original supported CoreGraphics API.")
        }
        for fixture in try fixtures() {
            let originalText = fixture.snapshot.blocks.map(\.text)
            let originalStyles = fixture.snapshot.blocks.map(\.inlineStyles)
            let originalTables = fixture.snapshot.blocks.map(\.table)
            for legacy in [false, true] {
                let mode = legacy ? "legacy-control" : "modern"
                let name = "native-table-hierarchy-\(fixture.name)-\(mode)"
                let data = try PinkhaPDFExport.data(for: fixture.snapshot, legacyTags: legacy)
                try save(data, name: name + ".pdf")
                let graph = try summary(data)
                try save(try JSONSerialization.data(withJSONObject: graph, options: [.prettyPrinted, .sortedKeys]),
                         name: name + "-structure.json")
                let fidelity = try signature(data, physicalActualText: graph["physicalActualText"] as? [String] ?? [])
                try save(try JSONSerialization.data(withJSONObject: fidelity, options: [.prettyPrinted, .sortedKeys]),
                         name: name + "-fidelity.json")
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertGreaterThanOrEqual(pdf.pageCount, fixture.minimumPages)
                XCTAssertLessThan(pdf.pageCount, 5)
                for marker in fixture.markers {
                    XCTAssertEqual(pdf.findString(marker, withOptions: []).count, 1, "\(name): \(marker)")
                }
                XCTAssertEqual(fixture.snapshot.blocks.map(\.text), originalText)
                XCTAssertEqual(fixture.snapshot.blocks.map(\.inlineStyles), originalStyles)
                XCTAssertEqual(fixture.snapshot.blocks.map(\.table), originalTables)
                do {
                    XCTAssertEqual(graph["tableCount"] as? Int, 1, name)
                    XCTAssertEqual(graph["rowCount"] as? Int, 2, name)
                    XCTAssertEqual(graph["headerCellCount"] as? Int, 2, name)
                    XCTAssertEqual(graph["dataCellCount"] as? Int, 2, name)
                    XCTAssertEqual(graph["parentLinksValid"] as? Bool, true, name)
                    XCTAssertEqual(graph["tableHierarchyValid"] as? Bool, true, name)
                    XCTAssertEqual(graph["parentTreeValid"] as? Bool, true, name)
                    XCTAssertEqual(graph["mappedSpans"] as? Int, graph["spanCount"] as? Int, name)
                    XCTAssertEqual(graph["cellActualText"] as? [String], fixture.cellActualText, name)
                    // A missing native cell has an empty structural cell node.
                    // Shared row-grid vectors retain their original Document span;
                    // this does not claim cell-specific ownership of those vectors.
                    let cellSpans = graph["cellSpanCounts"] as? [Int] ?? []
                    XCTAssertEqual(cellSpans.count, fixture.cellActualText.count, name)
                    for (count, actual) in zip(cellSpans, fixture.cellActualText) {
                        if actual.isEmpty { XCTAssertEqual(count, 0, name) }
                        else { XCTAssertGreaterThan(count, 0, name) }
                    }
                    if fixture.minimumPages > 1 {
                        XCTAssertEqual(graph["tableRowPages"] as? [[Int]], [[1], [2]], name)
                        XCTAssertEqual(graph["originalSurroundingTextOrder"] as? Bool, true, name)
                    }
                }
                let unused = try XCTUnwrap(graph["unusedEmptyMCIDs"] as? Int)
                if legacy { XCTAssertGreaterThan(unused, 0, "Only proven-empty native scaffold MCIDs may be unowned.") }
                else { XCTAssertEqual(unused, 0, "The original modern mapping remains complete.") }
                print("NATIVE_TABLE_HIERARCHY \(name) pages=\(pdf.pageCount) fullTableSemantics=true")
            }
        }
        #else
        throw XCTSkip("Modern table hierarchy requires its original supported compiler surface.")
        #endif
    }

    private struct Fixture {
        let name: String
        let snapshot: PinkhaDocumentExportSnapshot
        let cellActualText: [String]
        let minimumPages: Int
        let markers: [String]
    }

    private func fixtures() throws -> [Fixture] {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "structure-space", objectID: "structure-object",
            id: XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000091")))
        let left = (["HeaderLeft מָקוֹר 123"] + (1...18).map { "מקור מקורי \($0)" }).joined(separator: "\n")
        let body = (["BodyLeft נִיקּוּד"] + (1...18).map { "Original cell paragraph \($0)" }).joined(separator: "\n")
        let right = "HeaderRight English 123"
        let marked = try PinkhaSemanticText(text: left).capturing(anchor,
            range: NSRange(location: 0, length: left.utf16.count)).after
        let table = PinkhaAuthoringTable(columnIDs: ["column-left", "column-right"], rows: [
            .init(id: "row-header", isHeader: true,
                  cellBlockIDs: ["row-header-column-left", "row-header-column-right"]),
            .init(id: "row-body", isHeader: false,
                  cellBlockIDs: ["row-body-column-left", nil])
        ])
        let url = try XCTUnwrap(URL(string: "https://example.org/original-native-table-structure"))
        let before = try PinkhaAuthoringBlock(id: "before", text: .init(text: "PreludeOriginal"),
                                              direction: .leftToRight)
        let root = try PinkhaAuthoringBlock(id: "table", text: .init(text: ""),
            children: table.materializedCellBlockIDs, direction: .rightToLeft, table: table)
        let cells = [
            PinkhaAuthoringBlock(id: "row-header-column-left", text: marked,
                style: .checkbox(false), direction: .rightToLeft),
            try PinkhaAuthoringBlock(id: "row-header-column-right", text: .init(text: right),
                style: .numbered(12), inlineStyles: [
                    .init(range: (right as NSString).range(of: "HeaderRight"),
                          styles: [.bold, .underline, .strikethrough], link: url)
                ], direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "row-body-column-left", text: .init(text: body),
                                      direction: .leftToRight)
        ]
        let after = try PinkhaAuthoringBlock(id: "after", text: .init(text: "AfterTableOriginal"),
                                             direction: .leftToRight)
        let note = try PinkhaAuthoringBlock(id: "note", text: .init(text: "FootnoteOriginal הערה"),
                                            direction: .leftToRight, footnoteAnchor: anchor)
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "structure-space", objectID: "structure-object",
            title: "", localeIdentifier: "he_IL", blocks: [before, root] + cells + [after, note])
        _ = try snapshot.validated()
        let emptyTable = PinkhaAuthoringTable(columnIDs: ["empty-left", "empty-right"], rows: [
            .init(id: "empty-header", isHeader: true, cellBlockIDs: [nil, nil]),
            .init(id: "empty-body", isHeader: false, cellBlockIDs: [nil, nil])
        ])
        let emptyRoot = try PinkhaAuthoringBlock(id: "empty-table", text: .init(text: ""),
                                                direction: .rightToLeft, table: emptyTable)
        let empty = PinkhaDocumentExportSnapshot(spaceID: "empty-space", objectID: "empty-object",
            title: "", localeIdentifier: "he_IL", blocks: [emptyRoot])
        _ = try empty.validated()
        return [
            .init(name: "paged", snapshot: snapshot,
                  cellActualText: ["☐ " + left + "1\n", "12. " + right + "\n", body + "\n", ""],
                  minimumPages: 2, markers: ["PreludeOriginal", "HeaderLeft", "HeaderRight", "BodyLeft",
                                             "AfterTableOriginal", "FootnoteOriginal"]),
            .init(name: "empty", snapshot: empty, cellActualText: ["", "", "", ""],
                  minimumPages: 1, markers: [])
        ]
    }

    private func signature(_ data: Data, physicalActualText: [String]) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let cg = try XCTUnwrap(CGPDFDocument(provider))
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var pixels: [String] = []
        var annotations: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            let native = try XCTUnwrap(cg.page(at: index + 1))
            let box = native.getBoxRect(.mediaBox)
            let width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1))
                context.fill(CGRect(x: 0, y: 0, width: width, height: height))
                context.drawPDFPage(native)
            }
            pixels.append(SHA256.hash(data: bitmap).map { String(format: "%02x", $0) }.joined())
            for annotation in page.annotations {
                let destination = annotation.destination
                let destinationPage = destination?.page.map { pdf.index(for: $0) } ?? -1
                annotations.append([
                    "page": index, "bounds": [annotation.bounds.minX, annotation.bounds.minY,
                                               annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "",
                    "destinationPage": destinationPage,
                    "destinationPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "selectedText": page.selection(for: annotation.bounds)?.string ?? ""
                ])
            }
        }
        let text = pdf.string ?? ""
        return ["pageCount": pdf.pageCount, "pixelSHA256": pixels, "pdfKitText": text,
                "pdfKitTextSHA256": SHA256.hash(data: Data(text.utf8)).map { String(format: "%02x", $0) }.joined(),
                "physicalActualText": physicalActualText, "annotations": annotations]
    }

    private struct Node {
        let dictionary: CGPDFDictionaryRef
        let role: String
        let parent: CGPDFDictionaryRef?
        let children: [CGPDFDictionaryRef]
        let actualText: String?
    }

    private func summary(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        guard CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue),
              let root = rootValue else {
            return ["pageCount": document.numberOfPages, "missingStructureRoot": true]
        }
        var nodes: [Node] = []
        var parentsValid = true
        var visited: [CGPDFDictionaryRef] = []
        func dictionaries(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                var role: UnsafePointer<CChar>?, type: UnsafePointer<CChar>?
                if CGPDFDictionaryGetName(value, "S", &role) { return [value] }
                if CGPDFDictionaryGetName(value, "Type", &type), let type,
                   String(cString: type) == "MCR" { return [] }
                throw PinkhaDocumentExportError.exportFailed
            case .array:
                var value: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &value), let value else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                var result: [CGPDFDictionaryRef] = []
                for index in 0..<CGPDFArrayGetCount(value) {
                    var child: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(value, index, &child) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    result += try dictionaries(child, depth: depth + 1)
                }
                return result
            case .integer, .null: return []
            default: throw PinkhaDocumentExportError.exportFailed
            }
        }
        func walk(_ dictionary: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 16, nodes.count < 1024,
                  !visited.contains(where: { $0 == dictionary }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            visited.append(dictionary)
            var name: UnsafePointer<CChar>?, p: CGPDFDictionaryRef?, children: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(dictionary, "S", &name), let name else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let role = String(cString: name)
            parentsValid = parentsValid && CGPDFDictionaryGetDictionary(dictionary, "P", &p) && p == parent
            _ = CGPDFDictionaryGetObject(dictionary, "K", &children)
            let descendants = try dictionaries(children)
            var actual: CGPDFStringRef?
            let text: String?
            if CGPDFDictionaryGetString(dictionary, "ActualText", &actual), let actual {
                text = CGPDFStringCopyTextString(actual) as String?
            } else { text = nil }
            nodes.append(.init(dictionary: dictionary, role: role, parent: p,
                               children: descendants, actualText: text))
            for child in descendants { try walk(child, parent: dictionary, depth: depth + 1) }
        }
        var children: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &children)
        for child in try dictionaries(children) { try walk(child, parent: root, depth: 0) }
        let tables = nodes.filter { $0.role == "Table" }
        let rows = nodes.filter { $0.role == "TR" }
        let spans = nodes.filter { $0.role == "Span" }
        func role(_ dictionary: CGPDFDictionaryRef) -> String? {
            nodes.first { $0.dictionary == dictionary }?.role
        }
        let cells = nodes.filter { $0.role == "TH" || $0.role == "TD" }
        let tableHierarchyValid = tables.count == 1 && rows.count == 2 && cells.count == 4 &&
            tables.allSatisfy { table in
                guard let parent = table.parent, role(parent) == "Document" else { return false }
                return table.children.count == 2 && table.children.allSatisfy { role($0) == "TR" }
            } && rows.enumerated().allSatisfy { index, row in
                row.children.count == 2 && row.children.allSatisfy { role($0) == (index == 0 ? "TH" : "TD") }
            } && cells.allSatisfy { cell in
                cell.children.allSatisfy { role($0) == "Span" }
            }
        let cellActualText = cells.map { cell in
            cell.children.compactMap { child in nodes.first { $0.dictionary == child }?.actualText }.joined()
        }
        let tableRowPages: [[Int]] = rows.map { row in
            var result = Set<Int>()
            for cell in row.children {
                for span in nodes.first(where: { $0.dictionary == cell })?.children ?? [] {
                    var page: CGPDFDictionaryRef?
                    if CGPDFDictionaryGetDictionary(span, "Pg", &page), let page {
                        for index in 0..<document.numberOfPages {
                            if document.page(at: index + 1)?.dictionary == page { result.insert(index + 1) }
                        }
                    }
                }
            }
            return result.sorted()
        }
        let documentNode = nodes.first { $0.role == "Document" }
        let orderedChildren = documentNode?.children ?? []
        let beforeIndex = orderedChildren.firstIndex { child in
            nodes.first { $0.dictionary == child }?.actualText?.contains("PreludeOriginal") == true
        }
        let afterIndex = orderedChildren.firstIndex { child in
            nodes.first { $0.dictionary == child }?.actualText?.contains("AfterTableOriginal") == true
        }
        let tableIndex = orderedChildren.firstIndex { role($0) == "Table" }
        let surroundingOrder = beforeIndex != nil && afterIndex != nil && tableIndex != nil &&
            beforeIndex! < tableIndex! && tableIndex! < afterIndex!
        func owns(_ object: CGPDFObjectRef?, page: CGPDFDictionaryRef,
                  inheritedPage: CGPDFDictionaryRef?, mcid: Int, depth: Int = 0) -> Bool {
            guard let object, depth < 16 else { return false }
            switch CGPDFObjectGetType(object) {
            case .integer:
                var value = CGPDFInteger(-1)
                return inheritedPage == page && CGPDFObjectGetValue(object, .integer, &value) && value == mcid
            case .array:
                var value: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &value), let value else { return false }
                for index in 0..<CGPDFArrayGetCount(value) {
                    var child: CGPDFObjectRef?
                    if CGPDFArrayGetObject(value, index, &child),
                       owns(child, page: page, inheritedPage: inheritedPage, mcid: mcid, depth: depth + 1) { return true }
                }
                return false
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else { return false }
                var type: UnsafePointer<CChar>?, ownPage: CGPDFDictionaryRef?, id = CGPDFInteger(-1)
                guard CGPDFDictionaryGetName(value, "Type", &type), let type,
                      String(cString: type) == "MCR" else { return false }
                _ = CGPDFDictionaryGetDictionary(value, "Pg", &ownPage)
                return (ownPage ?? inheritedPage) == page &&
                    CGPDFDictionaryGetInteger(value, "MCID", &id) && id == mcid
            default: return false
            }
        }
        var parentTree: CGPDFDictionaryRef?, numbers: CGPDFArrayRef?
        var parentTreeValid = CGPDFDictionaryGetDictionary(root, "ParentTree", &parentTree)
        var mapped = 0, unusedEmptyMCIDs = 0
        var physicalActualText: [String] = []
        var mappedSpanNodes: [CGPDFDictionaryRef] = []
        if let parentTree, CGPDFDictionaryGetArray(parentTree, "Nums", &numbers), let numbers,
           CGPDFArrayGetCount(numbers) == document.numberOfPages * 2 {
            for index in 0..<document.numberOfPages {
                let nativePage = try XCTUnwrap(document.page(at: index + 1))
                let page = try XCTUnwrap(nativePage.dictionary)
                var pageKey = CGPDFInteger(-1), key = CGPDFInteger(-1), entries: CGPDFArrayRef?
                let hasPageKey = CGPDFDictionaryGetInteger(page, "StructParents", &pageKey)
                let hasKey = CGPDFArrayGetInteger(numbers, index * 2, &key)
                parentTreeValid = parentTreeValid && hasPageKey && hasKey && key == pageKey
                guard CGPDFArrayGetArray(numbers, index * 2 + 1, &entries), let entries else {
                    parentTreeValid = false; continue
                }
                var pageMapped = Set<Int>()
                var textByMCID: [Int: String] = [:]
                for mcid in 0..<CGPDFArrayGetCount(entries) {
                    var object: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(entries, mcid, &object), let object else {
                        parentTreeValid = false; continue
                    }
                    if CGPDFObjectGetType(object) == .null { continue }
                    var element: CGPDFDictionaryRef?, owningPage: CGPDFDictionaryRef?, content: CGPDFObjectRef?
                    guard CGPDFArrayGetDictionary(entries, mcid, &element), let element else {
                        parentTreeValid = false; continue
                    }
                    _ = CGPDFDictionaryGetDictionary(element, "Pg", &owningPage)
                    _ = CGPDFDictionaryGetObject(element, "K", &content)
                    parentTreeValid = parentTreeValid && nodes.contains { $0.dictionary == element } &&
                        owns(content, page: page, inheritedPage: owningPage, mcid: mcid)
                    if spans.contains(where: { $0.dictionary == element }) {
                        parentTreeValid = parentTreeValid && !mappedSpanNodes.contains(where: { $0 == element })
                        mappedSpanNodes.append(element)
                        mapped += 1
                        textByMCID[mcid] = nodes.first { $0.dictionary == element }?.actualText ?? ""
                    }
                    pageMapped.insert(mcid)
                }
                let witness = try contentIDs(nativePage)
                let unused = witness.ids.subtracting(pageMapped)
                parentTreeValid = parentTreeValid && witness.valid && pageMapped.isSubset(of: witness.ids) &&
                    unused.isDisjoint(with: witness.nonempty)
                unusedEmptyMCIDs += unused.count
                physicalActualText.append(witness.ordered.map { textByMCID[$0] ?? "" }.joined())
            }
        } else { parentTreeValid = false }
        return ["pageCount": document.numberOfPages, "tableCount": tables.count, "rowCount": rows.count,
                "headerCellCount": nodes.filter { $0.role == "TH" }.count,
                "dataCellCount": nodes.filter { $0.role == "TD" }.count,
                "spanCount": spans.count, "emptySpans": spans.filter { $0.actualText == "" }.count,
                "parentLinksValid": parentsValid, "tableHierarchyValid": tableHierarchyValid,
                "parentTreeValid": parentTreeValid, "mappedSpans": mapped, "unusedEmptyMCIDs": unusedEmptyMCIDs,
                "actualText": spans.compactMap(\.actualText).joined(),
                "roles": nodes.map(\.role), "cellActualText": cellActualText,
                "cellSpanCounts": cells.map { $0.children.count },
                "tableRowPages": tableRowPages, "originalSurroundingTextOrder": surroundingOrder,
                "physicalActualText": physicalActualText]
    }

    private final class ContentIDs {
        var ids = Set<Int>()
        var ordered: [Int] = []
        var stack: [Int?] = []
        var nonempty = Set<Int>()
        var depth = 0
        var valid = true
    }

    private func contentIDs(_ page: CGPDFPage) throws -> ContentIDs {
        let operators = try XCTUnwrap(CGPDFOperatorTableCreate())
        defer { CGPDFOperatorTableRelease(operators) }
        let content = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(content) }
        let witness = ContentIDs()
        CGPDFOperatorTableSetCallback(operators, "BDC") { scanner, info in
            guard let info else { return }
            let state = Unmanaged<ContentIDs>.fromOpaque(info).takeUnretainedValue()
            var properties: CGPDFDictionaryRef?, name: UnsafePointer<CChar>?
            guard CGPDFScannerPopDictionary(scanner, &properties), let properties,
                  CGPDFScannerPopName(scanner, &name), name != nil else {
                state.valid = false; return
            }
            state.depth += 1
            if state.depth > 16 { state.valid = false }
            var id = CGPDFInteger(-1)
            if CGPDFDictionaryGetInteger(properties, "MCID", &id) {
                if id < 0 || !state.ids.insert(Int(id)).inserted { state.valid = false }
                else { state.ordered.append(Int(id)) }
                state.stack.append(Int(id))
            } else { state.stack.append(nil) }
        }
        CGPDFOperatorTableSetCallback(operators, "BMC") { scanner, info in
            guard let info else { return }
            let state = Unmanaged<ContentIDs>.fromOpaque(info).takeUnretainedValue()
            var name: UnsafePointer<CChar>?
            if !CGPDFScannerPopName(scanner, &name) || name == nil { state.valid = false }
            state.nonempty.formUnion(state.stack.compactMap { $0 })
            state.stack.append(nil)
            state.depth += 1
            if state.depth > 16 { state.valid = false }
        }
        CGPDFOperatorTableSetCallback(operators, "EMC") { _, info in
            guard let info else { return }
            let state = Unmanaged<ContentIDs>.fromOpaque(info).takeUnretainedValue()
            state.depth -= 1
            if state.depth < 0 || state.stack.isEmpty { state.valid = false }
            else { state.stack.removeLast() }
        }
        // Null ParentTree slots must cover native scopes containing no paint,
        // text or graphics-state operations. Every real leaf remains mapped
        // once above; the modern path still requires zero unused MCIDs.
        for op in ["b", "B", "b*", "B*", "BT", "c", "cm", "CS", "cs", "d", "d0", "d1", "ET",
                   "f", "F", "f*", "G", "g", "gs", "h", "i", "j", "J", "K", "k", "l", "m", "M",
                   "n", "q", "Q", "re", "RG", "rg", "ri", "s", "S", "SC", "sc", "SCN", "scn",
                   "sh", "T*", "Tc", "Td", "TD", "Tf", "Tj", "TJ", "TL", "Tm", "Tr", "Ts", "Tw",
                   "Tz", "v", "w", "W", "W*", "y", "'", "\"", "Do", "BI", "ID", "EI", "MP", "DP", "BX", "EX"] {
            CGPDFOperatorTableSetCallback(operators, op) { _, info in
                guard let info else { return }
                let state = Unmanaged<ContentIDs>.fromOpaque(info).takeUnretainedValue()
                state.nonempty.formUnion(state.stack.compactMap { $0 })
            }
        }
        let scanner = CGPDFScannerCreate(content, operators, Unmanaged.passUnretained(witness).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        if !CGPDFScannerScan(scanner) || witness.depth != 0 || !witness.stack.isEmpty { witness.valid = false }
        return witness
    }

    private func save(_ data: Data, name: String) throws {
        if let path = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let root = URL(fileURLWithPath: path)
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
            try data.write(to: root.appendingPathComponent(name))
        }
    }
}
#endif
