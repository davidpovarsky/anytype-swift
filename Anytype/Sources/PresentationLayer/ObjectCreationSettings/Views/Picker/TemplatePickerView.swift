import SwiftUI

struct TemplatePickerView: View {
    @StateObject var viewModel: TemplatePickerViewModel
    private let expectedModel: UUID
    @FocusState private var catalogSearchFocused: Bool
    @FocusState private var catalogResultsFocused: Bool

    init(viewModel: TemplatePickerViewModel) {
        expectedModel = viewModel.identity
        _viewModel = StateObject(wrappedValue: viewModel)
    }

    var body: some View {
        NavigationStack {
            content
        }
        .task(id: viewModel.readerKey) {
            let key = viewModel.readerKey
            await viewModel.startTemplateSubscription(key)
        }
        .onAppear {
            AnytypeAnalytics.instance().logScreenTemplateSelector()
            viewModel.presentationDidAppear(expectedModel: expectedModel)
        }
        .onDisappear {
            viewModel.presentationDidDisappear()
            catalogResultsFocused = false
        }
        .onChange(of: expectedModel) {
            viewModel.incomingModelDidChange(expectedModel)
        }
    }

    private var content: some View {
        VStack(spacing: 0) {
            Spacer.fixedHeight(6)

            HStack(spacing: 4) {
                ForEach(viewModel.items) {
                    storyIndicatorView(isSelected: $0.id == viewModel.selectedItem()?.id)
                }
            }
            .accessibilityHidden(true)
            .padding([.horizontal], 16)

            Spacer.fixedHeight(6)
            workflowStatus
            catalogNavigation
            contentView

            if viewModel.showApplyButton {
                applyButton
            }
        }
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarLeading) {
                closeButton
            }
            ToolbarItem(placement: .principal) {
                AnytypeText(
                    Loc.TemplateSelection.Available.title(viewModel.items.count),
                    style: .caption1Medium
                )
                .foregroundStyle(Color.Text.primary)
            }
            ToolbarItem(placement: .navigationBarTrailing) {
                settingsButton
            }
        }
    }

    @ViewBuilder
    private var workflowStatus: some View {
        if viewModel.isLoading || viewModel.isApplying {
            HStack(spacing: 8) {
                ProgressView()
                AnytypeText(
                    viewModel.isApplying
                        ? TemplatePickerViewModel.text("Applying template…", "מחיל תבנית…")
                        : TemplatePickerViewModel.text("Loading templates…", "טוען תבניות…"),
                    style: .uxBodyRegular
                )
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
        }
        if let notice = viewModel.contextNotice {
            noticeView(notice)
        }
        if let notice = viewModel.outcomeNotice {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(notice, style: .uxBodyRegular)
                if let error = viewModel.applyError {
                    AnytypeText(error, style: .uxBodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
        }
        if let notice = viewModel.catalogNotice {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(notice, style: .uxBodyRegular)
                Button(TemplatePickerViewModel.text("Reload templates", "טען שוב תבניות")) {
                    viewModel.reloadTemplates()
                }
                .disabled(!viewModel.canReload)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
        }
        if let notice = viewModel.interactionNotice {
            noticeView(notice)
        }
    }


    private var catalogNavigation: some View {
        let key = viewModel.readerKey
        let snapshot = viewModel.catalogSnapshot
        let results = viewModel.catalogItems
        let keyboard = viewModel.keyboardSnapshot(catalog: snapshot, renderedIDs: results.map(\.id))
        let focus = $catalogResultsFocused
        let search = $catalogSearchFocused
        return VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                Image(systemName: "magnifyingglass")
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityHidden(true)
                TextField(
                    TemplatePickerViewModel.text("Search loaded templates", "חיפוש בתבניות שנטענו"),
                    text: Binding(
                        get: { viewModel.catalogQuery },
                        set: { viewModel.setCatalogQuery($0, from: key) }
                    )
                )
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .submitLabel(.search)
                .focused($catalogSearchFocused)
                .onSubmit { catalogSearchFocused = false }
                .accessibilityLabel(
                    TemplatePickerViewModel.text("Search loaded templates", "חיפוש בתבניות שנטענו")
                )
                .accessibilityIdentifier("original-template-catalog-search")

                if !viewModel.catalogQuery.isEmpty {
                    Button {
                        viewModel.setCatalogQuery("", from: key)
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                            .foregroundStyle(Color.Text.secondary)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel(TemplatePickerViewModel.text("Clear search", "ניקוי החיפוש"))
                    .accessibilityIdentifier("original-template-catalog-clear")
                }
            }
            .padding(10)
            .background(Color.Shape.primary)
            .clipShape(RoundedRectangle(cornerRadius: 10))
            .disabled(!viewModel.canChooseTemplate)

            if viewModel.catalogIsCurrent {
                AnytypeText(
                    TemplatePickerViewModel.text(
                        "\(results.count) of \(viewModel.items.count) loaded templates",
                        "\(results.count) מתוך \(viewModel.items.count) תבניות שנטענו"
                    ),
                    style: .caption1Regular
                )
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("original-template-catalog-count")
            }

            if let selected = viewModel.selectedItem() {
                AnytypeText(
                    TemplatePickerViewModel.text(
                        "Selected preview: \(catalogTitle(selected))",
                        "התבנית שנבחרה לתצוגה: \(catalogTitle(selected))"
                    ),
                    style: .caption1Regular
                )
                .accessibilityIdentifier("original-template-catalog-selected")
                if viewModel.selectedTemplateIsOutsideCatalogResults {
                    AnytypeText(
                        TemplatePickerViewModel.text(
                            "The selected template is outside these search results; its preview and selection are unchanged.",
                            "התבנית שנבחרה אינה בתוצאות החיפוש האלה; הבחירה והתצוגה שלה נשמרו."
                        ),
                        style: .caption1Regular
                    )
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("original-template-catalog-selection-outside-results")
                }
            }

            if !results.isEmpty {
                ScrollViewReader { proxy in
                    ScrollView(.vertical) {
                        LazyVStack(alignment: .leading, spacing: 0) {
                            ForEach(results) { item in
                                Button {
                                    viewModel.chooseCatalogTemplate(item.id, from: snapshot)
                                    catalogSearchFocused = false
                                } label: {
                                    HStack(spacing: 8) {
                                        AnytypeText(catalogTitle(item), style: .uxBodyRegular)
                                            .frame(maxWidth: .infinity, alignment: .leading)
                                        if item.id == viewModel.selectedTemplate {
                                            Image(systemName: "checkmark")
                                                .accessibilityHidden(true)
                                        }
                                    }
                                    .frame(minHeight: 44)
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .disabled(!viewModel.canChooseTemplate)
                                .overlay {
                                    if catalogResultsFocused, !catalogSearchFocused,
                                       viewModel.keyboardFocusID == item.id {
                                        RoundedRectangle(cornerRadius: 8)
                                            .stroke(Color.Control.accent50, style: StrokeStyle(lineWidth: 2, dash: [4, 3]))
                                            .allowsHitTesting(false)
                                            .accessibilityHidden(true)
                                    }
                                }
                                .id(item.id)
                                .accessibilityValue(
                                    item.id == viewModel.selectedTemplate
                                        ? TemplatePickerViewModel.text("Selected", "נבחרה") : ""
                                )
                            }
                        }
                    }
                    .focusable(keyboard != nil && viewModel.canChooseTemplate)
                    .focused($catalogResultsFocused)
                    .onKeyPress(keys: [.upArrow, .downArrow, .return], phases: [.down, .repeat]) { event in
                        Self.handleKeyboardInput(
                            key: event.key, phase: event.phase, modifiers: event.modifiers,
                            snapshot: keyboard, model: viewModel,
                            isFocused: { focus.wrappedValue && !search.wrappedValue },
                            scroll: { proxy.scrollTo($0, anchor: .center) }
                        )
                    }
                    .onChange(of: catalogResultsFocused) { _, _ in
                        Self.handleKeyboardFocusChange(
                            snapshot: keyboard, catalog: snapshot, model: viewModel,
                            isFocused: { focus.wrappedValue }
                        )
                    }
                    .frame(maxHeight: 144)
                    .accessibilityIdentifier("original-template-catalog-results")
                }
            } else if viewModel.catalogIsCurrent && !viewModel.items.isEmpty && viewModel.catalogHasQuery {
                AnytypeText(
                    TemplatePickerViewModel.text(
                        "No loaded templates match this search.",
                        "אין תבניות טעונות שתואמות לחיפוש."
                    ),
                    style: .uxBodyRegular
                )
                .accessibilityIdentifier("original-template-catalog-no-matches")
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 8)
    }

    /// A covered render may have no key-action witness while retaining its exact reader and catalog.
    @MainActor
    static func handleKeyboardFocusChange(
        snapshot: TemplatePickerViewModel.KeyboardSnapshot?,
        catalog: TemplatePickerViewModel.CatalogSnapshot,
        model: TemplatePickerViewModel, isFocused: () -> Bool
    ) {
        model.keyboardFocusDidChange(isFocused: isFocused(), snapshot: snapshot, from: catalog)
    }

    /// This exact View adapter is also exercised by the App fixtures.
    @MainActor
    static func handleKeyboardInput(
        key: KeyEquivalent, phase: KeyPress.Phases, modifiers: EventModifiers,
        snapshot: TemplatePickerViewModel.KeyboardSnapshot?,
        model: TemplatePickerViewModel,
        isFocused: () -> Bool,
        scroll: (TemplatePickerViewModel.TemplateID) -> Void
    ) -> KeyPress.Result {
        guard modifiers.isEmpty, let snapshot else { return .ignored }
        let command: TemplatePickerViewModel.KeyboardCommand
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

    private func catalogTitle(_ item: TemplatePickerViewModel.Item) -> String {
        item.object.objectName.isEmpty
            ? TemplatePickerViewModel.text("Untitled template", "תבנית ללא שם")
            : item.object.objectName
    }

    private func noticeView(_ text: String) -> some View {
        AnytypeText(text, style: .uxBodyRegular)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
    }

    @ViewBuilder
    private var contentView: some View {
        if viewModel.items.isEmpty {
            VStack(spacing: 12) {
                Spacer()
                if !viewModel.isLoading && viewModel.contextNotice == nil {
                    AnytypeText(
                        TemplatePickerViewModel.text(
                            "No templates have arrived for this type. You can reload the original list.",
                            "לא התקבלו תבניות לסוג הזה. אפשר לטעון שוב את הרשימה המקורית."
                        ),
                        style: .uxBodyRegular
                    )
                    .frame(maxWidth: .infinity, alignment: .leading)
                    Button(TemplatePickerViewModel.text("Reload templates", "טען שוב תבניות")) {
                        viewModel.reloadTemplates()
                    }
                    .disabled(!viewModel.canReload)
                }
                Spacer()
            }
            .padding(20)
        } else if viewModel.selectedItem() == nil {
            // No TabView is bound to a vanished selection. Its automatic page
            // fallback cannot silently select the replacement at an old index.
            VStack(alignment: .leading, spacing: 12) {
                AnytypeText(
                    TemplatePickerViewModel.text(
                        "The selected template is unavailable. Choose a template from the catalog above to inspect it.",
                        "התבנית שנבחרה אינה זמינה. יש לבחור תבנית מהקטלוג שמעל כדי לעיין בה."
                    ),
                    style: .uxBodyRegular
                )
                Spacer()
            }
            .padding(20)
        } else {
            let snapshot = viewModel.selectionSnapshot
            TabView(selection: Binding<TemplatePickerViewModel.TemplateID?>(
                get: { viewModel.selectedTemplate },
                set: { viewModel.chooseTemplate($0, from: snapshot) }
            )) {
                ForEach(viewModel.items) { item in
                    item.view
                        .tag(Optional(item.id))
                }
            }
            .tabViewStyle(.page(indexDisplayMode: .never))
            .frame(maxHeight: .infinity)
            .allowsHitTesting(viewModel.canChooseTemplate)
            .accessibilityLabel(TemplatePickerViewModel.text("Template preview", "תצוגת תבנית"))
            .accessibilityValue(viewModel.selectedItem()?.object.objectName ?? "")
        }
    }

    private func storyIndicatorView(isSelected: Bool) -> some View {
        Spacer
            .fixedHeight(4)
            .background(isSelected ? Color.Text.primary : Color.Shape.primary)
            .clipShape(.rect(cornerRadius: 2))
            .frame(maxWidth: 20)
    }

    private var applyButton: some View {
        let intent = viewModel.applyIntent
        return StandardButton(Loc.TemplateSelection.selectTemplate, style: .primaryLarge) { [weak viewModel] in
            guard let intent else { return }
            viewModel?.onApplyButton(intent)
        }
        .disabled(!viewModel.canApply)
        .padding([.horizontal], 20)
        .padding([.bottom], 10)
    }

    private var closeButton: some View {
        Button {
            viewModel.onCloseButtonTap()
        } label: {
            Image(asset: .X24.close)
                .foregroundStyle(Color.Control.secondary)
        }
        .accessibilityLabel(TemplatePickerViewModel.text("Close", "סגור"))
    }

    @ViewBuilder
    private var settingsButton: some View {
        if let item = viewModel.selectedItem(),
           let output = viewModel.settingsOutput(for: item) {
            ObjectSettingsMenuContainer(
                objectId: item.object.id,
                spaceId: viewModel.spaceId,
                output: output
            )
            .id(viewModel.settingsKey(for: item))
            .disabled(!viewModel.canShowSettings)
        }
    }
}
