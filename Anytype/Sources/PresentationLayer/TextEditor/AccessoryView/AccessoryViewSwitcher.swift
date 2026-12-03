import UIKit
import Services
import Combine


@MainActor
protocol AccessoryViewSwitcherProtocol {
    func update(with configuration: TextViewAccessoryConfiguration?)
    func clearAccessory()


    func showDefaultView()
    func showSlashMenuView()
    func showMentionsView()
}


final class AccessoryViewSwitcher: AccessoryViewSwitcherProtocol {

    private(set) var configuration: TextViewAccessoryConfiguration?
    private(set) var activeView = AccessoryViewType.none
    
    private var typePickerDismissedByUser = false
    private let document: any BaseDocumentProtocol
    private let hostInteraction: EditorHostInteraction?
    
    private let cursorModeAccessoryView: CursorModeAccessoryView
    private let mentionsView: MentionView
    private let slashMenuView: SlashMenuView
    private let changeTypeView: ChangeTypeAccessoryView
    private let markupAccessoryView: MarkupAccessoryView
    
    init(
        document: some BaseDocumentProtocol,
        mentionsView: MentionView,
        slashMenuView: SlashMenuView,
        cursorModeAccessoryView: CursorModeAccessoryView,
        markupAccessoryView: MarkupAccessoryView,
        changeTypeView: ChangeTypeAccessoryView,
        hostInteraction: EditorHostInteraction? = nil
    ) {
        self.document = document
        self.hostInteraction = hostInteraction
        self.slashMenuView = slashMenuView
        self.cursorModeAccessoryView = cursorModeAccessoryView
        self.markupAccessoryView = markupAccessoryView
        self.changeTypeView = changeTypeView
        self.mentionsView = mentionsView
        
        setupDismissHandlers()
    }

    // MARK: - Public methods

    func update(with configuration: TextViewAccessoryConfiguration?) {
        self.configuration = configuration
    }
    
    func showMentionsView() {
        guard hostInteraction?.permits(.mention) ?? true else { return }
        showAccessoryView(.mention(mentionsView))
    }
    
    func showSlashMenuView() {
        guard hostInteraction?.permits(.insertBlock) ?? true else { return }
        showAccessoryView(.slashMenu(slashMenuView))
    }

    func showMarkupView() {
        guard hostInteraction?.permits(.richTextFormatting) ?? true else { showDefaultView(); return }
        showAccessoryView(.markup(markupAccessoryView))
    }

    func showDefaultView() {
        let isSelectType = document.details?.isSelectType ?? false
        let canSelectType = document.permissions.canChangeType
        
        if isSelectType && canSelectType && !typePickerDismissedByUser
            && (hostInteraction?.permits(.changeObjectType) ?? true) {
            showAccessoryView(.changeType(changeTypeView), animation: activeView.animation)
        } else {
            showAccessoryView(.default(cursorModeAccessoryView), animation: activeView.animation)
            cursorModeAccessoryView.isHidden = false
        }
    }

    func clearAccessory() {
        cursorModeAccessoryView.isHidden = true
    }

    /// Attaches the accessory the upcoming session will show, without reloading input views.
    /// Called before the text view becomes first responder, so the keyboard presents with the
    /// bar already in place; the later show call early-returns on the same instance.
    func preattachAccessoryView(to configuration: TextViewAccessoryConfiguration) {
        guard hostInteraction?.showsKeyboardAccessory ?? true else {
            configuration.textView.inputAccessoryView = nil
            return
        }
        let view: UIView
        if configuration.textView.selectedRange.length != .zero
            && (hostInteraction?.permits(.richTextFormatting) ?? true) {
            view = markupAccessoryView
        } else {
            let isSelectType = document.details?.isSelectType ?? false
            let canSelectType = document.permissions.canChangeType
            let showTypePicker = isSelectType && canSelectType && !typePickerDismissedByUser
                && (hostInteraction?.permits(.changeObjectType) ?? true)
            view = showTypePicker ? changeTypeView : cursorModeAccessoryView
        }
        view.transform = .identity
        configuration.textView.inputAccessoryView = view
    }

    // MARK: - Private methods
    private func showAccessoryView(_ view: AccessoryViewType, animation: Bool = false) {
        guard let textView = configuration?.textView else { return }
        guard hostInteraction?.showsKeyboardAccessory ?? true else {
            activeView = .none
            if textView.inputAccessoryView != nil {
                textView.inputAccessoryView = nil
                DispatchQueue.main.async { [weak textView] in textView?.reloadInputViews() }
            }
            return
        }
        
        activeView = view
        
        changeAccessoryView(view.view, animation: animation)
        
        if let view = view.view as? DismissableInputAccessoryView {
            view.didShow(from: textView)
        }
    }
    
    private func changeAccessoryView(_ accessoryView: UIView?, animation: Bool = false) {
        guard let accessoryView = accessoryView,
              let textView = configuration?.textView,
              textView.inputAccessoryView != accessoryView else {
            return
        }
        
        textView.inputAccessoryView = accessoryView

        let reloadInputViews = {
            accessoryView.transform = .identity
            textView.reloadInputViews()
            textView.window?.layoutIfNeeded()
        }
        accessoryView.transform = CGAffineTransform(translationX: 0, y: accessoryView.bounds.size.height)

        // Defer: this can be reached from a UITextView delegate during cell dequeue; flushing layout there crashes on iOS 26.
        DispatchQueue.main.async {
            if animation {
                UIView.animate(withDuration: CATransaction.animationDuration()) {
                    reloadInputViews()
                }
            } else {
                reloadInputViews()
            }
        }
    }
    
    private func setupDismissHandlers() {
        let dismiss = { [weak self] in
            guard let self = self else { return }
            self.showDefaultView()
        }

        changeTypeView.viewModel.onDoneButtonTap = { [weak self] in
            self?.typePickerDismissedByUser = true
            self?.showDefaultView()
        }

        mentionsView.dismissHandler = dismiss
        slashMenuView.dismissHandler = dismiss
    }
}
