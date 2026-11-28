import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// A historical routing directory for the explicitly completed rendition plan.
/// The existing imported-context owner performs current native/run/lease checks
/// before and after consumers. Entries alone never authorize a native read.
public struct AnyNativeImportedRenditionDirectory: Sendable {
    public struct Entry: Sendable {
        public let sourceKey: String
        public let sourceHeadID: String
        public let sourceOwnerID: String
        public let role: AnyHeartNativeCapturedRenditionPlan.Role
        public let ownerObjectID: String
        public let originalFileID: String
        public let fileID: String
        public let name: String
        public let mime: String
        public let size: Int64
        public let contentSHA256: String
        let intent: AnyPreparedRenditionIntent
        let receiptSHA256: String
    }
    public let entries: [Entry]
    public let savedPlan: AnyDestinationMigrationPlan
    public let checkpointSHA256: String
    public let sourcePlanSHA256: String
    public var providesImageType: Bool { false }
    public var grantsNativeAuthority: Bool { false }

    init(plan: AnyHeartNativeCapturedRenditionPlan, checkpoint: AnyDestinationSavedCheckpoint) throws {
        guard !plan.entries.isEmpty, checkpoint.intents.count == checkpoint.plan.items.count,
              checkpoint.mappings.count == checkpoint.plan.items.count,
              checkpoint.checkpointSHA256 == (try AnyDestinationSavedCheckpoint.fingerprint(
                plan: checkpoint.plan, mappings: checkpoint.mappings)) else {
            throw AnyNativeImportedContextError.changedCheckpoint
        }
        var result: [Entry] = [], used = Set<Int>()
        for source in plan.entries {
            let indexes = checkpoint.plan.items.indices.filter {
                checkpoint.plan.items[$0].sourceKey.utf8.elementsEqual(source.sourceKey.utf8)
            }
            guard indexes.count == 1, let index = indexes.first, used.insert(index).inserted,
                  try AnyDestinationMigrationJournal.encoded(checkpoint.plan.items[index]) ==
                    AnyDestinationMigrationJournal.encoded(source.item),
                  case .rendition(let intent) = checkpoint.intents[index],
                  intent.sourceKey.utf8.elementsEqual(source.sourceKey.utf8),
                  intent.original.sourceKey.utf8.elementsEqual(source.originalSourceKey.utf8),
                  intent.variant.utf8.elementsEqual(source.role.nativeTag.utf8) else {
                throw AnyNativeImportedContextError.changedCheckpoint
            }
            let mapping = checkpoint.mappings[index]
            guard mapping.kind == AnyPreparedRenditionIntent.kind,
                  mapping.intentID == intent.intentID, let fileID = mapping.fileID,
                  mapping.sourceObjectID.utf8.elementsEqual(source.sourceOwnerID.utf8),
                  mapping.objectID.utf8.elementsEqual(intent.original.objectID.utf8),
                  mapping.recordIDs == [fileID] else {
                throw AnyNativeImportedContextError.changedCheckpoint
            }
            result.append(.init(sourceKey: source.sourceKey, sourceHeadID: source.sourceHeadID,
                sourceOwnerID: source.sourceOwnerID, role: source.role,
                ownerObjectID: intent.ownerObjectID, originalFileID: intent.original.fileID,
                fileID: fileID, name: source.name, mime: source.mime, size: source.size,
                contentSHA256: source.payloadSHA256, intent: intent,
                receiptSHA256: mapping.currentReceiptSHA256))
        }
        let actual = Set(checkpoint.plan.items.indices.filter {
            checkpoint.plan.items[$0].operation.kind == AnyPreparedRenditionIntent.kind
        })
        guard actual == used else { throw AnyNativeImportedContextError.changedCheckpoint }
        entries = result; savedPlan = checkpoint.plan
        checkpointSHA256 = checkpoint.checkpointSHA256; sourcePlanSHA256 = plan.contentSHA256
    }

    func requireCheckpoint(_ checkpoint: AnyDestinationSavedCheckpoint) throws {
        guard checkpoint.checkpointSHA256 == checkpointSHA256,
              checkpoint.plan.canonicalBytes == savedPlan.canonicalBytes else {
            throw AnyNativeImportedContextError.changedCheckpoint
        }
    }

    func observe(client: AnyHTTPClient, lease: AnyHostLease, run: AnyNativeAccountRunBinding,
                 authorize: @escaping @Sendable () async throws -> Void) async throws {
        guard AnyPreparedRenditionOriginal.sameBinding(savedPlan.binding,
            try .init(workspace: lease.workspace, storeID: savedPlan.binding.storeID,
                planID: savedPlan.binding.planID, planSHA256: savedPlan.binding.planSHA256)) else {
            throw AnyHostError.wrongWorkspace
        }
        let native = try await AnyNativePreparedRenditionMigration.open(client: client,
            workspace: lease.workspace, nativeBinding: run, authorize: authorize)
        for entry in entries {
            try await authorize()
            let current = try await native.status(entry.intent, authorize: authorize)
            guard current.isCompleteAndCurrent, current.fileID.utf8.elementsEqual(entry.fileID.utf8),
                  AnyContentDigest.sha256(try AnyDestinationMigrationJournal.encoded(
                    AnyDestinationNativeClients.wire(current))) == entry.receiptSHA256 else {
                throw AnyNativeImportedContextError.changedCheckpoint
            }
        }
        try await authorize()
    }
}
