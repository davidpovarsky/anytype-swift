import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK

/// Optional native attachment carrier. Borrows the same managed service/owner;
/// it constructs no account, engine, session, source index or durable queue.
public struct UnifiedAnnotationEnvelopeCarrier: Sendable {
    public let scope: UnifiedDocumentScope
    private let backend: any AnnotationCarrierBackend
    private let authority: any UnifiedAnnotationCarrierAuthority

    public init(service: AnyManagedWorkspaceService, workspaceID: String,
                authority: any UnifiedAnnotationCarrierAuthority) throws {
        try self.init(backend: OriginalAnnotationCarrierBackend(service: service, workspaceID: workspaceID),
                      authority: authority)
    }

    init(backend: any AnnotationCarrierBackend, authority: any UnifiedAnnotationCarrierAuthority) throws {
        self.scope = backend.scope; self.backend = backend; self.authority = authority
    }

    /// Runtime feature support only. Every operation still requires current
    /// native account/ACL admission and the original parser/source/consent checks.
    public func capabilities() async throws -> UnifiedAnnotationCarrierCapabilities {
        let value = try await backend.capabilities()
        guard value.supports(.attachAsset), value.supports(.readAsset), value.supports(.resolve) else {
            throw UnifiedAnnotationCarrierFailure.unsupportedRuntime
        }
        return .init(contractVersion: UnifiedDocumentsProvenanceContract.version,
                     maximumEnvelopeBytes: min(value.maximumAssetBytes, AnyManagedAssetSource.maximumBytes),
                     canStoreImmutableCarrier: true)
    }

    /// Read-only structural preparation. The original parser/local source/consent
    /// witness is still mandatory at attach; this value grants no write authority.
    public func prepareAttachment(to snapshot: UnifiedDocumentSnapshot, namespace: String,
        annotationUUID: UUID, originalEnvelope: UnifiedOpaquePayload, operationID: UUID,
        serverReadableConsent: Bool) async throws -> UnifiedAnnotationCarrierIntent {
        guard snapshot.reference.scope == scope else { throw UnifiedAnnotationCarrierFailure.wrongScope }
        let intent = try UnifiedAnnotationCarrierIntent(document: snapshot.reference,
            originalNativeVersion: snapshot.nativeVersion, operationID: operationID,
            namespace: namespace, annotationUUID: annotationUUID, originalEnvelope: originalEnvelope,
            serverReadableConsent: serverReadableConsent)
        let caps = try await capabilities()
        guard originalEnvelope.bytes.count <= caps.maximumEnvelopeBytes else {
            throw UnifiedAnnotationCarrierFailure.invalidIntent
        }
        let current = try await backend.read(snapshot.reference)
        guard current.reference == snapshot.reference, current.nativeVersion == snapshot.nativeVersion,
              current.ownerGeneration == snapshot.ownerGeneration,
              current.engineStartedAt.utf8.elementsEqual(snapshot.engineStartedAt.utf8) else {
            throw UnifiedAnnotationCarrierFailure.staleDocument
        }
        return intent
    }

    /// Native asset journal determines first dispatch versus reconciliation.
    /// Re-enter only with the exact durable original intent. A missing attempted
    /// operation stays unresolved; no new ID/CAS or latest-asset heuristic is used.
    public func attachOrReconcileOriginal(_ intent: UnifiedAnnotationCarrierIntent)
        async throws -> UnifiedImmutableAnnotationCarrier {
        try intent.validate()
        guard intent.document.scope == scope else { throw UnifiedAnnotationCarrierFailure.wrongScope }
        let caps = try await capabilities()
        guard intent.originalEnvelope.bytes.count <= caps.maximumEnvelopeBytes else {
            throw UnifiedAnnotationCarrierFailure.invalidIntent
        }
        try await backend.validateReference(intent.document)
        try requireWitness(await authority.admitAndRetainOriginalIntent(intent), for: intent)
        try Task.checkCancellation()
        let asset: AnyManagedAssetReference
        do { asset = try await backend.attachOriginal(intent) }
        catch { throw UnifiedAnnotationCarrierFailure.unresolvedAttachment(intent.operationID) }
        let carrier = UnifiedImmutableAnnotationCarrier(intent: intent, asset: asset,
                                                        readbackSHA256: intent.envelopeSHA256)
        try carrier.validate()
        let observed = try await backend.readAsset(asset, in: intent.document)
        guard observed == intent.originalEnvelope.bytes else {
            throw UnifiedAnnotationCarrierFailure.incompleteReadback
        }
        do { try requireWitness(await authority.recheckOriginalSourceAndConsent(intent), for: intent) }
        catch { throw UnifiedAnnotationCarrierFailure.sourceAuthorityRejected(carrier) }
        return carrier
    }

    /// Returns the original exact envelope. It neither parses a source identity
    /// nor grants navigation/current-source authority from the stored bytes.
    public func readOriginalEnvelope(_ carrier: UnifiedImmutableAnnotationCarrier) async throws -> UnifiedOpaquePayload {
        try carrier.validate()
        guard carrier.intent.document.scope == scope else { throw UnifiedAnnotationCarrierFailure.wrongScope }
        let bytes = try await backend.readAsset(carrier.asset, in: carrier.intent.document)
        guard bytes == carrier.intent.originalEnvelope.bytes,
              AnyContentDigest.sha256(bytes) == carrier.readbackSHA256 else {
            throw UnifiedAnnotationCarrierFailure.incompleteReadback
        }
        return carrier.intent.originalEnvelope
    }

    private func requireWitness(_ witness: UnifiedAnnotationParserWitness,
                                for intent: UnifiedAnnotationCarrierIntent) throws {
        guard witness.namespace.utf8.elementsEqual(intent.namespace.utf8),
              witness.annotationUUID == intent.annotationUUID,
              witness.envelopeSchemaVersion == intent.originalEnvelope.schemaVersion,
              witness.envelopeSHA256 == intent.envelopeSHA256,
              witness.intentSHA256 == (try intent.intentSHA256()) else {
            throw UnifiedAnnotationCarrierFailure.invalidParserWitness
        }
    }
}

protocol AnnotationCarrierBackend: Sendable {
    var scope: UnifiedDocumentScope { get }
    func capabilities() async throws -> UnifiedDocumentCapabilities
    func read(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot
    func validateReference(_ document: UnifiedDocumentReference) async throws
    func attachOriginal(_ intent: UnifiedAnnotationCarrierIntent) async throws -> AnyManagedAssetReference
    func readAsset(_ asset: AnyManagedAssetReference, in document: UnifiedDocumentReference) async throws -> Data
}

/// The only public production composition, using the original authenticated
/// managed native asset methods and their protected per-account journal.
struct OriginalAnnotationCarrierBackend: AnnotationCarrierBackend {
    let service: AnyManagedWorkspaceService
    let documents: ManagedDocumentsAdapter
    var scope: UnifiedDocumentScope { documents.scope }

    init(service: AnyManagedWorkspaceService, workspaceID: String) throws {
        self.service = service; documents = try .init(service: service, workspaceID: workspaceID)
    }
    func capabilities() async throws -> UnifiedDocumentCapabilities { try await documents.capabilities() }
    func read(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot {
        try await documents.read(document)
    }
    func validateReference(_ document: UnifiedDocumentReference) async throws {
        guard document.scope == scope,
              try await documents.resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedAnnotationCarrierFailure.wrongScope
        }
    }
    func attachOriginal(_ intent: UnifiedAnnotationCarrierIntent) async throws -> AnyManagedAssetReference {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("unified-annotation-carrier-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: directory) }
        let file = directory.appendingPathComponent("original-envelope.json")
        guard FileManager.default.createFile(atPath: file.path, contents: intent.originalEnvelope.bytes,
                                              attributes: [.posixPermissions: 0o600]) else {
            throw UnifiedAnnotationCarrierFailure.invalidIntent
        }
        // Reuse ORIGINAL journal/native reconcile behavior. A fresh SDK snapshot
        // here would replace the old CAS and prevent honest lost-ACK recovery.
        return try await service.attachManagedAsset(objectID: intent.document.nativeObjectID,
            ifVersion: intent.originalNativeVersion, mutationID: intent.operationID,
            fileURL: file, name: intent.assetName, mime: intent.assetMIME, consent: intent.serverReadableConsent)
    }
    func readAsset(_ asset: AnyManagedAssetReference, in document: UnifiedDocumentReference) async throws -> Data {
        try await documents.readAsset(asset, in: document)
    }
}
