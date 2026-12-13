import Foundation
import Factory
import Services
import AnytypeCore

final class HomepagePickerService: HomepagePickerServiceProtocol {

    private let objectActionsService: any ObjectActionsServiceProtocol
    private let workspaceService: any WorkspaceServiceProtocol

    init(
        objectActionsService: (any ObjectActionsServiceProtocol)? = nil,
        workspaceService: (any WorkspaceServiceProtocol)? = nil
    ) {
        self.objectActionsService = objectActionsService ?? Container.shared.objectActionsService()
        self.workspaceService = workspaceService ?? Container.shared.workspaceService()
    }

    func setHomepage(spaceId: String, homepage: SpaceHomepage) async throws {
        try await workspaceService.setHomepage(spaceId: spaceId, homepage: homepage.rawValue)
    }

    func createHomepage(spaceId: String, option: HomepagePickerOption) async throws -> HomepageValue {
        switch option {
        case .object(let type):
            let details = try await objectActionsService.createObject(
                name: type.defaultName,
                typeUniqueKey: type.objectTypeKey,
                shouldDeleteEmptyObject: false,
                shouldSelectType: false,
                shouldSelectTemplate: false,
                spaceId: spaceId,
                origin: .none,
                templateId: nil,
                createdInContext: "",
                createdInContextRef: ""
            )
            do {
                try await setHomepage(spaceId: spaceId, homepage: .object(objectId: details.id))
            } catch {
                // The original creation returned this object. A later failure
                // must not discard it or imply that setting Home was rolled back.
                throw HomepageCreationFailure(
                    spaceId: spaceId, createdObject: details, underlyingError: error
                )
            }
            return .object(details: details)
        }
    }
}

private extension ObjectHomepageType {

    var objectTypeKey: ObjectTypeUniqueKey {
        switch self {
        case .chat: return .chatDerived
        case .page: return .page
        case .collection: return .collection
        }
    }

    var defaultName: String {
        switch self {
        case .chat: return Loc.HomepagePicker.defaultChatName
        case .page, .collection: return ""
        }
    }
}
