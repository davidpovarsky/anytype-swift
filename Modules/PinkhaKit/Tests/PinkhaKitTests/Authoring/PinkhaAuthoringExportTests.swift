import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(PDFKit)
import PDFKit
import CoreGraphics
#endif

final class PinkhaAuthoringExportTests: XCTestCase {
    private func anchor(_ value: String = "00000000-0000-0000-0000-000000000001") throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "space", objectID: "document", id: UUID(uuidString: value)!)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "עיון בסוגיה — Hebrew / English", localeIdentifier: "he-IL", blocks: blocks)
    }

    private func note(_ anchor: PinkhaSemanticTextAnchor, id: String = "note", text: String = "הערת שׁוּלַיִם — explanation") throws -> PinkhaAuthoringBlock {
        try .init(id: id, text: .init(text: text), footnoteAnchor: anchor)
    }

    func testRenumberAfterMoveDeleteAndNativeUndo() throws {
        let a = try anchor(), b = try anchor("00000000-0000-0000-0000-000000000002")
        let first = try PinkhaSemanticText(text: "ראשון").capturing(a, range: NSRange(location: 0, length: 5)).after
        let second = try PinkhaSemanticText(text: "second").capturing(b, range: NSRange(location: 0, length: 6)).after
        let left = PinkhaAuthoringBlock(id: "a", text: first), right = PinkhaAuthoringBlock(id: "b", text: second)
        let notes = try [note(a, id: "na"), note(b, id: "nb")]
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: snapshot([left, right] + notes)).entries.map(\.anchor), [a,b])
        let moved = try PinkhaFootnoteProjection(snapshot: snapshot([right, left] + notes))
        XCTAssertEqual(moved.entries.map(\.anchor), [b,a])
        XCTAssertEqual(moved.entries.map(\.number), [1,2])
        let deletion = try first.replacing(NSRange(location: 0, length: 5), with: "")
        let deleted = try PinkhaFootnoteProjection(snapshot: snapshot([.init(id: "a", text: deletion.after), right] + notes))
        XCTAssertEqual(deleted.entries.map(\.anchor), [b])
        XCTAssertEqual(deleted.issues.map(\.reason), [.missingAnchor])
        let restored = try deletion.inverse(current: deletion.after).after
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: snapshot([.init(id: "a", text: restored), right] + notes)).entries.map(\.anchor), [a,b])
    }

    func testNativeSplitMergeAndAmbiguityUseSameMarker() throws {
        let a = try anchor()
        let content = try PinkhaSemanticText(text: "עברית English").capturing(a, range: NSRange(location: 0, length: 13)).after
        let split = try content.split(at: 6)
        let divided = snapshot(try [.init(id: "left", text: split.before), .init(id: "right", text: split.after), note(a)])
        let projection = try PinkhaFootnoteProjection(snapshot: divided)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        XCTAssertEqual(projection.entries[0].referenceBlockID, "right")
        let merged = try split.before.merging(split.after)
        XCTAssertEqual(merged, content)
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: snapshot([.init(id: "merged", text: merged), try note(a)])).entries.count, 1)
        let separated = snapshot(try [.init(id: "left", text: split.before), .init(id: "gap", text: .init(text: "gap")), .init(id: "right", text: split.after), note(a)])
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: separated).issues.map(\.reason), [.ambiguousAnchor])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: separated))
    }

    func testForeignMarkersAndMissingBodiesNeverReattachByText() throws {
        let foreign = try PinkhaSemanticTextAnchor(spaceID: "another", objectID: "document")
        XCTAssertThrowsError(try PinkhaFootnoteMetadata.decode(foreign.markerString, spaceID: "space", objectID: "document"))
        let a = try anchor()
        let unresolved = snapshot(try [.init(id: "same-word", text: .init(text: "ראשון")), note(a)])
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: unresolved).issues.map(\.reason), [.missingAnchor])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: unresolved))
    }

    func testNativeNoteDescendantsStayInFootnote() throws {
        let a = try anchor()
        let native = try PinkhaSemanticText(text: "source").capturing(a, range: NSRange(location: 0, length: 6)).after
        let value = snapshot(try [
            .init(id: "source", text: native),
            .init(id: "note-parent", text: .init(text: "first note paragraph"), children: ["note-child"], footnoteAnchor: a),
            .init(id: "note-child", text: .init(text: "second note paragraph"))
        ])
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertEqual(projection.bodyBlockIDs, Set(["note-parent", "note-child"]))
        XCTAssertEqual(projection.entries[0].bodyBlocks.map(\.id), ["note-parent", "note-child"])
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertTrue(String(decoding: parts["word/footnotes.xml"]!, as: UTF8.self).contains("second note paragraph"))
        XCTAssertFalse(String(decoding: parts["word/document.xml"]!, as: UTF8.self).contains("second note paragraph"))
    }

    func testOrdinarySourceAnchorInsideNoteIsNotTreatedAsNestedFootnote() throws {
        let a = try anchor(), sourceAnchor = try anchor("00000000-0000-0000-0000-000000000003")
        let body = try PinkhaSemanticText(text: "source").capturing(a, range: .init(location: 0, length: 6)).after
        let noteText = try PinkhaSemanticText(text: "reference").capturing(sourceAnchor, range: .init(location: 0, length: 9)).after
        let value = snapshot([.init(id: "body", text: body), .init(id: "note", text: noteText, footnoteAnchor: a, citations: [source()])])
        XCTAssertTrue(try PinkhaFootnoteProjection(snapshot: value).issues.isEmpty)
        XCTAssertNoThrow(try PinkhaDOCXExport.parts(for: value))
    }

    func testNavigationRestrictionNeverAllowsPartialExportOrForeignAnchor() throws {
        let a = try anchor()
        let text = try PinkhaSemanticText(text: "source").capturing(a, range: .init(location: 0, length: 6)).after
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "Mixed native document",
            localeIdentifier: "he", blocks: [.init(id: "body", text: text), try note(a)],
            exportRestrictions: ["native table block table-1"])
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: value).entries.count, 1)
        XCTAssertThrowsError(try value.validated())
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value))
        #if canImport(CoreText) && canImport(CoreGraphics)
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: value))
        #endif
        let foreign = try PinkhaSemanticTextAnchor(spaceID: "other-space", objectID: "document")
        let invalid = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "Invalid scope",
            localeIdentifier: "he", blocks: [try note(foreign)], exportRestrictions: ["table"])
        XCTAssertThrowsError(try invalid.validated(requireExportable: false))
        XCTAssertThrowsError(try PinkhaFootnoteProjection(snapshot: invalid))
    }

    func testCancelledProjectionExitsBeforeResolvingAnchors() async throws {
        let a = try anchor()
        let text = try PinkhaSemanticText(text: "source").capturing(a, range: .init(location: 0, length: 6)).after
        let value = snapshot([.init(id: "body", text: text), try note(a)])
        let task = Task.detached {
            withUnsafeCurrentTask { $0?.cancel() }
            return try PinkhaFootnoteProjection(snapshot: value)
        }
        do {
            _ = try await task.value
            XCTFail("A cancelled projection must not publish a result")
        } catch is CancellationError {
            // The original caller's cancellation is propagated unchanged.
        }
    }

    func testFormatterPreservesCanonicalIdentityAndVerifiedLabels() throws {
        let item = source()
        let original = item
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: .init(identifier: "he")), "ברכות כ״ז ע״ב")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: .init(identifier: "en")), "Berakhot 27b")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: .init(identifier: "he"), style: .canonical), "Berakhot 27b")
        XCTAssertEqual(item, original)
        XCTAssertEqual(TorahAssociationDisplayFormatter.hebrewNumber(15), "ט״ו")
        XCTAssertEqual(TorahAssociationDisplayFormatter.hebrewNumber(16), "ט״ז")
        XCTAssertEqual(TorahAssociationDisplayFormatter.hebrewNumber(115), "קט״ו")
        var missing = item; missing.labelHe = ""; missing.labelEn = nil
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: missing, locale: .init(identifier: "he")), item.canonicalKey)
    }

    func testCanonicalFormattingIgnoresDisplayOverridesWithoutMutatingSource() {
        var item = source()
        item.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "כותרת אישית"]
        let original = item
        let locale = Locale(identifier: "he")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: locale), "כותרת אישית")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: locale, style: .canonical), "Berakhot 27b")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: locale, style: .canonical, customLabel: "תצוגה אחרת"), "Berakhot 27b")
        XCTAssertEqual(item, original)
    }


    func testFormatterUsesActualProviderAddressFixturesAcrossLocalesAndStyles() throws {
        let cases = [
            ("PinkhaFormatterSefariaBavliRange20261204", "ברכות ט״ו ע״ב-ט״ז ע״א"),
            ("PinkhaFormatterSefariaSameDafRange20261204", "ברכות ט״ו"),
            ("PinkhaFormatterSefariaLineRange20261204", "ברכות ט״ו ע״ב:א׳-ג׳"),
            ("PinkhaFormatterSefariaGenesisRange20261204", "בראשית א׳:ט״ו-ט״ז"),
            ("PinkhaFormatterSefariaMishnehTorah20261204", "משנה תורה, הלכות תפילה וברכת כהנים א׳:ו׳")
        ]
        for (fixture, expectedHebrew) in cases {
            let item = try formatterSource(fixture)
            let before = try JSONEncoder().encode(item)
            for localeID in ["he-IL", "iw_IL", "en-US"] {
                for style in TorahReferenceFormatStyle.allCases {
                    let expected = style == .canonical || localeID == "en-US" ? item.canonicalKey : expectedHebrew
                    XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: item, locale: .init(identifier: localeID), style: style),
                                   expected, "\(fixture) / \(localeID) / \(style)")
                }
            }
            let encoder = JSONEncoder()
            encoder.outputFormatting = .sortedKeys
            XCTAssertEqual(try encoder.encode(item), try encoder.encode(try JSONDecoder().decode(TorahAssociationItem.self, from: before)),
                           "Formatting must not rewrite canonical identity, provider labels or the original payload.")
        }
    }

    func testFormatterKeepsUnverifiedMetadataAndUserOverridesUnchanged() throws {
        let item = try formatterSource("PinkhaFormatterSefariaBavliRange20261204")
        let locale = Locale(identifier: "he-IL")
        var foreign = item
        foreign.providerID = "another-provider"
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: foreign, locale: locale), item.labelHe)
        var missing = item
        missing.providerPayload = nil
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: missing, locale: locale), item.labelHe)
        missing.labelHe = ""
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: missing, locale: locale), item.canonicalKey)

        let original = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(try XCTUnwrap(item.providerPayload).utf8)) as? [String: Any])
        let mismatches: [(String, Any)] = [
            ("is_ref", false), ("normalized", "Berakhot 15a-16a"),
            ("hebrew", "שם אחר ט״ו ב-ט״ז א"), ("address_types", ["Integer", "Integer"]),
            ("start_labels", ["14b"]), ("start_indexes", [29]),
            ("end_labels", ["15b"]), ("end_indexes", [30])
        ]
        for (key, value) in mismatches {
            var payload = original
            payload[key] = value
            var mismatched = item
            mismatched.providerPayload = String(decoding: try JSONSerialization.data(withJSONObject: payload), as: UTF8.self)
            XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: mismatched, locale: locale), item.labelHe, key)
        }

        var custom = item
        custom.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "שם מותאם"]
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: custom, locale: locale), "שם מותאם")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: custom, locale: locale, style: .qualified, customLabel: "כותרת נבחרת"), "כותרת נבחרת")
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: custom, locale: locale, style: .canonical), item.canonicalKey)
        custom.customMetadata = ["qualifiedLabelHe": "תווית ספק מוסמכת"]
        XCTAssertEqual(TorahAssociationDisplayFormatter.label(for: custom, locale: locale, style: .qualified), "תווית ספק מוסמכת")
    }

    func testFormatterActualDOCXPartsRetainProviderIdentityAndFormattedRange() throws {
        let item = try formatterSource("PinkhaFormatterSefariaBavliRange20261204")
        let value = snapshot([try .init(id: "verified-source", text: .init(text: "עיון במקור"), citations: [item])])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try XCTUnwrap(parts["word/document.xml"])
        XCTAssertTrue(XMLParser(data: document).parse())
        XCTAssertTrue(String(decoding: document, as: UTF8.self).contains("ברכות ט״ו ע״ב-ט״ז ע״א"))
        let attribution = String(decoding: try XCTUnwrap(parts["customXml/item1.xml"]), as: UTF8.self)
        XCTAssertTrue(attribution.contains("canonicalKey=\"Berakhot 15b-16a\""))
        XCTAssertEqual(value.blocks[0].citations[0].providerPayload, item.providerPayload)
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root).appendingPathComponent("formatter-docx-parts")
            for (path, data) in parts {
                let file = directory.appendingPathComponent(path)
                try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
                try data.write(to: file)
            }
        }
    }

    private func formatterSource(_ name: String) throws -> TorahAssociationItem {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json"))
        let bytes = try Data(contentsOf: url)
        let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
        let canonical = try XCTUnwrap(payload["normalized"] as? String)
        return .init(id: name, kind: .ref, role: .sourceQuote, providerID: "sefaria",
                     externalID: canonical, canonicalKey: canonical,
                     labelHe: try XCTUnwrap(payload["hebrew"] as? String), labelEn: canonical,
                     providerPayload: String(decoding: bytes, as: UTF8.self))
    }


    func testDOCXXMLRejectsUnrepresentableSourceContent() throws {
        let plain = PinkhaAuthoringBlock(id: "body", text: try .init(text: "before אחרי"))
        let a = try anchor()
        let anchored = try PinkhaSemanticText(text: "body").capturing(a, range: NSRange(location: 0, length: 4)).after
        var invalidIdentity = source()
        invalidIdentity.canonicalKey = "Berakhot\u{001F}27b"
        var invalidLabel = source()
        invalidLabel.labelEn = "before\u{FFFF}after"
        let cases: [(String, PinkhaDocumentExportSnapshot)] = [
            ("body vertical tab", snapshot([.init(id: "body", text: try .init(text: "לפני\u{000B}אחרי"))])),
            ("real footnote NUL", snapshot([.init(id: "body", text: anchored), try note(a, text: "לפני\u{0000}אחרי")])),
            ("title noncharacter", .init(spaceID: "space", objectID: "document", title: "before\u{FFFE}after",
                                         localeIdentifier: "he-IL", blocks: [plain])),
            ("canonical identity separator", snapshot([.init(id: "body", text: plain.text, citations: [invalidIdentity])])),
            ("source label noncharacter", snapshot([.init(id: "body", text: plain.text, citations: [invalidLabel])]))
        ]
        for (context, value) in cases {
            let originalText = value.blocks.map { Data($0.text.text.utf8) }
            XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value), context) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot, context)
            }
            XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, originalText, context)
        }
    }

    func testDOCXXMLPreservesLegalTextWhitespaceAndBidiControls() throws {
        let original = "בְּרָכָה 😀\tA\r\nB\nC\u{0085}\u{200F}\u{2067}RTL\u{2069}\u{FEFF}"
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he-IL", blocks: [.init(id: "body", text: try .init(text: original))])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let reader = DOCXXMLReadback()
        let parser = XMLParser(data: try XCTUnwrap(parts["word/document.xml"]))
        parser.delegate = reader
        XCTAssertTrue(parser.parse(), String(describing: parser.parserError))
        XCTAssertEqual(Data(reader.text.utf8), Data(original.utf8),
                       "Legal CR/LF/tab, niqqud, emoji and nonprinting bidi characters must round-trip exactly.")
    }

    func testDOCXXMLPreservesSourceAttributeWhitespaceExactly() throws {
        var item = source()
        item.labelHe = "כותרת\tראשונה\r\nשניה\nשלישית"
        item.labelEn = "First\tline\r\nSecond\nThird"
        let original = try JSONEncoder().encode(item)
        let value = snapshot([.init(id: "body", text: try .init(text: "מקור"), citations: [item])])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let reader = DOCXXMLReadback()
        let parser = XMLParser(data: try XCTUnwrap(parts["customXml/item1.xml"]))
        parser.delegate = reader
        XCTAssertTrue(parser.parse(), String(describing: parser.parserError))
        let attributes = try XCTUnwrap(reader.sourceAttributes.first)
        XCTAssertEqual(Data(try XCTUnwrap(attributes["labelHe"]).utf8), Data(item.labelHe.utf8))
        XCTAssertEqual(Data(try XCTUnwrap(attributes["labelEn"]).utf8), Data(try XCTUnwrap(item.labelEn).utf8))
        let encoder = JSONEncoder(); encoder.outputFormatting = .sortedKeys
        XCTAssertEqual(try encoder.encode(item),
                       try encoder.encode(JSONDecoder().decode(TorahAssociationItem.self, from: original)))
    }

    private final class DOCXXMLReadback: NSObject, XMLParserDelegate {
        var text = ""
        var sourceAttributes: [[String: String]] = []
        private var insideText = false
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String]) {
            if elementName == "w:t" { insideText = true }
            if elementName == "w:tab" { text += "\t" }
            if elementName == "w:br" { text += "\n" }
            if elementName == "source" { sourceAttributes.append(attributeDict) }
        }
        func parser(_ parser: XMLParser, didEndElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?) {
            if elementName == "w:t" { insideText = false }
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if insideText { text += string }
        }
    }

    func testExplicitLeftAlignmentRemainsIndependentFromHebrewDirection() throws {
        let value = snapshot(try [.init(id: "left-hebrew", text: .init(text: "עברית"), direction: .rightToLeft, alignment: .left)])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = String(decoding: parts["word/document.xml"]!, as: UTF8.self)
        XCTAssertTrue(document.contains("<w:bidi/><w:jc w:val=\"left\"/>"))
    }

    func testDOCXContainsRealFootnotesRichRunsRTLAndCanonicalAttribution() throws {
        let value = try exportFixture(paragraphs: 4)
        let parts = try PinkhaDOCXExport.parts(for: value)
        for (path, data) in parts where path.hasSuffix("xml") || path.hasSuffix("rels") {
            let parser = XMLParser(data: data)
            XCTAssertTrue(parser.parse(), "\(path): \(String(describing: parser.parserError))")
        }
        let document = String(decoding: parts["word/document.xml"]!, as: UTF8.self)
        let notes = String(decoding: parts["word/footnotes.xml"]!, as: UTF8.self)
        XCTAssertTrue(document.contains("<w:footnoteReference w:id=\"1\"/>"))
        XCTAssertTrue(notes.contains("<w:footnote w:id=\"1\">"))
        XCTAssertTrue(notes.contains("<w:footnoteRef/>"))
        XCTAssertTrue(notes.contains("הערת שׁוּלַיִם"))
        XCTAssertFalse(document.contains("הערת שׁוּלַיִם"))
        XCTAssertTrue(document.contains("<w:bidi/>"))
        XCTAssertTrue(document.contains("<w:b/><w:bCs/>"))
        XCTAssertTrue(document.contains("<w:hyperlink"))
        XCTAssertTrue(String(decoding: parts["customXml/item1.xml"]!, as: UTF8.self).contains("canonicalKey=\"Berakhot 27b\""))
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root).appendingPathComponent("docx-parts")
            for (path, data) in parts {
                let target = directory.appendingPathComponent(path)
                try FileManager.default.createDirectory(at: target.deletingLastPathComponent(), withIntermediateDirectories: true)
                try data.write(to: target)
            }
        }
    }

    #if canImport(PDFKit)
    func testGeneratedPDFStructureRejectsActualDanglingLegacyReferences() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "PinkhaAuthoringLegacyTagsPublic20261203", withExtension: "pdf"))
        let data = try Data(contentsOf: url)
        // Unmodified R9 output: pages render, but ParentTree/IDTree target
        // nonexistent objects. This is an actual platform-generated fixture.
        XCTAssertThrowsError(try PinkhaPDFExport.validateGeneratedStructure(data)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .exportFailed)
        }
    }

    func testGeneratedPDFStructureAcceptsActualResolvedOriginalHierarchy() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "PinkhaAuthoringStructuredTagsPublic20261204", withExtension: "pdf"))
        let data = try Data(contentsOf: url)
        // Unmodified R11 output uses the public CoreGraphics structure API.
        XCTAssertNoThrow(try PinkhaPDFExport.validateGeneratedStructure(data))
    }

    func testActualPDFHasSelectableHebrewNikudNotesAndMultiplePages() throws {
        let value = try exportFixture(paragraphs: 110)
        let bytes = try PinkhaPDFExport.data(for: value)
        let pdf = try XCTUnwrap(PDFDocument(data: bytes))
        XCTAssertGreaterThan(pdf.pageCount, 2)
        let text = try XCTUnwrap(pdf.string)
        XCTAssertTrue(text.contains("English"))
        XCTAssertTrue(text.contains("explanation"))
        XCTAssertTrue(text.unicodeScalars.contains { $0.value == 0x05E2 })
        XCTAssertTrue(text.unicodeScalars.contains { $0.value == 0x05B0 })
        XCTAssertTrue(text.contains("בְּרָכָה"), "the actual pointed source word remains selectable")
        XCTAssertTrue(text.contains("109"), "last paragraph retained")
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try bytes.write(to: directory.appendingPathComponent("pinkha-hebrew-long-document.pdf"))
        }
    }

    func testSingleLongPDFParagraphNeverFallsBackToUnshapedHebrew() throws {
        let text = Array(repeating: "פסקה שָׁלוֹם ובְּרָכָה. English עיון בסוגיה.", count: 300).joined(separator: " ")
        let value = snapshot(try [.init(id: "long-native-paragraph", text: .init(text: text))])
        do {
            let bytes = try PinkhaPDFExport.data(for: value)
            let pdf = try XCTUnwrap(PDFDocument(data: bytes))
            let extracted = try XCTUnwrap(pdf.string)
            XCTAssertTrue(extracted.contains("פסקה"), "A native paragraph must retain Hebrew order when the platform accepts it")
        } catch PinkhaDocumentExportError.unsupportedBlock(let reason) {
            XCTAssertTrue(reason.contains("CoreText could not safely lay out the complete native paragraph"))
        }
    }


    func testPDFFootnoteLinksResolveAcrossContinuedPagesWithoutChangingSource() throws {
        let firstAnchor = try anchor()
        let secondAnchor = try anchor("00000000-0000-0000-0000-000000000002")
        let firstText = "מָקוֹר ראשון בְּרָכָה English 😀"
        let secondText = "מקור נוסף לעיון"
        let first = try PinkhaSemanticText(text: firstText)
            .capturing(firstAnchor, range: (firstText as NSString).range(of: "בְּרָכָה")).after
        let second = try PinkhaSemanticText(text: secondText)
            .capturing(secondAnchor, range: NSRange(location: 0, length: secondText.utf16.count)).after
        let children = (0..<50).map { "continued-note-\($0)" }
        let sourceURL = try XCTUnwrap(URL(string: "https://www.sefaria.org/Berakhot.27b"))
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "first-source", text: first, style: .numbered(7), direction: .rightToLeft),
            .init(id: "second-source", text: second, direction: .rightToLeft),
            try .init(id: "first-note", text: .init(text: "פתיחה להערה ארוכה עם בְּרָכָה"),
                      inlineStyles: [.init(range: NSRange(location: 0, length: 5), link: sourceURL)],
                      children: children, footnoteAnchor: firstAnchor)
        ]
        for id in children {
            blocks.append(try .init(id: id, text: .init(text: "פסקת המשך מתוך הערת השוליים המקורית. שָׁלוֹם ובְּרָכָה.")))
        }
        blocks.append(try .init(id: "second-note", text: .init(text: "הערה שניה אחרי כל פסקאות ההמשך"),
                                footnoteAnchor: secondAnchor))
        let value = snapshot(blocks)
        let original = value.blocks.map(\.text)

        for legacy in [false, true] {
            let bytes = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
                let directory = URL(fileURLWithPath: root)
                try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                try bytes.write(to: directory.appendingPathComponent(legacy ? "footnote-navigation-legacy.pdf" : "footnote-navigation-modern.pdf"))
            }
            try PinkhaPDFExport.validateGeneratedStructure(bytes)
            let pdf = try XCTUnwrap(PDFDocument(data: bytes))
            let provider = try XCTUnwrap(CGDataProvider(data: bytes as CFData))
            let native = try XCTUnwrap(CGPDFDocument(provider))
            XCTAssertGreaterThan(pdf.pageCount, 1)
            var links: [(page: PDFPage, annotation: PDFAnnotation, destination: PDFDestination, marker: String)] = []
            var sourceLinks = 0
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                let nativePage = try XCTUnwrap(native.page(at: index + 1))
                let dictionary = try XCTUnwrap(nativePage.dictionary)
                var annotations: CGPDFArrayRef?
                guard CGPDFDictionaryGetArray(dictionary, "Annots", &annotations), let annotations else {
                    XCTAssertTrue(page.annotations.isEmpty)
                    continue
                }
                XCTAssertEqual(CGPDFArrayGetCount(annotations), page.annotations.count)
                for position in 0..<CGPDFArrayGetCount(annotations) {
                    var entryReference: CGPDFDictionaryRef?
                    XCTAssertTrue(CGPDFArrayGetDictionary(annotations, position, &entryReference))
                    let entry = try XCTUnwrap(entryReference)
                    let annotation = page.annotations[position]
                    if annotation.url == sourceURL { sourceLinks += 1 }
                    var nativeDestination: CGPDFArrayRef?
                    guard CGPDFDictionaryGetArray(entry, "Dest", &nativeDestination),
                          let nativeDestination else { continue }
                    let destination = try XCTUnwrap(annotation.destination)
                    _ = try XCTUnwrap(destination.page)
                    XCTAssertEqual(CGPDFArrayGetCount(nativeDestination), 5)
                    var x: CGPDFReal = 0, y: CGPDFReal = 0
                    XCTAssertTrue(CGPDFArrayGetNumber(nativeDestination, 2, &x))
                    XCTAssertTrue(CGPDFArrayGetNumber(nativeDestination, 3, &y))
                    XCTAssertEqual(destination.point.x, x, accuracy: 0.001)
                    XCTAssertEqual(destination.point.y, y, accuracy: 0.001)
                    let selected = page.selection(for: annotation.bounds)?.string ?? ""
                    let marker = selected.filter(\.isNumber)
                    XCTAssertTrue(["1", "2"].contains(marker), "The hotspot overlays its actual visible number: \(selected)")
                    links.append((page, annotation, destination, marker))
                    XCTAssertGreaterThan(annotation.bounds.width, 0)
                    XCTAssertGreaterThan(annotation.bounds.height, 0)
                    XCTAssertLessThan(annotation.bounds.width, 24, "The hotspot covers its number, not adjacent RTL text.")
                    let center = CGPoint(x: annotation.bounds.midX, y: annotation.bounds.midY)
                    XCTAssertNotNil(page.annotation(at: center), "The actual PDFKit page must hit-test the visible marker.")
                }
            }
            XCTAssertEqual(links.count, 4)
            XCTAssertEqual(sourceLinks, 1, "A note number must not inherit the first source word's external URL.")
            for number in ["1", "2"] {
                XCTAssertEqual(links.filter { $0.marker == number }.count, 2)
            }
            for link in links {
                let targets = links.filter {
                    $0.page === link.destination.page &&
                    $0.annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(link.destination.point)
                }
                XCTAssertEqual(targets.count, 1, "The destination resolves to exactly one counterpart marker.")
                let target = try XCTUnwrap(targets.first)
                XCTAssertEqual(target.marker, link.marker)
                XCTAssertTrue(target.destination.page === link.page)
                XCTAssertTrue(link.annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.destination.point),
                              "The note number must navigate back to the same source marker.")
            }
            let onward = links.filter {
                guard let targetPage = $0.destination.page else { return false }
                return pdf.index(for: targetPage) > pdf.index(for: $0.page)
            }
            XCTAssertEqual(onward.count, 1, "The later note begins on a continuation page.")
            XCTAssertEqual(onward.first?.marker, "2")
            XCTAssertEqual(value.blocks.map(\.text), original, "Export must preserve the exact original text and semantic marks.")
            print("PDF_FOOTNOTE_LINKS legacy=\(legacy) pages=\(pdf.pageCount) internal=\(links.count) sourceURLs=\(sourceLinks)")
        }
    }

    func testPDFContinuesActualFootnoteParagraphsAcrossPages() throws {
        let a = try anchor()
        let native = try PinkhaSemanticText(text: "מקור מדויק").capturing(a, range: NSRange(location: 0, length: 10)).after
        let childIDs = (1..<30).map { "note-child-\($0)" }
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "source", text: native),
            try .init(id: "body-end", text: .init(text: "body-end English עברית")),
            try .init(id: "note-parent", text: .init(text: "הערת שוליים עם מקור מדויק. note-end-0"), children: childIDs, footnoteAnchor: a)
        ]
        for index in 1..<30 {
            blocks.append(try .init(id: "note-child-\(index)", text: .init(text: "פסקה של הערת שוליים מתוך המסמך המקורי. The original footnote text continues. note-end-\(index)")))
        }
        let bytes = try PinkhaPDFExport.data(for: snapshot(blocks))
        let pdf = try XCTUnwrap(PDFDocument(data: bytes))
        XCTAssertGreaterThan(pdf.pageCount, 1)
        let extracted = try XCTUnwrap(pdf.string)
        XCTAssertTrue(extracted.contains("body-end"))
        for index in 0..<30 { XCTAssertTrue(extracted.contains("note-end-\(index)"), "Retain footnote paragraph \(index)") }
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            try bytes.write(to: URL(fileURLWithPath: root).appendingPathComponent("pinkha-footnote-continuation.pdf"))
        }
    }

    func testPDFCheckboxStateDirectionAndRichLinksPreserveOriginalText() throws {
        let cases: [(checked: Bool, direction: PinkhaAuthoringDirection, text: String, linked: String)] = [
            (false, .rightToLeft, "משימהפתוחה בְּרָכָה English 😀", "משימהפתוחה"),
            (true, .rightToLeft, "משימהסגורה שָׁלוֹם English 😀", "משימהסגורה"),
            (false, .leftToRight, "OpenTask 😀 with Hebrew בְּרָכָה", "OpenTask"),
            (true, .leftToRight, "CompletedTask 😀 with Hebrew שָׁלוֹם", "CompletedTask")
        ]
        let blocks = try cases.enumerated().map { index, item in
            let range = (item.text as NSString).range(of: item.linked)
            return PinkhaAuthoringBlock(
                id: "checkbox-\(index)", text: try .init(text: item.text), style: .checkbox(item.checked),
                inlineStyles: [.init(range: range, styles: [.bold, .underline],
                                     link: URL(string: "https://example.org/task/\(index)")!)],
                direction: item.direction
            )
        }
        let value = snapshot(blocks)
        let originalText = blocks.map(\.text), originalStyles = blocks.map(\.inlineStyles)
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try saveCheckboxPDF(data, name: legacy ? "checkbox-rich-legacy" : "checkbox-rich-modern")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertEqual(pdf.pageCount, 1)
            let page = try XCTUnwrap(pdf.page(at: 0))
            XCTAssertEqual(pdf.findString("☐", withOptions: []).count, 2)
            XCTAssertEqual(pdf.findString("☑", withOptions: []).count, 2)
            XCTAssertEqual(page.annotations.count, cases.count)
            for (index, item) in cases.enumerated() {
                let url = try XCTUnwrap(URL(string: "https://example.org/task/\(index)"))
                let annotation = try XCTUnwrap(page.annotations.first { $0.url == url })
                let selected = page.selection(for: annotation.bounds)?.string ?? ""
                XCTAssertTrue(selected.contains(item.linked), "The link still covers the original source word: \(selected)")
                XCTAssertFalse(selected.contains("☐") || selected.contains("☑"), "The layout prefix is outside original link ranges.")
                let symbol = item.checked ? "☑" : "☐"
                let markers = pdf.findString(symbol, withOptions: []).filter {
                    abs($0.bounds(for: page).midY - annotation.bounds.midY) < 8
                }
                XCTAssertEqual(markers.count, 1, "Exactly one state glyph appears on this native text line.")
                if let bounds = markers.first?.bounds(for: page) {
                    XCTAssertGreaterThan(bounds.width, 0)
                    if item.direction == .rightToLeft {
                        XCTAssertGreaterThan(bounds.minX, annotation.bounds.maxX - 1)
                    } else {
                        XCTAssertLessThan(bounds.maxX, annotation.bounds.minX + 1)
                    }
                }
            }
            let actual = try checkboxActualText(data)
            XCTAssertEqual(actual.filter { $0 == "☐" }.count, 2)
            XCTAssertEqual(actual.filter { $0 == "☑" }.count, 2)
            for item in cases { XCTAssertTrue(actual.contains(item.text)) }
            XCTAssertEqual(value.blocks.map(\.text), originalText)
            XCTAssertEqual(value.blocks.map(\.inlineStyles), originalStyles)
            print("PDF_CHECKBOX_RICH legacy=\(legacy) states=4 directions=RTL,LTR sourceLinks=4")
        }
    }

    func testPDFCheckboxFootnoteOffsetsSurviveLongBodyAndContinuedNotes() throws {
        let firstAnchor = try anchor()
        let secondAnchor = try anchor("00000000-0000-0000-0000-000000000002")
        let firstText = "משימה עם בְּרָכָה ומקור מדויק 😀"
        let secondText = "CompletedTask with an exact source 😀"
        let first = try PinkhaSemanticText(text: firstText)
            .capturing(firstAnchor, range: (firstText as NSString).range(of: "בְּרָכָה")).after
        let second = try PinkhaSemanticText(text: secondText)
            .capturing(secondAnchor, range: (secondText as NSString).range(of: "exact source")).after
        let longText = String(repeating: "כתיבה ארוכה שומרת על המשימה המקורית ועל סימון התיבה. ", count: 160) + "סיוםמשימהארוכה"
        let children = (0..<45).map { "checkbox-note-child-\($0)" }
        let sourceURL = try XCTUnwrap(URL(string: "https://www.sefaria.org/Berakhot.27b"))
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "unchecked-reference", text: first, style: .checkbox(false), direction: .rightToLeft),
            .init(id: "checked-reference", text: second, style: .checkbox(true), direction: .leftToRight),
            try .init(id: "long-checkbox", text: .init(text: longText), style: .checkbox(true), direction: .rightToLeft),
            try .init(id: "checked-note", text: .init(text: "פתיחה להערה ארוכה עם בְּרָכָה"), style: .checkbox(true),
                      inlineStyles: [.init(range: NSRange(location: 0, length: 5), link: sourceURL)],
                      children: children, footnoteAnchor: firstAnchor)
        ]
        for id in children {
            blocks.append(try .init(id: id, text: .init(text: "פסקת המשך מתוך הערת השוליים המקורית. שָׁלוֹם ובְּרָכָה.")))
        }
        blocks.append(try .init(id: "unchecked-note", text: .init(text: "הערה שניה אחרי כל פסקאות ההמשך"),
                                style: .checkbox(false), footnoteAnchor: secondAnchor))
        let value = snapshot(blocks)
        let originalText = value.blocks.map(\.text), originalStyles = value.blocks.map(\.inlineStyles)
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try saveCheckboxPDF(data, name: legacy ? "checkbox-notes-legacy" : "checkbox-notes-modern")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 2)
            XCTAssertEqual(pdf.findString("☐", withOptions: []).count, 2)
            XCTAssertEqual(pdf.findString("☑", withOptions: []).count, 3)
            XCTAssertEqual(pdf.findString("סיוםמשימהארוכה", withOptions: []).count, 1)
            var links: [(page: PDFPage, annotation: PDFAnnotation, destination: PDFDestination, marker: String)] = []
            var externalCount = 0
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                for annotation in page.annotations {
                    if annotation.url == sourceURL {
                        externalCount += 1
                        let selected = page.selection(for: annotation.bounds)?.string ?? ""
                        XCTAssertTrue(selected.contains("פתיחה"))
                        XCTAssertFalse(selected.contains("☑") || selected.contains("☐"))
                    }
                    guard let destination = annotation.destination else { continue }
                    let selected = page.selection(for: annotation.bounds)?.string ?? ""
                    let marker = selected.filter(\.isNumber)
                    XCTAssertTrue(["1", "2"].contains(marker))
                    XCTAssertFalse(selected.contains("☑") || selected.contains("☐"))
                    XCTAssertLessThan(annotation.bounds.width, 24)
                    links.append((page, annotation, destination, marker))
                }
            }
            XCTAssertEqual(links.count, 4)
            XCTAssertEqual(externalCount, 1)
            for link in links {
                let matches = links.filter {
                    $0.page === link.destination.page &&
                    $0.annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(link.destination.point)
                }
                XCTAssertEqual(matches.count, 1)
                let target = try XCTUnwrap(matches.first)
                XCTAssertEqual(target.marker, link.marker)
                XCTAssertTrue(target.destination.page === link.page)
                XCTAssertTrue(link.annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.destination.point))
            }
            XCTAssertTrue(links.contains { link in
                link.marker == "2" && link.destination.page.map { pdf.index(for: $0) > pdf.index(for: link.page) } == true
            }, "The second checkbox note still resolves across continuation pages.")
            let actual = try checkboxActualText(data)
            XCTAssertEqual(actual.filter { $0 == "☐" }.count, 2)
            XCTAssertEqual(actual.filter { $0 == "☑" }.count, 3)
            XCTAssertTrue(actual.contains("סיוםמשימהארוכה"))
            XCTAssertEqual(value.blocks.map(\.text), originalText)
            XCTAssertEqual(value.blocks.map(\.inlineStyles), originalStyles)
            print("PDF_CHECKBOX_NOTES legacy=\(legacy) pages=\(pdf.pageCount) checkboxes=5 reciprocalLinks=4 sourceLinks=1")
        }
    }

    private func saveCheckboxPDF(_ data: Data, name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name + ".pdf"))
        }
    }

    private func checkboxActualText(_ data: Data) throws -> String {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?, logical: CGPDFDictionaryRef?, children: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        let structure = try XCTUnwrap(root)
        XCTAssertTrue(CGPDFDictionaryGetDictionary(structure, "K", &logical))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(logical), "K", &children))
        let items = try XCTUnwrap(children)
        var text = ""
        for index in 0..<CGPDFArrayGetCount(items) {
            var item: CGPDFDictionaryRef?, actual: CGPDFStringRef?
            XCTAssertTrue(CGPDFArrayGetDictionary(items, index, &item))
            XCTAssertTrue(CGPDFDictionaryGetString(try XCTUnwrap(item), "ActualText", &actual))
            text += try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
        }
        var parents: CGPDFDictionaryRef?, rows: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(structure, "ParentTree", &parents))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(parents), "Nums", &rows))
        let numbers = try XCTUnwrap(rows)
        XCTAssertEqual(CGPDFArrayGetCount(numbers), document.numberOfPages * 2)
        for index in 0..<document.numberOfPages {
            let page = try XCTUnwrap(document.page(at: index + 1)?.dictionary)
            var key = CGPDFInteger(-1), rowKey = CGPDFInteger(-1), row: CGPDFArrayRef?
            XCTAssertTrue(CGPDFDictionaryGetInteger(page, "StructParents", &key))
            XCTAssertTrue(CGPDFArrayGetInteger(numbers, index * 2, &rowKey))
            XCTAssertEqual(key, rowKey)
            XCTAssertTrue(CGPDFArrayGetArray(numbers, index * 2 + 1, &row))
            let entries = try XCTUnwrap(row)
            for mcid in 0..<CGPDFArrayGetCount(entries) {
                var object: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(entries, mcid, &object))
                if CGPDFObjectGetType(try XCTUnwrap(object)) == .null { continue }
                var item: CGPDFDictionaryRef?, owningPage: CGPDFDictionaryRef?, identifier = CGPDFInteger(-1)
                XCTAssertTrue(CGPDFArrayGetDictionary(entries, mcid, &item))
                let element = try XCTUnwrap(item)
                XCTAssertTrue(CGPDFDictionaryGetDictionary(element, "Pg", &owningPage))
                XCTAssertEqual(owningPage, page)
                XCTAssertTrue(CGPDFDictionaryGetInteger(element, "K", &identifier))
                XCTAssertEqual(identifier, mcid)
            }
        }
        return text
    }



    func testPDFNativeIndentationKeepsOriginalHierarchyInBothDirections() throws {
        let url = try XCTUnwrap(URL(string: "https://example.org/original-nested-source"))
        for rtl in [false, true] {
            let direction: PinkhaAuthoringDirection = rtl ? .rightToLeft : .leftToRight
            func block(_ id: String, _ word: String, style: PinkhaAuthoringBlockStyle = .paragraph,
                       level: Int = 0, points: Double = 0, children: [String] = [], linked: Bool = false) throws -> PinkhaAuthoringBlock {
                let text = word + " בְּרָכָה English 😀"
                return try .init(id: id, text: .init(text: text), style: style,
                    inlineStyles: linked ? [.init(range: (text as NSString).range(of: word), styles: .underline, link: url)] : [],
                    children: children, direction: direction, indentationLevel: level, indentationPoints: points)
            }
            let blocks = try [
                block("root", "שורשרשימה", style: .numbered(1), children: ["child"]),
                block("child", "ילדרשימה", style: .numbered(1), level: 1, points: 20, children: ["grandchild"], linked: true),
                block("grandchild", "נכדרשימה", style: .numbered(1), level: 2, points: 40),
                block("outer", "המשךשורש", style: .numbered(2)),
                block("plain", "פסקתייחוס"),
                block("quote", "אבציטוט", style: .quote, children: ["quote-child"]),
                block("quote-child", "ילדציטוט", level: 1, points: 48),
                block("task", "משימתייחוס", style: .checkbox(true), children: ["task-child"]),
                block("task-child", "משימהמקוננת", style: .checkbox(true), level: 1, points: 20)
            ]
            let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
                title: "", localeIdentifier: rtl ? "he" : "en", blocks: blocks)
            let source = value.blocks.map(\.text)
            for legacy in [false, true] {
                let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
                try saveCheckboxPDF(data, name: "native-indentation-\(rtl ? "rtl" : "ltr")-\(legacy ? "legacy" : "modern")")
                try PinkhaPDFExport.validateGeneratedStructure(data)
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertEqual(pdf.pageCount, 1)
                let page = try XCTUnwrap(pdf.page(at: 0))
                func leading(_ word: String) throws -> CGFloat {
                    let matches = pdf.findString(word, withOptions: [])
                    XCTAssertEqual(matches.count, 1)
                    let selection = try XCTUnwrap(matches.first)
                    XCTAssertTrue(selection.pages.first === page)
                    let bounds = selection.bounds(for: page)
                    return rtl ? bounds.maxX : bounds.minX
                }
                let sign: CGFloat = rtl ? -1 : 1
                let root = try leading("שורשרשימה")
                XCTAssertEqual(try leading("ילדרשימה") - root, sign * 20, accuracy: 0.75)
                XCTAssertEqual(try leading("נכדרשימה") - root, sign * 40, accuracy: 0.75)
                XCTAssertEqual(try leading("המשךשורש") - root, 0, accuracy: 0.75)
                XCTAssertEqual(try leading("ילדציטוט") - leading("פסקתייחוס"), sign * 48, accuracy: 0.75)
                XCTAssertEqual(try leading("משימהמקוננת") - leading("משימתייחוס"), sign * 20, accuracy: 0.75)
                let links = page.annotations.filter { $0.url == url }
                XCTAssertEqual(links.count, 1)
                let link = try XCTUnwrap(links.first)
                XCTAssertTrue((page.selection(for: link.bounds)?.string ?? "").contains("ילדרשימה"))
                XCTAssertEqual(pdf.findString("☑", withOptions: []).count, 2)
                let actual = try checkboxActualText(data)
                for block in blocks { XCTAssertTrue(actual.contains(block.text.text)) }
                XCTAssertEqual(value.blocks.map(\.text), source)
                print("PDF_NATIVE_INDENT rtl=\(rtl) legacy=\(legacy) pages=\(pdf.pageCount) levels=0,1,2,0 quote=48 checkbox=20 links=1")
            }
        }
    }

    func testPDFNativeIndentationNormalizesLongFootnoteSubtreesAndRejectsUnusableWidth() throws {
        let a = try anchor()
        let bodyText = "הפניהמקורית נשארת בתוך הפסקה המקורית."
        let marked = try PinkhaSemanticText(text: bodyText)
            .capturing(a, range: (bodyText as NSString).range(of: "הפניהמקורית")).after
        // Keep the same 200 source units in complete native paragraphs.
        // The original bounded typesetter rejects one oversized niqqud paragraph.
        let noteParagraph = String(repeating: "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. ", count: 50)
        let longNote = "תחילתהערהמקוננת " +
            Array(repeating: noteParagraph, count: 4).joined(separator: "\n") +
            "סיוםהערהמקוננת"
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "body", text: marked, direction: .rightToLeft, indentationLevel: 1, indentationPoints: 20),
            try .init(id: "note", text: .init(text: "שורשהערה"), children: ["note-child", "note-reset"],
                direction: .rightToLeft, indentationLevel: 3, indentationPoints: 68, footnoteAnchor: a),
            try .init(id: "note-child", text: .init(text: longNote), children: ["note-grandchild"],
                direction: .rightToLeft, indentationLevel: 4, indentationPoints: 88),
            try .init(id: "note-grandchild", text: .init(text: "נכדהערהמקורית"),
                direction: .rightToLeft, indentationLevel: 5, indentationPoints: 108),
            try .init(id: "note-reset", text: .init(text: "בדיקתאפסמקורית"),
                direction: .rightToLeft, indentationLevel: 0, indentationPoints: 0)
        ]
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: blocks)
        let source = blocks.map(\.text)
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try saveCheckboxPDF(data, name: "native-indentation-notes-\(legacy ? "legacy" : "modern")")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 1)
            XCTAssertLessThan(pdf.pageCount, 20)
            func rightEdge(_ word: String) throws -> CGFloat {
                let matches = pdf.findString(word, withOptions: [])
                XCTAssertEqual(matches.count, 1)
                let selection = try XCTUnwrap(matches.first), page = try XCTUnwrap(selection.pages.first)
                return selection.bounds(for: page).maxX
            }
            let zero = try rightEdge("בדיקתאפסמקורית")
            XCTAssertEqual(try rightEdge("תחילתהערהמקוננת") - zero, -20, accuracy: 0.75)
            XCTAssertEqual(try rightEdge("נכדהערהמקורית") - zero, -40, accuracy: 0.75)
            XCTAssertEqual(pdf.findString("סיוםהערהמקוננת", withOptions: []).count, 1)
            var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                for annotation in page.annotations {
                    if let destination = annotation.destination {
                        links.append((page, annotation, destination))
                        XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                    }
                }
            }
            XCTAssertEqual(links.count, 2)
            for (page, annotation, destination) in links {
                let targets = links.filter {
                    $0.0 === destination.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                }
                XCTAssertEqual(targets.count, 1)
                let target = try XCTUnwrap(targets.first)
                XCTAssertTrue(target.2.page === page)
                XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
            }
            let actual = try checkboxActualText(data)
            XCTAssertTrue(actual.contains("שורשהערה"))
            XCTAssertTrue(actual.contains("סיוםהערהמקוננת"))
            XCTAssertTrue(actual.contains("נכדהערהמקורית"))
            XCTAssertEqual(value.blocks.map(\.text), source)
            print("PDF_NATIVE_INDENT_NOTES legacy=\(legacy) pages=\(pdf.pageCount) normalized=0,20,40,0 links=2")
        }
        let oversized = try PinkhaAuthoringBlock(id: "too-deep", text: .init(text: "מקור"),
            indentationLevel: 30, indentationPoints: 600)
        let refused = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: [oversized])
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: refused)) {
            guard let error = $0 as? PinkhaDocumentExportError, case .unsupportedBlock = error else {
                return XCTFail("Unusable native indentation must be rejected explicitly, not flattened: \($0)")
            }
        }
    }

    func testPDFKeepsHeadingWithFollowingNativeParagraph() throws {
        let url = try XCTUnwrap(URL(string: "https://example.org/original-heading"))
        let firstWord = "ראשיתגוף"
        let bodyText = firstWord + " " + String(repeating: "תוכן מקורי של פסקה ארוכה בעקבות הכותרת. ", count: 70) + "סיוםגוףמקורי"
        let cases: [(name: String, style: PinkhaAuthoringBlockStyle, chained: Bool, oversized: Bool)] = [
            ("heading", .heading(1), false, false),
            ("title", .title, false, false),
            ("chain", .heading(1), true, false),
            ("oversized", .heading(1), false, true)
        ]
        for item in cases {
            let a = try anchor()
            let marked = try PinkhaSemanticText(text: bodyText)
                .capturing(a, range: (bodyText as NSString).range(of: firstWord)).after
            let headingText = "כותרתלבדיקה בְּרָכָה " +
                (item.oversized ? String(repeating: "כותרת ארוכה מאוד ממשיכה באותו רצף מקורי. ", count: 100) : "") +
                "סיוםכותרתמקורית"
            let count = item.oversized ? 0 : 30
            var blocks = try (0..<count).map { index in
                try PinkhaAuthoringBlock(id: "fill-\(index)", text: .init(text: "פסקת מילוי לפני הכותרת המקורית."))
            }
            blocks.append(try .init(id: "heading", text: .init(text: headingText), style: item.style,
                                   inlineStyles: [.init(range: (headingText as NSString).range(of: "כותרתלבדיקה"), link: url)]))
            if item.chained {
                blocks.append(try .init(id: "subheading", text: .init(text: "כותרתמשנהמקורית"), style: .heading(2)))
            }
            blocks.append(.init(id: "body", text: marked))
            blocks.append(try note(a, text: "הערה מקורית נשארת מקושרת גם אחרי מעבר הכותרת לעמוד הבא."))
            let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
                title: "", localeIdentifier: "he-IL", blocks: blocks)
            let original = value.blocks.map(\.text)
            for legacy in [false, true] {
                let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
                try saveCheckboxPDF(data, name: "heading-flow-\(item.name)-\(legacy ? "legacy" : "modern")")
                try PinkhaPDFExport.validateGeneratedStructure(data)
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertGreaterThan(pdf.pageCount, 1)
                XCTAssertLessThan(pdf.pageCount, 12, "Oversized heading groups must keep making progress without empty-page loops.")
                let heading = try XCTUnwrap(pdf.findString("כותרתלבדיקה", withOptions: []).first)
                let body = try XCTUnwrap(pdf.findString(firstWord, withOptions: []).first)
                let headingPage = try XCTUnwrap(heading.pages.first), bodyPage = try XCTUnwrap(body.pages.first)
                if !item.oversized {
                    XCTAssertEqual(pdf.index(for: headingPage), pdf.index(for: bodyPage),
                                   "Keep the complete heading group and the first body line together when they fit on a fresh page.")
                    XCTAssertEqual(pdf.index(for: headingPage), 1, "The observed bottom-page heading moves to the next original page.")
                } else {
                    XCTAssertGreaterThan(pdf.index(for: bodyPage), pdf.index(for: headingPage))
                }
                if item.chained {
                    let subheading = try XCTUnwrap(pdf.findString("כותרתמשנהמקורית", withOptions: []).first?.pages.first)
                    XCTAssertTrue(subheading === bodyPage, "Consecutive native headings form one keep-with-next group.")
                }
                XCTAssertEqual(pdf.findString("סיוםכותרתמקורית", withOptions: []).count, 1)
                XCTAssertEqual(pdf.findString("סיוםגוףמקורי", withOptions: []).count, 1)
                var internalLinks: [(PDFPage, PDFAnnotation, PDFDestination)] = []
                var headingLinks = 0
                for index in 0..<pdf.pageCount {
                    let page = try XCTUnwrap(pdf.page(at: index))
                    for annotation in page.annotations {
                        if annotation.url == url {
                            headingLinks += 1
                            XCTAssertTrue(page === headingPage)
                            XCTAssertTrue((page.selection(for: annotation.bounds)?.string ?? "").contains("כותרתלבדיקה"))
                        }
                        if let destination = annotation.destination {
                            internalLinks.append((page, annotation, destination))
                            XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                        }
                    }
                }
                XCTAssertEqual(headingLinks, 1)
                XCTAssertEqual(internalLinks.count, 2)
                for (page, annotation, destination) in internalLinks {
                    let targets = internalLinks.filter {
                        $0.0 === destination.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                    }
                    XCTAssertEqual(targets.count, 1)
                    let target = try XCTUnwrap(targets.first)
                    XCTAssertTrue(target.2.page === page)
                    XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
                }
                let actual = try checkboxActualText(data)
                XCTAssertTrue(actual.contains(headingText), "Full original heading Unicode survives native pagination and structure tagging.")
                XCTAssertTrue(actual.contains("סיוםגוףמקורי"))
                XCTAssertEqual(value.blocks.map(\.text), original)
                print("PDF_HEADING_FLOW kind=\(item.name) legacy=\(legacy) pages=\(pdf.pageCount) headingPage=\(pdf.index(for: headingPage)) bodyPage=\(pdf.index(for: bodyPage)) links=2+1")
            }
        }
    }


    func testPDFWrappedNativeListLinesKeepTheirContentColumn() throws {
        let bodyURL = try XCTUnwrap(URL(string: "https://example.org/original-list-body"))
        let noteURL = try XCTUnwrap(URL(string: "https://example.org/original-list-note"))
        let cases: [(name: String, style: PinkhaAuthoringBlockStyle)] = [
            ("bullet", .bullet), ("numbered", .numbered(12)), ("checkbox", .checkbox(true))
        ]
        for rtl in [false, true] {
            let direction: PinkhaAuthoringDirection = rtl ? .rightToLeft : .leftToRight
            let bodyStart = rtl ? "ראשיתגוף" : "BodyStart"
            let bodyBreak = rtl ? "מעברגוף" : "BodyBreak"
            let bodyEnd = rtl ? "סיוםגוף" : "BodyEnd"
            let noteStart = rtl ? "ראשיתהערה" : "NoteStart"
            let noteBreak = rtl ? "מעברהערה" : "NoteBreak"
            let noteEnd = rtl ? "סיומהערה" : "NoteEnd"
            let words = rtl ? "מלל מקורי מנוקד בְּרָכָה ממשיך בתוך אותו טור תוכן. " :
                "Original source content continues in the same native text column. "
            func originalText(_ first: String, _ next: String, _ last: String) -> String {
                first + " " + String(repeating: words, count: 8) + "\n" +
                    next + " " + String(repeating: words, count: 3) + last
            }
            let bodyText = originalText(bodyStart, bodyBreak, bodyEnd)
            let noteText = originalText(noteStart, noteBreak, noteEnd)
            let a = try anchor()
            let marked = try PinkhaSemanticText(text: bodyText)
                .capturing(a, range: (bodyText as NSString).range(of: bodyEnd)).after
            for item in cases {
                let blocks: [PinkhaAuthoringBlock] = [
                    .init(id: "body", text: marked, style: item.style,
                        inlineStyles: [.init(range: (bodyText as NSString).range(of: bodyStart),
                                             styles: [.bold, .underline], link: bodyURL)],
                        direction: direction, indentationLevel: 1, indentationPoints: 20),
                    try .init(id: "note", text: .init(text: noteText), style: item.style,
                        inlineStyles: [.init(range: (noteText as NSString).range(of: noteStart),
                                             styles: [.bold, .underline], link: noteURL)],
                        direction: direction, indentationLevel: 3, indentationPoints: 60, footnoteAnchor: a)
                ]
                let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
                    title: "", localeIdentifier: rtl ? "he" : "en", blocks: blocks)
                let source = blocks.map(\.text), spans = blocks.map(\.inlineStyles)
                for legacy in [false, true] {
                    let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
                    try saveCheckboxPDF(data, name: "wrapped-list-\(item.name)-\(rtl ? "rtl" : "ltr")-\(legacy ? "legacy" : "modern")")
                    try PinkhaPDFExport.validateGeneratedStructure(data)
                    let pdf = try XCTUnwrap(PDFDocument(data: data))
                    XCTAssertEqual(pdf.pageCount, 1, "The complete body and original note fit this single-page fixture.")
                    let page = try XCTUnwrap(pdf.page(at: 0))
                    let pageBox = page.bounds(for: .mediaBox)
                    let allLines = try XCTUnwrap(page.selection(for: pageBox)).selectionsByLine()
                    func wordBounds(_ word: String) throws -> CGRect {
                        let matches = pdf.findString(word, withOptions: [])
                        XCTAssertEqual(matches.count, 1, "\(word) must remain selectable once.")
                        let selection = try XCTUnwrap(matches.first)
                        XCTAssertTrue(selection.pages.first === page)
                        return selection.bounds(for: page)
                    }
                    func leading(_ rect: CGRect) -> CGFloat { rtl ? rect.maxX : rect.minX }
                    for (role, firstWord, breakWord, lastWord) in [
                        ("body", bodyStart, bodyBreak, bodyEnd), ("note", noteStart, noteBreak, noteEnd)
                    ] {
                        let first = try wordBounds(firstWord), last = try wordBounds(lastWord)
                        let lines = allLines.filter {
                            let bounds = $0.bounds(for: page)
                            return bounds.midY <= first.maxY + 0.5 && bounds.midY >= last.minY - 0.5 &&
                                ($0.string ?? "").contains(where: \.isLetter)
                        }.sorted { $0.bounds(for: page).midY > $1.bounds(for: page).midY }
                        XCTAssertGreaterThanOrEqual(lines.count, 4, "The fixture must exercise actual wrapped lines and a source paragraph break.")
                        let firstEdge = leading(first)
                        let edges = lines.dropFirst().map { leading($0.bounds(for: page)) }
                        for edge in edges {
                            XCTAssertEqual(edge, firstEdge, accuracy: 0.9,
                                "\(item.name) \(role) rtl=\(rtl): continuation lines belong to the original content column after the marker.")
                        }
                        let breakEdge = leading(try wordBounds(breakWord))
                        XCTAssertEqual(breakEdge, firstEdge, accuracy: 0.9,
                            "A later paragraph in one native list block keeps the same content column.")
                        for line in lines {
                            let bounds = line.bounds(for: page)
                            XCTAssertGreaterThanOrEqual(bounds.minX, 47)
                            XCTAssertLessThanOrEqual(bounds.maxX, pageBox.maxX - 47)
                        }
                        print("PDF_LIST_WRAP case=\(item.name) rtl=\(rtl) legacy=\(legacy) role=\(role) lines=\(lines.count) first=\(firstEdge) continuation=\(edges) paragraphBreak=\(breakEdge)")
                    }
                    for (url, word) in [(bodyURL, bodyStart), (noteURL, noteStart)] {
                        let links = page.annotations.filter { $0.url == url }
                        XCTAssertEqual(links.count, 1)
                        let link = try XCTUnwrap(links.first)
                        let selection = page.selection(for: link.bounds)?.string ?? ""
                        XCTAssertTrue(selection.contains(word), "Original inline link offsets must exclude every generated prefix.")
                        XCTAssertFalse(selection.contains("•"))
                        XCTAssertFalse(selection.contains("☑"))
                    }
                    let links = page.annotations.compactMap { annotation -> (PDFAnnotation, PDFDestination)? in
                        guard let destination = annotation.destination else { return nil }
                        return (annotation, destination)
                    }
                    XCTAssertEqual(links.count, 2)
                    for (annotation, destination) in links {
                        XCTAssertTrue(destination.page === page)
                        XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                        let targets = links.filter { $0.0.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point) }
                        XCTAssertEqual(targets.count, 1)
                        XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(try XCTUnwrap(targets.first).1.point))
                    }
                    let actual = try checkboxActualText(data)
                    XCTAssertTrue(actual.contains(bodyText), "Logical Unicode preserves the full original body, including its paragraph break and niqqud.")
                    XCTAssertTrue(actual.contains(noteText), "Logical Unicode preserves the full original note.")
                    XCTAssertEqual(value.blocks.map(\.text), source)
                    XCTAssertEqual(value.blocks.map(\.inlineStyles), spans)
                }
            }
        }
    }

    #endif

    func testThousandNativeBlocksAndHundredFootnotesRemainOrdered() throws {
        var blocks: [PinkhaAuthoringBlock] = []
        for index in 0..<1000 {
            let text = "סוגיה \(index) English שָׁלוֹם 😀"
            let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
            let body = try PinkhaSemanticText(text: text)
            if index % 10 == 0 {
                let marked = try body.capturing(anchor, range: NSRange(location: 0, length: 5)).after
                blocks.append(.init(id: "p\(index)", text: marked))
                blocks.append(try note(anchor, id: "n\(index)"))
            } else { blocks.append(.init(id: "p\(index)", text: body)) }
        }
        let start = Date()
        let projection = try PinkhaFootnoteProjection(snapshot: snapshot(blocks))
        let elapsed = Date().timeIntervalSince(start)
        XCTAssertEqual(projection.entries.count, 100)
        XCTAssertEqual(projection.entries.map(\.number), Array(1...100))
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertLessThan(elapsed, 5, "A bounded regression budget; measured elapsed=\(elapsed)")
        print("AUTHORING_PERFORMANCE blocks=1100 notes=100 seconds=\(elapsed)")
    }

    private func source() -> TorahAssociationItem {
        .init(id: "source", kind: .ref, role: .sourceQuote, providerID: "sefaria", externalID: "Berakhot 27b", canonicalKey: "Berakhot 27b", labelHe: "ברכות כ״ז ע״ב", labelEn: "Berakhot 27b")
    }

    private func exportFixture(paragraphs: Int) throws -> PinkhaDocumentExportSnapshot {
        let a = try anchor()
        let initial = "עִיּוּן בסוגיה English 😀 — מקור מדויק"
        let text = try PinkhaSemanticText(text: initial).capturing(a, range: NSRange(location: 0, length: 7)).after
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "main", text: text, inlineStyles: [
                .init(range: NSRange(location: 0, length: 7), styles: [.bold]),
                .init(range: (initial as NSString).range(of: "English"), link: URL(string: "https://www.sefaria.org/Berakhot.27b"))
            ], citations: [source()])
        ]
        for number in 0..<paragraphs {
            blocks.append(try .init(id: "paragraph-\(number)", text: .init(text: "פסקה \(number): שָׁלוֹם ובְּרָכָה. English text with Hebrew, numbers 15/16, and precise citations. עיון ושאלות נוספות בלימוד הסוגיה.")))
        }
        blocks.append(try note(a))
        return snapshot(blocks)
    }
}