import Foundation

/// Keep preparation and replay on the same limits while preserving their validation order.
enum UnifiedTextEditInput {
    static func acceptsText(_ text: String) -> Bool {
        text.utf8.count <= 65_536 && !text.utf8.contains(0)
    }

    static func acceptsOperationID(_ operationID: UUID) -> Bool {
        operationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0))
    }
}
