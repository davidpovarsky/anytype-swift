import SwiftUI
import WrappingHStack

struct ObjectPropertyListView: View {

    @State var viewModel: ObjectPropertyListViewModel
    @FocusState private var keyboardFocus: ObjectPropertyListViewModel.KeyboardTarget?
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
        let keyboard = viewModel.keyboardSnapshot
        return ScrollViewReader { proxy in
        PropertyListContainerView(
            searchText: $viewModel.searchText,
            title: viewModel.configuration.title,
            isEditable: viewModel.configuration.isEditable,
            isEmpty: viewModel.isEmpty && !viewModel.supportsSelectionReview && viewModel.searchError == nil && viewModel.workflow.outcomeNotice == nil && viewModel.contextNotice == nil && viewModel.interactionError == nil,
            isClearAvailable: viewModel.canClear,
            isCreateAvailable: false,
            listContent: {
                listContent(keyboard: keyboard) { target in
                    proxy.scrollTo(ObjectPropertyListViewModel.KeyboardScrollTarget(target: target), anchor: .center)
                }
            },
            onCreate: { _ in },
            onClear: {
                viewModel.onClear()
            }
        )
        .onChange(of: keyboardFocus) {
            _ = Self.keyboardFocusDidChange(
                snapshot: keyboard, model: viewModel, actualFocus: { keyboardFocus }
            )
        }
        .onChange(of: keyboard) {
            _ = Self.keyboardInputsDidChange(
                snapshot: keyboard, model: viewModel,
                actualFocus: { keyboardFocus }, setFocus: { keyboardFocus = $0 }
            )
        }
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

    private func listContent(
        keyboard: ObjectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> some View {
        let snapshot = keyboard.inputs.catalog
        let review = keyboard.inputs.review
        return Group {
            workflowStatus
            reviewModeSelector
            if viewModel.reviewMode == .selected, viewModel.supportsSelectionReview {
                selectionReviewContent(review, keyboard: keyboard, scroll: scroll)
            } else {
                header
                ForEach(snapshot.options) { option in
                    optionRow(with: option, keyboard: keyboard, scroll: scroll)
                        .deleteDisabled(option.disableDeletion || !viewModel.canChangeOptions)
                }
                .if(viewModel.configuration.isEditable, transform: {
                    $0.onDelete {
                        viewModel.onOptionDelete(with: $0, snapshot: snapshot)
                    }
                })
                if viewModel.supportsSelectionReview, viewModel.isEmpty,
                   viewModel.searchError == nil, viewModel.workflow.outcomeNotice == nil,
                   viewModel.contextNotice == nil, viewModel.interactionError == nil {
                    PropertyListEmptyState()
                        .padding(.vertical, 20)
                }
            }
        }
    }
    

    @ViewBuilder
    private var reviewModeSelector: some View {
        if viewModel.supportsSelectionReview {
            let all = viewModel.selectionReviewModeAction(.all)
            let selected = viewModel.selectionReviewModeAction(.selected)
            HStack(spacing: 12) {
                Button(ObjectPropertyListWorkflow.text("All results", "כל התוצאות"), action: all)
                    .fontWeight(viewModel.reviewMode == .all ? .semibold : .regular)
                    .accessibilityValue(viewModel.reviewMode == .all
                        ? ObjectPropertyListWorkflow.text("Selected", "נבחר") : "")
                Button(ObjectPropertyListWorkflow.text("Selected links", "קשרים שנבחרו"), action: selected)
                    .fontWeight(viewModel.reviewMode == .selected ? .semibold : .regular)
                    .accessibilityValue(viewModel.reviewMode == .selected
                        ? ObjectPropertyListWorkflow.text("Selected", "נבחר") : "")
            }
            .font(.body)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            .disabled(!viewModel.canChangeReviewMode)
        }
    }

    @ViewBuilder
    private func selectionReviewContent(
        _ snapshot: ObjectPropertyListViewModel.SelectionReviewSnapshot,
        keyboard: ObjectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> some View {
        AnytypeText(viewModel.selectionReviewSummary, style: .uxBodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 20)
            .padding(.vertical, 8)
        if snapshot.rows.contains(where: { $0.option == nil }) {
            AnytypeText(ObjectPropertyListWorkflow.text(
                "Some linked targets could not be loaded. Their links remain listed.",
                "לא ניתן לטעון חלק מהיעדים המקושרים. הקשרים אליהם נשארים ברשימה."
            ), style: .uxBodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 20)
            .padding(.bottom, 8)
        }
        ForEach(snapshot.visibleRows) { row in
            selectionReviewRow(row, snapshot: snapshot, keyboard: keyboard, scroll: scroll)
        }
        if let message = viewModel.selectionReviewEmptyMessage {
            AnytypeText(message, style: .uxBodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(20)
        }
    }

    private func selectionReviewRow(
        _ row: ObjectPropertyListViewModel.SelectionReviewRow,
        snapshot: ObjectPropertyListViewModel.SelectionReviewSnapshot,
        keyboard: ObjectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> some View {
        let actions = viewModel.selectionReviewActions(for: row, snapshot: snapshot)
        let position = (snapshot.rows.firstIndex { $0.id.utf8.elementsEqual(row.id.utf8) } ?? 0) + 1
        return VStack(alignment: .leading, spacing: 10) {
            if let option = row.option {
                Button(action: actions.open) {
                    ObjectPropertyOptionView(option: option)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                .modifier(keyboardButton(
                    keyboard.targets.first { $0.role == .open && $0.rawID == Array(row.id.utf8) },
                    snapshot: keyboard, scroll: scroll
                ))
                .disabled(!actions.canOpen)
                .accessibilityHint(ObjectPropertyListWorkflow.text(
                    "Open the linked object or file", "פתיחת האובייקט או הקובץ המקושר"
                ))
            } else {
                Label(ObjectPropertyListWorkflow.text(
                    "Linked target \(position) is unavailable", "היעד המקושר ה־\(position) אינו זמין"
                ), systemImage: "questionmark.circle")
                .foregroundStyle(Color.Text.secondary)
            }
            Button(ObjectPropertyListWorkflow.text(
                "Remove link from this property", "ניתוק הקשר מהמאפיין הזה"
            ), action: actions.unlink)
            .modifier(keyboardButton(
                keyboard.targets.first { $0.role == .unlink && $0.rawID == Array(row.id.utf8) },
                snapshot: keyboard, scroll: scroll
            ))
            .disabled(!actions.canUnlink)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
        .newDivider()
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
    

    /// This is the exact adapter installed only on the original result Buttons.
    /// A recognized Return is consumed even when current authority refuses it;
    /// native Button dispatch must not retry the same key as a second action.
    @MainActor
    static func handleKeyboardInput(
        key: KeyEquivalent,
        phase: KeyPress.Phases,
        modifiers: EventModifiers,
        source: ObjectPropertyListViewModel.KeyboardTarget,
        snapshot: ObjectPropertyListViewModel.KeyboardSnapshot,
        model: ObjectPropertyListViewModel,
        actualFocus: () -> ObjectPropertyListViewModel.KeyboardTarget?,
        setFocus: (ObjectPropertyListViewModel.KeyboardTarget?) -> Void,
        scroll: (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> KeyPress.Result {
        guard modifiers.isEmpty, phase == .down || phase == .repeat else { return .ignored }
        let command: ObjectPropertyListViewModel.KeyboardCommand
        switch key {
        case .upArrow: command = .previous
        case .downArrow: command = .next
        case .return:
            guard phase == .down else { return .handled }
            command = .activate
        default: return .ignored
        }
        _ = model.handleKeyboardCommand(
            command, source: source, snapshot: snapshot,
            actualFocus: actualFocus, setFocus: setFocus, scroll: scroll
        )
        return .handled
    }

    @MainActor
    @discardableResult
    static func keyboardFocusDidChange(
        snapshot: ObjectPropertyListViewModel.KeyboardSnapshot,
        model: ObjectPropertyListViewModel,
        actualFocus: () -> ObjectPropertyListViewModel.KeyboardTarget?
    ) -> Bool {
        model.keyboardFocusDidChange(from: snapshot, actualFocus: actualFocus)
    }

    @MainActor
    @discardableResult
    static func keyboardInputsDidChange(
        snapshot: ObjectPropertyListViewModel.KeyboardSnapshot,
        model: ObjectPropertyListViewModel,
        actualFocus: () -> ObjectPropertyListViewModel.KeyboardTarget?,
        setFocus: (ObjectPropertyListViewModel.KeyboardTarget?) -> Void
    ) -> Bool {
        model.keyboardInputsDidChange(
            from: snapshot, actualFocus: actualFocus, setFocus: setFocus
        )
    }

    private func keyboardButton(
        _ target: ObjectPropertyListViewModel.KeyboardTarget?,
        snapshot: ObjectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> ObjectPropertyKeyboardButton {
        ObjectPropertyKeyboardButton(
            model: viewModel, snapshot: snapshot, target: target,
            focus: $keyboardFocus, scroll: scroll
        )
    }

    private func optionRow(
        with option: ObjectPropertyOption,
        keyboard: ObjectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (ObjectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> some View {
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
        .modifier(keyboardButton(
            keyboard.targets.first { $0.role == .catalog && $0.rawID == Array(option.id.utf8) },
            snapshot: keyboard, scroll: scroll
        ))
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


/// No key handler is installed on PropertyListContainerView or its SearchBar.
/// Native Button focus keeps Tab, editing, IME and platform keyboard policy intact.
@MainActor
private struct ObjectPropertyKeyboardButton: ViewModifier {
    let model: ObjectPropertyListViewModel
    let snapshot: ObjectPropertyListViewModel.KeyboardSnapshot
    let target: ObjectPropertyListViewModel.KeyboardTarget?
    let focus: FocusState<ObjectPropertyListViewModel.KeyboardTarget?>.Binding
    let scroll: (ObjectPropertyListViewModel.KeyboardTarget) -> Void

    @ViewBuilder
    func body(content: Content) -> some View {
        if let target {
            content
                .focused(focus, equals: target)
                .background {
                    Color.clear
                        .id(ObjectPropertyListViewModel.KeyboardScrollTarget(target: target))
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                }
                .overlay {
                    if focus.wrappedValue == target {
                        RoundedRectangle(cornerRadius: 8)
                            .stroke(Color.Control.accent50, style: StrokeStyle(lineWidth: 2, dash: [4, 3]))
                            .padding(3)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                    }
                }
                .onKeyPress(keys: [.upArrow, .downArrow, .return], phases: [.down, .repeat]) { press in
                    ObjectPropertyListView.handleKeyboardInput(
                        key: press.key, phase: press.phase, modifiers: press.modifiers,
                        source: target, snapshot: snapshot, model: model,
                        actualFocus: { focus.wrappedValue },
                        setFocus: { focus.wrappedValue = $0 },
                        scroll: scroll
                    )
                }
        } else {
            content
        }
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
