import SwiftUI
import Services
import AnytypeCore

enum TypeSelectionResult {
    case objectType(type: ObjectType)
    case createFromPasteboard
}

@MainActor
@Observable
final class ObjectTypeSearchViewModel {
    var state = State.loading
    var searchText = "" {
        didSet {
            if !searchText.utf8.elementsEqual(oldValue.utf8) {
                keyboardFocusID = nil
            }
        }
    }
    var showPasteButton = false
    var newTypeInfo: CreationPresentation?
    var toastData: ToastBarData?
    var participantCanEdit = false
    private(set) var isInstalling = false
    private(set) var installingTypeID: String?
    private(set) var selectionError: String?
    private(set) var hasCompletedSelection = false
    private(set) var isVisible = false
    private(set) var isManagingType = false
    private(set) var managingTypeID: String?
    private(set) var deleteConfirmation: DeletionConfirmation?
    private(set) var managementFailure: ManagementFailure?
    private(set) var additionalManagementFailure: ManagementFailure?
    private(set) var keyboardFocusID: KeyboardRowID?

    @ObservationIgnored
    let settings: ObjectTypeSearchViewSettings
    @ObservationIgnored
    private let spaceId: String

    @ObservationIgnored @Injected(\.workspaceService)
    private var workspaceService: any WorkspaceServiceProtocol
    @ObservationIgnored @Injected(\.typesService)
    private var typesService: any TypesServiceProtocol
    @ObservationIgnored @Injected(\.objectTypeProvider)
    private var objectTypeProvider: any ObjectTypeProviderProtocol
    @ObservationIgnored @Injected(\.pasteboardHelper)
    private var pasteboardHelper: any PasteboardHelperProtocol
    @ObservationIgnored @Injected(\.participantsStorage)
    private var accountParticipantStorage: any ParticipantsStorageProtocol
    @ObservationIgnored @Injected(\.spaceViewsStorage)
    private var spaceViewsStorage: any SpaceViewsStorageProtocol

    @ObservationIgnored
    private let onSelect: (TypeSelectionResult) -> Void
    @ObservationIgnored
    private var searchTask: Task<Void, Never>?
    @ObservationIgnored
    private var installTask: Task<Void, Never>?
    @ObservationIgnored
    private var presentationID: UUID?
    @ObservationIgnored
    private var searchRequest: SearchRequest?
    @ObservationIgnored
    private var pendingInstall: SelectionRequest?
    @ObservationIgnored
    private var creation: CreationLifetime?
    @ObservationIgnored
    private var managementTask: Task<Void, Never>?
    @ObservationIgnored
    private var pendingDeletion: DeletionRequest?
    @ObservationIgnored
    private var isHandlingKeyboardCommand = false

    private struct DeletionRequest {
        let id = UUID()
        let ownerID: UUID
        let snapshot: ManagementSnapshot
    }

    private struct SearchRequest {
        let id = UUID()
        let presentationID: UUID
        let text: String
    }

    private struct SelectionRequest {
        let id = UUID()
        let presentationID: UUID
        let searchID: UUID
        let sourceType: ObjectType
    }

    private struct CreationLifetime {
        let presentation: CreationPresentation
        var appeared = false
        var disappeared = false
    }

    init(
        spaceId: String,
        settings: ObjectTypeSearchViewSettings,
        onSelect: @escaping (TypeSelectionResult) -> Void
    ) {
        self.settings = settings
        self.spaceId = spaceId
        self.onSelect = onSelect
    }
    
    
    func onAppear() {
        AnytypeAnalytics.instance().logScreenObjectTypeSearch()
        isVisible = true
        if presentationID == nil {
            presentationID = UUID()
            hasCompletedSelection = false
            selectionError = nil
            toastData = nil
        }
        participantCanEdit = accountParticipantStorage.canEdit(spaceId: spaceId)
        // The original creation form covers this view. Its actual dismissal,
        // rather than the parent's intermediate appearance, resumes searching.
        if creation == nil, !hasCompletedSelection {
            search(text: searchText)
        }
        updatePasteButton()
    }

    func onDisappear() {
        isVisible = false
        participantCanEdit = false
        deleteConfirmation = nil
        retireSearch()
        // A requested cover retains only its callback identity. Publication
        // additionally requires the matching original child to have appeared.
        if creation == nil {
            retirePresentation()
        }
        // Do not cancel installTask: original Invocation may return caller
        // cancellation while its admitted native WorkspaceObjectAdd still runs.
    }

    func subscribeOnParticipant() async {
        guard let ownerID = presentationID else { return }
        for await participants in accountParticipantStorage.participantsSequence {
            guard !Task.isCancelled, isVisible, presentationID == ownerID else { return }
            // Observe removal as well as a changed participant. This is only
            // original UI availability, never a new native permission receipt.
            participantCanEdit = participants.first { $0.spaceId == spaceId }?.canEdit ?? false
        }
    }

    func handlePasteboard() async {
        guard let ownerID = presentationID else { return }
        for await _ in pasteboardHelper.pasteboardChangePublisher().values {
            guard !Task.isCancelled, isVisible, presentationID == ownerID else { return }
            updatePasteButton()
        }
    }

    func updatePasteButton() {
        withAnimation {
            showPasteButton = settings.allowPaste && pasteboardHelper.hasSlots
        }
    }

    func search(text: String) {
        guard isVisible, let ownerID = presentationID,
              creation == nil, !hasCompletedSelection else { return }
        deleteConfirmation = nil
        retireSearch()
        let request = SearchRequest(presentationID: ownerID, text: text)
        searchRequest = request
        state = .loading
        selectionError = nil

        let service = typesService
        let provider = objectTypeProvider
        let settings = settings
        let spaceID = spaceId
        let spaceType = spaceViewsStorage.spaceView(spaceId: spaceID)?.spaceType
        let effectiveShowChat = settings.showChat && spaceType != .oneToOne

        searchTask = Task { [weak self] in
            guard !Task.isCancelled, self?.isCurrentSearch(request) == true else { return }
            do {
                let pinnedTypes = settings.showPins
                    ? try await service.searchPinnedTypes(text: text, spaceId: spaceID) : []
                guard !Task.isCancelled, self?.isCurrentSearch(request) == true else { return }

                let listTypes = settings.showLists ? try await service.searchListTypes(
                    text: text, includePins: !settings.showPins, spaceId: spaceID
                ) : []
                guard !Task.isCancelled, self?.isCurrentSearch(request) == true else { return }

                let objectTypes = try await service.searchObjectTypes(
                    text: text,
                    includePins: !settings.showPins,
                    includeLists: false,
                    includeBookmarks: true,
                    includeFiles: settings.showFiles,
                    includeChat: effectiveShowChat,
                    includeTemplates: settings.showTemplates,
                    incudeNotForCreation: settings.incudeNotForCreation,
                    spaceId: spaceID
                ).map { ObjectType(details: $0) }
                guard !Task.isCancelled, self?.isCurrentSearch(request) == true else { return }

                let libraryTypes = text.isNotEmpty ? try await service.searchLibraryObjectTypes(
                    text: text, includeInstalledTypes: false, spaceId: spaceID
                ).map { ObjectType(details: $0) } : []
                guard !Task.isCancelled, self?.isCurrentSearch(request) == true else { return }

                let defaultType = try provider.defaultObjectType(spaceId: spaceID)
                guard !Task.isCancelled, let self, self.isCurrentSearch(request) else { return }
                let sectionData: [SectionData] = Array.builder {
                    if pinnedTypes.isNotEmpty {
                        SectionData(
                            section: .pins,
                            types: self.buildTypeData(types: pinnedTypes, defaultType: defaultType),
                            requestID: request.id
                        )
                    }
                    if listTypes.isNotEmpty {
                        SectionData(
                            section: .lists,
                            types: self.buildTypeData(types: listTypes, defaultType: defaultType),
                            requestID: request.id
                        )
                    }
                    if objectTypes.isNotEmpty {
                        SectionData(
                            section: .objects,
                            types: self.buildTypeData(types: objectTypes, defaultType: defaultType),
                            requestID: request.id
                        )
                    }
                    if libraryTypes.isNotEmpty {
                        SectionData(
                            section: .library,
                            types: self.buildTypeData(types: libraryTypes, defaultType: defaultType),
                            requestID: request.id
                        )
                    }
                }
                self.searchTask = nil
                withAnimation(.easeOut(duration: 0.2)) {
                    self.state = sectionData.isNotEmpty
                        ? .searchResults(sectionData) : .emptyScreen(query: text)
                }
            } catch {
                guard !Task.isCancelled, let self, self.isCurrentSearch(request) else { return }
                self.searchTask = nil
                // A provider's CancellationError in an uncancelled current
                // request is a visible failure, not successful empty results.
                self.state = .failed(query: text, message: error.localizedDescription)
            }
        }
    }

    func retrySearch() {
        // This retries reads only. An install is never automatically repeated.
        search(text: searchText)
    }


    // MARK: - Original result-region keyboard navigation

    func keyboardSnapshot(renderedSections: [SectionData]) -> KeyboardSnapshot? {
        guard let request = searchRequest, isCurrentSearch(request) else { return nil }
        let snapshot = KeyboardSnapshot(
            presentationID: request.presentationID, requestID: request.id,
            query: request.text, spaceID: spaceId, sections: renderedSections
        )
        guard isCurrentKeyboardSnapshot(snapshot) else { return nil }
        return snapshot
    }

    func keyboardFocusDidChange(isFocused: Bool, snapshot: KeyboardSnapshot?) {
        guard !isFocused, let snapshot, isCurrentKeyboardSnapshot(snapshot) else { return }
        keyboardFocusID = nil
    }

    /// The View and genuine fixtures call this same admission path. Focus and
    /// scroll are presentation effects only; selection uses the original route.
    @discardableResult
    func handleKeyboardCommand(
        _ command: KeyboardCommand,
        snapshot: KeyboardSnapshot,
        isFocused: () -> Bool,
        scroll: (KeyboardRowID) -> Void
    ) -> Bool {
        // Reserve this synchronous input before calling any supplied focus or
        // scroll closure. Reentrant key events cannot borrow the in-flight key.
        guard !isHandlingKeyboardCommand else { return false }
        isHandlingKeyboardCommand = true
        defer { isHandlingKeyboardCommand = false }
        guard isFocused(), canBeginSelection, isCurrentKeyboardSnapshot(snapshot) else {
            return false
        }

        if case .activate = command {
            guard let focusID = keyboardFocusID,
                  let row = snapshot.rows.first(where: { $0.id == focusID }),
                  canSelectType(row.type, section: row.section, requestID: row.requestID) else {
                return false
            }
            // Consume this focus target before the original synchronous parent
            // callback or retained native install can reenter the presentation.
            keyboardFocusID = nil
            guard isFocused(), canBeginSelection, isCurrentKeyboardSnapshot(snapshot),
                  keyboardFocusID == nil,
                  canSelectType(row.type, section: row.section, requestID: row.requestID) else {
                return false
            }
            didSelectType(row.type, section: row.section, requestID: row.requestID)
            return true
        }

        // The complete witness already establishes row membership. These cheap
        // availability filters avoid an O(n²) containsCurrent scan across an
        // entirely readonly library. canSelectType still admits the actual row.
        let available = snapshot.rows.filter {
            ($0.section != .library || participantCanEdit)
                && !isUncertainDeletionTarget($0.type)
        }
        guard !available.isEmpty else { return false }
        let oldIndex = available.firstIndex { $0.id == keyboardFocusID }
        let index: Int
        switch command {
        case .next:
            index = oldIndex.map { min($0 + 1, available.count - 1) } ?? 0
        case .previous:
            index = oldIndex.map { max($0 - 1, 0) } ?? (available.count - 1)
        case .activate:
            return false
        }
        let row = available[index]
        guard canSelectType(row.type, section: row.section, requestID: row.requestID) else {
            return false
        }
        if keyboardFocusID == row.id { return true }
        keyboardFocusID = row.id
        // Recheck after publication of focus. A synchronous observer or focus
        // getter may retire this request before the native scroll effect.
        return scrollKeyboardFocus(
            row.id, snapshot: snapshot, isFocused: isFocused, scroll: scroll
        )
    }

    /// A retained scroll callback is independently gated at its actual effect.
    @discardableResult
    func scrollKeyboardFocus(
        _ id: KeyboardRowID,
        snapshot: KeyboardSnapshot,
        isFocused: () -> Bool,
        scroll: (KeyboardRowID) -> Void
    ) -> Bool {
        guard isFocused(), canBeginSelection, isCurrentKeyboardSnapshot(snapshot),
              keyboardFocusID == id,
              let row = snapshot.rows.first(where: { $0.id == id }),
              canSelectType(row.type, section: row.section, requestID: row.requestID) else {
            return false
        }
        scroll(id)
        return true
    }

    private func isCurrentKeyboardSnapshot(_ snapshot: KeyboardSnapshot) -> Bool {
        guard let request = searchRequest, isCurrentSearch(request),
              request.id == snapshot.requestID,
              presentationID == snapshot.presentationID,
              request.presentationID == snapshot.presentationID,
              snapshot.queryUTF8.elementsEqual(request.text.utf8),
              snapshot.ownerSpaceUTF8.elementsEqual(spaceId.utf8),
              case .searchResults(let current) = state,
              current.count == snapshot.sections.count,
              !snapshot.rows.isEmpty else { return false }
        for (rendered, actual) in zip(snapshot.sections, current) {
            guard rendered.section == actual.section,
                  rendered.requestID == request.id, actual.requestID == request.id,
                  rendered.types.count == actual.types.count else { return false }
            for (old, new) in zip(rendered.types, actual.types) {
                guard old.isDefault == new.isDefault, old.type == new.type,
                      old.type.id.utf8.elementsEqual(new.type.id.utf8),
                      old.type.spaceId.utf8.elementsEqual(new.type.spaceId.utf8) else {
                    return false
                }
            }
        }
        // Distinct sections may contain the same object. An ambiguous duplicate
        // within a section keeps the existing touch UI but gets no new keyboard
        // target; neither index nor normalized String equality chooses for it.
        return Set(snapshot.rows.map(\.id)).count == snapshot.rows.count
    }

    func canSelectType(_ type: ObjectType, section: SectionType, requestID: UUID) -> Bool {
        guard canBeginSelection, !isUncertainDeletionTarget(type),
              containsCurrent(type, section: section, requestID: requestID) else {
            return false
        }
        // Installed-type navigation and Set query selection are read-only.
        return section != .library || participantCanEdit
    }

    func didSelectType(_ type: ObjectType, section: SectionType, requestID: UUID) {
        guard canBeginSelection, !isUncertainDeletionTarget(type),
              containsCurrent(type, section: section, requestID: requestID),
              let ownerID = presentationID else { return }
        if section != .library {
            hasCompletedSelection = true
            keyboardFocusID = nil
            AnytypeAnalytics.instance().logTypeSearchResult()
            onSelect(.objectType(type: type))
            return
        }

        // Re-read the original participant observation at the actual action.
        // Native service authorization and inherited dispatch context stay intact.
        guard accountParticipantStorage.canEdit(spaceId: spaceId) else { return }
        let request = SelectionRequest(
            presentationID: ownerID, searchID: requestID, sourceType: type
        )
        pendingInstall = request
        isInstalling = true
        keyboardFocusID = nil
        installingTypeID = type.id
        selectionError = nil
        AnytypeAnalytics.instance().logTypeSearchResult()

        let service = workspaceService
        let spaceID = spaceId
        installTask = Task { [weak self] in
            guard !Task.isCancelled, self?.mayEnterInstall(request) == true else {
                self?.finishInstallWithoutPublication(request)
                return
            }
            do {
                // Keep this task uncancelled after admission. Retiring a view
                // suppresses its UI completion while this exact service returns.
                let details = try await service.installObject(spaceId: spaceID, objectId: type.id)
                self?.completeInstall(request, details: details)
            } catch {
                self?.failInstall(request, error: error)
            }
        }
    }

    var canBeginSelection: Bool {
        isVisible && presentationID != nil && !hasCompletedSelection
            && !isInstalling && creation == nil && !isManagingType && deleteConfirmation == nil
    }

    func createObjectFromClipboard() {
        guard canBeginSelection, let ownerID = presentationID else { return }
        Task { [weak self] in
            guard let self, self.canBeginSelection, self.presentationID == ownerID else { return }
            guard self.pasteboardHelper.hasSlots else {
                anytypeAssertionFailure("Trying to paste with empty clipboard")
                return
            }

            if !self.pasteboardHelper.isPasteboardEmpty { // No permission
                self.hasCompletedSelection = true
                self.keyboardFocusID = nil
                self.onSelect(.createFromPasteboard)
            }
        }
    }

    func createType(name: String) {
        guard canBeginSelection, let ownerID = presentationID else { return }
        let presentation = CreationPresentation(
            ownerID: ownerID,
            data: CreateObjectTypeData(spaceId: spaceId, name: name, route: .screenObjectTypes)
        )
        creation = CreationLifetime(presentation: presentation)
        newTypeInfo = presentation
        retireSearch()
    }

    func creationDidAppear(id: UUID) {
        guard let current = creation, current.presentation.id == id,
              !current.disappeared, current.presentation.ownerID == presentationID,
              newTypeInfo?.id == id else { return }
        creation?.appeared = true
    }

    func creationDidDisappear(id: UUID) {
        guard creation?.presentation.id == id else { return }
        creation?.disappeared = true
        // The original form calls dismiss before its synchronous completion.
        // Its own creation-task guard rejects late writes; keep the matching
        // callback identity until fullScreenCover's actual onDismiss boundary.
    }

    func creationDidDismiss() {
        guard let current = creation else { return }
        creation = nil
        newTypeInfo = nil
        if isVisible, presentationID == current.presentation.ownerID {
            if !hasCompletedSelection { search(text: searchText) }
        } else {
            retirePresentation()
        }
    }

    func onCreateTypeSubmit(type: ObjectType, presentationID childID: UUID) {
        guard let current = creation, current.presentation.id == childID,
              current.appeared, current.presentation.ownerID == presentationID,
              !hasCompletedSelection, !isInstalling,
              !type.id.isEmpty, type.spaceId.utf8.elementsEqual(spaceId.utf8) else { return }
        hasCompletedSelection = true
        keyboardFocusID = nil
        onSelect(.objectType(type: type))
    }

    private func isCurrentSearch(_ request: SearchRequest) -> Bool {
        isVisible && presentationID == request.presentationID
            && searchRequest?.id == request.id && creation == nil && !hasCompletedSelection
            && searchText.utf8.elementsEqual(request.text.utf8)
    }

    private func containsCurrent(_ type: ObjectType, section: SectionType, requestID: UUID) -> Bool {
        guard let request = searchRequest, request.id == requestID, isCurrentSearch(request),
              case .searchResults(let sections) = state else { return false }
        return sections.contains { data in
            data.requestID == requestID && data.section == section && data.types.contains {
                $0.type.id.utf8.elementsEqual(type.id.utf8)
                    && $0.type.spaceId.utf8.elementsEqual(type.spaceId.utf8)
                    && $0.type == type
            }
        }
    }

    private func mayEnterInstall(_ request: SelectionRequest) -> Bool {
        pendingInstall?.id == request.id && isVisible
            && presentationID == request.presentationID && !hasCompletedSelection
            && creation == nil
            && containsCurrent(request.sourceType, section: .library, requestID: request.searchID)
            && accountParticipantStorage.canEdit(spaceId: spaceId)
    }

    private func mayPublishInstall(_ request: SelectionRequest) -> Bool {
        isVisible && presentationID == request.presentationID && !hasCompletedSelection
            && creation == nil
            && containsCurrent(request.sourceType, section: .library, requestID: request.searchID)
    }

    private func finishInstallWithoutPublication(_ request: SelectionRequest) {
        guard pendingInstall?.id == request.id else { return }
        pendingInstall = nil
        installTask = nil
        isInstalling = false
        installingTypeID = nil
    }

    private func completeInstall(_ request: SelectionRequest, details: ObjectDetails) {
        guard pendingInstall?.id == request.id else { return }
        let mayPublish = mayPublishInstall(request)
        finishInstallWithoutPublication(request)
        guard mayPublish else { return }
        // Preserve the actual returned object, never rewrite a library source
        // into a destination object or repair an absent/wrong Space identifier.
        guard !details.id.isEmpty, details.spaceId.utf8.elementsEqual(spaceId.utf8) else {
            selectionError = Loc.unknownError
            return
        }
        let newType = ObjectType(details: details)
        hasCompletedSelection = true
        keyboardFocusID = nil
        toastData = ToastBarData(Loc.ObjectType.addedToLibrary(request.sourceType.displayName))
        onSelect(.objectType(type: newType))
    }

    private func failInstall(_ request: SelectionRequest, error: Error) {
        guard pendingInstall?.id == request.id else { return }
        let mayPublish = mayPublishInstall(request)
        finishInstallWithoutPublication(request)
        guard mayPublish else { return }
        selectionError = error.localizedDescription
    }

    private func retireSearch() {
        searchRequest = nil
        keyboardFocusID = nil
        searchTask?.cancel()
        searchTask = nil
    }

    private func retirePresentation() {
        presentationID = nil
        retireSearch()
    }

    deinit {
        searchTask?.cancel()
        // Deliberately do not cancel admitted original installation or deletion.
    }

    // The original menu supplies this full snapshot when it is rendered. A
    // retained menu action cannot borrow the identity of a later search.
    func canManageType(_ action: ManagementAction, snapshot: ManagementSnapshot) -> Bool {
        guard canBeginSelection, isCurrentManagementSnapshot(snapshot),
              !isUncertainDeletionTarget(snapshot.type) else { return false }
        switch action {
        case .pin:
            return settings.showPins && snapshot.section != .pins
        case .unpin:
            return settings.showPins && snapshot.section == .pins
        case .setDefault:
            let isNotList = snapshot.type.recommendedLayout.flatMap { !$0.isList } ?? false
            return !snapshot.isDefault && snapshot.type.canCreateObjectOfThisType
                && isNotList && !snapshot.type.isChatType
        case .delete:
            return snapshot.type.isDeletable && participantCanEdit
                && managementFailure?.deletionOutcomeIsUncertain != true
        }
    }

    func performTypeManagement(_ action: ManagementAction, snapshot: ManagementSnapshot) {
        guard canManageType(action, snapshot: snapshot) else { return }
        if action == .delete {
            deleteConfirmation = DeletionConfirmation(snapshot: snapshot)
            keyboardFocusID = nil
            return
        }

        // Pin/default operations are original local preferences. Do not add a
        // native edit-permission gate or turn their Void return into durable ACK.
        isManagingType = true
        keyboardFocusID = nil
        managingTypeID = snapshot.type.id
        if managementFailure?.deletionOutcomeIsUncertain != true { managementFailure = nil }
        additionalManagementFailure = nil
        defer {
            isManagingType = false
            managingTypeID = nil
        }
        do {
            switch action {
            case .pin:
                try typesService.addPinedType(snapshot.type, spaceId: spaceId)
                AnytypeAnalytics.instance().logPinObjectType(analyticsType: snapshot.type.analyticsType)
            case .unpin:
                try typesService.removePinedType(typeId: snapshot.type.id, spaceId: spaceId)
                AnytypeAnalytics.instance().logUnpinObjectType(analyticsType: snapshot.type.analyticsType)
            case .setDefault:
                objectTypeProvider.setDefaultObjectType(type: snapshot.type, spaceId: spaceId, route: .navigation)
            case .delete:
                return
            }
            // Refresh the original read path; do not optimistically move a row,
            // set its default mark, synthesize a type, or route a selection.
            search(text: searchText)
        } catch {
            let failure = ManagementFailure(
                snapshot: snapshot, action: action,
                message: error.localizedDescription, deletionOutcomeIsUncertain: false
            )
            if managementFailure?.deletionOutcomeIsUncertain == true {
                // Keep the unresolved native target fenced while also showing
                // a later original local-preference failure on another type.
                additionalManagementFailure = failure
            } else {
                managementFailure = failure
            }
        }
    }

    func cancelTypeDeletion(id: UUID) {
        guard deleteConfirmation?.id == id else { return }
        deleteConfirmation = nil
    }

    func confirmTypeDeletion(_ confirmation: DeletionConfirmation) {
        guard deleteConfirmation?.id == confirmation.id else { return }
        deleteConfirmation = nil
        let snapshot = confirmation.snapshot
        guard canManageType(.delete, snapshot: snapshot),
              accountParticipantStorage.canEdit(spaceId: spaceId),
              let ownerID = presentationID else { return }

        let request = DeletionRequest(ownerID: ownerID, snapshot: snapshot)
        pendingDeletion = request
        isManagingType = true
        keyboardFocusID = nil
        managingTypeID = snapshot.type.id
        managementFailure = nil
        additionalManagementFailure = nil
        let service = typesService
        let targetSpace = spaceId
        managementTask = Task { [weak self] in
            guard !Task.isCancelled, self?.mayEnterDeletion(request) == true else {
                self?.finishDeletionReservation(request)
                return
            }
            do {
                // The service awaits native ObjectListDelete and then removes
                // the local pin. Keep the admitted task uncancelled: either
                // boundary can fail after the native deletion has happened.
                try await service.deleteType(typeId: snapshot.type.id, spaceId: targetSpace)
                guard let self, self.pendingDeletion?.id == request.id else { return }
                self.finishDeletionReservation(request)
                // An appearance may have changed during the original call.
                // Start a NEW current read, never publish the old row snapshot.
                if self.isVisible { self.search(text: self.searchText) }
            } catch {
                guard let self, self.pendingDeletion?.id == request.id else { return }
                self.finishDeletionReservation(request)
                // This same-instance safety record survives searches and
                // reappearances. A read/reopen is not authoritative rollback.
                self.managementFailure = ManagementFailure(
                    snapshot: snapshot, action: .delete,
                    message: error.localizedDescription, deletionOutcomeIsUncertain: true
                )
            }
        }
    }

    private func mayEnterDeletion(_ request: DeletionRequest) -> Bool {
        pendingDeletion?.id == request.id && presentationID == request.ownerID
            && isVisible && !hasCompletedSelection && !isInstalling && creation == nil
            && isCurrentManagementSnapshot(request.snapshot)
            && request.snapshot.type.isDeletable
            && accountParticipantStorage.canEdit(spaceId: spaceId)
    }

    private func finishDeletionReservation(_ request: DeletionRequest) {
        guard pendingDeletion?.id == request.id else { return }
        pendingDeletion = nil
        managementTask = nil
        isManagingType = false
        managingTypeID = nil
    }

    private func isUncertainDeletionTarget(_ type: ObjectType) -> Bool {
        guard let failure = managementFailure, failure.deletionOutcomeIsUncertain else { return false }
        return failure.snapshot.type.id.utf8.elementsEqual(type.id.utf8)
            && failure.snapshot.type.spaceId.utf8.elementsEqual(type.spaceId.utf8)
    }

    private func isCurrentManagementSnapshot(_ snapshot: ManagementSnapshot) -> Bool {
        guard snapshot.section != .library,
              !snapshot.type.id.isEmpty,
              snapshot.type.spaceId.utf8.elementsEqual(spaceId.utf8),
              containsCurrent(snapshot.type, section: snapshot.section, requestID: snapshot.requestID),
              case .searchResults(let sections) = state else { return false }
        return sections.contains { section in
            section.section == snapshot.section && section.requestID == snapshot.requestID
                && section.types.contains { $0.type == snapshot.type && $0.isDefault == snapshot.isDefault }
        }
    }

    // Preserve the original method signatures for existing source callers.
    // The actual View uses the rendered-snapshot entry above, not these
    // compatibility adapters that can only validate the current supplied type.
    func deleteType(_ type: ObjectType) {
        guard let snapshot = currentManagementSnapshot(for: type) else { return }
        performTypeManagement(.delete, snapshot: snapshot)
    }

    func setDefaultType(_ type: ObjectType) {
        guard let snapshot = currentManagementSnapshot(for: type) else { return }
        performTypeManagement(.setDefault, snapshot: snapshot)
    }

    func addPinedType(_ type: ObjectType) {
        guard let snapshot = currentManagementSnapshot(for: type) else { return }
        performTypeManagement(.pin, snapshot: snapshot)
    }

    func removePinedType(_ type: ObjectType) {
        guard let snapshot = currentManagementSnapshot(for: type) else { return }
        performTypeManagement(.unpin, snapshot: snapshot)
    }

    private func currentManagementSnapshot(for type: ObjectType) -> ManagementSnapshot? {
        guard case .searchResults(let sections) = state else { return nil }
        for section in sections {
            if let row = section.types.first(where: {
                $0.type.id.utf8.elementsEqual(type.id.utf8)
                    && $0.type.spaceId.utf8.elementsEqual(type.spaceId.utf8) && $0.type == type
            }) {
                return ManagementSnapshot(
                    type: row.type, section: section.section,
                    requestID: section.requestID, isDefault: row.isDefault
                )
            }
        }
        return nil
    }
    
    // MARK: - Private
    private func buildTypeData(types: [ObjectType], defaultType: ObjectType) -> [ObjectTypeData] {
        return types.map { type in
            ObjectTypeData(
                type: type,
                isDefault: defaultType.id == type.id
            )
        }
    }
}
