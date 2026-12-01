import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK
@testable import UnifiedDocumentsProvenance

@MainActor
final class AnnotationEnvelopeCarrierTests: XCTestCase {
    private func fixture() throws -> (UnifiedAnnotationEnvelopeCarrier, CarrierBackendFixture, OriginalAuthorityFixture) {
        let backend = try CarrierBackendFixture()
        let authority = OriginalAuthorityFixture()
        return (try .init(backend: backend, authority: authority), backend, authority)
    }
    private func intent(_ bridge: UnifiedAnnotationEnvelopeCarrier, _ backend: CarrierBackendFixture,
                        consent: Bool = true) async throws -> UnifiedAnnotationCarrierIntent {
        let original = Data(#"{"schemaVersion":1,"namespace":"otzaria.annotation","annotationUUID":"06C6516A-0EDC-423C-9073-CB5AC9D55EFE","originatingApp":"otzaria","source":{"state":"present","snapshotSHA256":"0000000000000000000000000000000000000000000000000000000000000000","fields":{"bkId":{"type":"integer","value":"7"},"contentId":{"type":"integer","value":"9"}}},"richBody":null,"textPreview":"","deletionState":"active","unknown":9007199254740993,"quote":"בְּרֵאשִׁית e\u0301"}"#.utf8)
        return try await bridge.prepareAttachment(to: backend.original, namespace: "otzaria.annotation",
            annotationUUID: UUID(uuidString: "06C6516A-0EDC-423C-9073-CB5AC9D55EFE")!,
            originalEnvelope: .init(contractIdentifier: "otzaria-original-envelope", schemaVersion: 1, bytes: original),
            operationID: UUID(), serverReadableConsent: consent)
    }

    func testExactOriginalEnvelopeSurvivesNativeCarrierWithoutSourceAuthority() async throws {
        let (bridge, backend, _) = try fixture()
        let frozen = try await intent(bridge, backend)
        let carrier = try await bridge.attachOrReconcileOriginal(frozen)
        let decoded = try JSONDecoder().decode(UnifiedImmutableAnnotationCarrier.self,
                                               from: JSONEncoder().encode(carrier))
        let read = try await bridge.readOriginalEnvelope(decoded)
        XCTAssertEqual(read.bytes, frozen.originalEnvelope.bytes)
        XCTAssertEqual(decoded.intent.namespace, frozen.namespace)
        XCTAssertEqual(decoded.intent.annotationUUID, frozen.annotationUUID)
        XCTAssertEqual(decoded.intent.document, frozen.document)
        XCTAssertEqual(decoded.authorityState, .unselectedImmutableCarrier)
        let caps = try await bridge.capabilities()
        XCTAssertTrue(caps.canStoreImmutableCarrier)
        XCTAssertFalse(caps.canSelectCurrentSource)
        XCTAssertFalse(caps.canNavigateSource)
        XCTAssertFalse(caps.canInferCanonicalReference)
    }

    func testMismatchedOriginalParserWitnessRefusesBeforeNativeDispatch() async throws {
        let (bridge, backend, authority) = try fixture()
        let frozen = try await intent(bridge, backend)
        await authority.configure(wrongWitness: true)
        do { _ = try await bridge.attachOrReconcileOriginal(frozen); XCTFail("accepted another parser witness") }
        catch UnifiedAnnotationCarrierFailure.invalidParserWitness {}
        let stats = await backend.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.requests.isEmpty)
    }

    func testLostAssetACKReconcilesTheExactIntentWithoutCurrentCASOrNewIdentity() async throws {
        let (bridge, backend, _) = try fixture()
        let frozen = try await intent(bridge, backend)
        let persisted = try frozen.canonicalIntentBytes()
        await backend.configure(loseFirstACK: true)
        do { _ = try await bridge.attachOrReconcileOriginal(frozen); XCTFail("lost native ACK became success") }
        catch UnifiedAnnotationCarrierFailure.unresolvedAttachment(let id) { XCTAssertEqual(id, frozen.operationID) }
        await backend.changeCurrentVersion("later-native-version")
        let reopened = try JSONDecoder().decode(UnifiedAnnotationCarrierIntent.self, from: persisted)
        let carrier = try await bridge.attachOrReconcileOriginal(reopened)
        XCTAssertEqual(carrier.intent.operationID, frozen.operationID)
        XCTAssertEqual(carrier.intent.originalNativeVersion, "original-native-version")
        let stats = await backend.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.requests, [persisted, persisted])
    }

    func testPostReadbackRevocationRetainsUnselectedCarrierForOriginalLedgerReview() async throws {
        let (bridge, backend, authority) = try fixture()
        let frozen = try await intent(bridge, backend)
        await authority.configure(revokeAfterReadback: true)
        do { _ = try await bridge.attachOrReconcileOriginal(frozen); XCTFail("revoked source became current") }
        catch UnifiedAnnotationCarrierFailure.sourceAuthorityRejected(let carrier) {
            XCTAssertEqual(carrier.authorityState, .unselectedImmutableCarrier)
            let bytes = try await bridge.readOriginalEnvelope(carrier)
            XCTAssertEqual(bytes.bytes, frozen.originalEnvelope.bytes)
        }
        let stats = await backend.stats()
        XCTAssertEqual(stats.writes, 1)
    }

    func testForeignScopeMissingConsentAndMissingNativeCapabilityCannotDispatch() async throws {
        let (bridge, backend, _) = try fixture()
        do { _ = try await intent(bridge, backend, consent: false); XCTFail("missing plaintext consent accepted") }
        catch UnifiedAnnotationCarrierFailure.consentRequired {}
        let frozen = try await intent(bridge, backend)
        var encoded = try XCTUnwrap(JSONSerialization.jsonObject(with: frozen.canonicalIntentBytes()) as? [String: Any])
        var document = try XCTUnwrap(encoded["document"] as? [String: Any])
        var scope = try XCTUnwrap(document["scope"] as? [String: Any])
        scope["accountID"] = "foreign"; document["scope"] = scope; encoded["document"] = document
        let foreign = try JSONDecoder().decode(UnifiedAnnotationCarrierIntent.self,
                                              from: JSONSerialization.data(withJSONObject: encoded))
        do { _ = try await bridge.attachOrReconcileOriginal(foreign); XCTFail("foreign account accepted") }
        catch UnifiedAnnotationCarrierFailure.wrongScope {}
        await backend.configure(supported: false)
        do { _ = try await bridge.attachOrReconcileOriginal(frozen); XCTFail("unadvertised native assets accepted") }
        catch UnifiedAnnotationCarrierFailure.unsupportedRuntime {}
        let stats = await backend.stats()
        XCTAssertEqual(stats.writes, 0)
    }

    func testMismatchedReadbackCannotMintSuccessfulCarrier() async throws {
        let (bridge, backend, authority) = try fixture()
        let frozen = try await intent(bridge, backend)
        await backend.configure(corruptReadback: true)
        do { _ = try await bridge.attachOrReconcileOriginal(frozen); XCTFail("changed bytes accepted") }
        catch UnifiedAnnotationCarrierFailure.incompleteReadback {}
        let checks = await authority.counts()
        XCTAssertEqual(checks.admissions, 1)
        XCTAssertEqual(checks.rechecks, 0)
    }
}

/// Component fixture only. Production always uses the original managed service
/// and protected asset journal; genuine native evidence is recorded separately.
private actor CarrierBackendFixture: AnnotationCarrierBackend {
    nonisolated let scope: UnifiedDocumentScope
    nonisolated let original: UnifiedDocumentSnapshot
    private var currentVersion = "original-native-version"
    private var supported = true, loseFirstACK = false, corruptReadback = false
    private var writes = 0
    private var requests: [Data] = []
    private var stored: [UUID: (Data, AnyManagedAssetReference, Data)] = [:]

    init() throws {
        let nativeScope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        scope = nativeScope
        let reference = try UnifiedDocumentReference(scope: nativeScope, logicalID: UUID(), nativeObjectID: "object")
        let query: AnyJSON = .object(["records": .array([.object([
            "id": .string("p"), "type": .string("paragraph"), "text": .string("body"),
            "nav": .object(["parentId": .string(""), "pos": .string("a")]),
            "_ver": .object(["*": .string("original-native-block")])
        ])]), "total": .integer(1), "hasNext": .bool(false)])
        let row: AnyJSON = .object(["id": .string("object"), "spaceId": .string("space"),
                                   "any": .object(["type": .string("page"), "name": .string("Title")])])
        original = .init(reference: reference, nativeVersion: "original-native-version", engineStartedAt: "run",
            ownerGeneration: UUID(), native: try .init(spaceID: "space", objectID: "object", title: "Title", response: query),
            nativeObject: row, markdown: "body", responses: .init(identity: Data(), object: Data(), blockQuery: Data(), markdown: Data()))
    }
    func configure(supported: Bool? = nil, loseFirstACK: Bool? = nil, corruptReadback: Bool? = nil) {
        if let supported { self.supported = supported }
        if let loseFirstACK { self.loseFirstACK = loseFirstACK }
        if let corruptReadback { self.corruptReadback = corruptReadback }
    }
    func changeCurrentVersion(_ value: String) { currentVersion = value }
    func stats() -> (writes: Int, requests: [Data]) { (writes, requests) }
    func capabilities() async throws -> UnifiedDocumentCapabilities {
        .init(operations: supported ? [.resolve, .attachAsset, .readAsset] : [],
              editableTextBlockKinds: [], maximumAssetBytes: AnyManagedAssetSource.maximumBytes,
              contentIsServerReadable: true, preservedFormats: [])
    }
    func read(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot {
        try await validateReference(document)
        return .init(reference: original.reference, nativeVersion: currentVersion,
            engineStartedAt: original.engineStartedAt, ownerGeneration: original.ownerGeneration,
            native: original.native, nativeObject: original.nativeObject, markdown: original.markdown,
            responses: original.responses)
    }
    func validateReference(_ document: UnifiedDocumentReference) async throws {
        guard document == original.reference else { throw UnifiedAnnotationCarrierFailure.wrongScope }
    }
    func attachOriginal(_ intent: UnifiedAnnotationCarrierIntent) async throws -> AnyManagedAssetReference {
        let frozen = try intent.canonicalIntentBytes()
        requests.append(frozen)
        if let existing = stored[intent.operationID] {
            guard existing.0 == frozen else { throw AnyEngineError.writeUncertain }
            return existing.1
        }
        guard intent.originalNativeVersion == currentVersion else { throw AnyEngineError.writeUncertain }
        let asset = try AnyManagedAssetReference(fileID: AnyContentDigest.sha256(Data(intent.operationID.uuidString.utf8)),
            objectID: intent.document.nativeObjectID, name: intent.assetName, mime: intent.assetMIME,
            size: Int64(intent.originalEnvelope.bytes.count), sha256: intent.envelopeSHA256)
        writes += 1
        stored[intent.operationID] = (frozen, asset, intent.originalEnvelope.bytes)
        if loseFirstACK { loseFirstACK = false; throw AnyEngineError.writeUncertain }
        return asset
    }
    func readAsset(_ asset: AnyManagedAssetReference, in document: UnifiedDocumentReference) async throws -> Data {
        try await validateReference(document)
        guard let value = stored.values.first(where: { $0.1 == asset }) else { throw AnyEngineError.writeUncertain }
        return corruptReadback ? Data("changed".utf8) : value.2
    }
}

/// Models the mandatory callback contract, not Otzaria parser/ledger admission.
/// PRO03 must qualify its actual production callback using original app types.
private actor OriginalAuthorityFixture: UnifiedAnnotationCarrierAuthority {
    private var wrongWitness = false, revokeAfterReadback = false
    private var admissions = 0, rechecks = 0
    private var retained: [UUID: Data] = [:]
    func configure(wrongWitness: Bool? = nil, revokeAfterReadback: Bool? = nil) {
        if let wrongWitness { self.wrongWitness = wrongWitness }
        if let revokeAfterReadback { self.revokeAfterReadback = revokeAfterReadback }
    }
    func counts() -> (admissions: Int, rechecks: Int) { (admissions, rechecks) }
    func admitAndRetainOriginalIntent(_ intent: UnifiedAnnotationCarrierIntent) async throws -> UnifiedAnnotationParserWitness {
        admissions += 1
        let bytes = try intent.canonicalIntentBytes()
        if let existing = retained[intent.operationID], existing != bytes { throw UnifiedAnnotationCarrierFailure.invalidIntent }
        retained[intent.operationID] = bytes
        return try witness(intent)
    }
    func recheckOriginalSourceAndConsent(_ intent: UnifiedAnnotationCarrierIntent) async throws -> UnifiedAnnotationParserWitness {
        rechecks += 1
        guard !revokeAfterReadback else { throw UnifiedAnnotationCarrierFailure.consentRequired }
        return try witness(intent)
    }
    private func witness(_ intent: UnifiedAnnotationCarrierIntent) throws -> UnifiedAnnotationParserWitness {
        try .init(namespace: intent.namespace, annotationUUID: intent.annotationUUID,
            envelopeSchemaVersion: intent.originalEnvelope.schemaVersion,
            envelopeSHA256: wrongWitness ? String(repeating: "0", count: 64) : intent.envelopeSHA256,
            intentSHA256: intent.intentSHA256())
    }
}
