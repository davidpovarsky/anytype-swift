import Foundation

/// An indexed, transient consumer of the ORIGINAL accepted location projection.
/// It neither resolves anchors nor changes canonical records or native order.
public struct PinkhaDocumentSourceOccurrenceReview: Sendable {
    public typealias Locations = PinkhaDocumentSourceLocations

    /// Swift String equality folds canonical Unicode aliases. Source identity
    /// deliberately retains all three original byte sequences instead.
    public struct SourceID: Sendable, Hashable {
        public let kind: TorahAssociationKind
        public let providerID: String
        public let canonicalKey: String

        public init(item: TorahAssociationItem) {
            kind = item.kind; providerID = item.providerID; canonicalKey = item.canonicalKey
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.kind == rhs.kind
                && lhs.providerID.utf8.elementsEqual(rhs.providerID.utf8)
                && lhs.canonicalKey.utf8.elementsEqual(rhs.canonicalKey.utf8)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(kind.rawValue)
            hasher.combine(Data(providerID.utf8)); hasher.combine(Data(canonicalKey.utf8))
        }
    }

    public struct Group: Sendable, Identifiable {
        public let id: SourceID
        public let item: TorahAssociationItem
        /// Includes unavailable occurrences, in the unchanged native row order.
        public let rows: [Locations.Row]
        public let revealableCount: Int
        public var unavailableCount: Int { rows.count - revealableCount }
    }

    public struct Position: Sendable, Equatable {
        /// One-based position in the currently chosen group (or all occurrences).
        public let ordinal: Int
        public let count: Int
    }

    public enum Direction: Sendable, Equatable { case previous, next }

    public let projection: Locations.Projection
    public let groups: [Group]
    public private(set) var focusedSource: SourceID?
    public private(set) var selectedRowID: String?
    /// Local interaction identity only; this does NOT grant native authority.
    public private(set) var revision = UUID()

    private let groupIndexes: [SourceID: Int]
    private let rowIndexes: [Data: Int]
    private let positionsByGroup: [SourceID: [Data: Int]]

    /// Called once when accepting a complete original input, not from row bodies.
    public init(projection: Locations.Projection) throws {
        self.projection = projection
        try Task.checkCancellation()
        var indexes: [SourceID: Int] = [:]
        var items: [TorahAssociationItem] = []
        var grouped: [[Locations.Row]] = []
        var positions: [SourceID: [Data: Int]] = [:]
        var rows: [Data: Int] = [:]
        for (position, row) in projection.rows.enumerated() {
            try Task.checkCancellation()
            let source = SourceID(item: row.record.item)
            let rawID = Data(row.id.utf8)
            guard rows.updateValue(position, forKey: rawID) == nil else {
                throw Locations.Failure.changed
            }
            let index: Int
            if let existing = indexes[source] { index = existing }
            else {
                index = grouped.count; indexes[source] = index
                grouped.append([]); items.append(row.record.item)
            }
            positions[source, default: [:]][rawID] = grouped[index].count
            grouped[index].append(row)
        }
        groups = grouped.enumerated().map { index, rows in
            Group(id: SourceID(item: items[index]), item: items[index], rows: rows,
                revealableCount: rows.reduce(0) { $0 + ($1.canReveal ? 1 : 0) })
        }
        groupIndexes = indexes; rowIndexes = rows; positionsByGroup = positions
    }

    public var rows: [Locations.Row] {
        if let source = focusedSource, let index = groupIndexes[source] { return groups[index].rows }
        return projection.rows
    }

    public var selectedRow: Locations.Row? {
        guard let selectedRowID, let index = rowIndexes[Data(selectedRowID.utf8)] else { return nil }
        return projection.rows[index]
    }

    public var position: Position? {
        guard let selectedRowID, let index = visiblePosition(of: selectedRowID) else { return nil }
        return Position(ordinal: index + 1, count: rows.count)
    }

    public func canMove(_ direction: Direction) -> Bool {
        guard !rows.isEmpty else { return false }
        guard let position else { return true }
        switch direction {
        case .previous: return position.ordinal > 1
        case .next: return position.ordinal < position.count
        }
    }

    /// A source change clears selection; it never substitutes another occurrence.
    public mutating func focus(_ source: SourceID?) throws {
        try Task.checkCancellation()
        if let source, groupIndexes[source] == nil { throw Locations.Failure.unavailable }
        guard focusedSource != source else { return }
        focusedSource = source; selectedRowID = nil; revision = UUID()
    }

    /// Unavailable rows are valid review selections, but cannot be revealed.
    public mutating func select(rowID: String) throws {
        try Task.checkCancellation()
        guard visiblePosition(of: rowID) != nil else { throw Locations.Failure.unavailable }
        selectedRowID = rowID; revision = UUID()
    }

    @discardableResult
    public mutating func move(_ direction: Direction) throws -> Bool {
        try Task.checkCancellation()
        guard canMove(direction) else { return false }
        let target: Int
        if let position {
            target = direction == .next ? position.ordinal : position.ordinal - 2
        } else {
            target = direction == .next ? 0 : rows.count - 1
        }
        try select(rowID: rows[target].id)
        return true
    }

    /// Checks the FULL accepted input before handing the ORIGINAL row ID to the
    /// existing native callback. That callback still owns its reread and reveal.
    /// Consuming a local action is not acknowledgement of native navigation.
    public mutating func takeRevealRowID(revision expected: UUID, current: Locations.Input) throws -> String {
        try Task.checkCancellation()
        guard expected == revision, projection.input.matches(current) else { throw Locations.Failure.changed }
        guard let row = selectedRow, row.canReveal else { throw Locations.Failure.unavailable }
        revision = UUID()
        return row.id
    }

    private func visiblePosition(of rowID: String) -> Int? {
        let rawID = Data(rowID.utf8)
        if let source = focusedSource { return positionsByGroup[source]?[rawID] }
        return rowIndexes[rawID]
    }
}
