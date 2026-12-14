import Foundation
import XCTest
#if canImport(CryptoKit)
import CryptoKit
#endif
@testable import PinkhaKit

final class PinkhaFootnoteBatchResolutionTests: XCTestCase {
    private typealias Resolver = PinkhaSemanticTextAnchorResolver

    private func anchor(_ number: Int, space: String = "space", object: String = "document") throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: space, objectID: object,
            id: XCTUnwrap(UUID(uuidString: String(format: "00000000-0000-0000-0000-%012x", number))))
    }

    private func document(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "Native batch notes",
            localeIdentifier: "he-IL", blocks: blocks)
    }

    private func marked(_ value: String, _ anchor: PinkhaSemanticTextAnchor, _ range: NSRange? = nil) throws -> PinkhaSemanticText {
        try .init(text: value, marks: [.init(anchor: anchor,
            range: range ?? NSRange(location: 0, length: value.utf16.count))])
    }

    func testManyNativeNotesKeepNumberingSourceBytesAndCompleteDOCXParts() throws {
        for count in [128, 512, 1024] {
            var native: [PinkhaAuthoringBlock] = []
            var bodies: [PinkhaAuthoringBlock] = []
            var anchors: [PinkhaSemanticTextAnchor] = []
            for index in 0..<count {
                let a = try anchor(index + 1)
                anchors.append(a)
                let text = "REF\(index) שָׁלוֹם English 👩🏽‍💻 e\u{0301}"
                native.append(.init(id: "source-e\u{0301}-\(index)", text: try marked(text, a)))
                bodies.append(.init(id: "note-e\u{0301}-\(index)",
                    text: try .init(text: "NOTE\(index) עִיּוּן source \(index)"),
                    footnoteAnchor: a))
            }
            // Physical note-body order cannot decide reference numbering.
            let value = document(native + bodies.reversed())
            let ids = value.blocks.map { Data($0.id.utf8) }
            let contents = value.blocks.map(\.text)
            var elapsed: [Double] = []
            for _ in 0..<3 {
                let start = Date()
                let projection = try PinkhaFootnoteProjection(snapshot: value)
                elapsed.append(Date().timeIntervalSince(start))
                XCTAssertTrue(projection.issues.isEmpty)
                XCTAssertEqual(projection.entries.count, count)
                XCTAssertEqual(projection.bodyBlockIDs.count, count)
                XCTAssertEqual(projection.entries.map(\.number), Array(1...count))
                XCTAssertEqual(projection.entries.map(\.anchor), anchors)
                for (index, entry) in projection.entries.enumerated() {
                    XCTAssertEqual(entry.bodyBlocks.map { Data($0.id.utf8) }, [Data(bodies[index].id.utf8)])
                    XCTAssertEqual(entry.fragments.count, 1)
                    XCTAssertEqual(Data(entry.referenceBlockID.utf8), Data(native[index].id.utf8))
                    XCTAssertEqual(entry.referenceUTF16Offset, native[index].text.text.utf16.count)
                    XCTAssertEqual(Data(entry.fragments[0].text.utf8), Data(native[index].text.text.utf8))
                }
            }
            print("BATCH_FOOTNOTE count=\(count) projection_seconds=\(elapsed)")
            if count == 1024 {
                let parts = try PinkhaDOCXExport.parts(for: value)
                let body = String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self)
                let notes = String(decoding: try XCTUnwrap(parts["word/footnotes.xml"]), as: UTF8.self)
                XCTAssertEqual(body.components(separatedBy: "<w:footnoteReference ").count - 1, count)
                for index in 0..<count {
                    XCTAssertTrue(body.contains("REF\(index) שָׁלוֹם English 👩🏽‍💻 e\u{0301}"))
                    XCTAssertTrue(notes.contains("NOTE\(index) עִיּוּן source \(index)"))
                }
                XCTAssertFalse(body.contains("NOTE1023"))
                XCTAssertFalse(notes.contains("REF1023"))
                #if canImport(CryptoKit)
                for key in parts.keys.sorted() {
                    let hash = SHA256.hash(data: try XCTUnwrap(parts[key])).map { String(format: "%02x", $0) }.joined()
                    print("BATCH_DOCX_PART \(key) \(hash)")
                }
                #endif
            }
            XCTAssertEqual(value.blocks.map { Data($0.id.utf8) }, ids)
            XCTAssertEqual(value.blocks.map(\.text), contents)
        }
    }

    func testOriginalAdjacencyUsesAllNativeBlocksAndExactFragmentEdges() throws {
        let a = try anchor(1)
        let note = PinkhaAuthoringBlock(id: "note", text: try .init(text: "body"), footnoteAnchor: a)
        let first = PinkhaAuthoringBlock(id: "first", text: try marked("LEFT", a, .init(location: 1, length: 3)))
        let second = PinkhaAuthoringBlock(id: "second", text: try marked("RIGHT", a, .init(location: 0, length: 2)))
        let adjacent = try PinkhaFootnoteProjection(snapshot: document([first, note, second]))
        XCTAssertTrue(adjacent.issues.isEmpty)
        XCTAssertEqual(adjacent.entries.count, 1)
        XCTAssertEqual(adjacent.entries[0].fragments.map(\.text), ["EFT", "RI"])
        XCTAssertEqual(adjacent.entries[0].referenceBlockID, "second")
        let gap = PinkhaAuthoringBlock(id: "gap", text: try .init(text: "unmarked native block"))
        let shortFirst = PinkhaAuthoringBlock(id: "first", text: try marked("LEFT", a, .init(location: 0, length: 3)))
        let lateSecond = PinkhaAuthoringBlock(id: "second", text: try marked("RIGHT", a, .init(location: 1, length: 2)))
        for blocks in [[first, gap, second, note], [shortFirst, second, note], [first, lateSecond, note]] {
            let result = try PinkhaFootnoteProjection(snapshot: document(blocks))
            XCTAssertTrue(result.entries.isEmpty)
            XCTAssertEqual(result.issues.map(\.reason), [.ambiguousAnchor])
        }
    }

    func testTwoSeparatedMarksInOneNativeBlockRemainAmbiguous() throws {
        let a = try anchor(1)
        let text = try PinkhaSemanticText(text: "A B", marks: [
            .init(anchor: a, range: .init(location: 0, length: 1)),
            .init(anchor: a, range: .init(location: 2, length: 1))
        ])
        XCTAssertEqual(text.marks.count, 2)
        let value = document([
            .init(id: "native", text: text),
            .init(id: "note", text: try .init(text: "body"), footnoteAnchor: a)
        ])
        let result = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(result.entries.isEmpty)
        XCTAssertEqual(result.issues.map(\.reason), [.ambiguousAnchor])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unresolvedFootnotes)
        }
    }

    func testEmptyAndNestedIssuePriorityRemainsAheadOfMissingAnchor() throws {
        let empty = try anchor(1), nested = try anchor(2), missing = try anchor(3)
        let value = document([
            .init(id: "empty", text: try .init(text: " \n"), footnoteAnchor: empty),
            .init(id: "nested", text: try marked("nested source", missing), footnoteAnchor: nested),
            .init(id: "missing", text: try .init(text: "ordinary note"), footnoteAnchor: missing)
        ])
        let result = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(result.entries.isEmpty)
        XCTAssertEqual(result.issues.map(\.anchor), [empty, nested, missing])
        XCTAssertEqual(result.issues.map(\.reason), [.emptyNote, .nestedFootnote, .missingAnchor])
        XCTAssertEqual(result.bodyBlockIDs, ["empty", "nested", "missing"])
    }

    func testOriginalPublicResolverPreservesOwnershipErrorsAndExactUnicodeIdentity() throws {
        let decomposed = "space-e\u{0301}", composed = "space-\u{00e9}"
        let current = try anchor(1, space: decomposed)
        let foreign = try anchor(1, space: composed)
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(current, foreign)
        let foreignBlock = Resolver.Block(id: "block-e\u{0301}", content: try marked("original", foreign))
        XCTAssertEqual(try Resolver.resolve(current, spaceID: decomposed, objectID: "document",
                                            blocks: [foreignBlock]), .missing)
        let content = try marked("שָׁלוֹם e\u{0301} 👩🏽‍💻", current)
        let valid = Resolver.Block(id: "block-e\u{0301}", content: content)
        let resolution = try Resolver.resolve(current, spaceID: decomposed, objectID: "document", blocks: [valid])
        guard case .resolved(let fragments) = resolution else { return XCTFail("Original marker must resolve") }
        XCTAssertEqual(Data(fragments[0].blockID.utf8), Data(valid.id.utf8))
        XCTAssertEqual(Data(fragments[0].text.utf8), Data(content.text.utf8))
        XCTAssertThrowsError(try Resolver.resolve(current, spaceID: composed, objectID: "document",
            blocks: Array(repeating: valid, count: 10_001))) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .wrongDocument)
        }
        XCTAssertThrowsError(try Resolver.resolve(current, spaceID: decomposed, objectID: "document",
            blocks: Array(repeating: valid, count: 10_001))) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .limitExceeded)
        }
        let alias = Resolver.Block(id: "block-\u{00e9}", content: content)
        XCTAssertThrowsError(try Resolver.resolve(current, spaceID: decomposed, objectID: "document",
                                                   blocks: [valid, alias])) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .invalidIdentity)
        }
    }
}
