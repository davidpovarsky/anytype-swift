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
        .onDisappear { viewModel.onDisappear() }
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
                .contentShape(.contextMenuPreview, RoundedRectangle(cornerRadius: 12, style: .continuous))
                .contextMenu {
                    switch section {
                    case .pins, .objects, .lists:
                        contextMenu(section: section, data: typeData)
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
    private func contextMenu(section: SectionType, data: ObjectTypeData) -> some View {
        if viewModel.settings.showPins {
            if section == .pins {
                Button(Loc.unpin) {
                    viewModel.removePinedType(data.type)
                }
            } else {
                Button(Loc.pinOnTop) {
                    viewModel.addPinedType(data.type)
                }
            }
        }
        
        let isNotListLayout = data.type.recommendedLayout.flatMap { !$0.isList } ?? false
        let canSetAsDefault = !data.isDefault && data.type.canCreateObjectOfThisType && isNotListLayout && !data.type.isChatType
        
        if  canSetAsDefault {
            Button(Loc.setAsDefault) {
                viewModel.setDefaultType(data.type)
            }
        }
        
        if data.type.isDeletable {
            Button(Loc.delete, role: .destructive) {
                viewModel.deleteType(data.type)
            }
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
