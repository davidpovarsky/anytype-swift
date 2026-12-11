import SwiftUI
import PinkhaKit

/// A read-only navigator over original note bodies and references. Editing,
/// repair, deletion and Undo remain in the original native editor.
struct PinkhaFootnoteNavigatorView: View {
    let session: PinkhaNativeFootnoteNavigator
    @ObservedObject private var controller: PinkhaAuthoringController
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    init(session: PinkhaNativeFootnoteNavigator) {
        self.session = session
        _controller = ObservedObject(wrappedValue: session.controller)
    }

    private var he: Bool { TorahAssociationDisplayFormatter.prefersHebrew(locale) }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let presentationID = session.id
        NavigationStack {
            VStack(spacing: 0) {
                statusHeader
                Picker(tr("הצגת הערות", "Show notes"), selection: Binding(
                    get: { session.status }, set: session.setStatus)) {
                    Text(tr("הכול", "All")).tag(PinkhaFootnoteNavigator.Status.all)
                    Text(tr("מקושרות", "Resolved")).tag(PinkhaFootnoteNavigator.Status.resolved)
                    Text(tr("דורשות עיון", "Need review")).tag(PinkhaFootnoteNavigator.Status.issues)
                }
                .pickerStyle(.segmented)
                .disabled(!session.canFilter)
                .padding(.horizontal)
                .padding(.bottom, 8)
                .accessibilityIdentifier("pinkha-footnote-navigator-status")
                GeometryReader { geometry in
                    if geometry.size.width >= 700 {
                        HStack(spacing: 0) {
                            notesList.frame(width: min(360, geometry.size.width * 0.4))
                            Divider()
                            detail.frame(maxWidth: .infinity, maxHeight: .infinity)
                        }
                    } else {
                        VStack(spacing: 0) {
                            notesList.frame(maxHeight: max(120, geometry.size.height * 0.42))
                            Divider()
                            detail.frame(maxWidth: .infinity, maxHeight: .infinity)
                        }
                    }
                }
                movementControls
            }
            .background(Color.Background.primary)
            .navigationTitle(tr("ניווט בהערות שוליים", "Footnote navigator"))
            .navigationBarTitleDisplayMode(.inline)
            .searchable(text: Binding(get: { session.query }, set: session.setQuery),
                        prompt: tr("חיפוש בהערה או בהפניה", "Find note or reference text"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { session.close(); dismiss() }
                        .accessibilityIdentifier("pinkha-footnote-navigator-close")
                }
                ToolbarItem(placement: .primaryAction) {
                    Button { session.refresh() } label: {
                        Image(systemName: "arrow.clockwise")
                    }
                    .disabled(session.isRetired)
                    .accessibilityLabel(tr("רענון מתוך המסמך", "Refresh from document"))
                    .accessibilityIdentifier("pinkha-footnote-navigator-refresh")
                }
            }
        }
        // Tasks stay outside adaptive layout: rotating does not start new reads.
        .task { session.start(locale: locale) }
        .onChange(of: Data(locale.identifier.utf8)) { _, _ in session.localeDidChange(locale) }
        .onChange(of: controller.message) { _, message in
            if message != nil { session.originalNavigationReportedFailure() }
        }
        .onDisappear { session.presentationDidDisappear(sessionID: presentationID) }
        .accessibilityIdentifier("pinkha-footnote-navigator")
    }

    @ViewBuilder
    private var statusHeader: some View {
        VStack(alignment: .leading, spacing: 6) {
            if session.isLoading {
                ProgressView(tr("קורא הערות מהמסמך…", "Reading document notes…"))
                    .accessibilityIdentifier("pinkha-footnote-navigator-loading")
            }
            if session.isPreparingNavigation {
                ProgressView(tr("מאמת את ההערה במסמך…", "Checking the current note…"))
                    .accessibilityIdentifier("pinkha-footnote-navigator-preparing")
            }
            if session.isStale {
                Label(tr("מוצגת הקריאה הקודמת. יש לרענן לפני פתיחה.",
                         "Showing the previous read. Refresh before opening a note."),
                      systemImage: "arrow.clockwise.circle")
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-footnote-navigator-stale")
            }
            if let error = session.error {
                Text(message(error))
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-footnote-navigator-error")
            }
            if let message = controller.message {
                Text(message)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-footnote-navigator-original-message")
            }
            if let navigator = session.navigator {
                AnytypeText(tr("\(session.visibleRows.count) מתוך \(navigator.rows.count) הערות · \(navigator.issueCount) דורשות עיון",
                               "\(session.visibleRows.count) of \(navigator.rows.count) notes · \(navigator.issueCount) need review"),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-footnote-navigator-count")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal)
        .padding(.vertical, 8)
    }

    private var notesList: some View {
        ScrollViewReader { proxy in
            List {
                if session.visibleRows.isEmpty, session.navigator != nil {
                    AnytypeText(session.navigator?.rows.isEmpty == true
                        ? tr("אין הערות שוליים במסמך", "This document has no footnotes")
                        : tr("אין הערות התואמות לחיפוש ולסינון", "No notes match the search and filter"),
                        style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-footnote-navigator-empty")
                }
                ForEach(session.visibleRows) { row in
                    Button { session.select(row.anchor) } label: {
                        HStack(alignment: .top, spacing: 10) {
                            VStack(alignment: .leading, spacing: 5) {
                                AnytypeText(title(row), style: .uxTitle2Semibold)
                                if !row.referenceText.isEmpty {
                                    AnytypeText(row.referenceText, style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                        .lineLimit(2)
                                }
                                AnytypeText(row.bodyText.isEmpty
                                    ? tr("פתיחת גוף ההערה המקורי", "Open the original note body") : row.bodyText,
                                    style: .bodyRegular)
                                    .lineLimit(3)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            if session.selection.anchor == row.anchor {
                                Image(systemName: "checkmark")
                                    .accessibilityHidden(true)
                            }
                        }
                        .foregroundStyle(Color.Text.primary)
                        .padding(.vertical, 4)
                    }
                    .disabled(!session.canFilter)
                    .accessibilityElement(children: .combine)
                    .accessibilityValue(session.selection.anchor == row.anchor ? tr("נבחרה", "Selected") : "")
                    .accessibilityIdentifier("pinkha-footnote-navigator-row-\(row.anchor.id.uuidString)")
                    .id(row.anchor)
                }
            }
            .listStyle(.plain)
            .onChange(of: session.selection.anchor) { _, anchor in
                if let anchor { proxy.scrollTo(anchor, anchor: .center) }
            }
        }
    }

    @ViewBuilder
    private var detail: some View {
        if let row = session.selectedRow {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    AnytypeText(title(row), style: .uxTitle2Semibold)
                    if let issue = row.issue {
                        Text(issueExplanation(issue))
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-footnote-navigator-issue")
                    }
                    if !row.fragments.isEmpty {
                        AnytypeText(tr("ההפניה במסמך", "Document reference"), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                        // Original resolver order and full fragment text, with
                        // each original block's own base direction.
                        ForEach(Array(row.fragments.enumerated()), id: \.offset) { index, fragment in
                            AnytypeText(fragment.text, style: .bodyRegular)
                                .textSelection(.enabled)
                                .fixedSize(horizontal: false, vertical: true)
                                .environment(\.layoutDirection,
                                    row.referenceBlocks[index].direction.isRightToLeft(locale: locale)
                                        ? .rightToLeft : .leftToRight)
                        }
                    }
                    AnytypeText(tr("גוף ההערה", "Note body"), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    ForEach(Array(row.bodyBlocks.enumerated()), id: \.offset) { _, block in
                        VStack(alignment: .leading, spacing: 6) {
                            if !block.text.text.isEmpty {
                                AnytypeText(block.text.text, style: .bodyRegular)
                                    .textSelection(.enabled)
                                    .fixedSize(horizontal: false, vertical: true)
                                    .environment(\.layoutDirection,
                                        block.direction.isRightToLeft(locale: locale) ? .rightToLeft : .leftToRight)
                            }
                            if block.image != nil {
                                Label(tr("תמונה בגוף ההערה — לפתיחה בעורך",
                                         "Image in note body — open in editor"), systemImage: "photo")
                                    .foregroundStyle(Color.Text.secondary)
                            }
                            if block.table != nil {
                                Label(tr("טבלה מקורית; טקסט התאים מוצג בהמשך",
                                         "Original table; cell text follows"), systemImage: "tablecells")
                                    .foregroundStyle(Color.Text.secondary)
                            }
                        }
                    }
                    if row.bodyText.isEmpty, row.bodyBlocks.allSatisfy({ $0.image == nil }) {
                        Text(tr("גוף ההערה ריק כעת.", "The note body is currently empty."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                    VStack(alignment: .leading, spacing: 12) {
                        ForEach(Array(row.bodyTargets.enumerated()), id: \.offset) { index, blockID in
                            Button(row.bodyTargets.count == 1
                                ? tr("פתיחת גוף ההערה", "Open note body")
                                : tr("פתיחת בלוק גוף \(index + 1)", "Open body block \(index + 1)"),
                                   systemImage: "arrow.up.forward.square") {
                                session.openBody(blockID)
                            }
                            .disabled(!session.canNavigate)
                            .accessibilityIdentifier("pinkha-footnote-navigator-open-body-\(index)")
                        }
                        if row.issue == nil {
                            Button(tr("חזרה להפניה", "Return to reference"),
                                   systemImage: "arrow.uturn.backward") { session.openReference() }
                                .disabled(!session.canNavigate)
                                .accessibilityIdentifier("pinkha-footnote-navigator-open-reference")
                        }
                    }
                    Text(tr("עריכה ומחיקה נעשות בבלוק המקורי, עם ההיסטוריה והביטול שלו.",
                            "Edit or delete the original block using its own history and Undo."))
                        .font(.caption)
                        .foregroundStyle(Color.Text.secondary)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
            }
            .accessibilityIdentifier("pinkha-footnote-navigator-detail")
        } else {
            Text(tr("בחר הערה כדי לקרוא את מלוא ההפניה והגוף שלה.",
                    "Select a note to read its complete reference and body."))
                .foregroundStyle(Color.Text.secondary)
                .multilineTextAlignment(.center)
                .padding()
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .accessibilityIdentifier("pinkha-footnote-navigator-select-prompt")
        }
    }

    private var movementControls: some View {
        HStack {
            Button(tr("הקודמת", "Previous"), systemImage: "chevron.backward") { session.move(.previous) }
                .disabled(!session.canFilter || !session.selection.canMove(.previous, in: session.visibleRows))
                .accessibilityIdentifier("pinkha-footnote-navigator-previous")
            Spacer()
            if let position = session.position {
                Text(tr("\(position) מתוך \(session.visibleRows.count)",
                        "\(position) of \(session.visibleRows.count)"))
                    .font(.caption)
                    .accessibilityIdentifier("pinkha-footnote-navigator-position")
            }
            Spacer()
            Button(tr("הבאה", "Next"), systemImage: "chevron.forward") { session.move(.next) }
                .disabled(!session.canFilter || !session.selection.canMove(.next, in: session.visibleRows))
                .accessibilityIdentifier("pinkha-footnote-navigator-next")
        }
        .padding()
    }

    private func title(_ row: PinkhaFootnoteNavigator.Row) -> String {
        if let number = row.number { return tr("הערה \(number)", "Note \(number)") }
        return row.issue.map(issueTitle) ?? tr("הערה דורשת עיון", "Note needs review")
    }

    private func issueTitle(_ reason: PinkhaFootnoteProjection.Issue.Reason) -> String {
        switch reason {
        case .missingAnchor: tr("הפניה חסרה", "Missing reference")
        case .ambiguousAnchor: tr("הפניה שאינה חד־משמעית", "Ambiguous reference")
        case .emptyNote: tr("הערה ריקה", "Empty note")
        case .nestedFootnote: tr("הפניה בתוך הערה", "Nested reference")
        }
    }

    private func issueExplanation(_ reason: PinkhaFootnoteProjection.Issue.Reason) -> String {
        switch reason {
        case .missingAnchor:
            tr("גוף ההערה נשמר, אך אין כעת הפניה מתאימה במסמך.",
               "The note body is preserved, but its reference is currently missing.")
        case .ambiguousAnchor:
            tr("אי אפשר לבחור הפניה יחידה בבטחה. אפשר לעיין בגוף המקורי.",
               "A single reference cannot be selected safely. You can inspect the original body.")
        case .emptyNote:
            tr("אין כעת תוכן בגוף ההערה. לא נוסף לה מספר או קישור חלופי.",
               "The note body currently has no content. It has no substituted number or reference.")
        case .nestedFootnote:
            tr("ההיטל המקורי מצא הפניה בתוך הערה. אפשר לעיין בבלוק ולתקן בעורך.",
               "The original projection found a reference inside a note. Inspect the block in the editor.")
        }
    }

    private func message(_ error: Error) -> String {
        guard let failure = error as? PinkhaFootnoteNavigator.Failure else {
            return PinkhaAuthoringMessages.message(for: error)
        }
        return switch failure {
        case .wrongDocument: tr("זהות המסמך השתנתה. פתח מחדש את הנווט.", "The document identity changed. Reopen the navigator.")
        case .missingRow, .hiddenRow: tr("ההערה אינה נמצאת עוד ברשימה הנבחרת.", "The note is no longer in the selected list.")
        case .changedSource: tr("המסמך השתנה. רענן לפני פתיחת ההערה.", "The document changed. Refresh before opening the note.")
        case .missingBody: tr("גוף ההערה המקורי אינו זמין כעת.", "The original note body is currently unavailable.")
        case .unresolvedReference: tr("לא ניתן לפתוח כעת הפניה יחידה להערה.", "A unique note reference cannot currently be opened.")
        }
    }
}
