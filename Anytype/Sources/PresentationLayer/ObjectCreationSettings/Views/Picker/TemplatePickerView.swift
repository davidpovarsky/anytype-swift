import SwiftUI

struct TemplatePickerView: View {
    @StateObject var viewModel: TemplatePickerViewModel
    private let expectedModel: UUID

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
        .onDisappear { viewModel.presentationDidDisappear() }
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
            let snapshot = viewModel.selectionSnapshot
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    AnytypeText(
                        TemplatePickerViewModel.text(
                            "The selected template is unavailable. Choose a template to inspect it.",
                            "התבנית שנבחרה אינה זמינה. יש לבחור תבנית כדי לעיין בה."
                        ),
                        style: .uxBodyRegular
                    )
                    ForEach(viewModel.items) { item in
                        Button {
                            viewModel.chooseTemplate(item.id, from: snapshot)
                        } label: {
                            AnytypeText(
                                item.object.objectName.isEmpty
                                    ? TemplatePickerViewModel.text("Untitled template", "תבנית ללא שם")
                                    : item.object.objectName,
                                style: .uxBodyRegular
                            )
                            .frame(maxWidth: .infinity, alignment: .leading)
                        }
                        .disabled(!viewModel.canChooseTemplate)
                    }
                }
                .padding(20)
            }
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
