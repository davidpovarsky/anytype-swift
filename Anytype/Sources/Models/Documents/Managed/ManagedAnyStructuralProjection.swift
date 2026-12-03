#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// A presentation of one original, verified structural observation. This value
/// owns no runtime, session, journal, writer grant or persisted document copy.
/// Before constructing this value, the provider must authenticate and validate
/// the FULL Unified reference (account, workspace, Space, logical ID and object
/// ID), the network binding and the current original native owner. The read DTO
/// exposes only SpaceID/ObjectID for this projection to compare. editableIDs is
/// renderer compatibility DATA, never identity admission or permission to save.
///
/// Native canonicalContent is original anyenc binary. Only the native versioned
/// paragraphStyle observation may describe its style; Swift never decodes that
/// binary or replaces it with the smaller renderer model.
struct ManagedAnyStructuralProjection {
    let retainedRead: AnyStructuralRead
    let information: [BlockInformation]
    let children: [BlockInformation]
    let details: ObjectDetails
    let editableIDs: Set<String>

    init(read: AnyStructuralRead, reference: UnifiedDocumentReference, title: String) throws {
        let objectID = reference.nativeObjectID
        let spaceID = reference.scope.spaceID
        guard read.original["SpaceID"]?.string.map({ Self.exact($0, spaceID) }) == true,
              read.original["ObjectID"]?.string.map({ Self.exact($0, objectID) }) == true else {
            throw ManagedAnyEditorError.wrongDocument
        }
        guard title.utf8.count <= 16_384 else { throw ManagedAnyEditorError.limit }

        let childIDs = try Self.requireOriginalOrder(read.blocks, objectID: objectID)
        var projected: [BlockInformation] = []
        var editable = Set<String>()
        for block in read.blocks {
            let parent = block.parentID.isEmpty ? objectID : block.parentID
            // A child inside an opaque table/widget/other unsupported ancestor
            // must not acquire a writable interpretation independently.
            let ancestorAdmitted = parent == objectID || editable.contains(parent)
            if ancestorAdmitted,
               let item = try? Self.paragraph(block, parent: parent, children: childIDs[block.id] ?? [],
                                              spaceID: spaceID, objectID: objectID) {
                projected.append(item)
                editable.insert(block.id)
            } else {
                projected.append(BlockInformation(id: block.id, content: .unsupported,
                    backgroundColor: nil, horizontalAlignment: .left,
                    childrenIds: childIDs[block.id] ?? [],
                    configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:]))
            }
        }
        let root = BlockInformation(id: objectID, content: .smartblock(.init(style: .page)),
            backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: childIDs[objectID] ?? [], configurationData: .init(backgroundColor: nil), fields: [:])
        self.retainedRead = read
        self.information = [root] + projected
        self.children = projected
        self.editableIDs = editable
        self.details = ObjectDetails(id: objectID, values: [
            BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: title),
            BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: spaceID),
            BundledPropertyKey.resolvedLayout.rawValue:
                Google_Protobuf_Value(numberValue: Double(Anytype_Model_ObjectType.Layout.basic.rawValue))
        ])
    }

    /// The native materializer already returns complete depth-first order with
    /// unique byte-ordered sibling positions. Validate that order; never invent
    /// a Swift sort, append unreachable rows or collapse equivalent String IDs.
    private static func requireOriginalOrder(_ blocks: [AnyStructuralBlock],
                                             objectID: String) throws -> [String: [String]] {
        guard blocks.count <= 2048, Set(blocks.map(\.id)).count == blocks.count,
              !blocks.contains(where: { $0.id == objectID }) else {
            throw ManagedAnyEditorError.invalidHierarchy
        }
        let byID = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
        var children: [String: [String]] = [:]
        var lastPosition: [String: String] = [:]
        for block in blocks {
            let parent: String
            if block.parentID.isEmpty {
                parent = objectID
            } else {
                guard let nativeParent = byID[block.parentID],
                      exact(nativeParent.id, block.parentID) else {
                    throw ManagedAnyEditorError.invalidHierarchy
                }
                parent = nativeParent.id
            }
            if let previous = lastPosition[parent],
               !previous.utf8.lexicographicallyPrecedes(block.position.utf8) {
                throw ManagedAnyEditorError.invalidHierarchy
            }
            lastPosition[parent] = block.position
            children[parent, default: []].append(block.id)
        }
        var stack = (children[objectID] ?? []).reversed().map { ($0, 1) }
        var observed = Set<String>()
        var index = 0
        while let (id, depth) = stack.popLast() {
            guard index < blocks.count, depth <= 256,
                  exact(id, blocks[index].id), observed.insert(id).inserted else {
                throw ManagedAnyEditorError.invalidHierarchy
            }
            index += 1
            stack.append(contentsOf: (children[id] ?? []).reversed().map { ($0, depth + 1) })
        }
        guard index == blocks.count else { throw ManagedAnyEditorError.invalidHierarchy }
        return children
    }

    private static func paragraph(_ block: AnyStructuralBlock, parent: String, children: [String],
                                  spaceID: String, objectID: String) throws -> BlockInformation {
        guard block.type == "paragraph", block.supportsPlainKeyboard, !block.literal,
              let style = block.paragraphStyle else {
            throw ManagedAnyEditorError.unsupportedInline
        }
        // The original UIKit context supports original alignment markers and
        // detected/inherited writing direction. It cannot yet represent a
        // persisted forced direction, so retain such a paragraph as unsupported.
        guard style.direction == nil || style.direction == .natural else {
            throw ManagedAnyEditorError.unsupportedOperation("forcedParagraphDirection")
        }
        let alignment: LayoutAlignment
        switch style.alignment {
        case .center: alignment = .center
        case .right: alignment = .right
        case .justified: alignment = .justify
        case .left, .natural, nil: alignment = .left
        }
        var fields: BlockFields = [:]
        if style.alignmentWasExplicit == true {
            guard let value = style.alignment, value != .natural else {
                throw ManagedAnyEditorError.unsupportedInline
            }
            fields[PinkhaSchemaRoles.blockTextDirectionField] =
                Google_Protobuf_Value(stringValue: "explicit:" + value.rawValue)
        }
        let inline = try ManagedAnyInlineCodec.read(source: block.rawText, literal: false,
                                                   spaceID: spaceID, objectID: objectID)
        guard exact(inline.text, block.rawText), exact(inline.text, block.displayText),
              inline.marks.marks.isEmpty, inline.marks.unknownFields == .init() else {
            throw ManagedAnyEditorError.unsupportedInline
        }
        let text = BlockText(text: inline.text, marks: inline.marks, color: nil, contentType: .text,
                             checked: false, number: 1, iconEmoji: "", iconImage: "")
        return BlockInformation(id: block.id, content: .text(text), backgroundColor: nil,
            horizontalAlignment: alignment, childrenIds: children,
            configurationData: .init(parentId: parent, backgroundColor: nil), fields: fields)
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}
#endif
