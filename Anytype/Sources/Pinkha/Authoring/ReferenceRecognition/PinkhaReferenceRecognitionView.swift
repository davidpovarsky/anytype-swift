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
    @State private var candidates: [PinkhaReferenceCandidate] = []
    @State private var linked = Set<String>()
    @State private var attempted = false
    @State private var busy = false
    @State private var showConsent = false
    @State private var message: String?
    @State private var operation: Task<Void, Never>?

    var body: some View {
        NavigationStack {
            List {
                Section(title("הקטע הנבחר", "Selected excerpt")) {
                    Text(selection.text).textSelection(.enabled)
                }
                if let message {
                    Section { Text(message).foregroundStyle(.secondary).accessibilityIdentifier("pinkha.recognition.message") }
                }
                if candidates.isEmpty {
                    Section {
                        Button(title("זהה מראי מקומות", "Recognize references")) { showConsent = true }
                            .disabled(busy)
                            .accessibilityIdentifier("pinkha.recognition.discover")
                        if busy { ProgressView(title("מזהה…", "Recognizing…")) }
                        if attempted && !busy && message == nil {
                            Text(title("לא נמצאו מראי מקומות בקטע הזה.", "No references were found in this excerpt."))
                                .foregroundStyle(.secondary)
                        }
                    }
                } else {
                    Section(title("בחר ואשר כל קישור", "Choose and confirm each link")) {
                        ForEach(candidates) { candidate in
                            Button {
                                save(candidate)
                            } label: {
                                HStack(alignment: .top) {
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(candidate.citation).foregroundStyle(.primary)
                                        Text(isHebrew ? candidate.hebrewReference ?? candidate.canonicalReference : candidate.canonicalReference)
                                            .font(.subheadline).foregroundStyle(.secondary)
                                        if candidate.isAmbiguous {
                                            Text(title("הפניה אפשרית", "Possible match")).font(.caption).foregroundStyle(.secondary)
                                        }
                                    }
                                    Spacer()
                                    Image(systemName: linked.contains(candidate.id) ? "checkmark.circle.fill" : "link")
                                }
                            }
                            .disabled(busy || linked.contains(candidate.id))
                            .accessibilityIdentifier("pinkha.recognition.candidate.\(candidate.id)")
                        }
                    }
                }
            }
            .navigationTitle(title("מראי מקומות", "References"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(title("סגור", "Close")) { operation?.cancel(); dismiss() }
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
        .onDisappear {
            operation?.cancel()
            Task { await service.clearEphemeralCache() }
        }
    }

    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ hebrew: String, _ english: String) -> String { isHebrew ? hebrew : english }

    private func recognize() {
        operation?.cancel()
        message = nil
        guard currentSelection() == selection else {
            message = errorMessage(PinkhaRecognitionError.staleSelection); return
        }
        let consent = PinkhaReferenceConsent.userApproved(selection)
        busy = true
        operation = Task { @MainActor in
            defer { busy = false }
            do {
                let result = try await service.recognize(selection, consent: consent)
                try Task.checkCancellation()
                guard currentSelection() == selection else { throw PinkhaRecognitionError.staleSelection }
                candidates = result; attempted = true
            } catch is CancellationError {
                return
            } catch { message = errorMessage(error) }
        }
    }

    private func save(_ candidate: PinkhaReferenceCandidate) {
        guard !busy, !linked.contains(candidate.id) else { return }
        busy = true; message = nil
        operation = Task { @MainActor in
            defer { busy = false }
            do {
                guard currentSelection() == selection else { throw PinkhaRecognitionError.staleSelection }
                try await confirm(candidate, selection)
                try Task.checkCancellation()
                linked.insert(candidate.id)
            } catch is CancellationError { return }
            catch { message = errorMessage(error) }
        }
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
