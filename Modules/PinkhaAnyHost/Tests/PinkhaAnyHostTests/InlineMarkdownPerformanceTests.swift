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

    @Test func unicodeLongLiteralAndNestedStylesKeepExactRanges() throws {
        let prefix = String(repeating: "אָב😀", count: 780)
        let source = prefix + #" **שָׁלוֹם _בכתב_** \* [סוף](https://example.invalid)"#
        let expected = prefix + " שָׁלוֹם בכתב * סוף"
        try #require(source.utf8.count <= 8_192)
        let started = ProcessInfo.processInfo.systemUptime
        let projection = AnyInlineMarkdown(source)
        let elapsed = ProcessInfo.processInfo.systemUptime - started
        print("PINKHA_INLINE_UNICODE_SAMPLE bytes=\(source.utf8.count) seconds=\(elapsed)")
        #expect(projection.isEditable)
        #expect(projection.source.utf8.elementsEqual(source.utf8))
        #expect(projection.display.utf8.elementsEqual(expected.utf8))

        var end = 0
        for run in projection.runs {
            #expect(run.displayRange.location == end)
            #expect(run.displayRange.length > 0)
            end = NSMaxRange(run.displayRange)
        }
        #expect(end == expected.utf16.count)
        let prefixRange = NSRange(location: 0, length: prefix.utf16.count)
        #expect(try projection.sourceRange(for: prefixRange) == prefixRange)
        let lastUnit = NSRange(location: prefix.utf16.count - 5, length: 5)
        #expect(try projection.sourceRange(for: lastUnit) == lastUnit)

        for text in ["שָׁלוֹם", "בכתב", "סוף"] {
            let range = (expected as NSString).range(of: text)
            #expect(try projection.sourceRange(for: range) == (source as NSString).range(of: text))
        }
        let bold = (expected as NSString).range(of: "שָׁלוֹם")
        let nested = (expected as NSString).range(of: "בכתב")
        let linked = (expected as NSString).range(of: "סוף")
        let boldRuns = projection.runs.filter { NSIntersectionRange($0.displayRange, bold).length > 0 }
        let nestedRuns = projection.runs.filter { NSIntersectionRange($0.displayRange, nested).length > 0 }
        let linkedRuns = projection.runs.filter { NSIntersectionRange($0.displayRange, linked).length > 0 }
        #expect(!boldRuns.isEmpty && boldRuns.allSatisfy { $0.traits == .bold })
        #expect(!nestedRuns.isEmpty && nestedRuns.allSatisfy {
            $0.traits.contains(.bold) && $0.traits.contains(.italic)
        })
        #expect(!linkedRuns.isEmpty && linkedRuns.allSatisfy {
            $0.link?.absoluteString == "https://example.invalid"
        })
        let escaped = (expected as NSString).range(of: "*")
        #expect(try projection.sourceRange(for: escaped) == (source as NSString).range(of: #"\*"#))
    }
}
