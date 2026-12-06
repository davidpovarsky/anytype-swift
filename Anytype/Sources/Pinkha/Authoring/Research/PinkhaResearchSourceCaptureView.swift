import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// A real transfer from the existing Torah reader, with an explicit choice of
/// reference-only collection or permitted retention of the selected excerpt.
struct PinkhaResearchSourceCaptureView: View {
    let transfer: TorahSourceTransfer
    let model: PinkhaResearchWorkspaceModel
    var dropReview: PinkhaResearchSourceDrop.Review? = nil
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var includesText = false
    @State private var error: Error?
    @State private var isSubmitting = false

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ he: String, _ en: String) -> String { self.he ? he : en }

    var body: some View {
        NavigationStack {
            Form {
                if let dropReview, !model.isSourceDropReviewCurrent(dropReview) {
                    Section {
                        AnytypeText(tr("הסקירה אינה זמינה עוד. סגרו אותה ובחרו מקור בהקשר הנוכחי.",
                                       "This review is no longer available. Close it and select a source in the current context."),
                                    style: .bodyRegular)
                    }
                } else {
                    Section(tr("מקור", "Source")) {
                        AnytypeText(he ? transfer.hebrewRef ?? transfer.canonicalRef : transfer.canonicalRef,
                                    style: .bodyRegular)
                        if let version = transfer.versionTitle, !version.isEmpty {
                            AnytypeText(version, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        }
                        if let license = transfer.license, !license.isEmpty {
                            AnytypeText(license, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        }
                        AnytypeText(transfer.providerID, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    }
                    Section(tr("הקטע שנבחר", "Selected excerpt")) {
                        AnytypeText(transfer.text, style: .bodyRegular).textSelection(.enabled)
                        Toggle(tr("שמירת הקטע לצד מראה המקום", "Keep the excerpt with the source reference"),
                               isOn: $includesText)
                            .disabled(!model.canRetainExcerpt(transfer))
                        if !model.canRetainExcerpt(transfer) {
                            AnytypeText(tr("המקור ייאסף כקישור. אפשר לפתוח אותו בקורא המקורי.",
                                "This source will be collected as a link and can be opened in the original reader."),
                                style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        }
                    }
                }
                if let error {
                    Section {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
            }
            .disabled(isSubmitting)
            .navigationTitle(tr("איסוף מקור", "Collect source"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("ביטול", "Cancel")) { dismiss() }.disabled(isSubmitting)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("איסוף", "Collect")) {
                        guard !isSubmitting else { return }
                        let retainsExcerpt = includesText
                        isSubmitting = true
                        error = nil
                        Task {
                            defer { isSubmitting = false }
                            do {
                                try await model.collect(transfer, permitsExcerptRetention: retainsExcerpt,
                                                        dropReview: dropReview)
                                if model.mayDismissSourceDropReview(dropReview) { dismiss() }
                            } catch {
                                self.error = error
                            }
                        }
                    }
                    .disabled(!model.canEdit() || isSubmitting || model.isSaving
                              || (dropReview.map { !model.isSourceDropReviewCurrent($0) } ?? false))
                    .accessibilityIdentifier("pinkha-source-capture-save")
                }
            }
            .interactiveDismissDisabled(isSubmitting)
            .accessibilityIdentifier("pinkha-source-capture")
        }
    }
}
