import Foundation
import Factory
import PinkhaKit
import PinkhaTorahPresentation
import TorahInspectorCore
import TorahInspectorUI
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import ProtobufMessages
#endif

typealias TorahEditorSession = PinkhaTorahPresentation.TorahEditorSession
typealias TorahAssociationContext = PinkhaTorahPresentation.TorahAssociationContext
typealias TorahAssociationDisplayFormatter = PinkhaTorahPresentation.TorahAssociationDisplayFormatter
typealias TorahSourceInsertionAction = PinkhaTorahPresentation.TorahSourceInsertionAction

@MainActor
extension PinkhaTorahPresentation.TorahEditorSession {
    convenience init(spaceId: String, objectId: String) throws {
        let sources = try TorahSharedSources.service()
        let accounts = Container.shared.accountManager()
        let users = Container.shared.basicUserInfoStorage()
        guard let accountLifetime = accounts.editorWriteLifetime,
              let accountToken = accountLifetime.token() else {
            throw TorahEditorSession.SessionError.staleDocument
        }
        let originalAccountID = accounts.account.id
        let validateHost: @MainActor @Sendable () throws -> Void = {
            try Task.checkCancellation()
            guard accounts.editorWriteLifetime === accountLifetime, accountLifetime.isCurrent(accountToken),
                  !originalAccountID.isEmpty, accounts.account.status == .active,
                  accounts.account.id.utf8.elementsEqual(originalAccountID.utf8),
                  users.usersId.utf8.elementsEqual(originalAccountID.utf8) else {
                throw TorahEditorSession.SessionError.staleDocument
            }
            // The original account setter invalidates this token synchronously
            // before publishing. A same-ID reopen cannot revive the old owner.
            guard accounts.editorWriteLifetime === accountLifetime, accountLifetime.isCurrent(accountToken) else {
                throw TorahEditorSession.SessionError.staleDocument
            }
        }
        try validateHost()
        let resolveSource: AnytypeTorahNotesService.ResolveSource = { selection in
            try validateHost()
            _ = try await sources.prepare()
            try validateHost()
            let reference = selection.relationshipRef
            let expected = selection.expectedSource.flatMap {
                $0.canonicalRef.utf8.elementsEqual(reference.utf8) ? $0 : nil
            }
            let context = expected == nil ? (selection.expectedSource ?? selection.sourceContext) : selection.sourceContext
            let resolved = try await sources.registry.read(.init(reference: reference,
                expectedSource: expected, textRequest: .init(fillInMissingSegments: false), sourceContext: context),
                providerID: selection.providerID, allowNetwork: true)
            try validateHost()
            return resolved.source
        }
        self.init(spaceId: spaceId, objectId: objectId,
                  workspace: sources.workspace,
                  associations: AnytypeTorahAssociationRepository(),
                  sourceRegistry: sources.registry, allowNetwork: true,
                  corpus: .init(availability: { try await sources.corpusAvailability() }),
                  sourceSearchOwnerID: originalAccountID, sourceSearchValidateHost: validateHost,
                  sourcePrepare: {
                      try validateHost()
                      _ = try await sources.prepare()
                      try validateHost()
                  }, resolveNoteSource: resolveSource)
    }

    convenience init(spaceId: String, objectId: String, workspace: AnytypeTorahWorkspace,
                     associations: any AnytypeTorahAssociationSnapshotRepository,
                     sourceRegistry: TorahInspectorCore.TorahProviderRegistry? = nil,
                     allowNetwork: Bool = false,
                     corpus: TorahInspectorCorpusCapability? = nil,
                     sourceSearchOwnerID: String? = nil,
                     sourceSearchValidateHost: (@MainActor @Sendable () throws -> Void)? = nil,
                     sourcePrepare: (@MainActor @Sendable () async throws -> Void)? = nil,
                     resolveNoteSource: AnytypeTorahNotesService.ResolveSource? = nil) {
        self.init(spaceId: spaceId, objectId: objectId, workspace: workspace,
                  associations: associations,
                  notesService: AnytypeTorahNotesService(spaceId: spaceId, objectId: objectId,
                                                         associations: associations, resolveSource: resolveNoteSource),
                  sourceRegistry: sourceRegistry, allowNetwork: allowNetwork, corpus: corpus,
                  sourceSearchOwnerID: sourceSearchOwnerID,
                  sourceSearchValidateHost: sourceSearchValidateHost,
                  sourcePrepare: sourcePrepare)
        #if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        if let lease = try? PinkhaNativeReadLifetime.shared.lease(forOpenedSpaceID: spaceId) {
            let anchors = AnytypeHeartSemanticAnchorService()
            installSemanticAnchorResolver { anchor in
                try await anchors.resolve(anchor, lease: lease)
            }
        }
        #endif
    }
}
