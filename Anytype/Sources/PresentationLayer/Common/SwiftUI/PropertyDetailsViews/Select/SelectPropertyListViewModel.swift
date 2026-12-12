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


    struct SelectionReviewRequest: Hashable {
        let ownerID: UUID
        let readerID: UUID
        let parentID: UUID
        let membershipRevision: UInt64
        let reviewRevision: UInt64
        let optionIDs: [String]
    }

    struct SelectionReviewRow: Equatable, Identifiable {
        // The position belongs to this complete selected-ID snapshot. It also
        // keeps malformed duplicate or empty original IDs visible, not invented.
        let id: Int
        let optionID: String
        let option: SelectPropertyOption?
    }

    struct SelectionReviewSnapshot: Equatable {
        let ownerID: UUID
        let readerID: UUID?
        let parentID: UUID?
        let searchRequest: SearchRequest
        let query: String
        let membershipRevision: UInt64
        let reviewRevision: UInt64
        let isShowingSelected: Bool
        let selectedIDs: [String]
        let catalogOptions: [SelectPropertyOption]
        let rows: [SelectionReviewRow]
    }

    enum CatalogAction {
        case select(SelectPropertyOption)
        case edit(SelectPropertyOption)
        case duplicate(SelectPropertyOption)
        case delete(SelectPropertyOption)
        case deleteOffsets(IndexSet)
        case create(String?)
        case clear
    }

    struct SelectionReviewActions {
        let setSelectedOnly: @MainActor (Bool) -> Bool
        let remove: @MainActor (SelectionReviewRow) -> Bool
        let retryLabels: @MainActor () -> Bool
        let catalog: @MainActor (CatalogAction) -> Bool
    }


    enum KeyboardRole: Hashable {
        case catalog
        case remove
    }

    enum KeyboardCommand: Equatable {
        case previous
        case next
        case activate
    }

    struct KeyboardContext: Hashable {
        let ownerID: UUID
        let revision: UUID
        let readerID: UUID?
        let parentID: UUID?
        let query: [UInt8]
        let selectedOnly: Bool
    }

    struct KeyboardTarget: Hashable {
        let context: KeyboardContext
        let position: Int
        let rawID: [UInt8]
        let role: KeyboardRole
    }

    /// This separate anchor leaves the original ForEach and delete identities intact.
    struct KeyboardScrollTarget: Hashable {
        let target: KeyboardTarget
    }

    struct KeyboardInputs: Equatable {
        let review: SelectionReviewSnapshot
        let rawSelectedIDs: [[UInt8]]
        let rawCatalogIDs: [[UInt8]]
        let rawRowIDs: [[UInt8]]
        let mayMutate: Bool
        let isLoadingLabels: Bool
        let labelsFailed: Bool
        let parentVisible: Bool
        let outcomeUnconfirmed: Bool
    }

    struct KeyboardSnapshot: Equatable {
        let context: KeyboardContext
        let inputs: KeyboardInputs
        let targets: [KeyboardTarget]
    }

    @ObservationIgnored private let keyboardOwnerID = UUID()
    private var keyboardRevision = UUID()
    private(set) var keyboardTarget: KeyboardTarget?
    @ObservationIgnored private var acceptedKeyboardSnapshot: KeyboardSnapshot?

    private var keyboardContext: KeyboardContext {
        KeyboardContext(
            ownerID: keyboardOwnerID, revision: keyboardRevision,
            readerID: readerID, parentID: workflow.parentID,
            query: Array(searchText.utf8), selectedOnly: isShowingSelected
        )
    }

    var keyboardSnapshot: KeyboardSnapshot {
        let context = keyboardContext
        let review = selectionReviewSnapshot
        let inputs = KeyboardInputs(
            review: review,
            rawSelectedIDs: review.selectedIDs.map { Array($0.utf8) },
            rawCatalogIDs: review.catalogOptions.map { Array($0.id.utf8) },
            rawRowIDs: review.rows.map { Array($0.optionID.utf8) },
            mayMutate: canMutate,
            isLoadingLabels: isLoadingSelectedLabels,
            labelsFailed: selectedLabelsFailed,
            parentVisible: workflow.parentVisible,
            outcomeUnconfirmed: workflow.outcomeUnconfirmed
        )
        let ambiguousCatalogIDs = Set(Dictionary(grouping: review.catalogOptions, by: {
            Array($0.id.utf8)
        }).filter { $0.value.count != 1 }.map { $0.key })
        var targets: [KeyboardTarget] = []
        if context.selectedOnly {
            for row in review.rows where canRemoveSelectedOption(row, from: review) {
                targets.append(KeyboardTarget(
                    context: context, position: row.id, rawID: Array(row.optionID.utf8), role: .remove
                ))
            }
        } else if inputs.mayMutate {
            for (position, option) in review.catalogOptions.enumerated()
                where !option.id.isEmpty && !ambiguousCatalogIDs.contains(Array(option.id.utf8)) {
                targets.append(KeyboardTarget(
                    context: context, position: position, rawID: Array(option.id.utf8), role: .catalog
                ))
            }
        }
        return KeyboardSnapshot(context: context, inputs: inputs, targets: targets)
    }

    /// Retire only local keyboard state. Original selection, pending operations,
    /// uncertainty and native acknowledgements are not modified here.
    private func invalidateKeyboardNavigation() {
        keyboardRevision = UUID()
        keyboardTarget = nil
        acceptedKeyboardSnapshot = nil
    }

    /// The actual View supplies a nonoptional rendered context even while its
    /// operation gate is closed. A covered/pending render can therefore retire
    /// focus without an optional admission witness or a stale VM callback.
    @discardableResult
    func keyboardFocusDidChange(
        from snapshot: KeyboardSnapshot,
        actualFocus: () -> KeyboardTarget?
    ) -> Bool {
        guard snapshot.context == keyboardContext else { return false }
        guard let focus = actualFocus() else {
            if keyboardTarget != nil || acceptedKeyboardSnapshot != nil {
                invalidateKeyboardNavigation()
            }
            return true
        }
        guard snapshot == keyboardSnapshot, snapshot.targets.contains(focus) else { return false }
        keyboardTarget = focus
        acceptedKeyboardSnapshot = snapshot
        return true
    }

    @discardableResult
    func keyboardInputsDidChange(
        from snapshot: KeyboardSnapshot,
        actualFocus: () -> KeyboardTarget?,
        setFocus: (KeyboardTarget?) -> Void
    ) -> Bool {
        guard snapshot == keyboardSnapshot else { return false }
        guard let focus = actualFocus() else {
            return keyboardFocusDidChange(from: snapshot, actualFocus: actualFocus)
        }
        guard focus.context.ownerID == keyboardOwnerID else { return false }
        if snapshot.targets.contains(focus),
           acceptedKeyboardSnapshot == nil || acceptedKeyboardSnapshot == snapshot {
            return true
        }
        // A current render may clear only this model's still-current native
        // binding; a delayed render or a different model may not clear it.
        invalidateKeyboardNavigation()
        if actualFocus() == focus { setFocus(nil) }
        return true
    }

    @discardableResult
    func handleKeyboardCommand(
        _ command: KeyboardCommand,
        source: KeyboardTarget,
        snapshot: KeyboardSnapshot,
        actualFocus: () -> KeyboardTarget?,
        setFocus: (KeyboardTarget?) -> Void,
        scroll: (KeyboardTarget) -> Void
    ) -> Bool {
        guard !Task.isCancelled, snapshot == keyboardSnapshot,
              acceptedKeyboardSnapshot == snapshot,
              keyboardTarget == source, actualFocus() == source,
              let index = snapshot.targets.firstIndex(of: source) else { return false }
        switch command {
        case .previous, .next:
            let next = command == .previous ? index - 1 : index + 1
            guard snapshot.targets.indices.contains(next) else { return true }
            let target = snapshot.targets[next]
            keyboardTarget = target
            setFocus(target)
            // Changing native focus can synchronously replace the presentation,
            // query or rows. Never scroll from the obsolete render after that.
            guard snapshot == keyboardSnapshot, acceptedKeyboardSnapshot == snapshot,
                  keyboardTarget == target, actualFocus() == target else { return false }
            scroll(target)
            return true
        case .activate:
            let actions = selectionReviewActions(for: snapshot.inputs.review)
            let activate: () -> Void
            switch source.role {
            case .catalog:
                guard snapshot.inputs.review.catalogOptions.indices.contains(source.position) else { return false }
                let option = snapshot.inputs.review.catalogOptions[source.position]
                guard Array(option.id.utf8) == source.rawID else { return false }
                activate = { _ = actions.catalog(.select(option)) }
            case .remove:
                guard let row = snapshot.inputs.review.rows.first(where: {
                    $0.id == source.position && Array($0.optionID.utf8) == source.rawID
                }), canRemoveSelectedOption(row, from: snapshot.inputs.review) else { return false }
                activate = { _ = actions.remove(row) }
            }
            // Consume before calling either a native-focus effect or an original
            // action. A retained/repeated Return cannot reuse this render.
            invalidateKeyboardNavigation()
            let retiredContext = keyboardContext
            if actualFocus() == source { setFocus(nil) }
            guard retiredContext == keyboardContext,
                  snapshot.inputs == keyboardSnapshot.inputs,
                  actualFocus() == nil else { return false }
            activate()
            return true
        }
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
            if !searchText.utf8.elementsEqual(oldValue.utf8) { invalidateKeyboardNavigation() }
            if searchText != oldValue { invalidateSearch() }
        }
    }


    private(set) var isShowingSelected = false
    private(set) var isLoadingSelectedLabels = false
    private(set) var selectedLabelsFailed = false

    @ObservationIgnored
    private let selectionReviewOwnerID = UUID()
    private var selectedMembershipRevision: UInt64 = 0
    private var selectionReviewRevision: UInt64 = 0
    private var selectedLabelOptions: [SelectPropertyOption] = []
    private var resolvedSelectionReview: SelectionReviewRequest?
    @ObservationIgnored
    private var activeSelectedLabelReadID: UUID?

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
        invalidateKeyboardNavigation()
        workflow.parentDidAppear()
        readerID = UUID()
        hasSelectedSnapshot = false
        hasCurrentSearch = false
        isSearching = false
        searchFailed = false
        updateReadiness()
    }

    func onDisappear() {
        invalidateKeyboardNavigation()
        readerID = nil
        retireSelectedLabelRead()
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
        invalidateKeyboardNavigation()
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
                    selectionMembershipWillChange(to: ids)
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
        invalidateKeyboardNavigation()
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
        invalidateKeyboardNavigation()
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


    var selectionReviewRequest: SelectionReviewRequest? {
        guard isShowingSelected, let readerID, let parentID = workflow.parentID,
              currentReader(readerID), hasSelectedSnapshot else { return nil }
        return SelectionReviewRequest(
            ownerID: selectionReviewOwnerID,
            readerID: readerID,
            parentID: parentID,
            membershipRevision: selectedMembershipRevision,
            reviewRevision: selectionReviewRevision,
            optionIDs: selectedOptionsIds
        )
    }

    var selectionReviewSnapshot: SelectionReviewSnapshot {
        // Membership always comes from the complete original publisher. The
        // optional label read may be partial and never substitutes membership.
        let labels = resolvedSelectionReview == selectionReviewRequest
            ? Dictionary(grouping: selectedLabelOptions, by: \.id) : [:]
        let rows = selectedOptionsIds.enumerated().map { index, id in
            let matches = labels[id] ?? []
            return SelectionReviewRow(
                id: index,
                optionID: id,
                option: matches.count == 1 ? matches.first : nil
            )
        }.filter { row in
            searchText.isEmpty || row.optionID.localizedStandardContains(searchText)
                || row.option?.text.localizedStandardContains(searchText) == true
        }
        return SelectionReviewSnapshot(
            ownerID: selectionReviewOwnerID,
            readerID: readerID,
            parentID: workflow.parentID,
            searchRequest: searchRequest,
            query: searchText,
            membershipRevision: selectedMembershipRevision,
            reviewRevision: selectionReviewRevision,
            isShowingSelected: isShowingSelected,
            selectedIDs: selectedOptionsIds,
            catalogOptions: options,
            rows: rows
        )
    }

    func selectionReviewActions(for snapshot: SelectionReviewSnapshot) -> SelectionReviewActions {
        // These are the callbacks used by the actual rendered rows. One admitted
        // removal consumes this render's callback even before publisher delivery.
        let mutationWasAvailable = canMutate
        var removalAdmitted = false
        return SelectionReviewActions(
            setSelectedOnly: { [weak self] selectedOnly in
                self?.setSelectedOnly(selectedOnly, from: snapshot) ?? false
            },
            remove: { [weak self] row in
                guard mutationWasAvailable, !removalAdmitted, let self,
                      removeSelectedOption(row, from: snapshot) else { return false }
                removalAdmitted = true
                return true
            },
            retryLabels: { [weak self] in
                self?.retrySelectedLabels(from: snapshot) ?? false
            },
            catalog: { [weak self] action in
                guard mutationWasAvailable else { return false }
                return self?.performCatalogAction(action, from: snapshot) ?? false
            }
        )
    }

    func canRemoveSelectedOption(
        _ row: SelectionReviewRow,
        from snapshot: SelectionReviewSnapshot
    ) -> Bool {
        canMutate && snapshot.isShowingSelected && !row.optionID.isEmpty
            && currentSelectionReviewSnapshot(snapshot) && snapshot.rows.contains(row)
            && snapshot.selectedIDs.indices.contains(row.id)
            && snapshot.selectedIDs[row.id] == row.optionID
    }

    func loadSelectedLabels(request: SelectionReviewRequest?) async {
        guard let request, request == selectionReviewRequest,
              !Task.isCancelled else { return }
        invalidateKeyboardNavigation()
        let readID = UUID()
        activeSelectedLabelReadID = readID
        isLoadingSelectedLabels = !request.optionIDs.isEmpty
        selectedLabelsFailed = false
        resolvedSelectionReview = nil
        selectedLabelOptions = []
        defer {
            if activeSelectedLabelReadID == readID {
                activeSelectedLabelReadID = nil
                isLoadingSelectedLabels = false
            }
        }
        // An empty original selection must not become an unconstrained ID search.
        guard !request.optionIDs.isEmpty else {
            resolvedSelectionReview = request
            return
        }
        do {
            let result = try await searchService.searchRelationOptions(
                optionIds: request.optionIDs,
                spaceId: configuration.spaceId
            )
            guard request == selectionReviewRequest,
                  activeSelectedLabelReadID == readID, !Task.isCancelled else { return }
            // Ignore unrelated results. Missing or ambiguous labels remain
            // explicit original IDs, not inferred deletion or recovery.
            let requestedIDs = Set(request.optionIDs)
            selectedLabelOptions = result
                .filter { requestedIDs.contains($0.id) }
                .map { SelectPropertyOption(relation: $0) }
            resolvedSelectionReview = request
            selectedLabelsFailed = false
        } catch {
            guard request == selectionReviewRequest,
                  activeSelectedLabelReadID == readID, !Task.isCancelled else { return }
            selectedLabelOptions = []
            resolvedSelectionReview = nil
            selectedLabelsFailed = true
        }
    }

    @discardableResult
    private func setSelectedOnly(_ selectedOnly: Bool, from snapshot: SelectionReviewSnapshot) -> Bool {
        guard currentSelectionReviewSnapshot(snapshot),
              isShowingSelected != selectedOnly else { return false }
        invalidateKeyboardNavigation()
        isShowingSelected = selectedOnly
        selectionReviewRevision &+= 1
        retireSelectedLabelRead()
        return true
    }

    @discardableResult
    private func retrySelectedLabels(from snapshot: SelectionReviewSnapshot) -> Bool {
        guard snapshot.isShowingSelected, currentSelectionReviewSnapshot(snapshot) else { return false }
        selectionReviewRevision &+= 1
        retireSelectedLabelRead()
        // This read-only retry cannot clear the shared mutation uncertainty.
        return true
    }

    @discardableResult
    private func removeSelectedOption(
        _ row: SelectionReviewRow,
        from snapshot: SelectionReviewSnapshot
    ) -> Bool {
        guard canRemoveSelectedOption(row, from: snapshot) else { return false }
        return performMutation(
            validate: { self.currentSelectionReviewSnapshot(snapshot) },
            operation: {
                try await self.relationSelectedOptionsModel
                    .removeRelationOptionFromSelectedIfNeeded(row.optionID)
            },
            success: {}
        )
    }

    @discardableResult
    private func performCatalogAction(_ action: CatalogAction, from snapshot: SelectionReviewSnapshot) -> Bool {
        guard currentSelectionReviewSnapshot(snapshot), canMutate else { return false }
        if case .clear = action {
            return onClear()
        }
        guard !snapshot.isShowingSelected else { return false }
        // Boolean results here acknowledge only the local consumer route, never
        // native persistence, child creation or a durable service acknowledgement.
        switch action {
        case .select(let option):
            guard snapshot.catalogOptions.contains(option) else { return false }
            return optionSelected(option.id)
        case .edit(let option):
            guard snapshot.catalogOptions.contains(option) else { return false }
            onOptionEdit(option)
        case .duplicate(let option):
            guard snapshot.catalogOptions.contains(option) else { return false }
            onOptionDuplicate(option)
        case .delete(let option):
            guard snapshot.catalogOptions.contains(option) else { return false }
            onOptionDelete(option)
        case .deleteOffsets(let offsets):
            guard !offsets.isEmpty,
                  offsets.allSatisfy(snapshot.catalogOptions.indices.contains) else { return false }
            requestDeletion(offsets.sorted().map { snapshot.catalogOptions[$0] })
        case .create(let title):
            onCreate(with: title)
        case .clear:
            return false // Handled above without changing the original clear.
        }
        return true
    }

    private func currentSelectionReviewSnapshot(_ snapshot: SelectionReviewSnapshot) -> Bool {
        guard snapshot.ownerID == selectionReviewOwnerID,
              let id = snapshot.readerID, currentReader(id), hasSelectedSnapshot,
              snapshot.parentID == workflow.parentID else { return false }
        return snapshot == selectionReviewSnapshot
    }

    private func selectionMembershipWillChange(to ids: [String]) {
        // Keyboard witnesses retain the producer's exact bytes. Canonically
        // equivalent String values may still replace an opaque selected ID.
        if !hasSelectedSnapshot
            || ids.map({ Array($0.utf8) }) != selectedOptionsIds.map({ Array($0.utf8) }) {
            invalidateKeyboardNavigation()
        }
        guard !hasSelectedSnapshot || ids != selectedOptionsIds else { return }
        selectedMembershipRevision &+= 1
        retireSelectedLabelRead()
    }

    private func retireSelectedLabelRead() {
        activeSelectedLabelReadID = nil
        isLoadingSelectedLabels = false
        selectedLabelsFailed = false
        resolvedSelectionReview = nil
        selectedLabelOptions = []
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
