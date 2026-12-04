import Foundation
import Observation
import TorahInspectorCore

/// Presentation state for one comparison pane. The original Inspector repository
/// continues to own source reads, caching and coalescing across readers.
@Observable
@MainActor
public final class PinkhaSourceComparisonPane {
    public private(set) var sourceID: UUID?
    public private(set) var document: TorahTextDocument?
    public private(set) var error: Error?
    public private(set) var isLoading = false

    @ObservationIgnored private let repository: TorahInspectorRepository
    @ObservationIgnored private var generation = UUID()

    public init(repository: TorahInspectorRepository) {
        self.repository = repository
    }

    public func load(_ source: PinkhaCollectedSource?) async {
        let request = UUID()
        generation = request
        sourceID = source?.id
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
