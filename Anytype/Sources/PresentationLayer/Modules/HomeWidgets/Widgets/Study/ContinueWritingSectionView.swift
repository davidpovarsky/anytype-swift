import SwiftUI
import PinkhaKit

struct ContinueWritingSectionView: View {

    let snapshot: PinkhaSpaceStudySnapshot?
    @State private var model: ContinueWritingSectionViewModel

    init(spaceId: String, snapshot: PinkhaSpaceStudySnapshot?, output: (any CommonWidgetModuleOutput)?) {
        self.snapshot = snapshot
        self._model = State(wrappedValue: ContinueWritingSectionViewModel(spaceId: spaceId, output: output))
    }

    var body: some View {
        VStack(spacing: 0) {
            if let row = model.row(snapshot: snapshot) {
                HomeWidgetsGroupView(title: HomeStudyText.continueWriting) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    ListWidgetRow(model: row, showDivider: false)
                        .background(Color.Background.widget)
                        .clipShape(.rect(cornerRadius: 24, style: .continuous))
                        .transition(.sectionBody)
                }
            }
        }
        .task {
            await model.startSubscriptions()
        }
    }
}
