import Foundation

/// Transient UI admission only. The original link operation owns authorization,
/// persistence and confirmation; cancelling a UI task does not prove rollback.
public struct PinkhaReferenceInteraction: Sendable {
    fileprivate enum Kind: Equatable, Sendable { case recognition, confirmation }

    public struct Operation: Sendable {
        fileprivate let id: UUID
        fileprivate let kind: Kind
    }

    private var active: Operation?

    public init() {}

    public var isBusy: Bool { active != nil }
    public var isRecognizing: Bool { active?.kind == .recognition }
    public var isConfirming: Bool { active?.kind == .confirmation }
    public var canDismiss: Bool { !isConfirming }

    public mutating func beginRecognition() -> Operation? {
        guard active == nil else { return nil }
        return begin(.recognition)
    }

    /// Call synchronously before scheduling the original async link operation.
    public mutating func beginConfirmation() -> Operation? {
        guard active == nil else { return nil }
        return begin(.confirmation)
    }

    /// External recognition may be cancelled; a dispatched link settles through
    /// its original owner. A late read completion cannot release a newer action.
    @discardableResult
    public mutating func cancelRecognition() -> Bool {
        guard isRecognizing else { return false }
        active = nil
        return true
    }

    /// Finish on success, error or cancellation. A matching completion releases
    /// dismissal, but never grants permission, claims success or schedules retry.
    @discardableResult
    public mutating func finish(_ operation: Operation) -> Bool {
        guard active?.id == operation.id else { return false }
        active = nil
        return true
    }

    private mutating func begin(_ kind: Kind) -> Operation {
        let operation = Operation(id: UUID(), kind: kind)
        active = operation
        return operation
    }
}
