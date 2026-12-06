import Foundation
import Services
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf

enum QuickCaptureDraft {
    // GO-7499; not yet present in the bundled middleware's generated property keys.
    static let relationKey = "isDraft"

    static let keys = (BundledPropertyKey.objectListKeys + [
        .id, .spaceId, .name, .description, .snippet, .creator, .createdDate,
        .isHidden, .isDeleted, .isArchived, .internalFlags, .coverId, .coverType
    ]).uniqued().map(\.rawValue) + [relationKey]

    static func isDraft(_ details: ObjectDetails, participantId: String?) -> Bool {
        guard !details.isDeleted, !details.isArchived else { return false }
        if let participantId, participantId.isNotEmpty, details.creator.isNotEmpty,
           details.creator != participantId { return false }
        // Explicit false always wins, including a published object still marked hidden.
        if let kind = details.values[relationKey]?.kind {
            switch kind {
            case .boolValue(let value): return value
            case .nullValue: return details.isHidden
            default: return false
            }
        }
        return details.isHidden
    }

    /// Whether the object carries isDraft, which only objects created with it in
    /// `additionalDetails` do. Object.SetDetails rejects the key otherwise, because the
    /// relation is installed into a space only when an object is created with it.
    static func hasDraftFlag(_ details: ObjectDetails) -> Bool {
        guard let kind = details.values[relationKey]?.kind else { return false }
        if case .nullValue = kind { return false }
        return true
    }

    static func discoveryRequest(participantIds: [String], localDraftIds: [String] = [], offset: Int = 0) -> CrossSpaceSearchRequest {
        var draftFilter = DataviewFilter()
        draftFilter.relationKey = relationKey
        draftFilter.condition = .equal
        draftFilter.value = true
        var ownedDrafts = DataviewFilter()
        ownedDrafts.operator = .and
        ownedDrafts.nestedFilters = [draftFilter, SearchHelper.creatorsFilter(participantIds)]
        var discoverable = DataviewFilter()
        discoverable.operator = .or
        // Legacy local pointers may have no creator; validate ownership on the result.
        discoverable.nestedFilters = [ownedDrafts]
        if localDraftIds.isNotEmpty { discoverable.nestedFilters.append(SearchHelper.includeIdsFilter(localDraftIds)) }
        return CrossSpaceSearchRequest(
            filters: [discoverable,
                      SearchHelper.isDeletedFilter(isDeleted: false), SearchHelper.isArchivedFilter(isArchived: false)],
            sorts: [SearchHelper.sort(relation: .createdDate, type: .desc)],
            fullText: "",
            keys: keys,
            offset: offset,
            limit: 100
        )
    }
}

struct QuickCaptureDraftDiscovery: Sendable {
    let drafts: [ObjectDetails]
    let isComplete: Bool

    func newestDraft(spaceId: String) -> ObjectDetails? {
        drafts.first { $0.spaceId == spaceId }
    }

    /// Spaces whose draft holds something to come back to. The dot means "unsent text lives
    /// here", so an abandoned empty draft, which stays in the store because a keystroke may
    /// still be in flight when the sheet closes, must not mark its space. Emptiness is read
    /// from the indexed details; an attachment-only draft has no text and is not marked.
    var spaceIdsWithContent: Set<String> {
        Set(drafts.filter(QuickCaptureDraft.hasIndexedContent).map(\.spaceId))
    }
}

extension QuickCaptureDraft {
    static func hasIndexedContent(_ details: ObjectDetails) -> Bool {
        details.name.isNotEmpty || details.description.isNotEmpty || details.snippet.isNotEmpty
    }
}

enum QuickCaptureSpaceSwitch: Equatable {
    case openTarget
    case move
    case confirm

    static func action(hasContent: Bool, hasLocalEdits: Bool, targetHasContent: Bool) -> Self {
        guard hasContent, hasLocalEdits else { return .openTarget }
        return targetHasContent ? .confirm : .move
    }
}

struct QuickCaptureDraftContent: Equatable {
    let name: String
    let description: String
    let blocks: [BlockInformation]
    let copyableBlocks: [BlockInformation]
    let hasContent: Bool

    init(
        details: ObjectDetails, blocks: [BlockInformation],
        nativeBlocks: [Anytype_Model_Block]? = nil
    ) {
        detailValues = details.values
        preservationRootID = nativeBlocks == nil ? nil : details.id
        if let nativeBlocks {
            preservationBlocks = nativeBlocks
        } else {
            let converted = blocks.compactMap { BlockInformationConverter.convert(information: $0) }
            preservationBlocks = converted.count == blocks.count ? converted : nil
        }
        name = details.name
        description = details.description
        hasContent = details.name.isNotEmpty || details.description.isNotEmpty || blocks.contains { info in
            switch info.content {
            case .smartblock, .layout, .tableRow, .tableColumn, .featuredRelations, .relation:
                return false
            case .text(let text):
                return text.text.isNotEmpty
            default:
                return true
            }
        }
        self.blocks = blocks.filter { info in
            guard info.kind == .block else { return false }
            switch info.content {
            case .featuredRelations: return false
            case .text(let text): return text.contentType != .title && text.contentType != .description
            default: return true
            }
        }
        // The copy RPC expands a table itself. Selecting its cells again duplicates them.
        let tableCellIds = Set(blocks.flatMap { info -> [String] in
            switch info.content {
            case .tableRow, .tableColumn: return info.childrenIds
            default: return []
            }
        })
        copyableBlocks = self.blocks.filter { !tableCellIds.contains($0.id) }
    }


    // The native readback is kept intact. BlockInformation intentionally projects away
    // fields such as file hashes, vertical alignment, restrictions and unknown protobuf
    // fields; that projection cannot authorize deleting the original object.
    private let preservationBlocks: [Anytype_Model_Block]?
    private let preservationRootID: String?
    private let detailValues: [String: Google_Protobuf_Value]

    // Compare complete native records, apart from the block identities and ordered
    // child references that an original paste is allowed to regenerate. This is a
    // same-process comparison with one protobuf schema, not a persisted wire format.
    func contains(_ source: Self, ignoringEmptyPlaceholder placeholderID: String? = nil) -> Bool {
        guard name.utf8.elementsEqual(source.name.utf8),
              description.utf8.elementsEqual(source.description.utf8),
              preservesDetails(of: source),
              let sourceBlocks = source.preservationBlocks,
              let destinationBlocks = preservationBlocks,
              let original = Self.structure(sourceBlocks, rootID: source.preservationRootID) else {
            return false
        }
        let retiredIDs = Set(sourceBlocks.map { Data($0.id.utf8) })
            .subtracting(destinationBlocks.map { Data($0.id.utf8) })
        var propertyReferences = Google_Protobuf_Struct()
        propertyReferences.fields = detailValues.filter { !Self.copyBookkeepingKeys.contains($0.key) }
        guard !Self.containsReference(propertyReferences, retiredIDs: retiredIDs),
              destinationBlocks.allSatisfy({ !Self.hasUnresolvedReference($0, retiredIDs: retiredIDs) }) else {
            return false
        }

        if let copied = Self.structure(destinationBlocks, rootID: preservationRootID), copied == original {
            return true
        }
        // Block.Paste may leave the exact empty block we added as a focus target.
        // Only that identified, still completely empty block may be disregarded.
        guard let placeholderID,
              let placeholder = destinationBlocks.first(where: { $0.id.utf8.elementsEqual(placeholderID.utf8) }),
              Self.isEmptyPlaceholder(placeholder) else { return false }
        let placeholderKey = Data(placeholderID.utf8)
        let withoutPlaceholder = destinationBlocks.compactMap { block -> Anytype_Model_Block? in
            guard Data(block.id.utf8) != placeholderKey else { return nil }
            var retained = block
            retained.childrenIds.removeAll { Data($0.utf8) == placeholderKey }
            return retained
        }
        return Self.structure(withoutPlaceholder, rootID: preservationRootID) == original
    }

    static func == (lhs: Self, rhs: Self) -> Bool {
        guard lhs.name.utf8.elementsEqual(rhs.name.utf8),
              lhs.description.utf8.elementsEqual(rhs.description.utf8),
              lhs.preservationRootID.map({ Data($0.utf8) }) == rhs.preservationRootID.map({ Data($0.utf8) }),
              let leftBlocks = lhs.preservationBlocks,
              let rightBlocks = rhs.preservationBlocks else { return false }
        // A second read of the source must keep its real identities as well as its
        // data. An equivalent-looking replacement is not the object we copied.
        guard let left = Self.exactRecords(leftBlocks), let right = Self.exactRecords(rightBlocks),
              let leftDetails = Self.detailBytes(lhs.detailValues, excluding: Self.readVolatileKeys),
              let rightDetails = Self.detailBytes(rhs.detailValues, excluding: Self.readVolatileKeys) else {
            return false
        }
        return left == right && leftDetails == rightDetails
    }

    private func preservesDetails(of source: Self) -> Bool {
        // Creation and index bookkeeping are not copied as user properties. Type is
        // resolved through the original ObjectTypeProvider and checked in moveDraft.
        // Every other source property must be present with the same original bytes.
        let sourceValues = source.detailValues.filter { !Self.copyBookkeepingKeys.contains($0.key) }
        let destinationValues = detailValues.filter { sourceValues[$0.key] != nil }
        guard let original = Self.detailBytes(sourceValues, excluding: []),
              let copied = Self.detailBytes(destinationValues, excluding: []) else { return false }
        return original == copied
    }

    private static let readVolatileKeys: Set<String> = [
        "lastOpenedDate", "lastModifiedDate", "lastModifiedBy", "lastUsedDate"
    ]
    private static let copyBookkeepingKeys = readVolatileKeys.union([
        "id", "spaceId", "type", "creator", "createdDate", "internalFlags", "snippet"
    ])

    private static func detailBytes(
        _ values: [String: Google_Protobuf_Value], excluding excluded: Set<String>
    ) -> Data? {
        var value = Google_Protobuf_Struct()
        value.fields = values.filter { !excluded.contains($0.key) }
        return try? value.serializedData(options: encodingOptions)
    }

    private static var encodingOptions: BinaryEncodingOptions {
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        return options
    }

    private static func exactRecords(_ blocks: [Anytype_Model_Block]) -> [Data]? {
        let ordered = blocks.sorted { $0.id.utf8.lexicographicallyPrecedes($1.id.utf8) }
        guard Set(ordered.map { Data($0.id.utf8) }).count == ordered.count else { return nil }
        return try? ordered.map { try $0.serializedData(options: encodingOptions) }
    }

    private struct PreservedBlock: Equatable {
        let payload: Data
        let children: [Int]
        let localLinkTarget: Int?
    }

    private struct PreservedStructure: Equatable {
        let roots: [Int]
        let blocks: [PreservedBlock]
    }

    private static func structure(
        _ blocks: [Anytype_Model_Block], rootID: String?
    ) -> PreservedStructure? {
        var positions = [Data: Int]()
        for (index, block) in blocks.enumerated() {
            let id = Data(block.id.utf8)
            guard !id.isEmpty, positions.updateValue(index, forKey: id) == nil,
                  block.content != nil else { return nil }
        }
        var referenced = Set<Data>()
        for block in blocks {
            for child in block.childrenIds {
                let id = Data(child.utf8)
                guard positions[id] != nil else { return nil }
                referenced.insert(id)
            }
        }
        let roots: [Int]
        if let rootID {
            guard let root = positions[Data(rootID.utf8)],
                  case .smartblock? = blocks[root].content else { return nil }
            roots = [root]
        } else {
            // The original model-level callers supply an ordered forest. Production
            // ObjectShow always supplies its explicit root and all native records.
            roots = blocks.indices.filter { !referenced.contains(Data(blocks[$0].id.utf8)) }
        }

        var state = [UInt8](repeating: 0, count: blocks.count)
        var ordered = [Int]()
        var canonicalPosition = [Int: Int]()
        for root in roots {
            var stack = [(index: root, exit: false)]
            while let entry = stack.popLast() {
                if entry.exit {
                    state[entry.index] = 2
                    continue
                }
                if state[entry.index] == 1 { return nil } // Cycle.
                if state[entry.index] == 2 { continue } // Shared table cell.
                state[entry.index] = 1
                canonicalPosition[entry.index] = ordered.count
                ordered.append(entry.index)
                stack.append((entry.index, true))
                for child in blocks[entry.index].childrenIds.reversed() {
                    guard let index = positions[Data(child.utf8)] else { return nil }
                    stack.append((index, false))
                }
            }
        }
        guard ordered.count == blocks.count else { return nil } // Disconnected/unproven data.
        var preserved = [PreservedBlock]()
        for originalIndex in ordered {
            var block = blocks[originalIndex]
            let children = block.childrenIds.compactMap {
                positions[Data($0.utf8)].flatMap { canonicalPosition[$0] }
            }
            guard children.count == block.childrenIds.count else { return nil }
            var localLinkTarget: Int?
            if case .link(var link)? = block.content,
               let target = positions[Data(link.targetBlockID.utf8)] {
                localLinkTarget = canonicalPosition[target]
                link.targetBlockID = ""
                block.link = link
            }
            if case .file(let file)? = block.content,
               !file.targetObjectID.isEmpty || !file.hash.isEmpty || !file.name.isEmpty || file.size != 0 {
                // An opaque remapped asset ID is not evidence of identical bytes.
                // Require the immutable native hash and a completed native file.
                guard !file.hash.isEmpty, file.state == .done else { return nil }
            }
            block.id = ""
            block.childrenIds = []
            guard let bytes = try? block.serializedData(options: encodingOptions) else { return nil }
            preserved.append(PreservedBlock(payload: bytes, children: children, localLinkTarget: localLinkTarget))
        }
        return PreservedStructure(
            roots: roots.compactMap { canonicalPosition[$0] }, blocks: preserved
        )
    }

    private static func isEmptyPlaceholder(_ source: Anytype_Model_Block) -> Bool {
        guard source.childrenIds.isEmpty, case .text(var text)? = source.content else { return false }
        var block = source
        block.id = ""
        // Presence of an empty standard message carries no discarded data.
        if block.fields == Google_Protobuf_Struct() { block.clearFields() }
        if block.restrictions == Anytype_Model_Block.Restrictions() { block.clearRestrictions() }
        if text.marks == Anytype_Model_Block.Content.Text.Marks() { text.clearMarks() }
        block.text = text
        var empty = Anytype_Model_Block()
        empty.text = .init()
        guard let bytes = try? block.serializedData(options: encodingOptions),
              let expected = try? empty.serializedData(options: encodingOptions) else { return false }
        return bytes == expected
    }

    private static func hasUnresolvedReference(
        _ block: Anytype_Model_Block, retiredIDs: Set<Data>
    ) -> Bool {
        guard !retiredIDs.isEmpty else { return false }
        // We cannot rebind unknown wire extensions or opaque reference-bearing blocks
        // through Block.Paste. Retain the original instead of guessing their meaning.
        guard block.unknownFields.data.isEmpty, block.restrictions.unknownFields.data.isEmpty else { return true }
        if containsReference(block.fields, retiredIDs: retiredIDs) { return true }
        switch block.content {
        case .text(let text)?:
            guard text.unknownFields.data.isEmpty, text.marks.unknownFields.data.isEmpty else { return true }
            return text.marks.marks.contains { mark in
                !mark.unknownFields.data.isEmpty
                    || !mark.range.unknownFields.data.isEmpty
                    || containsReference(mark.param, retiredIDs: retiredIDs)
            }
        case .link(let link)?:
            // Local links are verified by structure(); a retained reference to a
            // retired source ID is never a valid destination link.
            return !link.unknownFields.data.isEmpty
                || retiredIDs.contains(Data(link.targetBlockID.utf8))
                || containsReference(link.fields, retiredIDs: retiredIDs)
        case .file(let file)?:
            return !file.unknownFields.data.isEmpty
                || retiredIDs.contains(Data(file.targetObjectID.utf8))
        case .bookmark(let bookmark)?:
            return !bookmark.unknownFields.data.isEmpty
                || containsReference(bookmark.targetObjectID, retiredIDs: retiredIDs)
        case .smartblock(let value)?: return !value.unknownFields.data.isEmpty
        case .layout(let value)?: return !value.unknownFields.data.isEmpty
        case .div(let value)?: return !value.unknownFields.data.isEmpty
        case .icon(let value)?: return !value.unknownFields.data.isEmpty
        case .relation(let value)?: return !value.unknownFields.data.isEmpty
        case .featuredRelations(let value)?: return !value.unknownFields.data.isEmpty
        case .latex(let value)?: return !value.unknownFields.data.isEmpty
        case .tableOfContents(let value)?: return !value.unknownFields.data.isEmpty
        case .table(let value)?: return !value.unknownFields.data.isEmpty
        case .tableColumn(let value)?: return !value.unknownFields.data.isEmpty
        case .tableRow(let value)?: return !value.unknownFields.data.isEmpty
        case .dataview?, .widget?, .chat?, nil:
            return true
        }
    }

    private static func containsReference(
        _ value: Google_Protobuf_Struct, retiredIDs: Set<Data>
    ) -> Bool {
        guard value.unknownFields.data.isEmpty else { return true }
        return value.fields.contains { key, value in
            containsReference(key, retiredIDs: retiredIDs)
                || containsReference(value, retiredIDs: retiredIDs)
        }
    }

    private static func containsReference(
        _ value: Google_Protobuf_Value, retiredIDs: Set<Data>
    ) -> Bool {
        guard value.unknownFields.data.isEmpty else { return true }
        switch value.kind {
        case .stringValue(let value): return containsReference(value, retiredIDs: retiredIDs)
        case .structValue(let value): return containsReference(value, retiredIDs: retiredIDs)
        case .listValue(let value):
            guard value.unknownFields.data.isEmpty else { return true }
            return value.values.contains { containsReference($0, retiredIDs: retiredIDs) }
        default: return false
        }
    }

    private static func containsReference(_ value: String, retiredIDs: Set<Data>) -> Bool {
        guard !value.isEmpty else { return false }
        let bytes = Data(value.utf8)
        if retiredIDs.contains(bytes) { return true }
        // Metadata can contain a serialized link/anchor; percent decoding is only a
        // conservative refusal check and never rewrites any original identity.
        let decoded = value.removingPercentEncoding.map { Data($0.utf8) }
        return retiredIDs.contains { id in
            bytes.range(of: id) != nil || decoded?.range(of: id) != nil
        }
    }
}
