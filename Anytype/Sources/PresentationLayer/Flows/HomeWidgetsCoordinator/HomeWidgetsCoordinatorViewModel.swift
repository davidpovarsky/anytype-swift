import SwiftUI
import DeepLinks
import Services
import Combine
import AnytypeCore

@MainActor
@Observable
final class HomeWidgetsCoordinatorViewModel: HomeWidgetsModuleOutput, SetObjectCreationCoordinatorOutput {

    let spaceInfo: AccountInfo
    @ObservationIgnored
    var pageNavigation: PageNavigation?

    var showChangeTypeData: WidgetTypeChangeData?
    var createTypeData: CreateObjectTypeData?
    var deleteSystemWidgetConfirmationData: DeleteSystemWidgetConfirmationData?
    var showGlobalSearchData: GlobalSearchModuleData?
    var spaceShareData: SpaceShareData?
    var qrCodeInviteData: URLIdentifiable?
    var showHomeChangePicker = false
    var showHomepagePicker = false
    private(set) var homepageMutationAttempted = false
    private(set) var homepageOutcomeUncertain = false
    private(set) var homepageCreationFailure: HomepageCreationFailure?
    private(set) var homepageParentVisible = false

    private struct HomepageIdentity {
        let spaceViewID: String
        let spaceID: String
        let participantID: String
        let participantIdentity: String
        let participantSpaceID: String
        let permission: ParticipantPermissions
        let status: ParticipantStatus

        init?(_ value: ParticipantSpaceViewData) {
            guard let participant = value.participant else { return nil }
            spaceViewID = value.spaceView.id
            spaceID = value.spaceView.targetSpaceId
            participantID = participant.id
            participantIdentity = participant.identity
            participantSpaceID = participant.spaceId
            permission = participant.permission
            status = participant.status
        }

        func matches(_ value: ParticipantSpaceViewData) -> Bool {
            guard let participant = value.participant else { return false }
            return spaceViewID.utf8.elementsEqual(value.spaceView.id.utf8)
                && spaceID.utf8.elementsEqual(value.spaceView.targetSpaceId.utf8)
                && participantID.utf8.elementsEqual(participant.id.utf8)
                && participantIdentity.utf8.elementsEqual(participant.identity.utf8)
                && participantSpaceID.utf8.elementsEqual(participant.spaceId.utf8)
                && permission == participant.permission && status == participant.status
        }
    }

    private struct HomepagePresentation {
        let id: UUID
        let identity: HomepageIdentity
        var appeared = false
        var dismissed = false
        var retired = false
        var admitted = false
        var settled = false
        var knownResult: HomepagePickerResult?
        var pendingResult: HomepagePickerResult?
    }

    private enum HomepagePresentationError: Error {
        case stale
        case invalidResult
    }

    private struct HomepageReader {
        let id: UUID
        let task: Task<Void, Never>
    }

    private var homepagePresentation: HomepagePresentation?
    @ObservationIgnored private var homepageAdmittedPresentationID: UUID?
    @ObservationIgnored private var homepageReader: HomepageReader?
    @ObservationIgnored private var homepageReaderStartID: UUID?
    @ObservationIgnored private var homepageContextRetired = false
    @ObservationIgnored private var homepageHasObservedHome = false
    @ObservationIgnored private let homepageStorageOverride: (any ParticipantSpacesStorageProtocol)?
    @ObservationIgnored private let homepageStateOverride: (any ApplicationStateServiceProtocol)?

    var homepagePresentationID: UUID? { homepagePresentation?.id }
    var showManageSections = false
    var shouldDismissOverlay = false

    @Injected(\.legacySetObjectCreationCoordinator) @ObservationIgnored
    private var setObjectCreationCoordinator: any SetObjectCreationCoordinatorProtocol
    @Injected(\.pendingShareService) @ObservationIgnored
    private var pendingShareService: any PendingShareServiceProtocol
    @Injected(\.participantSpacesStorage) @ObservationIgnored
    private var participantSpacesStorage: any ParticipantSpacesStorageProtocol
    @Injected(\.pendingShareStorage) @ObservationIgnored
    private var pendingShareStorage: any PendingShareStorageProtocol
    @Injected(\.applicationStateService) @ObservationIgnored
    private var applicationStateService: any ApplicationStateServiceProtocol

    init(
        info: AccountInfo,
        homepageStorage: (any ParticipantSpacesStorageProtocol)? = nil,
        homepageState: (any ApplicationStateServiceProtocol)? = nil
    ) {
        self.spaceInfo = info
        self.homepageStorageOverride = homepageStorage
        self.homepageStateOverride = homepageState
    }

    deinit {
        // Only this coordinator's UI reader is cancelled, never a provider or write.
        homepageReader?.task.cancel()
    }

    private var homepageStorage: any ParticipantSpacesStorageProtocol {
        homepageStorageOverride ?? participantSpacesStorage
    }

    private var homepageState: any ApplicationStateServiceProtocol {
        homepageStateOverride ?? applicationStateService
    }

    func homepageParentDidAppear(info: AccountInfo) {
        homepageParentContextChanged(info: info)
        guard !homepageContextRetired else { return }
        homepageParentVisible = true
        if homepageReader != nil {
            receiveHomepageState(
                spaces: homepageStorage.allParticipantSpaces, applicationState: homepageState.state
            )
        }
        continueHomepageAfterDismissal()
    }

    func homepageParentDidDisappear() {
        homepageParentVisible = false
        // The actual owned sheet may cover this view. Only its matching
        // onDismiss, followed by a real parent appearance when needed, can resume.
    }

    func homepageParentContextChanged(info: AccountInfo) {
        guard info == spaceInfo,
              info.accountSpaceId.utf8.elementsEqual(spaceInfo.accountSpaceId.utf8) else {
            homepageContextRetired = true
            retireHomepagePresentation()
            return
        }
    }

    func startSpaceViewTask() async {
        guard !Task.isCancelled, !homepageContextRetired else { return }
        // Reserve before draining: two replacement callers cannot both install.
        let startID = UUID()
        homepageReaderStartID = startID
        let previous = homepageReader
        previous?.task.cancel()
        await previous?.task.value
        guard !Task.isCancelled, homepageReaderStartID == startID,
              !homepageContextRetired else {
            if homepageReaderStartID == startID {
                homepageReaderStartID = nil
                retireHomepagePresentation()
            }
            return
        }

        let storage = homepageStorage
        let state = homepageState
        let retained = Task { @MainActor [weak self] in
            // Unlike compactMap(participantSpaceView), the full original
            // snapshot also delivers removal of this Space.
            let updates = storage.allParticipantSpacesPublisher.combineLatest(state.statePublisher)
            for await (spaces, applicationState) in updates.values {
                guard !Task.isCancelled else { break }
                guard let self, self.homepageReaderStartID == startID else { break }
                self.receiveHomepageState(spaces: spaces, applicationState: applicationState)
            }
            self?.finishHomepageReader(id: startID)
        }
        homepageReader = HomepageReader(id: startID, task: retained)
        await withTaskCancellationHandler {
            await retained.value
        } onCancel: {
            retained.cancel()
        }
    }

    private func finishHomepageReader(id: UUID) {
        guard homepageReader?.id == id else { return }
        homepageReader = nil
        // An older reader's defer must never clear a reserved replacement.
        guard homepageReaderStartID == id else { return }
        homepageReaderStartID = nil
        retireHomepagePresentation()
    }

    private func receiveHomepageState(
        spaces: [ParticipantSpaceViewData],
        applicationState: ApplicationState
    ) {
        guard !homepageContextRetired else { return }
        guard applicationState == .home else {
            if homepageHasObservedHome { homepageContextRetired = true }
            retireHomepagePresentation()
            return
        }
        homepageHasObservedHome = true
        let current = spaces.first { $0.spaceView.targetSpaceId == spaceInfo.accountSpaceId }
        guard let current, isCurrentHomepageSpace(current) else {
            retireHomepagePresentation()
            return
        }

        if let presentation = homepagePresentation {
            guard !presentation.retired, presentation.identity.matches(current) else {
                retireHomepagePresentation()
                return
            }
            // A successful original write can publish the new raw homepage
            // before it returns. Do not misclassify that as an unrelated failure.
            if !presentation.admitted && current.spaceView.homepage != .empty {
                retireHomepagePresentation()
            }
            return
        }

        guard homepageParentVisible, !homepageMutationAttempted,
              current.spaceView.homepage == .empty,
              let identity = HomepageIdentity(current) else { return }
        homepagePresentation = HomepagePresentation(id: UUID(), identity: identity)
        showHomepagePicker = true
    }

    private func isCurrentHomepageSpace(_ value: ParticipantSpaceViewData) -> Bool {
        value.spaceView.targetSpaceId.utf8.elementsEqual(spaceInfo.accountSpaceId.utf8)
            && value.participant?.spaceId.utf8.elementsEqual(spaceInfo.accountSpaceId.utf8) == true
            && value.canSetHomepage && !value.spaceView.isOneToOne
    }

    private func currentHomepageContextMatches(_ presentation: HomepagePresentation) -> Bool {
        guard !homepageContextRetired, homepageState.state == .home,
              let current = homepageStorage.participantSpaceView(spaceId: spaceInfo.accountSpaceId),
              isCurrentHomepageSpace(current) else { return false }
        return presentation.identity.matches(current)
    }

    private func canAdmitHomepageOperation(id: UUID) -> Bool {
        guard let presentation = homepagePresentation, presentation.id == id,
              presentation.appeared, !presentation.dismissed, !presentation.retired,
              !presentation.admitted, !homepageMutationAttempted, showHomepagePicker,
              currentHomepageContextMatches(presentation),
              let current = homepageStorage.participantSpaceView(spaceId: spaceInfo.accountSpaceId)
        else { return false }
        return current.spaceView.homepage == .empty
    }

    private func admitHomepageOperation(id: UUID) -> Bool {
        guard canAdmitHomepageOperation(id: id) else { return false }
        homepageMutationAttempted = true
        homepageAdmittedPresentationID = id
        homepagePresentation?.admitted = true
        return true
    }

    private func canPublishHomepageResult(id: UUID) -> Bool {
        guard let presentation = homepagePresentation, presentation.id == id,
              presentation.admitted, !presentation.retired, !presentation.dismissed else { return false }
        return currentHomepageContextMatches(presentation)
    }

    func homepageWorkflow(id: UUID) -> HomepageCreatePickerWorkflow {
        HomepageCreatePickerWorkflow(
            canAdmit: { [weak self] in self?.canAdmitHomepageOperation(id: id) ?? false },
            admit: { [weak self] in self?.admitHomepageOperation(id: id) ?? false },
            canPublish: { [weak self] in self?.canPublishHomepageResult(id: id) ?? false },
            didSettle: { [weak self] result in
                guard let self else { return }
                if self.homepageAdmittedPresentationID == id {
                    self.homepageAdmittedPresentationID = nil
                }
                guard self.homepagePresentation?.id == id else { return }
                self.homepagePresentation?.settled = true
                self.homepagePresentation?.knownResult = result
                if result == nil { self.homepageOutcomeUncertain = true }
            },
            close: { [weak self] in self?.closeHomepageWithoutAnotherWrite(id: id) },
            didRetainCreation: { [weak self] failure in
                // Keep the admitted operation's actual object even if its sheet
                // has already dismissed. This does not stage navigation or a retry.
                guard let self, self.homepageAdmittedPresentationID == id else { return }
                self.homepageAdmittedPresentationID = nil
                self.homepageCreationFailure = failure
                self.homepageOutcomeUncertain = true
            }
        )
    }

    func homepagePickerDidAppear(id: UUID) {
        guard let presentation = homepagePresentation, presentation.id == id,
              !presentation.retired, currentHomepageContextMatches(presentation) else {
            if homepagePresentation?.id == id { retireHomepagePresentation() }
            return
        }
        homepagePresentation?.appeared = true
    }

    func isHomepagePickerPresented(id: UUID?) -> Bool {
        id != nil && homepagePresentation?.id == id && showHomepagePicker
    }

    func homepagePickerBindingChanged(_ presented: Bool, id: UUID?) {
        guard let id, homepagePresentation?.id == id else { return }
        guard !presented else { return } // Only the actual eligibility reader opens it.
        showHomepagePicker = false
        if homepagePresentation?.pendingResult == nil {
            // Binding retirement is not physical dismissal, and cannot authorize
            // a late completion to navigate from a departing child.
            homepagePresentation?.retired = true
        }
    }

    func stageHomepagePickerResult(_ result: HomepagePickerResult, id: UUID) throws {
        guard canPublishHomepageResult(id: id),
              homepagePresentation?.settled == true else { throw HomepagePresentationError.stale }
        switch result {
        case .later:
            break
        case .homepageSet(.object(let details)):
            guard !details.id.isEmpty,
                  details.spaceId.utf8.elementsEqual(spaceInfo.accountSpaceId.utf8)
            else { throw HomepagePresentationError.invalidResult }
        case .homepageSet(.widgets):
            throw HomepagePresentationError.invalidResult
        }
        guard let known = homepagePresentation?.knownResult,
              homepageResultsMatch(known, result) else { throw HomepagePresentationError.invalidResult }
        guard homepagePresentation?.pendingResult == nil else { return }
        homepagePresentation?.pendingResult = known
        showHomepagePicker = false
        // No navigation until this exact sheet actually dismisses.
    }

    private func homepageResultsMatch(_ lhs: HomepagePickerResult, _ rhs: HomepagePickerResult) -> Bool {
        switch (lhs, rhs) {
        case (.later, .later):
            return true
        case (.homepageSet(.object(let a)), .homepageSet(.object(let b))):
            return a == b && a.id.utf8.elementsEqual(b.id.utf8)
                && a.spaceId.utf8.elementsEqual(b.spaceId.utf8)
        default:
            return false
        }
    }

    private func closeHomepageWithoutAnotherWrite(id: UUID) {
        guard let presentation = homepagePresentation, presentation.id == id,
              !presentation.admitted || presentation.settled else { return }
        retireHomepagePresentation()
    }

    func homepagePickerDidDismiss(id: UUID) {
        guard homepagePresentation?.id == id else { return }
        showHomepagePicker = false
        homepagePresentation?.dismissed = true
        if homepagePresentation?.retired == true || homepagePresentation?.pendingResult == nil {
            homepagePresentation = nil
            return
        }
        continueHomepageAfterDismissal()
    }

    private func retireHomepagePresentation() {
        showHomepagePicker = false
        homepagePresentation?.retired = true
        homepagePresentation?.pendingResult = nil
        if homepagePresentation?.dismissed == true { homepagePresentation = nil }
        // Retain the identity until matching onDismiss. Never cancel a mutation
        // or clear the same-coordinator attempted/uncertain barrier on UI reopen.
    }

    private func continueHomepageAfterDismissal() {
        guard let presentation = homepagePresentation,
              presentation.dismissed, !presentation.retired,
              homepageParentVisible, let result = presentation.pendingResult else { return }
        guard currentHomepageContextMatches(presentation) else {
            retireHomepagePresentation()
            return
        }
        if case .homepageSet = result, pageNavigation == nil { return }
        homepagePresentation = nil
        // Consume once before invoking the unchanged original navigation body.
        onHomepagePickerFinished(result: result)
    }

    func onHomepagePickerFinished(result: HomepagePickerResult) {
        showHomepagePicker = false
        guard case .homepageSet(let value) = result, case .object(let details) = value else { return }
        if FeatureFlags.fixChannelHomeBackNavigation {
            if let homeData = details.screenData().homeSlotValue {
                pageNavigation?.replaceHome(spaceInfo.accountSpaceId, homeData)
            }
        } else {
            pageNavigation?.open(details.screenData())
        }
    }

    func startPendingShareRetryTask() async {
        let spaceId = spaceInfo.accountSpaceId
        guard pendingShareStorage.pendingState(for: spaceId) != nil else { return }

        for await participantSpaceView in participantSpacesStorage.participantSpaceViewPublisher(spaceId: spaceId).values {
            guard pendingShareStorage.pendingState(for: spaceId) != nil else { return }

            if participantSpaceView.spaceView.isActive {
                await pendingShareService.retryIfNeeded(spaceId: spaceId)
                if pendingShareStorage.pendingState(for: spaceId) == nil { return }
            }
        }
    }

    // MARK: - HomeWidgetsModuleOutput

    func onSpaceSelected() {
        pageNavigation?.open(.spaceInfo(.settings(spaceId: spaceInfo.accountSpaceId)))
    }

    func onCreateObjectType() {
        createTypeData = CreateObjectTypeData(spaceId: spaceInfo.accountSpaceId, name: "", route: .screenWidget)
    }

    func onChangeHome() {
        showHomeChangePicker = true
    }

    func onHomeObjectSelected(screenData: ScreenData) {
        shouldDismissOverlay = true
        pageNavigation?.popToFirstInSpace()
    }

    func onObjectSelected(screenData: ScreenData) {
        pageNavigation?.open(screenData)
    }

    func onChangeWidgetType(widgetId: String, context: AnalyticsWidgetContext) {
        showChangeTypeData = WidgetTypeChangeData(
            widgetObjectId: spaceInfo.widgetsId,
            widgetSpaceId: spaceInfo.accountSpaceId,
            widgetId: widgetId,
            context: context,
            onFinish: { [weak self] in
                self?.showChangeTypeData = nil
            }
        )
    }

    func onCreateObjectInSetDocument(setDocument: some SetDocumentProtocol) {
        setObjectCreationCoordinator.startCreateObject(
            setDocument: setDocument,
            mode: .fullscreen,
            output: self,
            customAnalyticsRoute: .widget
        )
    }

    func showDeleteSystemWidgetAlert(data: DeleteSystemWidgetConfirmationData) {
        deleteSystemWidgetConfirmationData = data
    }

    func onSpaceChatMembersSelected(spaceId: String, route: SettingsSpaceShareRoute) {
        spaceShareData = SpaceShareData(spaceId: spaceId, route: route)
    }

    func onSpaceChatShowQrCodeSelected(url: URL) {
        qrCodeInviteData = url.identifiable
    }

    func onManageSectionsSelected() {
        showManageSections = true
    }

    // MARK: - SetObjectCreationCoordinatorOutput

    func showEditorScreen(data: ScreenData) {
        pageNavigation?.open(data)
    }
}

// MARK: - HomeBottomNavigationPanelModuleOutput

extension HomeWidgetsCoordinatorViewModel: HomeBottomNavigationPanelModuleOutput {
    func onSearchSelected() {
        if FeatureFlags.unifiedSearch {
            // The hub coordinator owns the unified search overlay
            pageNavigation?.openSearch()
        } else {
            showGlobalSearchData = GlobalSearchModuleData(spaceId: spaceInfo.accountSpaceId) { [weak self] screenData in
                self?.pageNavigation?.open(screenData)
            }
        }
    }

    func onCreateObjectSelected(screenData: ScreenData) {
        pageNavigation?.open(screenData)
    }

    func onAddMediaSelected(spaceId: String) {
        anytypeAssertionFailure("Unsupported method: onAddMediaSelected")
    }

    func onCameraSelected(spaceId: String) {
        anytypeAssertionFailure("Unsupported method: onCameraSelected")
    }

    func onAddFilesSelected(spaceId: String) {
        anytypeAssertionFailure("Unsupported method: onAddFilesSelected")
    }

    func onShowWidgetsOverlay(spaceId: String) {
        anytypeAssertionFailure("Unsupported method: onShowWidgetsOverlay")
    }
}
