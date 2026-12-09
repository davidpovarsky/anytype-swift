import Foundation
import Services
import SwiftUI
@preconcurrency import Combine

@MainActor
@Observable
final class SelectPropertyListViewModel {
    struct SearchRequest: Hashable {
        let readerID: UUID?
        let revision: UInt64
    }

    private(set) var selectedOptionsIds: [String] = []
    private(set) var options: [SelectPropertyOption] = []
    private(set) var hasSelectedSnapshot = false
    private(set) var hasCurrentSearch = false
    private(set) var isSearching = false
    private(set) var searchFailed = false
    private(set) var readerID: UUID?
    var searchText = "" {
        didSet {
            if searchText != oldValue { invalidateSearch() }
        }
    }

    let style: SelectPropertyListStyle
    let configuration: PropertyModuleConfiguration
    let workflow: SelectPropertyWorkflow

    @ObservationIgnored
    private let relationSelectedOptionsModel: any PropertySelectedOptionsModelProtocol
    @ObservationIgnored
    private let searchService: any SearchServiceProtocol
    @ObservationIgnored
    private weak var output: (any SelectPropertyListModuleOutput)?
    @ObservationIgnored
    private var rawOptions: [SelectPropertyOption] = []
    @ObservationIgnored
    private var selectionReader: SelectPropertySelectionReader?
    @ObservationIgnored
    private var selectionReaderStartID: UUID?
    @ObservationIgnored
    private var activeSearchID: UUID?
    @ObservationIgnored
    private var mutationTask: Task<Void, Never>?
    private var searchRevision: UInt64 = 0

    convenience init(
        data: SelectPropertyListData,
        output: (any SelectPropertyListModuleOutput)?,
        workflow: SelectPropertyWorkflow? = nil
    ) {
        @Injected(\.searchService) var service: any SearchServiceProtocol
        self.init(
            style: data.style,
            configuration: data.configuration,
            relationSelectedOptionsModel: data.relationSelectedOptionsModel,
            searchService: service,
            output: output,
            workflow: workflow
        )
    }

    init(
        style: SelectPropertyListStyle,
        configuration: PropertyModuleConfiguration,
        relationSelectedOptionsModel: any PropertySelectedOptionsModelProtocol,
        searchService: any SearchServiceProtocol,
        output: (any SelectPropertyListModuleOutput)?,
        workflow: SelectPropertyWorkflow? = nil
    ) {
        self.style = style
        self.configuration = configuration
        self.relationSelectedOptionsModel = relationSelectedOptionsModel
        self.searchService = searchService
        self.output = output
        self.workflow = workflow ?? SelectPropertyWorkflow(configuration: configuration)
    }

    var searchRequest: SearchRequest { SearchRequest(readerID: readerID, revision: searchRevision) }
    var isPerformingOperation: Bool { workflow.operation != nil }
    var outcomeUnconfirmed: Bool { workflow.outcomeUnconfirmed }
    var canMutate: Bool {
        configurationMatches && selectionReader?.isRetired == false
            && hasSelectedSnapshot && hasCurrentSearch && workflow.canMutateParent
    }
    var canClear: Bool { canMutate && !selectedOptionsIds.isEmpty }
    var isEmpty: Bool {
        hasCurrentSearch && hasSelectedSnapshot && options.isEmpty && searchText.isEmpty
            && !outcomeUnconfirmed && !isPerformingOperation
    }

    private var configurationMatches: Bool {
        workflow.matches(configuration) && workflow.matches(relationSelectedOptionsModel.config)
    }

    func onAppear() {
        guard readerID == nil else { return }
        workflow.parentDidAppear()
        readerID = UUID()
        hasSelectedSnapshot = false
        hasCurrentSearch = false
        isSearching = false
        searchFailed = false
        updateReadiness()
    }

    func onDisappear() {
        readerID = nil
        selectionReaderStartID = nil
        hasSelectedSnapshot = false
        hasCurrentSearch = false
        isSearching = false
        activeSearchID = nil
        selectionReader?.retire()
        workflow.parentDidDisappear()
        // The retained mutation task is deliberately never cancelled here.
    }

    func startSelectedOptionsSubscription(readerID requestedID: UUID?) async {
        guard let requestedID, currentReader(requestedID), !Task.isCancelled else { return }
        // Claim replacement ownership before awaiting the preceding owner. Two
        // same-readerID starts must not both install after that owner drains.
        let startID = UUID()
        selectionReaderStartID = startID
        defer {
            if selectionReaderStartID == startID { selectionReaderStartID = nil }
        }
        if let previous = selectionReader {
            previous.retire()
            await previous.waitForOwnerFinish()
        }
        guard selectionReaderStartID == startID, currentReader(requestedID),
              !Task.isCancelled else { return }
        let reader = SelectPropertySelectionReader()
        selectionReader = reader
        hasSelectedSnapshot = false
        updateReadiness()
        defer {
            reader.retire()
            if selectionReader === reader {
                selectionReader = nil
                hasSelectedSnapshot = false
                updateReadiness()
            }
            reader.finishOwner()
        }
        let cancellable = relationSelectedOptionsModel.selectedOptionsIdsPublisher.sink(
            receiveCompletion: { _ in reader.retire() },
            receiveValue: { [weak self, reader] ids in
                Task { @MainActor [weak self, reader] in
                    guard !reader.isRetired, let self,
                          selectionReader === reader, currentReader(requestedID) else { return }
                    selectedOptionsIds = ids
                    hasSelectedSnapshot = true
                    projectOptions()
                    updateReadiness()
                }
            }
        )
        reader.install(cancellable)
        await withTaskCancellationHandler {
            await reader.waitForRetirement()
        } onCancel: {
            reader.retire()
        }
    }

    func searchTextChanged(request: SearchRequest) async {
        guard let requestedID = request.readerID, currentReader(requestedID),
              request == searchRequest, !Task.isCancelled else { return }
        let query = searchText
        let searchID = UUID()
        activeSearchID = searchID
        defer {
            if activeSearchID == searchID {
                activeSearchID = nil
                isSearching = false
            }
        }
        isSearching = true
        searchFailed = false
        hasCurrentSearch = false
        updateReadiness()
        do {
            let results = try await searchService.searchRelationOptions(
                text: query,
                relationKey: configuration.relationKey,
                excludedObjectIds: [],
                spaceId: configuration.spaceId
            )
            guard currentReader(requestedID), request == searchRequest,
                  activeSearchID == searchID, query == searchText, !Task.isCancelled else { return }
            rawOptions = results.map { SelectPropertyOption(relation: $0) }
            hasCurrentSearch = true
            isSearching = false
            searchFailed = false
            projectOptions()
            updateReadiness()
        } catch {
            guard currentReader(requestedID), request == searchRequest,
                  activeSearchID == searchID, query == searchText, !Task.isCancelled else { return }
            isSearching = false
            searchFailed = true
            hasCurrentSearch = false
            updateReadiness()
        }
    }

    func retrySearch() {
        // Only an original read is retried. Mutation uncertainty is not cleared.
        invalidateSearch()
    }

    @discardableResult
    func onClear() -> Bool {
        guard canClear else { return false }
        let revision = searchRevision
        return performMutation(
            validate: { self.searchRevision == revision && self.hasSelectedSnapshot },
            operation: { try await self.relationSelectedOptionsModel.onClear() },
            success: {}
        )
    }

    func onCreate(with title: String?, color: Color? = nil) {
        guard canMutate, let parentID = workflow.parentID else { return }
        output?.onCreateTap(text: title, color: color) { [weak self] option in
            guard let self, workflow.isCurrentParent(parentID), canMutate,
                  !option.id.isEmpty else { return }
            selectCreatedOption(option.id)
        }
    }

    func onOptionDuplicate(_ option: SelectPropertyOption) {
        guard options.contains(option) else { return }
        onCreate(with: option.text, color: option.color)
    }

    func onOptionEdit(_ option: SelectPropertyOption) {
        guard canMutate, options.contains(option), let parentID = workflow.parentID else { return }
        output?.onEditTap(option: option) { [weak self] updated in
            guard let self, workflow.isCurrentParent(parentID), configurationMatches,
                  updated.id == option.id else { return }
            // Consume the native option catalog again. A child result does not
            // authorize patching an arbitrary replacement row or selected model.
            invalidateSearch()
        }
    }

    func onOptionDelete(with indexSet: IndexSet) {
        let captured = indexSet.sorted().compactMap { index in
            options.indices.contains(index) ? options[index] : nil
        }
        requestDeletion(captured)
    }

    func onOptionDelete(_ option: SelectPropertyOption) {
        requestDeletion([option])
    }

    private func requestDeletion(_ captured: [SelectPropertyOption]) {
        guard canMutate, !captured.isEmpty, captured.allSatisfy(options.contains),
              let parentID = workflow.parentID else { return }
        let revision = searchRevision
        output?.onDeleteTap { [weak self] confirmed in
            guard let self, confirmed, workflow.isCurrentParent(parentID), canMutate,
                  searchRevision == revision, captured.allSatisfy(options.contains) else { return }
            _ = performMutation(
                validate: {
                    self.searchRevision == revision && captured.allSatisfy(self.options.contains)
                },
                operation: {
                    for option in captured {
                        guard self.workflow.isCurrentParent(parentID), self.configurationMatches,
                              self.searchRevision == revision, !self.workflow.outcomeUnconfirmed else { return }
                        try await self.relationSelectedOptionsModel.removeRelationOption(option.id)
                        // Remove a row only after its original method succeeds.
                        // If a later removal fails, preserve the remaining rows.
                        if self.workflow.isCurrentParent(parentID), self.searchRevision == revision {
                            self.rawOptions.removeAll { $0.id == option.id }
                            self.projectOptions()
                        }
                    }
                },
                success: {}
            )
        }
    }

    @discardableResult
    func optionSelected(_ optionID: String) -> Bool {
        guard canMutate, let option = options.first(where: { $0.id == optionID }) else { return false }
        let revision = searchRevision
        return performMutation(
            validate: { self.searchRevision == revision && self.options.contains(option) },
            operation: { try await self.relationSelectedOptionsModel.optionSelected(optionID) },
            success: {
                guard self.searchRevision == revision else { return }
                if case .single = self.configuration.selectionMode {
                    self.workflow.requestParentDismissal()
                    self.output?.onClose()
                }
            }
        )
    }

    private func selectCreatedOption(_ optionID: String) {
        guard canMutate else { return }
        // A returned native ID is exact; a multi-selection toggle must not undo an
        // already-selected ID. No title/color deduplication or guessed rollback.
        if selectedOptionsIds.contains(optionID) {
            searchText = ""
            invalidateSearch()
            return
        }
        _ = performMutation(
            validate: { self.hasSelectedSnapshot },
            operation: { try await self.relationSelectedOptionsModel.optionSelected(optionID) },
            success: {
                self.searchText = ""
                self.invalidateSearch()
                // The original create-and-select flow keeps the parent open.
            }
        )
    }

    private func performMutation(
        validate: @escaping @MainActor () -> Bool,
        operation: @escaping @MainActor () async throws -> Void,
        success: @escaping @MainActor () -> Void
    ) -> Bool {
        guard canMutate, let parentID = workflow.parentID,
              let admission = workflow.reserveParent(parentID) else { return false }
        // Unstructured and retained: cancellation of a SwiftUI read task or child
        // cover does not cancel the original native operation after entry.
        mutationTask = Task { @MainActor [self] in
            defer {
                mutationTask = nil
                workflow.finish(admission)
            }
            guard workflow.owns(admission), workflow.isCurrentParent(parentID),
                  configurationMatches, selectionReader?.isRetired == false,
                  hasSelectedSnapshot, hasCurrentSearch,
                  !workflow.outcomeUnconfirmed, validate() else { return }
            do {
                try await operation()
                guard workflow.isCurrentParent(parentID), configurationMatches,
                      !workflow.outcomeUnconfirmed else { return }
                success()
            } catch {
                // Original IDs may already have changed optimistically, or a
                // native delete may have partially succeeded. Do not roll back
                // or blindly retry. CancellationError is not a drain receipt.
                workflow.recordUnconfirmedOutcome()
            }
        }
        return true
    }

    private func currentReader(_ id: UUID) -> Bool {
        readerID == id && workflow.parentVisible && configurationMatches
    }

    private func invalidateSearch() {
        searchRevision &+= 1
        activeSearchID = nil
        hasCurrentSearch = false
        isSearching = false
        searchFailed = false
        updateReadiness()
    }

    private func projectOptions() {
        switch configuration.selectionMode {
        case .single:
            options = rawOptions
        case .multi:
            options = rawOptions.reordered(by: selectedOptionsIds) { $0.id }
        }
        if !configuration.isEditable {
            options = options.filter { selectedOptionsIds.contains($0.id) }
        }
    }

    private func updateReadiness() {
        workflow.updateParentReadiness(
            configurationMatches && readerID != nil && hasSelectedSnapshot && hasCurrentSearch,
            parentID: workflow.parentID
        )
    }
}

/// Cancels only this Combine subscription. Queued deliveries carry this lease;
/// replacement awaits the previous reader's real owner cleanup.
private final class SelectPropertySelectionReader: @unchecked Sendable {
    private let lock = NSLock()
    private var retired = false
    private var ownerFinished = false
    private var cancellable: AnyCancellable?
    private var retirementWaiters: [CheckedContinuation<Void, Never>] = []
    private var ownerWaiters: [CheckedContinuation<Void, Never>] = []

    var isRetired: Bool { lock.withLock { retired } }

    func install(_ value: AnyCancellable) {
        let cancelNow = lock.withLock {
            if retired { return true }
            cancellable = value
            return false
        }
        if cancelNow { value.cancel() }
    }

    func retire() {
        let captured = lock.withLock { () -> (AnyCancellable?, [CheckedContinuation<Void, Never>]) in
            retired = true
            let value = cancellable
            cancellable = nil
            let waiters = retirementWaiters
            retirementWaiters.removeAll()
            return (value, waiters)
        }
        captured.0?.cancel()
        for waiter in captured.1 { waiter.resume() }
    }

    func waitForRetirement() async {
        await withCheckedContinuation { continuation in
            let done = lock.withLock {
                if retired { return true }
                retirementWaiters.append(continuation)
                return false
            }
            if done { continuation.resume() }
        }
    }

    func finishOwner() {
        let waiters = lock.withLock {
            ownerFinished = true
            let captured = ownerWaiters
            ownerWaiters.removeAll()
            return captured
        }
        for waiter in waiters { waiter.resume() }
    }

    func waitForOwnerFinish() async {
        await withCheckedContinuation { continuation in
            let done = lock.withLock {
                if ownerFinished { return true }
                ownerWaiters.append(continuation)
                return false
            }
            if done { continuation.resume() }
        }
    }
}
