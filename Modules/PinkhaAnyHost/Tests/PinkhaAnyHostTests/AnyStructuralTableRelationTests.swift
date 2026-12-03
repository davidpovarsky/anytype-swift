import Foundation
import XCTest
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@testable import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Changed-scope client/retention tests. HTTP proposals/records are controlled
/// DATA, never a native signature, native Store test, or capability admission.
@MainActor
final class AnyStructuralTableRelationTests: XCTestCase {
    func testClosedTableProposalKeepsRawSourceWholeGuardAndOpaqueFields() throws {
        let data = try TableRelationData(), capture = try data.tableCapture()
        let proposal = try data.tableProposal(capture)
        let checked = try AnyStructuralTableSourceProposal(proposal, capture: capture, workspace: data.workspace)
        XCTAssertEqual(checked.input.operation.sourceMarkdown, "| שָׁלוֹם e\u{301} | raw |\n| --- | --- |\n")
        XCTAssertTrue(try AnyStructuralContract.same(checked.input.original, XCTUnwrap(proposal["Input"])))
        let fields = try XCTUnwrap(checked.input.nativeGroupInput["Group"]?["Guards"]?.array?.first?["Fields"]?.array)
        XCTAssertEqual(fields.last?["Value"], .string(Data([255, 0, 17]).base64EncodedString()))
        XCTAssertEqual(fields.last?["Present"], .bool(false), "Opaque absent-field bytes are retained")
        var wrongInput = try XCTUnwrap(proposal["Input"]?.object)
        var native = try XCTUnwrap(wrongInput["Input"]?.object)
        var group = try XCTUnwrap(native["Group"]?.object)
        group["Moves"] = .array([.object(["ID": .string("foreign")])]); native["Group"] = .object(group)
        wrongInput["Input"] = .object(native)
        XCTAssertThrowsError(try AnyStructuralTableSourceInput(.object(wrongInput), request: capture, workspace: data.workspace))
        var extra = try XCTUnwrap(capture.operation.original.object); extra["Cells"] = .array([])
        XCTAssertThrowsError(try AnyStructuralTableSourceOperation(validating: .object(extra)))
        XCTAssertThrowsError(try AnyStructuralTableSourceOperation(blockID: "table", sourceMarkdown: "raw",
            replacementMarkdown: String(repeating: "x", count: 65_537)))
        var result = try XCTUnwrap(data.result(proposal, observed: false).object)
        var record = try XCTUnwrap(result["Record"]?.object); record["NativeRecordIDs"] = .array([.string("wrong-root")])
        result["Record"] = .object(record)
        XCTAssertThrowsError(try AnyStructuralTableRelationContract.tableRecord(.object(result), input: checked.input.original))
    }

    func testRelationComparisonRetainsNullDefinitionOrderedValuesAndNoGroup() throws {
        let data = try TableRelationData(), capture = try data.relationCapture()
        let proposal = try data.relationProposal(capture)
        let checked = try AnyStructuralRelationValueProposal(proposal, capture: capture, workspace: data.workspace)
        XCTAssertEqual(checked.input.operation.values, data.values)
        XCTAssertEqual(data.values[0], data.values[1], "Native descriptor, not Swift deduplication, owns cardinality")
        let definition = try JSONDecoder().decode(AnyJSON.self, from: checked.input.comparison.definitionCanonicalJSON)
        XCTAssertEqual(definition["Items"], .null)
        XCTAssertNil(checked.input.original["Group"])
        XCTAssertFalse(checked.input.comparison.valuePresent); XCTAssertNil(checked.input.comparison.valueCanonical)
        XCTAssertEqual(try AnyStructuralRelationValueOperation(property: data.property, values: []).original["Values"], .array([]))
        var altered = try XCTUnwrap(checked.input.original.object)
        altered["Group"] = .object([:])
        XCTAssertThrowsError(try AnyStructuralRelationValueInput(.object(altered), request: capture, workspace: data.workspace))
        altered.removeValue(forKey: "Group")
        var comparison = try XCTUnwrap(altered["Comparison"]?.object)
        comparison["ValueCanonical"] = .string(""); altered["Comparison"] = .object(comparison)
        XCTAssertThrowsError(try AnyStructuralRelationValueInput(.object(altered), request: capture, workspace: data.workspace))
        var record = try XCTUnwrap(data.result(proposal, observed: true)["Record"]?.object)
        XCTAssertEqual(record["Grammar"], .string(AnyStructuralRelationValueContract.contract))
        XCTAssertEqual(record["NativeRecordIDs"], .array([.string(data.object)]))
        record["NativeRecordIDs"] = .array([.string("signed-change")])
        XCTAssertThrowsError(try AnyStructuralTableRelationContract.relationRecord(.object([
            "Contract": .string(AnyStructuralRelationValueContract.contract), "Record": .object(record)]), input: checked.input.original))
    }

    func testReadCapabilitiesRemainIndependentOfBothMutationFamilies() throws {
        var fields = TableRelationData.capabilities(writes: false)
        XCTAssertTrue(try AnyStructuralWindowReadCapabilities(.object(fields)).serviceAvailable)
        XCTAssertFalse(try AnyStructuralTableSourceCapabilities(.object(fields)).mutationQualified)
        XCTAssertFalse(try AnyStructuralRelationValueCapabilities(.object(fields)).mutationQualified)
        XCTAssertThrowsError(try AnyStructuralTableSourceCapabilities(.object(fields)).requireMutation())
        XCTAssertThrowsError(try AnyStructuralRelationValueCapabilities(.object(fields)).requireMutation())
        fields.removeValue(forKey: "completeTableSourceContract")
        fields.removeValue(forKey: "structuralRelationValueContract")
        XCTAssertTrue(try AnyStructuralWindowReadCapabilities(.object(fields)).serviceAvailable)
        XCTAssertThrowsError(try AnyStructuralTableSourceCapabilities(.object(fields)))
        XCTAssertThrowsError(try AnyStructuralRelationValueCapabilities(.object(fields)))
        XCTAssertTrue(try AnyStructuralPropertyReadCapabilities(TableRelationData.globalCapabilities).serviceAvailable)
        XCTAssertThrowsError(try AnyStructuralPropertyReadCapabilities(.object(["nativeDocumentTypePolicy": .integer(1)])))
    }

    #if canImport(Darwin)
    func testPublicWorkspaceReadsUseOneOriginalOwnerWithAllWriterFlagsFalse() async throws {
        let data = try TableRelationData(), mock = TableRelationHTTP(data: data, proposal: nil, writes: false)
        let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); TableRelationProtocol.remove(mock.port) }
        let parent = try TableRelationData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let owner = try await AnyApplicationSession.connect(client: client, workspace: data.workspace)
        let creation = try AnyProtectedCreationJournal.openForTesting(workspace: data.workspace, parent: parent)
        let objects = try AnyNativeObjectCreator(client: client, workspace: data.workspace, journal: creation)
        let blocks = try AnyNativeBlockCreator(client: client, workspace: data.workspace, journal: creation, allowedTypeIDs: ["page"])
        let service = try await AnyManagedWorkspaceService.attach(client: client, session: owner, journal: creation,
            objects: objects, blocks: blocks, expectedNetworkID: "network")
        XCTAssertTrue(service.documents.owner === owner)
        let capability = try await service.structuralWindowReadCapabilities(objectID: data.object, authorize: {})
        for flag in ["runtimeQualified", "keyboardActivated", "completeTableSourceRuntimeQualified", "completeTableSourceActivated",
                     "structuralRelationValueRuntimeQualified", "structuralRelationValueActivated"] {
            XCTAssertEqual(capability.original[flag], .bool(false))
        }
        let classifications = mock.snapshot().classifications
        let window = try await service.readStructuralWindow(objectID: data.object, epochCID: data.epoch, authorize: {})
        XCTAssertTrue(try AnyStructuralContract.same(window.editor.original, data.read.editor.original))
        XCTAssertEqual(mock.snapshot().classifications - classifications, 2)
        let policy = try AnyNativePropertyPolicy()
        let catalog = try await service.readStructuralPropertyCatalog(objectID: data.object, policy: policy, authorize: {})
        let snapshot = try await service.readStructuralProperties(objectID: data.object, policy: policy, catalog: catalog, authorize: {})
        XCTAssertEqual(snapshot.raw["unknown-owner"]?["orphan"], .string("preserved"))
        XCTAssertEqual(snapshot.raw["relations"]?["links"], .array(data.values.map(AnyJSON.string)))
        XCTAssertFalse(snapshot.canWrite); XCTAssertEqual(snapshot.generation, owner.generation)
        let propertyCapability = try await service.structuralPropertyReadCapabilities(objectID: data.object, authorize: {})
        XCTAssertTrue(propertyCapability.serviceAvailable)
        XCTAssertFalse(FileManager.default.fileExists(atPath: parent.appendingPathComponent("AnyStructuralEditingV1").path))
        XCTAssertTrue(mock.snapshot().phases.allSatisfy { $0 == "torah-quote/read" })
        do { _ = try await service.readStructuralWindow(objectID: data.object, epochCID: "wrong-epoch", authorize: {}); XCTFail("Wrong epoch") }
        catch {}
        mock.setManagedPermission(true, revokeAfterWindow: true)
        do { _ = try await service.readStructuralWindow(objectID: data.object, epochCID: data.epoch, authorize: {}); XCTFail("Revoked read delivery") }
        catch { XCTAssertEqual(error as? AnyNativeCreationError, .createdObjectIncomplete(data.object)) }
        mock.setManagedPermission(true, revokeAfterWindow: false); mock.setWrongRun(true)
        let reads = mock.snapshot().phases.count
        do { _ = try await service.readStructuralProperties(objectID: data.object, policy: policy, authorize: {}); XCTFail("Wrong bound run") }
        catch {}
        XCTAssertEqual(mock.snapshot().phases.count, reads)
        mock.setWrongRun(false); await owner.revokeAndDrain()
        do { _ = try await service.readStructuralWindow(objectID: data.object, epochCID: data.epoch, authorize: {}); XCTFail("Revoked original owner") }
        catch { XCTAssertEqual(error as? AnyHostError, .sessionClosed) }
    }

    func testTableColdPrepareReplayRetainsExactInputAndFirstSignedRecord() async throws {
        for beforeReservation in [true, false] {
            let data = try TableRelationData(), capture = try data.tableCapture(), proposal = try data.tableProposal(capture)
            let parent = try TableRelationData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
            let mock = TableRelationHTTP(data: data, proposal: proposal, writes: true)
            mock.dropPrepare(beforeReservation: beforeReservation)
            let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); TableRelationProtocol.remove(mock.port) }
            let owner = AnyApplicationSession(workspace: data.workspace, engineStartedAt: "table-relation-run", verifyRun: { "table-relation-run" })
            var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
            var store: AnyStructuralDocumentStore? = try await .connect(client: client, session: owner, objectID: data.object,
                networkID: "network", journal: journal!, authorize: {})
            do { _ = try await store!.prepareTableSource(capture); XCTFail("Dropped prepare ACK") }
            catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
            XCTAssertEqual(mock.snapshot().phases, ["complete-table/capture", "complete-table/status", "complete-table/prepare"])
            XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(journal!.entry(capture.operationID).inputs["complete-table"]), proposal))
            await store!.revokeAndDrain(); store = nil; journal = nil
            journal = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
            store = try await .connect(client: client, session: owner, objectID: data.object, networkID: "network", journal: journal!, authorize: {})
            _ = try await store!.tableSourceStatus(operationID: capture.operationID)
            XCTAssertEqual(mock.snapshot().prepareInputs.count, 1, "Status cannot automatically prepare")
            let replay = try await store!.resumeTableSourcePrepare(operationID: capture.operationID)
            XCTAssertEqual(replay.phase, .prepared)
            let state = mock.snapshot()
            XCTAssertEqual(state.reservations, 1); XCTAssertEqual(state.prepareInputs.count, 2)
            XCTAssertTrue(try AnyStructuralContract.same(state.prepareInputs[0], state.prepareInputs[1]))
            XCTAssertEqual(state.phases.filter { $0 == "complete-table/capture" }.count, 1)
            let committed = try await store!.commitTableSource(operationID: capture.operationID)
            XCTAssertEqual(committed.historicalChangeID, "signed-change")
            XCTAssertEqual(committed.phase, .pending, "The fixture's unrelated unchanged window is not table acceptance")
            mock.failStatus(true)
            let later = try await store!.tableSourceStatus(operationID: capture.operationID)
            XCTAssertEqual(later.historicalChangeID, committed.historicalChangeID); XCTAssertNotNil(later.nativeFailure)
            XCTAssertEqual(try journal!.entry(capture.operationID).state, "pending")
            await store!.revokeAndDrain(); store = nil; journal = nil
        }
    }

    func testRelationExactResumeRetainsACKUntilOriginalPolicyReadbackFits() async throws {
        let data = try TableRelationData(), capture = try data.relationCapture(), proposal = try data.relationProposal(capture)
        let parent = try TableRelationData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        let mock = TableRelationHTTP(data: data, proposal: proposal, writes: true); mock.dropPrepare(beforeReservation: false)
        let (client, http) = try mock.client(); defer { http.invalidateAndCancel(); TableRelationProtocol.remove(mock.port) }
        let owner = AnyApplicationSession(workspace: data.workspace, engineStartedAt: "table-relation-run", verifyRun: { "table-relation-run" })
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        var store: AnyStructuralDocumentStore? = try await .connect(client: client, session: owner, objectID: data.object,
            networkID: "network", journal: journal!, authorize: {})
        do { _ = try await store!.prepareRelationValue(capture); XCTFail("Dropped prepare ACK") }
        catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
        await store!.revokeAndDrain(); store = nil; journal = nil
        journal = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        store = try await .connect(client: client, session: owner, objectID: data.object, networkID: "network", journal: journal!, authorize: {})
        let status = try await store!.relationValueStatus(operationID: capture.operationID)
        XCTAssertEqual(status.state, "prepared"); XCTAssertEqual(mock.snapshot().prepareInputs.count, 1)
        let replay = try await store!.resumeRelationValuePrepare(operationID: capture.operationID)
        XCTAssertEqual(replay.state, "prepared")
        let first = mock.snapshot()
        XCTAssertEqual(first.reservations, 1); XCTAssertEqual(first.prepareInputs.count, 2)
        XCTAssertNil(first.prepareInputs[0]["Group"])
        XCTAssertTrue(try AnyStructuralContract.same(first.prepareInputs[0], first.prepareInputs[1]))
        XCTAssertEqual(first.prepareInputs[0]["Comparison"]?["ValueCanonical"], .null)
        let committed = try await store!.commitRelationValue(operationID: capture.operationID)
        XCTAssertTrue(committed.nativeRecordObserved); XCTAssertFalse(committed.currentValueVerified)
        XCTAssertEqual(try journal!.entry(capture.operationID).state, "pending")
        let positiveRecord = try XCTUnwrap(committed.receipt?["Record"])
        mock.failStatus(true)
        let unavailable = try await store!.relationValueStatus(operationID: capture.operationID)
        XCTAssertTrue(unavailable.nativeRecordObserved); XCTAssertNotNil(unavailable.nativeFailure)
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(unavailable.receipt?["Record"]), positiveRecord))
        let hidden = try AnyNativePropertyPolicy(hiddenPropertyKeys: [data.property])
        let refused = try await store!.readRelationValue(operationID: capture.operationID, policy: hidden)
        XCTAssertNotNil(refused.currentReadError); XCTAssertFalse(refused.verifiedProvisional)
        XCTAssertEqual(try journal!.entry(capture.operationID).state, "pending")
        mock.setOpaqueSize(1 << 20)
        let tooLarge = try await store!.readRelationValue(operationID: capture.operationID, policy: AnyNativePropertyPolicy())
        XCTAssertEqual(tooLarge.snapshot.raw["unknown-owner"]?["large"]?.string?.utf8.count, 1 << 20)
        XCTAssertNotNil(tooLarge.retentionError); XCTAssertFalse(tooLarge.journalClosureRetained)
        XCTAssertEqual(try journal!.entry(capture.operationID).state, "pending", "A predictable full-row refusal is non-poisoning")
        mock.setOpaqueSize(0)
        let read = try await store!.readRelationValue(operationID: capture.operationID, policy: AnyNativePropertyPolicy())
        XCTAssertTrue(read.verifiedProvisional); XCTAssertTrue(read.journalClosureRetained)
        XCTAssertEqual(read.snapshot.raw["unknown-owner"]?["orphan"], .string("preserved"))
        let closed = try journal!.entry(capture.operationID)
        XCTAssertNil(closed.tableRelationRetention)
        let proof = try XCTUnwrap(closed.inputs[AnyStructuralRelationValueContract.readbackRole])
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(proof["PropertySnapshot"]), read.snapshot.raw))
        mock.setValues(["any://other-space/concurrent"])
        let current = try await store!.readRelationValue(operationID: capture.operationID, policy: AnyNativePropertyPolicy())
        XCTAssertFalse(current.currentValueMatches); XCTAssertFalse(current.verifiedProvisional)
        XCTAssertEqual(current.historicalChangeID, committed.historicalChangeID)
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(journal!.entry(capture.operationID).inputs[AnyStructuralRelationValueContract.readbackRole]), proof))
        await store!.revokeAndDrain(); store = nil; journal = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        XCTAssertEqual(try reopened.entry(capture.operationID).state, "verified-provisional")
    }

    func testTableRelationCreditsShareOriginalGlobalCapacityAndColdChain() throws {
        let data = try TableRelationData(), capture = try data.tableCapture(), proposal = try data.tableProposal(capture)
        let parent = try TableRelationData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        try journal!.reserveTableRelation(objectID: data.object, operationID: capture.operationID,
            kind: AnyStructuralTableSourceContract.journalKind, request: capture.request)
        try journal!.bindInput(proposal, role: "complete-table", operationID: capture.operationID)
        let bound = try journal!.entry(capture.operationID)
        XCTAssertEqual(bound.tableRelationRetention?.rows.count, 9); XCTAssertNil(bound.assetRetention)
        journal = nil
        journal = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        XCTAssertEqual(try journal!.entry(capture.operationID).tableRelationRetention, bound.tableRelationRetention)
        try journal!.beginTableRelationDispatch(operationID: capture.operationID, role: "complete-table/status", input: XCTUnwrap(proposal["Input"]))
        XCTAssertEqual(try journal!.entry(capture.operationID).tableRelationRetention?.rows.count, 8)
        try journal!.observe(TableRelationData.errorEnvelope, role: "complete-table/status", operationID: capture.operationID)
        let retained = try journal!.entry(capture.operationID)
        XCTAssertEqual(retained.tableRelationRetention?.rows.count, 7)
        let credit = try XCTUnwrap(retained.tableRelationRetention?.reservedBytes)
        var refused = false
        for index in 1...40 {
            do { try journal!.reserve(objectID: "other-\(index)", operationID: String(format: "%064x", index),
                kind: "keyboard", request: .string(String(repeating: "q", count: 900_000))) }
            catch { refused = true; break }
        }
        XCTAssertTrue(refused)
        XCTAssertLessThanOrEqual(try TableRelationData.retainedBytes(parent) + credit, 32 << 20)
        journal = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        XCTAssertEqual(try reopened.entry(capture.operationID).tableRelationRetention, retained.tableRelationRetention)
        let ordinary = try reopened.entry(String(format: "%064x", 1))
        let encoded = try JSONDecoder().decode(AnyJSON.self, from: JSONEncoder().encode(ordinary))
        XCTAssertNil(encoded["assetRetention"]); XCTAssertNil(encoded["tableRelationRetention"])
        XCTAssertNil(encoded["reservedBytes"]); XCTAssertNil(encoded["reservedRecords"])
    }

    func testUnexpectedRelationACKPoisonsButRetainsExactPendingReservation() throws {
        let data = try TableRelationData(), capture = try data.relationCapture(), proposal = try data.relationProposal(capture)
        let parent = try TableRelationData.privateDirectory(); defer { try? FileManager.default.removeItem(at: parent) }
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        try journal!.reserveTableRelation(objectID: data.object, operationID: capture.operationID,
            kind: AnyStructuralRelationValueContract.journalKind, request: capture.request)
        try journal!.bindInput(proposal, role: "relation-value", operationID: capture.operationID)
        try journal!.beginTableRelationDispatch(operationID: capture.operationID, role: "relation-value/prepare", input: XCTUnwrap(proposal["Input"]))
        let before = try journal!.entry(capture.operationID)
        let oversized: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "result": .null,
            "error": .object(["kind": .string("native"), "message": .string(String(repeating: "x", count: 1 << 20)), "conflict": .null])])
        XCTAssertThrowsError(try journal!.observe(oversized, role: "relation-value/prepare", operationID: capture.operationID))
        XCTAssertThrowsError(try journal!.entry(capture.operationID)); journal = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: data.workspace, networkID: "network", parent: parent)
        let actual = try reopened.entry(capture.operationID)
        XCTAssertEqual(actual.state, "pending"); XCTAssertEqual(actual.observations.count, 0)
        XCTAssertEqual(actual.tableRelationRetention, before.tableRelationRetention)
        XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(actual.inputs["relation-value"]), proposal))
    }
    #endif
}

private struct TableRelationData: Sendable {
    static let account = "table-relation-client", run = String(repeating: "f", count: 64)
    let window: AnyJSON, read: AnyTorahQuoteRead, workspace: AnyTorahWorkspace
    let object: String, epoch: String, property: AnyNativePropertyKey
    let values = ["any://space/target", "any://space/target", "any://other-space/other"]
    init() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-rich-read", withExtension: "json"))
        let fixture = try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url))
        window = try XCTUnwrap(fixture["Window"])
        let editor = try XCTUnwrap(window["Editor"])
        workspace = try .init(accountID: Self.account, spaceID: editor.requireString("SpaceID"))
        object = try editor.requireString("ObjectID"); epoch = try editor.requireString("EpochCID")
        read = try .init(window, workspace: workspace, objectID: object, expectedEpoch: epoch)
        property = try .init(ownerID: "relations", propertyID: "links")
    }
    func tableCapture() throws -> AnyStructuralTableSourceCapture {
        let operation = try AnyStructuralTableSourceOperation(blockID: "table-native",
            sourceMarkdown: "| שָׁלוֹם e\u{301} | raw |\n| --- | --- |\n", replacementMarkdown: "| changed | 🌱 |\n| --- | --- |\n")
        return try .init(validating: AnyStructuralTableRelationContract.capture(contract: AnyStructuralTableSourceContract.contract,
            read: read, objectID: object, operationID: String(repeating: "a", count: 64), operation: operation.original))
    }
    func relationCapture() throws -> AnyStructuralRelationValueCapture {
        try .init(read: read, objectID: object, operation: AnyStructuralRelationValueOperation(property: property, values: values),
                  operationID: String(repeating: "b", count: 64))
    }
    private func nativeInput(request: AnyJSON, contract: String) -> [String: AnyJSON] {
        ["Contract": .string(contract), "Binding": .object(["StoreID": .string(String(repeating: "d", count: 64)),
            "AccountID": .string(Self.account), "SpaceID": .string(workspace.spaceID), "ObjectID": .string(object),
            "OperationID": request["OperationID"]!]), "EpochCID": .string(epoch), "SeedActivationCID": .string(read.editor.seedCID),
         "ExpectedSeedSHA256": .string(read.editor.seedSHA256), "ExpectedProjectionSHA256": request["ExpectedProjectionSHA256"]!,
         "ExpectedNativeParents": request["ExpectedNativeParents"]!]
    }
    func tableProposal(_ capture: AnyStructuralTableSourceCapture) throws -> AnyJSON {
        var native = nativeInput(request: capture.request, contract: AnyStructuralContract.service)
        let field: AnyJSON = .object(["Name": .string("text"), "Writer": .string("old-writer"), "Present": .bool(true),
            "Value": .string(Data([3, 7]).base64EncodedString())])
        let unknown: AnyJSON = .object(["Name": .string("future-field"), "Writer": .string("old-writer"), "Present": .bool(false),
            "Value": .string(Data([255, 0, 17]).base64EncodedString())])
        native["Group"] = .object(["Epoch": .string(epoch), "InverseOf": .string(""), "Kind": .string("edit"),
            "Guards": .array([.object(["ID": .string(capture.operation.blockID), "StateWriter": .string("old-writer"),
                "Whole": .bool(true), "Fields": .array([field, unknown])])]),
            "Writes": .array([.object(["ID": .string(capture.operation.blockID), "Field": .string("text"),
                "Present": .bool(true), "Value": .string(Data([3, 8]).base64EncodedString())])]),
            "Births": .null, "Consumes": .null, "Moves": .null])
        let input: AnyJSON = .object(["Contract": .string(AnyStructuralTableSourceContract.contract), "Operation": capture.operation.original,
            "Input": .object(native)])
        return .object(["Contract": .string(AnyStructuralTableSourceContract.contract), "Request": capture.request, "Input": input,
            "FocusID": .string(capture.operation.blockID), "CurrentStoreWriterCheckedAtCapture": .bool(true), "CurrentWriterLeaseGranted": .bool(false)])
    }
    func relationProposal(_ capture: AnyStructuralRelationValueCapture) throws -> AnyJSON {
        var input = nativeInput(request: capture.request, contract: AnyStructuralRelationValueContract.contract)
        // Exact null is comparison data, never a Swift dynamic-definition grant.
        let definition = Data(#"{"Id":"links","Kind":"array","Items":null,"Scope":"synced","XFormat":{"type":"relation"}}"#.utf8)
        input["Operation"] = capture.operation.original
        input["Comparison"] = .object(["ObjectRowSHA256": .string(String(repeating: "1", count: 64)), "OwnerKind": .string("collection"),
            "DefinitionCanonicalJSON": .string(definition.base64EncodedString()), "DefinitionSHA256": .string(AnyContentDigest.sha256(definition)),
            "DefinitionHeads": .object(["relations": .array([.string("definition-head")])]), "ValuePresent": .bool(false), "ValueCanonical": .null])
        return .object(["Contract": .string(AnyStructuralRelationValueContract.contract), "Request": capture.request, "Input": .object(input),
            "CurrentStoreWriterCheckedAtCapture": .bool(true), "CurrentWriterLeaseGranted": .bool(false)])
    }
    func result(_ proposal: AnyJSON, observed: Bool) throws -> AnyJSON {
        let relation = proposal["Contract"]?.string == AnyStructuralRelationValueContract.contract
        let input = try XCTUnwrap(relation ? proposal["Input"] : proposal["Input"]?["Input"])
        let record: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service),
            "Grammar": .string(relation ? AnyStructuralRelationValueContract.contract : AnyStructuralContract.grammar),
            "Binding": input["Binding"]!, "EpochCID": input["EpochCID"]!, "SeedActivationCID": input["SeedActivationCID"]!,
            "SeedSHA256": input["ExpectedSeedSHA256"]!, "ExpectedProjectionSHA256": input["ExpectedProjectionSHA256"]!,
            "ChangeID": .string("signed-change"), "RawSHA256": .string(String(repeating: "e", count: 64)),
            "PayloadSHA256": .string(String(repeating: "f", count: 64)), "NativeParents": input["ExpectedNativeParents"]!,
            "NativeRecordIDs": .array([.string(relation ? object : "signed-change")]),
            "State": .string(observed ? "stored-awaiting-current-read" : "prepared"), "NativeRecordObserved": .bool(observed),
            "CurrentWriterCheckedAtAdmission": .bool(true), "CandidateSemanticsCheckedAtAdmission": .bool(true),
            "CurrentWriterLeaseGranted": .bool(false), "ProjectionQualified": .bool(false), "GlobalConflictAcceptanceFinal": .bool(false)])
        return .object(["Contract": proposal["Contract"]!, "Record": record])
    }
    static let errorEnvelope: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "result": .null,
        "error": .object(["kind": .string("native"), "message": .string("opaque error, not an absence state"), "conflict": .null])])
    static func envelope(_ result: AnyJSON) -> AnyJSON {
        .object(["contract": .string(AnyStructuralContract.transport), "result": result, "error": .null])
    }
    static func capabilities(writes: Bool) -> [String: AnyJSON] {
        ["contract": .string(AnyStructuralContract.transport), "serviceContract": .string(AnyStructuralContract.service),
         "activationContract": .string(AnyStructuralContract.activation), "discoveryContract": .string(AnyStructuralContract.discovery),
         "keyboardContract": .string(AnyStructuralContract.keyboard), "groupGrammar": .string(AnyStructuralContract.grammar),
         "requiresExplicitEpoch": .bool(true), "inverse": .bool(true), "runtimeQualified": .bool(writes), "keyboardActivated": .bool(writes),
         "torahQuoteContract": .string(AnyTorahQuoteContract.contract), "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
         "torahQuoteServiceAvailable": .bool(true), "torahQuoteRuntimeQualified": .bool(false), "torahQuoteActivated": .bool(false),
         "completeTableSourceContract": .string(AnyStructuralTableSourceContract.contract),
         "completeTableSourceOperations": .array([.string("replace-source")]), "completeTableSourceWritableForms": .array([.string("any-markdown-table-v1")]),
         "completeTableSourceServiceAvailable": .bool(true), "completeTableSourceRuntimeQualified": .bool(writes), "completeTableSourceActivated": .bool(writes),
         "completeTableSourceCellEditing": .bool(false), "completeTableSourceRowColumnEditing": .bool(false), "completeTableSourceHeartTopologyEditing": .bool(false),
         "structuralRelationValueContract": .string(AnyStructuralRelationValueContract.contract),
         "structuralRelationValueOperations": .array([.string("set-relation-values")]), "structuralRelationValueWritableScopes": .array([.string("synced")]),
         "structuralRelationValueServiceAvailable": .bool(true), "structuralRelationValueRuntimeQualified": .bool(writes), "structuralRelationValueActivated": .bool(writes),
         "structuralRelationValueDefinitionEditing": .bool(false), "structuralRelationValueTargetLivenessVerified": .bool(false),
         "structuralRelationValueCrossObjectAtomic": .bool(false)]
    }
    static var globalCapabilities: AnyJSON {
        .object(["contract": .string("pinkha-torah-native-v1"), "nativeDocumentTypePolicy": .integer(1),
            "documentTypePolicy": .string(AnyNativeDocumentTypeProof.policy), "managedPlaintextDocuments": .integer(1),
            "managedDocumentBoundHTTP": .integer(1), "managedDocumentWorkspace": .integer(1), "managedDocumentCreation": .integer(2),
            "managedDocumentCreationResume": .integer(1), "managedDocumentLogicalIdentity": .integer(1),
            "currentWriterObjectCreate": .integer(1), "currentWriterBlockCreate": .integer(1)])
    }
    static func privateDirectory() throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("table-relation-sdk-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        return url
    }
    static func retainedBytes(_ parent: URL) throws -> Int {
        guard let paths = FileManager.default.enumerator(at: parent.appendingPathComponent("AnyStructuralEditingV1"),
            includingPropertiesForKeys: [.fileSizeKey]) else { return 0 }
        var total = 0
        for case let path as URL in paths where path.pathExtension == "json" {
            total += try path.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
        }
        return total
    }
}

private final class TableRelationHTTP: @unchecked Sendable {
    let data: TableRelationData, proposal: AnyJSON?, writes: Bool, port: Int
    private let lock = NSLock()
    private var drop: Bool?, reserved = false, stored = false, badStatus = false, wrongRun = false
    private var permission = true, revokeAfterWindow = false, opaqueSize = 0
    private var values: [String], phases: [String] = [], prepareInputs: [AnyJSON] = []
    private var reservations = 0, classifications = 0
    init(data: TableRelationData, proposal: AnyJSON?, writes: Bool) {
        self.data = data; self.proposal = proposal; self.writes = writes; values = data.values; port = TableRelationProtocol.nextPort()
    }
    func dropPrepare(beforeReservation: Bool) { lock.lock(); defer { lock.unlock() }; drop = beforeReservation }
    func failStatus(_ value: Bool) { lock.lock(); defer { lock.unlock() }; badStatus = value }
    func setWrongRun(_ value: Bool) { lock.lock(); defer { lock.unlock() }; wrongRun = value }
    func setOpaqueSize(_ value: Int) { lock.lock(); defer { lock.unlock() }; opaqueSize = value }
    func setValues(_ value: [String]) { lock.lock(); defer { lock.unlock() }; values = value }
    func setManagedPermission(_ value: Bool, revokeAfterWindow: Bool) {
        lock.lock(); defer { lock.unlock() }; permission = value; self.revokeAfterWindow = revokeAfterWindow
    }
    func snapshot() -> (phases: [String], prepareInputs: [AnyJSON], reservations: Int, classifications: Int) {
        lock.lock(); defer { lock.unlock() }; return (phases, prepareInputs, reservations, classifications)
    }
    func client() throws -> (AnyHTTPClient, URLSession) {
        TableRelationProtocol.install(self)
        let config = URLSessionConfiguration.ephemeral; config.protocolClasses = [TableRelationProtocol.self]
        let http = URLSession(configuration: config)
        let validated = try AnyHTTPClient(baseURL: URL(string: "http://127.0.0.1:\(port)")!, expectedAccountID: TableRelationData.account,
            authorization: AnyHTTPAuthorization(token: String(repeating: "c", count: 64)))
        return (AnyHTTPClient(testing: validated, session: http), http)
    }
    private func body(_ request: URLRequest) throws -> AnyJSON {
        let bytes: Data
        if let direct = request.httpBody { bytes = direct }
        else if let stream = request.httpBodyStream {
            stream.open(); defer { stream.close() }
            var result = Data(), buffer = [UInt8](repeating: 0, count: 4096)
            while true {
                let count = stream.read(&buffer, maxLength: buffer.count)
                guard count >= 0 else { throw AnyEngineError.writeUncertain }
                if count == 0 { break }; result.append(contentsOf: buffer.prefix(count))
                guard result.count <= 1 << 20 else { throw AnyEngineError.readLimit }
            }
            bytes = result
        } else { throw AnyEngineError.invalidOperation("missing test body") }
        return try JSONDecoder().decode(AnyJSON.self, from: bytes)
    }
    private func proof(target: Bool) -> AnyJSON {
        var fields: [String: AnyJSON] = ["contract": .string("pinkha-torah-native-v1"), "version": .integer(1),
            "policy": .string(AnyNativeDocumentTypeProof.policy), "spaceId": .string(data.workspace.spaceID), "typeId": .string("page"),
            "eligible": .bool(true), "canonicalEditorDataset": .string("editor_blocks"),
            "readiness": .object(["version": .integer(1), "state": .string("ready-local-snapshot"), "generation": .string(String(repeating: "2", count: 64))])]
        if target { fields["objectId"] = .string(data.object); fields["collections"] = .array([.string("relations")]); fields["canWrite"] = .bool(false) }
        return .object(fields)
    }
    func respond(_ request: URLRequest) throws -> (Data, [String: String]) {
        lock.lock(); defer { lock.unlock() }
        let path = request.url!.path, space = "/v1/spaces/\(data.workspace.spaceID)"
        let structural = "/v1/pinkha/bound/spaces/\(data.workspace.spaceID)/objects/\(data.object)/structural/"
        var headers = ["Content-Type": "application/json", "X-Any-Binding-Contract": AnyNativeAccountRunBinding.contract,
            "X-Any-Bound-Account-Id": TableRelationData.account,
            "X-Any-Bound-Run-Id": wrongRun ? String(repeating: "0", count: 64) : TableRelationData.run]
        let value: AnyJSON
        if path == "/v1/auth" { value = .object(["authorized": .bool(true), "accountId": .string(TableRelationData.account)]) }
        else if path == "/v1/health" { value = .object(["status": .string("ok"), "account": .string(TableRelationData.account), "startedAt": .string("table-relation-run")]) }
        else if path == "/v1/auth/engine-binding" {
            value = .object(["contract": .string(AnyNativeAccountRunBinding.contract), "accountId": .string(TableRelationData.account),
                "networkId": .string("network"), "runId": .string(TableRelationData.run)])
        } else if path == "/v1/pinkha/capabilities" { value = TableRelationData.globalCapabilities }
        else if path == structural + "capabilities" { value = .object(TableRelationData.capabilities(writes: writes)) }
        else if path == "/v1/pinkha/bound/spaces/\(data.workspace.spaceID)/managed-documents/\(data.object)" {
            classifications += 1
            value = .object(["objectId": .string(data.object), "spaceId": .string(data.workspace.spaceID), "managedPlaintext": .bool(permission)])
        } else if path == space + "/types" { value = .object(["types": .array([.object(["id": .string("page"), "name": .string("Page"), "builtIn": .bool(true)])])]) }
        else if path == space + "/collections" { value = .object(["collections": .array([.object(["id": .string("relations"), "name": .string("Relations")])])]) }
        else if path == space + "/pinkha/document-types/page" { value = proof(target: false) }
        else if path == space + "/pinkha/document-targets/\(data.object)" { value = proof(target: true) }
        else if path == space + "/properties/\(data.object)" {
            var unknown: [String: AnyJSON] = ["orphan": .string("preserved")]
            if opaqueSize > 0 { unknown["large"] = .string(String(repeating: "x", count: opaqueSize)) }
            value = .object(["record": .object(["id": .string(data.object), "spaceId": .string(data.workspace.spaceID),
                "any": .object(["type": .string("page"), "collections": .array([.string("relations")]), "name": .string("Native")]),
                "relations": .object(["links": .array(values.map(AnyJSON.string))]), "unknown-owner": .object(unknown),
                "_ver": .object(["*": .string("property-version")]), "_applySeq": .integer(1)])])
        } else if path == space + "/types/any/properties" || path == space + "/types/page/properties" {
            value = .object(["properties": .array([])])
        } else if path == space + "/collections/relations/properties" {
            value = .object(["properties": .array([.object(["id": .string("links"), "name": .string("Links"), "kind": .string("array"),
                "scope": .string("synced"), "items": .null, "xFormat": .object(["type": .string("relation")])])])])
        } else if path == structural + "torah-quote/read" {
            guard request.httpMethod == "POST" else { throw AnyEngineError.invalidOperation("read method") }
            let input = try body(request)
            guard input["ObjectID"]?.string == data.object, input["Contract"]?.string == AnyTorahQuoteContract.contract else {
                throw AnyEngineError.invalidOperation("read input")
            }
            phases.append("torah-quote/read")
            if revokeAfterWindow { permission = false }
            value = TableRelationData.envelope(data.window)
        } else {
            guard let proposal, path.hasPrefix(structural), request.httpMethod == "POST",
                  request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id") == TableRelationData.account,
                  request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id") == TableRelationData.run else {
                throw AnyEngineError.invalidOperation("unplanned test route")
            }
            let role = String(path.dropFirst(structural.count)), action = request.url!.lastPathComponent
            let family = proposal["Contract"]?.string == AnyStructuralRelationValueContract.contract ? "relation-value/" : "complete-table/"
            guard role == family + action else { throw AnyEngineError.invalidOperation("wrong test family") }
            phases.append(role)
            switch action {
            case "capture":
                guard try AnyStructuralContract.same(body(request), proposal["Request"]!) else { throw AnyEngineError.writeUncertain }
                value = TableRelationData.envelope(proposal)
            case "prepare", "commit", "status":
                let input = try body(request)
                guard try AnyStructuralContract.same(input, proposal["Input"]!) else { throw AnyEngineError.writeUncertain }
                if action == "status" {
                    value = !reserved || badStatus ? TableRelationData.errorEnvelope : TableRelationData.envelope(try data.result(proposal, observed: stored))
                } else if action == "prepare" {
                    prepareInputs.append(input); let lose = drop; drop = nil
                    if lose == true { throw URLError(.networkConnectionLost) }
                    if !reserved { reserved = true; reservations += 1 }
                    if lose == false { throw URLError(.networkConnectionLost) }
                    value = TableRelationData.envelope(try data.result(proposal, observed: stored))
                } else {
                    guard reserved else { throw AnyEngineError.writeUncertain }
                    stored = true; value = TableRelationData.envelope(try data.result(proposal, observed: true))
                }
            default: throw AnyEngineError.invalidOperation("unexpected test action")
            }
        }
        let bytes = try JSONEncoder().encode(value); headers["Content-Length"] = String(bytes.count)
        return (bytes, headers)
    }
}

private final class TableRelationProtocol: URLProtocol, @unchecked Sendable {
    private final class Registry: @unchecked Sendable {
        let lock = NSLock(); var port = 35_000; var fixtures: [Int: TableRelationHTTP] = [:]
    }
    private static let registry = Registry()
    static func nextPort() -> Int { registry.lock.lock(); defer { registry.lock.unlock() }; registry.port += 1; return registry.port }
    static func install(_ value: TableRelationHTTP) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[value.port] = value }
    static func remove(_ port: Int) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[port] = nil }
    private static func fixture(_ port: Int) -> TableRelationHTTP? { registry.lock.lock(); defer { registry.lock.unlock() }; return registry.fixtures[port] }
    override class func canInit(with request: URLRequest) -> Bool {
        guard let port = request.url?.port else { return false }
        return fixture(port) != nil
    }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        do {
            guard let url = request.url, let port = url.port, let fixture = Self.fixture(port) else { throw URLError(.badURL) }
            let (bytes, headers) = try fixture.respond(request)
            let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: bytes); client?.urlProtocolDidFinishLoading(self)
        } catch { client?.urlProtocol(self, didFailWithError: error) }
    }
    override func stopLoading() {}
}
