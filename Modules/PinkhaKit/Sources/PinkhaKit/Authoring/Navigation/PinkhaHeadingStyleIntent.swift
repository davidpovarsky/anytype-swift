import Foundation

/// A displayed heading's explicit level-change intent. It owns no native
/// command, mutation, saved state or Undo history.
public struct PinkhaHeadingStyleIntent: Sendable {
    public struct Snapshot: Equatable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let blockID: String
        public let path: [String]
        public let text: String
        /// Bytes of the original native marks, including unknown fields.
        public let marks: Data
        public let children: [String]
        public let level: Int

        public init(spaceID: String, objectID: String, blockID: String, path: [String],
                    text: String, marks: Data, children: [String], level: Int) {
            self.spaceID = spaceID; self.objectID = objectID; self.blockID = blockID
            self.path = path; self.text = text; self.marks = marks
            self.children = children; self.level = level
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.sameSource(as: rhs) && lhs.level == rhs.level
        }

        fileprivate var isValid: Bool {
            !spaceID.isEmpty && !objectID.isEmpty && !blockID.isEmpty
                && (1...4).contains(level)
                && path.first?.utf8.elementsEqual(objectID.utf8) == true
                && path.last?.utf8.elementsEqual(blockID.utf8) == true
                && !path.contains(where: \.isEmpty)
                && Set(path).count == path.count
                && !children.contains(where: \.isEmpty)
                && Set(children).count == children.count
        }

        fileprivate func sameSource(as other: Self) -> Bool {
            spaceID.utf8.elementsEqual(other.spaceID.utf8)
                && objectID.utf8.elementsEqual(other.objectID.utf8)
                && blockID.utf8.elementsEqual(other.blockID.utf8)
                && Self.sameIDs(path, other.path)
                && text.utf8.elementsEqual(other.text.utf8)
                && marks == other.marks
                && Self.sameIDs(children, other.children)
        }

        private static func sameIDs(_ lhs: [String], _ rhs: [String]) -> Bool {
            lhs.count == rhs.count
                && zip(lhs, rhs).allSatisfy { $0.utf8.elementsEqual($1.utf8) }
        }
    }

    public enum Failure: Error, Equatable {
        case invalidHeading
        case invalidLevel
        case changedSource
        case changedLevel
    }

    public enum Decision: Equatable, Sendable {
        case alreadyMatches
        case submit(level: Int)
    }

    public let expected: Snapshot
    public let level: Int

    public init(expected: Snapshot, level: Int) throws {
        guard expected.isValid else { throw Failure.invalidHeading }
        guard (1...4).contains(level) else { throw Failure.invalidLevel }
        self.expected = expected; self.level = level
    }

    public func decision(current: Snapshot) throws -> Decision {
        // Scope, original path/text/marks and child order must still match even
        // when a newer native publication already has the desired level.
        guard current.isValid, current.sameSource(as: expected) else {
            throw Failure.changedSource
        }
        if current.level == level { return .alreadyMatches }
        // An explicit target is never recomputed from a later heading level.
        // A previously satisfied command cannot become a fresh style mutation.
        guard current.level == expected.level, expected.level != level else {
            throw Failure.changedLevel
        }
        return .submit(level: level)
    }
}
