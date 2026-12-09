import SwiftUI

/// A local presentation reservation. Native permission, dispatch and storage remain
/// with the original services; this is not an editor or account authority.
@MainActor
@Observable
final class PropertyCalendarPresentation {
    struct Context: Equatable {
        let objectID: String
        let spaceID: String
        let propertyKey: String
        let editable: Bool

        init(_ configuration: PropertyModuleConfiguration) {
            objectID = configuration.objectId
            spaceID = configuration.spaceId
            propertyKey = configuration.relationKey
            editable = configuration.isEditable
        }

        static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.propertyKey.utf8.elementsEqual(rhs.propertyKey.utf8)
                && lhs.editable == rhs.editable
        }

        var isValid: Bool {
            !objectID.isEmpty && !spaceID.isEmpty && !propertyKey.isEmpty
        }
    }

    struct Operation: Equatable {
        let id = UUID()
        let parentID: UUID
        let context: Context
        let value: Double
        let clearsValue: Bool
    }

    struct Child {
        let id: UUID
        let parentID: UUID
        var visible = false
        var closing = false
    }

    let context: Context
    let parentID = UUID()
    private(set) var parentVisible = false
    private(set) var retired = false
    private(set) var parentClosing = false
    private(set) var child: Child?
    private(set) var operation: Operation?
    private(set) var outcomeUnconfirmed = false

    init(configuration: PropertyModuleConfiguration) {
        context = Context(configuration)
    }

    var canBrowse: Bool {
        context.isValid && parentVisible && !retired && !parentClosing
            && child == nil && operation == nil
    }

    var canMutate: Bool {
        canBrowse && context.editable && !outcomeUnconfirmed
    }

    @discardableResult
    func validate(_ incoming: Context) -> Bool {
        guard incoming == context else {
            retired = true
            parentVisible = false
            return false
        }
        return !retired
    }

    func parentDidAppear(context: Context) {
        guard validate(context) else { return }
        parentVisible = true
        // Neither appearance nor the date screen is an authoritative reload.
    }

    func parentDidDisappear() {
        parentVisible = false
        // An owned cover may hide this exact parent. Its actual dismissal and,
        // when delivered, the parent's real onAppear govern resumption.
        if child == nil { retired = true }
    }

    func reserveWrite(value: Double, clearsValue: Bool) -> Operation? {
        guard canMutate else { return nil }
        let next = Operation(parentID: parentID, context: context, value: value, clearsValue: clearsValue)
        operation = next
        return next
    }

    func ownsCurrentParent(_ captured: Operation) -> Bool {
        operation == captured && captured.parentID == parentID && captured.context == context
            && parentVisible && !retired && !parentClosing && child == nil
    }

    func requestParentDismissal(after captured: Operation) -> Bool {
        guard ownsCurrentParent(captured) else { return false }
        parentClosing = true
        return true
    }

    func finish(_ captured: Operation, unconfirmed: Bool) {
        guard operation == captured else { return }
        if unconfirmed { outcomeUnconfirmed = true }
        operation = nil
    }

    func presentChild(id: UUID) -> Bool {
        guard canBrowse else { return false }
        child = Child(id: id, parentID: parentID)
        return true
    }

    @discardableResult
    func childDidAppear(id: UUID) -> Bool {
        guard var current = child, current.id == id, current.parentID == parentID,
              !retired, !current.closing else { return false }
        current.visible = true
        child = current
        return true
    }

    func childDidDisappear(id: UUID) {
        guard var current = child, current.id == id else { return }
        current.visible = false
        child = current
    }

    func requestChildDismissal(id: UUID) -> Bool {
        guard var current = child, current.id == id else { return false }
        current.closing = true
        child = current
        return true
    }

    func childDidDismiss(id: UUID) -> Bool {
        guard child?.id == id else { return false }
        child = nil
        // Do not synthesize parent visibility or clear an uncertain outcome.
        return true
    }
}

@MainActor
@Observable
final class PropertyCalendarCoordinatorViewModel: PropertyCalendarOutput {
    let date: Date?
    let configuration: PropertyModuleConfiguration
    let presentation: PropertyCalendarPresentation
    private(set) var dateObjectData: DateObjectData?

    var datePresentationID: UUID? { presentation.child?.id }

    init(date: Date?, configuration: PropertyModuleConfiguration) {
        self.date = date
        self.configuration = configuration
        presentation = PropertyCalendarPresentation(configuration: configuration)
    }

    func inputContextChanged(_ context: PropertyCalendarPresentation.Context) {
        guard !presentation.validate(context) else { return }
        if let id = datePresentationID { requestDateDismissal(id: id) }
    }

    // MARK: - PropertyCalendarOutput

    func onOpenDateSelected(date: Date) {
        let data = DateObjectData(
            data: EditorDateObject(date: date, spaceId: configuration.spaceId)
        )
        guard date.timeIntervalSince1970.isFinite, presentation.presentChild(id: data.id) else { return }
        dateObjectData = data
    }

    func dateBinding(expectedID: UUID?) -> Binding<DateObjectData?> {
        Binding(
            get: {
                guard self.datePresentationID == expectedID else { return nil }
                return self.dateObjectData
            },
            set: { value in
                guard value == nil, let expectedID else { return }
                self.requestDateDismissal(id: expectedID)
            }
        )
    }

    func requestDateDismissal(id: UUID) {
        guard datePresentationID == id, presentation.requestChildDismissal(id: id) else { return }
        dateObjectData = nil
    }

    func dateDidDismiss(id: UUID?) {
        guard let id, datePresentationID == id, presentation.childDidDismiss(id: id) else { return }
        dateObjectData = nil
    }
}

extension PropertyCalendarCoordinatorViewModel {
    struct DateObjectData: Identifiable {
        let id = UUID()
        let data: EditorDateObject
    }
}
