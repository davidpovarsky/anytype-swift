import SwiftUI
import Services

struct ObjectLayoutPicker: View {
    @State private var viewModel: ObjectLayoutPickerViewModel
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    init(mode: ObjectLayoutPickerMode, objectId: String, spaceId: String, analyticsType: AnalyticsObjectType) {
        _viewModel = State(initialValue: ObjectLayoutPickerViewModel(mode: mode, objectId: objectId, spaceId: spaceId, analyticsType: analyticsType))
    }

    private var hebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ he: String, _ en: String) -> String { hebrew ? he : en }

    var body: some View {
        let presentationID = viewModel.presentationID
        return VStack(spacing: 0) {
            DragIndicator()
            TitleView(title: Loc.chooseLayoutType)
            operationStatus(presentationID: presentationID)
            layoutList(presentationID: presentationID)
        }
        .task {
            await viewModel.startDocumentSubscription()
        }
        .onDisappear {
            viewModel.onDisappear(presentationID: presentationID)
        }
        .background(Color.Background.secondary)
        .fitPresentationDetents()
    }

    private func layoutList(presentationID: UUID?) -> some View {
        VStack(spacing: 0) {
            ForEach(DetailsLayout.editorLayouts, id: \.self) { layout in
                ObjectLayoutRow(
                    layout: layout,
                    isSelected: viewModel.hasLiveDetails && layout == viewModel.selectedLayout,
                    onTap: {
                        viewModel.didSelectLayout(layout, presentationID: presentationID) {
                            dismiss()
                        }
                    }
                )
                .disabled(!viewModel.canSelectLayout)
                .accessibilityIdentifier("original-type-layout-option-\(layout.rawValue)")
            }
        }
    }

    @ViewBuilder
    private func operationStatus(presentationID: UUID?) -> some View {
        if viewModel.isPerformingOperation {
            PinkhaInlineProgress(text: tr("שומר פריסה…", "Saving layout…"))
                .padding(.horizontal, 16)
                .padding(.vertical, 8)
                .accessibilityIdentifier("original-type-layout-progress")
        } else if viewModel.editingAvailability == .readOnly {
            AnytypeText(
                tr("אפשר לצפות בפריסה, אך אין הרשאת שינוי.", "You can view the layout, but changes are not permitted."),
                style: .caption1Regular
            )
            .foregroundStyle(Color.Text.secondary)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .accessibilityIdentifier("original-type-layout-readonly")
        } else if viewModel.hasLiveDetails, viewModel.editingAvailability == .unavailable {
            // Before the details arrive the state is always .unavailable; showing it would flash on every open.
            AnytypeText(
                tr("לא ניתן לשנות את הפריסה כרגע.", "The layout cannot be changed right now."),
                style: .caption1Regular
            )
            .foregroundStyle(Color.Text.secondary)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .accessibilityIdentifier("original-type-layout-unavailable")
        }

        if let failure = viewModel.operationFailure {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(
                    tr("שמירת הפריסה לא אושרה", "The layout change could not be confirmed"),
                    style: .uxTitle2Medium
                )
                AnytypeText(failure.message, style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                HStack(spacing: 8) {
                    if viewModel.canRetryOperation {
                        StandardButton(tr("ניסיון נוסף", "Try again"), style: .secondaryXSmall) {
                            viewModel.retryOperation(presentationID: presentationID) {
                                dismiss()
                            }
                        }
                        .accessibilityIdentifier("original-type-layout-retry")
                    }
                    StandardButton(tr("סגירת ההודעה", "Dismiss message"), style: .secondaryXSmall) {
                        viewModel.dismissOperationFailure(presentationID: presentationID)
                    }
                    .accessibilityIdentifier("original-type-layout-dismiss-error")
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .accessibilityElement(children: .contain)
            .accessibilityIdentifier("original-type-layout-error")
        }
    }
}
