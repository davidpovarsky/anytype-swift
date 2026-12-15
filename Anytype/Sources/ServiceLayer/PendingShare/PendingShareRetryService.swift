import Foundation
import Factory
import Services
import ProtobufMessages

protocol PendingShareServiceProtocol: AnyObject, Sendable {
    func savePendingAndRunChain(spaceId: String, identities: [PendingIdentity]) async
    func retryIfNeeded(spaceId: String) async
}

actor PendingShareService: PendingShareServiceProtocol {

    private let storage: any PendingShareStorageProtocol
    private let workspaceService: any WorkspaceServiceProtocol
    private let participantSpacesStorage: any ParticipantSpacesStorageProtocol

    init(
        storage: any PendingShareStorageProtocol,
        workspaceService: any WorkspaceServiceProtocol,
        participantSpacesStorage: any ParticipantSpacesStorageProtocol
    ) {
        self.storage = storage
        self.workspaceService = workspaceService
        self.participantSpacesStorage = participantSpacesStorage
    }

    private var runningSpaceIds = Set<String>()

    func savePendingAndRunChain(spaceId: String, identities: [PendingIdentity]) {
        storage.savePendingState(PendingShareState(
            spaceId: spaceId,
            identities: identities,
            needsMakeShareable: true,
            needsGenerateInvite: true
        ))

        Task { await runChain(spaceId: spaceId) }
    }

    func retryIfNeeded(spaceId: String) async {
        guard storage.pendingState(for: spaceId) != nil else { return }
        await runChain(spaceId: spaceId)
    }

    // MARK: - Private

    private func runChain(spaceId: String) async {
        guard !runningSpaceIds.contains(spaceId) else { return }
        runningSpaceIds.insert(spaceId)
        defer { runningSpaceIds.remove(spaceId) }

        guard var state = storage.pendingState(for: spaceId) else { return }
        // Keep this attempt's ordered intent. A newer request may remain
        // pending, but this attempt must not silently dispatch its members.
        let intendedIdentityIds = state.identities.map(\.identity)

        if state.needsMakeShareable {
            do {
                try await workspaceService.makeSharable(spaceId: spaceId)
                guard let current = storage.applyProgress(.madeShareable, for: spaceId) else { return }
                state = current
            } catch {
                return
            }
        }

        if state.needsGenerateInvite {
            // Keep the owner's current invite and the original request-to-join policy.
            do {
                _ = try await workspaceService.getCurrentInvite(spaceId: spaceId)
            } catch let error where Anytype_Rpc.Space.InviteGetCurrent.Response.castRPCError(error)?.code == .noActiveInvite {
                // The participant subscription may have retired this record
                // while the original invite request was in flight.
                guard let current = storage.pendingState(for: spaceId) else { return }
                if current.needsGenerateInvite {
                    do {
                        _ = try await workspaceService.generateInvite(spaceId: spaceId, inviteType: .member, permissions: nil)
                    } catch {
                        return
                    }
                }
            } catch {
                // An uncertain/transient result does not authorize a new invite.
                return
            }
            guard storage.applyProgress(.inviteAvailable, for: spaceId) != nil else { return }
        }

        if intendedIdentityIds.isNotEmpty {
            let availableWriterSlots = participantSpacesStorage.participantSpaceView(spaceId: spaceId)?.spaceView.availableWriterSlots
                ?? participantSpacesStorage.allParticipantSpaces
                    .first { $0.spaceView.isActive && $0.spaceView.isShared && $0.isOwner }?
                    .spaceView.availableWriterSlots
                ?? 0

            // Preserve the original ordering and writer/reader split of this
            // captured attempt. Filter only already-confirmed/retired members.
            let writerIds = Array(intendedIdentityIds.prefix(availableWriterSlots))
            let readerIds = Array(intendedIdentityIds.dropFirst(availableWriterSlots))

            if !writerIds.isEmpty {
                guard let current = storage.pendingState(for: spaceId) else { return }
                let pending = Set(current.identities.map { Data($0.identity.utf8) })
                let remaining = writerIds.filter { pending.contains(Data($0.utf8)) }
                if !remaining.isEmpty {
                    do {
                        try await workspaceService.participantsAdd(spaceId: spaceId, identities: remaining, permissions: .writer)
                        guard storage.applyProgress(.confirmedIdentities(remaining), for: spaceId) != nil else { return }
                    } catch {
                        return
                    }
                }
            }

            if !readerIds.isEmpty {
                guard let current = storage.pendingState(for: spaceId) else { return }
                let pending = Set(current.identities.map { Data($0.identity.utf8) })
                let remaining = readerIds.filter { pending.contains(Data($0.utf8)) }
                if !remaining.isEmpty {
                    do {
                        try await workspaceService.participantsAdd(spaceId: spaceId, identities: remaining, permissions: .reader)
                        _ = storage.applyProgress(.confirmedIdentities(remaining), for: spaceId)
                    } catch {
                        return
                    }
                }
            }
        }

        // Remove only a genuinely completed current record. New members or
        // still-pending steps survive this older attempt's completion.
        _ = storage.applyProgress(.confirmedIdentities([]), for: spaceId)
    }
}
