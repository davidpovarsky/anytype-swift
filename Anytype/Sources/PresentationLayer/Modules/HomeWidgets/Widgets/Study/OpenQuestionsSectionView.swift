import SwiftUI
import PinkhaKit

struct OpenQuestionsSectionView: View {

    let snapshot: PinkhaSpaceStudySnapshot?
    @State private var model: OpenQuestionsSectionViewModel

    init(snapshot: PinkhaSpaceStudySnapshot?, output: (any CommonWidgetModuleOutput)?) {
        self.snapshot = snapshot
        self._model = State(wrappedValue: OpenQuestionsSectionViewModel(output: output))
    }

    var body: some View {
        let rows = model.rows(snapshot: snapshot)
        VStack(spacing: 0) {
            if rows.isNotEmpty {
                HomeWidgetsGroupView(title: HomeStudyText.openQuestions) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    ListWidgetContentView(
                        style: .list,
                        rows: rows,
                        showAllObjects: model.canShowMore(snapshot: snapshot),
                        allObjectsTap: { model.onTapShowAll() }
                    )
                    .background(Color.Background.widget)
                    .clipShape(.rect(cornerRadius: 24, style: .continuous))
                    .transition(.sectionBody)
                }
            }
        }
    }
}
