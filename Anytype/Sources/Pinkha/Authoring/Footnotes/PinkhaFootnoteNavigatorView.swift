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
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: tr("ניווט בהערות שוליים", "Footnote navigator"),
                              closeTitle: tr("סגירה", "Close"),
                              closeIdentifier: "pinkha-footnote-navigator-close") {
                session.close(); dismiss()
            } trailing: {
                PinkhaSheetRefreshButton(accessibilityTitle: tr("רענון מתוך המסמך", "Refresh from document"),
                                         accessibilityIdentifier: "pinkha-footnote-navigator-refresh",
                                         isLoading: false) { session.refresh() }
                    .disabled(session.isRetired)
            }
            SearchBar(text: Binding(get: { session.query }, set: session.setQuery), focused: false,
                      placeholder: tr("חיפוש בהערה או בהפניה", "Find note or reference text"),
                      shouldShowDivider: false)
            statusFilter
            statusHeader
            GeometryReader { geometry in
                if geometry.size.width >= 700 {
                    HStack(spacing: 0) {
                        notesList.frame(width: min(360, geometry.size.width * 0.4))
                        Color.Shape.primary.frame(width: .onePixel)
                        detail.frame(maxWidth: .infinity, maxHeight: .infinity)
                    }
                } else {
                    VStack(spacing: 0) {
                        notesList.frame(maxHeight: max(120, geometry.size.height * 0.42))
                        AnytypeDivider()
                        detail.frame(maxWidth: .infinity, maxHeight: .infinity)
                    }
                }
            }
            movementControls
        }
        .background(Color.Background.secondary)
        // Tasks stay outside adaptive layout: rotating does not start new reads.
        .task { session.start(locale: locale) }
        .onChange(of: Data(locale.identifier.utf8)) { _, _ in session.localeDidChange(locale) }
        .onChange(of: controller.message) { _, message in
            if message != nil { session.originalNavigationReportedFailure() }
        }
        .onDisappear { session.presentationDidDisappear(sessionID: presentationID) }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha-footnote-navigator")
    }

    private var statusFilter: some View {
        PinkhaSheetMenuRow(title: tr("הצגת הערות", "Show notes"), value: statusTitle(session.status)) {
            Picker(tr("הצגת הערות", "Show notes"), selection: Binding(
                get: { session.status }, set: session.setStatus)) {
                ForEach([PinkhaFootnoteNavigator.Status.all, .resolved, .issues], id: \.self) { status in
                    Text(statusTitle(status)).tag(status)
                }
            }
            .pickerStyle(.inline)
            .labelsHidden()
        }
        .disabled(!session.canFilter)
        .padding(.horizontal, 20)
        .accessibilityIdentifier("pinkha-footnote-navigator-status")
    }

    private func statusTitle(_ status: PinkhaFootnoteNavigator.Status) -> String {
        switch status {
        case .all: tr("הכול", "All")
        case .resolved: tr("מקושרות", "Resolved")
        case .issues: tr("דורשות עיון", "Need review")
        }
    }

    @ViewBuilder
    private var statusHeader: some View {
        VStack(alignment: .leading, spacing: 0) {
            if session.isLoading {
                PinkhaSheetProgressRow(text: tr("קורא הערות מהמסמך…", "Reading document notes…"))
                    .accessibilityIdentifier("pinkha-footnote-navigator-loading")
            }
            if session.isPreparingNavigation {
                PinkhaSheetProgressRow(text: tr("מאמת את ההערה במסמך…", "Checking the current note…"))
                    .accessibilityIdentifier("pinkha-footnote-navigator-preparing")
            }
            if session.isStale {
                PinkhaSheetMessage(text: tr("מוצגת הקריאה הקודמת. יש לרענן לפני פתיחה.",
                                            "Showing the previous read. Refresh before opening a note."))
                    .accessibilityIdentifier("pinkha-footnote-navigator-stale")
            }
            if let error = session.error {
                PinkhaSheetMessage(text: message(error))
                    .accessibilityIdentifier("pinkha-footnote-navigator-error")
            }
            if let message = controller.message {
                PinkhaSheetMessage(text: message)
                    .accessibilityIdentifier("pinkha-footnote-navigator-original-message")
            }
            if let navigator = session.navigator {
                AnytypeText(tr("\(session.visibleRows.count) מתוך \(navigator.rows.count) הערות · \(navigator.issueCount) דורשות עיון",
                               "\(session.visibleRows.count) of \(navigator.rows.count) notes · \(navigator.issueCount) need review"),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .padding(.vertical, 8)
                    .accessibilityIdentifier("pinkha-footnote-navigator-count")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
    }

    private var notesList: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    if session.visibleRows.isEmpty, session.navigator != nil {
                        AnytypeText(session.navigator?.rows.isEmpty == true
                            ? tr("אין הערות שוליים במסמך", "This document has no footnotes")
                            : tr("אין הערות התואמות לחיפוש ולסינון", "No notes match the search and filter"),
                            style: .uxBodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                            .multilineTextAlignment(.center)
                            .padding(.vertical, 20)
                            .accessibilityIdentifier("pinkha-footnote-navigator-empty")
                    }
                    ForEach(session.visibleRows) { row in
                        noteRow(row)
                            .id(row.anchor)
                    }
                }
                .padding(.horizontal, 20)
            }
            .scrollIndicators(.never)
            .onChange(of: session.selection.anchor) { _, anchor in
                if let anchor { proxy.scrollTo(anchor, anchor: .center) }
            }
        }
    }

    private func noteRow(_ row: PinkhaFootnoteNavigator.Row) -> some View {
        Button { session.select(row.anchor) } label: {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 0) {
                    AnytypeText(title(row), style: .uxTitle2Medium)
                        .foregroundStyle(Color.Text.primary)
                    if !row.referenceText.isEmpty {
                        AnytypeText(row.referenceText, style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .lineLimit(2)
                    }
                    AnytypeText(row.bodyText.isEmpty
                        ? tr("פתיחת גוף ההערה המקורי", "Open the original note body") : row.bodyText,
                        style: .uxCalloutRegular)
                        .foregroundStyle(Color.Text.primary)
                        .lineLimit(3)
                }
                .multilineTextAlignment(.leading)
                .frame(maxWidth: .infinity, alignment: .leading)
                if session.selection.anchor == row.anchor {
                    Image(asset: .X24.tick)
                        .foregroundStyle(Color.Control.primary)
                        .accessibilityHidden(true)
                }
            }
            .padding(.vertical, 9)
            .newDivider()
            .fixTappableArea()
        }
        .buttonStyle(.plain)
        .disabled(!session.canFilter)
        .accessibilityElement(children: .combine)
        .accessibilityValue(session.selection.anchor == row.anchor ? tr("נבחרה", "Selected") : "")
        .accessibilityIdentifier("pinkha-footnote-navigator-row-\(row.anchor.id.uuidString)")
    }

    @ViewBuilder
    private var detail: some View {
        if let row = session.selectedRow {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    AnytypeText(title(row), style: .uxTitle1Semibold)
                        .foregroundStyle(Color.Text.primary)
                    if let issue = row.issue {
                        PinkhaSheetMessage(text: issueExplanation(issue))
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
                                attachmentLabel(tr("תמונה בגוף ההערה — לפתיחה בעורך",
                                                   "Image in note body — open in editor"), icon: .X24.picture)
                            }
                            if block.table != nil {
                                attachmentLabel(tr("טבלה מקורית; טקסט התאים מוצג בהמשך",
                                                   "Original table; cell text follows"), icon: .X24.View.table)
                            }
                        }
                    }
                    if row.bodyText.isEmpty, row.bodyBlocks.allSatisfy({ $0.image == nil }) {
                        PinkhaSheetMessage(text: tr("גוף ההערה ריק כעת.", "The note body is currently empty."))
                    }
                    VStack(spacing: 8) {
                        ForEach(Array(row.bodyTargets.enumerated()), id: \.offset) { index, blockID in
                            StandardButton(row.bodyTargets.count == 1
                                ? tr("פתיחת גוף ההערה", "Open note body")
                                : tr("פתיחת בלוק גוף \(index + 1)", "Open body block \(index + 1)"),
                                style: .secondaryMedium) {
                                session.openBody(blockID)
                            }
                            .disabled(!session.canNavigate)
                            .accessibilityIdentifier("pinkha-footnote-navigator-open-body-\(index)")
                        }
                        if row.issue == nil {
                            StandardButton(tr("חזרה להפניה", "Return to reference"), style: .secondaryMedium) {
                                session.openReference()
                            }
                            .disabled(!session.canNavigate)
                            .accessibilityIdentifier("pinkha-footnote-navigator-open-reference")
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(20)
            }
            .accessibilityIdentifier("pinkha-footnote-navigator-detail")
        } else {
            AnytypeText(tr("בחר הערה כדי לקרוא את מלוא ההפניה והגוף שלה.",
                           "Select a note to read its complete reference and body."), style: .uxBodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .multilineTextAlignment(.center)
                .padding(20)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .accessibilityIdentifier("pinkha-footnote-navigator-select-prompt")
        }
    }

    private func attachmentLabel(_ text: String, icon: ImageAsset) -> some View {
        HStack(spacing: 8) {
            Image(asset: icon)
                .foregroundStyle(Color.Control.secondary)
            AnytypeText(text, style: .uxCalloutRegular)
                .foregroundStyle(Color.Text.secondary)
        }
    }

    private var movementControls: some View {
        HStack {
            movementButton(tr("הקודמת", "Previous"), direction: .previous,
                           identifier: "pinkha-footnote-navigator-previous")
            Spacer()
            if let position = session.position {
                AnytypeText(tr("\(position) מתוך \(session.visibleRows.count)",
                               "\(position) of \(session.visibleRows.count)"), style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-footnote-navigator-position")
            }
            Spacer()
            movementButton(tr("הבאה", "Next"), direction: .next,
                           identifier: "pinkha-footnote-navigator-next")
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 4)
        .overlay(alignment: .top) { AnytypeDivider() }
    }

    private func movementButton(_ label: String, direction: PinkhaFootnoteNavigator.Direction, identifier: String) -> some View {
        Button { session.move(direction) } label: {
            PinkhaSheetHeaderActionLabel(title: label)
        }
        .buttonStyle(.plain)
        .disabled(!session.canFilter || !session.selection.canMove(direction, in: session.visibleRows))
        .accessibilityIdentifier(identifier)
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
