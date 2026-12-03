import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

final class NativeTorahQuoteJournalTests: XCTestCase {
    /// Original protected journal custody only. The native gate qualifies the
    /// supplied receipt; this method does not construct an HTTP ACK, exercise
    /// Store delivery validation, grant authority, or claim an OS-process gate.
    func testFirstIntentAndACKRemainImmutableAcrossProtectedReopen() throws {
        #if DEBUG && canImport(Darwin)
        let corpus = try NativeTorahVectorCorpus()
        let request = try corpus.value("captureRequest")
        let input = try corpus.retainedInput()
        let binding = try XCTUnwrap(input["Binding"])
        let workspace = try AnyTorahWorkspace(accountID: binding.requireString("AccountID"),
            spaceID: binding.requireString("SpaceID"))
        let objectID = try binding.requireString("ObjectID")
        let operationID = try binding.requireString("OperationID")
        let prepared = try corpus.value("prepared")
        let stored = try corpus.value("stored")
        let preparedRecord = try XCTUnwrap(prepared["Receipt"]?["Record"])
        let storedRecord = try XCTUnwrap(stored["Receipt"]?["Record"])
        XCTAssertEqual(preparedRecord["Contract"], .string(AnyTorahQuoteContract.contract))
        XCTAssertEqual(preparedRecord["Grammar"], .string(AnyTorahQuoteContract.contract))
        XCTAssertEqual(preparedRecord["NativeRecordObserved"], .bool(false))
        XCTAssertEqual(storedRecord["NativeRecordObserved"], .bool(true))
        XCTAssertEqual(preparedRecord["ChangeID"], storedRecord["ChangeID"])
        XCTAssertEqual(prepared["Receipt"]?["InputSHA256"], stored["Receipt"]?["InputSHA256"])
        XCTAssertEqual(prepared["Receipt"]?["SourceSHA256"], stored["Receipt"]?["SourceSHA256"])
        let originalIDs = try XCTUnwrap(preparedRecord["NativeRecordIDs"]?.array)
        XCTAssertEqual(originalIDs.count, 2)
        let finalID = try XCTUnwrap(originalIDs.last)
        XCTAssertEqual(prepared["Receipt"]?["FinalBlockID"], finalID)
        XCTAssertEqual(stored["Receipt"]?["FinalBlockID"], finalID)
        XCTAssertEqual(storedRecord["NativeParents"], input["Compound"]?["Baseline"]?["NativeParents"])

        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(
            "pro02-torah-journal-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        var completed = false
        defer {
            if completed && testRun?.failureCount == 0 {
                try? FileManager.default.removeItem(at: parent)
            } else {
                // Only this synthetic journal path is emitted; no native DB,
                // key, credential, account token or source body is logged.
                print("Torah component journal retained for diagnosis: " + parent.path)
            }
        }

        var journal: AnyStructuralIntentJournal? = try .openForTesting(
            workspace: workspace, networkID: corpus.networkID, parent: parent)
        try journal!.reserve(objectID: objectID, operationID: operationID,
            kind: AnyTorahQuoteContract.contract, request: request)
        try journal!.bindInput(input, role: "torah-quote", operationID: operationID)
        try journal!.observe(prepared, role: "torah-quote/prepare", operationID: operationID)
        try journal!.observe(stored, role: "torah-quote/commit", operationID: operationID)
        try journal!.mark("pending", operationID: operationID)
        weak var originalOwner = journal
        journal = nil
        XCTAssertNil(originalOwner, "Reopen must reacquire the original journal lock after the old owner is released")

        journal = try .openForTesting(workspace: workspace, networkID: corpus.networkID, parent: parent)
        let restored = try XCTUnwrap(journal!.unresolved(objectID: objectID))
        XCTAssertEqual(restored.operationID, operationID)
        XCTAssertEqual(restored.kind, AnyTorahQuoteContract.contract)
        XCTAssertEqual(restored.state, "pending")
        XCTAssertEqual(try torahVectorJSONBytes(restored.request), try torahVectorJSONBytes(request))
        XCTAssertEqual(try torahVectorJSONBytes(XCTUnwrap(restored.inputs["torah-quote"])), try torahVectorJSONBytes(input))
        XCTAssertEqual(restored.observations.map(\.role), ["torah-quote/prepare", "torah-quote/commit"])
        XCTAssertEqual(try torahVectorJSONBytes(restored.observations[0].body), try torahVectorJSONBytes(prepared))
        XCTAssertEqual(try torahVectorJSONBytes(restored.observations[1].body), try torahVectorJSONBytes(stored))

        // Replaying the same intent/input is harmless. Different DATA under
        // the same operation cannot replace either original value.
        try journal!.reserve(objectID: objectID, operationID: operationID,
            kind: AnyTorahQuoteContract.contract, request: request)
        try journal!.bindInput(input, role: "torah-quote", operationID: operationID)
        let changedRequest = try torahVectorReplacing(request, "QuoteUTF8",
            with: .string(Data("synthetic changed input".utf8).base64EncodedString()))
        XCTAssertThrowsError(try journal!.reserve(objectID: objectID, operationID: operationID,
            kind: AnyTorahQuoteContract.contract, request: changedRequest)) {
            XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
        }
        let compound = try XCTUnwrap(input["Compound"])
        let newDirection = compound["QuoteDirection"] == .string("natural") ? "rightToLeft" : "natural"
        let changedInput = try torahVectorReplacing(input, "Compound", with:
            torahVectorReplacing(compound, "QuoteDirection", with: .string(newDirection)))
        XCTAssertThrowsError(try journal!.bindInput(changedInput, role: "torah-quote", operationID: operationID)) {
            XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
        }

        // A newly RECEIVED contradictory response is evidence and must remain
        // appended. The journal does not itself decide whether it is an ACK.
        // This deliberate DATA mutation is not a genuine native observation.
        let receipt = try XCTUnwrap(stored["Receipt"])
        let contradictory = try torahVectorReplacing(stored, "Receipt", with:
            torahVectorReplacing(receipt, "Record", with:
                torahVectorReplacing(storedRecord, "ChangeID", with: .string("synthetic-contradictory-received-change"))))
        try journal!.observe(contradictory, role: "torah-quote/status", operationID: operationID)
        journal = nil
        journal = try .openForTesting(workspace: workspace, networkID: corpus.networkID, parent: parent)
        let withEvidence = try journal!.entry(operationID)
        XCTAssertEqual(withEvidence.state, "pending")
        XCTAssertEqual(withEvidence.observations.count, 3)
        XCTAssertEqual(try torahVectorJSONBytes(withEvidence.request), try torahVectorJSONBytes(request))
        XCTAssertEqual(try torahVectorJSONBytes(XCTUnwrap(withEvidence.inputs["torah-quote"])), try torahVectorJSONBytes(input))
        XCTAssertEqual(try torahVectorJSONBytes(withEvidence.observations[0].body), try torahVectorJSONBytes(prepared))
        XCTAssertEqual(try torahVectorJSONBytes(withEvidence.observations[1].body), try torahVectorJSONBytes(stored))
        XCTAssertEqual(try torahVectorJSONBytes(withEvidence.observations[2].body), try torahVectorJSONBytes(contradictory))
        journal = nil

        // Corrupt ONLY the last record in this owned synthetic directory,
        // replacing an old observation while leaving its previous-hash link
        // intact. Original load must reject the rewritten historical prefix.
        let root = parent.appendingPathComponent("AnyStructuralEditingV1", isDirectory: true)
        let scopes = try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
        XCTAssertEqual(scopes.count, 1)
        let scope = try XCTUnwrap(scopes.first)
        let records = try FileManager.default.contentsOfDirectory(at: scope, includingPropertiesForKeys: nil)
            .filter { $0.lastPathComponent.range(of: #"^[0-9]{6}\.json$"#, options: .regularExpression) != nil }
            .sorted { $0.lastPathComponent < $1.lastPathComponent }
        let last = try XCTUnwrap(records.last)
        let record = try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: last))
        let entry = try XCTUnwrap(record["entry"])
        var observations = try XCTUnwrap(entry["observations"]?.array)
        observations[0] = try torahVectorReplacing(observations[0], "body", with: contradictory)
        let rewritten = try torahVectorReplacing(record, "entry", with:
            torahVectorReplacing(entry, "observations", with: .array(observations)))
        let file = try FileHandle(forWritingTo: last)
        do {
            try file.truncate(atOffset: 0)
            try file.write(contentsOf: torahVectorJSONBytes(rewritten))
            try file.synchronize(); try file.close()
        } catch { try? file.close(); throw error }
        XCTAssertThrowsError(try AnyStructuralIntentJournal.openForTesting(
            workspace: workspace, networkID: corpus.networkID, parent: parent))
        completed = true
        #else
        // Deliberate failure, never a no-op or skipped Linux substitute for
        // original Darwin protected file custody.
        throw NativeTorahVectorFailure.genuineDarwinJournalRequired
        #endif
    }
}
