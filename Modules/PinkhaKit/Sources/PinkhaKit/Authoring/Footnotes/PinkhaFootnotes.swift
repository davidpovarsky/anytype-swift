import Foundation

/// The field is carried by an ordinary native note-body block. There is no
/// footnote database: text, history and Undo remain owned by the native editor.
public enum PinkhaFootnoteMetadata {
    public static let key = "pinkha.authoring.footnote.v1"

    public static func decode(_ value: String, spaceID: String, objectID: String) throws -> PinkhaSemanticTextAnchor {
        guard let url = URL(string: value) else { throw PinkhaSemanticTextAnchorError.invalidMarker }
        let anchor = try PinkhaSemanticTextAnchor(markerURL: url)
        guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaSemanticTextAnchorError.wrongDocument
        }
        return anchor
    }
}

public struct PinkhaFootnoteProjection: Sendable {
    public struct Entry: Sendable {
        public let number: Int
        public let anchor: PinkhaSemanticTextAnchor
        public let bodyBlocks: [PinkhaAuthoringBlock]
        public let fragments: [PinkhaSemanticTextAnchorResolver.Fragment]
        public var referenceBlockID: String { fragments.last!.blockID }
        public var referenceUTF16Offset: Int { NSMaxRange(fragments.last!.range) }
    }

    public struct Issue: Sendable, Equatable {
        public enum Reason: String, Sendable { case missingAnchor, ambiguousAnchor, emptyNote, nestedFootnote }
        public let anchor: PinkhaSemanticTextAnchor
        public let bodyBlockIDs: [String]
        public let reason: Reason
    }

    public let entries: [Entry]
    public let issues: [Issue]
    /// Includes ordinary descendant blocks of a native note-body block.
    public let bodyBlockIDs: Set<String>

    public init(snapshot: PinkhaDocumentExportSnapshot) throws {
        try Task.checkCancellation()
        let snapshot = try snapshot.validated(requireExportable: false)
        let indexed = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) })
        var bodyOwners: [String: PinkhaSemanticTextAnchor] = [:]
        func include(_ id: String, anchor: PinkhaSemanticTextAnchor) throws {
            // Keep the original depth-first order and active-path cycle check,
            // without copying all ancestors or consuming a stack frame per child.
            var ancestry: Set<String> = []
            var pending: [(id: String, leaving: Bool)] = [(id, false)]
            while let step = pending.popLast() {
                try Task.checkCancellation()
                if step.leaving {
                    ancestry.remove(step.id)
                    continue
                }
                guard !ancestry.contains(step.id), let block = indexed[step.id] else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
                if let explicit = block.footnoteAnchor, explicit != anchor {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
                if let owner = bodyOwners[step.id] {
                    guard owner == anchor else { throw PinkhaDocumentExportError.invalidSnapshot }
                    continue
                }
                bodyOwners[step.id] = anchor
                ancestry.insert(step.id)
                pending.append((step.id, true))
                for child in block.children.reversed() { pending.append((child, false)) }
            }
        }
        for block in snapshot.blocks {
            try Task.checkCancellation()
            if let anchor = block.footnoteAnchor { try include(block.id, anchor: anchor) }
        }
        bodyBlockIDs = Set(bodyOwners.keys)
        let nativeBlocks = snapshot.blocks.filter { bodyOwners[$0.id] == nil }
        let current = nativeBlocks.map { PinkhaSemanticTextAnchorResolver.Block(id: $0.id, content: $0.text) }
        let order = Dictionary(uniqueKeysWithValues: nativeBlocks.enumerated().map { ($1.id, $0) })
        let grouped = Dictionary(grouping: snapshot.blocks.filter { bodyOwners[$0.id] != nil }, by: { bodyOwners[$0.id]! })
        var resolved: [(anchor: PinkhaSemanticTextAnchor, bodies: [PinkhaAuthoringBlock], fragments: [PinkhaSemanticTextAnchorResolver.Fragment])] = []
        var issues: [Issue] = []
        var resolver: PinkhaSemanticTextAnchorResolver.PreparedDocument?
        for (anchor, bodies) in grouped {
            try Task.checkCancellation()
            let reason: Issue.Reason?
            if bodies.allSatisfy({ $0.image == nil && $0.text.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }) {
                reason = .emptyNote
            } else if bodies.contains(where: { block in
                block.text.marks.contains { grouped[$0.anchor] != nil }
            }) {
                reason = .nestedFootnote
            } else {
                let prepared: PinkhaSemanticTextAnchorResolver.PreparedDocument
                if let existing = resolver {
                    prepared = existing
                } else {
                    prepared = try .init(blocks: current, indexing: Set(grouped.keys))
                    resolver = prepared
                }
                switch try prepared.resolve(anchor, spaceID: snapshot.spaceID, objectID: snapshot.objectID) {
                case .resolved(let fragments):
                    resolved.append((anchor, bodies, fragments)); reason = nil
                case .missing: reason = .missingAnchor
                case .ambiguous: reason = .ambiguousAnchor
                }
            }
            if let reason { issues.append(.init(anchor: anchor, bodyBlockIDs: bodies.map(\.id), reason: reason)) }
        }
        resolved.sort {
            let lhs = $0.fragments[0], rhs = $1.fragments[0]
            if order[lhs.blockID] != order[rhs.blockID] { return order[lhs.blockID]! < order[rhs.blockID]! }
            if lhs.range.location != rhs.range.location { return lhs.range.location < rhs.range.location }
            return $0.anchor.id.uuidString < $1.anchor.id.uuidString
        }
        entries = resolved.enumerated().map { .init(number: $0 + 1, anchor: $1.anchor, bodyBlocks: $1.bodies, fragments: $1.fragments) }
        self.issues = issues.sorted { $0.anchor.id.uuidString < $1.anchor.id.uuidString }
    }
}
