import Foundation

/// Review destinations from an acknowledged revision comparison. The original
/// history service and version editor remain the owners of historical content.
public enum PinkhaRevisionChangeReview {
    public enum Side: Sendable, Equatable {
        case before, after
    }

    public struct Target: Sendable, Equatable {
        public let revisionID: String
        public let blockID: String
        public let side: Side

        fileprivate init(revisionID: String, blockID: String, side: Side) {
            self.revisionID = revisionID
            self.blockID = blockID
            self.side = side
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.side == rhs.side
                && lhs.revisionID.utf8.elementsEqual(rhs.revisionID.utf8)
                && lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
        }
    }

    /// Resolve at the user's action, against the currently accepted pair.
    /// An inserted/deleted block only has a destination on its existing side.
    /// Empty text is still an existing block; a missing side is represented by nil.
    public static func target(
        blockID: String,
        side: Side,
        selected pair: PinkhaRevisionComparisonPresentation.Pair,
        in presentation: PinkhaRevisionComparisonPresentation
    ) -> Target? {
        guard !blockID.isEmpty, let changes = presentation.changes(for: pair) else { return nil }
        var matching: PinkhaRevisionTextChange?
        for change in changes where change.id.utf8.elementsEqual(blockID.utf8) {
            guard matching == nil else { return nil }
            matching = change
        }
        guard let change = matching else { return nil }

        let revisionID: String
        switch side {
        case .before:
            guard change.before != nil else { return nil }
            revisionID = pair.previous
        case .after:
            guard change.after != nil else { return nil }
            revisionID = pair.current
        }
        guard !revisionID.isEmpty else { return nil }
        return Target(revisionID: revisionID, blockID: change.id, side: side)
    }
}
