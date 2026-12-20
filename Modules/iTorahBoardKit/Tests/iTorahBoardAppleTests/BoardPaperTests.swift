#if os(macOS) || os(iOS)
import Testing
import PaperKit
import PencilKit
import iTorahBoardKit
@testable import iTorahBoardApple

@MainActor
struct BoardPaperTests {
    private func expectEqual<T: Equatable>(_ actual: T, _ expected: T, sourceLocation: SourceLocation = #_sourceLocation) {
        #expect(actual == expected, sourceLocation: sourceLocation)
    }
    private func expectEqual(_ actual: Double, _ expected: Double, accuracy: Double, sourceLocation: SourceLocation = #_sourceLocation) {
        #expect(abs(actual-expected) <= accuracy, sourceLocation: sourceLocation)
    }
    private func fixture() throws -> (BoardDocument,[String:Data]) {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Fixtures")
        let document = try BoardDocument.read(Data(contentsOf: root.appendingPathComponent("board.json")))
        let asset = try JSONDecoder().decode([String:String].self, from: Data(contentsOf: root.appendingPathComponent("asset.json")))
        let encoded = try #require(asset["data"])
        let bytes = try #require(Data(base64Encoded: encoded))
        return (document, [try #require(asset["hash"]): bytes])
    }

    @Test @available(iOS 27, macOS 27, *)
    func testNativeReopenAndEdit() async throws {
        let (base, assets) = try fixture()
        let session = try BoardPaperSession(document: base, editable: true, assets: assets)
        expectEqual(session.readOnlyIDs, ["item-8"])
        var paper = session.markup
        expectEqual(paper.subelements.count, 8)
        expectEqual(paper.subelements.filter { $0 is PKStroke }.count, 1)
        expectEqual(paper.subelements.filter { $0 is ImageMarkup }.count, 1)
        let bytes = try await paper.dataRepresentation()
        let decoded = try PaperMarkup(dataRepresentation: bytes)
        expectEqual(decoded.subelements.count, 8)
        let text = try #require(decoded.subelements[3] as? ShapeMarkup)
        expectEqual(String(text.attributedText.characters), "בְּרֵאשִׁית · Lesson 1")
        // PaperKit drops text hyperlinks on serialization. The canonical link must survive independently.
        expectEqual(base.elements[3].properties["link"], .string("https://example.org/1"))
        var item = paper.subelements[0]
        item.frame.origin.x += 32
        paper.subelements.updateOrAppend(item)
        session.update(paper)
        let first = try await session.draft()
        expectEqual(first.document.id, base.id)
        expectEqual(first.document.elements.map(\.id), base.elements.map(\.id))
        expectEqual(first.document.elements.dropFirst(),base.elements.dropFirst())
        expectEqual(first.document.elements[0].x, 0.07, accuracy: 0.0001)
        #expect(first.document.elements[0].extensions["apple"] != nil)
        let serialized = try JSONEncoder().encode(first.document)
        let reopened = try BoardPaperSession(document: BoardDocument.read(serialized), editable: true, assets: assets)
        expectEqual(reopened.base.elements[3].properties["link"], .string("https://example.org/1"))
        expectEqual(reopened.markup.subelements[0].frame.minX, 112, accuracy: 0.001)
        var next = reopened.markup
        next.subelements.remove(at: 1)
        reopened.update(next)
        let second = try await reopened.draft()
        expectEqual(second.document.elements.count, 8)
        expectEqual(second.document.elements.last,base.elements.last)
        expectEqual(second.document.elements.first,first.document.elements.first)
    }

    @Test @available(iOS 27, macOS 27, *)
    func testViewerAndInvalidAssets() async throws {
        let (base, assets) = try fixture()
        #expect(throws: BoardPaperSession.Failure.asset) { try BoardPaperSession(document: base, editable: true, assets: assets.mapValues { _ in Data() }) }
        let session = try BoardPaperSession(document: base, editable: false, assets: assets)
        session.update(PaperMarkup(bounds: .zero))
        let result = try await session.draft()
        expectEqual(result.document, base)
        expectEqual(session.changeCount, 0)
    }
}
#endif
