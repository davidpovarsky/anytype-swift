import Foundation
import Services
import AsyncTools

protocol ObjectsWithUnreadDiscussionsSubscriptionProtocol: AnyObject, Sendable {
    var unreadBySpaceSequence: AnyAsyncSequence<[String: SpaceDiscussionsUnreadInfo]> { get async }
    var snapshot: [String: SpaceDiscussionsUnreadInfo] { get async }
    func startSubscription() async
    func stopSubscription() async
}

actor ObjectsWithUnreadDiscussionsSubscription: ObjectsWithUnreadDiscussionsSubscriptionProtocol {

    private let subscriptionBuilder: any ObjectsWithUnreadDiscussionsSubscriptionBuilderProtocol
    private let subscriptionStorageProvider: (any SubscriptionStorageProviderProtocol)?
    private let participantsStorage: any ParticipantsStorageProtocol
    private let storage: any SubscriptionStorageProtocol

    private let unreadBySpaceStream = AsyncToManyStream<[String: SpaceDiscussionsUnreadInfo]>()

    private var participantsTask: Task<Void, Never>?
    private var currentParticipantIds: Set<String> = []
    private var lastObservedItems: [ObjectDetails] = []
    private var lastEmittedAggregate: [String: SpaceDiscussionsUnreadInfo]?
    private var subscriptionStarted = false

    init() {
        let builder = ObjectsWithUnreadDiscussionsSubscriptionBuilder()
        let provider = Container.shared.subscriptionStorageProvider()
        let participants = Container.shared.participantsStorage()
        self.init(
            subscriptionBuilder: builder,
            subscriptionStorage: provider.createSubscriptionStorage(subId: builder.subscriptionId),
            participantsStorage: participants,
            subscriptionStorageProvider: provider
        )
    }

    init(
        subscriptionBuilder: any ObjectsWithUnreadDiscussionsSubscriptionBuilderProtocol,
        subscriptionStorage: any SubscriptionStorageProtocol,
        participantsStorage: any ParticipantsStorageProtocol,
        subscriptionStorageProvider: (any SubscriptionStorageProviderProtocol)? = nil
    ) {
        self.subscriptionBuilder = subscriptionBuilder
        self.subscriptionStorageProvider = subscriptionStorageProvider
        self.participantsStorage = participantsStorage
        self.storage = subscriptionStorage
    }

    var unreadBySpaceSequence: AnyAsyncSequence<[String: SpaceDiscussionsUnreadInfo]> {
        unreadBySpaceStream.subscribe([:]).eraseToAnyAsyncSequence()
    }

    var snapshot: [String: SpaceDiscussionsUnreadInfo] {
        lastEmittedAggregate ?? [:]
    }

    func startSubscription() async {
        participantsTask = Task { [weak self, participantsStorage] in
            for await participants in participantsStorage.participantsSequence {
                await self?.applyParticipants(Set(participants.map(\.id)))
            }
        }
    }

    func stopSubscription() async {
        participantsTask?.cancel()
        participantsTask = nil
        try? await storage.stopSubscription()
        currentParticipantIds = []
        lastObservedItems = []
        subscriptionStarted = false
        lastEmittedAggregate = nil
        unreadBySpaceStream.send([:])
    }

    // MARK: - Private

    private func applyParticipants(_ ids: Set<String>) async {
        guard currentParticipantIds != ids else { return }
        currentParticipantIds = ids

        if subscriptionStarted {
            emitAggregate()
        } else {
            subscriptionStarted = true
            try? await storage.startOrUpdateSubscription(
                data: subscriptionBuilder.build()
            ) { [weak self] state in
                await self?.handleState(state)
            }
        }
    }

    private func handleState(_ state: SubscriptionStorageState) {
        lastObservedItems = state.items
        emitAggregate()
    }

    private func emitAggregate() {
        let aggregate = ObjectsWithUnreadDiscussionsAggregator.aggregate(
            items: lastObservedItems,
            myParticipantIds: currentParticipantIds
        )
        guard aggregate != lastEmittedAggregate else { return }
        lastEmittedAggregate = aggregate
        unreadBySpaceStream.send(aggregate)
    }
}
