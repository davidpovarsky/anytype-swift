import Foundation
import XCTest
@testable import PinkhaAnyEngine
@testable import PinkhaAnyHost
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/// Synthetic typed receipts and a private disposable journal exercise Swift
/// correspondence and recovery only. No native account, signed change, current
/// lease, prepared-rendition service or cloud acceptance is fabricated.
final class NativePreparedRenditionTests: XCTestCase {
    func testOriginalReceiptRequiresCompleteSamePlanOwnerAndExactSourceIdentity() throws {
        let fixture = try RenditionContractFixture()
        let original = try fixture.original()
        let intent = try fixture.intent(original: original)
        XCTAssertEqual(intent.original.fileID, "original-file")
        XCTAssertEqual(intent.original.kind, "inlineFile")
        for (key, value) in [("stage", "file-prepared"), ("outcome", "committed_modified")] {
            var wire = try XCTUnwrap(fixture.originalWire().object)
            wire[key] = .string(value)
            if key == "stage" { wire["outcome"] = .string("prepared") }
            let receipt = try AnyPreparedInlineFileReceipt(.object(wire), intent: fixture.inline)
            XCTAssertThrowsError(try AnyPreparedRenditionOriginal(receipt)) {
                XCTAssertEqual($0 as? AnyPreparedMigrationError, .incompleteCommit)
            }
        }
        let full = try AnyPreparedFileIntent(binding: fixture.binding, sourceKey: "full-original",
            ownerObjectID: "owner", name: "capture.jpg", mime: "image/jpeg", size: 4096,
            contentSHA256: AnyContentDigest.sha256(Data(repeating: 0x41, count: 4096)))
        var fullWire = RenditionContractFixture.base(full.binding, key: full.sourceKey, id: full.intentID,
            sha: full.specSHA256, kind: "file", object: "full-carrier", file: "full-original-file")
        fullWire["ownerObjectId"] = .string(full.ownerObjectID)
        fullWire["contentSHA256"] = .string(full.contentSHA256); fullWire["size"] = .integer(full.size)
        fullWire["rootCid"] = .string("full-root"); fullWire["localFileComplete"] = .bool(true)
        fullWire["networkVerified"] = .bool(false)
        let fullOriginal = try AnyPreparedRenditionOriginal(AnyPreparedFileReceipt(.object(fullWire), intent: full))
        XCTAssertEqual(fullOriginal.kind, "file")
        XCTAssertEqual(fullOriginal.objectID, "full-carrier")
        fullWire["stage"] = .string("file-row-committed"); fullWire["localFileComplete"] = .bool(false)
        let pendingAdoption = try AnyPreparedFileReceipt(.object(fullWire), intent: full)
        XCTAssertThrowsError(try AnyPreparedRenditionOriginal(pendingAdoption)) {
            XCTAssertEqual($0 as? AnyPreparedMigrationError, .incompleteCommit)
        }
        let foreign = try AnyPreparedMigrationPlanBinding(workspace: fixture.binding.workspace,
            storeID: fixture.binding.storeID, planID: fixture.binding.planID,
            planSHA256: String(repeating: "b", count: 64))
        XCTAssertThrowsError(try AnyPreparedRenditionIntent(binding: foreign, sourceKey: "rendition",
            original: original, ownerObjectID: "owner", variant: "large", name: "", mime: "",
            size: 0, contentSHA256: AnyContentDigest.sha256(Data()))) {
            XCTAssertEqual($0 as? AnyPreparedMigrationError, .invalidBinding)
        }
        XCTAssertThrowsError(try fixture.intent(original: original, owner: "foreign-owner")) {
            XCTAssertEqual($0 as? AnyPreparedMigrationError, .invalidBinding)
        }
        XCTAssertThrowsError(try fixture.intent(original: original, sourceKey: original.sourceKey)) {
            XCTAssertEqual($0 as? AnyPreparedMigrationError, .invalidBinding)
        }
    }

    func testCanonicalRenditionSpecRetainsOpaqueTagMimeAndZeroByteDigest() throws {
        let fixture = try RenditionContractFixture()
        let original = try fixture.original()
        let intent = try fixture.intent(original: original, variant: "pinkha-heart-v1-exif")
        let expected: AnyJSON = .object([
            "ownerObjectId": .string("owner"), "original": original.wire,
            "variant": .string("pinkha-heart-v1-exif"), "name": .string("capture.jpg"),
            "mime": .string("image/jpeg"), "size": .integer(0),
            "contentSHA256": .string(AnyContentDigest.sha256(Data()))
        ])
        XCTAssertEqual(intent.specBytes, try AnyDestinationMigrationJournal.encoded(expected))
        XCTAssertEqual(intent.specSHA256, AnyContentDigest.sha256(intent.specBytes))
        XCTAssertEqual(intent.intentID, AnyContentDigest.sha256(AnyPreparedMigrationPlanBinding.material([
            "pinkha-native-prepared-migration-intent/v1", "account", "space", "store",
            String(repeating: "1", count: 64), "rendition", "fileRenditionV1"
        ])))
        let changed = try fixture.intent(original: original, variant: "pinkha-heart-v1-small")
        XCTAssertNotEqual(changed.specSHA256, intent.specSHA256)
        XCTAssertEqual(changed.intentID, intent.intentID,
            "Reusing a source key with changed immutable spec must collide, not allocate another intent")
        for tag in ["", "original", "large\n", String(repeating: "x", count: 129)] {
            XCTAssertThrowsError(try fixture.intent(original: original, variant: tag)) {
                XCTAssertEqual($0 as? AnyPreparedMigrationError, .invalidBinding)
            }
        }
    }

    func testRenditionReceiptBindsCarrierOriginalTagTierAndCompletion() throws {
        let fixture = try RenditionContractFixture()
        for size in [Int64(0), 4095, 4096] {
            let intent = try fixture.intent(original: fixture.original(), size: size)
            let wire = RenditionContractFixture.renditionWire(intent)
            let receipt = try AnyPreparedRenditionReceipt(wire, intent: intent)
            XCTAssertTrue(receipt.isCompleteAndCurrent)
            XCTAssertEqual(receipt.inline, size < 4096)
            XCTAssertEqual(receipt.rootCID != nil, size >= 4096)
            for (key, bad) in [
                ("originalIntentId", AnyJSON.string(String(repeating: "f", count: 64))),
                ("originalFileId", .string("foreign-file")), ("objectId", .string("foreign-carrier")),
                ("variant", .string("foreign-tag")), ("inline", .bool(size >= 4096)),
                ("localFileComplete", .bool(false)), ("networkVerified", .bool(true))
            ] {
                var changed = try XCTUnwrap(wire.object); changed[key] = bad
                XCTAssertThrowsError(try AnyPreparedRenditionReceipt(.object(changed), intent: intent)) {
                    XCTAssertEqual($0 as? AnyPreparedMigrationError, .mismatchedReceipt)
                }
            }
            var prepared = try XCTUnwrap(wire.object)
            prepared["stage"] = .string("rendition-prepared"); prepared["outcome"] = .string("prepared")
            prepared["localFileComplete"] = .bool(false)
            XCTAssertFalse(try AnyPreparedRenditionReceipt(.object(prepared), intent: intent).isCompleteAndCurrent)
            prepared["stage"] = .string("complete")
            XCTAssertThrowsError(try AnyPreparedRenditionReceipt(.object(prepared), intent: intent)) {
                XCTAssertEqual($0 as? AnyPreparedMigrationError, .mismatchedReceipt)
            }
        }
    }

    func testPlanRejectsForwardVariantAncestorForeignOwnerAndDuplicateTag() throws {
        let plan = try RenditionContractFixture.plan()
        XCTAssertEqual(plan.items.map(\.operation.kind), ["object", "inlineFile", "fileRenditionV1"])
        let decoded = try AnyDestinationMigrationPlan.decode(AnyDestinationMigrationJournal.encoded(plan))
        XCTAssertEqual(decoded.canonicalBytes, plan.canonicalBytes)
        func changed(_ operation: AnyDestinationMigrationOperation, extra: Bool = false) throws -> AnyDestinationMigrationPlan {
            var items = plan.items
            let sourceKey = extra ? "other-rendition" : "rendition"
            let row = AnyDestinationMigrationItem(sourceKey: sourceKey, sourceObjectID: "source",
                                                  operation: operation)
            if extra { items.append(row) } else { items[2] = row }
            return try RenditionContractFixture.plan(items: items)
        }
        let owner = AnyDestinationReference.mapped(sourceKey: "object", slot: .objectID, encoding: .rawID)
        func operation(_ original: String, _ owner: AnyDestinationReference) -> AnyDestinationMigrationOperation {
            .rendition(owner: owner, originalSourceKey: original, variant: "large",
                name: "", mime: "", size: 0, contentSHA256: AnyContentDigest.sha256(Data()))
        }
        for original in ["absent", "rendition"] {
            XCTAssertThrowsError(try changed(operation(original, owner))) {
                XCTAssertEqual($0 as? AnyDestinationMigrationError, .invalidPlan("rendition original owner or tag"))
            }
        }
        XCTAssertThrowsError(try changed(operation("original", .native("arbitrary-owner")))) {
            XCTAssertEqual($0 as? AnyDestinationMigrationError, .invalidPlan("mutation owner must be created by this plan"))
        }
        XCTAssertThrowsError(try changed(operation("original", owner), extra: true)) {
            XCTAssertEqual($0 as? AnyDestinationMigrationError, .invalidPlan("rendition original owner or tag"))
        }
        XCTAssertThrowsError(try changed(operation("rendition", owner), extra: true)) {
            XCTAssertEqual($0 as? AnyDestinationMigrationError, .invalidPlan("rendition original owner or tag"))
        }
    }

    func testLostPrepareAcknowledgmentReconcilesWithoutSecondBody() async throws {
        let fixture = try RenditionContractFixture()
        let intent = try fixture.intent(original: fixture.original())
        let transport = RenditionContractTransport(intent: intent, mode: .loseFirstAcknowledgment)
        let native = try fixture.client(transport)
        let fakeURL = URL(fileURLWithPath: "/unopened-synthetic-rendition")
        do {
            _ = try await native.prepare(intent, fileURL: fakeURL, authorize: {})
            XCTFail("Expected retained native preparation with lost acknowledgment")
        } catch {
            XCTAssertEqual(error as? AnyEngineError, .writeUncertain)
        }
        let resumed = try await native.prepare(intent, fileURL: fakeURL, authorize: {})
        XCTAssertTrue(resumed.isCompleteAndCurrent)
        let bodies = await transport.bodyCalls
        XCTAssertEqual(bodies, 1)
        XCTAssertEqual(resumed.fileID, "rendition-file")
    }

    func testAmbiguityAndUnrelated404NeverPermitRenditionBody() async throws {
        let fixture = try RenditionContractFixture()
        let intent = try fixture.intent(original: fixture.original())
        for code in ["pinkha.migration_rendition_ambiguous", "unrelated_missing"] {
            let transport = RenditionContractTransport(intent: intent, mode: .refuse(code))
            let native = try fixture.client(transport)
            do {
                _ = try await native.prepare(intent, fileURL: URL(fileURLWithPath: "/unopened"), authorize: {})
                XCTFail("Expected exact native refusal")
            } catch AnyEngineError.http(let status, let actual) {
                XCTAssertEqual(status, code == "unrelated_missing" ? 404 : 409)
                XCTAssertEqual(actual, code)
            } catch { XCTFail("Unexpected refusal: \(error)") }
            let bodies = await transport.bodyCalls
            XCTAssertEqual(bodies, 0)
        }
    }

    func testJournalResumeAndColdReadRebuildOriginalProvenanceAndRejectTampering() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("rendition-journal-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: root) }
        let payload = root.appendingPathComponent("empty")
        XCTAssertTrue(FileManager.default.createFile(atPath: payload.path, contents: Data(),
            attributes: [.posixPermissions: 0o400]))
        let plan = try RenditionContractFixture.plan()
        let driver = RenditionJournalDriver()
        let first = AnyDestinationMigrationExecutor(journalDirectory: root, driver: driver)
        do {
            _ = try await first.execute(plan: plan, payloads: { _ in payload }, verifySource: { _ in }, authorize: {})
            XCTFail("Expected the rendition's first lost acknowledgment")
        } catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
        let second = AnyDestinationMigrationExecutor(journalDirectory: root, driver: driver)
        let progress = try await second.execute(plan: plan, payloads: { _ in payload },
            verifySource: { _ in }, authorize: {})
        XCTAssertTrue(progress.allItemsReconciled)
        let calls = await driver.prepareCounts
        XCTAssertEqual(calls, ["object": 1, "inlineFile": 1, "fileRenditionV1": 1])
        let beforeCold = await driver.statusCalls
        let saved = try AnyDestinationMigrationExecutor.readCompletedCheckpoint(journalDirectory: root, binding: plan.binding)
        let afterCold = await driver.statusCalls
        XCTAssertEqual(afterCold, beforeCold)
        guard case .rendition(let rendition) = saved.intents[2] else { return XCTFail("Expected typed rendition") }
        XCTAssertEqual(rendition.original.intentID, saved.intents[1].identity.id)
        XCTAssertEqual(rendition.original.fingerprint, saved.mappings[1].fingerprint)
        XCTAssertEqual(rendition.original.fileID, saved.mappings[1].fileID)
        try RenditionContractFixture.changeOriginalFingerprint(root, plan: plan)
        XCTAssertThrowsError(try AnyDestinationMigrationExecutor.readCompletedCheckpoint(
            journalDirectory: root, binding: plan.binding)) {
            XCTAssertEqual($0 as? AnyDestinationMigrationError, .journalCorrupt)
        }
    }

    func testV3LocatorRequiresRenditionDigestAndExcludesLegacyOppositeFields() throws {
        let base: [String: AnyJSON] = [
            "contract": .string(AnyNativeImportedContextReference.renditionVersion),
            "destinationNetworkID": .string("network"), "destinationAccountID": .string("account"),
            "destinationSpaceID": .string("space"), "storeID": .string("store"),
            "planID": .string(String(repeating: "1", count: 64)),
            "planSHA256": .string(String(repeating: "2", count: 64)),
            "checkpointSHA256": .string(String(repeating: "3", count: 64)),
            "sourceAccountID": .string("source-account"), "sourceSpaceID": .string("source-space"),
            "captureManifestSHA256": .string(String(repeating: "4", count: 64)),
            "sourceWitnessSHA256": .string(String(repeating: "5", count: 64)),
            "definitionEvidence": .string("captured-complete"),
            "capturedRenditionSHA256": .string(String(repeating: "6", count: 64)),
            "archiveSourceKey": .string("archive"), "archiveSHA256": .string(String(repeating: "7", count: 64)),
            "archiveBytes": .integer(4096), "supplementalCanonicalDefinitions": .array([])
        ]
        let value = try AnyNativeImportedContextReference.decode(AnyDestinationMigrationJournal.encoded(AnyJSON.object(base)))
        XCTAssertTrue(value.includesCapturedRenditions)
        XCTAssertFalse(value.grantsNativeAuthority)
        XCTAssertEqual(try AnyNativeImportedContextReference.decode(value.encoded()).encoded(), try value.encoded())
        var missing = base; missing.removeValue(forKey: "capturedRenditionSHA256")
        var null = base; null["capturedRenditionSHA256"] = .null
        var recovery = base; recovery["recoveredManifestSHA256"] = .string(String(repeating: "8", count: 64))
        var old = base; old["contract"] = .string(AnyNativeImportedContextReference.capturedVersion)
        for row in [missing, null, recovery, old] {
            XCTAssertThrowsError(try AnyNativeImportedContextReference.decode(
                AnyDestinationMigrationJournal.encoded(AnyJSON.object(row))))
        }
        old.removeValue(forKey: "capturedRenditionSHA256")
        let v2Bytes = try AnyDestinationMigrationJournal.encoded(AnyJSON.object(old))
        let v2 = try AnyNativeImportedContextReference.decode(v2Bytes)
        XCTAssertNil(v2.capturedRenditionSHA256)
        XCTAssertEqual(try v2.encoded(), v2Bytes,
            "Closed v2 bytes omit the new field; this synthetic DTO is not a completed native checkpoint")
    }

    func testBoundRouteHeadersAcknowledgmentAndExplicitZeroByteCopy() throws {
        let run = try AnyNativeAccountRunBinding(accountID: "account", networkID: "network",
            runID: String(repeating: "a", count: 64))
        let prefix = ["v1", "spaces", "space", "pinkha", "migration"]
        let intent = prefix + ["intents", String(repeating: "b", count: 64), "rendition"]
        for (method, path) in [("GET", prefix + ["rendition", "capabilities"]),
                               ("GET", intent), ("PUT", intent + ["prepare"]), ("POST", intent + ["commit"])] {
            XCTAssertNoThrow(try AnyNativeAccountRunBinding.requireRoute(method: method, path: path))
        }
        XCTAssertThrowsError(try AnyNativeAccountRunBinding.requireRoute(method: "PUT",
            path: prefix + ["intents", String(repeating: "b", count: 64), "file", "prepare"]))
        XCTAssertThrowsError(try AnyNativeAccountRunBinding.requireRoute(method: "POST", path: intent))
        let url = try XCTUnwrap(URL(string: "http://127.0.0.1:1/never-dispatched"))
        var request = URLRequest(url: url); run.apply(to: &request)
        XCTAssertEqual(request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id"), "account")
        XCTAssertEqual(request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id"), String(repeating: "a", count: 64))
        var headers = ["X-Any-Binding-Contract": AnyNativeAccountRunBinding.contract,
            "X-Any-Bound-Account-Id": "account", "X-Any-Bound-Run-Id": String(repeating: "a", count: 64)]
        try run.requireResponse(XCTUnwrap(HTTPURLResponse(url: url, statusCode: 200, httpVersion: nil, headerFields: headers)))
        headers["X-Any-Bound-Run-Id"] = String(repeating: "b", count: 64)
        XCTAssertThrowsError(try run.requireResponse(XCTUnwrap(HTTPURLResponse(url: url, statusCode: 200,
            httpVersion: nil, headerFields: headers)))) { XCTAssertEqual($0 as? AnyEngineError, .writeUncertain) }
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("rendition-copy-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: root) }
        let source = root.appendingPathComponent("source")
        XCTAssertTrue(FileManager.default.createFile(atPath: source.path, contents: Data(), attributes: [.posixPermissions: 0o400]))
        let digest = AnyContentDigest.sha256(Data())
        XCTAssertThrowsError(try AnyHTTPClient.copyVerifiedMigrationFile(from: source,
            to: root.appendingPathComponent("old-copy"), size: 0, digest: digest)) {
            XCTAssertEqual($0 as? AnyEngineError, .invalidOperation("prepared file bounds"))
        }
        let output = root.appendingPathComponent("new-copy")
        try AnyHTTPClient.copyVerifiedMigrationFile(from: source, to: output, size: 0, digest: digest, minimumBytes: 0)
        XCTAssertEqual(try Data(contentsOf: output), Data())
    }
}

private struct RenditionContractFixture {
    let binding: AnyPreparedMigrationPlanBinding
    let inline: AnyPreparedInlineFileIntent
    init() throws {
        binding = try .init(workspace: .init(accountID: "account", spaceID: "space"),
            storeID: "store", planID: String(repeating: "1", count: 64), planSHA256: String(repeating: "2", count: 64))
        inline = try .init(binding: binding, sourceKey: "original", ownerObjectID: "owner",
            name: "capture.jpg", mime: "image/jpeg", content: Data())
    }
    func originalWire() -> AnyJSON { Self.inlineWire(inline) }
    func original() throws -> AnyPreparedRenditionOriginal {
        try .init(AnyPreparedInlineFileReceipt(originalWire(), intent: inline))
    }
    func intent(original: AnyPreparedRenditionOriginal, sourceKey: String = "rendition",
                owner: String = "owner", variant: String = "large", size: Int64 = 0) throws -> AnyPreparedRenditionIntent {
        try .init(binding: binding, sourceKey: sourceKey, original: original, ownerObjectID: owner,
            variant: variant, name: "capture.jpg", mime: "image/jpeg", size: size,
            contentSHA256: AnyContentDigest.sha256(Data(repeating: 0x41, count: Int(size))))
    }
    static func base(_ binding: AnyPreparedMigrationPlanBinding, key: String, id: String, sha: String,
                     kind: String, object: String, file: String? = nil) -> [String: AnyJSON] {
        var result: [String: AnyJSON] = [
            "contract": .string(AnyNativePreparedMigration.contract), "intentId": .string(id),
            "storeId": .string(binding.storeID), "accountId": .string(binding.workspace.accountID),
            "spaceId": .string(binding.workspace.spaceID), "planId": .string(binding.planID),
            "planSHA256": .string(binding.planSHA256), "sourceKey": .string(key),
            "kind": .string(kind), "specSHA256": .string(sha),
            "fingerprint": .string(AnyContentDigest.sha256(Data(id.utf8))),
            "stage": .string("complete"), "outcome": .string("committed"),
            "objectId": .string(object), "changeId": .string("change-" + id),
            "recordIds": .array([.string(file ?? object)])
        ]
        if let file { result["fileId"] = .string(file) }
        return result
    }
    static func inlineWire(_ intent: AnyPreparedInlineFileIntent) -> AnyJSON {
        var row = base(intent.binding, key: intent.sourceKey, id: intent.intentID, sha: intent.specSHA256,
            kind: "inlineFile", object: "payload-carrier", file: "original-file")
        row["ownerObjectId"] = .string(intent.ownerObjectID)
        row["contentSHA256"] = .string(intent.contentSHA256); row["size"] = .integer(Int64(intent.size))
        return .object(row)
    }
    static func renditionWire(_ intent: AnyPreparedRenditionIntent) -> AnyJSON {
        var row = base(intent.binding, key: intent.sourceKey, id: intent.intentID, sha: intent.specSHA256,
            kind: AnyPreparedRenditionIntent.kind, object: intent.original.objectID, file: "rendition-file")
        row["renditionContract"] = .string(AnyNativePreparedRenditionMigration.renditionContract)
        row["ownerObjectId"] = .string(intent.ownerObjectID)
        row["originalIntentId"] = .string(intent.original.intentID); row["originalFileId"] = .string(intent.original.fileID)
        row["variant"] = .string(intent.variant); row["contentSHA256"] = .string(intent.contentSHA256)
        row["size"] = .integer(intent.size); row["inline"] = .bool(intent.size < 4096)
        row["localFileComplete"] = .bool(true); row["networkVerified"] = .bool(false)
        if intent.size >= 4096 { row["rootCid"] = .string("rendition-root-cid") }
        return .object(row)
    }
    static func capabilities(_ binding: AnyPreparedMigrationPlanBinding) -> AnyJSON { .object([
        "contract": .string(AnyNativePreparedMigration.contract),
        "renditionContract": .string(AnyNativePreparedRenditionMigration.renditionContract),
        "accountId": .string(binding.workspace.accountID), "spaceId": .string(binding.workspace.spaceID),
        "storeId": .string(binding.storeID), "preparedRendition": .integer(1),
        "maximumBytes": .integer(512 << 20), "maximumInlineBytes": .integer(4095),
        "samePlanOriginalOnly": .bool(true), "observedUniqueTag": .bool(true),
        "networkVerified": .bool(false), "imageType": .integer(0)
    ]) }
    func client(_ transport: RenditionContractTransport) throws -> AnyNativePreparedRenditionMigration {
        .init(capabilities: try .init(Self.capabilities(binding), workspace: binding.workspace),
            request: { method, path, body, authorize in
                try await authorize()
                return try await transport.request(method, path, body)
            }, fileRequest: { _, _, _, _, _, authorize in
                try await authorize()
                return try await transport.body()
            })
    }
    static func plan(items supplied: [AnyDestinationMigrationItem]? = nil) throws -> AnyDestinationMigrationPlan {
        let owner = AnyDestinationReference.mapped(sourceKey: "object", slot: .objectID, encoding: .rawID)
        let items: [AnyDestinationMigrationItem] = supplied ?? [
            .init(sourceKey: "object", sourceObjectID: "source", operation: .object(
                type: .native("existing-type"), collections: [], initialProperties: .literal(.object([:])))),
            .init(sourceKey: "original", sourceObjectID: "source", operation: .file(
                owner: owner, name: "", mime: "", size: 0, contentSHA256: AnyContentDigest.sha256(Data()))),
            .init(sourceKey: "rendition", sourceObjectID: "source", operation: .rendition(
                owner: owner, originalSourceKey: "original", variant: "large",
                name: "", mime: "", size: 0, contentSHA256: AnyContentDigest.sha256(Data())))
        ]
        return try .init(source: .init(accountID: "source-account", spaceID: "source-space",
            witnessSHA256: String(repeating: "3", count: 64), captureManifestSHA256: String(repeating: "4", count: 64),
            semanticPlanSHA256: String(repeating: "5", count: 64), sourceObjectIDs: ["source"]),
            workspace: .init(accountID: "account", spaceID: "space"), storeID: "store",
            planID: String(repeating: "1", count: 64),
            coverage: [.init(sourceObjectID: "source", disposition: .mapped(itemSourceKeys: items.map(\.sourceKey)))], items: items)
    }
    static func changeOriginalFingerprint(_ root: URL, plan: AnyDestinationMigrationPlan) throws {
        let journal = try AnyDestinationMigrationJournal(parent: root, plan: plan)
        var entry = try XCTUnwrap(journal.load(index: 1))
        for index in entry.receipts.indices {
            var fields = try XCTUnwrap(entry.receipts[index].object)
            fields["fingerprint"] = .string(String(repeating: "f", count: 64))
            entry.receipts[index] = .object(fields)
        }
        try journal.save(entry)
    }
}

private actor RenditionContractTransport {
    enum Mode: Sendable { case loseFirstAcknowledgment, refuse(String) }
    let intent: AnyPreparedRenditionIntent
    let mode: Mode
    var bodyCalls = 0
    var prepared = false
    init(intent: AnyPreparedRenditionIntent, mode: Mode) { self.intent = intent; self.mode = mode }
    func request(_ method: String, _ path: [String], _ body: AnyJSON?) throws -> AnyJSON {
        if path.last == "capabilities" { return RenditionContractFixture.capabilities(intent.binding) }
        guard method == "GET", body == nil else { throw AnyEngineError.invalidOperation("fixture dispatch") }
        switch mode {
        case .refuse(let code): throw AnyEngineError.http(status: code == "unrelated_missing" ? 404 : 409, code: code)
        case .loseFirstAcknowledgment:
            guard prepared else { throw AnyEngineError.http(status: 404, code: "pinkha.migration_not_found") }
            return RenditionContractFixture.renditionWire(intent)
        }
    }
    func body() throws -> AnyJSON {
        bodyCalls += 1; prepared = true
        throw AnyEngineError.writeUncertain
    }
}

private actor RenditionJournalDriver: AnyDestinationNativeDriving {
    var rows: [String: AnyJSON] = [:]
    var prepareCounts: [String: Int] = [:]
    var statusCalls = 0
    func status(_ intent: AnyDestinationNativeIntent, authorize: @escaping AnyDestinationAuthorization) async throws -> AnyJSON {
        try await authorize(); statusCalls += 1
        guard let row = rows[intent.identity.id] else {
            throw AnyEngineError.http(status: 404, code: "pinkha.migration_not_found")
        }
        try intent.validateReceipt(row); return row
    }
    func prepare(_ intent: AnyDestinationNativeIntent, payload: URL?,
                 authorize: @escaping AnyDestinationAuthorization) async throws -> AnyJSON {
        try await authorize()
        let kind: String, row: AnyJSON
        switch intent {
        case .object(let value):
            kind = "object"
            row = .object(RenditionContractFixture.base(value.binding, key: value.sourceKey,
                id: value.intentID, sha: value.specSHA256, kind: "object", object: "owner"))
        case .inlineFile(let value):
            kind = "inlineFile"; row = RenditionContractFixture.inlineWire(value)
        case .rendition(let value):
            guard payload != nil else { throw AnyDestinationMigrationError.payloadMismatch(value.sourceKey) }
            kind = AnyPreparedRenditionIntent.kind; row = RenditionContractFixture.renditionWire(value)
        default: throw AnyEngineError.invalidOperation("unexpected fixture intent")
        }
        try intent.validateReceipt(row)
        prepareCounts[kind, default: 0] += 1; rows[intent.identity.id] = row
        if kind == AnyPreparedRenditionIntent.kind { throw AnyEngineError.writeUncertain }
        return row
    }
    func commit(_ intent: AnyDestinationNativeIntent, receipt: AnyJSON,
                authorize: @escaping AnyDestinationAuthorization) async throws -> AnyJSON {
        throw AnyEngineError.invalidOperation("fixture receipt was already complete")
    }
    func applySequence(objectID: String, authorize: @escaping AnyDestinationAuthorization) async throws -> Int64 {
        throw AnyEngineError.invalidOperation("unexpected fixture sequence")
    }
}
