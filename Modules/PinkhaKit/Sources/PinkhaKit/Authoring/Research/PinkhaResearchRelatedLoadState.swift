import Foundation
import TorahInspectorCore

/// Transient presentation of one original related-documents read. The host
/// validates the actual native owner before beginning; this is not read authority.
public struct PinkhaResearchRelatedLoadState {
    public struct Identity: Hashable, Sendable {
        public let captureID: UUID
        private let space: Data
        private let object: Data
        private let selection: Data?

        /// A missing selection can identify an unresolved capture for its error
        /// presentation, but can never accept a related-documents snapshot.
        public init(spaceID: String, objectID: String, captureID: UUID,
                    selection: TorahInspectorSelection?) {
            self.captureID = captureID
            space = Data(spaceID.utf8)
            object = Data(objectID.utf8)
            self.selection = selection.map { Data($0.id.utf8) }
        }

        fileprivate var isResolved: Bool {
            !space.isEmpty && !object.isEmpty && selection?.isEmpty == false
        }

        fileprivate func contains(_ snapshot: TorahRelatedDocumentsSnapshot) -> Bool {
            isResolved && snapshot.documents.allSatisfy { Data($0.spaceID.utf8) == space }
        }
    }

    public struct Request: Equatable, Sendable {
        fileprivate let id = UUID()
        fileprivate let identity: Identity
    }

    public private(set) var identity: Identity?
    public private(set) var snapshot: TorahRelatedDocumentsSnapshot?
    public private(set) var error: Error?
    public private(set) var isLoading = false
    private var request: Request?

    public init() {}

    /// Only an exact, already-accepted identity may keep its rows while loading.
    /// Coverage, limitations and the original document records stay unchanged.
    public mutating func begin(for identity: Identity) -> Request {
        if self.identity != identity { snapshot = nil }
        self.identity = identity
        error = nil
        isLoading = true
        let request = Request(identity: identity)
        self.request = request
        return request
    }

    @discardableResult
    public mutating func complete(_ snapshot: TorahRelatedDocumentsSnapshot,
                                  for request: Request) throws -> Bool {
        guard accepts(request) else { return false }
        guard request.identity.contains(snapshot) else {
            fail(PinkhaResearchError.invalidScope, for: request)
            throw PinkhaResearchError.invalidScope
        }
        self.snapshot = snapshot
        error = nil
        isLoading = false
        self.request = nil
        return true
    }

    /// Native ObjectSearch/ObjectShow have no explicit transient failure code.
    /// Every failure clears previous rows; cancellation grants no permission.
    public mutating func fail(_ error: Error?, for request: Request) {
        guard accepts(request) else { return }
        snapshot = nil
        self.error = error
        isLoading = false
        self.request = nil
    }

    public mutating func cancel(_ request: Request) {
        fail(nil, for: request)
    }

    /// A synchronous lifetime barrier. Old completions cannot revive rows or
    /// replace this failure, even if the next request selects the same capture.
    public mutating func discard(for identity: Identity? = nil, error: Error? = nil) {
        request = nil
        self.identity = identity
        snapshot = nil
        self.error = error
        isLoading = false
    }

    private func accepts(_ request: Request) -> Bool {
        self.request == request && identity == request.identity
    }
}
