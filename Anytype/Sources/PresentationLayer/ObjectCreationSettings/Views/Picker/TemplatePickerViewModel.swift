import Foundation
import Services
@preconcurrency import Combine
import SwiftUI

@MainActor
protocol TemplatePickerViewModuleOutput: AnyObject, ObjectSettingsCoordinatorOutput {
    func onTemplatesChanged(_ templates: [ObjectDetails], completion: ([TemplatePickerData]) -> Void)
    func selectionOptionsView(_ provider: some OptionsItemProvider) -> AnyView
    func onClose()
}

struct TemplatePickerViewModelData {
    enum Mode {
        case objectTemplate(objectId: String)
        case typeTemplate
    }

    let mode: Mode
    let typeId: String?
    let spaceId: String
    let defaultTemplateId: String?

    var objectId: String? {
        switch mode {
        case .objectTemplate(let objectId):
            return objectId
        case .typeTemplate:
            return nil
        }
    }
}

/// Original input correspondence only; this does not grant native authority.
struct TemplatePickerInput: Equatable {
    let object: [UInt8]?
    let type: [UInt8]?
    let space: [UInt8]
    let defaultTemplate: [UInt8]?

    init(_ data: TemplatePickerViewModelData) {
        object = data.objectId.map { Array($0.utf8) }
        type = data.typeId.map { Array($0.utf8) }
        space = Array(data.spaceId.utf8)
        defaultTemplate = data.defaultTemplateId.map { Array($0.utf8) }
    }

    var hasIdentity: Bool {
        !space.isEmpty && type?.isEmpty == false && object?.isEmpty != true
    }
}

@MainActor
final class TemplatePickerViewModel: ObservableObject, OptionsItemProvider {
    struct TemplateID: Hashable {
        let object: [UInt8]
        let space: [UInt8]

        init(_ object: ObjectDetails) {
            self.object = Array(object.id.utf8)
            space = Array(object.spaceId.utf8)
        }
    }

    struct ReaderKey: Equatable {
        let model: UUID
        let view: UInt64
        let reload: UInt64
        let mayRead: Bool
    }

    struct SelectionSnapshot: Equatable {
        let reader: ReaderKey
        let catalog: UInt64
        let ids: [TemplateID]
    }

    struct ApplyIntent: Equatable {
        let selection: SelectionSnapshot
        let template: TemplateID
        let mayApply: Bool
    }

    struct SettingsKey: Hashable {
        let model: UUID
        let view: UInt64
        let template: TemplateID
    }

    /// Its native start/stop task is retained and never cancelled. Only the
    /// Combine consumption task is cancellable; stop returns before replacement.
    @MainActor
    private final class ReaderRun {
        let id = UUID()
        let key: ReaderKey
        var retired = false
        var task: Task<Void, Never>?
        var valuesTask: Task<Void, Never>?

        init(key: ReaderKey) { self.key = key }

        func retire() {
            retired = true
            valuesTask?.cancel()
        }
    }

    let identity = UUID()
    let presentation: TemplatePickerPresentation

    @Published private(set) var items = [Item]() {
        didSet { keyboardFocus = nil }
    }
    @Published private(set) var catalogQuery = ""
    private var catalogQueryRevision: UInt64 = 0
    @Published private(set) var selectedTemplate: TemplateID?
    @Published private(set) var isVisible = false
    @Published private(set) var isLoading = false
    @Published private(set) var hasCatalogEmission = false
    @Published private(set) var catalogIsCurrent = false
    @Published private(set) var catalogNotice: String?
    @Published private(set) var interactionNotice: String?
    @Published private(set) var isApplying = false
    @Published private(set) var hasUncertainApply = false
    @Published private(set) var applyError: String?
    @Published private(set) var applyReturned = false
    @Published private(set) var parentDefaultRequestPending = false
    @Published private(set) var inputRetired = false
    @Published private var presentationRevision: UInt64 = 0

    var showApplyButton: Bool {
        if case .objectTemplate = data.mode { return true }
        return false
    }

    var spaceId: String { data.spaceId }

    // Retaining the distinct session output keeps its original callback alive.
    // That output refers weakly to this model, so it cannot form a cycle.
    let output: (any TemplatePickerViewModuleOutput)?

    private let data: TemplatePickerViewModelData
    private let input: TemplatePickerInput
    private weak var document: (any BaseDocumentProtocol)?
    private let documentIdentity: ObjectIdentifier?
    private let subscriptionOverride: (any TemplatesSubscriptionServiceProtocol)?
    private let actionsOverride: (any ObjectActionsServiceProtocol)?
    private let selectionLogger: ((ObjectDetails) -> Void)?
    private var documentObservation: AnyCancellable?
    private var didChooseInitialTemplate = false
    private var viewRevision: UInt64 = 0
    private var reloadRevision: UInt64 = 0
    private var catalogRevision: UInt64 = 0
    private var readerStartID: UUID?
    private var reader: ReaderRun?
    private var applyID: UUID?
    private var applyTask: Task<Void, Never>?
    private var successfulClosePending = false
    private var closeObservationTask: Task<Void, Never>?
    private var settingsOutputs: [SettingsKey: TemplatePickerSettingsOutput] = [:]
    private var forwardingDefaultID: String?

    @Injected(\.objectActionsService)
    private var objectService: any ObjectActionsServiceProtocol
    @Injected(\.templatesSubscription)
    private var templatesSubscriptionService: any TemplatesSubscriptionServiceProtocol


    // MARK: - Keyboard navigation of the original rendered catalog

    enum KeyboardCommand { case previous, next, activate }

    struct KeyboardSnapshot: Equatable {
        let catalog: CatalogSnapshot
        let rows: [TemplateID]
    }

    private struct KeyboardFocus: Equatable {
        let snapshot: KeyboardSnapshot
        let id: TemplateID
    }

    @Published private var keyboardFocus: KeyboardFocus?
    private var handlingKeyboardCommand = false

    var keyboardFocusID: TemplateID? {
        guard let focus = keyboardFocus,
              isCurrentKeyboardSnapshot(focus.snapshot),
              focus.snapshot.rows.contains(focus.id) else { return nil }
        return focus.id
    }

    func keyboardSnapshot(catalog: CatalogSnapshot, renderedIDs: [TemplateID]) -> KeyboardSnapshot? {
        let snapshot = KeyboardSnapshot(catalog: catalog, rows: renderedIDs)
        return isCurrentKeyboardSnapshot(snapshot) ? snapshot : nil
    }

    func keyboardFocusDidChange(isFocused: Bool, snapshot: KeyboardSnapshot?) {
        guard !isFocused, let snapshot,
              snapshot.catalog.selection.reader.model == identity,
              keyboardFocus?.snapshot == snapshot else { return }
        keyboardFocus = nil
    }

    /// The original mayAct gate can be false during coverage without changing this reader.
    func keyboardFocusDidChange(
        isFocused: Bool, snapshot: KeyboardSnapshot?, from catalog: CatalogSnapshot
    ) {
        guard !isFocused, catalog.selection.reader.model == identity,
              catalog.selection.reader == readerKey, catalog == catalogSnapshot,
              let focus = keyboardFocus, focus.snapshot.catalog == catalog else { return }
        if let snapshot, snapshot != focus.snapshot { return }
        keyboardFocus = nil
    }

    @discardableResult
    func handleKeyboardCommand(
        _ command: KeyboardCommand, snapshot: KeyboardSnapshot,
        isFocused: () -> Bool, scroll: (TemplateID) -> Void
    ) -> Bool {
        guard !handlingKeyboardCommand else { return false }
        handlingKeyboardCommand = true
        defer { handlingKeyboardCommand = false }
        guard isFocused(), isCurrentKeyboardSnapshot(snapshot) else { return false }

        if case .activate = command {
            guard let focus = keyboardFocus, focus.snapshot == snapshot,
                  snapshot.rows.contains(focus.id) else { return false }
            keyboardFocus = nil
            guard isFocused(), isCurrentKeyboardSnapshot(snapshot),
                  keyboardFocus == nil else { return false }
            // Preview choice only. The original ApplyIntent stays a separate action.
            chooseCatalogTemplate(focus.id, from: snapshot.catalog)
            return true
        }

        let old = keyboardFocus.flatMap { $0.snapshot == snapshot ? $0.id : nil }
        let index = old.flatMap { snapshot.rows.firstIndex(of: $0) }
        let next: Int
        switch command {
        case .next: next = index.map { min($0 + 1, snapshot.rows.count - 1) } ?? 0
        case .previous: next = index.map { max($0 - 1, 0) } ?? (snapshot.rows.count - 1)
        case .activate: return false
        }
        let id = snapshot.rows[next]
        if old == id { return true }
        keyboardFocus = KeyboardFocus(snapshot: snapshot, id: id)
        return scrollKeyboardFocus(id, snapshot: snapshot, isFocused: isFocused, scroll: scroll)
    }

    @discardableResult
    func scrollKeyboardFocus(
        _ id: TemplateID, snapshot: KeyboardSnapshot,
        isFocused: () -> Bool, scroll: (TemplateID) -> Void
    ) -> Bool {
        guard isFocused(), isCurrentKeyboardSnapshot(snapshot),
              keyboardFocus?.snapshot == snapshot, keyboardFocus?.id == id,
              snapshot.rows.contains(id) else { return false }
        scroll(id)
        return true
    }

    private func isCurrentKeyboardSnapshot(_ snapshot: KeyboardSnapshot) -> Bool {
        guard canChooseTemplate, snapshot.catalog == catalogSnapshot,
              snapshot.rows == catalogItems.map(\.id),
              !snapshot.rows.isEmpty else { return false }
        return Set(snapshot.rows).count == snapshot.rows.count
    }

    // MARK: - Original OptionsItemProvider

    var optionsPublisher: AnyPublisher<[SelectionOptionsItemViewModel], Never> {
        $options.eraseToAnyPublisher()
    }
    @Published var options = [SelectionOptionsItemViewModel]()

    init(
        data: TemplatePickerViewModelData,
        output: (any TemplatePickerViewModuleOutput)?,
        document: (any BaseDocumentProtocol)? = nil,
        presentation: TemplatePickerPresentation? = nil,
        templatesService: (any TemplatesSubscriptionServiceProtocol)? = nil,
        objectService: (any ObjectActionsServiceProtocol)? = nil,
        logSelection: ((ObjectDetails) -> Void)? = nil
    ) {
        self.data = data
        input = TemplatePickerInput(data)
        self.output = output
        self.document = document
        documentIdentity = document.map { ObjectIdentifier($0) }
        self.presentation = presentation ?? TemplatePickerPresentation(data: data)
        subscriptionOverride = templatesService
        actionsOverride = objectService
        selectionLogger = logSelection
        self.presentation.observer = self
        if let document {
            documentObservation = document.syncPublisher.sink { [weak self] _ in
                Task { @MainActor [weak self] in self?.sourceDidChange() }
            }
        }
    }

    static func text(_ english: String, _ hebrew: String) -> String {
        Locale.preferredLanguages.first?.hasPrefix("he") == true ? hebrew : english
    }

    private var originalInputIsCurrent: Bool {
        guard !inputRetired, input.hasIdentity, presentation.accepts(input) else { return false }
        if data.objectId == nil { return true }
        guard let document else { return false }
        return documentIsCurrent(document)
    }

    private func documentIsCurrent(_ document: any BaseDocumentProtocol) -> Bool {
        guard ObjectIdentifier(document) == documentIdentity,
              document.isOpened, let details = document.details,
              let object = input.object, let type = input.type else { return false }
        return Array(document.objectId.utf8) == object
            && Array(document.spaceId.utf8) == input.space
            && Array(details.id.utf8) == object
            && Array(details.spaceId.utf8) == input.space
            && Array(details.type.utf8) == type
    }

    var readerKey: ReaderKey {
        ReaderKey(
            model: identity, view: viewRevision, reload: reloadRevision,
            mayRead: isVisible && originalInputIsCurrent && presentation.mayRead
        )
    }

    var selectionSnapshot: SelectionSnapshot {
        SelectionSnapshot(reader: readerKey, catalog: catalogRevision, ids: items.map(\.id))
    }

    var canChooseTemplate: Bool {
        isVisible && originalInputIsCurrent && presentation.mayAct
            && catalogIsCurrent && !isLoading && !isApplying && !successfulClosePending
    }

    var canApply: Bool {
        guard showApplyButton, canChooseTemplate, selectedItem() != nil,
              !hasUncertainApply, !parentDefaultRequestPending,
              let document, documentIsCurrent(document) else { return false }
        return document.permissions.canApplyTemplates
    }

    var canReload: Bool {
        isVisible && originalInputIsCurrent && presentation.mayAct && !isApplying
    }

    var canShowSettings: Bool {
        canChooseTemplate && selectedItem() != nil
            && !hasUncertainApply && !parentDefaultRequestPending
    }

    var applyIntent: ApplyIntent? {
        guard let selected = selectedItem() else { return nil }
        return ApplyIntent(selection: selectionSnapshot, template: selected.id, mayApply: canApply)
    }

    var selectionIsUnavailable: Bool {
        didChooseInitialTemplate && selectedItem() == nil && !items.isEmpty
    }

    var contextNotice: String? {
        if inputRetired || presentation.isRetired {
            return Self.text(
                "This template window is no longer current. Close it to continue.",
                "חלון התבניות הזה אינו עדכני עוד. יש לסגור אותו כדי להמשיך."
            )
        }
        if !input.hasIdentity {
            return Self.text(
                "The original type or Space is unavailable. Templates cannot be loaded here.",
                "הסוג המקורי או המרחב אינם זמינים. אי אפשר לטעון כאן תבניות."
            )
        }
        if showApplyButton && !originalInputIsCurrent {
            return Self.text(
                "The original open document is unavailable. No template will be applied here.",
                "המסמך המקורי הפתוח אינו זמין. לא תוחל כאן תבנית."
            )
        }
        if showApplyButton, let document, !document.permissions.canApplyTemplates {
            return Self.text(
                "This document currently permits inspection only; applying a template is unavailable.",
                "המסמך מאפשר כעת עיון בלבד; החלת תבנית אינה זמינה."
            )
        }
        return nil
    }

    var outcomeNotice: String? {
        if hasUncertainApply {
            return Self.text(
                "The template change did not return a complete result. The document may already have changed. Another application is unavailable in this window; reloading templates does not confirm the write.",
                "לא התקבלה תוצאה מלאה להחלת התבנית. ייתכן שהמסמך כבר השתנה. החלה נוספת אינה זמינה בחלון הזה; טעינת התבניות אינה מאשרת את הכתיבה."
            )
        }
        if parentDefaultRequestPending {
            return Self.text(
                "The default-template request was handed to its original workflow. Its completion is not reported to this window.",
                "הבקשה לתבנית ברירת מחדל הועברה לזרימה המקורית. תוצאתה אינה מדווחת לחלון הזה."
            )
        }
        if successfulClosePending {
            return Self.text(
                "The template operation returned. This window will close when its current panel is dismissed.",
                "פעולת התבנית חזרה. החלון ייסגר לאחר סגירת הלוח שמוצג מעליו."
            )
        }
        return nil
    }

    func presentationDidAppear(expectedModel: UUID) {
        guard expectedModel == identity, !inputRetired, !presentation.isRetired else {
            retireInput()
            return
        }
        isVisible = true
        viewRevision &+= 1
        catalogIsCurrent = false
        settingsOutputs.removeAll()
        resumeSuccessfulClose()
    }

    func presentationDidDisappear() {
        isVisible = false
        readerStartID = nil
        reader?.retire()
        catalogIsCurrent = false
        isLoading = false
        // The admitted original apply is deliberately never cancelled.
    }

    func incomingModelDidChange(_ expectedModel: UUID) {
        if expectedModel != identity { retireInput() }
    }

    func presentationStateDidChange() {
        presentationRevision &+= 1
        if presentation.isRetired {
            readerStartID = nil
            reader?.retire()
            catalogIsCurrent = false
            successfulClosePending = false
            closeObservationTask?.cancel()
            closeObservationTask = nil
        } else if !readerKey.mayRead {
            readerStartID = nil
            reader?.retire()
            catalogIsCurrent = false
        }
        resumeSuccessfulClose()
    }

    func sourceDidChange() {
        if showApplyButton && !originalInputIsCurrent { retireInput() }
        objectWillChange.send()
        resumeSuccessfulClose()
    }

    private func retireInput() {
        inputRetired = true
        readerStartID = nil
        reader?.retire()
        catalogIsCurrent = false
        successfulClosePending = false
        closeObservationTask?.cancel()
        closeObservationTask = nil
        settingsOutputs.removeAll()
    }

    // Kept safe for immediate legacy callers. The actual TabView binds raw IDs.
    var selectedTab: Int {
        get {
            guard let selectedTemplate else { return -1 }
            return items.firstIndex { $0.id == selectedTemplate } ?? -1
        }
        set {
            guard items.indices.contains(newValue) else { return }
            chooseTemplate(items[newValue].id, from: selectionSnapshot)
        }
    }

    func selectedItem() -> Item? {
        guard let selectedTemplate else { return nil }
        return items.first { $0.id == selectedTemplate }
    }

    func chooseTemplate(_ template: TemplateID?, from snapshot: SelectionSnapshot) {
        guard canChooseTemplate, snapshot == selectionSnapshot, let template,
              items.contains(where: { $0.id == template }) else { return }
        if selectedTemplate != template { settingsOutputs.removeAll() }
        selectedTemplate = template
        interactionNotice = nil
    }


    // MARK: - Search and direct navigation of the original loaded catalog

    /// The original SelectionSnapshot remains the authority for selecting a row.
    /// Query correspondence is local UI state, never a native request or revision.
    struct CatalogSnapshot: Equatable {
        let selection: SelectionSnapshot
        let queryRevision: UInt64
        let query: [UInt8]
        let results: [TemplateID]
    }

    var catalogHasQuery: Bool {
        !catalogQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    var catalogItems: [Item] {
        let query = catalogQuery.trimmingCharacters(in: .whitespacesAndNewlines)
        return items.filter {
            query.isEmpty || $0.object.objectName.range(
                of: query, options: [.caseInsensitive, .diacriticInsensitive], locale: .current
            ) != nil
        }
    }

    var catalogSnapshot: CatalogSnapshot {
        CatalogSnapshot(
            selection: selectionSnapshot,
            queryRevision: catalogQueryRevision,
            query: Array(catalogQuery.utf8),
            results: catalogItems.map(\.id)
        )
    }

    var selectedTemplateIsOutsideCatalogResults: Bool {
        guard let selected = selectedItem() else { return false }
        return !catalogItems.contains { $0.id == selected.id }
    }

    func setCatalogQuery(_ value: String, from key: ReaderKey) {
        guard key == readerKey, canChooseTemplate else { return }
        guard !catalogQuery.utf8.elementsEqual(value.utf8) else { return }
        catalogQueryRevision &+= 1
        catalogQuery = value
        // Preserve selectedTemplate, apply/default uncertainty and the reader key.
    }

    func chooseCatalogTemplate(_ template: TemplateID, from snapshot: CatalogSnapshot) {
        guard canChooseTemplate, snapshot == catalogSnapshot,
              snapshot.results.contains(template) else { return }
        chooseTemplate(template, from: snapshot.selection)
    }

    func reloadTemplates() {
        guard canReload else { return }
        reloadRevision &+= 1
        catalogIsCurrent = false
        // Neither an uncertain write nor the parent's unknown outcome is reset.
    }

    func startTemplateSubscription() async {
        await startTemplateSubscription(readerKey)
    }

    func startTemplateSubscription(_ key: ReaderKey) async {
        guard key.mayRead, key == readerKey, !Task.isCancelled,
              let typeId = data.typeId, !typeId.isEmpty else { return }
        let start = UUID()
        readerStartID = start
        if let previous = reader {
            previous.retire()
            await previous.task?.value
        }
        guard readerStartID == start, key == readerKey, key.mayRead, !Task.isCancelled else {
            if readerStartID == start { readerStartID = nil }
            return
        }

        let run = ReaderRun(key: key)
        reader = run
        isLoading = true
        catalogIsCurrent = false
        catalogNotice = nil
        let service = subscriptionOverride ?? templatesSubscriptionService
        let space = data.spaceId
        let task = Task { @MainActor [weak self, run] in
            let publisher = await service.startSubscription(
                objectType: typeId, spaceId: space, update: nil
            )
            if !run.retired, let values = self?.consume(publisher, run: run) {
                run.valuesTask = values
                await values.value
                run.valuesTask = nil
            }
            // This task has not been cancelled. Await the original stop return
            // even when its caller or view has gone away.
            await service.stopSubscription()
            run.task = nil
            self?.readerDidFinish(run)
        }
        run.task = task
        if readerStartID == start { readerStartID = nil }

        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            Task { @MainActor in run.retire() }
        }
    }

    private func consume(
        _ publisher: AnyPublisher<[ObjectDetails], Never>,
        run: ReaderRun
    ) -> Task<Void, Never>? {
        guard reader === run, !run.retired, run.key == readerKey, run.key.mayRead else { return nil }
        return Task { @MainActor [weak self, run] in
            for await templates in publisher.values {
                guard !Task.isCancelled, !run.retired, let self,
                      self.reader === run, self.readerKey == run.key else { break }
                self.updateItems(with: templates, run: run)
            }
        }
    }

    private func readerDidFinish(_ run: ReaderRun) {
        guard reader === run else { return }
        reader = nil
        isLoading = false
        catalogIsCurrent = false
        if !run.retired, run.key == readerKey {
            catalogNotice = Self.text(
                "Template updates ended. You can reload the original list.",
                "עדכוני התבניות הסתיימו. אפשר לטעון שוב את הרשימה המקורית."
            )
        }
    }

    private func updateItems(with templates: [ObjectDetails], run: ReaderRun) {
        guard reader === run, !run.retired, run.key == readerKey, originalInputIsCurrent,
              let type = input.type else { return }
        catalogRevision &+= 1
        let revision = catalogRevision
        hasCatalogEmission = true
        isLoading = false
        let ids = templates.map(TemplateID.init)
        guard Set(ids).count == ids.count,
              templates.allSatisfy({
                  !$0.id.isEmpty && Array($0.spaceId.utf8) == input.space
                    && Array($0.targetObjectType.utf8) == type && !$0.type.isEmpty
                    && !$0.isArchived && !$0.isDeleted
              }) else {
            rejectCatalog()
            return
        }

        var rendered: [TemplatePickerData]?
        output?.onTemplatesChanged(templates, completion: { rendered = $0 })
        guard reader === run, !run.retired, run.key == readerKey,
              revision == catalogRevision, originalInputIsCurrent else { return }
        guard let rendered, rendered.count == templates.count,
              zip(rendered, templates).allSatisfy({
                  $0.0.template == $0.1 && TemplateID($0.0.template) == TemplateID($0.1)
                    && Array($0.0.template.targetObjectType.utf8) == type
              }) else {
            rejectCatalog()
            return
        }

        items = rendered.map {
            Item(id: TemplateID($0.template), view: $0.editorView,
                 object: $0.template, templateId: $0.template.id)
        }
        catalogIsCurrent = true
        catalogNotice = nil
        if !didChooseInitialTemplate, let first = items.first {
            let defaultID = data.defaultTemplateId.map { Array($0.utf8) }
            selectedTemplate = items.first { item in
                defaultID.map { item.id.object == $0 } ?? false
            }?.id ?? first.id
            didChooseInitialTemplate = true
        }
        // If the chosen template vanished, its identity stays unavailable.
        // The user must explicitly choose an available row; no positional fallback.
    }

    private func rejectCatalog() {
        catalogIsCurrent = false
        catalogNotice = Self.text(
            "The template data did not match this original type and Space. Previous previews are retained; applying is unavailable.",
            "נתוני התבניות אינם תואמים לסוג ולמרחב המקוריים. התצוגות הקודמות נשמרו; החלה אינה זמינה."
        )
    }

    /// Immediate-call compatibility; the actual View passes its captured intent.
    func onApplyButton() {
        guard let intent = applyIntent else { return }
        onApplyButton(intent)
    }

    func onApplyButton(_ intent: ApplyIntent) {
        guard !Task.isCancelled, intent.mayApply, intent.selection == selectionSnapshot,
              intent.template == selectedTemplate,
              canApply, applyID == nil, applyTask == nil,
              let item = selectedItem(), let objectId = data.objectId,
              let sourceDocument = document, documentIsCurrent(sourceDocument) else { return }
        let id = UUID()
        applyID = id
        isApplying = true
        applyError = nil
        interactionNotice = nil
        applyReturned = false
        let templateId = item.templateId
        let service = actionsOverride ?? objectService
        recordSelection(item)

        // Non-detached and never cancelled by UI disappearance. It inherits the
        // original caller's task-local native authority; no new owner is invented.
        applyTask = Task { @MainActor [self, sourceDocument] in
            guard documentIsCurrent(sourceDocument), sourceDocument.permissions.canApplyTemplates else {
                applyTask = nil
                applyID = nil
                isApplying = false
                retireInput()
                return
            }
            do {
                try await service.applyTemplate(objectId: objectId, templateId: templateId)
                guard applyID == id else { return }
                applyTask = nil
                applyID = nil
                isApplying = false
                applyReturned = true
                if originalInputIsCurrent && !presentation.isRetired {
                    successfulClosePending = true
                    resumeSuccessfulClose()
                }
            } catch {
                guard applyID == id else { return }
                applyTask = nil
                applyID = nil
                isApplying = false
                hasUncertainApply = true
                applyError = error.localizedDescription
                successfulClosePending = false
            }
        }
    }

    private func recordSelection(_ item: Item) {
        if let selectionLogger {
            selectionLogger(item.object)
            return
        }
        AnytypeAnalytics.instance().logTemplateSelection(
            objectType: item.object.templateIsBundled ? .object(typeId: item.object.id) : .custom,
            route: .navigation
        )
    }

    func onCloseButtonTap() {
        guard isVisible, presentation.mayAct else { return }
        output?.onClose()
    }

    private func resumeSuccessfulClose() {
        guard successfulClosePending else { return }
        presentation.refreshLifetime()
        guard successfulClosePending else { return }
        guard originalInputIsCurrent, !presentation.isRetired else {
            successfulClosePending = false
            closeObservationTask?.cancel()
            closeObservationTask = nil
            return
        }
        if isVisible && presentation.mayAct {
            successfulClosePending = false
            closeObservationTask?.cancel()
            closeObservationTask = nil
            output?.onClose()
            return
        }
        guard closeObservationTask == nil else { return }
        // A partial-height sheet need not trigger the presenter's onAppear.
        // Observe only this pending UI continuation; each attempt rereads the
        // actual UIKit edge/child state. No native task is cancelled or replayed.
        closeObservationTask = Task { @MainActor [weak self] in
            while !Task.isCancelled {
                do { try await Task.sleep(nanoseconds: 150_000_000) }
                catch { return }
                guard self?.successfulClosePending == true else { return }
                self?.resumeSuccessfulClose()
            }
        }
    }

    func settingsKey(for item: Item) -> SettingsKey {
        SettingsKey(model: identity, view: viewRevision, template: item.id)
    }

    func settingsOutput(for item: Item) -> (any ObjectSettingsCoordinatorOutput)? {
        // Construct the receiver even while its button is temporarily disabled.
        // The original menu's State must never retain an initial nil output.
        guard selectedItem()?.id == item.id else { return nil }
        let key = settingsKey(for: item)
        if let existing = settingsOutputs[key] { return existing }
        let scoped = TemplatePickerSettingsOutput(model: self, key: key)
        settingsOutputs[key] = scoped
        return scoped
    }

    fileprivate func forwardSettings(
        _ key: SettingsKey,
        action: (any TemplatePickerViewModuleOutput) -> Void
    ) {
        guard canShowSettings, key.model == identity, key.view == viewRevision,
              selectedItem()?.id == key.template, let output else { return }
        action(output)
    }

    fileprivate func forwardDefault(_ templateId: String, from key: SettingsKey) {
        guard !Task.isCancelled, canShowSettings,
              key.model == identity, key.view == viewRevision,
              selectedItem()?.id == key.template, let output,
              templateId.isEmpty || Array(templateId.utf8) == key.template.object else { return }
        parentDefaultRequestPending = true
        forwardingDefaultID = templateId
        output.didTapUseTemplateAsDefault(templateId: templateId)
        forwardingDefaultID = nil
        // Original parent returns Void and owns its async write/dismissal.
        // There is no completion, drain, retry or persistence claim here.
    }

    func permitsCurrentDefaultForward(_ templateId: String) -> Bool {
        guard parentDefaultRequestPending, let forwardingDefaultID,
              isVisible, originalInputIsCurrent, presentation.mayAct else { return false }
        return forwardingDefaultID.utf8.elementsEqual(templateId.utf8)
    }
}

extension TemplatePickerViewModel {
    struct Item: Identifiable {
        let id: TemplateID
        let view: AnyView
        let object: ObjectDetails
        let templateId: String
    }
}

/// A menu retains the selected source and presentation identity, not a mutable
/// coordinator callback. Its original settings renderer/services remain intact.
@MainActor
private final class TemplatePickerSettingsOutput: ObjectSettingsCoordinatorOutput {
    weak var model: TemplatePickerViewModel?
    let key: TemplatePickerViewModel.SettingsKey

    init(model: TemplatePickerViewModel, key: TemplatePickerViewModel.SettingsKey) {
        self.model = model
        self.key = key
    }

    func closeEditor() { model?.forwardSettings(key) { $0.closeEditor() } }
    func showEditorScreen(data: ScreenData) {
        model?.forwardSettings(key) { $0.showEditorScreen(data: data) }
    }
    func didCreateLinkToItself(selfName: String, data: ScreenData) {
        model?.forwardSettings(key) { $0.didCreateLinkToItself(selfName: selfName, data: data) }
    }
    func didCreateTemplate(templateId: String) {
        model?.forwardSettings(key) { $0.didCreateTemplate(templateId: templateId) }
    }
    func didTapUseTemplateAsDefault(templateId: String) {
        model?.forwardDefault(templateId, from: key)
    }
    func didUndoRedo() { model?.forwardSettings(key) { $0.didUndoRedo() } }
    func versionRestored(_ text: String) {
        model?.forwardSettings(key) { $0.versionRestored(text) }
    }
    func showInviteMembers(spaceId: String) {
        guard Array(spaceId.utf8) == key.template.space else { return }
        model?.forwardSettings(key) { $0.showInviteMembers(spaceId: spaceId) }
    }
}
