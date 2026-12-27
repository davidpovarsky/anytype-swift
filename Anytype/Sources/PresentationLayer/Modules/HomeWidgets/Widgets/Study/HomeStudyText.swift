import Foundation
import PinkhaKit

/// Texts of the home sections that this app adds to Anytype's own.
enum HomeStudyText {
    static var continueWriting: String { string("Continue from here") }
    static var newWriting: String { string("New writing") }
    static var openQuestions: String { string("Needs study") }
    static var allWritings: String { string("All writings") }

    /// `nil` when the document has neither questions nor sources.
    static func summary(_ summary: PinkhaDocumentStudySummary) -> String? {
        var parts: [String] = []
        if summary.openQuestionCount > 0 {
            parts.append(summary.openQuestionCount == 1
                ? string("One open question")
                : string("\(summary.openQuestionCount) open questions"))
        }
        if summary.sourceCount > 0 {
            parts.append(summary.sourceCount == 1
                ? string("One source")
                : string("\(summary.sourceCount) sources"))
        }
        return parts.isEmpty ? nil : parts.joined(separator: ", ")
    }

    private static func string(_ text: PinkhaText) -> String {
        text.string(hebrew: PinkhaBuiltInName.isHebrew)
    }
}
