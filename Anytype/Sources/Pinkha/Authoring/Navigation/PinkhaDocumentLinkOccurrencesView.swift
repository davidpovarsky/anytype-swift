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
        VStack(alignment: .leading, spacing: 0) {
            PinkhaInspectorHeader(title: text("Links by destination"), closeLabel: text("All links"),
                closeID: "pinkha.authoring.links.destinations.close", close: close)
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
                        EmptyStateView(title: text("No links are loaded in this document."), style: .plain)
                    }
                    ForEach(review.projection.groups) { group in
                        let rowID = "destination-\(group.id)"
                        Button { send(.group(group.id)) } label: {
                            PinkhaInspectorRow(title: title(group.occurrences[0]),
                                subtitles: [countLabel(group.occurrences.count)]
                                    + (group.targetObjectID.isEmpty ? [stateLabel(.empty)] : []),
                                icon: .X24.object, accessory: .disclosure)
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel(groupLabel(group))
                        .accessibilityHint(text("Choose a destination and review every link occurrence"))
                        .accessibilityIdentifier("pinkha.authoring.links.destination.\(group.id)")
                        .pinkhaSidebarKeyboardRow(id: rowID, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: rowID, in: rotorNamespace)
                        .id(rowID)
                    }
                }
            }
            .pinkhaSidebarRotor(text("Link destinations"), items: items,
                                namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
        }
    }

    private func destination(_ group: Links.Group) -> some View {
        let rows = group.occurrences.enumerated().map { offset, occurrence in
            PinkhaSidebarNavigationItem(id: occurrence.id,
                label: text("\(positionLabel(offset, total: group.occurrences.count)), \(occurrenceLabel(occurrence))"))
        }
        let ids = rows.map(\.id)
        return VStack(alignment: .leading, spacing: 0) {
            Button { send(.destinations) } label: {
                PinkhaInspectorRow(title: text("Link destinations"), icon: .X24.View.list)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("pinkha.authoring.links.destinations.back")

            if let occurrence = review.selectedOccurrence, let index = review.selectedOccurrenceIndex {
                ListSectionHeaderView(title: title(occurrence), bottomPadding: 0)
                    .padding(.horizontal, 16)
                    .accessibilityAddTraits(.isHeader)
                if occurrence.targetState != .available {
                    PinkhaInspectorNotice(stateLabel(occurrence.targetState))
                }
                PinkhaInspectorPager(position: positionLabel(index, total: group.occurrences.count),
                    previousLabel: PinkhaHeartAuthoringStrings.sidebar("Previous", locale: locale),
                    previousID: "pinkha.authoring.links.occurrence.previous",
                    previous: review.action(.previous) == nil ? nil : { send(.previous) },
                    nextLabel: PinkhaHeartAuthoringStrings.sidebar("Next", locale: locale),
                    nextID: "pinkha.authoring.links.occurrence.next",
                    next: review.action(.next) == nil ? nil : { send(.next) })
                Button { send(.reveal) } label: {
                    PinkhaInspectorRow(title: PinkhaHeartAuthoringStrings.sidebar("Reveal link in editor", locale: locale),
                                       icon: .X24.search)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.links.occurrence.reveal")
                if canOpenTarget {
                    Button { send(.open) } label: {
                        PinkhaInspectorRow(title: PinkhaHeartAuthoringStrings.sidebar("Open destination", locale: locale),
                                           icon: .X24.open)
                    }
                    .buttonStyle(.plain)
                    .disabled(!occurrence.canOpenTarget)
                    .accessibilityIdentifier("pinkha.authoring.links.occurrence.open")
                }
            }
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(Array(group.occurrences.enumerated()), id: \.element.id) { index, occurrence in
                            Button { send(.occurrence(index)) } label: {
                                PinkhaInspectorRow(title: positionLabel(index, total: group.occurrences.count),
                                    subtitles: occurrence.targetState == .available
                                        ? [] : [stateLabel(occurrence.targetState)],
                                    accessory: review.selectedOccurrenceIndex == index ? .selected : .none)
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel(rows[index].label)
                            .accessibilityValue(review.selectedOccurrenceIndex == index ? PinkhaHeartAuthoringStrings.sidebar("Selected", locale: locale) : "")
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
                .pinkhaSidebarRotor(text("Link occurrences"), items: rows,
                                    namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            }
        }
    }

    private func send(_ kind: Links.ActionKind) {
        if let action = review.action(kind) { perform(action) }
    }

    private func title(_ occurrence: Links.Occurrence) -> String {
        occurrence.title ?? PinkhaHeartAuthoringStrings.sidebar("Link", locale: locale)
    }

    private func groupLabel(_ group: Links.Group) -> String {
        let name = title(group.occurrences[0])
        let summary = text("\(name), \(countLabel(group.occurrences.count))")
        return group.targetObjectID.isEmpty ? text("\(summary), \(stateLabel(.empty))") : summary
    }

    private func countLabel(_ count: Int) -> String {
        text("\(count) link occurrences")
    }

    private func positionLabel(_ index: Int, total: Int) -> String {
        PinkhaHeartAuthoringStrings.sidebar("Occurrence \(index + 1) of \(total)", locale: locale)
    }

    private func occurrenceLabel(_ occurrence: Links.Occurrence) -> String {
        let name = title(occurrence)
        return text("\(name), \(stateLabel(occurrence.targetState))")
    }

    private func stateLabel(_ state: Links.TargetState) -> String {
        switch state {
        case .empty: return PinkhaHeartAuthoringStrings.sidebar("No target selected", locale: locale)
        case .unavailable: return PinkhaHeartAuthoringStrings.sidebar("Target details unavailable", locale: locale)
        case .available: return PinkhaHeartAuthoringStrings.sidebar("Target details available", locale: locale)
        case .archived: return PinkhaHeartAuthoringStrings.sidebar("Target is archived", locale: locale)
        case .deleted: return PinkhaHeartAuthoringStrings.sidebar("Target is deleted", locale: locale)
        }
    }

    private func text(_ key: String.LocalizationValue) -> String {
        PinkhaHeartAuthoringStrings.text(key, locale: locale)
    }
}
