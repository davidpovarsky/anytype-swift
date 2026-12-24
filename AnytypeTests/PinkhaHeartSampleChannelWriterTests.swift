#if DEBUG && targetEnvironment(simulator) && PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import AnytypeCore
import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import XCTest
@testable import Anytype

/// Writes the sample channel with the ACTUAL Heart in a disposable local account, then reads it back
/// through the same code the editor, the footnotes and the study board use.
/// Run on a simulator without an account: TEST_RUNNER_PINKHA_DISPOSABLE_HEART=1.
/// TEST_RUNNER_PINKHA_SAMPLE_KEEP=1 keeps the account, to open the channel in the app afterwards.
@MainActor
final class PinkhaHeartSampleChannelWriterTests: XCTestCase {
    func testWritesALinkedChannelTheEditorCanRead() async throws {
        let environment = ProcessInfo.processInfo.environment
        try XCTSkipUnless(environment["PINKHA_DISPOSABLE_HEART"] == "1", "Needs a disposable simulator")
        try XCTSkipUnless(Container.shared.accountManager().account.id.isEmpty, "This simulator already has an account")
        let fixture = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .appendingPathComponent("Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Fixtures/PinkhaSampleChannelPilot.json")
        let channel = try PinkhaSampleChannel.decode(Data(contentsOf: fixture))
        let (spaceID, manifest) = try await makeDisposableSpace(name: channel.title)

        let ids = try await PinkhaHeartSampleChannelWriter().write(channel, spaceID: spaceID, manifest: manifest)
        XCTAssertEqual(Set(ids.keys), Set(channel.documents.map(\.key)))
        Container.shared.documentsProvider.reset()
        Container.shared.openedDocumentProvider.reset()

        for document in channel.documents {
            let id = try XCTUnwrap(ids[document.key])
            let state = EditorPageModuleAssembly().buildStateModel(
                data: EditorPageObject(objectId: id, spaceId: spaceID), output: nil, showHeader: false, torahSession: nil)
            state.model.viewDidLoad()
            let open = state.model.document
            try await wait("\(document.key) editor") {
                state.model.pinkhaOriginalWriteOwner != nil && open.permissions.canEditBlocks
            }
            let owner = try XCTUnwrap(state.model.pinkhaOriginalWriteOwner)
            XCTAssertEqual(open.details?.name, document.title)
            if document.kind != .page {
                XCTAssertEqual(open.details?.type, manifest.registeredDocumentTypes[document.kind.rawValue])
            }

            // Text, order and footnotes, as the export and the footnote list see them.
            let snapshot = try await PinkhaNativeExportSnapshot.whenSaved {
                try await PinkhaNativeExportSnapshot.capture(document: open, nativeOwner: owner)
            }
            let notes = try PinkhaFootnoteProjection(snapshot: snapshot)
            let wantedNotes = document.blocks.flatMap { $0.notes ?? [] }
            XCTAssertEqual(notes.issues, [])
            XCTAssertEqual(notes.entries.map { $0.bodyBlocks.map(\.text.text) }, wantedNotes.map { [$0.body] })
            let wantedTexts = document.blocks.map(\.text)
            XCTAssertEqual(snapshot.blocks.map(\.text.text).filter(Set(wantedTexts).contains), wantedTexts)

            // Links, from this document and back from the documents it names.
            let native = try await ClientCommands.objectShow(.with {
                $0.contextID = id; $0.objectID = id; $0.spaceID = spaceID
            }).invoke().objectView
            let linked = native.blocks.flatMap { $0.text.marks.marks }.filter { $0.type == .object }.map(\.param)
            XCTAssertEqual(linked, document.blocks.flatMap { $0.links ?? [] }.map { ids[$0.document] ?? "" })
            let wantedBacklinks = Set(channel.documents.filter { other in
                other.blocks.contains { ($0.links ?? []).contains { $0.document == document.key } }
            }.compactMap { ids[$0.key] })
            try await wait("\(document.key) backlinks") {
                Set(open.details?.stringArrayValue(for: BundledPropertyKey.backlinks.rawValue) ?? [])
                    .isSuperset(of: wantedBacklinks)
            }

            // Sources and the study board, through the store of the open editor.
            let associations = AnytypeTorahAssociationRepository()
            let saved = try await associations.listDocumentAssociations(objectId: id, spaceId: spaceID)
            XCTAssertEqual(Set(saved.map(\.canonicalKey)),
                           Set(try (document.sources + document.board.map(\.source)).map { try channel.source($0).ref }))
            for item in saved { _ = try TorahAssociationInspectorSelection.resolve(item) }
            let research = try PinkhaResearchRepository(
                spaceID: spaceID, objectID: id,
                store: AnytypePinkhaResearchMetadataStore(document: open, writeOwner: owner), associations: associations)
            let board = try await research.sources()
            XCTAssertEqual(board.map(\.association.canonicalKey), try document.board.map { try channel.source($0.source).ref })
            let questions = try await research.questions()
            XCTAssertEqual(Set(questions.map(\.text)), Set(document.blocks.compactMap(\.question?.text)))
            XCTAssertEqual(questions.filter { $0.state == .resolved }.count,
                           document.blocks.filter { $0.question?.state == .resolved }.count)
            print("SAMPLE_CHANNEL_DOCUMENT \(document.key) id=\(id) notes=\(notes.entries.count) links=\(linked.count) "
                  + "sources=\(saved.count) board=\(board.count) questions=\(questions.count)")
            try await open.close()
        }
        print("SAMPLE_CHANNEL_DONE space=\(spaceID)")
        if environment["PINKHA_SAMPLE_KEEP"] != "1" {
            _ = try await ClientCommands.accountStop(.with { $0.removeData = true }).invoke()
        }
    }

    private func makeDisposableSpace(name: String) async throws -> (String, PinkhaSpaceManifest) {
        Container.shared.serverConfigurationStorage().setupCurrentConfiguration(config: .localOnly)
        let auth = Container.shared.authService()
        let mnemonic = try await auth.createWallet()
        try Container.shared.seedService().saveSeed(mnemonic)
        _ = try await auth.createAccount(name: "Sample channel", iconOption: 1, imagePath: "")
        let spaceID = try await Container.shared.workspaceService().createSpace(
            name: name, iconOption: 1, accessType: .private,
            useCase: .none, withChat: false, spaceType: .regular).spaceID
        _ = try await Container.shared.activeSpaceManager().setActiveSpace(spaceId: spaceID)
        PinkhaBootstrapHook.handleSpaceActivated(spaceId: spaceID)
        let manifest = try await Container.shared.pinkhaBootstrapStateManager().awaitReadiness(
            spaceId: spaceID, timeoutSeconds: 60)
        return (spaceID, manifest)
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
