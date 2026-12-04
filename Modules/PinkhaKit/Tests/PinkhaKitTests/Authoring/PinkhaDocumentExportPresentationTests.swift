import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentExportPresentationTests: XCTestCase {
    private struct Options: Equatable {
        var language: String
        var citation: String
    }

    private let hebrew = Options(language: "he", citation: "localized")
    private let english = Options(language: "en", citation: "localized")
    private let canonical = Options(language: "he", citation: "canonical")
    private let firstFile = URL(fileURLWithPath: "/temporary/first/Pinkha.docx")
    private let secondFile = URL(fileURLWithPath: "/temporary/second/Pinkha.pdf")

    func testButtonAdmissionFreezesOptionsAndRejectsDuplicateWork() throws {
        var presentation = PinkhaDocumentExportPresentation<Options>()
        var selection = hebrew
        let request = try XCTUnwrap(presentation.begin(options: selection))
        selection = english

        XCTAssertEqual(request.options, hebrew)
        XCTAssertNotEqual(request.options, selection)
        XCTAssertTrue(presentation.isExporting)
        XCTAssertNil(presentation.resultURL)
        XCTAssertNil(presentation.begin(options: selection))
        XCTAssertEqual(presentation.activeRequest, request)
    }

    func testLanguageAndCitationChangesRetireOldFilesWithoutResurrection() throws {
        for changed in [english, canonical] {
            var presentation = PinkhaDocumentExportPresentation<Options>()
            let request = try XCTUnwrap(presentation.begin(options: hebrew))
            XCTAssertTrue(presentation.complete(request, result: firstFile, currentOptions: hebrew))
            XCTAssertEqual(presentation.resultURL, firstFile)

            presentation.optionsChanged(to: changed)
            XCTAssertNil(presentation.resultURL)
            presentation.optionsChanged(to: hebrew)
            XCTAssertNil(presentation.resultURL, "Returning to old options requires a new explicit export")
            XCTAssertFalse(presentation.isExporting)
        }
    }

    func testUnchangedOptionsKeepTheCurrentShareResult() throws {
        var presentation = PinkhaDocumentExportPresentation<Options>()
        let request = try XCTUnwrap(presentation.begin(options: hebrew))
        XCTAssertTrue(presentation.complete(request, result: firstFile, currentOptions: hebrew))
        presentation.optionsChanged(to: hebrew)
        XCTAssertEqual(presentation.resultURL, firstFile)
        XCTAssertFalse(presentation.isExporting)
    }

    func testChangedOptionsDuringWorkRejectTheLateFileAndReleaseAdmission() throws {
        var presentation = PinkhaDocumentExportPresentation<Options>()
        let request = try XCTUnwrap(presentation.begin(options: hebrew))
        presentation.optionsChanged(to: english)

        XCTAssertTrue(presentation.isExporting, "An option change is not a completion or cancellation receipt")
        XCTAssertFalse(presentation.complete(request, result: firstFile, currentOptions: english))
        XCTAssertNil(presentation.resultURL)
        XCTAssertFalse(presentation.isExporting)
        XCTAssertNotNil(presentation.begin(options: english))
    }

    func testFailureAndDuplicateOldResponsesCannotReleaseOrReplaceNewWork() throws {
        var presentation = PinkhaDocumentExportPresentation<Options>()
        let failed = try XCTUnwrap(presentation.begin(options: hebrew))
        XCTAssertTrue(presentation.fail(failed))
        XCTAssertFalse(presentation.isExporting)
        XCTAssertNil(presentation.resultURL)

        let current = try XCTUnwrap(presentation.begin(options: english))
        XCTAssertNotEqual(current, failed)
        XCTAssertFalse(presentation.complete(failed, result: firstFile, currentOptions: english))
        XCTAssertFalse(presentation.fail(failed))
        XCTAssertEqual(presentation.activeRequest, current)
        XCTAssertTrue(presentation.isExporting)
        XCTAssertNil(presentation.resultURL)
        XCTAssertTrue(presentation.complete(current, result: secondFile, currentOptions: english))
        XCTAssertFalse(presentation.fail(failed))
        XCTAssertEqual(presentation.resultURL, secondFile)
    }

    func testStartingAnotherFormatRetiresThePreviousResultBeforeScheduling() throws {
        var presentation = PinkhaDocumentExportPresentation<Options>()
        let docx = try XCTUnwrap(presentation.begin(options: hebrew))
        XCTAssertTrue(presentation.complete(docx, result: firstFile, currentOptions: hebrew))
        let pdf = try XCTUnwrap(presentation.begin(options: hebrew))

        XCTAssertNil(presentation.resultURL)
        XCTAssertTrue(presentation.isExporting)
        XCTAssertFalse(presentation.complete(docx, result: firstFile, currentOptions: hebrew))
        XCTAssertEqual(presentation.activeRequest, pdf)
        XCTAssertTrue(presentation.complete(pdf, result: secondFile, currentOptions: hebrew))
        XCTAssertEqual(presentation.resultURL, secondFile)
    }
}
