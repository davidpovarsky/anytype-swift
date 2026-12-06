/// A captured sidebar command over an existing native checkbox. This value
/// neither changes a task nor acknowledges a write; the original editor owns
/// dispatch, permissions, synchronization and the displayed checked state.
public struct PinkhaTaskCompletionIntent: Sendable {
    public struct Snapshot: Equatable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let blockID: String
        public let text: String
        public let isChecked: Bool

        public init(spaceID: String, objectID: String, blockID: String,
                    text: String, isChecked: Bool) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.blockID = blockID
            self.text = text
            self.isChecked = isChecked
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
                && lhs.text.utf8.elementsEqual(rhs.text.utf8)
                && lhs.isChecked == rhs.isChecked
        }
    }

    public enum Failure: Error, Equatable {
        case invalidIdentity
        case changedTask
        case changedState
    }

    public enum Decision: Equatable, Sendable {
        case alreadyMatches
        case submit(checked: Bool)
    }

    public let expected: Snapshot
    public let checked: Bool

    public init(expected: Snapshot, checked: Bool) throws {
        guard !expected.spaceID.isEmpty, !expected.objectID.isEmpty,
              !expected.blockID.isEmpty else { throw Failure.invalidIdentity }
        self.expected = expected
        self.checked = checked
    }

    public func decision(current: Snapshot) throws -> Decision {
        // Check content and scope even when the desired state already appears.
        // Canonically equivalent Strings must not retarget a native identity.
        guard current.spaceID.utf8.elementsEqual(expected.spaceID.utf8),
              current.objectID.utf8.elementsEqual(expected.objectID.utf8),
              current.blockID.utf8.elementsEqual(expected.blockID.utf8),
              current.text.utf8.elementsEqual(expected.text.utf8) else {
            throw Failure.changedTask
        }
        if current.isChecked == checked { return .alreadyMatches }
        // A command that was already satisfied at capture cannot become a new
        // reversal after another native publication.
        guard expected.isChecked != checked else { throw Failure.changedState }
        return .submit(checked: checked)
    }
}
