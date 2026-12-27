import Foundation
import SwiftUI
import AnytypeCore

struct ApplicationCoordinatorView: View {
    
    @State private var model = ApplicationCoordinatorViewModel()
    @State private var hanlinBridge = PinkhaHanlinBridgeWindowOwner()
    @Environment(\.dismissAllPresented) private var dismissAllPresented
    @Environment(\.scenePhase) private var scenePhase
    
    var body: some View {
        ZStack {
            applicationView
        }
        .background(PinkhaHanlinBridgeWindowAnchor(owner: hanlinBridge))
        .onChange(of: model.applicationState, initial: true) { _, state in
            hanlinBridge.setHome(state == .home)
        }
        .onChange(of: hanlinBridge.configurationGeneration) { _, _ in
            hanlinBridge.configurationChanged()
        }
        .onChange(of: scenePhase, initial: true) { _, phase in
            hanlinBridge.recordVisibility(phase == .active)
        }
        .onDisappear { hanlinBridge.recordVisibility(false) }
        .onAppear {
            hanlinBridge.recordVisibility(scenePhase == .active)
            model.setDismissAllPresented(dismissAllPresented: dismissAllPresented)
        }
        .task {
            await model.startAppStateHandler()
        }
        .task {
            await model.startAccountStateHandler()
        }
        .task {
            await model.startEncryptionKeyEventHandler()
        }
        .task {
            await model.startFileHandler()
        }
        .task(item: model.selectAccountTaskId) { accountId in
            await model.selectAccount(id: accountId)
        }
        .task(item: model.retrySelectAccountTaskId) { _ in
            await model.retrySelectAccount()
        }
        .onChange(of: dismissAllPresented) {
            model.setDismissAllPresented(dismissAllPresented: $1)
        }
        .snackbar(toastBarData: $model.toastBarData)
        .alert(Loc.Migration.Error.NotEnoughtSpace.title, isPresented: $model.showNotEnoughSpaceAlert) {
            Button(Loc.tryAgain) {
                model.onNotEnoughSpaceTryAgain()
            }
        } message: {
            Text(verbatim: model.notEnoughSpaceMessage)
        }
        // migration
        .fullScreenCover(item: $model.migrationData) {
            MigrationCoordinatorView(data: $0)
        }
    }
    
    @ViewBuilder
    private var applicationView: some View {
        switch model.applicationState {
        case .initial:
            InitialCoordinatorView()
        case .auth:
            AuthCoordinatorView()
        case .launch:
            LaunchView()
                .onAppear { AppOpening.shared.appIsBusy(true) }
                .onDisappear { AppOpening.shared.appIsBusy(false) }
        case .home:
            SpaceHubCoordinatorView(bridgeOwner: hanlinBridge)
        case .delete:
            model.deleteAccount()
        }
    }
}
