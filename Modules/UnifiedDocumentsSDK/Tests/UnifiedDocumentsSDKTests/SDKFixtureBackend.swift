import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

/// Protocol fixtures only. These do not claim native persistence, signed
/// history, ACL correctness or three-app acceptance; those are separate gates.
actor SDKFixtureState {
    let logicalID = UUID(uuidString: "13f11a3b-c3b1-44cc-8811-000000000001")!
    var version = "editor-v1"
    var object: AnyJSON
    var blocks: [AnyJSON]
    var allow = true
    var unified = false
    var assetCapability = false
    var identityAbsent = false
    var loseNext = false
    var writes = 0
    var assetReads = 0
    var assetAttachmentCalls: [SDKAssetAttachmentCall] = []
    var assetRecoveryCalls: [SDKAssetAttachmentCall] = []
    var recoveredAsset: AnyManagedAssetReference?
    var revokeAfterAssetRecovery = false
    var sent: [AnyJSON] = []
    var mutations: [String: AnyJSON] = [:]
    var mutationRequests: [String: AnyJSON] = [:]
    var queryResponse: AnyJSON?
    var legacyReadbackVersions: (receipt: String, observed: String)?

    init() {
        object = .object([
            "id": .string("object"), "spaceId": .string("space"),
            "any": .object(["name": .string("שלום"), "type": .string("page")]),
            "_ver": .object(["*": .string("properties-v1")]), "_applySeq": .integer(1),
            "unknownMetadata": .object(["integer": .integer(9_007_199_254_740_993),
                "text": .string("e\u{0301}"), "hanlin": .array([.string("opaque-original")])])
        ])
        blocks = [
            Self.block("p", type: "paragraph", text: "בראשית e\u{0301}", position: "a"),
            Self.block("future", type: "future-canvas", text: "", position: "b",
                extra: ["futureNative": .object(["opaque": .string("א\u{05b8}"), "n": .integer(9_007_199_254_740_993)])]),
            Self.block("inside", type: "paragraph", text: "preserve child", parent: "future", position: "a")
        ]
    }

    static func block(_ id: String, type: String, text: String, parent: String = "",
                      position: String, extra: [String: AnyJSON] = [:]) -> AnyJSON {
        var value: [String: AnyJSON] = [
            "id": .string(id), "type": .string(type), "text": .string(text),
            "nav": .object(["parentId": .string(parent), "pos": .string(position)]),
            "_ver": .object(["*": .string("native-v1")]),
            "style": .object(["pinkhaWritingDirection": .string("rtl"), "future": .string("retain")])
        ]
        value.merge(extra) { _, v in v }
        return .object(value)
    }

    func configure(unified: Bool? = nil, assets: Bool? = nil, allow: Bool? = nil,
                   identityAbsent: Bool? = nil, loseNext: Bool? = nil) {
        if let unified { self.unified = unified }
        if let assets { assetCapability = assets }
        if let allow { self.allow = allow }
        if let identityAbsent { self.identityAbsent = identityAbsent }
        if let loseNext { self.loseNext = loseNext }
    }

    func validate() throws {
        guard allow else { throw AnyEngineError.http(status: 403, code: "permission_denied") }
    }

    func stats() -> (writes: Int, sent: [AnyJSON], assetReads: Int) { (writes, sent, assetReads) }
    func originalObject() -> AnyJSON { object }
    func originalBlocks() -> [AnyJSON] { blocks }

    func remoteText(_ text: String) {
        var block = blocks[0].object!
        block["text"] = .string(text); block["_ver"] = .object(["*": .string("remote")])
        blocks[0] = .object(block); version = "editor-remote"
    }

    func changeUnknownMetadata() {
        var value = object.object!
        value["unknownMetadata"] = .string("concurrent metadata")
        value["_ver"] = .object(["*": .string("properties-v2")]); value["_applySeq"] = .integer(2)
        object = .object(value)
    }

    func setQueryResponse(_ value: AnyJSON) { queryResponse = value }

    func configureLegacyReadbackVersions(receipt: String, observed: String) {
        legacyReadbackVersions = (receipt, observed)
    }

    func request(method: String, path: [String], body: Data?, run: String) throws -> Data {
        try validate()
        let last = path.last ?? ""
        var result: AnyJSON
        if last == "capabilities" {
            result = .object(["managedPlaintextDocuments": .integer(1), "managedDocumentBoundHTTP": .integer(1),
                "managedDocumentLogicalIdentity": .integer(1), "unifiedManagedMutations": .integer(unified ? 1 : 0),
                "managedDocumentAssets": .integer(assetCapability ? 1 : 0)])
        } else if last == "identity" {
            if identityAbsent { throw AnyEngineError.http(status: 404, code: "managed_creation.identity_absent") }
            result = .object(["contract": .string("pinkha-managed-document-creation-v2"),
                "objectId": .string("object"), "logicalId": .string(logicalID.uuidString.lowercased()),
                "fingerprint": .string(String(repeating: "a", count: 64))])
        } else if path.contains("managed-documents") {
            result = .object(["objectId": .string("object"), "spaceId": .string("space"), "managedPlaintext": .bool(true)])
        } else if method == "GET" && last == "object" {
            result = .object(["objectId": .string("object"), "record": object])
        } else if method == "GET" && last == "markdown" {
            result = .object(["version": .string(version), "content": blocks[0]["text"]!])
        } else if method == "POST" && last == "query" {
            result = .object(["records": .array(blocks), "total": .integer(Int64(blocks.count)), "hasNext": .bool(false)])
        } else if method == "PATCH" {
            let input = try JSONDecoder().decode(AnyJSON.self, from: body!)
            guard input["ifVersion"]?.string == version, input["ifStartedAt"]?.string == run else {
                throw AnyEngineError.http(status: 409, code: "blocks.conflict")
            }
            sent.append(input); writes += 1
            var row = blocks[0].object!; row["text"] = input["set"]?["text"]
            row["_ver"] = .object(["*": .string("native-v2")]); blocks[0] = .object(row)
            version = legacyReadbackVersions?.observed ?? "editor-v2"
            if loseNext { loseNext = false; throw AnyEngineError.writeUncertain }
            result = .object(["recordIds": .array([.string("p")]), "versionId": .string("native-v2"),
                              "engineStartedAt": .string(run),
                              "editorVersion": .string(legacyReadbackVersions?.receipt ?? version)])
        } else {
            throw AnyEngineError.http(status: 404, code: "fixture.unsupported")
        }
        return try JSONEncoder().encode(result)
    }

    func capabilities() throws -> AnyJSON {
        try validate()
        guard unified else { throw AnyEngineError.http(status: 404, code: "fixture.unsupported") }
        return .object(["contract": .string("unified-documents-native-v1"), "mutations": .integer(1),
            "signedHistory": .integer(1), "recoverableDeletion": .integer(1), "workspaceQuery": .integer(1)])
    }

    func mutate(body: AnyJSON, run: String) throws -> AnyJSON {
        try validate()
        sent.append(body)
        let operation = try body.requireString("operationId")
        if body["reconcileOnly"] == .bool(true) {
            guard var receipt = mutations[operation]?.object else {
                throw AnyEngineError.http(status: 409, code: "unified_document.unresolved")
            }
            var original = body.object!; original.removeValue(forKey: "reconcileOnly")
            guard NativeExact.equal(.object(original), mutationRequests[operation]) else {
                throw AnyEngineError.http(status: 409, code: "unified_document.operation_collision")
            }
            receipt["replayed"] = .bool(true)
            return .object(receipt)
        }
        guard body["ifStartedAt"]?.string == run else {
            throw AnyEngineError.http(status: 409, code: "unified_document.engine_restarted")
        }
        let action = try body.requireString("action")
        let recordID: String
        let record: AnyJSON
        let dataset: String
        if action == "text" {
            guard body["ifVersion"]?.string == version else {
                throw AnyEngineError.http(status: 409, code: "unified_document.conflict")
            }
            recordID = "p"; dataset = "editor_blocks"
            var row = blocks[0].object!; row["text"] = body["text"]
            row["_ver"] = .object(["*": .string("signed-change")]); blocks[0] = .object(row)
            record = .object(row); version = "editor-native-v2"
        } else {
            guard NativeExact.equal(body["ifPropertiesVersion"], object["_ver"]),
                  body["ifApplySeq"] == object["_applySeq"] else {
                throw AnyEngineError.http(status: 409, code: "pinkha.properties.conflict")
            }
            recordID = "object"; dataset = "objects"
            var row = object.object!, properties = object["any"]!.object!
            if action == "properties" {
                for (key, value) in body["properties"]!.object! { properties[key] = value }
            } else if action == "trash" {
                properties["collections"] = .array([.string("bin")])
                row["bin"] = .object(["movedBy": .string("account")])
            } else {
                properties["collections"] = .array([])
                row.removeValue(forKey: "bin")
            }
            row["any"] = .object(properties); row["_ver"] = .object(["*": .string("signed-object-change")])
            row["_applySeq"] = .integer((object["_applySeq"]?.integer ?? 0) + 1)
            object = .object(row); record = object
        }
        writes += 1
        let receipt: AnyJSON = .object([
            "contract": .string("unified-managed-mutation-v1"), "operationId": .string(operation),
            "logicalId": body["logicalId"]!, "objectId": .string("object"),
            "fingerprint": .string(String(repeating: "b", count: 64)), "changeId": .string("signed-change"),
            "dataset": .string(dataset), "recordId": .string(recordID), "state": .string("committed"),
            "replayed": .bool(false), "record": record
        ])
        mutations[operation] = receipt; mutationRequests[operation] = body
        if loseNext { loseNext = false; throw AnyEngineError.writeUncertain }
        return receipt
    }

    func query() throws -> AnyJSON {
        try validate()
        return queryResponse ?? .object([
            "documents": .array([.object(["objectId": .string("object"), "title": .string("שלום")])]),
            "nextAfterId": .null
        ])
    }

    func history() throws -> AnyJSON {
        try validate()
        return .object(["contract": .string("unified-documents-history-v1"),
            "changes": .array([.object(["Version": .string("signed-change"), "unknown": .integer(9_007_199_254_740_993)])]),
            "cursor": .string("")])
    }

    func readAsset() throws -> Data { try validate(); assetReads += 1; return Data("asset".utf8) }

    func configureAssetRecovery(_ asset: AnyManagedAssetReference?, revokeAfter: Bool = false) {
        recoveredAsset = asset; revokeAfterAssetRecovery = revokeAfter
    }
    func assetCalls() -> (attach: [SDKAssetAttachmentCall], recover: [SDKAssetAttachmentCall]) {
        (assetAttachmentCalls, assetRecoveryCalls)
    }
    func attachAsset(_ call: SDKAssetAttachmentCall) throws -> AnyManagedAssetReference {
        try validate(); assetAttachmentCalls.append(call)
        throw UnifiedDocumentFailure.unsupported(.attachAsset)
    }
    func reconcileAssetAttachment(_ call: SDKAssetAttachmentCall) throws -> AnyManagedAssetReference? {
        try validate(); assetRecoveryCalls.append(call)
        if revokeAfterAssetRecovery { allow = false }
        return recoveredAsset
    }
}

struct SDKFixtureBackend: ManagedDocumentsBackend {
    let state: SDKFixtureState
    let accountID: String
    let spaceID = "space"
    let engineStartedAt: String
    let generation: UUID
    init(state: SDKFixtureState = .init(), accountID: String = "account",
         run: String = "run-1", generation: UUID = UUID()) {
        self.state = state; self.accountID = accountID; engineStartedAt = run; self.generation = generation
    }
    func validate() async throws { try await state.validate() }
    func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await state.request(method: method, path: path, body: body, run: engineStartedAt)
    }
    func list(after: String?) async throws -> ManagedBackendPage {
        try await validate(); return .init(rows: [.init(objectID: "object", title: "שלום")], nextCursor: nil)
    }
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        .init(creationID: intent.logicalID, objectID: "object", firstParagraphID: "p")
    }
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus {
        .init(logicalID: logicalID, state: .complete, nativeObjectID: "object", firstParagraphID: "p")
    }
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await create(intent)
    }
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] { [] }
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage { .init(assets: [], nextCursor: nil) }
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference {
        try await state.attachAsset(.init(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
            fileURL: fileURL, name: name, mime: mime, consent: consent))
    }
    func reconcileAssetAttachment(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                                   name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference? {
        try await state.reconcileAssetAttachment(.init(objectID: objectID, ifVersion: ifVersion,
            mutationID: mutationID, fileURL: fileURL, name: name, mime: mime, consent: consent))
    }
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data { try await state.readAsset() }
    func unifiedCapabilities() async throws -> AnyJSON { try await state.capabilities() }
    func unifiedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON { try await state.mutate(body: body, run: engineStartedAt) }
    func unifiedQuery(body: AnyJSON) async throws -> AnyJSON { try await state.query() }
    func unifiedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON { try await state.history() }
    func unifiedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        .object(["contract": .string("unified-documents-history-v1"), "version": body["version"]!,
                 "dataset": body["dataset"]!, "records": .array(await state.originalBlocks())])
    }
}
