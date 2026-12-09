import Foundation

/// A temporary, one-use witness for the original native move of a heading and
/// its actual descendants to an explicitly selected heading in the same document.
/// This value supplies neither a writer nor permission, saved acknowledgement or Undo.
public enum PinkhaHeadingDestinationIntent {
    public typealias Node = PinkhaHeadingMoveIntent.Node

    public enum Placement: String, CaseIterable, Sendable, Equatable {
        case before, after, lastChild
    }
    public enum Phase: Sendable, Equatable { case pending, consumed, retired }
    public enum Failure: Error, Sendable, Equatable {
        case invalidSnapshot, noChange, changed, retired
    }

    public struct Snapshot: Sendable, Equatable {
        public let spaceID: String
        public let objectID: String
        public let generation: UUID
        public let headingLevel: Int
        public let targetHeadingLevel: Int
        public let placement: Placement
        /// Original root-to-selected path and complete native preorder subtree.
        public let path: [Node]
        public let subtree: [Node]
        /// Original root-to-target path, including its actual sibling order.
        public let targetPath: [Node]

        public init(spaceID: String, objectID: String, generation: UUID,
                    headingLevel: Int, targetHeadingLevel: Int, placement: Placement,
                    path: [Node], subtree: [Node], targetPath: [Node]) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.generation = generation
            self.headingLevel = headingLevel
            self.targetHeadingLevel = targetHeadingLevel
            self.placement = placement
            self.path = path
            self.subtree = subtree
            self.targetPath = targetPath
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            PinkhaHeadingDestinationIntent.exact(lhs.spaceID, rhs.spaceID) && PinkhaHeadingDestinationIntent.exact(lhs.objectID, rhs.objectID)
                && lhs.generation == rhs.generation
                && lhs.headingLevel == rhs.headingLevel
                && lhs.targetHeadingLevel == rhs.targetHeadingLevel
                && lhs.placement == rhs.placement
                && lhs.path == rhs.path && lhs.subtree == rhs.subtree
                && lhs.targetPath == rhs.targetPath
        }
    }

    public struct Command: Sendable, Equatable {
        public let blockID: String
        public let targetID: String
        public let placement: Placement

        public static func == (lhs: Self, rhs: Self) -> Bool {
            PinkhaHeadingDestinationIntent.exact(lhs.blockID, rhs.blockID) && PinkhaHeadingDestinationIntent.exact(lhs.targetID, rhs.targetID)
                && lhs.placement == rhs.placement
        }
    }

    public struct Request: Sendable {
        public let id: UUID
        public let expected: Snapshot
        /// Only a hint for the original permission check; not write authority.
        public let proposedCommand: Command
        public private(set) var phase: Phase = .pending

        public init(expected: Snapshot) throws {
            proposedCommand = try PinkhaHeadingDestinationIntent.validate(expected)
            self.expected = expected
            id = UUID()
        }

        public mutating func retire() { phase = .retired }

        public mutating func consume(current: Snapshot) throws -> Command {
            guard phase == .pending else { throw Failure.retired }
            // A failed comparison permanently consumes the same retained attempt.
            phase = .retired
            guard current == expected else { throw Failure.changed }
            phase = .consumed
            return proposedCommand
        }
    }

    private static let limit = 100_000

    private static func validate(_ value: Snapshot) throws -> Command {
        guard !value.spaceID.isEmpty, !value.objectID.isEmpty,
              (1...4).contains(value.headingLevel),
              (1...4).contains(value.targetHeadingLevel),
              (2...PinkhaHeadingDestinationIntent.limit).contains(value.path.count),
              (2...PinkhaHeadingDestinationIntent.limit).contains(value.targetPath.count),
              (1...PinkhaHeadingDestinationIntent.limit).contains(value.subtree.count),
              let selected = value.path.last, value.subtree[0] == selected,
              let target = value.targetPath.last else {
            throw Failure.invalidSnapshot
        }

        var graph = WitnessGraph(rootID: value.objectID)
        try graph.addPath(value.path)
        try graph.addPath(value.targetPath)

        let ancestors = Set(value.path.dropLast().map(\.id))
        var pending = [selected.id]
        var visited = Set<String>()
        for node in value.subtree {
            try graph.add(node)
            guard let next = pending.popLast(), PinkhaHeadingDestinationIntent.exact(next, node.id),
                  visited.insert(node.id).inserted,
                  !ancestors.contains(node.id),
                  node.children.count <= PinkhaHeadingDestinationIntent.limit - visited.count - pending.count else {
                throw Failure.invalidSnapshot
            }
            pending.append(contentsOf: node.children.reversed())
        }
        guard pending.isEmpty, !visited.contains(target.id) else {
            throw Failure.invalidSnapshot
        }

        let parent = value.path[value.path.count - 2]
        let targetParent = value.targetPath[value.targetPath.count - 2]
        guard let selectedIndex = parent.children.firstIndex(where: { PinkhaHeadingDestinationIntent.exact($0, selected.id) }),
              let targetIndex = targetParent.children.firstIndex(where: { PinkhaHeadingDestinationIntent.exact($0, target.id) }) else {
            throw Failure.invalidSnapshot
        }

        switch value.placement {
        case .before:
            if PinkhaHeadingDestinationIntent.exact(parent.id, targetParent.id), selectedIndex + 1 == targetIndex {
                throw Failure.noChange
            }
        case .after:
            if PinkhaHeadingDestinationIntent.exact(parent.id, targetParent.id), targetIndex + 1 == selectedIndex {
                throw Failure.noChange
            }
        case .lastChild:
            if PinkhaHeadingDestinationIntent.exact(parent.id, target.id),
               target.children.last.map({ PinkhaHeadingDestinationIntent.exact($0, selected.id) }) == true {
                throw Failure.noChange
            }
        }
        return Command(blockID: selected.id, targetID: target.id, placement: value.placement)
    }

    /// Shared path nodes must be identical, and each witnessed native child has
    /// only one parent. No recursion, inferred section or normalized identifier.
    private struct WitnessGraph {
        let rootID: String
        var nodes: [String: Node] = [:]
        var identities: [String: Data] = [:]
        var parents: [String: String] = [:]

        mutating func addPath(_ path: [Node]) throws {
            guard path.first.map({ PinkhaHeadingDestinationIntent.exact($0.id, rootID) }) == true else {
                throw Failure.invalidSnapshot
            }
            var seen = Set<String>()
            for (index, node) in path.enumerated() {
                guard seen.insert(node.id).inserted else { throw Failure.invalidSnapshot }
                try add(node)
                if index > 0 {
                    guard path[index - 1].children.contains(where: { PinkhaHeadingDestinationIntent.exact($0, node.id) }) else {
                        throw Failure.invalidSnapshot
                    }
                }
            }
        }

        mutating func identity(_ id: String) throws {
            guard !id.isEmpty else { throw Failure.invalidSnapshot }
            let bytes = Data(id.utf8)
            if let prior = identities[id] {
                guard prior == bytes else { throw Failure.invalidSnapshot }
            } else {
                guard identities.count < PinkhaHeadingDestinationIntent.limit else { throw Failure.invalidSnapshot }
                identities[id] = bytes
            }
        }

        mutating func add(_ node: Node) throws {
            guard !node.nativeValue.isEmpty, node.children.count <= PinkhaHeadingDestinationIntent.limit,
                  Set(node.children).count == node.children.count else {
                throw Failure.invalidSnapshot
            }
            try identity(node.id)
            if let prior = nodes[node.id] {
                guard prior == node else { throw Failure.invalidSnapshot }
                return
            }
            guard nodes.count < PinkhaHeadingDestinationIntent.limit else { throw Failure.invalidSnapshot }
            nodes[node.id] = node
            for child in node.children {
                try identity(child)
                guard !PinkhaHeadingDestinationIntent.exact(child, rootID), !PinkhaHeadingDestinationIntent.exact(child, node.id) else {
                    throw Failure.invalidSnapshot
                }
                if let priorParent = parents[child] {
                    guard PinkhaHeadingDestinationIntent.exact(priorParent, node.id) else { throw Failure.invalidSnapshot }
                } else {
                    parents[child] = node.id
                }
            }
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}
