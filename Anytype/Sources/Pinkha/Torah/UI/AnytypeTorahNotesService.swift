import Foundation
import AnytypeCore
import Factory
import PinkhaKit
import PinkhaTorahPresentation
import Services
import TorahInspectorCore

@MainActor
final class AnytypeTorahNotesService: TorahEditorNotesService {
    typealias ResolveSource = @MainActor @Sendable (TorahInspectorSelection) async throws -> TorahSourceReference

    private struct PendingUnlink {
        let identity: TorahNoteSourceIdentity
        let match: TorahNoteSourceMatch
    }

    let spaceId: String
    let objectId: String
    private let associations: any AnytypeTorahAssociationSnapshotRepository
    private let relatedDocumentsService: AnytypeTorahSpaceRelatedDocumentsService
    private let resolveSource: ResolveSource?
    // These are the ORIGINAL flow instances, not another creation journal.
    // An unfinished edition A cannot be adopted by edition B at the same ref.
    private var noteCreationFlows: [TorahNoteSourceIdentity: T5NoteCreationFlow] = [:]
    private var creating = Set<TorahNoteSourceIdentity>()
    private var pendingUnlinks: [String: PendingUnlink] = [:]
    private var unlinking = Set<String>()
    private var pendingSpaceUnlinks: [String: TorahSpaceNoteReference] = [:]
    private struct PresentedNote {
        let id: String
        let objectID: String
        let blockID: String?
        let title: String
        let isUnversioned: Bool
        let spaceReference: TorahSpaceNoteReference?
    }

    @Injected(\.objectActionsService)
    private var objectActionsService: any ObjectActionsServiceProtocol
    @Injected(\.blockService)
    private var blockService: any BlockServiceProtocol

    init(
        spaceId: String,
        objectId: String,
        associations: any AnytypeTorahAssociationSnapshotRepository,
        resolveSource: ResolveSource? = nil
    ) {
        self.spaceId = spaceId
        self.objectId = objectId
        self.associations = associations
        self.resolveSource = resolveSource
        self.relatedDocumentsService = AnytypeTorahSpaceRelatedDocumentsService(associations: associations)
    }

    func notes(for selection: TorahInspectorSelection) async throws -> [TorahInspectorNote] {
        let identity = try await sourceIdentity(for: selection)
        return try await presentedNotes(for: selection, identity: identity).map {
            TorahInspectorNote(id: $0.id, selectedText: selection.relationshipRef, note: $0.title,
                tag: $0.isUnversioned ? "Anytype · \(unversionedLabel)" : "Anytype",
                canDelete: $0.spaceReference?.canUnlink ?? true)
        }
    }

    private func presentedNotes(for selection: TorahInspectorSelection,
                                identity: TorahNoteSourceIdentity) async throws -> [PresentedNote] {
        let candidates = try await relatedDocuments(for: selection)
        let local = try await matchedNotes(identity: identity, requireLiveSource: true)
        let acrossSpace = try await TorahSpaceNotesProjection.resolve(
            spaceID: spaceId, identity: identity, documents: candidates.documents
        ) { [self] target in
            try await readSourceAssociations(target: target)
        }
        try Task.checkCancellation()
        var localObjectIDs = Set<String>()
        var result: [PresentedNote] = []
        for item in local where localObjectIDs.insert(item.noteObjectID).inserted {
            let currentTitle = acrossSpace.first { $0.document.objectID == item.noteObjectID }?.document.title
            result.append(.init(id: item.origin.id, objectID: item.noteObjectID, blockID: nil,
                                title: currentTitle ?? item.origin.labelHe,
                                isUnversioned: item.isUnversioned, spaceReference: nil))
        }
        for item in acrossSpace where !localObjectIDs.contains(item.document.objectID) {
            result.append(.init(id: item.id, objectID: item.document.objectID, blockID: item.document.blockID, title: item.document.title,
                                isUnversioned: item.isUnversioned, spaceReference: item))
        }
        return result
    }

    func relatedDocuments(
        for selection: TorahInspectorSelection
    ) async throws -> TorahRelatedDocumentsSnapshot {
        try await relatedDocumentsService.relatedDocuments(spaceID: spaceId, selection: selection)
    }

    func createNote(
        for selection: TorahInspectorSelection, authorize: @escaping TorahAssociationWriteAuthorization
    ) async throws -> T5NoteCreationOutcome {
        try Task.checkCancellation()
        try authorize()
        let identity = try await sourceIdentity(for: selection)
        try Task.checkCancellation()
        try authorize()
        guard creating.insert(identity).inserted else {
            throw TorahAssociationRepositoryError.writeConflict("This note creation is already in progress")
        }
        defer { creating.remove(identity) }
        let flow = noteCreationFlows[identity] ?? T5NoteCreationFlow()
        noteCreationFlows[identity] = flow
        let source = identity.originalSource
        let title = "הערה על \(selection.relationshipRef)"
        let outcome = try await flow.create(
            source: source, authorize: authorize,
            createObject: { [self] in
                let details = try await objectActionsService.createObject(
                    name: title,
                    typeUniqueKey: .note,
                    shouldDeleteEmptyObject: false,
                    shouldSelectType: false,
                    shouldSelectTemplate: false,
                    spaceId: spaceId,
                    origin: .none,
                    templateId: nil
                )
                return details.id
            },
            linkSource: { [self] noteObjectID in
                try await ensureSourceLink(identity: identity, noteObjectID: noteObjectID, authorize: authorize)
            },
            addSourceLine: { [self] noteObjectID in
                let sourceLine = BlockInformation.empty(
                    content: .text(.plain("מקור: \(selection.relationshipRef)", contentType: .text))
                )
                let lastBlockId = try await blockService.lastBlockId(from: noteObjectID, spaceId: spaceId)
                try Task.checkCancellation()
                try authorize()
                _ = try await blockService.add(
                    contextId: noteObjectID, targetId: lastBlockId, info: sourceLine, position: .bottom
                )
            },
            linkOrigin: { [self] noteObjectID in
                try await ensureOriginLink(identity: identity, noteObjectID: noteObjectID,
                    title: title, reference: selection.relationshipRef, authorize: authorize)
            }
        )
        if outcome.recoveryError == nil, noteCreationFlows[identity] === flow {
            noteCreationFlows.removeValue(forKey: identity)
        }
        return outcome
    }

    func noteObjectId(noteId: String, for selection: TorahInspectorSelection) async throws -> String? {
        try await noteTarget(noteId: noteId, for: selection)?.objectID
    }

    func noteTarget(noteId: String, for selection: TorahInspectorSelection) async throws
        -> (objectID: String, blockID: String?)? {
        let identity = try await sourceIdentity(for: selection)
        guard let note = try await presentedNotes(for: selection, identity: identity).first(where: { $0.id == noteId }) else {
            return nil
        }
        return (note.objectID, note.blockID)
    }

    func unlink(
        noteId: String, for selection: TorahInspectorSelection,
        authorize: @escaping TorahAssociationWriteAuthorization
    ) async throws {
        try Task.checkCancellation()
        try authorize()
        let identity = try await sourceIdentity(for: selection)
        try Task.checkCancellation()
        try authorize()
        guard unlinking.insert(noteId).inserted else {
            throw TorahAssociationRepositoryError.writeConflict("This note unlink is already in progress")
        }
        defer { unlinking.remove(noteId) }
        if noteId.hasPrefix(TorahSpaceNoteReference.idPrefix) {
            try await unlinkSpaceNote(noteId: noteId, selection: selection, identity: identity, authorize: authorize)
            return
        }
        let match: TorahNoteSourceMatch
        if let pending = pendingUnlinks[noteId] {
            guard pending.identity == identity else {
                throw TorahAssociationRepositoryError.writeConflict("The pending note source changed")
            }
            match = pending.match
        } else {
            guard let admitted = try await matchedNotes(identity: identity, onlyAssociationID: noteId).first else { return }
            try Task.checkCancellation()
            try authorize()
            match = admitted
            pendingUnlinks[noteId] = .init(identity: identity, match: admitted)
        }
        let origins = try await associations.listDocumentAssociations(objectId: objectId, spaceId: spaceId)
        try Task.checkCancellation()
        try authorize()
        let currentOrigins = origins.filter { $0.id == noteId }
        guard currentOrigins.count <= 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
        if let current = currentOrigins.first { try match.validateOrigin(current) }
        let sourceItems = try await associations.listDocumentAssociations(objectId: match.noteObjectID, spaceId: spaceId)
        try Task.checkCancellation()
        try authorize()
        for item in try match.remainingSourceAssociations(in: sourceItems) {
            try Task.checkCancellation()
            try authorize()
            try await associations.removeAssociation(
                associationId: item.id, target: .object(objectId: match.noteObjectID), spaceId: spaceId, authorize: authorize
            )
        }
        try Task.checkCancellation()
        try authorize()
        if currentOrigins.first != nil {
            try await associations.removeAssociation(
                associationId: noteId, target: .object(objectId: objectId), spaceId: spaceId, authorize: authorize
            )
        }
        pendingUnlinks.removeValue(forKey: noteId)
    }

    func unlink(
        document: TorahRelatedDocument, for selection: TorahInspectorSelection,
        authorize: @escaping TorahAssociationWriteAuthorization
    ) async throws {
        try await relatedDocumentsService.unlink(
            document: document, selection: selection, spaceID: spaceId, authorize: authorize
        )
    }

    private func unlinkSpaceNote(noteId: String, selection: TorahInspectorSelection,
                                 identity: TorahNoteSourceIdentity,
                                 authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        let admitted: TorahSpaceNoteReference
        if let pending = pendingSpaceUnlinks[noteId] {
            guard pending.sourceIdentity == identity else {
                throw TorahAssociationRepositoryError.writeConflict("The pending note source changed")
            }
            admitted = pending
        } else {
            guard let found = try await presentedNotes(for: selection, identity: identity)
                .first(where: { $0.id == noteId })?.spaceReference else { return }
            admitted = found
            pendingSpaceUnlinks[noteId] = found
        }
        guard admitted.document.spaceID == spaceId, admitted.canUnlink else {
            throw TorahAssociationRepositoryError.permissionDenied
        }
        try Task.checkCancellation()
        try authorize()
        let current = try await readSourceAssociations(target: admitted.target)
        try Task.checkCancellation()
        try authorize()
        for item in try admitted.remainingSourceAssociations(in: current) {
            try Task.checkCancellation()
            try authorize()
            try await associations.removeAssociation(associationId: item.id, target: admitted.target,
                                                       spaceId: spaceId, authorize: authorize)
        }
        try Task.checkCancellation()
        try authorize()
        let currentAfter = try await readSourceAssociations(target: admitted.target)
        let capturedIDs = Set(admitted.sourceAssociations.map(\.id))
        guard !currentAfter.contains(where: { capturedIDs.contains($0.id) }) else {
            throw TorahAssociationRepositoryError.writeConflict("The note source unlink could not be verified")
        }
        pendingSpaceUnlinks.removeValue(forKey: noteId)
    }

    private func readSourceAssociations(target: TorahAssociationTarget) async throws -> [TorahAssociationItem] {
        if let blockID = target.blockId {
            return try await associations.listBlockAssociations(
                objectId: target.objectId, blockId: blockID, spaceId: spaceId)
        }
        return try await associations.listDocumentAssociations(objectId: target.objectId, spaceId: spaceId)
    }

    private func sourceIdentity(for selection: TorahInspectorSelection) async throws -> TorahNoteSourceIdentity {
        try Task.checkCancellation()
        let resolved: TorahSourceReference?
        if selection.requiresExactSource {
            guard let resolveSource else { throw TorahProviderError.capabilityUnavailable(selection.providerID) }
            resolved = try await resolveSource(selection)
            try Task.checkCancellation()
        } else { resolved = nil }
        return try .capturing(selection: selection, resolvedSource: resolved)
    }

    private func matchedNotes(identity: TorahNoteSourceIdentity,
                              onlyAssociationID: String? = nil,
                              requireLiveSource: Bool = false) async throws -> [TorahNoteSourceMatch] {
        try Task.checkCancellation()
        let origins = try await associations.listDocumentAssociations(objectId: objectId, spaceId: spaceId)
        try Task.checkCancellation()
        var matches: [TorahNoteSourceMatch] = []
        for origin in origins where onlyAssociationID == nil || origin.id == onlyAssociationID {
            try Task.checkCancellation()
            guard try identity.admitsOriginCandidate(origin),
                  let noteID = try TorahNoteSourceIdentity.noteObjectID(in: origin) else { continue }
            let noteSources: [TorahAssociationItem]
            do { noteSources = try await associations.listDocumentAssociations(objectId: noteID, spaceId: spaceId) }
            catch TorahAssociationRepositoryError.targetNotFound { continue }
            try Task.checkCancellation()
            if let match = try identity.match(origin: origin, noteAssociations: noteSources),
               !requireLiveSource || !match.sourceAssociations.isEmpty { matches.append(match) }
        }
        return matches
    }

    private func ensureSourceLink(identity: TorahNoteSourceIdentity, noteObjectID: String,
                                  authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        try Task.checkCancellation()
        try authorize()
        let current = try await associations.listDocumentAssociations(objectId: noteObjectID, spaceId: spaceId)
        try Task.checkCancellation()
        try authorize()
        if try identity.hasCompatibleSourceLink(in: current) { return }
        var item = identity.originalSource.item
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        let saved = try await associations.addAssociation(item, target: .object(objectId: noteObjectID),
                                                         spaceId: spaceId, authorize: authorize)
        try Task.checkCancellation()
        try authorize()
        guard try identity.hasCompatibleSourceLink(in: [saved]) else {
            throw TorahAssociationRepositoryError.writeConflict("The saved note source link changed")
        }
    }

    private func ensureOriginLink(identity: TorahNoteSourceIdentity, noteObjectID: String,
                                  title: String, reference: String,
                                  authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        try Task.checkCancellation()
        try authorize()
        let current = try await associations.listDocumentAssociations(objectId: objectId, spaceId: spaceId)
        try Task.checkCancellation()
        try authorize()
        let existing = current.filter {
            $0.customMetadata?[TorahNoteSourceIdentity.noteObjectIDKey] == noteObjectID
                || $0.canonicalKey == "anytype-note:" + noteObjectID
        }
        guard existing.count <= 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
        if let item = existing.first {
            guard try TorahNoteSourceIdentity.noteObjectID(in: item) == noteObjectID else {
                throw TorahAssociationRepositoryError.malformedCanonicalData
            }
            let stored = try TorahNoteSourceIdentity.recorded(in: item)
            guard stored == identity || (identity.isUnversioned && stored == nil
                && item.providerID.precomposedStringWithCanonicalMapping == identity.originalSource.providerID) else {
                throw TorahAssociationRepositoryError.writeConflict("The note origin source identity changed")
            }
            return // Preserve existing labels, tags and unknown metadata.
        }
        let item = TorahAssociationItem(kind: .ref, role: .context, providerID: identity.providerID,
            externalID: noteObjectID, canonicalKey: "anytype-note:" + noteObjectID,
            labelHe: title, labelEn: "Note on " + reference, createdAt: Date(), customMetadata: [
                TorahNoteSourceIdentity.noteObjectIDKey: noteObjectID,
                TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()
            ])
        let saved = try await associations.addAssociation(item, target: .object(objectId: objectId),
                                                         spaceId: spaceId, authorize: authorize)
        try Task.checkCancellation()
        try authorize()
        guard try TorahNoteSourceIdentity.noteObjectID(in: saved) == noteObjectID,
              try TorahNoteSourceIdentity.recorded(in: saved) == identity else {
            throw TorahAssociationRepositoryError.writeConflict("The saved note origin link changed")
        }
    }

    private var unversionedLabel: String {
        let language = Locale.autoupdatingCurrent.language.languageCode?.identifier
        return language == "he" || language == "iw" ? "מהדורה לא תועדה" : "Edition not recorded"
    }
}
