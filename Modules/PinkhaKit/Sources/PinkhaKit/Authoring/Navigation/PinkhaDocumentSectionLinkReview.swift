import Foundation

/// A chapter display over the ORIGINAL complete outgoing-link review.
/// The complete document Input is never replaced by the visible chapter slice.
public struct PinkhaDocumentSectionLinkReview: Sendable {
    public typealias Links = PinkhaDocumentLinkOccurrences

    public enum Failure: Error, Equatable {
        case invalidChapter, inconsistentLinks, stale, unavailable
    }

    public struct Input: Equatable, Sendable {
        public let links: Links.Input
        public let contents: PinkhaDocumentSectionContents.Input
        public let section: PinkhaDocumentSectionContents.Projection

        public init(links: Links.Input, contents: PinkhaDocumentSectionContents.Input,
                    headingID: String) throws {
            guard Self.sameBytes(links.occurrences.map(\.id), contents.linkIDs) else {
                throw Failure.inconsistentLinks
            }
            var scope = PinkhaDocumentSectionContents()
            guard scope.begin(on: headingID, input: contents, presentedBy: scope.presentationID),
                  let section = scope.projection else { throw Failure.invalidChapter }
            self.links = links
            self.contents = contents
            self.section = section
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.links == rhs.links
                && lhs.section.root.id.utf8.elementsEqual(rhs.section.root.id.utf8)
                && lhs.contents.outline == rhs.contents.outline
                && sameBytes(lhs.contents.outline.rows.map(\.id), rhs.contents.outline.rows.map(\.id))
                && sameBytes(lhs.contents.outline.rows.map(\.heading.title),
                             rhs.contents.outline.rows.map(\.heading.title))
                && sameBytes(lhs.contents.orderedBlockIDs, rhs.contents.orderedBlockIDs)
                && sameBytes(lhs.contents.taskIDs, rhs.contents.taskIDs)
                && sameBytes(lhs.contents.attachmentIDs, rhs.contents.attachmentIDs)
                && sameBytes(lhs.contents.linkIDs, rhs.contents.linkIDs)
        }

        private static func sameBytes(_ lhs: [String], _ rhs: [String]) -> Bool {
            lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { pair in
                pair.0.utf8.elementsEqual(pair.1.utf8)
            }
        }
    }

    public struct Group: Identifiable, Sendable {
        /// Position in the chapter's first-visible-destination order.
        public let id: Int
        public let originalGroupIndex: Int
        public let originalOccurrenceIndexes: [Int]
        public let occurrences: [Links.Occurrence]
    }

    public struct Action: Equatable, Sendable {
        public let kind: Links.ActionKind
        fileprivate let reviewID: UUID
        fileprivate let revision: UUID
        fileprivate let original: Links.Action
        fileprivate let firstVisibleOriginalIndex: Int?
    }

    public let id = UUID()
    public let input: Input
    public let groups: [Group]
    public private(set) var original: Links.Review
    public private(set) var isRetired = false
    private var revision = UUID()
    private let groupPositions: [Int: Int]

    public init(input: Input) throws {
        // The ORIGINAL constructor validates every native occurrence, including
        // hidden groups, duplicate IDs and unavailable/empty destination states.
        let projection = try Links.Projection(input: input.links)
        self.input = input
        original = .init(projection: projection)
        let positions = Dictionary(uniqueKeysWithValues:
            input.links.occurrences.enumerated().map { (Data($0.element.id.utf8), $0.offset) })
        var visible: [(group: Links.Group, indexes: [Int], first: Int)] = []
        for group in projection.groups {
            let indexes = group.occurrences.indices.filter {
                input.section.contains(group.occurrences[$0].id, facet: .links)
            }
            if let first = indexes.first, let position = positions[Data(group.occurrences[first].id.utf8)] {
                visible.append((group, indexes, position))
            }
        }
        // Original grouping is reused; only first appearance inside this
        // chapter determines the visible destination order.
        visible.sort { $0.first < $1.first }
        groups = visible.enumerated().map { offset, entry in
            Group(id: offset, originalGroupIndex: entry.group.id,
                  originalOccurrenceIndexes: entry.indexes,
                  occurrences: entry.indexes.map { entry.group.occurrences[$0] })
        }
        groupPositions = Dictionary(uniqueKeysWithValues:
            groups.enumerated().map { ($0.element.originalGroupIndex, $0.offset) })
    }

    public var selectedGroupIndex: Int? {
        original.selectedGroupIndex.flatMap { groupPositions[$0] }
    }

    public var selectedGroup: Group? {
        selectedGroupIndex.map { groups[$0] }
    }

    public var selectedOccurrenceIndex: Int? {
        guard let group = selectedGroup, let index = original.selectedOccurrenceIndex else { return nil }
        return group.originalOccurrenceIndexes.firstIndex(of: index)
    }

    public var selectedOccurrence: Links.Occurrence? {
        guard let group = selectedGroup, let index = selectedOccurrenceIndex else { return nil }
        return group.occurrences[index]
    }

    public func isCurrent(_ action: Action) -> Bool {
        !isRetired && action.reviewID == id && action.revision == revision
            && original.isCurrent(action.original)
    }

    /// Both the chapter revision and ORIGINAL opaque action are captured when
    /// the UI renders. No retained callback manufactures new admission later.
    public func action(_ kind: Links.ActionKind) -> Action? {
        guard !isRetired else { return nil }
        let originalKind: Links.ActionKind
        var firstVisible: Int?
        switch kind {
        case .group(let index):
            guard groups.indices.contains(index) else { return nil }
            let group = groups[index]
            originalKind = .group(group.originalGroupIndex)
            firstVisible = group.originalOccurrenceIndexes.first
        case .occurrence(let index):
            guard let group = selectedGroup, group.occurrences.indices.contains(index) else { return nil }
            originalKind = .occurrence(group.originalOccurrenceIndexes[index])
        case .previous:
            guard let group = selectedGroup, let index = selectedOccurrenceIndex, index > 0 else { return nil }
            originalKind = .occurrence(group.originalOccurrenceIndexes[index - 1])
        case .next:
            guard let group = selectedGroup, let index = selectedOccurrenceIndex,
                  index + 1 < group.occurrences.count else { return nil }
            originalKind = .occurrence(group.originalOccurrenceIndexes[index + 1])
        case .destinations:
            guard selectedGroup != nil else { return nil }
            originalKind = .destinations
        case .reveal:
            guard selectedOccurrence != nil else { return nil }
            originalKind = .reveal
        case .open:
            guard selectedOccurrence?.canOpenTarget == true else { return nil }
            originalKind = .open
        }
        guard let originalAction = original.action(originalKind) else { return nil }
        return .init(kind: kind, reviewID: id, revision: revision, original: originalAction,
                     firstVisibleOriginalIndex: firstVisible)
    }

    public mutating func retire() {
        isRetired = true
        revision = UUID()
        original.retire()
    }

    public mutating func perform(_ action: Action, current: () throws -> Input) throws -> Links.Effect {
        guard isCurrent(action) else { throw Failure.stale }
        revision = UUID()
        let expected = input
        var accepted: Input?
        do {
            let effect = try original.perform(action.original, current: {
                let value = try current()
                guard value == expected else { throw Failure.stale }
                accepted = value
                return value.links
            })
            if let first = action.firstVisibleOriginalIndex, first != 0 {
                // The original group action selects its first document-wide
                // occurrence. Select the first chapter member before publishing
                // the cursor. Both operations are synchronous selection only;
                // no callback/await/native effect occurs between them.
                guard let accepted, let selection = original.action(.occurrence(first)) else {
                    throw Failure.unavailable
                }
                _ = try original.perform(selection, current: { accepted.links })
            }
            switch effect {
            case .selectionChanged:
                if original.selectedGroupIndex != nil {
                    guard selectedOccurrence != nil else { throw Failure.unavailable }
                }
            case .reveal(let occurrence), .open(let occurrence):
                guard input.section.contains(occurrence.id, facet: .links),
                      occurrence == selectedOccurrence else { throw Failure.unavailable }
            }
            return effect
        } catch {
            retire()
            throw error
        }
    }
}
