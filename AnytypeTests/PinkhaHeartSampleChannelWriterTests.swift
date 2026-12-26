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
            .appendingPathComponent("Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Fixtures/PinkhaSampleChannel.json")
        let channel = try PinkhaSampleChannel.decode(Data(contentsOf: fixture))
        try await makeDisposableAccount()
        // As in the app: the account's first space is open while the channel is written beside it.
        let clock = ContinuousClock(), started = clock.now
        let spaceID = try await PinkhaSampleChannelInstaller.shared.add(channel)
        print("SAMPLE_CHANNEL_WRITTEN in \(clock.now - started)")
        _ = try await Container.shared.activeSpaceManager().setActiveSpace(spaceId: spaceID)
        let manifest = try await Container.shared.pinkhaBootstrapStateManager().awaitReadiness(
            spaceId: spaceID, timeoutSeconds: 60)
        let created = try await Container.shared.searchMiddleService().search(
            spaceId: spaceID, filters: [], keys: [BundledPropertyKey.id.rawValue, BundledPropertyKey.name.rawValue,
                BundledPropertyKey.type.rawValue, BundledPropertyKey.setOf.rawValue, manifest.parentPropertyKey], limit: 0)
        var ids: [String: String] = [:]
        for document in channel.documents {
            ids[document.key] = try XCTUnwrap(created.first { $0.name == document.title }?.id, document.key)
        }
        for list in channel.lists ?? [] {
            let details = try XCTUnwrap(created.first { $0.name == list.title }, list.key)
            XCTAssertEqual(details.stringArrayValue(for: BundledPropertyKey.setOf.rawValue),
                           [manifest.registeredDocumentTypes[list.kind.rawValue] ?? ""])
            ids[list.key] = details.id
        }
        let folders = created.filter { $0.type == manifest.folderTypeId }
        XCTAssertEqual(Set(folders.map(\.name)), Set((channel.folders ?? []).map(\.title)))
        for (key, folder) in channel.documents.map({ ($0.key, $0.folder) }) + (channel.lists ?? []).map({ ($0.key, $0.folder) }) {
            let title = channel.folders?.first { $0.key == folder }?.title
            XCTAssertEqual(created.first { $0.id == ids[key] }?.stringArrayValue(for: manifest.parentPropertyKey) ?? [],
                           folders.filter { $0.name == title }.map(\.id), key)
        }
        let view = Container.shared.spaceViewsStorage().spaceView(spaceId: spaceID)
        XCTAssertEqual(view?.homepage, channel.home.flatMap { ids[$0] }.map { .object(objectId: $0) })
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
            let wantedTexts = document.blocks.filter { $0.style != .table }.map(\.text)
            // Table cells ("row-column" IDs) may repeat a heading; they are checked below.
            XCTAssertEqual(snapshot.blocks.filter { !$0.id.contains("-") }.map(\.text.text)
                .filter(Set(wantedTexts).contains), wantedTexts)

            // Links, from this document and back from the documents it names.
            let native = try await ClientCommands.objectShow(.with {
                $0.contextID = id; $0.objectID = id; $0.spaceID = spaceID
            }).invoke().objectView
            let cells = Dictionary(native.blocks.map { ($0.id, $0.text.text) }, uniquingKeysWith: { first, _ in first })
            let tables = native.blocks.filter { if case .table = $0.content { true } else { false } }
            // Every cell in its own place: the same word may stand in two rows.
            func children(_ id: String) -> [String] { native.blocks.first { $0.id == id }?.childrenIds ?? [] }
            let written = tables.map { table -> [[String]] in
                let parts = children(table.id)
                guard parts.count == 2 else { return [] }
                return children(parts[1]).map { row in children(parts[0]).map { cells[row + "-" + $0] ?? "missing" } }
            }
            XCTAssertEqual(written, document.blocks.compactMap(\.rows))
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

    private func makeDisposableAccount() async throws {
        Container.shared.serverConfigurationStorage().setupCurrentConfiguration(config: .localOnly)
        let auth = Container.shared.authService()
        let mnemonic = try await auth.createWallet()
        try Container.shared.seedService().saveSeed(mnemonic)
        let account = try await auth.createAccount(name: "Sample channel", iconOption: 1, imagePath: "")
        _ = try await Container.shared.activeSpaceManager().setActiveSpace(spaceId: account.info.accountSpaceId)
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
