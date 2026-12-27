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
            if let card = model.card(snapshot: snapshot) {
                HomeWidgetsGroupView(title: HomeStudyText.continueWriting) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    ContinueWritingCardView(model: card)
                        .transition(.sectionBody)
                }
            }
        }
        .task {
            await model.startSubscriptions()
        }
    }
}
