#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
@testable import PinkhaAnyHost
import XCTest
@testable import PinkhaAnyOriginalEditor
import UnifiedDocumentsSDK

/// Observation-join DATA tests. The existing synthetic projection fixture uses
/// the original Host read parser; no account, native owner, transport, journal,
/// capability override, or authenticated provider is constructed by these cases.
@MainActor
final class ManagedAnyStructuralOperationProviderTests: XCTestCase {
    private let generation = UUID(uuidString: "fe202dd4-02c9-4f09-a9a5-26abe6d61f04")!
    private let startedAt = "synthetic-structural-binding-run"
    private let networkID = "synthetic-structural-binding-network"

    func testFullReferenceAndOwnerRunMustMatchBothModeObservations() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([fixture.block("p", position: "a")])
        let reference = fixture.reference
        let good = mode(reference, frontier: read.frontier)
        let foreignReferences = [
            try replacing(reference, accountID: "other-account"),
            try replacing(reference, workspaceID: "other-workspace"),
            try replacing(reference, spaceID: "other-space"),
            try replacing(reference, logicalID: UUID(uuidString: "faea958e-1edc-4126-9e6c-5a66b4fed108")!),
            try replacing(reference, nativeObjectID: "other-object")
        ]
        var mismatches = foreignReferences.map { mode($0, frontier: read.frontier) }
        mismatches.append(mode(reference, frontier: read.frontier,
            generation: UUID(uuidString: "caee9d65-68b6-4b14-b04e-f6b462787e59")!))
        mismatches.append(mode(reference, frontier: read.frontier, startedAt: startedAt + "-other"))
        for wrong in mismatches {
            for (before, after) in [(wrong, good), (good, wrong)] {
                XCTAssertThrowsError(try join(.current(read), before: before, after: after, reference: reference)) {
                    XCTAssertEqual($0 as? UnifiedDocumentFailure, .wrongOwner)
                }
            }
        }

        // Swift String equality normalizes these spellings; the host workspace
        // identity and the provider join must retain their distinct UTF-8 bytes.
        let nfd = try replacing(reference, workspaceID: "מקור/e\u{0301}")
        let nfc = try replacing(reference, workspaceID: "מקור/\u{00e9}")
        XCTAssertEqual(nfd.scope.workspaceID, nfc.scope.workspaceID)
        XCTAssertNotEqual(Data(nfd.scope.workspaceID.utf8), Data(nfc.scope.workspaceID.utf8))
        XCTAssertNotEqual(nfd, nfc)
        let exactMode = mode(nfd, frontier: read.frontier)
        let exact = try join(.current(read), before: exactMode, after: exactMode, reference: nfd)
        XCTAssertEqual(Data(exact.reference.scope.workspaceID.utf8), Data(nfd.scope.workspaceID.utf8))
        let normalizedMode = mode(nfc, frontier: read.frontier)
        for (before, after) in [(normalizedMode, exactMode), (exactMode, normalizedMode)] {
            XCTAssertThrowsError(try join(.current(read), before: before, after: after, reference: nfd)) {
                XCTAssertEqual($0 as? UnifiedDocumentFailure, .wrongOwner)
            }
        }

        // Matching observations cannot reinterpret the native read's own scope.
        for foreign in [try replacing(reference, spaceID: "other-space"),
                        try replacing(reference, nativeObjectID: "other-object")] {
            let observation = mode(foreign, frontier: read.frontier)
            XCTAssertThrowsError(try join(.current(read), before: observation, after: observation, reference: foreign)) {
                XCTAssertEqual($0 as? UnifiedDocumentFailure, .wrongOwner)
            }
        }
    }

    func testChangedOrInvalidFrontierWrongModeAndOpenOutcomesAreRefused() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([fixture.block("p", position: "a")])
        let reference = fixture.reference
        let good = mode(reference, frontier: read.frontier)
        let invalidFrontiers: [([String], AnyStructuralEditorError)] = [
            (["head-a", "new-head"], .staleInput),
            (["head-a", "head-a"], .invalidContract("observation frontier")),
            ([], .invalidContract("observation frontier")),
            ((0..<33).map { "head-\($0)" }, .invalidContract("observation frontier"))
        ]
        for (frontier, expected) in invalidFrontiers {
            let wrong = mode(reference, frontier: frontier)
            for (before, after) in [(wrong, good), (good, wrong)] {
                XCTAssertThrowsError(try join(.current(read), before: before, after: after, reference: reference)) {
                    XCTAssertEqual($0 as? AnyStructuralEditorError, expected)
                }
            }
        }
        let legacy = mode(reference, frontier: read.frontier, value: .legacy)
        for (before, after) in [(legacy, good), (good, legacy)] {
            XCTAssertThrowsError(try join(.current(read), before: before, after: after, reference: reference)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .unavailable)
            }
        }
        let operationID = String(repeating: "a", count: 64)
        let outcomes: [(AnyStructuralOperationState, AnyStructuralEditorError)] = [
            (.absent, .unavailable),
            (.pending(operationID: operationID, phase: "keyboard", read: nil), .unresolvedOperation),
            (.pending(operationID: "not-an-operation-digest", phase: "keyboard", read: read),
             .invalidContract("retained operation identity")),
            (.pending(operationID: operationID, phase: "", read: read),
             .invalidContract("retained operation identity")),
            (.conflict(operationID: operationID, outcome: .object(["Status": .string("conflict")]), read: read),
             .invalidContract("unexpected open outcome")),
            (.verifiedProvisional(operationID: operationID, changeID: "change", read: read,
                focusID: nil, focusUTF16: nil), .invalidContract("unexpected open outcome"))
        ]
        for (state, expected) in outcomes {
            XCTAssertThrowsError(try join(state, before: good, after: good, reference: reference)) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, expected)
            }
        }
    }

    func testCurrentAndPendingObservationsRetainFullOpaqueReadAndOriginalIntentIdentity() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([
            fixture.block("p", position: "a", text: "שָׁלוֹם 😀 e\u{0301}"),
            fixture.block("future", position: "b", type: "future-widget", style: .null)
        ])
        let observation = mode(fixture.reference, frontier: read.frontier)
        let operationID = String(repeating: "a", count: 64)
        let current = try join(.current(read), before: observation, after: observation, reference: fixture.reference)
        let pending = try join(.pending(operationID: operationID, phase: "keyboard", read: read),
            before: observation, after: observation, reference: fixture.reference)
        XCTAssertNil(current.pendingOperationID)
        XCTAssertNil(current.pendingPhase)
        XCTAssertEqual(pending.pendingOperationID, operationID)
        XCTAssertEqual(pending.pendingPhase, "keyboard")

        for result in [current, pending] {
            XCTAssertEqual(result.reference, fixture.reference)
            XCTAssertEqual(result.ownerGeneration, generation)
            XCTAssertEqual(Data(result.engineStartedAt.utf8), Data(startedAt.utf8))
            XCTAssertEqual(Data(result.networkID.utf8), Data(networkID.utf8))
            XCTAssertEqual(result.read.original, read.original)
            XCTAssertEqual(result.read.blocks.map(\.original), read.blocks.map(\.original))
            XCTAssertEqual(result.read.blocks.map(\.canonicalContent), [fixture.opaque, fixture.opaque])
            XCTAssertEqual(result.read.frontier, read.frontier)
            XCTAssertEqual(result.read.outcomes, read.outcomes)
            XCTAssertEqual(result.read.epochCID, read.epochCID)
            XCTAssertEqual(result.read.seedCID, read.seedCID)
            XCTAssertEqual(result.read.seedSHA256, read.seedSHA256)
            XCTAssertEqual(result.read.historySHA256, read.historySHA256)
            XCTAssertEqual(result.read.projectionSHA256, read.projectionSHA256)
            XCTAssertTrue(result.read.provisional)
            XCTAssertEqual(result.read.original["FutureDocumentField"]?["n"]?.integer,
                           9_007_199_254_740_993)
            let retainedText = try XCTUnwrap(result.read.blocks[0].original["FutureBlockField"]?["text"]?.string)
            XCTAssertEqual(Data(retainedText.utf8), Data("e\u{0301}".utf8))
        }
    }

    func testSameFrontierOrderDoesNotRewriteTheRetainedNativeRead() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([fixture.block("p", position: "a")])
        let reversed = Array(read.frontier.reversed())
        XCTAssertNotEqual(reversed, read.frontier)
        for (before, after) in [(reversed, read.frontier), (read.frontier, reversed), (reversed, reversed)] {
            let result = try join(.current(read), before: mode(fixture.reference, frontier: before),
                after: mode(fixture.reference, frontier: after), reference: fixture.reference)
            XCTAssertEqual(result.read.frontier, read.frontier)
            XCTAssertEqual(result.read.original, read.original)
            XCTAssertEqual(result.read.blocks.map(\.canonicalContent), [fixture.opaque])
        }
    }

    private func mode(_ reference: UnifiedDocumentReference, frontier: [String],
                      value: UnifiedDocumentEditorMode = .structuralRequired,
                      generation: UUID? = nil, startedAt: String? = nil) -> UnifiedDocumentEditorModeObservation {
        .init(document: reference, mode: value, nativeFrontier: frontier,
              engineStartedAt: startedAt ?? self.startedAt, ownerGeneration: generation ?? self.generation)
    }

    private func join(_ state: AnyStructuralOperationState,
                      before: UnifiedDocumentEditorModeObservation,
                      after: UnifiedDocumentEditorModeObservation,
                      reference: UnifiedDocumentReference) throws -> ManagedAnyStructuralReadObservation {
        try ManagedAnyStructuralOperationProvider.join(state: state, before: before, after: after,
            reference: reference, ownerGeneration: generation, engineStartedAt: startedAt, networkID: networkID)
    }

    private func replacing(_ reference: UnifiedDocumentReference,
                           accountID: String? = nil, workspaceID: String? = nil, spaceID: String? = nil,
                           logicalID: UUID? = nil, nativeObjectID: String? = nil) throws -> UnifiedDocumentReference {
        let scope = try UnifiedDocumentScope(accountID: accountID ?? reference.scope.accountID,
            workspaceID: workspaceID ?? reference.scope.workspaceID, spaceID: spaceID ?? reference.scope.spaceID)
        return try UnifiedDocumentReference(scope: scope, logicalID: logicalID ?? reference.logicalID,
            nativeObjectID: nativeObjectID ?? reference.nativeObjectID)
    }
}
#endif
