import SwiftUI
import PinkhaKit

/// Displays only the original session's canonical document-property projection.
/// Observation tracks that session's actual refreshes; this view starts no RPC.
struct PinkhaDocumentAssociationsView: View {
    let session: TorahEditorSession
    let open: (TorahAssociationItem) -> Void
    @Environment(\.locale) private var locale
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace

    var body: some View {
        let projection = session.documentPropertyProjection
        let all = projection.sources + projection.topics + projection.words
        let items = all.map {
            PinkhaSidebarNavigationItem(id: $0.id,
                label: TorahAssociationDisplayFormatter.label(for: $0, locale: locale))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    if all.isEmpty {
                        Text(text("אין מקורות, נושאים או מילים המשויכים למסמך", "No sources, topics or words are associated with this document"))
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
                }
            }
            .pinkhaSidebarRotor(text("שיוכי המקורות במסמך", "Document source associations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            .onChange(of: ids) { _, current in
                if let id = keyboardFocusedID, !current.contains(where: { $0.utf8.elementsEqual(id.utf8) }) {
                    keyboardFocusedID = nil
                }
            }
            .onDisappear { keyboardFocusedID = nil }
        }
        .accessibilityIdentifier("pinkha.authoring.sidebar.sources")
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
