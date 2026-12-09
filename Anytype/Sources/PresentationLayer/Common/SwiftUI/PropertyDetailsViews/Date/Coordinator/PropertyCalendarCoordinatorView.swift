import SwiftUI

struct PropertyCalendarCoordinatorView: View {
    @State private var model: PropertyCalendarCoordinatorViewModel
    private let configuration: PropertyModuleConfiguration

    init(date: Date?, configuration: PropertyModuleConfiguration) {
        self.configuration = configuration
        _model = State(initialValue: PropertyCalendarCoordinatorViewModel(date: date, configuration: configuration))
    }

    var body: some View {
        let childID = model.datePresentationID
        let context = PropertyCalendarPresentation.Context(configuration)
        PropertyCalendarView(
            date: model.date,
            configuration: configuration,
            output: model,
            presentation: model.presentation
        )
        .sheet(
            item: model.dateBinding(expectedID: childID),
            onDismiss: { model.dateDidDismiss(id: childID) }
        ) { data in
            DateCoordinatorView(data: data.data)
                .applyDragIndicator()
                .onAppear { _ = model.presentation.childDidAppear(id: data.id) }
                .onDisappear { model.presentation.childDidDisappear(id: data.id) }
        }
        .onChange(of: context) { model.inputContextChanged(context) }
        .fitPresentationDetents()
    }
}
