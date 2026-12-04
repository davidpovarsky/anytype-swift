import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

final class ManagedExperimentalStructuralCapabilityTests: XCTestCase {
    private let policyKey = "managedExperimentalStructuralWriterPolicy"
    private let admittedKey = "managedExperimentalStructuralWriterAdmitted"
    private let contractsKey = "managedExperimentalStructuralWriterContracts"

    private func declaration(_ contracts: [AnyManagedStructuralWriterContract] = [.keyboard]) -> AnyJSON {
        .object([
            policyKey: .string(AnyManagedStructuralWriterPolicy.experimentalV1.rawValue),
            admittedKey: .bool(true), contractsKey: .array(contracts.map { .string($0.rawValue) }),
            "runtimeQualified": .bool(false), "keyboardActivated": .bool(false),
            "contract": .string(AnyStructuralContract.transport),
            "serviceContract": .string(AnyStructuralContract.service),
            "activationContract": .string(AnyStructuralContract.activation),
            "discoveryContract": .string(AnyStructuralContract.discovery),
            "keyboardContract": .string(AnyStructuralContract.keyboard),
            "groupGrammar": .string(AnyStructuralContract.grammar),
            "requiresExplicitEpoch": .bool(true), "inverse": .bool(true)
        ])
    }

    func testClosedCapabilityShapeAndAbsentLegacyDeclaration() throws {
        let absent = try AnyManagedExperimentalStructuralCapabilities(.object(["opaque": .string("retained")]))
        XCTAssertFalse(absent.declared); XCTAssertFalse(absent.admitted)
        XCTAssertEqual(absent.contracts, [])
        XCTAssertEqual(absent.original["opaque"], .string("retained"))
        let disabled = try AnyManagedExperimentalStructuralCapabilities(.object([
            policyKey: .string(""), admittedKey: .bool(false), contractsKey: .array([])]))
        XCTAssertTrue(disabled.declared); XCTAssertFalse(disabled.admitted)
        let selectedWithoutServices = try AnyManagedExperimentalStructuralCapabilities(.object([
            policyKey: .string(AnyManagedStructuralWriterPolicy.experimentalV1.rawValue),
            admittedKey: .bool(false), contractsKey: .array([])]))
        XCTAssertFalse(selectedWithoutServices.admitted)
        let base = try XCTUnwrap(declaration().object)
        var bad: [AnyJSON] = [.null]
        for key in [policyKey, admittedKey, contractsKey] {
            var missing = base; missing.removeValue(forKey: key); bad.append(.object(missing))
            var null = base; null[key] = .null; bad.append(.object(null))
        }
        let replacements: [(String, AnyJSON)] = [
            (policyKey, .string("unknown")), (policyKey, .string("")),
            (admittedKey, .string("true")), (admittedKey, .bool(false)),
            (contractsKey, .array([])),
            (contractsKey, .array([.string(AnyManagedStructuralWriterContract.rich.rawValue)])),
            (contractsKey, .array([.string(AnyManagedStructuralWriterContract.keyboard.rawValue), .string(AnyManagedStructuralWriterContract.keyboard.rawValue)])),
            (contractsKey, .array([.string(AnyManagedStructuralWriterContract.keyboard.rawValue), .string(AnyManagedStructuralWriterContract.relationValue.rawValue), .string(AnyManagedStructuralWriterContract.rich.rawValue)])),
            (contractsKey, .array([.string(AnyManagedStructuralWriterContract.keyboard.rawValue), .string("future-contract")]))
        ]
        for pair in replacements {
            var value = base; value[pair.0] = pair.1; bad.append(.object(value))
        }
        for value in bad { XCTAssertThrowsError(try AnyManagedExperimentalStructuralCapabilities(value)) }
    }

    func testCapturedSubsetCannotGainFamilyAndLiveAdmissionCanBeRemoved() throws {
        let value = declaration([.keyboard, .rich])
        let live = try AnyManagedExperimentalStructuralCapabilities(value)
        try live.requireFamily(.keyboard, captured: [.keyboard])
        try live.requireService(.keyboard)
        XCTAssertThrowsError(try live.requireFamily(.rich, captured: [.keyboard]))
        XCTAssertThrowsError(try live.requireService(.rich)) // New declaration does not replace the rich parser.
        let lostFamily = try AnyManagedExperimentalStructuralCapabilities(declaration())
        XCTAssertThrowsError(try lostFamily.requireFamily(.rich, captured: [.keyboard, .rich]))
        var off = try XCTUnwrap(value.object)
        off[admittedKey] = .bool(false); off[contractsKey] = .array([])
        XCTAssertThrowsError(try AnyManagedExperimentalStructuralCapabilities(.object(off))
            .requireFamily(.keyboard, captured: [.keyboard, .rich]))
        var promotedLegacy = try XCTUnwrap(value.object)
        promotedLegacy["runtimeQualified"] = .bool(true)
        XCTAssertThrowsError(try AnyManagedExperimentalStructuralCapabilities(.object(promotedLegacy))
            .requireFamily(.keyboard, captured: [.keyboard, .rich]))
        XCTAssertEqual(live.original["runtimeQualified"], .bool(false))
        XCTAssertEqual(live.original["keyboardActivated"], .bool(false))
    }

    func testClosedRouteFenceDoesNotTurnReadStatusOrUnrelatedOperationsIntoMutations() throws {
        for role in ["activation/capture", "activation/prepare", "activation/commit", "epoch/prepare",
                     "inverse/read", "inverse/capture", "torah-quote/capture", "torah-quote/prepare",
                     "torah-quote/commit", "complete-rich/future", "properties/set", "capture"] {
            XCTAssertThrowsError(try AnyManagedExperimentalStructuralRoute.mutationFamily(role))
        }
        for role in ["discover", "read", "group/status", "complete/status", "complete-rich/status",
                     "complete-rich/read", "torah-quote/read", "torah-quote/status",
                     "complete-rich/assets/status", "complete-rich/assets/reference/status",
                     "complete-rich/assets/reference/read", "complete-table/status", "relation-value/status"] {
            XCTAssertNil(try AnyManagedExperimentalStructuralRoute.mutationFamily(role))
        }
        XCTAssertEqual(try AnyManagedExperimentalStructuralRoute.mutationFamily("group/commit"), .keyboard)
        XCTAssertEqual(try AnyManagedExperimentalStructuralRoute.mutationFamily("complete-rich/assets/commit"), .assetAppend)
        XCTAssertEqual(try AnyManagedExperimentalStructuralRoute.mutationFamily("complete-rich/assets/reference/commit"), .assetReference)
        XCTAssertEqual(try AnyManagedExperimentalStructuralRoute.mutationFamily("complete-table/commit"), .tableSource)
        XCTAssertEqual(try AnyManagedExperimentalStructuralRoute.mutationFamily("relation-value/commit"), .relationValue)
    }
}
