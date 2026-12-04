import SwiftUI
import PinkhaKit

private struct PinkhaRevisionPreview: Identifiable { let id: String }

struct PinkhaRevisionHistoryView: View {
    @State private var model: PinkhaNativeRevisionController
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var editionName = ""
    @State private var namingRevision: String?
    @State private var showName = false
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
                        namingRevision = nil; editionName = ""; showName = true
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
                                    namingRevision = revision.id; editionName = ""; showName = true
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
                ToolbarItem(placement: .cancellationAction) { Button(title("סגור", "Close")) { dismiss() } }
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        run { try await model.refresh(preservingSelection: [previous, current]) }
                    } label: { Image(systemName: "arrow.clockwise") }
                        .disabled(model.busy)
                }
            }
            .alert(title("שם המהדורה", "Edition name"), isPresented: $showName) {
                TextField(title("שם", "Name"), text: $editionName)
                Button(title("שמור", "Save")) {
                    run {
                        if let namingRevision { try await model.nameEdition(namingRevision, name: editionName) }
                        else { try await model.nameCurrentEdition(editionName) }
                    }
                }
                Button(title("ביטול", "Cancel"), role: .cancel) {}
            }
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
