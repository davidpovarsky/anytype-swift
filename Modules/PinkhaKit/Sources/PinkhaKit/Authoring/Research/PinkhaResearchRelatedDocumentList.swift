import Foundation
import TorahInspectorCore

/// Transient presentation of already admitted original related-document rows.
/// This value does not read an index, retain an access cache or change targets.
public struct PinkhaResearchRelatedDocumentList: Sendable {
    public enum KindFilter: String, CaseIterable, Hashable, Sendable {
        case all, documents, notes
    }

    public enum TargetFilter: String, CaseIterable, Hashable, Sendable {
        case all, documents, passages
    }

    public enum Ordering: String, CaseIterable, Hashable, Sendable {
        case title, recentlyUpdated
    }

    public let documents: [TorahRelatedDocument]

    public init(documents: [TorahRelatedDocument], kind: KindFilter = .all,
                target: TargetFilter = .all, ordering: Ordering = .title) {
        self.documents = documents.enumerated().filter { entry in
            let document = entry.element
            let matchesKind: Bool
            switch kind {
            case .all: matchesKind = true
            case .documents: matchesKind = document.kind == .document
            case .notes: matchesKind = document.kind == .note
            }
            let matchesTarget: Bool
            switch target {
            case .all: matchesTarget = true
            case .documents: matchesTarget = document.blockID == nil
            case .passages: matchesTarget = document.blockID?.isEmpty == false
            }
            return matchesKind && matchesTarget
        }.sorted { lhs, rhs in
            let a = lhs.element, b = rhs.element
            if ordering == .recentlyUpdated {
                switch (a.updatedAt, b.updatedAt) {
                case let (left?, right?) where left != right: return left > right
                case (_?, nil): return true
                case (nil, _?): return false
                default: break
                }
            }
            // Reuse the board's existing natural title order for defaults and
            // equal/unknown dates. An absent date is never inferred from an ID.
            let comparison = a.title.compare(b.title,
                options: [.caseInsensitive, .diacriticInsensitive, .numeric])
            if comparison != .orderedSame { return comparison == .orderedAscending }
            if !a.id.utf8.elementsEqual(b.id.utf8) {
                return a.id.utf8.lexicographicallyPrecedes(b.id.utf8)
            }
            return lhs.offset < rhs.offset
        }.map(\.element)
    }
}
