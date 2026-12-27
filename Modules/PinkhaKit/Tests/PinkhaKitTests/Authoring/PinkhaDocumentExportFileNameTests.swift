import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentExportFileNameTests: XCTestCase {
    private let formats: [PinkhaDocumentExportFileName.Format] = [.docx, .pdf]

    func testPreservesOrdinaryHebrewNiqqudEnglishAndMixedTitleBytes() {
        for title in ["בְּרָכָה תשפ״ז", "Chapter Seven", "סימן 7 — English 2026"] {
            for format in formats {
                let result = PinkhaDocumentExportFileName.name(for: title, format: format)
                XCTAssertEqual(Data(result.utf8), Data((title + "." + format.rawValue).utf8))
            }
        }
    }

    func testTrimsOnlyEdgesAndKeepsInternalWhitespace() {
        let title = "\u{00A0}\t  פרק  א  \n"
        for format in formats {
            XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: format),
                           "פרק  א." + format.rawValue)
        }
    }

    func testReplacesSeparatorsAndControlScalarsWithoutDecoding() {
        let title = "A/B\\C:D\u{0000}E\u{001F}F\u{007F}G\u{0085}H\u{2028}I\u{2029}J"
        for format in formats {
            let result = PinkhaDocumentExportFileName.name(for: title, format: format)
            XCTAssertEqual(result, "A-B-C-D-E-F-G-H-I-J." + format.rawValue)
            let parent = URL(fileURLWithPath: "/filename-contract", isDirectory: true)
            let url = parent.appendingPathComponent(result)
            XCTAssertEqual(url.deletingLastPathComponent().standardizedFileURL,
                           parent.standardizedFileURL)
            XCTAssertEqual(url.lastPathComponent, result)
        }
    }

    func testPreservesDecomposedSequencesVariationSelectorsAndEmojiJoiners() {
        let title = "Cafe\u{0301} ב\u{05B0} \u{2764}\u{FE0F} 👩🏽‍💻"
        for format in formats {
            let result = PinkhaDocumentExportFileName.name(for: title, format: format)
            XCTAssertEqual(Data(result.utf8), Data((title + "." + format.rawValue).utf8),
                           "String equality alone could conceal Unicode normalization.")
        }
    }

    func testUsesOriginalFallbackForEmptyWhitespaceAndDotOnlyStems() {
        for title in ["", " \t\n\u{00A0}", ".", "..", "...", "  ....  "] {
            for format in formats {
                XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: format),
                               PinkhaName.app.text + "." + format.rawValue)
            }
        }
        XCTAssertEqual(PinkhaDocumentExportFileName.name(for: ".notes", format: .pdf), ".notes.pdf")
    }

    func testKeepsLiteralPercentSequencesAndActualFormatExtension() {
        let title = "%2E%2E%2Fchapter.docx"
        let pdf = PinkhaDocumentExportFileName.name(for: title, format: .pdf)
        let docx = PinkhaDocumentExportFileName.name(for: title, format: .docx)
        XCTAssertEqual(pdf, "%2E%2E%2Fchapter.docx.pdf")
        XCTAssertEqual(docx, "%2E%2E%2Fchapter.docx.docx")
        let parent = URL(fileURLWithPath: "/filename-contract", isDirectory: true)
        for (name, extensionValue) in [(pdf, "pdf"), (docx, "docx")] {
            let url = parent.appendingPathComponent(name)
            XCTAssertEqual(url.lastPathComponent, name)
            XCTAssertEqual(url.pathExtension, extensionValue)
            XCTAssertEqual(url.deletingLastPathComponent().standardizedFileURL,
                           parent.standardizedFileURL)
        }
        XCTAssertEqual(PinkhaDocumentExportFileName.name(for: "Report.PDF", format: .docx),
                       "Report.PDF.docx")
    }

    func testBoundsASCIIByCompleteComponentBytesIncludingExtension() {
        let title = String(repeating: "x", count: 400)
        XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: .docx),
                       String(repeating: "x", count: 235) + ".docx")
        XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: .pdf),
                       String(repeating: "x", count: 236) + ".pdf")
        for format in formats {
            XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: format).utf8.count, 240)
        }
    }

    func testBoundsMultibyteHebrewWithoutSplittingAScalar() {
        let title = String(repeating: "אב", count: 100)
        let docx = PinkhaDocumentExportFileName.name(for: title, format: .docx)
        let pdf = PinkhaDocumentExportFileName.name(for: title, format: .pdf)
        XCTAssertEqual(Data(docx.utf8), Data((String(repeating: "אב", count: 58) + "א.docx").utf8))
        XCTAssertEqual(Data(pdf.utf8), Data((String(repeating: "אב", count: 59) + ".pdf").utf8))
        XCTAssertEqual(docx.utf8.count, 239)
        XCTAssertEqual(pdf.utf8.count, 240)
    }

    func testDoesNotSplitACombiningSequenceOrEmojiAtTheByteBoundary() {
        let prefix = String(repeating: "a", count: 234)
        for suffix in ["e\u{0301}tail", "👩🏽‍💻tail"] {
            for format in formats {
                let result = PinkhaDocumentExportFileName.name(for: prefix + suffix, format: format)
                XCTAssertEqual(Data(result.utf8), Data((prefix + "." + format.rawValue).utf8))
                XCTAssertLessThanOrEqual(result.utf8.count, 240)
            }
        }
    }

    func testFallsBackWhenTheFirstCompleteGraphemeCannotFit() {
        let title = "a" + String(repeating: "\u{0301}", count: 300) + "tail"
        for format in formats {
            XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: format),
                           PinkhaName.app.text + "." + format.rawValue,
                           "Do not skip an oversized first grapheme or retain a partial one.")
        }
    }

    func testTruncationCannotProduceAnUnusableDotOnlyPrefix() {
        let title = String(repeating: ".", count: 240) + "chapter"
        for format in formats {
            XCTAssertEqual(PinkhaDocumentExportFileName.name(for: title, format: format),
                           PinkhaName.app.text + "." + format.rawValue)
        }
    }

    func testNamingIsDeterministicAndDoesNotMutateTheOriginalTitle() {
        let title = "  א/ב: e\u{0301} 👩🏽‍💻  "
        let bytes = Data(title.utf8)
        for format in formats {
            let first = PinkhaDocumentExportFileName.name(for: title, format: format)
            for _ in 0..<8 {
                XCTAssertEqual(Data(PinkhaDocumentExportFileName.name(for: title, format: format).utf8),
                               Data(first.utf8))
            }
        }
        XCTAssertEqual(Data(title.utf8), bytes)
        XCTAssertEqual(PinkhaDocumentExportFileName.name(for: "same/name", format: .pdf),
                       PinkhaDocumentExportFileName.name(for: "same\\name", format: .pdf),
                       "Collision ownership is supplied by the original per-export UUID directory.")
    }
}
