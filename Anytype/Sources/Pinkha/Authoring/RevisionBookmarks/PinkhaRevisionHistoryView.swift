import SwiftUI
import PinkhaKit

private struct PinkhaRevisionPreview: Identifiable { let id: String }

struct PinkhaRevisionHistoryView: View {
    @State private var model: PinkhaNativeRevisionController
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var naming = PinkhaRevisionNamingPresentation()
    @State private var namingMessage: String?
    @FocusState private var namingFieldFocused: Bool
    @State private var showRestore = false
    @State private var restorePlan: PinkhaNativeRevisionController.RestorePlan?
    @State private var previewRevision: PinkhaRevisionPreview?
    @State private var previous = ""
    @State private var current = ""
    @State private var message: String?
    @State private var comparison = PinkhaRevisionComparisonPresentation()
    @State private var comparisonTask: Task<Void, Never>?
    @State private var comparisonMessage: String?

    init(model: PinkhaNativeRevisionController) { _model = State(initialValue: model) }

    var body: some View {
        NavigationStack {
            List {
                if let message { Section { Text(message).foregroundStyle(.secondary) } }
                Section(title("מהדורות", "Editions")) {
                    Button(title("שמור מהדורה נוכחית", "Name current edition")) {
                        presentNaming(.current)
                    }
                    .disabled(model.busy)
                    .accessibilityIdentifier("pinkha.history.nameCurrent")
                    ForEach(model.editions) { edition in
                        HStack {
                            Button {
                                previewRevision = PinkhaRevisionPreview(id: edition.nativeRevisionID)
                            } label: {
                                VStack(alignment: .leading) {
                                    Text(edition.name)
                                    Text(edition.createdAt, style: .date).font(.caption).foregroundStyle(.secondary)
                                }
                            }
                            Spacer()
                            Button(title("שחזר", "Restore")) { prepareRestore(edition.nativeRevisionID) }
                                .disabled(model.busy)
                        }
                    }
                }
                Section(title("השוואת נוסחים", "Compare revisions")) {
                    revisionPicker(title("לפני", "Before"), selection: $previous)
                    revisionPicker(title("אחרי", "After"), selection: $current)
                    Button(title("השווה", "Compare")) {
                        compareSelectedRevisions()
                    }
                    .disabled(model.busy || previous.isEmpty || current.isEmpty || previous == current)
                    .accessibilityIdentifier("pinkha.history.compare")
                    comparisonStatus
                    if let changes = comparison.changes(for: comparisonPair) {
                        ForEach(changes) { change in
                            VStack(alignment: .leading, spacing: 8) {
                                if let before = change.before {
                                    Label(title("לפני", "Before"), systemImage: "minus.circle").font(.caption)
                                    Text(before).textSelection(.enabled)
                                }
                                if let after = change.after {
                                    Label(title("אחרי", "After"), systemImage: "plus.circle").font(.caption)
                                    Text(after).textSelection(.enabled)
                                }
                                if change.moved { Label(title("המיקום השתנה", "Position changed"), systemImage: "arrow.up.arrow.down").font(.caption) }
                            }
                            .accessibilityIdentifier("pinkha.history.change.\(change.id)")
                        }
                    }
                }
                Section(title("היסטוריה מקורית", "Native history")) {
                    ForEach(model.versions, id: \.byteID) { revision in
                        HStack {
                            Button { previewRevision = PinkhaRevisionPreview(id: revision.id) } label: {
                                Text(revision.date, format: .dateTime.year().month().day().hour().minute())
                            }
                            Spacer()
                            Menu {
                                Button(title("תן שם למהדורה", "Name edition")) {
                                    presentNaming(.revision(revision.id))
                                }
                                Button(title("שחזר", "Restore")) { prepareRestore(revision.id) }
                            } label: { Image(systemName: "ellipsis.circle") }
                            .disabled(model.busy)
                        }
                    }
                    if model.canLoadOlderHistory {
                        Button(title("טען מהדורות קודמות", "Load older revisions")) {
                            run { try await model.loadOlderHistory() }
                        }
                        .disabled(model.busy || model.isLoadingOlderHistory)
                        .accessibilityIdentifier("pinkha.history.loadOlder")
                    }
                }
                if model.busy { ProgressView() }
            }
            .navigationTitle(title("מהדורות והיסטוריה", "Editions and history"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(title("סגור", "Close")) {
                        guard !naming.isSubmitting else { return }
                        dismiss()
                    }.disabled(naming.isSubmitting)
                }
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        run { try await model.refresh(preservingSelection: [previous, current]) }
                    } label: { Image(systemName: "arrow.clockwise") }
                        .disabled(model.busy)
                }
            }
            .sheet(isPresented: namingIsPresented) { namingForm }
            .confirmationDialog(title("לשחזר את המהדורה?", "Restore this edition?"),
                                isPresented: $showRestore, titleVisibility: .visible) {
                Button(title("שמור נקודת חזרה ושחזר", "Keep recovery point and restore"), role: .destructive) {
                    guard let plan = restorePlan else { return }
                    run {
                        try await model.restoreConfirmed(plan, recoveryName: title("לפני שחזור", "Before restore"))
                        restorePlan = nil
                    }
                }
                Button(title("ביטול", "Cancel"), role: .cancel) { restorePlan = nil }
            } message: {
                Text(title("הנוסח הנוכחי יישמר בהיסטוריה המקורית כנקודת חזרה. אם המסמך השתנה, השחזור ייעצר.",
                           "The current revision is kept in native history as a recovery point. If the document changed, restoration stops."))
            }
            .sheet(item: $previewRevision) { revision in
                NavigationStack {
                    EditorPageCoordinatorView(data: EditorPageObject(objectId: model.objectID, spaceId: model.spaceID,
                        mode: .version(revision.id), usecase: .embedded), showHeader: true)
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(title("סגור", "Close")) { previewRevision = nil }
                        }
                    }
                }
            }
        }
        .interactiveDismissDisabled(naming.isSubmitting)
        .onDisappear { retireComparison() }
        .task {
            guard !model.busy else { return }
            retireComparison()
            model.busy = true
            defer { model.busy = false }
            do {
                try await model.refresh()
                current = model.versions.first?.id ?? ""
                previous = model.versions.dropFirst().first?.id ?? ""
            } catch { message = errorMessage(error) }
        }
    }

    private var namingIsPresented: Binding<Bool> {
        Binding(get: { naming.isPresented }, set: { presented in
            if !presented { _ = naming.dismiss() }
        })
    }

    private var namingForm: some View {
        NavigationStack {
            Form {
                Section(title("שם המהדורה", "Edition name")) {
                    TextField(title("שם", "Name"), text: Binding(
                        get: { naming.name },
                        set: { _ = naming.updateName($0) }))
                        .focused($namingFieldFocused)
                        .submitLabel(.done)
                        .onSubmit { submitNaming() }
                        .disabled(naming.isSubmitting)
                        .accessibilityIdentifier("pinkha.history.naming.text")
                    Text(title("עד 120 תווים. השם מתייחס למהדורה בהיסטוריה המקורית.",
                               "Up to 120 characters. The name refers to a revision in native history."))
                        .font(.caption).foregroundStyle(.secondary)
                }
                if let target = naming.target {
                    Section(title("מהדורה", "Revision")) {
                        switch target {
                        case .current:
                            Text(title("הנוסח הנוכחי שנשמר בהיסטוריה", "Current text saved in native history"))
                        case .revision(let id):
                            if let choice = model.comparisonChoices(selectedIDs: [id])
                                .first(where: { $0.byteID == Data(id.utf8) }) {
                                revisionLabel(choice)
                            } else {
                                Text(id)
                            }
                        }
                    }
                }
                if let namingMessage {
                    Section {
                        Text(namingMessage).foregroundStyle(.secondary)
                            .accessibilityIdentifier("pinkha.history.naming.error")
                        if naming.hasFailedAcknowledgement {
                            Text(title("השם שהקלדת נשמר כאן. אם השמירה הושלמה לפני התקלה, הוא עשוי כבר להופיע ברשימת המהדורות.",
                                       "Your entered name is kept here. If saving finished before the error, it may already appear in the editions list."))
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
                if naming.isSubmitting {
                    ProgressView(title("שומר את השם…", "Saving name…"))
                        .accessibilityIdentifier("pinkha.history.naming.saving")
                }
            }
            .navigationTitle(title("שם המהדורה", "Edition name"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(title("ביטול", "Cancel")) { _ = naming.dismiss() }
                        .disabled(naming.isSubmitting)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(title("שמירה", "Save")) { submitNaming() }
                        .disabled(!naming.canSubmit || model.busy)
                        .accessibilityIdentifier("pinkha.history.naming.save")
                }
            }
        }
        .interactiveDismissDisabled(naming.isSubmitting)
        .presentationDetents([.medium, .large])
        .onAppear { if !naming.isSubmitting { namingFieldFocused = true } }
        .accessibilityIdentifier("pinkha.history.naming")
    }

    private func presentNaming(_ target: PinkhaRevisionNamingPresentation.Target) {
        guard !model.busy, naming.present(target) else { return }
        namingMessage = nil
    }

    private func submitNaming() {
        guard !model.busy, let request = naming.begin() else { return }
        // Capture the exact target and text synchronously before scheduling.
        model.busy = true
        message = nil
        namingMessage = nil
        namingFieldFocused = false
        Task { @MainActor in
            defer { model.busy = false }
            do {
                try Task.checkCancellation()
                switch request.target {
                case .current:
                    try await model.nameCurrentEdition(request.name)
                case .revision(let id):
                    try await model.nameEdition(id, name: request.name)
                }
                // A returned original acknowledgement is not reversed by a
                // cancellation check after that operation has completed.
                _ = naming.complete(request)
            } catch {
                if naming.fail(request) {
                    namingMessage = errorMessage(error)
                    namingFieldFocused = true
                }
            }
        }
    }

    private func revisionPicker(_ label: String, selection: Binding<String>) -> some View {
        let choices = model.comparisonChoices(selectedIDs: [previous, current])
        let byteSelection = Binding<Data>(
            get: { Data(selection.wrappedValue.utf8) },
            set: { key in
                let value: String
                if key.isEmpty { value = "" }
                else if let choice = choices.first(where: { $0.byteID == key }) { value = choice.id }
                else { return }
                guard !selection.wrappedValue.utf8.elementsEqual(value.utf8) else { return }
                retireComparison()
                selection.wrappedValue = value
            })
        return Picker(label, selection: byteSelection) {
            Text(title("בחר מהדורה", "Choose a revision")).tag(Data())
            ForEach(choices, id: \.byteID) { choice in
                revisionLabel(choice).tag(choice.byteID)
            }
        }
        .disabled(model.busy)
    }

    private func revisionLabel(_ choice: PinkhaRevisionHistoryChoice) -> Text {
        if !choice.names.isEmpty { return Text(choice.names.joined(separator: " · ")) }
        if let date = choice.nativeDate {
            return Text(date, format: .dateTime.year().month().day().hour().minute())
        }
        return Text(choice.id)
    }

    private var comparisonPair: PinkhaRevisionComparisonPresentation.Pair {
        .init(previous: previous, current: current)
    }

    @ViewBuilder
    private var comparisonStatus: some View {
        switch comparison.phase(for: comparisonPair) {
        case .notCompared:
            Text(title("בחר שתי מהדורות ולחץ על השווה.", "Choose two revisions, then Compare."))
                .font(.caption).foregroundStyle(.secondary)
                .accessibilityIdentifier("pinkha.history.comparison.notCompared")
        case .loading:
            Text(title("משווה את המהדורות שנבחרו…", "Comparing the selected revisions…"))
                .font(.caption).foregroundStyle(.secondary)
        case .completed:
            if comparison.changes(for: comparisonPair)?.isEmpty == true {
                Text(title("לא נמצאו הבדלי טקסט או סדר בלוקים בין המהדורות שנבחרו.",
                           "No text or block-order differences were found between the selected revisions."))
                    .foregroundStyle(.secondary)
                    .accessibilityIdentifier("pinkha.history.comparison.noChanges")
            }
        case .failed:
            Text(comparisonMessage ?? title("ההשוואה לא הושלמה. נסה שוב.", "Comparison did not complete. Try again."))
                .foregroundStyle(.secondary)
                .accessibilityIdentifier("pinkha.history.comparison.failed")
        }
    }

    private func compareSelectedRevisions() {
        guard !model.busy, let request = comparison.begin(for: comparisonPair) else { return }
        model.busy = true
        message = nil
        comparisonMessage = nil
        comparisonTask = Task { @MainActor in
            defer {
                model.busy = false
                comparisonTask = nil
            }
            do {
                try Task.checkCancellation()
                try await model.compare(previous: request.pair.previous, current: request.pair.current)
                try Task.checkCancellation()
                _ = comparison.complete(request, changes: model.changes, selected: comparisonPair)
            } catch is CancellationError {
                _ = comparison.cancel(request)
            } catch {
                if comparison.fail(request, selected: comparisonPair) {
                    comparisonMessage = errorMessage(error)
                }
            }
        }
    }

    private func retireComparison() {
        comparisonTask?.cancel()
        comparison.invalidate()
        comparisonMessage = nil
        // The original operation keeps busy until its read actually settles.
    }

    private func prepareRestore(_ id: String) {
        run { restorePlan = try await model.prepareRestore(id); showRestore = true }
    }

    private func run(_ action: @escaping @MainActor () async throws -> Void) {
        guard !model.busy else { return }
        model.busy = true; message = nil
        Task { @MainActor in
            defer { model.busy = false }
            do { try await action() }
            catch is CancellationError { return }
            catch { message = errorMessage(error) }
        }
    }

    private func title(_ hebrew: String, _ english: String) -> String {
        locale.language.languageCode?.identifier == "he" ? hebrew : english
    }

    private func errorMessage(_ error: Error) -> String {
        switch error as? PinkhaRevisionError {
        case .currentRevisionNotDurable:
            return title("העריכות האחרונות עדיין אינן זמינות בהיסטוריה. נסה שוב לאחר שהשמירה תסתיים.",
                         "The latest edits are not available in native history yet. Try again after saving finishes.")
        case .documentChanged:
            return title("המסמך השתנה. לא בוצע שחזור; בדוק שוב את המהדורה.", "The document changed. No restore was performed; review the edition again.")
        case .invalidName:
            return title("הזן שם באורך של עד 120 תווים.", "Enter a name of up to 120 characters.")
        case .permissionDenied:
            return title("אין הרשאה לשנות את המסמך הזה.", "You do not have permission to change this document.")
        default:
            if let recovery = model.recoveryRevisionID {
                return title("לא ניתן לאמת את הפעולה. נקודת החזרה בהיסטוריה: ", "The operation could not be verified. Native recovery revision: ") + recovery
            }
            return title("לא ניתן להשלים את הפעולה כרגע. המהדורות המקוריות נשמרו.",
                         "Unable to finish this operation now. The original revisions have been retained.")
        }
    }
}
