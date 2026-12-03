import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

#if DEBUG && canImport(Darwin)
private actor CreationOwnershipFault {
    let parent: URL
    var authorizations = 0
    var dispatches = 0
    init(parent: URL) { self.parent = parent }

    func authorize() throws {
        authorizations += 1
        if authorizations == 3 { try invalidate() }
    }

    func invalidate() throws {
        let root = parent.appendingPathComponent("AnyNativeCreationMetadataV1")
        let scopes = try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
        guard scopes.count == 1, let scope = scopes.first else {
            throw AnyNativeCreationError.journalUnavailable
        }
        try FileManager.default.removeItem(at: scope.appendingPathComponent("owner.lock"))
    }

    func didDispatch() { dispatches += 1 }
}

/// Tests the actual creation admission closures and a real protected journal.
/// The dispatch counter is a unit boundary, not a native RPC/peer acceptance.
@MainActor
final class AnyCreationDispatchOwnershipTests: XCTestCase {
    private func parent() throws -> URL {
        let result = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: result, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        return result
    }

    private func workspace() throws -> AnyTorahWorkspace {
        try .init(accountID: "custody-account", spaceID: "custody-space")
    }

    func testObjectDoesNotDispatchWhenAuthorizationInvalidatesJournal() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        let fault = CreationOwnershipFault(parent: parent)
        let plan = try AnyNativeObjectCreationIntent(workspace: workspace(),
            mutationID: String(repeating: "a", count: 32), typeID: "page",
            initialProperties: .object(["any": .object(["name": .string("retained")])]))
        let creator = AnyNativeObjectCreator(workspace: try workspace(), journal: journal,
            dispatch: { _, authorize in
                try await authorize()
                await fault.didDispatch()
                return "native-object"
            }, inspect: { _ in throw AnyNativeCreationError.writeUncertain })
        do {
            _ = try await creator.ensureObject(plan, authorize: { try await fault.authorize() })
            XCTFail("Invalid ownership cannot produce a creation result")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let dispatches = await fault.dispatches
        XCTAssertEqual(dispatches, 0, "Revalidate the reservation after the final authorization await")
        await journal.close()
    }

    func testBlockDoesNotDispatchWhenAuthorizationInvalidatesJournal() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        let fault = CreationOwnershipFault(parent: parent)
        let plan = try AnyNativeBlockCreationIntent(workspace: workspace(),
            mutationID: String(repeating: "b", count: 32), objectID: "document",
            type: "paragraph", text: "retained", position: "a")
        let creator = AnyNativeBlockCreator(workspace: try workspace(), journal: journal,
            dispatch: { _, authorize in
                try await authorize()
                await fault.didDispatch()
                return "native-block"
            }, inspect: { _, _ in throw AnyNativeCreationError.writeUncertain })
        do {
            _ = try await creator.ensureBlock(plan, authorize: { try await fault.authorize() })
            XCTFail("Invalid ownership cannot produce a creation result")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let dispatches = await fault.dispatches
        XCTAssertEqual(dispatches, 0, "Revalidate after target/caller authorization and before dispatch")
        await journal.close()
    }

    func testAttachmentDoesNotDispatchWhenConsentInvalidatesJournal() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        let fault = CreationOwnershipFault(parent: parent)
        let plan = try AnyNativeFileAttachmentIntent(workspace: workspace(),
            mutationID: String(repeating: "c", count: 32), objectID: "document", name: "retained.txt",
            mime: "text/plain", byteCount: 1, contentSHA256: AnyContentDigest.sha256(Data("x".utf8)))
        let creator = try AnyNativeFileAttachmentCreator(workspace: workspace(), journal: journal,
            upload: { _, _, validate, authorize, _ in
                try await validate()
                try await authorize()
                await fault.didDispatch()
                throw AnyNativeFileAttachmentError.writeUncertain
            }, inspect: { _, _, _ in throw AnyNativeFileAttachmentError.writeUncertain },
            digest: { _, _ in throw AnyNativeFileAttachmentError.writeUncertain })
        do {
            _ = try await creator.attach(plan, fileURL: parent.appendingPathComponent("not-read-by-unit-driver"),
                authorizeRead: {}, authorizeAttachment: { try await fault.invalidate() })
            XCTFail("Invalid ownership cannot produce an attachment result")
        } catch {}
        let dispatches = await fault.dispatches
        XCTAssertEqual(dispatches, 0, "Single-use consent cannot outlive the durable reservation owner")
        await journal.close()
    }
}
#endif
