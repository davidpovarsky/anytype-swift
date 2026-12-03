import Services
import UIKit
import PinkhaKit

/// The original row's content grouping follows its paragraph, independently of
/// navigation chrome. The text adapter skips this presentation-only container
/// when resolving the app fallback for an empty paragraph.
@MainActor
final class PinkhaTextBlockContentContainer: UIView {
    private var writingContext: PinkhaTextBlockWritingContext?
    private weak var input: UITextView?
    private var resolvedText: String?
    private var resolvedContext: PinkhaTextBlockWritingContext?
    private var resolvedInterfaceDirection: PinkhaLayoutDirection?
    private(set) var resolvedContentDirection: PinkhaLayoutDirection?

    func updateWritingContext(_ context: PinkhaTextBlockWritingContext?, input: UITextView) {
        writingContext = context
        self.input = input
        refreshDirection()
    }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        refreshDirection()
    }

    override func layoutSubviews() {
        refreshDirection()
        super.layoutSubviews()
    }

    func refreshDirection() {
        guard let context = writingContext else {
            resolvedText = nil
            resolvedContext = nil
            resolvedInterfaceDirection = nil
            resolvedContentDirection = nil
            if semanticContentAttribute != .unspecified {
                semanticContentAttribute = .unspecified
            }
            return
        }
        guard let input, input.markedTextRange == nil else { return }
        let text = input.text ?? ""
        let interfaceDirection = PinkhaTextDirectionUIKitAdapter.effectiveInterfaceDirection(for: input)
        if resolvedText != text || resolvedContext != context || resolvedInterfaceDirection != interfaceDirection {
            resolvedContentDirection = PinkhaTextBlockLeadingMarkerAdapter.paragraphDirection(
                context: context, text: text, interfaceDirection: interfaceDirection)
            resolvedText = text
            resolvedContext = context
            resolvedInterfaceDirection = interfaceDirection
        }
        guard let direction = resolvedContentDirection else { return }
        let attribute: UISemanticContentAttribute = direction == .rightToLeft
            ? .forceRightToLeft : .forceLeftToRight
        if semanticContentAttribute != attribute {
            semanticContentAttribute = attribute
        }
    }
}

@MainActor
enum PinkhaTextBlockLeadingMarkerAdapter {
    static func applyNumberAlignment(
        context: PinkhaTextBlockWritingContext?,
        content: BlockText,
        to leadingView: TextBlockLeadingView,
        input: UITextView? = nil
    ) {
        guard content.contentType == .numbered else {
            leadingView.onNumberedMarkerLayout = nil
            return
        }

        let number = content.number
        leadingView.onNumberedMarkerLayout = { [weak leadingView, weak input] in
            guard let leadingView, let numberedView = leadingView.numberedView,
                  let label = firstLabel(in: numberedView) else { return }
            guard input?.markedTextRange == nil else { return }
            let interfaceDirection: PinkhaLayoutDirection = input.map {
                PinkhaTextDirectionUIKitAdapter.effectiveInterfaceDirection(for: $0)
            } ?? (leadingView.effectiveUserInterfaceLayoutDirection == .rightToLeft
                  ? .rightToLeft : .leftToRight)
            let isRTL = context.map { context in
                let direction = (leadingView.superview as? PinkhaTextBlockContentContainer)?.resolvedContentDirection
                    ?? paragraphDirection(context: context, text: input?.text ?? content.text,
                                          interfaceDirection: interfaceDirection)
                return direction == .rightToLeft
            } ?? false
            let alignment: NSTextAlignment = number >= 20
                ? (isRTL ? .natural : .left)
                : .center
            // Attribute changes can request another layout. An already-correct
            // marker must not keep invalidating that layout or touch its text.
            if label.textAlignment != alignment {
                label.textAlignment = alignment
            }
        }
        leadingView.onNumberedMarkerLayout?()
    }

    fileprivate static func paragraphDirection(
        context: PinkhaTextBlockWritingContext,
        text: String,
        interfaceDirection: PinkhaLayoutDirection
    ) -> PinkhaLayoutDirection {
        PinkhaWritingDirectionPolicy.resolve(PinkhaWritingDirectionInput(
            isEmpty: text.isEmpty,
            interfaceDirection: interfaceDirection,
            detectedTextDirection: PinkhaTextDirectionUIKitAdapter.detectedDirection(
                for: text, fallback: interfaceDirection),
            persistedAlignment: context.persistedAlignment,
            alignmentWasExplicit: context.alignmentWasExplicit
        )).baseWritingDirection
    }

    private static func firstLabel(in view: UIView) -> UILabel? {
        if let label = view as? UILabel { return label }
        for subview in view.subviews {
            if let label = firstLabel(in: subview) { return label }
        }
        return nil
    }
}
