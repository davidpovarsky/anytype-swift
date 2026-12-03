import Foundation
import Factory
import PinkhaKit
import ProtobufMessages
import Services

/// Reuses an existing native writing object through an original link block.
/// The original picker and block service own selection and persistence.
@MainActor
enum PinkhaLinkedWriting {
    private enum Failure: LocalizedError {
        case unavailable, wrongType, unconfirmed

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("המסמך או ההרשאות השתנו. פתח את הפעולה מחדש.",
                    "The document or permissions changed. Open the action again.")
            case .wrongType:
                PinkhaAuthoringStrings.text("בחר חידוש, מאמר או מחקר קיים במרחב הנוכחי.",
                    "Select an existing chiddush, article or research object in this Space.")
            case .unconfirmed:
                PinkhaAuthoringStrings.text("לא ניתן לאמת את הקישור. בדוק את המסמך לפני ניסיון נוסף.",
                    "The link could not be confirmed. Check the document before retrying.")
            }
        }
    }

    static func presentPicker(
        from editor: EditorPageController,
        authorize: @escaping @MainActor @Sendable () throws -> Void,
        report: @escaping @MainActor (String) -> Void
    ) {
        do { try authorize() } catch { report(error.localizedDescription); return }
        guard let model = editor.viewModel, let nativeOwner = model.pinkhaOriginalWriteOwner else {
            report(Failure.unavailable.localizedDescription); return
        }
        let document = model.document
        let objectID = document.objectId
        let spaceID = document.spaceId
        let accounts = Container.shared.basicUserInfoStorage()
        let accountID = accounts.usersId
        let sourceBinding: EditorDocumentWriteSourceBinding
        do {
            try nativeOwner.validateDocument(document)
            sourceBinding = try nativeOwner.childSourceBinding()
        } catch { report(error.localizedDescription); return }
        // This is only the original picker's single-use selection callback,
        // never a new queue or a replacement native editor operation owner.
        var consumed = false
        model.router.showLinkTo { [weak editor, weak model] selected in
            guard !consumed else { return }
            let scheduled: EditorDocumentScheduledWrite
            do {
                try authorize()
                try sourceBinding.validate()
                scheduled = try nativeOwner.scheduleMutation(contextId: objectID)
            } catch { report(error.localizedDescription); return }
            consumed = true
            Task { @MainActor in
                do {
                    let blockID = try await scheduled.run { @MainActor [weak editor, weak model] in
                        var dispatched = false
                        do {
                            @MainActor func validate() throws {
                                try authorize()
                                try nativeOwner.validateDocument(document)
                                try sourceBinding.validate()
                                guard let editor, let model, editor.viewModel === model,
                                      model.pinkhaOriginalWriteOwner === nativeOwner,
                                      model.document === document, editor.viewIfLoaded?.window != nil,
                                      !accountID.isEmpty, exact(accounts.usersId, accountID),
                                      exact(document.spaceId, spaceID), exact(document.objectId, objectID),
                                      document.isOpened, document.mode.isHandling,
                                      document.permissions.canEditBlocks, !document.isLocked else {
                                    throw Failure.unavailable
                                }
                            }
                            try validate()
                            guard exact(selected.spaceId, spaceID), !selected.id.isEmpty,
                                  !exact(selected.id, objectID) else { throw Failure.unavailable }
                            // Read the existing manifest only. Linking must not create
                            // object types, bootstrap schemas or publish another object.
                            let manifest = try await sourceBinding.performRead(
                                rpcNames: ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"]
                            ) { @MainActor in
                                try await PinkhaSpaceManifestStore().loadManifest(spaceId: spaceID)
                            }
                            try validate()
                            guard let manifest, exact(manifest.spaceId, spaceID) else { throw Failure.wrongType }
                            let supported = [PinkhaSchemaRoles.chiddushKey, PinkhaSchemaRoles.articleKey,
                                             PinkhaSchemaRoles.researchKey].compactMap { manifest.registeredDocumentTypes[$0] }
                            let target = try await sourceBinding.performRead(rpcNames: ["ObjectShow"]) { @MainActor in
                                try await readObject(selected.id, spaceID: spaceID)
                            }
                            try validate()
                            guard let targetRow = target.details.first(where: { exact($0.id, selected.id) }) else {
                                throw Failure.unavailable
                            }
                            let targetDetails = try ObjectDetails(protobufStruct: targetRow.details)
                            guard exact(targetDetails.spaceId, spaceID), !targetDetails.isDeleted,
                                  !targetDetails.isArchived, targetDetails.type.contains(where: { supported.contains($0) }) else {
                                throw Failure.wrongType
                            }
                            // Take the insertion destination from the current native
                            // document immediately before one normal Block.Create.
                            let current = try await readObject(objectID, spaceID: spaceID)
                            try validate()
                            guard let root = current.blocks.first(where: { exact($0.id, objectID) }),
                                  let row = current.details.first(where: { exact($0.id, objectID) }) else {
                                throw Failure.unavailable
                            }
                            let details = try ObjectDetails(protobufStruct: row.details)
                            let restrictions = MiddlewareObjectRestrictionsConverter
                                .convertObjectRestrictions(middlewareRestrictions: current.restrictions).objectRestriction
                            guard exact(details.spaceId, spaceID), !details.isDeleted, !details.isArchived,
                                  !details.isReadonly, !restrictions.contains(.blocks) else { throw Failure.unavailable }
                            let destination = root.childrenIds.last ?? objectID
                            let position: BlockPosition = root.childrenIds.isEmpty ? .inner : .bottom
                            let service = Container.shared.blockService()
                            try validate()
                            dispatched = true
                            let blockID = try await service.add(contextId: objectID, targetId: destination,
                                info: .emptyLink(targetId: selected.id), position: position)
                            // Never retry an uncertain native mutation. A real readback
                            // proves the exact newly returned block and target identity.
                            try validate()
                            let after = try await readObject(objectID, spaceID: spaceID)
                            try validate()
                            guard !blockID.isEmpty, reachable(blockID, root: objectID, blocks: after.blocks),
                                  let added = after.blocks.first(where: { exact($0.id, blockID) }),
                                  case .some(.link(let link)) = added.content,
                                  exact(link.targetBlockID, selected.id) else { throw Failure.unconfirmed }
                            try await document.update()
                            try validate()
                            return blockID
                        } catch {
                            if dispatched { throw Failure.unconfirmed }
                            throw error
                        }
                    }
                    editor?.revealBlock(blockId: blockID)
                    report(PinkhaAuthoringStrings.text("הקישור נוסף למסמך.", "The link was added to the document."))
                } catch {
                    report(error.localizedDescription)
                }
            }
        }
    }

    private static func readObject(_ id: String, spaceID: String) async throws -> Anytype_Model_ObjectView {
        let response = try await ClientCommands.objectShow(.with {
            $0.contextID = id; $0.objectID = id; $0.spaceID = spaceID
        }).invoke()
        guard exact(response.objectView.rootID, id) else { throw Failure.unavailable }
        return response.objectView
    }

    private static func reachable(_ id: String, root: String, blocks: [Anytype_Model_Block]) -> Bool {
        guard Set(blocks.map(\.id)).count == blocks.count else { return false }
        let byID = Dictionary(uniqueKeysWithValues: blocks.map { ($0.id, $0) })
        var stack = [root]
        var visited = Set<String>()
        while let next = stack.popLast() {
            guard visited.insert(next).inserted, let block = byID[next] else { return false }
            stack.append(contentsOf: block.childrenIds.reversed())
        }
        return visited.contains(id)
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
}
