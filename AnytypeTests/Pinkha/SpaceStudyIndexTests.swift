import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import Testing
@testable import Anytype

@MainActor
struct SpaceStudyIndexTests {
    private typealias Response = Anytype_Rpc.Object.Show.Response

    private func show() -> Response {
        .with {
            $0.objectView.rootID = "doc"
            $0.objectView.details = [.with {
                $0.id = "doc"
                $0.details.fields = [
                    BundledPropertyKey.id.rawValue: .with { $0.stringValue = "doc" },
                    BundledPropertyKey.spaceId.rawValue: .with { $0.stringValue = "s" },
                    "associations": .with { $0.stringValue = "value" }
                ]
            }]
            $0.objectView.blocks = [
                .with { block in
                    block.id = "doc"
                    block.childrenIds = ["p"]
                },
                .with { $0.id = "p" }
            ]
        }
    }

    @Test func bothStoresReadOnlyTheValidatedShow() async throws {
        var response = show()
        let key = PinkhaResearchRepository.questionsKey
        response.objectView.blocks[1].fields.fields[key] = .with { $0.stringValue = "field" }
        let store = try StudySnapshotStore(response, spaceID: "s", objectID: "doc")
        let fields = try await store.readMetadataForLiveBlocks(key: key)
        #expect(fields == ["p": "field"])
        let snapshot = try await store.readDocument(spaceId: "s", objectId: "doc", propertyKey: "associations")
        #expect(snapshot.propertyValue == "value")
        #expect(snapshot.blockIds == ["doc", "p"])
        #expect(!snapshot.canWriteDetails)
        await #expect(throws: PinkhaResearchError.invalidScope) {
            _ = try await store.readDocument(spaceId: "other", objectId: "doc", propertyKey: "associations")
        }
        await #expect(throws: PinkhaResearchError.readOnly) {
            try await store.compareAndSet(blockID: "p", key: key, expected: nil, replacement: nil)
        }
        await #expect(throws: PinkhaResearchError.readOnly) {
            try await store.writeDocumentProperty(objectId: "doc", propertyKey: "associations", value: "")
        }
    }

    @Test func rejectsWrongIdentityDuplicatesAndBrokenTrees() {
        let mutations: [(inout Response) -> Void] = [
            { $0.objectView.rootID = "other" },
            { $0.objectView.details[0].id = "other" },
            { $0.objectView.details[0].details.fields["id"]?.stringValue = "other" },
            { $0.objectView.details[0].details.fields["spaceId"]?.stringValue = "other" },
            { $0.objectView.blocks[1].id = "doc" },
            { $0.objectView.blocks[0].childrenIds = [] },
            { $0.objectView.blocks[0].childrenIds = ["absent"] },
            { $0.objectView.blocks[1].childrenIds = ["doc"] }
        ]
        for mutate in mutations {
            var response = show()
            mutate(&response)
            #expect(throws: AnytypePinkhaResearchMetadataStore.Failure.self) {
                _ = try StudySnapshotStore(response, spaceID: "s", objectID: "doc")
            }
        }
    }

    @Test func onlyConfirmedVisibilityLossSignalsRemoval() {
        for key in [BundledPropertyKey.isDeleted, .isArchived, .isHidden, .isHiddenDiscovery] {
            var response = show()
            response.objectView.details[0].details.fields[key.rawValue] = .with { $0.boolValue = true }
            #expect(throws: PinkhaStudyReadError.removed) {
                _ = try StudySnapshotStore(response, spaceID: "s", objectID: "doc")
            }
            #expect(throws: AnytypePinkhaResearchMetadataStore.Failure.wrongScope) {
                _ = try StudySnapshotStore(response, spaceID: "other", objectID: "doc")
            }
        }
    }

    @Test func missingBasketNeverLooksUpManifest() async throws {
        let store = try StudySnapshotStore(show(), spaceID: "s", objectID: "doc")
        let provider = StudyManifestProvider(spaceID: "s", bootstrapService: {
            Issue.record()
            return RefusingBootstrap(value: nil)
        }, load: { _ in
            Issue.record()
            return nil
        })
        _ = try await store.readStudy(manifest: provider)
    }

    @Test func missingManifestSharesOneReadIncludingFailure() async {
        let reads = ManifestReads()
        let provider = StudyManifestProvider(spaceID: "s", bootstrapService: { RefusingBootstrap(value: nil) }, load: { _ in
            #expect(InvocationSettings.privateRead)
            await reads.record()
            return nil
        })
        async let left = try? provider.manifest(spaceId: "s")
        async let right = try? provider.manifest(spaceId: "s")
        let values = await [left, right]
        #expect(values.allSatisfy { $0 == nil })
        #expect(await reads.count == 1)
    }

    @Test func cachedSchemaRequiresNeitherBootstrapNorFallback() async throws {
        let roles = [PinkhaSchemaRoles.chiddushKey: "c", PinkhaSchemaRoles.articleKey: "a",
                     PinkhaSchemaRoles.researchKey: "r"]
        let manifest = PinkhaSpaceManifest(spaceId: "s", parentPropertyId: "p", parentPropertyKey: "pk",
            orderPropertyId: "o", orderPropertyKey: "ok", documentAssociationsPropertyId: "d",
            documentAssociationsPropertyKey: "associations", folderTypeId: "f", bookFolderTypeId: "b",
            registeredDocumentTypes: roles, defaultTemplateIds: roles)
        let provider = StudyManifestProvider(spaceID: "s", bootstrapService: { RefusingBootstrap(value: manifest) }, load: { _ in
            Issue.record()
            return nil
        })
        let loaded = try await provider.manifest(spaceId: "s")
        #expect(loaded == manifest)
        await #expect(throws: PinkhaResearchError.invalidScope) {
            _ = try await provider.manifest(spaceId: "other")
        }
    }

    private struct RefusingBootstrap: PinkhaSpaceBootstrapServiceProtocol {
        let value: PinkhaSpaceManifest?

        func bootstrapSpace(spaceId: String) async throws -> PinkhaSpaceManifest {
            Issue.record()
            throw PinkhaResearchError.readOnly
        }

        func manifest(forSpaceId spaceId: String) -> PinkhaSpaceManifest? { value }
        func isBootstrapped(spaceId: String) -> Bool { value != nil }
    }

    private actor ManifestReads {
        private(set) var count = 0
        func record() { count += 1 }
    }
}
