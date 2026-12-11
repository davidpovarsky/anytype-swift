import UIKit
import Testing
#if PINKHA_FOOTNOTE_GLYPH_COMPONENT
@testable import PinkhaFootnoteGlyphComponent
#else
@testable import Anytype
#endif

struct FootnoteGlyphFixture: Sendable, CustomTestStringConvertible {
    let name: String
    let text: String
    let reference: String
    let baseRTL: Bool
    let expectedRTL: Bool
    var testDescription: String { name }
}

@MainActor
@Suite("Original footnote glyph placement on native TextKit", .serialized)
struct PinkhaFootnoteGlyphPlacementTests {
    @Test(arguments: [
        FootnoteGlyphFixture(name: "English", text: "A source word tail", reference: "word", baseRTL: false, expectedRTL: false),
        FootnoteGlyphFixture(name: "Pointed Hebrew", text: "אב מָקוֹר עוד", reference: "מָקוֹר", baseRTL: true, expectedRTL: true),
        FootnoteGlyphFixture(name: "English in Hebrew", text: "אב English סוף", reference: "English", baseRTL: true, expectedRTL: false),
        FootnoteGlyphFixture(name: "Hebrew in English", text: "Start מָקוֹר end", reference: "מָקוֹר", baseRTL: false, expectedRTL: true),
        FootnoteGlyphFixture(name: "Adjacent Hebrew to English", text: "אבEnglishסוף", reference: "English", baseRTL: true, expectedRTL: false),
        FootnoteGlyphFixture(name: "Adjacent English to Hebrew", text: "StartמָקוֹרEnd", reference: "מָקוֹר", baseRTL: false, expectedRTL: true),
        FootnoteGlyphFixture(name: "Emoji UTF16", text: "ספר 📖 המשך", reference: "📖", baseRTL: true, expectedRTL: true)
    ])
    func liveBidiPlacement(_ fixture: FootnoteGlyphFixture) throws {
        let mounted = try mount(text: fixture.text, baseRTL: fixture.baseRTL)
        defer { mounted.close() }
        let input = mounted.input
        let range = (fixture.text as NSString).range(of: fixture.reference)
        let before = NSAttributedString(attributedString: input.textStorage)
        let selection = input.selectedRange
        let responder = input.isFirstResponder
        let edge = try terminalEdge(range, in: input)
        let value = try #require(place(range, in: input))
        #expect(value.isRightToLeft == fixture.expectedRTL)
        let inset = input.textContainerInset
        let nativeRect = value.rect.offsetBy(dx: inset.left - origin(input).x,
                                            dy: inset.top - origin(input).y)
        if fixture.expectedRTL {
            #expect(nativeRect.maxX <= edge.rect.minX)
        } else {
            #expect(nativeRect.minX >= edge.rect.maxX)
        }
        #expect(nativeRect.minY == edge.rect.minY)
        #expect(try inkPixels(value, bounds: input.bounds) > 0)
        #expect(input.textStorage.isEqual(to: before))
        #expect(input.selectedRange == selection)
        #expect(input.isFirstResponder == responder)
        print("FOOTNOTE_GLYPH_NATIVE \(fixture.name) direction=\(value.isRightToLeft ? "RTL" : "LTR") endpoint=\(edge.rect) ordinal=\(nativeRect)")
    }

    @Test
    func wrappedReferenceUsesItsFinalNativeFragment() throws {
        let text = "prefix alpha beta gamma delta trailing"
        let mounted = try mount(text: text, width: 150)
        defer { mounted.close() }
        let input = mounted.input
        let range = (text as NSString).range(of: "alpha beta gamma delta")
        let start = try #require(input.position(from: input.beginningOfDocument, offset: range.location))
        let end = try #require(input.position(from: input.beginningOfDocument, offset: NSMaxRange(range)))
        let nativeRange = try #require(input.textRange(from: start, to: end))
        let lineY = Set(input.selectionRects(for: nativeRange).map { $0.rect.minY })
        #expect(lineY.count > 1)
        let edge = try terminalEdge(range, in: input)
        let value = try #require(place(range, in: input))
        #expect(value.rect.minY == edge.rect.minY)
        #expect(value.rect.minX >= edge.rect.maxX)
    }

    @Test
    func nativeInsetsAndDrawOriginAreAppliedOnce() throws {
        let mounted = try mount(text: "prefix word suffix")
        defer { mounted.close() }
        let input = mounted.input
        input.textContainerInset = UIEdgeInsets(top: 17, left: 23, bottom: 11, right: 19)
        input.layoutIfNeeded()
        input.layoutManager.ensureLayout(for: input.textContainer)
        let range = (input.textStorage.string as NSString).range(of: "word")
        let first = try #require(place(range, in: input))
        let secondOrigin = CGPoint(x: origin(input).x + 13, y: origin(input).y - 7)
        let second = try #require(PinkhaFootnoteGlyphPlacement.placement(number: 3,
            referenceRange: range, in: input, glyphsToShow: glyphs(input), origin: secondOrigin, color: .label))
        #expect(second.rect.origin.x == first.rect.origin.x + 13)
        #expect(second.rect.origin.y == first.rect.origin.y - 7)
        #expect(second.rect.size == first.rect.size)
        print("FOOTNOTE_GLYPH_COORDINATES textInputIsSelf=\(input.textInputView === input) inset=\(input.textContainerInset) contentOffset=\(input.contentOffset)")
    }

    @Test(arguments: [UIContentSizeCategory.large, .accessibilityExtraExtraExtraLarge])
    func ordinalUsesCurrentNativeFont(_ category: UIContentSizeCategory) throws {
        let font = UIFont.preferredFont(forTextStyle: .body,
            compatibleWith: UITraitCollection(preferredContentSizeCategory: category))
        let mounted = try mount(text: "prefix word suffix", font: font)
        defer { mounted.close() }
        let range = (mounted.input.textStorage.string as NSString).range(of: "word")
        let value = try #require(place(range, in: mounted.input))
        let actual = try #require(value.value.attribute(.font, at: 0, effectiveRange: nil) as? UIFont)
        #expect(actual.pointSize == font.pointSize * 0.6)
        #expect(try inkPixels(value, bounds: mounted.input.bounds) > 0)
    }

    @Test
    func invalidUTF16AndUnpaintedReferenceProduceNoOrdinal() throws {
        let mounted = try mount(text: "אב📖סוף", baseRTL: true)
        defer { mounted.close() }
        let input = mounted.input
        #expect(place(NSRange(location: 2, length: 1), in: input) == nil)
        #expect(place(NSRange(location: NSNotFound, length: 1), in: input) == nil)
        #expect(place(NSRange(location: 0, length: 100), in: input) == nil)
        #expect(place(NSRange(location: 0, length: 0), in: input) == nil)
        #expect(PinkhaFootnoteGlyphPlacement.placement(number: 1, referenceRange: NSRange(location: 2, length: 2),
            in: input, glyphsToShow: NSRange(location: 0, length: 0), origin: origin(input), color: .label) == nil)
    }

    @Test
    func actualMarkedInputSuppressesTheAdornment() throws {
        let mounted = try mount(text: "אב מילה סוף", baseRTL: true)
        defer { mounted.close() }
        let input = mounted.input
        #expect(input.becomeFirstResponder())
        input.selectedRange = NSRange(location: 3, length: 4)
        input.setMarkedText("מִלָּה", selectedRange: NSRange(location: 0, length: 0))
        #expect(input.markedTextRange != nil)
        let before = NSAttributedString(attributedString: input.textStorage)
        let selection = input.selectedRange
        #expect(place(NSRange(location: 0, length: input.textStorage.length), in: input) == nil)
        #expect(input.textStorage.isEqual(to: before))
        #expect(input.selectedRange == selection)
        #expect(input.markedTextRange != nil)
        input.unmarkText()
    }

    @Test
    func drawingPreservesNativeUndoRedoAndSelection() async throws {
        let original = "prefix word suffix"
        let mounted = try mount(text: original)
        defer { mounted.close() }
        let input = mounted.input
        #expect(input.becomeFirstResponder())
        input.selectedRange = NSRange(location: input.textStorage.length, length: 0)
        input.insertText("!")
        await Task.yield()
        let undo = try #require(input.undoManager)
        #expect(undo.canUndo)
        let before = NSAttributedString(attributedString: input.textStorage)
        let selection = input.selectedRange
        let undoState = (undo.canUndo, undo.canRedo, undo.undoActionName, undo.redoActionName)
        let value = try #require(place((original as NSString).range(of: "word"), in: input))
        #expect(try inkPixels(value, bounds: input.bounds) > 0)
        #expect(input.textStorage.isEqual(to: before))
        #expect(input.selectedRange == selection)
        #expect(undo.canUndo == undoState.0 && undo.canRedo == undoState.1)
        #expect(undo.undoActionName == undoState.2 && undo.redoActionName == undoState.3)
        undo.undo()
        #expect(input.textStorage.string == original)
        undo.redo()
        #expect(input.textStorage.string == before.string)
    }

    @MainActor
    private struct Mounted {
        let window: UIWindow
        let input: UITextView
        let previousKey: UIWindow?
        func close() {
            input.resignFirstResponder()
            window.isHidden = true
            previousKey?.makeKey()
        }
    }

    private func mount(text: String, baseRTL: Bool = false, width: CGFloat = 360,
                       font: UIFont = .systemFont(ofSize: 22)) throws -> Mounted {
        let scene = try #require(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previous = scene.keyWindow
        let window = UIWindow(windowScene: scene)
        let controller = UIViewController()
        window.rootViewController = controller
        window.makeKeyAndVisible()
        let storage = NSTextStorage()
        let layout = NSLayoutManager()
        storage.addLayoutManager(layout)
        let container = NSTextContainer(size: CGSize(width: width, height: 500))
        container.lineFragmentPadding = 0
        layout.addTextContainer(container)
        let input = UITextView(frame: CGRect(x: 12, y: 80, width: width, height: 360), textContainer: container)
        input.isScrollEnabled = false
        input.textContainerInset = UIEdgeInsets(top: 8, left: 12, bottom: 8, right: 12)
        let paragraph = NSMutableParagraphStyle()
        paragraph.baseWritingDirection = baseRTL ? .rightToLeft : .leftToRight
        paragraph.alignment = baseRTL ? .right : .left
        input.attributedText = NSAttributedString(string: text, attributes: [
            .font: font, .paragraphStyle: paragraph, .foregroundColor: UIColor.label
        ])
        controller.view.addSubview(input)
        controller.view.layoutIfNeeded()
        input.layoutIfNeeded()
        layout.ensureLayout(for: container)
        return Mounted(window: window, input: input, previousKey: previous)
    }

    private func glyphs(_ input: UITextView) -> NSRange {
        input.layoutManager.glyphRange(for: input.textContainer)
    }

    private func origin(_ input: UITextView) -> CGPoint {
        CGPoint(x: input.textContainerInset.left, y: input.textContainerInset.top)
    }

    private func place(_ range: NSRange, in input: UITextView) -> PinkhaFootnoteGlyphPlacement.Placement? {
        PinkhaFootnoteGlyphPlacement.placement(number: 3, referenceRange: range, in: input,
            glyphsToShow: glyphs(input), origin: origin(input), color: .label)
    }

    private func terminalEdge(_ range: NSRange, in input: UITextView) throws -> (rect: CGRect, nativeDirection: NSWritingDirection) {
        let end = NSMaxRange(range)
        let terminal = (input.textStorage.string as NSString).rangeOfComposedCharacterSequence(at: end - 1)
        let start = try #require(input.position(from: input.beginningOfDocument, offset: terminal.location))
        let stop = try #require(input.position(from: input.beginningOfDocument, offset: end))
        let nativeRange = try #require(input.textRange(from: start, to: stop))
        let rectangles = input.selectionRects(for: nativeRange)
        // The R1/R2 receipts show every UIKit selection rectangle reporting
        // direction0 and bidi endpoint handles jumping to another run. The
        // actual positive-width native highlight is the geometric oracle;
        // fixture direction expectations remain explicit Hebrew/English facts.
        let highlights = rectangles.filter { $0.rect.width > 0 && !$0.isVertical }
        #expect(highlights.count == 1)
        let highlight = try #require(highlights.first)
        print("FOOTNOTE_GLYPH_RECTS \(rectangles.map { "rect=\($0.rect),start=\($0.containsStart),end=\($0.containsEnd),direction=\($0.writingDirection.rawValue)" })")
        return (input.convert(highlight.rect, from: input.textInputView), highlight.writingDirection)
    }

    private func inkPixels(_ value: PinkhaFootnoteGlyphPlacement.Placement, bounds: CGRect) throws -> Int {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        let rendered = UIGraphicsImageRenderer(bounds: bounds, format: format).image { _ in value.draw() }
        let image = try #require(rendered.cgImage)
        let data = try #require(image.dataProvider?.data)
        let bytes = try #require(CFDataGetBytePtr(data))
        var count = 0
        for y in 0..<image.height {
            for x in 0..<image.width where bytes[y * image.bytesPerRow + x * 4 + 3] > 0 { count += 1 }
        }
        return count
    }
}
