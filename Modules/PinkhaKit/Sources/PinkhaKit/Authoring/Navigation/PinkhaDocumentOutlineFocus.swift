import Foundation

/// Transient presentation of a branch of the original outline. No document
/// hierarchy, navigation permission, persistent preference or content is owned here.
public struct PinkhaDocumentOutlineFocus: Sendable {
    public struct Projection: Sendable {
        public let root: PinkhaDocumentOutline.Row
        public let breadcrumbs: [PinkhaDocumentOutline.Row]
        public let rows: [PinkhaDocumentOutline.Row]
        public let isFiltering: Bool
        public let matchCount: Int
        private let matchedIDs: Set<Data>
        private let branchIDs: Set<Data>

        fileprivate init?(outline: PinkhaDocumentOutline, headingID: String,
                          query: String, collapsed: Set<String>) {
            guard let start = outline.rows.firstIndex(where: {
                $0.id.utf8.elementsEqual(headingID.utf8)
            }) else { return nil }
            let root = outline.rows[start]
            self.root = root

            // Original rows are already ordered and validated. A branch ends
            // at the next row at this depth or above, including skipped H levels.
            var end = start + 1
            while end < outline.rows.count && outline.rows[end].depth > root.depth { end += 1 }
            let branch = outline.rows[start..<end]
            let ids = Set(branch.map { Data($0.id.utf8) })
            branchIDs = ids

            var ancestors: [PinkhaDocumentOutline.Row] = []
            for row in outline.rows[...start] {
                while let last = ancestors.last, last.depth >= row.depth { ancestors.removeLast() }
                ancestors.append(row)
            }
            breadcrumbs = ancestors

            // Reuse the original matcher and its ancestor behavior. Collapsed
            // ancestors outside this branch cannot hide an explicitly focused root.
            let scopedCollapsed = Set(collapsed.filter { ids.contains(Data($0.utf8)) })
            let filter = PinkhaDocumentOutlineFilter(outline: outline, query: query, collapsed: scopedCollapsed)
            rows = filter.rows.filter { ids.contains(Data($0.id.utf8)) }
            isFiltering = filter.isFiltering
            let matches = branch.filter { filter.isMatch($0.id) }
            matchedIDs = Set(matches.map { Data($0.id.utf8) })
            matchCount = matchedIDs.count
        }

        public func relativeDepth(of row: PinkhaDocumentOutline.Row) -> Int {
            max(0, row.depth - root.depth)
        }

        public func isMatch(_ id: String) -> Bool { matchedIDs.contains(Data(id.utf8)) }

        fileprivate func contains(_ id: String) -> Bool { branchIDs.contains(Data(id.utf8)) }
    }

    public private(set) var headingID: String?
    public private(set) var projection: Projection?
    public private(set) var query = ""
    public private(set) var collapsedHeadingIDs: Set<String> = []
    public private(set) var scrollAnchorID: String?
    public private(set) var presentationID = UUID()
    public private(set) var focusWasRemoved = false

    public init() {}

    @discardableResult
    public mutating func focus(on id: String, in outline: PinkhaDocumentOutline,
                               query: String, fullOutlineCollapsed: Set<String>,
                               presentedBy token: UUID) -> Bool {
        guard token == presentationID,
              let initial = Projection(outline: outline, headingID: id, query: query, collapsed: []) else { return false }
        headingID = initial.root.id
        self.query = query
        // A new focus starts expanded at its root. The full-outline preferences
        // are only read; subsequent branch disclosure changes never write them.
        collapsedHeadingIDs = Set(fullOutlineCollapsed.filter {
            initial.contains($0) && !$0.utf8.elementsEqual(initial.root.id.utf8)
        })
        scrollAnchorID = nil
        focusWasRemoved = false
        refresh(outline: outline)
        return true
    }

    @discardableResult
    public mutating func moveUp(in outline: PinkhaDocumentOutline,
                                fullOutlineCollapsed: Set<String>, presentedBy token: UUID) -> Bool {
        guard token == presentationID, let projection else { return false }
        guard let parent = projection.breadcrumbs.dropLast().last else {
            return returnToFullOutline(presentedBy: token)
        }
        return focus(on: parent.id, in: outline, query: query,
                     fullOutlineCollapsed: fullOutlineCollapsed, presentedBy: token)
    }

    @discardableResult
    public mutating func returnToFullOutline(presentedBy token: UUID) -> Bool {
        guard token == presentationID else { return false }
        invalidate()
        return true
    }

    @discardableResult
    public mutating func updateQuery(_ value: String, in outline: PinkhaDocumentOutline,
                                     presentedBy token: UUID) -> Bool {
        guard token == presentationID, headingID != nil,
              !query.utf8.elementsEqual(value.utf8) else { return false }
        query = value
        scrollAnchorID = nil
        refresh(outline: outline)
        return true
    }

    @discardableResult
    public mutating func toggle(_ id: String, in outline: PinkhaDocumentOutline,
                                presentedBy token: UUID) -> Bool {
        guard token == presentationID, let projection, !projection.isFiltering,
              let row = projection.rows.first(where: { $0.id.utf8.elementsEqual(id.utf8) }),
              row.hasChildren else { return false }
        if collapsedHeadingIDs.contains(row.id) { collapsedHeadingIDs.remove(row.id) }
        else { collapsedHeadingIDs.insert(row.id) }
        refresh(outline: outline)
        return true
    }

    /// Nil and non-visible IDs are not a scroll position. In particular they
    /// cannot clear a replacement presentation's position during disappearance.
    @discardableResult
    public mutating func rememberScrollAnchor(_ id: String?, presentedBy token: UUID) -> Bool {
        guard token == presentationID, let id, let projection,
              projection.rows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) else { return false }
        scrollAnchorID = id
        return true
    }

    /// Called only from the original sidebar's outline/query/disclosure refresh.
    /// Rename/reparent reads the current original rows; deletion or loss of heading
    /// style retires focus and leaves a visible full-outline fallback notice.
    public mutating func refresh(outline: PinkhaDocumentOutline?) {
        retirePresentation()
        guard let headingID else { projection = nil; return }
        guard let outline,
              let updated = Projection(outline: outline, headingID: headingID,
                                       query: query, collapsed: collapsedHeadingIDs) else {
            self.headingID = nil
            projection = nil
            query = ""
            collapsedHeadingIDs = []
            scrollAnchorID = nil
            focusWasRemoved = true
            return
        }
        projection = updated
        collapsedHeadingIDs = Set(collapsedHeadingIDs.filter { updated.contains($0) })
        if let id = scrollAnchorID,
           !updated.rows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) {
            scrollAnchorID = nil
        }
    }

    public mutating func retirePresentation() { presentationID = UUID() }

    public mutating func invalidate() {
        headingID = nil
        projection = nil
        query = ""
        collapsedHeadingIDs = []
        scrollAnchorID = nil
        focusWasRemoved = false
        retirePresentation()
    }
}
