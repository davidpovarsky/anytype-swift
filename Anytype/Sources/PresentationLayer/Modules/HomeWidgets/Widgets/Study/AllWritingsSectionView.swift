import SwiftUI

struct AllWritingsSectionView: View {

    @State private var model: AllWritingsSectionViewModel

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self._model = State(wrappedValue: AllWritingsSectionViewModel(spaceId: spaceId, output: output))
    }

    var body: some View {
        VStack(spacing: 0) {
            if let rows = model.rows {
                HomeWidgetsGroupView(title: HomeStudyText.allWritings) {
                    model.onTapHeader()
                }
                if model.isExpanded {
                    VStack(spacing: 0) {
                        ViewWidgetTabsView(items: model.tabs)
                        ListWidgetContentView(
                            style: .list,
                            rows: rows,
                            showAllObjects: model.canShowMore,
                            allObjectsTap: { model.onTapShowMore() }
                        )
                    }
                    .background(Color.Background.widget)
                    .clipShape(.rect(cornerRadius: 24, style: .continuous))
                    .transition(.sectionBody)
                }
            }
        }
        .task {
            await model.startTypesTask()
        }
        .task(id: model.query) {
            await model.startWritingsTask()
        }
    }
}
