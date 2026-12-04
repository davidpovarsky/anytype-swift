import Foundation
import Observation

/// Tracks acknowledgement of adding an already published native object to the
/// existing ideas list. It owns no draft content and cannot publish an object.
@MainActor
@Observable
public final class PinkhaQuickIdeaRegistration {
    public enum State: Equatable, Sendable {
        case pending
        case registering
        case registered
        case needsRetry
    }

    public let objectID: String
    public let spaceID: String
    public private(set) var state: State = .pending

    public var requiresRegistration: Bool { state != .registered }

    public init(objectID: String, spaceID: String) {
        self.objectID = objectID
        self.spaceID = spaceID
    }

    /// Retries only the caller's original, idempotent metadata registration.
    /// A concurrent caller receives no acknowledgement; it cannot start a
    /// second write or mistake another caller's in-flight work for success.
    @discardableResult
    public func register(
        using operation: @MainActor @Sendable (String, String) async throws -> Void
    ) async -> Bool {
        if state == .registered { return true }
        guard state != .registering else { return false }
        state = .registering
        do {
            try Task.checkCancellation()
            try await operation(objectID, spaceID)
            // Preserve a received native acknowledgement even if the surrounding
            // task was cancelled after dispatch. Never automatically publish or retry.
            state = .registered
            return true
        } catch {
            state = .needsRetry
            return false
        }
    }
}
