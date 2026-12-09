import Foundation
import SwiftUI

/// Local presentation admission only. Native authorization and durable state remain
/// with the original selected-options model and services.
@MainActor
@Observable
final class SelectPropertyWorkflow {
    struct Context: Equatable {
        let objectID: String
        let spaceID: String
        let propertyKey: String
        let editable: Bool
        let singleSelection: Bool

        init(_ configuration: PropertyModuleConfiguration) {
            objectID = configuration.objectId
            spaceID = configuration.spaceId
            propertyKey = configuration.relationKey
            editable = configuration.isEditable
            switch configuration.selectionMode {
            case .single: singleSelection = true
            case .multi: singleSelection = false
            }
        }
    }

    enum Origin: Equatable {
        case parent(UUID)
        case child(UUID)
    }

    struct Operation: Equatable {
        let id = UUID()
        let origin: Origin
    }

    struct Child {
        let id: UUID
        let parentID: UUID
        let configuration: PropertyOptionSettingsConfiguration?
        var visible = false
        var closing = false
        var didDismiss = false
    }

    let context: Context
    private(set) var parentID: UUID?
    private(set) var parentVisible = false
    private(set) var parentClosing = false
    private(set) var parentReadReady = false
    private(set) var child: Child?
    private(set) var operation: Operation?
    private(set) var outcomeUnconfirmed = false

    @ObservationIgnored
    private var childContinuation: (() -> Void)?

    init(configuration: PropertyModuleConfiguration) {
        context = Context(configuration)
    }

    func matches(_ configuration: PropertyModuleConfiguration) -> Bool {
        context == Context(configuration)
    }

    var canMutateParent: Bool {
        context.editable && !context.objectID.isEmpty && !context.spaceID.isEmpty
            && !context.propertyKey.isEmpty && parentVisible && !parentClosing && parentID != nil && parentReadReady
            && child == nil && operation == nil && !outcomeUnconfirmed
    }

    func parentDidAppear() {
        if parentID == nil {
            parentID = UUID()
            parentClosing = false
        }
        parentVisible = true
        parentReadReady = false
    }

    func requestParentDismissal() {
        parentClosing = true
        parentReadReady = false
    }

    func parentDidDisappear() {
        parentVisible = false
        parentReadReady = false
        // A real owned cover temporarily hides this same parent. Its actual
        // onDismiss and the parent's next real onAppear decide continuation.
        if child == nil { parentID = nil }
    }

    func updateParentReadiness(_ ready: Bool, parentID: UUID?) {
        guard parentVisible, self.parentID == parentID, parentID != nil else { return }
        parentReadReady = ready
        resumeChildIfReady()
    }

    func isCurrentParent(_ id: UUID) -> Bool {
        parentID == id && parentVisible && !parentClosing
    }

    func presentChild(id: UUID, configuration: PropertyOptionSettingsConfiguration? = nil) -> Bool {
        guard canMutateParent, let parentID else { return false }
        child = Child(id: id, parentID: parentID, configuration: configuration)
        return true
    }

    func childDidAppear(id: UUID) -> Bool {
        guard var current = child, current.id == id, !current.closing,
              !current.didDismiss, parentID == current.parentID else { return false }
        current.visible = true
        child = current
        return true
    }

    func childDidDisappear(id: UUID) {
        guard var current = child, current.id == id else { return }
        current.visible = false
        child = current
    }

    func isCurrentChild(_ id: UUID) -> Bool {
        guard let child else { return false }
        return child.id == id && child.parentID == parentID && child.visible
            && !child.closing && !child.didDismiss
    }

    func matchesChildConfiguration(_ configuration: PropertyOptionSettingsConfiguration, id: UUID) -> Bool {
        guard let child, child.id == id, let captured = child.configuration,
              captured.option.id == configuration.option.id,
              captured.option.text == configuration.option.text,
              captured.option.color == configuration.option.color else { return false }
        switch (captured.mode, configuration.mode) {
        case (.edit, .edit):
            return !configuration.option.id.isEmpty
        case (.create(let original), .create(let current)):
            return original.relationKey == current.relationKey && original.spaceId == current.spaceId
                && current.relationKey == context.propertyKey && current.spaceId == context.spaceID
        default:
            return false
        }
    }

    func canMutateChild(_ id: UUID) -> Bool {
        context.editable && isCurrentChild(id) && operation == nil && !outcomeUnconfirmed
    }

    @discardableResult
    func reserveParent(_ id: UUID) -> Operation? {
        guard canMutateParent, parentID == id else { return nil }
        let value = Operation(origin: .parent(id))
        operation = value
        return value
    }

    @discardableResult
    func reserveChild(_ id: UUID) -> Operation? {
        guard canMutateChild(id) else { return nil }
        let value = Operation(origin: .child(id))
        operation = value
        return value
    }

    func owns(_ value: Operation) -> Bool { operation == value }

    func finish(_ value: Operation) {
        guard operation == value else { return }
        operation = nil
        resumeChildIfReady()
    }

    func recordUnconfirmedOutcome() {
        // Neither appearance, search nor optimistic publisher values can reset it.
        outcomeUnconfirmed = true
        childContinuation = nil
    }

    @discardableResult
    func stageChildResult(id: UUID, continuation: @escaping () -> Void) -> Bool {
        guard isCurrentChild(id), !outcomeUnconfirmed, var current = child else { return false }
        current.closing = true
        child = current
        childContinuation = continuation
        return true
    }

    func requestChildDismissal(id: UUID) {
        guard var current = child, current.id == id else { return }
        current.closing = true
        child = current
    }

    func childDidDismiss(id: UUID) {
        guard var current = child, current.id == id else { return }
        current.closing = true
        current.visible = false
        current.didDismiss = true
        child = current
        resumeChildIfReady()
    }

    private func resumeChildIfReady() {
        guard let current = child, current.didDismiss, operation == nil else { return }
        if outcomeUnconfirmed {
            childContinuation = nil
            child = nil
            return
        }
        guard let continuation = childContinuation else {
            child = nil
            return
        }
        guard parentID == current.parentID, parentVisible, parentReadReady else { return }
        childContinuation = nil
        child = nil
        // No suspension between releasing this exact child and admitting the
        // captured parent's original operation. A replacement cannot interleave.
        continuation()
    }
}

enum SelectPropertyWorkflowCopy {
    static var isHebrew: Bool { Locale.preferredLanguages.first?.hasPrefix("he") == true }
    static var updating: String {
        isHebrew ? "מעדכן…" : "Updating…"
    }
    static var loading: String {
        isHebrew ? "טוען אפשרויות…" : "Loading options…"
    }
    static var searchFailure: String {
        isHebrew ? "לא ניתן לטעון את האפשרויות כרגע." : "Options could not be loaded."
    }
    static var retrySearch: String {
        isHebrew ? "נסה שוב את החיפוש" : "Retry search"
    }
    static var unconfirmed: String {
        isHebrew
            ? "לא ניתן לאמת את תוצאת השינוי. עריכה נוספת בחלון זה הושהתה; אפשר להמשיך לחפש. אין לחזור על הפעולה."
            : "The change could not be confirmed. Further edits in this window are paused; search remains available. Do not repeat the operation."
    }
}

@MainActor
@Observable
final class SelectPropertyListCoordinatorViewModel: SelectPropertyListModuleOutput {
    let data: SelectPropertyListData
    let workflow: SelectPropertyWorkflow

    private(set) var propertyData: PropertyData?
    private(set) var deletionAlertData: DeletionAlertData?
    private(set) var propertyPresentationID: UUID?
    private(set) var deletionPresentationID: UUID?
    private(set) var dismiss = false

    init(data: SelectPropertyListData) {
        self.data = data
        workflow = SelectPropertyWorkflow(configuration: data.configuration)
    }

    func onClose() {
        guard workflow.parentVisible, workflow.child == nil, !workflow.outcomeUnconfirmed else { return }
        workflow.requestParentDismissal()
        dismiss = true
    }

    func onCreateTap(text: String?, color: Color?, completion: @escaping (SelectPropertyOption) -> Void) {
        presentProperty(
            configuration: PropertyOptionSettingsConfiguration(
                option: PropertyOptionParameters(text: text, color: color),
                mode: .create(PropertyOptionSettingsMode.CreateData(
                    relationKey: data.configuration.relationKey,
                    spaceId: data.configuration.spaceId
                ))
            ),
            completion: completion
        )
    }

    func onEditTap(option: SelectPropertyOption, completion: @escaping (SelectPropertyOption) -> Void) {
        presentProperty(
            configuration: PropertyOptionSettingsConfiguration(
                option: PropertyOptionParameters(id: option.id, text: option.text, color: option.color),
                mode: .edit
            ),
            completion: completion
        )
    }

    private func presentProperty(
        configuration: PropertyOptionSettingsConfiguration,
        completion: @escaping (SelectPropertyOption) -> Void
    ) {
        let id = UUID()
        guard propertyPresentationID == nil, deletionPresentationID == nil,
              workflow.presentChild(id: id, configuration: configuration) else { return }
        propertyPresentationID = id
        propertyData = PropertyData(
            id: id,
            configuration: configuration,
            completion: { [weak self] parameters in
                guard let self, propertyPresentationID == id, propertyData?.id == id,
                      !parameters.id.isEmpty else { return }
                let option = SelectPropertyOption(optionParams: parameters)
                guard workflow.stageChildResult(id: id, continuation: { completion(option) }) else { return }
                propertyData = nil
            }
        )
    }

    func propertyBinding(expectedID: UUID?) -> Binding<PropertyData?> {
        Binding(get: { self.propertyData }, set: { [weak self] value in
            guard value == nil, let expectedID else { return }
            self?.requestPropertyDismissal(id: expectedID)
        })
    }

    func requestPropertyDismissal(id: UUID) {
        guard propertyPresentationID == id else { return }
        workflow.requestChildDismissal(id: id)
        if propertyData?.id == id { propertyData = nil }
    }

    func propertyDidDismiss(id: UUID?) {
        guard let id, propertyPresentationID == id else { return }
        if propertyData?.id == id { propertyData = nil }
        // Retire only this sheet's actual token before a callback can open another.
        propertyPresentationID = nil
        workflow.childDidDismiss(id: id)
    }

    func onDeleteTap(completion: @escaping (Bool) -> Void) {
        let id = UUID()
        guard propertyPresentationID == nil, deletionPresentationID == nil,
              workflow.presentChild(id: id) else { return }
        deletionPresentationID = id
        deletionAlertData = DeletionAlertData(
            id: id,
            title: Loc.Relation.Delete.Alert.title,
            description: Loc.Relation.Delete.Alert.description,
            completion: completion
        )
    }

    func deletionBinding(expectedID: UUID?) -> Binding<DeletionAlertData?> {
        Binding(get: { self.deletionAlertData }, set: { [weak self] value in
            guard value == nil, let expectedID else { return }
            self?.resolveDeletion(id: expectedID, confirmed: false)
        })
    }

    func resolveDeletion(id: UUID, confirmed: Bool) {
        guard deletionPresentationID == id, let data = deletionAlertData, data.id == id else { return }
        if confirmed {
            guard workflow.stageChildResult(id: id, continuation: { data.completion(true) }) else { return }
        } else if !workflow.stageChildResult(id: id, continuation: { data.completion(false) }) {
            // Interactive dismissal can hide the cover before the binding setter.
            // It still retires only this exact presentation and never confirms.
            workflow.requestChildDismissal(id: id)
        }
        deletionAlertData = nil
    }

    func deletionDidDismiss(id: UUID?) {
        guard let id, deletionPresentationID == id else { return }
        if deletionAlertData?.id == id { deletionAlertData = nil }
        deletionPresentationID = nil
        workflow.childDidDismiss(id: id)
    }

    func deletionAlertView(data: DeletionAlertData) -> AnyView {
        BottomAlertView(
            title: data.title,
            message: data.description,
            icon: .Dialog.question
        ) {
            BottomAlertButton(text: Loc.cancel, style: .secondary) { [weak self] in
                self?.resolveDeletion(id: data.id, confirmed: false)
            }
            BottomAlertButton(text: Loc.delete, style: .warning) { [weak self] in
                self?.resolveDeletion(id: data.id, confirmed: true)
            }
        }
        .onAppear { _ = self.workflow.childDidAppear(id: data.id) }
        .onDisappear { self.workflow.childDidDisappear(id: data.id) }
        .eraseToAnyView()
    }
}

extension SelectPropertyListCoordinatorViewModel {
    struct PropertyData: Identifiable {
        let id: UUID
        let configuration: PropertyOptionSettingsConfiguration
        let completion: (PropertyOptionParameters) -> Void
    }

    struct DeletionAlertData: Identifiable {
        let id: UUID
        let title: String
        let description: String
        let completion: (Bool) -> Void
    }
}
