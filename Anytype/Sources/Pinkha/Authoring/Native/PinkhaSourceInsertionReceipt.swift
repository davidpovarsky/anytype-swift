import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import TorahInspectorCore

/// Observes the result of the original Torah insertion action. A global saved
/// label cannot acknowledge this operation; the new native block and canonical
/// association must both match this exact transfer under the same live owner.
@MainActor
enum PinkhaSourceInsertionReceipt {
    private enum Failure: LocalizedError {
        case unavailable, unconfirmed
        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("המסמך או ההרשאות השתנו. פתח את כלי הכתיבה מחדש.",
                    "The document or permissions changed. Reopen the writing tools.")
            case .unconfirmed:
                PinkhaAuthoringStrings.text("לא ניתן לאמת את הוספת המקור. בדוק את המסמך לפני ניסיון נוסף.",
                    "The source insertion could not be confirmed. Check the document before retrying.")
            }
        }
    }

    static func insert(
        transfer: TorahSourceTransfer,
        from editor: EditorPageController,
        nativeOwner: EditorDocumentWriteOwner,
        targetBlockID: String?,
        associations: AnytypeTorahAssociationRepository = .init()
    ) async throws -> String {
        guard let model = editor.viewModel, model.pinkhaOriginalWriteOwner === nativeOwner else {
            throw Failure.unavailable
        }
        let document = model.document
        let objectID = document.objectId
        let spaceID = document.spaceId
        try nativeOwner.validateDocument(document)
        return try await nativeOwner.performMutation(contextId: objectID,
            requiredPermissions: [.editRelationValues]
        ) { @MainActor [weak editor, weak model] in
            @MainActor func validate() throws {
                try Task.checkCancellation()
                try nativeOwner.validateDocument(document)
                guard let editor, let model, editor.viewModel === model,
                      model.pinkhaOriginalWriteOwner === nativeOwner, model.document === document,
                      editor.viewIfLoaded?.window != nil, document.isOpened,
                      exact(document.objectId, objectID), exact(document.spaceId, spaceID) else {
                    throw Failure.unavailable
                }
            }
            try validate()
            let before = try await read(objectID: objectID, spaceID: spaceID)
            try validate()
            let oldIDs = Set(before.blocks.map(\.id))
            if let targetBlockID, !oldIDs.contains(targetBlockID) { throw Failure.unavailable }
            guard let model, let action = model.makeExternalTorahDropInsertion(targetBlockId: targetBlockID) else {
                throw Failure.unavailable
            }
            await action(transfer)
            // The existing action owns mutation and reports its own uncertainty.
            // Do not retry it, including when receipt validation fails below.
            do {
                try validate()
                let after = try await read(objectID: objectID, spaceID: spaceID)
                let records = try await associations.listAssociationRecords(objectId: objectID, spaceId: spaceID)
                try validate()
                let verified = try await read(objectID: objectID, spaceID: spaceID)
                try validate()
                guard try fence(after) == fence(verified) else { throw Failure.unconfirmed }
                let candidates = verified.blocks.filter { block in
                    guard !oldIDs.contains(block.id), case .some(.text(let text)) = block.content,
                          text.style == .quote,
                          exact(text.text, TorahQuoteContentPolicy.editableBody(for: transfer)) else { return false }
                    return records.filter { record in
                        guard exact(record.spaceId, spaceID), exact(record.objectId, objectID),
                              record.blockId.map({ exact($0, block.id) }) == true else { return false }
                        let item = record.item
                        return item.kind == .ref && item.role == .sourceQuote
                            && exact(item.providerID, transfer.providerID)
                            && exact(item.canonicalKey, transfer.canonicalRef)
                            && exact(item.externalID, transfer.canonicalRef)
                            && exact(item.customMetadata?["snapshotText"] ?? "", transfer.text)
                            && exact(item.customMetadata?["versionTitle"] ?? "", transfer.versionTitle ?? "")
                            && exact(item.customMetadata?["license"] ?? "", transfer.license ?? "")
                            && exact(item.customMetadata?["sectionRef"] ?? "", transfer.sectionRef ?? "")
                            && exact(item.customMetadata?["direction"] ?? "", transfer.direction ?? "")
                            && exact(item.labelHe, transfer.hebrewRef ?? "")
                            && exact(item.providerPayload ?? "", transfer.rawProviderPayload)
                    }.count == 1
                }
                guard candidates.count == 1, let created = candidates.first else { throw Failure.unconfirmed }
                return created.id
            } catch { throw Failure.unconfirmed }
        }
    }

    private static func read(objectID: String, spaceID: String) async throws -> Anytype_Model_ObjectView {
        let response = try await ClientCommands.objectShow(.with {
            $0.contextID = objectID; $0.objectID = objectID; $0.spaceID = spaceID
        }).invoke()
        let result = response.objectView
        guard exact(result.rootID, objectID),
              let row = result.details.first(where: { exact($0.id, objectID) }),
              Set(result.blocks.map(\.id)).count == result.blocks.count else { throw Failure.unavailable }
        let details = try ObjectDetails(protobufStruct: row.details)
        guard exact(details.id, objectID), exact(details.spaceId, spaceID), !details.isDeleted else {
            throw Failure.unavailable
        }
        let byID = Dictionary(uniqueKeysWithValues: result.blocks.map { ($0.id, $0) })
        var stack = [objectID]
        var seen = Set<String>()
        while let id = stack.popLast() {
            guard seen.insert(id).inserted, let block = byID[id] else { throw Failure.unavailable }
            stack.append(contentsOf: block.childrenIds.reversed())
        }
        guard seen.count == result.blocks.count else { throw Failure.unavailable }
        return result
    }

    private static func fence(_ view: Anytype_Model_ObjectView) throws -> [Data] {
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        let rows = view.details.filter { exact($0.id, view.rootID) }
        return try [view.restrictions.serializedData(options: options)]
            + rows.map { try $0.details.serializedData(options: options) }
            + view.blocks.sorted { $0.id.utf8.lexicographicallyPrecedes($1.id.utf8) }
                .map { try $0.serializedData(options: options) }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
}
