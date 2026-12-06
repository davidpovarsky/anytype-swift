import Foundation

/// Temporary intent for one original native paragraph insertion. This value
/// supplies neither write permission nor a new block ID, saved ACK or focus.
public enum PinkhaHeadingParagraphInsertion {
    /// Reuse the original temporary native-value witness; no persisted schema.
    public typealias Node = PinkhaHeadingMoveIntent.Node

    public enum Failure: Error, Sendable { case invalidSnapshot, changed, retired }
    public enum Phase: Sendable, Equatable { case pending, consumed, retired }

    public struct Snapshot: Sendable, Equatable {
        public let spaceID: String
        public let objectID: String
        public let generation: UUID
        public let headingLevel: Int
        /// Only the selected root-to-heading path. Each original node includes
        /// its ordered children, full wire value and separate configuration.
        public let path: [Node]

        public init(spaceID: String, objectID: String, generation: UUID,
                    headingLevel: Int, path: [Node]) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.generation = generation
            self.headingLevel = headingLevel
            self.path = path
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.generation == rhs.generation
                && lhs.headingLevel == rhs.headingLevel && lhs.path == rhs.path
        }
    }

    /// The App retains one instance in its selected-heading review. Admission
    /// consumes it before the original synchronous capture; refusal or uncertain
    /// native completion never automatically re-arms the old review.
    public struct Request: Sendable {
        public let id: UUID
        public let expected: Snapshot
        public private(set) var phase: Phase = .pending

        public init(expected: Snapshot) throws {
            try PinkhaHeadingParagraphInsertion.validate(expected)
            self.id = UUID()
            self.expected = expected
        }

        public mutating func retire() { phase = .retired }

        /// Returns the existing heading ID only. The original editor must still
        /// admit and capture .insertParagraph and create its own new native ID.
        public mutating func consume(current: Snapshot) throws -> String {
            guard phase == .pending else { throw Failure.retired }
            phase = .retired
            guard current == expected else { throw Failure.changed }
            phase = .consumed
            return expected.path[expected.path.count - 1].id
        }
    }

    private static func validate(_ value: Snapshot) throws {
        guard !value.spaceID.isEmpty, !value.objectID.isEmpty,
              (1...4).contains(value.headingLevel),
              (2...100_000).contains(value.path.count),
              value.path[0].id.utf8.elementsEqual(value.objectID.utf8) else {
            throw Failure.invalidSnapshot
        }
        var ancestors = Set<String>()
        for (index, node) in value.path.enumerated() {
            // The original traversal/SwiftUI use String keys. Ambiguous
            // canonically equivalent keys are refused, never normalized.
            guard !node.id.isEmpty, !node.nativeValue.isEmpty,
                  ancestors.insert(node.id).inserted,
                  node.children.count <= 100_000,
                  !node.children.contains(where: \.isEmpty),
                  Set(node.children).count == node.children.count,
                  !node.children.contains(where: { ancestors.contains($0) }) else {
                throw Failure.invalidSnapshot
            }
            if index > 0 {
                guard value.path[index - 1].children.contains(where: {
                    $0.utf8.elementsEqual(node.id.utf8)
                }) else { throw Failure.invalidSnapshot }
            }
        }
    }
}
