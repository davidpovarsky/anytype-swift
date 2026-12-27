import Testing
import Foundation
@testable import Anytype
import Services
import PinkhaKit

struct WritingTypesProviderTests {

    private let registered = [
        PinkhaSchemaRoles.chiddushKey: "chiddush",
        PinkhaSchemaRoles.articleKey: "article",
        PinkhaSchemaRoles.researchKey: "research"
    ]

    @Test func documentTypesKeepAFixedOrderAndEndWithPage() {
        let types = [
            type("page", key: .page), type("research"), type("collection", key: .collection),
            type("chiddush"), type("task", key: .task), type("article")
        ]

        let result = WritingTypesProvider.writingTypes(from: types, registeredTypeIds: registered)

        #expect(result.documents.map(\.id) == ["chiddush", "article", "research", "page"])
        #expect(result.all.map(\.id) == ["chiddush", "article", "research", "page", "collection"])
    }

    @Test func spaceWithoutDocumentTypesStillOffersPage() {
        let result = WritingTypesProvider.writingTypes(from: [type("page", key: .page)], registeredTypeIds: [:])

        #expect(result.documents.map(\.id) == ["page"])
        #expect(result.collection == nil)
    }

    @Test func archivedAndDeletedTypesAreNotOffered() {
        let types = [type("chiddush", isArchived: true), type("article", isDeleted: true), type("page", key: .page)]

        let result = WritingTypesProvider.writingTypes(from: types, registeredTypeIds: registered)

        #expect(result.documents.map(\.id) == ["page"])
    }

    private func type(
        _ id: String,
        key: ObjectTypeUniqueKey? = nil,
        isArchived: Bool = false,
        isDeleted: Bool = false
    ) -> ObjectType {
        ObjectType(
            id: id, name: id, pluralName: id, icon: .emptyTypeIcon, description: "", hidden: false,
            readonly: false, isArchived: isArchived, isDeleted: isDeleted, sourceObject: "", spaceId: "space",
            uniqueKey: key ?? ObjectTypeUniqueKey(value: "ot-\(id)"), defaultTemplateId: "",
            canCreateObjectOfThisType: true, isDeletable: true, layoutAlign: .left, layoutWidth: nil,
            recommendedRelations: [], recommendedFeaturedRelations: [], recommendedHiddenRelations: [],
            recommendedLayout: .basic, lastUsedDate: nil, orderId: ""
        )
    }
}
