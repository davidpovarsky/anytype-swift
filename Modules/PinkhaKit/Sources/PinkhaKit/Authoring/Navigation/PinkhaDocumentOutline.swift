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
        // Preferences can retain a retired, canonically equivalent spelling.
        // Only the stored bytes may collapse a current native heading.
        let collapsedIDs = Set(collapsed.map { Data($0.utf8) })
        var hiddenAtDepth: Int?
        var result: [Row] = []
        result.reserveCapacity(rows.count)
        for row in rows {
            if let depth = hiddenAtDepth {
                if row.depth > depth { continue }
                hiddenAtDepth = nil
            }
            result.append(row)
            if collapsedIDs.contains(Data(row.id.utf8)), row.hasChildren { hiddenAtDepth = row.depth }
        }
        return result
    }

    public func activeHeading(firstVisibleBlockID: String, orderedBlockIDs: [String]) -> String? {
        let headingIDs = Set(rows.map { Data($0.id.utf8) })
        let firstVisibleID = Data(firstVisibleBlockID.utf8)
        var active: String?
        for blockID in orderedBlockIDs {
            let identity = Data(blockID.utf8)
            if headingIDs.contains(identity) { active = blockID }
            if identity == firstVisibleID { return active }
        }
        return nil
    }
}

public enum PinkhaSidebarPage: String, Sendable, Codable, CaseIterable {
    case library, document
}

public enum PinkhaSidebarDocumentFacet: String, Sendable, Codable, CaseIterable {
    case outline, tasks, attachments, links, search, sources
}

/// Presentation preferences only: no manuscript text or document hierarchy.
public struct PinkhaSidebarState: Codable, Sendable, Equatable {
    public var page: PinkhaSidebarPage
    public var documentFacet: PinkhaSidebarDocumentFacet
    public var collapsedHeadingIDs: Set<String>
    public var lastVisitedBlockID: String?
    public var isPresented: Bool
    public var outlineScrollAnchorID: String?
    public var taskScrollAnchorID: String?
    public var attachmentScrollAnchorID: String?
    public var linkScrollAnchorID: String?

    public init(page: PinkhaSidebarPage = .document, collapsedHeadingIDs: Set<String> = [],
                lastVisitedBlockID: String? = nil, isPresented: Bool = false,
                outlineScrollAnchorID: String? = nil, documentFacet: PinkhaSidebarDocumentFacet = .outline,
                taskScrollAnchorID: String? = nil, attachmentScrollAnchorID: String? = nil,
                linkScrollAnchorID: String? = nil) {
        self.page = page
        self.documentFacet = documentFacet
        self.collapsedHeadingIDs = collapsedHeadingIDs
        self.lastVisitedBlockID = lastVisitedBlockID
        self.isPresented = isPresented
        self.outlineScrollAnchorID = outlineScrollAnchorID
        self.taskScrollAnchorID = taskScrollAnchorID
        self.attachmentScrollAnchorID = attachmentScrollAnchorID
        self.linkScrollAnchorID = linkScrollAnchorID
    }

    private enum CodingKeys: String, CodingKey {
        case page, documentFacet, collapsedHeadingIDs, lastVisitedBlockID, isPresented, outlineScrollAnchorID
        case taskScrollAnchorID, attachmentScrollAnchorID, linkScrollAnchorID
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
        taskScrollAnchorID = try values.decodeIfPresent(String.self, forKey: .taskScrollAnchorID)
        attachmentScrollAnchorID = try values.decodeIfPresent(String.self, forKey: .attachmentScrollAnchorID)
        linkScrollAnchorID = try values.decodeIfPresent(String.self, forKey: .linkScrollAnchorID)
    }

    public mutating func reconcile(liveHeadingIDs: Set<String>, liveBlockIDs: Set<String>,
                                   liveTaskIDs: Set<String> = [], liveAttachmentIDs: Set<String> = [],
                                   liveLinkIDs: Set<String> = []) {
        collapsedHeadingIDs = collapsedHeadingIDs.filter { Self.containsExactID($0, in: liveHeadingIDs) }
        if let id = lastVisitedBlockID, !Self.containsExactID(id, in: liveBlockIDs) { lastVisitedBlockID = nil }
        if let id = outlineScrollAnchorID, !Self.containsExactID(id, in: liveHeadingIDs) { outlineScrollAnchorID = nil }
        if let id = taskScrollAnchorID, !Self.containsExactID(id, in: liveTaskIDs) { taskScrollAnchorID = nil }
        if let id = attachmentScrollAnchorID, !Self.containsExactID(id, in: liveAttachmentIDs) { attachmentScrollAnchorID = nil }
        if let id = linkScrollAnchorID, !Self.containsExactID(id, in: liveLinkIDs) { linkScrollAnchorID = nil }
    }

    /// A disappearing lazy scroll view may report nil. Keep its last live anchor;
    /// reconciliation owns removal when the native block disappears or changes kind.
    public mutating func rememberFacetScrollAnchor(_ id: String?, facet: PinkhaSidebarDocumentFacet,
                                                   liveBlockIDs: Set<String>) {
        guard let id, Self.containsExactID(id, in: liveBlockIDs) else { return }
        switch facet {
        case .outline, .search, .sources: return
        case .tasks: taskScrollAnchorID = id
        case .attachments: attachmentScrollAnchorID = id
        case .links: linkScrollAnchorID = id
        }
    }

    private static func containsExactID(_ id: String, in ids: Set<String>) -> Bool {
        guard let index = ids.firstIndex(of: id) else { return false }
        return ids[index].utf8.elementsEqual(id.utf8)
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
