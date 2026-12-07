import Foundation

/// A temporary decision for ONE original captured move of a heading and its
/// actual native descendants. It supplies no editor, permission, saved ACK or
/// change to heading levels, and never invents a flat following-sibling section.
public enum PinkhaHeadingHierarchyIntent {
    public typealias Node = PinkhaHeadingMoveIntent.Node

    public enum Operation: String, CaseIterable, Sendable, Equatable {
        case nestUnderPreviousHeading, moveOutAfterParent
    }
    public enum Placement: Sendable, Equatable { case lastChild, after }
    public enum Phase: Sendable, Equatable { case pending, consumed, retired }
    public enum Failure: Error, Sendable { case invalidSnapshot, unavailable, changed, retired }

    public struct Snapshot: Sendable, Equatable {
        public let spaceID: String
        public let objectID: String
        public let generation: UUID
        public let headingLevel: Int
        public let operation: Operation
        /// Original root-to-selected path and native preorder subtree only.
        public let path: [Node]
        public let subtree: [Node]
        /// Previous sibling for nesting; the actual parent for moving out.
        public let target: Node
        public let targetHeadingLevel: Int

        public init(spaceID: String, objectID: String, generation: UUID,
                    headingLevel: Int, operation: Operation, path: [Node],
                    subtree: [Node], target: Node, targetHeadingLevel: Int) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.generation = generation
            self.headingLevel = headingLevel
            self.operation = operation
            self.path = path
            self.subtree = subtree
            self.target = target
            self.targetHeadingLevel = targetHeadingLevel
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.generation == rhs.generation
                && lhs.headingLevel == rhs.headingLevel
                && lhs.operation == rhs.operation
                && lhs.path == rhs.path && lhs.subtree == rhs.subtree
                && lhs.target == rhs.target
                && lhs.targetHeadingLevel == rhs.targetHeadingLevel
        }
    }

    public struct Command: Sendable, Equatable {
        public let blockID: String
        public let targetID: String
        public let placement: Placement

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
                && lhs.targetID.utf8.elementsEqual(rhs.targetID.utf8)
                && lhs.placement == rhs.placement
        }
    }

    /// The App retains the same request in the selected-heading review. A
    /// refusal or uncertain completion never re-arms that retained request.
    public struct Request: Sendable {
        public let id: UUID
        public let expected: Snapshot
        /// For the original permission hint only; this value grants no write.
        public let proposedCommand: Command
        public private(set) var phase: Phase = .pending

        public init(expected: Snapshot) throws {
            proposedCommand = try PinkhaHeadingHierarchyIntent.validate(expected)
            self.expected = expected
            id = UUID()
        }

        public mutating func retire() { phase = .retired }

        public mutating func consume(current: Snapshot) throws -> Command {
            guard phase == .pending else { throw Failure.retired }
            phase = .retired
            guard current == expected else { throw Failure.changed }
            phase = .consumed
            return proposedCommand
        }
    }

    private static func validate(_ value: Snapshot) throws -> Command {
        guard !value.spaceID.isEmpty, !value.objectID.isEmpty,
              (1...4).contains(value.headingLevel),
              (1...4).contains(value.targetHeadingLevel),
              (2...100_000).contains(value.path.count),
              (1...100_000).contains(value.subtree.count),
              exact(value.path[0].id, value.objectID),
              let heading = value.path.last, value.subtree[0] == heading else {
            throw Failure.invalidSnapshot
        }

        var ancestors = Set<String>()
        for (index, node) in value.path.enumerated() {
            try validate(node)
            // The original traversal and SwiftUI use String keys. Refuse
            // equivalent-key ambiguity without normalizing stored identity.
            guard ancestors.insert(node.id).inserted,
                  !node.children.contains(where: { ancestors.contains($0) }) else {
                throw Failure.invalidSnapshot
            }
            if index > 0 {
                guard value.path[index - 1].children.contains(where: { exact($0, node.id) }) else {
                    throw Failure.invalidSnapshot
                }
            }
        }

        var pending = [heading.id]
        var visited = Set<String>()
        for node in value.subtree {
            try validate(node)
            guard let next = pending.popLast(), exact(next, node.id),
                  visited.insert(node.id).inserted,
                  exact(node.id, heading.id) || !ancestors.contains(node.id),
                  node.children.count <= 100_000 - visited.count - pending.count else {
                throw Failure.invalidSnapshot
            }
            pending.append(contentsOf: node.children.reversed())
        }
        guard pending.isEmpty else { throw Failure.invalidSnapshot }
        try validate(value.target)

        let parent = value.path[value.path.count - 2]
        guard let selectedIndex = parent.children.firstIndex(where: { exact($0, heading.id) }) else {
            throw Failure.invalidSnapshot
        }
        switch value.operation {
        case .nestUnderPreviousHeading:
            guard selectedIndex > 0 else { throw Failure.unavailable }
            guard exact(parent.children[selectedIndex - 1], value.target.id),
                  !visited.contains(value.target.id), !ancestors.contains(value.target.id),
                  !value.target.children.contains(where: { visited.contains($0) || ancestors.contains($0) }) else {
                throw Failure.invalidSnapshot
            }
            return Command(blockID: heading.id, targetID: value.target.id, placement: .lastChild)
        case .moveOutAfterParent:
            // A root child cannot move outside the native document. The App
            // also proves that this actual parent is an eligible heading.
            guard value.path.count >= 3 else { throw Failure.unavailable }
            guard value.target == parent else { throw Failure.invalidSnapshot }
            let grandparent = value.path[value.path.count - 3]
            guard grandparent.children.contains(where: { exact($0, parent.id) }) else {
                throw Failure.invalidSnapshot
            }
            return Command(blockID: heading.id, targetID: parent.id, placement: .after)
        }
    }

    private static func validate(_ node: Node) throws {
        guard !node.id.isEmpty, !node.nativeValue.isEmpty,
              node.children.count <= 100_000,
              !node.children.contains(where: \.isEmpty),
              !node.children.contains(node.id),
              Set(node.children).count == node.children.count else {
            throw Failure.invalidSnapshot
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}
