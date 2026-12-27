import SwiftUI
import PinkhaKit

struct PinkhaResearchQuestionEditor: View {
    let model: PinkhaResearchWorkspaceModel
    let expected: PinkhaOpenQuestion?
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var text: String
    @State private var resolution: String
    @State private var kind: PinkhaQuestionKind
    @State private var state: PinkhaQuestionState
    @State private var error: Error?
    @State private var submitted: PinkhaOpenQuestion?
    @State private var isSubmitting = false
    @State private var keyboard = PinkhaKeyboardCloser()
    @State private var closingKeyboard: Task<Void, Never>?

    init(model: PinkhaResearchWorkspaceModel, expected: PinkhaOpenQuestion?) {
        self.model = model
        self.expected = expected
        _text = State(initialValue: expected?.text ?? "")
        _resolution = State(initialValue: expected?.resolution ?? "")
        _kind = State(initialValue: expected?.kind ?? .needsStudy)
        _state = State(initialValue: expected?.state ?? .open)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ text: PinkhaText) -> String { text.string(hebrew: he) }

    var body: some View {
        NavigationStack {
            PinkhaStudyList {
                PinkhaStudySection(tr("Question")) {
                    PinkhaStudyTextEditor(tr("Question text"), text: $text, minHeight: 120)
                        .accessibilityIdentifier("pinkha-question-text")
                    PinkhaStudyPicker(tr("Kind"), value: PinkhaResearchQuestionKindText.label(kind, hebrew: he), selection: $kind) {
                        ForEach(PinkhaResearchQuestionKindText.orderedKinds, id: \.self) { kind in
                            Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he)).tag(kind)
                        }
                    }
                }
                PinkhaStudySection(tr("Resolution")) {
                    PinkhaStudyTextEditor(tr("Resolution text"), text: $resolution, minHeight: 100)
                    PinkhaStudyToggle(tr("Resolved"), isOn: Binding(
                        get: { state == .resolved }, set: { state = $0 ? .resolved : .open }))
                }
                if let error {
                    PinkhaStudyMessage(PinkhaResearchErrorText.message(error, hebrew: he))
                }
            }
            .disabled(isSubmitting)
            .pinkhaStudyHeader(expected == nil ? tr("New question") : tr("Edit question")) {
                PinkhaStudyHeaderButton(tr("Cancel")) {
                    closingKeyboard?.cancel()
                    dismiss()
                }.disabled(isSubmitting)
            } trailing: {
                PinkhaStudyHeaderTextButton(tr("Save")) { save() }
                .disabled(isTextBlank || isSubmitting || model.isSaving || !model.canEdit())
                .accessibilityIdentifier("pinkha-question-save")
            }
        }
        // From the tap on, so a swipe cannot hide the result of a save.
        .interactiveDismissDisabled(isSubmitting || closingKeyboard != nil)
        .presentationDetents([.medium, .large])
        .onDisappear { closingKeyboard?.cancel() }
    }

    private var isTextBlank: Bool { text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }

    /// The keyboard must be fully closed before the form locks and the sheet
    /// closes. Doing both at once froze the app (docs/FORK_DECISIONS.md).
    private func save() {
        guard !isSubmitting, closingKeyboard == nil else { return }
        closingKeyboard = Task {
            let closed = await keyboard.close()
            closingKeyboard = nil
            guard closed, !isTextBlank else { return }
            await submit()
        }
    }

    private func submit() async {
        do {
            // Read only now: closing the keyboard can still commit typed text.
            let draft = try submission()
            submitted = draft
            isSubmitting = true
            error = nil
            defer { isSubmitting = false }
            try await model.saveQuestion(draft, expected: expected)
            dismiss()
        } catch {
            self.error = error
        }
    }

    private func submission() throws -> PinkhaOpenQuestion {
        var draft: PinkhaOpenQuestion
        if let existing = submitted ?? expected { draft = existing }
        else {
            guard let blockID = model.questionBlockID() else { throw PinkhaResearchError.missingBlock }
            draft = try PinkhaOpenQuestion(spaceID: model.repository.spaceID, objectID: model.repository.objectID,
                blockID: blockID, anchor: model.selectedAnchor(), text: text, kind: kind,
                state: state, resolution: resolution)
        }
        // Keep the exact identity and timestamp on an identical manual retry.
        // Changing an uncertain draft retains its id and conflicts if the old
        // value was already saved; it cannot create a duplicate or overwrite it.
        if !draft.text.utf8.elementsEqual(text.utf8) || !draft.resolution.utf8.elementsEqual(resolution.utf8)
            || draft.kind != kind || draft.state != state {
            draft.text = text; draft.resolution = resolution; draft.kind = kind; draft.state = state
            draft.updatedAt = Date()
        }
        return draft
    }
}

struct PinkhaResearchGroupEditor: View {
    let model: PinkhaResearchWorkspaceModel
    let source: PinkhaCollectedSource
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var group: String
    @State private var error: Error?
    @State private var isSubmitting = false

    init(model: PinkhaResearchWorkspaceModel, source: PinkhaCollectedSource) {
        self.model = model
        self.source = source
        _group = State(initialValue: source.group)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }

    var body: some View {
        NavigationStack {
            PinkhaStudyList {
                FramedTextField(placeholder: PinkhaText.string("Topic", hebrew: he), shouldFocus: false, text: $group)
                    .accessibilityIdentifier("pinkha-group-name")
                if !model.groups.isEmpty {
                    PinkhaStudySection(PinkhaText.string("Existing topics", hebrew: he)) {
                        ForEach(model.groups, id: \.self) { name in
                            Button { group = name } label: {
                                HStack(spacing: 12) {
                                    AnytypeText(name, style: .uxBodyRegular)
                                        .foregroundStyle(Color.Text.primary)
                                    Spacer(minLength: 0)
                                    if name == group { PinkhaStudyCheckmark() }
                                }
                                .pinkhaStudyCell()
                            }
                            .buttonStyle(.plain)
                            .pinkhaStudyRow()
                            .accessibilityAddTraits(name == group ? .isSelected : [])
                        }
                    }
                }
                if let error {
                    PinkhaStudyMessage(PinkhaResearchErrorText.message(error, hebrew: he))
                }
            }
            .disabled(isSubmitting)
            .pinkhaStudyHeader(PinkhaText.string("Group by topic", hebrew: he)) {
                PinkhaStudyHeaderButton(PinkhaText.string("Cancel", hebrew: he)) { dismiss() }.disabled(isSubmitting)
            } trailing: {
                PinkhaStudyHeaderTextButton(PinkhaText.string("Save", hebrew: he)) {
                    guard !isSubmitting else { return }
                    let submittedGroup = group.trimmingCharacters(in: .whitespacesAndNewlines)
                    isSubmitting = true
                    error = nil
                    Task {
                        defer { isSubmitting = false }
                        do {
                            try await model.saveGroup(submittedGroup, for: source)
                            dismiss()
                        } catch {
                            self.error = error
                        }
                    }
                }
                .disabled(!model.canEdit() || isSubmitting || model.isSaving)
                .accessibilityIdentifier("pinkha-group-save")
            }
        }
        .interactiveDismissDisabled(isSubmitting)
        .presentationDetents([.medium])
    }
}

/// The list and editor use the same existing labels and ordering. These are
/// presentation labels only; persisted enum values remain unchanged.
enum PinkhaResearchQuestionKindText {
    static let orderedKinds: [PinkhaQuestionKind] = [.needsStudy, .question, .proofToCheck, .unfinishedAnswer]

    static func filterLabel(_ kind: PinkhaQuestionKind?, hebrew: Bool) -> String {
        kind.map { label($0, hebrew: hebrew) } ?? (PinkhaText.string("All kinds", hebrew: hebrew))
    }

    static func label(_ kind: PinkhaQuestionKind, hebrew: Bool) -> String {
        switch kind {
        case .needsStudy: return PinkhaText.string("Needs study", hebrew: hebrew)
        case .question: return PinkhaText.string("Question", hebrew: hebrew)
        case .proofToCheck: return PinkhaText.string("Proof to check", hebrew: hebrew)
        case .unfinishedAnswer: return PinkhaText.string("Unfinished answer", hebrew: hebrew)
        }
    }
}
