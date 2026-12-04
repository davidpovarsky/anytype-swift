import XCTest
@testable import PinkhaKit

final class PinkhaFootnoteDisplayV1Tests: XCTestCase {
    func testDisplayUsesFinalLiveFragmentAndOriginalUTF16Offsets() throws {
        let first = try anchor(), second = try anchor()
        let text = "ג📖 ד"
        let snapshot = snapshot([
            .init(id: "first", text: try .init(text: "אב", marks: [.init(anchor: first, range: NSRange(location: 1, length: 1))])),
            .init(id: "last", text: try .init(text: text, marks: [
                .init(anchor: first, range: NSRange(location: 0, length: 3)),
                .init(anchor: second, range: NSRange(location: 4, length: 1))
            ])),
            .init(id: "note-a", text: try .init(text: "הערה ראשונה"), footnoteAnchor: first),
            .init(id: "note-b", text: try .init(text: "הערה שנייה"), footnoteAnchor: second)
        ])
        let result = try PinkhaFootnoteDisplayV1.make(snapshot: snapshot)
        XCTAssertNil(result["first"], "Only the final native fragment receives the ordinal")
        let display = try XCTUnwrap(result["last"])
        XCTAssertTrue(display.text.utf8.elementsEqual(text.utf8), "Display does not insert ordinal characters")
        XCTAssertEqual(display.marks.map(\.number), [1, 2])
        XCTAssertEqual(display.marks.map(\.referenceUTF16Offset), [3, 5])
        XCTAssertEqual(display.marks.map(\.bodyBlockID), ["note-a", "note-b"])
        XCTAssertEqual(display.marks.first?.referenceRange, NSRange(location: 0, length: 3))
        XCTAssertEqual(display.marks.first?.anchor, first)
    }

    func testDisplayRejectsCanonicallyEqualButDifferentCurrentTextBytes() throws {
        let reference = try anchor()
        let source = "\u{fb2a}", changed = "\u{05e9}\u{05c1}"
        XCTAssertEqual(source, changed)
        let result = try PinkhaFootnoteDisplayV1.make(snapshot: snapshot([
            .init(id: "reference", text: try .init(text: source, marks: [
                .init(anchor: reference, range: NSRange(location: 0, length: source.utf16.count))
            ])),
            .init(id: "body", text: try .init(text: "גוף ההערה"), footnoteAnchor: reference)
        ]))
        let display = try XCTUnwrap(result["reference"])
        XCTAssertTrue(display.matches(blockID: "reference", currentText: source))
        XCTAssertFalse(display.matches(blockID: "reference", currentText: changed))
        XCTAssertFalse(display.matches(blockID: "different", currentText: source))
    }

    func testOrphanedNativeBodyDoesNotAcquireAnOrdinal() throws {
        let missing = try anchor()
        let original = snapshot([
            .init(id: "reference", text: try .init(text: "הטקסט נשאר ללא הפניה")),
            .init(id: "body", text: try .init(text: "הגוף נשמר"), footnoteAnchor: missing)
        ])
        XCTAssertEqual(try PinkhaFootnoteProjection(snapshot: original).issues.first?.reason, .missingAnchor)
        XCTAssertTrue(try PinkhaFootnoteDisplayV1.make(snapshot: original).isEmpty)
        XCTAssertEqual(original.blocks.last?.text.text, "הגוף נשמר")
    }


    func testProjectionPreservesDeepBodyTreeWithoutChangingNativeContent() throws {
        let reference = try anchor()
        let depth = 4_096
        let bodies: [PinkhaAuthoringBlock] = try (0..<depth).map { index in
            .init(id: "note-\(index)",
                  text: try .init(text: "הערה \(index) — שָׁלוֹם 📖\nש\u{05c1}"),
                  children: index + 1 < depth ? ["note-\(index + 1)"] : [],
                  footnoteAnchor: index == 0 ? reference : nil)
        }
        let original = snapshot([
            .init(id: "reference", text: try .init(text: "אב", marks: [
                .init(anchor: reference, range: NSRange(location: 0, length: 2))
            ]))
        ] + bodies)
        XCTAssertEqual(try original.validated(requireExportable: false).blocks.count, depth + 1)
        let inputBytes = original.blocks.reduce(0) { $0 + $1.text.text.utf8.count }
        FileHandle.standardError.write(Data("FOOTNOTE_DEPTH_BEGIN depth=\(depth) blocks=\(original.blocks.count) textUTF8Bytes=\(inputBytes)\n".utf8))
        let projection = try PinkhaFootnoteProjection(snapshot: original)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.bodyBlockIDs, Set(bodies.map(\.id)))
        XCTAssertEqual(projection.entries.count, 1)
        let entry = try XCTUnwrap(projection.entries.first)
        XCTAssertEqual(entry.number, 1)
        XCTAssertEqual(entry.anchor, reference)
        XCTAssertEqual(entry.referenceBlockID, "reference")
        XCTAssertEqual(entry.referenceUTF16Offset, 2)
        XCTAssertEqual(entry.bodyBlocks.map(\.id), bodies.map(\.id))
        XCTAssertEqual(entry.bodyBlocks.map(\.text), bodies.map(\.text))
        XCTAssertEqual(entry.bodyBlocks.map(\.children), bodies.map(\.children))
        XCTAssertEqual(original.blocks.dropFirst().map(\.text), bodies.map(\.text))
        FileHandle.standardError.write(Data("FOOTNOTE_DEPTH_END preservedBodyBlocks=\(entry.bodyBlocks.count)\n".utf8))
    }

    private func anchor() throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "space", objectID: "document")
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: blocks)
    }
}
