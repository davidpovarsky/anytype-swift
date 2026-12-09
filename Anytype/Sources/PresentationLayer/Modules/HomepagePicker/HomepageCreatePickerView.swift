import SwiftUI
import DesignKit

struct HomepageCreatePickerView: View {

    @State private var model: HomepageCreatePickerViewModel
    @State private var contentHeight: CGFloat = 455
    @Environment(\.dismiss) private var dismiss

    init(
        spaceId: String,
        workflow: HomepageCreatePickerWorkflow? = nil,
        onFinish: @escaping (HomepagePickerResult) async throws -> Void
    ) {
        _model = State(initialValue: HomepageCreatePickerViewModel(
            spaceId: spaceId, workflow: workflow, onFinish: onFinish
        ))
    }

    var body: some View {
        content
        .readSize { size in
            contentHeight = size.height
        }
        .presentationDetents([.height(contentHeight)])
        .presentationDragIndicator(.hidden)
        .presentationBackground(Color.Background.secondary)
        .onAppear { model.presentationDidAppear() }
        .onDisappear { model.presentationDidDisappear() }
        .onChange(of: model.dismiss) {
            if model.dismiss { dismiss() }
        }
    }

    // MARK: - Sections
    
    private var content: some View {
        VStack(spacing: 28) {
            titleSection
            optionsSection
                .disabled(!model.canSubmit)
            if let notice = model.noticeText {
                AnytypeText(notice, style: .previewTitle2Regular)
                    .foregroundStyle(Color.Text.primary)
                    .multilineTextAlignment(.leading)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityIdentifier("homepage.operation.notice")
            }
            buttons
            if model.canClose {
                StandardButton(Loc.close, style: .secondaryLarge) {
                    model.closeWithoutChangingHomepage()
                }
                .accessibilityIdentifier("homepage.operation.close")
            }
        }
        .padding(.top, 28)
        .padding(.horizontal, 16)
    }

    private var titleSection: some View {
        VStack(spacing: 9) {
            AnytypeText(Loc.HomepagePicker.title, style: .heading)
                .foregroundStyle(Color.Text.primary)
                .multilineTextAlignment(.center)
                .lineLimit(2)
                .truncationMode(.tail)
                .fixedSize(horizontal: false, vertical: true)

            AnytypeText(Loc.HomepagePicker.description, style: .previewTitle2Regular)
                .foregroundStyle(Color.Text.primary)
                .multilineTextAlignment(.center)
                .lineLimit(2)
                .truncationMode(.tail)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private var optionsSection: some View {
        HStack(spacing: 24) {
            ForEach(model.options) { option in
                Button {
                    model.selectedOption = option
                } label: {
                    HomepagePickerThumbnailCard(
                        option: option,
                        isSelected: model.selectedOption == option
                    )
                }
                .buttonStyle(.plain)
            }
        }
    }

    private var buttons: some View {
        AsyncStandardButtonGroup {
            VStack(spacing: 8) {
                AsyncStandardButton(Loc.continue, style: .primaryLarge) {
                    try await model.onCreate()
                }

                AsyncStandardButton(Loc.notNow, style: .secondaryLarge) {
                    try await model.onNotNow()
                }
            }
        }
        .disabled(!model.canSubmit)
    }
}

#Preview {
    HomepageCreatePickerView(spaceId: "") { result in
        print("Result: \(result)")
    }
}
