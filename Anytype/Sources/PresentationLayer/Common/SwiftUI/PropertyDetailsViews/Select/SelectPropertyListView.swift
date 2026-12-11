import SwiftUI

struct SelectPropertyListView: View {
    @State var viewModel: SelectPropertyListViewModel

    init(
        data: SelectPropertyListData,
        output: (any SelectPropertyListModuleOutput)?,
        workflow: SelectPropertyWorkflow? = nil
    ) {
        _viewModel = State(initialValue: SelectPropertyListViewModel(
            data: data, output: output, workflow: workflow
        ))
    }

    var body: some View {
        let readerID = viewModel.readerID
        let request = viewModel.searchRequest
        let selectedRequest = viewModel.selectionReviewRequest
        let snapshot = viewModel.selectionReviewSnapshot
        let actions = viewModel.selectionReviewActions(for: snapshot)
        PropertyListContainerView(
            searchText: $viewModel.searchText,
            title: viewModel.configuration.title,
            isEditable: viewModel.configuration.isEditable,
            isEmpty: viewModel.isEmpty && snapshot.selectedIDs.isEmpty && !snapshot.isShowingSelected,
            isClearAvailable: viewModel.canClear,
            isCreateAvailable: viewModel.canMutate && !snapshot.isShowingSelected,
            listContent: {
                selectionScope(snapshot: snapshot, actions: actions)
                workflowStatus
                if snapshot.isShowingSelected {
                    selectedValues(snapshot: snapshot, actions: actions)
                } else {
                    ForEach(snapshot.catalogOptions) { option in
                        optionRow(with: option, actions: actions)
                    }
                    .onDelete { _ = actions.catalog(.deleteOffsets($0)) }
                    .deleteDisabled(!viewModel.canMutate)
                }
            },
            onCreate: { _ = actions.catalog(.create($0)) },
            onClear: { _ = actions.catalog(.clear) }
        )
        .onAppear { viewModel.onAppear() }
        .onDisappear { viewModel.onDisappear() }
        .task(id: readerID) {
            await viewModel.startSelectedOptionsSubscription(readerID: readerID)
        }
        .task(id: request) {
            await viewModel.searchTextChanged(request: request)
        }
        .task(id: selectedRequest) {
            await viewModel.loadSelectedLabels(request: selectedRequest)
        }
    }

    private func selectionScope(
        snapshot: SelectPropertyListViewModel.SelectionReviewSnapshot,
        actions: SelectPropertyListViewModel.SelectionReviewActions
    ) -> some View {
        HStack(spacing: 16) {
            Button(SelectPropertySelectionReviewCopy.allOptions) {
                _ = actions.setSelectedOnly(false)
            }
            .disabled(!viewModel.hasSelectedSnapshot || !snapshot.isShowingSelected)
            .accessibilityIdentifier("property-options-scope-all")
            Button(SelectPropertySelectionReviewCopy.selected(snapshot.selectedIDs.count)) {
                _ = actions.setSelectedOnly(true)
            }
            .disabled(!viewModel.hasSelectedSnapshot || snapshot.isShowingSelected)
            .accessibilityIdentifier("property-options-scope-selected")
            Spacer()
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 10)
    }

    @ViewBuilder
    private func selectedValues(
        snapshot: SelectPropertyListViewModel.SelectionReviewSnapshot,
        actions: SelectPropertyListViewModel.SelectionReviewActions
    ) -> some View {
        let removalAvailable = viewModel.canMutate
        if viewModel.isLoadingSelectedLabels {
            ProgressView(SelectPropertySelectionReviewCopy.loadingLabels)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-selected-labels-loading")
        }
        if viewModel.selectedLabelsFailed {
            VStack(alignment: .leading, spacing: 8) {
                Text(SelectPropertySelectionReviewCopy.labelsUnavailable)
                Button(SelectPropertySelectionReviewCopy.retryLabels) {
                    _ = actions.retryLabels()
                }
                .accessibilityIdentifier("property-selected-labels-retry")
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
        Text(SelectPropertySelectionReviewCopy.shown(
            snapshot.rows.count, total: snapshot.selectedIDs.count
        ))
        .font(.footnote)
        .foregroundStyle(Color.Text.secondary)
        .padding(.horizontal, 20)
        .padding(.vertical, 8)
        if snapshot.rows.isEmpty {
            Text(snapshot.selectedIDs.isEmpty
                 ? SelectPropertySelectionReviewCopy.noSelection
                 : SelectPropertySelectionReviewCopy.noMatches)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-selected-empty")
        }
        ForEach(snapshot.rows) { row in
            HStack(spacing: 12) {
                if let option = row.option {
                    rowContent(with: option)
                } else {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(SelectPropertySelectionReviewCopy.unavailableOption)
                        Text(row.optionID.isEmpty
                             ? SelectPropertySelectionReviewCopy.emptyIdentifier : row.optionID)
                            .font(.caption)
                            .foregroundStyle(Color.Text.secondary)
                            .lineLimit(2)
                    }
                }
                Spacer()
                if viewModel.configuration.isEditable {
                    Button(SelectPropertySelectionReviewCopy.removeFromField) {
                        _ = actions.remove(row)
                    }
                    .disabled(!removalAvailable || row.optionID.isEmpty)
                    .accessibilityIdentifier("property-selected-remove-\(row.id)")
                }
            }
            .frame(minHeight: 52)
            .padding(.horizontal, 20)
            .newDivider()
        }
    }

    @ViewBuilder
    private var workflowStatus: some View {
        if viewModel.outcomeUnconfirmed {
            Text(SelectPropertyWorkflowCopy.unconfirmed)
                .font(.footnote)
                .foregroundStyle(Color.Text.primary)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-options-unconfirmed")
        }
        if viewModel.isPerformingOperation {
            ProgressView(SelectPropertyWorkflowCopy.updating)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-options-writing")
        }
        if viewModel.isSearching {
            ProgressView(SelectPropertyWorkflowCopy.loading)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
        }
        if viewModel.searchFailed {
            VStack(alignment: .leading, spacing: 8) {
                Text(SelectPropertyWorkflowCopy.searchFailure)
                Button(SelectPropertyWorkflowCopy.retrySearch) { viewModel.retrySearch() }
                    .accessibilityIdentifier("property-options-search-retry")
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
    }

    private func optionRow(
        with option: SelectPropertyOption,
        actions: SelectPropertyListViewModel.SelectionReviewActions
    ) -> some View {
        Button {
            _ = actions.catalog(.select(option))
        } label: {
            HStack {
                rowContent(with: option)
                Spacer()
                if viewModel.configuration.isEditable {
                    PropertyListSelectionView(
                        selectionMode: viewModel.configuration.selectionMode,
                        selectedIndex: viewModel.selectedOptionsIds.firstIndex(of: option.id)
                    )
                }
            }
        }
        .disabled(!viewModel.canMutate)
        .frame(height: 52)
        .newDivider()
        .padding(.horizontal, 20)
        .contextMenu {
            if viewModel.configuration.isEditable {
                Button(Loc.edit) { _ = actions.catalog(.edit(option)) }
                    .disabled(!viewModel.canMutate)
                Button(Loc.duplicate) { _ = actions.catalog(.duplicate(option)) }
                    .disabled(!viewModel.canMutate)
                Button(Loc.delete, role: .destructive) { _ = actions.catalog(.delete(option)) }
                    .disabled(!viewModel.canMutate)
            }
        }
    }

    @ViewBuilder
    private func rowContent(with option: SelectPropertyOption) -> some View {
        switch viewModel.style {
        case .status:
            AnytypeText(option.text, style: .relation1Regular)
                .foregroundStyle(Color(option.color))
        case .tag:
            TagView(
                config: TagView.Config(
                    text: option.text,
                    textColor: option.color,
                    backgroundColor: option.color.lightColor(),
                    textFont: .relation1Regular,
                    guidlines: TagView.Guidlines(textPadding: 6, cornerRadius: 3, tagHeight: 20)
                )
            )
        }
    }
}

#Preview("Status list") {
    SelectPropertyListView(
        data: SelectPropertyListData(
            style: .status,
            configuration: PropertyModuleConfiguration.default,
            relationSelectedOptionsModel: PropertySelectedOptionsModel(config: PropertyModuleConfiguration.default, selectedOptionsIds: [])
        ),
        output: nil
    )
}

#Preview("Tag list") {
    SelectPropertyListView(
        data: SelectPropertyListData(
            style: .tag,
            configuration: PropertyModuleConfiguration.default,
            relationSelectedOptionsModel: PropertySelectedOptionsModel(config: PropertyModuleConfiguration.default, selectedOptionsIds: [])
        ),
        output: nil
    )
}

enum SelectPropertySelectionReviewCopy {
    private static var isHebrew: Bool { SelectPropertyWorkflowCopy.isHebrew }
    static var allOptions: String { isHebrew ? "כל האפשרויות" : "All options" }
    static func selected(_ count: Int) -> String {
        isHebrew ? "נבחרו (\(count))" : "Selected (\(count))"
    }
    static var loadingLabels: String { isHebrew ? "טוען שמות של ערכים נבחרים…" : "Loading selected value names…" }
    static var labelsUnavailable: String {
        isHebrew
            ? "לא ניתן לטעון חלק משמות הערכים. הבחירה עדיין מוצגת לפי המזהים המקוריים."
            : "Some value names could not be loaded. The selection is still shown using its original identifiers."
    }
    static var retryLabels: String { isHebrew ? "נסה שוב לטעון שמות" : "Retry loading names" }
    static func shown(_ count: Int, total: Int) -> String {
        isHebrew ? "מוצגים \(count) מתוך \(total) ערכים שנבחרו" : "Showing \(count) of \(total) selected values"
    }
    static var noSelection: String { isHebrew ? "לא נבחרו ערכים." : "No values are selected." }
    static var noMatches: String { isHebrew ? "אין ערכים נבחרים שמתאימים לחיפוש." : "No selected values match the search." }
    static var unavailableOption: String { isHebrew ? "שם האפשרות אינו זמין" : "Option name unavailable" }
    static var emptyIdentifier: String { isHebrew ? "מזהה האפשרות חסר" : "Option identifier is missing" }
    static var removeFromField: String { isHebrew ? "הסר מהשדה" : "Remove from field" }
}
