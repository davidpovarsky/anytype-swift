import Foundation
import PinkhaKit
import Services

@MainActor
struct EditorRowMerge {
    // A join with no previous text row still deletes the source through BlockActionService.
    typealias Rows = (source: TextBlockViewModel?, upper: (any BlockViewModelProtocol)?)

    let saves: PinkhaSerialTextEditQueue.MergeWait
    private weak var source: TextBlockViewModel?
    private let sourceID: String
    private let parentID: String?
    private let sourceText: String
    private weak var identity: AnyObject?
    private let hasUpperQueue: Bool
    private let upperID: String?
    private let expectedText: String
    private let wasEmpty: Bool
    private let emptyWhileSaving: Bool
    var joinsText: Bool { upperID != nil && !wasEmpty }

    init?(action: CustomTextView.KeyboardAction, keyboard: any KeyboardActionHandlerProtocol,
          source handler: TextBlockActionHandler, text: String, virtual: Bool, document: any BaseDocumentProtocol) {
        guard case .delete = action, !virtual, let rows = keyboard.mergeRows(for: handler.info),
              let row = rows.source, row === handler.viewModel,
              let lower = document.infoContainer.get(id: handler.info.id),
              lower.configurationData.parentId == handler.info.configurationData.parentId,
              case let .text(current) = lower.content else { return nil }
        source = row
        sourceID = handler.info.id
        parentID = handler.info.configurationData.parentId
        // A resubmitted draft will replace the document's earlier text during the wait.
        sourceText = handler.hasPendingTextChanges ? text : current.text
        upperID = rows.upper?.info.id
        let upper: PinkhaSerialTextEditQueue?
        let draft: NSAttributedString?
        if let row = rows.upper as? TextBlockViewModel {
            guard let handler = row.mergeHandler else { return nil }
            identity = row
            upper = handler.textEditQueue
            draft = handler.queuedText
        } else if let code = rows.upper as? CodeBlockViewModel {
            identity = code.infoProvider
            upper = code.edits.queue
            draft = code.edits.accepted
        } else {
            upper = nil
            draft = nil
        }
        hasUpperQueue = upper != nil
        // The model can still show the prefix while the last whole-text save is queued.
        if upper?.hasPendingChanges == true, let draft {
            expectedText = AttributedTextConverter.asMiddleware(attributedText: draft).text
        } else {
            expectedText = rows.upper?.info.textContent?.text ?? ""
        }
        wasEmpty = rows.upper?.info.isTextAndEmpty == true
        emptyWhileSaving = wasEmpty && upper?.hasPendingChanges == true
        saves = .init(upper: upper, lower: handler.textEditQueue)
    }

    func isCurrent(_ rows: Rows, in document: any BaseDocumentProtocol) -> Bool {
        guard saves.isReady, !emptyWhileSaving, let source, source === rows.source,
              source.info.id == sourceID, source.mergeHandler?.info.configurationData.parentId == parentID,
              document.permissions.canEditBlocks,
              (document as? any EditorTextRowReadOnlyProviding)?.isTextRowReadOnly(sourceID) != true,
              let lower = document.infoContainer.get(id: sourceID), lower.configurationData.parentId == parentID,
              case let .text(text) = lower.content, text.text.utf8.elementsEqual(sourceText.utf8) else { return false }
        guard let upperID else { return rows.upper == nil }
        guard let target = rows.upper,
              target.info.id == upperID, target.info.isTextAndEmpty == wasEmpty,
              case let .text(model) = target.info.content,
              case let .text(current)? = document.infoContainer.get(id: upperID)?.content,
              model.text.utf8.elementsEqual(expectedText.utf8),
              current.text.utf8.elementsEqual(expectedText.utf8) else { return false }
        if let row = target as? TextBlockViewModel { return identity === row }
        if let code = target as? CodeBlockViewModel { return identity === code.infoProvider }
        return !hasUpperQueue
    }
}
