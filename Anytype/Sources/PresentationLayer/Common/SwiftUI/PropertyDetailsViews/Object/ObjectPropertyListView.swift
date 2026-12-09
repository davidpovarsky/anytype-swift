import SwiftUI
import WrappingHStack

struct ObjectPropertyListView: View {

    @State var viewModel: ObjectPropertyListViewModel
    private let input: ObjectPropertyListInput

    init(
        data: ObjectPropertyListData,
        output: (any ObjectPropertyListModuleOutput)?,
        workflow: ObjectPropertyListWorkflow? = nil
    ) {
        input = ObjectPropertyListInput(data)
        _viewModel = State(initialValue: ObjectPropertyListViewModel(data: data, output: output, workflow: workflow))
    }
    
    var body: some View {
        PropertyListContainerView(
            searchText: $viewModel.searchText,
            title: viewModel.configuration.title,
            isEditable: viewModel.configuration.isEditable,
            isEmpty: viewModel.isEmpty && viewModel.searchError == nil && viewModel.workflow.outcomeNotice == nil && viewModel.contextNotice == nil && viewModel.interactionError == nil,
            isClearAvailable: viewModel.canClear,
            isCreateAvailable: false,
            listContent: {
                listContent
            },
            onCreate: { _ in },
            onClear: {
                viewModel.onClear()
            }
        )
        .onAppear {
            viewModel.workflow.inputDidChange(input)
            viewModel.presentationDidAppear()
        }
        .onDisappear { viewModel.presentationDidDisappear() }
        .onChange(of: input) { viewModel.workflow.inputDidChange(input) }
        .onChange(of: viewModel.workflow.canPublish) { viewModel.resumePresentation() }
        .task(id: viewModel.readerKey) {
            let key = viewModel.readerKey
            await viewModel.startSelectedOptionsSubscription(key)
        }
        .task(id: viewModel.searchKey) {
            let key = viewModel.searchKey
            await viewModel.searchTextChanged(key)
        }
    }
    
    @ViewBuilder
    private var workflowStatus: some View {
        if viewModel.isSearching || viewModel.workflow.isWorking {
            HStack(spacing: 8) {
                ProgressView()
                AnytypeText(
                    viewModel.workflow.isWorking
                        ? ObjectPropertyListWorkflow.text("Updating property…", "מעדכן את המאפיין…")
                        : ObjectPropertyListWorkflow.text("Searching…", "מחפש…"),
                    style: .uxBodyRegular
                )
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(20)
        }
        if let notice = viewModel.contextNotice ?? viewModel.workflow.outcomeNotice {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(notice, style: .uxBodyRegular)
                if let error = viewModel.workflow.operationError {
                    AnytypeText(error, style: .uxBodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(20)
        }
        if let error = viewModel.searchError {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(error, style: .uxBodyRegular)
                Button(ObjectPropertyListWorkflow.text("Retry search", "נסה לחפש שוב")) {
                    viewModel.retrySearch()
                }
                .disabled(viewModel.workflow.isWorking || !viewModel.workflow.canPublish)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(20)
        }
        if let error = viewModel.interactionError {
            AnytypeText(error, style: .uxBodyRegular)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(20)
        }
    }

    private var listContent: some View {
        let snapshot = viewModel.deletionSnapshot
        return Group {
            workflowStatus
            header
            ForEach(snapshot.options) { option in
                optionRow(with: option)
                    .deleteDisabled(option.disableDeletion || !viewModel.canChangeOptions)
            }
            .if(viewModel.configuration.isEditable, transform: {
                $0.onDelete {
                    viewModel.onOptionDelete(with: $0, snapshot: snapshot)
                }
            })
        }
    }
    
    @ViewBuilder
    private var header: some View {
        if viewModel.configuration.isEditable, let items = viewModel.objectRelationTypeItems() {
            WrappingHStack(alignment: .leading, horizontalSpacing: 6, verticalSpacing: 0) {
                ForEach(items.indices, id: \.self) { index in
                    AnytypeText(
                        items[index].name,
                        style: items[index].isSelected ? .caption1Medium : .caption1Regular
                    )
                    .foregroundStyle(Color.Text.secondary)
                }
            }
            .padding(.top, 26)
            .padding(.bottom, 8)
            .newDivider()
            .padding(.horizontal, 20)
        }
    }
    
    private func optionRow(with option: ObjectPropertyOption) -> some View {
        Button {
            viewModel.optionSelected(option)
        } label: {
            HStack {
                ObjectPropertyOptionView(option: option)
                
                Spacer()
                
                if viewModel.configuration.isEditable {
                    if viewModel.canDisplaySelection {
                        PropertyListSelectionView(
                            selectionMode: viewModel.configuration.selectionMode,
                            selectedIndex: viewModel.selectedOptionsIds.firstIndex(where: {
                                $0.utf8.elementsEqual(option.id.utf8)
                            })
                        )
                    } else {
                        Image(systemName: "questionmark.circle")
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityLabel(ObjectPropertyListWorkflow.text(
                                "Selection is not confirmed", "הבחירה אינה מאושרת"
                            ))
                    }
                }
            }
        }
        .frame(height: 72)
        .newDivider()
        .padding(.horizontal, 20)
        .if(viewModel.configuration.isEditable, transform: {
            $0.contextMenu {
                Button(Loc.openObject) {
                    viewModel.onOpenAsObject(option)
                }
                
                if !option.disableDuplication {
                    Button(Loc.duplicate) {
                        viewModel.onObjectDuplicate(option)
                    }
                    .disabled(!viewModel.canChangeOptions)
                }
                
                if !option.disableDeletion {
                    Button(Loc.delete, role: .destructive) {
                        viewModel.onOptionDelete(option)
                    }
                    .disabled(!viewModel.canChangeOptions)
                }
            }
        })
    }
}

#Preview("Object") {
    ObjectPropertyListView(
        data: ObjectPropertyListData(
            configuration: PropertyModuleConfiguration.default,
            interactor: ObjectPropertyListInteractor(spaceId: "spaceId", limitedObjectTypes: []),
            relationSelectedOptionsModel: PropertySelectedOptionsModel(
                config: PropertyModuleConfiguration.default,
                selectedOptionsIds: []
            )
        ),
        output: nil
    )
}
