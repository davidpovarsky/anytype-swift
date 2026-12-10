import Foundation

/// A transient display of a logical outline section. It owns no native hierarchy,
/// offsets, write permission, acknowledgement or navigation authority.
public struct PinkhaDocumentSectionContents: Sendable {
    public enum InvalidInput: Error, Equatable {
        case nativeIdentities
        case outlineOrder
        case facetIdentities
    }

    /// One complete original traversal and its three original facet projections.
    /// The indexes are built once when the sidebar accepts a native rebuild.
    public struct Input: Sendable {
        public let outline: PinkhaDocumentOutline
        public let orderedBlockIDs: [String]
        public let taskIDs: [String]
        public let attachmentIDs: [String]
        public let linkIDs: [String]
        fileprivate let positions: [Data: Int]
        fileprivate let headingPositions: [Data: Int]

        public init(outline: PinkhaDocumentOutline, orderedBlockIDs: [String],
                    taskIDs: [String], attachmentIDs: [String], linkIDs: [String]) throws {
            // Do not admit canonically equivalent duplicate native keys that the
            // original String-keyed container itself cannot distinguish.
            guard orderedBlockIDs.allSatisfy({ !$0.isEmpty }),
                  Set(orderedBlockIDs).count == orderedBlockIDs.count else {
                throw InvalidInput.nativeIdentities
            }
            var positions: [Data: Int] = [:]
            positions.reserveCapacity(orderedBlockIDs.count)
            for (offset, id) in orderedBlockIDs.enumerated() {
                positions[Data(id.utf8)] = offset
            }
            var headingPositions: [Data: Int] = [:]
            var previousHeading = -1
            for (offset, row) in outline.rows.enumerated() {
                guard let position = positions[Data(row.id.utf8)], position > previousHeading else {
                    throw InvalidInput.outlineOrder
                }
                headingPositions[Data(row.id.utf8)] = offset
                previousHeading = position
            }
            var facetIdentities = Set<Data>()
            for ids in [taskIDs, attachmentIDs, linkIDs] {
                var previous = -1
                for id in ids {
                    let key = Data(id.utf8)
                    guard let position = positions[key], position > previous,
                          facetIdentities.insert(key).inserted else {
                        throw InvalidInput.facetIdentities
                    }
                    previous = position
                }
            }
            self.outline = outline
            self.orderedBlockIDs = orderedBlockIDs
            self.taskIDs = taskIDs
            self.attachmentIDs = attachmentIDs
            self.linkIDs = linkIDs
            self.positions = positions
            self.headingPositions = headingPositions
        }
    }

    public struct Projection: Sendable {
        public let root: PinkhaDocumentOutline.Row
        public let breadcrumbs: [PinkhaDocumentOutline.Row]
        public let orderedBlockIDs: [String]
        public let taskIDs: [String]
        public let attachmentIDs: [String]
        public let linkIDs: [String]
        private let taskKeys: Set<Data>
        private let attachmentKeys: Set<Data>
        private let linkKeys: Set<Data>

        fileprivate init?(input: Input, headingID: String) {
            guard let startRow = input.headingPositions[Data(headingID.utf8)],
                  let start = input.positions[Data(headingID.utf8)] else { return nil }
            let root = input.outline.rows[startRow]
            self.root = root
            var nextRow = startRow + 1
            while nextRow < input.outline.rows.count,
                  input.outline.rows[nextRow].depth > root.depth { nextRow += 1 }
            let end: Int
            if nextRow < input.outline.rows.count {
                guard let position = input.positions[Data(input.outline.rows[nextRow].id.utf8)] else { return nil }
                end = position
            } else { end = input.orderedBlockIDs.count }
            guard start < end else { return nil }
            orderedBlockIDs = Array(input.orderedBlockIDs[start..<end])
            let members = Set(orderedBlockIDs.map { Data($0.utf8) })
            taskIDs = input.taskIDs.filter { members.contains(Data($0.utf8)) }
            attachmentIDs = input.attachmentIDs.filter { members.contains(Data($0.utf8)) }
            linkIDs = input.linkIDs.filter { members.contains(Data($0.utf8)) }
            taskKeys = Set(taskIDs.map { Data($0.utf8) })
            attachmentKeys = Set(attachmentIDs.map { Data($0.utf8) })
            linkKeys = Set(linkIDs.map { Data($0.utf8) })

            var ancestors: [PinkhaDocumentOutline.Row] = []
            for row in input.outline.rows[...startRow] {
                while let last = ancestors.last, last.depth >= row.depth { ancestors.removeLast() }
                ancestors.append(row)
            }
            breadcrumbs = ancestors
        }

        public func contains(_ id: String, facet: PinkhaSidebarDocumentFacet) -> Bool {
            let key = Data(id.utf8)
            switch facet {
            case .tasks: return taskKeys.contains(key)
            case .attachments: return attachmentKeys.contains(key)
            case .links: return linkKeys.contains(key)
            case .outline, .search, .sources: return false
            }
        }
    }

    public private(set) var headingID: String?
    public private(set) var projection: Projection?
    public private(set) var presentationID = UUID()
    public private(set) var scopeWasRemoved = false
    private var scrollAnchors: [String: String] = [:]

    public init() {}

    @discardableResult
    public mutating func begin(on headingID: String, input: Input, presentedBy token: UUID) -> Bool {
        guard token == presentationID,
              let projection = Projection(input: input, headingID: headingID) else { return false }
        self.headingID = projection.root.id
        self.projection = projection
        scopeWasRemoved = false
        scrollAnchors = [:]
        retirePresentation()
        return true
    }

    /// Called for every complete native rebuild, even when headings are unchanged.
    /// A removed/demoted heading or invalid traversal falls back visibly to the
    /// original whole-document lists. A close/account retirement uses invalidate.
    public mutating func refresh(input: Input?) {
        retirePresentation()
        guard let headingID else { projection = nil; return }
        guard let input, let updated = Projection(input: input, headingID: headingID) else {
            self.headingID = nil
            projection = nil
            scrollAnchors = [:]
            scopeWasRemoved = true
            return
        }
        projection = updated
        for facet in [PinkhaSidebarDocumentFacet.tasks, .attachments, .links] {
            if let id = scrollAnchors[facet.rawValue], !updated.contains(id, facet: facet) {
                scrollAnchors[facet.rawValue] = nil
            }
        }
    }

    public func scrollAnchor(for facet: PinkhaSidebarDocumentFacet) -> String? {
        scrollAnchors[facet.rawValue]
    }

    @discardableResult
    public mutating func rememberScrollAnchor(_ id: String?, facet: PinkhaSidebarDocumentFacet,
                                              presentedBy token: UUID) -> Bool {
        guard token == presentationID, let id, let projection,
              projection.contains(id, facet: facet) else { return false }
        scrollAnchors[facet.rawValue] = id
        return true
    }

    @discardableResult
    public mutating func returnToFullDocument(presentedBy token: UUID) -> Bool {
        guard token == presentationID else { return false }
        invalidate()
        return true
    }

    public mutating func retirePresentation() { presentationID = UUID() }

    public mutating func invalidate() {
        headingID = nil
        projection = nil
        scopeWasRemoved = false
        scrollAnchors = [:]
        retirePresentation()
    }
}
