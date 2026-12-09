import Foundation
import SwiftUI
import Services

@MainActor
protocol ObjectPropertyListCoordinatorModuleOutput: AnyObject {
    func onObjectOpen(screenData: ScreenData)
}

@MainActor
@Observable
final class ObjectPropertyListCoordinatorViewModel: ObjectPropertyListModuleOutput {
    let data: ObjectPropertyListData
    let workflow: ObjectPropertyListWorkflow

    private weak var output: (any ObjectPropertyListCoordinatorModuleOutput)?

    @ObservationIgnored
    @Injected(\.objectTypeProvider)
    private var objectTypeProvider: any ObjectTypeProviderProtocol

    var deletionAlertData: DeletionAlertData?
    private(set) var dismiss = false
    @ObservationIgnored private var retainedDeletion: DeletionAlertData?
    @ObservationIgnored private var deletionAnswered = false

    init(
        data: ObjectPropertyListData,
        output: (any ObjectPropertyListCoordinatorModuleOutput)?
    ) {
        self.data = data
        self.output = output
        workflow = ObjectPropertyListWorkflow(
            configuration: data.configuration,
            input: ObjectPropertyListInput(data),
            managedByCoordinator: true
        )
    }

    var confirmationPresentationID: UUID? { retainedDeletion?.id }

    func parentDidAppear(configuration: PropertyModuleConfiguration) {
        workflow.parentDidAppear(configuration: configuration)
    }

    func parentDidDisappear() {
        workflow.parentDidDisappear()
    }

    func inputDidChange(_ input: ObjectPropertyListInput) {
        workflow.inputDidChange(input)
        if workflow.isRetired { deletionAlertData = nil }
    }

    func configurationDidChange(_ configuration: PropertyModuleConfiguration) {
        workflow.configurationDidChange(configuration)
        if workflow.isRetired {
            // This requests dismissal only. Keep the exact child record until
            // its real onDismiss; an outstanding native operation is retained.
            deletionAlertData = nil
        }
    }

    func obtainLimitedObjectTypes(with typesIds: [String]) -> [ObjectType] {
        typesIds.compactMap { try? objectTypeProvider.objectType(id: $0) }
    }

    // MARK: - ObjectPropertyListModuleOutput

    func onClose() {
        guard !dismiss else { return }
        workflow.retire()
        deletionAlertData = nil
        dismiss = true
    }

    func onObjectOpen(screenData: ScreenData?) {
        guard workflow.canPublish, !dismiss else { return }
        guard let screenData else { return }
        output?.onObjectOpen(screenData: screenData)
        onClose()
    }

    func onDeleteTap(completion: @escaping (_ isSuccess: Bool) -> Void) {
        guard !dismiss, !workflow.isRetired, retainedDeletion == nil,
              let id = workflow.confirmationID else {
            completion(false)
            return
        }
        let data = DeletionAlertData(
            id: id,
            title: Loc.Relation.Delete.Alert.title,
            description: Loc.Relation.Object.Delete.Alert.description,
            completion: completion
        )
        retainedDeletion = data
        deletionAnswered = false
        deletionAlertData = data
    }

    func deletionDidAppear(id: UUID) {
        guard retainedDeletion?.id == id, deletionAlertData?.id == id else { return }
        workflow.confirmationDidAppear(id: id)
    }

    func deletionDidDisappear(id: UUID) {
        guard retainedDeletion?.id == id else { return }
        workflow.confirmationDidDisappear(id: id)
    }

    func answerDeletion(id: UUID, confirmed: Bool) {
        guard let data = retainedDeletion, data.id == id, !deletionAnswered,
              workflow.answerConfirmation(id: id, confirmed: confirmed) else { return }
        deletionAnswered = true
        // Preserve the actual original button callback's task-local admission
        // context. The VM retains any admitted native write independently.
        data.completion(confirmed)
        deletionAlertData = nil
    }

    func cancelPresentedDeletion(id: UUID?) {
        guard let id else { return }
        answerDeletion(id: id, confirmed: false)
    }

    func deletionDidDismiss(id: UUID?) {
        guard let id, let data = retainedDeletion, data.id == id else { return }
        if !deletionAnswered {
            deletionAnswered = true
            data.completion(false)
        }
        deletionAlertData = nil
        retainedDeletion = nil
        workflow.confirmationDidDismiss(id: id)
        // A continuation waits for actual parent appearance as well. Neither
        // binding=nil nor an unrelated child's dismissal is an acceptance.
    }

    func deletionAlertView(data: DeletionAlertData) -> AnyView {
        BottomAlertView(
            title: data.title,
            message: data.description,
            icon: .Dialog.question
        ) {
            BottomAlertButton(text: Loc.cancel, style: .secondary) { [weak self] in
                self?.answerDeletion(id: data.id, confirmed: false)
            }
            BottomAlertButton(text: Loc.delete, style: .warning) { [weak self] in
                self?.answerDeletion(id: data.id, confirmed: true)
            }
        }
        .onAppear { [weak self] in self?.deletionDidAppear(id: data.id) }
        .onDisappear { [weak self] in self?.deletionDidDisappear(id: data.id) }
        .eraseToAnyView()
    }
}

extension ObjectPropertyListCoordinatorViewModel {
    struct DeletionAlertData: Identifiable {
        let id: UUID
        let title: String
        let description: String
        let completion: (_ isSuccess: Bool) -> Void

        init(id: UUID = UUID(), title: String, description: String, completion: @escaping (Bool) -> Void) {
            self.id = id
            self.title = title
            self.description = description
            self.completion = completion
        }
    }
}
