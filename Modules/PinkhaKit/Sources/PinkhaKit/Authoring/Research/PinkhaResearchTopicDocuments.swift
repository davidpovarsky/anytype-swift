import Foundation
import TorahInspectorCore

/// A read-only union of separately authorized original related-document reads.
/// The existing collected group is a presentation filter, not a canonical topic
/// or a new index. Each capture retains its own query result and provenance.
public struct PinkhaResearchTopicDocuments: Sendable {
    public enum Failure: Error, Equatable, Sendable {
        case emptyGroup
        case ambiguousCapture
        case changedGroup
        case changedSources
        case invalidReturnedRecord
        case changedRelationship
    }

    public struct Input: Equatable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let group: String
        public let sourceSnapshotID: UUID
        public let sources: [PinkhaCollectedSource]
        private let payloads: [Data]
        private let selections: [UUID: TorahInspectorSelection]
        private let sourceIndices: [UUID: Int]

        public init(sources: [PinkhaCollectedSource], group: String,
                    spaceID: String, objectID: String, sourceSnapshotID: UUID) throws {
            guard !spaceID.isEmpty, !objectID.isEmpty else { throw PinkhaResearchError.invalidScope }
            let selected = PinkhaResearchBoardProjection.sources(inTopic: group, from: sources)
            guard !selected.isEmpty else { throw Failure.emptyGroup }
            guard Set(selected.map(\.id)).count == selected.count else { throw Failure.ambiguousCapture }
            var selections: [UUID: TorahInspectorSelection] = [:]
            for source in selected {
                let selection = try TorahAssociationInspectorSelection.resolve(source.association)
                guard !selection.providerID.isEmpty, !selection.relationshipRef.isEmpty else {
                    throw PinkhaResearchError.invalidSource
                }
                selections[source.id] = selection
            }
            self.spaceID = spaceID
            self.objectID = objectID
            self.group = group
            self.sourceSnapshotID = sourceSnapshotID
            self.sources = selected
            payloads = try selected.map(Self.payload)
            self.selections = selections
            sourceIndices = Dictionary(uniqueKeysWithValues: selected.enumerated().map { ($0.element.id, $0.offset) })
        }

        public func source(for sourceID: UUID) -> PinkhaCollectedSource? {
            sourceIndices[sourceID].map { sources[$0] }
        }

        public func selection(for sourceID: UUID) throws -> TorahInspectorSelection {
            guard let value = selections[sourceID] else { throw Failure.changedSources }
            return value
        }

        public func validateScope(spaceID: String, objectID: String, group: String) throws {
            guard Self.exact(self.spaceID, spaceID), Self.exact(self.objectID, objectID) else {
                throw PinkhaResearchError.invalidScope
            }
            guard Self.exact(self.group, group) else { throw Failure.changedGroup }
        }

        /// Reuses the existing group-membership rule, then binds its complete,
        /// ordered captures. Added, removed, reordered or edited members retire
        /// this working set. Unrelated groups need not invalidate an action.
        public func validateSources(_ current: [PinkhaCollectedSource],
                                    spaceID: String, objectID: String, group: String) throws {
            try validateScope(spaceID: spaceID, objectID: objectID, group: group)
            let selected = PinkhaResearchBoardProjection.sources(inTopic: group, from: current)
            guard selected.count == sources.count else { throw Failure.changedSources }
            for (index, source) in selected.enumerated() {
                guard source.id == sources[index].id, try Self.payload(source) == payloads[index] else {
                    throw Failure.changedSources
                }
            }
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.sourceSnapshotID == rhs.sourceSnapshotID
                && Self.exact(lhs.spaceID, rhs.spaceID)
                && Self.exact(lhs.objectID, rhs.objectID)
                && Self.exact(lhs.group, rhs.group) && lhs.payloads == rhs.payloads
        }

        private static func payload(_ source: PinkhaCollectedSource) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(source)
        }

        private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    }

    public struct Target: Sendable {
        public let sourceID: UUID
        public let record: TorahRelatedDocument
    }

    public struct Document: Identifiable, Sendable {
        public let id: String
        public let spaceID: String
        public let objectID: String
        public let title: String
        public let targets: [Target]
    }

    public let id = UUID()
    public let input: Input
    public let snapshots: [UUID: TorahRelatedDocumentsSnapshot]
    public let documents: [Document]
    public var loadedSourceCount: Int { snapshots.count }

    /// A partial union is valid only for the snapshots actually supplied. It
    /// cannot promote their original coverage or make a corpus-completeness claim.
    public init(input: Input, snapshots: [UUID: TorahRelatedDocumentsSnapshot]) throws {
        for (sourceID, snapshot) in snapshots {
            try Self.validate(snapshot, input: input, sourceID: sourceID)
        }
        self.input = input
        self.snapshots = snapshots
        var grouped: [Data: [Target]] = [:]
        for source in input.sources {
            guard let snapshot = snapshots[source.id] else { continue }
            var seen = Set<RecordIdentity>()
            for record in snapshot.documents where seen.insert(RecordIdentity(record)).inserted {
                grouped[Data(record.objectID.utf8), default: []].append(
                    Target(sourceID: source.id, record: record))
            }
        }
        documents = grouped.values.compactMap { targets -> Document? in
            guard let first = targets.first?.record else { return nil }
            let id = Data(first.spaceID.utf8).base64EncodedString()
                + ":" + Data(first.objectID.utf8).base64EncodedString()
            return Document(id: id, spaceID: first.spaceID, objectID: first.objectID,
                            title: first.title, targets: targets)
        }.sorted {
            let order = $0.title.compare($1.title, options: [.caseInsensitive, .diacriticInsensitive, .numeric])
            if order != .orderedSame { return order == .orderedAscending }
            return $0.objectID.utf8.lexicographicallyPrecedes($1.objectID.utf8)
        }
    }

    /// Filters this accepted review for presentation without changing its read
    /// authority, coverage, captures or target records. Search tokens may match
    /// different original fields; every token must match an eligible link.
    /// A capture facet limits matching to that exact UUID, while each returned
    /// document keeps all of its original links, including other captures.
    public func filteredDocuments(matching query: String, sourceID: UUID? = nil,
                                  locale: Locale = .current) -> [Document] {
        if let sourceID, input.source(for: sourceID) == nil { return [] }
        let terms = query.split(whereSeparator: \.isWhitespace).map(String.init)
        if terms.isEmpty && sourceID == nil { return documents }
        return documents.filter { document in
            if let sourceID, !document.targets.contains(where: { $0.sourceID == sourceID }) {
                return false
            }
            return terms.allSatisfy { term in
                document.targets.contains { target in
                    if let sourceID, target.sourceID != sourceID { return false }
                    let record = target.record
                    return record.title.range(of: term, options: [.caseInsensitive, .diacriticInsensitive],
                                              locale: locale) != nil
                        || record.snippet?.range(of: term, options: [.caseInsensitive, .diacriticInsensitive],
                                                 locale: locale) != nil
                        || record.sourceReference.range(of: term, options: [.caseInsensitive, .diacriticInsensitive],
                                                        locale: locale) != nil
                }
            }
        }
    }

    public static func validate(_ snapshot: TorahRelatedDocumentsSnapshot,
                                input: Input, sourceID: UUID) throws {
        let reference = try input.selection(for: sourceID).relationshipRef
        for record in snapshot.documents {
            guard record.spaceID.utf8.elementsEqual(input.spaceID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            guard !record.id.isEmpty, !record.objectID.isEmpty,
                  record.sourceReference.utf8.elementsEqual(reference.utf8) else {
                throw Failure.invalidReturnedRecord
            }
        }
    }

    public func validatedTarget(_ expected: TorahRelatedDocument, sourceID: UUID) throws -> TorahRelatedDocument {
        guard let snapshot = snapshots[sourceID] else { throw Failure.changedRelationship }
        return try Self.validatedTarget(expected, in: snapshot, input: input, sourceID: sourceID)
    }

    /// Call again with a freshly authorized original result before opening.
    /// The full original record, not just its object or visible title, must match.
    public static func validatedTarget(_ expected: TorahRelatedDocument,
                                       in snapshot: TorahRelatedDocumentsSnapshot,
                                       input: Input, sourceID: UUID) throws -> TorahRelatedDocument {
        try validate(snapshot, input: input, sourceID: sourceID)
        let identity = RecordIdentity(expected)
        guard let target = snapshot.documents.first(where: { RecordIdentity($0) == identity }) else {
            throw Failure.changedRelationship
        }
        return target
    }

    /// All fourteen public DTO fields, including exact optional strings and Date
    /// bits. Only identical duplicates within one capture collapse; links from
    /// other captures/editions and distinct document/note/block targets survive.
    private struct RecordIdentity: Hashable {
        let strings: [Data?]
        let kind: TorahRelatedDocumentKind
        let updatedAtBits: UInt64?
        let canUnlink: Bool

        init(_ value: TorahRelatedDocument) {
            strings = [value.id, value.spaceID, value.objectID, value.title, value.snippet,
                       value.sourceReference, value.blockID, value.typeID, value.iconEmoji,
                       value.iconName, value.iconImageID].map { $0.map { Data($0.utf8) } }
            kind = value.kind
            updatedAtBits = value.updatedAt.map { $0.timeIntervalSinceReferenceDate.bitPattern }
            canUnlink = value.canUnlink
        }
    }
}

/// One original provider read at a time, in the captured group's original order.
/// This owns transient presentation only; the host supplies real authorization.
public struct PinkhaResearchTopicDocumentsLoadState {
    public enum Status: Equatable, Sendable { case waiting, loading, loaded, failed }

    public struct Request: Equatable, Sendable {
        public let sourceID: UUID
        fileprivate let id = UUID()
        fileprivate let generation: UUID
    }

    private struct Entry {
        var status = Status.waiting
        var snapshot: TorahRelatedDocumentsSnapshot?
        var error: Error?
    }

    public private(set) var input: PinkhaResearchTopicDocuments.Input?
    public private(set) var review: PinkhaResearchTopicDocuments?
    public private(set) var error: Error?
    private var entries: [UUID: Entry] = [:]
    private var generation = UUID()
    private var active: Request?

    public init() {}
    public var isLoading: Bool { active != nil }
    public var hasPendingReads: Bool {
        active != nil || entries.values.contains { $0.status == .waiting }
    }
    public var loadedSourceCount: Int { entries.values.filter { $0.status == .loaded }.count }
    public var failedSourceCount: Int { entries.values.filter { $0.status == .failed }.count }

    public func status(for sourceID: UUID) -> Status? { entries[sourceID]?.status }
    public func snapshot(for sourceID: UUID) -> TorahRelatedDocumentsSnapshot? { entries[sourceID]?.snapshot }
    public func failure(for sourceID: UUID) -> Error? { entries[sourceID]?.error }

    public mutating func begin(_ input: PinkhaResearchTopicDocuments.Input) {
        discard()
        self.input = input
        entries = Dictionary(uniqueKeysWithValues: input.sources.map { ($0.id, Entry()) })
    }

    public mutating func next() -> Request? {
        guard active == nil, let input,
              let source = input.sources.first(where: { entries[$0.id]?.status == .waiting }) else { return nil }
        let request = Request(sourceID: source.id, generation: generation)
        active = request
        entries[source.id]?.status = .loading
        review = nil
        return request
    }

    public func isCurrent(_ request: Request) -> Bool {
        active == request && request.generation == generation && entries[request.sourceID]?.status == .loading
    }

    @discardableResult
    public mutating func complete(_ snapshot: TorahRelatedDocumentsSnapshot, for request: Request) throws -> Bool {
        guard isCurrent(request), let input else { return false }
        do {
            try PinkhaResearchTopicDocuments.validate(snapshot, input: input, sourceID: request.sourceID)
            entries[request.sourceID] = Entry(status: .loaded, snapshot: snapshot, error: nil)
            active = nil
            try finishIfTerminal()
            return true
        } catch {
            _ = fail(error, for: request)
            throw error
        }
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: Request) -> Bool {
        guard isCurrent(request) else { return false }
        if failure is CancellationError {
            discard()
        } else if failure is TorahRelatedDocumentsAccessError {
            discard(error: failure)
        } else {
            entries[request.sourceID] = Entry(status: .failed, snapshot: nil, error: failure)
            active = nil
            do { try finishIfTerminal() }
            catch { discard(error: error) }
        }
        return true
    }

    /// Explicit retry of one failed capture. Already accepted source snapshots
    /// keep their original coverage; an old request token can never complete it.
    @discardableResult
    public mutating func retry(_ sourceID: UUID) -> Bool {
        guard input != nil, !hasPendingReads, entries[sourceID]?.status == .failed else { return false }
        entries[sourceID] = Entry()
        review = nil
        return true
    }

    /// Cancelling the batch retires all its transient results. A fresh explicit
    /// read is required; no suspended callback can restart it or open a target.
    public mutating func discard(error: Error? = nil) {
        generation = UUID()
        active = nil
        input = nil
        review = nil
        entries = [:]
        self.error = error
    }

    private mutating func finishIfTerminal() throws {
        guard !hasPendingReads, let input else { return }
        let snapshots = entries.compactMapValues(\.snapshot)
        review = try .init(input: input, snapshots: snapshots)
    }
}


/// Evidence for documents observed in several original canonical-source reads.
/// This is a presentation of the accepted union, never an index or a new read.
public struct PinkhaResearchTopicDocumentOverlap: Sendable {
    public enum Failure: Error, Equatable, Sendable {
        case insufficientSources
        case unknownSource
    }

    /// Swift String equality may normalize Unicode. The original query identity
    /// is the complete provider/reference byte pair, independently of editions.
    public struct SourceID: Hashable, Sendable {
        private let providerBytes: Data
        private let referenceBytes: Data

        fileprivate init(_ selection: TorahInspectorSelection) {
            providerBytes = Data(selection.providerID.utf8)
            referenceBytes = Data(selection.relationshipRef.utf8)
        }

        public var stableID: String {
            providerBytes.base64EncodedString() + ":" + referenceBytes.base64EncodedString()
        }
    }

    public struct Capture: Identifiable, Sendable {
        public let source: PinkhaCollectedSource
        public let ordinal: Int
        public var id: UUID { source.id }
    }

    public struct Source: Identifiable, Sendable {
        public let id: SourceID
        public let providerID: String
        public let reference: String
        public let captures: [Capture]
    }

    public enum ObservationState: Equatable, Sendable {
        case linked
        case returnedWithoutRecord
        case unavailable
    }

    public struct Observation: Identifiable, Sendable {
        public let capture: Capture
        public let snapshot: TorahRelatedDocumentsSnapshot?
        public let targets: [PinkhaResearchTopicDocuments.Target]
        public var id: UUID { capture.id }

        public var state: ObservationState {
            if !targets.isEmpty { return .linked }
            return snapshot == nil ? .unavailable : .returnedWithoutRecord
        }
    }

    public struct Evidence: Identifiable, Sendable {
        public let source: Source
        public let observations: [Observation]
        public var id: SourceID { source.id }
        public var hasObservedLink: Bool { observations.contains { $0.state == .linked } }
        public var hasUnavailableRead: Bool { observations.contains { $0.state == .unavailable } }
    }

    public struct Document: Identifiable, Sendable {
        /// Includes ALL original targets, also from unselected captures.
        public let original: PinkhaResearchTopicDocuments.Document
        public let evidence: [Evidence]
        public var id: String { original.id }
        public var observedSourceCount: Int { evidence.filter(\.hasObservedLink).count }
        public var isObservedForEverySelectedSource: Bool {
            !evidence.isEmpty && evidence.allSatisfy(\.hasObservedLink)
        }
        public var hasUnavailableRead: Bool { evidence.contains(where: \.hasUnavailableRead) }
    }

    public let review: PinkhaResearchTopicDocuments
    public let selectedSources: [Source]
    /// Only documents with at least one observed selected-source link are shown.
    /// Their order and complete original records are inherited from the union.
    public let documents: [Document]

    public static func sources(in input: PinkhaResearchTopicDocuments.Input) throws -> [Source] {
        var ordered: [Source] = []
        var indices: [SourceID: Int] = [:]
        for (offset, capture) in input.sources.enumerated() {
            let selection = try input.selection(for: capture.id)
            let id = SourceID(selection)
            let value = Capture(source: capture, ordinal: offset + 1)
            if let index = indices[id] {
                let previous = ordered[index]
                ordered[index] = Source(id: previous.id, providerID: previous.providerID,
                    reference: previous.reference, captures: previous.captures + [value])
            } else {
                indices[id] = ordered.count
                ordered.append(Source(id: id, providerID: selection.providerID,
                    reference: selection.relationshipRef, captures: [value]))
            }
        }
        return ordered
    }

    public init(review: PinkhaResearchTopicDocuments, selectedSourceIDs: Set<SourceID>) throws {
        let sources = try Self.sources(in: review.input)
        guard selectedSourceIDs.isSubset(of: Set(sources.map(\.id))) else {
            throw Failure.unknownSource
        }
        guard selectedSourceIDs.count >= 2 else { throw Failure.insufficientSources }
        self.review = review
        let chosen = sources.filter { selectedSourceIDs.contains($0.id) }
        selectedSources = chosen
        documents = review.documents.compactMap { document in
            let evidence = chosen.map { source in
                Evidence(source: source, observations: source.captures.map { capture in
                    Observation(capture: capture, snapshot: review.snapshots[capture.id],
                        targets: document.targets.filter { $0.sourceID == capture.id })
                })
            }
            guard evidence.contains(where: \.hasObservedLink) else { return nil }
            return Document(original: document, evidence: evidence)
        }
    }

    /// Reuses the original title/passage/reference and exact-capture search.
    /// A visible row still carries the full review and every original target.
    public func filteredDocuments(matching query: String, sourceID: UUID? = nil,
                                  locale: Locale = .current) -> [Document] {
        let visible = Set(review.filteredDocuments(matching: query, sourceID: sourceID,
                                                    locale: locale).map(\.id))
        return documents.filter { visible.contains($0.id) }
    }
}


/// One saved capture opened from an already accepted document review. This owns
/// presentation identity only. The caller still performs the original native
/// capture read and the complete original group validation.
public struct PinkhaResearchTopicDocumentCaptureReview {
    public struct Origin: Sendable {
        public let id = UUID()
        public let review: PinkhaResearchTopicDocuments
        public let source: PinkhaCollectedSource
        public let captureInput: PinkhaCollectedSourceReview.Input

        public init(review: PinkhaResearchTopicDocuments, sourceID: UUID) throws {
            guard let source = review.input.source(for: sourceID) else {
                throw PinkhaResearchError.missingItem
            }
            self.review = review
            self.source = source
            captureInput = try .init(source: source, spaceID: review.input.spaceID,
                objectID: review.input.objectID, sourceSnapshotID: review.input.sourceSnapshotID)
        }

        /// A new union with identical visible rows is still another review.
        /// Keep the complete ordered input, including every hidden capture.
        public func validate(_ current: PinkhaResearchTopicDocuments) throws {
            guard current.id == review.id, current.input == review.input else {
                throw PinkhaResearchError.writeConflict
            }
            _ = try captureInput.source(in: current.input.sources,
                spaceID: current.input.spaceID, objectID: current.input.objectID)
        }

        public func validate(_ current: PinkhaCollectedSourceReview) throws {
            guard current.input == captureInput else { throw PinkhaResearchError.writeConflict }
        }
    }

    public struct Child: Identifiable, Sendable {
        public let id: UUID
        public let originID: UUID
        public let rendererID: UUID
        public let source: PinkhaCollectedSource
        public let input: PinkhaCollectedSourceReview.Input

        fileprivate init(origin: Origin, source: PinkhaCollectedSource,
                         id: UUID = UUID(), rendererID: UUID = UUID()) {
            self.id = id
            originID = origin.id
            self.rendererID = rendererID
            self.source = source
            input = origin.captureInput
        }
    }

    public struct Request: Equatable, Sendable {
        public enum Action: Equatable, Sendable { case enterCapture, returnToDocuments }
        public let id = UUID()
        public let action: Action
        fileprivate let originID: UUID
    }

    public let origin: Origin
    public private(set) var child: Child?
    public private(set) var parentIsVisible: Bool
    public private(set) var hasActuallyDismissed = false
    public private(set) var isConsumed = false
    public private(set) var isRetired = false
    public private(set) var error: Error?
    private var childIsPresented = false
    private var active: Request?

    public init(review: PinkhaResearchTopicDocuments, sourceID: UUID,
                parentIsVisible: Bool) throws {
        origin = try Origin(review: review, sourceID: sourceID)
        self.parentIsVisible = parentIsVisible
    }

    public var isLoading: Bool { active != nil }
    public var presentedChild: Child? {
        !isConsumed && !isRetired && childIsPresented ? child : nil
    }
    public var holdsChildLifetime: Bool {
        !isConsumed && !isRetired && child != nil && !hasActuallyDismissed
    }
    public var canRetry: Bool {
        !isConsumed && !isRetired && parentIsVisible && active == nil && error != nil
            && (child == nil || hasActuallyDismissed)
    }

    public func isCurrent(_ request: Request) -> Bool {
        !isConsumed && !isRetired && parentIsVisible
            && active == request && request.originID == origin.id
    }

    public func isCurrent(childID: UUID, rendererID: UUID) -> Bool {
        !isConsumed && !isRetired && childIsPresented && !hasActuallyDismissed
            && child?.id == childID && child?.rendererID == rendererID
    }

    public mutating func beginEntry(explicitRetry: Bool = false) -> Request? {
        guard !isConsumed, !isRetired, parentIsVisible, active == nil, child == nil,
              error == nil || explicitRetry else { return nil }
        let request = Request(action: .enterCapture, originID: origin.id)
        active = request
        error = nil
        return request
    }

    @discardableResult
    public mutating func completeEntry(_ request: Request,
                                      current: PinkhaResearchTopicDocuments,
                                      capture: PinkhaCollectedSourceReview) throws -> Bool {
        guard isCurrent(request), request.action == .enterCapture else { return false }
        try origin.validate(current)
        try origin.validate(capture)
        child = Child(origin: origin, source: capture.source)
        childIsPresented = true
        active = nil
        error = nil
        return true
    }

    /// Hiding or the renderer's retire hook is a request, not a dismissal receipt.
    @discardableResult
    public mutating func hide(_ childID: UUID) -> Bool {
        guard !isConsumed, !isRetired, child?.id == childID,
              !hasActuallyDismissed, childIsPresented else { return false }
        childIsPresented = false
        return true
    }

    @discardableResult
    public mutating func didDismiss(_ childID: UUID) -> Bool {
        guard !isConsumed, !isRetired, child?.id == childID,
              !hasActuallyDismissed else { return false }
        childIsPresented = false
        hasActuallyDismissed = true
        return true
    }

    public mutating func parentDidAppear() { parentIsVisible = true }

    /// Only the lifetime of this actual child can cover the parent. Losing the
    /// parent while admitting or restoring retires that pending operation.
    public mutating func parentDidDisappear() {
        parentIsVisible = false
        if !holdsChildLifetime { retire() }
    }

    public mutating func beginReturn(explicitRetry: Bool = false) -> Request? {
        guard !isConsumed, !isRetired, parentIsVisible, hasActuallyDismissed,
              child != nil, active == nil, error == nil || explicitRetry else { return nil }
        let request = Request(action: .returnToDocuments, originID: origin.id)
        active = request
        error = nil
        return request
    }

    /// The caller invokes this only after the original complete group read
    /// returned successfully. Its Void result is not a new provider snapshot.
    public mutating func completeReturn(_ request: Request,
                                       current: PinkhaResearchTopicDocuments) throws -> Origin? {
        guard isCurrent(request), request.action == .returnToDocuments else { return nil }
        try origin.validate(current)
        isConsumed = true
        active = nil
        childIsPresented = false
        error = nil
        return origin
    }

    /// Explicit renderer retry keeps the same sheet and exact capture. Its new
    /// renderer token prevents the old renderer's onDisappear from closing it.
    @discardableResult
    public mutating func retryRenderer(childID: UUID, rendererID: UUID) -> Bool {
        guard isCurrent(childID: childID, rendererID: rendererID), let old = child else { return false }
        child = Child(origin: origin, source: old.source, id: old.id)
        return true
    }

    @discardableResult
    public mutating func consumeReader(childID: UUID, rendererID: UUID,
                                      input: PinkhaCollectedSourceReview.Input,
                                      current: PinkhaResearchTopicDocuments) throws -> Bool {
        guard isCurrent(childID: childID, rendererID: rendererID) else { return false }
        try origin.validate(current)
        guard input == origin.captureInput else { throw PinkhaResearchError.writeConflict }
        // Consume before an external callback can reenter this controller.
        isConsumed = true
        active = nil
        childIsPresented = false
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request, error: Error) -> Bool {
        guard isCurrent(request) else { return false }
        active = nil
        self.error = error
        return true
    }

    public mutating func retire() {
        isRetired = true
        active = nil
        childIsPresented = false
        child = nil
        error = nil
    }
}
