import SwiftUI
import AnytypeCore
import HanlinExternalBridgeUI
import PinkhaHanlinUI

struct SettingsView: View {

    @State private var model: SettingsViewModel
    @Environment(\.locale) private var locale
    @Environment(\.pinkhaHanlinBridgeWindowOwner) private var hanlinBridgeOwner
    @State private var showsHanlinSettings = false
    #if PINKHA_DUAL_ENGINE_RUNTIME
    @Environment(\.pinkhaEngineSettingsContext) private var engineSettingsContext
    @Environment(\.pinkhaEngineSettingsRequestHandler) private var engineSettingsRequestHandler
    #endif

    init(output: some SettingsModuleOutput) {
        _model = State(initialValue: SettingsViewModel(output: output))
    }

    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            titleBar

            ScrollView(showsIndicators: false) {
                VStack(spacing: 0) {

                    SettingsObjectHeader(
                        name: $model.profileName,
                        nameTitle: Loc.name,
                        iconImage: model.profileIcon,
                        onTap: { model.onChangeIconTap() }
                    )
                    
                    SectionHeaderView(title: Loc.application)

                    PinkhaHanlinLocalSettingsRows()
                    PinkhaMiniAppsSettingsRow()

                    if hanlinBridgeOwner != nil {
                        SettingsSectionItemView(
                            name: String(localized: "AI connection", table: "PinkhaMigration",
                                         bundle: .main, locale: locale),
                            imageAsset: .X24.experimentalFeatures,
                            onTap: { showsHanlinSettings = true }
                        )
                        .accessibilityIdentifier("hanlin.bridge.settings")
                    }

                    #if PINKHA_DUAL_ENGINE_RUNTIME
                    if let engineSettingsContext, let engineSettingsRequestHandler {
                        PinkhaEngineSettingsRows(context: engineSettingsContext,
                                                 onRequest: engineSettingsRequestHandler)
                    }
                    #endif

                    SettingsSectionItemView(
                        name: Loc.appearance,
                        imageAsset: .Settings.appearance,
                        onTap: { model.onAppearanceTap() }
                    )

                    SettingsSectionItemView(
                        name: Loc.notifications,
                        imageAsset: .Settings.notifications,
                        decoration: .arrow(text: model.notificationsStatusText, needAttention: model.notificationsNeedsAttention),
                        onTap: { model.onNotificationsTap() }
                    )

                    SettingsSectionItemView(
                        name: Loc.loginKey,
                        imageAsset: .Settings.keychainPhrase,
                        onTap: { model.onAccountDataTap() }
                    )
                    
                    if model.canShowMemberhip {
                        SettingsSectionItemView(
                            name: Loc.membership,
                            imageAsset: .Settings.membership,
                            decoration: model.membership.decoration,
                            onTap: { model.onMembershipTap() }
                        )
                    }
                    
                    SectionHeaderView(title: Loc.Settings.dataManagement)
                    
                    SettingsSectionItemView(
                        name: Loc.Spaces.title,
                        imageAsset: .Settings.spaces,
                        onTap: { model.onSpacesTap() }
                    )
                    
                    SettingsSectionItemView(
                        name: Loc.FileStorage.Local.title,
                        imageAsset: .Settings.fileStorage,
                        onTap: { model.onFileStorageTap() }
                    )
                    
                    SettingsSectionItemView(
                        name: Loc.mySites,
                        imageAsset: .Settings.mySites,
                        onTap: { model.onMySitesTap() }
                    )
                    
                    SectionHeaderView(title: Loc.misc)
                    
                    SettingsSectionItemView(
                        name: Loc.experimentalFeatures,
                        imageAsset: .X24.experimentalFeatures,
                        onTap: { model.onExterimentapTap() }
                    )
                    
                    SettingsSectionItemView(
                        name: Loc.about,
                        imageAsset: .Settings.about,
                        onTap: { model.onAboutTap() }
                    )
                    
                    #if DEBUG || RELEASE_NIGHTLY
                    SettingsSectionItemView(
                        name: "Debug",
                        imageAsset: .Settings.debug,
                        onTap: { model.onDebugMenuTap() }
                    )
                    #endif
                    
                    SettingsSectionItemView(
                        name: Loc.logOut,
                        textColor: .Pure.red,
                        imageAsset: .Settings.logOut,
                        onTap: { model.onLogoutTap() }
                    )
                }
            }
            .padding(.horizontal, 20)
        }
        .sheet(isPresented: $showsHanlinSettings) {
            if let hanlinBridgeOwner {
                PinkhaHanlinSettingsScreen(owner: hanlinBridgeOwner)
            }
        }
        .onAppear {
            model.onAppear()
        }
        .task {
            await model.startSubscriptions()
        }
        .onChange(of: model.profileName) {
            model.onProfileNameChange()
        }
    }

    private var titleBar: some View {
        NavigationHeader(isTitleInteractive: false, enableBackgroundBlur: false) {
            Button {
                model.onQRCodeTap()
            } label: {
                Image(asset: .X24.qrCode)
                    .renderingMode(.template)
                    .foregroundStyle(Color.Control.primary)
                    .frame(width: NavigationHeaderConstants.buttonSize, height: NavigationHeaderConstants.buttonSize)
            }
            .glassEffectInteractiveIOS26(in: Circle())
        } titleContent: {
            AnyNameBadgeView(
                state: model.anyNameBadgeState,
                onTap: { model.onAnyIdBadgeTap() }
            )
        } rightContent: {
            Menu {
                if model.canDeleteVault {
                    Button(Loc.deleteVault) { model.onDeleteAccountTap() }
                }
                Button(Loc.logOut, role: .destructive) { model.onLogoutTap() }
            } label: {
                MoreIndicator()
                    .frame(width: NavigationHeaderConstants.buttonSize, height: NavigationHeaderConstants.buttonSize)
            }
            .glassEffectInteractiveIOS26(in: Circle())
        }
    }
}


/// The original Hanlin panels are destinations of native Settings in either
/// engine. No active editor, external OAuth connection or new key store is needed.
@MainActor
struct PinkhaHanlinLocalSettingsRows: View {
    @Environment(\.locale) private var accountLocale
    @State private var showsAccount = false
    @State private var panel: PinkhaHanlinCatalogSettingsPanel?

    var body: some View {
        PinkhaSupportRows()
        if Bundle.main.bundleIdentifier == "io.anytype.app.NA6HPWARQ2" {
            SettingsSectionItemView(
                name: accountLocale.language.languageCode?.identifier == "he" ? "חשבון iTorah" : "iTorah Account",
                imageAsset: .Settings.keychainPhrase,
                onTap: { showsAccount = true }
            )
            .accessibilityIdentifier("pinkha.settings.itorahAccount")
            .sheet(isPresented: $showsAccount) {
                NavigationStack {
                    ITorahHostAccountView()
                        .toolbar {
                            ToolbarItem(placement: .cancellationAction) {
                                Button(accountLocale.language.languageCode?.identifier == "he" ? "סיום" : "Done") {
                                    showsAccount = false
                                }
                            }
                        }
                }
            }
        }
        ForEach(PinkhaHanlinCatalogSettingsPanel.allCases) { destination in
            SettingsSectionItemView(
                name: destination.title,
                imageAsset: destination == .providers ? .Settings.keychainPhrase : .X24.experimentalFeatures,
                onTap: { panel = destination }
            )
            .accessibilityIdentifier("pinkha.hanlin.settings." + destination.rawValue)
        }
        .sheet(item: $panel) { destination in
            PinkhaHanlinCatalogSettingsView(panel: destination)
        }
    }
}


/// Keep the SDK's original connection and grant UI inside native Settings.
@MainActor
private struct PinkhaHanlinSettingsScreen: View {
    let owner: PinkhaHanlinBridgeWindowOwner
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    var body: some View {
        let scene = owner.scene
        NavigationStack {
            HanlinBridgeSettingsView(snapshot: scene.snapshot, scope: scene.scope,
                                     actions: scene.settingsActions)
                .id(ObjectIdentifier(scene))
                .safeAreaInset(edge: .top, spacing: 0) {
                    if scene.lastCleanupError != nil {
                        notice("Connection cleanup has not been confirmed.")
                    } else if !scene.hasConnectionSetup && !scene.isConfigured {
                        notice("Connection setup is not available for this account.")
                    }
                }
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button(Loc.done) { dismiss() }
                    }
                }
        }
    }

    private func notice(_ key: String.LocalizationValue) -> some View {
        Text(String(localized: key, table: "PinkhaMigration", bundle: .main, locale: locale))
            .font(.callout)
            .foregroundStyle(Color.Text.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding()
            .accessibilityIdentifier("hanlin.bridge.hostNotice")
    }
}
