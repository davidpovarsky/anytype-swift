import SwiftUI
import PinkhaKit

/// Original document properties and an explicitly loaded current-document
/// location list. Bodies render accepted data; only Load/Reveal invoke reads.
struct PinkhaDocumentAssociationsView: View {
    let session: TorahEditorSession
    let locations: PinkhaDocumentSourceLocations.LoadState
    let locationFailure: String?
    let supportsLocations: Bool
    let loadLocations: () -> Void
    let cancelLocations: () -> Void
    let revealLocation: (String) -> Void
    let open: (TorahAssociationItem) -> Void
    @Environment(\.locale) private var locale
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace

    var body: some View {
        let projection = session.documentPropertyProjection
        let all = projection.sources + projection.topics + projection.words
        let locationRows = locations.projection?.rows ?? []
        let items = all.map {
            PinkhaSidebarNavigationItem(id: $0.id,
                label: TorahAssociationDisplayFormatter.label(for: $0, locale: locale))
        } + locationRows.map {
            PinkhaSidebarNavigationItem(id: locationID($0),
                label: TorahAssociationDisplayFormatter.label(for: $0.record.item, locale: locale))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    if all.isEmpty {
                        Text(text("אין מקורות, נושאים או מילים המשויכים למסמך כולו", "No sources, topics or words are associated with the whole document"))
                            .foregroundStyle(Color.Text.secondary).padding()
                    } else {
                        ForEach(TorahAssociationKind.allCases, id: \.rawValue) { kind in
                            let associations = projection[kind]
                            if !associations.isEmpty {
                                Text(title(kind)).font(.headline)
                                    .foregroundStyle(Color.Text.primary)
                                    .padding(.horizontal, 16).padding(.top, 16).padding(.bottom, 6)
                                    .accessibilityAddTraits(.isHeader)
                                ForEach(associations) { item in
                                    let label = TorahAssociationDisplayFormatter.label(for: item, locale: locale)
                                    let canonical = TorahAssociationDisplayFormatter.label(for: item, locale: locale, style: .canonical)
                                    Button { open(item) } label: {
                                        HStack(alignment: .top, spacing: 10) {
                                            Image(systemName: icon(kind)).frame(width: 20)
                                            VStack(alignment: .leading, spacing: 4) {
                                                Text(label).foregroundStyle(Color.Text.primary)
                                                if !canonical.isEmpty, !canonical.utf8.elementsEqual(label.utf8) {
                                                    Text(canonical).font(.caption)
                                                        .foregroundStyle(Color.Text.secondary)
                                                }
                                            }
                                            .multilineTextAlignment(.leading)
                                            .fixedSize(horizontal: false, vertical: true)
                                            .frame(maxWidth: .infinity, alignment: .leading)
                                        }
                                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                        .padding(.horizontal, 16).padding(.vertical, 8)
                                        .contentShape(Rectangle())
                                    }
                                    .buttonStyle(.plain)
                                    .accessibilityElement(children: .combine)
                                    .accessibilityHint(text("פתיחת השיוך בחלונית המקורות", "Open the association in the sources panel"))
                                    .accessibilityIdentifier("pinkha.authoring.association.\(item.id)")
                                    .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                        proxy.scrollTo($0, anchor: .center)
                                    }
                                    .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                                    .id(item.id)
                                }
                            }
                        }
                    }
                    Divider().padding(.top, 12)
                    HStack {
                        Text(text("מיקומי קישורים במסמך", "Linked locations in this document"))
                            .font(.headline).accessibilityAddTraits(.isHeader)
                        Spacer()
                        if locations.phase == .loading {
                            ProgressView()
                            Button(text("עצור", "Stop"), action: cancelLocations)
                        } else if supportsLocations {
                            Button(text("טען מיקומים", "Load locations"), action: loadLocations)
                                .accessibilityIdentifier("pinkha.authoring.sources.loadLocations")
                        }
                    }
                    .foregroundStyle(Color.Text.primary)
                    .padding(.horizontal, 16).padding(.top, 16).padding(.bottom, 8)
                    Text(text("קישורים לבלוקים ולקטעים במסמך הפתוח. טעינה וניווט משתמשים במצב המסמך העדכני.",
                              "Links to blocks and passages in the open document. Load and reveal use the current document."))
                        .font(.caption).foregroundStyle(Color.Text.secondary)
                        .padding(.horizontal, 16).padding(.bottom, 8)
                    if !supportsLocations {
                        Text(text("מיקומי קישורים אינם זמינים בעורך של המסמך הנוכחי.",
                                  "Linked locations are unavailable for this document's editor."))
                            .foregroundStyle(Color.Text.secondary).padding()
                    } else if let locationFailure {
                        Text(locationFailure).foregroundStyle(Color.Text.secondary).padding()
                    } else if locations.phase == .ready, locationRows.isEmpty {
                        Text(text("לא נמצאו קישורים לבלוקים או לקטעים במסמך זה.",
                                  "No block or passage links were found in this document."))
                            .foregroundStyle(Color.Text.secondary).padding()
                    }
                    if let count = locations.projection?.foreignRecordCount, count > 0 {
                        Text(text("חלק מרשומות הקישורים אינן שייכות למסמך זה ואינן מוצגות.",
                                  "Some link records do not belong to this document and are not shown."))
                            .font(.caption).foregroundStyle(Color.Text.secondary).padding(.horizontal, 16)
                    }
                    ForEach(locationRows) { row in
                        Button { revealLocation(row.id) } label: { locationLabel(row) }
                            .buttonStyle(.plain).disabled(!row.canReveal)
                            .accessibilityElement(children: .combine)
                            .accessibilityHint(text("חשיפת הבלוק המקושר בעורך המקורי",
                                                    "Reveal the linked block in the original editor"))
                            .accessibilityIdentifier("pinkha.authoring.sourceLocation.\(row.id)")
                            .pinkhaSidebarKeyboardRow(id: locationID(row), orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: locationID(row), in: rotorNamespace)
                            .id(locationID(row))
                    }
                }
            }
            .pinkhaSidebarRotor(text("שיוכי המקורות במסמך", "Document source associations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            .onChange(of: ids) { _, current in
                if let id = keyboardFocusedID, !current.contains(where: { $0.utf8.elementsEqual(id.utf8) }) {
                    keyboardFocusedID = nil
                }
            }
            .onDisappear { keyboardFocusedID = nil; cancelLocations() }
        }
        .accessibilityIdentifier("pinkha.authoring.sidebar.sources")
    }

    private func locationID(_ row: PinkhaDocumentSourceLocations.Row) -> String { "location:" + row.id }

    private func locationLabel(_ row: PinkhaDocumentSourceLocations.Row) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(TorahAssociationDisplayFormatter.label(for: row.record.item, locale: locale))
                .foregroundStyle(Color.Text.primary)
            Text(TorahSemanticAnchorAssociation.hasReservedMetadata(row.record.item)
                ? text("קטע מקושר", "Linked passage") : text("בלוק מקושר", "Linked block"))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            if !row.preview.isEmpty {
                Text(row.preview).font(.caption).lineLimit(3).foregroundStyle(Color.Text.secondary)
            }
            if let unavailable = row.unavailable {
                Text(unavailableMessage(unavailable)).font(.caption).foregroundStyle(Color.Text.secondary)
            } else {
                Text(text("חשוף בלוק מקושר", "Reveal linked block")).font(.caption)
                if row.anchor != nil {
                    Text(text("יוצג הבלוק המכיל הראשון; טווח הטקסט לא ייבחר.",
                              "Shows the first containing block; the text range is not selected."))
                        .font(.caption2).foregroundStyle(Color.Text.secondary)
                }
            }
        }
        .multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
        .padding(.horizontal, 16).padding(.vertical, 8).contentShape(Rectangle())
    }

    private func unavailableMessage(_ reason: PinkhaDocumentSourceLocations.Unavailable) -> String {
        switch reason {
        case .duplicateIdentity:
            text("זהות הקישור אינה חד־משמעית.", "The link identity is ambiguous.")
        case .invalidAnchor:
            text("לא ניתן לאמת את עוגן הקטע.", "The passage anchor could not be verified.")
        case .missingBlock:
            text("הבלוק המקושר אינו קיים במסמך הנוכחי.", "The linked block is absent from the current document.")
        case .missingAnchor:
            text("הקטע המקושר לא נמצא בטקסט הנוכחי.", "The linked passage was not found in the current text.")
        case .ambiguousAnchor:
            text("הקטע מופיע במיקומים שאינם חד־משמעיים.", "The passage has ambiguous current locations.")
        case .rootBlock:
            text("קישור זה מתייחס למסמך כולו ולא לבלוק שניתן לחשוף.",
                 "This link addresses the whole document, without a revealable block.")
        }
    }

    private func title(_ kind: TorahAssociationKind) -> String {
        switch kind {
        case .ref: text("מקורות", "Sources")
        case .topic: text("נושאים", "Topics")
        case .word: text("מילים", "Words")
        }
    }

    private func icon(_ kind: TorahAssociationKind) -> String {
        switch kind {
        case .ref: "book"
        case .topic: "tag"
        case .word: "character.book.closed"
        }
    }

    private func text(_ he: String, _ en: String) -> String {
        PinkhaAuthoringStrings.text(he, en, locale: locale)
    }
}
