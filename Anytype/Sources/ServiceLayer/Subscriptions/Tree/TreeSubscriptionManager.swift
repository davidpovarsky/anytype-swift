import Foundation
import Services
@preconcurrency import Combine

protocol TreeSubscriptionManagerProtocol: AnyObject, Sendable {
    var detailsPublisher: AnyPublisher<[ObjectDetails], Never> { get }
    func startOrUpdateSubscription(spaceId: String, objectIds: [String]) async -> Bool
    func stopAllSubscriptions() async
}

actor TreeSubscriptionManager: TreeSubscriptionManagerProtocol {
    
    private let subscriptionDataBuilder: any TreeSubscriptionDataBuilderProtocol
    private let subscriptionStorageProvider: (any SubscriptionStorageProviderProtocol)?
    private let subscriptionStorage: any SubscriptionStorageProtocol
    
    private var objectIds: [String] = []
    private var subscriptionStarted: Bool = false
    private let detailsSubject = PassthroughSubject<[ObjectDetails], Never>()
    private var mutationInProgress = false
    private var mutationWaiters: [CheckedContinuation<Void, Never>] = []
    
    nonisolated let detailsPublisher: AnyPublisher<[ObjectDetails], Never>
    
    init() {
        let builder = Container.shared.treeSubscriptionDataBuilder()
        let provider = Container.shared.subscriptionStorageProvider()
        let storage = provider.createSubscriptionStorage(subId: builder.subscriptionId)
        self.init(subscriptionDataBuilder: builder, subscriptionStorage: storage, subscriptionStorageProvider: provider)
    }
    
    init(
        subscriptionDataBuilder: any TreeSubscriptionDataBuilderProtocol,
        subscriptionStorage: any SubscriptionStorageProtocol,
        subscriptionStorageProvider: (any SubscriptionStorageProviderProtocol)? = nil
    ) {
        self.subscriptionDataBuilder = subscriptionDataBuilder
        self.subscriptionStorageProvider = subscriptionStorageProvider
        self.subscriptionStorage = subscriptionStorage
        detailsPublisher = subscriptionStorage.statePublisher
            .map { $0.items }
            .merge(with: detailsSubject)
            .map { $0.filter(\.isNotDeletedAndSupportedForOpening) }
            .eraseToAnyPublisher()
    }
    
    // MARK: - TreeSubscriptionDataBuilderProtocol
    
    func startOrUpdateSubscription(spaceId: String, objectIds newObjectIds: [String]) async -> Bool {
        guard !Task.isCancelled else { return false }
        await beginMutation()
        defer { endMutation() }
        guard !Task.isCancelled else { return false }
        
        let newObjectIdsSet = Set(newObjectIds)
        let objectIdsSet = Set(objectIds)
        guard objectIdsSet != newObjectIdsSet || !subscriptionStarted else { return false }
        
        do {
            if newObjectIds.isEmpty {
                try await subscriptionStorage.stopSubscription()
            } else {
                let subscriptionData = subscriptionDataBuilder.build(spaceId: spaceId, objectIds: newObjectIds)
                try await subscriptionStorage.startOrUpdateSubscription(data: subscriptionData)
            }
        } catch {
            // The original storage retains the prior subscription on RPC failure.
            // Keep its acknowledged request so this request can be retried.
            return false
        }
        
        objectIds = newObjectIds
        subscriptionStarted = true
        if newObjectIds.isEmpty {
            detailsSubject.send([])
        }
        return true
    }
    
    func stopAllSubscriptions() async {
        await beginMutation()
        defer { endMutation() }
        
        try? await subscriptionStorage.stopSubscription()
        objectIds.removeAll()
        subscriptionStarted = false
    }
    
    // Keep mutation order across the original storage's suspension points.
    // Actor isolation alone permits a later stop/update to overtake an RPC.
    private func beginMutation() async {
        guard mutationInProgress else {
            mutationInProgress = true
            return
        }
        await withCheckedContinuation { mutationWaiters.append($0) }
    }
    
    private func endMutation() {
        if mutationWaiters.isEmpty {
            mutationInProgress = false
        } else {
            mutationWaiters.removeFirst().resume()
        }
    }
}
