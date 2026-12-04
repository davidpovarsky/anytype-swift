import Foundation

/// Transient input for naming an ORIGINAL native revision. This value has no
/// history service, persistence or permission authority. The consumer completes
/// a request only after its existing async throwing controller call returns.
public struct PinkhaRevisionNamingPresentation: Sendable {
    public enum Target: Hashable, Sendable {
        case current
        case revision(String)

        public static func == (lhs: Self, rhs: Self) -> Bool {
            switch (lhs, rhs) {
            case (.current, .current): return true
            case let (.revision(left), .revision(right)):
                return left.utf8.elementsEqual(right.utf8)
            default: return false
            }
        }

        public func hash(into hasher: inout Hasher) {
            switch self {
            case .current: hasher.combine(0)
            case .revision(let id):
                hasher.combine(1)
                hasher.combine(Data(id.utf8))
            }
        }

        fileprivate var isValid: Bool {
            switch self {
            case .current: return true
            case .revision(let id): return !id.isEmpty && id.count <= 1_024
            }
        }
    }

    public struct Request: Hashable, Sendable {
        fileprivate let generation: UUID
        public let target: Target
        /// Preserve the user's exact input. The original bookmark store owns
        /// the trimming that is applied to a successfully persisted name.
        public let name: String

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.generation == rhs.generation && lhs.target == rhs.target
                && lhs.name.utf8.elementsEqual(rhs.name.utf8)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(generation)
            hasher.combine(target)
            hasher.combine(Data(name.utf8))
        }
    }

    public private(set) var target: Target?
    public private(set) var name = ""
    public private(set) var hasFailedAcknowledgement = false
    private var request: Request?

    public init() {}

    public var isPresented: Bool { target != nil }
    public var isSubmitting: Bool { request != nil }
    public var canSubmit: Bool {
        guard let target, target.isValid, !isSubmitting else { return false }
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        return !trimmed.isEmpty && trimmed.count <= 120
    }

    /// An existing draft is never silently replaced by another target.
    @discardableResult
    public mutating func present(_ target: Target) -> Bool {
        guard self.target == nil, request == nil, target.isValid else { return false }
        self.target = target
        name = ""
        hasFailedAcknowledgement = false
        return true
    }

    @discardableResult
    public mutating func updateName(_ name: String) -> Bool {
        guard target != nil, request == nil else { return false }
        self.name = name
        return true
    }

    /// Admission is synchronous, before the consumer schedules its Task.
    public mutating func begin() -> Request? {
        guard canSubmit, let target else { return nil }
        let value = Request(generation: UUID(), target: target, name: name)
        request = value
        hasFailedAcknowledgement = false
        return value
    }

    /// No cancellation check after an acknowledged original call can reverse it.
    @discardableResult
    public mutating func complete(_ completed: Request) -> Bool {
        guard request == completed else { return false }
        request = nil
        target = nil
        name = ""
        hasFailedAcknowledgement = false
        return true
    }

    /// A throw can follow a native write whose list/readback failed. Retain the
    /// draft, but do not turn this into an acknowledgement or an automatic retry.
    @discardableResult
    public mutating func fail(_ failed: Request) -> Bool {
        guard request == failed else { return false }
        request = nil
        hasFailedAcknowledgement = true
        return true
    }

    /// Explicit cancellation/discard is allowed only once the operation settles.
    @discardableResult
    public mutating func dismiss() -> Bool {
        guard request == nil else { return false }
        target = nil
        name = ""
        hasFailedAcknowledgement = false
        return true
    }
}
