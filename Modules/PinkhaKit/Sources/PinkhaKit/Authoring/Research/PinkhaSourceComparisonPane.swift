import Foundation
import Observation
import TorahInspectorCore

/// Presentation state for one comparison pane. The original Inspector repository
/// continues to own source reads, caching and coalescing across readers.
@Observable
@MainActor
public final class PinkhaSourceComparisonPane {
    public private(set) var sourceID: UUID?
    public private(set) var input: PinkhaSourceComparisonInput?
    public private(set) var document: TorahTextDocument?
    public private(set) var error: Error?
    public private(set) var isLoading = false

    @ObservationIgnored private let repository: TorahInspectorRepository
    @ObservationIgnored private var generation = UUID()

    public init(repository: TorahInspectorRepository) {
        self.repository = repository
    }

    /// The user keeps the same capture selection while original read inputs
    /// can change. A mismatched document must not be displayed or opened.
    public func matches(_ source: PinkhaCollectedSource?) -> Bool {
        input == source.map(PinkhaSourceComparisonInput.init)
    }

    public func load(_ source: PinkhaCollectedSource?) async {
        // A superseded task cancelled before admission cannot clear a newer pane.
        guard !Task.isCancelled else { return }
        let request = UUID()
        generation = request
        sourceID = source?.id
        input = source.map(PinkhaSourceComparisonInput.init)
        document = nil
        error = nil
        isLoading = source != nil
        defer {
            if generation == request { isLoading = false }
        }
        guard let source else { return }

        do {
            try Task.checkCancellation()
            let loaded: TorahTextDocument
            if let captured = source.capturedDocument {
                // A retained excerpt must not be replaced by a default edition.
                loaded = captured
            } else {
                loaded = try await repository.document(for: source.selection)
            }
            try Task.checkCancellation()
            guard generation == request else { return }
            document = loaded
        } catch {
            guard generation == request, !Task.isCancelled,
                  !(error is CancellationError) else { return }
            self.error = error
        }
    }

    /// Fence a departing pane without cancelling a repository read that may still
    /// serve another pane or the editor's original reader.
    public func invalidate() {
        generation = UUID()
        isLoading = false
    }
}

/// Read/display identity for one selected original capture. The UUID remains
/// the user's selection; it alone cannot identify updated input for that UUID.
public struct PinkhaSourceComparisonInput: Equatable, Sendable {
    public let sourceID: UUID
    private let provider: Data
    private let canonicalReference: Data
    private let selection: Data?
    private let captured: Captured?

    public init(_ source: PinkhaCollectedSource) {
        sourceID = source.id
        provider = Data(source.association.providerID.utf8)
        canonicalReference = Data(source.association.canonicalKey.utf8)
        selection = (try? source.selection).map { Data($0.id.utf8) }
        captured = source.excerpt.map {
            Captured(transfer: $0, context: source.sourceContext ?? $0.sourceContext)
        }
    }

    private struct Captured: Equatable, Sendable {
        let transfer: TorahSourceTransfer
        let context: TorahSourceReference?

        static func == (lhs: Self, rhs: Self) -> Bool {
            // Compare the original displayed payload bytes without serializing
            // or copying a whole retained excerpt during view reevaluation.
            let a = lhs.transfer, b = rhs.transfer
            return lhs.context == rhs.context
                && exact(a.providerID, b.providerID)
                && exact(a.canonicalRef, b.canonicalRef)
                && exact(a.hebrewRef, b.hebrewRef)
                && exact(a.sectionRef ?? a.canonicalRef, b.sectionRef ?? b.canonicalRef)
                && exact(a.text, b.text)
                && exact(a.versionTitle ?? "", b.versionTitle ?? "")
                && exact(a.license, b.license)
                && exact(a.direction, b.direction)
                && exact(a.rawProviderPayload, b.rawProviderPayload)
        }

        private static func exact(_ lhs: String, _ rhs: String) -> Bool {
            lhs.utf8.elementsEqual(rhs.utf8)
        }

        private static func exact(_ lhs: String?, _ rhs: String?) -> Bool {
            switch (lhs, rhs) {
            case (.none, .none): return true
            case let (.some(a), .some(b)): return exact(a, b)
            default: return false
            }
        }
    }
}
