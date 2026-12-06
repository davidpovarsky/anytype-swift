import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics)
import PDFKit
import CoreGraphics
import CryptoKit

/// Original PDF exports establish both the legitimate late-anchor deferral and
/// the still-unused space before that anchor. No layout oracle is computed from
/// the candidate, and no text/renderer/footnote source is replaced.
final class PinkhaPDFFootnoteReservationTests: XCTestCase {
    private struct Fixture {
        let snapshot: PinkhaDocumentExportSnapshot
        let paragraphBytes: [Data]
        let bodyMarkers: [String]
        let prefixMarkers: [String]
        let noteMarkers: [[String]]
        let endpoints: [(reference: String, root: String, number: String)]
    }

    private struct Location {
        let page: PDFPage
        let index: Int
        let bounds: CGRect
        let lineBounds: CGRect
    }

    private struct Rendered {
        let document: PDFDocument
        let locations: [String: Location]
        let observations: [String: Any]
    }

    private let prefixCount = 24
    private let childCount = 44
    private let tolerance: CGFloat = 0.05

    func testLateFootnoteDoesNotReserveSpaceBeforeItsVisibleReference() throws {
        try verifyReservation(earlyNote: false)
    }

    func testEarlierShortNoteDoesNotInheritExcludedLaterNoteReserve() throws {
        try verifyReservation(earlyNote: true)
    }

    func testDeferredFootnoteKeepsItsOriginalHeadingWithTheReference() throws {
        for rtl in [false, true] {
            for legacy in [false, true] {
                let mode = "keep-group-" + (rtl ? "rtl" : "ltr") + "-" + (legacy ? "legacy" : "modern")
                let plain = try makeFixture(earlyNote: false, longLate: true, rtl: rtl)
                let headingText = bodyText("KeepHeading")
                let heading = try PinkhaAuthoringBlock(id: "keep-heading", text: .init(text: headingText),
                    style: .heading(level: 2), direction: rtl ? .rightToLeft : .leftToRight)
                var blocks = plain.snapshot.blocks
                blocks.insert(heading, at: prefixCount)
                var paragraphs = plain.paragraphBytes
                paragraphs.insert(Data((headingText + "\n").utf8), at: prefixCount)
                var body = plain.bodyMarkers
                body.insert("KeepHeading", at: prefixCount)
                func originalFixture(keepingPrefix: Bool) -> Fixture {
                    let remove = keepingPrefix ? 0 : prefixCount
                    return Fixture(snapshot: .init(spaceID: "reservation-space", objectID: "reservation-document",
                        title: "", localeIdentifier: "he", blocks: Array(blocks.dropFirst(remove))),
                        paragraphBytes: Array(paragraphs.dropFirst(remove)),
                        bodyMarkers: Array(body.dropFirst(remove)),
                        prefixMarkers: keepingPrefix ? plain.prefixMarkers : [],
                        noteMarkers: plain.noteMarkers, endpoints: plain.endpoints)
                }
                // This original group starts on a fresh page, with its actual
                // note already visible. No excluded reference can select the
                // candidate refinement in this independent control.
                let control = try render(originalFixture(keepingPrefix: false), legacy: legacy,
                                         name: mode + "-original-group-control")
                let prefix = try render(makeFixture(earlyNote: false, longLate: false, rtl: rtl, prefixOnly: true),
                                        legacy: legacy, name: mode + "-original-prefix-control")
                let actual = try render(originalFixture(keepingPrefix: true), legacy: legacy,
                                        name: mode + "-original-full-document")
                XCTAssertEqual(prefix.document.pageCount, 1)
                var comparisons: [[String: Any]] = []
                for token in plain.prefixMarkers {
                    let expected = try XCTUnwrap(prefix.locations[token])
                    let observed = try XCTUnwrap(actual.locations[token])
                    XCTAssertEqual(expected.index, 0)
                    XCTAssertEqual(observed.index, 0)
                    compare(observed.bounds, expected.bounds, token)
                    compare(observed.lineBounds, expected.lineBounds, token + " original prefix line")
                    comparisons.append(["token": token, "controlPage": expected.index, "actualPage": observed.index,
                        "controlLine": rect(expected.lineBounds), "actualLine": rect(observed.lineBounds)])
                }
                for token in ["KeepHeading", "LateAnchor", "BodyTail", "LateRoot"] {
                    let expected = try XCTUnwrap(control.locations[token])
                    let observed = try XCTUnwrap(actual.locations[token])
                    XCTAssertEqual(expected.index, 0, "The original complete group fits its fresh page")
                    XCTAssertEqual(observed.index, 1, "The original heading stays with its deferred reference")
                    compare(observed.bounds, expected.bounds, token)
                    compare(observed.lineBounds, expected.lineBounds, token + " original group line")
                    comparisons.append(["token": token, "controlPage": expected.index, "actualPage": observed.index,
                        "controlLine": rect(expected.lineBounds), "actualLine": rect(observed.lineBounds)])
                }
                XCTAssertGreaterThan(try XCTUnwrap(actual.locations[marker("Child", childCount - 1)]).index, 1)
                XCTAssertEqual(actual.document.pageCount, control.document.pageCount + 1)
                try saveJSON(["schema": "pinkha-original-footnote-reservation-keep-group-witness/1",
                    "mode": mode, "groupControl": control.observations, "prefixControl": prefix.observations,
                    "actual": actual.observations, "comparisons": comparisons,
                    "sourceGeometryTolerance": Double(tolerance)],
                    name: mode + "-keep-group-witness.json")
            }
        }
    }

    private func marker(_ prefix: String, _ index: Int) -> String {
        let alphabet = Array("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        return prefix + String(alphabet[index / alphabet.count]) + String(alphabet[index % alphabet.count])
    }

    private func anchor(_ last: String) throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "reservation-space", objectID: "reservation-document",
                  id: UUID(uuidString: "00000000-0000-0000-0000-" + last)!)
    }

    private func bodyText(_ token: String) -> String {
        "פסקה מקורית " + token + " נשמרת במסמך."
    }

    private func makeFixture(earlyNote: Bool, longLate: Bool, rtl: Bool,
                             prefixOnly: Bool = false, noteOnly: Bool = false) throws -> Fixture {
        precondition(!(earlyNote && noteOnly))
        let earlyAnchor = try anchor("000000000081")
        let lateAnchor = try anchor("000000000082")
        var blocks: [PinkhaAuthoringBlock] = []
        var expected: [Data] = []
        var bodyMarkers: [String] = []
        var prefixMarkers: [String] = []
        var noteMarkers: [[String]] = []
        var endpoints: [(reference: String, root: String, number: String)] = []

        func appendBody(_ token: String, note: PinkhaSemanticTextAnchor? = nil, number: String? = nil) throws {
            let source = bodyText(token)
            var text = try PinkhaSemanticText(text: source)
            var visible = source
            if let note, let number {
                let range = (source as NSString).range(of: token, options: .literal)
                XCTAssertNotEqual(range.location, NSNotFound)
                text = try text.capturing(note, range: range).after
                let original = NSMutableString(string: source)
                original.insert(number, at: NSMaxRange(range))
                visible = original as String
            }
            blocks.append(.init(id: "body-" + token, text: text,
                                direction: rtl ? .rightToLeft : .leftToRight))
            expected.append(Data((visible + "\n").utf8))
            bodyMarkers.append(token)
        }

        if !noteOnly {
            for index in 0..<prefixCount {
                let token = earlyNote && index == 0 ? "EarlyAnchor" : marker("Prefix", index)
                prefixMarkers.append(token)
                try appendBody(token, note: earlyNote && index == 0 ? earlyAnchor : nil,
                               number: earlyNote && index == 0 ? "1" : nil)
            }
        }
        let lateNumber = earlyNote ? "2" : "1"
        if !prefixOnly {
            try appendBody("LateAnchor", note: lateAnchor, number: lateNumber)
            if !noteOnly { try appendBody("BodyTail") }
        }

        if earlyNote {
            let text = "הערה קצרה EarlyRoot נשמרת."
            blocks.append(try .init(id: "early-root", text: .init(text: text),
                                    direction: rtl ? .rightToLeft : .leftToRight,
                                    footnoteAnchor: earlyAnchor))
            expected.append(Data(("1. " + text + "\n").utf8))
            noteMarkers.append(["EarlyRoot"])
            endpoints.append(("EarlyAnchor", "EarlyRoot", "1"))
        }
        if !prefixOnly {
            let children = longLate ? (0..<childCount).map { marker("Child", $0) } : []
            let text = "הערה מקורית LateRoot נשמרת."
            blocks.append(try .init(id: "late-root", text: .init(text: text),
                                    children: children.map { "note-" + $0 },
                                    direction: rtl ? .rightToLeft : .leftToRight,
                                    footnoteAnchor: lateAnchor))
            expected.append(Data((lateNumber + ". " + text + "\n").utf8))
            for token in children {
                let source = "פסקת הערה מקורית " + token + " נשמרת במלואה."
                blocks.append(try .init(id: "note-" + token, text: .init(text: source),
                                        direction: rtl ? .rightToLeft : .leftToRight))
                expected.append(Data((source + "\n").utf8))
            }
            noteMarkers.append(["LateRoot"] + children)
            endpoints.append(("LateAnchor", "LateRoot", lateNumber))
        }
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "reservation-space",
            objectID: "reservation-document", title: "", localeIdentifier: "he", blocks: blocks)
        return Fixture(snapshot: snapshot, paragraphBytes: expected, bodyMarkers: bodyMarkers,
                       prefixMarkers: prefixMarkers, noteMarkers: noteMarkers, endpoints: endpoints)
    }

    private func verifyReservation(earlyNote: Bool) throws {
        for rtl in [false, true] {
            for legacy in [false, true] {
                let mode = (earlyNote ? "early-and-late" : "late-only") + "-" +
                    (rtl ? "rtl" : "ltr") + "-" + (legacy ? "legacy" : "modern")
                // Same real body and semantic references, but short original
                // notes: the late anchor demonstrably fits before reservation.
                let shortFixture = try makeFixture(earlyNote: earlyNote, longLate: false, rtl: rtl)
                let short = try render(shortFixture, legacy: legacy, name: mode + "-short-notes-control")
                XCTAssertEqual(short.document.pageCount, 1, "Independent original short-note control must fit")
                let shortLate = try XCTUnwrap(short.locations["LateAnchor"])
                XCTAssertEqual(shortLate.index, 0)

                // Removing the later referenced paragraph and its note leaves
                // exactly the original prefix, including the early short note.
                let prefixFixture = try makeFixture(earlyNote: earlyNote, longLate: false,
                                                    rtl: rtl, prefixOnly: true)
                let prefix = try render(prefixFixture, legacy: legacy, name: mode + "-prefix-control")
                XCTAssertEqual(prefix.document.pageCount, 1, "Original unreferenced prefix fits one page")

                // Genuine original long note, with only its actual reference.
                // Its continued content establishes the reserve/deferral premise
                // without guessing line heights or using a candidate frame.
                let onlyFixture = try makeFixture(earlyNote: false, longLate: true, rtl: rtl, noteOnly: true)
                let only = try render(onlyFixture, legacy: legacy, name: mode + "-long-note-control")
                let onlyRoot = try XCTUnwrap(only.locations["LateRoot"])
                let onlyLast = try XCTUnwrap(only.locations[marker("Child", childCount - 1)])
                XCTAssertEqual(onlyRoot.index, 0)
                XCTAssertGreaterThan(onlyLast.index, 0, "The original long note really continues")
                XCTAssertLessThan(shortLate.lineBounds.minY, onlyRoot.lineBounds.maxY + 18,
                                  "Keeping this late anchor on page one would overlap the original note reserve")

                let fixture = try makeFixture(earlyNote: earlyNote, longLate: true, rtl: rtl)
                let actual = try render(fixture, legacy: legacy, name: mode + "-long-note")
                var comparisons: [[String: Any]] = []
                for token in fixture.prefixMarkers {
                    let original = try XCTUnwrap(prefix.locations[token])
                    let observed = try XCTUnwrap(actual.locations[token])
                    XCTAssertEqual(original.index, 0)
                    XCTAssertEqual(observed.index, 0,
                                   "Reclaimable original prefix \(token) must not be deferred by an excluded later note")
                    if observed.index == original.index {
                        compare(observed.bounds, original.bounds, token)
                        compare(observed.lineBounds, original.lineBounds, token + " complete original line")
                    }
                    comparisons.append(["token": token, "controlPage": original.index,
                        "actualPage": observed.index, "controlBounds": rect(original.bounds),
                        "actualBounds": rect(observed.bounds), "controlLine": rect(original.lineBounds),
                        "actualLine": rect(observed.lineBounds)])
                }
                let late = try XCTUnwrap(actual.locations["LateAnchor"])
                let root = try XCTUnwrap(actual.locations["LateRoot"])
                let tail = try XCTUnwrap(actual.locations["BodyTail"])
                XCTAssertEqual(late.index, 1, "The incompatible late anchor is legitimately deferred")
                XCTAssertEqual(root.index, late.index, "Its original note starts with that actual reference")
                XCTAssertEqual(tail.index, late.index)
                if earlyNote {
                    let early = try XCTUnwrap(actual.locations["EarlyRoot"])
                    let original = try XCTUnwrap(prefix.locations["EarlyRoot"])
                    XCTAssertEqual(early.index, 0)
                    compare(early.bounds, original.bounds, "Early note uses only its actual original reserve")
                    compare(early.lineBounds, original.lineBounds, "Early note original complete line")
                } else {
                    XCTAssertTrue(fixture.noteMarkers.flatMap { $0 }.allSatisfy {
                        actual.locations[$0]?.index != 0
                    }, "A page with no original note references draws no note content")
                }
                XCTAssertGreaterThan(actual.document.pageCount, 1)
                XCTAssertLessThanOrEqual(actual.document.pageCount, 6)
                try saveJSON(["schema": "pinkha-original-footnote-reservation-witness/1",
                    "mode": mode, "shortControl": short.observations,
                    "prefixControl": prefix.observations, "longNoteControl": only.observations,
                    "actual": actual.observations, "prefixComparisons": comparisons,
                    "sourceGeometryTolerance": Double(tolerance),
                    "allPriorCopyColorGatesUnchanged": true], name: mode + "-reservation-witness.json")
                print("PDF_NOTE_RESERVATION mode=\(mode) prefix=\(fixture.prefixMarkers.count) firstPagePrefix=\(fixture.prefixMarkers.filter { actual.locations[$0]?.index == 0 }.count) latePage=\(late.index) notePage=\(root.index) pages=\(actual.document.pageCount)")
            }
        }
    }

    private func compare(_ actual: CGRect, _ expected: CGRect, _ name: String) {
        XCTAssertEqual(actual.minX, expected.minX, accuracy: tolerance, name)
        XCTAssertEqual(actual.minY, expected.minY, accuracy: tolerance, name)
        XCTAssertEqual(actual.width, expected.width, accuracy: tolerance, name)
        XCTAssertEqual(actual.height, expected.height, accuracy: tolerance, name)
    }

    private func render(_ fixture: Fixture, legacy: Bool, name: String) throws -> Rendered {
        let originalTexts = fixture.snapshot.blocks.map(\.text)
        let originalIDs = fixture.snapshot.blocks.map(\.id)
        let data = try PinkhaPDFExport.data(for: fixture.snapshot, legacyTags: legacy)
        try save(data, name: name + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        XCTAssertEqual(fixture.snapshot.blocks.map(\.text), originalTexts)
        XCTAssertEqual(fixture.snapshot.blocks.map(\.id), originalIDs)
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        XCTAssertFalse(pdf.isEncrypted)
        XCTAssertGreaterThan(pdf.pageCount, 0)
        XCTAssertLessThanOrEqual(pdf.pageCount, 6)

        let actualParagraphs = try taggedParagraphs(data)
        // Hex keys compare original UTF8 bytes, with no Unicode normalization.
        XCTAssertEqual(actualParagraphs.map(hex).sorted(), fixture.paragraphBytes.map(hex).sorted(),
                       "Every exact original paragraph/number is present once and no extra paragraph is inserted")
        func assertTaggedOrder(_ markers: [String]) throws {
            let expected = try markers.map { token in
                let needle = Data(token.utf8)
                let matches = fixture.paragraphBytes.filter { $0.range(of: needle) != nil }
                XCTAssertEqual(matches.count, 1, "Each original marker identifies one exact paragraph")
                return try XCTUnwrap(matches.first)
            }
            let originalBytes = Set(expected)
            XCTAssertEqual(originalBytes.count, expected.count)
            XCTAssertEqual(actualParagraphs.filter { originalBytes.contains($0) }, expected,
                           "Original body and each note retain their own exact tagged reading order")
        }
        try assertTaggedOrder(fixture.bodyMarkers)
        for markers in fixture.noteMarkers { try assertTaggedOrder(markers) }
        let tokens = fixture.bodyMarkers + fixture.noteMarkers.flatMap { $0 }
        XCTAssertEqual(Set(tokens).count, tokens.count)
        var locations: [String: Location] = [:]
        var locationWitnesses: [[String: Any]] = []
        for token in tokens {
            let matches = pdf.findString(token, withOptions: [])
            XCTAssertEqual(matches.count, 1, token)
            let selection = try XCTUnwrap(matches.first)
            XCTAssertEqual(selection.string.map { Data($0.utf8) }, Data(token.utf8), token)
            XCTAssertEqual(selection.pages.count, 1, token)
            let page = try XCTUnwrap(selection.pages.first)
            let box = selection.bounds(for: page)
            let line = try XCTUnwrap(page.selectionForLine(at: CGPoint(x: box.midX, y: box.midY)))
            let lineText = try XCTUnwrap(line.string)
            XCTAssertNotEqual((lineText as NSString).range(of: token, options: .literal).location, NSNotFound)
            let lineBox = line.bounds(for: page)
            for bounds in [box, lineBox] {
                XCTAssertTrue(bounds.minX.isFinite && bounds.minY.isFinite &&
                              bounds.width.isFinite && bounds.height.isFinite && !bounds.isEmpty, token)
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.05, dy: -0.05).contains(bounds), token)
            }
            let index = pdf.index(for: page)
            locations[token] = .init(page: page, index: index, bounds: box, lineBounds: lineBox)
            locationWitnesses.append(["tokenUTF8": hex(Data(token.utf8)), "page": index,
                "bounds": rect(box), "lineBounds": rect(lineBox), "lineUTF8": hex(Data(lineText.utf8))])
        }
        func assertOrdered(_ markers: [String]) throws {
            var last: (page: Int, y: CGFloat)?
            for token in markers {
                let location = try XCTUnwrap(locations[token])
                if let previous = last {
                    XCTAssertGreaterThanOrEqual(location.index, previous.page, token)
                    if location.index == previous.page {
                        XCTAssertLessThan(location.bounds.midY, previous.y, token)
                    }
                }
                last = (location.index, location.bounds.midY)
            }
        }
        try assertOrdered(fixture.bodyMarkers)
        for markers in fixture.noteMarkers { try assertOrdered(markers) }
        var bodyNotePairs: [[String: Any]] = []
        for bodyToken in fixture.bodyMarkers {
            let body = try XCTUnwrap(locations[bodyToken])
            for noteToken in fixture.noteMarkers.flatMap({ $0 }) {
                let note = try XCTUnwrap(locations[noteToken])
                guard body.index == note.index else { continue }
                let overlaps = body.lineBounds.intersects(note.lineBounds)
                XCTAssertFalse(overlaps,
                               "Original body line \(bodyToken) and note line \(noteToken) must not overlap")
                bodyNotePairs.append(["body": bodyToken, "note": noteToken, "page": body.index,
                    "bodyLine": rect(body.lineBounds), "noteLine": rect(note.lineBounds),
                    "overlaps": overlaps])
            }
        }
        let links = try verifyLinks(pdf, endpoints: fixture.endpoints, locations: locations)
        let observations: [String: Any] = ["pages": pdf.pageCount, "sha256": sha(data),
            "sourceParagraphUTF8": fixture.paragraphBytes.map(hex), "actualParagraphUTF8": actualParagraphs.map(hex),
            "locations": locationWitnesses, "links": links, "bodyNoteLinePairs": bodyNotePairs]
        try saveJSON(observations, name: name + "-fidelity.json")
        return Rendered(document: pdf, locations: locations, observations: observations)
    }

    private func verifyLinks(_ pdf: PDFDocument,
                             endpoints: [(reference: String, root: String, number: String)],
                             locations: [String: Location]) throws -> [[String: Any]] {
        var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                XCTAssertNil(annotation.url, "This fixture has only original internal note links")
                let destination = try XCTUnwrap(annotation.destination)
                links.append((page, annotation, destination))
            }
        }
        XCTAssertEqual(links.count, endpoints.count * 2)
        var endpointNames: [String] = []
        var observations: [[String: Any]] = []
        for (index, item) in links.enumerated() {
            let (page, annotation, destination) = item
            let targetPage = try XCTUnwrap(destination.page)
            XCTAssertTrue(destination.point.x.isFinite && destination.point.y.isFinite)
            let candidates = links.enumerated().filter {
                $0.offset != index && $0.element.1 !== annotation &&
                $0.element.0 === targetPage &&
                $0.element.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(candidates.count, 1)
            let target = try XCTUnwrap(candidates.first)
            XCTAssertTrue(target.element.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.element.2.point))
            let sourceNames = endpoints.flatMap { [$0.reference, $0.root] }.filter {
                guard let source = locations[$0] else { return false }
                return source.page === page && source.lineBounds.intersects(annotation.bounds)
            }
            XCTAssertEqual(sourceNames.count, 1)
            let sourceName = try XCTUnwrap(sourceNames.first)
            let pair = try XCTUnwrap(endpoints.first { $0.reference == sourceName || $0.root == sourceName })
            let opposite = pair.reference == sourceName ? pair.root : pair.reference
            let expectedTarget = try XCTUnwrap(locations[opposite])
            XCTAssertTrue(expectedTarget.page === target.element.0)
            XCTAssertTrue(expectedTarget.lineBounds.intersects(target.element.1.bounds))
            let marker = try XCTUnwrap(page.selection(for: annotation.bounds)?.string)
            XCTAssertEqual(marker.filter(\.isNumber), pair.number)
            endpointNames.append(sourceName)
            observations.append(["source": sourceName, "target": opposite, "number": pair.number,
                "page": pdf.index(for: page), "targetPage": pdf.index(for: targetPage),
                "bounds": rect(annotation.bounds), "destination": [destination.point.x, destination.point.y],
                "nativeMarkerUTF8": hex(Data(marker.utf8))])
        }
        XCTAssertEqual(endpointNames.sorted(), endpoints.flatMap { [$0.reference, $0.root] }.sorted())
        return observations
    }

    private func taggedParagraphs(_ data: Data) throws -> [Data] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(document.catalog), "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var seen: [CGPDFDictionaryRef] = []
        var actual: [Data] = []
        func children(_ object: CGPDFObjectRef?, depth: Int) throws -> [CGPDFDictionaryRef] {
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
                if CGPDFDictionaryGetName(value, "Type", &type), let type, String(cString: type) == "MCR" { return [] }
                throw PinkhaDocumentExportError.exportFailed
            case .array:
                var array: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &array), let array else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                var result: [CGPDFDictionaryRef] = []
                for index in 0..<CGPDFArrayGetCount(array) {
                    var item: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(array, index, &item) else { throw PinkhaDocumentExportError.exportFailed }
                    result += try children(item, depth: depth + 1)
                }
                return result
            case .integer, .null: return []
            default: throw PinkhaDocumentExportError.exportFailed
            }
        }
        func walk(_ value: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 16, seen.count < 4096, !seen.contains(where: { $0 == value }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            seen.append(value)
            var role: UnsafePointer<CChar>?, actualText: CGPDFStringRef?, parentValue: CGPDFDictionaryRef?
            var child: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(value, "S", &role), let role else {
                throw PinkhaDocumentExportError.exportFailed
            }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &parentValue))
            XCTAssertEqual(parentValue, parent)
            let name = String(cString: role)
            XCTAssertTrue(["Document", "Span"].contains(name))
            if CGPDFDictionaryGetString(value, "ActualText", &actualText), let actualText {
                XCTAssertEqual(name, "Span")
                actual.append(Data(try XCTUnwrap(CGPDFStringCopyTextString(actualText) as String?).utf8))
            } else {
                XCTAssertEqual(name, "Document")
            }
            _ = CGPDFDictionaryGetObject(value, "K", &child)
            for next in try children(child, depth: depth + 1) { try walk(next, parent: value, depth: depth + 1) }
        }
        var first: CGPDFObjectRef?
        XCTAssertTrue(CGPDFDictionaryGetObject(root, "K", &first))
        for child in try children(first, depth: 0) { try walk(child, parent: root, depth: 0) }
        return actual
    }

    private func rect(_ value: CGRect) -> [CGFloat] { [value.minX, value.minY, value.width, value.height] }
    private func hex(_ value: Data) -> String { value.map { String(format: "%02x", $0) }.joined() }
    private func sha(_ value: Data) -> String { SHA256.hash(data: value).map { String(format: "%02x", $0) }.joined() }

    private func saveJSON(_ value: [String: Any], name: String) throws {
        try save(JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted]), name: name)
    }

    private func save(_ value: Data, name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let destination = directory.appendingPathComponent(name)
        XCTAssertFalse(FileManager.default.fileExists(atPath: destination.path))
        try value.write(to: destination, options: .withoutOverwriting)
        XCTAssertEqual(try Data(contentsOf: destination), value)
    }
}
#endif
