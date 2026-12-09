import Foundation
import Services
import SwiftUI
import UIKit
import AnytypeCore
@preconcurrency import Combine

enum ObjectLayoutPickerMode: Equatable, Sendable {
    case type
    case object
}

@MainActor
@Observable
final class ObjectLayoutPickerViewModel {
    enum EditingAvailability: Equatable {
        case unavailable
        case readOnly
        case editable
    }

    struct OperationFailure: Identifiable {
        let id = UUID()
        let message: String
    }

    private(set) var selectedLayout: DetailsLayout = .basic
    private(set) var presentationID: UUID?
    private(set) var hasLiveDetails = false
    private(set) var editingAvailability: EditingAvailability = .unavailable
    private(set) var isPerformingOperation = false
    private(set) var operationFailure: OperationFailure?

    var canSelectLayout: Bool {
        guard !isPerformingOperation, let presentation else { return false }
        return mayEdit(in: presentation)
    }

    var canRetryOperation: Bool {
        guard operationFailure != nil, let failedLayout, canSelectLayout else { return false }
        return DetailsLayout.editorLayouts.contains(failedLayout)
    }

    @ObservationIgnored private let mode: ObjectLayoutPickerMode
    @ObservationIgnored private let objectId: String
    @ObservationIgnored private let spaceId: String
    @ObservationIgnored private let analyticsType: AnalyticsObjectType
    @ObservationIgnored private let detailsService: any DetailsServiceProtocol
    @ObservationIgnored private let openDocumentsProvider: any OpenedDocumentsProviderProtocol
    @ObservationIgnored private let recordSuccessfulChange: @MainActor (ObjectLayoutPickerMode, DetailsLayout) -> Void
    @ObservationIgnored private let selectionFeedback: @MainActor () -> Void

    @ObservationIgnored
    private lazy var document: any BaseDocumentProtocol = {
        openDocumentsProvider.document(objectId: objectId, spaceId: spaceId)
    }()

    @ObservationIgnored private var presentation: Presentation?
    @ObservationIgnored private var observationID: UUID?
    @ObservationIgnored private var observation: AnyCancellable?
    @ObservationIgnored private var pendingMutation: Mutation?
    @ObservationIgnored private var mutationTask: Task<Void, Never>?
    @ObservationIgnored private var failedLayout: DetailsLayout?

    private struct Presentation: Sendable {
        let id = UUID()
        let documentIdentity: ObjectIdentifier
        let objectID: String
        let spaceID: String
        let lifetime = ObjectLayoutPickerReadLifetime()
    }

    private struct Mutation {
        let id = UUID()
        let presentation: Presentation
        let layout: DetailsLayout
        let onSuccess: @MainActor () -> Void
    }

    convenience init(mode: ObjectLayoutPickerMode, objectId: String, spaceId: String, analyticsType: AnalyticsObjectType) {
        self.init(
            mode: mode,
            objectId: objectId,
            spaceId: spaceId,
            analyticsType: analyticsType,
            detailsService: Container.shared.detailsService(),
            openDocumentsProvider: Container.shared.openedDocumentProvider(),
            recordSuccessfulChange: { mode, layout in
                switch mode {
                case .type:
                    AnytypeAnalytics.instance().logChangeRecommendedLayout(objectType: analyticsType, layout: layout)
                case .object:
                    AnytypeAnalytics.instance().logLayoutChange(layout)
                }
            },
            selectionFeedback: {
                UISelectionFeedbackGenerator().selectionChanged()
            }
        )
    }

    // Production and component fixtures use the same original service and provider protocols.
    init(
        mode: ObjectLayoutPickerMode,
        objectId: String,
        spaceId: String,
        analyticsType: AnalyticsObjectType,
        detailsService: any DetailsServiceProtocol,
        openDocumentsProvider: any OpenedDocumentsProviderProtocol,
        recordSuccessfulChange: @escaping @MainActor (ObjectLayoutPickerMode, DetailsLayout) -> Void,
        selectionFeedback: @escaping @MainActor () -> Void
    ) {
        self.mode = mode
        self.objectId = objectId
        self.spaceId = spaceId
        self.analyticsType = analyticsType
        self.detailsService = detailsService
        self.openDocumentsProvider = openDocumentsProvider
        self.recordSuccessfulChange = recordSuccessfulChange
        self.selectionFeedback = selectionFeedback
    }

    deinit {
        presentation?.lifetime.retire()
        // An admitted mutation keeps its original service return; it is never cancelled here.
    }

    // MARK: - One matching original document observation

    func startDocumentSubscription() async {
        // A cancelled SwiftUI task has not acquired the lazy original provider or a presentation.
        guard !Task.isCancelled else { return }
        if let previous = presentation {
            retirePresentation(previous)
        }
        let next = Presentation(
            documentIdentity: ObjectIdentifier(document),
            objectID: objectId,
            spaceID: spaceId
        )
        presentation = next
        presentationID = next.id
        operationFailure = nil
        failedLayout = nil
        observationID = next.id
        refreshFromDocument(in: next)

        observation = document.syncPublisher
            .receive(on: DispatchQueue.main)
            .sink { [weak self, next] _ in
                guard !next.lifetime.isRetired else { return }
                Task { @MainActor [weak self] in
                    self?.refreshFromDocument(in: next)
                }
            }

        await withTaskCancellationHandler {
            await next.lifetime.waitUntilRetired()
        } onCancel: { [weak self, next] in
            // Close the gate synchronously, before a queued MainActor delivery can publish.
            next.lifetime.retire()
            Task { @MainActor [weak self] in
                self?.retirePresentation(next)
            }
        }
        retirePresentation(next)
    }

    func onDisappear(presentationID: UUID?) {
        guard let current = currentPresentation(matching: presentationID) else { return }
        retirePresentation(current)
    }

    @discardableResult
    func close(presentationID: UUID?) -> Bool {
        guard let current = currentPresentation(matching: presentationID) else { return false }
        retirePresentation(current)
        return true
    }

    private func retirePresentation(_ retired: Presentation) {
        retired.lifetime.retire()
        if observationID == retired.id {
            // This is the original publisher subscription, not the provider-owned document.
            observation?.cancel()
            observation = nil
            observationID = nil
        }
        guard presentation?.id == retired.id else { return }
        presentation = nil
        presentationID = nil
        hasLiveDetails = false
        editingAvailability = .unavailable
        operationFailure = nil
        failedLayout = nil
        // Keep any pending mutation reserved until its original async service returns.
    }

    private func ownsPresentation(_ candidate: Presentation) -> Bool {
        presentation?.id == candidate.id
            && !candidate.lifetime.isRetired
            && ObjectIdentifier(document) == candidate.documentIdentity
            && document.objectId == candidate.objectID
            && document.spaceId == candidate.spaceID
            && document.mode.isHandling
    }

    private func currentPresentation(matching id: UUID?) -> Presentation? {
        guard let id, let current = presentation, current.id == id,
              !current.lifetime.isRetired else { return nil }
        return current
    }

    private func liveDetails(in candidate: Presentation) -> ObjectDetails? {
        guard ownsPresentation(candidate), document.isOpened,
              let details = document.details,
              details.id == candidate.objectID,
              details.spaceId == candidate.spaceID else { return nil }
        return details
    }

    private func availability(in candidate: Presentation) -> EditingAvailability {
        guard let details = liveDetails(in: candidate) else { return .unavailable }
        switch mode {
        case .type:
            guard details.isObjectType, details.recommendedLayoutValue.isEditorLayout else { return .unavailable }
            return document.permissions.canEditDetails ? .editable : .readOnly
        case .object:
            guard details.resolvedLayoutValue.isEditorLayout else { return .unavailable }
            return document.permissions.canChangeLayout ? .editable : .readOnly
        }
    }

    private func mayEdit(in candidate: Presentation) -> Bool {
        availability(in: candidate) == .editable
    }

    private func refreshFromDocument(in candidate: Presentation) {
        guard observationID == candidate.id, presentation?.id == candidate.id,
              !candidate.lifetime.isRetired else { return }
        guard let details = liveDetails(in: candidate) else {
            hasLiveDetails = false
            editingAvailability = .unavailable
            return
        }
        hasLiveDetails = true
        switch mode {
        case .type:
            selectedLayout = details.recommendedLayoutValue ?? .basic
        case .object:
            selectedLayout = details.resolvedLayoutValue
        }
        editingAvailability = availability(in: candidate)
    }

    // MARK: - Original native mutation, reserved through return and callbacks

    func didSelectLayout(_ layout: DetailsLayout) {
        didSelectLayout(layout, presentationID: presentationID, onSuccess: {})
    }

    @discardableResult
    func didSelectLayout(
        _ layout: DetailsLayout,
        presentationID: UUID?,
        onSuccess: @escaping @MainActor () -> Void
    ) -> Bool {
        guard let current = currentPresentation(matching: presentationID) else { return false }
        guard !isPerformingOperation, pendingMutation == nil,
              DetailsLayout.editorLayouts.contains(layout), mayEdit(in: current) else {
            refreshFromDocument(in: current)
            return false
        }
        let request = Mutation(presentation: current, layout: layout, onSuccess: onSuccess)
        pendingMutation = request
        isPerformingOperation = true
        operationFailure = nil
        failedLayout = nil
        mutationTask = Task { @MainActor [weak self] in
            guard let self else { return }
            guard pendingMutation?.id == request.id, mayEdit(in: request.presentation) else {
                finishMutation(request)
                return
            }
            do {
                switch mode {
                case .type:
                    try await detailsService.updateBundledDetails(
                        objectId: request.presentation.objectID,
                        bundledDetails: [.recommendedLayout(request.layout.rawValue)]
                    )
                case .object:
                    try await detailsService.setLayout(
                        objectId: request.presentation.objectID,
                        detailsLayout: request.layout
                    )
                }
                completeMutation(request)
            } catch {
                failMutation(request, error: error)
            }
        }
        return true
    }

    @discardableResult
    func retryOperation(presentationID: UUID?, onSuccess: @escaping @MainActor () -> Void) -> Bool {
        guard operationFailure != nil, let failedLayout else { return false }
        return didSelectLayout(failedLayout, presentationID: presentationID, onSuccess: onSuccess)
    }

    func dismissOperationFailure(presentationID: UUID?) {
        guard currentPresentation(matching: presentationID) != nil else { return }
        operationFailure = nil
        failedLayout = nil
    }

    private func completeMutation(_ request: Mutation) {
        guard pendingMutation?.id == request.id else { return }
        defer { finishMutation(request) }
        // Preserve original analytics for a successful original service return.
        recordSuccessfulChange(mode, request.layout)
        guard mayEdit(in: request.presentation) else { return }
        selectionFeedback()
        // Feedback/output callbacks can synchronously retire or replace the presentation.
        guard mayEdit(in: request.presentation) else { return }
        request.onSuccess()
    }

    private func failMutation(_ request: Mutation, error: Error) {
        guard pendingMutation?.id == request.id else { return }
        defer { finishMutation(request) }
        guard mayEdit(in: request.presentation) else { return }
        failedLayout = request.layout
        operationFailure = OperationFailure(message: error.localizedDescription)
    }

    private func finishMutation(_ request: Mutation) {
        guard pendingMutation?.id == request.id else { return }
        pendingMutation = nil
        mutationTask = nil
        isPerformingOperation = false
    }
}

// Cancelling a reader closes its gate immediately without cancelling a native mutation.
private final class ObjectLayoutPickerReadLifetime: @unchecked Sendable {
    private let lock = NSLock()
    private var retired = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    var isRetired: Bool {
        lock.lock()
        defer { lock.unlock() }
        return retired
    }

    func retire() {
        lock.lock()
        guard !retired else {
            lock.unlock()
            return
        }
        retired = true
        let pending = waiters
        waiters.removeAll()
        lock.unlock()
        pending.forEach { $0.resume() }
    }

    func waitUntilRetired() async {
        await withCheckedContinuation { continuation in
            lock.lock()
            if retired {
                lock.unlock()
                continuation.resume()
            } else {
                waiters.append(continuation)
                lock.unlock()
            }
        }
    }
}
