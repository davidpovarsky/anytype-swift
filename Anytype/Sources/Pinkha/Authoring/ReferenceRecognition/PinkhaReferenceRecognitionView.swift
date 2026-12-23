import SwiftUI
import PinkhaKit

/// Host supplies a frozen native selection and a live validation closure; no draft text is read here.
struct PinkhaReferenceRecognitionView: View {
    let selection: PinkhaReferenceSelection
    let currentSelection: @MainActor @Sendable () -> PinkhaReferenceSelection?
    let confirm: @MainActor (PinkhaReferenceCandidate, PinkhaReferenceSelection) async throws -> Void

    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var service = PinkhaReferenceRecognitionService()
    @State private var review: PinkhaReferenceCandidateReview?
    @State private var linked = Set<String>()
    @State private var attempted = false
    @State private var interaction = PinkhaReferenceInteraction()
    @State private var showConsent = false
    @State private var message: String?
    @State private var operation: Task<Void, Never>?

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: title("מראי מקומות", "References"), closeTitle: title("סגור", "Close"),
                              closeIdentifier: "pinkha.recognition.close",
                              isCloseDisabled: !interaction.canDismiss) { close() }
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 0) {
                        excerptSection
                        if let message {
                            PinkhaSheetMessage(text: message)
                                .accessibilityIdentifier("pinkha.recognition.message")
                        }
                        if let review, !review.occurrences.isEmpty {
                            candidateReview(review) {
                                withAnimation { proxy.scrollTo("pinkha.recognition.excerpt", anchor: .top) }
                            }
                        } else {
                            discoverSection
                        }
                        if (review?.rejectedCandidateCount ?? 0) > 0 {
                            PinkhaSheetMessage(text: title("חלק מההצעות לא התאימו למיקום המקורי בקטע ולא הוצגו.",
                                "Some suggestions did not match their original position in the excerpt and were not shown."))
                                .accessibilityIdentifier("pinkha.recognition.unmatchedSuggestions")
                        }
                        if interaction.isConfirming {
                            PinkhaSheetProgressRow(text: title("מאשר קישור…", "Confirming link…"))
                                .accessibilityIdentifier("pinkha.recognition.confirming")
                        }
                    }
                    .padding(.horizontal, 20)
                    .padding(.bottom, 20)
                }
                .scrollIndicators(.never)
            }
        }
        .background(Color.Background.secondary)
        .anytypeSheet(isPresented: $showConsent) { consentAlert }
        .interactiveDismissDisabled(!interaction.canDismiss)
        .onDisappear {
            // Parent/document retirement still cancels through the original owner.
            // Manual dismissal is protected while confirmation is in flight.
            operation?.cancel()
            interaction.cancelRecognition()
            review = nil
            Task { await service.clearEphemeralCache() }
        }
    }

    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ hebrew: String, _ english: String) -> String { isHebrew ? hebrew : english }

    private var consentAlert: some View {
        BottomAlertView(
            title: title("לשלוח את הקטע הנבחר לספריא?", "Send the selected excerpt to Sefaria?"),
            message: title("הקטע המוצג יישלח לשירות חיצוני לזיהוי. קישורים יישמרו רק לאחר שתאשר אותם.",
                           "The displayed excerpt will be sent to an external service for recognition. Links are saved only when you confirm them.")
        ) {
            BottomAlertButton(text: title("שלח את הקטע הזה", "Send this excerpt"), style: .primary) {
                showConsent = false
                recognize()
            }
            BottomAlertButton(text: title("ביטול", "Cancel"), style: .secondary) {
                showConsent = false
            }
        }
    }

    @ViewBuilder
    private var excerptSection: some View {
        SectionHeaderView(title: title("הקטע הנבחר", "Selected excerpt"), increasedTopPadding: false)
        highlightedExcerpt
            .textSelection(.enabled)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 16)
            .padding(.vertical, 14)
            .background(Color.Shape.transparentTertiary)
            .clipShape(.rect(cornerRadius: 16))
            .id("pinkha.recognition.excerpt")
            .accessibilityIdentifier("pinkha.recognition.excerpt")
        if let review, !review.visibleOccurrences.isEmpty {
            HStack(spacing: 8) {
                StandardButton(title("האזכור הבא", "Next mention"), style: .secondarySmall) { self.review?.focusNext() }
                    .accessibilityIdentifier("pinkha.recognition.nextMention")
                StandardButton(title("נקה סימון", "Clear highlight"), style: .secondarySmall) { self.review?.focus(nil) }
                    .disabled(review.focusedOccurrenceID == nil)
            }
            .disabled(interaction.isBusy)
            .padding(.top, 12)
        }
    }

    @ViewBuilder
    private var discoverSection: some View {
        StandardButton(title("זהה מראי מקומות", "Recognize references"),
                       inProgress: interaction.isRecognizing, style: .primaryMedium) { showConsent = true }
            .disabled(interaction.isBusy)
            .accessibilityIdentifier("pinkha.recognition.discover")
            .padding(.top, 16)
        if attempted && !interaction.isBusy && message == nil
            && (review?.rejectedCandidateCount ?? 0) == 0 {
            PinkhaSheetMessage(text: title("לא נמצאו מראי מקומות בקטע הזה.", "No references were found in this excerpt."))
        }
    }

    private var highlightedExcerpt: AnytypeText {
        guard let preview = review?.preview else { return AnytypeText(selection.text, style: .bodyRegular) }
        return AnytypeText(preview.before, style: .bodyRegular)
            + AnytypeText(preview.highlighted, style: .bodyRegular).underline()
            + AnytypeText(preview.after, style: .bodyRegular)
    }

    @ViewBuilder
    private func candidateReview(_ current: PinkhaReferenceCandidateReview, showExcerpt: @escaping () -> Void) -> some View {
        SectionHeaderView(title: title("בחר ואשר כל קישור", "Choose and confirm each link"))
        if current.visibleOccurrences.isEmpty {
            PinkhaSheetMessage(text: title("כל ההצעות הוסתרו.", "All suggestions were dismissed."))
                .accessibilityIdentifier("pinkha.recognition.allDismissed")
        }
        if current.dismissedOccurrenceCount > 0 {
            StandardButton(title("הצג שוב הצעות שהוסתרו", "Show dismissed suggestions"), style: .secondarySmall) {
                review?.restoreDismissed()
            }
            .disabled(interaction.isBusy)
            .accessibilityIdentifier("pinkha.recognition.restoreSuggestions")
        }
        ForEach(current.visibleOccurrences) { occurrence in
            SectionHeaderView(title: title("אזכור \(occurrence.ordinal) מתוך \(current.occurrences.count)",
                                           "Mention \(occurrence.ordinal) of \(current.occurrences.count)")) {
                Button { review?.dismiss(occurrence.id) } label: {
                    AnytypeText(title("הסתר", "Dismiss"), style: .uxTitle2Regular)
                        .foregroundStyle(Color.Control.secondary)
                }
                .buttonStyle(.plain)
                .disabled(interaction.isBusy)
                .accessibilityLabel(title("הסתר הצעות לאזכור הזה", "Dismiss suggestions for this mention"))
                .accessibilityIdentifier("pinkha.recognition.dismiss.\(occurrence.id)")
            }
            mentionRow(occurrence, isFocused: current.focusedOccurrenceID == occurrence.id, showExcerpt: showExcerpt)
            ForEach(occurrence.candidates) { candidate in
                candidateRow(candidate)
            }
        }
    }

    private func mentionRow(_ occurrence: PinkhaReferenceCandidateReview.Occurrence, isFocused: Bool,
                            showExcerpt: @escaping () -> Void) -> some View {
        Button {
            if review?.focus(occurrence.id) == true { showExcerpt() }
        } label: {
            row(occurrence.citation, subtitle: nil, icon: isFocused ? .X24.tick : .X24.search)
        }
        .buttonStyle(.plain)
        .disabled(interaction.isBusy)
        .accessibilityIdentifier("pinkha.recognition.mention.\(occurrence.id)")
        .accessibilityValue(isFocused ? title("מסומן", "Highlighted") : "")
    }

    private func candidateRow(_ candidate: PinkhaReferenceCandidate) -> some View {
        Button { save(candidate) } label: {
            row(isHebrew ? candidate.hebrewReference ?? candidate.canonicalReference : candidate.canonicalReference,
                subtitle: candidate.isAmbiguous ? title("הפניה אפשרית", "Possible match") : nil,
                icon: linked.contains(candidate.id) ? .X24.tick : .X24.linkToExistingObject)
        }
        .buttonStyle(.plain)
        .disabled(interaction.isBusy || linked.contains(candidate.id))
        .accessibilityIdentifier("pinkha.recognition.candidate.\(candidate.id)")
    }

    private func row(_ text: String, subtitle: String?, icon: ImageAsset) -> some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 0) {
                AnytypeText(text, style: .uxBodyRegular)
                    .foregroundStyle(Color.Text.primary)
                if let subtitle {
                    AnytypeText(subtitle, style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
            }
            .multilineTextAlignment(.leading)
            .frame(maxWidth: .infinity, alignment: .leading)
            Image(asset: icon)
                .buttonDynamicForegroundStyle()
        }
        .padding(.vertical, 9)
        .frame(minHeight: 52)
        .newDivider()
        .fixTappableArea()
    }

    private func close() {
        guard interaction.canDismiss else { return }
        if interaction.cancelRecognition() { operation?.cancel() }
        dismiss()
    }

    private func recognize() {
        guard !interaction.isBusy else { return }
        message = nil
        guard currentSelection() == selection else {
            message = errorMessage(PinkhaRecognitionError.staleSelection); return
        }
        let consent = PinkhaReferenceConsent.userApproved(selection)
        guard let request = interaction.beginRecognition() else { return }
        operation = Task { @MainActor in
            do {
                let result = try await service.recognize(selection, consent: consent)
                try Task.checkCancellation()
                guard currentSelection() == selection else { throw PinkhaRecognitionError.staleSelection }
                guard interaction.finish(request) else { return }
                review = PinkhaReferenceCandidateReview(selectedText: selection.text, candidates: result)
                attempted = true
            } catch is CancellationError {
                interaction.finish(request)
            } catch {
                guard interaction.finish(request) else { return }
                message = errorMessage(error)
            }
        }
    }

    private func save(_ candidate: PinkhaReferenceCandidate) {
        guard !linked.contains(candidate.id),
              let request = interaction.beginConfirmation() else { return }
        message = nil
        operation = Task { @MainActor in
            do {
                guard currentSelection() == selection else { throw PinkhaRecognitionError.staleSelection }
                try await confirm(candidate, selection)
                guard interaction.finish(request) else { return }
                linked.insert(candidate.id)
            } catch {
                guard interaction.finish(request) else { return }
                // Cancellation or an error cannot establish that a native write
                // was rolled back. Only the original confirmation marks a link.
                message = confirmationErrorMessage(error)
            }
        }
    }

    private func confirmationErrorMessage(_ error: Error) -> String {
        if case .some(.staleSelection) = error as? PinkhaRecognitionError { return errorMessage(error) }
        return title("לא ניתן לאמת את הקישור. בדוק את המסמך לפני ניסיון נוסף.",
                     "The link could not be confirmed. Check the document before trying again.")
    }

    private func errorMessage(_ error: Error) -> String {
        switch error as? PinkhaRecognitionError {
        case .staleSelection:
            return title("הקטע השתנה. בחר אותו מחדש לפני זיהוי או קישור.", "The excerpt changed. Select it again before recognizing or linking.")
        case .excerptTooLong:
            return title("בחר קטע קצר יותר, עד 2,048 תווים.", "Select a shorter excerpt, up to 2,048 characters.")
        case .timedOut:
            return title("הזיהוי לא הסתיים בזמן. הטקסט שלך נשמר.", "Recognition timed out. Your text is unchanged.")
        case .consentRequired:
            return title("נדרש אישור לשליחת הקטע הזה לספריא.", "Consent is required to send this excerpt to Sefaria.")
        default:
            return title("לא ניתן להשלים כרגע. הטקסט שלך נשמר; אפשר לנסות שוב כשיש חיבור.",
                         "Unable to finish now. Your text is unchanged; try again when connected.")
        }
    }
}

@MainActor
enum PinkhaReferenceAssociationBridge {
    /// Reuses the canonical editor's permission, lifetime, resolver and readback path.
    static func confirm(candidate: PinkhaReferenceCandidate, selection: PinkhaReferenceSelection,
                        session: TorahEditorSession,
                        isCurrentSelection: @escaping @MainActor @Sendable () -> Bool) async throws {
        guard selection.spaceID == session.spaceId, selection.objectID == session.objectId,
              isCurrentSelection() else { throw PinkhaRecognitionError.staleSelection }
        let result = TorahEditorSession.SearchResult(id: candidate.id, scope: .references,
            providerValue: candidate.canonicalReference, labelHe: candidate.hebrewReference,
            labelEn: candidate.canonicalReference, fallbackTitle: candidate.canonicalReference, fallbackSubtitle: nil)
        _ = try await session.link(result,
            to: .init(spaceId: selection.spaceID, objectId: selection.objectID, scope: .block(selection.blockID)),
            rawQuery: candidate.citation, isCurrentRequest: isCurrentSelection)
    }
}
