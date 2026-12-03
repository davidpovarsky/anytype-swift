import Foundation
import SwiftUI

struct EditorPageView: View {
    
    @StateObject private var stateModel: EditorPageViewState
    @Environment(\.dismiss) private var dismiss
    
    private var model: EditorPageViewModel { stateModel.model }
    
    init(
        data: EditorPageObject,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession? = nil
    ) {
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
        }
            .anytypeStatusBar(style: .default)
            .onDisappear {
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
