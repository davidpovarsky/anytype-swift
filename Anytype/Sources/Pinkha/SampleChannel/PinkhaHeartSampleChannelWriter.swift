import Foundation
import Factory
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf

/// Writes a sample channel into a Heart space as ordinary documents. Links, footnotes, sources and
/// questions use the formats the editor itself saves, so nothing here is special to sample content.
@MainActor
final class PinkhaHeartSampleChannelWriter {
    enum Failure: Error { case missingType(String), missingFolderType, saveUnconfirmed }

    @Injected(\.objectActionsService) private var objects: any ObjectActionsServiceProtocol
    @Injected(\.searchMiddleService) private var search: any SearchMiddleServiceProtocol

    /// Works in any space of the account, also one that is not the open one.
    /// Returns the created object of every document and list key.
    func write(_ channel: PinkhaSampleChannel, spaceID: String,
               manifest: PinkhaSpaceManifest) async throws -> [String: String] {
        try channel.validate()
        // All documents exist before any text is written: links point both backwards and forwards.
        let (types, folderType) = try await typeKeys(spaceID: spaceID, manifest: manifest)
        var ids: [String: String] = [:]
        var folders: [String: String] = [:]
        var position = 0
        func place(_ id: String, folder: String?) async throws {
            var details = [manifest.orderPropertyKey: (PinkhaHierarchyOrdering.initialRank
                + Double(position) * PinkhaHierarchyOrdering.defaultStep).protobufValue]
            if let folder, let parent = folders[folder] { details[manifest.parentPropertyKey] = [parent].protobufValue }
            position += 1
            _ = try await ClientCommands.objectSetDetails(.with {
                $0.contextID = id
                $0.details = details.map { key, value in .with { $0.key = key; $0.value = value } }
            }).invoke()
        }
        func create(_ document: PinkhaSampleChannel.Document) async throws {
            guard let type = types[document.kind] else { throw Failure.missingType(document.kind.rawValue) }
            let created = try await objects.createObject(
                name: document.title, typeUniqueKey: type, shouldDeleteEmptyObject: false,
                shouldSelectType: false, shouldSelectTemplate: false, spaceId: spaceID, origin: .none,
                templateId: nil) // A template would leave its own empty sections under the sample text.
            try await place(created.id, folder: document.folder)
            PinkhaDocumentIdentityStorage.shared.registerCreated(objectId: created.id, spaceId: spaceID)
            ids[document.key] = created.id
        }
        // Creation order is also the order on screen: the opening document stands above the folders.
        for document in channel.documents where document.folder == nil { try await create(document) }
        for folder in channel.folders ?? [] {
            guard let folderType else { throw Failure.missingFolderType }
            let id = try await ClientCommands.objectCreate(.with {
                $0.details.fields = [BundledPropertyKey.name.rawValue: folder.title.protobufValue]
                $0.spaceID = spaceID
                $0.objectTypeUniqueKey = folderType.value
            }).invoke().objectID
            guard !id.isEmpty else { throw Failure.saveUnconfirmed }
            try await place(id, folder: nil)
            folders[folder.key] = id
        }
        for document in channel.documents where document.folder != nil { try await create(document) }
        for list in channel.lists ?? [] {
            guard let type = manifest.registeredDocumentTypes[list.kind.rawValue] else {
                throw Failure.missingType(list.kind.rawValue)
            }
            let created = try await objects.createSet(name: list.title, iconEmoji: nil, setOfObjectType: type,
                                                      spaceId: spaceID)
            try await place(created.id, folder: list.folder)
            ids[list.key] = created.id
        }
        for document in channel.documents {
            try Task.checkCancellation()
            guard let id = ids[document.key] else { throw Failure.saveUnconfirmed }
            try await fill(document, of: channel, objectID: id, spaceID: spaceID, ids: ids)
        }
        return ids
    }

    private func typeKeys(spaceID: String, manifest: PinkhaSpaceManifest) async throws
        -> (documents: [PinkhaSampleChannel.Kind: ObjectTypeUniqueKey], folder: ObjectTypeUniqueKey?) {
        // Read this space's own index: the cached types belong to whichever space is active.
        let types = try await search.search(
            spaceId: spaceID, filters: [SearchHelper.layoutFilter([.objectType])],
            keys: ObjectType.subscriptionKeys.map(\.rawValue), limit: 0).map(ObjectType.init(details:))
        var result: [PinkhaSampleChannel.Kind: ObjectTypeUniqueKey] = [.page: .page]
        for kind in [PinkhaSampleChannel.Kind.chiddush, .article, .research] {
            let id = manifest.registeredDocumentTypes[kind.rawValue]
            result[kind] = types.first { $0.id == id }?.uniqueKey
        }
        return (result, types.first { $0.id == manifest.folderTypeId }?.uniqueKey)
    }

    private func fill(_ document: PinkhaSampleChannel.Document, of channel: PinkhaSampleChannel,
                      objectID: String, spaceID: String, ids: [String: String]) async throws {
        var target = "header"
        var notes: [(anchor: PinkhaSemanticTextAnchor, body: String)] = []
        var questions: [(blockID: String, value: PinkhaSampleChannel.Question)] = []
        for block in document.blocks {
            if let rows = block.rows, block.style == .table {
                target = try await addTable(rows, after: target, objectID: objectID, spaceID: spaceID)
                continue
            }
            var marks: [Anytype_Model_Block.Content.Text.Mark] = []
            for phrase in try block.phrases(in: document.key) {
                switch phrase.target {
                case .document(let key):
                    guard let id = ids[key] else { throw PinkhaSampleChannel.Failure.unknownKey(key) }
                    marks.append(Self.mark(.object, id, phrase.range))
                case .note(let index):
                    let anchor = try PinkhaSemanticTextAnchor(spaceID: spaceID, objectID: objectID)
                    marks.append(Self.mark(.link, anchor.markerString, phrase.range))
                    notes.append((anchor, (block.notes ?? [])[index].body))
                }
            }
            target = try await add(block.text, style: Self.style(block.style), marks: marks,
                                   after: target, objectID: objectID)
            if let question = block.question { questions.append((target, question)) }
        }
        for note in notes {
            target = try await add(note.body, style: .paragraph, after: target, objectID: objectID,
                                   fields: [PinkhaFootnoteMetadata.key: note.anchor.markerString.protobufValue])
        }

        let associations = AnytypeTorahAssociationRepository()
        for key in document.sources {
            _ = try await associations.addAssociation(
                Self.association(try channel.source(key)), target: .object(objectId: objectID), spaceId: spaceID)
        }
        // The board's own repository writes its records, so their format cannot drift from the board.
        let research = try PinkhaResearchRepository(
            spaceID: spaceID, objectID: objectID,
            store: NewDocumentMetadataStore(spaceID: spaceID, objectID: objectID), associations: associations)
        for item in document.board {
            _ = try await research.collect(PinkhaCollectedSource(
                association: Self.association(try channel.source(item.source)), group: item.group))
        }
        for question in questions {
            try await research.addQuestion(PinkhaOpenQuestion(
                spaceID: spaceID, objectID: objectID, blockID: question.blockID, text: question.value.text,
                kind: question.value.kind, state: question.value.state, resolution: question.value.resolution))
        }
    }

    private func add(_ text: String, style: Anytype_Model_Block.Content.Text.Style,
                     marks: [Anytype_Model_Block.Content.Text.Mark] = [], after target: String, objectID: String,
                     fields: [String: Google_Protobuf_Value] = [:]) async throws -> String {
        let block = Anytype_Model_Block.with {
            $0.restrictions = .init()
            if !fields.isEmpty { $0.fields = .with { $0.fields = fields } }
            $0.text = .with {
                $0.text = text
                $0.style = style
                $0.marks = .with { $0.marks = marks }
            }
        }
        let id = try await ClientCommands.blockCreate(.with {
            $0.contextID = objectID
            $0.targetID = target
            $0.position = .bottom
            $0.block = block
        }).invoke().blockID
        guard !id.isEmpty else { throw Failure.saveUnconfirmed }
        return id
    }

    private func addTable(_ rows: [[String]], after target: String, objectID: String,
                          spaceID: String) async throws -> String {
        let table = try await ClientCommands.blockTableCreate(.with {
            $0.contextID = objectID
            $0.targetID = target
            $0.position = .bottom
            $0.rows = UInt32(rows.count)
            $0.columns = UInt32(rows.first?.count ?? 0)
            $0.withHeaderRow = false
        }).invoke().blockID
        func stored() async throws -> [Anytype_Model_Block] {
            try await ClientCommands.objectShow(.with {
                $0.contextID = objectID
                $0.objectID = objectID
                $0.spaceID = spaceID
            }).invoke().objectView.blocks
        }
        let blocks = try await stored()
        func children(_ id: String) -> [String] { blocks.first { $0.id == id }?.childrenIds ?? [] }
        let parts = children(table)
        guard parts.count == 2 else { throw Failure.saveUnconfirmed }
        let (columnIDs, rowIDs) = (children(parts[0]), children(parts[1]))
        guard rowIDs.count == rows.count, columnIDs.count == rows.first?.count else { throw Failure.saveUnconfirmed }
        // Heart stores an empty table without cells; this creates them under "row-column" IDs.
        func fillRows() async throws {
            try await ClientCommands.blockTableRowListFill(.with {
                $0.contextID = objectID
                $0.blockIds = rowIDs
            }).invoke()
        }
        try await fillRows()
        var missing = zip(rowIDs, rows).flatMap { rowID, row in
            zip(columnIDs, row).map { (id: rowID + "-" + $0, text: $1, isHeader: rowID == rowIDs.first) }
        }
        // Heart answers "saved" while the text of a cell still waits in memory, and only logs a later
        // failure. So read the table back and write again what is not there.
        for _ in 0..<3 {
            for cell in missing {
                // Bold instead of Heart's header row: that one has a background colour, which the
                // Word and PDF export refuses.
                let bold = cell.isHeader
                    ? [Self.mark(.bold, "", NSRange(location: 0, length: cell.text.utf16.count))] : []
                try await ClientCommands.blockTextSetText(.with {
                    $0.contextID = objectID
                    $0.blockID = cell.id
                    $0.text = cell.text
                    $0.marks = .with { $0.marks = bold }
                }).invoke()
            }
            // Any structural command makes Heart apply the waiting text; this one changes nothing else.
            try await fillRows()
            let texts = Dictionary(try await stored().map { ($0.id, $0.text.text) }, uniquingKeysWith: { first, _ in first })
            missing = missing.filter { texts[$0.id] != $0.text }
            if missing.isEmpty { return table }
        }
        throw Failure.saveUnconfirmed
    }

    private static func mark(_ type: Anytype_Model_Block.Content.Text.Mark.TypeEnum, _ param: String,
                             _ range: NSRange) -> Anytype_Model_Block.Content.Text.Mark {
        .with {
            $0.type = type
            $0.param = param
            $0.range = .with { $0.from = Int32(range.location); $0.to = Int32(NSMaxRange(range)) }
        }
    }

    private static func style(_ style: PinkhaSampleChannel.Style) -> Anytype_Model_Block.Content.Text.Style {
        switch style {
        case .paragraph: .paragraph
        case .heading: .header2
        case .quote: .quote
        case .bullet: .marked
        case .checkbox: .checkbox
        case .table: .paragraph // Tables never get here; see addTable.
        }
    }

    /// The same shape the source picker saves, without a network lookup: a sample channel must
    /// open offline, and every reference was checked when its text was written.
    private static func association(_ source: PinkhaSampleChannel.Source) -> TorahAssociationItem {
        TorahAssociationItem(
            kind: .ref, role: .context, providerID: "sefaria", externalID: source.ref, canonicalKey: source.ref,
            labelHe: source.label, labelEn: source.ref, createdAt: Date(),
            customMetadata: TorahReferenceUtil.isSegmentRef(source.ref)
                ? ["sectionRef": TorahReferenceUtil.sectionRef(from: source.ref)] : nil)
    }
}

/// Block fields of a document this writer has just created. The editor's own store needs an open
/// editor that owns the document; here nobody else can have it open yet.
@MainActor
private final class NewDocumentMetadataStore: PinkhaResearchMetadataStore {
    private let spaceID: String
    private let objectID: String

    init(spaceID: String, objectID: String) {
        self.spaceID = spaceID
        self.objectID = objectID
    }

    func read(blockID: String, key: String) async throws -> String? {
        try await fields(blockID)[key]?.stringValue
    }

    func liveBlockIDs() async throws -> Set<String> { Set(try await blocks().map(\.id)) }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        var fields = try await fields(blockID)
        guard fields[key]?.stringValue == expected else { throw PinkhaResearchError.writeConflict }
        fields[key] = replacement?.protobufValue
        try await Container.shared.blockService().setFields(objectId: objectID, blockId: blockID, fields: fields)
        guard try await read(blockID: blockID, key: key) == replacement else {
            throw PinkhaHeartSampleChannelWriter.Failure.saveUnconfirmed
        }
    }

    private func fields(_ blockID: String) async throws -> [String: Google_Protobuf_Value] {
        guard let block = try await blocks().first(where: { $0.id == blockID }) else {
            throw PinkhaResearchError.missingBlock
        }
        return block.fields.fields
    }

    private func blocks() async throws -> [Anytype_Model_Block] {
        try await ClientCommands.objectShow(.with {
            $0.contextID = objectID
            $0.objectID = objectID
            $0.spaceID = spaceID
        }).invoke().objectView.blocks
    }
}
