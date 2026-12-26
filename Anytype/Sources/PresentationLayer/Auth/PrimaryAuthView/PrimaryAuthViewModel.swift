import SwiftUI
import Services
import AnytypeCore

@MainActor
@Observable
final class PrimaryAuthViewModel {

    var createAccountTaskId: String?
    var inProgress = false
    var errorText: String? {
        didSet { showError = errorText.isNotNil }
    }
    var showError: Bool = false

    // MARK: - State
    @ObservationIgnored
    private let state = JoinFlowState()
    @ObservationIgnored private var completedAccountID: String?
    @ObservationIgnored @Injected(\.basicUserInfoStorage)
    private var userInfo: any BasicUserInfoStorageProtocol

    // MARK: - Private
    @ObservationIgnored
    private weak var output: (any PrimaryAuthOutput)?

    @ObservationIgnored @Injected(\.serverConfigurationStorage)
    private var serverConfigurationStorage: any ServerConfigurationStorageProtocol
    @ObservationIgnored @Injected(\.appActionStorage)
    private var appActionStorage: AppActionStorage
    @ObservationIgnored @Injected(\.authService)
    private var authService: any AuthServiceProtocol
    @ObservationIgnored @Injected(\.seedService)
    private var seedService: any SeedServiceProtocol
    @ObservationIgnored @Injected(\.usecaseService)
    private var usecaseService: any UsecaseServiceProtocol
    @ObservationIgnored @Injected(\.workspaceService)
    private var workspaceService: any WorkspaceServiceProtocol
    @ObservationIgnored @Injected(\.pushNotificationsPermissionService)
    private var pushNotificationsPermissionService: any PushNotificationsPermissionServiceProtocol

    init(output: (any PrimaryAuthOutput)?) {
        self.output = output
    }

    // MARK: - Public

    func onAppear() {
        AnytypeAnalytics.instance().logMainAuthScreenShow()
    }

    func startAppActionSubscription() async {
        for await action in appActionStorage.$action.values {
            guard let action else { continue }

            if (try? handleAppAction(action: action)).isNotNil {
                appActionStorage.action = nil
            }
        }
    }
    
    func onJoinButtonTap() {
        guard !inProgress, createAccountTaskId == nil else { return }
        createAccountTaskId = UUID().uuidString
    }
    
    func onLoginButtonTap() {
        output?.onLoginSelected()
    }
    
    func onSettingsButtonTap() {
        output?.onSettingsSelected()
    }
    
    func onDebugMenuTap() {
        output?.onDebugMenuSelected()
    }

    // MARK: - Create account step
    
    func createAccount() async {
        defer { createAccountTaskId = nil }
        AnytypeAnalytics.instance().logStartCreateAccount()
        inProgress = true
        
        do {
            if let completedAccountID {
                // Back from the original Join flow may only resume that same vault.
                guard userInfo.usersId.utf8.elementsEqual(completedAccountID.utf8) else {
                    throw OriginalAuthFlowError.busy
                }
                try seedService.verifyEnrollmentSeed(state.mnemonic)
                onSuccess()
                return
            }
            guard userInfo.usersId.isEmpty else { throw OriginalAuthFlowError.busy }
            if state.mnemonic.isEmpty {
                state.mnemonic = try await authService.createWallet()
            }
            try Task.checkCancellation()
            guard userInfo.usersId.isEmpty else { throw OriginalAuthFlowError.busy }
            // AccountCreate publishes userId before subscriptions finish. Never start
            // that RPC until the original Keychain can read this wallet back.
            try seedService.persistEnrollmentSeed(state.mnemonic)
            try Task.checkCancellation()
            let iconOption = IconColorStorage.randomOption()
            let account = try await authService.createAccount(
                name: "",
                iconOption: iconOption,
                imagePath: ""
            )
            guard !account.id.isEmpty, userInfo.usersId.utf8.elementsEqual(account.id.utf8) else {
                throw OriginalAuthFlowError.busy
            }
            completedAccountID = account.id
            await pushNotificationsPermissionService.registerForRemoteNotificationsIfNeeded()
            try await setDefaultSpaceInfo(account.info.accountSpaceId, iconOption: iconOption)
            try Task.checkCancellation()
            guard userInfo.usersId.utf8.elementsEqual(account.id.utf8) else {
                throw OriginalAuthFlowError.busy
            }
            try seedService.verifyEnrollmentSeed(state.mnemonic)
            
            PinkhaSampleChannelInstaller.shared.addForNewAccount()
            onSuccess()
        } catch {
            createAccountError(error)
        }
    }
    
    private func setDefaultSpaceInfo(_ spaceId: String, iconOption: Int) async throws {
        guard spaceId.isNotEmpty else { return }
        _ = try? await usecaseService.setObjectImportDefaultUseCase(spaceId: spaceId)
        try? await workspaceService.workspaceSetDetails(
            spaceId: spaceId,
            details: [.name(Loc.myFirstSpace), .iconOption(iconOption)]
        )
    }
    
    private func onSuccess() {
        inProgress = false
        output?.onJoinSelected(state: state)
    }
    
    private func createAccountError(_ error: some Error) {
        inProgress = false
        errorText = error.localizedDescription
    }
    
    private func handleAppAction(action: AppAction) throws {
        switch action {
        case .createObjectFromQuickAction:
            throw AuthViewModelError.unsupportedAppAction
        case .deepLink(let deeplink, _):
            switch deeplink {
            case .networkConfig(let config):
                try updateNetworkConfig(config)
            case .quickCapture, .showSharingExtension, .galleryImport, .invite, .object, .membership, .hi, .chatMessage:
                throw AuthViewModelError.unsupportedAppAction
            }
        }
    }
    
    private func updateNetworkConfig(_ config: String) throws {
        try serverConfigurationStorage.addConfiguration(fileBase64Content: config, setupAsCurrent: true)
        AnytypeAnalytics.instance().logUploadNetworkConfiguration()
        AnytypeAnalytics.instance().logSelectNetwork(type: .selfHost, route: .deeplink)
    }
}
