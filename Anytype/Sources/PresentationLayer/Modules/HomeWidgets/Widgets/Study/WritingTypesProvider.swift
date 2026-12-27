import Foundation
import Combine
import Factory
import Services
import PinkhaKit

/// The document types that the home screen offers, in a fixed order.
struct WritingTypes: Equatable {
    /// Chiddush, article and research, as far as the space already has them, then page.
    let documents: [ObjectType]
    let collection: ObjectType?

    var all: [ObjectType] { documents + [collection].compactMap { $0 } }
}

@MainActor
protocol WritingTypesProviderProtocol: AnyObject {
    func typesPublisher(spaceId: String) -> AnyPublisher<WritingTypes, Never>
}

@MainActor
final class WritingTypesProvider: WritingTypesProviderProtocol {

    nonisolated private static let roles = [
        PinkhaSchemaRoles.chiddushKey,
        PinkhaSchemaRoles.articleKey,
        PinkhaSchemaRoles.researchKey
    ]

    @Injected(\.objectTypeProvider)
    private var objectTypeProvider: any ObjectTypeProviderProtocol
    @Injected(\.pinkhaBootstrapService)
    private var bootstrapService: any PinkhaSpaceBootstrapServiceProtocol

    nonisolated init() {}

    func typesPublisher(spaceId: String) -> AnyPublisher<WritingTypes, Never> {
        // The space gets its document types while it opens, and each one updates this list.
        objectTypeProvider.objectTypesPublisher(spaceId: spaceId)
            .map { [bootstrapService] types in
                let registered = bootstrapService.manifest(forSpaceId: spaceId)?.registeredDocumentTypes ?? [:]
                return Self.writingTypes(from: types, registeredTypeIds: registered)
            }
            .removeDuplicates()
            .eraseToAnyPublisher()
    }

    nonisolated static func writingTypes(
        from types: [ObjectType],
        registeredTypeIds: [String: String]
    ) -> WritingTypes {
        let available = types.filter { !$0.isArchived && !$0.isDeleted }
        let registered = roles.compactMap { role in
            available.first { $0.id == registeredTypeIds[role] }
        }
        let page = available.first { $0.uniqueKey == .page }
        return WritingTypes(
            documents: registered + [page].compactMap { $0 },
            collection: available.first { $0.uniqueKey == .collection }
        )
    }
}

extension Container {
    var writingTypesProvider: Factory<any WritingTypesProviderProtocol> {
        self { WritingTypesProvider() }
    }
}
