import Foundation

/// A temporary consumer of the ORIGINAL footnote projection. It owns neither
/// anchors nor document storage. Every displayed body and fragment is retained
/// exactly as supplied by the original projection.
public struct PinkhaFootnoteNavigator: Sendable {
    public struct Scope: Sendable, Equatable {
        public let spaceID: String
        public let objectID: String

        public init(spaceID: String, objectID: String) {
            self.spaceID = spaceID
            self.objectID = objectID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
        }
    }

    public enum Status: String, CaseIterable, Sendable, Equatable {
        case all, resolved, issues
    }

    public enum Direction: Sendable, Equatable { case previous, next }
    public enum Destination: Sendable, Equatable { case body, reference }
    public enum Failure: Error, Sendable, Equatable {
        case wrongDocument, missingRow, hiddenRow, changedSource, missingBody, unresolvedReference
    }

    public struct Row: Identifiable, Sendable {
        public var id: PinkhaSemanticTextAnchor { anchor }
        public let anchor: PinkhaSemanticTextAnchor
        public let number: Int?
        public let issue: PinkhaFootnoteProjection.Issue.Reason?
        public let bodyBlocks: [PinkhaAuthoringBlock]
        public let fragments: [PinkhaSemanticTextAnchorResolver.Fragment]
        public let referenceBlocks: [PinkhaAuthoringBlock]
        public let bodyText: String
        public let referenceText: String
        /// Only blocks with their own matching original marker are valid body
        /// destinations. An unmarked descendant cannot impersonate the note root.
        public let bodyTargets: [String]
        fileprivate let searchText: String
    }

    /// A full, transient source witness for one explicitly selected action.
    /// There is no persisted offset, synthesized anchor or ordinal lookup.
    public struct Request: Sendable, Equatable {
        public let id: UUID
        public let snapshotID: UUID
        public let scope: Scope
        public let anchor: PinkhaSemanticTextAnchor
        public let bodyBlockID: String
        public let destination: Destination
        fileprivate let source: Source

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id == rhs.id && lhs.snapshotID == rhs.snapshotID && lhs.scope == rhs.scope
                && lhs.anchor == rhs.anchor && lhs.bodyBlockID.utf8.elementsEqual(rhs.bodyBlockID.utf8)
                && lhs.destination == rhs.destination && lhs.source == rhs.source
        }
    }

    public struct Selection: Sendable {
        public private(set) var anchor: PinkhaSemanticTextAnchor?

        public init(anchor: PinkhaSemanticTextAnchor? = nil) { self.anchor = anchor }

        @discardableResult
        public mutating func select(_ anchor: PinkhaSemanticTextAnchor?, in visible: [Row]) -> Bool {
            guard anchor == nil || visible.contains(where: { $0.anchor == anchor }) else { return false }
            self.anchor = anchor
            return true
        }

        /// Removing or filtering out the old anchor clears selection. A row at
        /// its former index does not silently become the selected note.
        public mutating func reconcile(in visible: [Row]) {
            if let anchor, !visible.contains(where: { $0.anchor == anchor }) { self.anchor = nil }
        }

        @discardableResult
        public mutating func move(_ direction: Direction, in visible: [Row]) -> Bool {
            guard !visible.isEmpty else { return false }
            guard let anchor, let index = visible.firstIndex(where: { $0.anchor == anchor }) else {
                self.anchor = direction == .next ? visible.first?.anchor : visible.last?.anchor
                return true
            }
            let target = direction == .next ? index + 1 : index - 1
            guard visible.indices.contains(target) else { return false }
            self.anchor = visible[target].anchor
            return true
        }

        public func position(in visible: [Row]) -> Int? {
            guard let anchor, let index = visible.firstIndex(where: { $0.anchor == anchor }) else { return nil }
            return index + 1
        }

        public func canMove(_ direction: Direction, in visible: [Row]) -> Bool {
            guard !visible.isEmpty else { return false }
            guard let anchor, let index = visible.firstIndex(where: { $0.anchor == anchor }) else { return true }
            return direction == .next ? index + 1 < visible.count : index > 0
        }
    }

    public let id: UUID
    public let scope: Scope
    public let rows: [Row]
    public let resolvedCount: Int
    public let issueCount: Int
    public let bodyBlockIDs: Set<String>
    private let source: Source

    public init(snapshot: PinkhaDocumentExportSnapshot, id: UUID = UUID()) throws {
        // The producer remains the sole authority for numbering, resolution,
        // nested/empty/orphaned notes and invalid native ownership/structure.
        let projected = try PinkhaFootnoteProjection(snapshot: snapshot)
        self.id = id
        scope = .init(spaceID: snapshot.spaceID, objectID: snapshot.objectID)
        bodyBlockIDs = projected.bodyBlockIDs
        resolvedCount = projected.entries.count
        issueCount = projected.issues.count
        source = try Source(snapshot)
        let blocks = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { (Data($0.id.utf8), $0) })

        func exactBlocks(_ ids: [String]) throws -> [PinkhaAuthoringBlock] {
            try ids.map {
                try Task.checkCancellation()
                guard let block = blocks[Data($0.utf8)] else { throw Failure.changedSource }
                return block
            }
        }

        func row(anchor: PinkhaSemanticTextAnchor, number: Int?,
                 issue: PinkhaFootnoteProjection.Issue.Reason?,
                 bodies: [PinkhaAuthoringBlock],
                 fragments: [PinkhaSemanticTextAnchorResolver.Fragment]) throws -> Row {
            try Task.checkCancellation()
            let references = try exactBlocks(fragments.map(\.blockID))
            let bodyText = bodies.map(\.text.text).joined(separator: "\n")
            // Use the original resolver's exact fragments, including a split
            // anchor. No text search or duplicate marker interpretation occurs.
            let referenceText = fragments.map(\.text).joined(separator: "\n")
            let targets = bodies.filter { $0.footnoteAnchor == anchor }.map(\.id)
            return .init(anchor: anchor, number: number, issue: issue,
                bodyBlocks: bodies, fragments: fragments, referenceBlocks: references,
                bodyText: bodyText, referenceText: referenceText, bodyTargets: targets,
                searchText: [number.map(String.init) ?? "", referenceText, bodyText].joined(separator: "\n"))
        }

        var values: [Row] = []
        values.reserveCapacity(projected.entries.count + projected.issues.count)
        for entry in projected.entries {
            values.append(try row(anchor: entry.anchor, number: entry.number, issue: nil,
                                  bodies: entry.bodyBlocks, fragments: entry.fragments))
        }
        for issue in projected.issues {
            values.append(try row(anchor: issue.anchor, number: nil, issue: issue.reason,
                                  bodies: exactBlocks(issue.bodyBlockIDs), fragments: []))
        }
        rows = values
    }

    public func row(for anchor: PinkhaSemanticTextAnchor) -> Row? {
        rows.first { $0.anchor == anchor }
    }

    public func filteredRows(query: String, status: Status = .all, locale: Locale = .current) -> [Row] {
        let query = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return rows.filter { row in
            switch status {
            case .all: break
            case .resolved: guard row.issue == nil else { return false }
            case .issues: guard row.issue != nil else { return false }
            }
            return query.isEmpty || row.searchText.range(of: query,
                options: [.caseInsensitive, .diacriticInsensitive], locale: locale) != nil
        }
    }

    public func request(anchor: PinkhaSemanticTextAnchor, destination: Destination,
                        bodyBlockID: String? = nil, query: String = "",
                        status: Status = .all, locale: Locale = .current,
                        id: UUID = UUID()) throws -> Request {
        guard let row = row(for: anchor) else { throw Failure.missingRow }
        guard filteredRows(query: query, status: status, locale: locale)
            .contains(where: { $0.anchor == anchor }) else { throw Failure.hiddenRow }
        guard let target = bodyBlockID ?? row.bodyTargets.first,
              row.bodyTargets.contains(where: { $0.utf8.elementsEqual(target.utf8) }) else {
            throw Failure.missingBody
        }
        if case .reference = destination {
            guard row.issue == nil, !row.fragments.isEmpty else { throw Failure.unresolvedReference }
        }
        return .init(id: id, snapshotID: self.id, scope: scope, anchor: anchor,
                     bodyBlockID: target, destination: destination, source: source)
    }

    /// Called against a NEW original snapshot immediately before native
    /// handoff. A matching UUID or equal-looking text is not sufficient.
    @discardableResult
    public func validate(_ request: Request) throws -> Row {
        try Task.checkCancellation()
        guard scope == request.scope, request.anchor.belongsTo(spaceID: scope.spaceID, objectID: scope.objectID) else {
            throw Failure.wrongDocument
        }
        guard source == request.source else { throw Failure.changedSource }
        guard let row = row(for: request.anchor) else { throw Failure.missingRow }
        guard row.bodyTargets.contains(where: { $0.utf8.elementsEqual(request.bodyBlockID.utf8) }) else {
            throw Failure.missingBody
        }
        if case .reference = request.destination {
            guard row.issue == nil, !row.fragments.isEmpty else { throw Failure.unresolvedReference }
        }
        return row
    }

    // These witnesses are transient values, created once per original
    // projection. They retain bytes and all original block metadata; they are
    // never a cache/store and are not recomputed while SwiftUI renders a row.
    fileprivate struct Source: Sendable, Equatable {
        let title: Data
        let locale: Data
        let citationStyle: TorahReferenceFormatStyle
        let restrictions: [Data]
        let blocks: [Block]

        init(_ snapshot: PinkhaDocumentExportSnapshot) throws {
            title = Data(snapshot.title.utf8)
            locale = Data(snapshot.localeIdentifier.utf8)
            citationStyle = snapshot.citationStyle
            restrictions = snapshot.exportRestrictions.map { Data($0.utf8) }
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            blocks = try snapshot.blocks.map { try Block($0, encoder: encoder) }
        }
    }

    fileprivate struct Block: Sendable, Equatable {
        let id: Data
        let text: PinkhaSemanticText
        let style: PinkhaAuthoringBlockStyle
        let spans: [PinkhaAuthoringSpan]
        let links: [Data?]
        let children: [Data]
        let direction: PinkhaAuthoringDirection
        let alignment: PinkhaAuthoringAlignment
        let level: Int
        let points: Double
        let anchor: PinkhaSemanticTextAnchor?
        let citations: Data
        let table: PinkhaAuthoringTable?
        let tableIDs: [Data?]
        let image: PinkhaAuthoringImage?
        let imageIdentity: [Data]
        let color: PinkhaAuthoringTextColor?
        let callout: PinkhaAuthoringCallout?
        let calloutIdentity: Data?

        init(_ block: PinkhaAuthoringBlock, encoder: JSONEncoder) throws {
            try Task.checkCancellation()
            id = Data(block.id.utf8); text = block.text; style = block.style
            spans = block.inlineStyles
            links = block.inlineStyles.map { $0.link.map { Data($0.absoluteString.utf8) } }
            children = block.children.map { Data($0.utf8) }
            direction = block.direction; alignment = block.alignment
            level = block.indentationLevel; points = block.indentationPoints
            anchor = block.footnoteAnchor
            citations = try encoder.encode(block.citations)
            table = block.table
            tableIDs = (block.table?.columnIDs.map { Optional(Data($0.utf8)) } ?? [])
                + (block.table?.rows.flatMap { row in
                    [Optional(Data(row.id.utf8))] + row.cellBlockIDs.map { $0.map { Data($0.utf8) } }
                } ?? [])
            image = block.image
            imageIdentity = block.image.map { [Data($0.nativeObjectID.utf8), Data($0.fileName.utf8)] } ?? []
            color = block.textColor; callout = block.callout
            switch block.callout?.icon {
            case .some(.emoji(let value)), .some(.imageID(let value)): calloutIdentity = Data(value.utf8)
            case .none: calloutIdentity = nil
            }
        }
    }
}
