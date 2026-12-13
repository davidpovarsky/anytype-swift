import Foundation
import Services

/// The existing Home coordinator supplies UI correspondence only. This is not
/// a native account lease, write owner, recovery service, or storage receipt.
@MainActor
struct HomepageCreatePickerWorkflow {
    let canAdmit: () -> Bool
    let admit: () -> Bool
    let canPublish: () -> Bool
    /// nil means that an admitted service call threw. Creation may have happened.
    let didSettle: (HomepagePickerResult?) -> Void
    let close: () -> Void
    /// Retains an original partial return without publishing a successful Home.
    var didRetainCreation: ((HomepageCreationFailure) -> Void)? = nil
}

@MainActor
@Observable
final class HomepageCreatePickerViewModel {

    @ObservationIgnored @Injected(\.homepagePickerService)
    private var homepagePickerService: any HomepagePickerServiceProtocol

    enum Phase: Equatable {
        case idle
        case running
        case returned
        case uncertain
    }

    enum Notice: Equatable {
        case contextChanged
        case uncertain
        case homepageUnconfirmed
        case unexpectedResult
        case completionUnavailable
    }

    private enum Action {
        case create(HomepagePickerOption)
        case widgets
    }

    private enum WorkflowError: Error {
        case contextChanged
        case unexpectedResult
    }

    var selectedOption: HomepagePickerOption = .object(.chat)
    var dismiss = false
    private(set) var phase: Phase = .idle
    private(set) var notice: Notice?
    private(set) var actualResult: HomepagePickerResult?
    private(set) var creationFailure: HomepageCreationFailure?
    private(set) var admittedOption: HomepagePickerOption?
    private(set) var isVisible = false

    let options = HomepagePickerOption.allCases

    @ObservationIgnored
    private let spaceId: String
    @ObservationIgnored
    private let onFinish: (HomepagePickerResult) async throws -> Void
    @ObservationIgnored
    private let workflow: HomepageCreatePickerWorkflow?
    @ObservationIgnored
    private let serviceOverride: (any HomepagePickerServiceProtocol)?
    @ObservationIgnored
    private var operation: Task<Void, Error>?
    @ObservationIgnored
    private var presentationRetired = false

    init(
        spaceId: String,
        service: (any HomepagePickerServiceProtocol)? = nil,
        workflow: HomepageCreatePickerWorkflow? = nil,
        onFinish: @escaping (HomepagePickerResult) async throws -> Void
    ) {
        self.spaceId = spaceId
        self.serviceOverride = service
        self.workflow = workflow
        self.onFinish = onFinish
    }

    var isWorking: Bool { phase == .running }

    var canSubmit: Bool {
        phase == .idle && isVisible && !presentationRetired && !spaceId.isEmpty
            && (workflow?.canAdmit() ?? true)
    }

    var canClose: Bool { !isWorking && notice != nil }

    var noticeText: String? {
        guard let notice else { return nil }
        let hebrew = Locale.preferredLanguages.first?.hasPrefix("he") == true
        switch notice {
        case .contextChanged:
            return hebrew
                ? "המרחב או ההרשאה השתנו. אפשר לסגור את החלון בלי ליצור דף בית."
                : "The space or permission changed. You can close this window without creating a homepage."
        case .uncertain:
            return hebrew
                ? "לא התקבלה תוצאה מלאה. ייתכן שהאובייקט כבר נוצר או שדף הבית השתנה. הבחירה נשמרת כאן; יצירה נוספת אינה זמינה כדי למנוע כפילות. סגירה אינה מבטלת את הפעולה."
                : "The operation did not return a complete result. The object may already exist or the homepage may have changed. Your choice stays here; another creation is unavailable to avoid duplicates. Closing does not undo the operation."
        case .homepageUnconfirmed:
            return hebrew
                ? "האובייקט נוצר, אך הגדרת דף הבית לא אושרה. אפשר לסגור את החלון. יצירה נוספת אינה זמינה כדי למנוע כפילות."
                : "The object was created, but the homepage setting was not confirmed. You can close this window. Another creation is unavailable to avoid duplicates."
        case .unexpectedResult:
            return hebrew
                ? "השירות החזיר תוצאה שאי אפשר לפתוח בבטחה במרחב הזה. לא ניצור אובייקט נוסף. אפשר לסגור את החלון."
                : "The service returned a result that cannot be opened safely in this space. No additional object will be created. You can close this window."
        case .completionUnavailable:
            return hebrew
                ? "השירות סיים את הפעולה, אך אי אפשר להמשיך למסך מהחלון הזה. התוצאה נשמרת כאן ולא ניצור שוב. אפשר לסגור את החלון."
                : "The service returned a result, but this window cannot continue to the destination. The result is retained here and creation will not be repeated. You can close this window."
        }
    }

    func presentationDidAppear() {
        guard !presentationRetired else { return }
        isVisible = true
    }

    func presentationDidDisappear() {
        isVisible = false
        presentationRetired = true
        // Do not cancel an admitted native service call. Caller cancellation is
        // not a native drain acknowledgement in the original Invocation API.
    }

    func closeWithoutChangingHomepage() {
        guard canClose else { return }
        workflow?.close()
        dismiss = true
    }

    func onCreate() async throws {
        try await start(.create(selectedOption))
    }

    func onNotNow() async throws {
        try await start(.widgets)
    }

    private func start(_ action: Action) async throws {
        // A cancelled waiter must not claim or retire somebody else's operation.
        try Task.checkCancellation()
        guard phase == .idle else { return }
        guard canSubmit, workflow?.admit() ?? true else {
            notice = .contextChanged
            throw WorkflowError.contextChanged
        }

        // Admission and the frozen option precede the first suspension.
        phase = .running
        notice = nil
        if case .create(let option) = action {
            admittedOption = option
            AnytypeAnalytics.instance().logCreateHomePage(type: option.analyticsType)
        }
        let service = serviceOverride ?? homepagePickerService

        // Inherits the actual caller's TaskLocals. Never detached and never
        // cancelled by disappearance, dismissal, role loss, or a cancelled waiter.
        let retained = Task { @MainActor [self] in
            defer { operation = nil }
            let result: HomepagePickerResult
            do {
                switch action {
                case .create(let option):
                    let value = try await service.createHomepage(spaceId: spaceId, option: option)
                    result = .homepageSet(value)
                case .widgets:
                    try await service.setHomepage(spaceId: spaceId, homepage: .widgets)
                    result = .later
                }
            } catch {
                phase = .uncertain
                notice = .uncertain
                if case .create = action, let failure = error as? HomepageCreationFailure {
                    creationFailure = failure
                    notice = failure.spaceId.utf8.elementsEqual(spaceId.utf8)
                        && !failure.createdObject.id.isEmpty
                        && failure.createdObject.spaceId.utf8.elementsEqual(spaceId.utf8)
                        ? .homepageUnconfirmed : .unexpectedResult
                    workflow?.didRetainCreation?(failure)
                }
                workflow?.didSettle(nil)
                throw error
            }

            // Preserve the original typed return even when its UI has retired.
            // A return is not a claim of durability or a cross-session recovery.
            actualResult = result
            phase = .returned
            workflow?.didSettle(result)
            guard isQualified(result, for: action) else {
                notice = .unexpectedResult
                throw WorkflowError.unexpectedResult
            }
            guard isVisible, !presentationRetired, workflow?.canPublish() ?? true else {
                notice = .completionUnavailable
                return
            }

            do {
                try await onFinish(result)
            } catch {
                notice = .completionUnavailable
                throw error
            }
            guard isVisible, !presentationRetired, workflow?.canPublish() ?? true else {
                notice = .completionUnavailable
                return
            }
            dismiss = true
        }
        operation = retained
        try await retained.value
    }

    private func isQualified(_ result: HomepagePickerResult, for action: Action) -> Bool {
        switch (action, result) {
        case (.widgets, .later):
            return true
        case (.create, .homepageSet(.object(let details))):
            return !details.id.isEmpty && details.spaceId.utf8.elementsEqual(spaceId.utf8)
        default:
            return false
        }
    }
}
