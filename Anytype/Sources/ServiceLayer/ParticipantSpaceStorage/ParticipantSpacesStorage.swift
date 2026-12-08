import Foundation
@preconcurrency import Combine
import Services
import AnytypeCore
import AsyncAlgorithms

protocol ParticipantSpacesStorageProtocol: AnyObject, Sendable {
    var allParticipantSpaces: [ParticipantSpaceViewData] { get }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> { get }
    var spaceSharingInfo: SpaceSharingInfo? { get }

    func startSubscription() async
    func stopSubscription() async
}

extension ParticipantSpacesStorageProtocol {

    var activeParticipantSpaces: [ParticipantSpaceViewData] {
        allParticipantSpaces.filter(\.spaceView.isActive)
    }

    var activeParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        allParticipantSpacesPublisher.map {
            $0.filter { $0.spaceView.isActive || $0.spaceView.isJoining }
        }
            .removeDuplicates()
            .eraseToAnyPublisher()
    }

    var activeOrLoadingParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        allParticipantSpacesPublisher.map {
            $0.filter { $0.spaceView.isActive || $0.spaceView.isLoading }
        }
        .removeDuplicates()
        .eraseToAnyPublisher()
    }

    func participantSpaceView(spaceId: String) -> ParticipantSpaceViewData? {
        allParticipantSpaces.first { $0.spaceView.targetSpaceId == spaceId }
    }

    func participantSpaceViewPublisher(spaceId: String) -> AnyPublisher<ParticipantSpaceViewData, Never> {
        allParticipantSpacesPublisher
            .compactMap { $0.first { $0.spaceView.targetSpaceId == spaceId } }
            .removeDuplicates()
            .eraseToAnyPublisher()
    }
}

actor ParticipantSpacesStorage: ParticipantSpacesStorageProtocol {

    // MARK: - DI

    private let spaceViewsStorage: any SpaceViewsStorageProtocol
    private let participantsStorage: any ParticipantsStorageProtocol
    private let serverConfigurationStorage: any ServerConfigurationStorageProtocol
    private nonisolated let profileStorage: any ProfileStorageProtocol

    private var subscription: Task<Void, Never>?
    private var generation: UUID?
    private nonisolated let allParticipantSpacesStorage = AtomicPublishedStorage<[ParticipantSpaceViewData]>([])

    // MARK: - Public

    nonisolated var allParticipantSpaces: [ParticipantSpaceViewData] { allParticipantSpacesStorage.value }
    nonisolated var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        allParticipantSpacesStorage.publisher.removeDuplicates().eraseToAnyPublisher()
    }

    init() {
        spaceViewsStorage = Container.shared.spaceViewsStorage()
        participantsStorage = Container.shared.participantsStorage()
        serverConfigurationStorage = Container.shared.serverConfigurationStorage()
        profileStorage = Container.shared.profileStorage()
    }

    init(
        spaceViewsStorage: any SpaceViewsStorageProtocol,
        participantsStorage: any ParticipantsStorageProtocol,
        serverConfigurationStorage: any ServerConfigurationStorageProtocol,
        profileStorage: any ProfileStorageProtocol
    ) {
        self.spaceViewsStorage = spaceViewsStorage
        self.participantsStorage = participantsStorage
        self.serverConfigurationStorage = serverConfigurationStorage
        self.profileStorage = profileStorage
    }

    deinit {
        subscription?.cancel()
    }

    nonisolated var spaceSharingInfo: SpaceSharingInfo? {
        guard let sharedSpacesLimit = profileStorage.profile.sharedSpacesLimit else { return nil }
        let sharedSpacesCount = allParticipantSpaces.filter { $0.spaceView.isActive && $0.spaceView.isShared && $0.isOwner }.count
        return SpaceSharingInfo(sharedSpacesLimit: sharedSpacesLimit, sharedSpacesCount: sharedSpacesCount)
    }

    func startSubscription() async {
        guard !Task.isCancelled, subscription == nil else { return }
        let current = UUID()
        generation = current
        allParticipantSpacesStorage.value = []

        subscription = Task.detached { [weak self, spaceViewsStorage, participantsStorage] in
            for await (spaces, participants) in combineLatest(spaceViewsStorage.allSpaceViewsPublisher.values, participantsStorage.participantsSequence) {
                guard !Task.isCancelled else { break }
                await self?.updateData(spaces: spaces, participants: participants, generation: current)
            }
            await self?.finishSubscription(generation: current)
        }
    }

    func stopSubscription() async {
        // Retire the generation and its published snapshot before waiting.
        // A new start may enter while this original consumer is draining.
        generation = nil
        let retiring = subscription
        subscription = nil
        allParticipantSpacesStorage.value = []
        retiring?.cancel()
        await retiring?.value
        // Do not clear or detach a replacement subscription after this await.
    }

    // MARK: - Private

    private func updateData(spaces: [SpaceView], participants: [Participant], generation current: UUID) {
        guard !Task.isCancelled, generation == current else { return }
        allParticipantSpacesStorage.value = spaces.compactMap { space in
            let participant = participants.first(where:  { $0.spaceId == space.targetSpaceId })
            let permissions = SpacePermissions(
                spaceView: space,
                participant: participant,
                isLocalMode: serverConfigurationStorage.currentConfiguration().middlewareNetworkMode == .localOnly
            )
            return ParticipantSpaceViewData(
                spaceView: space,
                participant: participant,
                permissions: permissions
            )
        }
    }

    private func finishSubscription(generation current: UUID) {
        guard generation == current else { return }
        generation = nil
        subscription = nil
    }
}
