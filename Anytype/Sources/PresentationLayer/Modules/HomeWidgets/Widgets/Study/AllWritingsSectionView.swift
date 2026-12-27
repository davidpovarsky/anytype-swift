import SwiftUI

struct AllWritingsSectionView: View {

    let twoColumns: Bool
    @State private var model: AllWritingsSectionViewModel

    init(spaceId: String, twoColumns: Bool, output: (any CommonWidgetModuleOutput)?) {
        self.twoColumns = twoColumns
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
                        WritingRowsView(
                            rows: rows,
                            showsMoreButton: model.canShowMore,
                            onTapMore: { model.onTapShowMore() }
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
        .onChange(of: twoColumns, initial: true) {
            model.updateFirstPage(twoColumns: twoColumns)
        }
        .task(id: model.query) {
            await model.startWritingsTask()
        }
    }
}
