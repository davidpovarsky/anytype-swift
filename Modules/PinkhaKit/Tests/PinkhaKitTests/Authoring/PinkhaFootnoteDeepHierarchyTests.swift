import Foundation
import XCTest
#if canImport(CryptoKit)
import CryptoKit
#endif
@testable import PinkhaKit

final class PinkhaFootnoteDeepHierarchyTests: XCTestCase {
    private func anchor(_ suffix: String = "000000000001") throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "space", objectID: "document",
                  id: XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-" + suffix)))
    }

    private func document(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "Nested native notes",
              localeIdentifier: "he-IL", blocks: blocks)
    }

    private func source(_ anchor: PinkhaSemanticTextAnchor) throws -> PinkhaAuthoringBlock {
        let text = try PinkhaSemanticText(text: "source").capturing(anchor,
            range: NSRange(location: 0, length: 6)).after
        return .init(id: "source", text: text)
    }

    private func chain(depth: Int, cycle: Bool = false) throws -> PinkhaDocumentExportSnapshot {
        let a = try anchor()
        var blocks = [try source(a)]
        for index in 0..<depth {
            let child: [String] = index + 1 < depth ? ["note-\(index + 1)"] : (cycle ? ["note-0"] : [])
            blocks.append(try .init(id: "note-\(index)",
                text: .init(text: "הערה \(index) שָׁלוֹם English 👩🏽‍💻"),
                children: child, footnoteAnchor: index == 0 ? a : nil))
        }
        blocks.append(try .init(id: "ordinary", text: .init(text: "ordinary body remains here")))
        return document(blocks)
    }

    func testDeepNativeNoteKeepsAllBodiesAndOriginalDOCXParts() throws {
        for depth in [256, 1024, 2048] {
            let value = try chain(depth: depth)
            let ids = value.blocks.map { Data($0.id.utf8) }
            let contents = value.blocks.map(\.text)
            var elapsed: [Double] = []
            for _ in 0..<3 {
                let start = Date()
                let projection = try PinkhaFootnoteProjection(snapshot: value)
                elapsed.append(Date().timeIntervalSince(start))
                XCTAssertTrue(projection.issues.isEmpty)
                XCTAssertEqual(projection.entries.count, 1)
                XCTAssertEqual(projection.entries[0].bodyBlocks.map { Data($0.id.utf8) },
                               Array(ids.dropFirst().dropLast()))
                XCTAssertEqual(projection.bodyBlockIDs.count, depth)
                XCTAssertEqual(projection.entries[0].referenceBlockID, "source")
                XCTAssertEqual(projection.entries[0].referenceUTF16Offset, 6)
            }
            print("DEEP_FOOTNOTE depth=\(depth) projection_seconds=\(elapsed)")
            if depth == 2048 {
                let parts = try PinkhaDOCXExport.parts(for: value)
                let body = String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self)
                let notes = String(decoding: try XCTUnwrap(parts["word/footnotes.xml"]), as: UTF8.self)
                XCTAssertTrue(body.contains("ordinary body remains here"))
                XCTAssertFalse(body.contains("הערה 2047"))
                XCTAssertFalse(notes.contains("ordinary body remains here"))
                for index in 0..<depth {
                    XCTAssertTrue(notes.contains("הערה \(index) שָׁלוֹם English 👩🏽‍💻"))
                }
                #if canImport(CryptoKit)
                for key in parts.keys.sorted() {
                    let hash = SHA256.hash(data: try XCTUnwrap(parts[key])).map {
                        String(format: "%02x", $0)
                    }.joined()
                    print("DEEP_DOCX_PART \(key) \(hash)")
                }
                #endif
            }
            XCTAssertEqual(value.blocks.map { Data($0.id.utf8) }, ids)
            XCTAssertEqual(value.blocks.map(\.text), contents)
        }
    }

    func testSharedDescendantAndRepeatedExplicitRootAppearOnceInNativeOrder() throws {
        let a = try anchor()
        let value = document(try [
            source(a),
            .init(id: "note", text: .init(text: "root"), children: ["left", "right", "left"],
                  footnoteAnchor: a),
            .init(id: "right", text: .init(text: "right"), children: ["leaf"]),
            .init(id: "left", text: .init(text: "left"), children: ["leaf"]),
            .init(id: "leaf", text: .init(text: "leaf"), footnoteAnchor: a)
        ])
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        XCTAssertEqual(projection.entries[0].bodyBlocks.map(\.id), ["note", "right", "left", "leaf"])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let notes = String(decoding: try XCTUnwrap(parts["word/footnotes.xml"]), as: UTF8.self)
        XCTAssertEqual(notes.components(separatedBy: ">leaf<").count - 1, 1)
    }

    func testCyclesAreRejectedBeforePreviouslyAssignedOwnershipCanHideThem() throws {
        for depth in [1, 3, 256] {
            XCTAssertThrowsError(try PinkhaFootnoteProjection(snapshot: chain(depth: depth, cycle: true))) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
    }

    func testDifferentNotesCannotClaimTheSameDescendant() throws {
        let a = try anchor(), b = try anchor("000000000002")
        let first = try source(a)
        let secondText = try PinkhaSemanticText(text: "second").capturing(b,
            range: NSRange(location: 0, length: 6)).after
        let value = document(try [
            first, .init(id: "second-source", text: secondText),
            .init(id: "note-a", text: .init(text: "a"), children: ["shared"], footnoteAnchor: a),
            .init(id: "note-b", text: .init(text: "b"), children: ["shared"], footnoteAnchor: b),
            .init(id: "shared", text: .init(text: "original child"))
        ])
        XCTAssertThrowsError(try PinkhaFootnoteProjection(snapshot: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }

    func testConflictingExplicitDescendantStillRejectsTheSnapshot() throws {
        let a = try anchor(), b = try anchor("000000000002")
        let value = document(try [
            source(a),
            .init(id: "note", text: .init(text: "parent"), children: ["child"], footnoteAnchor: a),
            .init(id: "child", text: .init(text: "foreign note"), footnoteAnchor: b)
        ])
        XCTAssertThrowsError(try PinkhaFootnoteProjection(snapshot: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }
}
