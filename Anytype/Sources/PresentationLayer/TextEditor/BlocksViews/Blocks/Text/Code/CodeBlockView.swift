import Combine
import UIKit
@preconcurrency import Highlightr
import Services

final class CodeBlockView: UIView, BlockContentView {
    private var actionHandler: CodeBlockContentConfiguration.Actions?
    private var preparedLiteralText: CodeBlockContentConfiguration.PreparedLiteralText?
    private var lastAcceptedLiteral = ""
    private var lastAcceptedSelection = NSRange(location: 0, length: 0)
    private var applyingConfiguration = false
    private var configurationRejected = false

    override init(frame: CGRect) {
        super.init(frame: frame)
        setupViews()
        registerForTraitChanges()
    }

    required init?(coder: NSCoder) {
        super.init(coder: coder)
        setupViews()
        registerForTraitChanges()
    }

    private func registerForTraitChanges() {
        registerForTraitChanges([UITraitUserInterfaceStyle.self]) { (self: Self, previousTraitCollection: UITraitCollection) in
            self.textStorage.highlightr.setTheme(to: self.traitCollection.userInterfaceStyle.themeName)
        }
    }

    func update(with configuration: CodeBlockContentConfiguration) {
        if let prepared = configuration.preparedLiteralText {
            do { try prepared.validateLiteral(configuration.anytypeText.attrString.string) }
            catch {
                // Programmatic replacement obeys the same bound before any
                // assignment. Preserve the existing visible draft and caret.
                configurationRejected = true
                textView.isUserInteractionEnabled = false
                codeSelectButton.isUserInteractionEnabled = false
                prepared.reportError(error)
                return
            }
        }
        let samePreparedBlock = preparedLiteralText?.blockID.utf8.elementsEqual(
            configuration.preparedLiteralText?.blockID.utf8 ?? "".utf8) == true
        let preserveDraft = samePreparedBlock && configuration.preparedLiteralText.map {
            $0.hasPendingInput() || textView.markedTextRange != nil
        } == true
        preparedLiteralText = configuration.preparedLiteralText
        configurationRejected = false
        actionHandler = configuration.actions
        applyNewConfiguration(configuration: configuration, preserveDraft: preserveDraft,
                              preserveSelection: samePreparedBlock)
    }

    func update(with state: UICellConfigurationState) {
        textView.isOpenedForPreview = state.isLocked
        codeSelectButton.isUserInteractionEnabled = !state.isLocked &&
            preparedLiteralText == nil && !configurationRejected
        textView.isUserInteractionEnabled = state.isEditing && !configurationRejected
    }

    // MARK: - Setup view

    private func setupViews() {
        addSubview(contentView) {
            $0.pinToSuperview()
        }
        
        contentView.layoutUsing.stack {
            $0.hStack(
                $0.hGap(fixed: 20),
                $0.vStack(
                    $0.vGap(fixed: 13),
                    $0.hStack(codeSelectButton, $0.hGap()),
                    $0.vGap(fixed: 15),
                    textView,
                    $0.vGap(fixed: 14)
                ),
                $0.hGap(fixed: 20)
            )
        }
    }

    private func applyNewConfiguration(configuration: CodeBlockContentConfiguration,
                                       preserveDraft: Bool, preserveSelection: Bool) {
        codeSelectButton.setText(configuration.codeLanguage.title)
        codeSelectButton.isUserInteractionEnabled = preparedLiteralText == nil
        textStorage.language = configuration.codeLanguage.higlighterCode
        textStorage.highlightr.setTheme(to: traitCollection.userInterfaceStyle.themeName)

        if preparedLiteralText != nil {
            if !preserveDraft {
                let literal = configuration.anytypeText.attrString.string
                if !(textView.text ?? "").utf8.elementsEqual(literal.utf8) {
                    let selection = textView.selectedRange
                    applyingConfiguration = true
                    let highlighted = textStorage.highlightr.highlight(literal,
                        as: configuration.codeLanguage.higlighterCode)
                    textStorage.setAttributedString(highlighted ??
                        NSAttributedString(string: literal, attributes: [.font: UIFont.code]))
                    if preserveSelection { restoreSelection(selection) }
                    applyingConfiguration = false
                }
                lastAcceptedLiteral = literal
                lastAcceptedSelection = textView.selectedRange
            }
        } else {
            // Keep the ordinary original editor's highlighting route unchanged.
            textStorage.highlightr.highlight(configuration.anytypeText.attrString.string,
                as: configuration.codeLanguage.higlighterCode).flatMap {
                textStorage.setAttributedString($0)
            }
        }
        
        let backgroundColor = configuration.backgroundColor.map {
            UIColor.VeryLight.uiColor(from: $0)
        } ?? UIColor.VeryLight.grey
        contentView.backgroundColor = backgroundColor
        textView.backgroundColor = backgroundColor
    }

    private func restoreSelection(_ selection: NSRange) {
        let length = (textView.text ?? "").utf16.count
        let location = min(selection.location, length)
        textView.selectedRange = NSRange(location: location,
            length: min(selection.length, length - location))
    }

    private func restoreLastAcceptedLiteral() {
        applyingConfiguration = true
        textStorage.setAttributedString(NSAttributedString(string: lastAcceptedLiteral,
            attributes: [.font: UIFont.code]))
        restoreSelection(lastAcceptedSelection)
        applyingConfiguration = false
    }
    
    // MARK: - Views
    private let contentView = UIView()
    
    private let textStorage: CodeAttributedString = {
        let textStorage = CodeAttributedString(highlightr: Highlightr.shared) // use shared Highlightr for perfomance
        textStorage.highlightr.theme.boldCodeFont = .code
        
        return textStorage
    }()

    private lazy var textView: LockableTextView = {
        let layoutManager = NSLayoutManager()
        textStorage.addLayoutManager(layoutManager)

        let textContainer = NSTextContainer()
        layoutManager.addTextContainer(textContainer)

        let textView = LockableTextView(frame: .zero, textContainer: textContainer)
        textView.isScrollEnabled = false
        textView.autocorrectionType = .no
        textView.autocapitalizationType = .none
        textView.delegate = self

        return textView
    }()

    private lazy var codeSelectButton: ButtonWithImage = {
        let button = ButtonWithImage()
        button.label.font = .uxBodyRegular
        button.label.textColor = .darkGray
        let image = UIImage(asset: .TextEditor.turnIntoArrow)
        button.setImage(image)
        button.setContentCompressionResistancePriority(.required, for: .vertical)
        
        button.addAction(
            UIAction { [weak self] _ in
                self?.actionHandler?.showCodeSelection()
            },
            for: .touchUpInside
        )

        return button
    }()
}

private class LockableTextView: UITextView {
    var isOpenedForPreview = false

    override var canBecomeFirstResponder: Bool {
        isOpenedForPreview
            ? false
            : super.canBecomeFirstResponder
    }
}

extension CodeBlockView: UITextViewDelegate {
    func textView(_ textView: UITextView, shouldChangeTextIn range: NSRange,
                  replacementText text: String) -> Bool {
        guard let prepared = preparedLiteralText else { return true }
        let current = textView.text ?? ""
        guard !configurationRejected, range.location != NSNotFound,
              range.location <= current.utf16.count,
              range.length <= current.utf16.count - range.location,
              Range(range, in: current) != nil else { return false }
        do {
            // A replacement larger than the whole admitted body can be
            // rejected before allocating a second combined copy.
            try prepared.validateLiteral(text)
            let candidate = (current as NSString).replacingCharacters(in: range, with: text)
            try prepared.validateUserInput(candidate)
            return true
        } catch {
            prepared.reportError(error)
            return false
        }
    }

    func textViewShouldBeginEditing(_ textView: UITextView) -> Bool {
        actionHandler?.becomeFirstResponder()
        return true
    }

    func textViewDidChange(_ textView: UITextView) {
        guard !applyingConfiguration else { return }
        if let prepared = preparedLiteralText {
            let literal = textView.text ?? ""
            do {
                try prepared.validateLiteral(literal)
                try prepared.acceptInput(literal, textView.markedTextRange != nil)
                lastAcceptedLiteral = literal
                lastAcceptedSelection = textView.selectedRange
            } catch {
                // Defensive handling for an external/programmatic delegate
                // call that did not pass shouldChange. No invalid value is
                // submitted or substituted for the retained valid draft.
                restoreLastAcceptedLiteral()
                prepared.reportError(error)
            }
        } else {
            actionHandler?.textDidChange(textView)
        }
 
        if textView.isLayoutNeeded {
            actionHandler?.textBlockSetNeedsLayout()
        }
    }

    func textViewDidChangeSelection(_ textView: UITextView) {
        guard preparedLiteralText != nil, !applyingConfiguration,
              (textView.text ?? "").utf8.elementsEqual(lastAcceptedLiteral.utf8) else { return }
        lastAcceptedSelection = textView.selectedRange
    }

    func textViewDidEndEditing(_ textView: UITextView) {
        guard let prepared = preparedLiteralText, prepared.hasPendingInput(),
              textView.markedTextRange == nil else { return }
        textViewDidChange(textView)
    }
}

private extension UIUserInterfaceStyle {
    var themeName: String {
        switch self {
        case .dark:
            return "gruvbox-dark"
        default:
            return "github-gist"
        }
    }
}

private extension Highlightr {
    static let shared = Highlightr()!
}

