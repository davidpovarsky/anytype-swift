import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Reads the full retained capture through the existing native owner. Opening
/// the original reader remains a separate, freshly validated existing route.
struct PinkhaCollectedSourceReviewView: View {
    let model: PinkhaResearchWorkspaceModel
    let source: PinkhaCollectedSource
    let presentation: PresentationHooks?

    /// Optional containing-session authority. Standalone saved-excerpt review
    /// supplies nil and keeps its original renderer and reader route.
    @MainActor
    struct PresentationHooks {
        let controls: AnyView
        let isCurrent: @MainActor () -> Bool
        let validate: @MainActor () async throws -> Void
        let readerWillOpen: @MainActor (PinkhaCollectedSourceReview.Input) throws -> Void
        let retry: @MainActor () -> Void
        let retire: @MainActor () -> Void
    }

    init(model: PinkhaResearchWorkspaceModel, source: PinkhaCollectedSource,
         presentation: PresentationHooks? = nil) {
        self.model = model
        self.source = source
        self.presentation = presentation
    }
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @Environment(\.layoutDirection) private var layoutDirection
    @State private var load = PinkhaCollectedSourceReviewLoadState()
    @State private var retry = UUID()
    @State private var navigationID: UUID?
    @State private var navigationTask: Task<Void, Never>?

    private struct ReadID: Hashable {
        let snapshotID: UUID?
        let retry: UUID
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private var presentationIsCurrent: Bool { presentation?.isCurrent() ?? true }

    private var activeReview: PinkhaCollectedSourceReview? {
        guard presentationIsCurrent, let input = load.input,
              (try? model.validateCollectedSourceReviewSnapshot(input)) != nil else { return nil }
        return load.review
    }

    var body: some View {
        NavigationStack {
            List {
                if let presentation { presentation.controls }
                if load.isLoading && presentationIsCurrent {
                    ProgressView(tr("טוען את הקטע השמור…", "Loading saved excerpt…"))
                        .accessibilityIdentifier("pinkha-saved-excerpt-loading")
                } else if let review = activeReview {
                    captureDetails(review)
                    retainedText(review)
                    originalReader(review)
                    Section {
                        Button(tr("רענון הקטע השמור", "Refresh saved excerpt")) { retryRead() }
                            .disabled(navigationID != nil || model.isLoading)
                            .accessibilityIdentifier("pinkha-saved-excerpt-refresh")
                    }
                } else {
                    unavailable
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("הקטע שנשמר", "Saved excerpt"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) {
                        presentation?.retire()
                        cancelNavigation()
                        dismiss()
                    }
                }
            }
        }
        .presentationDetents([.medium, .large])
        .task(id: ReadID(snapshotID: model.sourceSnapshotID, retry: retry)) { await reloadReview() }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            accessDidChange($0)
        }
        .onDisappear {
            presentation?.retire()
            cancelNavigation()
            load.discard()
        }
        .accessibilityIdentifier("pinkha-saved-excerpt")
    }

    @ViewBuilder
    private func captureDetails(_ review: PinkhaCollectedSourceReview) -> some View {
        if let excerpt = review.source.excerpt {
            Section(tr("פרטי המקור שנשמר", "Saved source details")) {
                AnytypeText(review.source.title(prefersHebrew: he), style: .bodyRegular)
                    .textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
                metadata(tr("ספק", "Provider"), excerpt.providerID)
                metadata(tr("מראה מקום", "Reference"), excerpt.canonicalRef)
                if let section = excerpt.sectionRef, !section.isEmpty,
                   !section.utf8.elementsEqual(excerpt.canonicalRef.utf8) {
                    metadata(tr("פרק או יחידה", "Section"), section)
                }
                metadata(tr("מהדורה", "Edition"),
                         excerpt.versionTitle ?? tr("שם המהדורה לא נשמר", "Edition title not recorded"))
                metadata(tr("רישיון", "License"),
                         excerpt.license ?? tr("הרישיון לא נשמר", "License not recorded"))
                LabeledContent(tr("הטקסט התקבל", "Text retrieved")) {
                    Text(excerpt.retrievedAt, format: Date.FormatStyle(date: .abbreviated, time: .shortened).locale(locale))
                }
                LabeledContent(tr("נאסף לסל", "Collected")) {
                    Text(review.source.collectedAt, format: Date.FormatStyle(date: .abbreviated, time: .shortened).locale(locale))
                }
                if !review.source.group.isEmpty {
                    metadata(tr("סוגיה", "Topic"), review.source.group)
                }
            }
        }
    }

    private func metadata(_ label: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            AnytypeText(label, style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            AnytypeText(value, style: .bodyRegular)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private func retainedText(_ review: PinkhaCollectedSourceReview) -> some View {
        Section {
            ForEach(review.document.segments) { segment in
                AnytypeText(segment.text.isEmpty ? tr("הקטע השמור ריק.", "The saved excerpt is empty.") : segment.text,
                            style: .bodyRegular)
                    .textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .environment(\.layoutDirection, textDirection(review.document.version.direction))
            }
        } header: {
            Text(tr("הטקסט שנשמר", "Retained text"))
        } footer: {
            Text(tr("זהו הקטע שנאסף למסמך. התצוגה אינה טוענת מהדורה חדשה.",
                    "This is the excerpt collected with the document. This view does not load a new edition."))
        }
        .accessibilityIdentifier("pinkha-saved-excerpt-text")
    }

    @ViewBuilder
    private func originalReader(_ review: PinkhaCollectedSourceReview) -> some View {
        Section {
            if (try? review.source.selection) != nil {
                Button(tr("פתיחה בקורא המקורי", "Open in original reader")) { openOriginalReader() }
                    .disabled(navigationID != nil || model.isLoading)
                    .accessibilityIdentifier("pinkha-saved-excerpt-original-reader")
            } else {
                AnytypeText(PinkhaResearchErrorText.message(PinkhaResearchError.sourceEditionUnavailable, hebrew: he),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-saved-excerpt-edition-unavailable")
            }
            if navigationID != nil {
                ProgressView(tr("פותח מקור…", "Opening source…"))
            }
        }
    }

    private var unavailable: some View {
        Section {
            AnytypeText(load.error.map { PinkhaResearchErrorText.message($0, hebrew: he) }
                ?? tr("הקטע אינו זמין. סגור את החלון ורענן את הלוח לפני ניסיון נוסף.",
                      "The excerpt is unavailable. Close this view and refresh the board before trying again."),
                style: .bodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-saved-excerpt-unavailable")
            Button(tr("ניסיון נוסף", "Try again")) { retryRead() }
                .disabled(model.isLoading)
                .accessibilityIdentifier("pinkha-saved-excerpt-retry")
        }
    }

    private func textDirection(_ recorded: String?) -> LayoutDirection {
        switch recorded {
        case "rtl": .rightToLeft
        case "ltr": .leftToRight
        default: layoutDirection
        }
    }

    private func reloadReview() async {
        guard !Task.isCancelled, presentationIsCurrent else { return }
        cancelNavigation()
        let input: PinkhaCollectedSourceReview.Input
        do { input = try model.collectedSourceReviewInput(for: source) }
        catch {
            load.discard(error: error)
            return
        }
        let request = load.begin(input)
        do {
            let review = try await model.collectedSourceReview(for: input)
            try Task.checkCancellation()
            guard presentationIsCurrent else { return }
            if let presentation {
                try await presentation.validate()
                try Task.checkCancellation()
                guard presentationIsCurrent else { return }
                try model.validateCollectedSourceReviewSnapshot(input)
            }
            load.complete(request, review: review)
        } catch {
            guard presentationIsCurrent else { return }
            load.fail(request, error: error is CancellationError ? nil : error)
        }
    }

    private func retryRead() {
        guard presentationIsCurrent else { return }
        if let presentation {
            presentation.retry()
            return
        }
        cancelNavigation()
        load.discard()
        retry = UUID()
    }

    private func openOriginalReader() {
        guard navigationID == nil, let review = activeReview else { return }
        let input = review.input
        let operationID = UUID()
        navigationID = operationID
        navigationTask = Task {
            defer {
                if navigationID == operationID {
                    navigationID = nil
                    navigationTask = nil
                }
            }
            do {
                guard presentationIsCurrent else { return }
                let current = try await model.collectedSourceReview(for: input)
                try Task.checkCancellation()
                guard presentationIsCurrent else { return }
                if let presentation {
                    try await presentation.validate()
                    try Task.checkCancellation()
                    guard presentationIsCurrent else { return }
                }
                let selection = try current.source.selection
                try Task.checkCancellation()
                guard navigationID == operationID, load.input == input,
                      activeReview?.input == input else { return }
                try model.validateCollectedSourceReviewSnapshot(input)
                try presentation?.readerWillOpen(input)
                model.openSource(selection)
            } catch {
                guard navigationID == operationID, presentationIsCurrent else { return }
                load.discard(for: input, error: error is CancellationError ? nil : error)
            }
        }
    }

    private func cancelNavigation() {
        navigationID = nil
        navigationTask?.cancel()
        navigationTask = nil
    }

    private func accessDidChange(_ notification: Notification) {
        guard let sender = notification.object as? TorahInspectorRepository,
              sender === model.inspectorRepository else { return }
        presentation?.retire()
        let error = (notification.userInfo?["reason"] as? String)
            .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
        cancelNavigation()
        load.discard(for: load.input, error: error)
    }
}
