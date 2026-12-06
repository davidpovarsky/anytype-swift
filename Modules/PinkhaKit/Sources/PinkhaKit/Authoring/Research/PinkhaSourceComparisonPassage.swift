import Foundation
import Observation
import TorahInspectorCore

/// An ephemeral selection from an already accepted original comparison pane.
/// It neither fetches provider text nor grants retention or native write permission.
public enum PinkhaSourceComparisonPassage {
    public enum Side: String, Sendable { case first, second }

    public struct Scope: Equatable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let snapshotID: UUID

        public init(spaceID: String, objectID: String, snapshotID: UUID) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.snapshotID = snapshotID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.snapshotID == rhs.snapshotID
        }
    }

    /// Only the selected pane is bound. Reading the other pane cannot retarget it.
    public struct Context: Equatable, Sendable {
        public let side: Side
        public let input: PinkhaSourceComparisonInput
        public let retry: Int
        public let generation: UUID

        public init(side: Side, input: PinkhaSourceComparisonInput, retry: Int, generation: UUID) {
            self.side = side
            self.input = input
            self.retry = retry
            self.generation = generation
        }
    }

    public enum Failure: Error, LocalizedError, Equatable, Sendable {
        case changedScope, changedSource, changedDocument, ambiguousSegment, unavailablePassage

        public var errorDescription: String? {
            switch self {
            case .changedScope: "The document or accepted source list changed. Select the passage again."
            case .changedSource: "The selected source changed. Select the passage again."
            case .changedDocument: "The loaded passage or edition changed. Select the passage again."
            case .ambiguousSegment: "This source does not identify this passage unambiguously."
            case .unavailablePassage: "This loaded passage is not available for this insertion."
            }
        }
    }

    public struct Request: Identifiable, Sendable {
        public let id: UUID
        public let scope: Scope
        public let context: Context
        public let sourceID: UUID
        public let document: TorahTextDocument
        public let segment: TorahTextSegment
        public let transfer: TorahSourceTransfer
        private let sourceWitness: Data
        private let documentWitness: Data

        public init(scope: Scope, context: Context, source: PinkhaCollectedSource,
                    document: TorahTextDocument, segment: TorahTextSegment) throws {
            guard !scope.spaceID.isEmpty, !scope.objectID.isEmpty else { throw Failure.changedScope }
            guard source.excerpt == nil,
                  context.input == PinkhaSourceComparisonInput(source) else { throw Failure.changedSource }
            guard document.providerID.utf8.elementsEqual(source.association.providerID.utf8),
                  !segment.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                throw Failure.unavailablePassage
            }
            // The original identity supplies edition/profile/generation. A display
            // version title is never promoted to an edition or replacement range.
            guard let resolved = document.resolvedSource else {
                throw PinkhaResearchError.sourceEditionUnavailable
            }
            try resolved.validate()
            guard resolved.providerID.utf8.elementsEqual(document.providerID.utf8) else {
                throw Failure.changedDocument
            }
            let expected = try source.selection
            if let expectedSource = expected.expectedSource ?? expected.sourceContext {
                guard expectedSource.hasSameEdition(as: resolved) else { throw Failure.changedDocument }
            }
            _ = try source.readingSelection(document: document, preferredSegmentRef: segment.canonicalRef)
            var nativeIDs = Set<String>()
            for item in document.segments {
                guard item.id.utf8.elementsEqual(item.canonicalRef.utf8),
                      !item.id.isEmpty, nativeIDs.insert(item.id).inserted else {
                    throw Failure.ambiguousSegment
                }
            }
            let exact = document.segments.filter { $0.id.utf8.elementsEqual(segment.id.utf8) }
            guard exact.count == 1,
                  try Self.witness(exact[0]) == Self.witness(segment) else {
                throw Failure.ambiguousSegment
            }
            id = UUID()
            self.scope = scope
            self.context = context
            sourceID = source.id
            self.document = document
            self.segment = segment
            // Use the original transfer constructor, including its original
            // provenance envelope, without changing text or persisted schemas.
            transfer = TorahSourceTransfer(segment: segment, document: document)
            sourceWitness = try Self.witness(source)
            documentWitness = try Self.witness(document)
        }

        /// Full witnesses are checked only at explicit selection/write actions.
        /// Body rendering uses the accepted scope and pane generation instead.
        public func validate(scope: Scope, context: Context,
                             source: PinkhaCollectedSource, document: TorahTextDocument) throws {
            guard self.scope == scope else { throw Failure.changedScope }
            guard self.context == context else { throw Failure.changedDocument }
            try validateSources([source], spaceID: scope.spaceID, objectID: scope.objectID)
            guard try documentWitness == Self.witness(document) else { throw Failure.changedDocument }
        }

        /// Reused with the fresh original repository read inside the original
        /// write owner. The old snapshot UUID deliberately is not a write ACK.
        public func validateSources(_ sources: [PinkhaCollectedSource],
                                    spaceID: String, objectID: String) throws {
            guard scope.spaceID.utf8.elementsEqual(spaceID.utf8),
                  scope.objectID.utf8.elementsEqual(objectID.utf8) else { throw Failure.changedScope }
            let current = sources.filter { $0.id == sourceID }
            guard current.count == 1, try sourceWitness == Self.witness(current[0]) else {
                throw Failure.changedSource
            }
        }

        private static func witness<Value: Encodable>(_ value: Value) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
            return try encoder.encode(value)
        }
    }

    /// Once admitted, this presentation never retries a failed or uncertain
    /// original write. Only the supplied operation's real acknowledgement may
    /// finish a still-current request; late completion cannot dismiss another UI.
    @Observable @MainActor
    public final class Presentation {
        public enum Phase: Equatable {
            case idle, reviewing(UUID), queued(UUID), inserting(UUID), acknowledged(UUID), failed(UUID), retired
        }

        public private(set) var phase: Phase = .idle
        public private(set) var request: Request?
        public private(set) var error: Error?

        public init() {}

        public var canSelect: Bool {
            switch phase { case .idle, .reviewing: true; default: false }
        }

        public var isInFlight: Bool {
            switch phase { case .queued, .inserting: true; default: false }
        }

        public var isReviewing: Bool {
            if case .reviewing = phase { return true }
            return false
        }

        @discardableResult
        public func select(_ request: Request) -> Bool {
            guard canSelect else { return false }
            self.request = request
            error = nil
            phase = .reviewing(request.id)
            return true
        }

        public func clearReview() {
            guard isReviewing else { return }
            request = nil
            phase = .idle
        }

        public func invalidate(side: Side) {
            guard request?.context.side == side else { return }
            if isInFlight { retire() } else { clearReview() }
        }

        public func invalidate(scope: Scope?) {
            guard request?.scope != scope else { return }
            switch phase {
            case .reviewing:
                clearReview()
            case .queued:
                // No original write has been admitted yet.
                retire()
            default:
                // The operation revalidates scope synchronously before admission.
                // The original save then retires/reloads its own snapshot while
                // inserting. Only its original owner/receipt can acknowledge it.
                break
            }
        }

        @discardableResult
        public func begin(_ request: Request) -> Bool {
            guard phase == .reviewing(request.id), self.request?.id == request.id else { return false }
            phase = .queued(request.id)
            return true
        }

        public func perform(_ request: Request,
            operation: @MainActor @Sendable (Request) async throws -> Void) async -> Bool {
            guard phase == .queued(request.id), self.request?.id == request.id else { return false }
            phase = .inserting(request.id)
            do {
                try Task.checkCancellation()
                try await operation(request)
                guard phase == .inserting(request.id), self.request?.id == request.id else { return false }
                phase = .acknowledged(request.id)
                return true
            } catch {
                guard phase == .inserting(request.id), self.request?.id == request.id else { return false }
                self.error = error
                phase = .failed(request.id)
                return false
            }
        }

        public func retire() {
            phase = .retired
        }
    }
}
