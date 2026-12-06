import Foundation
import Observation

/// One explicitly confirmed removal of the question the reader reviewed.
/// Persistence and permission authority remain with the original native owner.
@Observable
@MainActor
public final class PinkhaResearchQuestionRemoval {
    public struct Request: Sendable, Identifiable {
        public let id: UUID
        public let expected: PinkhaOpenQuestion
        private let payload: Data

        public init(question: PinkhaOpenQuestion) throws {
            id = UUID()
            expected = question
            payload = try Self.witness(question)
        }

        /// Called inside the original mutation admission, after a fresh native
        /// read. Never replace the confirmed snapshot with a newer question.
        public func validatedQuestion(in current: [PinkhaOpenQuestion],
                                      spaceID: String, objectID: String) throws -> PinkhaOpenQuestion {
            guard expected.spaceID.utf8.elementsEqual(spaceID.utf8),
                  expected.objectID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            let matches = current.filter { $0.id == expected.id }
            guard matches.count == 1 else { throw PinkhaResearchError.missingItem }
            guard try Self.witness(matches[0]) == payload else {
                throw PinkhaResearchError.writeConflict
            }
            return expected
        }

        private static func witness(_ question: PinkhaOpenQuestion) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(question)
        }
    }

    public enum Phase: Equatable, Sendable {
        case idle, confirming, queued, removing, succeeded, failed, retired
    }

    public private(set) var phase: Phase = .idle
    public private(set) var request: Request?
    public private(set) var error: Error?

    public init() {}

    public var canBegin: Bool { phase == .idle }
    public var isInFlight: Bool { phase == .queued || phase == .removing }

    @discardableResult
    public func begin(_ request: Request) -> Bool {
        guard canBegin else { return false }
        self.request = request
        error = nil
        phase = .confirming
        return true
    }

    public func cancelConfirmation() {
        guard phase == .confirming else { return }
        request = nil
        phase = .idle
    }

    /// Capture confirmation synchronously before scheduling the asynchronous
    /// write, so dismissal of the confirmation dialog cannot cancel that tap.
    @discardableResult
    public func confirm(_ request: Request) -> Bool {
        guard phase == .confirming, self.request?.id == request.id else { return false }
        phase = .queued
        return true
    }

    @discardableResult
    public func perform(_ request: Request,
                        operation: @escaping @MainActor @Sendable (Request) async throws -> Void) async -> Bool {
        guard phase == .queued, self.request?.id == request.id else { return false }
        guard !Task.isCancelled else {
            error = CancellationError()
            phase = .failed
            return false
        }
        phase = .removing
        do {
            try await operation(request)
            guard phase == .removing, self.request?.id == request.id else { return false }
            // A returned original acknowledgement is authoritative. A late
            // cancellation cannot convert an acknowledged removal into a retry.
            phase = .succeeded
            return true
        } catch {
            guard phase == .removing, self.request?.id == request.id else { return false }
            self.error = error
            phase = .failed
            return false
        }
    }

    /// A failed or uncertain write has no automatic retry. Closing this
    /// presentation and refreshing the original board supplies fresh authority.
    public func retire() {
        request = nil
        error = nil
        phase = .retired
    }
}
