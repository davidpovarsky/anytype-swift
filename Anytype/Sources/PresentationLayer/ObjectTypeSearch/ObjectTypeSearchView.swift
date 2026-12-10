import SwiftUI
import Services
import WrappingHStack
import AnytypeCore

enum ObjectTypeSearchNavigationHeaderStyle {
    case sheet
    case navbar
}

struct ObjectTypeSearchView: View {
    private typealias SectionData = ObjectTypeSearchViewModel.SectionData
    private typealias SectionType = ObjectTypeSearchViewModel.SectionType
    private typealias ObjectTypeData =  ObjectTypeSearchViewModel.ObjectTypeData

    let title: String
    let style: ObjectTypeSearchNavigationHeaderStyle
    @State private var viewModel: ObjectTypeSearchViewModel
    @FocusState private var resultsAreFocused: Bool

    init(
        title: String,
        spaceId: String,
        settings: ObjectTypeSearchViewSettings,
        style: ObjectTypeSearchNavigationHeaderStyle = .sheet,
        onSelect: @escaping (TypeSelectionResult) -> Void
    ) {
        self.title = title
        self.style = style
        _viewModel = State(
            initialValue: ObjectTypeSearchViewModel(
                spaceId: spaceId,
                settings: settings,
                onSelect: onSelect
            )
        )
    }
    
    var body: some View {
        VStack(spacing: 0) {
            header
            SearchBar(text: $viewModel.searchText, focused: false, placeholder: Loc.search,
                      textFieldAccessibilityIdentifier: "pinkha-object-type-search-field")
            selectionStatus
            managementStatus
            content
            pasteButton
        }
        .background(Color.Background.secondary)
        
        .snackbar(toastBarData: $viewModel.toastData)
        .anytypeSheet(item: $viewModel.newTypeInfo, onDismiss: {
            viewModel.creationDidDismiss()
        }) { presentation in
            CreateObjectTypeView(data: presentation.data) { type in
                viewModel.onCreateTypeSubmit(type: type, presentationID: presentation.id)
            }
            .onAppear { viewModel.creationDidAppear(id: presentation.id) }
            .onDisappear { viewModel.creationDidDisappear(id: presentation.id) }
        }
        
        .onChange(of: viewModel.searchText) { viewModel.search(text: $1) }
        .task {
            viewModel.onAppear()
            async let participant: Void = viewModel.subscribeOnParticipant()
            async let pasteboard: Void = viewModel.handlePasteboard()
            _ = await (participant, pasteboard)
        }
        .onDisappear {
            viewModel.onDisappear()
            resultsAreFocused = false
        }
    }
    
    @ViewBuilder
    private var header: some View {
        switch style {
        case .sheet:
            DragIndicator()
            TitleView(title: title) {
                if viewModel.settings.showPlusButton {
                    Button {
                        viewModel.createType(name: "")
                    } label: {
                        Image(asset: .X32.plus)
                            .frame(width: 32, height: 32)
                    }
                    .disabled(!viewModel.canBeginSelection)
                }
            }
        case .navbar:
            NavigationHeader(title: title) {
                if viewModel.settings.showPlusButton {
                    Button {
                        viewModel.createType(name: "")
                    } label: {
                        Image(asset: .X32.plus)
                            .frame(width: 32, height: 32)
                    }
                    .disabled(!viewModel.canBeginSelection)
                    .frame(width: NavigationHeaderConstants.buttonSize, height: NavigationHeaderConstants.buttonSize)
                    .glassEffectInteractiveIOS26(in: Circle())
                }
            }
        }
    }
    
    private var pasteButton: some View {
        Group {
            if viewModel.showPasteButton {
                Button {
                    viewModel.createObjectFromClipboard()
                } label: {
                    HStack(spacing: 6) {
                        Image(asset: .X24.clipboard).foregroundStyle(Color.Control.secondary)
                        AnytypeText(Loc.createObjectFromClipboard, style: .caption1Medium)
                            .foregroundStyle(Color.Text.secondary)
                        Spacer()
                    }
                    .padding(.horizontal, 20)
                    .padding(.vertical, 12)
                }
                .disabled(!viewModel.canBeginSelection)
            }
        }
    }
    
    @ViewBuilder
    private var selectionStatus: some View {
        if viewModel.isInstalling {
            HStack(spacing: 8) {
                ProgressView()
                AnytypeText(Loc.loadingPleaseWait, style: .caption1Medium)
                    .foregroundStyle(Color.Text.secondary)
                Spacer()
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            .accessibilityIdentifier("pinkha-object-type-install-progress")
        }
        if let error = viewModel.selectionError {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(error, style: .caption1Medium)
                    .foregroundStyle(Color.Text.primary)
                    .multilineTextAlignment(.leading)
                // Refresh the original read results. This button never repeats
                // WorkspaceObjectAdd after an ambiguous native failure.
                Button(Loc.tryAgain) { viewModel.retrySearch() }
                    .accessibilityIdentifier("pinkha-object-type-refresh-after-failure")
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            .accessibilityIdentifier("pinkha-object-type-selection-failure")
        }
    }

    @ViewBuilder
    private var managementStatus: some View {
        if let confirmation = viewModel.deleteConfirmation {
            // Keep confirmation in this original screen. The button owns the
            // exact token; no sheet-binding dismissal order can erase or
            // accidentally authorize a retained destructive callback.
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(Loc.delete, style: .caption1Medium)
                AnytypeText(confirmation.snapshot.type.displayName, style: .caption1Medium)
                    .multilineTextAlignment(.leading)
                HStack(spacing: 16) {
                    Button(Loc.cancel) {
                        viewModel.cancelTypeDeletion(id: confirmation.id)
                    }
                    .accessibilityIdentifier("pinkha-object-type-cancel-delete")
                    Button(Loc.delete, role: .destructive) {
                        viewModel.confirmTypeDeletion(confirmation)
                    }
                    .disabled(!viewModel.participantCanEdit)
                    .accessibilityIdentifier("pinkha-object-type-confirm-delete")
                }
            }
            .foregroundStyle(Color.Text.primary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            .accessibilityIdentifier("pinkha-object-type-delete-confirmation")
        }
        if viewModel.isManagingType {
            HStack(spacing: 8) {
                ProgressView()
                AnytypeText(Loc.loadingPleaseWait, style: .caption1Medium)
                    .foregroundStyle(Color.Text.secondary)
                Spacer()
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            .accessibilityIdentifier("pinkha-object-type-management-progress")
        }
        if let failure = viewModel.managementFailure {
            managementFailureView(failure)
                .accessibilityIdentifier("pinkha-object-type-management-failure")
        }
        if let failure = viewModel.additionalManagementFailure {
            managementFailureView(failure)
                .accessibilityIdentifier("pinkha-object-type-additional-management-failure")
        }
    }

    private func managementFailureView(_ failure: ObjectTypeSearchViewModel.ManagementFailure) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            AnytypeText(failure.action.title, style: .caption1Medium)
            AnytypeText(failure.snapshot.type.displayName, style: .caption1Medium)
            AnytypeText(failure.message, style: .caption1Medium)
                .multilineTextAlignment(.leading)
            // This remains a read action, including after a partially
            // applied delete. It cannot clear the uncertain-target fence.
            Button(Loc.search) { viewModel.retrySearch() }
                .disabled(viewModel.isManagingType)
                .accessibilityIdentifier("pinkha-object-type-management-read-refresh")
        }
        .foregroundStyle(Color.Text.primary)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
    }

    private var content: some View {
        Group {
            switch viewModel.state {
            case .loading:
                VStack(spacing: 12) {
                    ProgressView()
                    AnytypeText(Loc.loadingPleaseWait, style: .caption1Medium)
                        .foregroundStyle(Color.Text.secondary)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .accessibilityIdentifier("pinkha-object-type-search-loading")
            case .failed(_, let message):
                EmptyStateView(
                    title: Loc.error,
                    subtitle: message,
                    style: .error,
                    buttonData: .init(title: Loc.tryAgain, action: { viewModel.retrySearch() })
                )
                .accessibilityIdentifier("pinkha-object-type-search-failure")
            case .searchResults(let sectionsData):
                searchResults(sectionsData: sectionsData)
            case .emptyScreen(let query):
                EmptyStateView(
                    title: Loc.nothingFound,
                    subtitle: Loc.noTypeFoundText(query),
                    style: .plain,
                    buttonData: (viewModel.canBeginSelection && viewModel.participantCanEdit && viewModel.settings.showPlusButton) ? EmptyStateView.ButtonData(
                        title: Loc.createType,
                        action: { viewModel.createType(name: query) }
                    ) : nil
                )
            }
        }
    }
    
    private func searchResults(sectionsData: [SectionData]) -> some View {
        // Capture precisely the rows rendered below, not later mutable results.
        let snapshot = viewModel.keyboardSnapshot(renderedSections: sectionsData)
        let focus = $resultsAreFocused
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    ForEach(sectionsData) { sectionData in
                        Section(header: sectionHeader(sectionData.section)) {
                            typesView(section: sectionData.section, data: sectionData.types, requestID: sectionData.requestID)
                        }
                        .id(sectionData.id)
                    }
                }
                .padding(.bottom, 10)
            }
            .focusable(snapshot != nil && viewModel.canBeginSelection)
            .focused($resultsAreFocused)
            .onKeyPress(keys: [.upArrow, .downArrow, .return], phases: [.down, .repeat]) { event in
                Self.handleKeyboardInput(
                    key: event.key, phase: event.phase, modifiers: event.modifiers,
                    snapshot: snapshot, model: viewModel,
                    isFocused: { focus.wrappedValue },
                    scroll: { proxy.scrollTo($0, anchor: .center) }
                )
            }
            .onChange(of: resultsAreFocused) { _, _ in
                // Read the current binding, not a retained onChange Boolean.
                viewModel.keyboardFocusDidChange(
                    isFocused: focus.wrappedValue, snapshot: snapshot
                )
            }
            .accessibilityIdentifier("pinkha-object-type-keyboard-results")
        }
    }

    /// This is the actual View adapter, exercised by the App fixtures.
    /// Tab, text/IME input and modified commands are left to the original system.
    @MainActor
    static func handleKeyboardInput(
        key: KeyEquivalent,
        phase: KeyPress.Phases,
        modifiers: EventModifiers,
        snapshot: ObjectTypeSearchViewModel.KeyboardSnapshot?,
        model: ObjectTypeSearchViewModel,
        isFocused: () -> Bool,
        scroll: (ObjectTypeSearchViewModel.KeyboardRowID) -> Void
    ) -> KeyPress.Result {
        guard modifiers.isEmpty, let snapshot else { return .ignored }
        let command: ObjectTypeSearchViewModel.KeyboardCommand
        switch key {
        case .upArrow:
            guard phase == .down || phase == .repeat else { return .ignored }
            command = .previous
        case .downArrow:
            guard phase == .down || phase == .repeat else { return .ignored }
            command = .next
        case .return:
            guard phase == .down else { return .ignored }
            command = .activate
        default:
            return .ignored
        }
        return model.handleKeyboardCommand(
            command, snapshot: snapshot, isFocused: isFocused, scroll: scroll
        ) ? .handled : .ignored
    }

    private func keyboardFocusOutline(
        _ type: ObjectTypeData, section: SectionType, requestID: UUID
    ) -> some View {
        let id = ObjectTypeSearchViewModel.KeyboardRowID(
            type: type.type, section: section, requestID: requestID
        )
        return Group {
            if resultsAreFocused, viewModel.keyboardFocusID == id,
               viewModel.canSelectType(type.type, section: section, requestID: requestID) {
                // Dashed inset focus is distinct from the original default mark.
                RoundedRectangle(cornerRadius: 10, style: .continuous)
                    .stroke(Color.Control.accent50, style: StrokeStyle(lineWidth: 2, dash: [4, 3]))
                    .padding(3)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
            }
        }
    }
    
    private func sectionHeader(_ type: SectionType) -> some View {
        HStack(spacing: 0) {
            AnytypeText(type.name, style: .caption1Medium)
                .foregroundStyle(Color.Text.secondary)
            Spacer()
        }
        .padding(.horizontal, 20)
        .padding(.top, 26)
        .padding(.bottom, 8)
    }
    
    private func typesView(section: SectionType, data: [ObjectTypeData], requestID: UUID) -> some View {
        WrappingHStack(alignment: .leading, horizontalSpacing: 8, verticalSpacing: 0) {
            ForEach(data, id: \.type.id) { typeData in
                Button {
                    UISelectionFeedbackGenerator().selectionChanged()
                    viewModel.didSelectType(typeData.type, section: section, requestID: requestID)
                } label: {
                    HStack(spacing: 8) {
                        if viewModel.isInstalling && viewModel.installingTypeID == typeData.type.id && section == .library {
                            ProgressView().frame(width: 18, height: 18).accessibilityHidden(true)
                        } else {
                            IconView(object: typeData.type.icon).frame(width: 18, height: 18)
                        }
                        
                        AnytypeText(typeData.type.displayName, style: .uxTitle2Medium)
                            .foregroundStyle(Color.Text.primary)
                    }
                    .padding(.vertical, 15)
                    .padding(.leading, 14)
                    .padding(.trailing, 16)
                }
                .disabled(!viewModel.canSelectType(typeData.type, section: section, requestID: requestID))
                .border(
                    12,
                    color: shouldHighlightType(typeData) ? .Control.accent50 : .Shape.primary,
                    lineWidth: shouldHighlightType(typeData) ? 2 : 1
                )
                .background(Color.Background.secondary)
                .overlay { keyboardFocusOutline(typeData, section: section, requestID: requestID) }
                .background {
                    // Keep the original row ID and add a separate composite
                    // scroll anchor; the same type may appear in two sections.
                    Color.clear
                        .id(ObjectTypeSearchViewModel.KeyboardRowID(
                            type: typeData.type, section: section, requestID: requestID
                        ))
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                }
                .contentShape(.contextMenuPreview, RoundedRectangle(cornerRadius: 12, style: .continuous))
                .contextMenu {
                    switch section {
                    case .pins, .objects, .lists:
                        contextMenu(
                            snapshot: ObjectTypeSearchViewModel.ManagementSnapshot(
                                type: typeData.type, section: section,
                                requestID: requestID, isDefault: typeData.isDefault
                            )
                        )
                    case .library:
                        EmptyView()
                    }
                }
                .padding(.bottom, 8)
                .id(typeData.type.id)
                .accessibilityIdentifier("pinkha-object-type-choice:\(typeData.type.id)")
            }
        }
        .padding(.horizontal, 20)
    }
    
    private func shouldHighlightType(_ type: ObjectTypeData) -> Bool {
        type.isDefault && viewModel.settings.showPins
    }
    
    @ViewBuilder
    private func contextMenu(snapshot: ObjectTypeSearchViewModel.ManagementSnapshot) -> some View {
        if viewModel.settings.showPins {
            let action: ObjectTypeSearchViewModel.ManagementAction = snapshot.section == .pins ? .unpin : .pin
            Button(action.title) {
                viewModel.performTypeManagement(action, snapshot: snapshot)
            }
            .disabled(!viewModel.canManageType(action, snapshot: snapshot))
            .accessibilityIdentifier("pinkha-object-type-management-pin")
        }

        let isNotListLayout = snapshot.type.recommendedLayout.flatMap { !$0.isList } ?? false
        let canSetAsDefault = !snapshot.isDefault && snapshot.type.canCreateObjectOfThisType
            && isNotListLayout && !snapshot.type.isChatType

        if canSetAsDefault {
            Button(Loc.setAsDefault) {
                viewModel.performTypeManagement(.setDefault, snapshot: snapshot)
            }
            .disabled(!viewModel.canManageType(.setDefault, snapshot: snapshot))
            .accessibilityIdentifier("pinkha-object-type-management-default")
        }

        if snapshot.type.isDeletable {
            Button(Loc.delete, role: .destructive) {
                viewModel.performTypeManagement(.delete, snapshot: snapshot)
            }
            .disabled(!viewModel.canManageType(.delete, snapshot: snapshot))
            .accessibilityIdentifier("pinkha-object-type-management-delete")
        }
    }
}

extension ObjectTypeSearchView {
    init(
        title: String,
        spaceId: String,
        settings: ObjectTypeSearchViewSettings,
        style: ObjectTypeSearchNavigationHeaderStyle = .sheet,
        onTypeSelect: @escaping (_ type: ObjectType) -> Void
    ) {
        self.init(title: title, spaceId: spaceId, settings: settings, style: style, onSelect: { result in
            switch result {
            case .objectType(let type):
                onTypeSelect(type)
            case .createFromPasteboard:
                anytypeAssertionFailure("Unsupported action createFromPasteboard")
            }
        })
    }
}
