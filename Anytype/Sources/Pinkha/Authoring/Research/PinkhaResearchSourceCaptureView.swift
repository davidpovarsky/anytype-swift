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
            PinkhaStudyList {
                if let dropReview, !model.isSourceDropReviewCurrent(dropReview) {
                    PinkhaStudySection {
                        AnytypeText(tr("הסקירה אינה זמינה עוד. סגרו אותה ובחרו מקור בהקשר הנוכחי.",
                                       "This review is no longer available. Close it and select a source in the current context."),
                                    style: .bodyRegular)
                    }
                } else {
                    PinkhaStudySection(tr("מקור", "Source")) {
                        PinkhaStudyRowText(he ? transfer.hebrewRef ?? transfer.canonicalRef : transfer.canonicalRef,
                                           details: [transfer.versionTitle, transfer.providerID, transfer.license])
                    }
                    PinkhaStudySection(tr("הקטע שנבחר", "Selected excerpt")) {
                        AnytypeText(transfer.text, style: .bodyRegular).textSelection(.enabled)
                        PinkhaStudyToggle(tr("שמירת הקטע לצד מראה המקום", "Keep the excerpt with the source reference"),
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
                    PinkhaStudySection {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
            }
            .disabled(isSubmitting)
            .pinkhaStudyHeader(tr("איסוף מקור", "Collect source")) {
                PinkhaStudyHeaderButton(tr("ביטול", "Cancel")) { dismiss() }.disabled(isSubmitting)
            } trailing: {
                PinkhaStudyHeaderTextButton(tr("איסוף", "Collect")) {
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
            .interactiveDismissDisabled(isSubmitting)
            .accessibilityIdentifier("pinkha-source-capture")
        }
    }
}
