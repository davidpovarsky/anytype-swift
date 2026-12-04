#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// A local UIKit capture and its immutable complete native base. This is not a
/// Group, receipt, writer lease or a source of native block identifiers.
struct ManagedAnyCompleteRichCapture: Sendable {
    let base: ManagedAnyCompleteReadObservation
    let revision: UInt64
    let blockID: String
    let visibleInput: EditorCapturedTextInput?
    let isBodyInput: Bool
    let request: AnyStructuralRichCaptureRequest?

    var isComposing: Bool { visibleInput?.isComposing == true }
}

struct ManagedAnyCompleteRichWriteObservation: Sendable {
    let native: AnyStructuralRichOperationObservation
    let retained: AnyStructuralRichRetainedInput
    let current: ManagedAnyCompleteReadObservation?
}

enum ManagedAnyCompleteRichDispatch: Sendable {
    case deferred
    case unchanged(ManagedAnyCompleteRichCapture)
    case observed(ManagedAnyCompleteRichWriteObservation)
}

/// The public retained state keeps a rich draft separate from a legacy plain
/// keyboard draft; the document still admits only ONE native pending intent.
public struct AnyManagedCompleteRichEditorDraft: Sendable {
    public let base: AnyTorahQuoteRead
    public let nativeBlockID: String
    public let revision: UInt64
    public let request: AnyJSON?
    public let displayedText: String?
    public let originalMarks: Data?
    public let selectionUTF16: NSRange?
    public let isComposing: Bool
}

enum ManagedAnyCompleteRichInput {
    static func protectedIDs(_ read: AnyTorahQuoteRead) throws -> Set<Data> {
        guard let value = read.editor.original["Bindings"] else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        let bindings: [AnyJSON]
        if value == .null { bindings = [] }
        else if let rows = value.array { bindings = rows }
        else { throw AnyManagedCompleteEditorFailure.unavailable }
        var protected = Set<Data>()
        for binding in bindings {
            guard let value = binding["Targets"] else { throw AnyManagedCompleteEditorFailure.unavailable }
            let targets: [AnyJSON]
            if value == .null { targets = [] }
            else if let rows = value.array { targets = rows }
            else { throw AnyManagedCompleteEditorFailure.unavailable }
            for target in targets {
                guard let id = target.string else { throw AnyManagedCompleteEditorFailure.unavailable }
                protected.insert(Data(id.utf8))
            }
        }
        for effect in read.native.effects where effect.currentTargetState == .active {
            if let block = read.editor.block(effect.finalBlockID),
               ManagedAnyCompleteEvidence.exact(block.birthCID, effect.changeID),
               ManagedAnyCompleteEvidence.exact(block.originID, effect.finalBlockID) {
                protected.insert(Data(block.id.utf8))
            }
        }
        return protected
    }

    static func requireSource(_ source: String) throws {
        guard source.utf8.count <= 65_536, !source.utf8.contains(0),
              !source.lowercased().contains("pinkha-anchor:") else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("richReservedOrLargeSource")
        }
    }

    static func requireVisible(_ input: EditorCapturedTextInput) throws {
        guard input.value.text.utf8.count <= 65_536, !input.value.text.utf8.contains(0),
              input.value.marks.marks.count <= 4096,
              input.value.marks.unknownFields == .init(),
              try input.value.marks.serializedData().count <= 1 << 20,
              input.selection.location != NSNotFound,
              input.selection.location >= 0, input.selection.length >= 0 else {
            throw AnyManagedCompleteEditorFailure.inputLimit
        }
        _ = try AnyInlineMarkdown(literal: input.value.text).sourceRange(for: input.selection)
    }

    static func sameVisible(_ left: MiddlewareString, _ right: MiddlewareString,
                            reference: UnifiedDocumentReference) throws -> Bool {
        try ManagedAnyInlineCodec.equivalent(left, right,
            spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID)
    }

    /// A single scalar-aligned splice. Prefix/suffix bytes remain the exact
    /// originals; this does not serialize Markdown from a displayed buffer.
    static func difference(from old: String, to new: String) -> (NSRange, String) {
        let left = Array(old.unicodeScalars), right = Array(new.unicodeScalars)
        var prefix = 0
        while prefix < left.count && prefix < right.count && left[prefix] == right[prefix] { prefix += 1 }
        var suffix = 0
        while suffix < left.count - prefix && suffix < right.count - prefix &&
            left[left.count - suffix - 1] == right[right.count - suffix - 1] { suffix += 1 }
        let start = left[..<prefix].reduce(0) { $0 + ($1.value > 0xffff ? 2 : 1) }
        let length = left[prefix..<(left.count - suffix)].reduce(0) { $0 + ($1.value > 0xffff ? 2 : 1) }
        let replacement = String(String.UnicodeScalarView(right[prefix..<(right.count - suffix)]))
        return (.init(location: start, length: length), replacement)
    }

    static func inlineOperation(block: AnyStructuralBlock, input: EditorCapturedTextInput,
                                reference: UnifiedDocumentReference,
                                formatting: AnyInlineTraits? = nil) throws -> AnyStructuralRichOperation? {
        try requireSource(block.rawText); try requireVisible(input)
        guard !input.isComposing, !block.literal, block.type != "code", block.type != "divider" else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id)
        }
        let parsed = AnyInlineMarkdown(block.rawText)
        guard parsed.isEditable, ManagedAnyCompleteEvidence.exact(parsed.display, block.displayText) else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id)
        }
        let candidate: String
        if let formatting {
            let before = try ManagedAnyInlineCodec.read(source: block.rawText, literal: false,
                spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID)
            guard try sameVisible(before, input.value, reference: reference), input.selection.length > 0 else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            candidate = try parsed.toggling(formatting, to: input.selection)
        } else {
            let (range, text) = difference(from: parsed.display, to: input.value.text)
            candidate = try parsed.replacing(displayRange: range, withLiteral: text)
            // The original codec is used only to READ this preserving candidate.
            // Its full reconstruction writer is deliberately never called.
            let projected = try ManagedAnyInlineCodec.read(source: candidate, literal: false,
                spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID)
            guard try sameVisible(projected, input.value, reference: reference) else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richDisplaySourceMapping")
            }
        }
        try requireSource(candidate)
        guard !ManagedAnyCompleteEvidence.exact(candidate, block.rawText) else { return nil }
        let (range, replacement) = difference(from: block.rawText, to: candidate)
        return try .setInline(blockID: block.id, sourceInlineMarkdown: block.rawText,
                              sourceRangeUTF16: range, replacementInlineMarkdown: replacement)
    }

    static func trait(_ markup: MarkupType) throws -> AnyInlineTraits {
        switch markup {
        case .bold: return .bold
        case .italic: return .italic
        case .strikethrough: return .strike
        case .keyboard: return .code
        default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richMarkup")
        }
    }

    static func style(_ requested: BlockText.Style, current: [String: AnyJSON]) throws
        -> (AnyStructuralRichBlockType, [String: AnyJSON]) {
        let type: AnyStructuralRichBlockType
        var wanted = current
        // Type-specific removals are explicit native field patches. Unknown
        // style was already refused as a whole by the typed native read.
        for key in ["level", "ordered", "number", "checked", "lang"] { wanted.removeValue(forKey: key) }
        switch requested {
        case .text: type = .paragraph
        case .header: type = .heading; wanted["level"] = .integer(1)
        case .header2: type = .heading; wanted["level"] = .integer(2)
        case .header3: type = .heading; wanted["level"] = .integer(3)
        case .header4: type = .heading; wanted["level"] = .integer(4)
        case .bulleted: type = .listItem; wanted["ordered"] = .bool(false)
        case .numbered:
            type = .listItem; wanted["ordered"] = .bool(true)
            // Preserve an actual existing ordinal. A newly selected numbered
            // style explicitly starts at one; there is no hidden renumbering.
            wanted["number"] = current["number"] ?? .integer(1)
        case .checkbox:
            type = .checkListItem; wanted["checked"] = current["checked"] ?? .bool(false)
        case .quote: type = .quote
        default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richBlockStyle")
        }
        var patch: [String: AnyJSON] = [:]
        for key in Set(current.keys).union(wanted.keys) where current[key] != wanted[key] {
            patch[key] = wanted[key] ?? .null
        }
        return (type, patch)
    }

    static func placement(_ value: BlockPosition) throws -> AnyStructuralRichPlacement {
        switch value {
        case .top: return .before
        case .bottom: return .after
        case .inner: return .lastChild
        default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richPlacement")
        }
    }

    static func operation(_ command: EditorCapturedRichCommand, block: AnyStructuralBlock,
                          base: AnyStructuralRichReadObservation,
                          reference: UnifiedDocumentReference,
                          visible: EditorCapturedTextInput?) throws -> AnyStructuralRichOperation? {
        guard let styleRow = base.style(for: block.id), styleRow.supported,
              let style = styleRow.style?.object else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(block.id)
        }
        let protected = try protectedIDs(base.window)
        switch command {
        case .format:
            guard !protected.contains(Data(block.id.utf8)) || block.type == "quote" else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richProtectedBody")
            }
        case .insertParagraph: break // before/after does not mutate the target
        case .move(_, let targetID, let position):
            var subtree = Set([Data(block.id.utf8)])
            for row in base.window.editor.blocks where subtree.contains(Data(row.parentID.utf8)) {
                subtree.insert(Data(row.id.utf8))
            }
            guard !subtree.contains(Data(targetID.utf8)),
                  subtree.isDisjoint(with: protected),
                  !base.window.editor.blocks.contains(where: { subtree.contains(Data($0.id.utf8)) &&
                      ($0.rawText.lowercased().contains("pinkha-anchor:") || base.style(for: $0.id)?.supported != true) }),
                  let target = base.window.editor.block(targetID) else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richProtectedSubtree")
            }
            let parent = try placement(position) == .lastChild ? target.id : target.parentID
            guard !protected.contains(Data(parent.utf8)), !subtree.contains(Data(parent.utf8)) else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richProtectedParent")
            }
        default:
            guard !protected.contains(Data(block.id.utf8)),
                  !block.rawText.lowercased().contains("pinkha-anchor:") else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richProtectedRow")
            }
        }
        switch command {
        case let .format(markup):
            guard let visible else { throw AnyManagedCompleteEditorFailure.staleCapture }
            return try inlineOperation(block: block, input: visible, reference: reference,
                                       formatting: trait(markup))
        case let .style(requested):
            let (type, patch) = try self.style(requested, current: style)
            if type.rawValue == block.type && patch.isEmpty { return nil }
            return try .setStyle(blockID: block.id, type: type, patch: patch)
        case let .checked(value):
            guard block.type == "check_list_item" else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richCheckbox")
            }
            if style["checked"] == .bool(value) { return nil }
            return try .setStyle(blockID: block.id, patch: ["checked": .bool(value)])
        case let .alignment(value):
            let raw: String
            switch value {
            case .left: raw = "left"
            case .right: raw = "right"
            case .center: raw = "center"
            case .justify: raw = "justified"
            default: throw AnyManagedCompleteEditorFailure.unsupportedAction("richAlignment")
            }
            let patch: [String: AnyJSON] = ["pinkhaTextAlignment": .string(raw),
                                           "pinkhaAlignmentWasExplicit": .bool(true)]
            if patch.allSatisfy({ style[$0.key] == $0.value }) { return nil }
            return try .setStyle(blockID: block.id, patch: patch)
        case .insertParagraph:
            return try .insert(relativeTo: block.id, placement: .after, type: .paragraph)
        case let .move(targetContextID, targetID, position):
            guard ManagedAnyCompleteEvidence.exact(targetContextID, reference.nativeObjectID) else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("richCrossDocumentMove")
            }
            return try .move(blockID: block.id, relativeTo: targetID, placement: placement(position))
        case .remove: return try .remove(blockID: block.id)
        }
    }
}

/// These are DATA joins, never an acceptance constructor. The live provider and
/// original owner must supply the actual Store observation after postflight.
enum ManagedAnyCompleteRichEvidence {
    static func requireWriter(_ capabilities: AnyStructuralRichCapabilities) throws {
        guard capabilities.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    }

    static func requireRetained(_ retained: AnyStructuralRichRetainedInput, request: AnyJSON) throws {
        guard request["Contract"]?.string == AnyStructuralRichContract.contract,
              request["OperationID"]?.string == retained.operationID,
              try ManagedAnyCompleteEvidence.same(request, retained.request) else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        if let proposal = retained.proposal {
            guard proposal["Contract"]?.string == AnyStructuralRichContract.contract,
                  let echoed = proposal["Request"], try ManagedAnyCompleteEvidence.same(echoed, request),
                  proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                  proposal["CurrentWriterLeaseGranted"]?.bool == false,
                  proposal["Input"]?["Contract"]?.string == AnyStructuralRichContract.contract,
                  let op = proposal["Input"]?["Operation"], let requested = request["Operation"],
                  try ManagedAnyCompleteEvidence.same(op, requested),
                  let input = proposal["Input"]?["Input"],
                  input["Contract"]?.string == AnyStructuralContract.service,
                  input["Binding"]?["OperationID"]?.string == retained.operationID,
                  input["EpochCID"] == request["EpochCID"] else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
        }
    }

    static func requireSaved(_ value: ManagedAnyCompleteRichWriteObservation,
                             capture: ManagedAnyCompleteRichCapture,
                             reference: UnifiedDocumentReference,
                             selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil) throws -> (String, AnyJSON, AnyTorahQuoteRead) {
        guard let capabilities = value.current?.richCapabilities else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
            observed: capture.base.selectedWriterPolicy, selected: selectedWriterPolicy)
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
            observed: value.current?.selectedWriterPolicy, selected: selectedWriterPolicy)
        if let selectedWriterPolicy, let current = value.current {
            try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current,
                family: .rich, selected: selectedWriterPolicy)
        } else { try requireWriter(capabilities) }
        return try requireSavedRecord(value, capture: capture, reference: reference)
    }

    /// Shared only by strict production qualification and the separately scoped
    /// Debug fixture's false-declaration check. It never changes a declaration.
    static func requireSavedRecord(_ value: ManagedAnyCompleteRichWriteObservation,
                                   capture: ManagedAnyCompleteRichCapture,
                                   reference: UnifiedDocumentReference) throws -> (String, AnyJSON, AnyTorahQuoteRead) {
        guard let input = capture.request, let base = capture.base.richRead,
              value.native.phase == .verifiedProvisional,
              value.native.nativeFailure == nil, value.native.currentReadError == nil,
              value.native.operationID == input.operationID,
              let current = value.current, current.reference == reference,
              let rich = current.richRead, let nativeCurrent = value.native.current,
              let receipt = value.native.receipt, let proposal = value.retained.proposal else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireRetained(value.retained, request: input.request)
        try rich.requireSameWindow(nativeCurrent)
        try rich.requireSameWindow(current.read)
        guard receipt["Contract"]?.string == AnyStructuralRichContract.contract,
              let record = receipt["Record"], record["Contract"]?.string == AnyStructuralContract.service,
              record["NativeRecordObserved"]?.bool == true,
              let changeID = record["ChangeID"]?.string, !changeID.isEmpty,
              let binding = record["Binding"], let originalBinding = proposal["Input"]?["Input"]?["Binding"],
              try ManagedAnyCompleteEvidence.same(binding, originalBinding),
              binding["OperationID"]?.string == input.operationID,
              binding["AccountID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.scope.accountID) }) == true,
              binding["SpaceID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.scope.spaceID) }) == true,
              binding["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true,
              record["EpochCID"] == input.request["EpochCID"],
              record["SeedActivationCID"]?.string == rich.window.editor.seedCID,
              record["SeedSHA256"]?.string == rich.window.editor.seedSHA256,
              value.native.historicalChangeID == changeID,
              let outcome = try rich.window.editor.outcome(changeID),
              outcome["Status"]?.string == "applied-provisionally",
              let observedOutcome = value.native.outcome,
              try ManagedAnyCompleteEvidence.same(outcome, observedOutcome) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireReadback(input.operation, base: base, current: rich, record: record,
                            proposal: proposal, changeID: changeID, focusID: value.native.focusID)
        return (changeID, receipt, current.read)
    }

    static func requireReadback(_ operation: AnyStructuralRichOperation,
                               base: AnyStructuralRichReadObservation,
                               current: AnyStructuralRichReadObservation,
                               record: AnyJSON, proposal: AnyJSON,
                               changeID: String, focusID: String?) throws {
        let before = base.window.editor, after = current.window.editor
        let payloadKey: String
        switch operation.kind {
        case .setInline: payloadKey = "Inline"
        case .setStyle: payloadKey = "Style"
        case .insert: payloadKey = "Insert"
        case .move: payloadKey = "Move"
        case .remove: payloadKey = "Remove"
        }
        guard let payload = operation.original[payloadKey] else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        var touched: String?
        let oldIDs = before.blocks.map { Data($0.id.utf8) }
        let newIDs = after.blocks.map { Data($0.id.utf8) }
        switch operation.kind {
        case .setInline, .setStyle, .move:
            guard let id = payload["BlockID"]?.string, let old = before.block(id),
                  let new = after.block(id), focusID.map({ ManagedAnyCompleteEvidence.exact($0, id) }) == true,
                  oldIDs.count == newIDs.count, Set(oldIDs) == Set(newIDs),
                  ManagedAnyCompleteEvidence.exact(old.originID, new.originID),
                  ManagedAnyCompleteEvidence.exact(old.birthCID, new.birthCID),
                  ManagedAnyCompleteEvidence.exact(old.stateWriter, new.stateWriter) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id
            guard let oldStyle = base.style(for: id)?.style?.object,
                  let newStyle = current.style(for: id)?.style?.object else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            if operation.kind == .setInline {
                guard let source = payload["SourceInlineMarkdown"]?.string,
                      let start = payload["SourceStartUTF16"]?.integer,
                      let length = payload["SourceLengthUTF16"]?.integer,
                      let replacement = payload["ReplacementInlineMarkdown"]?.string,
                      ManagedAnyCompleteEvidence.exact(source, old.rawText),
                      start >= 0, length >= 0, start <= Int64(source.utf16.count),
                      length <= Int64(source.utf16.count) - start else {
                    throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
                }
                let expected = (source as NSString).replacingCharacters(
                    in: .init(location: Int(start), length: Int(length)), with: replacement)
                guard ManagedAnyCompleteEvidence.exact(expected, new.rawText), old.type == new.type,
                      ManagedAnyCompleteEvidence.exact(old.parentID, new.parentID), old.position == new.position,
                      try ManagedAnyCompleteEvidence.same(.object(oldStyle), .object(newStyle)) else {
                    throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
                }
            } else if operation.kind == .setStyle {
                guard let patch = payload["Patch"]?.object else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
                var expected = oldStyle
                for (key, value) in patch {
                    if value == .null { expected.removeValue(forKey: key) } else { expected[key] = value }
                }
                guard new.type == (payload["Type"]?.string ?? old.type),
                      ManagedAnyCompleteEvidence.exact(old.rawText, new.rawText),
                      ManagedAnyCompleteEvidence.exact(old.parentID, new.parentID), old.position == new.position,
                      try ManagedAnyCompleteEvidence.same(.object(expected), .object(newStyle)) else {
                    throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
                }
            } else {
                guard old.type == new.type, ManagedAnyCompleteEvidence.exact(old.rawText, new.rawText),
                      try ManagedAnyCompleteEvidence.same(.object(oldStyle), .object(newStyle)) else {
                    throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
                }
                try requirePlacement(new, payload: payload, read: after)
            }
            if operation.kind != .move, oldIDs != newIDs { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
        case .insert:
            guard let id = focusID, let new = after.block(id), before.block(id) == nil,
                  let nativeIDs = record["NativeRecordIDs"]?.array, nativeIDs.count > 1,
                  nativeIDs[1].string.map({ ManagedAnyCompleteEvidence.exact($0, id) }) == true, proposal["FocusBirth"]?.integer == 0,
                  proposal["FocusID"]?.string == "",
                  newIDs.count == oldIDs.count + 1,
                  newIDs.filter({ $0 != Data(id.utf8) }) == oldIDs,
                  ManagedAnyCompleteEvidence.exact(new.originID, id),
                  ManagedAnyCompleteEvidence.exact(new.birthCID, changeID),
                  ManagedAnyCompleteEvidence.exact(new.stateWriter, changeID),
                  new.type == payload["Type"]?.string,
                  payload["InlineMarkdown"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, new.rawText) }) == true,
                  let actualStyle = current.style(for: id)?.style, let expectedStyle = payload["Style"],
                  try ManagedAnyCompleteEvidence.same(actualStyle, expectedStyle) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id
            try requirePlacement(new, payload: payload, read: after)
        case .remove:
            guard let id = payload["BlockID"]?.string, before.block(id) != nil,
                  after.block(id) == nil, focusID == nil,
                  newIDs == oldIDs.filter({ $0 != Data(id.utf8) }) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id
        }
        // Unknown blocks, fields, metadata and assets are not converted into an
        // editable model. Unaffected native rows must remain byte-identical.
        for old in before.blocks where touched.map({ !ManagedAnyCompleteEvidence.exact($0, old.id) }) ?? true {
            guard let new = after.block(old.id), old.canonicalContent == new.canonicalContent,
                  ManagedAnyCompleteEvidence.exact(old.stateWriter, new.stateWriter), ManagedAnyCompleteEvidence.exact(old.parentID, new.parentID),
                  old.position == new.position, ManagedAnyCompleteEvidence.exact(old.originID, new.originID), ManagedAnyCompleteEvidence.exact(old.birthCID, new.birthCID) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
        }
    }

    private static func requirePlacement(_ block: AnyStructuralBlock, payload: AnyJSON,
                                         read: AnyStructuralRead) throws {
        guard let targetID = payload["TargetID"]?.string, let target = read.block(targetID),
              let placement = payload["Placement"]?.string,
              let typed = AnyStructuralRichPlacement(rawValue: placement) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        let expectedParent = (typed == .firstChild || typed == .lastChild) ? target.id : target.parentID
        let siblings = read.blocks.filter { ManagedAnyCompleteEvidence.exact($0.parentID, expectedParent) }
        guard ManagedAnyCompleteEvidence.exact(block.parentID, expectedParent),
              let actual = siblings.firstIndex(where: { ManagedAnyCompleteEvidence.exact($0.id, block.id) }) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        let valid: Bool
        switch typed {
        case .firstChild: valid = actual == 0
        case .lastChild: valid = actual == siblings.count - 1
        case .before:
            valid = siblings.indices.contains(actual + 1) && ManagedAnyCompleteEvidence.exact(siblings[actual + 1].id, target.id)
        case .after:
            valid = actual > 0 && ManagedAnyCompleteEvidence.exact(siblings[actual - 1].id, target.id)
        }
        guard valid else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
    }
}
#endif
