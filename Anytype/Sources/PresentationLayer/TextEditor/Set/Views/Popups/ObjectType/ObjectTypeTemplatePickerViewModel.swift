import SwiftUI
import Foundation
import Services
import AnytypeCore
import AsyncAlgorithms
@preconcurrency import Combine

@MainActor
final class ObjectTypeTemplatePickerViewModel: ObservableObject {
    @Published var templates = [TemplatePreviewViewModel]() {
        didSet {
            catalogRevision &+= 1
            keyboardFocus = nil
        }
    }
    @Published private(set) var catalogQuery = ""
    private var catalogQueryRevision: UInt64 = 0
    private var catalogRevision: UInt64 = 0
    @Published var templatesCount = 0
    @Published var toastBarData: ToastBarData?
    @Published var isEditing = false {
        didSet { if oldValue != isEditing { keyboardFocus = nil } }
    }
    @Published private(set) var presentationID: UUID?
    @Published private(set) var isLoadingTemplates = false
    @Published private(set) var isPerformingOperation = false
    @Published private(set) var operationFailure: OperationFailure?

    enum OperationKind: Equatable {
        case create
        case duplicate
        case remove
        case setDefault
        case unsetDefault
    }

    struct OperationFailure: Identifiable {
        let id = UUID()
        let kind: OperationKind
        let message: String
    }

    var canEdit: Bool {
        document.permissions.canEditDetails
    }

    var canRetryOperation: Bool {
        guard let action = failedAction, operationFailure != nil,
              let presentation, isCurrent(presentation), !isPerformingOperation else { return false }
        return admitsMutation(action, in: presentation)
    }

    private weak var output: (any EditorSetModuleOutput)?
    private let document: any BaseDocumentProtocol
    private let templatesService: any TemplatesServiceProtocol
    private let templatesSubscription: any TemplatesSubscriptionServiceProtocol
    private var loggedOnAppear = false
    private var presentation: Presentation?
    private var requestedSubscriptionID: UUID?
    private var activeSubscription: SubscriptionRun?
    private var subscriptionTask: Task<Void, Never>?
    private var templatesObservation: AnyCancellable?
    private var permissionsObservation: AnyCancellable?
    private var lastDocumentDetails: ObjectDetails?
    private var lastRawTemplates: [ObjectDetails]?
    private var pendingMutation: Mutation?
    private var mutationTask: Task<Void, Never>?
    private var failedAction: MutationAction?

    private struct Presentation: Sendable {
        let id = UUID()
        let documentIdentity: ObjectIdentifier
        let objectID: String
        let spaceID: String
        let lifetime = ObjectTypeTemplatePickerReadLifetime()
    }

    private struct SubscriptionRun: Sendable {
        let id = UUID()
        let presentation: Presentation
        let lifetime = ObjectTypeTemplatePickerReadLifetime()
    }

    private enum MutationAction {
        case create
        case option(TemplateOptionAction, TemplatePreviewModel)

        var kind: OperationKind? {
            switch self {
            case .create: return .create
            case .option(.duplicate, _): return .duplicate
            case .option(.delete, _): return .remove
            case .option(.toggleIsDefault(let currentlyDefault), _):
                return currentlyDefault ? .unsetDefault : .setDefault
            case .option(.editTemplate, _): return nil
            }
        }
    }

    private struct Mutation {
        let id = UUID()
        let presentation: Presentation
        let action: MutationAction
    }

    private enum MutationResult {
        case created(String)
        case applied
    }

    private struct EmptyCreatedTemplateID: LocalizedError {
        var errorDescription: String? {
            "The template service returned an empty template identifier."
        }
    }

    convenience init(document: any BaseDocumentProtocol, output: any EditorSetModuleOutput) {
        self.init(
            document: document,
            output: output,
            templatesService: Container.shared.templatesService(),
            templatesSubscription: Container.shared.templatesSubscription()
        )
    }

    // The same original model and protocol boundaries are used by production and component fixtures.
    init(
        document: any BaseDocumentProtocol,
        output: any EditorSetModuleOutput,
        templatesService: any TemplatesServiceProtocol,
        templatesSubscription: any TemplatesSubscriptionServiceProtocol
    ) {
        self.document = document
        self.output = output
        self.templatesService = templatesService
        self.templatesSubscription = templatesSubscription
    }

    deinit {
        presentation?.lifetime.retire()
        activeSubscription?.lifetime.retire()
        // A submitted mutation is intentionally not cancelled. Its original service call owns its return.
    }

    func onAppear() {
        if !loggedOnAppear {
            AnytypeAnalytics.instance().logScreenTypeTemplateSelector()
            loggedOnAppear = true
        }
        guard presentation == nil else { return }
        let next = Presentation(
            documentIdentity: ObjectIdentifier(document),
            objectID: document.objectId,
            spaceID: document.spaceId
        )
        presentation = next
        presentationID = next.id
        isLoadingTemplates = true
        isEditing = false
        operationFailure = nil
        failedAction = nil
    }

    func onDisappear() {
        guard let presentation else { return }
        retirePresentation(presentation)
    }

    func setupSubscriptions() async {
        // A task cancelled before entry has not acquired a presentation or read lifetime.
        guard !Task.isCancelled else { return }
        guard let presentation else { return }
        guard isCurrent(presentation) else {
            retirePresentation(presentation)
            return
        }
        requestedSubscriptionID = presentation.id
        startSubscriptionIfNeeded()
        await withTaskCancellationHandler {
            await presentation.lifetime.waitUntilRetired()
        } onCancel: { [weak self] in
            // The gate closes synchronously; queued publisher deliveries cannot beat the MainActor cleanup.
            presentation.lifetime.retire()
            Task { @MainActor [weak self] in
                self?.retirePresentation(presentation)
            }
        }
    }

    func onTemplateTap(model: TemplatePreviewModel) {
        onTemplateTap(model: model, presentationID: presentationID)
    }

    func onTemplateTap(model: TemplatePreviewModel, presentationID: UUID?) {
        guard let presentation = currentPresentation(matching: presentationID),
              !isPerformingOperation else { return }
        switch model.mode {
        case .installed:
            guard isCurrentRow(model) else { return }
            // Browsing an installed template remains available on a read-only type.
            output?.onObjectTypeSingleTemplateTap(
                objectId: presentation.objectID,
                spaceId: presentation.spaceID,
                defaultTemplateId: model.mode.id
            )
        case .addTemplate:
            beginMutation(.create, in: presentation)
        }
    }

    func onAddTemplateTap() {
        onAddTemplateTap(presentationID: presentationID)
    }

    func onAddTemplateTap(presentationID: UUID?) {
        guard let presentation = currentPresentation(matching: presentationID) else { return }
        beginMutation(.create, in: presentation)
    }

    func onEditTap() {
        onEditTap(presentationID: presentationID)
    }

    func onEditTap(presentationID: UUID?) {
        guard currentPresentation(matching: presentationID) != nil,
              canEdit, !isPerformingOperation else { return }
        withAnimation(.snappy) { isEditing.toggle() }
    }

    func retryOperation(presentationID: UUID?) {
        guard let presentation = currentPresentation(matching: presentationID),
              operationFailure != nil, let failedAction else { return }
        beginMutation(failedAction, in: presentation)
    }

    func dismissOperationFailure(presentationID: UUID?) {
        guard currentPresentation(matching: presentationID) != nil else { return }
        operationFailure = nil
        failedAction = nil
    }


    // MARK: - Search and direct navigation of the original loaded catalog

    /// This is only a consumer/display correspondence. It grants no native authority.
    struct CatalogSnapshot: Equatable {
        let presentationID: UUID?
        let catalogRevision: UInt64
        let queryRevision: UInt64
        let query: [UInt8]
        let rowIDs: [[UInt8]]
        let rows: [TemplatePreviewModel]
    }

    var canSearchCatalog: Bool {
        guard let presentation else { return false }
        return isCurrent(presentation) && !isLoadingTemplates && !isPerformingOperation
    }

    var catalogHasQuery: Bool {
        !catalogQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    /// Preserve the original preview values/order and its explicit Add card.
    /// This searches only the original subscription's loaded rows (up to100).
    var catalogTemplates: [TemplatePreviewViewModel] {
        let query = catalogQuery.trimmingCharacters(in: .whitespacesAndNewlines)
        return templates.filter { row in
            guard case .installed(let template) = row.model.mode else { return true }
            return query.isEmpty || template.title.range(
                of: query, options: [.caseInsensitive, .diacriticInsensitive], locale: .current
            ) != nil
        }
    }

    var catalogMatchCount: Int {
        catalogTemplates.reduce(into: 0) { count, row in
            if case .installed = row.model.mode { count += 1 }
        }
    }

    var catalogSnapshot: CatalogSnapshot {
        CatalogSnapshot(
            presentationID: presentationID,
            catalogRevision: catalogRevision,
            queryRevision: catalogQueryRevision,
            query: Array(catalogQuery.utf8),
            rowIDs: templates.map { Array($0.id.utf8) },
            rows: templates.map(\.model)
        )
    }

    func setCatalogQuery(_ value: String, presentationID: UUID?) {
        guard currentPresentation(matching: presentationID) != nil,
              canSearchCatalog else { return }
        guard !catalogQuery.utf8.elementsEqual(value.utf8) else { return }
        catalogQueryRevision &+= 1
        catalogQuery = value
        // No selection, subscription, write or failure state is changed.
    }

    func onCatalogTemplateTap(model: TemplatePreviewModel, from snapshot: CatalogSnapshot) {
        guard canSearchCatalog, snapshot == catalogSnapshot,
              catalogTemplates.contains(where: {
                  $0.id.utf8.elementsEqual(model.id.utf8) && $0.model == model
              }) else { return }
        onTemplateTap(model: model, presentationID: snapshot.presentationID)
    }


    // MARK: - Keyboard navigation of the original rendered catalog

    enum KeyboardCommand { case previous, next, activate }
    typealias KeyboardRowID = [UInt8]

    struct KeyboardSnapshot: Equatable {
        let owner: ObjectIdentifier
        let catalog: CatalogSnapshot
        let rows: [TemplatePreviewModel]
    }

    private struct KeyboardFocus: Equatable {
        let snapshot: KeyboardSnapshot
        let id: KeyboardRowID
    }

    @Published private var keyboardFocus: KeyboardFocus?
    private var handlingKeyboardCommand = false

    var canNavigateCatalogWithKeyboard: Bool { canSearchCatalog && !isEditing }

    var keyboardFocusID: KeyboardRowID? {
        guard let focus = keyboardFocus,
              isCurrentKeyboardSnapshot(focus.snapshot),
              let row = focus.snapshot.rows.first(where: { Array($0.id.utf8) == focus.id }),
              keyboardRowIsAvailable(row) else { return nil }
        return focus.id
    }

    func keyboardSnapshot(
        catalog: CatalogSnapshot, renderedRows: [TemplatePreviewModel]
    ) -> KeyboardSnapshot? {
        let snapshot = KeyboardSnapshot(
            owner: ObjectIdentifier(self), catalog: catalog, rows: renderedRows
        )
        return isCurrentKeyboardSnapshot(snapshot) ? snapshot : nil
    }

    func keyboardFocusDidChange(isFocused: Bool, snapshot: KeyboardSnapshot?) {
        // The View reads its live focus binding. Clear only this exact witness,
        // including while the original overlay is temporarily unable to act.
        guard !isFocused, let snapshot, snapshot.owner == ObjectIdentifier(self),
              keyboardFocus?.snapshot == snapshot else { return }
        keyboardFocus = nil
    }

    /// Clearing a local target does not require native action admission. Its render must still be current.
    func keyboardFocusDidChange(
        isFocused: Bool, snapshot: KeyboardSnapshot?,
        from catalog: CatalogSnapshot, owner: ObjectIdentifier
    ) {
        guard !isFocused, owner == ObjectIdentifier(self),
              let renderedPresentation = catalog.presentationID,
              renderedPresentation == presentationID, catalog == catalogSnapshot,
              let focus = keyboardFocus, focus.snapshot.owner == owner,
              focus.snapshot.catalog == catalog else { return }
        if let snapshot, snapshot != focus.snapshot { return }
        keyboardFocus = nil
    }

    @discardableResult
    func handleKeyboardCommand(
        _ command: KeyboardCommand, snapshot: KeyboardSnapshot,
        isFocused: () -> Bool, scroll: (KeyboardRowID) -> Void
    ) -> Bool {
        guard !handlingKeyboardCommand else { return false }
        handlingKeyboardCommand = true
        defer { handlingKeyboardCommand = false }
        guard isFocused(), isCurrentKeyboardSnapshot(snapshot) else { return false }

        if case .activate = command {
            guard let focus = keyboardFocus, focus.snapshot == snapshot,
                  let row = snapshot.rows.first(where: { Array($0.id.utf8) == focus.id }),
                  keyboardRowIsAvailable(row) else { return false }
            // Consume before publication or the original output can reenter.
            keyboardFocus = nil
            guard isFocused(), isCurrentKeyboardSnapshot(snapshot),
                  keyboardFocus == nil, keyboardRowIsAvailable(row) else { return false }
            onCatalogTemplateTap(model: row, from: snapshot.catalog)
            return true
        }

        let rows = snapshot.rows.filter { keyboardRowIsAvailable($0) }
        guard !rows.isEmpty else { return false }
        let old = keyboardFocus.flatMap { $0.snapshot == snapshot ? $0.id : nil }
        let index = old.flatMap { target in rows.firstIndex { Array($0.id.utf8) == target } }
        let next: Int
        switch command {
        case .next: next = index.map { min($0 + 1, rows.count - 1) } ?? 0
        case .previous: next = index.map { max($0 - 1, 0) } ?? (rows.count - 1)
        case .activate: return false
        }
        let id = Array(rows[next].id.utf8)
        if old == id { return true }
        keyboardFocus = KeyboardFocus(snapshot: snapshot, id: id)
        return scrollKeyboardFocus(id, snapshot: snapshot, isFocused: isFocused, scroll: scroll)
    }

    @discardableResult
    func scrollKeyboardFocus(
        _ id: KeyboardRowID, snapshot: KeyboardSnapshot,
        isFocused: () -> Bool, scroll: (KeyboardRowID) -> Void
    ) -> Bool {
        guard isFocused(), isCurrentKeyboardSnapshot(snapshot),
              keyboardFocus?.snapshot == snapshot, keyboardFocus?.id == id,
              let row = snapshot.rows.first(where: { Array($0.id.utf8) == id }),
              keyboardRowIsAvailable(row) else { return false }
        scroll(id)
        return true
    }

    private func isCurrentKeyboardSnapshot(_ snapshot: KeyboardSnapshot) -> Bool {
        guard canNavigateCatalogWithKeyboard, snapshot.owner == ObjectIdentifier(self),
              snapshot.catalog == catalogSnapshot,
              snapshot.rows == catalogTemplates.map(\.model),
              snapshot.rows.map({ Array($0.id.utf8) }) == catalogTemplates.map({ Array($0.id.utf8) }),
              !snapshot.rows.isEmpty else { return false }
        let ids = snapshot.rows.map { Array($0.id.utf8) }
        return ids.allSatisfy { !$0.isEmpty } && Set(ids).count == ids.count
    }

    private func keyboardRowIsAvailable(_ row: TemplatePreviewModel) -> Bool {
        switch row.mode {
        case .installed: return isCurrentRow(row)
        case .addTemplate: return canEdit
        }
    }

    // MARK: - Original operation admission

    private func beginMutation(_ action: MutationAction, in presentation: Presentation) {
        guard !isPerformingOperation, pendingMutation == nil,
              admitsMutation(action, in: presentation) else { return }
        let request = Mutation(presentation: presentation, action: action)
        pendingMutation = request
        isPerformingOperation = true
        operationFailure = nil
        failedAction = nil
        toastBarData = nil
        mutationTask = Task { @MainActor [weak self] in
            guard let self else { return }
            // A tap can be retired or lose permission before this Task first enters the original service.
            guard pendingMutation?.id == request.id,
                  admitsMutation(request.action, in: request.presentation) else {
                finishMutationWithoutPublication(request)
                return
            }
            do {
                let result: MutationResult
                switch request.action {
                case .create:
                    let id = try await templatesService.createTemplateFromObjectType(
                        objectTypeId: request.presentation.objectID,
                        spaceId: request.presentation.spaceID
                    )
                    guard !id.isEmpty else { throw EmptyCreatedTemplateID() }
                    result = .created(id)
                case .option(let option, let row):
                    switch option {
                    case .delete:
                        try await templatesService.deleteTemplate(templateId: row.id)
                    case .duplicate:
                        try await templatesService.cloneTemplate(blockId: row.id)
                    case .toggleIsDefault(let currentlyDefault):
                        try await templatesService.setTemplateAsDefaultForType(
                            objectTypeId: request.presentation.objectID,
                            templateId: currentlyDefault ? "" : row.id
                        )
                    case .editTemplate:
                        finishMutationWithoutPublication(request)
                        return
                    }
                    result = .applied
                }
                completeMutation(request, result: result)
            } catch {
                failMutation(request, error: error)
            }
        }
    }

    private func admitsMutation(_ action: MutationAction, in presentation: Presentation) -> Bool {
        guard isCurrent(presentation), canEdit else { return false }
        switch action {
        case .create:
            return true
        case .option(let option, let row):
            guard case .installed = row.mode, isCurrentRow(row),
                  row.contextualMenuOptions.contains(option) else { return false }
            switch option {
            case .delete, .duplicate:
                return true
            case .toggleIsDefault(let currentlyDefault):
                // The original document can already hold a newer default before the throttled row refresh.
                guard let details = document.details, details.id == presentation.objectID else { return false }
                return (details.defaultTemplateId == row.id) == currentlyDefault
            case .editTemplate:
                return false
            }
        }
    }

    private func isCurrentRow(_ row: TemplatePreviewModel) -> Bool {
        guard case .installed = row.mode, !row.id.isEmpty else { return false }
        let matches = templates.filter { $0.id == row.id }
        return matches.count == 1 && matches[0].model == row
    }

    private func finishMutationWithoutPublication(_ request: Mutation) {
        guard pendingMutation?.id == request.id else { return }
        pendingMutation = nil
        mutationTask = nil
        isPerformingOperation = false
    }

    private func completeMutation(_ request: Mutation, result: MutationResult) {
        guard pendingMutation?.id == request.id else { return }
        // Keep the request reserved through synchronous feedback/output callbacks as well.
        defer { finishMutationWithoutPublication(request) }
        guard isCurrent(request.presentation) else { return }
        switch result {
        case .created(let id):
            AnytypeAnalytics.instance().logTemplateCreate(objectType: .object(typeId: request.presentation.objectID))
            toastBarData = ToastBarData(Loc.Templates.Popup.WasAddedTo.title(document.details?.title ?? ""))
            guard isCurrent(request.presentation) else {
                toastBarData = nil
                return
            }
            output?.onObjectTypeSingleTemplateTap(
                objectId: request.presentation.objectID,
                spaceId: request.presentation.spaceID,
                defaultTemplateId: id
            )
        case .applied:
            guard case .option(let option, let row) = request.action else { return }
            switch option {
            case .delete:
                toastBarData = ToastBarData(Loc.Templates.Popup.removed)
            case .duplicate:
                toastBarData = ToastBarData(Loc.Templates.Popup.duplicated)
            case .toggleIsDefault(let currentlyDefault):
                toastBarData = ToastBarData(currentlyDefault ? Loc.unsetAsDefault : Loc.Templates.Popup.default)
            case .editTemplate:
                return
            }
            guard isCurrent(request.presentation) else {
                toastBarData = nil
                return
            }
            handleAnalytics(option: option, templateViewModel: row)
        }
    }

    private func failMutation(_ request: Mutation, error: Error) {
        guard pendingMutation?.id == request.id else { return }
        defer { finishMutationWithoutPublication(request) }
        guard isCurrent(request.presentation), let kind = request.action.kind else { return }
        failedAction = request.action
        operationFailure = OperationFailure(kind: kind, message: error.localizedDescription)
        if !isCurrent(request.presentation) {
            operationFailure = nil
            failedAction = nil
        }
    }

    // MARK: - One original subscription instance, drained before reuse

    private func startSubscriptionIfNeeded() {
        guard activeSubscription == nil,
              let presentation, requestedSubscriptionID == presentation.id,
              isCurrent(presentation) else { return }
        let run = SubscriptionRun(presentation: presentation)
        activeSubscription = run
        let service = templatesSubscription
        subscriptionTask = Task { @MainActor [weak self, service, run] in
            guard self?.admitRead(run) == true else {
                self?.finishSubscription(run)
                return
            }
            let publisher = await service.startSubscription(
                objectType: run.presentation.objectID,
                spaceId: run.presentation.spaceID,
                update: nil
            )
            if self?.installObservations(publisher, for: run) != true {
                run.lifetime.retire()
            }
            await run.lifetime.waitUntilRetired()
            self?.removeObservations(for: run)
            // This return, not cancellation or disappearance, allows the next start on this instance.
            await service.stopSubscription()
            self?.finishSubscription(run)
        }
    }

    private func mayStart(_ run: SubscriptionRun) -> Bool {
        activeSubscription?.id == run.id
            && !run.lifetime.isRetired
            && requestedSubscriptionID == run.presentation.id
            && isCurrent(run.presentation)
    }

    private func admitRead(_ run: SubscriptionRun) -> Bool {
        guard mayStart(run) else {
            if presentation?.id == run.presentation.id, !isCurrent(run.presentation) {
                retirePresentation(run.presentation)
            }
            return false
        }
        return true
    }

    private func installObservations(
        _ publisher: AnyPublisher<[ObjectDetails], Never>,
        for run: SubscriptionRun
    ) -> Bool {
        guard admitRead(run) else { return false }
        templatesObservation = document.detailsPublisher
            .combineLatest(publisher)
            .throttle(for: .milliseconds(300), scheduler: RunLoop.main, latest: true)
            .sink(receiveCompletion: { [weak self] _ in
                Task { @MainActor [weak self] in self?.subscriptionFinishedPublishing(run) }
            }, receiveValue: { [weak self] details, rawTemplates in
                Task { @MainActor [weak self] in
                    self?.receiveTemplates(details: details, rawTemplates: rawTemplates, for: run)
                }
            })
        permissionsObservation = document.permissionsPublisher
            .removeDuplicates()
            .sink { [weak self] _ in
                Task { @MainActor [weak self] in self?.receivePermissions(for: run) }
            }
        receivePermissions(for: run)
        return true
    }

    private func receiveTemplates(
        details: ObjectDetails,
        rawTemplates: [ObjectDetails],
        for run: SubscriptionRun
    ) {
        guard admitRead(run), details.id == run.presentation.objectID else { return }
        lastDocumentDetails = details
        lastRawTemplates = rawTemplates
        isLoadingTemplates = false
        buildTemplates(documentDetails: details, rawTemplates: rawTemplates, presentation: run.presentation)
    }

    private func receivePermissions(for run: SubscriptionRun) {
        guard admitRead(run) else { return }
        objectWillChange.send()
        if !canEdit { isEditing = false }
        guard let details = lastDocumentDetails, let rawTemplates = lastRawTemplates else { return }
        buildTemplates(documentDetails: details, rawTemplates: rawTemplates, presentation: run.presentation)
    }

    private func subscriptionFinishedPublishing(_ run: SubscriptionRun) {
        guard activeSubscription?.id == run.id else { return }
        if requestedSubscriptionID == run.presentation.id {
            requestedSubscriptionID = nil
        }
        if presentation?.id == run.presentation.id {
            isLoadingTemplates = false
        }
        run.lifetime.retire()
    }

    private func removeObservations(for run: SubscriptionRun) {
        guard activeSubscription?.id == run.id else { return }
        templatesObservation = nil
        permissionsObservation = nil
    }

    private func finishSubscription(_ run: SubscriptionRun) {
        guard activeSubscription?.id == run.id else { return }
        activeSubscription = nil
        subscriptionTask = nil
        startSubscriptionIfNeeded()
    }

    private func retirePresentation(_ retired: Presentation) {
        retired.lifetime.retire()
        if requestedSubscriptionID == retired.id { requestedSubscriptionID = nil }
        if let run = activeSubscription, run.presentation.id == retired.id {
            removeObservations(for: run)
            run.lifetime.retire()
        }
        guard presentation?.id == retired.id else { return }
        presentation = nil
        presentationID = nil
        isLoadingTemplates = false
        isEditing = false
        operationFailure = nil
        failedAction = nil
        toastBarData = nil
        templates = []
        templatesCount = 0
        lastDocumentDetails = nil
        lastRawTemplates = nil
        // pendingMutation/isPerformingOperation remain reserved until the original call returns.
    }

    private func currentPresentation(matching id: UUID?) -> Presentation? {
        guard let presentation, presentation.id == id else { return nil }
        guard isCurrent(presentation) else {
            retirePresentation(presentation)
            return nil
        }
        return presentation
    }

    private func isCurrent(_ candidate: Presentation) -> Bool {
        presentation?.id == candidate.id
            && presentationID == candidate.id
            && !candidate.lifetime.isRetired
            && ObjectIdentifier(document) == candidate.documentIdentity
            && document.objectId == candidate.objectID
            && document.spaceId == candidate.spaceID
            && document.isOpened
    }

    // Adding ephemeral Blank template and create new template button
    private func buildTemplates(
        documentDetails: ObjectDetails,
        rawTemplates: [ObjectDetails],
        presentation: Presentation
    ) {
        var templates = [TemplatePreviewModel]()

        let middlewareTemplates = rawTemplates.map { details in
            let isDefault = details.id == documentDetails.defaultTemplateId
            let decoration: TemplateDecoration? = isDefault ? .defaultBadge : nil
            return TemplatePreviewModel(objectDetails: details, context: .type, isDefault: isDefault, decoration: decoration)
        }

        templates += middlewareTemplates
        guard isCurrent(presentation) else { return }
        templatesCount = middlewareTemplates.count
        guard isCurrent(presentation) else {
            templatesCount = 0
            return
        }

        if document.permissions.canEditDetails {
            templates.append(TemplatePreviewModel(mode: .addTemplate, context: .type, alignment: .center))
        }

        withAnimation(self.templates.isNotEmpty ? .snappy : nil) {
            self.templates = templates.map { model in
                TemplatePreviewViewModel(
                    model: model,
                    onOptionSelection: { [weak self] option in
                        guard let self,
                              let current = currentPresentation(matching: presentation.id) else { return }
                        beginMutation(.option(option, model), in: current)
                    }
                )
            }
        }
        // Published-property observers can synchronously retire this presentation.
        if !isCurrent(presentation) {
            self.templates = []
            templatesCount = 0
        }
    }

    private func handleAnalytics(option: TemplateOptionAction, templateViewModel: TemplatePreviewModel) {
        guard case let .installed(templateModel) = templateViewModel.mode else {
            return
        }
        
        let objectType: AnalyticsObjectType = templateModel.isBundled ? .object(typeId: templateModel.id) : .custom
        
        switch option {
        case .editTemplate:
            AnytypeAnalytics.instance().logTemplateEditing(objectType: objectType, route: .type)
        case .delete:
            AnytypeAnalytics.instance().logMoveToBin(true)
        case .duplicate:
            AnytypeAnalytics.instance().logTemplateDuplicate(objectType: objectType, route: .type)
        case .toggleIsDefault:
            AnytypeAnalytics.instance().logChangeDefaultTemplate(objectType: objectType, route: .type)
        }
    }
}

/// A read-consumer wake-up gate, not a native subscription, writer or replacement service.
/// It is safe to retire synchronously from task cancellation and deinit; continuations resume unlocked.
private final class ObjectTypeTemplatePickerReadLifetime: @unchecked Sendable {
    private let lock = NSLock()
    private var retired = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    var isRetired: Bool { lock.withLock { retired } }

    func waitUntilRetired() async {
        await withCheckedContinuation { continuation in
            let resumeNow = lock.withLock {
                if retired { return true }
                waiters.append(continuation)
                return false
            }
            if resumeNow { continuation.resume() }
        }
    }

    func retire() {
        let pending = lock.withLock {
            guard !retired else { return [CheckedContinuation<Void, Never>]() }
            retired = true
            let pending = waiters
            waiters.removeAll()
            return pending
        }
        for waiter in pending { waiter.resume() }
    }
}
