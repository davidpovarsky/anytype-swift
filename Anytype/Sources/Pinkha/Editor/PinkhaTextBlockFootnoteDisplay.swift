import UIKit
import Combine
import PinkhaKit

/// The original row's document identity, carried by its normal configuration.
/// A drawing offset is deliberately not part of this context.
struct PinkhaTextBlockFootnoteContext: Sendable, Hashable {
    let spaceID: String
    let objectID: String

    nonisolated static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8) &&
            lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
    }

    nonisolated func hash(into hasher: inout Hasher) {
        hasher.combine(spaceID)
        hasher.combine(objectID)
    }
}

/// Binds the ONE mounted authoring feed to the ORIGINAL TextKit layout manager.
/// This consumer never constructs a projection, performs native I/O or writes
/// text. Every drawing pass asks for the current authorized ephemeral frame.
@MainActor
final class PinkhaTextBlockFootnoteDisplay {
    private weak var input: UITextView?
    private weak var feed: PinkhaNativeFootnoteDisplayFeed?
    private var context: PinkhaTextBlockFootnoteContext?
    private var blockID: String?
    private var inputOwner: ObjectIdentifier?
    private var hasPendingLocalChanges: (@MainActor () -> Bool)?
    private var subscription: AnyCancellable?
    private var bindingID = UUID()
    private var drawing = false

    init(input: UITextView) {
        self.input = input
    }

    func configure(context: PinkhaTextBlockFootnoteContext?, blockID: String,
                   inputOwner: ObjectIdentifier?, hasPendingLocalChanges: (@MainActor () -> Bool)?) {
        if self.context != context || self.blockID?.utf8.elementsEqual(blockID.utf8) != true ||
            self.inputOwner != inputOwner {
            bind(nil)
            bindingID = UUID()
        }
        self.context = context
        self.blockID = blockID
        self.inputOwner = inputOwner
        self.hasPendingLocalChanges = hasPendingLocalChanges
        activateIfMounted()
        invalidateDisplay()
    }

    func bind(_ incoming: PinkhaNativeFootnoteDisplayFeed?) {
        if feed === incoming, incoming != nil || subscription == nil {
            activateIfMounted()
            return
        }
        suspend()
        bindingID = UUID()
        feed = incoming
        activateIfMounted()
        invalidateDisplay()
    }

    /// Detachment retires this binding. A remounted row must be explicitly
    /// rebound by its current native host before it may display a feed again.
    func suspend() {
        bindingID = UUID()
        feed = nil
        subscription = nil
        (input?.layoutManager as? TextBlockLayoutManager)?.pinkhaDrawFootnoteOrdinals = nil
        invalidateDisplay()
    }

    func resume() {
        activateIfMounted()
    }

    private func activateIfMounted() {
        guard subscription == nil, let input, input.window != nil, context != nil,
              inputOwner != nil, blockID != nil, let feed,
              let layout = input.layoutManager as? TextBlockLayoutManager else { return }
        let binding = bindingID
        subscription = feed.changes.sink { [weak self, weak feed] _ in
            guard let self, let feed, self.feed === feed, self.bindingID == binding else { return }
            self.invalidateDisplay()
        }
        layout.pinkhaDrawFootnoteOrdinals = { [weak self] glyphs, origin in
            // NSLayoutManager also supports background drawing. The original
            // drawing remains untouched there; native view adornments are UI-only.
            guard Thread.isMainThread else { return }
            MainActor.assumeIsolated {
                self?.draw(glyphs: glyphs, origin: origin, binding: binding)
            }
        }
        invalidateDisplay()
    }

    private func invalidateDisplay() {
        guard let input else { return }
        input.layoutManager.invalidateDisplay(forCharacterRange: NSRange(location: 0, length: input.textStorage.length))
        input.setNeedsDisplay()
    }

    private func draw(glyphs: NSRange, origin: CGPoint, binding: UUID) {
        guard !drawing, bindingID == binding, let input, input.window != nil,
              let context, let blockID, inputOwner != nil, let feed,
              input.markedTextRange == nil, hasPendingLocalChanges?() != true,
              let frame = feed.display(blockID: blockID, currentText: input.textStorage.string,
                  isComposing: input.markedTextRange != nil,
                  hasPendingLocalChanges: hasPendingLocalChanges?() ?? false),
              frame.spaceID.utf8.elementsEqual(context.spaceID.utf8),
              frame.objectID.utf8.elementsEqual(context.objectID.utf8),
              frame.matches(blockID: blockID, currentText: input.textStorage.string) else { return }
        drawing = true
        defer { drawing = false }
        for mark in frame.marks {
            guard PinkhaSemanticAnchorUI.selectedAnchor(in: input.textStorage, range: mark.referenceRange,
                spaceID: context.spaceID, objectID: context.objectID) == mark.anchor else { continue }
            let layout = input.layoutManager as? TextBlockLayoutManager
            let attributedColor = input.textStorage.attribute(.foregroundColor,
                at: mark.referenceRange.location, effectiveRange: nil) as? UIColor
            let color = layout?.primaryColor ?? attributedColor ?? layout?.tertiaryColor ??
                layout?.defaultColor ?? input.textColor ?? .label
            PinkhaFootnoteGlyphPlacement.placement(number: mark.number, referenceRange: mark.referenceRange,
                in: input, glyphsToShow: glyphs, origin: origin, color: color)?.draw()
        }
    }
}
