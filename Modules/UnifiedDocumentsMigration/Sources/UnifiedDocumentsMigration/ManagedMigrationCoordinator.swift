import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import UnifiedDocumentsSDK

/// Implement in the ORIGINAL host/Annotation Exchange ledger, not in a second
/// store. Before returning, retain a stable migration/logical ID, preserve the
/// current source authority and ensure all consumers treat its target as staging.
/// Recheck consent, the same reservation and current owner on every invocation.
/// A row in one host's ledger is insufficient: current native managed listings
/// do not automatically consult it. All hosts need shared query, mount and write
/// enforcement before a production implementation may return successfully.
/// This protocol deliberately provides no activate or rollback implementation.
public protocol UnifiedManagedMigrationAuthority: Sendable {
    func requireSourceAuthorityAndStagingHold(for plan: UnifiedManagedMigrationPlan) async throws
}

/// Bounded preparation over original native creation/assets and the borrowed
/// protected journal. Only PRO03's original authority ledger may perform cutover.
public actor UnifiedManagedMigrationCoordinator {
    private let backend: any MigrationBackend
    private let journal: AnyManagedMigrationJournal
    private let authority: any UnifiedManagedMigrationAuthority
    private var preparing = false

    public init(source: OriginalNativeParagraphMigrationSource,
                service: AnyManagedWorkspaceService, workspaceID: String,
                journal: AnyManagedMigrationJournal,
                authority: any UnifiedManagedMigrationAuthority) throws {
        let backend = try OriginalMigrationBackend(source: source, service: service, workspaceID: workspaceID)
        try self.init(backend: backend, journal: journal, authority: authority)
    }

    init(backend: any MigrationBackend, journal: AnyManagedMigrationJournal,
         authority: any UnifiedManagedMigrationAuthority) throws {
        guard backend.scope.accountID == journal.workspace.accountID,
              backend.scope.spaceID == journal.workspace.spaceID,
              MigrationCodec.exact(backend.networkID, journal.networkID) else {
            throw UnifiedManagedMigrationFailure.wrongScope
        }
        self.backend = backend; self.journal = journal; self.authority = authority
    }

    /// Read-only. Unsupported graphs are rejected before journal reservation or
    /// managed writes. Preserve this immutable plan in the existing host ledger.
    public func capturePlan(source: UnifiedMigrationSourceReference, migrationID: UUID,
                            consent: UnifiedManagedMigrationConsent) async throws -> UnifiedManagedMigrationPlan {
        guard source.scope == backend.scope, consent.source == source else {
            throw UnifiedManagedMigrationFailure.wrongScope
        }
        let captured = try await backend.capture(source)
        try captured.validate()
        return try .init(migrationID: migrationID, consent: consent, captured: captured)
    }

    /// Explicit re-entry retains every original identity and asset CAS.
    /// Set resumeOriginalCreation only to resume a native-reported partial
    /// original creation; the native workflow never allocates a replacement root.
    public func prepare(_ plan: UnifiedManagedMigrationPlan,
                        resumeOriginalCreation: Bool = false) async throws -> UnifiedManagedMigrationPreparation {
        guard !preparing else { throw UnifiedManagedMigrationFailure.alreadyPreparing }
        preparing = true
        defer { preparing = false }
        let source = try validate(plan)
        try await authority.requireSourceAuthorityAndStagingHold(for: plan)
        try await requireSourceUnchanged(plan)
        try Task.checkCancellation()
        let payload = try MigrationCodec.encode(plan)
        _ = try journal.capture(migrationID: plan.migrationID,
                                sourceObjectID: plan.source.nativeObjectID, payload: payload)
        try journal.beginPreparation(plan.migrationID)
        var entry = try journal.entry(plan.migrationID)
        if let bytes = entry.verification {
            let receipt = try decodeReceipt(bytes, plan: plan)
            try await revalidate(plan, receipt: receipt)
            // Completes the exact receipt if a previous process stopped between
            // receipt persistence and the final journal state marker.
            try journal.retainVerification(plan.migrationID, bytes: bytes)
            return receipt
        }

        let target: UnifiedDocumentReference
        if let bytes = entry.target { target = try JSONDecoder().decode(UnifiedDocumentReference.self, from: bytes) }
        else {
            try await authority.requireSourceAuthorityAndStagingHold(for: plan)
            target = try await backend.create(source, resumeOriginal: resumeOriginalCreation)
            try requireTarget(target, plan: plan)
            try journal.bindTarget(plan.migrationID, bytes: MigrationCodec.encode(target))
        }
        try requireTarget(target, plan: plan)
        let current = try await backend.read(target)
        try current.requireContent(source)
        entry = try journal.entry(plan.migrationID)
        let request: MigrationAssetRequest
        if let bytes = entry.assetRequest {
            request = try JSONDecoder().decode(MigrationAssetRequest.self, from: bytes)
            try requireAssetRequest(request, target: target, plan: plan)
        } else {
            guard current.assets.isEmpty else { throw UnifiedManagedMigrationFailure.targetChanged }
            request = .init(target: target, originalNativeVersion: current.nativeVersion,
                operationID: plan.migrationID, name: backupName(plan),
                mime: "application/json", size: Int64(plan.archive.count), sha256: plan.archiveSHA256)
            try journal.bindAssetRequest(plan.migrationID, bytes: MigrationCodec.encode(request))
        }
        let expected = try expectedBackup(request)
        guard current.assets.isEmpty || current.assets == [expected] else {
            throw UnifiedManagedMigrationFailure.targetChanged
        }
        let backup: AnyManagedAssetReference
        if let bytes = entry.assetReceipt {
            backup = try JSONDecoder().decode(AnyManagedAssetReference.self, from: bytes)
            guard backup == expected else { throw UnifiedManagedMigrationFailure.invalidPlan }
        } else {
            try await authority.requireSourceAuthorityAndStagingHold(for: plan)
            try await requireSourceUnchanged(plan)
            backup = try await backend.attach(request, bytes: plan.archive)
            guard backup == expected else { throw UnifiedManagedMigrationFailure.incompleteReadback }
            try journal.retainAssetReceipt(plan.migrationID, bytes: MigrationCodec.encode(backup))
        }

        let observed = try await verifiedTarget(plan, source: source, target: target, backup: backup)
        try await requireSourceUnchanged(plan)
        try await authority.requireSourceAuthorityAndStagingHold(for: plan)
        let receipt = UnifiedManagedMigrationPreparation(contract: UnifiedManagedMigrationPlan.contract,
            migrationID: plan.migrationID, source: plan.source, target: target,
            consentID: plan.consent.consentID, sourceArchiveSHA256: plan.archiveSHA256,
            sourceNativeVersion: source.nativeVersion, sourceBlockID: source.blockID,
            targetBlockID: observed.blockID, targetNativeVersion: observed.nativeVersion,
            targetReadbackSHA256: try observed.digest(), backup: backup)
        try journal.retainVerification(plan.migrationID, bytes: MigrationCodec.encode(receipt))
        return receipt
    }

    /// Fresh source, target and complete backup-byte reads; no content mutation.
    /// A historical receipt alone never establishes that cutover is still safe.
    public func revalidatePreparation(_ plan: UnifiedManagedMigrationPlan) async throws -> UnifiedManagedMigrationPreparation {
        _ = try validate(plan)
        let entry = try journal.entry(plan.migrationID)
        guard entry.payload == (try MigrationCodec.encode(plan)), let bytes = entry.verification else {
            throw UnifiedManagedMigrationFailure.unresolvedPreparation
        }
        let receipt = try decodeReceipt(bytes, plan: plan)
        try await revalidate(plan, receipt: receipt)
        return receipt
    }

    /// Rollback eligibility while BOTH sides still equal the preserved cut.
    /// A changed managed target requires an explicit reverse migration/rebase;
    /// this method will never discard later changes or switch authority itself.
    public func prepareRollback(_ plan: UnifiedManagedMigrationPlan) async throws -> UnifiedManagedMigrationRollbackCandidate {
        .init(preparation: try await revalidatePreparation(plan))
    }

    private func validate(_ plan: UnifiedManagedMigrationPlan) throws -> MigrationSourceArchive {
        guard plan.source.scope == backend.scope, MigrationCodec.exact(plan.networkID, backend.networkID) else {
            throw UnifiedManagedMigrationFailure.wrongScope
        }
        return try plan.validatedArchive()
    }

    private func requireSourceUnchanged(_ plan: UnifiedManagedMigrationPlan) async throws {
        let fresh = try await backend.capture(plan.source)
        try fresh.validate()
        guard try MigrationCodec.encode(fresh) == plan.archive else {
            throw UnifiedManagedMigrationFailure.sourceChanged
        }
    }

    private func requireTarget(_ target: UnifiedDocumentReference, plan: UnifiedManagedMigrationPlan) throws {
        guard target.scope == plan.source.scope, target.logicalID == plan.source.logicalID,
              target.nativeObjectID != plan.source.nativeObjectID else {
            throw UnifiedManagedMigrationFailure.wrongScope
        }
    }

    private func backupName(_ plan: UnifiedManagedMigrationPlan) -> String {
        "source-preservation-" + plan.migrationID.uuidString.lowercased() + ".json"
    }

    private func requireAssetRequest(_ request: MigrationAssetRequest, target: UnifiedDocumentReference,
                                     plan: UnifiedManagedMigrationPlan) throws {
        guard request.target == target, request.operationID == plan.migrationID,
              !request.originalNativeVersion.isEmpty,
              request.name == backupName(plan), request.mime == "application/json",
              request.size == Int64(plan.archive.count), request.sha256 == plan.archiveSHA256 else {
            throw UnifiedManagedMigrationFailure.invalidPlan
        }
    }

    private func expectedBackup(_ request: MigrationAssetRequest) throws -> AnyManagedAssetReference {
        let identity = ["pinkha-managed-asset-v1", request.target.scope.accountID,
            request.target.scope.spaceID, request.target.nativeObjectID,
            request.operationID.uuidString.lowercased()].joined(separator: "\u{0}")
        return try .init(fileID: AnyContentDigest.sha256(Data(identity.utf8)),
            objectID: request.target.nativeObjectID, name: request.name, mime: request.mime,
            size: request.size, sha256: request.sha256)
    }

    private func verifiedTarget(_ plan: UnifiedManagedMigrationPlan, source: MigrationSourceArchive,
                                target: UnifiedDocumentReference,
                                backup: AnyManagedAssetReference) async throws -> MigrationTargetRead {
        let fresh = try await backend.read(target)
        try fresh.requireContent(source)
        guard fresh.assets == [backup],
              try await backend.readBackup(backup, target: target) == plan.archive else {
            throw UnifiedManagedMigrationFailure.incompleteReadback
        }
        return fresh
    }

    private func decodeReceipt(_ bytes: Data, plan: UnifiedManagedMigrationPlan) throws -> UnifiedManagedMigrationPreparation {
        let value = try JSONDecoder().decode(UnifiedManagedMigrationPreparation.self, from: bytes)
        let source = try plan.validatedArchive()
        try requireTarget(value.target, plan: plan)
        guard value.contract == plan.contract, value.migrationID == plan.migrationID,
              value.source == plan.source, value.consentID == plan.consent.consentID,
              value.sourceArchiveSHA256 == plan.archiveSHA256,
              value.sourceNativeVersion == source.nativeVersion, value.sourceBlockID == source.blockID,
              try MigrationCodec.encode(value) == bytes,
              let requestBytes = try journal.entry(plan.migrationID).assetRequest else {
            throw UnifiedManagedMigrationFailure.invalidPlan
        }
        let request = try JSONDecoder().decode(MigrationAssetRequest.self, from: requestBytes)
        try requireAssetRequest(request, target: value.target, plan: plan)
        guard value.backup == (try expectedBackup(request)) else { throw UnifiedManagedMigrationFailure.invalidPlan }
        return value
    }

    private func revalidate(_ plan: UnifiedManagedMigrationPlan,
                            receipt: UnifiedManagedMigrationPreparation) async throws {
        let source = try plan.validatedArchive()
        let current = try await verifiedTarget(plan, source: source,
                                                target: receipt.target, backup: receipt.backup)
        guard current.nativeVersion == receipt.targetNativeVersion,
              current.blockID == receipt.targetBlockID,
              try current.digest() == receipt.targetReadbackSHA256 else {
            throw UnifiedManagedMigrationFailure.targetChanged
        }
        try await requireSourceUnchanged(plan)
    }
}
