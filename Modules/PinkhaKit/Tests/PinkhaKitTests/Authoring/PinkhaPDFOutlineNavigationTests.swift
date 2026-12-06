#if canImport(PDFKit) && canImport(CoreGraphics)
import Foundation
import XCTest
import PDFKit
import CoreGraphics
@testable import PinkhaKit

// Exact original strict heading-navigation method; its assertions are unchanged.
final class PinkhaPDFOutlineNavigationTests: XCTestCase {
    private func anchor(_ value: String = "00000000-0000-0000-0000-000000000001") throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "space", objectID: "document", id: UUID(uuidString: value)!)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "עיון בסוגיה — Hebrew / English", localeIdentifier: "he-IL", blocks: blocks)
    }

    @MainActor
    func testPDFOutlineNavigatesNativeHeadingsAfterContinuedFootnotes() async throws {
        let a = try anchor()
        let source = "מקור מדויק בְּרָכָה"
        let marked = try PinkhaSemanticText(text: source)
            .capturing(a, range: NSRange(location: 0, length: source.utf16.count)).after
        let firstTitle = "פרק ראשון — בְּרָכָה"
        let deepTitle = "כותרת משנה ארוכה עם עברית מנוקדת בְּרָכָה ועם הסבר מקורי " +
            "שנמשך לאורך השורה אל השורה הבאה כדי לבדוק יעד יחיד לכותרת"
        let siblingTitle = "עיון נוסף באותו פרק"
        let lastTitle = "פרק שני — סיום"
        let children = (0..<40).map { "outline-note-\($0)" }
        var blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "heading-one", text: .init(text: firstTitle), style: .heading(1)),
            .init(id: "source", text: marked)
        ]
        for index in 0..<40 {
            blocks.append(try .init(id: "outline-body-\(index)",
                                   text: .init(text: "פסקה מקורית בגוף המסמך. שָׁלוֹם ובְּרָכָה, עיון ומקורות נוספים ללימוד הסוגיה.")))
        }
        blocks += [
            try .init(id: "heading-deep", text: .init(text: deepTitle), style: .heading(3)),
            try .init(id: "heading-sibling", text: .init(text: siblingTitle), style: .heading(2)),
            try .init(id: "heading-last", text: .init(text: lastTitle), style: .heading(1)),
            try .init(id: "note", text: .init(text: "כותרת בתוך הערה בלבד"), style: .heading(2),
                      children: children, footnoteAnchor: a)
        ]
        for id in children {
            blocks.append(try .init(id: id, text: .init(text: "תוכן מקורי של הערה ארוכה הנמשך בעמוד נוסף ושומר על ההפניה המדויקת.")))
        }
        let value = snapshot(blocks)
        let original = value.blocks.map(\.text)

        for legacy in [false, true] {
            let bytes = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
                let directory = URL(fileURLWithPath: root)
                try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                try bytes.write(to: directory.appendingPathComponent(legacy ? "heading-outline-legacy.pdf" : "heading-outline-modern.pdf"))
            }
            try PinkhaPDFExport.validateGeneratedStructure(bytes)
            let pdf = try XCTUnwrap(PDFDocument(data: bytes))
            XCTAssertGreaterThan(pdf.pageCount, 3)
            let root = try XCTUnwrap(pdf.outlineRoot)
            XCTAssertEqual(root.numberOfChildren, 1)
            let title = try XCTUnwrap(root.child(at: 0))
            XCTAssertEqual(title.label, value.title)
            XCTAssertEqual(title.numberOfChildren, 2)
            let first = try XCTUnwrap(title.child(at: 0))
            let last = try XCTUnwrap(title.child(at: 1))
            XCTAssertEqual(first.label, firstTitle)
            XCTAssertEqual(last.label, lastTitle)
            XCTAssertEqual(first.numberOfChildren, 2)
            let deep = try XCTUnwrap(first.child(at: 0))
            let sibling = try XCTUnwrap(first.child(at: 1))
            XCTAssertEqual(deep.label, deepTitle)
            XCTAssertEqual(sibling.label, siblingTitle)
            for leaf in [deep, sibling, last] { XCTAssertEqual(leaf.numberOfChildren, 0) }

            let view = PDFView(frame: CGRect(x: 0, y: 0, width: 700, height: 900))
            view.displayMode = .singlePage
            view.document = pdf
            view.autoScales = true
            let items = [(title, "עיון"), (first, "פרק ראשון"), (deep, "כותרת"), (sibling, "עיון"), (last, "פרק שני")]
            for (item, expectedText) in items {
                let destination = try XCTUnwrap(item.destination)
                let page = try XCTUnwrap(destination.page)
                XCTAssertGreaterThanOrEqual(pdf.index(for: page), 0)
                XCTAssertLessThan(pdf.index(for: page), pdf.pageCount)
                view.go(to: destination)
                #if canImport(AppKit)
                view.layoutSubtreeIfNeeded()
                #elseif canImport(UIKit)
                view.layoutIfNeeded()
                #endif
                XCTAssertTrue(view.currentPage === page, "The actual native PDFView navigates to the exported heading.")
                let point = CGPoint(x: destination.point.x + 1, y: destination.point.y - 3)
                let selected = page.selectionForLine(at: point)?.string ?? ""
                XCTAssertTrue(selected.contains(expectedText), "The heading destination lands on its real shaped line: \(selected)")
            }
            let firstPage = try XCTUnwrap(first.destination?.page)
            let deepPage = try XCTUnwrap(deep.destination?.page)
            XCTAssertGreaterThan(pdf.index(for: deepPage), pdf.index(for: firstPage) + 1,
                                 "Outline targets include the real body and footnote continuation pages.")
            XCTAssertEqual(value.blocks.map(\.text), original)
            print("PDF_HEADING_OUTLINE legacy=\(legacy) pages=\(pdf.pageCount) items=5 hierarchy=title/h1/h3,h2;h1")
        }
    }
}
#endif
