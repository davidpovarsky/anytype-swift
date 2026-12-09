import SwiftUI
import Services
import AnytypeCore

struct CreateObjectTypeData: Identifiable {
    let spaceId: String
    let name: String
    let route: ScreenCreateTypeRoute

    var id: String { spaceId }
}

struct CreateObjectTypeView: View {

    @State private var model: CreateObjectTypeViewModel
    @Environment(\.dismiss) private var dismiss

    init(data: CreateObjectTypeData, completion: ((_ type: ObjectType) -> ())? = nil) {
        _model = State(initialValue: CreateObjectTypeViewModel(data: data, completion: completion))
    }
    
    var body: some View {
        ObjectTypeInfoView(info: model.info, dismissOnSave: false, isSubmitting: model.isCreating) { info in
            model.onCreate(info: info)
        }
        .onAppear {
            model.dismiss = dismiss
            model.onAppear()
        }
        .onDisappear { model.onDisappear() }
        .interactiveDismissDisabled(model.isCreating)
        .snackbar(toastBarData: $model.toastBarData)
    }
}
