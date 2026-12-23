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
    @State private var collapsedGroups: Set<String> = []

    init(model: PinkhaNativeRevisionController) { _model = State(initialValue: model) }

    var body: some View {
        let removalReview = model.editionNameRemoval.review
        VStack(spacing: 0) {
            header
            ScrollView {
                LazyVStack(spacing: 12) {
                    if let message { PinkhaSheetMessage(text: message) }
                    restoreStatus
                    editionNameRemovalStatus
                    editionsGroup
                    comparisonGroup
                    versionsGroup
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 20)
            }
            .scrollIndicators(.never)
        }
        .background(Color.Background.secondary)
        .sheet(isPresented: namingIsPresented) { namingForm }
        .sheet(item: $previewRevision) { previewSheet($0) }
        .anytypeSheet(isPresented: $showsRestoreConfirmation) { restoreConfirmation }
        .anytypeSheet(isPresented: editionNameRemovalIsPresented(removalReview)) {
            editionNameRemovalConfirmation(removalReview)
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

    private var header: some View {
        let isLocked = naming.isSubmitting || restoration.isRestoring || model.isEditionNameRemovalActive
        return PinkhaSheetHeader(title: title("Editions and history"), closeTitle: title("Close"),
                                 closeIdentifier: "pinkha.history.close", isCloseDisabled: isLocked) {
            guard !isLocked else { return }
            dismiss()
        } trailing: {
            PinkhaSheetRefreshButton(accessibilityTitle: title("Refresh names list"),
                                     accessibilityIdentifier: "pinkha.history.refresh",
                                     isLoading: model.busy) {
                run { try await model.refresh(preservingSelection: [previous, current]) }
            }
            .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
        }
    }

    private func group<Content: View>(_ groupTitle: String, @ViewBuilder content: () -> Content) -> some View {
        VersionHistoryGroupContainer(
            title: groupTitle,
            icons: [],
            content: VStack(alignment: .leading, spacing: 0, content: content)
                .frame(maxWidth: .infinity, alignment: .leading),
            isExpanded: !collapsedGroups.contains(groupTitle),
            headerAction: {
                if collapsedGroups.remove(groupTitle) == nil { collapsedGroups.insert(groupTitle) }
            }
        )
    }

    private var editionsGroup: some View {
        group(title("Editions")) {
            ForEach(model.editions) { edition in
                historyRow(edition.name, subtitle: dateText(edition.createdAt, time: .omitted)) {
                    previewRevision = PinkhaRevisionPreview(revisionID: edition.nativeRevisionID)
                } menu: {
                    Button(title("Restore")) { prepareRestore(edition.nativeRevisionID) }
                        .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
                    Button(title("Remove edition name"), role: .destructive) {
                        prepareEditionNameRemoval(edition)
                    }
                    .disabled(!model.canPrepareEditionNameRemoval)
                    .accessibilityLabel(title("Remove edition name: \(edition.name)"))
                    .accessibilityIdentifier("pinkha.history.removeName.\(edition.id)")
                }
            }
            StandardButton(title("Name current edition"), style: .secondaryMedium) {
                presentNaming(.current)
            }
            .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
            .accessibilityIdentifier("pinkha.history.nameCurrent")
            .padding(.vertical, 8)
        }
    }

    private var comparisonGroup: some View {
        group(title("Compare revisions")) {
            revisionPicker(title("Before"), selection: $previous)
            revisionPicker(title("After"), selection: $current)
            StandardButton(title("Compare"), style: .secondaryMedium) {
                compareSelectedRevisions()
            }
            .disabled(model.busy || previous.isEmpty || current.isEmpty || previous == current)
            .accessibilityIdentifier("pinkha.history.compare")
            .padding(.top, 12)
            .padding(.bottom, 8)
            comparisonStatus
            if let changes = comparison.changes(for: comparisonPair) {
                let displayedPair = comparisonPair
                ForEach(changes) { change in
                    changeRow(change, displayedPair: displayedPair)
                }
            }
        }
    }

    private func changeRow(_ change: PinkhaRevisionTextChange,
                           displayedPair: PinkhaRevisionComparisonPresentation.Pair) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            if let before = change.before {
                changeSide(title("Before"), text: before, openTitle: title("Open block in before revision"),
                           identifier: "pinkha.history.change.before.\(change.id)") {
                    previewComparedBlock(change.id, side: .before, displayedPair: displayedPair)
                }
            }
            if let after = change.after {
                changeSide(title("After"), text: after, openTitle: title("Open block in after revision"),
                           identifier: "pinkha.history.change.after.\(change.id)") {
                    previewComparedBlock(change.id, side: .after, displayedPair: displayedPair)
                }
            }
            if change.moved {
                AnytypeText(title("Position changed"), style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 12)
        .newDivider(alignment: .top)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.history.change.\(change.id)")
    }

    private func changeSide(_ label: String, text: String, openTitle: String, identifier: String,
                            open: @escaping () -> Void) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            AnytypeText(label, style: .caption1Medium)
                .foregroundStyle(Color.Text.secondary)
            AnytypeText(text, style: .bodyRegular)
                .foregroundStyle(Color.Text.primary)
                .textSelection(.enabled)
            StandardButton(openTitle, style: .secondarySmall, action: open)
                .disabled(model.busy)
                .accessibilityIdentifier(identifier)
                .padding(.top, 4)
        }
    }

    private var versionsGroup: some View {
        group(Loc.VersionHistory.title) {
            ForEach(model.versions, id: \.byteID) { revision in
                historyRow(dateText(revision.date), subtitle: nil) {
                    previewRevision = PinkhaRevisionPreview(revisionID: revision.id)
                } menu: {
                    Group {
                        Button(title("Name edition")) { presentNaming(.revision(revision.id)) }
                        Button(title("Restore")) { prepareRestore(revision.id) }
                    }
                    .disabled(model.busy || model.editionNameRemoval.requiresRefresh)
                }
            }
            if model.canLoadOlderHistory {
                StandardButton(title("Load older revisions"), style: .secondaryMedium) {
                    run { try await model.loadOlderHistory() }
                }
                .disabled(model.busy || model.isLoadingOlderHistory)
                .accessibilityIdentifier("pinkha.history.loadOlder")
                .padding(.vertical, 8)
            }
        }
    }

    /// VersionHistoryView.itemRow with the per-version actions behind the original "more" glyph.
    private func historyRow<MenuContent: View>(
        _ rowTitle: String, subtitle: String?, open: @escaping () -> Void,
        @ViewBuilder menu: () -> MenuContent
    ) -> some View {
        HStack(spacing: 12) {
            Button(action: open) {
                VStack(alignment: .leading, spacing: 0) {
                    AnytypeText(rowTitle, style: .uxTitle2Medium)
                        .foregroundStyle(Color.Text.primary)
                    if let subtitle {
                        AnytypeText(subtitle, style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
                .lineLimit(1)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.vertical, 9)
                .fixTappableArea()
            }
            .buttonStyle(.plain)
            .disabled(restoration.isRestoring || model.isEditionNameRemovalActive)
            Menu(content: menu) { MoreIndicator() }
                .accessibilityLabel(rowTitle)
        }
    }

    private func dateText(_ date: Date, time: Date.FormatStyle.TimeStyle = .shortened) -> String {
        date.formatted(Date.FormatStyle(date: .abbreviated, time: time).locale(locale))
    }

    /// ObjectVersionView's layout: the sheet header above the original editor without its own header.
    private func previewSheet(_ revision: PinkhaRevisionPreview) -> some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: revisionTitle(id: revision.revisionID), closeTitle: title("Close"),
                              closeIdentifier: "pinkha.history.preview.close") {
                previewRevision = nil
            }
            .background(Color.Background.secondary)
            EditorPageCoordinatorView(data: EditorPageObject(objectId: model.objectID, spaceId: model.spaceID,
                mode: .version(revision.revisionID), blockId: revision.blockID,
                usecase: .embedded), showHeader: false)
            .id(revision.id)
        }
    }

    @ViewBuilder
    private var restoreConfirmation: some View {
        BottomAlertView(title: title("Restore this edition?"),
                        message: restoration.plan.map { restoreConfirmationText($0) }) {
            BottomAlertButton(text: title("Keep recovery point and restore"), style: .warning) {
                restorePreparedEdition()
                showsRestoreConfirmation = false
            }
            BottomAlertButton(text: title("Cancel"), style: .secondary) {
                cancelPreparedRestore()
                showsRestoreConfirmation = false
            }
        }
    }

    @ViewBuilder
    private func editionNameRemovalConfirmation(
        _ review: PinkhaRevisionNameRemovalPresentation.Review?
    ) -> some View {
        if let review {
            BottomAlertView(title: title("Remove this edition name?"),
                            message: editionNameRemovalConfirmationText(review)) {
                BottomAlertButton(text: title("Remove name"), style: .warning) {
                    removeEditionName(review)
                    // Closes the alert when removal was refused; an admitted removal ignores it.
                    model.cancelEditionNameRemovalConfirmation(
                        review, presentationID: editionNameRemovalPresentationID)
                }
                BottomAlertButton(text: title("Cancel"), style: .secondary) {
                    model.cancelEditionNameRemovalConfirmation(
                        review, presentationID: editionNameRemovalPresentationID)
                }
            }
        }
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
        return title("Edition name: \(bookmark.name)")
            + "\n" + title("Name date: \(date)")
            + "\n\n" + title("Only the selected name will be removed. The revision itself remains in native history.")
    }

    @ViewBuilder
    private var editionNameRemovalStatus: some View {
        if let review = model.editionNameRemoval.review,
           model.isEditionNameRemovalActive || model.editionNameRemoval.outcome != nil {
            group(title("Edition name removal")) {
                AnytypeText(review.bookmark.name, style: .uxTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .accessibilityIdentifier("pinkha.history.removeName.selected")
                if model.editionNameRemoval.isRemoving {
                    PinkhaSheetProgressRow(text: title("Removing the selected name…"))
                        .accessibilityIdentifier("pinkha.history.removeName.active")
                }
                if let outcome = model.editionNameRemoval.outcome {
                    switch outcome {
                    case .acknowledged:
                        PinkhaSheetMessage(text: title("Removal of the name was acknowledged. The native revision remains in history."))
                            .accessibilityIdentifier("pinkha.history.removeName.acknowledged")
                    case .notStarted:
                        PinkhaSheetMessage(text: title("The name removal did not start. Refresh the names list before choosing again."))
                            .accessibilityIdentifier("pinkha.history.removeName.notStarted")
                    case .unconfirmed:
                        PinkhaSheetMessage(text: title("Removal of the name was not confirmed. The name may already have been removed. Refresh the list before another action."))
                            .accessibilityIdentifier("pinkha.history.removeName.unconfirmed")
                    }
                }
                if model.editionNameRemoval.isRefreshing {
                    PinkhaSheetProgressRow(text: title("Refreshing the names list…"))
                        .accessibilityIdentifier("pinkha.history.removeName.refreshing")
                } else if model.editionNameRemoval.requiresRefresh {
                    PinkhaSheetMessage(text: title("The displayed list has not yet been verified after this action. Refresh only reads the list."))
                        .accessibilityIdentifier("pinkha.history.removeName.refreshRequired")
                }
                if model.editionNameRemoval.selectedNameIsPresentAfterRefresh == true {
                    PinkhaSheetMessage(text: title("The name is present in the current list. Another original operation may have saved it again; no further removal is automatic."))
                        .accessibilityIdentifier("pinkha.history.removeName.presentAfterRefresh")
                }
                if let error = model.editionNameRemovalFailure {
                    PinkhaSheetMessage(text: editionNameRemovalError(error))
                        .accessibilityIdentifier("pinkha.history.removeName.error")
                }
                if model.editionNameRemoval.canRefresh {
                    StandardButton(title("Refresh names list"), style: .secondaryMedium) {
                        refreshEditionNames(review)
                    }
                    .disabled(model.busy)
                    .accessibilityIdentifier("pinkha.history.removeName.refresh")
                    .padding(.vertical, 8)
                }
            }
        }
    }

    private func editionNameRemovalError(_ error: Error) -> String {
        if let failure = error as? PinkhaNativeRevisionController.EditionNameRemovalFailure {
            switch failure {
            case .changedReview:
                return title("The name or document context changed. Refresh the editions list and choose again.")
            case .refreshRequired:
                return title("Refresh the names list before another action.")
            }
        }
        switch error as? PinkhaRevisionError {
        case .permissionDenied:
            return title("This document does not currently permit changing edition names.")
        case .unsupportedMetadata:
            return title("The existing names format cannot be safely updated.")
        default:
            return title("The names list could not be verified. Refresh it or reopen history.")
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
        let target = title("Target revision: \(revisionTitle(id: plan.targetID))")
        return target + "\n\n"
            + title("A reference to the current native revision is kept as a recovery point. If the document changed, restoration stops.")
    }

    @ViewBuilder
    private var restoreStatus: some View {
        if let plan = restoration.plan, restoration.isRestoring || restoration.outcome != nil {
            group(title("Revision restore")) {
                AnytypeText(revisionTitle(id: plan.targetID), style: .uxTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .accessibilityIdentifier("pinkha.history.restore.target")
                if restoration.isRestoring {
                    PinkhaSheetProgressRow(text: title("Restoring the selected revision…"))
                        .accessibilityIdentifier("pinkha.history.restore.active")
                } else if let outcome = restoration.outcome {
                    switch outcome {
                    case .acknowledged:
                        PinkhaSheetMessage(text: title("The revision restore was acknowledged."))
                            .accessibilityIdentifier("pinkha.history.restore.acknowledged")
                    case .notStarted:
                        PinkhaSheetMessage(text: title("The restore operation was not sent."))
                            .accessibilityIdentifier("pinkha.history.restore.notStarted")
                    case .unconfirmed:
                        PinkhaSheetMessage(text: title("Restoration was not fully confirmed. The document may already have changed. Review the document and its history before another action."))
                            .accessibilityIdentifier("pinkha.history.restore.unconfirmed")
                    }
                    if let restoreMessage { PinkhaSheetMessage(text: restoreMessage) }
                    if let recovery = model.recoveryRevisionID,
                       recovery.utf8.elementsEqual(plan.currentID.utf8) {
                        StandardButton(title("View the revision before this action"), style: .secondaryMedium) {
                            previewRevision = PinkhaRevisionPreview(revisionID: recovery)
                        }
                        .accessibilityIdentifier("pinkha.history.restore.previous")
                        .padding(.vertical, 8)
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
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: title("Edition name"), closeTitle: title("Cancel"),
                              closeIdentifier: "pinkha.history.naming.cancel",
                              isCloseDisabled: naming.isSubmitting) {
                _ = naming.dismiss()
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    AnytypeTextField(placeholder: title("Name"), font: .bodyRegular, text: Binding(
                        get: { naming.name },
                        set: { _ = naming.updateName($0) }))
                        .focused($namingFieldFocused)
                        .submitLabel(.done)
                        .onSubmit { submitNaming() }
                        .disabled(naming.isSubmitting)
                        .accessibilityIdentifier("pinkha.history.naming.text")
                        .pinkhaFramedInput(isFocused: namingFieldFocused)
                    if let target = naming.target {
                        PinkhaSheetMessage(text: namingTargetText(target))
                    }
                    if let namingMessage {
                        PinkhaSheetMessage(text: namingMessage)
                            .accessibilityIdentifier("pinkha.history.naming.error")
                        if naming.hasFailedAcknowledgement {
                            PinkhaSheetMessage(text: title("Your entered name is kept here. If saving finished before the error, it may already appear in the editions list."))
                        }
                    }
                }
                .padding(.horizontal, 20)
                .padding(.top, 8)
            }
            StandardButton(title("Save"), inProgress: naming.isSubmitting, style: .primaryLarge) {
                submitNaming()
            }
            .disabled(!naming.canSubmit || model.busy)
            .accessibilityIdentifier("pinkha.history.naming.save")
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
        .background(Color.Background.secondary)
        .interactiveDismissDisabled(naming.isSubmitting)
        .mediumPresentationDetents()
        .onAppear { if !naming.isSubmitting { namingFieldFocused = true } }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.history.naming")
    }

    private func namingTargetText(_ target: PinkhaRevisionNamingPresentation.Target) -> String {
        switch target {
        case .current: title("Current text saved in native history")
        case .revision(let id): revisionTitle(id: id)
        }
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
        let selected = selection.wrappedValue
        return PinkhaSheetMenuRow(
            title: label,
            value: selected.isEmpty ? title("Choose a revision") : revisionTitle(id: selected)
        ) {
            Picker(label, selection: byteSelection) {
                Text(title("Choose a revision")).tag(Data())
                ForEach(choices, id: \.byteID) { choice in
                    Text(revisionTitle(choice)).tag(choice.byteID)
                }
            }
            .pickerStyle(.inline)
            .labelsHidden()
        }
        .disabled(model.busy)
    }

    private func revisionTitle(_ choice: PinkhaRevisionHistoryChoice) -> String {
        if !choice.names.isEmpty { return choice.names.joined(separator: " · ") }
        if let date = choice.nativeDate { return dateText(date) }
        return choice.id
    }

    private func revisionTitle(id: String) -> String {
        model.comparisonChoices(selectedIDs: [id])
            .first { $0.byteID == Data(id.utf8) }
            .map { revisionTitle($0) } ?? id
    }

    private var comparisonPair: PinkhaRevisionComparisonPresentation.Pair {
        .init(previous: previous, current: current)
    }

    @ViewBuilder
    private var comparisonStatus: some View {
        switch comparison.phase(for: comparisonPair) {
        case .notCompared:
            PinkhaSheetMessage(text: title("Not compared"))
                .accessibilityIdentifier("pinkha.history.comparison.notCompared")
        case .loading:
            PinkhaSheetProgressRow(text: title("Comparing the selected revisions…"))
        case .completed:
            if comparison.changes(for: comparisonPair)?.isEmpty == true {
                PinkhaSheetMessage(text: title("No text or block-order differences were found between the selected revisions."))
                    .accessibilityIdentifier("pinkha.history.comparison.noChanges")
            }
        case .failed:
            PinkhaSheetMessage(text: comparisonMessage ?? title("Comparison did not complete. Try again."))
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
                try await model.restoreConfirmed(plan, recoveryName: title("Before restore"))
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
            return title("The restore acknowledgement did not complete.")
        }
        switch error as? PinkhaRevisionError {
        case .currentRevisionNotDurable:
            return title("The current revision is not yet available in native history.")
        case .documentChanged:
            return title("The document changed during restore validation.")
        case .permissionDenied:
            return title("This document does not currently permit the action.")
        case .restoreUnconfirmed:
            return title("The document could not be verified against the selected revision.")
        default:
            return title("The restore operation did not return full confirmation.")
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

    private func title(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaRevisionHistory", bundle: .main, locale: locale)
    }

    private func errorMessage(_ error: Error) -> String {
        switch error as? PinkhaRevisionError {
        case .currentRevisionNotDurable:
            return title("The latest edits are not available in native history yet. Try again after saving finishes.")
        case .documentChanged:
            return title("The document changed. No restore was performed; review the edition again.")
        case .invalidName:
            return title("Enter a name of up to 120 characters.")
        case .permissionDenied:
            return title("You do not have permission to change this document.")
        default:
            if let recovery = model.recoveryRevisionID {
                return title("The operation could not be verified. Native recovery revision: \(recovery)")
            }
            return title("Unable to finish this operation now. The original revisions have been retained.")
        }
    }
}
