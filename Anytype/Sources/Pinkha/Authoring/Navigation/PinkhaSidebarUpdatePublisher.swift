import Foundation
import Combine

/// The sidebar observes the original native document stream. Ignore unrelated
/// status batches before coalescing so they cannot replace a pending content
/// invalidation. The original delivery queue, scheduler and interval are kept.
enum PinkhaSidebarUpdatePublisher {
    static func coalesced(_ publisher: AnyPublisher<[BaseDocumentUpdate], Never>)
        -> AnyPublisher<[BaseDocumentUpdate], Never> {
        publisher.receiveOnMain()
            .filter { updates in
                updates.contains(where: {
                    switch $0 {
                    case .general, .children, .block, .details, .permissions, .unhandled: return true
                    default: return false
                    }
                })
            }
            .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
            .eraseToAnyPublisher()
    }
}
