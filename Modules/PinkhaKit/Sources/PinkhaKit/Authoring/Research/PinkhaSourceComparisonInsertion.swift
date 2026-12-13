import Foundation
import Observation
import TorahInspectorCore

/// One explicit transfer from the comparison into the original document.
/// It does not create an owner, authorize retention, or retry a native write.
@Observable
@MainActor
public final class PinkhaSourceComparisonInsertion {
    public struct Request: Sendable, Identifiable {
        public let id: UUID
        public let sourceID: UUID
        public let transfer: TorahSourceTransfer
        private let payload: Data

        public init(source: PinkhaCollectedSource) throws {
            // Preserve the original captured transfer. Sefaria requests also
            // require the edition contract used by the original exact reader;
            // retained legacy captures remain available through the source API.
            let transfer = try source.transferForInsertion()
            if transfer.providerID.utf8.elementsEqual("sefaria".utf8) {
                do {
                    guard let context = transfer.sourceContext else {
                        throw PinkhaResearchError.sourceEditionUnavailable
                    }
                    let edition = try JSONDecoder().decode(SefariaTextEdition.self,
                        from: Data(context.editionID.utf8))
                    try edition.validate()
                } catch {
                    throw PinkhaResearchError.sourceEditionUnavailable
                }
            }
            self.id = UUID()
            self.sourceID = source.id
            self.transfer = transfer
            self.payload = try Self.witness(transfer)
        }

        /// Only checked at explicit admission/dispatch, never during scrolling.
        /// Sorted original Codable bytes include every transfer field, including
        /// provenance, exact Unicode, retained payload and retrieval timestamp.
        public func matches(_ source: PinkhaCollectedSource) -> Bool {
            guard source.id == sourceID,
                  let transfer = try? source.transferForInsertion(),
                  let current = try? Self.witness(transfer) else { return false }
            return current == payload
        }

        private static func witness(_ transfer: TorahSourceTransfer) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(transfer)
        }
    }

    public enum Phase: Equatable, Sendable {
        case idle, queued, inserting, succeeded, failed, retired
    }

    public private(set) var phase: Phase = .idle
    public private(set) var request: Request?
    public private(set) var error: Error?

    public init() {}

    public var isInFlight: Bool { phase == .queued || phase == .inserting }
    public var canBegin: Bool { phase == .idle }

    /// Called synchronously by the explicit tap, before creating its Task.
    @discardableResult
    public func begin(_ request: Request) -> Bool {
        guard phase == .idle else { return false }
        self.request = request
        error = nil
        phase = .queued
        return true
    }

    /// The supplied production operation is the existing native receipt path.
    /// A settled failure stays visible; this presentation offers no blind retry.
    @discardableResult
    public func perform(_ request: Request,
                        operation: @escaping @MainActor @Sendable (Request) async throws -> Void) async -> Bool {
        guard self.request?.id == request.id, phase == .queued else { return false }
        guard !Task.isCancelled else {
            error = CancellationError()
            phase = .failed
            return false
        }
        phase = .inserting
        do {
            try await operation(request)
            guard self.request?.id == request.id, phase == .inserting else { return false }
            // The original operation already returned its acknowledgement.
            // Post-dispatch Task cancellation must not turn it into a retry.
            phase = .succeeded
            return true
        } catch {
            guard self.request?.id == request.id, phase == .inserting else { return false }
            self.error = error
            phase = .failed
            return false
        }
    }

    /// Retire only this presentation. The original owner continues to govern
    /// an already-dispatched write; a late result cannot dismiss a newer sheet.
    public func retire() {
        request = nil
        error = nil
        phase = .retired
    }
}
