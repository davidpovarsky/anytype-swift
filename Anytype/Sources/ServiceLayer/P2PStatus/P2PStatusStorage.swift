import Combine
import Services
import AnytypeCore
import ProtobufMessages

protocol P2PStatusStorageProtocol: Sendable {
    func statusPublisher(spaceId: String) -> AnyPublisher<P2PStatusInfo, Never>
    
    func startSubscription() async
    func stopSubscriptionAndClean() async
}

actor P2PStatusStorage: P2PStatusStorageProtocol, Sendable {
    
    private struct RegistrationState {
        var isCancelled = false
        // A weak handle avoids a cycle through the registered event closure.
        weak var cancellable: AnyCancellable?
    }

    private let storage = AtomicPublishedStorage([String: P2PStatusInfo]())
    private let registerHandler: @Sendable (@escaping @Sendable (EventsBunch) async -> Void) async -> AnyCancellable
    private var registration: AtomicStorage<RegistrationState>?
    private var subscription: AnyCancellable?

    init() {
        registerHandler = { handler in
            await EventBunchSubscribtion.default.addHandlerAwaiting(handler)
        }
    }

    // The same original event boundary can be suspended deterministically in tests.
    init(registerHandler: @escaping @Sendable (@escaping @Sendable (EventsBunch) async -> Void) async -> AnyCancellable) {
        self.registerHandler = registerHandler
    }
    
    nonisolated func statusPublisher(spaceId: String) -> AnyPublisher<P2PStatusInfo, Never> {
        storage.publisher
            .compactMap { $0[spaceId] }
            .eraseToAnyPublisher()
    }
    
    func startSubscription() async {
        guard !Task.isCancelled else { return }

        let next = AtomicStorage(RegistrationState())
        let previous = registration
        registration = next
        if let previous {
            Self.cancel(previous)
        }
        subscription = nil

        await withTaskCancellationHandler {
            let registered = await registerHandler { [weak self] events in
                await self?.handle(events: events, registration: next)
            }

            // Registration suspends this actor. A stop or later start owns the
            // state now, so an older completion must only cancel its own handle.
            guard registration === next else {
                registered.cancel()
                return
            }

            let canInstall = next.access { state in
                guard !state.isCancelled, !Task.isCancelled else {
                    state.isCancelled = true
                    return false
                }
                state.cancellable = registered
                return true
            }
            guard canInstall else {
                registered.cancel()
                storage.value = [:]
                return
            }
            subscription = registered
        } onCancel: {
            Self.cancel(next)
        }
    }
    
    func stopSubscriptionAndClean() async {
        // Cleanup is also valid before a pending registration returns, or after
        // a cancelled start that never installed a handle.
        let previous = registration
        registration = nil
        if let previous {
            Self.cancel(previous)
        }
        subscription = nil
        storage.value = [:]
    }
    
    // MARK: - Private
    
    nonisolated private static func cancel(_ registration: AtomicStorage<RegistrationState>) {
        let cancellable = registration.access { state in
            state.isCancelled = true
            let cancellable = state.cancellable
            state.cancellable = nil
            return cancellable
        }
        // Combine cancellation can invoke arbitrary code. Do not hold the
        // registration lock while cancelling or publishing.
        cancellable?.cancel()
    }

    private func handle(events: EventsBunch, registration: AtomicStorage<RegistrationState>) {
        for event in events.middlewareEvents {
            guard self.registration === registration, !registration.value.isCancelled else { return }
            switch event.value {
            case .p2PStatusUpdate(let update):
                storage.value[update.spaceID] = update
            default:
                break
            }
        }
    }
}
