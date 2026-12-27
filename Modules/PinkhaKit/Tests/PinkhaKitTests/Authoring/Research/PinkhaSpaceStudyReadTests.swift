import XCTest
@testable import PinkhaKit

@MainActor
final class PinkhaSpaceStudyReadTests: XCTestCase {
    func testRepositoryRejectsForeignScopeAndMalformedQuestions() async throws {
        for (space, object) in [("other", "doc"), ("space", "other"), ("space", "doc")] {
            let store = StudyMetadata()
            let associations = StudyAssociations()
            let writer = try PinkhaResearchRepository(spaceID: space, objectID: object, store: store,
                                                      associations: associations)
            try await writer.addQuestion(.init(spaceID: space, objectID: object, blockID: "p", text: "?"))
            if space == "space" && object == "doc" {
                store.fields["p"]?[PinkhaResearchRepository.questionsKey] = "{"
            }
            do {
                _ = try await PinkhaStudyRead.read(spaceID: "space", objectID: "doc", store: store,
                                                    associations: associations)
                XCTFail()
            } catch {
                XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
            }
        }
    }

    func testMissingBasketSkipsAssociationsAndMalformedBasketPreservesQuestions() async throws {
        let store = StudyMetadata()
        let associations = StudyAssociations()
        let writer = try PinkhaResearchRepository(spaceID: "space", objectID: "doc", store: store,
                                                  associations: associations)
        let q = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p", text: "?")
        try await writer.addQuestion(q)
        let empty = try await PinkhaStudyRead.read(spaceID: "space", objectID: "doc", store: store,
                                                   associations: associations)
        XCTAssertEqual(empty.sourceCount, 0)
        let calls = await associations.calls
        XCTAssertEqual(calls, 0)
        store.fields["doc"] = [PinkhaResearchRepository.basketKey: "{"]
        let partial = try await PinkhaStudyRead.read(spaceID: "space", objectID: "doc", store: store,
                                                     associations: associations)
        XCTAssertNil(partial.sourceCount)
        XCTAssertEqual(partial.questions.map(\.id), [q.id])
    }

    func testSourceCountFollowsBoardAfterCanonicalAssociationDisappears() async throws {
        let store = StudyMetadata()
        let associations = StudyAssociations()
        let writer = try PinkhaResearchRepository(spaceID: "space", objectID: "doc", store: store,
                                                  associations: associations)
        try await writer.collect(.init(association: .init(kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1", labelHe: "")))
        let before = try await PinkhaStudyRead.read(spaceID: "space", objectID: "doc", store: store,
                                                    associations: associations)
        XCTAssertEqual(before.sourceCount, 1)
        await associations.clear()
        let after = try await PinkhaStudyRead.read(spaceID: "space", objectID: "doc", store: store,
                                                   associations: associations)
        XCTAssertEqual(after.sourceCount, 0)
    }
}

@MainActor
private final class StudyMetadata: PinkhaResearchBatchMetadataStore {
    var fields: [String: [String: String]] = [:]

    func read(blockID: String, key: String) async throws -> String? { fields[blockID]?[key] }
    func liveBlockIDs() async throws -> Set<String> { ["doc", "p"] }
    func readMetadataForLiveBlocks(key: String) async throws -> [String: String] { fields.compactMapValues { $0[key] } }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        guard fields[blockID]?[key] == expected else { throw PinkhaResearchError.writeConflict }
        fields[blockID, default: [:]][key] = replacement
    }
}

private actor StudyAssociations: TorahAssociationRepository {
    private var items: [TorahAssociationItem] = []
    private(set) var calls = 0
    func clear() { items = [] }

    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        calls += 1
        return items
    }

    func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                           spaceId: String) async throws -> TorahAssociationItem {
        items = [item]
        return item
    }

    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        throw PinkhaResearchError.readOnly
    }

    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                        spaceId: String) async throws -> TorahAssociationItem { throw PinkhaResearchError.readOnly }
    func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget,
                           spaceId: String) async throws -> TorahAssociationItem { throw PinkhaResearchError.readOnly }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws {
        throw PinkhaResearchError.readOnly
    }
}
