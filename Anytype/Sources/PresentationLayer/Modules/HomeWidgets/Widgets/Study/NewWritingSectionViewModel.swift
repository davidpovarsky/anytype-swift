import Foundation
import SwiftUI
import Services
import AnytypeCore

@MainActor
@Observable
final class NewWritingSectionViewModel {

    @ObservationIgnored
    private let spaceId: String
    @ObservationIgnored
    private weak var output: (any CommonWidgetModuleOutput)?

    @ObservationIgnored
    @Injected(\.expandedService)
    private var expandedService: any ExpandedServiceProtocol
    @ObservationIgnored
    @Injected(\.writingTypesProvider)
    private var writingTypesProvider: any WritingTypesProviderProtocol
    @ObservationIgnored
    @Injected(\.objectActionsService)
    private var objectActionsService: any ObjectActionsServiceProtocol
    @ObservationIgnored
    private var isCreating = false

    private(set) var rows: [GalleryWidgetRowModel] = []
    var isExpanded = true
    var toastData: ToastBarData?

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self.spaceId = spaceId
        self.output = output
        self.isExpanded = expandedService.isExpanded(section: .newWriting, defaultValue: true)
    }

    func startSubscriptions() async {
        for await types in writingTypesProvider.typesPublisher(spaceId: spaceId).values {
            rows = types.documents.map { row(type: $0) }
        }
    }

    func onTapHeader() {
        withAnimation(.disclosure) {
            isExpanded.toggle()
        }
        expandedService.setState(section: .newWriting, isExpanded: isExpanded)
    }

    func create(type: ObjectType) async {
        // A second tap before the document opens must not create another one.
        guard !isCreating else { return }
        isCreating = true
        defer { isCreating = false }

        do {
            let details = try await objectActionsService.createObject(
                name: "",
                typeUniqueKey: type.uniqueKey,
                shouldDeleteEmptyObject: true,
                shouldSelectType: false,
                shouldSelectTemplate: true,
                spaceId: spaceId,
                origin: .none,
                templateId: type.defaultTemplateId
            )
            AnytypeAnalytics.instance().logCreateObject(objectType: details.analyticsType, spaceId: details.spaceId, route: .widget)
            output?.onObjectSelected(screenData: details.screenData())
        } catch {
            toastData = ToastBarData(error.localizedDescription, type: .failure)
        }
    }

    private func row(type: ObjectType) -> GalleryWidgetRowModel {
        GalleryWidgetRowModel(
            objectId: type.id,
            title: type.displayName,
            icon: .object(type.icon),
            cover: nil,
            screenData: .editor(.type(EditorTypeObject(objectId: type.id, spaceId: spaceId))),
            onTap: { [weak self] in
                Task { await self?.create(type: type) }
            }
        )
    }
}
