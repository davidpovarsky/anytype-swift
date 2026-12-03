import Foundation
import XCTest
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@testable import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Focused client/retention DATA tests. The injected HTTP responses below are
/// explicitly synthetic; they never claim a native signature or runtime pass.
@MainActor
final class AnyStructuralManagedAssetsTests: XCTestCase {
    func testIndependentCapabilitiesClosedVariantsAndSignedWitnessScope() throws {
        var fields = AssetTestData.capabilities
        fields["runtimeQualified"] = .bool(false); fields["keyboardActivated"] = .bool(false)
        fields["structuralManagedAssetRuntimeQualified"] = .bool(false)
        fields["structuralManagedAssetActivated"] = .bool(false)
        fields["structuralManagedAssetAppendServiceAvailable"] = .bool(false)
        try AnyStructuralManagedAssetReadCapabilities(.object(fields)).requireService()
        XCTAssertFalse(try AnyStructuralManagedAssetAppendCapabilities(.object(fields)).mutationQualified)
        XCTAssertTrue(try AnyStructuralManagedAssetReferenceCapabilities(.object(fields)).serviceAvailable)
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceCapabilities(.object(fields)).requireMutation())
        fields.removeValue(forKey: "structuralManagedAssetAppendContract")
        try AnyStructuralManagedAssetReadCapabilities(.object(fields)).requireService()
        XCTAssertThrowsError(try AnyStructuralManagedAssetAppendCapabilities(.object(fields)))
        fields.removeValue(forKey: "structuralManagedAssetReferenceReadContract")
        XCTAssertThrowsError(try AnyStructuralManagedAssetReadCapabilities(.object(fields)))

        let capture = try AssetTestData.capture(Data("original".utf8))
        let proposal = try AssetTestData.proposal(capture)
        let result = try AssetTestData.appendResult(proposal, observed: false)
        let witness = try AnyStructuralManagedAssetRecord(XCTUnwrap(result["Record"]?["AssetRecord"]))
        let operation = try AnyStructuralManagedAssetReferenceOperation.insert(witness, presentation: .file,
            relativeTo: "native-target", placement: .after)
        XCTAssertEqual(operation.original["Move"], .null)
        XCTAssertEqual(operation.original["Remove"], .null)
        var missing = try XCTUnwrap(operation.original.object); missing.removeValue(forKey: "Remove")
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceOperation(validating: .object(missing)))
        var mixed = try XCTUnwrap(operation.original.object)
        mixed["Remove"] = .object(["BlockID": .string("native-target")])
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceOperation(validating: .object(mixed)))
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceOperation.insert(witness, presentation: .image,
            relativeTo: "native-target", placement: .after))
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
        XCTAssertThrowsError(try AnyStructuralManagedAssetContract.requireScope(witness.original, workspace: workspace, objectID: "foreign"))
        var changed = try XCTUnwrap(result.object); changed["EditorReferenceCreated"] = .bool(true)
        XCTAssertThrowsError(try AnyStructuralManagedAssetContract.appendResult(.object(changed), input: XCTUnwrap(proposal["Input"]),
            capture: capture.request, workspace: workspace, objectID: AssetTestData.object))
        let referenceCapture = try AnyStructuralManagedAssetReferenceCapture(validating: .object([
            "Contract": .string(AnyStructuralManagedAssetContract.reference), "ObjectID": .string(AssetTestData.object),
            "EpochCID": .string("epoch"), "OperationID": .string(AssetTestData.operation),
            "ExpectedProjectionSHA256": .string(String(repeating: "b", count: 64)),
            "ExpectedNativeParents": .array([.string("parent")]),
            "Operation": try AnyStructuralManagedAssetReferenceOperation.remove(blockID: "native-leaf").original]))
        let referenceProposal = try AssetTestData.referenceProposal(referenceCapture)
        var referenceResult = try XCTUnwrap(AssetTestData.referenceResult(referenceProposal, observed: false).object)
        var referenceRecord = try XCTUnwrap(referenceResult["Record"]?.object)
        referenceRecord["NativeRecordIDs"] = .array([.string("different-root")])
        referenceResult["Record"] = .object(referenceRecord)
        XCTAssertThrowsError(try AnyStructuralManagedAssetContract.referenceRecord(.object(referenceResult),
            input: XCTUnwrap(referenceProposal["Input"])))
    }

    func testReferenceReadRequiresExactWindowBijectionAndPreservesUnsupportedBytes() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-rich-read", withExtension: "json"))
        let existing = try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url))
        let window = try XCTUnwrap(existing["Window"]), editor = try XCTUnwrap(window["Editor"])
        let blocks = try XCTUnwrap(editor["Blocks"]?.array)
        let workspace = try AnyTorahWorkspace(accountID: "asset-read-decoder", spaceID: editor.requireString("SpaceID"))
        let objectID = try editor.requireString("ObjectID")
        let rows: [AnyJSON] = try blocks.map { block in
            .object(["BlockID": .string(try block.requireString("ID")), "Type": .string(try block.requireString("Type")),
                     "ContentSHA256": .string(try block.requireString("ContentSHA256")), "Supported": .bool(false), "Reference": .null])
        }
        func body(_ rows: AnyJSON) -> AnyJSON { .object(["Contract": .string(AnyStructuralManagedAssetContract.read), "Window": window, "References": rows]) }
        let read = try AnyStructuralManagedAssetReferenceRead(body(.array(rows)), workspace: workspace, objectID: objectID)
        XCTAssertEqual(read.references.count, blocks.count)
        for (row, block) in zip(read.references, read.window.editor.blocks) {
            XCTAssertFalse(row.supported); XCTAssertNil(row.reference)
            XCTAssertEqual(row.contentSHA256, AnyContentDigest.sha256(block.canonicalContent))
            XCTAssertFalse(block.canonicalContent.isEmpty)
        }
        XCTAssertTrue(try AnyStructuralContract.same(read.window.editor.original, editor))
        let wrongRows: [AnyJSON] = [.null, .array([]), .array(rows + rows), .array(Array(rows.reversed()))]
        for wrong in wrongRows {
            XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceRead(body(wrong), workspace: workspace, objectID: objectID))
        }
        var bad = try XCTUnwrap(rows[0].object); bad["ContentSHA256"] = .string(String(repeating: "0", count: 64))
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceRead(body(.array([.object(bad)] + Array(rows.dropFirst()))),
            workspace: workspace, objectID: objectID))
        bad = try XCTUnwrap(rows[0].object); bad["Supported"] = .bool(true)
        XCTAssertThrowsError(try AnyStructuralManagedAssetReferenceRead(body(.array([.object(bad)] + Array(rows.dropFirst()))),
            workspace: workspace, objectID: objectID))
    }

    func testNineExactRoutesAndOriginalRawPrepareAccountRunAcknowledgement() async throws {
        let prefix = ["v1", "pinkha", "bound", "spaces", AssetTestData.space, "objects", AssetTestData.object, "structural", "complete-rich", "assets"]
        for suffix in [["capture"], ["prepare"], ["commit"], ["status"], ["reference", "capture"],
                       ["reference", "prepare"], ["reference", "commit"], ["reference", "status"], ["reference", "read"]] {
            XCTAssertTrue(AnyNativeAccountRunBinding.isStructuralManagedAssetRoute(method: "POST", path: prefix + suffix))
            try AnyNativeAccountRunBinding.requireRoute(method: "POST", path: prefix + suffix)
            for method in ["GET", "PUT", "DELETE", "PATCH", "post"] {
                XCTAssertFalse(AnyNativeAccountRunBinding.isStructuralManagedAssetRoute(method: method, path: prefix + suffix))
            }
        }
        for suffix in [[], ["read"], ["prepare", "extra"], ["reference"], ["reference", "unknown"], ["attach"]] {
            XCTAssertFalse(AnyNativeAccountRunBinding.isStructuralManagedAssetRoute(method: "POST", path: prefix + suffix))
        }
        let bytes = Data([0, 1, 255, 42]), capture = try AssetTestData.capture(bytes)
        let proposal = try AssetTestData.proposal(capture), input = try XCTUnwrap(proposal["Input"])
        let mock = AssetHTTPFixture(proposal: proposal, bytes: bytes)
        let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); AssetProtocol.remove(mock.port) }
        let binding = try AnyNativeAccountRunBinding(accountID: AssetTestData.account, networkID: "network", runID: AssetTestData.run)
        _ = try await client.prepareStructuralManagedAssetJSON(path: prefix + ["prepare"], input: input, bytes: bytes,
            binding: binding, authorize: {})
        XCTAssertEqual(mock.snapshot().bodies, [bytes])
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(mock.snapshot().inputs.first), input))
        let header = try AnyHTTPClient.structuralManagedAssetInputHeader(input)
        let decoded = try XCTUnwrap(Data(base64Encoded: header))
        XCTAssertEqual(decoded.base64EncodedString(), header)
        XCTAssertTrue(try AnyStructuralContract.same(JSONDecoder().decode(AnyJSON.self, from: decoded), input))
        mock.setWrongRun(true)
        do {
            _ = try await client.prepareStructuralManagedAssetJSON(path: prefix + ["prepare"], input: input, bytes: bytes,
                binding: binding, authorize: {})
            XCTFail("A different engine ACK must remain uncertain")
        } catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
    }

    #if canImport(Darwin)
    func testReadOnlyWorkspaceEntryUsesOriginalOwnerWithAllMutationFlagsFalse() async throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-rich-read", withExtension: "json"))
        let existing = try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url))
        let window = try XCTUnwrap(existing["Window"]), editor = try XCTUnwrap(window["Editor"])
        let objectID = try editor.requireString("ObjectID"), epoch = try editor.requireString("EpochCID")
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: editor.requireString("SpaceID"))
        let rows: [AnyJSON] = try XCTUnwrap(editor["Blocks"]?.array).map { block in
            .object(["BlockID": .string(try block.requireString("ID")), "Type": .string(try block.requireString("Type")),
                "ContentSHA256": .string(try block.requireString("ContentSHA256")), "Supported": .bool(false), "Reference": .null])
        }
        let body: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.read),
                                    "Window": window, "References": .array(rows)])
        let mock = AssetHTTPFixture(proposal: .null, bytes: Data(), referenceRead: body)
        let (client, http) = try mock.client(managed: true)
        defer { http.invalidateAndCancel(); AssetProtocol.remove(mock.port) }
        let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        // Attach the real workspace service to ONE original application owner.
        // Its existing creation dependencies are supplied, never invoked.
        let owner = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace, parent: parent)
        let objects = try AnyNativeObjectCreator(client: client, workspace: workspace, journal: journal)
        let blocks = try AnyNativeBlockCreator(client: client, workspace: workspace, journal: journal, allowedTypeIDs: ["page"])
        let service = try await AnyManagedWorkspaceService.attach(client: client, session: owner,
            journal: journal, objects: objects, blocks: blocks, expectedNetworkID: "network")
        XCTAssertTrue(service.documents.owner === owner)
        XCTAssertEqual(service.scope.generation, owner.generation)
        let capability = try await service.structuralAssetReadCapabilities(objectID: objectID, authorize: {})
        for flag in ["runtimeQualified", "keyboardActivated", "structuralManagedAssetRuntimeQualified",
                     "structuralManagedAssetActivated", "structuralManagedAssetAppendServiceAvailable"] {
            XCTAssertEqual(capability.original[flag], .bool(false))
        }
        let before = mock.readSnapshot()
        let read = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: epoch, authorize: {})
        XCTAssertTrue(try AnyStructuralContract.same(read.window.editor.original, editor))
        XCTAssertEqual(read.window.editor.epochCID, epoch)
        XCTAssertEqual(read.references.count, rows.count)
        XCTAssertTrue(read.references.allSatisfy { !$0.supported && $0.reference == nil })
        XCTAssertEqual(mock.readSnapshot().classifications - before.classifications, 2,
            "Managed-object/current-read admission is checked before and after the POST")
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(mock.readSnapshot().inputs.first), .object([
            "Contract": .string(AnyStructuralManagedAssetContract.read), "ObjectID": .string(objectID), "EpochCID": .string(epoch)])))
        XCTAssertEqual(mock.snapshot().phases, ["read"])
        XCTAssertFalse(FileManager.default.fileExists(atPath: parent.appendingPathComponent("AnyStructuralEditingV1").path))

        do {
            _ = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: "different-epoch", authorize: {})
            XCTFail("A valid window for a different epoch cannot be delivered")
        } catch {}
        mock.setReadServiceAvailable(false)
        let unavailableReads = mock.readSnapshot().inputs.count
        do {
            _ = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: epoch, authorize: {})
            XCTFail("A missing read service cannot dispatch the POST")
        } catch {}
        XCTAssertEqual(mock.readSnapshot().inputs.count, unavailableReads)
        mock.setReadServiceAvailable(true)
        mock.setManagedReadPermission(true, revokeAfterRead: true)
        do {
            _ = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: epoch, authorize: {})
            XCTFail("Current native read permission was revoked before delivery")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .createdObjectIncomplete(objectID)) }
        mock.setManagedReadPermission(true, revokeAfterRead: false)
        mock.setWrongRun(true)
        let previousReads = mock.readSnapshot().inputs.count
        do {
            _ = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: epoch, authorize: {})
            XCTFail("A different bound native run cannot deliver data")
        } catch {}
        XCTAssertEqual(mock.readSnapshot().inputs.count, previousReads)
        mock.setWrongRun(false)
        await owner.revokeAndDrain()
        do {
            _ = try await service.readStructuralAssetReferences(objectID: objectID, epochCID: epoch, authorize: {})
            XCTFail("The original revoked owner cannot be replaced by the read entry")
        } catch { XCTAssertEqual(error as? AnyHostError, .sessionClosed) }
        XCTAssertEqual(mock.readSnapshot().inputs.count, previousReads)
        XCTAssertTrue(mock.snapshot().phases.allSatisfy { $0 == "read" })
    }

    func testNeverDeliveredAndLostPrepareACKRequireExplicitImmutableColdResume() async throws {
        for loseBeforeNativeReservation in [true, false] {
            let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
            let sourceURL = parent.appendingPathComponent("selected.pdf")
            let bytes = Data("same original selection \u{0} e\u{301}".utf8)
            try bytes.write(to: sourceURL)
            let source = try await AnyManagedAssetSource.read(fileURL: sourceURL)
            let capture = try AssetTestData.capture(bytes), proposal = try AssetTestData.proposal(capture)
            let mock = AssetHTTPFixture(proposal: proposal, bytes: bytes)
            mock.dropFirstPrepare(beforeNativeReservation: loseBeforeNativeReservation)
            let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); AssetProtocol.remove(mock.port) }
            let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
            let session = AnyApplicationSession(workspace: workspace, engineStartedAt: "test-run", verifyRun: { "test-run" })
            var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
            var store: AnyStructuralDocumentStore? = try await .connect(client: client, session: session, objectID: AssetTestData.object,
                networkID: "network", journal: journal!, authorize: {})
            _ = try await store!.retainAssetAppend(capture: capture, source: source)
            XCTAssertEqual(mock.snapshot().phases, [])
            try Data("changed later path".utf8).write(to: sourceURL)
            XCTAssertEqual(source.copyContents(), bytes)
            do { _ = try await store!.resumeAssetPrepare(operationID: capture.operationID); XCTFail("Dropped prepare ACK") }
            catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
            XCTAssertEqual(mock.snapshot().phases, ["capture", "status", "prepare"])
            let retained = try journal!.entry(capture.operationID)
            XCTAssertEqual(retained.state, "pending")
            XCTAssertEqual(try AnyStructuralManagedAssetContract.retainedContent(retained), bytes)
            XCTAssertEqual(retained.observations.count, 1, "Only the actual pre-prepare native error was received")
            XCTAssertNotNil(retained.assetRetention)
            await store!.revokeAndDrain(); store = nil; journal = nil
            journal = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
            store = try await .connect(client: client, session: session, objectID: AssetTestData.object,
                networkID: "network", journal: journal!, authorize: {})
            let status = try await store!.assetAppendStatus(operationID: capture.operationID)
            XCTAssertFalse(status.nativeRecordObserved)
            XCTAssertEqual(mock.snapshot().prepareCalls, 1, "Status cannot become an automatic prepare")
            if loseBeforeNativeReservation { XCTAssertEqual(status.state, "outcome-pending"); XCTAssertNotNil(status.nativeFailure) }
            else { XCTAssertEqual(status.state, "prepared") }
            let prepared = try await store!.resumeAssetPrepare(operationID: capture.operationID)
            XCTAssertEqual(prepared.state, "prepared"); XCTAssertFalse(prepared.nativeRecordObserved)
            let after = mock.snapshot()
            XCTAssertEqual(after.prepareCalls, 2); XCTAssertEqual(after.nativeReservations, 1)
            XCTAssertEqual(after.bodies, [bytes, bytes]); XCTAssertEqual(after.inputs.count, 2)
            XCTAssertTrue(try AnyStructuralContract.same(after.inputs[0], after.inputs[1]))
            XCTAssertEqual(after.phases.filter { $0 == "capture" }.count, 1)
            let committed = try await store!.commitAssetAppend(operationID: capture.operationID)
            XCTAssertTrue(committed.nativeRecordObserved); XCTAssertTrue(committed.assetContentReadbackVerified)
            XCTAssertFalse(committed.editorReferenceCreated); XCTAssertFalse(committed.projectionQualified)
            XCTAssertNil(try journal!.entry(capture.operationID).assetRetention)
            let originalRecord = try XCTUnwrap(committed.record?.original)
            mock.failStatus(true)
            let later = try await store!.assetAppendStatus(operationID: capture.operationID)
            XCTAssertTrue(later.nativeRecordObserved); XCTAssertNotNil(later.nativeFailure)
            XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(later.record?.original), originalRecord))
            await store!.revokeAndDrain(); store = nil; journal = nil
        }
    }

    func testReferenceResumeRetainsSameOperationAndGroupAfterUnknownStatus() async throws {
        let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
        let operation = try AnyStructuralManagedAssetReferenceOperation.remove(blockID: "native-leaf")
        let capture = try AnyStructuralManagedAssetReferenceCapture(validating: .object([
            "Contract": .string(AnyStructuralManagedAssetContract.reference), "ObjectID": .string(AssetTestData.object),
            "EpochCID": .string("epoch"), "OperationID": .string(AssetTestData.operation),
            "ExpectedProjectionSHA256": .string(String(repeating: "b", count: 64)),
            "ExpectedNativeParents": .array([.string("parent")]), "Operation": operation.original]))
        let proposal = try AssetTestData.referenceProposal(capture)
        let mock = AssetHTTPFixture(proposal: proposal, bytes: Data())
        mock.dropFirstPrepare(beforeNativeReservation: false)
        let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); AssetProtocol.remove(mock.port) }
        let session = AnyApplicationSession(workspace: workspace, engineStartedAt: "test-run", verifyRun: { "test-run" })
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let store = try await AnyStructuralDocumentStore.connect(client: client, session: session, objectID: AssetTestData.object,
            networkID: "network", journal: journal, authorize: {})
        do { _ = try await store.prepareAssetReference(capture); XCTFail("Dropped reference prepare ACK") }
        catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
        let retained = try journal.entry(capture.operationID)
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(retained.inputs[AnyStructuralManagedAssetContract.referenceProposalRole]), proposal))
        let status = try await store.assetReferenceStatus(operationID: capture.operationID)
        XCTAssertEqual(status.phase, .prepared); XCTAssertNil(status.historicalChangeID)
        XCTAssertEqual(mock.snapshot().prepareCalls, 1)
        let replay = try await store.resumeAssetReferencePrepare(operationID: capture.operationID)
        XCTAssertEqual(replay.phase, .prepared)
        let actual = mock.snapshot()
        XCTAssertEqual(actual.nativeReservations, 1); XCTAssertEqual(actual.prepareCalls, 2)
        XCTAssertTrue(try AnyStructuralContract.same(actual.inputs[0], actual.inputs[1]))
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(actual.inputs[0]["Operation"]), operation.original))
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(actual.inputs[0]["Input"]?["Group"]),
            XCTUnwrap(proposal["Input"]?["Input"]?["Group"])))
        XCTAssertEqual(actual.phases.filter { $0 == "capture" }.count, 1)
        XCTAssertEqual(actual.phases.filter { $0 == "commit" }.count, 0)
        await store.revokeAndDrain()
    }

    func testInitialCapacityRefusalIsNonPoisoningAndOrdinaryEncodingOmitsAssetPlan() throws {
        let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let bytes = Data(repeating: 1, count: 1 << 20), capture = try AssetTestData.capture(bytes)
        XCTAssertThrowsError(try journal.reserveAsset(objectID: AssetTestData.object, operationID: capture.operationID,
            kind: AnyStructuralManagedAssetContract.appendJournal, request: AssetTestData.retained(capture, bytes: bytes)))
        XCTAssertNoThrow(try journal.reserve(objectID: "ordinary", operationID: String(repeating: "b", count: 64),
            kind: "keyboard", request: .object(["original": .bool(true)])))
        let ordinary = try journal.entry(String(repeating: "b", count: 64))
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let actual = try JSONDecoder().decode(AnyJSON.self, from: encoder.encode(ordinary))
        let expected: AnyJSON = .object(["objectID": .string("ordinary"), "operationID": .string(String(repeating: "b", count: 64)),
            "kind": .string("keyboard"), "request": .object(["original": .bool(true)]),
            "inputs": .object([:]), "observations": .array([]), "state": .string("captured")])
        XCTAssertNil(actual["assetRetention"])
        XCTAssertEqual(try encoder.encode(actual), try encoder.encode(expected))
    }

    func testOtherJournalEntriesRespectPendingFullRowCreditsAcrossColdLoad() throws {
        let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let bytes = Data(repeating: 7, count: 512 << 10), capture = try AssetTestData.capture(bytes)
        try journal!.reserveAsset(objectID: AssetTestData.object, operationID: capture.operationID,
            kind: AnyStructuralManagedAssetContract.appendJournal, request: AssetTestData.retained(capture, bytes: bytes))
        let initial = try journal!.entry(capture.operationID)
        XCTAssertEqual(initial.assetRetention?.rows.count, 2)
        let proposal = try AssetTestData.proposal(capture)
        try journal!.bindInput(proposal, role: AnyStructuralManagedAssetContract.appendProposalRole, operationID: capture.operationID)
        let bound = try journal!.entry(capture.operationID)
        XCTAssertEqual(bound.assetRetention?.rows.count, 9)
        let reserved = try XCTUnwrap(bound.assetRetention?.reservedBytes)
        XCTAssertGreaterThan(reserved, bytes.count * 8, "Every row repeats owned base64, proposal, plan and bounded ACKs")
        journal = nil
        journal = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
        XCTAssertEqual(try journal!.entry(capture.operationID).assetRetention, bound.assetRetention)
        // A phase spends the existing promise, rather than refilling its row
        // count or counting its old credit a second time.
        let input = try XCTUnwrap(proposal["Input"])
        let statusRole = AnyStructuralManagedAssetContract.prefix + "status"
        try journal!.beginAssetDispatch(operationID: capture.operationID, role: statusRole, input: input)
        XCTAssertEqual(try journal!.entry(capture.operationID).assetRetention?.rows.count, 8)
        let error: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "result": .null,
            "error": .object(["kind": .string("native"), "message": .string("unknown"), "conflict": .null])])
        try journal!.observe(error, role: statusRole, operationID: capture.operationID)
        XCTAssertEqual(try journal!.entry(capture.operationID).assetRetention?.rows.count, 7)
        try journal!.beginAssetDispatch(operationID: capture.operationID,
            role: AnyStructuralManagedAssetContract.prefix + "prepare", input: input)
        let spent = try journal!.entry(capture.operationID)
        XCTAssertEqual(spent.assetRetention?.rows.count, 6)
        let remainingReserved = try XCTUnwrap(spent.assetRetention?.reservedBytes)
        XCTAssertLessThan(remainingReserved, reserved)
        var refused = false
        for index in 1...40 {
            do {
                try journal!.reserve(objectID: "other-\(index)", operationID: String(format: "%064x", index),
                    kind: "keyboard", request: .string(String(repeating: "q", count: 900_000)))
            } catch { refused = true; break }
        }
        XCTAssertTrue(refused)
        let allocated = try AssetTestData.retainedJSONBytes(parent)
        XCTAssertLessThan(allocated, 32 << 20)
        XCTAssertLessThanOrEqual(allocated + remainingReserved, 32 << 20)
        journal = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: workspace, networkID: "network", parent: parent)
        XCTAssertEqual(try reopened.entry(capture.operationID).assetRetention, spent.assetRetention)
        XCTAssertEqual(try AnyStructuralManagedAssetContract.retainedContent(reopened.entry(capture.operationID)), bytes)
    }

    func testOversizedUnexpectedACKPoisonsOwnerButKeepsExactPendingChain() throws {
        let parent = try AssetTestData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: AssetTestData.account, spaceID: AssetTestData.space)
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let bytes = Data("retained".utf8), capture = try AssetTestData.capture(bytes), proposal = try AssetTestData.proposal(capture)
        try journal!.reserveAsset(objectID: AssetTestData.object, operationID: capture.operationID,
            kind: AnyStructuralManagedAssetContract.appendJournal, request: AssetTestData.retained(capture, bytes: bytes))
        try journal!.bindInput(proposal, role: AnyStructuralManagedAssetContract.appendProposalRole, operationID: capture.operationID)
        let role = AnyStructuralManagedAssetContract.prefix + "prepare"
        try journal!.beginAssetDispatch(operationID: capture.operationID, role: role, input: XCTUnwrap(proposal["Input"]))
        let pending = try journal!.entry(capture.operationID)
        let oversized: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "result": .null,
            "error": .object(["kind": .string("native"), "message": .string(String(repeating: "x", count: 1 << 20)), "conflict": .null])])
        XCTAssertThrowsError(try journal!.observe(oversized, role: role, operationID: capture.operationID))
        XCTAssertThrowsError(try journal!.entry(capture.operationID))
        journal = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let actual = try reopened.entry(capture.operationID)
        XCTAssertEqual(actual.state, "pending"); XCTAssertEqual(actual.observations.count, 0)
        XCTAssertEqual(actual.assetRetention, pending.assetRetention)
        XCTAssertEqual(try AnyStructuralManagedAssetContract.retainedContent(actual), bytes)
    }
    #endif
}

private enum AssetTestData {
    static let account = "asset-test-account", space = "asset-test-space", object = "asset-document"
    static let operation = String(repeating: "a", count: 64), run = String(repeating: "f", count: 64)
    static func capture(_ bytes: Data) throws -> AnyStructuralManagedAssetAppendCapture {
        try .init(validating: .object(["Contract": .string(AnyStructuralManagedAssetContract.append),
            "ObjectID": .string(object), "EpochCID": .string("epoch"), "OperationID": .string(operation),
            "ExpectedProjectionSHA256": .string(String(repeating: "b", count: 64)), "ExpectedNativeParents": .array([.string("parent")]),
            "Upload": .object(["MutationID": .string("f602cb94-f868-43e5-a82a-cc5dc94c4e71"), "Name": .string("file.pdf"),
                "Mime": .string("application/pdf"), "Size": .integer(Int64(bytes.count)), "SHA256": .string(AnyContentDigest.sha256(bytes)),
                "IfVersion": .string(String(repeating: "b", count: 64)), "Consent": .bool(true)])]))
    }
    static func retained(_ capture: AnyStructuralManagedAssetAppendCapture, bytes: Data) -> AnyJSON {
        .object(["Contract": .string(AnyStructuralManagedAssetContract.appendJournal), "Capture": capture.request,
                 "ContentBase64": .string(bytes.base64EncodedString())])
    }
    static func proposal(_ capture: AnyStructuralManagedAssetAppendCapture) throws -> AnyJSON {
        let binding: AnyJSON = .object(["StoreID": .string(String(repeating: "d", count: 64)), "AccountID": .string(account),
            "SpaceID": .string(space), "ObjectID": .string(object), "OperationID": .string(capture.operationID)])
        let checked = try AnyStructuralBinding(binding, lowerCase: false)
        let input: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.append), "Binding": binding,
            "EpochCID": .string("epoch"), "SeedActivationCID": .string("seed"), "ExpectedSeedSHA256": .string(String(repeating: "c", count: 64)),
            "ExpectedProjectionSHA256": capture.request["ExpectedProjectionSHA256"]!,
            "ExpectedNativeParents": capture.request["ExpectedNativeParents"]!, "Upload": capture.request["Upload"]!,
            "AssetID": .string(AnyStructuralManagedAssetContract.assetID(binding: checked,
                mutationID: try capture.request["Upload"]!.requireString("MutationID")))])
        return .object(["Contract": .string(AnyStructuralManagedAssetContract.append), "Request": capture.request, "Input": input,
            "CurrentStoreWriterCheckedAtCapture": .bool(true), "CurrentWriterLeaseGranted": .bool(false),
            "SignedEnvelopeAdmissionEstablished": .bool(false)])
    }
    static func appendResult(_ proposal: AnyJSON, observed: Bool) throws -> AnyJSON {
        let input = try XCTUnwrap(proposal["Input"]), upload = try XCTUnwrap(input["Upload"])
        let asset: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.assetRecord),
            "AccountID": .string(account), "SpaceID": .string(space), "ObjectID": .string(object), "ChangeID": .string("first-asset-change"),
            "RawSHA256": .string(String(repeating: "e", count: 64)), "PayloadSHA256": .string(String(repeating: "f", count: 64)),
            "NativeDataType": .string("managed_document_assets"), "NativeDataVersion": .string("managed-asset-v2"),
            "Asset": .object(["fileId": input["AssetID"]!, "objectId": .string(object), "name": upload["Name"]!,
                "mime": upload["Mime"]!, "size": upload["Size"]!, "sha256": upload["SHA256"]!])])
        let checks: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.preflight),
            "SignedEnvelopeBytes": .integer(512), "EncodedPayloadBytes": .integer(128), "DecodedPayloadWithinBound": .bool(true),
            "FutureHistoryWithinBound": .bool(true), "JournalEntryWithinBound": .bool(true), "MaximumUploadBytes": .integer(4 << 20),
            "MaximumEnvelopeBytes": .integer(1 << 20), "MaximumDecodedPayloadBytes": .integer(1 << 20),
            "MaximumHistoryLogicalBytes": .integer(8 << 20), "MaximumJournalEntryBytes": .integer(4 << 20),
            "AllUploadsAtMaximumSupported": .bool(false), "CurrentWriterLeaseGranted": .bool(false)])
        let record: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.appendRecord), "Binding": input["Binding"]!,
            "EpochCID": input["EpochCID"]!, "SeedActivationCID": input["SeedActivationCID"]!, "SeedSHA256": input["ExpectedSeedSHA256"]!,
            "ExpectedProjectionSHA256": input["ExpectedProjectionSHA256"]!, "NativeParents": input["ExpectedNativeParents"]!,
            "IntentSHA256": .string(String(repeating: "1", count: 64)), "AssetRecord": asset, "Preflight": checks])
        return .object(["Contract": .string(AnyStructuralManagedAssetContract.append), "Record": record,
            "State": .string(observed ? "stored-awaiting-current-read" : "prepared"), "NativeRecordObserved": .bool(observed),
            "AssetContentReadbackVerified": .bool(observed), "CurrentWriterCheckedAtAdmission": .bool(true),
            "CandidateSemanticsCheckedAtAdmission": .bool(true), "CurrentWriterLeaseGranted": .bool(false),
            "EditorReferenceCreated": .bool(false), "ProjectionQualified": .bool(false), "GlobalConflictAcceptanceFinal": .bool(false)])
    }
    static func referenceProposal(_ capture: AnyStructuralManagedAssetReferenceCapture) throws -> AnyJSON {
        let base = try proposal(self.capture(Data()))
        var input = try XCTUnwrap(base["Input"]?.object)
        input.removeValue(forKey: "Upload"); input.removeValue(forKey: "AssetID")
        input["Contract"] = .string(AnyStructuralContract.service)
        // Synthetic client DTO: no assertion of native admission for this Group.
        input["Group"] = .object(["Epoch": .string("epoch"), "InverseOf": .string(""), "Kind": .string("remove"),
            "Guards": .null, "Writes": .null, "Births": .null, "Consumes": .array([.string("native-leaf")]), "Moves": .null])
        let outer: AnyJSON = .object(["Contract": .string(AnyStructuralManagedAssetContract.reference),
            "Operation": capture.operation.original, "Input": .object(input)])
        return .object(["Contract": .string(AnyStructuralManagedAssetContract.reference), "Request": capture.request,
            "Input": outer, "FocusID": .string(""), "FocusBirth": .null,
            "CurrentStoreWriterCheckedAtCapture": .bool(true), "CurrentWriterLeaseGranted": .bool(false)])
    }
    static func referenceResult(_ proposal: AnyJSON, observed: Bool) throws -> AnyJSON {
        let input = try XCTUnwrap(proposal["Input"]?["Input"])
        let record: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service), "Grammar": .string(AnyStructuralContract.grammar),
            "Binding": input["Binding"]!, "EpochCID": input["EpochCID"]!, "SeedActivationCID": input["SeedActivationCID"]!,
            "SeedSHA256": input["ExpectedSeedSHA256"]!, "ExpectedProjectionSHA256": input["ExpectedProjectionSHA256"]!,
            "ChangeID": .string("reference-change"), "RawSHA256": .string(String(repeating: "e", count: 64)),
            "PayloadSHA256": .string(String(repeating: "f", count: 64)), "NativeParents": input["ExpectedNativeParents"]!,
            "NativeRecordIDs": .array([.string("reference-change")]), "State": .string(observed ? "stored-awaiting-current-read" : "prepared"),
            "NativeRecordObserved": .bool(observed), "CurrentWriterCheckedAtAdmission": .bool(true),
            "CandidateSemanticsCheckedAtAdmission": .bool(true), "CurrentWriterLeaseGranted": .bool(false),
            "ProjectionQualified": .bool(false), "GlobalConflictAcceptanceFinal": .bool(false)])
        return .object(["Contract": .string(AnyStructuralManagedAssetContract.reference), "Record": record])
    }
    static var capabilities: [String: AnyJSON] {
        ["contract": .string(AnyStructuralContract.transport), "serviceContract": .string(AnyStructuralContract.service),
         "activationContract": .string(AnyStructuralContract.activation), "discoveryContract": .string(AnyStructuralContract.discovery),
         "keyboardContract": .string(AnyStructuralContract.keyboard), "groupGrammar": .string(AnyStructuralContract.grammar),
         "requiresExplicitEpoch": .bool(true), "inverse": .bool(true), "runtimeQualified": .bool(true), "keyboardActivated": .bool(true),
         "torahQuoteContract": .string(AnyTorahQuoteContract.contract), "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
         "torahQuoteServiceAvailable": .bool(true), "torahQuoteRuntimeQualified": .bool(false), "torahQuoteActivated": .bool(false),
         "structuralManagedAssetAppendContract": .string(AnyStructuralManagedAssetContract.append),
         "structuralManagedAssetReferenceContract": .string(AnyStructuralManagedAssetContract.reference),
         "structuralManagedAssetReferenceReadContract": .string(AnyStructuralManagedAssetContract.read),
         "structuralManagedAssetAppendServiceAvailable": .bool(true), "structuralManagedAssetReferenceServiceAvailable": .bool(true),
         "structuralManagedAssetRuntimeQualified": .bool(true), "structuralManagedAssetActivated": .bool(true),
         "structuralManagedAssetMaximumUploadBytes": .integer(4 << 20), "structuralManagedAssetMaximumEnvelopeBytes": .integer(1 << 20),
         "structuralManagedAssetMaximumDecodedPayloadBytes": .integer(1 << 20), "structuralManagedAssetMaximumHistoryBytes": .integer(8 << 20),
         "structuralManagedAssetAllMaximumSizeUploadsSupported": .bool(false), "structuralManagedAssetCrossDatasetAtomic": .bool(false)]
    }
    static func privateDirectory() throws -> URL {
        let value = FileManager.default.temporaryDirectory.appendingPathComponent("structural-asset-test-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: value, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        return value
    }
    static func retainedJSONBytes(_ parent: URL) throws -> Int {
        let root = parent.appendingPathComponent("AnyStructuralEditingV1")
        guard let items = FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.fileSizeKey, .isRegularFileKey]) else { return 0 }
        var total = 0
        for case let url as URL in items where url.pathExtension == "json" {
            total += try url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
        }
        return total
    }
}

/// The fixture only supplies controlled transport/error DATA. The production
/// account/run binding decoder and every journal/Store path are still used.
private final class AssetHTTPFixture: @unchecked Sendable {
    let proposal: AnyJSON, bytes: Data
    let port: Int
    private let referenceRead: AnyJSON?
    private let lock = NSLock()
    private var drop: Bool?, wrongRun = false, badStatus = false, hasReservation = false, stored = false
    private var readServiceAvailable = true, managedReadPermission = true, revokeManagedAfterRead = false
    private var readInputs: [AnyJSON] = [], classificationCalls = 0
    private var phases: [String] = [], bodies: [Data] = [], inputs: [AnyJSON] = []
    private var prepareCalls = 0, nativeReservations = 0
    init(proposal: AnyJSON, bytes: Data, referenceRead: AnyJSON? = nil) {
        self.proposal = proposal; self.bytes = bytes; self.port = AssetProtocol.nextPort()
        self.referenceRead = referenceRead
    }
    func dropFirstPrepare(beforeNativeReservation: Bool) { lock.lock(); defer { lock.unlock() }; drop = beforeNativeReservation }
    func setWrongRun(_ value: Bool) { lock.lock(); defer { lock.unlock() }; wrongRun = value }
    func failStatus(_ value: Bool) { lock.lock(); defer { lock.unlock() }; badStatus = value }
    func setReadServiceAvailable(_ value: Bool) { lock.lock(); defer { lock.unlock() }; readServiceAvailable = value }
    func setManagedReadPermission(_ value: Bool, revokeAfterRead: Bool) {
        lock.lock(); defer { lock.unlock() }; managedReadPermission = value; revokeManagedAfterRead = revokeAfterRead
    }
    func readSnapshot() -> (inputs: [AnyJSON], classifications: Int) {
        lock.lock(); defer { lock.unlock() }; return (readInputs, classificationCalls)
    }
    func snapshot() -> (phases: [String], bodies: [Data], inputs: [AnyJSON], prepareCalls: Int, nativeReservations: Int) {
        lock.lock(); defer { lock.unlock() }; return (phases, bodies, inputs, prepareCalls, nativeReservations)
    }
    func client(managed: Bool = false) throws -> (AnyHTTPClient, URLSession) {
        AssetProtocol.install(self)
        let configuration = URLSessionConfiguration.ephemeral; configuration.protocolClasses = [AssetProtocol.self]
        let session = URLSession(configuration: configuration)
        let authorization: AnyHTTPAuthorization?
        if managed { authorization = try .init(token: String(repeating: "c", count: 64)) }
        else { authorization = nil }
        let validated = try AnyHTTPClient(baseURL: URL(string: "http://127.0.0.1:\(port)")!,
            expectedAccountID: AssetTestData.account, authorization: authorization)
        return (AnyHTTPClient(testing: validated, session: session), session)
    }
    private func result(observed: Bool) throws -> AnyJSON {
        if proposal["Contract"]?.string == AnyStructuralManagedAssetContract.reference {
            return try AssetTestData.referenceResult(proposal, observed: observed)
        }
        return try AssetTestData.appendResult(proposal, observed: observed)
    }
    func respond(_ request: URLRequest) throws -> (Data, [String: String]) {
        lock.lock(); defer { lock.unlock() }
        let path = request.url!.path
        var headers = ["Content-Type": "application/json", "X-Any-Binding-Contract": AnyNativeAccountRunBinding.contract,
            "X-Any-Bound-Account-Id": AssetTestData.account, "X-Any-Bound-Run-Id": wrongRun ? String(repeating: "0", count: 64) : AssetTestData.run]
        let value: AnyJSON
        if path == "/v1/auth" { value = .object(["authorized": .bool(true), "accountId": .string(AssetTestData.account)]) }
        else if referenceRead != nil, path == "/v1/health" {
            value = .object(["status": .string("ok"), "account": .string(AssetTestData.account), "startedAt": .string("existing-asset-read-run")])
        } else if referenceRead != nil, path == "/v1/pinkha/capabilities" {
            value = .object(["managedPlaintextDocuments": .integer(1), "managedDocumentBoundHTTP": .integer(1),
                "managedDocumentWorkspace": .integer(1), "managedDocumentCreation": .integer(2),
                "managedDocumentCreationResume": .integer(1), "managedDocumentLogicalIdentity": .integer(1),
                "currentWriterObjectCreate": .integer(1), "currentWriterBlockCreate": .integer(1)])
        }
        else if path == "/v1/auth/engine-binding" {
            value = .object(["contract": .string(AnyNativeAccountRunBinding.contract), "accountId": .string(AssetTestData.account),
                "networkId": .string("network"), "runId": .string(AssetTestData.run)])
        } else if path.hasSuffix("/structural/capabilities") {
            var fields = AssetTestData.capabilities
            if referenceRead != nil {
                for flag in ["runtimeQualified", "keyboardActivated", "structuralManagedAssetRuntimeQualified",
                             "structuralManagedAssetActivated", "structuralManagedAssetAppendServiceAvailable"] { fields[flag] = .bool(false) }
                fields["structuralManagedAssetReferenceServiceAvailable"] = .bool(readServiceAvailable)
            }
            value = .object(fields)
        } else if let referenceRead, let editor = referenceRead["Window"]?["Editor"],
                  path == "/v1/pinkha/bound/spaces/\(try editor.requireString("SpaceID"))/managed-documents/\(try editor.requireString("ObjectID"))" {
            guard request.httpMethod == "GET",
                  request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id") == AssetTestData.account,
                  request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id") == AssetTestData.run else { throw AnyEngineError.accountChanged }
            classificationCalls += 1
            value = .object(["objectId": editor["ObjectID"]!, "spaceId": editor["SpaceID"]!, "managedPlaintext": .bool(managedReadPermission)])
        } else if let referenceRead, let editor = referenceRead["Window"]?["Editor"],
                  path == "/v1/pinkha/bound/spaces/\(try editor.requireString("SpaceID"))/objects/\(try editor.requireString("ObjectID"))/structural/complete-rich/assets/reference/read" {
            guard request.httpMethod == "POST",
                  request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id") == AssetTestData.account,
                  request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id") == AssetTestData.run else { throw AnyEngineError.accountChanged }
            let body: Data
            if let direct = request.httpBody { body = direct }
            else if let stream = request.httpBodyStream {
                stream.open(); defer { stream.close() }
                var data = Data(), buffer = [UInt8](repeating: 0, count: 4096)
                while true {
                    let count = stream.read(&buffer, maxLength: buffer.count)
                    guard count >= 0 else { throw AnyEngineError.writeUncertain }
                    if count == 0 { break }; data.append(contentsOf: buffer.prefix(count))
                    guard data.count <= 1 << 20 else { throw AnyEngineError.readLimit }
                }
                body = data
            } else { throw AnyEngineError.invalidOperation("missing synthetic reference-read body") }
            readInputs.append(try JSONDecoder().decode(AnyJSON.self, from: body)); phases.append("read")
            if revokeManagedAfterRead { managedReadPermission = false }
            value = .object(["contract": .string(AnyStructuralContract.transport), "result": referenceRead, "error": .null])
        }
        else {
            guard request.httpMethod == "POST", request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id") == AssetTestData.account,
                  request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id") == AssetTestData.run else { throw AnyEngineError.accountChanged }
            let action = request.url!.lastPathComponent; phases.append(action)
            let result: AnyJSON?, failure: AnyJSON?
            switch action {
            case "capture": result = proposal; failure = nil
            case "status":
                if !hasReservation || badStatus {
                    result = nil; failure = .object(["kind": .string("native"), "message": .string("opaque native error, not an absence state"), "conflict": .null])
                } else { result = try self.result(observed: stored); failure = nil }
            case "prepare":
                let body: Data
                if let direct = request.httpBody { body = direct }
                else if let stream = request.httpBodyStream {
                    stream.open(); defer { stream.close() }
                    var data = Data(), buffer = [UInt8](repeating: 0, count: 4096)
                    while true {
                        let count = stream.read(&buffer, maxLength: buffer.count)
                        guard count >= 0 else { throw AnyEngineError.writeUncertain }
                        if count == 0 { break }; data.append(contentsOf: buffer.prefix(count))
                        guard data.count <= 4 << 20 else { throw AnyEngineError.readLimit }
                    }
                    body = data
                } else { body = Data() }
                let input: AnyJSON
                if proposal["Contract"]?.string == AnyStructuralManagedAssetContract.reference {
                    guard request.value(forHTTPHeaderField: "X-Pinkha-Structural-Asset-Input") == nil,
                          request.value(forHTTPHeaderField: "Content-Type") == "application/json" else { throw AnyEngineError.writeUncertain }
                    input = try JSONDecoder().decode(AnyJSON.self, from: body)
                } else {
                    guard body == bytes, let encoded = request.value(forHTTPHeaderField: "X-Pinkha-Structural-Asset-Input"),
                          let metadata = Data(base64Encoded: encoded), metadata.base64EncodedString() == encoded,
                          request.value(forHTTPHeaderField: "Content-Type") == "application/octet-stream",
                          request.value(forHTTPHeaderField: "Content-Length") == String(bytes.count) else { throw AnyEngineError.writeUncertain }
                    input = try JSONDecoder().decode(AnyJSON.self, from: metadata)
                }
                guard try AnyStructuralContract.same(input, proposal["Input"]!) else { throw AnyEngineError.writeUncertain }
                prepareCalls += 1; bodies.append(body); inputs.append(input)
                let lose = drop; drop = nil
                if lose == true { throw URLError(.networkConnectionLost) }
                if !hasReservation { hasReservation = true; nativeReservations += 1 }
                if lose == false { throw URLError(.networkConnectionLost) }
                result = try self.result(observed: stored); failure = nil
            case "commit":
                guard hasReservation else { throw AnyEngineError.writeUncertain }
                stored = true; result = try self.result(observed: true); failure = nil
            default: throw AnyEngineError.invalidOperation("unexpected synthetic asset route")
            }
            value = .object(["contract": .string(AnyStructuralContract.transport), "result": result ?? .null, "error": failure ?? .null])
        }
        let data = try JSONEncoder().encode(value); headers["Content-Length"] = String(data.count)
        return (data, headers)
    }
}

private final class AssetProtocol: URLProtocol, @unchecked Sendable {
    private final class Registry: @unchecked Sendable {
        let lock = NSLock(); var port = 30_000; var fixtures: [Int: AssetHTTPFixture] = [:]
    }
    private static let registry = Registry()
    static func nextPort() -> Int { registry.lock.lock(); defer { registry.lock.unlock() }; registry.port += 1; return registry.port }
    static func install(_ fixture: AssetHTTPFixture) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[fixture.port] = fixture }
    static func remove(_ port: Int) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[port] = nil }
    private static func fixture(_ port: Int) -> AssetHTTPFixture? { registry.lock.lock(); defer { registry.lock.unlock() }; return registry.fixtures[port] }
    override class func canInit(with request: URLRequest) -> Bool {
        guard let port = request.url?.port else { return false }
        return fixture(port) != nil
    }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        do {
            guard let url = request.url, let port = url.port, let fixture = Self.fixture(port) else { throw URLError(.badURL) }
            let (data, headers) = try fixture.respond(request)
            let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: data); client?.urlProtocolDidFinishLoading(self)
        } catch { client?.urlProtocol(self, didFailWithError: error) }
    }
    override func stopLoading() {}
}
