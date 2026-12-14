import XCTest
import Foundation
import Services
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf
@testable import Anytype

@MainActor
final class HomepagePickerServiceOutcomeTests: XCTestCase {

    func testOriginalThreeChoicesCreateThenSetTheReturnedObject() async throws {
        let choices: [(HomepagePickerOption, ObjectTypeUniqueKey)] = [
            (.object(.chat), .chatDerived), (.object(.page), .page), (.object(.collection), .collection)
        ]
        for (option, expectedType) in choices {
            let object = details()
            let probe = HomepageOriginalServicesProbe(details: object)
            let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
            let result = try await service.createHomepage(spaceId: "space-A", option: option)
            guard case .object(let returned) = result else { return XCTFail("Missing original object") }
            XCTAssertEqual(returned, object)
            let calls = await probe.snapshot()
            XCTAssertEqual(calls.events, ["create", "set"])
            XCTAssertEqual(calls.creates.count, 1)
            let call = try XCTUnwrap(calls.creates.first)
            XCTAssertEqual(call.type, expectedType)
            XCTAssertEqual(call.space, "space-A")
            XCTAssertFalse(call.deleteEmpty)
            XCTAssertFalse(call.selectType)
            XCTAssertFalse(call.selectTemplate)
            XCTAssertTrue(call.originIsNone)
            XCTAssertNil(call.template)
            XCTAssertEqual(call.context, "")
            XCTAssertEqual(call.contextRef, "")
            XCTAssertEqual(call.additionalCount, 0)
            XCTAssertEqual(calls.homepages.map(\.space), ["space-A"])
            XCTAssertEqual(calls.homepages.map(\.value), [object.id])
        }
    }

    func testCreationFailureDoesNotSetHomeOrInventAnObject() async {
        let probe = HomepageOriginalServicesProbe(details: details(), creationError: HomepageOriginalServicesError.creation)
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        do {
            _ = try await service.createHomepage(spaceId: "space-A", option: .object(.page))
            XCTFail("Expected original creation failure")
        } catch {
            XCTAssertEqual(error as? HomepageOriginalServicesError, .creation)
            XCTAssertFalse(error is HomepageCreationFailure)
        }
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["create"])
        XCTAssertTrue(calls.homepages.isEmpty)
    }

    func testHomepageFailureRetainsCompleteOriginalObjectAndRawRequestSpace() async {
        let space = "space-e\u{301}"
        let object = details(space: space)
        let cause = NSError(domain: "HomepageOriginalOutcomeTests", code: 74,
                            userInfo: [NSLocalizedDescriptionKey: "Original setting failure"])
        let probe = HomepageOriginalServicesProbe(details: object, homepageError: cause)
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        do {
            _ = try await service.createHomepage(spaceId: space, option: .object(.collection))
            XCTFail("An unconfirmed setting must not return homepage success")
        } catch let failure as HomepageCreationFailure {
            XCTAssertEqual(failure.createdObject, object)
            XCTAssertEqual(Array(failure.spaceId.utf8), Array(space.utf8))
            XCTAssertEqual(Array(failure.createdObject.spaceId.utf8), Array(space.utf8))
            XCTAssertTrue((failure.underlyingError as NSError) === cause)
            XCTAssertEqual(failure.localizedDescription, cause.localizedDescription)
        } catch {
            XCTFail("The original created object was discarded: \(error)")
        }
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["create", "set"])
        XCTAssertEqual(calls.creates.count, 1)
        XCTAssertEqual(calls.homepages.count, 1)
    }

    func testCancellationFromSettingHomeRetainsTheCreatedObject() async {
        let object = details()
        let probe = HomepageOriginalServicesProbe(details: object, homepageError: CancellationError())
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        do {
            _ = try await service.createHomepage(spaceId: "space-A", option: .object(.page))
            XCTFail("Expected the original cancellation error")
        } catch let failure as HomepageCreationFailure {
            XCTAssertEqual(failure.createdObject, object)
            XCTAssertTrue(failure.underlyingError is CancellationError)
        } catch {
            XCTFail("Cancellation discarded the original created object")
        }
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["create", "set"])
    }

    func testSettingWidgetsFailureDoesNotClaimObjectCreation() async {
        let probe = HomepageOriginalServicesProbe(details: details(), homepageError: HomepageOriginalServicesError.setting)
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        do {
            try await service.setHomepage(spaceId: "space-A", homepage: .widgets)
            XCTFail("Expected original setting failure")
        } catch {
            XCTAssertEqual(error as? HomepageOriginalServicesError, .setting)
            XCTAssertFalse(error is HomepageCreationFailure)
        }
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["set"])
        XCTAssertTrue(calls.creates.isEmpty)
        XCTAssertEqual(calls.homepages.map(\.value), [SpaceHomepage.widgets.rawValue])
    }

    func testMissingCreatedIdentityNeverWritesHomepage() async {
        let original = details()
        let incomplete = [
            ObjectDetails(id: "", values: original.values),
            ObjectDetails(id: original.id, values: original.values.filter { $0.key != "spaceId" })
        ]
        for object in incomplete {
            await assertRejectedCreatedObject(object, requestSpace: "space-A")
        }
    }

    func testForeignOrNormalizedEquivalentSpaceNeverWritesHomepage() async {
        await assertRejectedCreatedObject(details(space: "space-B"), requestSpace: "space-A")
        let requested = "space-\u{E9}"
        let returned = "space-e\u{301}"
        XCTAssertEqual(requested, returned, "Swift String equality normalizes these distinct identifiers")
        XCTAssertNotEqual(Array(requested.utf8), Array(returned.utf8))
        await assertRejectedCreatedObject(details(space: returned), requestSpace: requested)
    }

    func testOriginalConsumerRetainsUnqualifiedReturnWithoutCompletingHome() async {
        let object = details(space: "space-B")
        let probe = HomepageOriginalServicesProbe(details: object)
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        var completions = 0
        let model = HomepageCreatePickerViewModel(spaceId: "space-A", service: service) { _ in
            completions += 1
        }
        model.selectedOption = .object(.page)
        model.presentationDidAppear()
        do {
            try await model.onCreate()
            XCTFail("A foreign creation return must not complete Home")
        } catch let failure as HomepageCreationFailure {
            XCTAssertEqual(failure.createdObject, object)
        } catch {
            XCTFail("The original creation return was discarded: \(error)")
        }
        XCTAssertEqual(model.phase, .uncertain)
        XCTAssertEqual(model.notice, .unexpectedResult)
        XCTAssertEqual(model.creationFailure?.createdObject, object)
        XCTAssertNil(model.actualResult)
        XCTAssertEqual(completions, 0)
        XCTAssertFalse(model.dismiss)
        XCTAssertFalse(model.canSubmit)
        try? await model.onCreate()
        try? await model.onNotNow()
        model.closeWithoutChangingHomepage()
        XCTAssertTrue(model.dismiss)
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["create"])
        XCTAssertEqual(calls.creates.count, 1)
        XCTAssertTrue(calls.homepages.isEmpty)
        XCTAssertEqual(completions, 0)
    }

    private func assertRejectedCreatedObject(_ object: ObjectDetails, requestSpace: String) async {
        let probe = HomepageOriginalServicesProbe(details: object)
        let service = HomepagePickerService(objectActionsService: probe, workspaceService: probe)
        do {
            _ = try await service.createHomepage(spaceId: requestSpace, option: .object(.page))
            XCTFail("An unqualified creation return must not reach the Home write")
        } catch let failure as HomepageCreationFailure {
            XCTAssertEqual(failure.createdObject, object)
            XCTAssertEqual(Array(failure.spaceId.utf8), Array(requestSpace.utf8))
        } catch {
            XCTFail("The original creation return was discarded: \(error)")
        }
        let calls = await probe.snapshot()
        XCTAssertEqual(calls.events, ["create"])
        XCTAssertEqual(calls.creates.count, 1)
        XCTAssertEqual(calls.creates.first?.space, requestSpace)
        XCTAssertTrue(calls.homepages.isEmpty)
    }

    private func details(space: String = "space-A") -> ObjectDetails {
        ObjectDetails(id: "created-home", values: [
            "spaceId": Google_Protobuf_Value(stringValue: space),
            "name": Google_Protobuf_Value(stringValue: "בית מדרש"),
            "customPreservedField": Google_Protobuf_Value(stringValue: "original\npayload")
        ])
    }
}

private enum HomepageOriginalServicesError: Error, Equatable { case creation, setting, unexpectedMethod }

private actor HomepageOriginalServicesProbe: ObjectActionsServiceProtocol, WorkspaceServiceProtocol {
    struct CreateCall: Sendable {
        let type: ObjectTypeUniqueKey
        let space: String
        let deleteEmpty: Bool
        let selectType: Bool
        let selectTemplate: Bool
        let originIsNone: Bool
        let template: String?
        let context: String
        let contextRef: String
        let additionalCount: Int
    }
    struct HomepageCall: Sendable { let space: String; let value: String }
    struct Snapshot: Sendable {
        let events: [String]
        let creates: [CreateCall]
        let homepages: [HomepageCall]
    }
    private let details: ObjectDetails
    private let creationError: (any Error)?
    private let homepageError: (any Error)?
    private var events: [String] = []
    private var creates: [CreateCall] = []
    private var homepages: [HomepageCall] = []

    init(details: ObjectDetails, creationError: (any Error)? = nil, homepageError: (any Error)? = nil) {
        self.details = details
        self.creationError = creationError
        self.homepageError = homepageError
    }

    func snapshot() -> Snapshot { Snapshot(events: events, creates: creates, homepages: homepages) }

    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey, shouldDeleteEmptyObject: Bool,
                      shouldSelectType: Bool, shouldSelectTemplate: Bool, spaceId: String,
                      origin: ObjectOrigin, templateId: String?, createdInContext: String,
                      createdInContextRef: String, additionalDetails: [BundledDetails]) async throws -> ObjectDetails {
        events.append("create")
        creates.append(CreateCall(type: typeUniqueKey, space: spaceId, deleteEmpty: shouldDeleteEmptyObject,
                                  selectType: shouldSelectType, selectTemplate: shouldSelectTemplate,
                                  originIsNone: origin == .none, template: templateId,
                                  context: createdInContext, contextRef: createdInContextRef,
                                  additionalCount: additionalDetails.count))
        if let creationError { throw creationError }
        return details
    }

    func setHomepage(spaceId: String, homepage: String) async throws {
        events.append("set")
        homepages.append(HomepageCall(space: spaceId, value: homepage))
        if let homepageError { throw homepageError }
    }

    func delete(objectIds: [String]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setArchive(objectIds: [String], _ isArchived: Bool) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func updateLayout(contextID: String, value: Int) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func duplicate(objectId: String) async throws -> String { throw HomepageOriginalServicesError.unexpectedMethod }
    func applyTemplate(objectId: String, templateId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setObjectSetType(objectId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setObjectCollectionType(objectId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func setSource(objectId: String, source: [String]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func undo(objectId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func redo(objectId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String, position: Anytype_Model_Block.Position) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String, spaceId: String) async throws -> ObjectDetails { throw HomepageOriginalServicesError.unexpectedMethod }
    func installObjects(spaceId: String, objectIds: [String]) async throws -> [String] { throw HomepageOriginalServicesError.unexpectedMethod }
    func installObject(spaceId: String, objectId: String) async throws -> ObjectDetails { throw HomepageOriginalServicesError.unexpectedMethod }
    func createSpace(name: String, iconOption: Int, accessType: SpaceAccessType, useCase: UseCase, withChat: Bool, spaceType: SpaceType) async throws -> WorkspaceCreateResponse { throw HomepageOriginalServicesError.unexpectedMethod }
    func createOneToOneSpace(oneToOneIdentity: String, metadataKey: String) async throws -> String { throw HomepageOriginalServicesError.unexpectedMethod }
    func workspaceOpen(spaceId: String, withChat: Bool) async throws -> AccountInfo { throw HomepageOriginalServicesError.unexpectedMethod }
    func workspaceSetDetails(spaceId: String, details: [WorkspaceSetDetails]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func workspaceExport(spaceId: String, path: String) async throws -> String { throw HomepageOriginalServicesError.unexpectedMethod }
    func deleteSpace(spaceId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func inviteView(cid: String, key: String) async throws -> SpaceInviteView { throw HomepageOriginalServicesError.unexpectedMethod }
    func join(spaceId: String, cid: String, key: String, networkId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func joinCancel(spaceId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func generateInvite(spaceId: String, inviteType: InviteType?, permissions: InvitePermissions?, shareWithinSpace: Bool) async throws -> SpaceInvite { throw HomepageOriginalServicesError.unexpectedMethod }
    func changeInvite(spaceId: String, permissions: InvitePermissions) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func revokeInvite(spaceId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func stopSharing(spaceId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func makeSharable(spaceId: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func getCurrentInvite(spaceId: String) async throws -> SpaceInvite { throw HomepageOriginalServicesError.unexpectedMethod }
    func requestApprove(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func requestDecline(spaceId: String, identity: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func participantPermissionsChange(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func participantRemove(spaceId: String, identity: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func participantsAdd(spaceId: String, identities: [String], permissions: ParticipantPermissions) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func leaveApprove(spaceId: String, identity: String) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func pushNotificationSetSpaceMode(spaceId: String, mode: SpacePushNotificationsMode) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func pushNotificationResetIds(spaceId: String, chatIds: [String]) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
    func pushNotificationSetChatMode(spaceId: String, chatIds: [String], mode: SpacePushNotificationsMode) async throws { throw HomepageOriginalServicesError.unexpectedMethod }
}
