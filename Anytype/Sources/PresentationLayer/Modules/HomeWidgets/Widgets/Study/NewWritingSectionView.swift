import SwiftUI

struct NewWritingSectionView: View {

    @State private var model: NewWritingSectionViewModel

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self._model = State(wrappedValue: NewWritingSectionViewModel(spaceId: spaceId, output: output))
    }

    var body: some View {
        VStack(spacing: 0) {
            if model.tiles.isNotEmpty {
                HomeWidgetsGroupView(title: HomeStudyText.newWriting) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    HStack(spacing: 8) {
                        ForEach(model.tiles) { tile in
                            NewWritingTileView(model: tile)
                        }
                    }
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
