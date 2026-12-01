import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import UnifiedDocumentsSDK

/// Reads the original encrypted source through its existing application owner.
/// No engine, account, session or source database is constructed here.
public struct OriginalNativeParagraphMigrationSource: Sendable {
    public let scope: UnifiedDocumentScope
    public let networkID: String
    private let client: AnyHTTPClient
    private let session: AnyApplicationSession
    private let store: AnyEditorDocumentStore

    public init(client: AnyHTTPClient, session: AnyApplicationSession,
                store: AnyEditorDocumentStore, workspaceID: String, networkID: String) throws {
        guard session.workspace == store.workspace, store.dataset == "editor_blocks",
              client.expectedAccountID.utf8.elementsEqual(session.workspace.accountID.utf8),
              client.hasManagedAuthorization, AnyManagedDocumentTransport.validComponent(networkID) else {
            throw UnifiedManagedMigrationFailure.wrongScope
        }
        self.scope = try .init(accountID: session.workspace.accountID, workspaceID: workspaceID,
                               spaceID: session.workspace.spaceID)
        self.networkID = networkID; self.client = client; self.session = session; self.store = store
    }

    func capture(_ source: UnifiedMigrationSourceReference) async throws -> MigrationSourceArchive {
        guard source.scope == scope else { throw UnifiedManagedMigrationFailure.wrongScope }
        return try await session.perform { lease in
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let classification = try await client.requestManagedDocumentJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", scope.spaceID, "managed-documents", source.nativeObjectID],
                binding: binding, authorize: { try await lease.validate() })
            guard classification["objectId"]?.string == source.nativeObjectID,
                  classification["spaceId"]?.string == scope.spaceID,
                  classification["managedPlaintext"]?.bool == false else {
                throw UnifiedManagedMigrationFailure.unsupportedSource("This adapter requires an original encrypted native source.")
            }
            let path = ["v1", "spaces", scope.spaceID]
            let objectPath = path + ["objects", source.nativeObjectID]
            for _ in 0..<3 {
                let first = try await store.read(objectID: source.nativeObjectID, lease: lease)
                let object = try await client.requestJSON(method: "GET", path: objectPath,
                    maximumResponseBytes: 256 * 1024, authorize: { try await lease.validate() })
                let history = try await client.requestJSON(method: "GET", path: objectPath + ["history"],
                    query: ["limit": "200", "coalesce": "false"], maximumResponseBytes: 160 * 1024,
                    authorize: { try await lease.validate() })
                let typeInfo = try await client.requestJSON(method: "GET", path: path + ["types", "page"],
                    maximumResponseBytes: 32 * 1024, authorize: { try await lease.validate() })
                let datasets = try await client.requestJSON(method: "GET", path: path + ["types", "page", "datasets"],
                    maximumResponseBytes: 64 * 1024, authorize: { try await lease.validate() })
                let files = try await client.requestJSON(method: "GET", path: path + ["files"],
                    query: ["objectId": source.nativeObjectID, "limit": "1"],
                    maximumResponseBytes: 16 * 1024, authorize: { try await lease.validate() })
                let second = try await store.read(objectID: source.nativeObjectID, lease: lease)
                let objectAfter = try await client.requestJSON(method: "GET", path: objectPath,
                    maximumResponseBytes: 256 * 1024, authorize: { try await lease.validate() })
                let historyAfter = try await client.requestJSON(method: "GET", path: objectPath + ["history"],
                    query: ["limit": "200", "coalesce": "false"], maximumResponseBytes: 160 * 1024,
                    authorize: { try await lease.validate() })
                let filesAfter = try await client.requestJSON(method: "GET", path: path + ["files"],
                    query: ["objectId": source.nativeObjectID, "limit": "1"],
                    maximumResponseBytes: 16 * 1024, authorize: { try await lease.validate() })
                let typeInfoAfter = try await client.requestJSON(method: "GET", path: path + ["types", "page"],
                    maximumResponseBytes: 32 * 1024, authorize: { try await lease.validate() })
                let datasetsAfter = try await client.requestJSON(method: "GET", path: path + ["types", "page", "datasets"],
                    maximumResponseBytes: 64 * 1024, authorize: { try await lease.validate() })
                guard first.nativeVersion == second.nativeVersion,
                      try MigrationCodec.encode(first.snapshot.blocks.map(\.native)) ==
                          MigrationCodec.encode(second.snapshot.blocks.map(\.native)),
                      MigrationCodec.exact(first.snapshot.title, second.snapshot.title),
                      MigrationCodec.exact(first.markdown, second.markdown),
                      try MigrationCodec.encode(object) == MigrationCodec.encode(objectAfter),
                      try MigrationCodec.encode(history) == MigrationCodec.encode(historyAfter),
                      try MigrationCodec.encode(files) == MigrationCodec.encode(filesAfter),
                      try MigrationCodec.encode(typeInfo) == MigrationCodec.encode(typeInfoAfter),
                      try MigrationCodec.encode(datasets) == MigrationCodec.encode(datasetsAfter) else { continue }
                guard object["objectId"]?.string == source.nativeObjectID,
                      let row = object["record"],
                      MigrationCodec.exact(second.snapshot.title, row["any"]?["name"]?.string ?? "") else {
                    throw UnifiedManagedMigrationFailure.incompleteReadback
                }
                let value = MigrationSourceArchive(contract: "original-native-page-source/v1",
                    source: source, networkID: networkID, nativeVersion: second.nativeVersion,
                    object: row, blockQuery: .object([
                        "records": .array(second.snapshot.blocks.map(\.native)),
                        "total": .integer(Int64(second.snapshot.blocks.count)), "hasNext": .bool(false)
                    ]), markdown: second.markdown, typeInfo: typeInfo, typeDatasets: datasets,
                    history: history, files: files)
                try value.validate()
                try await client.requireNativeAccountRun(binding)
                try await lease.validate()
                return value
            }
            throw UnifiedManagedMigrationFailure.sourceChanged
        }
    }
}

struct MigrationTargetRead: Sendable {
    let reference: UnifiedDocumentReference
    let nativeVersion: String
    let object: AnyJSON
    let blocks: [AnyJSON]
    let assets: [AnyManagedAssetReference]

    var title: String { object["any"]?["name"]?.string ?? "" }
    var paragraph: String { blocks.first?["text"]?.string ?? "" }
    var blockID: String { blocks.first?["id"]?.string ?? "" }

    func requireContent(_ source: MigrationSourceArchive) throws {
        guard reference.scope == source.source.scope,
              reference.logicalID == source.source.logicalID,
              reference.nativeObjectID != source.source.nativeObjectID,
              object["id"]?.string == reference.nativeObjectID,
              object["spaceId"]?.string == reference.scope.spaceID,
              object["any"]?["type"]?.string == "page",
              let root = object.object, Set(root.keys).isSubset(of: MigrationCodec.objectFields),
              let any = object["any"]?.object, Set(any.keys).isSubset(of: ["name", "type", "collections"]),
              any["collections"] == nil || any["collections"] == .array([]),
              MigrationCodec.exact(title, source.title), blocks.count == 1,
              blocks[0]["type"]?.string == "paragraph",
              blocks[0]["nav"]?["parentId"]?.string == "",
              let fields = blocks[0].object, Set(fields.keys).isSubset(of: MigrationCodec.blockFields),
              let nav = blocks[0]["nav"]?.object, Set(nav.keys) == ["parentId", "pos"],
              blocks[0]["style"] == nil || blocks[0]["style"] == .object([:]),
              MigrationCodec.exact(paragraph, source.paragraph), !nativeVersion.isEmpty else {
            throw UnifiedManagedMigrationFailure.targetChanged
        }
    }

    func digest() throws -> String {
        struct Contents: Encodable {
            let reference: UnifiedDocumentReference
            let nativeVersion: String
            let object: AnyJSON
            let blocks: [AnyJSON]
            let assets: [AnyManagedAssetReference]
        }
        return AnyContentDigest.sha256(try MigrationCodec.encode(Contents(reference: reference,
            nativeVersion: nativeVersion, object: object, blocks: blocks,
            assets: assets.sorted { $0.fileID < $1.fileID })))
    }
}

protocol MigrationBackend: Sendable {
    var scope: UnifiedDocumentScope { get }
    var networkID: String { get }
    func capture(_ source: UnifiedMigrationSourceReference) async throws -> MigrationSourceArchive
    func create(_ source: MigrationSourceArchive, resumeOriginal: Bool) async throws -> UnifiedDocumentReference
    func read(_ target: UnifiedDocumentReference) async throws -> MigrationTargetRead
    func attach(_ request: MigrationAssetRequest, bytes: Data) async throws -> AnyManagedAssetReference
    func readBackup(_ backup: AnyManagedAssetReference, target: UnifiedDocumentReference) async throws -> Data
}

struct OriginalMigrationBackend: MigrationBackend {
    let source: OriginalNativeParagraphMigrationSource
    let service: AnyManagedWorkspaceService
    let documents: ManagedDocumentsAdapter
    var scope: UnifiedDocumentScope { documents.scope }
    var networkID: String { source.networkID }

    init(source: OriginalNativeParagraphMigrationSource, service: AnyManagedWorkspaceService,
         workspaceID: String) throws {
        documents = try .init(service: service, workspaceID: workspaceID)
        guard documents.scope == source.scope else { throw UnifiedManagedMigrationFailure.wrongScope }
        self.source = source; self.service = service
    }

    func capture(_ reference: UnifiedMigrationSourceReference) async throws -> MigrationSourceArchive {
        try await service.validate()
        return try await source.capture(reference)
    }

    func create(_ source: MigrationSourceArchive, resumeOriginal: Bool) async throws -> UnifiedDocumentReference {
        let capabilities = try await documents.capabilities()
        guard capabilities.supports(.create), capabilities.supports(.attachAsset),
              capabilities.supports(.readAsset), capabilities.supports(.listAssets) else {
            throw UnifiedManagedMigrationFailure.unresolvedPreparation
        }
        let intent = UnifiedDocumentCreationIntent(logicalID: source.source.logicalID,
            title: source.title, initialParagraph: source.paragraph)
        let result: UnifiedCreationResult
        if resumeOriginal { result = try await documents.resumeOriginalCreation(intent) }
        else { result = try await documents.create(intent) }
        return result.snapshot.reference
    }

    func read(_ target: UnifiedDocumentReference) async throws -> MigrationTargetRead {
        let first = try await documents.read(target)
        let assets = try await documents.assets(in: target)
        guard assets.nextCursor == nil, assets.assets.count <= 1 else {
            throw UnifiedManagedMigrationFailure.targetChanged
        }
        let second = try await documents.read(target)
        let assetsAfter = try await documents.assets(in: target)
        guard assetsAfter.nextCursor == nil, assetsAfter.assets == assets.assets,
              first.nativeVersion == second.nativeVersion,
              try MigrationCodec.encode(first.nativeObject) == MigrationCodec.encode(second.nativeObject),
              try MigrationCodec.encode(first.blocks.map(\.native)) ==
                  MigrationCodec.encode(second.blocks.map(\.native)) else {
            throw UnifiedManagedMigrationFailure.targetChanged
        }
        return .init(reference: target, nativeVersion: second.nativeVersion,
            object: second.nativeObject, blocks: second.blocks.map(\.native), assets: assets.assets)
    }

    func attach(_ request: MigrationAssetRequest, bytes: Data) async throws -> AnyManagedAssetReference {
        guard request.target.scope == scope, Int64(bytes.count) == request.size,
              AnyContentDigest.sha256(bytes) == request.sha256 else { throw UnifiedManagedMigrationFailure.invalidPlan }
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pinkha-migration-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: directory) }
        let file = directory.appendingPathComponent("source-preservation.json")
        try bytes.write(to: file, options: [.withoutOverwriting])
        // The original protected creation journal keeps the exact first CAS.
        // This reuses its native reconciliation path after an uncertain reply.
        return try await service.attachManagedAsset(objectID: request.target.nativeObjectID,
            ifVersion: request.originalNativeVersion, mutationID: request.operationID,
            fileURL: file, name: request.name, mime: request.mime, consent: true)
    }

    func readBackup(_ backup: AnyManagedAssetReference, target: UnifiedDocumentReference) async throws -> Data {
        try await documents.readAsset(backup, in: target)
    }
}
