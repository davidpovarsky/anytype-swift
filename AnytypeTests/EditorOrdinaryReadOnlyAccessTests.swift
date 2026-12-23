import Foundation
import ProtobufMessages
import Services
import UIKit
import XCTest
import PinkhaKit
@testable import Anytype

/// Opens through the ordinary `buildStateModel` route with the ACTUAL documents
/// provider, BaseDocument, view model, account manager and owner. Only the Heart
/// open/close calls are substituted, so no real Heart RPC is qualified here.
@MainActor
final class EditorOrdinaryReadOnlyAccessTests: XCTestCase {
    private var accounts: AccountManager!
    private var users: OrdinaryReadOnlyUsers!
    private var lifecycle: OrdinaryReadOnlyLifecycle!

    override func setUp() async throws {
        try await super.setUp()
        let accounts = AccountManager()
        accounts.account = try Self.account("account-a")
        let users = OrdinaryReadOnlyUsers("account-a")
        let lifecycle = OrdinaryReadOnlyLifecycle()
        self.accounts = accounts
        self.users = users
        self.lifecycle = lifecycle
        Container.shared.manager.push()
        Container.shared.accountManager.register { accounts }
        Container.shared.basicUserInfoStorage.register { users }
        Container.shared.objectLifecycleService.register { lifecycle }
        Container.shared.pinkhaBootstrapService.register { OrdinaryReadOnlyBootstrap() }
        // Fresh providers: a cached singleton would keep the original lifecycle service.
        Container.shared.documentsProvider.register { DocumentsProvider() }
        Container.shared.openedDocumentProvider.register { OpenedDocumentsProvider() }
    }

    override func tearDown() async throws {
        await lifecycle.gate.open()
        Container.shared.manager.pop()
        accounts = nil
        users = nil
        lifecycle = nil
        try await super.tearDown()
    }

    // MARK: - Availability

    func testOwnerAppearsOnlyAfterTheDocumentOpened() async throws {
        lifecycle.gate = OrdinaryReadOnlyGate()
        let state = makeState()
        XCTAssertTrue(state.model.document is BaseDocument)
        state.model.viewDidLoad()
        await lifecycle.gate.waitUntilEntered()
        XCTAssertFalse(state.model.document.isOpened)
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)

        await lifecycle.gate.open()
        let owner = try await boundOwner(state)
        XCTAssertTrue(state.model.document.isOpened)
        XCTAssertTrue(owner.isReadOnly)
        XCTAssertNoThrow(try owner.validateDocument(state.model.document))
    }

    func testFailedOpenLeavesNoOwner() async throws {
        lifecycle.failOpen = true
        let state = makeState()
        state.model.viewDidLoad()
        try await wait { state.model.showCommonOpenError }
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)
    }

    func testAccountChangedWhileOpeningLeavesNoOwner() async throws {
        lifecycle.gate = OrdinaryReadOnlyGate()
        let state = makeState()
        let document = state.model.document
        let access = EditorOrdinaryReadOnlyAccess(data: Self.data, document: document)
        await lifecycle.gate.waitUntilEntered()
        try switchAccount(to: "account-b")
        await lifecycle.gate.open()
        try await document.open()
        access.bind(to: state.model)
        XCTAssertTrue(document.isOpened)
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)
    }

    // MARK: - Retirement

    func testCloseRetiresTheOwnerBeforeTheCloseRequestSuspends() async throws {
        let state = makeState()
        state.model.viewDidLoad()
        let owner = try await boundOwner(state)
        var retiredDuringClose = false
        lifecycle.onClose = { retiredDuringClose = owner.isRetired }

        try await state.model.document.close()

        XCTAssertTrue(retiredDuringClose)
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)
        await assertRejected { _ = try await self.read(owner, names: ["ObjectShow"]) }
    }

    func testAccountChangeRetiresTheOwnerAndTheSameAccountCannotReviveIt() async throws {
        let state = makeState()
        state.model.viewDidLoad()
        let owner = try await boundOwner(state)

        try switchAccount(to: "account-b")
        XCTAssertTrue(owner.isRetired)
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)

        try switchAccount(to: "account-a")
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)
        await assertRejected { _ = try await self.read(owner, names: ["ObjectShow"]) }
    }

    func testReleasingTheAccessRetiresTheOwnerAndLetsAnAdmittedReadDrain() async throws {
        // This model's own access never binds because its viewDidLoad does not run.
        let state = makeState()
        let document = state.model.document
        try await document.open()
        var access: EditorOrdinaryReadOnlyAccess? = .init(data: Self.data, document: document)
        access?.bind(to: state.model)
        let owner = try XCTUnwrap(state.model.pinkhaOriginalWriteOwner)

        let gate = OrdinaryReadOnlyGate()
        let running = Task { @MainActor in
            try await owner.performRead(contextId: Self.data.objectId, spaceId: Self.data.spaceId,
                                        rpcNames: ["ObjectShow"]) { await gate.wait() }
        }
        await gate.waitUntilEntered()
        XCTAssertEqual(owner.pendingOperationCount, 1)

        access = nil
        XCTAssertTrue(owner.isRetired)
        XCTAssertNil(state.model.pinkhaOriginalWriteOwner)
        XCTAssertFalse(owner.isDrained)

        await gate.open()
        let result = await running.result
        XCTAssertThrowsError(try result.get())
        XCTAssertTrue(owner.isDrained)
    }

    // MARK: - Read-only authority

    func testOnlyTheConsumersReadRequestsAreAdmitted() async throws {
        let state = makeState()
        state.model.viewDidLoad()
        let owner = try await boundOwner(state)
        let allowed: Set<String> = [
            "ObjectShow", "ObjectSearch", "ObjectSearchWithMeta",
            "HistoryGetVersions", "HistoryShowVersion", "HistoryDiffVersions"
        ]
        XCTAssertEqual(EditorOrdinaryReadOnlyAccess.rpcNames, allowed)
        // Naming a write in performRead must not widen the original allow-list.
        let writes: Set<String> = ["BlockTextSetText", "ObjectSetDetails", "ObjectCreate", "HistorySetVersion"]

        let admitted = try await read(owner, names: allowed.union(writes))

        XCTAssertEqual(admitted, allowed)
        XCTAssertFalse(owner.isRetired)
        XCTAssertTrue(owner.isDrained)
    }

    func testEveryWriteEntryPointIsRefusedAndReadingStillWorks() async throws {
        let state = makeState()
        state.model.viewDidLoad()
        let owner = try await boundOwner(state)
        let objectID = Self.data.objectId, spaceID = Self.data.spaceId
        let child = try owner.childSourceBinding()
        XCTAssertTrue(child.isReadOnly)

        await assertUnqualified {
            try await owner.performMutation(contextId: objectID) { XCTFail("Entered a write") }
        }
        await assertUnqualified {
            try await owner.performMutation(spaceId: spaceID) { XCTFail("Entered a write") }
        }
        await assertUnqualified {
            try await owner.performDocumentAction(contextId: objectID, requiredPermissions: [.editDetails]) {
                XCTFail("Entered a write")
            }
        }
        await assertUnqualified {
            try await owner.withExclusiveRead(contextId: objectID, spaceId: spaceID, rpcNames: ["ObjectShow"]) {
                XCTFail("Claimed that ordinary edits drained")
            }
        }
        await assertUnqualified {
            try await child.performOperation(rpcNames: ["ObjectShow"]) { XCTFail("A child regained write authority") }
        }
        await assertUnqualified { _ = try owner.scheduleMutation(contextId: objectID) }
        await assertUnqualified {
            _ = try owner.scheduleDocumentAction(contextId: objectID, requiredPermissions: [.editDetails])
        }
        await assertUnqualified { try owner.performSynchronousOperation { XCTFail("Entered a write") } }

        XCTAssertEqual(owner.pendingOperationCount, 0)
        let admitted = try await read(owner, names: ["ObjectShow"])
        XCTAssertEqual(admitted, ["ObjectShow"])
    }

    /// The saves pass the read-only gate but keep every original check: this fixture
    /// has no participant, so the document itself is not editable.
    func testNamedSavesStillNeedAnEditableDocument() async throws {
        let state = makeState()
        state.model.viewDidLoad()
        let owner = try await boundOwner(state)
        for save in EditorDocumentAuthoringSave.allCases {
            XCTAssertTrue(owner.allows(save))
            do {
                try await owner.performAuthoringSave(save, contextId: Self.data.objectId) { XCTFail("Entered a write") }
                XCTFail("Expected a refusal")
            } catch {
                XCTAssertEqual(error as? EditorDocumentWriteError, .rejected(.notEditable))
            }
        }
        XCTAssertEqual(owner.pendingOperationCount, 0)
    }

    func testNamedSavesListExactlyTheirNativeCalls() {
        let reads: Set<String> = ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"]
        XCTAssertEqual(EditorDocumentAuthoringSave.studyBoard.rpcNames,
                       reads.union(["BlockListSetFields", "ObjectSetDetails"]))
        XCTAssertEqual(EditorDocumentAuthoringSave.footnote.rpcNames,
                       reads.union(["AppGetVersion", "BlockCreate"]))
        // Neither save may ever replace text that the user is typing.
        for save in EditorDocumentAuthoringSave.allCases {
            XCTAssertFalse(save.rpcNames.contains("BlockTextSetText"))
        }
    }

    func testAuthoringCanReadButCannotEditOrExport() async throws {
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let state = makeState()
        let window = UIWindow(windowScene: scene)
        window.rootViewController = state.viewController
        window.isHidden = false
        defer {
            window.isHidden = true
            window.rootViewController = nil
        }
        state.viewController.loadViewIfNeeded()
        let owner = try await boundOwner(state)
        let authoring = PinkhaAuthoringController(
            editor: state.viewController, windowID: scene.session.persistentIdentifier)

        XCTAssertTrue(authoring.nativeOwner === owner)
        XCTAssertNoThrow(try authoring.authorizeRead())
        XCTAssertFalse(authoring.canEdit)
        // This exact refusal precedes the permission check, so a writable document gets it too.
        XCTAssertThrowsError(try authoring.authorizeWrite()) {
            XCTAssertEqual($0 as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch))
        }
        XCTAssertThrowsError(try authoring.finishEditingForExport()) {
            guard case PinkhaNativeExportSnapshot.Failure.unavailableDocument = $0 else {
                return XCTFail("Unexpected export refusal: \($0)")
            }
        }
    }

    // MARK: - Fixture

    private static let data = EditorPageObject(objectId: "ordinary-object", spaceId: "ordinary-space")

    private static func account(_ id: String) throws -> AccountData {
        var value = Anytype_Model_Account()
        value.id = id
        value.status.statusType = .active
        value.info.accountSpaceID = "ordinary-space"
        value.info.techSpaceID = "ordinary-tech-space"
        return try value.asModel()
    }

    private func switchAccount(to id: String) throws {
        users.usersId = id
        accounts.account = try Self.account(id)
    }

    private func makeState() -> EditorPageViewState {
        EditorPageModuleAssembly().buildStateModel(
            data: Self.data, output: nil, showHeader: false, torahSession: nil)
    }

    private func boundOwner(_ state: EditorPageViewState) async throws -> EditorDocumentWriteOwner {
        try await wait { state.model.pinkhaOriginalWriteOwner != nil }
        return try XCTUnwrap(state.model.pinkhaOriginalWriteOwner)
    }

    /// Returns the names whose native dispatch the owner would really admit.
    private func read(_ owner: EditorDocumentWriteOwner, names: Set<String>) async throws -> Set<String> {
        try await owner.performRead(contextId: Self.data.objectId, spaceId: Self.data.spaceId, rpcNames: names) {
            let binding = try XCTUnwrap(InvocationDispatchContext.binding)
            var admitted: Set<String> = []
            for name in names where (try? await binding.validateForOperation(named: name)) != nil {
                admitted.insert(name)
            }
            return admitted
        }
    }

    private func assertUnqualified(_ body: () async throws -> Void,
                                   file: StaticString = #filePath, line: UInt = #line) async {
        do {
            try await body()
            XCTFail("Expected a refusal", file: file, line: line)
        } catch {
            XCTAssertEqual(error as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch), file: file, line: line)
        }
    }

    private func assertRejected(_ body: () async throws -> Void,
                                file: StaticString = #filePath, line: UInt = #line) async {
        do {
            try await body()
            XCTFail("Expected a refusal", file: file, line: line)
        } catch {
            guard case EditorDocumentWriteError.rejected = error else {
                return XCTFail("Unexpected error: \(error)", file: file, line: line)
            }
        }
    }

    private func wait(_ condition: () -> Bool,
                      file: StaticString = #filePath, line: UInt = #line) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !condition() {
            guard clock.now < deadline else {
                XCTFail("Timed out", file: file, line: line)
                throw CancellationError()
            }
            await Task.yield()
        }
    }
}

private final class OrdinaryReadOnlyUsers: BasicUserInfoStorageProtocol, @unchecked Sendable {
    var usersId: String
    var analyticsId: String?
    init(_ id: String) { usersId = id }
    func cleanUserIdAfterLogout() { usersId = "" }
}

private struct OrdinaryReadOnlyBootstrap: PinkhaSpaceBootstrapServiceProtocol {
    func bootstrapSpace(spaceId: String) async throws -> PinkhaSpaceManifest { throw CancellationError() }
    func manifest(forSpaceId spaceId: String) -> PinkhaSpaceManifest? { nil }
    func isBootstrapped(spaceId: String) -> Bool { false }
}

private actor OrdinaryReadOnlyGate {
    private var opened: Bool
    private var entered = false
    private var waiting: [CheckedContinuation<Void, Never>] = []
    private var entering: [CheckedContinuation<Void, Never>] = []

    init(opened: Bool = false) { self.opened = opened }

    func wait() async {
        entered = true
        entering.forEach { $0.resume() }
        entering.removeAll()
        guard !opened else { return }
        await withCheckedContinuation { waiting.append($0) }
    }

    func waitUntilEntered() async {
        guard !entered else { return }
        await withCheckedContinuation { entering.append($0) }
    }

    func open() {
        opened = true
        waiting.forEach { $0.resume() }
        waiting.removeAll()
    }
}

/// Substitutes only the Heart open/close calls; everything above them is original.
private final class OrdinaryReadOnlyLifecycle: ObjectLifecycleServiceProtocol, @unchecked Sendable {
    @MainActor var onClose: (() -> Void)?
    var failOpen = false
    var gate = OrdinaryReadOnlyGate(opened: true)

    func open(contextId: String, spaceId: String) async throws -> ObjectViewModel {
        await gate.wait()
        if failOpen { throw CancellationError() }
        var root = Anytype_Model_Block()
        root.id = contextId
        root.content = .smartblock(.init())
        var view = ObjectViewModel()
        view.rootID = contextId
        view.blocks = [root]
        return view
    }

    func openForPreview(contextId: String, spaceId: String) async throws -> ObjectViewModel {
        try await open(contextId: contextId, spaceId: spaceId)
    }

    func close(contextId: String, spaceId: String) async throws {
        await MainActor.run { onClose?() }
    }
}
