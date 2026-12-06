#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(ImageIO)
import Foundation
import CoreGraphics
import ImageIO
import PDFKit
import XCTest
@testable import PinkhaKit

/// A retained native metadata diagnostic only. It does not call the completing
/// helper or qualify heading navigation. Original acceptance methods stay frozen.
final class PinkhaPDFOutlinePrecisionProbeTests: XCTestCase {
    func testOriginalWriterReportsExactOutlineCoordinates() throws {
        let directory = URL(fileURLWithPath: try XCTUnwrap(
            ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"]))
        let cases = [("original", try originalSnapshot()), ("witness", try proofSnapshot()),
                     ("interaction", try mixedSnapshot())]
        var result: [[String: Any]] = []
        for (name, snapshot) in cases {
            for legacy in [false, true] {
                let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: legacy)
                let witness = try XCTUnwrap(generated.outlines)
                let document = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: generated.data as CFData))))
                let catalog = try XCTUnwrap(document.catalog)
                var native: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "Outlines", &native))
                let actual = try outlineRows(XCTUnwrap(native), depth: 0)
                XCTAssertEqual(actual.count, witness.lines.count)
                var records: [[String: Any]] = []
                for (index, line) in witness.lines.enumerated() {
                    let roundTrip = try XCTUnwrap(CGRect(dictionaryRepresentation: line.bounds.dictionaryRepresentation))
                    let components = [roundTrip.origin.x, roundTrip.origin.y, roundTrip.size.width, roundTrip.size.height]
                    let single = components.map { Float($0) }
                    let singleComponentEdges = [Double(single[0]), Double(single[1]),
                        Double(single[0]) + Double(single[2]), Double(single[1]) + Double(single[3])]
                    let singleArithmeticEdges = [single[0], single[1], single[0] + single[2], single[1] + single[3]].map(Double.init)
                    let dictionary = line.bounds.dictionaryRepresentation as NSDictionary
                    var dictionaryFields: [String: Any] = [:]
                    for (key, value) in dictionary {
                        let number = try XCTUnwrap(value as? NSNumber)
                        dictionaryFields[String(describing: key)] = [
                            "value": number.doubleValue, "decimal17": String(format: "%.17g", number.doubleValue),
                            "objcType": String(cString: number.objCType)]
                    }
                    XCTAssertTrue((actual[index]["title"] as? String)?.utf8.elementsEqual(line.source.title.utf8) == true)
                    records.append(["sourceName": line.source.name, "titleUTF8": Data(line.source.title.utf8).base64EncodedString(),
                        "page": line.page, "ordinal": line.ordinal, "actualUTF8": Data(line.actual.utf8).base64EncodedString(),
                        "boundsComponents": [line.bounds.origin.x, line.bounds.origin.y, line.bounds.width, line.bounds.height].map(Double.init),
                        "boundsEdges": [line.bounds.minX, line.bounds.minY, line.bounds.maxX, line.bounds.maxY].map(Double.init),
                        "roundTripComponents": components.map(Double.init),
                        "roundTripEdges": [roundTrip.minX, roundTrip.minY, roundTrip.maxX, roundTrip.maxY].map(Double.init),
                        "point": [Double(line.point.x), Double(line.point.y)],
                        "dictionary": dictionaryFields, "singleComponentEdges": singleComponentEdges,
                        "singleArithmeticEdges": singleArithmeticEdges, "nativeOutline": actual[index]])
                }
                let file = "precision-\(name)-\(legacy).pdf"
                try generated.data.write(to: directory.appendingPathComponent(file))
                result.append(["case": name, "legacy": legacy, "file": file, "pages": document.numberOfPages,
                               "headings": records, "completionCalled": false])
            }
        }
        try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
            .write(to: directory.appendingPathComponent("native-outline-precision.json"))
        XCTAssertEqual(result.count, 6)
        print("OUTLINE_METADATA_DIAGNOSTIC six genuine original writer outputs; no navigation acceptance")
    }

    private func outlineRows(_ parent: CGPDFDictionaryRef, depth: Int) throws -> [[String: Any]] {
        guard depth < 32 else { throw PinkhaDocumentExportError.exportFailed }
        var child: CGPDFDictionaryRef?
        guard CGPDFDictionaryGetDictionary(parent, "First", &child) else { return [] }
        var rows: [[String: Any]] = []
        while let node = child {
            guard rows.count < 64 else { throw PinkhaDocumentExportError.exportFailed }
            var title: CGPDFStringRef?, destination: CGPDFArrayRef?
            XCTAssertTrue(CGPDFDictionaryGetString(node, "Title", &title))
            XCTAssertTrue(CGPDFDictionaryGetArray(node, "Dest", &destination))
            let text = try XCTUnwrap(CGPDFStringCopyTextString(XCTUnwrap(title))) as String
            let array = try XCTUnwrap(destination)
            XCTAssertEqual(CGPDFArrayGetCount(array), 6)
            var kind: UnsafePointer<CChar>?
            XCTAssertTrue(CGPDFArrayGetName(array, 1, &kind))
            XCTAssertEqual(String(cString: try XCTUnwrap(kind)), "FitR")
            var values: [Double] = []
            for index in 2..<6 {
                var value: CGPDFReal = 0
                XCTAssertTrue(CGPDFArrayGetNumber(array, index, &value))
                values.append(Double(value))
            }
            rows.append(["title": text, "fitR": values, "fitRDecimal17": values.map { String(format: "%.17g", $0) }])
            rows += try outlineRows(node, depth: depth + 1)
            child = nil
            _ = CGPDFDictionaryGetDictionary(node, "Next", &child)
        }
        return rows
    }

    private func anchor(_ value: String = "00000000-0000-0000-0000-000000000001") throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "space", objectID: "document", id: UUID(uuidString: value)!)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "עיון בסוגיה — Hebrew / English", localeIdentifier: "he-IL", blocks: blocks)
    }

    private func originalSnapshot() throws -> PinkhaDocumentExportSnapshot {
        let a = try anchor()
        let source = "מקור מדויק בְּרָכָה"
        let marked = try PinkhaSemanticText(text: source)
            .capturing(a, range: NSRange(location: 0, length: source.utf16.count)).after
        let firstTitle = "פרק ראשון — בְּרָכָה"
        let deepTitle = "כותרת משנה ארוכה עם עברית מנוקדת בְּרָכָה ועם הסבר מקורי " +
            "שנמשך לאורך השורה אל השורה הבאה כדי לבדוק יעד יחיד לכותרת"
        let siblingTitle = "עיון נוסף באותו פרק"
        let lastTitle = "פרק שני — סיום"
        let children = (0..<40).map { "outline-note-\($0)" }
        var blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "heading-one", text: .init(text: firstTitle), style: .heading(1)),
            .init(id: "source", text: marked)
        ]
        for index in 0..<40 {
            blocks.append(try .init(id: "outline-body-\(index)",
                                   text: .init(text: "פסקה מקורית בגוף המסמך. שָׁלוֹם ובְּרָכָה, עיון ומקורות נוספים ללימוד הסוגיה.")))
        }
        blocks += [
            try .init(id: "heading-deep", text: .init(text: deepTitle), style: .heading(3)),
            try .init(id: "heading-sibling", text: .init(text: siblingTitle), style: .heading(2)),
            try .init(id: "heading-last", text: .init(text: lastTitle), style: .heading(1)),
            try .init(id: "note", text: .init(text: "כותרת בתוך הערה בלבד"), style: .heading(2),
                      children: children, footnoteAnchor: a)
        ]
        for id in children {
            blocks.append(try .init(id: id, text: .init(text: "תוכן מקורי של הערה ארוכה הנמשך בעמוד נוסף ושומר על ההפניה המדויקת.")))
        }
        let value = snapshot(blocks)
        return value
    }

    private func proofSnapshot() throws -> PinkhaDocumentExportSnapshot {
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
        return snapshot
    }

    private func mixedSnapshot() throws -> PinkhaDocumentExportSnapshot {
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
        return snapshot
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
}
#endif
