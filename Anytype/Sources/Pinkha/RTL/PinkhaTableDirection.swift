import Foundation
import PinkhaKit
import Services

extension ComputedTable {
    /// The one answer used by the editor, the column menu and the export.
    func isRightToLeft(locale: Locale = .current) -> Bool {
        PinkhaTableDirectionPolicy.isRightToLeft(cellTexts: cells.joined().compactMap { cell -> String? in
            guard case let .text(content) = cell.blockInformation?.content else { return nil }
            return content.text
        }, locale: locale)
    }
}

extension SimpleTableColumnMenuItem {
    /// The menu names the sides of the screen, while Heart's left and right mean before
    /// and after in the stored order. In a right-to-left table these are opposite.
    func inStoredOrder(isRightToLeft: Bool) -> SimpleTableColumnMenuItem {
        guard isRightToLeft else { return self }
        switch self {
        case .insertLeft: return .insertRight
        case .insertRight: return .insertLeft
        case .moveLeft: return .moveRight
        case .moveRight: return .moveLeft
        default: return self
        }
    }
}
