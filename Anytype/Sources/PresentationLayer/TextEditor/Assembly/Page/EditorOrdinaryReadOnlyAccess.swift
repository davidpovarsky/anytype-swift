import Foundation
import Services

/// Retains the read-only owner of one ordinary Heart editor. The view model holds
/// owners weakly, so without this object the owner would disappear at once.
/// Its only writes are the study board and footnotes; see `EditorDocumentAuthoringSave`.
/// Typing and every other original edit keep their own path and never enter here.
@MainActor
final class EditorOrdinaryReadOnlyAccess {
    /// Exactly the names the authoring consumers pass to performRead.
    static let rpcNames: Set<String> = [
        "ObjectShow", "ObjectSearch", "ObjectSearchWithMeta",
        "HistoryGetVersions", "HistoryShowVersion", "HistoryDiffVersions"
    ]

    private let data: EditorPageObject
    private let document: any BaseDocumentProtocol
    private let accounts: any AccountManagerProtocol
    private let users: any BasicUserInfoStorageProtocol
    private let accountID: String
    private let accountCapture: EditorDocumentWriteCapture?
    private let editorLifetime = EditorDocumentWriteLifetime()
    private var owner: EditorDocumentWriteOwner?

    init(
        data: EditorPageObject,
        document: any BaseDocumentProtocol,
        accounts: any AccountManagerProtocol = Container.shared.accountManager(),
        users: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage()
    ) {
        self.data = data
        self.document = document
        self.accounts = accounts
        self.users = users
        accountID = users.usersId
        // Captured before the open suspends: a document requested by one account
        // must not receive an owner that belongs to the next one.
        accountCapture = accounts.editorWriteLifetime.flatMap { try? EditorDocumentWriteCapture($0) }
    }

    /// Call only after a successful open; the owner validates the opened document.
    func bind(to model: any EditorPageViewModelProtocol) {
        guard owner == nil, document.mode.isHandling, !accountID.isEmpty, let accountCapture,
              let lifetimeDocument = document as? (any BaseDocumentProtocol & EditorDocumentWriteLifetimeProviding)
        else { return }
        do {
            let binding = try EditorDocumentWriteSourceBinding(
                readOnlyLifetime: editorLifetime,
                accountLifetime: accountCapture.source,
                rpcNames: Self.rpcNames,
                authoringSaves: [.studyBoard, .footnote],
                isCurrent: { [accounts, users, accountID] in
                    let account = accounts.account
                    return accountCapture.source.isCurrent(accountCapture.token)
                        && account.status == .active
                        && account.id.utf8.elementsEqual(accountID.utf8)
                        && users.usersId.utf8.elementsEqual(accountID.utf8)
                }
            )
            let owner = try EditorDocumentWriteOwner(
                data: data, lifetimeDocument: lifetimeDocument, sourceBinding: binding
            )
            try model.bindPinkhaOriginalWriteOwner(owner)
            self.owner = owner
        } catch {
            // No owner stays bound, so each consumer reports its existing refusal.
        }
    }

    /// Stops new reads. Admitted reads retain the owner until they have drained.
    isolated deinit {
        editorLifetime.markUnavailable()
        owner?.retire()
    }
}
