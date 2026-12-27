import NaturalLanguage
import PinkhaKit
import Services
import UIKit

struct PinkhaTextBlockWritingContext: Equatable, Hashable {
    let origin: PinkhaParagraphOrigin
    let persistedAlignment: PinkhaParagraphAlignment?
    let alignmentWasExplicit: Bool
    let blockId: String?
    let isTitle: Bool

    init(
        origin: PinkhaParagraphOrigin,
        persistedAlignment: PinkhaParagraphAlignment?,
        alignmentWasExplicit: Bool,
        blockId: String? = nil,
        isTitle: Bool = false
    ) {
        self.origin = origin
        self.persistedAlignment = persistedAlignment
        self.alignmentWasExplicit = alignmentWasExplicit
        self.blockId = blockId
        self.isTitle = isTitle
    }
}

@MainActor
enum PinkhaTextDirectionUIKitAdapter {
    private static let writingContexts = NSMapTable<UITextView, PinkhaWritingContextBox>.weakToStrongObjects()

    /// Builds presentation context for every Anytype document. Document identity, type,
    /// provenance, Pinkha registration and session-created status are deliberately absent.
    static func context(
        document: some BaseDocumentProtocol,
        info: BlockInformation,
        text _: String
    ) -> PinkhaTextBlockWritingContext? {
        let hostAlignment: LayoutAlignment
        if info.textContent?.contentType == .title, let details = document.details {
            hostAlignment = details.objectAlignValue
        } else {
            hostAlignment = info.horizontalAlignment
        }
        let isTitle = info.textContent?.contentType == .title

        if let sessionAlignment = PinkhaTextDirectionPersistence.sessionExplicitAlignment(
            blockId: info.id
        ) {
            return PinkhaTextBlockWritingContext(
                origin: .existingParagraph,
                persistedAlignment: sessionAlignment,
                alignmentWasExplicit: true,
                blockId: info.id,
                isTitle: isTitle
            )
        }

        switch marker(from: info.fields) {
        case let .explicit(alignment):
            return PinkhaTextBlockWritingContext(
                origin: .existingParagraph,
                persistedAlignment: alignment,
                alignmentWasExplicit: true,
                blockId: info.id,
                isTitle: isTitle
            )
        case .automatic:
            // Old automatic markers are historical defaults. The shared content/UI fallback
            // policy owns the display default, and no migration write is generated.
            return PinkhaTextBlockWritingContext(
                origin: .existingParagraph,
                persistedAlignment: hostAlignment.pinkhaAlignment,
                alignmentWasExplicit: false,
                blockId: info.id,
                isTitle: isTitle
            )
        case nil:
            // Marker-less left/right values are unavoidably ambiguous. Treat them as old
            // defaults for reversible display adaptation; center/justify are preserved by
            // PinkhaWritingDirectionPolicy as unambiguous formatting choices.
            return PinkhaTextBlockWritingContext(
                origin: .ambiguousLegacyParagraph,
                persistedAlignment: hostAlignment.pinkhaAlignment,
                alignmentWasExplicit: false,
                blockId: info.id,
                isTitle: isTitle
            )
        }
    }

    /// Resolves the effective application-wide layout direction for this text view.
    /// Prefers container/ancestor attributes, then explicit view-level attributes, then inherited UIKit direction.
    static func effectiveInterfaceDirection(for textView: UITextView) -> PinkhaLayoutDirection {
        // The navigation container already receives the effective SwiftUI app layout direction.
        // The editor row inherits it once attached; never consult a last-used global window.
        var ancestor = textView.superview
        while let view = ancestor {
            // This native content grouping mirrors the paragraph's marker and
            // text. Its forced direction is not an application-language change.
            if view is PinkhaTextBlockContentContainer {
                ancestor = view.superview
                continue
            }
            switch view.semanticContentAttribute {
            case .forceRightToLeft: return .rightToLeft
            case .forceLeftToRight: return .leftToRight
            default: break
            }
            ancestor = view.superview
        }
        // Detached text views used by unit tests can retain an intentional explicit setting.
        switch textView.semanticContentAttribute {
        case .forceRightToLeft: return .rightToLeft
        case .forceLeftToRight: return .leftToRight
        default: break
        }
        return textView.effectiveUserInterfaceLayoutDirection == .rightToLeft
            ? .rightToLeft : .leftToRight
    }

    /// Applies native presentation alignment after the host styler, so TextKit computes
    /// glyphs, selection hit testing and the editable caret together. Paragraph alignment
    /// is a UIKit rendering attribute: the original AttributedTextConverter serializes
    /// only text/marks, and this path never calls a document action or editing delegate.
    /// Active IME composition is left untouched; empty rows receive typing defaults only.
    static func apply(
        context: PinkhaTextBlockWritingContext?,
        to textView: UITextView
    ) {
        let previous = writingContexts.object(forKey: textView)
        if context == nil || (textView.textStorage.length == 0 && context?.blockId != previous?.context.blockId) {
            PinkhaStage1AcceptanceDiagnostics.resetInsertionEvidence(in: textView)
        }

        let currentAttribute = textView.semanticContentAttribute
        let previousOverride = previous?.semanticOverride
        // A different current value belongs to the host and supersedes the adapter's last write.
        let ownedOverride = previousOverride?.applied == currentAttribute ? previousOverride : nil
        guard let context else {
            writingContexts.removeObject(forKey: textView)
            if let ownedOverride {
                textView.semanticContentAttribute = ownedOverride.original
            }
            return
        }

        let box = PinkhaWritingContextBox(context, textView: textView)
        box.semanticOverride = ownedOverride
        writingContexts.setObject(box, forKey: textView)
        guard textView.markedTextRange == nil else { return }

        let interfaceDirection = effectiveInterfaceDirection(for: textView)
        let targetAttribute: UISemanticContentAttribute = interfaceDirection == .rightToLeft
            ? .forceRightToLeft
            : .forceLeftToRight
        if currentAttribute != targetAttribute {
            let original = ownedOverride?.original ?? currentAttribute
            box.semanticOverride = original == targetAttribute ? nil : (original, targetAttribute)
            textView.semanticContentAttribute = targetAttribute
        }

        let decision = PinkhaWritingDirectionPolicy.resolve(
            PinkhaWritingDirectionInput(
                isEmpty: textView.text.isEmpty,
                interfaceDirection: interfaceDirection,
                detectedTextDirection: detectedDirection(
                    for: textView.text,
                    fallback: interfaceDirection
                ),
                persistedAlignment: context.persistedAlignment,
                alignmentWasExplicit: context.alignmentWasExplicit
            )
        )

        let alignment = decision.alignment.nsTextAlignment
        if !context.alignmentWasExplicit && alignment != .center && alignment != .justified {
            applyDisplayAlignment(alignment, decision: decision, to: textView)
        }

        if PinkhaStage1AcceptanceState.isEnabled, let blockId = context.blockId {
            let role = context.isTitle ? "title" : "body"
            textView.accessibilityIdentifier = "pinkha.stage1.\(role).\(blockId)"
            textView.accessibilityLabel = PinkhaStage1AcceptanceDiagnostics.textViewLabel(
                decision: decision,
                origin: context.origin,
                textView: textView
            )
        }
    }

    static func detectedDirection(
        for text: String,
        fallback: PinkhaLayoutDirection
    ) -> PinkhaLayoutDirection? {
        guard !text.isEmpty else { return nil }
        if PinkhaWritingDirectionPolicy.beginsWithHebrewLetter(text) { return .rightToLeft }
        guard let language = NLLanguageRecognizer.dominantLanguage(for: text)?.rawValue else {
            return fallback
        }
        switch NSParagraphStyle.defaultWritingDirection(forLanguage: language) {
        case .rightToLeft: return .rightToLeft
        case .leftToRight: return .leftToRight
        case .natural: return fallback
        @unknown default: return fallback
        }
    }

    /// UIKit can restore keyboard attributes after focus and selection callbacks.
    /// Normalize only an empty automatic paragraph at the actual attribute write,
    /// preserving all other typing and paragraph attributes without editing storage.
    static func restoringEmptyTypingDirection(
        _ attributes: [NSAttributedString.Key: Any],
        in textView: UITextView
    ) -> [NSAttributedString.Key: Any] {
        guard textView.textStorage.length == 0, textView.markedTextRange == nil,
              let context = writingContexts.object(forKey: textView)?.context,
              !context.alignmentWasExplicit else { return attributes }
        // A just-chosen explicit alignment can precede the document's next render.
        if let blockId = context.blockId,
           PinkhaTextDirectionPersistence.sessionExplicitAlignment(blockId: blockId) != nil {
            return attributes
        }
        let decision = PinkhaWritingDirectionPolicy.resolve(PinkhaWritingDirectionInput(
            isEmpty: true,
            interfaceDirection: effectiveInterfaceDirection(for: textView),
            detectedTextDirection: nil,
            persistedAlignment: context.persistedAlignment,
            alignmentWasExplicit: false
        ))
        let alignment = decision.alignment.nsTextAlignment
        guard alignment != .center && alignment != .justified else { return attributes }
        let direction: NSWritingDirection = decision.baseWritingDirection == .rightToLeft
            ? .rightToLeft : .leftToRight
        let original = attributes[.paragraphStyle] as? NSParagraphStyle
        guard original?.alignment != alignment || original?.baseWritingDirection != direction else {
            return attributes
        }
        let paragraph = original?.mutableCopy() as? NSMutableParagraphStyle ?? NSMutableParagraphStyle()
        paragraph.alignment = alignment
        paragraph.baseWritingDirection = direction
        var restored = attributes
        restored[.paragraphStyle] = paragraph
        return restored
    }

    /// UIKit clears typingAttributes when the selection changes. That native
    /// reset can bypass the subclass setter used for application-originated
    /// attribute writes. Finish the actual selection callback with the current
    /// empty paragraph policy, without replaying focus or changing storage.
    static func restoreAfterNativeSelection(in textView: UITextView) {
        guard textView.isFirstResponder, textView.window != nil,
              textView.textStorage.length == 0, textView.markedTextRange == nil,
              let box = writingContexts.object(forKey: textView),
              !box.isRestoringSelectionDefaults else { return }
        let current = textView.typingAttributes
        let restored = restoringEmptyTypingDirection(current, in: textView)
        let before = current[.paragraphStyle] as? NSParagraphStyle
        let after = restored[.paragraphStyle] as? NSParagraphStyle
        guard let after, before?.isEqual(after) != true else { return }
        box.isRestoringSelectionDefaults = true
        defer { box.isRestoringSelectionDefaults = false }
        textView.typingAttributes = restored
        if PinkhaStage1AcceptanceState.isEnabled {
            let observed = textView.typingAttributes[.paragraphStyle] as? NSParagraphStyle
            print("PINKHA_NATIVE_SELECTION_DIRECTION restored=true storageLength=\(textView.textStorage.length) "
                  + "selectionLocation=\(textView.selectedRange.location) selectionLength=\(textView.selectedRange.length) "
                  + "before=\(before?.baseWritingDirection.rawValue ?? -99) "
                  + "after=\(observed?.baseWritingDirection.rawValue ?? -99)")
        }
    }

    static func prepareForEditing(in textView: UITextView) {
        guard let context = writingContexts.object(forKey: textView)?.context else { return }
        if textView.textStorage.length == 0 {
            apply(context: context, to: textView)
        } else if PinkhaStage1AcceptanceState.isEnabled {
            let decision = PinkhaWritingDirectionPolicy.resolve(
                PinkhaWritingDirectionInput(
                    isEmpty: false,
                    interfaceDirection: effectiveInterfaceDirection(for: textView),
                    detectedTextDirection: detectedDirection(
                        for: textView.text,
                        fallback: effectiveInterfaceDirection(for: textView)
                    ),
                    persistedAlignment: context.persistedAlignment,
                    alignmentWasExplicit: context.alignmentWasExplicit
                )
            )
            textView.accessibilityLabel = PinkhaStage1AcceptanceDiagnostics.textViewLabel(
                decision: decision,
                origin: context.origin,
                textView: textView
            )
        }
    }

    /// Configuration can occur off-window, before the native row inherits app direction.
    /// Reapply the cached presentation context at attachment, before original focus runs.
    static func refreshAfterAttachment(in textView: UITextView) {
        guard let context = writingContexts.object(forKey: textView)?.context else { return }
        apply(context: context, to: textView)
    }

    /// Aligns a replaced title as `refreshAfterAttachment` does. The new letters also take over the
    /// old title's left-to-right paragraph, which draws the caret of a Hebrew title before its first
    /// word, so the paragraph goes back to following its own text, as it does when displayed again.
    static func placeReplacedTitle(in textView: UITextView) {
        refreshAfterAttachment(in: textView)
        guard let context = writingContexts.object(forKey: textView)?.context, !context.alignmentWasExplicit,
              textView.textStorage.length > 0, textView.markedTextRange == nil else { return }
        func followingText(_ value: Any?) -> NSParagraphStyle? {
            guard let style = value as? NSParagraphStyle, style.baseWritingDirection != .natural,
                  let changed = style.mutableCopy() as? NSMutableParagraphStyle else { return nil }
            changed.baseWritingDirection = .natural
            return changed
        }
        var typing = textView.typingAttributes
        let storage = textView.textStorage
        storage.beginEditing()
        storage.enumerateAttribute(.paragraphStyle, in: NSRange(location: 0, length: storage.length)) { value, range, _ in
            if let style = followingText(value) { storage.addAttribute(.paragraphStyle, value: style, range: range) }
        }
        storage.endEditing()
        if let style = followingText(typing[.paragraphStyle]) {
            typing[.paragraphStyle] = style
            textView.typingAttributes = typing
        }
    }

    static func isTitle(_ textView: UITextView) -> Bool {
        writingContexts.object(forKey: textView)?.context.isTitle == true
    }

    /// Read-only evidence, deferred until UIKit has finished focus/selection restoration.
    /// This never applies styles, changes selection or participates in editing delegates.
    static func recordEditingDiagnostics(in textView: UITextView) {
        guard PinkhaStage1AcceptanceState.isEnabled,
              let context = writingContexts.object(forKey: textView)?.context else { return }
        let direction = effectiveInterfaceDirection(for: textView)
        let decision = PinkhaWritingDirectionPolicy.resolve(PinkhaWritingDirectionInput(
            isEmpty: textView.text.isEmpty,
            interfaceDirection: direction,
            detectedTextDirection: detectedDirection(for: textView.text, fallback: direction),
            persistedAlignment: context.persistedAlignment,
            alignmentWasExplicit: context.alignmentWasExplicit
        ))
        textView.accessibilityLabel = PinkhaStage1AcceptanceDiagnostics.textViewLabel(
            decision: decision, origin: context.origin, textView: textView
        )
    }

    static func marker(from fields: BlockFields) -> PinkhaTextDirectionMarker? {
        guard let value = fields[PinkhaSchemaRoles.blockTextDirectionField],
              case let .stringValue(storedValue) = value.kind else {
            return nil
        }
        return PinkhaTextDirectionMarker(storedValue: storedValue)
    }

    static func visualAlignment(for textView: UITextView) -> NSTextAlignment {
        textView.textAlignment
    }

    private static func applyDisplayAlignment(
        _ alignment: NSTextAlignment,
        decision: PinkhaWritingDirectionDecision,
        to textView: UITextView
    ) {
        // Use the same native property as TextBlockTextViewStyler. Repositioning only a
        // layout-manager cache leaves UITextView's actual input geometry on the old side.
        // This setter changes presentation paragraph attributes, never stored alignment.
        if textView.textAlignment != alignment {
            textView.textAlignment = alignment
        }

        if textView.textStorage.length == 0 {
            var typingAttributes = textView.typingAttributes
            let paragraphStyle = (
                typingAttributes[.paragraphStyle] as? NSParagraphStyle
            )?.mutableCopy() as? NSMutableParagraphStyle ?? NSMutableParagraphStyle()
            paragraphStyle.alignment = alignment
            paragraphStyle.baseWritingDirection = decision.baseWritingDirection == .rightToLeft
                ? .rightToLeft
                : .leftToRight
            typingAttributes[.paragraphStyle] = paragraphStyle
            textView.typingAttributes = typingAttributes
        }

        // TextViewWithPlaceholder owns a direct UILabel child; it is not document storage.
        textView.subviews.compactMap { $0 as? UILabel }.forEach {
            $0.textAlignment = alignment
        }
    }
}

private final class PinkhaWritingContextBox {
    let context: PinkhaTextBlockWritingContext
    var semanticOverride: (original: UISemanticContentAttribute, applied: UISemanticContentAttribute)?
    var isRestoringSelectionDefaults = false
    private var diagnosticObservers = [NSObjectProtocol]()

    @MainActor
    init(_ context: PinkhaTextBlockWritingContext, textView: UITextView) {
        self.context = context
        guard PinkhaStage1AcceptanceState.isEnabled else { return }
        for name in [UITextView.textDidBeginEditingNotification, UITextView.textDidChangeNotification, UITextView.textDidEndEditingNotification] {
            diagnosticObservers.append(NotificationCenter.default.addObserver(
                forName: name, object: textView, queue: .main
            ) { [weak textView] _ in
                DispatchQueue.main.async { [weak textView] in
                    guard let textView else { return }
                    PinkhaTextDirectionUIKitAdapter.recordEditingDiagnostics(in: textView)
                }
            })
        }
    }

    deinit {
        for observer in diagnosticObservers { NotificationCenter.default.removeObserver(observer) }
    }
}

private extension LayoutAlignment {
    var pinkhaAlignment: PinkhaParagraphAlignment {
        switch self {
        case .left: .left
        case .center: .center
        case .right: .right
        case .justify: .justified
        case .UNRECOGNIZED: .left
        }
    }
}

private extension PinkhaParagraphAlignment {
    var nsTextAlignment: NSTextAlignment {
        switch self {
        case .left: .left
        case .center: .center
        case .right: .right
        case .justified: .justified
        case .natural: .natural
        }
    }
}

private extension UIUserInterfaceLayoutDirection {
    var pinkhaDirection: PinkhaLayoutDirection {
        self == .rightToLeft ? .rightToLeft : .leftToRight
    }
}
