import Foundation

/// A temporary value witness for ONE original native block move. It neither
/// changes a document nor groups following sibling paragraphs into a section.
public struct PinkhaHeadingMoveIntent: Sendable {
    public enum Direction: String, CaseIterable, Hashable, Sendable { case up, down }
    public enum Placement: Sendable, Equatable { case before, after }
    public enum Failure: Error, Sendable { case invalidSnapshot, noAdjacentSibling, changed }

    /// nativeValue is the original native protobuf encoded in the same process.
    /// It is not a persisted schema or cross-version canonical serialization.
    public struct Node: Sendable, Equatable {
        public let id: String
        public let children: [String]
        public let nativeValue: Data
        public let background: String?
        public let configurationParentID: String?
        public let configurationBackground: String?

        public init(id: String, children: [String], nativeValue: Data,
                    background: String? = nil, configurationParentID: String? = nil,
                    configurationBackground: String? = nil) {
            self.id = id
            self.children = children
            self.nativeValue = nativeValue
            self.background = background
            self.configurationParentID = configurationParentID
            self.configurationBackground = configurationBackground
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            PinkhaHeadingMoveIntent.exact(lhs.id, rhs.id) && PinkhaHeadingMoveIntent.exact(lhs.children, rhs.children)
                && lhs.nativeValue == rhs.nativeValue
                && PinkhaHeadingMoveIntent.exact(lhs.background, rhs.background)
                && PinkhaHeadingMoveIntent.exact(lhs.configurationParentID, rhs.configurationParentID)
                && PinkhaHeadingMoveIntent.exact(lhs.configurationBackground, rhs.configurationBackground)
        }
    }

    public struct Snapshot: Sendable, Equatable {
        public let spaceID: String
        public let objectID: String
        public let generation: UUID
        public let headingLevel: Int
        public let direction: Direction
        /// Original root-to-heading path and native preorder subtree only.
        public let path: [Node]
        public let subtree: [Node]
        public let neighbor: Node

        public init(spaceID: String, objectID: String, generation: UUID, headingLevel: Int,
                    direction: Direction, path: [Node], subtree: [Node], neighbor: Node) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.generation = generation
            self.headingLevel = headingLevel
            self.direction = direction
            self.path = path
            self.subtree = subtree
            self.neighbor = neighbor
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            PinkhaHeadingMoveIntent.exact(lhs.spaceID, rhs.spaceID) && PinkhaHeadingMoveIntent.exact(lhs.objectID, rhs.objectID)
                && lhs.generation == rhs.generation && lhs.headingLevel == rhs.headingLevel
                && lhs.direction == rhs.direction && lhs.path == rhs.path
                && lhs.subtree == rhs.subtree && lhs.neighbor == rhs.neighbor
        }
    }

    public struct Command: Sendable, Equatable {
        public let blockID: String
        public let targetID: String
        public let placement: Placement

        public static func == (lhs: Self, rhs: Self) -> Bool {
            PinkhaHeadingMoveIntent.exact(lhs.blockID, rhs.blockID) && PinkhaHeadingMoveIntent.exact(lhs.targetID, rhs.targetID)
                && lhs.placement == rhs.placement
        }
    }

    public let expected: Snapshot
    private let capturedCommand: Command

    public init(expected: Snapshot) throws {
        capturedCommand = try Self.validate(expected)
        self.expected = expected
    }

    /// This decision grants no owner or write authority. The App must perform
    /// its original current permission/capture checks before native submission.
    public func command(current: Snapshot) throws -> Command {
        guard current == expected else { throw Failure.changed }
        return capturedCommand
    }

    private static func validate(_ value: Snapshot) throws -> Command {
        guard !value.spaceID.isEmpty, !value.objectID.isEmpty,
              (1...4).contains(value.headingLevel),
              (2...100_000).contains(value.path.count),
              (1...100_000).contains(value.subtree.count),
              exact(value.path[0].id, value.objectID),
              let heading = value.path.last, value.subtree[0] == heading else {
            throw Failure.invalidSnapshot
        }

        var pathIDs = Set<String>()
        for (index, node) in value.path.enumerated() {
            try validate(node)
            // SwiftUI and the original native traversal use String keys. Refuse
            // ambiguous equivalent spellings; never normalize the stored bytes.
            guard pathIDs.insert(node.id).inserted else { throw Failure.invalidSnapshot }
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
                  exact(node.id, heading.id) || !pathIDs.contains(node.id),
                  node.children.count <= 100_000 - visited.count - pending.count else {
                throw Failure.invalidSnapshot
            }
            pending.append(contentsOf: node.children.reversed())
        }
        guard pending.isEmpty else { throw Failure.invalidSnapshot }

        try validate(value.neighbor)
        guard !visited.contains(value.neighbor.id), !pathIDs.contains(value.neighbor.id) else {
            throw Failure.invalidSnapshot
        }
        let parent = value.path[value.path.count - 2]
        guard let index = parent.children.firstIndex(where: { exact($0, heading.id) }) else {
            throw Failure.invalidSnapshot
        }
        let targetIndex = value.direction == .up ? index - 1 : index + 1
        guard parent.children.indices.contains(targetIndex) else { throw Failure.noAdjacentSibling }
        guard exact(parent.children[targetIndex], value.neighbor.id) else {
            throw Failure.invalidSnapshot
        }
        return Command(blockID: heading.id, targetID: value.neighbor.id,
            placement: value.direction == .up ? .before : .after)
    }

    private static func validate(_ node: Node) throws {
        guard !node.id.isEmpty, !node.nativeValue.isEmpty, node.children.count <= 100_000,
              !node.children.contains(where: \.isEmpty),
              !node.children.contains(node.id),
              Set(node.children).count == node.children.count else {
            throw Failure.invalidSnapshot
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
    private static func exact(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): true
        case (.some(let lhs), .some(let rhs)): exact(lhs, rhs)
        default: false
        }
    }
    private static func exact(_ lhs: [String], _ rhs: [String]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { exact($0.0, $0.1) }
    }
}
