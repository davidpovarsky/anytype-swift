import UIKit
import PinkhaHanlinUI
import HanlinHostContracts
import Factory
import Services
import AnytypeCore
import PinkhaHanlinCore
import HanlinMiniAppsBridge

@MainActor
enum PinkhaSelectionMenu {
    static func action(textView: UITextView, range: NSRange) -> UIAction? {
        guard PinkhaSelectionTransfer.shared.enabled, range.length > 0 else { return nil }
        var next: UIResponder? = textView
        while let current = next {
            if let editor = current as? EditorPageController {
                guard let selection = PinkhaMiniAppsTextSelection(textView: textView, range: range, editor: editor),
                      let owner = editor.pinkhaActionsOwner,
                      let scene = editor.viewIfLoaded?.window?.windowScene,
                      let model = editor.viewModel else { return nil }
                let account = Container.shared.accountManager().account.id
                let document = model.document
                let space = document.spaceId
                let object = document.objectId
                let validate: @MainActor () throws -> Void = { [weak editor, weak owner, weak document, weak scene] in
                    try Task.checkCancellation()
                    guard PinkhaSelectionTransfer.shared.enabled,
                          let editor, let owner, let scene, let document, let live = editor.viewModel,
                          PinkhaMiniAppsCoordinator.shared.acceptsAction(editor),
                          PinkhaHanlinNativeAccess.isMounted(editor, in: scene),
                          editor.pinkhaActionsOwner === owner, live.document === document,
                          document.isOpened, document.mode.isHandling, !document.isLocked,
                          !space.isEmpty, !account.isEmpty, !object.isEmpty,
                          document.spaceId.utf8.elementsEqual(space.utf8),
                          document.objectId.utf8.elementsEqual(object.utf8),
                          owner.currentSpaceId?.utf8.elementsEqual(space.utf8) == true,
                          PinkhaHanlinAccountOwner.shared.isAvailable(account: account),
                          case .home = Container.shared.applicationStateService().state,
                          Container.shared.accountManager().account.status == .active,
                          Container.shared.accountManager().account.id.utf8.elementsEqual(account.utf8),
                          Container.shared.basicUserInfoStorage().usersId.utf8.elementsEqual(account.utf8),
                          Container.shared.activeSpaceManager().workspaceInfo?.accountSpaceId.utf8.elementsEqual(space.utf8) == true,
                          let member = Container.shared.participantSpacesStorage().participantSpaceView(spaceId: space),
                          member.spaceView.targetSpaceId.utf8.elementsEqual(space.utf8),
                          PinkhaHanlinNativeAccess.isAuthorized(member, accountID: account),
                          try selection.resolve(editor: editor).selectedRange == range else {
                        throw PinkhaSelectionTransfer.Refusal.revoked
                    }
                }
                guard (try? validate()) != nil else { return nil }
                return UIAction(title: "iTorah Actions", image: UIImage(systemName: "bolt"),
                                identifier: .init("pinkha.actions.selection")) { [weak editor] _ in
                    guard let editor, (try? validate()) != nil else { return }
                    let he = Locale.current.language.languageCode?.identifier == "he"
                    let alert = UIAlertController(title: he ? "לשתף את הטקסט המסומן עם iTorah Actions?" :
                        "Share selected text with iTorah Actions?", message: nil, preferredStyle: .alert)
                    alert.addAction(UIAlertAction(title: PinkhaMiniAppsStrings.cancel, style: .cancel))
                    alert.addAction(UIAlertAction(title: he ? "שיתוף" : "Share", style: .default) { [weak editor] _ in
                        guard let editor else { return }
                        do {
                            let (id, url) = try PinkhaSelectionTransfer.shared.issue(owner: ObjectIdentifier(editor), validate: validate) { [weak editor] in
                                try validate()
                                guard let editor, let model = editor.viewModel else { throw PinkhaSelectionTransfer.Refusal.revoked }
                                let readback = try await PinkhaMiniAppsContext.nativeBlocks(document: model.document)
                                try validate()
                                let original = selection.attributedText
                                let before = AttributedTextConverter.asMiddleware(attributedText: original.attributedSubstring(
                                    from: NSRange(location: 0, length: range.location)))
                                let selected = AttributedTextConverter.asMiddleware(attributedText: original.attributedSubstring(from: range))
                                let native = MiniAppTextSelection(location: before.text.utf16.count,
                                    length: selected.text.utf16.count, text: selected.text, blockIDs: [selection.blockID])
                                guard PinkhaMiniAppsContext.matchesNativeSelection(native, blockID: selection.blockID, blocks: readback)
                                else { throw PinkhaSelectionTransfer.Refusal.revoked }
                                return selected.text
                            }
                            UIApplication.shared.open(url, options: [:]) { opened in
                                if !opened { PinkhaSelectionTransfer.shared.complete(id, .failure) }
                            }
                        } catch { PinkhaSignals.begin(.actions)(.failure) }
                    })
                    editor.present(alert, animated: true)
                }
            }
            next = current.next
        }
        return nil
    }
}
