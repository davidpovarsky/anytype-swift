import Foundation
import Services
import AnytypeCore
import SwiftUI
import DesignKit

@MainActor
@Observable
final class CreateObjectTypeViewModel {

    @ObservationIgnored @Injected(\.typesService)
    private var typesService: any TypesServiceProtocol
    @ObservationIgnored
    private let data: CreateObjectTypeData
    @ObservationIgnored
    private let completion: ((_ type: ObjectType) -> ())?

    @ObservationIgnored
    private(set) var info: ObjectTypeInfo

    var isCreating = false
    var toastBarData: ToastBarData?

    @ObservationIgnored
    var dismiss: DismissAction?
    @ObservationIgnored
    private var creationTask: Task<Void, Never>?
    @ObservationIgnored
    private var creationID: UUID?
    @ObservationIgnored
    private var didCreate = false

    init(data: CreateObjectTypeData, completion: ((_ type: ObjectType) -> ())?) {
        self.data = data
        self.info = ObjectTypeInfo(singularName: data.name, pluralName: data.name, icon: nil, color: nil, mode: .create)
        self.completion = completion
    }

    func onAppear() {
        AnytypeAnalytics.instance().logScreenCreateType(route: data.route)
    }

    func onCreate(info: ObjectTypeInfo) {
        guard !isCreating, !didCreate else { return }

        self.info = info
        isCreating = true
        toastBarData = nil
        let requestID = UUID()
        creationID = requestID
        let service = typesService
        let spaceID = data.spaceId

        // Keep the original service operation in this form's lifetime without
        // retaining the form across the native await.
        creationTask = Task { [weak self] in
            guard !Task.isCancelled, self?.creationID == requestID else { return }
            do {
                let type = try await service.createType(name: info.singularName, pluralName: info.pluralName, icon: info.icon, color: info.color, spaceId: spaceID)
                guard !Task.isCancelled, let self, self.creationID == requestID else { return }

                self.creationID = nil
                self.creationTask = nil
                self.isCreating = false
                self.didCreate = true
                self.dismiss?()
                AnytypeAnalytics.instance().logCreateObjectType(route: self.data.route)
                self.completion?(type)
            } catch {
                guard !Task.isCancelled, let self, self.creationID == requestID else { return }
                self.creationID = nil
                self.creationTask = nil
                self.isCreating = false
                if !(error is CancellationError) {
                    self.toastBarData = ToastBarData(error.localizedDescription, type: .failure)
                }
            }
        }
    }

    func onDisappear() {
        creationID = nil
        creationTask?.cancel()
        creationTask = nil
        isCreating = false
    }

    deinit {
        creationTask?.cancel()
    }
}
