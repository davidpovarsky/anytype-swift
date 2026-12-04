import Foundation
import Testing
import PinkhaKit
@testable import PinkhaAnyHost

@Suite("Original inline closing-search bounds", .serialized)
struct InlineMarkdownPerformanceTests {
    @Test func unmatchedBracketsKeepExactLiteralAndRangeProjection() throws {
        let source = String(repeating: "[", count: 8_192)
        let started = ProcessInfo.processInfo.systemUptime
        let projection = AnyInlineMarkdown(source)
        let elapsed = ProcessInfo.processInfo.systemUptime - started
        print("PINKHA_INLINE_SCAN_SAMPLE bytes=\(source.utf8.count) seconds=\(elapsed)")
        // Functional assertions are stable; the recorded duration is diagnostic.
        #expect(projection.isEditable)
        #expect(projection.source.utf8.elementsEqual(source.utf8))
        #expect(projection.display.utf8.elementsEqual(source.utf8))
        for range in [NSRange(location: 0, length: 1), NSRange(location: 4_090, length: 23),
                      NSRange(location: 8_191, length: 1)] {
            #expect(try projection.sourceRange(for: range) == range)
        }
        let semantic = try projection.semanticText()
        #expect(semantic.text.utf8.elementsEqual(source.utf8))
        #expect(semantic.marks.isEmpty)
    }

    @Test func delimitersAndSemanticAnchorsSurviveMissesAndEscapes() throws {
        let cases: [(String, String, Bool)] = [
            ("[[שלום", "[[שלום", true),
            ("[[label](https://example.invalid", "[[label](https://example.invalid", true),
            ("[[label](invalid)", "[[label](invalid)", false),
            (#"[one \](x) [two"#, "[one ](x) [two", true),
            ("[a](https://one.invalid) [[tail", "a [[tail", true)
        ]
        for (source, display, editable) in cases {
            let projection = AnyInlineMarkdown(source)
            #expect(projection.source.utf8.elementsEqual(source.utf8))
            #expect(projection.display.utf8.elementsEqual(display.utf8))
            #expect(projection.isEditable == editable)
        }

        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space-א", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000088")!)
        let selected = "שָׁלוֹם 😀"
        let source = "[\(selected)](\(anchor.markerString)) [[tail"
        let projection = AnyInlineMarkdown(source)
        let semantic = try projection.semanticText()
        #expect(projection.isEditable)
        #expect(projection.display.utf8.elementsEqual((selected + " [[tail").utf8))
        #expect(semantic.marks == [.init(anchor: anchor,
            range: .init(location: 0, length: selected.utf16.count))])
        #expect(try projection.sourceRange(for: .init(location: 0, length: selected.utf16.count))
            == NSRange(location: 1, length: selected.utf16.count))
        let tail = (projection.display as NSString).range(of: "[[tail")
        #expect(try projection.sourceRange(for: tail) == (source as NSString).range(of: "[[tail"))
    }
}
