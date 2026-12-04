import Foundation

/// Presentation of an ORIGINAL prepared native restore. This state owns no
/// snapshots, history writes, recovery points, permissions or persistence.
public struct PinkhaRevisionRestorePresentation: Sendable {
    public struct PlanIdentity: Equatable, Sendable {
        public let targetID: String
        public let currentID: String

        public func matches(targetID: String, currentID: String) -> Bool {
            self.targetID.utf8.elementsEqual(targetID.utf8)
                && self.currentID.utf8.elementsEqual(currentID.utf8)
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.matches(targetID: rhs.targetID, currentID: rhs.currentID)
        }
    }

    public struct Preparation: Equatable, Sendable {
        fileprivate let generation: UUID
        public let targetID: String

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.generation == rhs.generation
                && lhs.targetID.utf8.elementsEqual(rhs.targetID.utf8)
        }
    }

    public struct Request: Equatable, Sendable {
        fileprivate let generation: UUID
        public let plan: PlanIdentity
    }

    public enum Outcome: Equatable, Sendable {
        case acknowledged
        /// The consumer failed/cancelled before entering its original call.
        case notStarted
        /// The original call was entered but did not return acknowledgement.
        /// It may already have restored content before a later read failed.
        case unconfirmed
    }

    public private(set) var plan: PlanIdentity?
    public private(set) var outcome: Outcome?
    private var preparation: Preparation?
    private var request: Request?
    private var enteredOriginalOperation = false

    public init() {}

    public var isPreparing: Bool { preparation != nil }
    public var isRestoring: Bool { request != nil }
    public var isConfirmationPresented: Bool {
        plan != nil && preparation == nil && request == nil && outcome == nil
    }

    /// New attempts always require a fresh ORIGINAL plan and explicit consent.
    public mutating func beginPreparation(targetID: String) -> Preparation? {
        guard !targetID.isEmpty, !isPreparing, !isRestoring,
              !isConfirmationPresented else { return nil }
        let value = Preparation(generation: UUID(), targetID: targetID)
        preparation = value
        plan = nil
        outcome = nil
        return value
    }

    @discardableResult
    public mutating func acceptPrepared(_ prepared: Preparation,
                                        targetID: String, currentID: String) -> Bool {
        guard preparation == prepared, request == nil,
              prepared.targetID.utf8.elementsEqual(targetID.utf8),
              !currentID.isEmpty else { return false }
        plan = PlanIdentity(targetID: targetID, currentID: currentID)
        preparation = nil
        return true
    }

    @discardableResult
    public mutating func failPreparation(_ failed: Preparation) -> Bool {
        guard preparation == failed else { return false }
        preparation = nil
        plan = nil
        return true
    }

    /// A disappearing read/confirmation cannot later publish another plan.
    /// An active original restore is never retired as if it were rolled back.
    @discardableResult
    public mutating func retirePreparation() -> Bool {
        guard request == nil else { return false }
        preparation = nil
        if outcome == nil { plan = nil }
        return true
    }

    @discardableResult
    public mutating func cancelConfirmation() -> Bool {
        guard isConfirmationPresented else { return false }
        plan = nil
        return true
    }

    /// Synchronous admission, before the consumer schedules its Task.
    public mutating func beginRestoration() -> Request? {
        guard isConfirmationPresented, let plan else { return nil }
        let value = Request(generation: UUID(), plan: plan)
        request = value
        enteredOriginalOperation = false
        return value
    }

    /// Call immediately before the existing controller. This does not assert
    /// that setVersion was dispatched, committed or acknowledged.
    @discardableResult
    public mutating func markOriginalOperationStarted(_ started: Request) -> Bool {
        guard request == started, !enteredOriginalOperation else { return false }
        enteredOriginalOperation = true
        return true
    }

    /// Only the original async throwing call's normal return acknowledges it.
    /// A subsequent cancellation signal must not reverse that actual return.
    @discardableResult
    public mutating func acknowledge(_ completed: Request) -> Bool {
        guard request == completed, enteredOriginalOperation else { return false }
        request = nil
        enteredOriginalOperation = false
        outcome = .acknowledged
        return true
    }

    @discardableResult
    public mutating func fail(_ failed: Request) -> Bool {
        guard request == failed else { return false }
        outcome = enteredOriginalOperation ? .unconfirmed : .notStarted
        request = nil
        enteredOriginalOperation = false
        return true
    }
}
