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
        NavigationStack {
            ScrollViewReader { proxy in
                List {
                    Section(title("הקטע הנבחר", "Selected excerpt")) {
                        highlightedExcerpt.textSelection(.enabled)
                            .id("pinkha.recognition.excerpt")
                            .accessibilityIdentifier("pinkha.recognition.excerpt")
                        if let review, !review.visibleOccurrences.isEmpty {
                            if review.focusedOccurrenceID != nil {
                                Text(title("האזכור הנבחר מסומן בקו תחתי; הטקסט המקורי אינו משתנה.",
                                           "The selected mention is underlined; the original text is unchanged."))
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                            HStack {
                                Button(title("האזכור הבא", "Next mention")) { self.review?.focusNext() }
                                    .accessibilityIdentifier("pinkha.recognition.nextMention")
                                Spacer()
                                Button(title("נקה סימון", "Clear highlight")) { self.review?.focus(nil) }
                                    .disabled(review.focusedOccurrenceID == nil)
                            }
                            .disabled(interaction.isBusy)
                        }
                    }
                    if let message {
                        Section { Text(message).foregroundStyle(.secondary).accessibilityIdentifier("pinkha.recognition.message") }
                    }
                    if let review, !review.occurrences.isEmpty {
                        candidateReview(review) {
                            withAnimation { proxy.scrollTo("pinkha.recognition.excerpt", anchor: .top) }
                        }
                    } else {
                        Section {
                            Button(title("זהה מראי מקומות", "Recognize references")) { showConsent = true }
                                .disabled(interaction.isBusy)
                                .accessibilityIdentifier("pinkha.recognition.discover")
                            if interaction.isRecognizing { ProgressView(title("מזהה…", "Recognizing…")) }
                            if attempted && !interaction.isBusy && message == nil
                                && (review?.rejectedCandidateCount ?? 0) == 0 {
                                Text(title("לא נמצאו מראי מקומות בקטע הזה.", "No references were found in this excerpt."))
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                    if (review?.rejectedCandidateCount ?? 0) > 0 {
                        Section {
                            Text(title("חלק מההצעות לא התאימו למיקום המקורי בקטע ולא הוצגו.",
                                       "Some suggestions did not match their original position in the excerpt and were not shown."))
                                .font(.caption).foregroundStyle(.secondary)
                                .accessibilityIdentifier("pinkha.recognition.unmatchedSuggestions")
                        }
                    }
                    if interaction.isConfirming {
                        Section {
                            ProgressView(title("מאשר קישור…", "Confirming link…"))
                                .accessibilityIdentifier("pinkha.recognition.confirming")
                        }
                    }
                }
                .navigationTitle(title("מראי מקומות", "References"))
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button(title("סגור", "Close")) { close() }
                            .disabled(!interaction.canDismiss)
                    }
                }
                .confirmationDialog(title("לשלוח את הקטע הנבחר לספריא?", "Send the selected excerpt to Sefaria?"),
                                    isPresented: $showConsent, titleVisibility: .visible) {
                    Button(title("שלח את הקטע הזה", "Send this excerpt")) { recognize() }
                    Button(title("ביטול", "Cancel"), role: .cancel) {}
                } message: {
                    Text(title("הקטע המוצג יישלח לשירות חיצוני לזיהוי. קישורים יישמרו רק לאחר שתאשר אותם.",
                               "The displayed excerpt will be sent to an external service for recognition. Links are saved only when you confirm them."))
                }
            }
        }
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

    private var highlightedExcerpt: Text {
        guard let preview = review?.preview else { return Text(verbatim: selection.text) }
        return Text(verbatim: preview.before)
            + Text(verbatim: preview.highlighted).underline()
            + Text(verbatim: preview.after)
    }

    @ViewBuilder
    private func candidateReview(_ current: PinkhaReferenceCandidateReview, showExcerpt: @escaping () -> Void) -> some View {
        Section(title("בחר ואשר כל קישור", "Choose and confirm each link")) {
            if current.visibleOccurrences.isEmpty {
                Text(title("כל ההצעות הוסתרו.", "All suggestions were dismissed."))
                    .foregroundStyle(.secondary)
                    .accessibilityIdentifier("pinkha.recognition.allDismissed")
            } else {
                Text(title("בחר אזכור כדי לראות אותו בהקשר, ואז אשר את המקור המתאים.",
                           "Select a mention to see it in context, then confirm the matching source."))
                    .font(.caption).foregroundStyle(.secondary)
            }
            if current.dismissedOccurrenceCount > 0 {
                Button(title("הצג שוב הצעות שהוסתרו", "Show dismissed suggestions")) {
                    review?.restoreDismissed()
                }
                .disabled(interaction.isBusy)
                .accessibilityIdentifier("pinkha.recognition.restoreSuggestions")
            }
        }
        ForEach(current.visibleOccurrences) { occurrence in
            Section(title("אזכור \(occurrence.ordinal) מתוך \(current.occurrences.count)",
                          "Mention \(occurrence.ordinal) of \(current.occurrences.count)")) {
                Button {
                    if review?.focus(occurrence.id) == true { showExcerpt() }
                } label: {
                    Label(occurrence.citation,
                          systemImage: current.focusedOccurrenceID == occurrence.id ? "text.magnifyingglass" : "text.alignleading")
                }
                .disabled(interaction.isBusy)
                .accessibilityIdentifier("pinkha.recognition.mention.\(occurrence.id)")
                .accessibilityValue(current.focusedOccurrenceID == occurrence.id ? title("מסומן", "Highlighted") : "")
                ForEach(occurrence.candidates) { candidate in
                    candidateRow(candidate)
                }
                Button(title("הסתר הצעות לאזכור הזה", "Dismiss suggestions for this mention")) {
                    review?.dismiss(occurrence.id)
                }
                .disabled(interaction.isBusy)
                .accessibilityIdentifier("pinkha.recognition.dismiss.\(occurrence.id)")
            }
        }
    }

    private func candidateRow(_ candidate: PinkhaReferenceCandidate) -> some View {
        Button { save(candidate) } label: {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 4) {
                    Text(isHebrew ? candidate.hebrewReference ?? candidate.canonicalReference : candidate.canonicalReference)
                        .foregroundStyle(.primary)
                    if candidate.isAmbiguous {
                        Text(title("הפניה אפשרית", "Possible match")).font(.caption).foregroundStyle(.secondary)
                    }
                }
                Spacer()
                Image(systemName: linked.contains(candidate.id) ? "checkmark.circle.fill" : "link")
            }
        }
        .disabled(interaction.isBusy || linked.contains(candidate.id))
        .accessibilityIdentifier("pinkha.recognition.candidate.\(candidate.id)")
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
