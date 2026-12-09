import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Original document associations, reviewed on explicit Read and re-read before
/// Copy. This sheet does not fetch provider text or persist a format preference.
@MainActor
struct PinkhaResearchCitationReviewView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var style = TorahReferenceFormatStyle.localized
    @State private var state = PinkhaResearchCitationReview.Presentation()
    @State private var task: Task<Void, Never>?
    @State private var generation = UUID()
    @State private var selectionReviewID: UUID?
    @State private var selectedRowIDs: Set<Int> = []

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var currentScope: PinkhaResearchCitationReview.Scope? { try? model.citationReviewScope() }
    private var isBusy: Bool { state.isLoading || state.isCopying }

    var body: some View {
        let scope = currentScope
        NavigationStack {
            List {
                Section {
                    AnytypeText(tr(
                        "מראי המקום המקושרים למסמך הנוכחי, לפי הרשומות המקוריות שהוחזרו. הסדר והמופעים החוזרים נשמרים.",
                        "References linked to this document, from the returned original records. Order and repeated occurrences are preserved."),
                        style: .bodyRegular)
                    AnytypeText(tr(
                        "הפורמט משפיע על התצוגה וההעתקה בסקירה זו בלבד. ההעתקה קוראת שוב את הרשומות לפני השימוש בהן.",
                        "The format applies to this review and its copied text only. Copy reads the records again before using them."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    Picker(tr("פורמט", "Format"), selection: $style) {
                        ForEach(TorahReferenceFormatStyle.allCases, id: \.self) { value in
                            Text(styleTitle(value)).tag(value)
                        }
                    }
                    .disabled(isBusy)
                    .accessibilityIdentifier("pinkha-citation-format")
                    Button(state.review == nil
                        ? tr("קריאת מראי המקום במסמך", "Read document references")
                        : tr("קריאה מחדש", "Read again")) { read() }
                        .disabled(scope == nil || isBusy)
                        .accessibilityIdentifier("pinkha-citation-read")
                    if isBusy {
                        ProgressView(state.isCopying
                            ? tr("מאמת את הרשומות לפני ההעתקה", "Checking records before copying")
                            : tr("קורא את מראי המקום", "Reading references"))
                        Button(tr("ביטול", "Cancel")) { retire() }
                            .accessibilityIdentifier("pinkha-citation-cancel")
                    }
                }
                if let error = state.error { errorRow(error) }
                if scope == nil {
                    AnytypeText(tr("סביבת הקריאה אינה זמינה. טען את הלוח מחדש או פתח אותו שוב.",
                                   "The reading context is unavailable. Reload or reopen the study workspace."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if let review = state.review, review.input.scope == scope {
                    Section {
                        AnytypeText(tr("מראי מקום שהוחזרו: ", "Returned references: ")
                            + "\(review.rows.count)", style: .bodyRegular)
                        if review.otherKindCount > 0 {
                            AnytypeText(tr("קשרים מסוגים אחרים אינם נכללים בסקירה: ",
                                           "Other kinds of links excluded from this review: ")
                                + "\(review.otherKindCount)", style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        if review.rows.isEmpty {
                            AnytypeText(tr("לא הוחזרו מראי מקום למסמך זה.",
                                           "No references were returned for this document."), style: .bodyRegular)
                        } else {
                            Button(tr("העתקת כל מראי המקום המוצגים", "Copy all displayed references"),
                                   systemImage: "doc.on.doc") {
                                copy(.all, reviewID: review.id)
                            }
                            .disabled(isBusy)
                            .accessibilityIdentifier("pinkha-citation-copy-all")
                            AnytypeText(tr("נבחרו להעתקה: ", "Selected for copying: ")
                                + "\(selectedIDs(in: review).count)", style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-citation-selected-count")
                            HStack {
                                Button(tr("בחירת הכול", "Select all")) { selectAll(in: review) }
                                    .disabled(isBusy || selectedIDs(in: review).count == review.rows.count)
                                    .accessibilityIdentifier("pinkha-citation-select-all")
                                Spacer()
                                Button(tr("ניקוי הבחירה", "Clear selection")) {
                                    clearSelection(reviewID: review.id)
                                }
                                .disabled(isBusy || selectedIDs(in: review).isEmpty)
                                .accessibilityIdentifier("pinkha-citation-clear-selection")
                            }
                            .buttonStyle(.borderless)
                            Button(tr("העתקת מראי המקום שנבחרו", "Copy selected references"),
                                   systemImage: "doc.on.doc") {
                                copy(.rows(selectedIDs(in: review).sorted()), reviewID: review.id)
                            }
                            .disabled(isBusy || selectedIDs(in: review).isEmpty)
                            .accessibilityIdentifier("pinkha-citation-copy-selected")
                        }
                        if let count = state.copiedCount {
                            AnytypeText(tr("נשלחו ללוח ההעתקה: ", "Sent to clipboard: ") + "\(count)",
                                        style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-citation-copied")
                        }
                    }
                    ForEach(review.rows) { row in
                        Section {
                            Toggle(isOn: Binding(
                                get: { selectedIDs(in: review).contains(row.id) },
                                set: { setSelected($0, rowID: row.id, reviewID: review.id) }
                            )) {
                                Text(tr("בחירה להעתקה", "Select for copying"))
                            }
                            .disabled(isBusy)
                            .accessibilityLabel(tr("בחירת מראה מקום: ", "Select reference: ") + row.label)
                            .accessibilityIdentifier("pinkha-citation-select-\(row.id)")
                            AnytypeText(row.label, style: .bodyRegular)
                            AnytypeText(row.record.item.providerID + " · " + row.record.item.canonicalKey,
                                        style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                            AnytypeText(locationTitle(row), style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                            DisclosureGroup(tr("נתוני המקור שנשמרו", "Retained source details")) {
                                AnytypeText(row.record.item.externalID, style: .caption1Regular)
                                AnytypeText(row.record.item.role == .sourceQuote
                                    ? tr("ציטוט מקור", "Source quotation") : tr("מקור בהקשר", "Context reference"),
                                    style: .caption1Regular)
                                if let raw = row.record.item.rawInput, !raw.isEmpty {
                                    AnytypeText(raw, style: .caption1Regular)
                                }
                                if let payload = row.record.item.providerPayload, !payload.isEmpty {
                                    AnytypeText(payload, style: .caption1Regular)
                                }
                                let metadata = row.record.item.customMetadata ?? [:]
                                ForEach(metadata.keys.sorted(), id: \.self) { key in
                                    AnytypeText(key + ": " + (metadata[key] ?? ""), style: .caption1Regular)
                                }
                            }
                            Button(tr("העתקת מראה מקום זה", "Copy this reference"), systemImage: "doc.on.doc") {
                                copy(.row(row.id), reviewID: review.id)
                            }
                            .disabled(isBusy)
                            .accessibilityIdentifier("pinkha-citation-copy-\(row.id)")
                        }
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("מראי מקום במסמך", "Document references"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סיום", "Done")) { retire(); dismiss() }
                }
            }
            .onChange(of: state.review?.id) { _, _ in
                selectionReviewID = nil
                selectedRowIDs = []
            }
            .onChange(of: style) { _, _ in reformat() }
            .onChange(of: Data(locale.identifier.utf8)) { _, _ in reformat() }
            .onChange(of: model.sourceSnapshotID) { _, _ in retire() }
            .onChange(of: model.isLoading) { _, value in if value { retire() } }
            .onChange(of: model.isSaving) { _, value in if value { retire() } }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                guard let sender = $0.object as? TorahInspectorRepository,
                      sender === model.inspectorRepository else { return }
                retire(error: TorahRelatedDocumentsAccessError.invalidated)
            }
            .onDisappear { retire() }
            .accessibilityIdentifier("pinkha-citation-review")
        }
    }

    private func selectedIDs(in review: PinkhaResearchCitationReview.Review) -> Set<Int> {
        guard state.review?.id == review.id, selectionReviewID == review.id else { return [] }
        return selectedRowIDs
    }

    private func setSelected(_ selected: Bool, rowID: Int, reviewID: UUID) {
        guard !isBusy, let review = state.review, review.id == reviewID,
              review.rows.contains(where: { $0.id == rowID }) else { return }
        if selectionReviewID != reviewID {
            selectionReviewID = reviewID
            selectedRowIDs = []
        }
        if selected { selectedRowIDs.insert(rowID) }
        else { selectedRowIDs.remove(rowID) }
    }

    private func selectAll(in review: PinkhaResearchCitationReview.Review) {
        guard !isBusy, state.review?.id == review.id else { return }
        selectionReviewID = review.id
        selectedRowIDs = Set(review.rows.map(\.id))
    }

    private func clearSelection(reviewID: UUID) {
        guard !isBusy, state.review?.id == reviewID else { return }
        selectionReviewID = nil
        selectedRowIDs = []
    }

    private func read() {
        retire()
        do {
            let request = state.beginRead(scope: try model.citationReviewScope(), locale: locale, style: style)
            let operation = UUID()
            generation = operation
            task = Task { @MainActor in
                defer { if generation == operation { task = nil } }
                do {
                    let input = try await model.citationReviewInput(request.scope)
                    try Task.checkCancellation()
                    guard generation == operation else { return }
                    _ = try state.completeRead(input.records, for: request, currentScope: model.citationReviewScope())
                } catch {
                    guard generation == operation else { return }
                    if error is CancellationError { state.discard() }
                    else { _ = state.failRead(error, for: request) }
                }
            }
        } catch { retire(error: error) }
    }

    private func reformat() {
        if isBusy { retire(); return }
        guard state.review != nil else { return }
        do {
            try state.reformat(style: style, locale: locale, currentScope: model.citationReviewScope())
        } catch { retire(error: error) }
    }

    private func copy(_ target: PinkhaResearchCitationReview.Target, reviewID: UUID) {
        do {
            let request = try state.beginCopy(target, reviewID: reviewID,
                currentScope: model.citationReviewScope(), locale: locale, style: style)
            let operation = UUID()
            generation = operation
            task = Task { @MainActor in
                defer { if generation == operation { task = nil } }
                do {
                    let current = try await model.citationReviewInput(request.scope)
                    try Task.checkCancellation()
                    guard generation == operation else { return }
                    let text = try state.copyText(for: request, current: current, locale: locale, style: style)
                    // No await occurs between the full current witness, the
                    // final real native-owner check and the original helper.
                    try model.copyCitationText(text, scope: request.scope)
                    _ = state.completeCopy(request)
                } catch {
                    guard generation == operation else { return }
                    if error is CancellationError { state.discard() }
                    else { _ = state.failCopy(error, for: request) }
                }
            }
        } catch { retire(error: error) }
    }

    private func retire(error: Error? = nil) {
        generation = UUID()
        task?.cancel(); task = nil
        state.discard(error: error)
    }

    private func styleTitle(_ value: TorahReferenceFormatStyle) -> String {
        switch value {
        case .localized: tr("לפי שפת הממשק", "Interface language")
        case .canonical: tr("זהות קנונית", "Canonical reference")
        case .qualified: tr("תווית מקור מורחבת", "Qualified source label")
        }
    }

    private func locationTitle(_ row: PinkhaResearchCitationReview.Row) -> String {
        switch row.location {
        case .document: tr("קשר ברמת המסמך", "Document link")
        case .block: tr("קשר לבלוק: ", "Block link: ") + (row.record.blockId ?? "")
        case .semantic: tr("קשר לעוגן טקסט סמנטי", "Semantic text anchor link")
        case .invalidSemantic:
            tr("נתוני העוגן שנשמרו אינם תקינים; מראה המקום נשמר כמות שהוא.",
               "The retained anchor data is invalid; the reference is shown unchanged.")
        }
    }

    private func errorRow(_ error: Error) -> some View {
        let message: String
        if let failure = error as? PinkhaResearchCitationReview.Failure {
            message = switch failure {
            case .changed:
                tr("מראי המקום או סביבת הקריאה השתנו. קרא מחדש לפני ההעתקה.",
                   "The references or reading context changed. Read again before copying.")
            case .invalidScope, .foreignRecord, .unavailable:
                tr("לא ניתן לאמת את הרשומות למסמך הנוכחי. פתח את הסקירה מחדש.",
                   "The records cannot be verified for this document. Reopen the review.")
            case .emptyLabel:
                tr("חסרה תווית באחד ממראי המקום שנבחרו. לא בוצעה העתקה.",
                   "A selected reference has no label. Nothing was copied.")
            }
        } else if error is TorahRelatedDocumentsAccessError {
            message = tr("הגישה השתנתה. פתח את כלי הלימוד מחדש.",
                         "Access changed. Reopen the study tools.")
        } else {
            message = PinkhaResearchErrorText.message(error, hebrew: he)
        }
        return AnytypeText(message, style: .bodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .accessibilityIdentifier("pinkha-citation-error")
    }
}
