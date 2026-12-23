import SwiftUI

struct SelectPropertyListView: View {
    @State var viewModel: SelectPropertyListViewModel
    @FocusState private var keyboardFocus: SelectPropertyListViewModel.KeyboardTarget?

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
        let keyboard = viewModel.keyboardSnapshot
        let snapshot = keyboard.inputs.review
        let actions = viewModel.selectionReviewActions(for: snapshot)
        ScrollViewReader { proxy in
        PropertyListContainerView(
            searchText: $viewModel.searchText,
            title: viewModel.configuration.title,
            isEditable: viewModel.configuration.isEditable,
            isEmpty: viewModel.isEmpty && snapshot.selectedIDs.isEmpty && !snapshot.isShowingSelected,
            isClearAvailable: viewModel.canClear,
            isCreateAvailable: viewModel.canMutate && !snapshot.isShowingSelected,
            listContent: {
                Group {
                    // With nothing selected both tabs show the same thing, so keep the original list.
                    if !snapshot.selectedIDs.isEmpty || snapshot.isShowingSelected {
                        selectionScope(snapshot: snapshot, actions: actions)
                    }
                    workflowStatus
                    if snapshot.isShowingSelected {
                        selectedValues(snapshot: snapshot, actions: actions, keyboard: keyboard) { target in
                            proxy.scrollTo(SelectPropertyListViewModel.KeyboardScrollTarget(target: target), anchor: .center)
                        }
                    } else {
                        ForEach(snapshot.catalogOptions) { option in
                            optionRow(with: option, actions: actions, keyboard: keyboard) { target in
                                proxy.scrollTo(SelectPropertyListViewModel.KeyboardScrollTarget(target: target), anchor: .center)
                            }
                        }
                        .onDelete { _ = actions.catalog(.deleteOffsets($0)) }
                        .deleteDisabled(!viewModel.canMutate)
                    }
                }
            },
            onCreate: { _ = actions.catalog(.create($0)) },
            onClear: { _ = actions.catalog(.clear) }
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
    }

    private func selectionScope(
        snapshot: SelectPropertyListViewModel.SelectionReviewSnapshot,
        actions: SelectPropertyListViewModel.SelectionReviewActions
    ) -> some View {
        HStack(spacing: 0) {
            PinkhaScopeTab(
                title: SelectPropertySelectionReviewCopy.allOptions,
                isSelected: !snapshot.isShowingSelected
            ) { _ = actions.setSelectedOnly(false) }
            .accessibilityIdentifier("property-options-scope-all")
            PinkhaScopeTab(
                title: SelectPropertySelectionReviewCopy.selected(snapshot.selectedIDs.count),
                isSelected: snapshot.isShowingSelected
            ) { _ = actions.setSelectedOnly(true) }
            .accessibilityIdentifier("property-options-scope-selected")
            Spacer()
        }
        .disabled(!viewModel.hasSelectedSnapshot)
        .padding(.horizontal, 10)
        .padding(.vertical, 10)
    }

    @ViewBuilder
    private func selectedValues(
        snapshot: SelectPropertyListViewModel.SelectionReviewSnapshot,
        actions: SelectPropertyListViewModel.SelectionReviewActions,
        keyboard: SelectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (SelectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> some View {
        let removalAvailable = viewModel.canMutate
        if viewModel.isLoadingSelectedLabels {
            PinkhaInlineProgress(text: SelectPropertySelectionReviewCopy.loadingLabels)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-selected-labels-loading")
        }
        if viewModel.selectedLabelsFailed {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(SelectPropertySelectionReviewCopy.labelsUnavailable, style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                StandardButton(SelectPropertySelectionReviewCopy.retryLabels, style: .secondaryXSmall) {
                    _ = actions.retryLabels()
                }
                .accessibilityIdentifier("property-selected-labels-retry")
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
        if snapshot.rows.isEmpty {
            AnytypeText(
                snapshot.selectedIDs.isEmpty
                    ? SelectPropertySelectionReviewCopy.noSelection
                    : SelectPropertySelectionReviewCopy.noMatches,
                style: .uxBodyRegular
            )
            .foregroundStyle(Color.Text.secondary)
            .frame(maxWidth: .infinity)
            .padding(20)
            .accessibilityIdentifier("property-selected-empty")
        } else if snapshot.rows.count != snapshot.selectedIDs.count {
            AnytypeText(
                SelectPropertySelectionReviewCopy.shown(snapshot.rows.count, total: snapshot.selectedIDs.count),
                style: .caption1Regular
            )
            .foregroundStyle(Color.Text.secondary)
            .padding(.horizontal, 20)
            .padding(.vertical, 8)
        }
        ForEach(snapshot.rows) { row in
            HStack(spacing: 12) {
                if let option = row.option {
                    rowContent(with: option)
                } else {
                    VStack(alignment: .leading, spacing: 1) {
                        AnytypeText(SelectPropertySelectionReviewCopy.unavailableOption, style: .uxBodyRegular)
                            .foregroundStyle(Color.Text.primary)
                        // Two unnamed values can only be told apart by their identifier.
                        AnytypeText(
                            row.optionID.isEmpty
                                ? SelectPropertySelectionReviewCopy.emptyIdentifier : row.optionID,
                            style: .relation3Regular
                        )
                        .foregroundStyle(Color.Text.secondary)
                        .lineLimit(1)
                    }
                }
                Spacer()
                if viewModel.configuration.isEditable {
                    Button {
                        _ = actions.remove(row)
                    } label: {
                        Image(asset: .multiplyCircleFill)
                            .renderingMode(.template)
                            .foregroundStyle(Color.Control.secondary)
                            .frame(width: 44, height: 44, alignment: .trailing)
                            .contentShape(Rectangle())
                    }
                    .accessibilityLabel(SelectPropertySelectionReviewCopy.removeFromField)
                    .modifier(keyboardButton(
                        keyboard.targets.first {
                            $0.role == .remove && $0.position == row.id
                                && $0.rawID == Array(row.optionID.utf8)
                        }, snapshot: keyboard, scroll: scroll
                    ))
                    .disabled(!removalAvailable || row.optionID.isEmpty)
                    .accessibilityIdentifier("property-selected-remove-\(row.id)")
                }
            }
            .frame(minHeight: 52)
            .newDivider()
            .padding(.horizontal, 20)
        }
    }

    @ViewBuilder
    private var workflowStatus: some View {
        if viewModel.outcomeUnconfirmed {
            AnytypeText(SelectPropertyWorkflowCopy.unconfirmed, style: .caption1Regular)
                .foregroundStyle(Color.Text.primary)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-options-unconfirmed")
        }
        if viewModel.isPerformingOperation {
            PinkhaInlineProgress(text: SelectPropertyWorkflowCopy.updating)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .accessibilityIdentifier("property-options-writing")
        }
        // The original keeps the previous results while typing; a row here would make them jump.
        if viewModel.isSearching, viewModel.options.isEmpty {
            PinkhaInlineProgress(text: SelectPropertyWorkflowCopy.loading)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
        }
        if viewModel.searchFailed {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(SelectPropertyWorkflowCopy.searchFailure, style: .caption1Regular)
                    .foregroundStyle(Color.Text.primary)
                StandardButton(SelectPropertyWorkflowCopy.retrySearch, style: .secondaryXSmall) { viewModel.retrySearch() }
                    .accessibilityIdentifier("property-options-search-retry")
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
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
        source: SelectPropertyListViewModel.KeyboardTarget,
        snapshot: SelectPropertyListViewModel.KeyboardSnapshot,
        model: SelectPropertyListViewModel,
        actualFocus: () -> SelectPropertyListViewModel.KeyboardTarget?,
        setFocus: (SelectPropertyListViewModel.KeyboardTarget?) -> Void,
        scroll: (SelectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> KeyPress.Result {
        guard modifiers.isEmpty, phase == .down || phase == .repeat else { return .ignored }
        let command: SelectPropertyListViewModel.KeyboardCommand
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
        snapshot: SelectPropertyListViewModel.KeyboardSnapshot,
        model: SelectPropertyListViewModel,
        actualFocus: () -> SelectPropertyListViewModel.KeyboardTarget?
    ) -> Bool {
        model.keyboardFocusDidChange(from: snapshot, actualFocus: actualFocus)
    }

    @MainActor
    @discardableResult
    static func keyboardInputsDidChange(
        snapshot: SelectPropertyListViewModel.KeyboardSnapshot,
        model: SelectPropertyListViewModel,
        actualFocus: () -> SelectPropertyListViewModel.KeyboardTarget?,
        setFocus: (SelectPropertyListViewModel.KeyboardTarget?) -> Void
    ) -> Bool {
        model.keyboardInputsDidChange(
            from: snapshot, actualFocus: actualFocus, setFocus: setFocus
        )
    }

    private func keyboardButton(
        _ target: SelectPropertyListViewModel.KeyboardTarget?,
        snapshot: SelectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (SelectPropertyListViewModel.KeyboardTarget) -> Void
    ) -> SelectPropertyKeyboardButton {
        SelectPropertyKeyboardButton(
            model: viewModel, snapshot: snapshot, target: target,
            focus: $keyboardFocus, scroll: scroll
        )
    }

    private func optionRow(
        with option: SelectPropertyOption,
        actions: SelectPropertyListViewModel.SelectionReviewActions,
        keyboard: SelectPropertyListViewModel.KeyboardSnapshot,
        scroll: @escaping (SelectPropertyListViewModel.KeyboardTarget) -> Void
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
        .modifier(keyboardButton(
            keyboard.targets.first { $0.role == .catalog && $0.rawID == Array(option.id.utf8) },
            snapshot: keyboard, scroll: scroll
        ))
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

/// No key handler is installed on PropertyListContainerView or its SearchBar.
/// Native Button focus keeps Tab, editing, IME and platform keyboard policy intact.
@MainActor
private struct SelectPropertyKeyboardButton: ViewModifier {
    let model: SelectPropertyListViewModel
    let snapshot: SelectPropertyListViewModel.KeyboardSnapshot
    let target: SelectPropertyListViewModel.KeyboardTarget?
    let focus: FocusState<SelectPropertyListViewModel.KeyboardTarget?>.Binding
    let scroll: (SelectPropertyListViewModel.KeyboardTarget) -> Void

    @ViewBuilder
    func body(content: Content) -> some View {
        if let target {
            content
                .focused(focus, equals: target)
                .background {
                    Color.clear
                        .id(SelectPropertyListViewModel.KeyboardScrollTarget(target: target))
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
                    SelectPropertyListView.handleKeyboardInput(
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
