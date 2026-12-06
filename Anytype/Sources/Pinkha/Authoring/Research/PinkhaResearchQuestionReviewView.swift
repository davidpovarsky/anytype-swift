import SwiftUI
import PinkhaKit

/// Full, selectable question and resolution text is available without edit access.
/// The existing question editor and original row navigation remain separate.
struct PinkhaResearchQuestionReviewView: View {
    let model: PinkhaResearchWorkspaceModel
    let question: PinkhaOpenQuestion
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var removal = PinkhaResearchQuestionRemoval()
    @State private var preparationError: Error?
    @State private var removalTask: Task<Void, Never>?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        NavigationStack {
            Form {
                Section(tr("קושיה", "Question")) {
                    AnytypeText(question.text, style: .bodyRegular)
                        .textSelection(.enabled)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityIdentifier("pinkha-question-review-text")
                    AnytypeText(PinkhaResearchQuestionKindText.label(question.kind, hebrew: he),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    AnytypeText(question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open"),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                Section(tr("תירוץ", "Resolution")) {
                    if question.resolution.isEmpty {
                        AnytypeText(tr("עדיין לא נשמר תירוץ.", "No resolution has been saved."),
                                    style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    } else {
                        AnytypeText(question.resolution, style: .bodyRegular)
                            .textSelection(.enabled)
                            .fixedSize(horizontal: false, vertical: true)
                            .accessibilityIdentifier("pinkha-question-review-resolution")
                    }
                }
                if let error = removal.error ?? preparationError {
                    Section {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he),
                                    style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                        AnytypeText(tr("סגור את החלון ורענן את הלוח לפני ניסיון נוסף.",
                                       "Close this view and refresh the board before trying again."),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    .accessibilityIdentifier("pinkha-question-removal-error")
                }
                Section {
                    Button(role: .destructive) {
                        guard removal.canBegin, model.canEdit(), !model.isSaving, !model.isLoading else { return }
                        do {
                            let request = try PinkhaResearchQuestionRemoval.Request(question: question)
                            preparationError = nil
                            removal.begin(request)
                        } catch {
                            preparationError = error
                        }
                    } label: {
                        Text(tr("הסרת הקושיה", "Remove question"))
                    }
                    .disabled(!removal.canBegin || !model.canEdit() || model.isSaving || model.isLoading)
                    .accessibilityIdentifier("pinkha-question-remove")
                    if removal.isInFlight {
                        ProgressView(tr("מסיר את הקושיה…", "Removing question…"))
                            .accessibilityIdentifier("pinkha-question-removing")
                    }
                } footer: {
                    Text(tr("ההסרה כוללת את הקושיה והתירוץ שלה. הטקסט בבלוק והקשרים למקורות נשמרים.",
                            "Removal includes this question and its resolution. The block text and source links are preserved."))
                }
            }
            .navigationTitle(tr("הקושיה והתירוץ", "Question and resolution"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { dismiss() }
                        .disabled(removal.isInFlight)
                }
            }
            .confirmationDialog(tr("להסיר את הקושיה ואת התירוץ?", "Remove this question and its resolution?"),
                isPresented: Binding(
                    get: { removal.phase == .confirming },
                    set: { if !$0 { removal.cancelConfirmation() } }),
                titleVisibility: .visible, presenting: removal.request) { request in
                    Button(tr("הסרת הקושיה", "Remove question"), role: .destructive) {
                        guard removal.confirm(request) else { return }
                        removalTask = Task {
                            if await removal.perform(request, operation: { request in
                                try await model.removeQuestion(request)
                            }) {
                                dismiss()
                            }
                        }
                    }
                    .accessibilityIdentifier("pinkha-question-remove-confirm")
                    Button(tr("ביטול", "Cancel"), role: .cancel) {
                        removal.cancelConfirmation()
                    }
                } message: { _ in
                    Text(tr("פעולה זו מסירה רק את הקושיה שנבחרה. הבלוק המקורי לא יימחק.",
                            "This removes only the selected question. The original block will remain."))
                }
        }
        .interactiveDismissDisabled(removal.isInFlight)
        .presentationDetents([.medium, .large])
        .onDisappear {
            removal.retire()
            removalTask?.cancel()
            removalTask = nil
        }
        .accessibilityIdentifier("pinkha-question-review")
    }
}
