import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(ImageIO)
import PDFKit
import CoreGraphics
import CoreText
import ImageIO
import CryptoKit

/// Genuine whole-document product baselines on the unchanged qualified writer.
/// No test-only unbounded constructor or replacement paragraph is used here.
final class PinkhaPDFHebrewPunctuationTests: XCTestCase {
    private struct PunctuationCase {
        let id: String
        let scalar: UInt32
        let phrase: String
        let unitUTF16: Int
        let firstOffset: Int
        let shortUTF16: Int
        let shortSHA256: String
        let longUTF16: Int
        let longSHA256: String
    }
    private struct NativeLine {
        let page: Int
        let text: String
        let bounds: CGRect
    }
    private struct Marker {
        let page: PDFPage
        let pageIndex: Int
        let bounds: CGRect
        let lineBounds: CGRect
        let lineText: String
    }

    private static let cases: [PunctuationCase] = [
        .init(id: "maqaf-05be", scalar: 0x05BE, phrase: "דברי\u{05BE}תורה",
              unitUTF16: 72, firstOffset: 81,
              shortUTF16: 102, shortSHA256: "8109ecfdae759aa54a1590a3582d5dd861fc3474b63792c0de78580b1abf9547",
              longUTF16: 14430, longSHA256: "3351b6c4608f1bfaafe63c855ed2af7a29c20848c50b2af9d5191c8159a9f5a1"),
        .init(id: "paseq-05c0", scalar: 0x05C0, phrase: "דברי \u{05C0} תורה",
              unitUTF16: 74, firstOffset: 82,
              shortUTF16: 104, shortSHA256: "22f3dda0719434ad3ccd2005281b001c18916809e75c7c1d11e8bcfba12208c7",
              longUTF16: 14830, longSHA256: "74909d4cedbe80810daa5fea894a281e3e689794471811ed072e2cab547545a2"),
        .init(id: "sof-pasuq-05c3", scalar: 0x05C3, phrase: "דברי תורה\u{05C3}",
              unitUTF16: 73, firstOffset: 86,
              shortUTF16: 103, shortSHA256: "e1eb3acb4bb1a00379ccaee01f52b83aa7b0976c85335911d1bdee8cf2fa2c19",
              longUTF16: 14630, longSHA256: "8e16454870030651b2fd125c386cc6552e9eec438bf5ce03f5edcbd80bc55e1b"),
        .init(id: "geresh-05f3", scalar: 0x05F3, phrase: "ר\u{05F3} אומר",
              unitUTF16: 70, firstOffset: 78,
              shortUTF16: 100, shortSHA256: "b2b98a8ae72b1eaaa8d1033d48735d0c4e055508670370fa584c7072df6c7c35",
              longUTF16: 14030, longSHA256: "323d9c74bfb8325234464752a7360afe2f55b1b6c7509ac419de835e2781612d"),
        .init(id: "gershayim-05f4", scalar: 0x05F4, phrase: "רש\u{05F4}י אומר",
              unitUTF16: 72, firstOffset: 79,
              shortUTF16: 102, shortSHA256: "f93977b3343a8ab9b1f266e6eed5e8e757b8b5586b8839506115a162be03236a",
              longUTF16: 14430, longSHA256: "f5a7801953a1aabc0bfc979efd482b778c26311b03d75626ce4c886251432702")
    ]
    private let firstWord = "תחילתפיסוקמקורי"
    private let lastWord = "סיוםפיסוקמקורי"
    private let pointed = "בְּרָכָה"
    private let reference = "מראהמקוםמקורי קריאהמקורית אחרי התמונה."
    private let referenced = "מראהמקוםמקורי1 קריאהמקורית אחרי התמונה."
    private let tail = "סיוםמסמךמקורי"
    private let note = "נוסחהערהמקורית."
    private let tableTail = "סיוםתאגופימקורי"
    private let imageName = "original-hebrew-punctuation.png"
    private let external = URL(string: "https://example.org/pinkha/original?view=punctuation&source=original#reference")!

    private func sourceText(_ punctuation: PunctuationCase, repetitions: Int) -> String {
        let unit = "תוכן פסקה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה " +
            punctuation.phrase + ". "
        return firstWord + " " + String(repeating: unit, count: repetitions) + lastWord
    }

    func testOriginalLongHebrewPunctuationBodyDocuments() throws {
        try runOriginalCases(table: false)
    }

    func testOriginalLongHebrewPunctuationCanonicalTableCells() throws {
        try runOriginalCases(table: true)
    }

    private func runOriginalCases(table: Bool) throws {
        let route = table ? "table" : "body"
        var outcomes: [[String: Any]] = []
        var shortAttempts = 0, longAttempts = 0
        for punctuation in Self.cases {
            for legacy in [false, true] {
                try Task.checkCancellation()
                let mode = legacy ? "legacy" : "modern"
                let stem = route + "-" + punctuation.id + "-" + mode
                let short = try snapshot(punctuation, repetitions: 1, table: table)
                let long = try snapshot(punctuation, repetitions: 200, table: table)
                let shortBefore = try hpJSON(sourceRecord(short))
                let longBefore = try hpJSON(sourceRecord(long))
                let shortInput = try inputWitness(punctuation, repetitions: 1, table: table, snapshot: short)
                let longInput = try inputWitness(punctuation, repetitions: 200, table: table, snapshot: long)
                try saveJSON(["short": shortInput, "long": longInput,
                    "shortSource": sourceRecord(short), "longSource": sourceRecord(long)],
                    name: stem + "-inputs.json")
                shortAttempts += 1
                do {
                    let control = try PinkhaPDFExport.data(for: short, legacyTags: legacy)
                    try verify(control, punctuation: punctuation, repetitions: 1,
                               table: table, artifact: stem + "-short")
                    outcomes.append(["case": punctuation.id, "legacy": legacy,
                        "repetitions": 1, "exportReturned": true,
                        "defaultWholeTypesetterReturnedNil": shortInput["defaultWholeTypesetterReturnedNil"]!])
                    print("PDF_HEBREW_PUNCTUATION_CASE route=\(route) case=\(punctuation.id) mode=\(mode) repetitions=1 export=returned")
                } catch {
                    let failure = failureRecord(error, route: route, punctuation: punctuation,
                        legacy: legacy, repetitions: 1, input: shortInput)
                    outcomes.append(failure)
                    try saveJSON(failure, name: stem + "-short-error.json")
                    XCTFail("The genuine short punctuation control must export: \(route) \(punctuation.id) \(mode): \(error)")
                    XCTAssertEqual(try hpJSON(sourceRecord(short)), shortBefore)
                    XCTAssertEqual(try hpJSON(sourceRecord(long)), longBefore)
                    // A failed genuine short premise never becomes long-export credit.
                    continue
                }
                XCTAssertEqual(try hpJSON(sourceRecord(short)), shortBefore)
                longAttempts += 1
                do {
                    let data = try PinkhaPDFExport.data(for: long, legacyTags: legacy)
                    try verify(data, punctuation: punctuation, repetitions: 200,
                               table: table, artifact: stem + "-long")
                    outcomes.append(["case": punctuation.id, "legacy": legacy,
                        "repetitions": 200, "exportReturned": true,
                        "defaultWholeTypesetterReturnedNil": longInput["defaultWholeTypesetterReturnedNil"]!])
                    print("PDF_HEBREW_PUNCTUATION_CASE route=\(route) case=\(punctuation.id) mode=\(mode) repetitions=200 export=returned")
                } catch {
                    let failure = failureRecord(error, route: route, punctuation: punctuation,
                        legacy: legacy, repetitions: 200, input: longInput)
                    outcomes.append(failure)
                    try saveJSON(failure, name: stem + "-long-error.json")
                    // This product expectation remains red when the original writer
                    // refuses. No default-whole refusal or future fix is fabricated.
                    XCTFail("The complete original punctuation document must export: \(route) \(punctuation.id) \(mode): \(error)")
                    print("PDF_HEBREW_PUNCTUATION_CASE route=\(route) case=\(punctuation.id) mode=\(mode) repetitions=200 export=threw error=\(error)")
                }
                XCTAssertEqual(try hpJSON(sourceRecord(long)), longBefore)
            }
        }
        XCTAssertEqual(shortAttempts, 10)
        XCTAssertEqual(longAttempts, 10, "Every short control must support its corresponding genuine long attempt")
        try saveJSON(["route": route, "shortAttempts": shortAttempts, "longAttempts": longAttempts,
            "outcomes": outcomes, "copy804": "OPEN", "color69": "OPEN",
            "wholePDFGlyphAndRGBAComparison": "NOT_CAPTURED", "nativeReferenceCapture": false],
            name: route + "-all-outcomes.json")
    }

    private func failureRecord(_ error: Error, route: String, punctuation: PunctuationCase,
                               legacy: Bool, repetitions: Int, input: [String: Any]) -> [String: Any] {
        let unsupported: Bool
        let reason: Any
        if case PinkhaDocumentExportError.unsupportedBlock(let message) = error {
            unsupported = true; reason = message
        } else {
            unsupported = false; reason = NSNull()
        }
        return ["route": route, "case": punctuation.id, "legacy": legacy,
            "repetitions": repetitions, "exportReturned": false,
            "errorType": String(reflecting: type(of: error)),
            "error": String(describing: error), "unsupportedBlock": unsupported, "reason": reason,
            "sourceSHA256": input["sourceSHA256"]!,
            "defaultWholeTypesetterReturnedNil": input["defaultWholeTypesetterReturnedNil"]!]
    }

    private func sourceRecord(_ snapshot: PinkhaDocumentExportSnapshot) -> [[String: Any]] {
        snapshot.blocks.map { block in
            ["idUTF8": hpHex(Data(block.id.utf8)), "textUTF8": hpHex(Data(block.text.text.utf8)),
             "childrenUTF8": block.children.map { hpHex(Data($0.utf8)) },
             "style": String(describing: block.style), "direction": String(describing: block.direction),
             "alignment": String(describing: block.alignment),
             "inlineStyles": block.inlineStyles.map {
                ["range": [$0.range.location, $0.range.length], "styles": String(describing: $0.styles),
                 "linkUTF8": $0.link.map { hpHex(Data($0.absoluteString.utf8)) } as Any? ?? NSNull()] as [String: Any]
             }] as [String: Any]
        }
    }

    private func inputWitness(_ punctuation: PunctuationCase, repetitions: Int, table: Bool,
                              snapshot: PinkhaDocumentExportSnapshot) throws -> [String: Any] {
        guard repetitions == 1 || repetitions == 200 else { throw PinkhaDocumentExportError.exportFailed }
        let text = sourceText(punctuation, repetitions: repetitions)
        let expectedLength = repetitions == 1 ? punctuation.shortUTF16 : punctuation.longUTF16
        let expectedSHA = repetitions == 1 ? punctuation.shortSHA256 : punctuation.longSHA256
        let offsets = text.utf16.enumerated().compactMap {
            $0.element == UInt16(punctuation.scalar) ? $0.offset : nil
        }
        let expectedOffsets = (0..<repetitions).map { punctuation.firstOffset + $0 * punctuation.unitUTF16 }
        XCTAssertEqual(text.utf16.count, expectedLength)
        XCTAssertEqual(hpSHA(Data(text.utf8)), expectedSHA)
        XCTAssertEqual(offsets, expectedOffsets)
        XCTAssertEqual(text.unicodeScalars.count, text.utf16.count, "All frozen source scalars are BMP")
        let additional = Set(text.unicodeScalars.map(\.value).filter { scalar in
            switch scalar {
            case 0x05D0...0x05EA, 0x0591...0x05BD, 0x05BF, 0x05C1...0x05C2,
                 0x05C4...0x05C5, 0x05C7, 0x20, 0x2E: return false
            default: return true
            }
        })
        XCTAssertEqual(additional, Set([punctuation.scalar]),
                       "The only unqualified scalar is the exact punctuation under test")
        guard text.utf16.count == expectedLength, hpSHA(Data(text.utf8)) == expectedSHA,
              offsets == expectedOffsets, additional == Set([punctuation.scalar]) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let targetID = table ? "long-body-cell" : "original-long-body"
        let targets = snapshot.blocks.filter { $0.id == targetID }
        XCTAssertEqual(targets.count, 1)
        let target = try XCTUnwrap(targets.first)
        XCTAssertEqual(Data(target.text.text.utf8), Data(text.utf8))
        XCTAssertTrue(target.inlineStyles.isEmpty)
        guard case .paragraph = target.style else { throw PinkhaDocumentExportError.exportFailed }
        let original = hpOriginalParagraph(target)
        XCTAssertEqual(Data(original.string.utf8), Data((text + "\n").utf8))
        XCTAssertEqual(original.length, expectedLength + 1)
        // Observe the original default constructor; never force a long nil result.
        // The real full-document route below still makes its own original call.
        let defaultWhole = CTTypesetterCreateWithAttributedStringAndOptions(original, nil)
        if repetitions == 1 {
            XCTAssertLessThan(original.length, 4096)
            XCTAssertNotNil(defaultWhole, "The genuine short input must retain the original whole route")
        } else {
            XCTAssertGreaterThan(original.length, 4096)
        }
        let font = hpOriginalFont()
        return ["case": punctuation.id, "scalar": String(format: "U+%04X", punctuation.scalar),
            "phraseUTF8": hpHex(Data(punctuation.phrase.utf8)), "sourceUTF8": hpHex(Data(text.utf8)),
            "sourceSHA256": expectedSHA, "sourceUTF16Length": expectedLength,
            "sourceUTF8Bytes": Data(text.utf8).count, "scalarUTF16Offsets": offsets,
            "paragraphUTF16Length": original.length,
            "paragraphSHA256": hpSHA(Data(original.string.utf8)),
            "sourceIDUTF8": hpHex(Data(targetID.utf8)),
            "defaultWholeTypesetterReturnedNil": defaultWhole == nil,
            "originalFontPostScriptName": CTFontCopyPostScriptName(font) as String,
            "originalFontSize": Double(CTFontGetSize(font)),
            "fontDescriptor": String(describing: CTFontDescriptorCopyAttributes(CTFontCopyFontDescriptor(font))),
            "paragraphProfile": ["fontSize": 12, "paragraphSpacing": 8, "lineSpacing": 3,
                "headIndent": 0, "firstLineHeadIndent": 0, "tailIndent": 0],
            "separateOriginalLFWithoutForeground": true,
            "productionUnboundedOption": false, "nativeOracleCapture": false]
    }

    private func image() throws -> PinkhaAuthoringImage {
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 32, height: 16,
            bitsPerComponent: 8, bytesPerRow: 32 * 4, space: colorSpace,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 32, height: 16))
        let original = try XCTUnwrap(context.makeImage())
        let output = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(
            output as CFMutableData, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, original, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return try PinkhaAuthoringImage(nativeObjectID: "original-punctuation-file",
            fileName: imageName, data: output as Data)
    }

    private func snapshot(_ punctuation: PunctuationCase, repetitions: Int, table: Bool) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000003")!)
        let marked = try PinkhaSemanticText(text: reference).capturing(anchor,
            range: (reference as NSString).range(of: "מראהמקוםמקורי")).after
        var blocks: [PinkhaAuthoringBlock] = []
        if table {
            let grid = PinkhaAuthoringTable(columnIDs: ["long-body-column", "blank-body-column"], rows: [
                .init(id: "long-body-header", isHeader: true, cellBlockIDs: ["long-body-cell", "blank-body-cell"]),
                .init(id: "long-body-tail-row", isHeader: false, cellBlockIDs: ["body-tail-cell", nil])
            ])
            blocks.append(try .init(id: "original-long-body-table", text: .init(text: ""),
                children: grid.materializedCellBlockIDs, direction: .rightToLeft, table: grid))
            blocks.append(try .init(id: "long-body-cell", text: .init(text: sourceText(punctuation, repetitions: repetitions)),
                direction: .rightToLeft))
            blocks.append(try .init(id: "blank-body-cell", text: .init(text: ""), direction: .rightToLeft))
            blocks.append(try .init(id: "body-tail-cell", text: .init(text: tableTail), direction: .rightToLeft))
        } else {
            blocks.append(try .init(id: "original-long-body", text: .init(text: sourceText(punctuation, repetitions: repetitions)),
                direction: .rightToLeft))
        }
        blocks.append(try .init(id: "original-body-image", text: .init(text: ""), direction: .rightToLeft,
            image: image()))
        blocks.append(.init(id: "original-body-reference", text: marked,
            inlineStyles: [.init(range: (reference as NSString).range(of: "קריאהמקורית"),
                                 styles: [.bold, .underline], link: external)], direction: .rightToLeft))
        blocks.append(try .init(id: "original-body-tail", text: .init(text: tail), direction: .rightToLeft))
        blocks.append(try .init(id: "original-body-note", text: .init(text: note),
            direction: .rightToLeft, footnoteAnchor: anchor))
        return .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: blocks)
    }

    private func verify(_ data: Data, punctuation: PunctuationCase, repetitions: Int, table: Bool, artifact: String) throws {
        try save(data, name: artifact + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        XCTAssertGreaterThan(pdf.pageCount, 0)
        XCTAssertLessThan(pdf.pageCount, 32)
        if repetitions == 200 { XCTAssertGreaterThan(pdf.pageCount, 1) }
        let tags = try taggedSnapshot(data)
        let roles = try XCTUnwrap(tags["roles"] as? [String])
        let actual = try XCTUnwrap(tags["actualText"] as? [String]).joined()
        let nodeTexts = try XCTUnwrap(tags["nodeActualText"] as? [Any])
        let parentIndices = try XCTUnwrap(tags["parentIndices"] as? [Int])
        let documentIndex = try XCTUnwrap(roles.indices.first { roles[$0] == "Document" })
        XCTAssertEqual(roles.filter { $0 == "Document" }.count, 1)
        let figureIndex = try XCTUnwrap(roles.indices.first { roles[$0] == "Figure" })
        XCTAssertEqual(parentIndices[figureIndex], documentIndex)
        XCTAssertEqual(parentIndices[documentIndex], -1)
        let beforeFigure = nodeTexts[..<figureIndex].compactMap { $0 as? String }.joined()
        let afterFigure = nodeTexts[(figureIndex + 1)...].compactMap { $0 as? String }.joined()
        let bodyBeforeImage = sourceText(punctuation, repetitions: repetitions) + "\n" +
            (table ? "\n" + tableTail + "\n" : "")
        let bodyAfterImage = referenced + "\n" + tail + "\n1. " + note + "\n"
        XCTAssertEqual(Data(beforeFigure.utf8), Data(bodyBeforeImage.utf8),
                       "The original Figure follows the complete body/table")
        XCTAssertEqual(Data(afterFigure.utf8), Data(bodyAfterImage.utf8),
                       "The original Figure precedes the original reference and following content")
        let expected = sourceText(punctuation, repetitions: repetitions) + "\n" +
            (table ? "\n" + tableTail + "\n" : "") +
            referenced + "\n" + tail + "\n1. " + note + "\n"
        XCTAssertEqual(Data(actual.utf8), Data(expected.utf8),
                       "Every original source byte, sole authorized note marker, blank cell and note prefix")
        XCTAssertEqual(roles.filter { $0 == "Figure" }.count, 1)
        XCTAssertEqual(try XCTUnwrap(tags["figureAlternatives"] as? [String]).map { Data($0.utf8) },
                       [Data(imageName.utf8)])
        if table {
            XCTAssertTrue(canonicalTable(tags, punctuation: punctuation, repetitions: repetitions))
            var changed = tags
            var texts = try XCTUnwrap(tags["nodeActualText"] as? [Any])
            let sourceIndex = try XCTUnwrap(texts.indices.first { index in
                guard let text = texts[index] as? String else { return false }
                return Data(text.utf8).starts(with: Data("תחילתפיסוקמקורי".utf8))
            })
            texts[sourceIndex] = "מקורשונה"
            changed["nodeActualText"] = texts
            XCTAssertFalse(canonicalTable(changed, punctuation: punctuation, repetitions: repetitions),
                           "Per-cell exact source is required, not only role totals")
        } else {
            XCTAssertFalse(roles.contains("Table"))
        }

        let words = pdf.findString(pointed, withOptions: [])
        XCTAssertEqual(words.count, repetitions)
        var wordObservations: [[String: Any]] = []
        for word in words {
            let page = try XCTUnwrap(word.pages.first)
            let box = word.bounds(for: page)
            XCTAssertTrue(box.minX.isFinite && box.minY.isFinite &&
                          box.maxX.isFinite && box.maxY.isFinite && !box.isEmpty)
            XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(box))
            XCTAssertGreaterThanOrEqual(box.minX, 54 - 0.75)
            XCTAssertLessThanOrEqual(box.maxX, 54 + (table ? 487.28 / 2 : 487.28) + 0.75)
            wordObservations.append(["page": pdf.index(for: page), "bounds": hpRect(box),
                "selectedUTF8": word.string.map { hpHex(Data($0.utf8)) } as Any? ?? NSNull(),
                "exactSourceUTF8": word.string.map { Data($0.utf8) == Data(pointed.utf8) } as Any? ?? NSNull()])
        }
        // This route's source/geometry acceptance does not relabel the separate,
        // immutable strict PDFKit copy method, which still has804 actual failures.
        for token in ["תחילתפיסוקמקורי", "סיוםפיסוקמקורי", "מראהמקוםמקורי", tail, "נוסחהערהמקורית"] {
            XCTAssertEqual(pdf.findString(token, withOptions: []).count, 1, token)
        }

        var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        var externalURLs: [String] = []
        var annotations: [[String: Any]] = []
        var pages: [[String: Any]] = []
        var redTotal = 0, redPages = 0
        var imageLocations: [(page: Int, box: CGRect)] = []
        let rowsIncreaseWithUserY = try nativeRasterRowDirection()
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let native = try XCTUnwrap(CGPDFDocument(provider))
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            let rendered = try raster(try XCTUnwrap(native.page(at: index + 1)),
                                      rowsIncreaseWithUserY: rowsIncreaseWithUserY)
            redTotal += rendered.red
            if rendered.red > 0 {
                redPages += 1
                imageLocations.append((index, try XCTUnwrap(rendered.redBox)))
            }
            pages.append(["index": index, "pixelsSHA256": rendered.sha,
                          "redPixels": rendered.red, "imagePixelBounds": rendered.redBox.map { hpRect($0) } as Any? ?? NSNull(),
                          "textUTF8": page.string.map { hpHex(Data($0.utf8)) } as Any? ?? NSNull(),
                          "bounds": hpRect(page.bounds(for: .mediaBox))])
            for annotation in page.annotations {
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(annotation.bounds))
                var record: [String: Any] = ["page": index, "bounds": hpRect(annotation.bounds)]
                if let destination = annotation.destination {
                    links.append((page, annotation, destination))
                    record["destinationPage"] = destination.page.map { pdf.index(for: $0) } ?? -1
                    record["destinationPoint"] = [Double(destination.point.x), Double(destination.point.y)]
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
                if let url = annotation.url {
                    externalURLs.append(url.absoluteString); record["urlUTF8"] = hpHex(Data(url.absoluteString.utf8))
                }
                annotations.append(record)
            }
        }
        XCTAssertEqual(redPages, 1, "The original actual image is drawn exactly on one page")
        XCTAssertGreaterThanOrEqual(redTotal, 30 * 14, "Opaque32x16 source interior, allowing only edge antialiasing")
        XCTAssertLessThanOrEqual(redTotal, 34 * 18)

        let imageLocation = try XCTUnwrap(imageLocations.first)
        XCTAssertEqual(imageLocations.count, 1)
        XCTAssertGreaterThanOrEqual(imageLocation.box.width, 30)
        XCTAssertLessThanOrEqual(imageLocation.box.width, 34)
        XCTAssertGreaterThanOrEqual(imageLocation.box.height, 14)
        XCTAssertLessThanOrEqual(imageLocation.box.height, 18)
        let imagePage = try XCTUnwrap(pdf.page(at: imageLocation.page))
        XCTAssertTrue(imagePage.bounds(for: .mediaBox).contains(imageLocation.box))
        let precedingMatches = pdf.findString(table ? tableTail : "סיוםפיסוקמקורי", withOptions: [])
        XCTAssertEqual(precedingMatches.count, 1)
        let preceding = try XCTUnwrap(precedingMatches.first)
        let following = try XCTUnwrap(pdf.findString("מראהמקוםמקורי", withOptions: []).first)
        let precedingPage = try XCTUnwrap(preceding.pages.first)
        let followingPage = try XCTUnwrap(following.pages.first)
        let precedingPageIndex = pdf.index(for: precedingPage)
        let followingPageIndex = pdf.index(for: followingPage)
        XCTAssertEqual(preceding.pages.count, 1); XCTAssertEqual(following.pages.count, 1)
        XCTAssertGreaterThanOrEqual(precedingPageIndex, 0); XCTAssertGreaterThanOrEqual(followingPageIndex, 0)
        XCTAssertLessThanOrEqual(precedingPageIndex, imageLocation.page)
        XCTAssertLessThanOrEqual(imageLocation.page, followingPageIndex)
        // A solid pixel's enclosing box differs from the actual edge by at
        // most one pixel; the original document is rendered at one pixel/pt.
        // The separate native raster control determines the row orientation.
        if precedingPageIndex == imageLocation.page {
            XCTAssertLessThanOrEqual(imageLocation.box.maxY,
                                     preceding.bounds(for: precedingPage).minY + 1)
        }
        if followingPageIndex == imageLocation.page {
            XCTAssertLessThanOrEqual(following.bounds(for: followingPage).maxY,
                                     imageLocation.box.minY + 1)
        }
        let imagePlacement: [String: Any] = [
            "page": imageLocation.page, "pixelBounds": hpRect(imageLocation.box),
            "previousMarkerPage": precedingPageIndex, "previousMarkerBounds": hpRect(preceding.bounds(for: precedingPage)),
            "followingReferencePage": followingPageIndex, "followingReferenceBounds": hpRect(following.bounds(for: followingPage)),
            "nativeRasterRowsIncreaseWithUserY": rowsIncreaseWithUserY
        ]

        XCTAssertEqual(externalURLs.map { Data($0.utf8) }, [Data(external.absoluteString.utf8)])
        XCTAssertEqual(links.count, 2)
        let endpointMarkers = [try marker("מראהמקוםמקורי", document: pdf),
                               try marker("נוסחהערהמקורית", document: pdf)]
        var endpointIndices: [Int] = []
        for (page, annotation, destination) in links {
            XCTAssertTrue(destination.point.x.isFinite && destination.point.y.isFinite)
            let identities = endpointMarkers.indices.filter {
                endpointMarkers[$0].page === page &&
                    endpointMarkers[$0].lineBounds.intersects(annotation.bounds)
            }
            XCTAssertEqual(identities.count, 1)
            let identity = try XCTUnwrap(identities.first)
            endpointIndices.append(identity)
            let digits = try XCTUnwrap(page.selection(for: annotation.bounds)?.string).filter(\.isNumber)
            XCTAssertEqual(Data(digits.utf8), Data("1".utf8))
        }
        XCTAssertEqual(endpointIndices.sorted(), [0, 1])
        var reciprocalEdges: [[Int]] = []
        for (index, link) in links.enumerated() {
            let (page, annotation, destination) = link
            let targets = links.indices.filter {
                $0 != index && links[$0].1 !== annotation &&
                    links[$0].0 === destination.page &&
                    links[$0].1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let targetIndex = try XCTUnwrap(targets.first)
            let target = links[targetIndex]
            XCTAssertTrue(target.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
            XCTAssertNotEqual(endpointIndices[index], endpointIndices[targetIndex])
            reciprocalEdges.append([endpointIndices[index], endpointIndices[targetIndex]])
        }
        XCTAssertEqual(reciprocalEdges.sorted { $0[0] < $1[0] }, [[0, 1], [1, 0]])

        let first = try marker(firstWord, document: pdf)
        let last = try marker(lastWord, document: pdf)
        let followingTail = try marker(tail, document: pdf)
        let targetLines = try originalTargetLines(first: first, last: last, document: pdf)
        let noteLine = endpointMarkers[1]
        for line in targetLines where line.page == noteLine.pageIndex {
            XCTAssertFalse(line.bounds.intersects(noteLine.lineBounds),
                           "The complete original target and note must not overlap")
        }
        for body in [endpointMarkers[0], followingTail] where body.pageIndex == noteLine.pageIndex {
            XCTAssertFalse(body.lineBounds.intersects(noteLine.lineBounds),
                           "The true reference and following body stay separate from the note")
        }
        let signature: [String: Any] = ["tags": tags, "pages": pages, "annotations": annotations,
            "imagePlacement": imagePlacement,
            "pointedWords": wordObservations, "expectedSourceUTF8": hpHex(Data(expected.utf8)),
            "punctuationCase": punctuation.id, "punctuationScalar": String(format: "U+%04X", punctuation.scalar),
            "targetNativeLines": targetLines.map { ["page": $0.page, "bounds": hpRect($0.bounds),
                "nativeTextUTF8": hpHex(Data($0.text.utf8))] as [String: Any] },
            "reciprocalEdges": reciprocalEdges,
            "fullGlyphAndRGBAOracle": "NOT_CAPTURED; requires a separately reviewed original reference",
            "copyGate": "Separate original strict804 failure remains open; this route does not normalize"]
        let signatureData = try hpJSON(signature)
        try save(signatureData, name: artifact + "-fidelity.json")
        print("PDF_HEBREW_PUNCTUATION_FIDELITY case=\(punctuation.id) route=\(table ? "table" : "body") repetitions=\(repetitions) pages=\(pdf.pageCount) words=\(words.count) imageRedPixels=\(redTotal) reciprocalLinks=\(links.count) signature=\(hpSHA(signatureData))")
    }

    private func canonicalTable(_ tags: [String: Any], punctuation: PunctuationCase, repetitions: Int) -> Bool {
        guard let roles = tags["roles"] as? [String],
              let parents = tags["parentIndices"] as? [Int],
              let actual = tags["nodeActualText"] as? [Any],
              roles.count == parents.count, roles.count == actual.count,
              roles.indices.allSatisfy({ parents[$0] >= -1 && parents[$0] < $0 }) else { return false }
        func children(_ parent: Int) -> [Int] { roles.indices.filter { parents[$0] == parent } }
        let documents = roles.indices.filter { roles[$0] == "Document" }
        let tables = roles.indices.filter { roles[$0] == "Table" }
        guard documents.count == 1, parents[documents[0]] == -1,
              actual[documents[0]] is NSNull, tables.count == 1,
              parents[tables[0]] == documents[0], actual[tables[0]] is NSNull else { return false }
        let rows = children(tables[0])
        guard rows.count == 2, rows.allSatisfy({ roles[$0] == "TR" }),
              roles.filter({ $0 == "TR" }).count == 2 else { return false }
        let expected = [[sourceText(punctuation, repetitions: repetitions) + "\n", "\n"], [tableTail + "\n", ""]]
        for (index, row) in rows.enumerated() {
            let cells = children(row)
            guard cells.count == 2, actual[row] is NSNull else { return false }
            for (column, cell) in cells.enumerated() {
                guard roles[cell] == (index == 0 ? "TH" : "TD"), actual[cell] is NSNull else { return false }
                let spans = children(cell)
                guard spans.allSatisfy({ roles[$0] == "Span" && children($0).isEmpty && actual[$0] is String }) else { return false }
                guard Data(spans.compactMap { actual[$0] as? String }.joined().utf8) ==
                    Data(expected[index][column].utf8) else { return false }
                if index == 0, column == 1, spans.count != 1 { return false }
                if expected[index][column].isEmpty, !spans.isEmpty { return false }
            }
        }
        return roles.filter { $0 == "TH" }.count == 2 && roles.filter { $0 == "TD" }.count == 2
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

    private func raster(_ page: CGPDFPage, rowsIncreaseWithUserY: Bool)
        throws -> (sha: String, red: Int, redBox: CGRect?) {
        let box = page.getBoxRect(.mediaBox)
        let width = Int(ceil(box.width)), height = Int(ceil(box.height))
        guard width > 0, width < 2048, height > 0, height < 2048 else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height,
            bitsPerComponent: 8, bytesPerRow: width * 4, space: colorSpace,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
        context.drawPDFPage(page)
        let bytes = Data(bytes: try XCTUnwrap(context.data), count: width * height * 4)
        var red = 0
        var minX = width, minRow = height, maxX = -1, maxRow = -1
        for index in stride(from: 0, to: bytes.count, by: 4) {
            if bytes[index] >= 252, bytes[index + 1] <= 3, bytes[index + 2] <= 3, bytes[index + 3] == 255 {
                red += 1
                let x = (index / 4) % width, row = (index / 4) / width
                minX = min(minX, x); maxX = max(maxX, x)
                minRow = min(minRow, row); maxRow = max(maxRow, row)
            }
        }
        let redBox: CGRect?
        if red > 0 {
            let y = rowsIncreaseWithUserY ? minRow : height - maxRow - 1
            redBox = CGRect(x: CGFloat(minX), y: CGFloat(y),
                            width: CGFloat(maxX - minX + 1), height: CGFloat(maxRow - minRow + 1))
        } else { redBox = nil }
        return (hpSHA(bytes), red, redBox)
    }


    /// A fixed native CGContext control establishes memory-row coordinates.
    /// No output from the document under test chooses this mapping.

    private func nativeRasterRowDirection() throws -> Bool {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 10, height: 10,
            bitsPerComponent: 8, bytesPerRow: 40, space: space,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 10, height: 10))
        context.setFillColor(CGColor(srgbRed: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 2, y: 1, width: 2, height: 2))
        let data = Data(bytes: try XCTUnwrap(context.data), count: 400)
        var pixels: [(x: Int, row: Int)] = []
        for index in stride(from: 0, to: data.count, by: 4) {
            if data[index] == 255, data[index + 1] == 0, data[index + 2] == 0, data[index + 3] == 255 {
                pixels.append(((index / 4) % 10, (index / 4) / 10))
            }
        }
        XCTAssertEqual(pixels.count, 4)
        XCTAssertEqual(Set(pixels.map(\.x)), Set([2, 3]))
        let rows = Set(pixels.map(\.row))
        guard pixels.count == 4, Set(pixels.map(\.x)) == Set([2, 3]),
              rows == Set([1, 2]) || rows == Set([7, 8]) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        return rows == Set([1, 2])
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
        return Marker(page: page, pageIndex: document.index(for: page), bounds: bounds,
                      lineBounds: lineBounds, lineText: lineText)
    }

    private func finite(_ rect: CGRect, page: PDFPage) throws {
        guard rect.minX.isFinite, rect.minY.isFinite, rect.maxX.isFinite, rect.maxY.isFinite,
              !rect.isEmpty, page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(rect) else {
            XCTFail("Every actual original native line/selection must have finite in-page geometry")
            throw PinkhaDocumentExportError.exportFailed
        }
    }

    private func originalTargetLines(first: Marker, last: Marker,
                                     document: PDFDocument) throws -> [NativeLine] {
        XCTAssertLessThanOrEqual(first.pageIndex, last.pageIndex)
        guard first.pageIndex >= 0, last.pageIndex >= first.pageIndex,
              last.pageIndex < document.pageCount else { throw PinkhaDocumentExportError.exportFailed }
        var lines: [NativeLine] = []
        for pageIndex in first.pageIndex...last.pageIndex {
            let page = try XCTUnwrap(document.page(at: pageIndex))
            let full = try XCTUnwrap(page.selection(for: page.bounds(for: .mediaBox)))
            for selection in full.selectionsByLine() {
                let bounds = selection.bounds(for: page)
                if pageIndex == first.pageIndex && bounds.midY > first.lineBounds.midY + 0.05 { continue }
                if pageIndex == last.pageIndex && bounds.midY < last.lineBounds.midY - 0.05 { continue }
                try finite(bounds, page: page)
                let text = try XCTUnwrap(selection.string)
                if !lines.contains(where: { $0.page == pageIndex && $0.bounds == bounds &&
                                             Data($0.text.utf8) == Data(text.utf8) }) {
                    lines.append(.init(page: pageIndex, text: text, bounds: bounds))
                }
            }
        }
        lines.sort { $0.page == $1.page ? $0.bounds.midY > $1.bounds.midY : $0.page < $1.page }
        XCTAssertFalse(lines.isEmpty)
        let firstLine = try XCTUnwrap(lines.first), lastLine = try XCTUnwrap(lines.last)
        XCTAssertNotEqual((firstLine.text as NSString).range(of: firstWord, options: .literal).location, NSNotFound)
        XCTAssertNotEqual((lastLine.text as NSString).range(of: lastWord, options: .literal).location, NSNotFound)
        for pair in zip(lines, lines.dropFirst()) where pair.0.page == pair.1.page {
            XCTAssertGreaterThan(pair.0.bounds.midY, pair.1.bounds.midY)
            XCTAssertFalse(pair.0.bounds.intersects(pair.1.bounds), "Original target lines must not overlap")
        }
        return lines
    }

    private func save(_ data: Data, name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let destination = directory.appendingPathComponent(name)
        guard !FileManager.default.fileExists(atPath: destination.path) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        try data.write(to: destination)
    }

    private func saveJSON(_ value: Any, name: String) throws {
        try save(hpJSON(value), name: name)
    }
}
private func hpSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func hpHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func hpRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func hpJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func hpOriginalFont() -> CTFont {
    let base = CTFontCreateWithName("Helvetica" as CFString, 12, nil)
    let traits: CTFontSymbolicTraits = []
    return CTFontCreateCopyWithSymbolicTraits(base, 12, nil, traits, traits) ?? base
}
private func hpOriginalParagraph(_ block: PinkhaAuthoringBlock) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let paragraph = hpParagraphStyle()
    let value = NSMutableAttributedString(string: block.text.text,
        attributes: [fontKey: hpOriginalFont(), paragraphKey: paragraph, colorKey: CGColor(gray: 0, alpha: 1)])
    value.append(NSAttributedString(string: "\n",
        attributes: [fontKey: hpOriginalFont(), paragraphKey: paragraph]))
    value.addAttributes([
        NSAttributedString.Key("PinkhaPDFIndentation"): block.exportIndentation(relativeTo: nil).points,
        NSAttributedString.Key("PinkhaPDFRightToLeft"): block.direction.isRightToLeft(locale: Locale(identifier: "he"))
    ], range: NSRange(location: 0, length: value.length))
    return value
}
private func hpParagraphStyle() -> CTParagraphStyle {
    var direction = CTWritingDirection.rightToLeft
    var alignment = CTTextAlignment.right
    var spacing: CGFloat = 8
    var lineSpacing: CGFloat = 3
    var head: CGFloat = 0
    var tail: CGFloat = 0
    var firstLine: CGFloat = 0
    return withUnsafePointer(to: &direction) { directionPtr in
        withUnsafePointer(to: &alignment) { alignmentPtr in
            withUnsafePointer(to: &spacing) { spacingPtr in
                withUnsafePointer(to: &lineSpacing) { linePtr in
                    withUnsafePointer(to: &head) { headPtr in
                        withUnsafePointer(to: &tail) { tailPtr in
                            withUnsafePointer(to: &firstLine) { firstPtr in
                                let settings = [
                                    CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPtr),
                                    CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPtr),
                                    CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPtr),
                                    CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePtr),
                                    CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPtr),
                                    CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPtr),
                                    CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPtr)
                                ]
                                return CTParagraphStyleCreate(settings, settings.count)
                            }
                        }
                    }
                }
            }
        }
    }
}
#endif
