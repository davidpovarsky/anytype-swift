import SwiftUI

struct NewWritingSectionView: View {

    @State private var model: NewWritingSectionViewModel

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self._model = State(wrappedValue: NewWritingSectionViewModel(spaceId: spaceId, output: output))
    }

    var body: some View {
        VStack(spacing: 0) {
            if model.rows.isNotEmpty {
                HomeWidgetsGroupView(title: HomeStudyText.newWriting) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    GalleryWidgetView(rows: model.rows, showAllObjects: false, onShowAllObjects: {})
                        .padding(.top, 8)
                        .background(Color.Background.widget)
                        .clipShape(.rect(cornerRadius: 24, style: .continuous))
                        .transition(.sectionBody)
                }
            }
        }
        .task {
            await model.startSubscriptions()
        }
        .snackbar(toastBarData: $model.toastData)
    }
}
