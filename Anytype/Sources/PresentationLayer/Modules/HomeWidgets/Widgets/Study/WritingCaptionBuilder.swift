import Foundation
import Services

/// The type of a document and when it was last edited, such as "Article, yesterday".
final class WritingCaptionBuilder {

    private let dateFormatter = AnytypeRelativeDateTimeFormatter()

    func caption(for details: ObjectDetails, now: Date = Date()) -> String {
        let date = details.lastModifiedDate.map { dateFormatter.localizedString(for: $0, relativeTo: now) }
        return [details.objectType.displayName, date].compactMap { $0 }.joined(separator: ", ")
    }
}
