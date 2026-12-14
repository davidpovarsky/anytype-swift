import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

public enum UnifiedDocumentFailure: Error, Equatable, Sendable {
    case invalidReference
    case wrongOwner
    case identityMigrationRequired
    case inconsistentSnapshot
    case conflict
    case unsupported(UnifiedDocumentOperation)
    case readOnlyBlock(String)
    case invalidInput(String)
    case unresolvedWrite(UUID)
    case queueAlreadyDraining
}

public enum UnifiedDocumentOperation: String, Codable, CaseIterable, Sendable {
    case resolve, read, list, create, recoverCreation, resumeCreation, editText
    case listAssets, attachAsset, readAsset, delete, restore, history, search, editTags
    case structuralEditing, opaquePreservation, localChangeEvents, nativeChangeEvents, nativePollingEvents, editMetadata
    case durableOfflineQueue, uncertainWriteReconciliation
}

/// The workspace ID is the host's existing stable mapping, not a newly allocated store.
public struct UnifiedDocumentScope: Codable, Hashable, Sendable {
    public let accountID: String
    public let workspaceID: String
    public let spaceID: String

    public init(accountID: String, workspaceID: String, spaceID: String) throws {
        guard Self.validComponent(accountID), Self.validWorkspaceID(workspaceID),
              Self.validComponent(spaceID) else { throw UnifiedDocumentFailure.invalidReference }
        self.accountID = accountID; self.workspaceID = workspaceID; self.spaceID = spaceID
    }

    public init(from decoder: any Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(accountID: values.decode(String.self, forKey: .accountID),
                      workspaceID: values.decode(String.self, forKey: .workspaceID),
                      spaceID: values.decode(String.self, forKey: .spaceID))
    }

    /// Workspace is an original opaque importer identifier, never a URL path
    /// component. Match the source contract's UTF-8 budget without normalizing.
    private static func validWorkspaceID(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 8192 && !value.utf8.contains(0)
    }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.accountID.utf8.elementsEqual(rhs.accountID.utf8) &&
        lhs.workspaceID.utf8.elementsEqual(rhs.workspaceID.utf8) &&
        lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
    }

    public func hash(into hasher: inout Hasher) {
        // Hash the same exact bytes used by equality. String's canonical
        // equivalence is not the native source identity contract.
        hasher.combine(Data(accountID.utf8))
        hasher.combine(Data(workspaceID.utf8))
        hasher.combine(Data(spaceID.utf8))
    }

    static func validComponent(_ value: String) -> Bool {
        !value.isEmpty && value != "." && value != ".." && value.utf8.count <= 1024 &&
        value.utf8.allSatisfy { (0x21...0x7e).contains($0) } &&
        !value.contains(where: { "/\\?#%".contains($0) })
    }
}

/// Selection/comparison data only. Reading always revalidates the native signed root.
public struct UnifiedDocumentReference: Codable, Hashable, Sendable {
    public let schemaVersion: Int
    public let scope: UnifiedDocumentScope
    public let logicalID: UUID
    public let nativeObjectID: String

    public init(scope: UnifiedDocumentScope, logicalID: UUID, nativeObjectID: String) throws {
        guard logicalID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              UnifiedDocumentScope.validComponent(nativeObjectID) else {
            throw UnifiedDocumentFailure.invalidReference
        }
        schemaVersion = UnifiedDocumentsContract.referenceSchemaVersion
        self.scope = scope; self.logicalID = logicalID; self.nativeObjectID = nativeObjectID
    }

    public init(from decoder: any Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        guard try values.decode(Int.self, forKey: .schemaVersion) == UnifiedDocumentsContract.referenceSchemaVersion else {
            throw UnifiedDocumentFailure.invalidReference
        }
        try self.init(scope: values.decode(UnifiedDocumentScope.self, forKey: .scope),
                      logicalID: values.decode(UUID.self, forKey: .logicalID),
                      nativeObjectID: values.decode(String.self, forKey: .nativeObjectID))
    }
}

/// Exact opaque content; consumers must preserve the original contract and schema.
public struct UnifiedOpaquePayload: Codable, Equatable, Sendable {
    public let contractIdentifier: String
    public let schemaVersion: Int
    public let bytes: Data

    public init(contractIdentifier: String, schemaVersion: Int, bytes: Data) throws {
        guard !contractIdentifier.isEmpty, contractIdentifier.utf8.count <= 512,
              schemaVersion > 0, bytes.count <= 32 * 1024 * 1024 else {
            throw UnifiedDocumentFailure.invalidInput("opaque payload")
        }
        self.contractIdentifier = contractIdentifier; self.schemaVersion = schemaVersion; self.bytes = bytes
    }

    public init(from decoder: any Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(contractIdentifier: values.decode(String.self, forKey: .contractIdentifier),
                      schemaVersion: values.decode(Int.self, forKey: .schemaVersion),
                      bytes: values.decode(Data.self, forKey: .bytes))
    }

    /// The protocol identifier is opaque identity, so canonically equivalent
    /// Unicode spellings must not collapse distinct versioned payloads.
    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.contractIdentifier.utf8.elementsEqual(rhs.contractIdentifier.utf8) &&
        lhs.schemaVersion == rhs.schemaVersion && lhs.bytes == rhs.bytes
    }
}

/// Otzaria's UUID is ckRecordId, never its local SQLite row ID.
/// Source fields remain in the original locator/envelope rather than a guessed translation.
public struct UnifiedTorahSourceAnchor: Codable, Equatable, Sendable {
    public let namespace: String
    public let annotationUUID: UUID
    public let annotationEnvelope: UnifiedOpaquePayload
    public let sourceLocator: UnifiedOpaquePayload
    public let provenCanonicalReference: String?

    public init(namespace: String, annotationUUID: UUID, annotationEnvelope: UnifiedOpaquePayload,
                sourceLocator: UnifiedOpaquePayload, provenCanonicalReference: String? = nil) throws {
        guard !namespace.isEmpty, namespace.utf8.count <= 512,
              annotationUUID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              (provenCanonicalReference?.utf8.count ?? 0) <= 4096 else {
            throw UnifiedDocumentFailure.invalidInput("Torah source anchor")
        }
        self.namespace = namespace; self.annotationUUID = annotationUUID
        self.annotationEnvelope = annotationEnvelope; self.sourceLocator = sourceLocator
        self.provenCanonicalReference = provenCanonicalReference
    }

    public init(from decoder: any Decoder) throws {
        let v = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(namespace: v.decode(String.self, forKey: .namespace),
            annotationUUID: v.decode(UUID.self, forKey: .annotationUUID),
            annotationEnvelope: v.decode(UnifiedOpaquePayload.self, forKey: .annotationEnvelope),
            sourceLocator: v.decode(UnifiedOpaquePayload.self, forKey: .sourceLocator),
            provenCanonicalReference: v.decodeIfPresent(String.self, forKey: .provenCanonicalReference))
    }

    /// Namespace identifies the original producer; preserve its exact bytes
    /// like the opaque envelope and locator contracts. Reference display text
    /// retains its existing String value semantics.
    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.namespace.utf8.elementsEqual(rhs.namespace.utf8) &&
        lhs.annotationUUID == rhs.annotationUUID &&
        lhs.annotationEnvelope == rhs.annotationEnvelope &&
        lhs.sourceLocator == rhs.sourceLocator &&
        lhs.provenCanonicalReference == rhs.provenCanonicalReference
    }
}

public struct UnifiedDocumentCapabilities: Sendable, Equatable {
    public let contractVersion: String
    public let operations: Set<UnifiedDocumentOperation>
    public let editableTextBlockKinds: Set<String>
    public let maximumAssetBytes: Int
    public let contentIsServerReadable: Bool
    /// Reading and preserving a format is distinct from editing its full structure.
    public let preservedFormats: Set<String>
    public let limitations: [String]

    public init(contractVersion: String = UnifiedDocumentsContract.version,
                operations: Set<UnifiedDocumentOperation>, editableTextBlockKinds: Set<String>,
                maximumAssetBytes: Int, contentIsServerReadable: Bool,
                preservedFormats: Set<String>, limitations: [String] = []) {
        self.contractVersion = contractVersion; self.operations = operations
        self.editableTextBlockKinds = editableTextBlockKinds; self.maximumAssetBytes = maximumAssetBytes
        self.contentIsServerReadable = contentIsServerReadable
        self.preservedFormats = preservedFormats; self.limitations = limitations
    }

    public func supports(_ operation: UnifiedDocumentOperation) -> Bool { operations.contains(operation) }
}

public struct UnifiedEditorCapabilities: Codable, Sendable, Equatable {
    public let editorID: String
    public let editableNativeBlockKinds: Set<String>
    public let readableFormats: Set<String>
    public let preservesOpaquePayloads: Bool
    public init(editorID: String, editableNativeBlockKinds: Set<String>, readableFormats: Set<String>,
                preservesOpaquePayloads: Bool) {
        self.editorID = editorID; self.editableNativeBlockKinds = editableNativeBlockKinds
        self.readableFormats = readableFormats; self.preservesOpaquePayloads = preservesOpaquePayloads
    }
}

public enum UnifiedAcknowledgementStrength: String, Codable, Sendable {
    case historicalCreation
    case historicalMutation
    case nativeAccepted
    case nativeReadbackVerified
    /// Only an explicit authenticated peer observation can mint this value.
    case remotePeerObserved
}

public struct UnifiedAcknowledgement: Sendable {
    public let operationID: UUID
    public let document: UnifiedDocumentReference
    public let strength: UnifiedAcknowledgementStrength
    public let nativeVersionID: String?
    public let observedEditorVersion: String?
    /// Exact bytes delivered by the owner adapter. Existing AnyJSON transport
    /// decoding/re-encoding means this is not a wire-byte identity claim.
    public let nativeResponse: Data

    public init(operationID: UUID, document: UnifiedDocumentReference,
                strength: UnifiedAcknowledgementStrength, nativeVersionID: String?,
                observedEditorVersion: String?, nativeResponse: Data) {
        self.operationID = operationID; self.document = document; self.strength = strength
        self.nativeVersionID = nativeVersionID; self.observedEditorVersion = observedEditorVersion
        self.nativeResponse = nativeResponse
    }
}

public struct UnifiedNativeResponses: Codable, Sendable {
    public let identity: Data
    public let object: Data
    public let blockQuery: Data
    public let markdown: Data
    public init(identity: Data, object: Data, blockQuery: Data, markdown: Data) {
        self.identity = identity; self.object = object; self.blockQuery = blockQuery; self.markdown = markdown
    }
}

/// Read-only projection over the one native source of truth.
public struct UnifiedDocumentSnapshot: Sendable {
    public let reference: UnifiedDocumentReference
    public let nativeVersion: String
    public let engineStartedAt: String
    public let ownerGeneration: UUID
    public let native: AnyEditorSnapshot
    public let nativeObject: AnyJSON
    public let markdown: String
    public let responses: UnifiedNativeResponses

    /// Public data construction supports external consumer tests and transports.
    /// A constructed value is not authority: the production adapter revalidates
    /// signed identity, original native owner and CAS before any side effect.
    public init(reference: UnifiedDocumentReference, nativeVersion: String, engineStartedAt: String,
                ownerGeneration: UUID, native: AnyEditorSnapshot, nativeObject: AnyJSON,
                markdown: String, responses: UnifiedNativeResponses) {
        self.reference = reference; self.nativeVersion = nativeVersion
        self.engineStartedAt = engineStartedAt; self.ownerGeneration = ownerGeneration
        self.native = native; self.nativeObject = nativeObject; self.markdown = markdown; self.responses = responses
    }

    public var title: String { native.title }
    public var blocks: [AnyEditorBlock] { native.blocks }
    public var singleParagraphSource: String? {
        guard blocks.count == 1, let block = blocks.first,
              block.type == "paragraph", block.parentID.isEmpty else { return nil }
        return block.text
    }

    /// Unknown ancestors remain opaque. We do not edit a child inside an unknown object.
    public var editableTextBlocks: [AnyEditorBlock] {
        UnifiedEditableBlocks.ordered(blocks, id: \.id, parentID: \.parentID, type: \.type)
    }

    static let textKinds = UnifiedEditableBlocks.textKinds
}

public struct UnifiedDocumentSummary: Sendable {
    public let nativeObjectID: String
    public let title: String
    public let reference: UnifiedDocumentReference?
    /// Legacy v1 objects remain visible without inventing a logical UUID.
    public let identityMigrationRequired: Bool

    /// A listing observation, not authority to access or migrate the object.
    public init(nativeObjectID: String, title: String, reference: UnifiedDocumentReference?,
                identityMigrationRequired: Bool) {
        self.nativeObjectID = nativeObjectID; self.title = title; self.reference = reference
        self.identityMigrationRequired = identityMigrationRequired
    }
}

public struct UnifiedDocumentPage: Sendable {
    public let documents: [UnifiedDocumentSummary]
    public let nextCursor: String?

    public init(documents: [UnifiedDocumentSummary], nextCursor: String?) {
        self.documents = documents; self.nextCursor = nextCursor
    }
}

public enum UnifiedDocumentStateFilter: String, Codable, Sendable { case active, trash, all }

public struct UnifiedDocumentQuery: Codable, Sendable, Equatable {
    public let text: String?
    public let tags: [String]
    public let afterCursor: String?
    public let state: UnifiedDocumentStateFilter
    public init(text: String? = nil, tags: [String] = [], afterCursor: String? = nil,
                state: UnifiedDocumentStateFilter = .active) {
        self.text = text; self.tags = tags; self.afterCursor = afterCursor; self.state = state
    }
}

public struct UnifiedDocumentCreationIntent: Codable, Sendable {
    public let logicalID: UUID
    public let title: String
    public let initialParagraph: String
    public init(logicalID: UUID, title: String, initialParagraph: String) {
        self.logicalID = logicalID; self.title = title; self.initialParagraph = initialParagraph
    }
}

public struct UnifiedCreationResult: Sendable {
    public let acknowledgement: UnifiedAcknowledgement
    public let snapshot: UnifiedDocumentSnapshot
    public init(acknowledgement: UnifiedAcknowledgement, snapshot: UnifiedDocumentSnapshot) {
        self.acknowledgement = acknowledgement; self.snapshot = snapshot
    }
}

public struct UnifiedCreationStatus: Sendable {
    public let logicalID: UUID
    public let state: AnyManagedWorkspaceCreationRecoveryState
    public let nativeObjectID: String?
    public let firstParagraphID: String?
    public var canResumeOriginal: Bool { state.canResumeOriginal }

    /// Carries the original observed recovery state without granting a replay lease.
    public init(logicalID: UUID, state: AnyManagedWorkspaceCreationRecoveryState,
                nativeObjectID: String?, firstParagraphID: String?) {
        self.logicalID = logicalID; self.state = state
        self.nativeObjectID = nativeObjectID; self.firstParagraphID = firstParagraphID
    }
}

public struct UnifiedTextEdit: Sendable {
    public let operationID: UUID
    public let original: UnifiedDocumentSnapshot
    public let blockID: String
    public let text: String
    public init(operationID: UUID, original: UnifiedDocumentSnapshot, blockID: String, text: String) {
        self.operationID = operationID; self.original = original; self.blockID = blockID; self.text = text
    }
}

public struct UnifiedEditResult: Sendable {
    public let acknowledgement: UnifiedAcknowledgement
    public let currentSnapshot: UnifiedDocumentSnapshot?
    public init(acknowledgement: UnifiedAcknowledgement, currentSnapshot: UnifiedDocumentSnapshot?) {
        self.acknowledgement = acknowledgement; self.currentSnapshot = currentSnapshot
    }
}

public struct UnifiedAssetPage: Sendable {
    public let assets: [AnyManagedAssetReference]
    public let nextCursor: String?

    public init(assets: [AnyManagedAssetReference], nextCursor: String?) {
        self.assets = assets; self.nextCursor = nextCursor
    }
}

public enum UnifiedChangeOrigin: String, Codable, Sendable {
    case localNativeReadback, localNativeCommit, nativeProvider, remotePeer
}

public struct UnifiedDocumentChange: Sendable {
    public let document: UnifiedDocumentReference
    public let nativeVersion: String?
    public let operationID: UUID?
    public let origin: UnifiedChangeOrigin
    public let acknowledgementStrength: UnifiedAcknowledgementStrength
    /// Refresh identity; not a CAS token or an ACK for any absent operation ID.
    public let observationRevision: String?
    public init(document: UnifiedDocumentReference, nativeVersion: String?, operationID: UUID?,
                origin: UnifiedChangeOrigin, acknowledgementStrength: UnifiedAcknowledgementStrength,
                observationRevision: String? = nil) {
        self.document = document; self.nativeVersion = nativeVersion; self.operationID = operationID
        self.origin = origin; self.acknowledgementStrength = acknowledgementStrength
        self.observationRevision = observationRevision
    }
}

/// A real provider owns reconnect/resume semantics; adapter-local events make no network claim.
public protocol UnifiedDocumentEventProviding: Sendable {
    func changes(in scope: UnifiedDocumentScope) async throws -> AsyncThrowingStream<UnifiedDocumentChange, any Error>
}

public struct UnifiedDocumentHistoryEntry: Sendable {
    public let nativeRevisionID: String
    public let nativePayload: UnifiedOpaquePayload
    public init(nativeRevisionID: String, nativePayload: UnifiedOpaquePayload) {
        self.nativeRevisionID = nativeRevisionID; self.nativePayload = nativePayload
    }
}

/// Native optional extensions implement these operations; there is no shadow lifecycle store.
public protocol UnifiedDocumentLifecycleProviding: Sendable {
    func delete(_ document: UnifiedDocumentReference, expectedVersion: String, operationID: UUID) async throws -> UnifiedAcknowledgement
    func restore(_ document: UnifiedDocumentReference, expectedVersion: String, operationID: UUID) async throws -> UnifiedAcknowledgement
    func history(of document: UnifiedDocumentReference) async throws -> [UnifiedDocumentHistoryEntry]
}

public protocol UnifiedDocumentsStore: Sendable {
    var scope: UnifiedDocumentScope { get }
    func capabilities() async throws -> UnifiedDocumentCapabilities
    func resolve(nativeObjectID: String) async throws -> UnifiedDocumentReference
    func read(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot
    func list(_ query: UnifiedDocumentQuery) async throws -> UnifiedDocumentPage
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> UnifiedCreationResult
    func prepareTextEdit(in snapshot: UnifiedDocumentSnapshot, blockID: String, text: String, operationID: UUID) throws -> UnifiedTextEdit
    func apply(_ edit: UnifiedTextEdit) async throws -> UnifiedEditResult
}
