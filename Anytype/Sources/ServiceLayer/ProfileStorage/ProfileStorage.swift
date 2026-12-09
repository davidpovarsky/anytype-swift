import Foundation
import Combine
import Services
import AnytypeCore

protocol ProfileStorageProtocol: AnyObject, Sendable {
    var profile: Profile { get }
    var profilePublisher: AnyPublisher<Profile, Never> { get }
    
    func startSubscription() async
    func stopSubscription() async
}

actor ProfileStorage: ProfileStorageProtocol {
    
    // MARK: - DI
    
    private let subscriptionService: any SingleObjectSubscriptionServiceProtocol
    private let accountManager: any AccountManagerProtocol

    private let subId = "ProfileStorage-\(UUID().uuidString)"
    private nonisolated let storage = AtomicPublishedStorage(Profile(id: "", name: "", icon: .object(.profile(.placeholder)), sharedSpacesLimit: nil))
    private var session: Session?

    private struct Session: Sendable {
        let id = UUID()
        let accountId: String
        let spaceId: String
        let objectId: String

        init(account: AccountData) {
            accountId = account.id
            spaceId = account.info.techSpaceId
            objectId = account.info.profileObjectID
        }

        func matches(_ account: AccountData) -> Bool {
            accountId.utf8.elementsEqual(account.id.utf8)
                && spaceId.utf8.elementsEqual(account.info.techSpaceId.utf8)
                && objectId.utf8.elementsEqual(account.info.profileObjectID.utf8)
        }
    }

    // MARK: - Public

    nonisolated var profile: Profile { storage.value }
    nonisolated var profilePublisher: AnyPublisher<Profile, Never> { storage.publisher.eraseToAnyPublisher() }
    
    init() {
        subscriptionService = Container.shared.singleObjectSubscriptionService()
        accountManager = Container.shared.accountManager()
    }

    init(
        subscriptionService: any SingleObjectSubscriptionServiceProtocol,
        accountManager: any AccountManagerProtocol
    ) {
        self.subscriptionService = subscriptionService
        self.accountManager = accountManager
    }
    
    func startSubscription() async {
        guard !Task.isCancelled else { return }

        // Read the account once so the original request cannot mix targets from
        // different snapshots. The original LoginStateService drains startup
        // before stopping the underlying subscription.
        let current = Session(account: accountManager.account)
        session = current
        clearProfile()

        await subscriptionService.startSubscription(
            subId: subId,
            spaceId: current.spaceId,
            objectId: current.objectId,
            additionalKeys: [.sharedSpacesLimit]
        ) { [weak self] details in
            await self?.receive(details, for: current)
        }

        if Task.isCancelled, session?.id == current.id {
            session = nil
            clearProfile()
        }
    }
    
    func stopSubscription() async {
        // Invalidate before the original stop can suspend. A retained callback
        // must not republish this account while its subscription is retiring.
        session = nil
        clearProfile()
        await subscriptionService.stopSubscription(subId: subId)
    }

    private func receive(_ details: ObjectDetails, for current: Session) {
        guard !Task.isCancelled, session?.id == current.id else { return }
        guard current.matches(accountManager.account) else {
            session = nil
            clearProfile()
            return
        }
        guard details.id.utf8.elementsEqual(current.objectId.utf8) else { return }

        storage.value = Profile(
            id: details.id,
            name: details.name,
            icon: details.objectIconImage,
            sharedSpacesLimit: details.sharedSpacesLimit
        )
    }

    private func clearProfile() {
        storage.value = Profile(id: "", name: "", icon: .object(.profile(.placeholder)), sharedSpacesLimit: nil)
    }
}
