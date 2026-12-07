import Foundation

/// An ephemeral view of the original outgoing links loaded in one document.
/// This type owns no document, index, target lookup or navigation authority.
public enum PinkhaDocumentLinkOccurrences {
    public enum Failure: Error, Equatable {
        case invalidScope, ambiguousOccurrence, invalidOccurrence, stale, unavailable
    }

    public enum TargetState: Equatable, Sendable {
        case empty, unavailable, available, archived, deleted
    }

    /// The native consumer additionally retains and validates its original
    /// Context, including the actual document, account, window and write owner.
    public struct Context: Equatable, Sendable {
        public let accountID: String
        public let spaceID: String
        public let objectID: String
        public let windowID: String
        public let sessionID: UUID
        public let generation: UUID

        public init(accountID: String, spaceID: String, objectID: String,
                    windowID: String, sessionID: UUID, generation: UUID) {
            self.accountID = accountID; self.spaceID = spaceID; self.objectID = objectID
            self.windowID = windowID; self.sessionID = sessionID; self.generation = generation
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.accountID.utf8.elementsEqual(rhs.accountID.utf8)
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.windowID.utf8.elementsEqual(rhs.windowID.utf8)
                && lhs.sessionID == rhs.sessionID && lhs.generation == rhs.generation
        }
    }

    public struct Occurrence: Identifiable, Equatable, Sendable {
        public let id: String
        public let targetObjectID: String
        public let title: String?
        public let targetState: TargetState

        public init(id: String, targetObjectID: String, title: String?, targetState: TargetState) {
            self.id = id; self.targetObjectID = targetObjectID
            self.title = title; self.targetState = targetState
        }

        public var canOpenTarget: Bool {
            !targetObjectID.isEmpty && (targetState == .available || targetState == .archived)
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id.utf8.elementsEqual(rhs.id.utf8)
                && lhs.targetObjectID.utf8.elementsEqual(rhs.targetObjectID.utf8)
                && lhs.title.map { Data($0.utf8) } == rhs.title.map { Data($0.utf8) }
                && lhs.targetState == rhs.targetState
        }
    }

    public struct Input: Equatable, Sendable {
        public let context: Context
        public let occurrences: [Occurrence]

        public init(context: Context, occurrences: [Occurrence]) {
            self.context = context; self.occurrences = occurrences
        }
    }

    public struct Group: Identifiable, Equatable, Sendable {
        /// First-appearance order in this immutable projection, never a title.
        public let id: Int
        public let occurrences: [Occurrence]
        public var targetObjectID: String { occurrences[0].targetObjectID }
    }

    public struct Projection: Equatable, Sendable {
        public let input: Input
        public let groups: [Group]

        public init(input: Input) throws {
            let context = input.context
            guard !context.accountID.isEmpty, !context.spaceID.isEmpty,
                  !context.objectID.isEmpty, !context.windowID.isEmpty else {
                throw Failure.invalidScope
            }
            var blockIDs = Set<String>()
            var targetGroups: [Data: Int] = [:]
            var rows: [[Occurrence]] = []
            for occurrence in input.occurrences {
                // Original SwiftUI/native row identity must be unambiguous,
                // including two canonically equivalent but byte-distinct IDs.
                guard !occurrence.id.isEmpty, blockIDs.insert(occurrence.id).inserted else {
                    throw Failure.ambiguousOccurrence
                }
                guard occurrence.targetObjectID.isEmpty == (occurrence.targetState == .empty) else {
                    throw Failure.invalidOccurrence
                }
                if occurrence.targetObjectID.isEmpty {
                    // An empty target has no qualified destination identity.
                    rows.append([occurrence])
                } else {
                    let key = Data(occurrence.targetObjectID.utf8)
                    if let group = targetGroups[key] {
                        rows[group].append(occurrence)
                    } else {
                        targetGroups[key] = rows.count
                        rows.append([occurrence])
                    }
                }
            }
            self.input = input
            groups = rows.enumerated().map { Group(id: $0.offset, occurrences: $0.element) }
        }
    }

    public enum ActionKind: Equatable, Sendable {
        case group(Int), occurrence(Int), previous, next, destinations, reveal, open
    }

    /// A retained button's exact presentation revision. Only Review issues it.
    public struct Action: Equatable, Sendable {
        public let kind: ActionKind
        fileprivate let reviewID: UUID
        fileprivate let revision: UUID
    }

    public enum Effect: Equatable, Sendable {
        case selectionChanged
        case reveal(Occurrence)
        case open(Occurrence)
    }

    /// The consumer retains one mutable value. Copies are display snapshots,
    /// not a cross-process or global registry of consumed actions.
    public struct Review: Sendable {
        public let id: UUID
        public let projection: Projection
        public private(set) var selectedGroupIndex: Int?
        public private(set) var selectedOccurrenceIndex: Int?
        public private(set) var isRetired = false
        private var revision = UUID()

        public init(projection: Projection) {
            id = UUID(); self.projection = projection
        }

        public var selectedGroup: Group? {
            guard let index = selectedGroupIndex else { return nil }
            return projection.groups[index]
        }

        public var selectedOccurrence: Occurrence? {
            guard let group = selectedGroup, let index = selectedOccurrenceIndex else { return nil }
            return group.occurrences[index]
        }

        public func isCurrent(_ action: Action) -> Bool {
            !isRetired && action.reviewID == id && action.revision == revision
        }

        public func action(_ kind: ActionKind) -> Action? {
            guard !isRetired else { return nil }
            let allowed: Bool
            switch kind {
            case .group(let index):
                allowed = projection.groups.indices.contains(index)
            case .occurrence(let index):
                allowed = selectedGroup?.occurrences.indices.contains(index) == true
            case .previous:
                allowed = selectedOccurrenceIndex.map { $0 > 0 } ?? false
            case .next:
                if let group = selectedGroup, let index = selectedOccurrenceIndex {
                    allowed = index + 1 < group.occurrences.count
                } else { allowed = false }
            case .destinations:
                allowed = selectedGroupIndex != nil
            case .reveal:
                allowed = selectedOccurrence != nil
            case .open:
                allowed = selectedOccurrence?.canOpenTarget == true
            }
            guard allowed else { return nil }
            return Action(kind: kind, reviewID: id, revision: revision)
        }

        public mutating func retire() {
            isRetired = true; revision = UUID()
        }

        /// Consume before the synchronous original-context/full-input read.
        /// A failed read retires the review; a stale callback from another
        /// revision cannot retire or alter its replacement.
        public mutating func perform(_ action: Action, current: () throws -> Input) throws -> Effect {
            guard isCurrent(action) else { throw Failure.stale }
            revision = UUID()
            do {
                guard try current() == projection.input else { throw Failure.stale }
                switch action.kind {
                case .group(let index):
                    guard projection.groups.indices.contains(index) else { throw Failure.unavailable }
                    selectedGroupIndex = index; selectedOccurrenceIndex = 0
                    return .selectionChanged
                case .occurrence(let index):
                    guard selectedGroup?.occurrences.indices.contains(index) == true else {
                        throw Failure.unavailable
                    }
                    selectedOccurrenceIndex = index
                    return .selectionChanged
                case .previous:
                    guard let index = selectedOccurrenceIndex, index > 0 else { throw Failure.unavailable }
                    selectedOccurrenceIndex = index - 1
                    return .selectionChanged
                case .next:
                    guard let group = selectedGroup, let index = selectedOccurrenceIndex,
                          index + 1 < group.occurrences.count else { throw Failure.unavailable }
                    selectedOccurrenceIndex = index + 1
                    return .selectionChanged
                case .destinations:
                    selectedGroupIndex = nil; selectedOccurrenceIndex = nil
                    return .selectionChanged
                case .reveal:
                    guard let occurrence = selectedOccurrence else { throw Failure.unavailable }
                    return .reveal(occurrence)
                case .open:
                    guard let occurrence = selectedOccurrence, occurrence.canOpenTarget else {
                        throw Failure.unavailable
                    }
                    return .open(occurrence)
                }
            } catch {
                retire()
                throw error
            }
        }
    }
}
