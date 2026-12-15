import SwiftUI
import ProtobufMessages
import AnytypeCore
import Services

@MainActor
@Observable
final class SettingsViewModel {
    
    // MARK: - DI

    @ObservationIgnored
    private var accountManager: any AccountManagerProtocol

    @ObservationIgnored @Injected(\.singleObjectSubscriptionService)
    private var subscriptionService: any SingleObjectSubscriptionServiceProtocol
    @ObservationIgnored @Injected(\.objectActionsService)
    private var objectActionsService: any ObjectActionsServiceProtocol
    @ObservationIgnored @Injected(\.membershipStatusStorage)
    private var membershipStatusStorage: any MembershipStatusStorageProtocol
    @ObservationIgnored @Injected(\.profileStorage)
    private var profileStorage: any ProfileStorageProtocol
    @ObservationIgnored @Injected(\.pushNotificationsSystemSettingsBroadcaster)
    private var pushNotificationsSystemSettingsBroadcaster: any PushNotificationsSystemSettingsBroadcasterProtocol

    @ObservationIgnored
    private weak var output: (any SettingsModuleOutput)?
    
    // MARK: - State

    @ObservationIgnored
    private var profileNameDebounceTask: Task<Void, Never>?
    @ObservationIgnored
    private var profileDataLoaded: Bool = false
    @ObservationIgnored
    private let subAccountId = "SettingsAccount-\(UUID().uuidString)"
    @ObservationIgnored
    private let profileAccount: AccountData
    @ObservationIgnored
    private let profileAccountLifetime: EditorDocumentWriteLifetime?
    @ObservationIgnored
    private let profileAccountToken: EditorDocumentWriteLifetime.Token?

    let canShowMemberhip: Bool
    let canDeleteVault: Bool

    var profileName: String = ""
    var profileIcon: Icon?
    var membership: MembershipStatus = .empty
    var notificationsDenied = false
    var notificationsNotDetermined = false

    var notificationsStatusText: String {
        notificationsDenied ? Loc.disabled : ""
    }

    var notificationsNeedsAttention: Bool {
        notificationsNotDetermined
    }

    var anyNameBadgeState: AnyNameBadgeState {
        membership.anyNameBadgeState(accountId: accountManager.account.id)
    }

    init(output: some SettingsModuleOutput) {
        self.output = output
        
        accountManager = Container.shared.accountManager.resolve()
        profileAccount = accountManager.account
        profileAccountLifetime = accountManager.editorWriteLifetime
        profileAccountToken = profileAccountLifetime?.token()
        canShowMemberhip = accountManager.account.allowMembership
        
        let configurationStorage = Container.shared.serverConfigurationStorage.resolve()
        canDeleteVault = !configurationStorage.currentConfiguration().isLocalOnly
    }
    
    func onAppear() {
        AnytypeAnalytics.instance().logScreenSettingsAccount()
    }
    
    func onAccountDataTap() {
        output?.onAccountDataSelected()
    }
    
    func onDebugMenuTap() {
        output?.onDebugMenuSelected()
    }
    
    func onAppearanceTap() {
        output?.onAppearanceSelected()
    }
    
    func onNotificationsTap() {
        output?.onNotificationsSelected()
    }
    
    func onFileStorageTap() {
        output?.onFileStorageSelected()
    }
    
    func onMySitesTap() {
        output?.onMySitesSelected()
    }
    
    func onExterimentapTap() {
        output?.onExperimentalSelected()
    }
    
    func onAboutTap() {
        output?.onAboutSelected()
    }
    
    func onChangeIconTap() {
        output?.onChangeIconSelected(objectId: accountManager.account.info.profileObjectID, spaceId: accountManager.account.info.techSpaceId)
    }
    
    func onSpacesTap() {
        output?.onSpacesSelected()
    }
    
    func onMembershipTap() {
        output?.onMembershipSelected()
    }

    func onAnyIdBadgeTap() {
        output?.onAnyIdBadgeTapped()
    }

    func onQRCodeTap() {
        output?.onProfileQRCodeSelected()
    }
    
    func onLogoutTap() {
        output?.onLogoutSelected()
    }
    
    func onDeleteAccountTap() {
        output?.onDeleteAccountSelected()
    }
    
    func startSubscriptions() async {
        async let membershipSub: () = membershipSubscriotion()
        async let profileSub: () = profileSubscription()
        async let notificationsSub: () = notificationsStatusSubscription()
        _ = await (membershipSub, profileSub, notificationsSub)
    }
    
    // MARK: - Private
    
    private func membershipSubscriotion() async {
        for await newMembership in membershipStatusStorage.statusPublisher.values {
            membership = newMembership
        }
    }
    
    private func profileSubscription() async {
        for await profile in profileStorage.profilePublisher.values {
            handleProfileDetails(profile: profile)
        }
    }

    private func notificationsStatusSubscription() async {
        for await status in pushNotificationsSystemSettingsBroadcaster.statusStream {
            notificationsDenied = status.isDenied
            notificationsNotDetermined = status.isNotDetermined
        }
    }

    private func handleProfileDetails(profile: Profile) {
        guard isProfileContextCurrent,
              profile.id.utf8.elementsEqual(profileAccount.info.profileObjectID.utf8) else { return }
        profileIcon = profile.icon

        if !profileDataLoaded {
            profileName = profile.name
            profileDataLoaded = true
        }
    }

    func onProfileNameChange() {
        profileNameDebounceTask?.cancel()
        guard profileDataLoaded, isProfileContextCurrent else { return }
        let name = profileName

        profileNameDebounceTask = Task { [weak self] in
            try? await Task.sleep(for: .milliseconds(300))
            guard !Task.isCancelled, let self, isProfileContextCurrent else { return }
            await updateProfileName(name: name)
        }
    }

    /// A retained Settings screen belongs to the account that created it.
    /// The original account lifetime also rejects logout/login ABA transitions.
    private var isProfileContextCurrent: Bool {
        let current = accountManager.account
        guard !profileAccount.id.isEmpty, !profileAccount.info.profileObjectID.isEmpty,
              profileAccount.id.utf8.elementsEqual(current.id.utf8),
              profileAccount.info.profileObjectID.utf8.elementsEqual(current.info.profileObjectID.utf8),
              profileAccount.info.techSpaceId.utf8.elementsEqual(current.info.techSpaceId.utf8),
              profileAccount.info.networkId.utf8.elementsEqual(current.info.networkId.utf8) else { return false }
        if let profileAccountLifetime {
            guard let profileAccountToken else { return false }
            return profileAccountLifetime.isCurrent(profileAccountToken)
        }
        return true
    }

    private func updateProfileName(name: String) async {
        guard isProfileContextCurrent else { return }
        let binding: InvocationDispatchBinding?
        if let profileAccountLifetime, let profileAccountToken {
            binding = EditorDocumentWriteCapture(
                source: profileAccountLifetime, token: profileAccountToken
            ).accountDispatchBinding()
        } else {
            binding = InvocationDispatchContext.binding
        }
        try? await InvocationDispatchContext.$binding.withValue(binding) {
            try await objectActionsService.updateBundledDetails(
                contextID: profileAccount.info.profileObjectID,
                details: [.name(name)]
            )
        }
    }
}
