import Foundation
import SwiftUI
import PinkhaKit

/// Original document properties and an explicitly loaded current-document
/// location list. Bodies render accepted data; only Load/Reveal invoke reads.
struct PinkhaDocumentAssociationsView: View {
    let session: TorahEditorSession
    let locations: PinkhaDocumentSourceLocations.LoadState
    let locationFailure: String?
    let supportsLocations: Bool
    var sectionSourcesContext: (@MainActor () -> PinkhaDocumentSectionSourcePresentation.Context?)? = nil
    let loadLocations: () -> Void
    let cancelLocations: () -> Void
    let revealLocation: (String) -> Void
    let open: (TorahAssociationItem) -> Void
    @Environment(\.locale) private var locale
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace
    @State private var occurrenceReview = PinkhaDocumentSourceOccurrencePresentation()
    @State private var sectionSourceReview = PinkhaDocumentSectionSourcePresentation()

    var body: some View {
        let projection = session.documentPropertyProjection
        let all = projection.sources + projection.topics + projection.words
        let context = occurrenceContext
        let observation = occurrenceReview.observation(current: context)
        let snapshot = occurrenceReview.snapshot(current: context)
        let locationRows = snapshot?.review.rows ?? []
        let sectionContext = currentSectionSourceContext
        let sectionObservation = sectionSourceReview.observation(current: sectionContext)
        let sectionSnapshot = sectionSourceReview.snapshot(current: sectionContext)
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
                        Text(text("No document associations"))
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
                                    .accessibilityHint(text("Open the association in the sources panel"))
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
                        Text(text("Linked locations"))
                            .font(.headline).accessibilityAddTraits(.isHeader)
                        Spacer()
                        if locations.phase == .loading {
                            ProgressView()
                            Button(text("Stop")) {
                                sectionSourceReview.retire(); occurrenceReview.retire(); cancelLocations()
                            }
                        } else if supportsLocations {
                            Button(text("Load locations")) {
                                sectionSourceReview.retire(); occurrenceReview.retire(); loadLocations()
                            }
                                .accessibilityIdentifier("pinkha.authoring.sources.loadLocations")
                        }
                    }
                    .foregroundStyle(Color.Text.primary)
                    .padding(.horizontal, 16).padding(.top, 16).padding(.bottom, 8)
                    if !supportsLocations {
                        Text(text("Linked locations are unavailable for this document's editor."))
                            .foregroundStyle(Color.Text.secondary).padding()
                    } else if let locationFailure {
                        Text(locationFailure).foregroundStyle(Color.Text.secondary).padding()
                    } else if locations.phase == .ready, locations.projection?.rows.isEmpty == true {
                        Text(text("No block or passage links were found in this document."))
                            .foregroundStyle(Color.Text.secondary).padding()
                    }
                    if let count = locations.projection?.foreignRecordCount, count > 0 {
                        Text(text("Links from other documents are hidden."))
                            .font(.caption).foregroundStyle(Color.Text.secondary).padding(.horizontal, 16)
                    }
                    if let sectionSnapshot {
                        sectionSourceControls(sectionSnapshot, proxy: proxy)
                    }
                    if let snapshot {
                        occurrenceControls(snapshot, proxy: proxy)
                            .id("pinkha.authoring.sources.originalOccurrenceReview")
                        ForEach(locationRows) { row in
                            let selected = snapshot.review.selectedRowID?.utf8.elementsEqual(row.id.utf8) == true
                            Button {
                                _ = occurrenceReview.select(row.id, ticket: snapshot.ticket, current: occurrenceContext)
                            } label: {
                                HStack(alignment: .top, spacing: 0) {
                                    locationLabel(row)
                                    if selected {
                                        Image(systemName: "checkmark.circle.fill")
                                            .padding(.trailing, 16).padding(.top, 12)
                                            .accessibilityHidden(true)
                                    }
                                }
                            }
                            .buttonStyle(.plain)
                            .accessibilityElement(children: .combine)
                            .accessibilityAddTraits(selected ? [.isSelected] : [])
                            .accessibilityHint(text("Select this occurrence for review; reveal is a separate action"))
                            .accessibilityIdentifier("pinkha.authoring.sourceLocation.\(row.id)")
                            .pinkhaSidebarKeyboardRow(id: locationID(row), orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: locationID(row), in: rotorNamespace)
                            .id(locationID(row))
                        }
                    }
                }
            }
            .pinkhaSidebarRotor(text("Document source associations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            .onChange(of: ids) { _, current in
                if let id = keyboardFocusedID, !current.contains(where: { $0.utf8.elementsEqual(id.utf8) }) {
                    keyboardFocusedID = nil
                }
            }
            .onAppear {
                occurrenceReview.accept(observation, current: occurrenceContext)
                sectionSourceReview.accept(sectionObservation, current: currentSectionSourceContext)
            }
            .onChange(of: observation) { _, current in
                occurrenceReview.accept(current, current: occurrenceContext)
            }
            .onChange(of: sectionObservation) { _, current in
                sectionSourceReview.accept(current, current: currentSectionSourceContext)
            }
            .onDisappear {
                sectionSourceReview.retire(); occurrenceReview.retire(); keyboardFocusedID = nil; cancelLocations()
            }
        }
        .accessibilityIdentifier("pinkha.authoring.sidebar.sources")
    }


    @ViewBuilder
    private func sectionSourceControls(_ snapshot: PinkhaDocumentSectionSourcePresentation.Snapshot,
                                       proxy: ScrollViewProxy) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(text("Sources by chapter"))
                .font(.headline).accessibilityAddTraits(.isHeader)
            Picker(text("Chapter"), selection: Binding(
                get: { snapshot.selectedSectionID },
                set: { id in
                    _ = sectionSourceReview.focus(id, ticket: snapshot.ticket, current: currentSectionSourceContext)
                }
            )) {
                Text(text("Choose a chapter"))
                    .tag(Optional<PinkhaDocumentSectionSourceReview.SectionID>.none)
                ForEach(snapshot.review.sections) { section in
                    let heading = sectionSourceTitle(section)
                    Text(text("\(heading) · \(section.occurrences.count)"))
                        .tag(Optional(section.id))
                }
            }
            .pickerStyle(.menu)
            .accessibilityIdentifier("pinkha.authoring.sources.chapterPicker")
            if snapshot.review.unassignedCount > 0 {
                Text(text("\(snapshot.review.unassignedCount) occurrences without a verified chapter"))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
            }
            if let section = snapshot.selectedSection {
                if !section.breadcrumbs.isEmpty {
                    Text(section.breadcrumbs.map(\.heading.title).joined(separator: " › "))
                        .font(.subheadline).fixedSize(horizontal: false, vertical: true)
                }
                let sources = text("\(section.groups.count) sources")
                let occurrences = text("\(section.occurrences.count) occurrences")
                Text(text("\(sources) · \(occurrences)"))
                    .font(.caption)
                    .accessibilityIdentifier("pinkha.authoring.sources.chapterCounts")
                if section.occurrences.isEmpty {
                    Text(text("No verified occurrences in this chapter."))
                        .foregroundStyle(Color.Text.secondary)
                }
                ForEach(section.groups) { group in
                    Text(groupLabel(for: group.item, kind: group.id.kind,
                                    providerID: group.id.providerID, count: group.occurrences.count))
                        .font(.subheadline).accessibilityAddTraits(.isHeader)
                    ForEach(group.occurrences) { occurrence in
                        Button {
                            if sectionSourceReview.transferOccurrence(occurrence.id,
                                ticket: snapshot.ticket, current: currentSectionSourceContext,
                                to: &occurrenceReview) {
                                keyboardFocusedID = locationID(occurrence.row)
                                proxy.scrollTo("pinkha.authoring.sources.originalOccurrenceReview", anchor: .top)
                            }
                        } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                locationLabel(occurrence.row)
                                if occurrence.crossesBoundary {
                                    Text(text("Passage crosses chapters."))
                                        .font(.caption).foregroundStyle(Color.Text.secondary)
                                }
                                Label(text("Review occurrence"),
                                      systemImage: "list.bullet.rectangle")
                                    .font(.caption)
                            }
                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                        }
                        .buttonStyle(.plain)
                        .accessibilityElement(children: .combine)
                        .accessibilityHint(text("Select in the existing review only; reveal in the editor is a separate action."))
                        .accessibilityIdentifier("pinkha.authoring.sources.chapterOccurrence.\(occurrence.id)")
                    }
                }
                let returnAction = PinkhaDocumentSectionSourcePresentation.ReturnToWholeDocumentAction(
                    ticket: snapshot.ticket)
                Button(text("Review whole document")) {
                    returnAction.perform(on: $sectionSourceReview, current: currentSectionSourceContext) {
                        proxy.scrollTo("pinkha.authoring.sources.originalOccurrenceReview", anchor: .top)
                    }
                }
                .accessibilityIdentifier("pinkha.authoring.sources.clearChapter")
            }
        }
        .padding(.horizontal, 16).padding(.vertical, 10)
        .accessibilityIdentifier("pinkha.authoring.sources.chapterReview")
    }

    private func sectionSourceTitle(_ section: PinkhaDocumentSectionSourceReview.Section) -> String {
        if section.isUnassigned { return text("Unassigned location") }
        if let heading = section.heading { return heading.heading.title }
        return text("Before the first heading / no headings")
    }

    private var currentSectionSourceContext: PinkhaDocumentSectionSourcePresentation.Context? {
        guard let current = sectionSourcesContext?(), current.occurrences == occurrenceContext else { return nil }
        return current
    }

    private var occurrenceContext: PinkhaDocumentSourceOccurrencePresentation.Context {
        .init(owner: ObjectIdentifier(session),
              scope: try? .init(spaceID: session.spaceId, objectID: session.objectId),
              locations: locations, supported: supportsLocations, failure: locationFailure)
    }

    private func occurrenceControls(_ snapshot: PinkhaDocumentSourceOccurrencePresentation.Snapshot,
                                    proxy: ScrollViewProxy) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Picker(text("Source occurrences"), selection: Binding(
                get: { snapshot.review.focusedSource },
                set: { source in
                    _ = occurrenceReview.focus(source, ticket: snapshot.ticket, current: occurrenceContext)
                }
            )) {
                Text(text("All occurrences"))
                    .tag(Optional<PinkhaDocumentSourceOccurrenceReview.SourceID>.none)
                ForEach(snapshot.review.groups) { group in
                    Text(groupLabel(for: group.item, kind: group.id.kind,
                                    providerID: group.id.providerID, count: group.rows.count))
                        .tag(Optional(group.id))
                }
            }
            .pickerStyle(.menu)
            .accessibilityIdentifier("pinkha.authoring.sources.occurrenceGroup")
            HStack {
                Button(PinkhaHeartAuthoringStrings.sidebar("Previous", locale: locale)) {
                    moveOccurrence(.previous, snapshot: snapshot, proxy: proxy)
                }
                .disabled(!snapshot.review.canMove(.previous))
                .accessibilityIdentifier("pinkha.authoring.sources.previousOccurrence")
                Spacer()
                Text(snapshot.review.position.map {
                    PinkhaHeartAuthoringStrings.sidebar("Occurrence \($0.ordinal) of \($0.count)", locale: locale)
                } ?? text("Select an occurrence"))
                    .font(.caption).accessibilityIdentifier("pinkha.authoring.sources.occurrencePosition")
                Spacer()
                Button(PinkhaHeartAuthoringStrings.sidebar("Next", locale: locale)) {
                    moveOccurrence(.next, snapshot: snapshot, proxy: proxy)
                }
                .disabled(!snapshot.review.canMove(.next))
                .accessibilityIdentifier("pinkha.authoring.sources.nextOccurrence")
            }
            if let row = snapshot.review.selectedRow {
                locationLabel(row)
                    .accessibilityIdentifier("pinkha.authoring.sources.selectedOccurrence")
                Button(text("Reveal linked block")) {
                    if let id = occurrenceReview.takeReveal(ticket: snapshot.ticket, current: occurrenceContext) {
                        revealLocation(id)
                    }
                }
                .disabled(!row.canReveal)
                .accessibilityHint(text("The original editor revalidates the link; no text range is selected."))
                .accessibilityIdentifier("pinkha.authoring.sources.revealSelectedOccurrence")
            }
        }
        .padding(.horizontal, 16).padding(.vertical, 10)
    }

    private func moveOccurrence(_ direction: PinkhaDocumentSourceOccurrenceReview.Direction,
                                snapshot: PinkhaDocumentSourceOccurrencePresentation.Snapshot,
                                proxy: ScrollViewProxy) {
        guard occurrenceReview.move(direction, ticket: snapshot.ticket, current: occurrenceContext),
              let row = occurrenceReview.snapshot(current: occurrenceContext)?.review.selectedRow else { return }
        keyboardFocusedID = locationID(row)
        proxy.scrollTo(locationID(row), anchor: .center)
    }

    private func locationID(_ row: PinkhaDocumentSourceLocations.Row) -> String { "location:" + row.id }

    private func locationLabel(_ row: PinkhaDocumentSourceLocations.Row) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(TorahAssociationDisplayFormatter.label(for: row.record.item, locale: locale))
                .foregroundStyle(Color.Text.primary)
            Text(TorahSemanticAnchorAssociation.hasReservedMetadata(row.record.item)
                ? text("Linked passage") : text("Linked block"))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            if !row.preview.isEmpty {
                Text(row.preview).font(.caption).lineLimit(3).foregroundStyle(Color.Text.secondary)
            }
            if let unavailable = row.unavailable {
                Text(unavailableMessage(unavailable)).font(.caption).foregroundStyle(Color.Text.secondary)
            } else {
                Text(text("Block available in editor")).font(.caption)
            }
        }
        .multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
        .padding(.horizontal, 16).padding(.vertical, 8).contentShape(Rectangle())
    }

    private func unavailableMessage(_ reason: PinkhaDocumentSourceLocations.Unavailable) -> String {
        switch reason {
        case .duplicateIdentity:
            text("The link identity is ambiguous.")
        case .invalidAnchor:
            text("The passage anchor could not be verified.")
        case .missingBlock:
            text("The linked block is absent from the current document.")
        case .missingAnchor:
            text("The linked passage was not found in the current text.")
        case .ambiguousAnchor:
            text("The passage has ambiguous current locations.")
        case .rootBlock:
            text("This link addresses the whole document, without a revealable block.")
        }
    }

    private func groupLabel(for item: TorahAssociationItem, kind: TorahAssociationKind,
                            providerID: String, count: Int) -> String {
        let label = TorahAssociationDisplayFormatter.label(for: item, locale: locale)
        return text("\(label) · \(title(kind)) · \(providerID) · \(count)")
    }

    private func title(_ kind: TorahAssociationKind) -> String {
        switch kind {
        case .ref: PinkhaHeartAuthoringStrings.sidebar("Sources", locale: locale)
        case .topic: text("Topics")
        case .word: text("Words")
        }
    }

    private func icon(_ kind: TorahAssociationKind) -> String {
        switch kind {
        case .ref: "book"
        case .topic: "tag"
        case .word: "character.book.closed"
        }
    }

    private func text(_ key: String.LocalizationValue) -> String {
        PinkhaHeartAuthoringStrings.text(key, locale: locale)
    }
}

/// The value state actually used by the Sources view. Its owner identity is the
/// current TorahEditorSession object's UI lifetime, never an editor permission.
struct PinkhaDocumentSourceOccurrencePresentation: Sendable {
    typealias Locations = PinkhaDocumentSourceLocations
    typealias Review = PinkhaDocumentSourceOccurrenceReview

    struct Context: Sendable, Equatable {
        let owner: ObjectIdentifier
        let scope: Locations.Scope?
        let locations: Locations.LoadState
        let supported: Bool
        let failure: String?

        var accepted: Locations.Projection? {
            guard supported, failure == nil, locations.phase == .ready,
                  let scope, let projection = locations.projection,
                  projection.input.scope == scope else { return nil }
            return projection
        }

        static func == (lhs: Self, rhs: Self) -> Bool {
            guard lhs.owner == rhs.owner, lhs.scope == rhs.scope,
                  lhs.supported == rhs.supported, lhs.locations.phase == rhs.locations.phase else { return false }
            switch (lhs.failure, rhs.failure) {
            case (nil, nil): break
            case (.some(let left), .some(let right)):
                guard left.utf8.elementsEqual(right.utf8) else { return false }
            default: return false
            }
            switch (lhs.locations.projection, rhs.locations.projection) {
            case (nil, nil): return true
            case (.some(let left), .some(let right)): return left.input.matches(right.input)
            default: return false
            }
        }
    }

    /// Includes a local explicit-retirement epoch so identical ready input after
    /// a coalesced Load still changes the ACTUAL View observation key.
    struct Observation: Sendable, Equatable {
        fileprivate let epoch: UUID
        let context: Context
    }

    struct Ticket: Sendable, Equatable {
        fileprivate let generation: UUID
        fileprivate let revision: UUID
    }

    struct Snapshot: Sendable {
        let review: Review
        let ticket: Ticket
    }

    private var owner: ObjectIdentifier?
    private var generation = UUID()
    private var observationEpoch = UUID()
    private var review: Review?

    func observation(current context: Context) -> Observation {
        Observation(epoch: observationEpoch, context: context)
    }

    /// The real onAppear/onChange boundary checks its captured key against the
    /// current complete context. An old observer cannot revive failure or a
    /// replaced input. This epoch is local UI state, never native authority.
    mutating func accept(_ observed: Observation, current: Context) {
        guard observed.epoch == observationEpoch, observed.context == current else { return }
        accept(current)
    }

    /// Reuses indexes when the complete original input is unchanged.
    /// A cancelled observer must not retire a newer presentation.
    mutating func accept(_ context: Context) {
        guard !Task.isCancelled else { return }
        guard let accepted = context.accepted else { clearAcceptedReview(); return }
        if owner == context.owner, let review, review.projection.input.matches(accepted.input) { return }
        do {
            let next = try Review(projection: accepted)
            owner = context.owner; generation = UUID(); review = next
        } catch {
            clearAcceptedReview()
        }
    }

    /// The body does one whole-input check before rendering cached rows/groups.
    /// An onChange callback may not have run yet; stale text stays hidden.
    func snapshot(current context: Context) -> Snapshot? {
        guard !Task.isCancelled, owner == context.owner, let review,
              let accepted = context.accepted, review.projection.input.matches(accepted.input) else { return nil }
        return Snapshot(review: review, ticket: Ticket(generation: generation, revision: review.revision))
    }

    @discardableResult
    mutating func focus(_ source: Review.SourceID?, ticket: Ticket, current: Context) -> Bool {
        guard matches(ticket, current: current), var next = review else { return false }
        do { try next.focus(source); review = next; return true }
        catch { return false }
    }

    @discardableResult
    mutating func select(_ rowID: String, ticket: Ticket, current: Context) -> Bool {
        guard matches(ticket, current: current), var next = review else { return false }
        do { try next.select(rowID: rowID); review = next; return true }
        catch { return false }
    }

    @discardableResult
    mutating func move(_ direction: Review.Direction, ticket: Ticket, current: Context) -> Bool {
        guard matches(ticket, current: current), var next = review else { return false }
        do {
            let moved = try next.move(direction)
            review = next
            return moved
        } catch { return false }
    }

    /// The caller immediately invokes the original synchronous reveal callback.
    /// The ticket is consumed first; a Void callback is not a success receipt.
    mutating func takeReveal(ticket: Ticket, current: Context) -> String? {
        guard matches(ticket, current: current), var next = review,
              let accepted = current.accepted else { return nil }
        do {
            let id = try next.takeRevealRowID(revision: ticket.revision, current: accepted.input)
            review = next
            return id
        } catch { return nil }
    }

    /// Called synchronously before Load/Stop and on the actual disappearance.
    /// Only explicit retirement advances the observed epoch.
    mutating func retire() {
        observationEpoch = UUID()
        clearAcceptedReview()
    }

    /// Acceptance never changes its observation key, including idle/failure.
    /// Otherwise accepting an invalid phase could recursively trigger onChange.
    private mutating func clearAcceptedReview() {
        owner = nil; review = nil; generation = UUID()
    }

    private func matches(_ ticket: Ticket, current: Context) -> Bool {
        guard let snapshot = snapshot(current: current) else { return false }
        return ticket == snapshot.ticket
    }
}


/// Actual chapter-review state used by the Sources view. Every action obtains
/// its current context from the live original Sidebar, never a captured array.
struct PinkhaDocumentSectionSourcePresentation: Sendable {
    typealias Review = PinkhaDocumentSectionSourceReview
    typealias Occurrences = PinkhaDocumentSourceOccurrencePresentation

    struct Context: Sendable, Equatable {
        let owner: ObjectIdentifier
        let visit: UUID
        let contentVisit: UUID
        let occurrences: Occurrences.Context
        let input: Review.Input

        var accepted: Bool {
            guard let projection = occurrences.accepted else { return false }
            return input.projection.input.matches(projection.input)
        }

        static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.owner == rhs.owner && lhs.visit == rhs.visit && lhs.contentVisit == rhs.contentVisit
                && lhs.occurrences == rhs.occurrences && lhs.input.matches(rhs.input)
        }
    }

    struct Observation: Sendable, Equatable {
        fileprivate let epoch: UUID
        let context: Context?
    }

    struct Ticket: Sendable, Equatable {
        fileprivate let generation: UUID
        fileprivate let revision: UUID
    }

    struct Snapshot: Sendable {
        let review: Review
        let selectedSectionID: Review.SectionID?
        let ticket: Ticket
        var selectedSection: Review.Section? {
            selectedSectionID.flatMap { review.section($0) }
        }
    }

    /// The Button captures this rendered ticket, while its Binding and context
    /// are read at invocation. Commit the consumed value before the effect so
    /// a callback can neither replay the action nor observe the old chapter.
    struct ReturnToWholeDocumentAction: Sendable {
        let ticket: Ticket

        @MainActor
        @discardableResult
        func perform(on presentation: Binding<PinkhaDocumentSectionSourcePresentation>,
                     current: Context?, scroll: () -> Void) -> Bool {
            var next = presentation.wrappedValue
            guard let snapshot = next.snapshot(current: current),
                  snapshot.ticket == ticket, snapshot.selectedSectionID != nil,
                  next.focus(nil, ticket: ticket, current: current) else { return false }
            presentation.wrappedValue = next
            scroll()
            return true
        }
    }

    private var context: Context?
    private var review: Review?
    private var selectedSectionID: Review.SectionID?
    private var generation = UUID()
    private var revision = UUID()
    private var observationEpoch = UUID()

    func observation(current: Context?) -> Observation {
        Observation(epoch: observationEpoch, context: current)
    }

    mutating func accept(_ observed: Observation, current: Context?) {
        guard !Task.isCancelled, observed.epoch == observationEpoch,
              observed.context == current else { return }
        guard let current, current.accepted else { clear(); return }
        if context == current, review != nil { return }
        do {
            let next = try Review(input: current.input)
            clear(); context = current; review = next
        } catch { clear() }
    }

    func snapshot(current: Context?) -> Snapshot? {
        guard !Task.isCancelled, let current, current.accepted,
              context == current, let review else { return nil }
        return Snapshot(review: review, selectedSectionID: selectedSectionID,
            ticket: Ticket(generation: generation, revision: revision))
    }

    @discardableResult
    mutating func focus(_ id: Review.SectionID?, ticket: Ticket, current: Context?) -> Bool {
        guard let snapshot = snapshot(current: current), snapshot.ticket == ticket else { return false }
        if let id, snapshot.review.section(id) == nil { return false }
        if selectedSectionID != id { selectedSectionID = id; revision = UUID() }
        return true
    }

    /// Both value states are prepared before changing the live states. A fresh
    /// full context and captured ticket are mandatory. The local action is
    /// consumed before the View scrolls; no native callback is invoked here.
    @discardableResult
    mutating func transferOccurrence(_ rowID: String, ticket: Ticket, current: Context?,
                                    to occurrences: inout Occurrences) -> Bool {
        guard let current, let snapshot = snapshot(current: current),
              snapshot.ticket == ticket, let sectionID = selectedSectionID else { return false }
        do {
            let id = try snapshot.review.originalRowID(rowID, in: sectionID, current: current.input)
            var next = occurrences
            guard let before = next.snapshot(current: current.occurrences),
                  next.focus(nil, ticket: before.ticket, current: current.occurrences),
                  let focused = next.snapshot(current: current.occurrences),
                  next.select(id, ticket: focused.ticket, current: current.occurrences) else { return false }
            revision = UUID()
            occurrences = next
            return true
        } catch { return false }
    }

    mutating func retire() {
        observationEpoch = UUID()
        clear()
    }

    private mutating func clear() {
        context = nil; review = nil; selectedSectionID = nil
        generation = UUID(); revision = UUID()
    }
}
