import SwiftUI
import AnytypeCore
import Services

struct HomeWidgetData: Hashable, Identifiable {
    let spaceId: String

    var id: String { spaceId }
}

enum WidgetScreenContext {
    case navigation
    case overlay

    var navigationButtonType: NavigationHeaderButtonType {
        switch self {
        case .navigation: return .back
        case .overlay: return .dismiss
        }
    }

    var showEmbeddedBottomPanel: Bool {
        switch self {
        case .navigation: return false
        case .overlay: return true
        }
    }
}

struct HomeWidgetsCoordinatorView: View {
    let data: HomeWidgetData
    let context: WidgetScreenContext

    var body: some View {
        SpaceLoadingContainerView(spaceId: data.spaceId, showBackground: true) { info in
            HomeWidgetsCoordinatorInternalView(info: info, context: context)
        }
    }
}

private struct HomeWidgetsCoordinatorInternalView: View {

    @State private var model: HomeWidgetsCoordinatorViewModel
    @Environment(\.pageNavigation) private var pageNavigation
    @Environment(\.dismiss) private var dismiss

    let context: WidgetScreenContext
    private let info: AccountInfo

    init(info: AccountInfo, context: WidgetScreenContext) {
        self._model = State(wrappedValue: HomeWidgetsCoordinatorViewModel(info: info))
        self.context = context
        self.info = info
    }

    var body: some View {
        let homepagePresentationID = model.homepagePresentationID
        HomeWidgetsView(
            info: model.spaceInfo,
            context: context,
            output: model
        )
            .onAppear {
                model.pageNavigation = pageNavigation
                model.homepageParentDidAppear(info: info)
            }
            .onDisappear { model.homepageParentDidDisappear() }
            .onChange(of: info) { model.homepageParentContextChanged(info: info) }
            .onChange(of: model.shouldDismissOverlay) {
                if model.shouldDismissOverlay {
                    dismiss()
                }
            }
            .task {
                if !FeatureFlags.fixChannelHomeBackNavigation {
                    await model.startPendingShareRetryTask()
                }
            }
            .task {
                await model.startSpaceViewTask()
            }
            .sheet(item: $model.showChangeTypeData) {
                WidgetTypeChangeView(data: $0)
            }
            .sheet(item: $model.showGlobalSearchData) {
                GlobalSearchView(data: $0)
            }
            .sheet(item: $model.spaceShareData) {
                SpaceShareCoordinatorView(data: $0)
            }
            .anytypeSheet(item: $model.createTypeData) {
                CreateObjectTypeView(data: $0)
            }
            .anytypeSheet(item: $model.deleteSystemWidgetConfirmationData) {
                DeleteSystemWidgetConfirmation(data: $0)
            }
            .anytypeSheet(item: $model.qrCodeInviteData) {
                QrCodeView(title: Loc.joinSpace, data: $0.value.absoluteString, analyticsType: .inviteSpace, route: .inviteLink)
            }
            .sheet(isPresented: $model.showManageSections) {
                ManageSectionsView(spaceId: model.spaceInfo.accountSpaceId)
            }
            .sheet(isPresented: $model.showHomeChangePicker) {
                HomepageSettingsPickerView(
                    spaceId: model.spaceInfo.accountSpaceId,
                    onHomepageSet: FeatureFlags.fixChannelHomeBackNavigation
                        ? { spaceId, homeData in
                            pageNavigation.replaceHome(spaceId, homeData)
                            model.shouldDismissOverlay = true
                        }
                        : nil
                )
            }
            .sheet(
                isPresented: Binding(
                    get: { model.isHomepagePickerPresented(id: homepagePresentationID) },
                    set: { model.homepagePickerBindingChanged($0, id: homepagePresentationID) }
                ),
                onDismiss: {
                    if let id = homepagePresentationID { model.homepagePickerDidDismiss(id: id) }
                }
            ) {
                if let id = homepagePresentationID {
                    HomepageCreatePickerView(
                        spaceId: model.spaceInfo.accountSpaceId,
                        workflow: model.homepageWorkflow(id: id)
                    ) { result in
                        try model.stageHomepagePickerResult(result, id: id)
                    }
                    .onAppear { model.homepagePickerDidAppear(id: id) }
                    .interactiveDismissDisabled(true)
                }
            }
            .overlay {
                if model.showHomepagePicker {
                    Rectangle()
                        .fill(.ultraThinMaterial)
                        .ignoresSafeArea()
                        .transition(.asymmetric(
                            insertion: .identity,
                            removal: .opacity.animation(.easeInOut(duration: 0.3))
                        ))
                }
            }
    }
}
