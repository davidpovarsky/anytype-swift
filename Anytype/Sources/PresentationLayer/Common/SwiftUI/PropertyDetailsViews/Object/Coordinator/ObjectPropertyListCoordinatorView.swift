import Foundation
import SwiftUI

struct ObjectPropertyListCoordinatorView: View {
    @State var model: ObjectPropertyListCoordinatorViewModel
    @Environment(\.dismiss) var dismiss
    private let configuration: PropertyModuleConfiguration
    private let input: ObjectPropertyListInput

    init(data: ObjectPropertyListData, output: (any ObjectPropertyListCoordinatorModuleOutput)?) {
        configuration = data.configuration
        input = ObjectPropertyListInput(data)
        _model = State(initialValue: ObjectPropertyListCoordinatorViewModel(data: data, output: output))
    }

    var body: some View {
        let presentationID = model.confirmationPresentationID
        ObjectPropertyListView(
            data: model.data,
            output: model,
            workflow: model.workflow
        )
        .anytypeSheet(
            item: $model.deletionAlertData,
            onDismiss: { model.deletionDidDismiss(id: presentationID) },
            cancelAction: { model.cancelPresentedDeletion(id: presentationID) },
            content: { data in model.deletionAlertView(data: data) }
        )
        .onAppear {
            model.inputDidChange(input)
            model.parentDidAppear(configuration: configuration)
        }
        .onDisappear { model.parentDidDisappear() }
        .onChange(of: input) { model.inputDidChange(input) }
        .onChange(of: model.dismiss) {
            if model.dismiss { dismiss() }
        }
    }
}
