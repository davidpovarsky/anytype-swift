import Foundation

/// Transient state for the original export sheet. A share result belongs to the
/// exact options captured at button admission; it is never a document snapshot
/// authority, persistence receipt, or substitute for the original read checks.
public struct PinkhaDocumentExportPresentation<Options: Equatable> {
    public struct Request: Equatable {
        fileprivate let id: UUID
        public let options: Options
    }

    public private(set) var activeRequest: Request?
    public private(set) var resultURL: URL?
    private var resultOptions: Options?

    public init() {}

    public var isExporting: Bool { activeRequest != nil }

    /// Call synchronously before scheduling the export task.
    public mutating func begin(options: Options) -> Request? {
        guard activeRequest == nil else { return nil }
        let request = Request(id: UUID(), options: options)
        activeRequest = request
        resultURL = nil
        resultOptions = nil
        return request
    }

    /// Returns whether the completed file is current and may be offered for
    /// sharing. The caller retains responsibility for its temporary file.
    @discardableResult
    public mutating func complete(_ request: Request, result: URL, currentOptions: Options) -> Bool {
        guard activeRequest?.id == request.id else { return false }
        activeRequest = nil
        guard request.options == currentOptions else {
            resultURL = nil
            resultOptions = nil
            return false
        }
        resultURL = result
        resultOptions = request.options
        return true
    }

    /// A late or duplicate completion must not release another active request.
    @discardableResult
    public mutating func fail(_ request: Request) -> Bool {
        guard activeRequest?.id == request.id else { return false }
        activeRequest = nil
        resultURL = nil
        resultOptions = nil
        return true
    }

    /// Changing back does not resurrect a file retired by an earlier choice.
    /// An active request still settles normally, with its options rechecked.
    public mutating func optionsChanged(to options: Options) {
        guard resultOptions != options else { return }
        resultURL = nil
        resultOptions = nil
    }
}
