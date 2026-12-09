import Foundation
import SwiftUI

struct SelectPropertyListCoordinatorView: View {
    @State var model: SelectPropertyListCoordinatorViewModel
    @Environment(\.dismiss) var dismiss

    init(data: SelectPropertyListData) {
        _model = State(initialValue: SelectPropertyListCoordinatorViewModel(data: data))
    }

    var body: some View {
        // Capture the actual held presentation, including while its binding has
        // become nil but UIKit/SwiftUI has not yet delivered onDismiss.
        let propertyID = model.propertyPresentationID
        let deletionID = model.deletionPresentationID
        SelectPropertyListView(
            data: model.data,
            output: model,
            workflow: model.workflow
        )
        .sheet(
            item: model.propertyBinding(expectedID: propertyID),
            onDismiss: { model.propertyDidDismiss(id: propertyID) }
        ) { data in
            PropertyOptionSettingsView(
                configuration: data.configuration,
                completion: data.completion,
                workflow: model.workflow,
                childID: data.id
            )
        }
        .anytypeSheet(
            item: model.deletionBinding(expectedID: deletionID),
            onDismiss: { model.deletionDidDismiss(id: deletionID) },
            cancelAction: {
                if let deletionID { model.resolveDeletion(id: deletionID, confirmed: false) }
            },
            content: { data in model.deletionAlertView(data: data) }
        )
        .onChange(of: model.dismiss) {
            if model.dismiss { dismiss() }
        }
    }
}
