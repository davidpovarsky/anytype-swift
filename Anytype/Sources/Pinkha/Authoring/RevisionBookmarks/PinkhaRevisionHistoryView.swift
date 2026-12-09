import SwiftUI
import PinkhaKit

private struct PinkhaRevisionPreview: Identifiable {
    // Presentation identity keeps a different block in the same revision from
    // reusing the previous editor's State. Native revision IDs stay unchanged.
    let id = UUID()
    let revisionID: String
    let blockID: String?

    init(revisionID: String, blockID: String? = nil) {
        self.revisionID = revisionID
        self.blockID = blockID
    }
}

struct PinkhaRevisionHistoryView: View {
    @State private var model: PinkhaNativeRevisionController
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var naming = PinkhaRevisionNamingPresentation()
    @State private var namingMessage: String?
    @FocusState private var namingFieldFocused: Bool
    @State private var restoration = PinkhaRevisionRestorePresentation()
    @State private var showsRestoreConfirmation = false
    @State private var restorePlan: PinkhaNativeRevisionController.RestorePlan?
    @State private var restoreTask: Task<Void, Never>?
    @State private var restoreMessage: String?
    @State private var previewRevision: PinkhaRevisionPreview?
    @State private var previous = ""
    @State private var current = ""
    @State private var message: String?
    @State private var comparison = PinkhaRevisionComparisonPresentation()
    @State private var comparisonTask: Task<Void, Never>?
    @State private var comparisonMessage: String?
    @State private var editionNameRemovalPresentationID = UUID()

    init(model: PinkhaNativeRevisionController) { _model = State(initialValue: model) }

    var body: some View {
        let removalReview = model.editionNameRemoval.review
        NavigationStack {
            List {
                if let message { Section { Text(message).foregroundStyle(.secondary) } }
                restoreStatus
                editionNameRemovalStatus
                Section(title("מהדורות", "Editions")) {
                    Button(title("שמור מהדורה נוכחית", "Name current edition")) {
                        presentNaming(.current)
                    }
                    .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
                    .accessibilityIdentifier("pinkha.history.nameCurrent")
                    ForEach(model.editions) { edition in
                        HStack {
                            Button {
                                previewRevision = PinkhaRevisionPreview(revisionID: edition.nativeRevisionID)
                            } label: {
                                VStack(alignment: .leading) {
                                    Text(edition.name)
                                    Text(edition.createdAt, style: .date).font(.caption).foregroundStyle(.secondary)
                                }
                            }
                            .disabled(restoration.isRestoring || model.isEditionNameRemovalActive)
                            Spacer()
                            Button(title("שחזר", "Restore")) { prepareRestore(edition.nativeRevisionID) }
                                .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
                            editionNameRemovalControl(edition)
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
                        let displayedPair = comparisonPair
                        ForEach(changes) { change in
                            VStack(alignment: .leading, spacing: 8) {
                                if let before = change.before {
                                    Label(title("לפני", "Before"), systemImage: "minus.circle").font(.caption)
                                    Text(before).textSelection(.enabled)
                                    Button(title("פתיחת הבלוק במהדורת לפני", "Open block in before revision"),
                                           systemImage: "doc.text.magnifyingglass") {
                                        previewComparedBlock(change.id, side: .before, displayedPair: displayedPair)
                                    }
                                    .font(.caption)
                                    .buttonStyle(.borderless)
                                    .disabled(model.busy)
                                    .accessibilityIdentifier("pinkha.history.change.before.\(change.id)")
                                }
                                if let after = change.after {
                                    Label(title("אחרי", "After"), systemImage: "plus.circle").font(.caption)
                                    Text(after).textSelection(.enabled)
                                    Button(title("פתיחת הבלוק במהדורת אחרי", "Open block in after revision"),
                                           systemImage: "doc.text.magnifyingglass") {
                                        previewComparedBlock(change.id, side: .after, displayedPair: displayedPair)
                                    }
                                    .font(.caption)
                                    .buttonStyle(.borderless)
                                    .disabled(model.busy)
                                    .accessibilityIdentifier("pinkha.history.change.after.\(change.id)")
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
                            Button { previewRevision = PinkhaRevisionPreview(revisionID: revision.id) } label: {
                                Text(revision.date, format: .dateTime.year().month().day().hour().minute())
                            }
                            .disabled(restoration.isRestoring || model.isEditionNameRemovalActive)
                            Spacer()
                            Menu {
                                Button(title("תן שם למהדורה", "Name edition")) {
                                    presentNaming(.revision(revision.id))
                                }
                                Button(title("שחזר", "Restore")) { prepareRestore(revision.id) }
                            } label: { Image(systemName: "ellipsis.circle") }
                            .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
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
                        guard !naming.isSubmitting, !restoration.isRestoring,
                              !model.isEditionNameRemovalActive else { return }
                        dismiss()
                    }.disabled(naming.isSubmitting || restoration.isRestoring || model.isEditionNameRemovalActive)
                }
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        run { try await model.refresh(preservingSelection: [previous, current]) }
                    } label: { Image(systemName: "arrow.clockwise") }
                        .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
                }
            }
            .sheet(isPresented: namingIsPresented) { namingForm }
            .confirmationDialog(title("לשחזר את המהדורה?", "Restore this edition?"),
                                isPresented: $showsRestoreConfirmation, titleVisibility: .visible) {
                Button(title("שמור נקודת חזרה ושחזר", "Keep recovery point and restore"), role: .destructive) {
                    restorePreparedEdition()
                }
                Button(title("ביטול", "Cancel"), role: .cancel) { cancelPreparedRestore() }
            } message: {
                if let plan = restoration.plan {
                    Text(restoreConfirmationText(plan))
                }
            }
            .confirmationDialog(title("להסיר את שם המהדורה?", "Remove this edition name?"),
                                isPresented: editionNameRemovalIsPresented(removalReview),
                                titleVisibility: .visible) {
                if let removalReview {
                    Button(title("הסר את השם", "Remove name"), role: .destructive) {
                        removeEditionName(removalReview)
                    }
                    Button(title("ביטול", "Cancel"), role: .cancel) {
                        model.cancelEditionNameRemovalConfirmation(
                            removalReview, presentationID: editionNameRemovalPresentationID)
                    }
                }
            } message: {
                if let removalReview { Text(editionNameRemovalConfirmationText(removalReview)) }
            }
            .sheet(item: $previewRevision) { revision in
                NavigationStack {
                    EditorPageCoordinatorView(data: EditorPageObject(objectId: model.objectID, spaceId: model.spaceID,
                        mode: .version(revision.revisionID), blockId: revision.blockID,
                        usecase: .embedded), showHeader: true)
                    .id(revision.id)
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(title("סגור", "Close")) { previewRevision = nil }
                        }
                    }
                }
            }
        }
        .interactiveDismissDisabled(naming.isSubmitting || restoration.isRestoring || model.isEditionNameRemovalActive)
        .onAppear {
            model.enterEditionNameRemovalPresentation(editionNameRemovalPresentationID)
        }
        .onChange(of: model.editionNameRemovalHistoryGeneration) { _, _ in
            model.retireEditionNameRemovalIfHistoryChanged(editionNameRemovalPresentationID)
        }
        .onDisappear {
            model.leaveEditionNameRemovalPresentation(editionNameRemovalPresentationID)
            retireComparison()
            retireRestorePreparation()
        }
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

    private func editionNameRemovalControl(_ edition: PinkhaRevisionBookmark) -> some View {
        Menu {
            Button(title("הסרת שם המהדורה", "Remove edition name"), role: .destructive) {
                prepareEditionNameRemoval(edition)
            }
        } label: {
            Image(systemName: "bookmark.slash")
        }
        .disabled(!model.canPrepareEditionNameRemoval)
        .accessibilityLabel(title("הסרת שם המהדורה: ", "Remove edition name: ") + edition.name)
        .accessibilityIdentifier("pinkha.history.removeName.\(edition.id)")
    }

    private func prepareEditionNameRemoval(_ edition: PinkhaRevisionBookmark) {
        do {
            try model.prepareEditionNameRemoval(edition, presentationID: editionNameRemovalPresentationID)
            message = nil
        } catch { message = editionNameRemovalError(error) }
    }

    private func editionNameRemovalIsPresented(
        _ capturedReview: PinkhaRevisionNameRemovalPresentation.Review?
    ) -> Binding<Bool> {
        Binding(get: {
            model.editionNameRemoval.isConfirmationPresented
                && model.editionNameRemoval.review == capturedReview
        }, set: { presented in
            guard !presented, let capturedReview else { return }
            // A late setter from an older dialog cannot cancel a newer review
            // or the operation synchronously admitted by the Confirm action.
            model.cancelEditionNameRemovalConfirmation(
                capturedReview, presentationID: editionNameRemovalPresentationID)
        })
    }

    private func removeEditionName(_ review: PinkhaRevisionNameRemovalPresentation.Review) {
        do {
            try model.removeEditionName(review, presentationID: editionNameRemovalPresentationID)
            message = nil
        } catch { message = editionNameRemovalError(error) }
    }

    private func refreshEditionNames(_ review: PinkhaRevisionNameRemovalPresentation.Review) {
        do {
            try model.refreshEditionNamesAfterRemoval(
                review, presentationID: editionNameRemovalPresentationID)
            message = nil
        } catch { message = editionNameRemovalError(error) }
    }

    private func editionNameRemovalConfirmationText(
        _ review: PinkhaRevisionNameRemovalPresentation.Review
    ) -> String {
        let bookmark = review.bookmark
        let date = bookmark.createdAt.formatted(
            Date.FormatStyle(date: .numeric, time: .shortened).locale(locale))
        return title("שם המהדורה: ", "Edition name: ") + bookmark.name
            + "\n" + title("תאריך השם: ", "Name date: ") + date
            + "\n" + title("מזהה המהדורה המקורית: ", "Native revision ID: ") + bookmark.nativeRevisionID
            + "\n\n" + title("יוסר רק השם שנבחר. המהדורה עצמה נשמרת בהיסטוריה המקורית.",
                             "Only the selected name will be removed. The revision itself remains in native history.")
    }

    @ViewBuilder
    private var editionNameRemovalStatus: some View {
        if let review = model.editionNameRemoval.review,
           model.isEditionNameRemovalActive || model.editionNameRemoval.outcome != nil {
            Section(title("הסרת שם מהדורה", "Edition name removal")) {
                Text(review.bookmark.name).textSelection(.enabled)
                    .accessibilityIdentifier("pinkha.history.removeName.selected")
                Text(title("מזהה המהדורה המקורית: ", "Native revision ID: ")
                     + review.bookmark.nativeRevisionID)
                    .font(.caption).textSelection(.enabled)
                if model.editionNameRemoval.isRemoving {
                    ProgressView(title("מסיר את השם שנבחר…", "Removing the selected name…"))
                        .accessibilityIdentifier("pinkha.history.removeName.active")
                }
                if let outcome = model.editionNameRemoval.outcome {
                    switch outcome {
                    case .acknowledged:
                        Text(title("התקבל אישור להסרת השם. המהדורה המקורית נשמרת בהיסטוריה.",
                                   "Removal of the name was acknowledged. The native revision remains in history."))
                            .accessibilityIdentifier("pinkha.history.removeName.acknowledged")
                    case .notStarted:
                        Text(title("פעולת הסרת השם לא התחילה. רענן את רשימת השמות לפני בחירה נוספת.",
                                   "The name removal did not start. Refresh the names list before choosing again."))
                            .accessibilityIdentifier("pinkha.history.removeName.notStarted")
                    case .unconfirmed:
                        Text(title("לא התקבל אישור להסרת השם. ייתכן שהשם כבר הוסר. רענן את הרשימה לפני פעולה נוספת.",
                                   "Removal of the name was not confirmed. The name may already have been removed. Refresh the list before another action."))
                            .accessibilityIdentifier("pinkha.history.removeName.unconfirmed")
                    }
                }
                if model.editionNameRemoval.isRefreshing {
                    ProgressView(title("מרענן את רשימת השמות…", "Refreshing the names list…"))
                        .accessibilityIdentifier("pinkha.history.removeName.refreshing")
                } else if model.editionNameRemoval.requiresRefresh {
                    Text(title("הרשימה המוצגת עדיין לא אומתה לאחר הפעולה. הרענון קורא את הרשימה בלבד.",
                               "The displayed list has not yet been verified after this action. Refresh only reads the list."))
                        .font(.caption).foregroundStyle(.secondary)
                        .accessibilityIdentifier("pinkha.history.removeName.refreshRequired")
                }
                if model.editionNameRemoval.selectedNameIsPresentAfterRefresh == true {
                    Text(title("השם מופיע כעת ברשימה העדכנית. פעולה מקורית אחרת עשויה לשמור אותו שוב; לא תבוצע הסרה נוספת באופן אוטומטי.",
                               "The name is present in the current list. Another original operation may have saved it again; no further removal is automatic."))
                        .font(.caption).foregroundStyle(.secondary)
                        .accessibilityIdentifier("pinkha.history.removeName.presentAfterRefresh")
                }
                if let error = model.editionNameRemovalFailure {
                    Text(editionNameRemovalError(error)).font(.caption).foregroundStyle(.secondary)
                        .accessibilityIdentifier("pinkha.history.removeName.error")
                }
                if model.editionNameRemoval.canRefresh {
                    Button(title("רענון רשימת השמות", "Refresh names list")) {
                        refreshEditionNames(review)
                    }
                    .disabled(model.busy)
                    .accessibilityIdentifier("pinkha.history.removeName.refresh")
                }
            }
        }
    }

    private func editionNameRemovalError(_ error: Error) -> String {
        if let failure = error as? PinkhaNativeRevisionController.EditionNameRemovalFailure {
            switch failure {
            case .changedReview:
                return title("השם או הקשר המסמך השתנו. רענן את רשימת המהדורות ובחר שוב.",
                             "The name or document context changed. Refresh the editions list and choose again.")
            case .refreshRequired:
                return title("יש לרענן את רשימת השמות לפני פעולה נוספת.",
                             "Refresh the names list before another action.")
            }
        }
        switch error as? PinkhaRevisionError {
        case .permissionDenied:
            return title("אין כעת הרשאה לשנות את שמות המהדורות במסמך.",
                         "This document does not currently permit changing edition names.")
        case .unsupportedMetadata:
            return title("לא ניתן לעדכן בבטחה את רשימת השמות בפורמט הקיים.",
                         "The existing names format cannot be safely updated.")
        default:
            return title("בדיקת רשימת השמות לא הושלמה. נסה לרענן אותה או לפתוח שוב את ההיסטוריה.",
                         "The names list could not be verified. Refresh it or reopen history.")
        }
    }

    private func previewComparedBlock(_ blockID: String, side: PinkhaRevisionChangeReview.Side,
                                      displayedPair: PinkhaRevisionComparisonPresentation.Pair) {
        guard !model.busy, !restoration.isRestoring, displayedPair == comparisonPair,
              let target = PinkhaRevisionChangeReview.target(blockID: blockID, side: side,
                  selected: comparisonPair, in: comparison) else { return }
        previewRevision = PinkhaRevisionPreview(revisionID: target.revisionID, blockID: target.blockID)
    }

    private func restoreConfirmationText(_ plan: PinkhaRevisionRestorePresentation.PlanIdentity) -> String {
        let choice = model.comparisonChoices(selectedIDs: [plan.targetID])
            .first { $0.byteID == Data(plan.targetID.utf8) }
        let label: String
        if let choice, !choice.names.isEmpty {
            label = choice.names.joined(separator: " · ")
        } else if let date = choice?.nativeDate {
            label = date.formatted(Date.FormatStyle(date: .numeric, time: .shortened).locale(locale))
        } else {
            label = ""
        }
        let target = title("מהדורת יעד: ", "Target revision: ")
            + (label.isEmpty ? plan.targetID : label + "\n" + plan.targetID)
        return target + "\n\n"
            + title("תישמר הפניה למהדורה הנוכחית בהיסטוריה המקורית כנקודת חזרה. אם המסמך השתנה, השחזור ייעצר.",
                    "A reference to the current native revision is kept as a recovery point. If the document changed, restoration stops.")
    }

    @ViewBuilder
    private var restoreStatus: some View {
        if let plan = restoration.plan, restoration.isRestoring || restoration.outcome != nil {
            Section(title("שחזור מהדורה", "Revision restore")) {
                if let choice = model.comparisonChoices(selectedIDs: [plan.targetID])
                    .first(where: { $0.byteID == Data(plan.targetID.utf8) }) {
                    revisionLabel(choice)
                }
                Text(title("מזהה מהדורת היעד: ", "Target revision ID: ") + plan.targetID)
                    .font(.caption).textSelection(.enabled)
                    .accessibilityIdentifier("pinkha.history.restore.target")
                if restoration.isRestoring {
                    ProgressView(title("משחזר את המהדורה שנבחרה…", "Restoring the selected revision…"))
                        .accessibilityIdentifier("pinkha.history.restore.active")
                } else if let outcome = restoration.outcome {
                    switch outcome {
                    case .acknowledged:
                        Text(title("התקבל אישור לשחזור המהדורה.", "The revision restore was acknowledged."))
                            .accessibilityIdentifier("pinkha.history.restore.acknowledged")
                    case .notStarted:
                        Text(title("פעולת השחזור לא נשלחה.", "The restore operation was not sent."))
                            .accessibilityIdentifier("pinkha.history.restore.notStarted")
                    case .unconfirmed:
                        Text(title("לא התקבל אישור מלא לשחזור. ייתכן שהנוסח כבר הוחלף. בדוק את המסמך ואת ההיסטוריה לפני פעולה נוספת.",
                                   "Restoration was not fully confirmed. The document may already have changed. Review the document and its history before another action."))
                            .accessibilityIdentifier("pinkha.history.restore.unconfirmed")
                    }
                    if let restoreMessage {
                        Text(restoreMessage).font(.caption).foregroundStyle(.secondary)
                    }
                    if let recovery = model.recoveryRevisionID,
                       recovery.utf8.elementsEqual(plan.currentID.utf8) {
                        Button(title("צפה במהדורה שלפני הפעולה", "View the revision before this action")) {
                            previewRevision = PinkhaRevisionPreview(revisionID: recovery)
                        }
                        .accessibilityIdentifier("pinkha.history.restore.previous")
                    }
                }
            }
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
        guard !model.busy else { return }
        // Automatic dialog dismissal changes visibility only. A subsequent
        // explicit Restore retires that hidden plan and prepares a fresh one.
        if !showsRestoreConfirmation, restoration.isConfirmationPresented {
            cancelPreparedRestore()
        }
        guard let preparation = restoration.beginPreparation(targetID: id) else { return }
        model.busy = true
        message = nil
        restoreMessage = nil
        restorePlan = nil
        restoreTask = Task { @MainActor in
            defer {
                model.busy = false
                restoreTask = nil
            }
            do {
                try Task.checkCancellation()
                let plan = try await model.prepareRestore(preparation.targetID)
                try Task.checkCancellation()
                guard restoration.acceptPrepared(preparation, targetID: plan.targetID,
                                                  currentID: plan.currentID) else {
                    throw PinkhaRevisionError.invalidRevision
                }
                // Retain the ORIGINAL snapshots, not a reconstructed plan.
                restorePlan = plan
                showsRestoreConfirmation = true
            } catch is CancellationError {
                _ = restoration.failPreparation(preparation)
            } catch {
                if restoration.failPreparation(preparation) { message = errorMessage(error) }
            }
        }
    }

    private func cancelPreparedRestore() {
        if restoration.cancelConfirmation() {
            showsRestoreConfirmation = false
            restorePlan = nil
        }
    }

    private func retireRestorePreparation() {
        guard restoration.retirePreparation() else { return }
        restoreTask?.cancel()
        showsRestoreConfirmation = false
        restorePlan = nil
        // Only preparation is retired. An entered restore is not cancelled by
        // disappearance and remains governed by the original owner's lifetime.
    }

    private func restorePreparedEdition() {
        guard !model.busy, let plan = restorePlan,
              restoration.plan?.matches(targetID: plan.targetID, currentID: plan.currentID) == true,
              let request = restoration.beginRestoration() else { return }
        showsRestoreConfirmation = false
        model.busy = true
        message = nil
        restoreMessage = nil
        restoreTask = Task { @MainActor in
            defer {
                model.busy = false
                restoreTask = nil
            }
            do {
                try Task.checkCancellation()
                guard restoration.markOriginalOperationStarted(request) else { throw CancellationError() }
                try await model.restoreConfirmed(plan, recoveryName: title("לפני שחזור", "Before restore"))
                // The original per-call return is the only acknowledgement.
                // Do not reverse it with a cancellation check after its return.
                if restoration.acknowledge(request) { restorePlan = nil }
            } catch {
                if restoration.fail(request) {
                    restorePlan = nil
                    restoreMessage = restoreFailureMessage(error)
                }
            }
        }
    }

    private func restoreFailureMessage(_ error: Error) -> String {
        if error is CancellationError {
            return title("האישור לפעולת השחזור לא הושלם.", "The restore acknowledgement did not complete.")
        }
        switch error as? PinkhaRevisionError {
        case .currentRevisionNotDurable:
            return title("המהדורה הנוכחית עדיין אינה זמינה בהיסטוריה.",
                         "The current revision is not yet available in native history.")
        case .documentChanged:
            return title("המסמך השתנה במהלך בדיקת השחזור.", "The document changed during restore validation.")
        case .permissionDenied:
            return title("אין כעת הרשאה לבצע את הפעולה במסמך.", "This document does not currently permit the action.")
        case .restoreUnconfirmed:
            return title("לא ניתן לאמת שהמסמך תואם למהדורה שנבחרה.",
                         "The document could not be verified against the selected revision.")
        default:
            return title("פעולת השחזור לא הושלמה באישור מלא.", "The restore operation did not return full confirmation.")
        }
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
