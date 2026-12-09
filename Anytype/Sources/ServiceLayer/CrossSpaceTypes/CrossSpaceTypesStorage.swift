import Foundation
import Services
import AsyncTools
import AsyncAlgorithms

// All type objects across all spaces, filled by one vault-wide subscription.
// Resolves type captions for cross-space search results - never fetch types
// per space or per row.
protocol CrossSpaceTypesStorageProtocol: AnyObject, Sendable {
    var allTypesSequence: AnyAsyncSequence<[ObjectDetails]> { get async }
    func startSubscription() async
    func stopSubscription() async
}

actor CrossSpaceTypesStorage: CrossSpaceTypesStorageProtocol {

    private let subscriptionBuilder: any CrossSpaceTypesSubscriptionBuilderProtocol
    private let subscriptionStorageProvider: any SubscriptionStorageProviderProtocol
    private let subscriptionStorage: any SubscriptionStorageProtocol

    private let allTypesStream = AsyncToManyStream<[ObjectDetails]>()
    private var generation: UUID?
    private var registration: Task<Bool, Never>?
    private var stopping: (id: UUID, task: Task<Bool, Never>)?
    private var requiresStop = false

    var allTypesSequence: AnyAsyncSequence<[ObjectDetails]> {
        allTypesStream
            .subscribe([])
            .throttle(milliseconds: 300, latest: true)
            .removeDuplicates()
            .eraseToAnyAsyncSequence()
    }

    init() {
        self.subscriptionBuilder = Container.shared.crossSpaceTypesSubscriptionBuilder()
        self.subscriptionStorageProvider = Container.shared.subscriptionStorageProvider()
        self.subscriptionStorage = subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)
    }

    init(
        subscriptionBuilder: any CrossSpaceTypesSubscriptionBuilderProtocol,
        subscriptionStorageProvider: any SubscriptionStorageProviderProtocol
    ) {
        self.subscriptionBuilder = subscriptionBuilder
        self.subscriptionStorageProvider = subscriptionStorageProvider
        self.subscriptionStorage = subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)
    }

    func startSubscription() async {
        guard !Task.isCancelled else { return }

        if let retiring = stopping {
            let stopped = await retiring.task.value
            finishStopping(id: retiring.id, stopped: stopped)
        }
        // An unsuccessful stop leaves the original storage's cached query live.
        // Only an explicit stop retry may clear that barrier.
        guard !Task.isCancelled, stopping == nil, !requiresStop else { return }

        if let registration {
            _ = await registration.value
            return
        }
        guard generation == nil else { return }

        let current = UUID()
        generation = current
        allTypesStream.send([])
        let data = subscriptionBuilder.build()
        let registering = Task { [weak self, subscriptionStorage] in
            do {
                try await subscriptionStorage.startOrUpdateSubscription(data: data) { [weak self] state in
                    await self?.updateTypes(state, generation: current)
                }
                return true
            } catch {
                return false
            }
        }
        registration = registering
        let started = await withTaskCancellationHandler {
            await registering.value
        } onCancel: {
            registering.cancel()
        }

        guard generation == current else { return }
        registration = nil
        if !started || Task.isCancelled {
            generation = nil
            allTypesStream.send([])
            // A cancelled RPC may have committed before noticing cancellation.
            // Keep its storage closed to a replacement until stop acknowledges.
            if Task.isCancelled { requiresStop = true }
        }
    }

    func stopSubscription() async {
        // Invalidate callback authority and replay before the first suspension.
        // The original Login already drains startup; retain the same boundary
        // for a direct caller stopping during registration.
        generation = nil
        allTypesStream.send([])

        if let retiring = stopping {
            let stopped = await retiring.task.value
            finishStopping(id: retiring.id, stopped: stopped)
            return
        }

        requiresStop = true
        let pending = registration
        registration = nil
        pending?.cancel()
        let id = UUID()
        let retiring = Task { [subscriptionStorage] in
            _ = await pending?.value
            do {
                try await subscriptionStorage.stopSubscription()
                return true
            } catch {
                return false
            }
        }
        stopping = (id, retiring)
        let stopped = await retiring.value
        finishStopping(id: id, stopped: stopped)
    }

    private func updateTypes(_ state: SubscriptionStorageState, generation current: UUID) {
        guard !Task.isCancelled, generation == current else { return }
        allTypesStream.send(state.items)
    }

    private func finishStopping(id: UUID, stopped: Bool) {
        // Several callers can await the same cleanup. Its late waiter must not
        // retire a newly registered generation or a newer cleanup operation.
        guard stopping?.id == id else { return }
        stopping = nil
        requiresStop = !stopped
    }
}
