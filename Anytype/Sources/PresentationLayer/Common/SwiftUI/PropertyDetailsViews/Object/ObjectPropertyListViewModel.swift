import Foundation
import Combine
import Services
import SwiftUI

struct ObjectPropertyTypeItem {
    let name: String
    let isSelected: Bool
}

/// A value comparison of the actual incoming original module data. It does not
/// confer native authority; it prevents State from silently retaining old filters
/// or resolved readonly rows when its caller supplies a different input.
struct ObjectPropertyListInput: Equatable {
    let scope: ObjectPropertyListWorkflow.Scope
    let interactorType: ObjectIdentifier
    let typeIDs: [[UInt8]]
    let preloaded: [ObjectPropertyOption]?
    let rawPreloadedIDs: [[UInt8]]?
    let rawPreloadedSpaces: [[[UInt8]]]?

    @MainActor
    init(_ data: ObjectPropertyListData) {
        scope = ObjectPropertyListWorkflow.Scope(data.configuration)
        interactorType = ObjectIdentifier(type(of: data.interactor))
        typeIDs = data.interactor.limitedObjectTypes.map { Array($0.id.utf8) }
        preloaded = data.preloadedReadOnlyOptions
        rawPreloadedIDs = preloaded?.map { Array($0.id.utf8) }
        rawPreloadedSpaces = preloaded?.map {
            [Array(($0.screenData?.spaceId ?? "").utf8),
             Array(($0.objectScreenData?.spaceId ?? "").utf8)]
        }
    }
}

/// Correspondence of the existing consumer and its real confirmation sheet.
/// This is not a native owner, account lease, recovery model or dispatch binding.
@MainActor
@Observable
final class ObjectPropertyListWorkflow {
    struct Scope: Equatable {
        let object: [UInt8]
        let space: [UInt8]
        let relation: [UInt8]
        let editable: Bool
        let single: Bool

        init(_ configuration: PropertyModuleConfiguration) {
            object = Array(configuration.objectId.utf8)
            space = Array(configuration.spaceId.utf8)
            relation = Array(configuration.relationKey.utf8)
            editable = configuration.isEditable
            single = configuration.selectionMode == .single
        }

        var hasIdentity: Bool { !object.isEmpty && !space.isEmpty && !relation.isEmpty }
    }

    enum Operation: Equatable {
        case select
        case clear
        case duplicate
        case archive
    }

    let scope: Scope
    let managedByCoordinator: Bool
    @ObservationIgnored private let input: ObjectPropertyListInput?
    private(set) var parentVisible = false
    private(set) var isRetired = false
    private(set) var confirmationID: UUID?
    private(set) var confirmationVisible = false
    private(set) var confirmationDecision: Bool?
    private(set) var operationID: UUID?
    private(set) var operation: Operation?
    private(set) var hasUncertainOutcome = false
    private(set) var operationError: String?
    private(set) var knownDuplicateID: String?
    private(set) var knownArchivedID: String?
    private(set) var originalOperationReturned = false

    @ObservationIgnored
    private var continuation: (id: UUID, body: () -> Bool)?
    @ObservationIgnored
    private var resumingContinuation = false

    init(
        configuration: PropertyModuleConfiguration,
        input: ObjectPropertyListInput? = nil,
        managedByCoordinator: Bool = false
    ) {
        scope = Scope(configuration)
        self.input = input
        self.managedByCoordinator = managedByCoordinator
    }

    func inputDidChange(_ newInput: ObjectPropertyListInput) {
        if newInput.scope != scope || (input != nil && input != newInput) { retire() }
    }

    var isWorking: Bool { operationID != nil }
    var canPublish: Bool { !isRetired && parentVisible && confirmationID == nil }
    var canAdmit: Bool {
        canPublish && scope.hasIdentity && scope.editable && !isWorking
            && !hasUncertainOutcome && continuation == nil && !resumingContinuation
    }

    func configurationDidChange(_ configuration: PropertyModuleConfiguration) {
        if Scope(configuration) != scope { retire() }
    }

    func parentDidAppear(configuration: PropertyModuleConfiguration) {
        configurationDidChange(configuration)
        guard !isRetired else { return }
        parentVisible = true
        resumeContinuation()
    }

    func parentDidDisappear() {
        parentVisible = false
        // An admitted native write is retained by its original consumer.
    }

    func retire() {
        isRetired = true
        parentVisible = false
        continuation = nil
        // Never cancel an admitted operation or clear its uncertain outcome.
    }

    func beginConfirmation() -> UUID? {
        guard canAdmit else { return nil }
        let id = UUID()
        confirmationID = id
        confirmationVisible = false
        confirmationDecision = nil
        return id
    }

    func confirmationDidAppear(id: UUID) {
        guard !isRetired, confirmationID == id, confirmationDecision == nil else { return }
        confirmationVisible = true
    }

    func confirmationDidDisappear(id: UUID) {
        guard confirmationID == id else { return }
        confirmationVisible = false
    }

    @discardableResult
    func answerConfirmation(id: UUID, confirmed: Bool) -> Bool {
        guard !isRetired, confirmationID == id, confirmationDecision == nil else { return false }
        guard managedByCoordinator ? confirmationVisible : parentVisible else { return false }
        confirmationDecision = confirmed
        return true
    }

    func confirmationDidDismiss(id: UUID) {
        guard confirmationID == id else { return }
        confirmationID = nil
        confirmationVisible = false
        confirmationDecision = nil
        resumeContinuation()
    }

    func beginOperation(_ kind: Operation, confirmation id: UUID? = nil) -> UUID? {
        guard !Task.isCancelled, !isRetired, scope.hasIdentity, scope.editable,
              !isWorking, !hasUncertainOutcome, continuation == nil, !resumingContinuation else { return nil }
        if let id {
            guard kind == .archive, confirmationID == id, confirmationDecision == true,
                  managedByCoordinator ? confirmationVisible : parentVisible else { return nil }
        } else {
            guard canAdmit else { return nil }
        }
        let id = UUID()
        operationID = id
        operation = kind
        operationError = nil
        knownDuplicateID = nil
        knownArchivedID = nil
        originalOperationReturned = false
        return id
    }

    func recordDuplicate(_ objectID: String, operation id: UUID) {
        guard operationID == id else { return }
        knownDuplicateID = objectID
    }

    func recordArchive(_ objectID: String, operation id: UUID) {
        guard operationID == id else { return }
        knownArchivedID = objectID
    }

    func finishOperation(id: UUID, error: Error?, continuation body: (() -> Bool)?) {
        guard operationID == id else { return }
        operationID = nil
        if let error {
            hasUncertainOutcome = true
            operationError = error.localizedDescription
            continuation = nil
        } else {
            originalOperationReturned = true
            if !isRetired, let body {
                continuation = (UUID(), body)
            }
        }
        resumeContinuation()
    }

    func resumeContinuation() {
        guard canPublish, !resumingContinuation, let pending = continuation else { return }
        continuation = nil
        resumingContinuation = true
        let consumed = pending.body()
        resumingContinuation = false
        if !consumed, !isRetired, continuation == nil {
            continuation = pending
        }
    }

    static func text(_ english: String, _ hebrew: String) -> String {
        Locale.preferredLanguages.first?.hasPrefix("he") == true ? hebrew : english
    }

    var outcomeNotice: String? {
        guard hasUncertainOutcome else { return nil }
        if knownArchivedID != nil {
            return Self.text(
                "The archive operation returned, but removal from this property could not be confirmed. Further changes are unavailable here. Closing does not undo the operation.",
                "פעולת ההעברה לארכיון חזרה, אך הסרת הקישור מהמאפיין לא אושרה. שינויים נוספים אינם זמינים כאן. סגירה אינה מבטלת את הפעולה."
            )
        }
        if knownDuplicateID != nil {
            return Self.text(
                "A copy was returned, but its link to this property could not be confirmed. No additional copy will be created here. Closing does not undo the operation.",
                "הוחזר מזהה של עותק, אך הקישור שלו למאפיין לא אושר. לא ייווצר כאן עותק נוסף. סגירה אינה מבטלת את הפעולה."
            )
        }
        return Self.text(
            "The change did not return a complete result. The property or object may already have changed. Further changes are unavailable here; a search retry does not confirm the write.",
            "לא התקבלה תוצאה מלאה לשינוי. ייתכן שהמאפיין או האובייקט כבר השתנו. שינויים נוספים אינם זמינים כאן; חיפוש נוסף אינו מאשר את הכתיבה."
        )
    }
}

@MainActor
@Observable
final class ObjectPropertyListViewModel {
    struct ReaderKey: Equatable {
        let presentation: UUID?
        let mayRead: Bool
    }

    struct SearchKey: Equatable {
        let presentation: UUID?
        let query: [UInt8]
        let selectionRevision: UInt64
        let retryRevision: UInt64
        let mayRead: Bool
    }

    /// Immutable rows and consumer correspondence captured when the actual
    /// View builds its delete closure. This value grants no native authority.
    struct DeletionSnapshot: Equatable {
        let search: SearchKey
        let options: [ObjectPropertyOption]
        let rawIDs: [[UInt8]]
        let rawSpaces: [[[UInt8]]]
        let mayDelete: Bool
    }

    private enum ConsumerError: LocalizedError {
        case invalidSearch
        case invalidDuplicate

        var errorDescription: String? {
            switch self {
            case .invalidSearch:
                return ObjectPropertyListWorkflow.text(
                    "The search returned ambiguous object identifiers. The previous results are retained.",
                    "החיפוש החזיר מזהי אובייקטים שאינם חד־משמעיים. התוצאות הקודמות נשמרו."
                )
            case .invalidDuplicate:
                return ObjectPropertyListWorkflow.text(
                    "The duplicate operation did not return a distinct object identifier.",
                    "פעולת השכפול לא החזירה מזהה נפרד של אובייקט."
                )
            }
        }
    }

    private(set) var selectedOptionsIds: [String] = []
    private(set) var options: [ObjectPropertyOption] = []
    private(set) var isEmpty = false
    var searchText = ""
    private(set) var isVisible = false
    private(set) var isSearching = false
    private(set) var searchError: String?
    private(set) var interactionError: String?
    private(set) var hasSelectionSnapshot = false

    let configuration: PropertyModuleConfiguration
    let workflow: ObjectPropertyListWorkflow

    @ObservationIgnored private let interactor: any ObjectPropertyListInteractorProtocol
    @ObservationIgnored private let inputSignature: ObjectPropertyListInput
    @ObservationIgnored private let relationSelectedOptionsModel: any PropertySelectedOptionsModelProtocol
    @ObservationIgnored private let preloadedReadOnlyOptions: [ObjectPropertyOption]?
    @ObservationIgnored private let serviceOverride: (any ObjectActionsServiceProtocol)?
    @ObservationIgnored @Injected(\.objectActionsService)
    private var objectActionsService: any ObjectActionsServiceProtocol
    @ObservationIgnored private weak var output: (any ObjectPropertyListModuleOutput)?

    private var presentationID: UUID?
    private var selectionRevision: UInt64 = 0
    private var retryRevision: UInt64 = 0
    @ObservationIgnored private var readerOwnerID: UUID?
    @ObservationIgnored private var readerStartID: UUID?
    @ObservationIgnored private var readerTask: Task<Void, Never>?
    @ObservationIgnored private var searchID: UUID?
    @ObservationIgnored private var qualifiedSearch: SearchKey?
    @ObservationIgnored private var mutationTask: Task<Void, Never>?
    @ObservationIgnored private var pendingDeletion: (id: UUID, option: ObjectPropertyOption)?

    init(
        data: ObjectPropertyListData,
        output: (any ObjectPropertyListModuleOutput)?,
        workflow: ObjectPropertyListWorkflow? = nil,
        selectedOptionsModel: (any PropertySelectedOptionsModelProtocol)? = nil,
        objectActionsService: (any ObjectActionsServiceProtocol)? = nil
    ) {
        configuration = data.configuration
        inputSignature = ObjectPropertyListInput(data)
        self.output = output
        interactor = data.interactor
        relationSelectedOptionsModel = selectedOptionsModel ?? data.relationSelectedOptionsModel
        preloadedReadOnlyOptions = data.preloadedReadOnlyOptions
        serviceOverride = objectActionsService
        self.workflow = workflow ?? ObjectPropertyListWorkflow(
            configuration: data.configuration, input: ObjectPropertyListInput(data)
        )
        self.workflow.inputDidChange(inputSignature)
    }

    private var configurationMatches: Bool {
        let scope = ObjectPropertyListWorkflow.Scope(configuration)
        return scope == workflow.scope
            && scope == ObjectPropertyListWorkflow.Scope(relationSelectedOptionsModel.config)
            && scope.hasIdentity
    }

    var readerKey: ReaderKey {
        ReaderKey(presentation: presentationID,
                  mayRead: isVisible && configurationMatches && workflow.canPublish)
    }

    var searchKey: SearchKey {
        SearchKey(
            presentation: presentationID,
            query: Array(searchText.utf8),
            selectionRevision: selectionRevision,
            retryRevision: retryRevision,
            mayRead: isVisible && configurationMatches && workflow.canPublish
                && !workflow.isWorking && (preloadedReadOnlyOptions != nil || hasSelectionSnapshot)
        )
    }

    var deletionSnapshot: DeletionSnapshot {
        let renderedOptions = options
        return DeletionSnapshot(
            search: searchKey,
            options: renderedOptions,
            rawIDs: renderedOptions.map { Array($0.id.utf8) },
            rawSpaces: renderedOptions.map {
                [Array(($0.screenData?.spaceId ?? "").utf8),
                 Array(($0.objectScreenData?.spaceId ?? "").utf8)]
            },
            mayDelete: canChangeOptions
        )
    }

    var canChangeOptions: Bool {
        isVisible && configurationMatches && configuration.isEditable
            && preloadedReadOnlyOptions == nil && workflow.canAdmit
            && hasSelectionSnapshot && qualifiedSearch == searchKey
            && !isSearching && searchError == nil
    }

    var canClear: Bool {
        isVisible && configurationMatches && configuration.isEditable
            && preloadedReadOnlyOptions == nil && workflow.canAdmit
            && hasSelectionSnapshot && !selectedOptionsIds.isEmpty
    }

    var canDisplaySelection: Bool {
        hasSelectionSnapshot && !workflow.isWorking && !workflow.hasUncertainOutcome
            && !isSearching && searchError == nil && qualifiedSearch == searchKey
    }

    var contextNotice: String? {
        guard !configurationMatches || workflow.isRetired else { return nil }
        return ObjectPropertyListWorkflow.text(
            "This property context is no longer current. No further change will be sent from this window.",
            "ההקשר של המאפיין אינו עדכני עוד. לא יישלח שינוי נוסף מהחלון הזה."
        )
    }

    func presentationDidAppear() {
        guard configurationMatches, !workflow.isRetired else { return }
        isVisible = true
        presentationID = UUID()
        if !workflow.managedByCoordinator {
            workflow.parentDidAppear(configuration: configuration)
        }
        if let preloadedReadOnlyOptions {
            options = preloadedReadOnlyOptions
            isEmpty = options.isEmpty
        }
        workflow.resumeContinuation()
    }

    func presentationDidDisappear() {
        isVisible = false
        presentationID = nil
        readerStartID = nil
        readerOwnerID = nil
        hasSelectionSnapshot = false
        readerTask?.cancel()
        searchID = nil
        isSearching = false
        if !workflow.managedByCoordinator { workflow.parentDidDisappear() }
        // mutationTask is intentionally never cancelled. An awaiting caller's
        // cancellation is not native drain in the original Invocation contract.
    }

    func resumePresentation() {
        workflow.resumeContinuation()
    }

    func startSelectedOptionsSubscription() async {
        await startSelectedOptionsSubscription(readerKey)
    }

    func startSelectedOptionsSubscription(_ key: ReaderKey) async {
        guard key.mayRead, key == readerKey, !Task.isCancelled else { return }
        let start = UUID()
        readerStartID = start
        hasSelectionSnapshot = false
        if let previous = readerTask {
            previous.cancel()
            await previous.value
        }
        guard readerStartID == start, key == readerKey, key.mayRead,
              !Task.isCancelled else {
            if readerStartID == start { readerStartID = nil }
            return
        }

        let owner = UUID()
        readerOwnerID = owner
        let producer = relationSelectedOptionsModel
        let task = Task { @MainActor [weak self] in
            for await ids in producer.selectedOptionsIdsPublisher.values {
                guard !Task.isCancelled, let self,
                      self.readerOwnerID == owner, self.readerKey == key else { break }
                let changed = !self.hasSelectionSnapshot
                    || self.selectedOptionsIds.map { Array($0.utf8) } != ids.map { Array($0.utf8) }
                self.selectedOptionsIds = ids
                self.hasSelectionSnapshot = true
                if changed { self.selectionRevision &+= 1 }
            }
        }
        readerTask = task
        if readerStartID == start { readerStartID = nil }

        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
        if readerOwnerID == owner {
            readerOwnerID = nil
            readerTask = nil
            hasSelectionSnapshot = false
        }
    }

    func retrySearch() {
        guard isVisible, configurationMatches, workflow.canPublish, !workflow.isWorking else { return }
        retryRevision &+= 1
    }

    func searchTextChanged() async {
        await searchTextChanged(searchKey)
    }

    func searchTextChanged(_ key: SearchKey) async {
        guard key.mayRead, key == searchKey, !Task.isCancelled else { return }
        let id = UUID()
        searchID = id
        if let preloadedReadOnlyOptions {
            options = preloadedReadOnlyOptions
            searchError = nil
            qualifiedSearch = key
            isSearching = false
            isEmpty = options.isEmpty
            return
        }

        let query = searchText
        let selectedIDs = selectedOptionsIds
        isSearching = true
        searchError = nil
        isEmpty = false
        do {
            let selected = try await interactor.searchOptions(text: query, limitObjectIds: selectedIDs)
            guard isCurrentSearch(id: id, key: key) else { return }
            let raw = try await interactor.searchOptions(text: query, excludeObjectIds: selectedIDs)
            guard isCurrentSearch(id: id, key: key) else { return }
            let ordered = selected.reordered(by: selectedIDs) { $0.id }
            var result = ordered + raw
            if !configuration.isEditable {
                result = result.filter { option in
                    selectedIDs.contains { $0.utf8.elementsEqual(option.id.utf8) }
                }
            }
            guard result.allSatisfy({ !$0.id.isEmpty }),
                  Set(result.map(\.id)).count == result.count else { throw ConsumerError.invalidSearch }
            options = result
            qualifiedSearch = key
            isSearching = false
            isEmpty = result.isEmpty && query.isEmpty
        } catch {
            guard isCurrentSearch(id: id, key: key) else { return }
            isSearching = false
            searchError = error.localizedDescription
            isEmpty = false
        }
    }

    private func isCurrentSearch(id: UUID, key: SearchKey) -> Bool {
        !Task.isCancelled && searchID == id && key == searchKey && key.mayRead
    }

    func onClear() {
        guard canClear else { return }
        startMutation(.clear)
    }

    func onOpenAsObject(_ option: ObjectPropertyOption) {
        guard canOpen(option) else { return }
        output?.onObjectOpen(screenData: option.objectScreenData)
    }

    func onOpen(_ option: ObjectPropertyOption) {
        guard canOpen(option) else { return }
        output?.onObjectOpen(screenData: option.screenData)
    }

    private func canOpen(_ option: ObjectPropertyOption) -> Bool {
        isVisible && configurationMatches && workflow.canPublish
            && options.contains { $0.id.utf8.elementsEqual(option.id.utf8) && $0 == option }
    }

    func onObjectDuplicate(_ option: ObjectPropertyOption) {
        guard canChangeOptions, currentOption(option), !option.disableDuplication else { return }
        startMutation(.duplicate, option: option)
    }

    /// Convenience for immediate callers. A retained UI callback must pass the
    /// snapshot captured with its rendered rows, as the original View does.
    func onOptionDelete(with indexSet: IndexSet) {
        onOptionDelete(with: indexSet, snapshot: deletionSnapshot)
    }

    func onOptionDelete(with indexSet: IndexSet, snapshot: DeletionSnapshot) {
        guard !indexSet.isEmpty else { return }
        // Validate the complete rendered snapshot before interpreting any index.
        // A newer successful search cannot authorize an older row callback.
        guard snapshot == deletionSnapshot else {
            interactionError = ObjectPropertyListWorkflow.text(
                "The list has changed. Choose the object again before deleting it.",
                "הרשימה השתנתה. יש לבחור שוב את האובייקט לפני מחיקתו."
            )
            return
        }
        guard snapshot.mayDelete else { return }
        guard indexSet.count == 1, let index = indexSet.first,
              snapshot.options.indices.contains(index) else {
            interactionError = ObjectPropertyListWorkflow.text(
                "Choose one object at a time for this confirmation.",
                "יש לבחור אובייקט אחד בכל פעם לאישור הזה."
            )
            return
        }
        onOptionDelete(snapshot.options[index])
    }

    func onOptionDelete(_ option: ObjectPropertyOption) {
        guard canChangeOptions, currentOption(option), !option.disableDeletion,
              output != nil, pendingDeletion == nil,
              let id = workflow.beginConfirmation() else { return }
        interactionError = nil
        pendingDeletion = (id, option)
        output?.onDeleteTap { [weak self] accepted in
            self?.deletionAnswered(id: id, accepted: accepted)
        }
    }

    private func deletionAnswered(id: UUID, accepted: Bool) {
        guard let pending = pendingDeletion, pending.id == id else { return }
        pendingDeletion = nil
        if !workflow.managedByCoordinator {
            guard workflow.answerConfirmation(id: id, confirmed: accepted) else {
                workflow.confirmationDidDismiss(id: id)
                return
            }
        }
        if accepted, configurationMatches, configuration.isEditable,
           !pending.option.disableDeletion, preloadedReadOnlyOptions == nil {
            startMutation(.archive, option: pending.option, confirmation: id)
        }
        if !workflow.managedByCoordinator { workflow.confirmationDidDismiss(id: id) }
    }

    func optionSelected(_ option: ObjectPropertyOption) {
        if !configuration.isEditable {
            onOpen(option)
            return
        }
        guard canChangeOptions, currentOption(option) else { return }
        startMutation(.select, option: option)
    }

    private func currentOption(_ option: ObjectPropertyOption) -> Bool {
        !option.id.isEmpty
            && options.contains { $0.id.utf8.elementsEqual(option.id.utf8) && $0 == option }
    }

    func objectRelationTypeItems() -> [ObjectPropertyTypeItem]? {
        let typesNames = interactor.limitedObjectTypes.map { $0.displayName }
        
        guard typesNames.isNotEmpty else { return nil }
        
        var items = typesNames.enumerated().map { index, name in
            var separator = ","
            if typesNames.count - 1 == index {
                separator = ""
            }
            return ObjectPropertyTypeItem(name: name + separator, isSelected: true)
            
        }
        let title = typesNames.count == 1 ? Loc.Relation.ObjectType.Header.title : Loc.Relation.ObjectTypes.Header.title
        items.insert(
            ObjectPropertyTypeItem(
                name: title,
                isSelected: false
            ),
            at: 0
        )
        return items
    }
    
    private func startMutation(
        _ kind: ObjectPropertyListWorkflow.Operation,
        option: ObjectPropertyOption? = nil,
        confirmation: UUID? = nil
    ) {
        guard configurationMatches, configuration.isEditable, preloadedReadOnlyOptions == nil,
              !Task.isCancelled, mutationTask == nil,
              let id = workflow.beginOperation(kind, confirmation: confirmation) else { return }
        interactionError = nil
        let service = serviceOverride ?? objectActionsService
        let producer = relationSelectedOptionsModel

        // This Task inherits the actual caller's task-local context. It is
        // retained and is never detached or cancelled by a UI lifecycle callback.
        mutationTask = Task { @MainActor [self] in
            do {
                switch kind {
                case .clear:
                    try await producer.onClear()
                case .select:
                    guard let option else { throw ConsumerError.invalidSearch }
                    try await producer.optionSelected(option.id)
                case .duplicate:
                    guard let option else { throw ConsumerError.invalidSearch }
                    let duplicatedID = try await service.duplicate(objectId: option.id)
                    guard !duplicatedID.isEmpty,
                          !duplicatedID.utf8.elementsEqual(option.id.utf8) else {
                        throw ConsumerError.invalidDuplicate
                    }
                    workflow.recordDuplicate(duplicatedID, operation: id)
                    try await producer.optionSelected(duplicatedID)
                case .archive:
                    guard let option else { throw ConsumerError.invalidSearch }
                    try await service.setArchive(objectIds: [option.id], true)
                    workflow.recordArchive(option.id, operation: id)
                    try await producer.removeRelationOptionFromSelectedIfNeeded(option.id)
                }
                mutationTask = nil
                workflow.finishOperation(id: id, error: nil) { [weak self] in
                    guard let self else { return true }
                    guard self.isVisible, self.configurationMatches else { return false }
                    if kind == .archive, let option {
                        self.options.removeAll { $0.id.utf8.elementsEqual(option.id.utf8) }
                    }
                    self.retryRevision &+= 1
                    if kind == .select, self.configuration.selectionMode == .single {
                        self.output?.onClose()
                    }
                    return true
                }
            } catch {
                mutationTask = nil
                workflow.finishOperation(id: id, error: error, continuation: nil)
                // Optimistic selected IDs are not an authoritative recovery.
                // Keep the last rows and the known partial outcome; no retry.
            }
        }
    }
}
