import Foundation
import SwiftUI
import AnytypeCore

struct EditorPageCoordinatorView: View {

    @State private var model: EditorPageCoordinatorViewModel
    @State private var torahHanlinOwner = TorahEditorNativeHanlinOwner()
    @Environment(\.pinkhaHanlinRouteOwner) private var hanlinRouteOwner
    @Environment(\.pinkhaHanlinBridgeWindowOwner) private var hanlinBridgeWindowOwner
    @Environment(\.pageNavigation) private var pageNavigation
    @Environment(\.dismiss) private var dismiss

    init(data: EditorPageObject, showHeader: Bool) {
        self._model = State(initialValue: EditorPageCoordinatorViewModel(data: data, showHeader: showHeader))
    }
    
    var body: some View {
        EditorPageView(
            data: model.data,
            output: model,
            showHeader: model.showHeader,
            torahSession: model.torahSession,
            onNativeEditorChange: { editor in
                torahHanlinOwner.attach(editor: editor, session: model.torahSession, routeOwner: hanlinRouteOwner)
                hanlinBridgeWindowOwner?.attachSource(editor: editor, owner: torahHanlinOwner, route: hanlinRouteOwner)
            }
        )
            .ignoresSafeArea()
            .torahEditorHost(session: model.torahSession, ai: torahHanlinOwner.capability,
                onInspectorDidDismiss: { torahHanlinOwner.containingSurfaceDidDismiss() })
            .onAppear {
                model.pageNavigation = pageNavigation
            }
            .onChange(of: model.dismiss) {
                dismiss()
            }
            .sheet(item: $model.relationValueData) { data in
                PropertyValueCoordinatorView(data: data, output: model)
            }
            .sheet(item: $model.codeLanguageData) {
                CodeLanguageListView(data: $0)
            }
            .sheet(item: $model.covertPickerData) {
                ObjectCoverPicker(data: $0)
            }
            .sheet(item: $model.linkToObjectData) {
                LinkToObjectSearchView(data: $0) { data in
                    model.showEditorScreen(data: data)
                }
            }
            .sheet(item: $model.objectIconPickerData) {
                ObjectIconPicker(data: $0)
            }
            .sheet(item: $model.textIconPickerData) {
                TextIconPickerView(data: $0)
            }
            .sheet(item: $model.blockObjectSearchData) {
                BlockObjectSearchView(data: $0)
            }
            .sheet(item: $model.relationsSearchData) {
                PropertyCreationView(data: $0)
            }
            .anytypeSheet(item: $model.undoRedoObjectId) {
                UndoRedoView(objectId: $0.value)
            }
            .anytypeSheet(item: $model.syncStatusSpaceId) {
                SyncStatusInfoView(spaceId: $0.value)
            }
            .snackbar(toastBarData: $model.toastBarData)
            .openUrl(url: $model.openUrlData)
            .cameraAccessFullScreenCover(item: $model.cameraData) {
                SimpleCameraView(data: $0)
            }
    }
}
