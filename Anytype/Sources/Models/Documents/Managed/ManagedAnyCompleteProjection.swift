#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// One in-memory presentation over the full original complete read. Native
/// canonical bytes, unknown fields, effects and assets stay in retainedRead;
/// BlockInformation is never a serialization source for a native mutation.
struct ManagedAnyCompleteProjection {
    let retainedRead: AnyTorahQuoteRead
    let information: [BlockInformation]
    let children: [BlockInformation]
    let details: ObjectDetails
    let editableIDs: Set<String>
    let assetIDs: Set<String>

    init(read: AnyTorahQuoteRead, reference: UnifiedDocumentReference, title: String,
         richRead: AnyStructuralRichReadObservation? = nil,
         assetRead: AnyStructuralManagedAssetReferenceRead? = nil) throws {
        if let assetRead {
            try assetRead.requireSameWindow(read)
            if let richRead { try richRead.requireSameWindow(read) }
            // Assets have their own native typed side table. No Heart BlockFile
            // targetObjectId or native content is invented for presentation.
            let base: Self
            if let richRead { base = try Self(richRead: richRead, reference: reference, title: title) }
            else { base = try Self(plainRead: read, reference: reference, title: title) }
            retainedRead = read; information = base.information; children = base.children
            details = base.details; editableIDs = richRead == nil ? [] : base.editableIDs
            assetIDs = Set(assetRead.references.compactMap { row in
                row.supported && row.reference != nil ? row.blockID : nil
            })
        } else if let richRead {
            try richRead.requireSameWindow(read)
            try self.init(richRead: richRead, reference: reference, title: title)
        } else {
            try self.init(plainRead: read, reference: reference, title: title)
        }
    }

    private init(plainRead read: AnyTorahQuoteRead, reference: UnifiedDocumentReference, title: String) throws {
        // The original validator owns topology, ordering, hierarchy, paragraph
        // style and ordinary row projection. It is not relaxed for the new mode.
        let base = try ManagedAnyStructuralProjection(
            read: read.editor, reference: reference, title: title)
        var editable = base.editableIDs
        var byID = Dictionary(uniqueKeysWithValues: base.children.map { ($0.id, $0) })
        for block in read.editor.blocks where !editable.contains(block.id) {
            guard let old = byID[block.id] else { throw ManagedAnyEditorError.invalidHierarchy }
            if let quote = try? Self.plainQuote(block, read: read, old: old, reference: reference),
               old.configurationData.parentId == reference.nativeObjectID ||
                 old.configurationData.parentId.map({ editable.contains($0) }) == true {
                byID[block.id] = quote
                editable.insert(block.id)
                continue
            }
            // Read-only textual content is still visible where the ORIGINAL
            // inline codec agrees with native display bytes. No unknown mark,
            // style/direction or opaque canonical field is guessed here.
            if block.type == "paragraph", block.marks.isEmpty, let style = block.paragraphStyle,
               style.direction == nil || style.direction == .natural,
               style.alignmentWasExplicit != true || (style.alignment != nil && style.alignment != .natural),
               let visible = try? ManagedAnyInlineCodec.read(source: block.rawText,
                   literal: block.literal, spaceID: reference.scope.spaceID,
                   objectID: reference.nativeObjectID),
               ManagedAnyCompleteEvidence.exact(visible.text, block.displayText) {
                let alignment: LayoutAlignment
                switch style.alignment {
                case .center: alignment = .center
                case .right: alignment = .right
                case .justified: alignment = .justify
                case .left, .natural, nil: alignment = .left
                }
                var fields = old.fields
                if style.alignmentWasExplicit == true, let alignment = style.alignment {
                    fields[PinkhaSchemaRoles.blockTextDirectionField] =
                        Google_Protobuf_Value(stringValue: "explicit:" + alignment.rawValue)
                }
                let text = BlockText(text: visible.text, marks: visible.marks, color: nil,
                    contentType: .text, checked: false, number: 1, iconEmoji: "", iconImage: "")
                byID[block.id] = .init(id: old.id, content: .text(text),
                    backgroundColor: old.backgroundColor, horizontalAlignment: alignment,
                    childrenIds: old.childrenIds, configurationData: old.configurationData, fields: fields)
                // Deliberately NOT editable: the complete native body grammar
                // cannot preserve a rich/marked source through this UI input.
            }
        }
        let rows = try base.children.map { old -> BlockInformation in
            guard let value = byID[old.id] else { throw ManagedAnyEditorError.invalidHierarchy }
            return value
        }
        guard let root = base.information.first else { throw ManagedAnyEditorError.invalidHierarchy }
        retainedRead = read; information = [root] + rows; children = rows
        details = base.details; editableIDs = editable; assetIDs = []
    }

    private init(richRead: AnyStructuralRichReadObservation,
                 reference: UnifiedDocumentReference, title: String) throws {
        // The same original validator owns topology/order. The rich style rows
        // are separate native DATA; opaque anyenc is never parsed in Swift.
        let base = try ManagedAnyStructuralProjection(read: richRead.window.editor,
            reference: reference, title: title)
        var editable = Set<String>()
        let rows = try zip(richRead.window.editor.blocks, base.children).map { block, old -> BlockInformation in
            guard ManagedAnyCompleteEvidence.exact(block.id, old.id) else {
                throw ManagedAnyEditorError.invalidHierarchy
            }
            let parent = old.configurationData.parentId
            guard parent == reference.nativeObjectID || parent.map({ editable.contains($0) }) == true,
                  let row = richRead.style(for: block.id), row.supported,
                  let style = row.style?.object,
                  let projected = try? Self.richText(block, style: style, old: old, reference: reference) else {
                return BlockInformation(id: old.id, content: .unsupported,
                    backgroundColor: old.backgroundColor, horizontalAlignment: old.horizontalAlignment,
                    childrenIds: old.childrenIds, configurationData: old.configurationData, fields: old.fields)
            }
            // Code language/body uses a different uncaptured original editor.
            // This first rich route admits only the real text-row command path.
            if block.type != "code", !block.rawText.lowercased().contains("pinkha-anchor:") {
                editable.insert(block.id)
            }
            return projected
        }
        guard let root = base.information.first else { throw ManagedAnyEditorError.invalidHierarchy }
        retainedRead = richRead.window; information = [root] + rows; children = rows
        details = base.details; editableIDs = editable; assetIDs = []
    }

    static func richText(_ block: AnyStructuralBlock, style: [String: AnyJSON],
                         old: BlockInformation, reference: UnifiedDocumentReference) throws -> BlockInformation {
        guard style["pinkhaWritingDirection"] == nil || style["pinkhaWritingDirection"]?.string == "natural" else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("richForcedDirection")
        }
        let kind: BlockText.Style
        switch block.type {
        case "paragraph": kind = .text
        case "heading":
            switch style["level"]?.integer {
            case 1: kind = .header
            case 2: kind = .header2
            case 3: kind = .header3
            case 4: kind = .header4
            default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richHeadingLevel")
            }
        case "list_item":
            guard let ordered = style["ordered"]?.bool,
                  !ordered || style["number"]?.integer != nil else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richListStyle")
            }
            kind = ordered ? .numbered : .bulleted
        case "check_list_item":
            guard style["checked"]?.bool != nil else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richCheckboxStyle")
            }
            kind = .checkbox
        case "quote": kind = .quote
        default: throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id)
        }
        guard !block.literal else { throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id) }
        let visible = try ManagedAnyInlineCodec.read(source: block.rawText, literal: false,
            spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID)
        guard ManagedAnyCompleteEvidence.exact(visible.text, block.displayText) else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id)
        }
        let alignment: LayoutAlignment
        switch style["pinkhaTextAlignment"]?.string {
        case "center": alignment = .center
        case "right": alignment = .right
        case "justified": alignment = .justify
        case "left", "natural", nil: alignment = .left
        default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richAlignment")
        }
        var fields = old.fields
        if style["pinkhaAlignmentWasExplicit"]?.bool == true {
            guard let raw = style["pinkhaTextAlignment"]?.string, raw != "natural" else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richExplicitAlignment")
            }
            fields[PinkhaSchemaRoles.blockTextDirectionField] = Google_Protobuf_Value(stringValue: "explicit:" + raw)
        }
        let text = BlockText(text: visible.text, marks: visible.marks, color: nil, contentType: kind,
            checked: style["checked"]?.bool ?? false, number: Int(style["number"]?.integer ?? 1),
            iconEmoji: "", iconImage: "")
        return .init(id: old.id, content: .text(text), backgroundColor: old.backgroundColor,
            horizontalAlignment: alignment, childrenIds: old.childrenIds,
            configurationData: old.configurationData, fields: fields)
    }

    private static func plainQuote(_ block: AnyStructuralBlock, read: AnyTorahQuoteRead,
                                   old: BlockInformation, reference: UnifiedDocumentReference) throws -> BlockInformation? {
        guard block.type == "quote", block.supportsPlainKeyboard, !block.literal,
              let effect = read.native.effects.first(where: {
                  ManagedAnyCompleteEvidence.exact($0.finalBlockID, block.id) &&
                  $0.currentTargetState == .active
              }),
              ManagedAnyCompleteEvidence.exact(block.birthCID, effect.changeID),
              ManagedAnyCompleteEvidence.exact(block.originID, effect.finalBlockID),
              effect.quoteDirection == .natural,
              block.original["StyleProjectionContract"]?.string == AnyStructuralParagraphStyle.contract,
              let style = block.original["Style"],
              try ManagedAnyCompleteEvidence.same(style, .object([
                  "pinkhaWritingDirection": .string("natural"),
                  "pinkhaTextAlignment": .string("natural")
              ])) else { return nil }
        let visible = try ManagedAnyInlineCodec.read(source: block.rawText, literal: false,
            spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID)
        guard ManagedAnyCompleteEvidence.exact(visible.text, block.rawText),
              ManagedAnyCompleteEvidence.exact(visible.text, block.displayText),
              visible.marks.marks.isEmpty, visible.marks.unknownFields == .init() else { return nil }
        // Only an original natural-direction quote is represented by this row.
        // Forced-direction quotes stay preserved/read-only until the renderer
        // has a qualified lossless direction adapter. Historical QuoteUTF8 is
        // never compared with or substituted for this current edited text.
        let text = BlockText(text: visible.text, marks: visible.marks, color: nil,
            contentType: .quote, checked: false, number: 1, iconEmoji: "", iconImage: "")
        return .init(id: old.id, content: .text(text), backgroundColor: old.backgroundColor,
            horizontalAlignment: old.horizontalAlignment, childrenIds: old.childrenIds,
            configurationData: old.configurationData, fields: old.fields)
    }
}
#endif
