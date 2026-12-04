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

    init(model: PinkhaResearchWorkspaceModel, expected: PinkhaOpenQuestion?) {
        self.model = model
        self.expected = expected
        _text = State(initialValue: expected?.text ?? "")
        _resolution = State(initialValue: expected?.resolution ?? "")
        _kind = State(initialValue: expected?.kind ?? .needsStudy)
        _state = State(initialValue: expected?.state ?? .open)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        NavigationStack {
            Form {
                Section(tr("קושיה", "Question")) {
                    TextEditor(text: $text)
                        .frame(minHeight: 120)
                        .accessibilityLabel(tr("תוכן הקושיה", "Question text"))
                        .accessibilityIdentifier("pinkha-question-text")
                    Picker(tr("סוג", "Kind"), selection: $kind) {
                        Text(tr("צריך עיון", "Needs study")).tag(PinkhaQuestionKind.needsStudy)
                        Text(tr("קושיה", "Question")).tag(PinkhaQuestionKind.question)
                        Text(tr("ראיה לבדיקה", "Proof to check")).tag(PinkhaQuestionKind.proofToCheck)
                        Text(tr("תירוץ לא גמור", "Unfinished answer")).tag(PinkhaQuestionKind.unfinishedAnswer)
                    }
                }
                Section(tr("תירוץ", "Resolution")) {
                    TextEditor(text: $resolution)
                        .frame(minHeight: 100)
                        .accessibilityLabel(tr("תוכן התירוץ", "Resolution text"))
                    Toggle(tr("נפתר", "Resolved"), isOn: Binding(
                        get: { state == .resolved }, set: { state = $0 ? .resolved : .open }))
                }
                if let error {
                    Text(PinkhaResearchErrorText.message(error, hebrew: he))
                        .foregroundStyle(Color.Text.secondary)
                }
            }
            .disabled(isSubmitting)
            .navigationTitle(expected == nil ? tr("קושיה חדשה", "New question") : tr("עריכת קושיה", "Edit question"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("ביטול", "Cancel")) { dismiss() }.disabled(isSubmitting)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("שמירה", "Save")) {
                        guard !isSubmitting else { return }
                        do {
                            let draft = try submission()
                            submitted = draft
                            isSubmitting = true
                            error = nil
                            Task {
                                defer { isSubmitting = false }
                                do {
                                    try await model.saveQuestion(draft, expected: expected)
                                    dismiss()
                                } catch {
                                    self.error = error
                                }
                            }
                        } catch {
                            self.error = error
                        }
                    }
                    .disabled(text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                              || isSubmitting || model.isSaving || !model.canEdit())
                    .accessibilityIdentifier("pinkha-question-save")
                }
            }
        }
        .interactiveDismissDisabled(isSubmitting)
        .presentationDetents([.medium, .large])
    }

    private func submission() throws -> PinkhaOpenQuestion {
        var draft: PinkhaOpenQuestion
        if let existing = submitted ?? expected { draft = existing }
        else {
            guard let blockID = model.selectedBlockID() else { throw PinkhaResearchError.missingBlock }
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
            Form {
                TextField(he ? "סוגיה" : "Topic", text: $group)
                    .accessibilityIdentifier("pinkha-group-name")
                if !model.groups.isEmpty {
                    ForEach(model.groups, id: \.self) { name in
                        Button(name) { group = name }
                    }
                }
                if let error {
                    Text(PinkhaResearchErrorText.message(error, hebrew: he)).foregroundStyle(Color.Text.secondary)
                }
            }
            .disabled(isSubmitting)
            .navigationTitle(he ? "שיוך לסוגיה" : "Group by topic")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(he ? "ביטול" : "Cancel") { dismiss() }.disabled(isSubmitting)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(he ? "שמירה" : "Save") {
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
        }
        .interactiveDismissDisabled(isSubmitting)
        .presentationDetents([.medium])
    }
}
