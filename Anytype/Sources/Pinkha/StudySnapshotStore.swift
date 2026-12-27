import Foundation
import Factory
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf

@MainActor
final class StudySnapshotStore: PinkhaResearchBatchMetadataStore, TorahAssociationNativeStore {
    private let details: ObjectDetails
    private let blocks: [Anytype_Model_Block]

    init(_ response: Anytype_Rpc.Object.Show.Response, spaceID: String, objectID: String) throws {
        let snapshot = try AnytypePinkhaResearchMetadataStore.validatedSnapshot(
            response, spaceID: spaceID, objectID: objectID, writing: false
        ) { details in
            if details.isDeleted || details.isArchived || details.isHidden || details.isHiddenDiscovery {
                throw PinkhaStudyReadError.removed
            }
        }
        details = snapshot.details
        blocks = snapshot.blocks
    }

    func readStudy(manifest: any TorahAssociationManifestProvider) async throws -> PinkhaStudyRead {
        // Immutable snapshots have no transaction to order against editor mutations.
        let associations = AnytypeTorahAssociationRepository(
            nativeStore: self, manifestProvider: manifest, coordinator: TorahAssociationMutationCoordinator()
        )
        return try await PinkhaStudyRead.read(spaceID: details.spaceId, objectID: details.id,
                                              store: self, associations: associations)
    }

    func read(blockID: String, key: String) async throws -> String? {
        guard let block = blocks.first(where: { $0.id == blockID }) else { throw PinkhaResearchError.missingBlock }
        return try AnytypePinkhaResearchMetadataStore.value(block.fields.fields[key])
    }

    func readMetadataForLiveBlocks(key: String) async throws -> [String: String] {
        var values: [String: String] = [:]
        for block in blocks {
            values[block.id] = try AnytypePinkhaResearchMetadataStore.value(block.fields.fields[key])
        }
        return values
    }

    func liveBlockIDs() async throws -> Set<String> {
        Set(blocks.map(\.id))
    }

    func readDocument(spaceId: String, objectId: String, propertyKey: String) async throws
        -> TorahAssociationNativeDocumentSnapshot {
        guard spaceId == details.spaceId, objectId == details.id else { throw PinkhaResearchError.invalidScope }
        return .init(spaceId: spaceId, objectId: objectId, isDeleted: details.isDeleted, isArchived: details.isArchived,
                     canWriteDetails: false, blockIds: Set(blocks.map(\.id)),
                     propertyValue: try TorahAssociationNativePropertyValue.decode(details.values[propertyKey]))
    }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        throw PinkhaResearchError.readOnly
    }

    func writeDocumentProperty(objectId: String, propertyKey: String, value: String) async throws {
        throw PinkhaResearchError.readOnly
    }
}

actor StudyManifestProvider: TorahAssociationManifestProvider {
    private let spaceID: String
    private let bootstrapService: @Sendable () -> any PinkhaSpaceBootstrapServiceProtocol
    private let load: @Sendable (String) async throws -> PinkhaSpaceManifest?
    private var request: Task<PinkhaSpaceManifest, any Error>?

    init(spaceID: String,
         bootstrapService: @escaping @Sendable () -> any PinkhaSpaceBootstrapServiceProtocol = {
             Container.shared.pinkhaBootstrapService()
         },
         load: @escaping @Sendable (String) async throws -> PinkhaSpaceManifest? = {
             try await Container.shared.pinkhaSpaceManifestStore().loadManifest(spaceId: $0)
         }) {
        self.spaceID = spaceID
        self.bootstrapService = bootstrapService
        self.load = load
    }

    func manifest(spaceId: String) async throws -> PinkhaSpaceManifest {
        guard spaceId == spaceID else { throw PinkhaResearchError.invalidScope }
        try Task.checkCancellation()
        if let request { return try await request.value }
        let task = Task(priority: .utility) { [bootstrapService, load] in
            let value: PinkhaSpaceManifest?
            if let existing = bootstrapService().manifest(forSpaceId: spaceId) {
                value = existing
            } else {
                value = try await InvocationSettings.$privateRead.withValue(true) {
                    try await load(spaceId)
                }
            }
            guard let value, value.spaceId.utf8.elementsEqual(spaceId.utf8), value.isFullyProvisioned else {
                throw PinkhaResearchError.invalidScope
            }
            return value
        }
        request = task
        return try await task.value
    }
}
