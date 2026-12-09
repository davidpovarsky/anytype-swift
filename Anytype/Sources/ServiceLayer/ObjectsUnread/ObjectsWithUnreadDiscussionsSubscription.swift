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
    private var generation: UUID?
    private var stopTask: Task<Void, Never>?
    private var stopGeneration: UUID?
    private var requiresStopRetry = false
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
        guard !Task.isCancelled else { return }
        // A newer consumer cannot reuse the original storage before its prior
        // registration has drained and its unsubscribe has actually returned.
        while let stopping = stopTask {
            await stopping.value
        }
        guard !Task.isCancelled, !requiresStopRetry, participantsTask == nil else { return }
        let current = UUID()
        generation = current
        participantsTask = Task { [weak self, participantsStorage] in
            for await participants in participantsStorage.participantsSequence {
                guard !Task.isCancelled else { return }
                await self?.applyParticipants(Set(participants.map(\.id)), generation: current)
            }
        }
    }

    func stopSubscription() async {
        if let stopping = stopTask {
            await stopping.value
            return
        }
        // Retire publication before suspension. Joining only this captured
        // consumer also drains any original registration it already issued.
        generation = nil
        let retired = participantsTask
        participantsTask = nil
        retired?.cancel()
        currentParticipantIds = []
        lastObservedItems = []
        subscriptionStarted = false
        lastEmittedAggregate = nil
        unreadBySpaceStream.send([:])

        let current = UUID()
        stopGeneration = current
        let stopping = Task<Void, Never> { [weak self, storage] in
            await retired?.value
            let succeeded: Bool
            do {
                try await storage.stopSubscription()
                succeeded = true
            } catch {
                succeeded = false
            }
            await self?.finishStop(generation: current, succeeded: succeeded)
        }
        stopTask = stopping
        await stopping.value
    }

    // MARK: - Private

    private func applyParticipants(_ ids: Set<String>, generation current: UUID) async {
        guard generation == current, !Task.isCancelled else { return }
        guard currentParticipantIds != ids || (!subscriptionStarted && !ids.isEmpty) else { return }
        currentParticipantIds = ids

        if subscriptionStarted {
            emitAggregate()
        } else {
            // Preserve the original initial-empty behavior. A failed nonempty
            // request remains retryable on the next identical participant set.
            guard !ids.isEmpty else { return }
            do {
                try await storage.startOrUpdateSubscription(
                    data: subscriptionBuilder.build()
                ) { [weak self] state in
                    await self?.handleState(state, generation: current)
                }
                guard generation == current, !Task.isCancelled else { return }
                subscriptionStarted = true
            } catch {
                // The original storage did not acknowledge this registration.
                // Leave it uncommitted; no timer or replacement RPC is invented.
            }
        }
    }

    private func handleState(_ state: SubscriptionStorageState, generation current: UUID) {
        guard generation == current else { return }
        lastObservedItems = state.items
        emitAggregate()
    }

    private func finishStop(generation current: UUID, succeeded: Bool) {
        guard stopGeneration == current else { return }
        // A failed unsubscribe may leave the original storage's cached request
        // live. An explicit stop retry must succeed before a fresh consumer.
        requiresStopRetry = !succeeded
        stopGeneration = nil
        stopTask = nil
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
