import Foundation

/// A view projection of the original ordered block IDs. It never owns content.
public struct PinkhaDocumentOutline: Sendable, Equatable {
    public struct Heading: Sendable, Equatable, Identifiable {
        public let id: String
        public let title: String
        public let level: Int
        public init(id: String, title: String, level: Int) {
            self.id = id
            self.title = title
            self.level = level
        }
    }

    public struct Row: Sendable, Equatable, Identifiable {
        public let heading: Heading
        public let parentID: String?
        public let depth: Int
        public let hasChildren: Bool
        public var id: String { heading.id }
    }

    public enum Error: Swift.Error, Sendable, Equatable {
        case invalidHeading, duplicateBlockID
    }

    public let rows: [Row]

    public init(headings: [Heading]) throws {
        var seen = Set<String>()
        var ancestors: [Int] = []
        var parents: [String?] = []
        var depths: [Int] = []
        var parentsWithChildren = Set<String>()
        for (index, heading) in headings.enumerated() {
            guard !heading.id.isEmpty, (1...4).contains(heading.level) else { throw Error.invalidHeading }
            guard seen.insert(heading.id).inserted else { throw Error.duplicateBlockID }
            while let last = ancestors.last, headings[last].level >= heading.level { ancestors.removeLast() }
            let parent = ancestors.last.map { headings[$0].id }
            if let parent { parentsWithChildren.insert(parent) }
            parents.append(parent)
            depths.append(ancestors.count)
            ancestors.append(index)
        }
        rows = headings.enumerated().map { index, heading in
            Row(heading: heading, parentID: parents[index], depth: depths[index],
                hasChildren: parentsWithChildren.contains(heading.id))
        }
    }

    /// Linear even for thousands of headings; skipped levels remain nested correctly.
    public func visibleRows(collapsed: Set<String>) -> [Row] {
        var hiddenAtDepth: Int?
        var result: [Row] = []
        result.reserveCapacity(rows.count)
        for row in rows {
            if let depth = hiddenAtDepth {
                if row.depth > depth { continue }
                hiddenAtDepth = nil
            }
            result.append(row)
            if collapsed.contains(row.id), row.hasChildren { hiddenAtDepth = row.depth }
        }
        return result
    }

    public func activeHeading(firstVisibleBlockID: String, orderedBlockIDs: [String]) -> String? {
        let headingIDs = Set(rows.map(\.id))
        var active: String?
        for blockID in orderedBlockIDs {
            if headingIDs.contains(blockID) { active = blockID }
            if blockID == firstVisibleBlockID { return active }
        }
        return nil
    }
}

public enum PinkhaSidebarPage: String, Sendable, Codable, CaseIterable {
    case library, document
}

public enum PinkhaSidebarDocumentFacet: String, Sendable, Codable, CaseIterable {
    case outline, tasks, attachments
}

/// Presentation preferences only: no manuscript text or document hierarchy.
public struct PinkhaSidebarState: Codable, Sendable, Equatable {
    public var page: PinkhaSidebarPage
    public var documentFacet: PinkhaSidebarDocumentFacet
    public var collapsedHeadingIDs: Set<String>
    public var lastVisitedBlockID: String?
    public var isPresented: Bool
    public var outlineScrollAnchorID: String?

    public init(page: PinkhaSidebarPage = .document, collapsedHeadingIDs: Set<String> = [],
                lastVisitedBlockID: String? = nil, isPresented: Bool = false,
                outlineScrollAnchorID: String? = nil, documentFacet: PinkhaSidebarDocumentFacet = .outline) {
        self.page = page
        self.documentFacet = documentFacet
        self.collapsedHeadingIDs = collapsedHeadingIDs
        self.lastVisitedBlockID = lastVisitedBlockID
        self.isPresented = isPresented
        self.outlineScrollAnchorID = outlineScrollAnchorID
    }

    private enum CodingKeys: String, CodingKey {
        case page, documentFacet, collapsedHeadingIDs, lastVisitedBlockID, isPresented, outlineScrollAnchorID
    }

    /// Preserve preferences already written by the v1 outline-only surface.
    public init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        page = try values.decodeIfPresent(PinkhaSidebarPage.self, forKey: .page) ?? .document
        documentFacet = try values.decodeIfPresent(PinkhaSidebarDocumentFacet.self, forKey: .documentFacet) ?? .outline
        collapsedHeadingIDs = try values.decodeIfPresent(Set<String>.self, forKey: .collapsedHeadingIDs) ?? []
        lastVisitedBlockID = try values.decodeIfPresent(String.self, forKey: .lastVisitedBlockID)
        isPresented = try values.decodeIfPresent(Bool.self, forKey: .isPresented) ?? false
        outlineScrollAnchorID = try values.decodeIfPresent(String.self, forKey: .outlineScrollAnchorID)
    }

    public mutating func reconcile(liveHeadingIDs: Set<String>, liveBlockIDs: Set<String>) {
        collapsedHeadingIDs.formIntersection(liveHeadingIDs)
        if let id = lastVisitedBlockID, !liveBlockIDs.contains(id) { lastVisitedBlockID = nil }
        if let id = outlineScrollAnchorID, !liveHeadingIDs.contains(id) { outlineScrollAnchorID = nil }
    }

    /// Length-prefixed components prevent cross-Space/window key collisions.
    public static func preferenceKey(accountID: String, spaceID: String, objectID: String, windowID: String) -> String {
        "pinkha.authoring.sidebar.v1." + [accountID, spaceID, objectID, windowID]
            .map { "\($0.utf8.count):\($0)" }.joined()
    }
}

public enum PinkhaSidebarLayout {
    /// The native inspector has priority in a narrow scene; the editor keeps room to type.
    public static func showsAlongsideEditor(width: Double, inspectorPresented: Bool) -> Bool {
        width >= (inspectorPresented ? 1_180 : 820)
    }
}
