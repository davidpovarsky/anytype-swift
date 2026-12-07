import SwiftUI
import PinkhaKit

/// Lossless conversion of the original SidebarItems snapshot. Target lookups,
/// permissions, native block navigation and router requests stay original.
@MainActor
enum PinkhaNativeDocumentLinkOccurrences {
    static func input(context: PinkhaDocumentLinkOccurrences.Context,
                      items: [PinkhaNativeSidebarItems.LinkItem]) -> PinkhaDocumentLinkOccurrences.Input {
        .init(context: context, occurrences: items.map { item in
            let state: PinkhaDocumentLinkOccurrences.TargetState
            switch item.targetState {
            case .empty: state = .empty
            case .unavailable: state = .unavailable
            case .available: state = .available
            case .archived: state = .archived
            case .deleted: state = .deleted
            }
            return .init(id: item.id, targetObjectID: item.targetObjectID,
                         title: item.title, targetState: state)
        })
    }

    static func originalItem(_ occurrence: PinkhaDocumentLinkOccurrences.Occurrence,
                             in items: [PinkhaNativeSidebarItems.LinkItem],
                             context: PinkhaDocumentLinkOccurrences.Context) throws
        -> PinkhaNativeSidebarItems.LinkItem {
        guard let item = items.first(where: { $0.id.utf8.elementsEqual(occurrence.id.utf8) }),
              input(context: context, items: [item]).occurrences.first == occurrence else {
            throw PinkhaNativeLinkedDocument.Failure.changed
        }
        return item
    }
}

/// A display snapshot only. Every button sends its retained revision back to
/// the Sidebar's sole current Review before any original native action.
@MainActor
struct PinkhaDocumentLinkOccurrencesView: View {
    typealias Links = PinkhaDocumentLinkOccurrences
    let review: Links.Review
    let canOpenTarget: Bool
    let perform: (Links.Action) -> Void
    let close: () -> Void
    @Environment(\.locale) private var locale
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Button(action: close) {
                Label(text("כל הקישורים", "All links"), systemImage: "list.bullet")
                    .frame(minHeight: 44)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("pinkha.authoring.links.destinations.close")
            .padding(.horizontal, 16)

            Text(text("קישורים לפי מסמך יעד", "Links by destination"))
                .font(.headline)
                .accessibilityAddTraits(.isHeader)
                .padding(.horizontal, 16)
            Text(text("קישורים שנטענו במסמך הנוכחי בלבד. כל מופע נשמר לפי סדרו במסמך.",
                      "Links loaded in the current document only. Every occurrence keeps its document order."))
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
                .padding(.horizontal, 16)

            if let group = review.selectedGroup {
                destination(group)
            } else {
                destinations
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .accessibilityIdentifier("pinkha.authoring.links.destinations")
        .onChange(of: review.selectedGroupIndex) { _, _ in keyboardFocusedID = nil }
    }

    private var destinations: some View {
        let items = review.projection.groups.map { group in
            PinkhaSidebarNavigationItem(id: "destination-\(group.id)", label: groupLabel(group))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    if items.isEmpty {
                        Text(text("אין קישורים טעונים במסמך.", "No links are loaded in this document."))
                            .font(.caption).padding(16)
                    }
                    ForEach(review.projection.groups) { group in
                        let rowID = "destination-\(group.id)"
                        Button { send(.group(group.id)) } label: {
                            HStack(spacing: 10) {
                                Image(systemName: "link").frame(width: 24).accessibilityHidden(true)
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(title(group.occurrences[0])).font(.body)
                                    Text(countLabel(group.occurrences.count))
                                        .font(.caption).foregroundStyle(Color.Text.secondary)
                                    if group.targetObjectID.isEmpty {
                                        Text(stateLabel(.empty)).font(.caption)
                                    }
                                }
                                .multilineTextAlignment(.leading)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                Image(systemName: "chevron.forward").accessibilityHidden(true)
                            }
                            .frame(minHeight: 44)
                            .padding(.horizontal, 16).padding(.vertical, 6)
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel(groupLabel(group))
                        .accessibilityHint(text("בחירת יעד ועיון בכל מופעי הקישור אליו",
                                                "Choose a destination and review every link occurrence"))
                        .accessibilityIdentifier("pinkha.authoring.links.destination.\(group.id)")
                        .pinkhaSidebarKeyboardRow(id: rowID, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: rowID, in: rotorNamespace)
                        .id(rowID)
                    }
                }
            }
            .pinkhaSidebarRotor(text("יעדי הקישורים", "Link destinations"), items: items,
                                namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
        }
    }

    private func destination(_ group: Links.Group) -> some View {
        let rows = group.occurrences.enumerated().map { offset, occurrence in
            PinkhaSidebarNavigationItem(id: occurrence.id,
                label: positionLabel(offset, total: group.occurrences.count) + ", " + occurrenceLabel(occurrence))
        }
        let ids = rows.map(\.id)
        return VStack(alignment: .leading, spacing: 8) {
            Button { send(.destinations) } label: {
                Label(text("יעדי הקישורים", "Link destinations"), systemImage: "list.bullet")
                    .frame(minHeight: 44)
            }
            .buttonStyle(.plain)
            .padding(.horizontal, 16)
            .accessibilityIdentifier("pinkha.authoring.links.destinations.back")

            if let occurrence = review.selectedOccurrence, let index = review.selectedOccurrenceIndex {
                VStack(alignment: .leading, spacing: 6) {
                    Text(title(occurrence)).font(.headline)
                    Text(positionLabel(index, total: group.occurrences.count)).font(.subheadline)
                    Text(stateLabel(occurrence.targetState)).font(.caption).foregroundStyle(Color.Text.secondary)
                    HStack {
                        Button { send(.previous) } label: {
                            Label(text("הקודם", "Previous"), systemImage: "chevron.backward")
                                .frame(minHeight: 44)
                        }
                        .disabled(review.action(.previous) == nil)
                        .accessibilityIdentifier("pinkha.authoring.links.occurrence.previous")
                        Spacer(minLength: 8)
                        Button { send(.next) } label: {
                            Label(text("הבא", "Next"), systemImage: "chevron.forward")
                                .frame(minHeight: 44)
                        }
                        .disabled(review.action(.next) == nil)
                        .accessibilityIdentifier("pinkha.authoring.links.occurrence.next")
                    }
                    Text(text("בחירת מופע אינה פותחת מסמך. אפשר להציג את הקישור בעורך או לפתוח את היעד.",
                              "Selecting an occurrence does not open a document. Reveal its link in the editor or open its destination."))
                        .font(.caption).foregroundStyle(Color.Text.secondary)
                    Button { send(.reveal) } label: {
                        Label(text("הצגת הקישור בעורך", "Reveal link in editor"), systemImage: "scope")
                            .frame(minHeight: 44)
                    }
                    .accessibilityIdentifier("pinkha.authoring.links.occurrence.reveal")
                    if canOpenTarget {
                        Button { send(.open) } label: {
                            Label(text("פתיחת מסמך היעד", "Open destination"), systemImage: "arrow.up.forward.square")
                                .frame(minHeight: 44)
                        }
                        .disabled(!occurrence.canOpenTarget)
                        .accessibilityIdentifier("pinkha.authoring.links.occurrence.open")
                    }
                }
                .multilineTextAlignment(.leading)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 16)
            }
            Divider()
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(Array(group.occurrences.enumerated()), id: \.element.id) { index, occurrence in
                            Button { send(.occurrence(index)) } label: {
                                HStack(spacing: 10) {
                                    Image(systemName: review.selectedOccurrenceIndex == index ? "checkmark.circle.fill" : "circle")
                                        .frame(width: 24).accessibilityHidden(true)
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(positionLabel(index, total: group.occurrences.count)).font(.body)
                                        Text(title(occurrence)).font(.subheadline)
                                        Text(stateLabel(occurrence.targetState))
                                            .font(.caption).foregroundStyle(Color.Text.secondary)
                                    }
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                }
                                .frame(minHeight: 44)
                                .padding(.horizontal, 16).padding(.vertical, 6)
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel(rows[index].label)
                            .accessibilityValue(review.selectedOccurrenceIndex == index ? text("נבחר", "Selected") : "")
                            .accessibilityIdentifier("pinkha.authoring.links.occurrence.\(occurrence.id)")
                            .pinkhaSidebarKeyboardRow(id: occurrence.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: occurrence.id, in: rotorNamespace)
                            .id(occurrence.id)
                        }
                    }
                }
                .onChange(of: review.selectedOccurrenceIndex) { _, index in
                    if let index { proxy.scrollTo(group.occurrences[index].id, anchor: .center) }
                }
                .pinkhaSidebarRotor(text("מופעי הקישור", "Link occurrences"), items: rows,
                                    namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            }
        }
    }

    private func send(_ kind: Links.ActionKind) {
        if let action = review.action(kind) { perform(action) }
    }

    private func title(_ occurrence: Links.Occurrence) -> String {
        occurrence.title ?? text("קישור", "Link")
    }

    private func groupLabel(_ group: Links.Group) -> String {
        title(group.occurrences[0]) + ", " + countLabel(group.occurrences.count)
            + (group.targetObjectID.isEmpty ? ", " + stateLabel(.empty) : "")
    }

    private func countLabel(_ count: Int) -> String {
        text("\(count) מופעי קישור", "\(count) link occurrences")
    }

    private func positionLabel(_ index: Int, total: Int) -> String {
        text("מופע \(index + 1) מתוך \(total)", "Occurrence \(index + 1) of \(total)")
    }

    private func occurrenceLabel(_ occurrence: Links.Occurrence) -> String {
        title(occurrence) + ", " + stateLabel(occurrence.targetState)
    }

    private func stateLabel(_ state: Links.TargetState) -> String {
        switch state {
        case .empty: return text("לא נבחר יעד", "No target selected")
        case .unavailable: return text("פרטי היעד אינם זמינים", "Target details unavailable")
        case .available: return text("פרטי היעד זמינים", "Target details available")
        case .archived: return text("היעד בארכיון", "Target is archived")
        case .deleted: return text("היעד נמחק", "Target is deleted")
        }
    }

    private func text(_ hebrew: String, _ english: String) -> String {
        PinkhaAuthoringStrings.text(hebrew, english, locale: locale)
    }
}
