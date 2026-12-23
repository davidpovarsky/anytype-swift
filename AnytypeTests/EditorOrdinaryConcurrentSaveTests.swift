#if DEBUG && targetEnvironment(simulator) && PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import AnytypeCore
import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Types and saves at the same time against the ACTUAL Heart, in a disposable local
/// account. The ordinary typing route has no owner, so nothing orders it against the
/// study board and footnote saves; this is the proof that neither side loses anything.
/// Run on a simulator without an account: TEST_RUNNER_PINKHA_DISPOSABLE_HEART=1.
@MainActor
final class EditorOrdinaryConcurrentSaveTests: XCTestCase {
    private static let keystrokes = 200
    private static let saves = 25

    func testTypingWhileSavingLosesNothing() async throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["PINKHA_DISPOSABLE_HEART"] == "1",
                          "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let page = try await makeDisposablePage()
        let state = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        state.model.viewDidLoad()
        let document = state.model.document
        try await wait("owner") { state.model.pinkhaOriginalWriteOwner != nil && document.permissions.canEditBlocks }
        let owner = try XCTUnwrap(state.model.pinkhaOriginalWriteOwner)
        XCTAssertTrue(owner.isReadOnly)
        let typing = BlockActionHandler(
            document: document, markupChanger: BlockMarkupChanger(),
            service: BlockActionService(
                documentId: page.objectId, modelsHolder: EditorMainItemModelsHolder(),
                cursorManager: EditorCursorManager(focusSubjectHolder: FocusSubjectsHolder())))
        let typed = try await addBlock("start", to: page)
        let anchored = try await addBlock("before word after", to: page)
        try await wait("blocks") {
            document.infoContainer.get(id: typed) != nil && document.infoContainer.get(id: anchored) != nil
        }
        let store = AnytypePinkhaResearchMetadataStore(document: document, writeOwner: owner)
        let research = try PinkhaResearchRepository(spaceID: page.spaceId, objectID: page.objectId, store: store,
                                                    associations: AnytypeTorahAssociationRepository())

        // 1. Only the named saves write, and only through their own calls.
        await assertRefused { try await owner.performMutation(contextId: page.objectId) {} }
        await assertRefused {
            // Naming an edition uses this same store directly, outside any save.
            try await store.compareAndSet(blockID: page.objectId, key: "pinkha.authoring.test.v1",
                                          expected: nil, replacement: "x")
        }
        for save in EditorDocumentAuthoringSave.allCases {
            await assertRefused {
                try await owner.performAuthoringSave(save, contextId: page.objectId) {
                    _ = try await ClientCommands.blockTextSetText(.with {
                        $0.contextID = page.objectId
                        $0.blockID = typed
                        $0.text = "overwritten"
                    }).invoke()
                }
            }
        }

        // 2. Questions on the very block that is being typed in.
        var questions = Set<UUID>()
        var savesDuringTyping = 0
        var isTyping = true
        let typingRun = Task { @MainActor in
            defer { isTyping = false }
            for index in 1...Self.keystrokes {
                try await typing.changeText(
                    NSAttributedString(string: Self.line(index)).sendable(), blockId: typed)
            }
        }
        // 3. A footnote mark on text that moves underneath it must fail or land, never revert text.
        let markRun = Task { @MainActor in
            var landed = 0
            for _ in 0..<10 {
                if await self.mark(typed, in: page, owner: owner) { landed += 1 }
            }
            return landed
        }
        for index in 0..<Self.saves {
            let question = try PinkhaOpenQuestion(
                spaceID: page.spaceId, objectID: page.objectId,
                blockID: index.isMultiple(of: 2) ? typed : anchored, text: "קושיה \(index)")
            try await owner.performAuthoringSave(.studyBoard, contextId: page.objectId) {
                try await research.addQuestion(question)
            }
            questions.insert(question.id)
            if isTyping { savesDuringTyping += 1 }
        }
        try await typingRun.value
        let marksDuringTyping = await markRun.value
        XCTAssertGreaterThan(savesDuringTyping, 0, "Nothing overlapped, so this run proves nothing")

        // 4. A complete footnote on still text.
        let landed = await mark(anchored, in: page, owner: owner)
        XCTAssertTrue(landed)
        let note = try await owner.performAuthoringSave(.footnote, contextId: page.objectId) {
            try await Container.shared.blockService().add(
                contextId: page.objectId, targetId: typed,
                info: .empty(content: .text(.plain("הערה", contentType: .text))), position: .bottom)
        }
        try await verify(page, typed: typed, anchored: anchored, note: note, questions: questions, research: research)

        // 5. The same after closing and opening the document again.
        try await document.close()
        // A closed document object never opens again, and the provider still caches this one.
        // A relaunched app starts with an empty cache, so the test must too.
        Container.shared.documentsProvider.reset()
        Container.shared.openedDocumentProvider.reset()
        let reopened = EditorPageModuleAssembly().buildStateModel(
            data: page, output: nil, showHeader: false, torahSession: nil)
        reopened.model.viewDidLoad()
        XCTAssertFalse(reopened.model.document === document)
        try await wait("reopened owner") { reopened.model.pinkhaOriginalWriteOwner != nil }
        let secondStore = AnytypePinkhaResearchMetadataStore(
            document: reopened.model.document, writeOwner: reopened.model.pinkhaOriginalWriteOwner)
        let second = try PinkhaResearchRepository(spaceID: page.spaceId, objectID: page.objectId, store: secondStore,
                                                  associations: AnytypeTorahAssociationRepository())
        try await verify(page, typed: typed, anchored: anchored, note: note, questions: questions, research: second)
        print("CONCURRENT_SAVE_DONE keystrokes=\(Self.keystrokes) questions=\(questions.count) "
              + "savesDuringTyping=\(savesDuringTyping) marksLandedDuringTyping=\(marksDuringTyping)")
        try await reopened.model.document.close()
        _ = try await ClientCommands.accountStop(.with { $0.removeData = true }).invoke()
    }

    // MARK: - Steps

    private static func line(_ index: Int) -> String {
        "הקלדה \(index) " + String(repeating: "א", count: index % 40)
    }

    private func verify(_ page: EditorPageObject, typed: String, anchored: String, note: String,
                        questions: Set<UUID>, research: PinkhaResearchRepository) async throws {
        let blocks = try await nativeBlocks(page)
        XCTAssertEqual(blocks[typed]?.text.text, Self.line(Self.keystrokes))
        XCTAssertEqual(blocks[anchored]?.text.text, "before word after")
        XCTAssertEqual(blocks[anchored]?.text.marks.marks.filter { $0.type == .link }.count, 1)
        XCTAssertEqual(blocks[note]?.text.text, "הערה")
        let saved = try await research.questions()
        XCTAssertEqual(Set(saved.map(\.id)), questions)
        XCTAssertEqual(saved.count, Self.saves)
    }

    /// Marks the first word of the block's current native text; false means it was refused.
    private func mark(_ blockID: String, in page: EditorPageObject, owner: EditorDocumentWriteOwner) async -> Bool {
        do {
            let text = try await nativeBlocks(page)[blockID]?.text.text ?? ""
            let word = (text as NSString).range(of: String(text.prefix { $0 != " " }))
            let anchor = try PinkhaSemanticTextAnchor(spaceID: page.spaceId, objectID: page.objectId)
            let lease = try PinkhaNativeReadLifetime.shared.lease(forOpenedSpaceID: page.spaceId)
            let service = AnytypeHeartSemanticAnchorService()
            try await owner.performAuthoringSave(.footnote, contextId: page.objectId) { @MainActor in
                let pending = try await service.prepareVisibleSelection(
                    anchor: anchor, blockID: blockID, visibleText: text, selection: word, lease: lease)
                _ = try await service.apply(pending)
            }
            return true
        } catch {
            print("CONCURRENT_SAVE_MARK_REFUSED \(error)")
            return false
        }
    }

    private func makeDisposablePage() async throws -> EditorPageObject {
        Container.shared.serverConfigurationStorage().setupCurrentConfiguration(config: .localOnly)
        let auth = Container.shared.authService()
        let mnemonic = try await auth.createWallet()
        try Container.shared.seedService().saveSeed(mnemonic)
        _ = try await auth.createAccount(name: "Concurrent save", iconOption: 1, imagePath: "")
        let spaceID = try await Container.shared.workspaceService().createSpace(
            name: "Concurrent save", iconOption: 1, accessType: .private,
            useCase: .none, withChat: false, spaceType: .regular).spaceID
        _ = try await Container.shared.activeSpaceManager().setActiveSpace(spaceId: spaceID)
        _ = try await ClientCommands.workspaceOpen(.with { $0.spaceID = spaceID }).invoke()
        let page = try await Container.shared.objectActionsService().createObject(
            name: "Trial", typeUniqueKey: .page, shouldDeleteEmptyObject: false, shouldSelectType: false,
            shouldSelectTemplate: false, spaceId: spaceID, origin: .none, templateId: nil)
        return EditorPageObject(objectId: page.id, spaceId: spaceID)
    }

    private func addBlock(_ value: String, to page: EditorPageObject) async throws -> String {
        let block = Anytype_Model_Block.with {
            $0.restrictions = .init()
            $0.text = .with {
                $0.text = value
                $0.style = .paragraph
            }
        }
        return try await ClientCommands.blockCreate(.with {
            $0.contextID = page.objectId
            $0.targetID = "header"
            $0.position = .bottom
            $0.block = block
        }).invoke().blockID
    }

    private func nativeBlocks(_ page: EditorPageObject) async throws -> [String: Anytype_Model_Block] {
        let view = try await ClientCommands.objectShow(.with {
            $0.contextID = page.objectId
            $0.objectID = page.objectId
            $0.spaceID = page.spaceId
        }).invoke().objectView
        return Dictionary(uniqueKeysWithValues: view.blocks.map { ($0.id, $0) })
    }

    private func assertRefused(_ body: () async throws -> Void, line: UInt = #line) async {
        do {
            try await body()
            XCTFail("Expected a refusal", line: line)
        } catch {
            XCTAssertEqual(error as? EditorDocumentWriteError, .rejected(.unqualifiedDispatch), line: line)
        }
    }

    private func wait(_ label: String, _ condition: () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(30))
        while !condition() {
            guard clock.now < deadline else {
                XCTFail("Timed out: \(label)")
                throw CancellationError()
            }
            await Task.yield()
        }
    }
}
#endif
