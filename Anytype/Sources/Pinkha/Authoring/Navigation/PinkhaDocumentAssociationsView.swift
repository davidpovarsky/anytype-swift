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
    let loadLocations: () -> Void
    let cancelLocations: () -> Void
    let revealLocation: (String) -> Void
    let open: (TorahAssociationItem) -> Void
    @Environment(\.locale) private var locale
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace
    @State private var occurrenceReview = PinkhaDocumentSourceOccurrencePresentation()

    var body: some View {
        let projection = session.documentPropertyProjection
        let all = projection.sources + projection.topics + projection.words
        let context = occurrenceContext
        let observation = occurrenceReview.observation(current: context)
        let snapshot = occurrenceReview.snapshot(current: context)
        let locationRows = snapshot?.review.rows ?? []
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
                            Button(text("עצור", "Stop")) {
                                occurrenceReview.retire(); cancelLocations()
                            }
                        } else if supportsLocations {
                            Button(text("טען מיקומים", "Load locations")) {
                                occurrenceReview.retire(); loadLocations()
                            }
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
                    } else if locations.phase == .ready, locations.projection?.rows.isEmpty == true {
                        Text(text("לא נמצאו קישורים לבלוקים או לקטעים במסמך זה.",
                                  "No block or passage links were found in this document."))
                            .foregroundStyle(Color.Text.secondary).padding()
                    }
                    if let count = locations.projection?.foreignRecordCount, count > 0 {
                        Text(text("חלק מרשומות הקישורים אינן שייכות למסמך זה ואינן מוצגות.",
                                  "Some link records do not belong to this document and are not shown."))
                            .font(.caption).foregroundStyle(Color.Text.secondary).padding(.horizontal, 16)
                    }
                    if let snapshot {
                        occurrenceControls(snapshot, proxy: proxy)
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
                            .accessibilityHint(text("בחירת מופע לסקירה; חשיפה בעורך היא פעולה נפרדת",
                                                    "Select this occurrence for review; reveal is a separate action"))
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
            .pinkhaSidebarRotor(text("שיוכי המקורות במסמך", "Document source associations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            .onChange(of: ids) { _, current in
                if let id = keyboardFocusedID, !current.contains(where: { $0.utf8.elementsEqual(id.utf8) }) {
                    keyboardFocusedID = nil
                }
            }
            .onAppear { occurrenceReview.accept(observation, current: occurrenceContext) }
            .onChange(of: observation) { _, current in
                occurrenceReview.accept(current, current: occurrenceContext)
            }
            .onDisappear {
                occurrenceReview.retire(); keyboardFocusedID = nil; cancelLocations()
            }
        }
        .accessibilityIdentifier("pinkha.authoring.sidebar.sources")
    }

    private var occurrenceContext: PinkhaDocumentSourceOccurrencePresentation.Context {
        .init(owner: ObjectIdentifier(session),
              scope: try? .init(spaceID: session.spaceId, objectID: session.objectId),
              locations: locations, supported: supportsLocations, failure: locationFailure)
    }

    private func occurrenceControls(_ snapshot: PinkhaDocumentSourceOccurrencePresentation.Snapshot,
                                    proxy: ScrollViewProxy) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Picker(text("מופעי מקור", "Source occurrences"), selection: Binding(
                get: { snapshot.review.focusedSource },
                set: { source in
                    _ = occurrenceReview.focus(source, ticket: snapshot.ticket, current: occurrenceContext)
                }
            )) {
                Text(text("כל המופעים", "All occurrences"))
                    .tag(Optional<PinkhaDocumentSourceOccurrenceReview.SourceID>.none)
                ForEach(snapshot.review.groups) { group in
                    Text(TorahAssociationDisplayFormatter.label(for: group.item, locale: locale)
                        + " · " + title(group.id.kind) + " · " + group.id.providerID
                        + " · " + String(group.rows.count))
                        .tag(Optional(group.id))
                }
            }
            .pickerStyle(.menu)
            .accessibilityIdentifier("pinkha.authoring.sources.occurrenceGroup")
            Text(text("הסקירה כוללת גם מיקומים שאינם זמינים. קיבוץ לפי סוג, ספק ומקור; שדות המסמך למעלה אינם מסוננים.",
                      "Review includes unavailable locations. Groups use kind, provider and source; document properties above are unfiltered."))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            HStack {
                Button(text("הקודם", "Previous")) {
                    moveOccurrence(.previous, snapshot: snapshot, proxy: proxy)
                }
                .disabled(!snapshot.review.canMove(.previous))
                .accessibilityIdentifier("pinkha.authoring.sources.previousOccurrence")
                Spacer()
                Text(snapshot.review.position.map {
                    text("מופע \($0.ordinal) מתוך \($0.count)", "Occurrence \($0.ordinal) of \($0.count)")
                } ?? text("בחר מופע לסקירה", "Select an occurrence"))
                    .font(.caption).accessibilityIdentifier("pinkha.authoring.sources.occurrencePosition")
                Spacer()
                Button(text("הבא", "Next")) {
                    moveOccurrence(.next, snapshot: snapshot, proxy: proxy)
                }
                .disabled(!snapshot.review.canMove(.next))
                .accessibilityIdentifier("pinkha.authoring.sources.nextOccurrence")
            }
            if let row = snapshot.review.selectedRow {
                locationLabel(row)
                    .accessibilityIdentifier("pinkha.authoring.sources.selectedOccurrence")
                Button(text("חשוף בלוק מקושר", "Reveal linked block")) {
                    if let id = occurrenceReview.takeReveal(ticket: snapshot.ticket, current: occurrenceContext) {
                        revealLocation(id)
                    }
                }
                .disabled(!row.canReveal)
                .accessibilityHint(text("העורך המקורי יאמת מחדש את הקישור; טווח טקסט אינו נבחר.",
                                        "The original editor revalidates the link; no text range is selected."))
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
                ? text("קטע מקושר", "Linked passage") : text("בלוק מקושר", "Linked block"))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            if !row.preview.isEmpty {
                Text(row.preview).font(.caption).lineLimit(3).foregroundStyle(Color.Text.secondary)
            }
            if let unavailable = row.unavailable {
                Text(unavailableMessage(unavailable)).font(.caption).foregroundStyle(Color.Text.secondary)
            } else {
                Text(text("ניתן לחשוף את הבלוק המקושר", "Linked block can be revealed")).font(.caption)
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
