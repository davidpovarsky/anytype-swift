#if os(macOS) || os(iOS)
import Testing
import PaperKit
import PencilKit
import SwiftUI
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
    func testWebTextChangeOverNativeProjection() async throws {
        let (board, assets) = try fixture()
        let original = try BoardPaperSession(document: board, editable: true, assets: assets)
        var paper = original.markup
        var text = paper.subelements[3]
        text.frame.origin.x += 16
        paper.subelements.updateOrAppend(text)
        original.update(paper)
        var changed = try await original.draft().document
        let opaque = try #require(changed.elements[3].extensions["apple"])
        changed.elements[3].properties["text"] = .string("שלום · Web")
        let reopened = try BoardPaperSession(document: changed, editable: true, assets: assets)
        let shape = try #require(reopened.markup.subelements[3] as? ShapeMarkup)
        expectEqual(String(shape.attributedText.characters), "שלום · Web")
        expectEqual(reopened.readOnlyIDs, ["item-8"])
        let retained = try await reopened.draft()
        expectEqual(retained.document.elements[3].extensions["apple"], opaque)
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
        if let directory = ProcessInfo.processInfo.environment["BOARD_EXCHANGE"] {
            let target = URL(fileURLWithPath: directory).appendingPathComponent("apple-edited.json")
            try serialized.write(to: target, options: .atomic)
        }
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

    @Test @available(iOS 27, macOS 27, *)
    func testNewInkAndStableIDsAcrossDrafts() async throws {
        var (base, assets) = try fixture()
        let source = try BoardPaperSession(document: base, editable: false, assets: assets)
        base.elements = []
        let session = try BoardPaperSession(document: base, editable: true)
        session.update(source.markup)
        let first = try await session.draft()
        let second = try await session.draft()
        #expect(first.document.elements.map(\.id) == second.document.elements.map(\.id))
        #expect(Set(first.document.elements.map(\.kind)) == BoardDocument.portableKinds)
        #expect(first.assets.count == 1)
        let reopened = try BoardPaperSession(document: first.document, editable: true, assets: first.assets)
        #expect(reopened.readOnlyIDs.isEmpty)
        let stroke = try #require(reopened.markup.subelements.compactMap { $0 as? PKStroke }.first)
        let before = try #require(source.markup.subelements.compactMap { $0 as? PKStroke }.first)
        #expect(stroke.path.count == before.path.count)
        for (a,b) in zip(stroke.path,before.path) {
            #expect(abs(a.force-b.force) < 0.01)
            #expect(abs(a.location.x-b.location.x) < 0.01)
        }
    }

    @Test @available(iOS 27, macOS 27, *)
    func testAttributedLinkUsesPortableTextAndNativePayload() async throws {
        var (base, _) = try fixture()
        base.elements = []
        let session = try BoardPaperSession(document: base, editable: true)
        var paper = session.markup
        let url = try #require(URL(string: "https://example.org/source"))
        var title = AttributedString("מָקוֹר")
        title.link = url
        let link = ShapeMarkup(shape: .rectangle, frame: CGRect(x: 50, y: 30, width: 150, height: 60),
                               attributedText: title)
        let result = paper.subelements.append(link)
        try #require(result.inserted)
        try #require(paper.subelements.count == 1)
        session.update(paper)
        try #require(session.changeCount == 1)
        try session.setLink(url, for: .init(link.id))
        let draft = try await session.draft()
        try #require(draft.document.elements.count == 1)
        let operation = BoardOperation(operationID: UUID().uuidString, boardID: base.id,
                                       expectedRevision: base.revision, upsert: draft.document.elements)
        let committed = try base.applying(operation, editableKinds: BoardDocument.portableKinds)
        #expect(committed.elements.first?.properties["link"] == .string(url.absoluteString))
        let opened = try BoardPaperSession(document: committed, editable: false)
        let restored = try #require(opened.markup.subelements.first as? ShapeMarkup)
        let adornment = try #require(opened.linkAdornments.first)
        #expect(opened.link(for: adornment.id) == url)
        #expect(String(restored.attributedText.characters) == "מָקוֹר")
    }

    @Test @available(iOS 27, macOS 27, *)
    func testAShapeWithNoPortableKindIsSavedAndKeepsItsLook() async throws {
        var (base, _) = try fixture()
        base.elements = []
        let session = try BoardPaperSession(document: base, editable: true)
        var paper = session.markup
        let shape = ShapeMarkup(shape: .regularPolygon(sides: 6), frame: CGRect(x: 50, y: 30, width: 150, height: 120),
                                strokeColor: CGColor(red: 0, green: 0, blue: 0, alpha: 1))
        try #require(paper.subelements.append(shape).inserted)
        session.update(paper)
        let draft = try await session.draft()
        let element = try #require(draft.document.elements.first)
        #expect(BoardDocument.portableKinds.contains(element.kind))
        let operation = BoardOperation(operationID: UUID().uuidString, boardID: base.id,
                                       expectedRevision: base.revision, upsert: draft.document.elements)
        let committed = try base.applying(operation, editableKinds: BoardDocument.portableKinds)
        let opened = try BoardPaperSession(document: committed, editable: true)
        #expect(opened.readOnlyIDs.isEmpty)
        let restored = try #require(opened.markup.subelements.first as? ShapeMarkup)
        #expect(restored.shape == shape.shape)
    }

    #if os(iOS)
    @Test @available(iOS 27, *)
    func testIOSNativeCanvasAndToolPicker() throws {
        let (document, assets) = try fixture()
        let session = try BoardPaperSession(document: document, editable: true, assets: assets)
        let host = UIHostingController(rootView: BoardPaperEditor(session: session))
        host.loadViewIfNeeded()
        func descendants(_ view: UIView) -> [UIView] { [view] + view.subviews.flatMap(descendants) }
        for width in [390, 1024] {
            host.view.frame = CGRect(x: 0, y: 0, width: width, height: 700)
            host.view.setNeedsLayout()
            host.view.layoutIfNeeded()
            let canvas = try #require(descendants(host.view).first { $0.accessibilityIdentifier == "itorah.board.paper" })
            #expect(canvas.bounds.width > 0)
            #expect(canvas.bounds.height > 0)
            #expect(canvas.pencilKitResponderState.activeToolPicker != nil)
        }
    }
    #endif

    #if os(macOS)
    @Test(.enabled(if: ProcessInfo.processInfo.environment["BOARD_WEB_DOCUMENT"] != nil))
    @available(macOS 27, *)
    func testWebToNativeEdit() async throws {
        let path = try #require(ProcessInfo.processInfo.environment["BOARD_WEB_DOCUMENT"])
        let url = URL(fileURLWithPath: path)
        let (base, assets) = try fixture()
        let web = try BoardDocument.read(Data(contentsOf: url))
        #expect(web.id == base.id)
        #expect(web.revision == base.revision + 1)
        let added = try #require(web.elements.first { element in !base.elements.contains { $0.id == element.id } })
        #expect(added.kind == "rectangle")
        let session = try BoardPaperSession(document: web, editable: true, assets: assets)
        #expect(session.readOnlyIDs == ["item-8"])
        var paper = session.markup
        #expect(paper.subelements.count == 9)
        let item = try #require(paper.subelements.first { element in
            session.select([element.elementID])
            return session.selection == [added.id]
        })
        var moved = item
        moved.frame.origin.x += 16
        paper.subelements.updateOrAppend(moved)
        session.update(paper)
        let draft = try await session.draft()
        let edited = try #require(draft.document.elements.first { $0.id == added.id })
        #expect(abs(edited.x - added.x - 0.01) < 0.0001)
        #expect(web.elements.filter { $0.id != added.id } == draft.document.elements.filter { $0.id != added.id })
        let operation = BoardOperation(operationID: UUID().uuidString, boardID: web.id,
                                       expectedRevision: web.revision, upsert: [edited])
        let result = try web.applying(operation, editableKinds: BoardDocument.portableKinds)
        #expect(result.revision == web.revision + 1)
        let bytes = try JSONEncoder().encode(result)
        try bytes.write(to: url.appendingPathExtension("apple.json"), options: .atomic)
        let reopened = try BoardPaperSession(document: BoardDocument.read(bytes), editable: false, assets: assets)
        #expect(reopened.markup.subelements.count == 9)
        #expect(reopened.base.elements.first { $0.id == "item-8" } == base.elements.last)
    }

    @Test @available(macOS 27, *)
    func testMacNativeCanvasAndToolbar() throws {
        _ = NSApplication.shared
        let (document, assets) = try fixture()
        let session = try BoardPaperSession(document: document, editable: true, assets: assets)
        let host = NSHostingView(rootView: BoardPaperEditor(session: session))
        host.frame = CGRect(x: 0, y: 0, width: 960, height: 720)
        host.layoutSubtreeIfNeeded()
        func descendants(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(descendants) }
        let canvas = try #require(descendants(host).first { $0.accessibilityIdentifier() == "itorah.board.paper" })
        #expect(canvas.bounds.width > 0)
        #expect(canvas.bounds.height > 0)
        #expect((canvas.superview as? NSStackView)?.arrangedSubviews.count == 2)
    }
    #endif
}
#endif
