import Foundation

/// A transient keyboard projection of the original Outline rows. It retains
/// the full input while indexing only rows actually presented by the consumer.
/// It does not create document hierarchy, native disclosure or navigation.
public struct PinkhaDocumentOutlineKeyboardNavigation: Sendable {
    public enum Key: Sendable { case left, right }
    public enum Direction: Sendable { case leftToRight, rightToLeft }

    public enum Operation: Sendable, Equatable {
        case focus(String)
        case expand(String)
        case collapse(String)

        public static func == (lhs: Self, rhs: Self) -> Bool {
            switch (lhs, rhs) {
            case let (.focus(a), .focus(b)), let (.expand(a), .expand(b)),
                 let (.collapse(a), .collapse(b)):
                return a.utf8.elementsEqual(b.utf8)
            default:
                return false
            }
        }
    }

    public let fullRows: [PinkhaDocumentOutline.Row]
    public let visibleRows: [PinkhaDocumentOutline.Row]
    public let collapsedHeadingIDs: Set<String>
    public let isFiltering: Bool
    public let query: String
    public let focusedHeadingID: String?

    private let collapsedIDBytes: Set<Data>
    private let visibleIndex: [Data: Int]
    private let firstVisibleChild: [Data: String]

    /// The caller supplies the original, complete Outline and its actual
    /// displayed slice. Index construction occurs once for that accepted input,
    /// not once per row or key event.
    public init?(outline: PinkhaDocumentOutline,
                 visibleRows: [PinkhaDocumentOutline.Row],
                 collapsedHeadingIDs: Set<String>,
                 isFiltering: Bool,
                 query: String,
                 focusedHeadingID: String?) {
        let fullRows = outline.rows
        let collapsedIDBytes = Set(collapsedHeadingIDs.map { Data($0.utf8) })
        var fullIndex: [Data: Int] = [:]
        fullIndex.reserveCapacity(fullRows.count)
        for (index, row) in fullRows.enumerated() {
            guard fullIndex.updateValue(index, forKey: Data(row.id.utf8)) == nil else { return nil }
        }
        if let focusedHeadingID,
           fullIndex[Data(focusedHeadingID.utf8)] == nil { return nil }

        var visibleIndex: [Data: Int] = [:]
        visibleIndex.reserveCapacity(visibleRows.count)
        var previousFullIndex: Int?
        for (index, row) in visibleRows.enumerated() {
            let key = Data(row.id.utf8)
            guard let originalIndex = fullIndex[key],
                  Self.sameRow(row, fullRows[originalIndex]),
                  previousFullIndex.map({ $0 < originalIndex }) ?? true,
                  visibleIndex.updateValue(index, forKey: key) == nil else { return nil }
            previousFullIndex = originalIndex
        }

        var firstVisibleChild: [Data: String] = [:]
        for row in visibleRows {
            var ancestor = row
            var belongsToFocus = focusedHeadingID == nil
                || Self.sameID(row.id, focusedHeadingID)
            while let parentID = ancestor.parentID {
                guard let parentIndex = fullIndex[Data(parentID.utf8)],
                      parentIndex < (fullIndex[Data(ancestor.id.utf8)] ?? 0) else { return nil }
                let parent = fullRows[parentIndex]
                // The original focused slice may omit a collapsed OUTSIDE
                // ancestor; only a visible ancestor can hide a displayed row.
                if !isFiltering, visibleIndex[Data(parent.id.utf8)] != nil,
                   collapsedIDBytes.contains(Data(parent.id.utf8)) { return nil }
                if Self.sameID(parent.id, focusedHeadingID) { belongsToFocus = true }
                ancestor = parent
            }
            guard belongsToFocus else { return nil }

            if let parentID = row.parentID {
                let parentKey = Data(parentID.utf8)
                if visibleIndex[parentKey] != nil, firstVisibleChild[parentKey] == nil {
                    firstVisibleChild[parentKey] = row.id
                }
            }
        }

        self.fullRows = fullRows
        self.visibleRows = visibleRows
        self.collapsedHeadingIDs = collapsedHeadingIDs
        self.collapsedIDBytes = collapsedIDBytes
        self.isFiltering = isFiltering
        self.query = query
        self.focusedHeadingID = focusedHeadingID
        self.visibleIndex = visibleIndex
        self.firstVisibleChild = firstVisibleChild
    }

    public func contains(_ id: String) -> Bool {
        visibleIndex[Data(id.utf8)] != nil
    }

    public func operation(from id: String, key: Key, direction: Direction) -> Operation? {
        guard let index = visibleIndex[Data(id.utf8)] else { return nil }
        let row = visibleRows[index]
        let towardChildren: Bool
        switch (key, direction) {
        case (.right, .leftToRight), (.left, .rightToLeft): towardChildren = true
        default: towardChildren = false
        }

        if towardChildren {
            if row.hasChildren, !isFiltering, collapsedIDBytes.contains(Data(row.id.utf8)) {
                return .expand(row.id)
            }
            return firstVisibleChild[Data(row.id.utf8)].map(Operation.focus)
        }

        if row.hasChildren, !isFiltering, !collapsedIDBytes.contains(Data(row.id.utf8)) {
            return .collapse(row.id)
        }
        guard let parentID = row.parentID,
              let parentIndex = visibleIndex[Data(parentID.utf8)] else { return nil }
        return .focus(visibleRows[parentIndex].id)
    }

    /// Equality for an action boundary is deliberately byte-based. Swift String
    /// canonical equivalence cannot acknowledge a changed opaque block identity.
    public func matches(outline: PinkhaDocumentOutline,
                        visibleRows: [PinkhaDocumentOutline.Row],
                        collapsedHeadingIDs: Set<String>,
                        isFiltering: Bool,
                        query: String,
                        focusedHeadingID: String?) -> Bool {
        Self.sameRows(fullRows, outline.rows)
            && Self.sameRows(self.visibleRows, visibleRows)
            && Set(self.collapsedHeadingIDs.map { Data($0.utf8) })
                == Set(collapsedHeadingIDs.map { Data($0.utf8) })
            && self.isFiltering == isFiltering
            && self.query.utf8.elementsEqual(query.utf8)
            && Self.sameOptionalID(self.focusedHeadingID, focusedHeadingID)
    }

    private static func sameRows(_ lhs: [PinkhaDocumentOutline.Row],
                                 _ rhs: [PinkhaDocumentOutline.Row]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { sameRow($0.0, $0.1) }
    }

    private static func sameRow(_ lhs: PinkhaDocumentOutline.Row,
                                _ rhs: PinkhaDocumentOutline.Row) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8)
            && lhs.heading.title.utf8.elementsEqual(rhs.heading.title.utf8)
            && lhs.heading.level == rhs.heading.level
            && sameOptionalID(lhs.parentID, rhs.parentID)
            && lhs.depth == rhs.depth && lhs.hasChildren == rhs.hasChildren
    }

    private static func sameID(_ lhs: String, _ rhs: String?) -> Bool {
        rhs.map { lhs.utf8.elementsEqual($0.utf8) } ?? false
    }

    private static func sameOptionalID(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): return true
        case let (a?, b?): return a.utf8.elementsEqual(b.utf8)
        default: return false
        }
    }
}
