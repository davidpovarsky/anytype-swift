import Services
import Foundation

@MainActor
protocol PropertyCalendarOutput: AnyObject {
    func onOpenDateSelected(date: Date)
}

@MainActor
@Observable
final class PropertyCalendarViewModel {
    /// The incoming value and browsing draft do not assert persistence.
    let incomingDate: Date?
    private(set) var date: Date
    private(set) var lastCompletedValue: Double?
    private(set) var dismiss = false
    private(set) var error: String?
    private(set) var calendarID = UUID()

    let config: PropertyModuleConfiguration
    let presentation: PropertyCalendarPresentation

    @ObservationIgnored
    private let propertiesService: any PropertiesServiceProtocol
    @ObservationIgnored
    private let propertyDetailsStorage: any PropertyDetailsStorageProtocol
    @ObservationIgnored
    private weak var output: (any PropertyCalendarOutput)?
    @ObservationIgnored
    private(set) var writeTask: Task<Void, Never>?

    init(
        date: Date?,
        configuration: PropertyModuleConfiguration,
        output: (any PropertyCalendarOutput)?,
        presentation: PropertyCalendarPresentation? = nil,
        propertiesService: any PropertiesServiceProtocol = Container.shared.propertiesService(),
        propertyDetailsStorage: any PropertyDetailsStorageProtocol = Container.shared.propertyDetailsStorage()
    ) {
        incomingDate = date
        self.date = date ?? Date()
        config = configuration
        self.output = output
        self.presentation = presentation ?? PropertyCalendarPresentation(configuration: configuration)
        self.propertiesService = propertiesService
        self.propertyDetailsStorage = propertyDetailsStorage
    }

    var context: PropertyCalendarPresentation.Context { .init(config) }
    var isPending: Bool { presentation.operation != nil }
    var outcomeUnconfirmed: Bool { presentation.outcomeUnconfirmed }
    var canMutate: Bool { presentation.context == context && presentation.canMutate }
    var canOpenDate: Bool { presentation.context == context && presentation.canBrowse && output != nil }

    var pendingMessage: String {
        isHebrew ? "ממתין לתוצאת שינוי התאריך…" : "Waiting for the date change…"
    }

    var contextMessage: String? {
        guard presentation.retired || !context.isValid || presentation.context != context else { return nil }
        return isHebrew
            ? "ההקשר של מאפיין התאריך אינו זמין עוד בחלון זה."
            : "This date property's context is no longer available in this sheet."
    }

    private var isHebrew: Bool { Locale.preferredLanguages.first?.hasPrefix("he") == true }

    func matches(_ incoming: PropertyCalendarPresentation.Context) -> Bool {
        incoming == context && presentation.context == context
    }

    func onAppear(context incoming: PropertyCalendarPresentation.Context) {
        guard matches(incoming) else {
            presentation.validate(incoming)
            return
        }
        presentation.parentDidAppear(context: incoming)
    }

    func onDisappear() {
        presentation.parentDidDisappear()
        // The admitted task is deliberately retained and never cancelled here.
    }

    func inputContextChanged(_ incoming: PropertyCalendarPresentation.Context) {
        presentation.validate(incoming)
        calendarID = UUID()
    }

    @discardableResult
    func dateChanged(
        _ newDate: Date,
        context incoming: PropertyCalendarPresentation.Context? = nil,
        calendarID capturedCalendarID: UUID? = nil
    ) -> Bool {
        // A callback retained by an already reconstructed original CalendarView
        // cannot become a new write after an earlier pending operation returns.
        if let capturedCalendarID, capturedCalendarID != calendarID { return false }
        let current = incoming ?? context
        guard matches(current), presentation.validate(current),
              newDate.timeIntervalSince1970.isFinite, canMutate else {
            // CalendarView owns @State. Reconstruct that original view so a
            // refused callback cannot leave its displayed day ahead of our draft.
            calendarID = UUID()
            return false
        }
        let normalized = newDate.trimTime() ?? newDate
        guard let operation = presentation.reserveWrite(
            value: normalized.timeIntervalSince1970, clearsValue: false
        ) else {
            calendarID = UUID()
            return false
        }
        date = newDate
        updateDateRelation(operation)
        return true
    }

    @discardableResult
    func clear(context incoming: PropertyCalendarPresentation.Context? = nil) -> Bool {
        let current = incoming ?? context
        guard matches(current), presentation.validate(current), canMutate,
              let operation = presentation.reserveWrite(value: 0, clearsValue: true) else { return false }
        updateDateRelation(operation)
        return true
    }

    @discardableResult
    func onOpenCurrentDateSelected(context incoming: PropertyCalendarPresentation.Context? = nil) -> Bool {
        let current = incoming ?? context
        guard matches(current), presentation.validate(current), canOpenDate else { return false }
        output?.onOpenDateSelected(date: date)
        return true
    }

    func shouldDismiss(context incoming: PropertyCalendarPresentation.Context) -> Bool {
        dismiss && matches(incoming) && !presentation.retired && presentation.parentVisible
            && presentation.parentClosing && presentation.child == nil && !isPending
    }

    private func updateDateRelation(_ operation: PropertyCalendarPresentation.Operation) {
        // This Task inherits the original task-local dispatch context. Cancelling
        // the awaiting caller could return before admitted native work drains.
        // No UI lifetime path cancels this retained task.
        writeTask = Task { @MainActor [self] in
            var unconfirmed = false
            defer {
                presentation.finish(operation, unconfirmed: unconfirmed)
                writeTask = nil
            }

            do {
                try await propertiesService.updateProperty(
                    objectId: operation.context.objectID,
                    propertyKey: operation.context.propertyKey,
                    value: operation.value.protobufValue
                )
            } catch {
                unconfirmed = true
                if presentation.ownsCurrentParent(operation) {
                    self.error = isHebrew
                        ? "לא ניתן לאשר את תוצאת שינוי התאריך. שינויים נוספים מושהים בחלון זה."
                        : "The date change could not be confirmed. Further changes are paused in this sheet."
                }
                return
            }

            // A metadata lookup is optional analytics after the original service
            // returned. Its failure must not reclassify that call as a write failure.
            if let relationDetails = try? propertyDetailsStorage.relationsDetails(
                key: operation.context.propertyKey, spaceId: operation.context.spaceID
            ) {
                AnytypeAnalytics.instance().logChangeOrDeleteRelationValue(
                    isEmpty: operation.value.isZero,
                    format: relationDetails.format,
                    type: config.analyticsType,
                    key: relationDetails.analyticsKey
                )
            }

            guard presentation.ownsCurrentParent(operation) else { return }
            lastCompletedValue = operation.value
            error = nil
            if operation.clearsValue, presentation.requestParentDismissal(after: operation) {
                dismiss = true
            }
            // Only the original async return is recorded, never a disk flush,
            // cold-reopen result, sync receipt or durable-save acknowledgement.
        }
    }
}
