import Foundation
import SwiftUI

struct EditorPageView: View {
    
    @StateObject private var stateModel: EditorPageViewState
    @Environment(\.dismiss) private var dismiss
    
    private var model: EditorPageViewModel { stateModel.model }
    private let onNativeEditorChange: @MainActor (EditorPageController?) -> Void
    
    init(
        data: EditorPageObject,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession? = nil,
        onNativeEditorChange: @escaping @MainActor (EditorPageController?) -> Void = { _ in }
    ) {
        self.onNativeEditorChange = onNativeEditorChange
        self._stateModel = StateObject(
            wrappedValue: Container.shared.legacyEditorPageModuleAssembly().buildStateModel(
                data: data,
                output: output,
                showHeader: showHeader,
                torahSession: torahSession
            )
        )
    }
    
    var body: some View {
        PinkhaAuthoringNativeHost(editor: stateModel.viewController) {
            EditorSwiftUIViewContainer(viewController: stateModel.viewController)
                // The system inspector reserves its column as a horizontal safe area. Ignoring that
                // edge kept the top bar at full width, with the title and buttons under the sidebar.
                .ignoresSafeArea(edges: .vertical)
        }
            .anytypeStatusBar(style: .default)
            .onAppear { onNativeEditorChange(stateModel.viewController) }
            .onDisappear {
                onNativeEditorChange(nil)
                PinkhaMiniAppsCoordinator.shared.detach(editor: stateModel.viewController)
            }
            .homeBottomPanelHidden(model.bottomPanelHidden, animated: model.bottomPanelHiddenAnimated)
            .onChange(of: model.dismiss) {
                dismiss()
            }
            .anytypeSheet(isPresented: $stateModel.model.showUpdateAlert, onDismiss: { dismiss() }) {
                DocumentUpdateAlertView { dismiss() }
            }
            .anytypeSheet(isPresented: $stateModel.model.showCommonOpenError, onDismiss: { dismiss() }) {
                DocumentCommonOpenErrorView { dismiss() }
            }
    }
}
