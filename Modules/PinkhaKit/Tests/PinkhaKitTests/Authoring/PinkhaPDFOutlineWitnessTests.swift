#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(ImageIO)
import Foundation
import CoreGraphics
import CryptoKit
import ImageIO
import PDFKit
import XCTest
@testable import PinkhaKit

final class PinkhaPDFOutlineWitnessTests: XCTestCase {
    private typealias Witness = PinkhaPDFLegacyStructure.OutlineWitness

    func testNativeOutlineWitnessKeepsOriginalPayloadAndRejectsWrongMappings() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "outline-proof", objectID: "document",
            id: XCTUnwrap(UUID(uuidString: "77000000-0000-0000-0000-000000000081")))
        let marked = try PinkhaSemanticText(text: "ProofReference").capturing(anchor,
            range: NSRange(location: 0, length: 14)).after
        let originalTitle = "ProofHeading a\u{0301}\u{0323}"
        let aliasTitle = "ProofHeading a\u{0323}\u{0301}"
        XCTAssertEqual(originalTitle, aliasTitle)
        XCTAssertFalse(originalTitle.utf8.elementsEqual(aliasTitle.utf8))
        let blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "headé", text: .init(text: originalTitle), style: .heading(1), direction: .leftToRight),
            .init(id: "reference", text: marked, direction: .leftToRight),
            try .init(id: "second", text: .init(text: "SecondOriginalHeading"), style: .heading(2), direction: .leftToRight),
            try .init(id: "note", text: .init(text: "Original note body"), direction: .leftToRight, footnoteAnchor: anchor)
        ]
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "outline-proof", objectID: "document",
            title: "Original Outline Title", localeIdentifier: "he_IL", blocks: blocks)
        for legacy in [false, true] {
            let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: legacy)
            let witness = try XCTUnwrap(generated.outlines)
            XCTAssertEqual(witness.sources.count, 3)
            XCTAssertNil(witness.sources[0].sourceID)
            XCTAssertEqual(witness.sources[1].sourceID, "headé")
            func complete(_ raw: Data, _ proof: Witness) throws -> Data {
                try PinkhaPDFLegacyStructure.complete(raw, outlines: proof,
                    tables: generated.tables, modernFigureCount: generated.modernFigureCount)
            }
            let completed = try complete(generated.data, witness)
            try save(generated.data, "outline-proof-\(legacy)-raw.pdf")
            try save(completed, "outline-proof-\(legacy)-completed.pdf")
            XCTAssertTrue(completed.starts(with: generated.data))
            XCTAssertEqual(try fidelity(generated.data), try fidelity(completed))
            try assertNativePoints(completed, witness: witness, name: "outline-proof-\(legacy)-destinations.json")
            let pdf = try XCTUnwrap(PDFDocument(data: completed))
            XCTAssertEqual((0..<pdf.pageCount).flatMap { pdf.page(at: $0)?.annotations ?? [] }.count, 2,
                           "Heading destinations add no hidden or visible link annotations.")

            var missing = witness; missing.lines.removeLast()
            XCTAssertThrowsError(try complete(generated.data, missing), "missing heading")
            var extra = witness; extra.lines.append(witness.lines[1])
            XCTAssertThrowsError(try complete(generated.data, extra), "extra heading")
            var reordered = witness; reordered.lines.swapAt(1, 2)
            XCTAssertThrowsError(try complete(generated.data, reordered), "reordered source")
            var duplicate = witness
            duplicate.sources[2] = duplicate.sources[1]; duplicate.lines[2] = duplicate.lines[1]
            XCTAssertThrowsError(try complete(generated.data, duplicate), "duplicate name/source")
            var badPage = witness
            badPage.lines[1] = line(witness.lines[1], page: witness.lines[1].page + 1)
            XCTAssertThrowsError(try complete(generated.data, badPage), "wrong original page")
            var badOrdinal = witness
            badOrdinal.lines[1] = line(witness.lines[1], ordinal: witness.lines[1].ordinal + 1)
            XCTAssertThrowsError(try complete(generated.data, badOrdinal), "wrong shaped leaf")
            var badPoint = witness
            let rect = witness.lines[1].bounds.offsetBy(dx: 1, dy: 0)
            badPoint.lines[1] = line(witness.lines[1], bounds: rect,
                point: CGPoint(x: rect.minX, y: rect.maxY))
            XCTAssertThrowsError(try complete(generated.data, badPoint), "wrong caller geometry")
            var badActual = witness
            badActual.lines[1] = line(witness.lines[1],
                actual: witness.lines[1].actual.replacingOccurrences(of: originalTitle, with: aliasTitle))
            XCTAssertFalse(badActual.lines[1].actual.utf8.elementsEqual(witness.lines[1].actual.utf8))
            XCTAssertThrowsError(try complete(generated.data, badActual), "exact ActualText UTF8")
            let source = witness.sources[1]
            var aliasID = witness
            aliasID.lines[1] = line(witness.lines[1], source: .init(name: source.name,
                sourceID: source.sourceID?.decomposedStringWithCanonicalMapping, sourceIndex: source.sourceIndex,
                title: source.title, level: source.level))
            XCTAssertThrowsError(try complete(generated.data, aliasID), "identity canonical alias")
            var aliasText = witness
            let aliasSource = Witness.Source(name: source.name, sourceID: source.sourceID,
                sourceIndex: source.sourceIndex, title: aliasTitle, level: source.level)
            aliasText.sources[1] = aliasSource
            aliasText.lines[1] = line(witness.lines[1], source: aliasSource)
            XCTAssertThrowsError(try complete(generated.data, aliasText), "native title exact UTF8")
            var hierarchy = witness
            let changedLevel = Witness.Source(name: source.name, sourceID: source.sourceID,
                sourceIndex: source.sourceIndex, title: source.title, level: 3)
            hierarchy.sources[1] = changedLevel
            hierarchy.lines[1] = line(witness.lines[1], source: changedLevel)
            XCTAssertThrowsError(try complete(generated.data, hierarchy), "native hierarchy")
            var badDigest = witness; badDigest.rawDigest = Data()
            XCTAssertThrowsError(try complete(generated.data, badDigest), "unsealed file")
            var changedBytes = generated.data; changedBytes.append(10)
            XCTAssertThrowsError(try complete(changedBytes, witness), "every original byte is bound")

            let points = try xyzArrays(generated.data)
            let target = try XCTUnwrap(points.first {
                abs($0.x - Double(witness.lines[1].point.x)) < 0.0001 &&
                abs($0.y - Double(witness.lines[1].point.y)) < 0.0001
            })
            let victim = try XCTUnwrap(points.first { candidate in
                candidate.range != target.range && candidate.page == target.page &&
                candidate.range.count >= target.bytes.utf8.count &&
                !witness.lines.contains { abs(Double($0.point.y) - candidate.y) < 0.0001 }
            })
            // Genuine original arrays are changed at fixed byte offsets only in
            // these adversarial tests; all xref offsets remain exact.
            let absent = replacing(generated.data, target.range,
                with: target.bytes.replacingOccurrences(of: "/XYZ", with: "/XXZ"))
            XCTAssertThrowsError(try complete(absent, witness.sealed(for: absent)), "missing original XYZ")
            let duplicatePoint = replacing(generated.data, victim.range, with: target.bytes)
            XCTAssertThrowsError(try complete(duplicatePoint, witness.sealed(for: duplicatePoint)), "ambiguous native point")
            let unit = pow(10.0, floor(log10(abs(target.y))) - 6)
            let nearPoint = String(format: "[ %d 0 R /XYZ %.7g %.7g 0 ]", target.page, target.x, target.y + unit)
            let near = replacing(generated.data, victim.range, with: nearPoint)
            XCTAssertThrowsError(try complete(near, witness.sealed(for: near)), "near collision, including unrelated note destination")
            let orphan = try addingOrphanOutline(to: generated.data, page: target.page)
            XCTAssertThrowsError(try complete(orphan, witness.sealed(for: orphan)), "unreferenced extra native outline node")
            try save(orphan, "outline-proof-\(legacy)-orphan.pdf")
            try save(duplicatePoint, "outline-proof-\(legacy)-ambiguous.pdf")
            try save(near, "outline-proof-\(legacy)-near-collision.pdf")
        }
        XCTAssertEqual(snapshot.blocks.map(\.id), blocks.map(\.id))
        XCTAssertEqual(snapshot.blocks.map(\.text), blocks.map(\.text))
        let plain = PinkhaDocumentExportSnapshot(spaceID: "plain", objectID: "plain", title: "",
            localeIdentifier: "he_IL", blocks: [try .init(id: "body", text: .init(text: "Unchanged plain body"))])
        for legacy in [false, true] {
            let generated = try PinkhaPDFExport.generatedData(for: plain, legacyTags: legacy)
            XCTAssertNil(generated.outlines)
            let oldPath = try PinkhaPDFLegacyStructure.complete(generated.data)
            XCTAssertEqual(try fidelity(generated.data), try fidelity(oldPath))
            XCTAssertNil(PDFDocument(data: oldPath)?.outlineRoot)
        }
    }

    func testOutlinePreservesImagesTableContinuationAndReciprocalNotes() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "outline-mixed", objectID: "document",
            id: XCTUnwrap(UUID(uuidString: "77000000-0000-0000-0000-000000000082")))
        let tokens = (0..<80).map { String(format: "OriginalTable%03d", $0) }
        let content = tokens.joined(separator: "\n")
        let marked = try PinkhaSemanticText(text: content).capturing(anchor,
            range: (content as NSString).range(of: tokens[20])).after
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"], rows: [
            .init(id: "header", isHeader: true, cellBlockIDs: ["cell-heading", "empty-cell"]),
            .init(id: "long", isHeader: false, cellBlockIDs: ["long-cell", nil])
        ])
        let image = try nativeImage()
        let blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "before", text: .init(text: "BeforeOriginalTable"), style: .heading(1), direction: .leftToRight),
            try .init(id: "body-image", text: .init(text: ""), image: image),
            try .init(id: "table", text: .init(text: ""), children: table.materializedCellBlockIDs,
                      direction: .leftToRight, table: table),
            try .init(id: "cell-heading", text: .init(text: "OriginalCellHeading"), style: .heading(2), direction: .leftToRight),
            try .init(id: "empty-cell", text: .init(text: ""), direction: .leftToRight),
            .init(id: "long-cell", text: marked, direction: .leftToRight),
            try .init(id: "after", text: .init(text: "AfterOriginalTable"), style: .heading(1), direction: .leftToRight),
            try .init(id: "note", text: .init(text: ""), children: ["note-heading"], footnoteAnchor: anchor, image: image),
            try .init(id: "note-heading", text: .init(text: "NoteHeadingExcluded"), style: .heading(2), direction: .leftToRight)
        ]
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "outline-mixed", objectID: "document",
            title: "Original Mixed Outline", localeIdentifier: "he_IL", blocks: blocks)
        for legacy in [false, true] {
            let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: legacy)
            let outline = try XCTUnwrap(generated.outlines)
            XCTAssertEqual(outline.sources.map(\.sourceID), [nil, "before", "cell-heading", "after"])
            let completed = try PinkhaPDFLegacyStructure.complete(generated.data, outlines: outline,
                tables: generated.tables, modernFigureCount: generated.modernFigureCount)
            try save(generated.data, "outline-interaction-\(legacy)-raw.pdf")
            try save(completed, "outline-interaction-\(legacy)-completed.pdf")
            XCTAssertTrue(completed.starts(with: generated.data))
            XCTAssertEqual(try fidelity(generated.data), try fidelity(completed))
            try assertNativePoints(completed, witness: outline, name: "outline-interaction-\(legacy)-destinations.json")
            try PinkhaPDFExport.validateGeneratedStructure(completed)
            let pdf = try XCTUnwrap(PDFDocument(data: completed))
            XCTAssertGreaterThan(pdf.pageCount, 2); XCTAssertLessThan(pdf.pageCount, 10)
            for token in tokens + ["BeforeOriginalTable", "OriginalCellHeading", "AfterOriginalTable", "NoteHeadingExcluded"] {
                XCTAssertEqual(pdf.findString(token, withOptions: []).count, 1, token)
            }
            if legacy {
                let tables = try XCTUnwrap(generated.tables)
                XCTAssertGreaterThan(tables.fragments.filter { $0.rowID == "long" }.count, 1)
                XCTAssertTrue(tables.fragments.contains { $0.cells.contains { $0.sourceID == "empty-cell" && $0.original == "\n" } })
                XCTAssertTrue(tables.fragments.contains { $0.cells.contains { $0.sourceID == nil && $0.original == nil } })
            }
            let cg = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: completed as CFData))))
            let catalog = try XCTUnwrap(cg.catalog)
            var root: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
            var figures: [String] = [], roles: [String] = []
            func walk(_ dictionary: CGPDFDictionaryRef, depth: Int) throws {
                guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
                var role: UnsafePointer<CChar>?
                if CGPDFDictionaryGetName(dictionary, "S", &role), let role {
                    let name = String(cString: role); roles.append(name)
                    if name == "Figure" {
                        var alt: CGPDFStringRef?
                        XCTAssertTrue(CGPDFDictionaryGetString(dictionary, "Alt", &alt))
                        figures.append(try XCTUnwrap(CGPDFStringCopyTextString(XCTUnwrap(alt)) as String?))
                    }
                }
                var child: CGPDFDictionaryRef?, children: CGPDFArrayRef?
                if CGPDFDictionaryGetDictionary(dictionary, "K", &child), let child {
                    try walk(child, depth: depth + 1)
                } else if CGPDFDictionaryGetArray(dictionary, "K", &children), let children {
                    for index in 0..<CGPDFArrayGetCount(children) {
                        var value: CGPDFDictionaryRef?
                        XCTAssertTrue(CGPDFArrayGetDictionary(children, index, &value))
                        try walk(XCTUnwrap(value), depth: depth + 1)
                    }
                }
            }
            try walk(XCTUnwrap(root), depth: 0)
            XCTAssertEqual(figures, [image.fileName, image.fileName])
            XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
            XCTAssertEqual(roles.filter { $0 == "TR" }.count, 2)
            XCTAssertEqual(roles.filter { $0 == "TH" }.count, 2)
            XCTAssertEqual(roles.filter { $0 == "TD" }.count, 2)
            var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                for annotation in page.annotations {
                    if let destination = annotation.destination { links.append((page, annotation, destination)) }
                }
            }
            XCTAssertEqual(links.count, 2)
            for (page, annotation, destination) in links {
                let returning = links.filter { $0.0 === destination.page &&
                    $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point) }
                XCTAssertEqual(returning.count, 1)
                XCTAssertTrue(returning.first?.2.page === page)
                XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(try XCTUnwrap(returning.first?.2.point)))
            }
        }
        XCTAssertEqual(snapshot.blocks.map(\.id), blocks.map(\.id))
        XCTAssertEqual(snapshot.blocks.map(\.text), blocks.map(\.text))
        XCTAssertEqual(snapshot.blocks.map(\.table), blocks.map(\.table))
        XCTAssertEqual(snapshot.blocks.map(\.image), blocks.map(\.image))
        XCTAssertEqual(snapshot.blocks.map(\.children), blocks.map(\.children))
    }

    private func line(_ old: Witness.Line, source: Witness.Source? = nil, page: Int? = nil,
                      ordinal: Int? = nil, actual: String? = nil, bounds: CGRect? = nil,
                      point: CGPoint? = nil) -> Witness.Line {
        .init(source: source ?? old.source, page: page ?? old.page, ordinal: ordinal ?? old.ordinal,
              actual: actual ?? old.actual, bounds: bounds ?? old.bounds, point: point ?? old.point)
    }

    private struct XYZ {
        let range: Range<Data.Index>
        let page: Int
        let x: Double
        let y: Double
        let bytes: String
    }
    private func xyzArrays(_ data: Data) throws -> [XYZ] {
        let text = try XCTUnwrap(String(data: data, encoding: .isoLatin1)) as NSString
        let regex = try NSRegularExpression(pattern: #"(?m)^[0-9]+ 0 obj\s*(\[\s*([0-9]+) 0 R\s*/XYZ\s+([-0-9.]+)\s+([-0-9.]+)\s+0\s*\])\s*endobj"#)
        return try regex.matches(in: text as String, range: NSRange(location: 0, length: text.length)).map {
            let range = $0.range(at: 1)
            return XYZ(range: range.location..<NSMaxRange(range),
                page: try XCTUnwrap(Int(text.substring(with: $0.range(at: 2)))),
                x: try XCTUnwrap(Double(text.substring(with: $0.range(at: 3)))),
                y: try XCTUnwrap(Double(text.substring(with: $0.range(at: 4)))),
                bytes: text.substring(with: range))
        }
    }
    private func replacing(_ data: Data, _ range: Range<Data.Index>, with text: String) -> Data {
        let replacement = Data(text.utf8)
        XCTAssertLessThanOrEqual(replacement.count, range.count)
        guard replacement.count <= range.count else { return data }
        var result = data
        result.replaceSubrange(range, with: replacement + Data(repeating: 32, count: range.count - replacement.count))
        return result
    }


    /// One adversarial object appended before a rebuilt *fresh* classic xref.
    /// Original objects/streams retain their exact byte offsets; production never
    /// uses this fixture mutation utility or admits an unwitnessed extra node.
    private func addingOrphanOutline(to data: Data, page: Int) throws -> Data {
        let marker = try XCTUnwrap(data.range(of: Data("startxref\n".utf8), options: .backwards))
        let digits = data[marker.upperBound...].prefix { $0 >= 48 && $0 <= 57 }
        let xref = try XCTUnwrap(Int(String(decoding: digits, as: UTF8.self)))
        let start = xref + "xref\n0 ".utf8.count
        XCTAssertEqual(data[xref..<start], Data("xref\n0 ".utf8))
        let countEnd = try XCTUnwrap(data[start...].firstIndex(of: 10))
        let count = try XCTUnwrap(Int(String(decoding: data[start..<countEnd], as: UTF8.self)))
        let entriesStart = countEnd + 1, entriesEnd = entriesStart + count * 20
        XCTAssertEqual(data[entriesEnd..<(entriesEnd + 7)], Data("trailer".utf8))
        var trailer = String(decoding: data[entriesEnd..<marker.lowerBound], as: UTF8.self)
        let size = try NSRegularExpression(pattern: "/Size\\s+\(count)\\b")
        let ns = trailer as NSString
        XCTAssertEqual(size.numberOfMatches(in: trailer, range: NSRange(location: 0, length: ns.length)), 1)
        trailer = size.stringByReplacingMatches(in: trailer, range: NSRange(location: 0, length: ns.length),
                                                withTemplate: "/Size \(count + 1)")
        var result = Data(data[..<xref])
        result.append(contentsOf: "\(count) 0 obj\n<< /Title (Unwitnessed orphan) /Dest [ \(page) 0 R /FitR 10 10 20 20 ] >>\nendobj\n".utf8)
        let newXref = result.count
        result.append(contentsOf: "xref\n0 \(count + 1)\n".utf8)
        result.append(data[entriesStart..<entriesEnd])
        result.append(contentsOf: String(format: "%010lld 00000 n \n", Int64(xref)).utf8)
        result.append(contentsOf: trailer.utf8)
        result.append(contentsOf: "startxref\n\(newXref)\n%%EOF\n".utf8)
        return result
    }

    private func assertNativePoints(_ data: Data, witness: Witness, name: String) throws {
        let pdf = try XCTUnwrap(PDFDocument(data: data)), root = try XCTUnwrap(pdf.outlineRoot)
        var items: [PDFOutline] = []
        func walk(_ item: PDFOutline) {
            for index in 0..<item.numberOfChildren {
                guard let child = item.child(at: index) else { XCTFail("missing native outline"); continue }
                items.append(child); walk(child)
            }
        }
        walk(root)
        XCTAssertEqual(items.count, witness.lines.count)
        var record: [[String: Any]] = []
        for (item, line) in zip(items, witness.lines) {
            XCTAssertTrue((item.label ?? "").utf8.elementsEqual(line.source.title.utf8))
            let destination = try XCTUnwrap(item.destination), page = try XCTUnwrap(destination.page)
            XCTAssertEqual(pdf.index(for: page) + 1, line.page)
            XCTAssertTrue(destination.point.x.isFinite && destination.point.y.isFinite)
            XCTAssertLessThan(abs(destination.point.x), 10000); XCTAssertLessThan(abs(destination.point.y), 10000)
            XCTAssertEqual(destination.point.x, line.point.x, accuracy: 0.0001)
            XCTAssertEqual(destination.point.y, line.point.y, accuracy: 0.0001)
            XCTAssertFalse((page.selectionForLine(at: CGPoint(x: destination.point.x + 1, y: destination.point.y - 3))?.string ?? "").isEmpty)
            // Native /XYZ 0 is unspecified zoom. PDFKit's actual reported value
            // is recorded; this is not a fictitious finite-positive zoom gate.
            record.append(["name": line.source.name, "title": item.label ?? "", "page": line.page,
                "callerPoint": [Double(line.point.x), Double(line.point.y)],
                "nativePoint": [Double(destination.point.x), Double(destination.point.y)],
                "zoom": Double(destination.zoom)])
        }
        try save(try JSONSerialization.data(withJSONObject: record, options: [.prettyPrinted, .sortedKeys]), name)
    }

    private func fidelity(_ data: Data) throws -> Data {
        let cg = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var pixels: [String] = [], annotations: [[String: Any]] = [], characters: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let native = try XCTUnwrap(cg.page(at: index + 1)), page = try XCTUnwrap(pdf.page(at: index))
            let box = native.getBoxRect(.mediaBox), width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1)); context.fill(box); context.drawPDFPage(native)
            }
            pixels.append(SHA256.hash(data: bitmap).map { String(format: "%02x", $0) }.joined())
            for character in 0..<page.numberOfCharacters {
                let box = page.characterBounds(at: character)
                characters.append(["page": index, "index": character, "bounds": String(describing: box)])
            }
            for annotation in page.annotations {
                let destination = annotation.destination
                annotations.append(["page": index, "bounds": [annotation.bounds.minX, annotation.bounds.minY,
                    annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "",
                    "targetPage": destination?.page.map { pdf.index(for: $0) } ?? -1,
                    "targetPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "selected": page.selection(for: annotation.bounds)?.string ?? ""])
            }
        }
        return try JSONSerialization.data(withJSONObject: ["pixels": pixels, "characters": characters,
            "annotations": annotations, "textUTF8": Data((pdf.string ?? "").utf8).base64EncodedString(),
            "pages": pdf.pageCount], options: [.sortedKeys])
    }

    private func nativeImage() throws -> PinkhaAuthoringImage {
        let context = try XCTUnwrap(CGContext(data: nil, width: 80, height: 40, bitsPerComponent: 8,
            bytesPerRow: 320, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(red: 1, green: 0, blue: 0, alpha: 1)); context.fill(CGRect(x: 0, y: 0, width: 80, height: 20))
        context.setFillColor(CGColor(red: 0, green: 0, blue: 1, alpha: 1)); context.fill(CGRect(x: 0, y: 20, width: 80, height: 20))
        let image = try XCTUnwrap(context.makeImage()), data = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(data as CFMutableData, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, nil); XCTAssertTrue(CGImageDestinationFinalize(destination))
        return try .init(nativeObjectID: "original-outline-image", fileName: "original-outline.png", data: data as Data)
    }
    private func save(_ data: Data, _ name: String) throws {
        guard let path = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: path)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try data.write(to: directory.appendingPathComponent(name))
    }
}
#endif
