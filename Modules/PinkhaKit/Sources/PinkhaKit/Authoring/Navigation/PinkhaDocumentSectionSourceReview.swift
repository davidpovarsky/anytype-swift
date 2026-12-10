import Foundation

/// Chapter review over a COMPLETE original source-location projection. This is
/// display state, not a source index, anchor resolver or native navigation route.
public struct PinkhaDocumentSectionSourceReview: Sendable {
    public typealias Locations = PinkhaDocumentSourceLocations
    public typealias SourceID = PinkhaDocumentSourceOccurrenceReview.SourceID

    public enum Failure: Error, Sendable, Equatable { case changed, invalidOutline, unavailable }

    public struct SectionID: Sendable, Hashable {
        private let kind: Int
        private let bytes: Data
        public static let beforeFirstHeading = Self(kind: 0, bytes: Data())
        public static let unassigned = Self(kind: 2, bytes: Data())
        public static func heading(_ id: String) -> Self { Self(kind: 1, bytes: Data(id.utf8)) }
    }

    public struct Input: Sendable {
        public let projection: Locations.Projection
        public let outline: PinkhaDocumentOutline
        public let orderedBlockIDs: [String]

        public init(projection: Locations.Projection, outline: PinkhaDocumentOutline,
                    orderedBlockIDs: [String]) throws {
            try Task.checkCancellation()
            guard orderedBlockIDs.count == projection.input.blocks.count,
                  zip(orderedBlockIDs, projection.input.blocks).allSatisfy({
                      $0.utf8.elementsEqual($1.id.utf8)
                  }) else { throw Failure.changed }
            let positions = Dictionary(uniqueKeysWithValues: orderedBlockIDs.enumerated().map {
                (Data($0.element.utf8), $0.offset)
            })
            var previous = -1
            for row in outline.rows {
                try Task.checkCancellation()
                guard let position = positions[Data(row.id.utf8)], position > previous else {
                    throw Failure.invalidOutline
                }
                previous = position
            }
            self.projection = projection
            self.outline = outline
            self.orderedBlockIDs = orderedBlockIDs
        }

        public func matches(_ other: Self) -> Bool {
            projection.input.matches(other.projection.input)
                && orderedBlockIDs.count == other.orderedBlockIDs.count
                && zip(orderedBlockIDs, other.orderedBlockIDs).allSatisfy({
                    $0.utf8.elementsEqual($1.utf8)
                })
                && outline.rows.count == other.outline.rows.count
                && zip(outline.rows, other.outline.rows).allSatisfy {
                    $0.id.utf8.elementsEqual($1.id.utf8)
                        && $0.heading.title.utf8.elementsEqual($1.heading.title.utf8)
                        && $0.heading.level == $1.heading.level && $0.depth == $1.depth
                        && $0.hasChildren == $1.hasChildren
                        && Self.sameOptionalID($0.parentID, $1.parentID)
                }
        }

        private static func sameOptionalID(_ lhs: String?, _ rhs: String?) -> Bool {
            switch (lhs, rhs) {
            case (nil, nil): return true
            case (.some(let left), .some(let right)): return left.utf8.elementsEqual(right.utf8)
            default: return false
            }
        }
    }

    public struct Occurrence: Sendable, Identifiable {
        public let row: Locations.Row
        /// Some current fragments are outside this logical chapter. The original
        /// reveal still targets its original FIRST containing block.
        public let crossesBoundary: Bool
        public var id: String { row.id }
    }

    public struct Group: Sendable, Identifiable {
        public let id: SourceID
        public let item: TorahAssociationItem
        public let occurrences: [Occurrence]
    }

    public struct Section: Sendable, Identifiable {
        public let id: SectionID
        public let heading: PinkhaDocumentOutline.Row?
        public let breadcrumbs: [PinkhaDocumentOutline.Row]
        public let blockCount: Int
        public let occurrences: [Occurrence]
        public let groups: [Group]
        public var isUnassigned: Bool { id == .unassigned }
        public var crossingCount: Int { occurrences.reduce(0) { $0 + ($1.crossesBoundary ? 1 : 0) } }
    }

    public let input: Input
    public let sections: [Section]
    public let unassignedCount: Int
    private let sectionIndexes: [SectionID: Int]
    private let rowMembership: [SectionID: Set<Data>]

    /// Index complete accepted input once, never per displayed source row.
    /// Logical headings have at most four original levels. A passage can be
    /// visible in an ancestor and its child without becoming two stored links.
    public init(input: Input) throws {
        try Task.checkCancellation()
        self.input = input
        let headings = input.outline.rows
        let headingIndexes = Dictionary(uniqueKeysWithValues: headings.enumerated().map {
            (Data($0.element.id.utf8), $0.offset)
        })
        var active: [Int] = []
        var chains: [Data: [SectionID]] = [:]
        var blockCounts: [SectionID: Int] = [:]
        var breadcrumbs: [SectionID: [PinkhaDocumentOutline.Row]] = [:]
        for id in input.orderedBlockIDs {
            try Task.checkCancellation()
            if let index = headingIndexes[Data(id.utf8)] {
                while let last = active.last, headings[last].depth >= headings[index].depth {
                    active.removeLast()
                }
                active.append(index)
                breadcrumbs[.heading(id)] = active.map { headings[$0] }
            }
            let members: [SectionID] = active.isEmpty
                ? [.beforeFirstHeading] : active.map { .heading(headings[$0].id) }
            chains[Data(id.utf8)] = members
            for member in members { blockCounts[member, default: 0] += 1 }
        }
        var rows: [SectionID: [Occurrence]] = [:]
        for row in input.projection.rows {
            try Task.checkCancellation()
            // A record's historical blockId is NOT a verified current location.
            // Every unavailable original occurrence stays in a visible bucket.
            guard row.canReveal, let blockID = row.blockID else {
                rows[.unassigned, default: []].append(.init(row: row, crossesBoundary: false))
                continue
            }
            let ids = row.fragments.isEmpty ? [blockID] : row.fragments.map(\.blockID)
            let allChains = ids.compactMap { chains[Data($0.utf8)] }
            guard allChains.count == ids.count, !allChains.isEmpty else {
                throw Failure.changed
            }
            let memberships = Set(allChains.flatMap { $0 })
            for member in memberships {
                let crosses = !allChains.allSatisfy { $0.contains(member) }
                rows[member, default: []].append(.init(row: row, crossesBoundary: crosses))
            }
        }
        var ordered: [(SectionID, PinkhaDocumentOutline.Row?)] = []
        if (blockCounts[.beforeFirstHeading] ?? 0) > 0 || headings.isEmpty {
            ordered.append((.beforeFirstHeading, nil))
        }
        ordered += headings.map { (.heading($0.id), Optional($0)) }
        let unassigned = rows[.unassigned] ?? []
        unassignedCount = unassigned.count
        if !unassigned.isEmpty { ordered.append((.unassigned, nil)) }
        var built: [Section] = []
        var indexes: [SectionID: Int] = [:]
        var membership: [SectionID: Set<Data>] = [:]
        for (id, heading) in ordered {
            try Task.checkCancellation()
            let occurrences = rows[id] ?? []
            var groupIndexes: [SourceID: Int] = [:]
            var groupItems: [TorahAssociationItem] = []
            var groupRows: [[Occurrence]] = []
            for occurrence in occurrences {
                let source = SourceID(item: occurrence.row.record.item)
                let index: Int
                if let existing = groupIndexes[source] { index = existing }
                else {
                    index = groupRows.count; groupIndexes[source] = index
                    groupItems.append(occurrence.row.record.item); groupRows.append([])
                }
                groupRows[index].append(occurrence)
            }
            let groups = groupRows.enumerated().map {
                Group(id: SourceID(item: groupItems[$0.offset]), item: groupItems[$0.offset],
                      occurrences: $0.element)
            }
            indexes[id] = built.count
            membership[id] = Set(occurrences.map { Data($0.id.utf8) })
            built.append(Section(id: id, heading: heading, breadcrumbs: breadcrumbs[id] ?? [],
                blockCount: blockCounts[id] ?? 0, occurrences: occurrences, groups: groups))
        }
        sections = built; sectionIndexes = indexes; rowMembership = membership
    }

    public func section(_ id: SectionID) -> Section? {
        sectionIndexes[id].map { sections[$0] }
    }

    /// A display handoff to the ORIGINAL occurrence review only. It includes
    /// unavailable rows for inspection; it never grants native Reveal authority.
    public func originalRowID(_ rowID: String, in sectionID: SectionID, current: Input) throws -> String {
        try Task.checkCancellation()
        guard input.matches(current) else { throw Failure.changed }
        guard rowMembership[sectionID]?.contains(Data(rowID.utf8)) == true else {
            throw Failure.unavailable
        }
        return rowID
    }
}
