import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentExportIdentityTests: XCTestCase {
    private let composed = "child-caf\u{00E9}"
    private let decomposed = "child-cafe\u{0301}"

    func testValidationRejectsCanonicallyEquivalentChildAlias() throws {
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Data(composed.utf8), Data(decomposed.utf8))
        for (storedID, childID) in [(composed, decomposed), (decomposed, composed)] {
            let value = snapshot(try [
                .init(id: "parent", text: .init(text: "parent"), children: [childID]),
                .init(id: storedID, text: .init(text: "original child"))
            ])
            XCTAssertThrowsError(try value.validated(requireExportable: false)) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
    }

    func testFootnoteProjectionDoesNotClaimBodyThroughChildAlias() throws {
        let value = try footnoteSnapshot(storedID: composed, childID: decomposed)
        let originalIDs = value.blocks.map { Data($0.id.utf8) }
        let originalText = value.blocks.map(\.text)

        XCTAssertThrowsError(try PinkhaFootnoteProjection(snapshot: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
        XCTAssertEqual(value.blocks.map { Data($0.id.utf8) }, originalIDs)
        XCTAssertEqual(value.blocks.map(\.text), originalText)
        XCTAssertEqual(Data(value.blocks[1].children[0].utf8), Data(decomposed.utf8))
    }

    func testDOCXRejectsAliasInsteadOfMovingBodyIntoFootnote() throws {
        let value = try footnoteSnapshot(storedID: composed, childID: decomposed)
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }

    #if canImport(CoreText) && canImport(CoreGraphics)
    func testPDFRejectsAliasBeforeRenderingAnotherBlockAsFootnote() throws {
        let value = try footnoteSnapshot(storedID: decomposed, childID: composed)
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: value)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }
    #endif

    func testExactDecomposedChildStillExportsWithOriginalOwnership() throws {
        let value = try footnoteSnapshot(storedID: decomposed, childID: decomposed)
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        XCTAssertEqual(projection.entries[0].bodyBlocks.map { Data($0.id.utf8) },
                       [Data("note".utf8), Data(decomposed.utf8)])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self)
        let notes = String(decoding: try XCTUnwrap(parts["word/footnotes.xml"]), as: UTF8.self)
        let provenance = String(decoding: try XCTUnwrap(parts["customXml/item1.xml"]), as: UTF8.self)
        XCTAssertTrue(notes.contains("שָׁלוֹם English 👩🏽‍💻"))
        XCTAssertFalse(document.contains("שָׁלוֹם English 👩🏽‍💻"))
        XCTAssertTrue(document.contains("ordinary body remains here"))
        XCTAssertFalse(notes.contains("ordinary body remains here"))
        XCTAssertNotNil(provenance.data(using: .utf8)?.range(of: Data(decomposed.utf8)))
        XCTAssertNil(provenance.data(using: .utf8)?.range(of: Data(composed.utf8)))
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "Original document",
              localeIdentifier: "he-IL", blocks: blocks)
    }

    private func footnoteSnapshot(storedID: String, childID: String) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let source = try PinkhaSemanticText(text: "source").capturing(anchor,
            range: NSRange(location: 0, length: 6)).after
        return snapshot(try [
            .init(id: "source", text: source),
            .init(id: "note", text: .init(text: "note root"), children: [childID], footnoteAnchor: anchor),
            .init(id: storedID, text: .init(text: "שָׁלוֹם English 👩🏽‍💻")),
            .init(id: "ordinary", text: .init(text: "ordinary body remains here"))
        ])
    }
}
