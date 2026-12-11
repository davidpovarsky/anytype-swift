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
        PropertyListContainerView(
            searchText: $viewModel.searchText,
            title: viewModel.configuration.title,
            isEditable: viewModel.configuration.isEditable,
            isEmpty: viewModel.isEmpty,
            isClearAvailable: viewModel.canClear,
            isCreateAvailable: viewModel.canMutate,
            listContent: {
                Group {
                    workflowStatus
                    ForEach(viewModel.options) { option in
                        optionRow(with: option)
                    }
                    .onDelete { viewModel.onOptionDelete(with: $0) }
                    .deleteDisabled(!viewModel.canMutate)
                }
            },
            onCreate: { viewModel.onCreate(with: $0) },
            onClear: { _ = viewModel.onClear() }
        )
        .onAppear { viewModel.onAppear() }
        .onDisappear { viewModel.onDisappear() }
        .task(id: readerID) {
            await viewModel.startSelectedOptionsSubscription(readerID: readerID)
        }
        .task(id: request) {
            await viewModel.searchTextChanged(request: request)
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

    private func optionRow(with option: SelectPropertyOption) -> some View {
        Button {
            _ = viewModel.optionSelected(option.id)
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
                Button(Loc.edit) { viewModel.onOptionEdit(option) }
                    .disabled(!viewModel.canMutate)
                Button(Loc.duplicate) { viewModel.onOptionDuplicate(option) }
                    .disabled(!viewModel.canMutate)
                Button(Loc.delete, role: .destructive) { viewModel.onOptionDelete(option) }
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
