import Foundation
import PinkhaKit
import PinkhaAnyEngine

public typealias AnyTorahNoteAuthorization = @Sendable () async throws -> Void

/// Host owns native editor details and the durable exact-create/write journal.
/// An ambiguous dispatch must remain unknown until native readback proves it;
/// neither method may recover by allocating a fresh object/block identity.
public protocol AnyTorahNoteDocumentEditing: Sendable {
    var workspace: AnyTorahWorkspace { get }
    func ensureNoteObject(plan: AnyTorahNoteCreationPlan,
                          authorize: @escaping AnyTorahNoteAuthorization) async throws -> String
    func ensureSourceLine(objectID: String, sourceLine: String, mutationID: String,
                          authorize: @escaping AnyTorahNoteAuthorization) async throws
}

public struct AnyTorahNoteCreationPlan: Codable, Sendable, Equatable {
    public let workspace: AnyTorahWorkspace
    public let planID: String
    public let originObjectID: String
    public let providerID: String
    public let canonicalReference: String
    public let selectionID: String
    public let title: String
    public let createdAt: Date
    /// Absent on original durable plans; existing JSON and phase identities remain valid.
    public let sourceIdentityMetadata: String?

    public init(workspace: AnyTorahWorkspace,
                planID: String = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                originObjectID: String, providerID: String, canonicalReference: String,
                selectionID: String, title: String? = nil, createdAt: Date = Date(),
                sourceIdentity: TorahNoteSourceIdentity? = nil) throws {
        let source = T5SourceIdentity(providerID: providerID, canonicalReference: canonicalReference)
        let title = title ?? "הערה על \(source.canonicalReference)"
        guard planID.utf8.count == 32,
              planID.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              [originObjectID, source.providerID, source.canonicalReference, selectionID, title]
                .allSatisfy({ !$0.isEmpty && $0.utf8.count <= 4096 && !$0.utf8.contains(0) }),
              originObjectID.utf8.count <= 1024, source.providerID.utf8.count <= 256,
              createdAt.timeIntervalSinceReferenceDate.isFinite,
              (-62_135_596_800...253_402_300_799).contains(createdAt.timeIntervalSince1970) else {
            throw AnyEngineError.invalidIdentity("note creation plan")
        }
        if let sourceIdentity, sourceIdentity.originalSource != source {
            throw AnyEngineError.invalidIdentity("note source identity")
        }
        self.sourceIdentityMetadata = try sourceIdentity?.encodedMetadata()
        self.workspace = workspace
        self.planID = planID
        self.originObjectID = originObjectID
        self.providerID = source.providerID
        self.canonicalReference = source.canonicalReference
        self.selectionID = selectionID
        self.title = title
        self.createdAt = createdAt
    }

    public var source: T5SourceIdentity {
        .init(providerID: providerID, canonicalReference: canonicalReference)
    }
    public var noteSourceIdentity: TorahNoteSourceIdentity {
        get throws {
            if let sourceIdentityMetadata {
                return try Self.decodeSourceIdentity(providerID: providerID,
                    canonicalReference: canonicalReference, metadata: sourceIdentityMetadata)
            }
            return try .init(unversionedProviderID: providerID, canonicalReference: canonicalReference)
        }
    }
    public var sourceLine: String { "מקור: \(canonicalReference)" }
    public var objectIntentID: String { phaseID("note-object") }
    public var sourceLineMutationID: String { phaseID("source-line") }
    public var sourceOperationID: String { phaseID("source-association") }
    public var originOperationID: String { phaseID("origin-association") }
    public var sourceAssociationID: String { "note-source-" + sourceOperationID }
    public var originAssociationID: String { "note-origin-" + originOperationID }

    /// Bind a durable host receipt to the entire immutable intent.
    public var fingerprint: String {
        let fields = [workspace.accountID, workspace.spaceID, planID, originObjectID,
                      providerID, canonicalReference, selectionID, title,
                      String(createdAt.timeIntervalSinceReferenceDate.bitPattern)]
        if let sourceIdentityMetadata {
            return digest(["pinkha-any-note-plan-v2"] + fields + [sourceIdentityMetadata])
        }
        return digest(["pinkha-any-note-plan-v1"] + fields)
    }

    private func phaseID(_ phase: String) -> String {
        String(digest(["pinkha-any-note-phase-v1", workspace.accountID, workspace.spaceID,
                       planID, originObjectID, phase]).prefix(32))
    }
    private func digest(_ parts: [String]) -> String {
        AnyContentDigest.sha256(Data(parts.map { "\($0.utf8.count):\($0)" }.joined(separator: "|").utf8))
    }
    private enum CodingKeys: String, CodingKey {
        case workspace, planID, originObjectID, providerID, canonicalReference, selectionID, title, createdAt, sourceIdentityMetadata
    }
    public init(from decoder: any Decoder) throws {
        let value = try decoder.container(keyedBy: CodingKeys.self)
        let providerID = try value.decode(String.self, forKey: .providerID)
        let reference = try value.decode(String.self, forKey: .canonicalReference)
        let metadata = try value.decodeIfPresent(String.self, forKey: .sourceIdentityMetadata)
        let identity = try metadata.map {
            try Self.decodeSourceIdentity(providerID: providerID, canonicalReference: reference, metadata: $0)
        }
        try self.init(workspace: value.decode(AnyTorahWorkspace.self, forKey: .workspace),
                      planID: value.decode(String.self, forKey: .planID),
                      originObjectID: value.decode(String.self, forKey: .originObjectID),
                      providerID: providerID, canonicalReference: reference,
                      selectionID: value.decode(String.self, forKey: .selectionID),
                      title: value.decode(String.self, forKey: .title),
                      createdAt: value.decode(Date.self, forKey: .createdAt), sourceIdentity: identity)
    }

    private static func decodeSourceIdentity(providerID: String, canonicalReference: String,
                                             metadata: String) throws -> TorahNoteSourceIdentity {
        let source = T5SourceIdentity(providerID: providerID, canonicalReference: canonicalReference)
        var item = source.item
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: metadata]
        guard let identity = try TorahNoteSourceIdentity.recorded(in: item),
              identity.originalSource == source else {
            throw AnyEngineError.invalidIdentity("note source identity")
        }
        return identity
    }
}

/// Reuses the original T5 flow and source identity with one explicit new-engine
/// workspace. A fresh flow per execution retries every phase against the host's
/// durable idempotent editing boundary, avoiding a stale "line attempted" bit.
@MainActor
public final class AnyTorahNotesService {
    public let workspace: AnyTorahWorkspace
    private let associations: AnyTorahAssociationRepository
    private let documents: any AnyTorahNoteDocumentEditing
    private let access: any AnyTorahTargetAccess
    private struct UnlinkKey: Hashable {
        let originObjectID: String
        let associationID: String
    }
    private struct PendingUnlink {
        let identity: TorahNoteSourceIdentity
        let match: TorahNoteSourceMatch
    }
    private var pendingUnlinks: [UnlinkKey: PendingUnlink] = [:]
    private var unlinking = Set<UnlinkKey>()

    public init(workspace: AnyTorahWorkspace, associations: AnyTorahAssociationRepository,
                documents: any AnyTorahNoteDocumentEditing, access: any AnyTorahTargetAccess) throws {
        guard associations.workspace == workspace, documents.workspace == workspace,
              access.workspace == workspace else { throw AnyEngineError.invalidIdentity("mixed note workspace") }
        self.workspace = workspace
        self.associations = associations
        self.documents = documents
        self.access = access
    }

    public func createNote(plan: AnyTorahNoteCreationPlan,
                           authorize: @escaping AnyTorahNoteAuthorization = {}) async throws -> T5NoteCreationOutcome {
        guard plan.workspace == workspace else { throw TorahAssociationRepositoryError.targetOutsideSpace }
        try await authorize()
        try await access.validate(.object(objectId: plan.originObjectID), intent: .write)
        let flow = T5NoteCreationFlow()
        let outcome = try await flow.create(
            source: plan.source, authorize: { try Task.checkCancellation() },
            createObject: { [self] in
                try await authorize()
                try await access.validate(.object(objectId: plan.originObjectID), intent: .write)
                let id = try await documents.ensureNoteObject(plan: plan, authorize: authorize)
                guard !id.isEmpty else { throw AnyEngineError.unverifiedWrite }
                return id
            },
            linkSource: { [self] noteID in
                try await ensureSourceAssociation(plan: plan, noteID: noteID, authorize: authorize)
            },
            addSourceLine: { [self] noteID in
                try await authorize()
                try await access.validate(.object(objectId: noteID), intent: .write)
                try await documents.ensureSourceLine(
                    objectID: noteID, sourceLine: plan.sourceLine,
                    mutationID: plan.sourceLineMutationID, authorize: authorize)
            },
            linkOrigin: { [self] noteID in
                try await ensureOriginAssociation(plan: plan, noteID: noteID, authorize: authorize)
                try await authorize()
                try await verifyLinks(plan: plan, noteID: noteID)
            })
        return outcome
    }

    /// Compatibility for old phase-bound native plans. Mounted clients use the
    /// canonical identity overload below, independent of their current UI ID.
    public func noteItems(originObjectID: String, selectionID: String) async throws -> [TorahAssociationItem] {
        let items = try await associations.listDocumentAssociations(
            objectId: originObjectID, spaceId: workspace.spaceID)
        let result = items.filter { $0.customMetadata?["torahSelectionId"] == selectionID &&
            $0.customMetadata?["anytypeNoteObjectId"]?.isEmpty == false }
        for item in result {
            guard let noteID = item.customMetadata?["anytypeNoteObjectId"],
                  item.kind == .ref, item.role == .context, item.externalID == noteID,
                  item.canonicalKey == "anytype-note:" + noteID else {
                throw TorahAssociationRepositoryError.malformedCanonicalData
            }
            try await access.validate(.object(objectId: noteID), intent: .read)
        }
        return result
    }

    /// Resolves the original links afresh, including the note-side association.
    /// An old UI selection ID, missing source, deleted note or another edition
    /// cannot stand in for the requested canonical identity.
    public func noteItems(originObjectID: String,
                          sourceIdentity: TorahNoteSourceIdentity) async throws -> [TorahNoteSourceMatch] {
        try await matchedNotes(originObjectID: originObjectID, identity: sourceIdentity)
    }

    private func matchedNotes(originObjectID: String, identity: TorahNoteSourceIdentity,
                              onlyAssociationID: String? = nil,
                              requireLiveSource: Bool = true) async throws -> [TorahNoteSourceMatch] {
        try Task.checkCancellation()
        let origins = try await associations.listDocumentAssociations(
            objectId: originObjectID, spaceId: workspace.spaceID)
        var result: [TorahNoteSourceMatch] = []
        var seen = Set<String>()
        for origin in origins where onlyAssociationID == nil || origin.id == onlyAssociationID {
            try Task.checkCancellation()
            guard seen.insert(origin.id).inserted else {
                throw TorahAssociationRepositoryError.malformedCanonicalData
            }
            guard try identity.admitsOriginCandidate(origin),
                  let noteID = try TorahNoteSourceIdentity.noteObjectID(in: origin) else { continue }
            let sourceItems: [TorahAssociationItem]
            do {
                sourceItems = try await associations.listDocumentAssociations(
                    objectId: noteID, spaceId: workspace.spaceID)
            } catch TorahAssociationRepositoryError.targetNotFound { continue }
            try Task.checkCancellation()
            if let match = try identity.match(origin: origin, noteAssociations: sourceItems),
               !requireLiveSource || !match.sourceAssociations.isEmpty {
                try await access.validate(.object(objectId: noteID), intent: .read)
                result.append(match)
            }
        }
        try Task.checkCancellation()
        try await access.validate(.object(objectId: originObjectID), intent: .read)
        return result
    }

    /// Legacy entry point retains its original plan selection gate, then uses the
    /// same canonical unlink path. No note object or document body is deleted.
    public func unlinkNote(associationID: String, originObjectID: String, selectionID: String,
                           source: T5SourceIdentity,
                           authorize: @escaping AnyTorahNoteAuthorization = {}) async throws {
        try await authorize()
        let key = UnlinkKey(originObjectID: originObjectID, associationID: associationID)
        if pendingUnlinks[key] == nil {
            guard try await noteItems(originObjectID: originObjectID, selectionID: selectionID)
                .contains(where: { $0.id == associationID }) else { return }
        }
        let identity = try TorahNoteSourceIdentity(unversionedProviderID: source.providerID,
                                                   canonicalReference: source.canonicalReference)
        try await unlinkNote(associationID: associationID, originObjectID: originObjectID,
                             sourceIdentity: identity, authorize: authorize)
    }

    /// A retry removes only the association IDs admitted by the original request.
    /// Later links, changed metadata and another source/edition stay untouched.
    public func unlinkNote(associationID: String, originObjectID: String,
                           sourceIdentity: TorahNoteSourceIdentity,
                           authorize: @escaping AnyTorahNoteAuthorization = {}) async throws {
        try Task.checkCancellation()
        try await authorize()
        let key = UnlinkKey(originObjectID: originObjectID, associationID: associationID)
        guard unlinking.insert(key).inserted else {
            throw TorahAssociationRepositoryError.writeConflict("This note unlink is already in progress")
        }
        defer { unlinking.remove(key) }
        let match: TorahNoteSourceMatch
        if let pending = pendingUnlinks[key] {
            guard pending.identity == sourceIdentity else {
                throw TorahAssociationRepositoryError.writeConflict("The pending note source changed")
            }
            match = pending.match
        } else {
            guard let admitted = try await matchedNotes(originObjectID: originObjectID,
                identity: sourceIdentity, onlyAssociationID: associationID, requireLiveSource: false).first else { return }
            try Task.checkCancellation()
            try await authorize()
            match = admitted
            pendingUnlinks[key] = .init(identity: sourceIdentity, match: admitted)
        }
        try await access.validate(.object(objectId: originObjectID), intent: .write)
        try await access.validate(.object(objectId: match.noteObjectID), intent: .write)
        let origins = try await associations.listDocumentAssociations(
            objectId: originObjectID, spaceId: workspace.spaceID)
        let currentOrigins = origins.filter { $0.id == associationID }
        guard currentOrigins.count <= 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
        if let current = currentOrigins.first { try match.validateOrigin(current) }
        let sourceItems = try await associations.listDocumentAssociations(
            objectId: match.noteObjectID, spaceId: workspace.spaceID)
        try Task.checkCancellation()
        try await authorize()
        for item in try match.remainingSourceAssociations(in: sourceItems) {
            try Task.checkCancellation()
            try await authorize()
            try await associations.removeAssociation(
                associationId: item.id, target: .object(objectId: match.noteObjectID),
                spaceId: workspace.spaceID, authorize: authorize)
        }
        try Task.checkCancellation()
        try await authorize()
        if !currentOrigins.isEmpty {
            try await associations.removeAssociation(
                associationId: associationID, target: .object(objectId: originObjectID),
                spaceId: workspace.spaceID, authorize: authorize)
        }
        try await authorize()
        let sourceAfter = try await associations.listDocumentAssociations(
            objectId: match.noteObjectID, spaceId: workspace.spaceID)
        let originAfter = try await associations.listDocumentAssociations(
            objectId: originObjectID, spaceId: workspace.spaceID)
        let capturedIDs = Set(match.sourceAssociations.map(\.id))
        guard !sourceAfter.contains(where: { capturedIDs.contains($0.id) }),
              !originAfter.contains(where: { $0.id == associationID }) else { throw AnyEngineError.unverifiedWrite }
        pendingUnlinks.removeValue(forKey: key)
    }

    /// Whether the original repository supplies complete document-local carrier
    /// observations. Managed Notes must consume these instead of legacy arrays.
    public var usesTaggedNoteListings: Bool { associations.hasDocumentQuoteReader }

    /// Project Notes from the SAME admitted native T5 results used by In Documents.
    /// Every call recaptures the original associations; no persistent cache/index.
    public func spaceNotes(documents: [TorahSpaceNoteCandidate],
                           sourceIdentity: TorahNoteSourceIdentity) async throws -> [AnyTorahSpaceNoteReference] {
        if !usesTaggedNoteListings {
            return try await TorahSpaceNotesProjection.resolve(spaceID: workspace.spaceID, identity: sourceIdentity,
                                                                documents: documents) { [self] target in
                let values = try await readSourceAssociations(target: target)
                try await access.validate(target, intent: .read)
                return values
            }.map(AnyTorahSpaceNoteReference.init(canonical:))
        }
        var listings: [String: AnyTorahAssociationListing] = [:]
        var result: [AnyTorahSpaceNoteReference] = []
        var seen = Set<String>()
        for document in documents where document.kind == .note {
            try Task.checkCancellation()
            guard document.spaceID.utf8.elementsEqual(workspace.spaceID.utf8),
                  !document.objectID.isEmpty, document.blockID?.isEmpty != true else {
                throw TorahAssociationRepositoryError.targetOutsideSpace
            }
            let target: TorahAssociationTarget = document.blockID.map {
                .block(objectId: document.objectID, blockId: $0)
            } ?? .object(objectId: document.objectID)
            let listing: AnyTorahAssociationListing
            if let existing = listings[document.objectID] { listing = existing }
            else {
                do {
                    listing = try await associations.associationListing(
                        objectID: document.objectID, spaceID: workspace.spaceID)
                } catch TorahAssociationRepositoryError.targetNotFound { continue }
                listings[document.objectID] = listing
            }
            guard listing.workspace.accountID.utf8.elementsEqual(workspace.accountID.utf8),
                  listing.workspace.spaceID.utf8.elementsEqual(workspace.spaceID.utf8),
                  listing.objectID.utf8.elementsEqual(document.objectID.utf8) else {
                throw TorahAssociationRepositoryError.targetOutsideSpace
            }
            guard listing.canonicalConflicts.isEmpty else {
                throw TorahAssociationRepositoryError.writeConflict("Canonical source identities conflict")
            }
            var canonicalItems: [TorahAssociationItem] = []
            var compounds: [AnyTorahStructuralQuoteAssociation] = []
            for entry in listing.entries {
                switch entry {
                case .canonicalBundleV1(let record):
                    guard record.location.spaceId.utf8.elementsEqual(workspace.spaceID.utf8),
                          record.location.target.objectId.utf8.elementsEqual(document.objectID.utf8) else {
                        throw TorahAssociationRepositoryError.targetOutsideSpace
                    }
                    if record.location.target == target { canonicalItems.append(record.item) }
                case .documentStructuralQuoteV1(let compound):
                    guard compound.isCurrentlyReachable else { continue }
                    guard case .structural(let native) = listing.compoundObservation,
                          native.contains(blockID: compound.effect.finalBlockID) else {
                        throw AnyTorahQuoteError.staleInput
                    }
                    guard document.blockID?.utf8.elementsEqual(compound.effect.finalBlockID.utf8) == true else {
                        continue
                    }
                    switch compound.display {
                    case .pinkha(let payload):
                        let reference = payload.canonicalKey.isEmpty ? payload.externalID : payload.canonicalKey
                        let quoted = T5SourceIdentity(providerID: payload.providerID, canonicalReference: reference)
                        if quoted == sourceIdentity.originalSource { compounds.append(compound) }
                    case .unsupported:
                        // Only the original provider can interpret an opaque
                        // locator/ActionTextRef. It cannot become an empty match
                        // or a guessed current source in this consumer.
                        if compound.effect.source.providerID.utf8.elementsEqual(sourceIdentity.providerID.utf8) {
                            throw AnyTorahQuoteError.unsupportedSourceProjection
                        }
                    }
                }
            }
            let captured = canonicalItems
            let canonical = try await TorahSpaceNotesProjection.resolve(spaceID: workspace.spaceID,
                identity: sourceIdentity, documents: [document], readAssociations: { _ in captured }).first
            guard canonical != nil || !compounds.isEmpty else { continue }
            try await access.validate(target, intent: .read)
            try Task.checkCancellation()
            let note = AnyTorahSpaceNoteReference(document: document, sourceIdentity: sourceIdentity,
                listing: listing, canonical: canonical, structuralQuotes: compounds)
            if seen.insert(note.id).inserted { result.append(note) }
        }
        try Task.checkCancellation()
        return result
    }

    /// A tagged native carrier is read-only in the canonical association API.
    /// Even an unrelated/inactive carrier keeps this boundary closed.
    public func unlinkSpaceNote(_ note: AnyTorahSpaceNoteReference, sourceIdentity: TorahNoteSourceIdentity,
                                authorize: @escaping AnyTorahNoteAuthorization = {}) async throws {
        guard note.canUnlink, let canonical = note.canonicalReference else {
            throw TorahAssociationRepositoryError.permissionDenied
        }
        try await unlinkSpaceNote(canonical, sourceIdentity: sourceIdentity, authorize: authorize)
    }

    /// Removing a Space note link preserves its object, body, other sources and
    /// unrelated origin links. The caller retains this admission on a retry.
    public func unlinkSpaceNote(_ note: TorahSpaceNoteReference, sourceIdentity: TorahNoteSourceIdentity,
                                authorize: @escaping AnyTorahNoteAuthorization = {}) async throws {
        try Task.checkCancellation()
        guard note.document.spaceID == workspace.spaceID, note.sourceIdentity == sourceIdentity else {
            throw TorahAssociationRepositoryError.targetOutsideSpace
        }
        guard note.canUnlink else { throw TorahAssociationRepositoryError.permissionDenied }
        try await authorize()
        try await access.validate(note.target, intent: .write)
        let current = try await readSourceAssociations(target: note.target)
        try Task.checkCancellation()
        try await authorize()
        for item in try note.remainingSourceAssociations(in: current) {
            try Task.checkCancellation()
            try await authorize()
            try await associations.removeAssociation(associationId: item.id, target: note.target,
                                                       spaceId: workspace.spaceID, authorize: authorize)
        }
        try Task.checkCancellation()
        try await authorize()
        let after = try await readSourceAssociations(target: note.target)
        let capturedIDs = Set(note.sourceAssociations.map(\.id))
        guard !after.contains(where: { capturedIDs.contains($0.id) }) else { throw AnyEngineError.unverifiedWrite }
        try await access.validate(note.target, intent: .read)
    }

    private func readSourceAssociations(target: TorahAssociationTarget) async throws -> [TorahAssociationItem] {
        if let blockID = target.blockId {
            return try await associations.listBlockAssociations(
                objectId: target.objectId, blockId: blockID, spaceId: workspace.spaceID)
        }
        return try await associations.listDocumentAssociations(
            objectId: target.objectId, spaceId: workspace.spaceID)
    }

    private func ensureSourceAssociation(plan: AnyTorahNoteCreationPlan, noteID: String,
                                         authorize: @escaping AnyTorahNoteAuthorization) async throws {
        try await authorize()
        try await access.validate(.object(objectId: noteID), intent: .write)
        let before = try await associations.listDocumentAssociations(objectId: noteID, spaceId: workspace.spaceID)
        if try hasSourceAssociation(plan: plan, in: before) { return }
        var item = plan.source.item
        item.id = plan.sourceAssociationID
        item.createdAt = plan.createdAt
        if let metadata = plan.sourceIdentityMetadata {
            item.customMetadata = [TorahNoteSourceIdentity.metadataKey: metadata]
        }
        _ = try await associations.apply(
            item, target: .object(objectId: noteID), spaceId: workspace.spaceID,
            operationID: plan.sourceOperationID, authorize: authorize)
        let after = try await associations.listDocumentAssociations(objectId: noteID, spaceId: workspace.spaceID)
        guard try hasSourceAssociation(plan: plan, in: after) else { throw AnyEngineError.unverifiedWrite }
    }

    private func ensureOriginAssociation(plan: AnyTorahNoteCreationPlan, noteID: String,
                                         authorize: @escaping AnyTorahNoteAuthorization) async throws {
        try await authorize()
        try await access.validate(.object(objectId: noteID), intent: .read)
        let before = try await associations.listDocumentAssociations(
            objectId: plan.originObjectID, spaceId: workspace.spaceID)
        if before.contains(where: { matchesOrigin($0, plan: plan, noteID: noteID) }) { return }
        guard !before.contains(where: { $0.id == plan.originAssociationID }) else {
            throw TorahAssociationRepositoryError.writeConflict("Note origin identity changed")
        }
        var metadata = [TorahNoteSourceIdentity.noteObjectIDKey: noteID,
                        TorahNoteSourceIdentity.legacySelectionIDKey: plan.selectionID]
        if let identity = plan.sourceIdentityMetadata {
            metadata[TorahNoteSourceIdentity.metadataKey] = identity
        }
        let item = TorahAssociationItem(
            id: plan.originAssociationID, kind: .ref, role: .context,
            providerID: plan.providerID, externalID: noteID, canonicalKey: "anytype-note:" + noteID,
            labelHe: plan.title, labelEn: "Note on " + plan.canonicalReference, createdAt: plan.createdAt,
            customMetadata: metadata)
        _ = try await associations.apply(
            item, target: .object(objectId: plan.originObjectID), spaceId: workspace.spaceID,
            operationID: plan.originOperationID, authorize: authorize)
        let after = try await associations.listDocumentAssociations(
            objectId: plan.originObjectID, spaceId: workspace.spaceID)
        guard after.contains(where: { matchesOrigin($0, plan: plan, noteID: noteID) }) else {
            throw AnyEngineError.unverifiedWrite
        }
    }

    private func verifyLinks(plan: AnyTorahNoteCreationPlan, noteID: String) async throws {
        try await access.validate(.object(objectId: noteID), intent: .read)
        let source = try await associations.listDocumentAssociations(objectId: noteID, spaceId: workspace.spaceID)
        let origin = try await associations.listDocumentAssociations(
            objectId: plan.originObjectID, spaceId: workspace.spaceID)
        guard try hasSourceAssociation(plan: plan, in: source),
              origin.contains(where: { matchesOrigin($0, plan: plan, noteID: noteID) }) else {
            throw AnyEngineError.unverifiedWrite
        }
    }

    private func matchesOrigin(_ item: TorahAssociationItem, plan: AnyTorahNoteCreationPlan, noteID: String) -> Bool {
        item.kind == .ref && item.role == .context && item.providerID == plan.providerID &&
        item.externalID == noteID && item.canonicalKey == "anytype-note:" + noteID &&
        item.customMetadata?["anytypeNoteObjectId"] == noteID &&
        item.customMetadata?["torahSelectionId"] == plan.selectionID &&
        sameMetadata(item.customMetadata?[TorahNoteSourceIdentity.metadataKey], plan.sourceIdentityMetadata)
    }

    private func hasSourceAssociation(plan: AnyTorahNoteCreationPlan,
                                      in items: [TorahAssociationItem]) throws -> Bool {
        return try plan.noteSourceIdentity.hasCompatibleSourceLink(in: items)
    }

    private func sameMetadata(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): true
        case (.some(let lhs), .some(let rhs)): lhs.utf8.elementsEqual(rhs.utf8)
        default: false
        }
    }
}
