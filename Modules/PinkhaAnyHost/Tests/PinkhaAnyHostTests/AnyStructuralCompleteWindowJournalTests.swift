import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

final class AnyStructuralCompleteWindowJournalTests: XCTestCase {
    /// Original protected file custody only. No native operation is sent, no
    /// envelope is built and observe is never called. Local conflict metadata
    /// below is a journal control, not a native outcome or ACK.
    func testOriginalColdBoundariesAndTerminalHistoryStayImmutable() throws {
        #if DEBUG && canImport(Darwin)
        let corpus = try NativeStructuralCompleteVectorCorpus()
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(
            "pro02-complete-journal-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        var completed = false
        defer {
            if completed && testRun?.failureCount == 0 {
                try? FileManager.default.removeItem(at: parent)
            } else {
                print("Complete-window component journal retained: " + parent.path)
            }
        }
        for item in corpus.cases {
            let caseParent = parent.appendingPathComponent(item.rootKind, isDirectory: true)
            try FileManager.default.createDirectory(at: caseParent, withIntermediateDirectories: false,
                attributes: [.posixPermissions: 0o700])
            let workspace = try AnyTorahWorkspace(accountID: item.binding.requireString("AccountID"),
                spaceID: item.binding.requireString("SpaceID"))
            let objectID = try item.binding.requireString("ObjectID")
            let operationID = try item.binding.requireString("OperationID")
            let request = try item.value("request")
            let proposal = try item.value("proposal")
            let requestBytes = try completeVectorJSONBytes(request)
            let proposalBytes = try completeVectorJSONBytes(proposal)
            let kind = AnyStructuralCompleteWindowContract.contract
            // The exporter contains no networkID. This explicit local-only
            // protected file scope is NOT a native network binding or grant.
            let network = "component-custody-" + corpus.gateInputSHA256
            func reopen() throws -> AnyStructuralIntentJournal {
                try .openForTesting(workspace: workspace, networkID: network, parent: caseParent)
            }
            var journal: AnyStructuralIntentJournal? = try reopen()
            try journal!.reserve(objectID: objectID, operationID: operationID, kind: kind, request: request)
            weak var firstOwner = journal
            journal = nil
            XCTAssertNil(firstOwner, "Cold open must reacquire the original lock after releasing its owner")
            journal = try reopen()
            let captured = try journal!.entry(operationID)
            XCTAssertEqual(captured.kind, kind)
            XCTAssertEqual(captured.state, "captured")
            XCTAssertEqual(captured.operationID, operationID)
            XCTAssertEqual(try completeVectorJSONBytes(captured.request), requestBytes)
            XCTAssertTrue(captured.inputs.isEmpty)
            XCTAssertTrue(captured.observations.isEmpty)

            try journal!.reserve(objectID: objectID, operationID: operationID, kind: kind, request: request)
            for foreignKind in ["keyboard", AnyTorahQuoteContract.contract] {
                XCTAssertThrowsError(try journal!.reserve(objectID: objectID, operationID: operationID,
                    kind: foreignKind, request: request)) {
                    XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
                }
            }
            let changedInner = try completeVectorReplacing(XCTUnwrap(request["Request"]), "DraftText",
                with: .string("different local DATA"))
            let changedRequest = try completeVectorReplacing(request, "Request", with: changedInner)
            XCTAssertThrowsError(try journal!.reserve(objectID: objectID, operationID: operationID,
                kind: kind, request: changedRequest)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
            }
            // Bind the WHOLE original proposal, not merely proposal.Input.
            try journal!.bindInput(proposal, role: "complete-window", operationID: operationID)
            try journal!.bindInput(proposal, role: "complete-window", operationID: operationID)
            let originalFocus = try XCTUnwrap(proposal["FocusUTF16"]?.integer)
            let changedProposal = try completeVectorReplacing(proposal, "FocusUTF16",
                with: .integer(originalFocus == 0 ? 1 : 0))
            XCTAssertThrowsError(try journal!.bindInput(changedProposal, role: "complete-window", operationID: operationID)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
            }
            try journal!.mark("pending", operationID: operationID)
            weak var boundOwner = journal
            journal = nil
            XCTAssertNil(boundOwner)
            journal = try reopen()
            let bound = try XCTUnwrap(journal!.unresolved(objectID: objectID))
            XCTAssertEqual(bound.operationID, operationID)
            XCTAssertEqual(bound.kind, kind)
            XCTAssertEqual(bound.state, "pending")
            XCTAssertEqual(Set(bound.inputs.keys), Set(["complete-window"]))
            XCTAssertEqual(try completeVectorJSONBytes(bound.request), requestBytes)
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(bound.inputs["complete-window"])), proposalBytes)
            XCTAssertTrue(bound.observations.isEmpty, "This component has received no native HTTP observation")

            // A disallowed additional role fails original append validation.
            // That failure poisons this in-memory owner, so release it before
            // checking the unchanged durable prefix through a genuine reopen.
            XCTAssertThrowsError(try journal!.bindInput(proposal, role: "group", operationID: operationID)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .journalUnavailable)
            }
            journal = nil
            journal = try reopen()
            let afterRefusal = try journal!.entry(operationID)
            XCTAssertEqual(afterRefusal.state, "pending")
            XCTAssertEqual(Set(afterRefusal.inputs.keys), Set(["complete-window"]))
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(afterRefusal.inputs["complete-window"])), proposalBytes)
            XCTAssertTrue(afterRefusal.observations.isEmpty)

            // Explicit LOCAL terminal decision, never a signed/native outcome.
            try journal!.mark("conflict", operationID: operationID)
            journal = nil
            journal = try reopen()
            let terminal = try journal!.entry(operationID)
            XCTAssertEqual(terminal.state, "conflict")
            XCTAssertNil(try journal!.unresolved(objectID: objectID))
            XCTAssertTrue(terminal.observations.isEmpty)
            XCTAssertThrowsError(try journal!.mark("pending", operationID: operationID)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
            }
            journal = nil
            journal = try reopen()
            let final = try journal!.entry(operationID)
            XCTAssertEqual(final.state, "conflict")
            XCTAssertEqual(try completeVectorJSONBytes(final.request), requestBytes)
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(final.inputs["complete-window"])), proposalBytes)
            XCTAssertTrue(final.observations.isEmpty)
            journal = nil
        }
        completed = true
        #else
        throw NativeStructuralCompleteVectorFailure.genuineDarwinJournalRequired
        #endif
    }
}
