import Foundation
import UIKit

/// A presentation restriction on the original keyboard accessory. These values
/// never grant document, native, journal, selection or write authority.
public enum AnyManagedOriginalEditorToolbarCommand: String, CaseIterable, Hashable, Sendable {
    case insertBlock, textStyle, blockSelection, mention, undoRedo, deleteBlock
    case indent, outdent, richTextFormatting, changeObjectType
}

public struct AnyManagedOriginalEditorToolbarConfiguration: Equatable, Sendable {
    public let showsKeyboardAccessory: Bool
    public let disabledCommands: Set<AnyManagedOriginalEditorToolbarCommand>

    public init(showsKeyboardAccessory: Bool = true,
                disabledCommands: Set<AnyManagedOriginalEditorToolbarCommand> = []) {
        self.showsKeyboardAccessory = showsKeyboardAccessory
        self.disabledCommands = disabledCommands
    }

    public static let original = Self()
}

enum EditorHostSelection {
    case text(nativeBlockID: String, rangeUTF16: NSRange, markedRangeUTF16: NSRange?)
    case blocks(nativeBlockIDs: [String])
    case cleared
}

/// Optional presentation wiring for the existing renderer. The validator reads
/// the original owner/document generations synchronously, without a native call.
/// There is no mutation entry point and no retained Store, journal or write lease.
@MainActor
final class EditorHostInteraction {
    let toolbarConfiguration: AnyManagedOriginalEditorToolbarConfiguration
    private let contextID: String
    private let isCurrent: @MainActor () -> Bool
    private var onSelectionChanged: (@MainActor (EditorHostSelection) -> Void)?
    private weak var textOwner: UITextView?
    private var textBlockID: String?
    private var hasBlockSelection = false
    private var retired = false

    init(contextID: String, toolbarConfiguration: AnyManagedOriginalEditorToolbarConfiguration,
         isCurrent: @escaping @MainActor () -> Bool,
         onSelectionChanged: @escaping @MainActor (EditorHostSelection) -> Void) {
        self.contextID = contextID
        self.toolbarConfiguration = toolbarConfiguration
        self.isCurrent = isCurrent
        self.onSelectionChanged = onSelectionChanged
    }

    var showsKeyboardAccessory: Bool {
        requireCurrent() && toolbarConfiguration.showsKeyboardAccessory
    }

    func permits(_ command: AnyManagedOriginalEditorToolbarCommand?) -> Bool {
        guard showsKeyboardAccessory else { return false }
        return command.map { !toolbarConfiguration.disabledCommands.contains($0) } ?? true
    }

    func textSelectionBegan(contextID: String, nativeBlockID: String,
                            textView: UITextView, rangeUTF16: NSRange) {
        publishTextSelection(contextID: contextID, nativeBlockID: nativeBlockID,
                             textView: textView, rangeUTF16: rangeUTF16)
    }

    func textSelectionChanged(contextID: String, nativeBlockID: String,
                              textView: UITextView, rangeUTF16: NSRange) {
        // A late caret update from the old row cannot replace the new row's
        // selection. A selectable read-only UITextView can acquire focus without
        // an editing callback, so its actual first-responder state also qualifies.
        guard (textOwner === textView && textBlockID?.utf8.elementsEqual(nativeBlockID.utf8) == true)
                || textView.isFirstResponder else { return }
        publishTextSelection(contextID: contextID, nativeBlockID: nativeBlockID,
                             textView: textView, rangeUTF16: rangeUTF16)
    }

    private func publishTextSelection(contextID: String, nativeBlockID: String,
                                      textView: UITextView, rangeUTF16: NSRange) {
        guard requireCurrent(), self.contextID.utf8.elementsEqual(contextID.utf8),
              !nativeBlockID.isEmpty,
              valid(rangeUTF16, inUTF16Length: (textView.text ?? "").utf16.count) else { return }
        let marked: NSRange?
        if let range = textView.markedTextRange {
            let start = textView.offset(from: textView.beginningOfDocument, to: range.start)
            let end = textView.offset(from: textView.beginningOfDocument, to: range.end)
            guard end >= start else { return }
            let actual = NSRange(location: start, length: end - start)
            guard valid(actual, inUTF16Length: (textView.text ?? "").utf16.count) else { return }
            marked = actual
        } else {
            marked = nil
        }
        textOwner = textView
        textBlockID = nativeBlockID
        hasBlockSelection = false
        // Keep the original identifier bytes and UIKit's actual UTF-16 offsets.
        // In particular, this is not a String.Index or a normalized identifier.
        onSelectionChanged?(.text(nativeBlockID: nativeBlockID, rangeUTF16: rangeUTF16,
                                  markedRangeUTF16: marked))
    }

    func textSelectionEnded(contextID: String, nativeBlockID: String, textView: UITextView) {
        guard requireCurrent(), self.contextID.utf8.elementsEqual(contextID.utf8),
              textOwner === textView,
              textBlockID?.utf8.elementsEqual(nativeBlockID.utf8) == true else { return }
        textOwner = nil; textBlockID = nil
        onSelectionChanged?(.cleared)
    }

    func blockSelectionChanged(contextID: String, nativeBlockIDs: [String]) {
        guard requireCurrent(), self.contextID.utf8.elementsEqual(contextID.utf8),
              nativeBlockIDs.allSatisfy({ !$0.isEmpty }) else { return }
        guard !nativeBlockIDs.isEmpty else { endBlockSelection(); return }
        textOwner = nil; textBlockID = nil; hasBlockSelection = true
        onSelectionChanged?(.blocks(nativeBlockIDs: nativeBlockIDs))
    }

    func endBlockSelection() {
        guard requireCurrent(), hasBlockSelection else { return }
        hasBlockSelection = false
        onSelectionChanged?(.cleared)
    }

    /// One final invalidation event may follow revocation. It clears selection;
    /// it never advertises a current owner. No later event can escape this object.
    func retire() {
        guard !retired else { return }
        retired = true; textOwner = nil; textBlockID = nil; hasBlockSelection = false
        let callback = onSelectionChanged
        onSelectionChanged = nil
        callback?(.cleared)
    }

    private func requireCurrent() -> Bool {
        guard !retired else { return false }
        guard isCurrent() else { retire(); return false }
        return true
    }

    private func valid(_ range: NSRange, inUTF16Length length: Int) -> Bool {
        range.location != NSNotFound && range.location >= 0 && range.length >= 0
            && range.location <= length && range.length <= length - range.location
    }
}
