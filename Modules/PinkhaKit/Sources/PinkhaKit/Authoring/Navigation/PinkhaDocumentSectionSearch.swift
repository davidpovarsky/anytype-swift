import Foundation

/// A transient display filter over ORIGINAL saved-index excerpts. This value
/// neither searches text nor grants native read/navigation authority.
public struct PinkhaDocumentSectionSearch: Sendable {
    public struct Ticket: Sendable {
        public let requestID: UUID
        public let query: String
        fileprivate let presentationID: UUID
    }

    public struct MatchAction: Sendable {
        public let match: PinkhaDocumentSearchState.Match
        fileprivate let requestID: UUID
        fileprivate let queryBytes: Data
        fileprivate let presentationID: UUID
    }

    public private(set) var headingID: String?
    public private(set) var section: PinkhaDocumentSectionContents.Projection?
    public private(set) var presentationID = UUID()
    public private(set) var matches: [PinkhaDocumentSearchState.Match] = []
    public private(set) var selectedMatchID: String?
    public private(set) var hasAcceptedResults = false

    private var input: PinkhaDocumentSectionContents.Input?
    private var memberIDs = Set<Data>()
    private var matchIndices: [Data: Int] = [:]
    private var pendingRequestID: UUID?
    private var acceptedRequestID: UUID?
    private var acceptedQuery = Data()

    public init() {}

    public var isChapter: Bool { headingID != nil }
    public var isAvailable: Bool { headingID == nil || section != nil }
    public var selectedIndex: Int? {
        guard let selectedMatchID else { return nil }
        return matchIndices[Data(selectedMatchID.utf8)]
    }

    /// Called once for each accepted COMPLETE native order, even when the
    /// visible outline happens to be equal. A local epoch is not native authority.
    public mutating func refresh(input: PinkhaDocumentSectionContents.Input?) {
        self.input = input
        if let headingID {
            section = input.flatMap { Self.project(headingID: headingID, input: $0) }
        } else { section = nil }
        memberIDs = Set((section?.orderedBlockIDs ?? []).map { Data($0.utf8) })
        retireResults()
    }

    @discardableResult
    public mutating func chooseChapter(_ id: String, presentedBy token: UUID) -> Bool {
        guard token == presentationID, let input,
              let projection = Self.project(headingID: id, input: input) else { return false }
        headingID = id
        section = projection
        // Index once on selection, not for each displayed result/row/action.
        memberIDs = Set(projection.orderedBlockIDs.map { Data($0.utf8) })
        retireResults()
        return true
    }

    @discardableResult
    public mutating func showWholeDocument(presentedBy token: UUID) -> Bool {
        guard token == presentationID else { return false }
        headingID = nil
        section = nil
        memberIDs.removeAll()
        retireResults()
        return true
    }

    /// Keep a missing chapter selected but unavailable. Only an explicit
    /// Whole document action can broaden the display scope.
    public mutating func retireResults() {
        presentationID = UUID()
        pendingRequestID = nil
        acceptedRequestID = nil
        acceptedQuery.removeAll()
        matches.removeAll()
        matchIndices.removeAll()
        selectedMatchID = nil
        hasAcceptedResults = false
    }

    public mutating func reset() {
        headingID = nil
        section = nil
        input = nil
        memberIDs.removeAll()
        retireResults()
    }

    public mutating func begin(_ request: PinkhaDocumentSearchState.Request) -> Ticket? {
        guard isAvailable, request.query.contains(where: { !$0.isWhitespace }),
              pendingRequestID == nil else { return nil }
        retireResults()
        pendingRequestID = request.id
        return Ticket(requestID: request.id, query: request.query, presentationID: presentationID)
    }

    public func isCurrent(_ ticket: Ticket) -> Bool {
        ticket.presentationID == presentationID && pendingRequestID == ticket.requestID && isAvailable
    }

    /// The caller must first finish the ORIGINAL SearchState with this request,
    /// after its original native Context validation. This only filters output
    /// associated with that exact original request.
    @discardableResult
    public mutating func complete(_ ticket: Ticket, state: PinkhaDocumentSearchState) -> Bool {
        guard isCurrent(ticket), state.phase == .results, state.activeRequest == nil,
              state.completedRequestID == ticket.requestID,
              state.query.utf8.elementsEqual(ticket.query.utf8) else { return false }
        matches = isChapter
            ? state.matches.filter { memberIDs.contains(Data($0.blockID.utf8)) }
            : state.matches
        matchIndices = Dictionary(uniqueKeysWithValues: matches.enumerated().map { (Data($0.element.id.utf8), $0.offset) })
        pendingRequestID = nil
        acceptedRequestID = ticket.requestID
        acceptedQuery = Data(ticket.query.utf8)
        selectedMatchID = matches.first?.id
        hasAcceptedResults = true
        return true
    }

    public func accepts(query: String) -> Bool {
        hasAcceptedResults && acceptedQuery == Data(query.utf8) && isAvailable
    }

    public func action(for id: String) -> MatchAction? {
        guard hasAcceptedResults, let acceptedRequestID,
              let index = matchIndices[Data(id.utf8)] else { return nil }
        return MatchAction(match: matches[index], requestID: acceptedRequestID,
                           queryBytes: acceptedQuery, presentationID: presentationID)
    }

    public func adjacentAction(offset: Int) -> MatchAction? {
        guard offset == -1 || offset == 1, let selectedIndex else { return nil }
        let next = selectedIndex + offset
        guard matches.indices.contains(next) else { return nil }
        return action(for: matches[next].id)
    }

    @discardableResult
    public mutating func select(_ action: MatchAction) -> Bool {
        guard hasAcceptedResults, isAvailable, action.presentationID == presentationID,
              action.requestID == acceptedRequestID, action.queryBytes == acceptedQuery,
              let index = matchIndices[Data(action.match.id.utf8)],
              Self.sameMatch(matches[index], action.match) else { return false }
        selectedMatchID = action.match.id
        return true
    }

    private static func project(headingID: String, input: PinkhaDocumentSectionContents.Input)
        -> PinkhaDocumentSectionContents.Projection? {
        var original = PinkhaDocumentSectionContents()
        guard original.begin(on: headingID, input: input, presentedBy: original.presentationID) else { return nil }
        return original.projection
    }

    private static func sameMatch(_ lhs: PinkhaDocumentSearchState.Match,
                                  _ rhs: PinkhaDocumentSearchState.Match) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8)
            && lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
            && lhs.excerpt.utf8.elementsEqual(rhs.excerpt.utf8)
            && lhs.highlights == rhs.highlights
    }
}
