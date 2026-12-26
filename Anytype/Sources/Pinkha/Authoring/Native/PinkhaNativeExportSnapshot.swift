import Foundation
import Factory
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import DeepLinks

/// A transient projection of the current native object. This does not save,
/// serialize or normalize document content, and never reads another Space.
@MainActor
enum PinkhaNativeExportSnapshot {
    enum Failure: LocalizedError {
        case unavailableDocument, changedDocument, invalidStructure
        case unsupportedContent(String), invalidFootnote, foreignAssociation

        var errorDescription: String? {
            switch self {
            case .unavailableDocument:
                String(localized: "The document is no longer available. Reopen it and try exporting again.")
            case .changedDocument:
                String(localized: "The document changed while preparing the export. Try again to export the current version.")
            case .invalidStructure:
                String(localized: "The document structure could not be verified. No export was created.")
            case .unsupportedContent(let kind):
                String(localized: "This export cannot preserve a document element:") + " " + kind
            case .invalidFootnote:
                String(localized: "A footnote has an invalid anchor. Repair the footnote before exporting.")
            case .foreignAssociation:
                String(localized: "A source association does not belong to this document. No export was created.")
            }
        }
    }

    private struct Scope {
        let accountID: String
        let spaceID: String
        let objectID: String
    }

    private struct NativeState {
        let blocks: [Anytype_Model_Block]
        let details: ObjectDetails
        let fence: [Data]
    }

    private struct LinkedDocument {
        let title: String
        let url: URL
    }

    /// The host commits its current native text editor before calling this.
    /// A native read on both sides of the one association query rejects mixed
    /// revisions. Read-only documents remain exportable under native read ACLs.
    static func capture(
        document: any BaseDocumentProtocol,
        locale: Locale = .current,
        citationStyle: TorahReferenceFormatStyle = .localized,
        associations: AnytypeTorahAssociationRepository = .init(),
        accountStorage: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage(),
        forNavigation: Bool = false,
        nativeOwner: EditorDocumentWriteOwner? = nil
    ) async throws -> PinkhaDocumentExportSnapshot {
        guard let nativeOwner else { throw Failure.unavailableDocument }
        try nativeOwner.validateDocument(document)
        let operation: @MainActor @Sendable () async throws -> PinkhaDocumentExportSnapshot = {
            try await captureBound(document: document, locale: locale, citationStyle: citationStyle,
                associations: associations, accountStorage: accountStorage, forNavigation: forNavigation,
                nativeOwner: nativeOwner)
        }
        let allowed: Set<String> = ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"]
        // A read-only owner cannot close the editor's own writes, so `captureBound`
        // compares the visible text with the saved text instead.
        if forNavigation || nativeOwner.isReadOnly {
            return try await nativeOwner.performRead(contextId: document.objectId, spaceId: document.spaceId,
                rpcNames: allowed, operation: operation)
        }
        return try await nativeOwner.withExclusiveRead(contextId: document.objectId, spaceId: document.spaceId,
            rpcNames: allowed, operation: operation)
    }

    /// An ordinary document saves the last typing on its own path, which nothing here
    /// can wait for. Read again until the saved text is the text on screen; without
    /// this an export right after typing would miss the last words or be refused.
    static func whenSaved(
        _ capture: () async throws -> PinkhaDocumentExportSnapshot
    ) async throws -> PinkhaDocumentExportSnapshot {
        for _ in 0..<20 {
            do {
                return try await capture()
            } catch PinkhaAuthoringController.Failure.unsavedText, Failure.changedDocument {
                try await Task.sleep(for: .milliseconds(150))
            }
        }
        return try await capture()
    }

    private static func captureBound(
        document: any BaseDocumentProtocol, locale: Locale, citationStyle: TorahReferenceFormatStyle,
        associations: AnytypeTorahAssociationRepository, accountStorage: any BasicUserInfoStorageProtocol,
        forNavigation: Bool, nativeOwner: EditorDocumentWriteOwner
    ) async throws -> PinkhaDocumentExportSnapshot {
        let scope = Scope(accountID: accountStorage.usersId,
                          spaceID: document.spaceId, objectID: document.objectId)
        try validate(document, scope: scope, accounts: accountStorage)
        let visibleBefore = try visibleFence(document)
        let before = try await read(document, scope: scope, accounts: accountStorage)
        if nativeOwner.isReadOnly, !forNavigation { try requireSavedText(before, document: document) }
        let records = try await associations.listAssociationRecords(
            objectId: scope.objectID, spaceId: scope.spaceID)
        try validate(document, scope: scope, accounts: accountStorage)
        let links: [String: LinkedDocument]
        if forNavigation { links = [:] }
        else { links = try await linkedDocuments(in: before, document: document,
            scope: scope, accounts: accountStorage, nativeOwner: nativeOwner) }
        let images = try await captureImages(in: before, document: document,
            scope: scope, accounts: accountStorage, nativeOwner: nativeOwner, forNavigation: forNavigation)
        let after = try await read(document, scope: scope, accounts: accountStorage)
        guard before.fence == after.fence,
              visibleBefore == (try visibleFence(document)) else { throw Failure.changedDocument }
        try validateImageDetails(images, document: document, scope: scope)
        let projected = try project(after, records: records, links: links, images: images,
            document: document, scope: scope, locale: locale, forNavigation: forNavigation)
        try validate(document, scope: scope, accounts: accountStorage)
        return try PinkhaDocumentExportSnapshot(
            spaceID: scope.spaceID, objectID: scope.objectID, title: after.details.name,
            localeIdentifier: locale.identifier, blocks: projected.blocks,
            citationStyle: citationStyle, exportRestrictions: projected.restrictions)
            .validated(requireExportable: !forNavigation, supportsImages: !forNavigation, supportsTextColors: true)
    }

    private static func validate(_ document: any BaseDocumentProtocol, scope: Scope,
                                 accounts: any BasicUserInfoStorageProtocol) throws {
        try Task.checkCancellation()
        guard !scope.accountID.isEmpty, !scope.spaceID.isEmpty, !scope.objectID.isEmpty,
              exact(accounts.usersId, scope.accountID), exact(document.spaceId, scope.spaceID),
              exact(document.objectId, scope.objectID), document.isOpened, document.mode.isHandling,
              document.details?.isDeleted != true else { throw Failure.unavailableDocument }
    }

    private static func read(_ document: any BaseDocumentProtocol, scope: Scope,
                             accounts: any BasicUserInfoStorageProtocol) async throws -> NativeState {
        try validate(document, scope: scope, accounts: accounts)
        let response = try await ClientCommands.objectShow(.with {
            $0.contextID = scope.objectID
            $0.objectID = scope.objectID
            $0.spaceID = scope.spaceID
        }).invoke()
        try validate(document, scope: scope, accounts: accounts)
        let view = response.objectView
        guard exact(view.rootID, scope.objectID),
              let row = view.details.first(where: { exact($0.id, scope.objectID) }) else {
            throw Failure.unavailableDocument
        }
        let details = try ObjectDetails(protobufStruct: row.details)
        guard exact(details.id, scope.objectID), exact(details.spaceId, scope.spaceID),
              !details.isDeleted else { throw Failure.unavailableDocument }
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        // Deterministic protobuf bytes also detect Unicode-equivalent but
        // byte-different edits; Swift String equality alone cannot do that.
        let fence = try [row.details.serializedData(options: options),
                         view.restrictions.serializedData(options: options)] +
            view.blocks.sorted { $0.id.utf8.lexicographicallyPrecedes($1.id.utf8) }
                .map { try $0.serializedData(options: options) }
        return NativeState(blocks: view.blocks, details: details, fence: fence)
    }

    /// The title and description are filled in from the details, not saved as block text.
    private static func requireSavedText(_ state: NativeState, document: any BaseDocumentProtocol) throws {
        for block in state.blocks {
            guard case .some(.text(let saved)) = block.content,
                  saved.style != .title, saved.style != .description_ else { continue }
            guard let visible = document.infoContainer.get(id: block.id)?.textContent,
                  exact(visible.text, saved.text) else { throw Failure.changedDocument }
        }
    }

    private static func visibleFence(_ document: any BaseDocumentProtocol) throws -> [Data] {
        var stack = [document.objectId]
        var seen = Set<String>()
        var result: [Data] = []
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        while let id = stack.popLast() {
            guard seen.insert(id).inserted, let block = document.infoContainer.get(id: id) else {
                throw Failure.invalidStructure
            }
            // Some native chrome has no inverse converter. It still contributes
            // identity and child order; all authoritative fields are fenced above.
            let raw: Anytype_Model_Block?
            switch block.content {
            case .featuredRelations, .widget, .chat, .unsupported: raw = nil
            default: raw = BlockInformationConverter.convert(information: block)
            }
            if let raw {
                result.append(try raw.serializedData(options: options))
            } else {
                result.append(Data(block.id.utf8))
                result.append(contentsOf: block.childrenIds.map { Data($0.utf8) })
            }
            stack.append(contentsOf: block.childrenIds.reversed())
        }
        return result
    }

    private static func linkedDocuments(in state: NativeState, document: any BaseDocumentProtocol,
                                        scope: Scope, accounts: any BasicUserInfoStorageProtocol,
                                        nativeOwner: EditorDocumentWriteOwner)
        async throws -> [String: LinkedDocument] {
        let targets = Set(state.blocks.flatMap { block -> [String] in
            switch block.content {
            case .some(.link(let link)): return [link.targetBlockID]
            case .some(.text(let text)):
                return text.marks.marks.compactMap { mark in
                    mark.type == .mention || mark.type == .object ? mark.param : nil
                }
            default: return []
            }
        })
        var result: [String: LinkedDocument] = [:]
        for target in targets.sorted() {
            try validate(document, scope: scope, accounts: accounts)
            guard !target.isEmpty else { throw Failure.invalidStructure }
            let details: ObjectDetails
            if exact(target, scope.objectID) {
                details = state.details
            } else {
                // Native Object.Show enforces the original reader's access.
                // Read each distinct linked title once; never copy its body.
                let source = try nativeOwner.childSourceBinding()
                let spaceID = scope.spaceID
                let response = try await source.performRead(rpcNames: ["ObjectShow"]) {
                    try await ClientCommands.objectShow(.with {
                        $0.contextID = target
                        $0.objectID = target
                        $0.spaceID = spaceID
                    }).invoke()
                }
                try validate(document, scope: scope, accounts: accounts)
                guard exact(response.objectView.rootID, target),
                      let row = response.objectView.details.first(where: { exact($0.id, target) }) else {
                    throw Failure.unavailableDocument
                }
                details = try ObjectDetails(protobufStruct: row.details)
            }
            guard exact(details.id, target), exact(details.spaceId, scope.spaceID), !details.isDeleted,
                  let url = Container.shared.deepLinkParser().createUrl(
                    deepLink: .object(objectId: details.id, spaceId: details.spaceId), scheme: .main) else {
                throw Failure.unavailableDocument
            }
            let title = details.objectName.isEmpty ? details.name : details.objectName
            result[target] = LinkedDocument(title: title.isEmpty ? String(localized: "Untitled") : title, url: url)
        }
        return result
    }

    private static func captureImages(in state: NativeState, document: any BaseDocumentProtocol,
                                      scope: Scope, accounts: any BasicUserInfoStorageProtocol,
                                      nativeOwner: EditorDocumentWriteOwner, forNavigation: Bool)
        async throws -> [String: PinkhaNativeImageExportCapture.CapturedImage] {
        try await PinkhaNativeImageExportCapture.capture(
            blocks: state.blocks, rootID: scope.objectID, forNavigation: forNavigation,
            validate: {
                try nativeOwner.validateDocument(document)
                try validate(document, scope: scope, accounts: accounts)
            },
            read: { file in
                let target = file.metadata.targetObjectId
                let details = try imageDetails(target, document: document, scope: scope)
                guard let url = file.contentUrl else { throw Failure.unavailableDocument }
                // The same .original image URL, provider and default cache used
                // by Anytype. No forced refresh, resized image or new transport.
                let supplied = await AnytypeImageDownloader.retrieveImage(with: url)
                try Task.checkCancellation()
                try nativeOwner.validateDocument(document)
                try validate(document, scope: scope, accounts: accounts)
                let current = try imageDetails(target, document: document, scope: scope)
                guard exact(details.fileName, current.fileName) else { throw Failure.changedDocument }
                guard let supplied else { return nil }
                return .init(image: supplied.image, fileName: details.fileName,
                             data: { supplied.data() })
            })
    }

    private static func imageDetails(_ id: String, document: any BaseDocumentProtocol,
                                     scope: Scope) throws -> FileDetails {
        guard let original = document.detailsStorage.get(id: id),
              exact(original.id, id), exact(original.spaceId, scope.spaceID), !original.isDeleted else {
            throw Failure.unavailableDocument
        }
        let details = FileDetails(objectDetails: original)
        guard details.fileContentType == .image else { throw Failure.unsupportedContent("native image object type") }
        return details
    }

    private static func validateImageDetails(
        _ images: [String: PinkhaNativeImageExportCapture.CapturedImage],
        document: any BaseDocumentProtocol, scope: Scope
    ) throws {
        for captured in images.values {
            try Task.checkCancellation()
            let current = try imageDetails(captured.image.nativeObjectID, document: document, scope: scope)
            guard exact(current.fileName, captured.image.fileName) else { throw Failure.changedDocument }
        }
    }

    private static func project(_ state: NativeState, records: [TorahStoredAssociationRecord],
                                links: [String: LinkedDocument],
                                images: [String: PinkhaNativeImageExportCapture.CapturedImage],
                                document: any BaseDocumentProtocol, scope: Scope,
                                locale: Locale, forNavigation: Bool) throws
        -> (blocks: [PinkhaAuthoringBlock], restrictions: [String]) {
        guard Set(state.blocks.map(\.id)).count == state.blocks.count else { throw Failure.invalidStructure }
        let byID = Dictionary(uniqueKeysWithValues: state.blocks.map { ($0.id, $0) })
        guard byID[scope.objectID] != nil else { throw Failure.invalidStructure }
        var ordered: [Anytype_Model_Block] = []
        var stack: [(id: String, depth: Int)] = [(scope.objectID, 0)]
        var seen = Set<String>()
        while let next = stack.popLast() {
            try Task.checkCancellation()
            guard next.depth < 256, seen.insert(next.id).inserted,
                  let block = byID[next.id] else { throw Failure.invalidStructure }
            ordered.append(block)
            stack.append(contentsOf: block.childrenIds.reversed().map { ($0, next.depth + 1) })
        }
        guard seen.count == state.blocks.count else { throw Failure.invalidStructure }

        var citations: [String: [TorahAssociationItem]] = [:]
        for record in records {
            guard exact(record.spaceId, scope.spaceID), exact(record.objectId, scope.objectID) else {
                throw Failure.foreignAssociation
            }
            let target = record.blockId ?? scope.objectID
            // Deleted blocks cannot contribute a citation to a different block.
            guard seen.contains(target) else { continue }
            citations[target, default: []].append(record.item)
        }

        // Reuse Anytype's own numbering, including its div-layout continuation.
        let container = InfoContainer()
        for block in ordered {
            guard let info = BlockInformationConverter.convert(block: block) else { throw Failure.invalidStructure }
            container.add(info)
        }
        _ = IndentationBuilder.build(container: container, id: scope.objectID)
        // The complete native tree above is unique, cycle-checked and bounded
        // to 255 ancestors before the original layout's recursive walk.
        // Use every content block so closed toggles still export their body.
        let nativeInfos = try ordered.map { block in
            guard let info = container.get(id: block.id) else { throw Failure.invalidStructure }
            return info
        }
        let indentations = exportIndentations(in: nativeInfos)
        var tableProjection = PinkhaNativeTableExportProjection.Projection()
        if !forNavigation {
            tableProjection = try PinkhaNativeTableExportProjection.build(blocks: ordered, container: container,
                                                                             locale: locale)
            for id in tableProjection.structuralIDs where citations[id]?.isEmpty == false {
                throw Failure.unsupportedContent("source citation attached to native table structure")
            }
        }

        var restrictions: [String] = []
        func requireExportSupport(_ element: String) throws {
            if forNavigation { restrictions.append(element) }
            else { throw Failure.unsupportedContent(element) }
        }
        var emitted = Set<String>()
        for block in ordered {
            guard let content = block.content else { throw Failure.invalidStructure }
            switch content {
            case .text, .div, .link: emitted.insert(block.id)
            case .file:
                if images[block.id] != nil { emitted.insert(block.id) }
                else { try requireExportSupport(contentDescription(content)) }
            case .table:
                if tableProjection.tables[block.id] != nil { emitted.insert(block.id) }
                else { try requireExportSupport(contentDescription(content)) }
            case .tableRow, .tableColumn:
                if !tableProjection.structuralIDs.contains(block.id) {
                    try requireExportSupport(contentDescription(content))
                }
            case .smartblock, .layout, .featuredRelations, .relation, .tableOfContents, .icon:
                if citations[block.id]?.isEmpty == false { emitted.insert(block.id) }
                if !forNavigation, try noteAnchor(block, scope: scope) != nil { throw Failure.invalidFootnote }
            default: try requireExportSupport(contentDescription(content))
            }
            if forNavigation { emitted.insert(block.id) }
        }
        // Flatten only original structural chrome. Retain every substantive
        // descendant and its native id; the full note subtree survives projection.
        var visibleChildren: [String: [String]] = [:]
        for block in ordered.reversed() {
            visibleChildren[block.id] = block.childrenIds.flatMap {
                emitted.contains($0) ? [$0] : (visibleChildren[$0] ?? [])
            }
        }
        for id in tableProjection.tables.keys {
            visibleChildren[id] = tableProjection.orderedCellIDs(in: id)
        }
        let projectionOrder = try tableProjection.ordered(ordered)
        let blocks = try projectionOrder.filter { emitted.contains($0.id) }.map { block in
            guard let info = container.get(id: block.id), let content = block.content else {
                throw Failure.invalidStructure
            }
            let values = citations[block.id] ?? []
            let children = visibleChildren[block.id] ?? []
            let indentation = indentations[block.id] ?? (level: 0, points: 0)
            switch content {
            case .text(let text):
                var textColor: PinkhaAuthoringTextColor?
                if !text.color.isEmpty {
                    do { textColor = try PinkhaNativeExportTextColor.resolve(text.color) }
                    catch { try requireExportSupport(String(localized: "unrecognized text color")) }
                }
                // The original checked-checkbox renderer has a foreground
                // override above both block and inline colors. Validate all
                // explicit names first, then retain that effective presentation.
                if let override = try PinkhaNativeExportTextColor.overrideColor(for: text) {
                    textColor = override
                }
                if !block.backgroundColor.isEmpty {
                    try requireExportSupport(String(localized: "background color"))
                }
                let (semantic, spans) = try textProjection(text, links: links,
                    spaceID: scope.spaceID, objectID: scope.objectID,
                    forNavigation: forNavigation, requireExportSupport: requireExportSupport)
                let presentation = writingPresentation(document: document, info: info, text: text.text, locale: locale)
                return PinkhaAuthoringBlock(id: block.id, text: semantic,
                    style: try style(text, info: info, requireExportSupport: requireExportSupport),
                    inlineStyles: spans, children: children,
                    direction: presentation.direction, alignment: presentation.alignment,
                    indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: try noteAnchor(block, scope: scope), citations: values,
                    textColor: textColor)
            case .table:
                if forNavigation {
                    return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                        indentationLevel: indentation.level, indentationPoints: indentation.points,
                        footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
                }
                let presentation = writingPresentation(document: document, info: info, text: "", locale: locale)
                return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                    direction: presentation.direction, alignment: presentation.alignment,
                    indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: noteAnchor(block, scope: scope), citations: values,
                    table: tableProjection.tables[block.id])
            case .file(let file):
                if forNavigation {
                    return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                        indentationLevel: indentation.level, indentationPoints: indentation.points,
                        footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
                }
                guard let captured = images[block.id], exact(captured.image.nativeObjectID, file.targetObjectID) else {
                    throw Failure.unavailableDocument
                }
                return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                    alignment: captured.alignment,
                    indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: noteAnchor(block, scope: scope), citations: values, image: captured.image)
            case .div:
                return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), style: .divider,
                    children: children, indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
            case .link(let link):
                if forNavigation {
                    try requireExportSupport(String(localized: "linked document requires an export snapshot"))
                    return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                        indentationLevel: indentation.level, indentationPoints: indentation.points,
                        footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
                }
                guard let target = links[link.targetBlockID] else { throw Failure.unavailableDocument }
                let presentation = writingPresentation(document: document, info: info,
                                                        text: target.title, locale: locale)
                return try PinkhaAuthoringBlock(id: block.id, text: .init(text: target.title),
                    inlineStyles: [.init(range: NSRange(location: 0, length: target.title.utf16.count),
                                         link: target.url)], children: children,
                    direction: presentation.direction, alignment: presentation.alignment,
                    indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
            default:
                // A source attached to native structural chrome remains visible
                // at that exact position, without fabricating document text.
                return try PinkhaAuthoringBlock(id: block.id, text: .init(text: ""), children: children,
                    indentationLevel: indentation.level, indentationPoints: indentation.points,
                    footnoteAnchor: noteAnchor(block, scope: scope), citations: values)
            }
        }
        return (blocks, Array(Set(restrictions)).sorted())
    }

    /// Input is the complete, validated native tree after IndentationBuilder.
    /// Match the original editor's content-only dictionary; a meta parent ends
    /// its ancestry walk. Original padding stays authoritative, with no copied
    /// constants or toggle-state read; text and numbering remain unchanged.
    static func exportIndentations(in blocks: [BlockInformation]) -> [String: (level: Int, points: Double)] {
        EditorCollectionFlowLayout.blockLayoutDetails(blockInfos: blocks.filter { $0.kind == .block })
            .mapValues { (level: $0.indentations.count, points: Double($0.indentations.totalIndentation)) }
    }

    static func style(_ text: Anytype_Model_Block.Content.Text,
                              info: BlockInformation,
                              requireExportSupport: (String) throws -> Void) throws -> PinkhaAuthoringBlockStyle {
        switch text.style {
        case .title: return .title
        case .paragraph, .description_, .toggle: return .paragraph
        case .header1, .toggleHeader1: return .heading(1)
        case .header2, .toggleHeader2: return .heading(2)
        case .header3, .toggleHeader3: return .heading(3)
        case .header4: return .heading(4)
        case .quote: return .quote
        case .code: return .code
        case .marked: return .bullet
        case .numbered:
            guard case .text(let value) = info.content else { throw Failure.invalidStructure }
            return .numbered(value.number)
        case .checkbox: return .checkbox(text.checked)
        case .callout, .UNRECOGNIZED:
            try requireExportSupport(String(describing: text.style))
            return .paragraph
        }
    }

    /// Parse the current ORIGINAL native block with the same semantic parser as
    /// the export snapshot. This grants no read authority and performs no RPC;
    /// mounted consumers retain their own account/document/lifetime validation.
    static func semanticText(in block: BlockInformation, spaceID: String,
                             objectID: String) throws -> PinkhaSemanticText? {
        try Task.checkCancellation()
        guard !spaceID.isEmpty, !objectID.isEmpty, !block.id.isEmpty else {
            throw Failure.invalidStructure
        }
        guard case .text = block.content else { return nil }
        guard let raw = BlockInformationConverter.convert(information: block),
              case .some(.text(let text)) = raw.content else { throw Failure.invalidStructure }
        return try textProjection(text, links: [:], spaceID: spaceID, objectID: objectID,
            forNavigation: true, requireExportSupport: { _ in }).0
    }

    private static func textProjection(_ text: Anytype_Model_Block.Content.Text,
                                       links: [String: LinkedDocument], spaceID: String, objectID: String,
                                       forNavigation: Bool,
                                       requireExportSupport: (String) throws -> Void) throws
        -> (PinkhaSemanticText, [PinkhaAuthoringSpan]) {
        if !text.unknownFields.data.isEmpty || !text.marks.unknownFields.data.isEmpty {
            try requireExportSupport(String(localized: "unrecognized text formatting"))
        }
        let foregroundOverride = try PinkhaNativeExportTextColor.overrideColor(for: text)
        var anchors: [PinkhaSemanticText.Mark] = []
        var spans: [PinkhaAuthoringSpan] = []
        for mark in text.marks.marks {
            let lower = Int(mark.range.from), upper = Int(mark.range.to)
            guard lower >= 0, upper > lower, mark.unknownFields.data.isEmpty,
                  mark.range.unknownFields.data.isEmpty else { throw Failure.invalidStructure }
            let range = NSRange(location: lower, length: upper - lower)
            try PinkhaSemanticText.validate(range, in: text.text, nonempty: true)
            let styles: PinkhaAuthoringInlineStyle
            switch mark.type {
            case .bold: styles = .bold
            case .italic: styles = .italic
            case .underscored: styles = .underline
            case .strikethrough: styles = .strikethrough
            case .keyboard: styles = .code
            case .textColor:
                do {
                    let color = try PinkhaNativeExportTextColor.resolve(mark.param)
                    spans.append(.init(range: range, textColor: foregroundOverride ?? color))
                } catch {
                    try requireExportSupport(String(localized: "unrecognized text color"))
                }
                continue
            case .mention, .object:
                if forNavigation {
                    try requireExportSupport(String(localized: "object mention requires an export snapshot"))
                    continue
                }
                guard let target = links[mark.param] else { throw Failure.unavailableDocument }
                spans.append(.init(range: range, link: target.url))
                continue
            case .link:
                guard let url = URL(string: mark.param) else { throw Failure.invalidStructure }
                if PinkhaSemanticTextAnchor.isReservedMarkerURL(url) {
                    let anchor = try PinkhaSemanticTextAnchor(markerURL: url)
                    guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else {
                        throw Failure.invalidFootnote
                    }
                    anchors.append(.init(anchor: anchor, range: range))
                } else {
                    spans.append(.init(range: range, link: url))
                }
                continue
            default:
                try requireExportSupport(String(describing: mark.type))
                continue
            }
            spans.append(.init(range: range, styles: styles))
        }
        return (try PinkhaSemanticText(text: text.text, marks: anchors), spans)
    }

    private static func noteAnchor(_ block: Anytype_Model_Block, scope: Scope) throws -> PinkhaSemanticTextAnchor? {
        guard let value = block.fields.fields["pinkha.authoring.footnote.v1"] else { return nil }
        if case .nullValue = value.kind { return nil }
        guard case .stringValue(let marker) = value.kind, let url = URL(string: marker) else {
            throw Failure.invalidFootnote
        }
        let anchor = try PinkhaSemanticTextAnchor(markerURL: url)
        guard anchor.belongsTo(spaceID: scope.spaceID, objectID: scope.objectID) else { throw Failure.invalidFootnote }
        return anchor
    }

    private static func writingPresentation(document: any BaseDocumentProtocol, info: BlockInformation,
                                            text: String, locale: Locale)
        -> (direction: PinkhaAuthoringDirection, alignment: PinkhaAuthoringAlignment) {
        let fallback: PinkhaLayoutDirection = TorahAssociationDisplayFormatter.prefersHebrew(locale)
            ? .rightToLeft : .leftToRight
        let context = PinkhaTextDirectionUIKitAdapter.context(document: document, info: info, text: text)
        let decision = PinkhaWritingDirectionPolicy.resolve(.init(isEmpty: text.isEmpty,
            interfaceDirection: fallback,
            detectedTextDirection: PinkhaTextDirectionUIKitAdapter.detectedDirection(for: text, fallback: fallback),
            persistedAlignment: context?.persistedAlignment,
            alignmentWasExplicit: context?.alignmentWasExplicit ?? false))
        let alignment: PinkhaAuthoringAlignment
        switch decision.alignment {
        case .left: alignment = .left
        case .right: alignment = .right
        case .center: alignment = .center
        case .justified: alignment = .justified
        case .natural: alignment = .automatic
        }
        return (decision.baseWritingDirection == .rightToLeft ? .rightToLeft : .leftToRight, alignment)
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private static func contentDescription(_ content: Anytype_Model_Block.OneOf_Content) -> String {
        switch content {
        case .file: String(localized: "file or image")
        case .bookmark: String(localized: "web bookmark")
        case .link: String(localized: "linked document")
        case .dataview: String(localized: "database view")
        case .table, .tableColumn, .tableRow: String(localized: "table")
        case .widget: String(localized: "widget")
        case .chat: String(localized: "chat")
        case .latex: String(localized: "embedded content")
        default: String(localized: "unrecognized content")
        }
    }
}
