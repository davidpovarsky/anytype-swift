import Foundation
import ProtobufMessages
import Combine
import Services
import Factory

@MainActor
protocol FileLimitsStorageProtocol: AnyObject {
    var nodeUsage: AnyPublisher<NodeUsageInfo, Never> { get }
}

@MainActor
final class FileLimitsStorage: FileLimitsStorageProtocol {
    
    // MARK: - DI
    
    private let loadNodeUsage: @Sendable () async throws -> NodeUsageInfo
    private let registerHandler: @Sendable (@escaping @Sendable (EventsBunch) async -> Void) -> AnyCancellable
    
    // MARK: - State
    
    private var subscriptions = [AnyCancellable]()
    @Published private var data: NodeUsageInfo?
    var nodeUsage: AnyPublisher<NodeUsageInfo, Never> {
        $data.compactMap { $0 }.eraseToAnyPublisher()
    }
    
    nonisolated convenience init() {
        let fileService = Container.shared.fileActionsService()
        self.init(
            loadNodeUsage: { try await fileService.nodeUsage() },
            registerHandler: { EventBunchSubscribtion.default.addHandler($0) }
        )
    }

    nonisolated init(
        loadNodeUsage: @escaping @Sendable () async throws -> NodeUsageInfo,
        registerHandler: @escaping @Sendable (@escaping @Sendable (EventsBunch) async -> Void) -> AnyCancellable
    ) {
        self.loadNodeUsage = loadNodeUsage
        self.registerHandler = registerHandler
        Task {
            try await setupInitialState()
        }
    }
    
    // MARK: - Private
        
    private func setupInitialState() async throws {
        stopSubscription()
        let nodeUsage = try await loadNodeUsage()
        data = nodeUsage
        setupSubscription()
    }
    
    private func setupSubscription() {
        registerHandler { [weak self] events in
            Task { @MainActor [weak self] in
                self?.handle(events: events)
            }
        }.store(in: &subscriptions)
    }
    
    private func stopSubscription() {
        subscriptions.removeAll()
    }
    
    private func handle(events: EventsBunch) {
        for event in events.middlewareEvents {
            switch event.value {
            case let .fileLocalUsage(eventData):
                data?.node.localBytesUsage = Int64(clamping: eventData.localBytesUsage)
            case let .fileSpaceUsage(eventData):
                guard let spaceIndex = data?.spaces.firstIndex(where: { $0.spaceID == eventData.spaceID }) else { continue }
                data?.spaces[spaceIndex].bytesUsage = Int64(clamping: eventData.bytesUsage)
            case let .fileLimitUpdated(eventData):
                data?.node.bytesLimit = Int64(clamping: eventData.bytesLimit)
            default:
                break
            }
        }
    }
}
