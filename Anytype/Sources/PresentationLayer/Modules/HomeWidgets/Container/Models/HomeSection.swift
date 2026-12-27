import Foundation

enum HomeSection: String, CaseIterable, Codable, Sendable {
    case unread
    case pinned
    case myFavorites
    case recentlyEdited
    case objects
    case bin
    case continueWriting
    case newWriting
    case openQuestions
    case allWritings

    var analyticsId: String {
        switch self {
        case .unread: "Unread"
        case .pinned: "Pinned"
        case .myFavorites: "MyFavorites"
        case .recentlyEdited: "RecentlyEdited"
        case .objects: "Objects"
        case .bin: "Bin"
        case .continueWriting: "ContinueWriting"
        case .newWriting: "NewWriting"
        case .openQuestions: "OpenQuestions"
        case .allWritings: "AllWritings"
        }
    }

    // UserDefaults key for the section's expand/collapse state. `nil` for sections
    // without a persistent expand state (Pinned and Bin). String values must stay
    // stable so existing user state survives.
    var expandedStorageId: String? {
        switch self {
        case .unread:         "HomeUnreadSection"
        case .pinned:          nil
        case .myFavorites:    "HomeMyFavoritesSection"
        case .recentlyEdited: "HomeRecentlyEditedSection"
        case .objects:        "HomeObjectTypeSection"
        case .bin:             nil
        case .continueWriting: "HomeContinueWritingSection"
        case .newWriting:      "HomeNewWritingSection"
        case .openQuestions:   "HomeOpenQuestionsSection"
        case .allWritings:     "HomeAllWritingsSection"
        }
    }
}

struct HomeSectionsConfiguration: Equatable, Sendable {
    /// Visible sections in render order. Sections not listed are hidden.
    let visibleSections: [HomeSection]

    static let `default` = HomeSectionsConfiguration(
        visibleSections: [
            .pinned, .unread, .continueWriting, .newWriting, .openQuestions, .myFavorites, .allWritings, .bin
        ]
    )
}

extension HomeSectionsConfiguration: Codable {
    private enum CodingKeys: String, CodingKey {
        case visibleSections
        case revision
    }

    /// Written with every saved choice. A record without it was saved before the study
    /// sections existed, so their absence there does not mean that the user hid them.
    private static let currentRevision = 1
    private static let studySections: [HomeSection] = [.continueWriting, .newWriting, .openQuestions, .allWritings]
    private static let defaultBeforeStudySections: [HomeSection] = [
        .pinned, .unread, .myFavorites, .recentlyEdited, .objects, .bin
    ]

    init(from decoder: any Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        // Skip sections this version does not know instead of losing every saved choice.
        let saved = try container.decode([String].self, forKey: .visibleSections)
            .compactMap(HomeSection.init(rawValue:))

        if try container.decodeIfPresent(Int.self, forKey: .revision) != nil {
            self.init(visibleSections: saved)
        } else if saved == Self.defaultBeforeStudySections {
            self = .default
        } else {
            let index = saved.lastIndex(where: { [.pinned, .unread].contains($0) }).map { $0 + 1 } ?? 0
            let sections = Array(saved[..<index]) + Self.studySections + Array(saved[index...])
            self.init(visibleSections: sections)
        }
    }

    func encode(to encoder: any Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(visibleSections, forKey: .visibleSections)
        try container.encode(Self.currentRevision, forKey: .revision)
    }
}

extension ExpandedServiceProtocol {
    func isExpanded(section: HomeSection, defaultValue: Bool) -> Bool {
        guard let id = section.expandedStorageId else { return defaultValue }
        return isExpanded(id: id, defaultValue: defaultValue)
    }

    func setState(section: HomeSection, isExpanded: Bool) {
        guard let id = section.expandedStorageId else { return }
        setState(id: id, isExpanded: isExpanded)
    }
}
