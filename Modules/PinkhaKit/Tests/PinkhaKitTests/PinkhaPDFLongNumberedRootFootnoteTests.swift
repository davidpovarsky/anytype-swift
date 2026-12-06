import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics)
import PDFKit
import CoreGraphics
import CryptoKit

/// Genuine numbered note roots on the unchanged original exporter. This new
/// baseline does not widen BoundedParagraph or alter the old negative inputs.
final class PinkhaPDFLongNumberedRootFootnoteTests: XCTestCase {
    private let pointed = "בְּרָכָה"
    private let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    private let firstWord = "תחילתהערהמקוננת"
    private let lastWord = "סיוםהערהמקוננת"
    private let descendant = "ילדלאחרשורשהערה"
    private let bodyTail = "סוףגוףמסמךמקורי"
    private let names = ["אור", "דרך", "ספר", "מים", "קול", "טל",
                         "גן", "הר", "ים", "בית", "שדה", "עץ"]

    private struct Fixture {
        let snapshot: PinkhaDocumentExportSnapshot
        let number: Int
        let listRoot: Bool
        let repetitions: Int
        let bodyTokens: [String]
        let noteTokens: [String]
        let expectedText: String
    }
    private struct Line {
        let page: Int
        let text: String
        let box: CGRect
    }
    private struct Marker {
        let token: String
        let page: PDFPage
        let pageIndex: Int
        let bounds: CGRect
        let line: Line
    }
    private struct Endpoint {
        let number: Int
        let kind: String
        let marker: Marker
    }
    private struct Link {
        let page: PDFPage
        let annotation: PDFAnnotation
        let destination: PDFDestination
        let endpoint: Int
    }
    private struct Witness {
        let rootLines: [Line]
        let pageCount: Int
    }

    private func sourceText(_ repetitions: Int) -> String {
        firstWord + " " + String(repeating: unit, count: repetitions) + lastWord
    }

    private func fixture(number: Int, listRoot: Bool, repetitions: Int) throws -> Fixture {
        precondition(number == 1 || number == 12)
        var body: [PinkhaAuthoringBlock] = []
        var notes: [PinkhaAuthoringBlock] = []
        var bodyTokens: [String] = [], noteTokens: [String] = []
        var expectedBody = "", expectedNotes = ""
        for index in 1...number {
            let bodyToken = "עוגן" + names[index - 1] + "מקורי"
            let noteToken = index == number ? firstWord : "שורש" + names[index - 1] + "מקורי"
            bodyTokens.append(bodyToken); noteTokens.append(noteToken)
            let text = bodyToken + " הפניה מקורית."
            let uuid = try XCTUnwrap(UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", index)))
            let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document", id: uuid)
            let marked = try PinkhaSemanticText(text: text).capturing(anchor,
                range: (text as NSString).range(of: bodyToken, options: .literal)).after
            body.append(.init(id: "numbered-root-reference-\(index)", text: marked, direction: .rightToLeft))
            let rootText = index == number ? sourceText(repetitions) : noteToken
            let style: PinkhaAuthoringBlockStyle = index == number && listRoot ? .numbered(7) : .paragraph
            notes.append(try .init(id: "numbered-root-note-\(index)", text: .init(text: rootText),
                style: style, children: index == number ? ["numbered-root-descendant"] : [],
                direction: .rightToLeft, footnoteAnchor: anchor))
            expectedBody += bodyToken + String(index) + " הפניה מקורית.\n"
            expectedNotes += "\(index). " + (index == number && listRoot ? "7. " : "") + rootText + "\n"
        }
        body.append(try .init(id: "numbered-root-body-tail", text: .init(text: bodyTail), direction: .rightToLeft))
        notes.append(try .init(id: "numbered-root-descendant", text: .init(text: descendant), direction: .rightToLeft))
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: body + notes)
        return Fixture(snapshot: snapshot, number: number, listRoot: listRoot, repetitions: repetitions,
            bodyTokens: bodyTokens, noteTokens: noteTokens,
            expectedText: expectedBody + bodyTail + "\n" + expectedNotes + descendant + "\n")
    }

    func testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks() throws {
        try verifyOriginalRoute(number: 1)
    }

    func testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks() throws {
        try verifyOriginalRoute(number: 12)
    }

    private func verifyOriginalRoute(number: Int) throws {
        let originalLong = sourceText(200)
        XCTAssertEqual(originalLong.utf16.count, 12430)
        XCTAssertEqual(nrSHA(Data(originalLong.utf8)),
                       "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        for listRoot in [false, true] {
            let short = try fixture(number: number, listRoot: listRoot, repetitions: 16)
            let long = try fixture(number: number, listRoot: listRoot, repetitions: 200)
            // These original short roots cannot enter the >4096 bounded path.
            XCTAssertLessThan(sourceText(16).utf16.count + "\(number). 7. \n".utf16.count, 4096)
            let sourceBytes = long.snapshot.blocks.map { Data($0.text.text.utf8) }
            let sourceIDs = long.snapshot.blocks.map { Data($0.id.utf8) }
            let sourceStyles = long.snapshot.blocks.map(\.style)
            let sourceChildren = long.snapshot.blocks.map(\.children)
            for legacy in [false, true] {
                let name = "numbered-root-\(number)-" + (listRoot ? "list7-" : "plain-") +
                    (legacy ? "legacy" : "modern")
                let original = try PinkhaPDFExport.data(for: short.snapshot, legacyTags: legacy)
                let control = try verify(original, fixture: short, artifact: name + "-short")
                do {
                    let data = try PinkhaPDFExport.data(for: long.snapshot, legacyTags: legacy)
                    let actual = try verify(data, fixture: long, artifact: name + "-long")
                    XCTAssertGreaterThan(actual.pageCount, 1)
                    XCTAssertGreaterThanOrEqual(control.rootLines.count, 5)
                    XCTAssertGreaterThanOrEqual(actual.rootLines.count, 5)
                    guard control.rootLines.count >= 5, actual.rootLines.count >= 5 else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    var comparisons: [[String: Any]] = []
                    for index in 0..<4 {
                        let a = actual.rootLines[index], b = control.rootLines[index]
                        XCTAssertEqual(Data(a.text.utf8), Data(b.text.utf8),
                                       "Original first-line and continuation text, line \(index)")
                        for (value, expected) in [(a.box.minX, b.box.minX),
                                                  (a.box.width, b.box.width),
                                                  (a.box.height, b.box.height)] {
                            XCTAssertEqual(value, expected, accuracy: 0.05,
                                           "Original prefix/continuation horizontal geometry, line \(index)")
                        }
                        comparisons.append(["line": index, "original": nrLine(b), "actual": nrLine(a)])
                    }
                    try saveJSON(["number": number, "originalRootListNumber": listRoot ? 7 : 0,
                        "firstFourOriginalLines": comparisons, "horizontalTolerance": 0.05,
                        "yAndLongPaginationParity": "NOT_ASSERTED",
                        "allLongGlyphAndPaintingOracle": "NOT_CAPTURED",
                        "copy804": "OPEN", "color69": "OPEN"], name: name + "-short-control-comparison.json")
                } catch {
                    try saveJSON(["number": number, "listRoot": listRoot, "legacy": legacy,
                        "sourceUTF8SHA256": nrSHA(Data(originalLong.utf8)),
                        "error": String(describing: error), "nativeRouteAccepted": false],
                        name: name + "-long-error.json")
                    XCTFail("The complete original numbered root must export, number=\(number), list=\(listRoot), legacy=\(legacy): \(error)")
                }
            }
            XCTAssertEqual(long.snapshot.blocks.map { Data($0.text.text.utf8) }, sourceBytes)
            XCTAssertEqual(long.snapshot.blocks.map { Data($0.id.utf8) }, sourceIDs)
            XCTAssertEqual(long.snapshot.blocks.map(\.style), sourceStyles)
            XCTAssertEqual(long.snapshot.blocks.map(\.children), sourceChildren)
        }
    }

    private func marker(_ token: String, document: PDFDocument) throws -> Marker {
        let matches = document.findString(token, withOptions: [])
        XCTAssertEqual(matches.count, 1, token)
        guard matches.count == 1 else { throw PinkhaDocumentExportError.exportFailed }
        let selection = matches[0]
        XCTAssertEqual(selection.pages.count, 1, token)
        XCTAssertEqual(selection.string.map { Data($0.utf8) }, Data(token.utf8), token)
        let page = try XCTUnwrap(selection.pages.first)
        let bounds = selection.bounds(for: page)
        try finite(bounds, page: page)
        let nativeLine = try XCTUnwrap(page.selectionForLine(at: CGPoint(x: bounds.midX, y: bounds.midY)))
        let lineText = try XCTUnwrap(nativeLine.string)
        XCTAssertNotEqual((lineText as NSString).range(of: token, options: .literal).location, NSNotFound, token)
        let lineBounds = nativeLine.bounds(for: page)
        try finite(lineBounds, page: page)
        XCTAssertTrue(lineBounds.intersects(bounds))
        return Marker(token: token, page: page, pageIndex: document.index(for: page), bounds: bounds,
            line: Line(page: document.index(for: page), text: lineText, box: lineBounds))
    }

    private func finite(_ rect: CGRect, page: PDFPage) throws {
        guard rect.minX.isFinite, rect.minY.isFinite, rect.maxX.isFinite, rect.maxY.isFinite,
              !rect.isEmpty, page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(rect) else {
            XCTFail("Every actual native line/selection must have finite in-page geometry")
            throw PinkhaDocumentExportError.exportFailed
        }
    }

    private func assertOrder(_ values: [Marker]) {
        for pair in zip(values, values.dropFirst()) {
            XCTAssertLessThanOrEqual(pair.0.pageIndex, pair.1.pageIndex)
            if pair.0.pageIndex == pair.1.pageIndex {
                XCTAssertGreaterThan(pair.0.line.box.minY, pair.1.line.box.minY,
                                     "Original marker order \(pair.0.token) → \(pair.1.token)")
            }
        }
    }

    private func verify(_ data: Data, fixture: Fixture, artifact: String) throws -> Witness {
        try save(data, name: artifact + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        let document = try XCTUnwrap(PDFDocument(data: data))
        XCTAssertFalse(document.isEncrypted)
        XCTAssertGreaterThan(document.pageCount, 0)
        XCTAssertLessThan(document.pageCount, 32)
        let tags = try taggedSnapshot(data)
        let actual = try XCTUnwrap(tags["actualText"] as? [String]).joined()
        XCTAssertEqual(Data(actual.utf8), Data(fixture.expectedText.utf8),
                       "Complete original body, each generated number/list prefix, root text and descendant in original tagged order")
        let roles = try XCTUnwrap(tags["roles"] as? [String])
        XCTAssertEqual(roles.filter { $0 == "Document" }.count, 1)
        XCTAssertTrue(roles.allSatisfy { $0 == "Document" || $0 == "Span" })

        let bodies = try (fixture.bodyTokens + [bodyTail]).map { try marker($0, document: document) }
        let roots = try fixture.noteTokens.map { try marker($0, document: document) }
        let end = try marker(lastWord, document: document)
        let child = try marker(descendant, document: document)
        // Thirteen single body paragraphs fit above the original maximum note
        // reserve. This real page-membership premise is checked, not assumed.
        for value in bodies { XCTAssertEqual(value.pageIndex, 0) }
        assertOrder(bodies)
        assertOrder(roots + [child])
        let start = try XCTUnwrap(roots.last)
        XCTAssertLessThanOrEqual(start.pageIndex, end.pageIndex)
        XCTAssertLessThanOrEqual(end.pageIndex, child.pageIndex)
        if end.pageIndex == child.pageIndex { XCTAssertGreaterThan(end.line.box.minY, child.line.box.minY) }

        var lines: [Line] = []
        for pageIndex in start.pageIndex...end.pageIndex {
            let page = try XCTUnwrap(document.page(at: pageIndex))
            let full = try XCTUnwrap(page.selection(for: page.bounds(for: .mediaBox)))
            for selection in full.selectionsByLine() {
                let box = selection.bounds(for: page)
                if pageIndex == start.pageIndex && box.midY > start.line.box.midY + 0.05 { continue }
                if pageIndex == end.pageIndex && box.midY < end.line.box.midY - 0.05 { continue }
                try finite(box, page: page)
                let text = try XCTUnwrap(selection.string)
                let row = Line(page: pageIndex, text: text, box: box)
                if !lines.contains(where: { $0.page == row.page && $0.box == row.box &&
                                             Data($0.text.utf8) == Data(row.text.utf8) }) {
                    lines.append(row)
                }
            }
        }
        lines.sort { $0.page == $1.page ? $0.box.midY > $1.box.midY : $0.page < $1.page }
        XCTAssertFalse(lines.isEmpty)
        let first = try XCTUnwrap(lines.first), last = try XCTUnwrap(lines.last)
        XCTAssertNotEqual((first.text as NSString).range(of: firstWord, options: .literal).location, NSNotFound)
        XCTAssertNotEqual((last.text as NSString).range(of: lastWord, options: .literal).location, NSNotFound)
        for pair in zip(lines, lines.dropFirst()) where pair.0.page == pair.1.page {
            XCTAssertGreaterThan(pair.0.box.midY, pair.1.box.midY)
            XCTAssertFalse(pair.0.box.intersects(pair.1.box), "Native root lines must not overlap")
        }
        let noteLines = roots.dropLast().map(\.line) + lines + [child.line]
        for body in bodies {
            for line in noteLines where body.pageIndex == line.page {
                XCTAssertFalse(body.line.box.intersects(line.box), "Original body and note lines must not overlap")
            }
        }

        let words = document.findString(pointed, withOptions: [])
        XCTAssertEqual(words.count, fixture.repetitions)
        var wordRecords: [[String: Any]] = []
        for word in words {
            XCTAssertEqual(word.pages.count, 1)
            let page = try XCTUnwrap(word.pages.first)
            let box = word.bounds(for: page)
            try finite(box, page: page)
            let index = document.index(for: page)
            XCTAssertTrue(lines.contains { $0.page == index && $0.box.intersects(box) })
            wordRecords.append(["page": index, "bounds": nrRect(box),
                "selectedUTF8": word.string.map { nrHex(Data($0.utf8)) } as Any? ?? NSNull(),
                "exactSourceUTF8": word.string.map { Data($0.utf8) == Data(pointed.utf8) } as Any? ?? NSNull()])
        }

        var endpoints: [Endpoint] = []
        for index in 0..<fixture.number {
            endpoints.append(Endpoint(number: index + 1, kind: "body-reference", marker: bodies[index]))
            endpoints.append(Endpoint(number: index + 1, kind: "root-note-number", marker: roots[index]))
        }
        var links: [Link] = [], pageRecords: [[String: Any]] = []
        for index in 0..<document.pageCount {
            let page = try XCTUnwrap(document.page(at: index))
            pageRecords.append(["page": index,
                "nativeTextUTF8": page.string.map { nrHex(Data($0.utf8)) } as Any? ?? NSNull()])
            for annotation in page.annotations {
                XCTAssertNil(annotation.url, "No source URL exists in this original fixture")
                let destination = try XCTUnwrap(annotation.destination)
                XCTAssertTrue(destination.point.x.isFinite && destination.point.y.isFinite)
                let identities = endpoints.indices.filter {
                    endpoints[$0].marker.page === page &&
                    endpoints[$0].marker.line.box.intersects(annotation.bounds)
                }
                XCTAssertEqual(identities.count, 1)
                let endpoint = try XCTUnwrap(identities.first)
                let nativeDigits = try XCTUnwrap(page.selection(for: annotation.bounds)?.string).filter(\.isNumber)
                XCTAssertEqual(Data(nativeDigits.utf8), Data(String(endpoints[endpoint].number).utf8))
                links.append(Link(page: page, annotation: annotation, destination: destination, endpoint: endpoint))
            }
        }
        XCTAssertEqual(links.count, 2 * fixture.number)
        XCTAssertEqual(links.map(\.endpoint).sorted(), Array(endpoints.indices))
        var edges: [[Int]] = [], annotations: [[String: Any]] = []
        for (index, link) in links.enumerated() {
            let targets = links.indices.filter {
                $0 != index && links[$0].annotation !== link.annotation &&
                links[$0].page === link.destination.page &&
                links[$0].annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(link.destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let targetIndex = try XCTUnwrap(targets.first)
            let target = links[targetIndex]
            XCTAssertTrue(target.destination.page === link.page)
            XCTAssertTrue(link.annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.destination.point))
            let sourceIdentity = endpoints[link.endpoint], targetIdentity = endpoints[target.endpoint]
            XCTAssertEqual(sourceIdentity.number, targetIdentity.number)
            XCTAssertNotEqual(sourceIdentity.kind, targetIdentity.kind)
            edges.append([index, targetIndex])
            annotations.append(["index": index, "number": sourceIdentity.number, "kind": sourceIdentity.kind,
                "page": document.index(for: link.page), "bounds": nrRect(link.annotation.bounds),
                "destinationPage": link.destination.page.map { document.index(for: $0) } ?? -1,
                "destinationPoint": [Double(link.destination.point.x), Double(link.destination.point.y)]])
        }
        for edge in edges { XCTAssertTrue(edges.contains([edge[1], edge[0]])) }
        let record: [String: Any] = ["number": fixture.number, "originalListRoot": fixture.listRoot,
            "repetitions": fixture.repetitions, "source": fixture.snapshot.blocks.map {
                ["idUTF8": nrHex(Data($0.id.utf8)), "textUTF8": nrHex(Data($0.text.text.utf8)),
                 "children": $0.children, "style": String(describing: $0.style)] as [String: Any]
            }, "expectedTaggedUTF8": nrHex(Data(fixture.expectedText.utf8)),
            "tags": tags, "pages": pageRecords, "rootLines": lines.map(nrLine),
            "pointedWords": wordRecords, "annotations": annotations, "reciprocalEdges": edges,
            "plainRootContinuation": "Original paragraph style; no generated hanging-indent assumption",
            "numberedListContinuation": "Original combined note/list prefix, compared to genuine short export",
            "copy804": "OPEN; raw native output recorded without normalization",
            "color69": "OPEN", "allLongGlyphAndPaintingOracle": "NOT_CAPTURED"]
        try saveJSON(record, name: artifact + "-fidelity.json")
        print("PDF_NUMBERED_ROOT number=\(fixture.number) list=\(fixture.listRoot) repetitions=\(fixture.repetitions) pages=\(document.pageCount) words=\(words.count) links=\(links.count)")
        return Witness(rootLines: lines, pageCount: document.pageCount)
    }

    private func taggedSnapshot(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(document.catalog), "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [CGPDFDictionaryRef] = []
        var roles: [String] = [], parents: [Int] = [], text: [String] = [], alternatives: [String] = []
        var nodeActual: [Any] = []
        func children(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
                var role: UnsafePointer<CChar>?, type: UnsafePointer<CChar>?
                if CGPDFDictionaryGetName(value, "S", &role) { return [value] }
                if CGPDFDictionaryGetName(value, "Type", &type), let type, String(cString: type) == "MCR" { return [] }
                throw PinkhaDocumentExportError.exportFailed
            case .array:
                var value: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
                var result: [CGPDFDictionaryRef] = []
                for index in 0..<CGPDFArrayGetCount(value) {
                    var item: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(value, index, &item) else { throw PinkhaDocumentExportError.exportFailed }
                    result += try children(item, depth: depth + 1)
                }
                return result
            case .integer, .null: return []
            default: throw PinkhaDocumentExportError.exportFailed
            }
        }
        func walk(_ value: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 16, nodes.count < 4096, !nodes.contains(where: { $0 == value }) else { throw PinkhaDocumentExportError.exportFailed }
            var role: UnsafePointer<CChar>?, p: CGPDFDictionaryRef?, k: CGPDFObjectRef?, original: CGPDFStringRef?, alternative: CGPDFStringRef?
            guard CGPDFDictionaryGetName(value, "S", &role), let role else { throw PinkhaDocumentExportError.exportFailed }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &p)); XCTAssertEqual(p, parent)
            parents.append(nodes.firstIndex(where: { $0 == parent }) ?? -1)
            nodes.append(value); roles.append(String(cString: role))
            if CGPDFDictionaryGetString(value, "ActualText", &original), let original {
                let exact = try XCTUnwrap(CGPDFStringCopyTextString(original) as String?)
                text.append(exact); nodeActual.append(exact)
            } else { nodeActual.append(NSNull()) }
            if String(cString: role) == "Figure" {
                XCTAssertTrue(CGPDFDictionaryGetString(value, "Alt", &alternative))
                alternatives.append(try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(alternative)) as String?))
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var childrenValue: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &childrenValue)
        for child in try children(childrenValue) { try walk(child, parent: root, depth: 0) }
        return ["roles": roles, "parentIndices": parents, "actualText": text,
                "nodeActualText": nodeActual, "figureAlternatives": alternatives]
    }


    private func nrLine(_ line: Line) -> [String: Any] {
        ["page": line.page, "nativeTextUTF8": nrHex(Data(line.text.utf8)), "bounds": nrRect(line.box)]
    }
    private func save(_ data: Data, name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name))
        }
    }
    private func saveJSON(_ value: Any, name: String) throws {
        try save(JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted]), name: name)
    }
}
private func nrSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func nrHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func nrRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
#endif
