import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// Retained by the original Workspace sheet presenter, including through the
/// real dismissal callback. It owns no store/provider or replacement router.
@Observable
@MainActor
final class PinkhaDocumentReferenceComparisonSession: Identifiable {
    typealias Comparison = PinkhaDocumentReferenceComparison
    let model: PinkhaResearchWorkspaceModel
    private(set) var state = Comparison.Presentation()
    private var task: Task<Void, Never>?
    private var operation = UUID()
    private let questionSelection: PinkhaResearchQuestionSources.ComparisonSelection?

    init(model: PinkhaResearchWorkspaceModel) {
        self.model = model
        questionSelection = nil
    }

    init(model: PinkhaResearchWorkspaceModel,
         questionSelection: PinkhaResearchQuestionSources.ComparisonSelection,
         current: PinkhaResearchQuestionSources) throws {
        self.model = model
        self.questionSelection = questionSelection
        try model.validateQuestionSourcesInput(questionSelection.questionInput)
        state = try current.comparisonPresentation(for: questionSelection, scope: model.citationReviewScope())
    }

    var isQuestionBound: Bool { questionSelection != nil }
    var questionInput: PinkhaResearchQuestionSources.Input? { questionSelection?.questionInput }
    var id: UUID { state.id }
    var presentation: PinkhaDocumentReferenceComparisonSession? { state.isVisible ? self : nil }
    var currentScope: Comparison.Scope? {
        if let questionSelection,
           (try? model.validateQuestionSourcesInput(questionSelection.questionInput)) == nil { return nil }
        return try? model.citationReviewScope()
    }
    var isBusy: Bool { state.isReading || state.isChecking }
    var activePair: Comparison.Pair? {
        guard let pair = state.pair, pair.input.scope == currentScope else { return nil }
        return pair
    }

    func read() {
        guard questionSelection == nil else { return }
        cancelTask()
        do {
            let request = try state.beginRead(scope: model.citationReviewScope())
            let token = operation
            task = Task { @MainActor [weak self] in
                guard let self else { return }
                defer { if operation == token { task = nil } }
                do {
                    let input = try await model.documentReferenceComparisonInput(request.scope)
                    try Task.checkCancellation()
                    guard operation == token else { return }
                    _ = try state.completeRead(input, for: request, currentScope: model.citationReviewScope())
                } catch {
                    guard operation == token else { return }
                    if error is CancellationError { state.cancel() }
                    else { _ = state.failRead(error, for: request) }
                }
            }
        } catch { state.cancel(error: error) }
    }

    func choose(_ side: Comparison.Side, rowID: Int, reviewID: UUID) {
        guard questionSelection == nil else { return }
        do {
            try state.choose(side, rowID: rowID, reviewID: reviewID, currentScope: model.citationReviewScope())
        } catch { cancel(error: error) }
    }

    func compare(reviewID: UUID) {
        guard questionSelection == nil else { return }
        do {
            let request = try state.beginCompare(reviewID: reviewID, currentScope: model.citationReviewScope())
            cancelTask()
            let token = operation
            task = Task { @MainActor [weak self] in
                guard let self else { return }
                defer { if operation == token { task = nil } }
                do {
                    let current = try await model.documentReferenceComparisonInput(request.scope)
                    try Task.checkCancellation()
                    guard operation == token else { return }
                    _ = try state.completeCompare(request, current: current, currentScope: model.citationReviewScope())
                } catch {
                    guard operation == token else { return }
                    if error is CancellationError { state.cancel() }
                    else { _ = state.failCompare(error, for: request) }
                }
            }
        } catch { cancel(error: error) }
    }

    func requestReader(_ selection: TorahInspectorSelection, pairID: UUID) {
        guard state.isVisible else { return }
        do {
            if let questionSelection {
                try model.validateQuestionSourcesInput(questionSelection.questionInput)
            }
            // The unchanged comparison validates its current pane/full DTO and
            // returns this exact selection, then dismisses its original sheet.
            _ = try state.beginReaderOpen(selection, pairID: pairID, currentScope: model.citationReviewScope())
        } catch {
            cancel(error: error)
            model.error = error
        }
    }

    func hide(_ presentationID: UUID) {
        guard presentationID == id, !state.isOpeningReader else { return }
        cancelTask()
        state.hide(presentationID)
    }

    func didDismiss(_ presentationID: UUID,
                    authorizeReader: @escaping @MainActor () -> Bool) {
        guard presentationID == id else { return }
        do {
            guard let request = try state.didDismiss(presentationID, currentScope: model.citationReviewScope()) else {
                if !state.isOpeningReader { retire() }
                return
            }
            cancelTask()
            let token = operation
            task = Task { @MainActor [weak self] in
                guard let self else { return }
                defer { if operation == token { task = nil } }
                do {
                    let current = try await currentReaderInput(request.scope)
                    try Task.checkCancellation()
                    guard operation == token else { return }
                    // Re-read the actual original presenter after the suspension.
                    // A replacement modal/reader wins even while this sheet is hidden.
                    guard authorizeReader() else { state.retire(); return }
                    let selection = try state.readerSelection(for: request, current: current,
                                                               currentScope: model.citationReviewScope())
                    // No suspension between full record validation, the final
                    // original owner check, and the original openSource route.
                    try model.openDocumentReferenceComparison(selection, scope: request.scope)
                } catch {
                    guard operation == token else { return }
                    state.retire()
                    if !(error is CancellationError), currentScope == request.scope, authorizeReader() {
                        model.error = error
                    }
                }
            }
        } catch {
            retire()
            if authorizeReader() { model.error = error }
        }
    }

    private func currentReaderInput(_ scope: Comparison.Scope) async throws -> Comparison.Input {
        guard let questionSelection else {
            return try await model.documentReferenceComparisonInput(scope)
        }
        guard questionSelection.citationSelection.citationInput.scope == scope else {
            throw Comparison.Failure.changed
        }
        try model.validateQuestionSourcesInput(questionSelection.questionInput)
        let current = try await model.questionSources(for: questionSelection.questionInput)
        try Task.checkCancellation()
        try model.validateQuestionSourcesInput(questionSelection.questionInput)
        return try current.validateComparisonSelection(questionSelection, scope: model.citationReviewScope())
    }

    func scopeDidChange() {
        cancelTask()
        state.invalidate(currentScope: currentScope)
    }

    func viewDidDisappear() {
        // Preserve only an explicit one-use reader handoff for actual onDismiss.
        // Ordinary close/cancellation cannot create a pending read or route.
        hide(id)
    }

    func cancel(error: (any Error)? = nil) { cancelTask(); state.cancel(error: error) }
    func retire() { cancelTask(); state.retire() }
    private func cancelTask() { operation = UUID(); task?.cancel(); task = nil }
}

@MainActor
struct PinkhaDocumentReferenceComparisonView: View {
    @State var session: PinkhaDocumentReferenceComparisonSession
    @State private var query = ""
    @State private var locationFilter: Comparison.LocationFilter = .all
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    private typealias Comparison = PinkhaDocumentReferenceComparison
    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ text: PinkhaText) -> String { text.string(hebrew: he) }

    var body: some View {
        let scope = session.currentScope
        ZStack {
            if let pair = session.activePair {
                // Same root sheet, one NavigationStack at a time. The original
                // renderer/Pane/cache/read/Find/differences/alignment remain intact.
                PinkhaSourceComparisonView(sources: pair.sources, repository: session.model.inspectorRepository,
                    openSource: { session.requestReader($0, pairID: pair.id) })
                    .id(pair.id)
            } else if session.isQuestionBound {
                questionComparisonUnavailable
            } else {
                NavigationStack {
                    PinkhaStudyList {
                        PinkhaStudySection {
                            PinkhaStudyButton(session.state.review == nil ? tr("Read document references")
                                   : tr("Read again")) { session.read() }
                                .disabled(scope == nil || session.isBusy)
                                .accessibilityIdentifier("pinkha-document-comparison-read")
                            if session.isBusy {
                                PinkhaStudyLoading(session.state.isChecking
                                    ? tr("Checking the pair") : tr("Reading references"))
                                PinkhaStudyButton(tr("Cancel")) { session.cancel() }
                                    .accessibilityIdentifier("pinkha-document-comparison-cancel")
                            }
                        }
                        if let error = session.state.error {
                            AnytypeText(errorMessage(error), style: .bodyRegular)
                                .accessibilityIdentifier("pinkha-document-comparison-error")
                        }
                        if scope == nil {
                            AnytypeText(tr("The reading context changed. Reload or reopen the study workspace."),
                                        style: .bodyRegular)
                        }
                        if let review = session.state.review, review.input.scope == scope {
                            let visibleRows = review.filteredRows(query: query, location: locationFilter, locale: locale)
                            let visibleIDs = Set(visibleRows.map(\.id))
                            PinkhaStudySection {
                                AnytypeText(tr("Returned references: ")
                                    + "\(review.rows.count)", style: .bodyRegular)
                                if review.otherKindCount > 0 {
                                    AnytypeText(tr("Other link kinds: ")
                                        + "\(review.otherKindCount)", style: .caption1Regular)
                                }
                                if review.rows.isEmpty {
                                    AnytypeText(tr("No references were returned for this document."), style: .bodyRegular)
                                }
                                PinkhaStudyActionRow(tr("Compare selected pair"), icon: .X24.View.gallery) {
                                    session.compare(reviewID: review.id)
                                }
                                .disabled(session.isBusy || session.state.firstID == nil || session.state.secondID == nil
                                          || session.state.firstID == session.state.secondID)
                                .accessibilityIdentifier("pinkha-document-comparison-compare")
                            }
                            PinkhaStudySection(tr("Selected pair")) {
                                selectedOccurrence(.first, review: review, visibleIDs: visibleIDs)
                                selectedOccurrence(.second, review: review, visibleIDs: visibleIDs)
                            }
                            if !review.rows.isEmpty {
                                PinkhaStudySection(tr("Filter the list")) {
                                    PinkhaStudySearchField(tr("Search label, reference, block or edition"), text: $query, identifier: "pinkha-document-comparison-query")
                                    PinkhaStudyPicker(tr("Reference location"), value: filterTitle(locationFilter), selection: $locationFilter) {
                                        ForEach(Comparison.LocationFilter.allCases, id: \.self) { filter in
                                            Text(filterTitle(filter)).tag(filter)
                                        }
                                    }
                                    .accessibilityIdentifier("pinkha-document-comparison-location-filter")
                                    AnytypeText(tr("Showing ") + "\(visibleRows.count)"
                                        + tr(" of ") + "\(review.rows.count)",
                                                style: .caption1Regular)
                                        .accessibilityIdentifier("pinkha-document-comparison-visible-count")
                                    if !query.isEmpty || locationFilter != .all {
                                        PinkhaStudyButton(tr("Clear filters")) {
                                            query = ""; locationFilter = .all
                                        }
                                        .accessibilityIdentifier("pinkha-document-comparison-clear-filters")
                                    }
                                }
                                .disabled(session.isBusy)
                                if visibleRows.isEmpty {
                                    PinkhaStudySection {
                                        AnytypeText(tr("No occurrences match these filters. Change or clear them; your selected pair is retained."),
                                                    style: .bodyRegular)
                                            .accessibilityIdentifier("pinkha-document-comparison-filter-empty")
                                    }
                                }
                            }
                            ForEach(visibleRows) { row in
                                VStack(alignment: .leading, spacing: 8) {
                                    PinkhaStudyRowText(TorahAssociationDisplayFormatter.screenLabel(for: row.record.item, locale: locale),
                                        details: [
                                            locationTitle(row) + " · " + tr("Occurrence ") + "\(row.id + 1)",
                                            row.record.item.providerID,
                                            row.source == nil
                                                ? tr("The recorded source cannot be opened or selected.")
                                                : row.source?.sourceContext.map { tr("Recorded edition: ") + $0.editionID }
                                        ])
                                    if row.source != nil {
                                        HStack(spacing: 8) {
                                            choice(.first, row: row, review: review)
                                            choice(.second, row: row, review: review)
                                        }
                                        .disabled(session.isBusy)
                                    }
                                }
                                .pinkhaStudyCell()
                                .accessibilityIdentifier("pinkha-document-comparison-occurrence-\(row.id)")
                            }
                        }
                    }
                    .pinkhaStudyHeader(tr("Compare document references")) {
                        PinkhaStudyHeaderButton(tr("Done")) { session.retire(); dismiss() }
                    }
                }
            }
        }
        .onChange(of: scope) { _, _ in session.scopeDidChange() }
        .onChange(of: session.state.review?.id) { _, _ in
            query = ""; locationFilter = .all
        }
        .onDisappear { session.viewDidDisappear() }
        .accessibilityIdentifier("pinkha-document-reference-comparison")
    }

    private var questionComparisonUnavailable: some View {
        NavigationStack {
            PinkhaStudyList {
                AnytypeText(tr("This question's selected pair is no longer available. Close comparison and refresh the sources before selecting again."),
                            style: .bodyRegular)
                    .accessibilityIdentifier("pinkha-question-comparison-unavailable")
            }
            .pinkhaStudyHeader(tr("Compare question sources")) {
                PinkhaStudyHeaderButton(tr("Done")) { session.retire(); dismiss() }
            }
        }
    }

    private func filterTitle(_ filter: Comparison.LocationFilter) -> String {
        switch filter {
        case .all: return tr("All locations")
        case .document: return tr("Document (whole)")
        case .block: return tr("Block")
        case .semantic: return tr("Text passage")
        case .invalidSemantic: return tr("Invalid location")
        }
    }

    @ViewBuilder
    private func selectedOccurrence(_ side: Comparison.Side, review: Comparison.Review,
                                    visibleIDs: Set<Int>) -> some View {
        let id = side == .first ? session.state.firstID : session.state.secondID
        VStack(alignment: .leading, spacing: 4) {
            AnytypeText(side == .first ? tr("First source") : tr("Second source"),
                        style: .caption1Medium)
                .foregroundStyle(Color.Text.secondary)
            if let id, let row = review.rows.first(where: { $0.id == id }) {
                PinkhaStudyRowText(TorahAssociationDisplayFormatter.screenLabel(for: row.record.item, locale: locale), details: [
                    locationTitle(row) + " · " + tr("Occurrence ") + "\(row.id + 1)",
                    row.record.item.providerID,
                    row.source?.sourceContext.map { tr("Recorded edition: ") + $0.editionID },
                    visibleIDs.contains(row.id) ? nil
                        : tr("Hidden in the list by the current filters")
                ])
            } else {
                AnytypeText(tr("No occurrence selected"), style: .previewTitle2Regular)
                    .foregroundStyle(Color.Text.tertiary)
            }
        }
        .pinkhaStudyCell()
        .accessibilityIdentifier(side == .first
            ? "pinkha-document-comparison-selected-first" : "pinkha-document-comparison-selected-second")
    }

    private func choice(_ side: Comparison.Side, row: Comparison.Row, review: Comparison.Review) -> some View {
        let selected = (side == .first ? session.state.firstID : session.state.secondID) == row.id
        return PinkhaStudyButton(side == .first ? tr("First source") : tr("Second source"),
                                 style: selected ? .primarySmall : .secondarySmall) {
            session.choose(side, rowID: row.id, reviewID: review.id)
        }
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    private func locationTitle(_ row: Comparison.Row) -> String {
        switch row.location {
        case .document: return tr("Document reference (whole document)")
        case .block: return tr("Block reference")
        case .semantic: return tr("Text passage reference")
        case .invalidSemantic: return tr("Invalid recorded location")
        }
    }

    private func errorMessage(_ error: any Error) -> String {
        if error is CancellationError { return tr("The operation was cancelled.") }
        return tr("The read or pair validation could not finish. Read the records again.")
    }
}
