// Shared extraction; asynchronous request and lifetime guards are preserved.
#if canImport(SwiftUI)
import Foundation
import Observation
import PinkhaKit
import TorahInspectorCore

@MainActor
@Observable
public final class TorahSourcesSearchPresenter {
    public typealias SearchScope = TorahEditorSession.SearchScope
    public typealias SearchResult = TorahEditorSession.SearchResult
    public typealias SearchState = TorahEditorSession.SearchState

    public let context: TorahAssociationContext
    public var searchScope: SearchScope {
        get {
            let scopes = availableSearchScopes
            if fixedScope || scopes.contains(requestedSearchScope) { return requestedSearchScope }
            return scopes.first ?? requestedSearchScope
        }
        set {
            guard newValue != searchScope else { return }
            requestedSearchScope = newValue
            categoryDidChange()
        }
    }
    public var providerID: String { overrideProviderID ?? session.defaultSearchProviderID }
    public var searchQuery: String
    public private(set) var searchState: SearchState {
        get { stateProviderRevision == session.sourceEngineRevision ? resolvedSearchState : .idle }
        set {
            stateProviderRevision = session.sourceEngineRevision
            resolvedSearchState = newValue
        }
    }
    public private(set) var associations: [TorahAssociationItem]
    public private(set) var persistenceState: TorahAssociationPersistenceState? {
        get {
            if hasMutationProgress, mutationRequest != nil, currentMutationRequestID == nil { return nil }
            return storedPersistenceState
        }
        set { storedPersistenceState = newValue }
    }
    public var resultListScrollAnchor: String?

    private let session: TorahEditorSession
    private var requestedSearchScope: SearchScope
    private var overrideProviderID: String?
    private var resolvedSearchState: SearchState
    private var stateProviderRevision: UUID
    private var storedPersistenceState: TorahAssociationPersistenceState?
    private let onOpenSelection: (TorahInspectorSelection) -> Void
    private let onSelectValue: ((TorahAssociationItem) -> Void)?
    public let fixedScope: Bool
    public var isSelectionOnly: Bool { onSelectValue != nil }
    private var presentationGeneration = UUID()
    private var searchEpoch: UInt = 0
    private var associationRequestID: UUID?
    private var openRequestID: UUID?
    private struct MutationRequest {
        let id = UUID()
        let providerRevision: UUID?
    }
    private var mutationRequest: MutationRequest?

    private var currentMutationRequestID: UUID? {
        guard let mutationRequest else { return nil }
        if let revision = mutationRequest.providerRevision, revision != session.sourceEngineRevision { return nil }
        return mutationRequest.id
    }

    private var hasMutationProgress: Bool {
        storedPersistenceState == .waiting || storedPersistenceState == .saving
    }

    public init(
        session: TorahEditorSession,
        context: TorahAssociationContext,
        searchScope: SearchScope = .references,
        searchQuery: String = "",
        searchState: SearchState = .idle,
        associations: [TorahAssociationItem]? = nil,
        persistenceState: TorahAssociationPersistenceState? = nil,
        fixedScope: Bool = false,
        onSelectValue: ((TorahAssociationItem) -> Void)? = nil,
        onOpenSelection: @escaping (TorahInspectorSelection) -> Void
    ) {
        self.session = session
        self.context = context
        self.requestedSearchScope = searchScope
        self.searchQuery = searchQuery
        self.resolvedSearchState = searchState
        self.stateProviderRevision = session.sourceEngineRevision
        self.associations = associations ?? session.cachedAssociations(for: context)
        self.storedPersistenceState = persistenceState
        self.onOpenSelection = onOpenSelection
        self.fixedScope = fixedScope
        self.onSelectValue = onSelectValue
    }

    public var associationTargetBlockID: String? { context.blockId }
    public var associationTargetAnchor: PinkhaSemanticTextAnchor? { context.semanticAnchor }

    public var canEditAssociations: Bool { isSelectionOnly || session.canEditAssociations }

    public var availableProviderIDs: [String] {
        session.searchProviderIDs(for: fixedScope ? searchScope : nil)
    }

    public var availableSearchScopes: [SearchScope] { session.searchScopes(providerID: providerID) }

    public func selectProvider(_ next: String) {
        guard next != providerID, availableProviderIDs.contains(next) else { return }
        overrideProviderID = next
        // A provider switch retires queued/open/link requests from the old
        // provider as well as its search. Explicit IDs never fall back online.
        categoryDidChange()
        finishMutation(mutationRequest?.id)
    }

    public var canonicalSnapshot: [TorahStoredAssociationRecord] { isSelectionOnly ? [] : session.associationRecords }

    public func synchronizeSnapshot() {
        guard !isSelectionOnly else { return }
        associations = session.cachedAssociations(for: context)
    }

    public var visibleAssociations: [TorahAssociationItem] {
        guard session.presentationHost == .properties || fixedScope else { return associations }
        let kind: TorahAssociationKind = switch searchScope {
        case .references: .ref
        case .topics: .topic
        case .words: .word
        }
        return associations.filter { $0.kind == kind && $0.role == .context }
    }

    public func categoryDidChange() {
        searchQuery = ""
        searchState = .idle
        searchEpoch &+= 1
        openRequestID = nil
    }

    public struct SearchRequestKey: Hashable {
        fileprivate let scope: SearchScope
        fileprivate let query: Data
        fileprivate let providerID: String
        fileprivate let providerRevision: UUID
    }

    public var searchRequestKey: SearchRequestKey {
        .init(scope: searchScope, query: Data(searchQuery.utf8), providerID: providerID,
              providerRevision: session.sourceEngineRevision)
    }

    // Capture while the button callback or view body still owns this picker.
    // The returned operation is awaited directly, preserving caller cancellation.
    public func makeSearchRequest(debounce: Duration = .zero) -> @MainActor () async -> Void {
        let generation = presentationGeneration
        let key = searchRequestKey
        return { [weak self] in
            guard let self, self.ownsPresentation(generation), self.searchRequestKey == key else { return }
            await self.performSearch(debounce: debounce)
        }
    }

    public func makeAssociationRefreshRequest() -> @MainActor () async -> Void {
        let generation = presentationGeneration
        return { [weak self] in
            guard let self, self.ownsPresentation(generation) else { return }
            await self.refreshAssociations()
        }
    }

    public func makeOpenReferenceRequest(_ result: SearchResult) -> @MainActor () async -> Void {
        let generation = presentationGeneration
        return { [weak self] in
            guard let self, self.ownsPresentation(generation) else { return }
            await self.openReference(result)
        }
    }

    public func makeLinkRequest(_ result: SearchResult) -> @MainActor () async -> Void {
        let generation = presentationGeneration
        return { [weak self] in
            guard let self, self.ownsPresentation(generation) else { return }
            await self.link(result)
        }
    }

    public func makeUnlinkRequest(_ item: TorahAssociationItem) -> @MainActor () async -> Void {
        let generation = presentationGeneration
        return { [weak self] in
            guard let self, self.ownsPresentation(generation) else { return }
            await self.unlinkAssociation(item)
        }
    }

    private func ownsPresentation(_ generation: UUID) -> Bool {
        presentationGeneration == generation && !Task.isCancelled
    }


    public func performSearch(debounce: Duration = .zero) async {
        searchEpoch &+= 1
        let requestEpoch = searchEpoch
        let query = searchQuery.trimmingCharacters(in: .whitespacesAndNewlines)
        let key = searchRequestKey
        guard query.count >= 2 else {
            searchState = .idle
            return
        }

        searchState = .loading
        do {
            if debounce > .zero {
                try await Task.sleep(for: debounce)
            }
            try Task.checkCancellation()
            guard isCurrentSearch(requestEpoch, key: key) else { return }
            let results = try await session.search(query: query, scope: key.scope, providerID: key.providerID)
            try Task.checkCancellation()
            guard isCurrentSearch(requestEpoch, key: key) else { return }
            searchState = results.isEmpty ? .empty : .results(results)
        } catch is CancellationError {
            guard isCurrentSearch(requestEpoch, key: key) else { return }
            searchState = .idle
        } catch TorahError.noResults {
            guard isCurrentSearch(requestEpoch, key: key) else { return }
            searchState = .empty
        } catch {
            guard isCurrentSearch(requestEpoch, key: key) else { return }
            searchState = .error(session.searchMessage(for: error))
        }
    }

    public func refreshAssociations() async {
        guard !isSelectionOnly else { return }
        let requestID = UUID()
        associationRequestID = requestID
        do {
            let values = try await session.associationSnapshot(for: context)
            guard associationRequestID == requestID else { return }
            associations = values
        } catch is CancellationError {
        } catch {
            guard associationRequestID == requestID else { return }
            session.reportSearchError(error)
        }
    }

    public func openReference(_ result: SearchResult) async {
        guard result.scope == .references, searchScope == .references, result.providerID == providerID else { return }
        let requestID = UUID()
        openRequestID = requestID
        let key = searchRequestKey
        do {
            let selection = try await session.resolveReference(result)
            try session.validateSearchContext(context)
            guard openRequestID == requestID, searchRequestKey == key else { return }
            onOpenSelection(selection)
        } catch is CancellationError {
        } catch {
            guard openRequestID == requestID, searchRequestKey == key else { return }
            session.reportSearchError(error)
        }
    }

    public func openAssociation(_ item: TorahAssociationItem) {
        guard let current = session.cachedAssociations(for: context).first(where: { $0.id == item.id }),
              session.canOpenAssociation(current) else { return }
        do {
            try session.validateSearchContext(context)
            onOpenSelection(try TorahEditorSession.inspectorSelection(for: current))
        } catch {
            session.reportSearchError(error)
        }
    }

    public func canOpenAssociation(_ item: TorahAssociationItem) -> Bool {
        session.canOpenAssociation(item)
    }

    public func link(_ result: SearchResult) async {
        guard result.scope == searchScope, result.providerID == providerID,
              let requestID = beginMutation(providerRevision: session.sourceEngineRevision) else { return }
        defer { finishMutation(requestID) }
        let rawQuery = searchQuery
        if let onSelectValue {
            do {
                let item = try await session.resolveAssociationSelection(result, rawQuery: rawQuery)
                guard currentMutationRequestID == requestID, providerID == result.providerID else { return }
                onSelectValue(item)
            } catch is CancellationError {
            } catch {
                guard currentMutationRequestID == requestID else { return }
                searchState = .error(session.searchMessage(for: error))
            }
            return
        }
        persistenceState = .waiting
        do {
            persistenceState = .saving
            let values = try await session.link(result, to: context, rawQuery: rawQuery) { [weak self] in
                guard let self else { return false }
                return currentMutationRequestID == requestID
            }
            guard currentMutationRequestID == requestID else { return }
            associations = values
            persistenceState = .saved
        } catch is CancellationError {
        } catch {
            guard currentMutationRequestID == requestID, !Task.isCancelled else { return }
            persistenceState = session.persistenceState ?? .error(error.localizedDescription)
        }
    }

    public func unlinkAssociation(_ item: TorahAssociationItem) async {
        guard !isSelectionOnly, associations.contains(where: { $0.id == item.id }),
              let requestID = beginMutation() else { return }
        defer { finishMutation(requestID) }
        persistenceState = .waiting
        do {
            persistenceState = .saving
            let values = try await session.unlinkAssociation(item, from: context) { [weak self] in
                self?.currentMutationRequestID == requestID
            }
            guard currentMutationRequestID == requestID else { return }
            associations = values
            persistenceState = .saved
        } catch is CancellationError {
        } catch {
            guard currentMutationRequestID == requestID else { return }
            persistenceState = session.persistenceState ?? .error(error.localizedDescription)
        }
    }

    public func cancelPendingRequests() {
        presentationGeneration = UUID()
        searchEpoch &+= 1
        associationRequestID = nil
        openRequestID = nil
        finishMutation(mutationRequest?.id)
    }

    private func beginMutation(providerRevision: UUID? = nil) -> UUID? {
        guard currentMutationRequestID == nil else { return nil }
        finishMutation(mutationRequest?.id)
        let request = MutationRequest(providerRevision: providerRevision)
        mutationRequest = request
        return request.id
    }

    private func finishMutation(_ requestID: UUID?) {
        guard let requestID, mutationRequest?.id == requestID else { return }
        if hasMutationProgress { persistenceState = nil }
        mutationRequest = nil
    }

    private func isCurrentSearch(_ requestEpoch: UInt, key: SearchRequestKey) -> Bool {
        searchEpoch == requestEpoch && searchRequestKey == key
    }
}
#endif
