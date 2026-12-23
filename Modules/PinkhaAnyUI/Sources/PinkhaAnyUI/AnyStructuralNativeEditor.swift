#if canImport(UIKit)
import Foundation
import UIKit
import DesignKit
import Assets
import PinkhaAnyEngine
import PinkhaAnyHost

/// A child of the existing mounted document controller. The parent retains the
/// original scene/account/lifetime ownership; this view never adopts _ver.
@MainActor
final class AnyStructuralNativeEditorController: UIViewController, UITableViewDataSource, UITableViewDelegate, UITextViewDelegate {
    let model: AnyStructuralEditorPresentation
    private let table = UITableView(frame: .zero, style: .plain)
    private let status = UILabel()
    private let actions = UIStackView()
    private var rows: [AnyStructuralBlock] = []
    private var rendering = false
    private weak var activeInput: AnyNativeTextView?
    private lazy var focus = AnyNativeFocusCoordinator(validate: { [weak self] intent in
        guard let self, model.id == intent.ownerID, model.canType,
              let block = model.read?.block(intent.blockID), block.supportsPlainKeyboard else { return false }
        return intent.nativeVersion == focusVersion(block) &&
            model.source(block).utf8.elementsEqual(intent.source.utf8)
    }, resolve: { [weak self] intent in
        guard let self, !rendering, focusPresentationIsVisible,
              let index = rows.firstIndex(where: { $0.id == intent.blockID }) else { return nil }
        let path = IndexPath(row: index, section: 0)
        table.scrollToRow(at: path, at: .middle, animated: false)
        table.layoutIfNeeded()
        guard let cell = table.cellForRow(at: path) as? AnyStructuralBlockCell,
              cell.input.blockID == intent.blockID, !cell.input.isComposingMarkedText else { return nil }
        return cell.input
    })
    private var saveButton: UIButton!
    private var activateButton: UIButton!
    private var checkButton: UIButton!
    private var resumeButton: UIButton!
    private var reviewButton: UIButton!
    private var undoButton: UIButton!
    private var redoButton: UIButton!

    init(model: AnyStructuralEditorPresentation) { self.model = model; super.init(nibName: nil, bundle: nil) }
    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) is unavailable") }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .Background.primary
        status.font = UIFontMetrics(forTextStyle: .caption1).scaledFont(for: AnytypeFont.caption1Regular.uiKitFont)
        status.textColor = .Text.secondary
        status.adjustsFontForContentSizeCategory = true; status.numberOfLines = 0
        status.accessibilityIdentifier = "any-structural-status"
        table.dataSource = self; table.delegate = self; table.separatorStyle = .none
        table.keyboardDismissMode = .interactive; table.rowHeight = UITableView.automaticDimension
        table.estimatedRowHeight = 72
        table.register(AnyStructuralBlockCell.self, forCellReuseIdentifier: "structural")
        table.accessibilityIdentifier = "any-structural-editor"
        actions.axis = .horizontal; actions.alignment = .center; actions.spacing = 12
        saveButton = button(AnyNativeDocumentCopy.text("Save"), identifier: "save") { [weak self] in self?.saveActive() }
        activateButton = button(AnyNativeDocumentCopy.text("Enable editing"), identifier: "activate") { [weak model] in model?.activate() }
        checkButton = button(AnyHostCopy.text("Check status"), identifier: "check") { [weak model] in model?.reconcile() }
        resumeButton = button(AnyHostCopy.text("Resume action"), identifier: "resume") { [weak model] in model?.resume() }
        reviewButton = button(AnyHostCopy.text("Continue with local text"), identifier: "review") { [weak model] in model?.approveRecoveredDrafts() }
        undoButton = button(AnyHostCopy.text("Undo"), identifier: "undo") { [weak model] in model?.undo(redo: false) }
        redoButton = button(AnyHostCopy.text("Redo"), identifier: "redo") { [weak model] in model?.undo(redo: true) }
        let copy = button(AnyNativeDocumentCopy.text("Copy local text"), identifier: "copy") { [weak model] in
            UIPasteboard.general.string = model?.copyRetainedText()
        }
        let buttons: [UIButton] = [activateButton, saveButton, checkButton, resumeButton, reviewButton, undoButton, redoButton, copy]
        buttons.forEach { actions.addArrangedSubview($0) }
        let bar = UIScrollView(); bar.showsHorizontalScrollIndicator = false
        actions.translatesAutoresizingMaskIntoConstraints = false; bar.addSubview(actions)
        NSLayoutConstraint.activate([
            actions.leadingAnchor.constraint(equalTo: bar.contentLayoutGuide.leadingAnchor, constant: 12),
            actions.trailingAnchor.constraint(equalTo: bar.contentLayoutGuide.trailingAnchor, constant: -12),
            actions.topAnchor.constraint(equalTo: bar.contentLayoutGuide.topAnchor),
            actions.bottomAnchor.constraint(equalTo: bar.contentLayoutGuide.bottomAnchor),
            actions.heightAnchor.constraint(equalTo: bar.frameLayoutGuide.heightAnchor)
        ])
        let stack = UIStackView(arrangedSubviews: [status, bar, table])
        stack.axis = .vertical; stack.spacing = 6; stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            stack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            stack.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            bar.heightAnchor.constraint(equalToConstant: 44)
        ])
        model.captureComposition = { [weak self] in self?.captureComposition() }
        model.onFocus = { [weak self] id, range in
            self?.requestFocus(id, selection: range); self?.render()
        }
        render()
    }

    private func button(_ title: String, identifier: String, action: @escaping @MainActor () -> Void) -> UIButton {
        let value = UIButton(type: .system); value.setTitle(title, for: .normal)
        value.titleLabel?.font = AnytypeFont.uxBodyRegular.uiKitFont
        value.tintColor = .Text.primary
        value.accessibilityIdentifier = "any-structural-" + identifier
        value.addAction(UIAction { _ in action() }, for: .touchUpInside)
        return value
    }

    func render() {
        guard isViewLoaded, !rendering else { return }
        status.text = model.status + (model.message.map { "\n" + $0 } ?? "")
        saveButton.isEnabled = model.canType && activeInput?.blockID != nil
        activateButton.isHidden = model.read != nil || model.hasPending
        activateButton.isEnabled = model.active && !model.busy && !model.isComposing && !model.hasPending
        checkButton.isHidden = !model.hasPending
        checkButton.isEnabled = model.active && !model.busy && !model.isComposing
        resumeButton.isHidden = !model.hasPending
        resumeButton.isEnabled = checkButton.isEnabled
        reviewButton.isHidden = !model.requiresDraftReview || model.hasPending
        reviewButton.isEnabled = model.active && !model.busy && !model.isComposing
        undoButton.isEnabled = model.canUndo; redoButton.isEnabled = model.canRedo
        // Marked text is always captured before any cell is recycled/replaced.
        guard !model.isComposing else { return }
        rendering = true
        defer { rendering = false }
        let next = model.read?.blocks ?? []
        let changedIDs = rows.map(\.id) != next.map(\.id)
        rows = next
        if changedIDs { table.reloadData() }
        else {
            for cell in table.visibleCells {
                guard let cell = cell as? AnyStructuralBlockCell, let id = cell.input.blockID,
                      let block = rows.first(where: { $0.id == id }) else { continue }
                configure(cell, block: block)
            }
            table.beginUpdates(); table.endUpdates()
        }
        table.layoutIfNeeded()
        focus.readinessChangedAfterUIUpdate(.layout)
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        focus.readinessChangedAfterUIUpdate(.layout)
    }

    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        focus.cancel()
    }

    private var focusPresentationIsVisible: Bool {
        guard isViewLoaded, view.window?.windowScene?.activationState == .foregroundActive,
              !isMovingFromParent, !isBeingDismissed else { return false }
        var current: UIViewController? = self
        while let controller = current {
            if controller.presentedViewController != nil { return false }
            current = controller.parent
        }
        return true
    }

    private func focusVersion(_ block: AnyStructuralBlock) -> AnyJSON {
        .object(["epoch": .string(model.read?.epochCID ?? ""),
                 "projection": .string(model.read?.projectionSHA256 ?? ""),
                 "writer": .string(block.stateWriter), "content": .string(block.contentSHA256)])
    }

    private func requestFocus(_ id: String, selection: NSRange) {
        guard model.active, let block = model.read?.block(id), block.supportsPlainKeyboard else {
            focus.cancel(); return
        }
        focus.request(.init(blockID: id, ownerID: model.id, nativeVersion: focusVersion(block),
                            source: model.source(block), selection: selection), attemptImmediately: false)
        focus.readinessChangedAfterUIUpdate(.layout)
    }

    func captureComposition() { focus.cancel(); activeInput?.captureCompositionForRecovery() }
    func isBlockVisible(_ id: String) -> Bool {
        guard let index = rows.firstIndex(where: { $0.id == id }) else { return false }
        return table.indexPathsForVisibleRows?.contains(IndexPath(row: index, section: 0)) == true
    }
    func reveal(_ id: String, selection: NSRange?) {
        guard let index = rows.firstIndex(where: { $0.id == id }) else { return }
        if let selection { requestFocus(id, selection: selection) }
        else { table.scrollToRow(at: IndexPath(row: index, section: 0), at: .middle, animated: false) }
    }

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { rows.count }
    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        guard let cell = tableView.dequeueReusableCell(withIdentifier: "structural", for: indexPath) as? AnyStructuralBlockCell else {
            return UITableViewCell()
        }
        configure(cell, block: rows[indexPath.row]); return cell
    }

    private func configure(_ cell: AnyStructuralBlockCell, block: AnyStructuralBlock) {
        let input = cell.input
        guard !input.isComposingMarkedText else { return }
        input.blockID = block.id; input.delegate = self
        input.onAttachmentReadiness = { [weak self] in self?.focus.readinessChangedAfterUIUpdate(.attachment) }
        input.accessibilityIdentifier = "any-structural-block-" + block.id
        input.isEditable = block.supportsPlainKeyboard && model.canType
        input.isSelectable = true
        let text = model.source(block)
        if input.text?.utf8.elementsEqual(text.utf8) != true {
            input.text = text
            if let range = model.selection(block.id),
               (try? AnyInlineMarkdown(literal: text).sourceRange(for: range)) != nil { input.selectedRange = range }
        }
        let face: (font: AnytypeFont, metrics: UIFont.TextStyle) = switch block.type {
        case "code": (.codeBlock, .body)
        case "heading": (.heading, .title2)
        default: (.bodyRegular, .body)
        }
        input.font = UIFontMetrics(forTextStyle: face.metrics).scaledFont(for: face.font.uiKitFont)
        input.textColor = .Text.primary
        input.textAlignment = .natural
        cell.note.isHidden = block.supportsPlainKeyboard
        cell.note.text = AnyHostCopy.text("Read-only")
        input.onPlainReturn = { [weak self, weak input] in
            guard let self, let input, let id = input.blockID, model.read?.block(id)?.type != "code" else { return false }
            boundary(input, action: .returnKey); return true
        }
        input.onPlainBackspace = { [weak self, weak input] in
            guard let self, let input else { return false }
            boundary(input, action: .backspace); return true
        }
        input.onMarkedBegin = { [weak model] input in
            input.blockID.map { model?.beginComposition(blockID: $0) == true } ?? false
        }
        input.onMarkedProposal = { [weak model] input, text, selection in
            guard let model, let id = input.blockID else { return false }
            do {
                try model.change(blockID: id, text: text, selection: selection, composition: true)
                return true
            } catch { model.report(error); return false }
        }
        input.onMarkedChanged = { [weak model] input in
            guard let model, let id = input.blockID else { return }
            do { try model.change(blockID: id, text: input.text ?? "", selection: input.selectedRange, composition: true) }
            catch { model.report(error) }
        }
        input.onMarkedEnd = { [weak model] _, _ in model?.endComposition() }
    }

    private func boundary(_ input: AnyNativeTextView, action: AnyStructuralKeyboardAction, selection: NSRange? = nil) {
        focus.userInteraction()
        guard model.canType, !input.isComposingMarkedText, input.markedTextRange == nil, let id = input.blockID else { return }
        do {
            let capturedSelection = selection ?? input.selectedRange
            try model.change(blockID: id, text: input.text ?? "", selection: capturedSelection)
            model.submit(blockID: id, action: action, selection: capturedSelection)
        } catch { model.report(error) }
    }
    private func saveActive() { if let activeInput { boundary(activeInput, action: .edit) } }

    func textViewDidBeginEditing(_ textView: UITextView) {
        focus.userInteraction()
        activeInput = textView as? AnyNativeTextView; render()
    }
    func textViewDidChangeSelection(_ textView: UITextView) {
        guard !rendering, !model.isComposing else { return }
        focus.userInteraction()
    }
    func textViewDidEndEditing(_ textView: UITextView) {
        if activeInput === textView { activeInput = nil }
        render()
    }
    func textView(_ textView: UITextView, shouldChangeTextIn range: NSRange, replacementText text: String) -> Bool {
        focus.userInteraction()
        guard let input = textView as? AnyNativeTextView, let id = input.blockID else { return false }
        if input.isComposingMarkedText { return true } // The original marked proposal callback owns validation.
        guard model.canType else { return false }
        if text == "\n", model.read?.block(id)?.type != "code" {
            boundary(input, action: .returnKey, selection: range); return false
        }
        do {
            let original = input.text ?? ""
            _ = try AnyInlineMarkdown(literal: original).sourceRange(for: range)
            let next = (original as NSString).replacingCharacters(in: range, with: text)
            // Retain the proposed bytes before UIKit accepts them. Suppress
            // rendering during this delegate callback; didChange publishes it.
            try model.change(blockID: id, text: next,
                selection: NSRange(location: range.location + text.utf16.count, length: 0), notify: false)
            return true
        } catch { model.report(error); return false }
    }
    func textViewDidChange(_ textView: UITextView) {
        guard !rendering, let input = textView as? AnyNativeTextView,
              !input.isComposingMarkedText, let id = input.blockID else { return }
        do { try model.change(blockID: id, text: input.text ?? "", selection: input.selectedRange) }
        catch { model.report(error) }
        table.beginUpdates(); table.endUpdates()
    }
}

@MainActor
private final class AnyStructuralBlockCell: UITableViewCell {
    let input = AnyNativeTextView()
    let note = UILabel()
    override init(style: UITableViewCell.CellStyle, reuseIdentifier: String?) {
        super.init(style: style, reuseIdentifier: reuseIdentifier)
        selectionStyle = .none; input.isScrollEnabled = false; input.backgroundColor = .clear
        input.adjustsFontForContentSizeCategory = true; input.textContainerInset = .init(top: 8, left: 0, bottom: 8, right: 0)
        note.font = UIFontMetrics(forTextStyle: .caption1).scaledFont(for: AnytypeFont.caption1Regular.uiKitFont); note.numberOfLines = 0; note.textColor = .Text.secondary
        let stack = UIStackView(arrangedSubviews: [input, note]); stack.axis = .vertical
        stack.translatesAutoresizingMaskIntoConstraints = false; contentView.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 12),
            stack.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -12),
            stack.topAnchor.constraint(equalTo: contentView.topAnchor, constant: 4),
            stack.bottomAnchor.constraint(equalTo: contentView.bottomAnchor, constant: -4)
        ])
    }
    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) is unavailable") }
    override func prepareForReuse() {
        super.prepareForReuse()
        input.captureCompositionForRecovery(); input.editHistory.removeAllActions()
        input.blockID = nil; input.delegate = nil
        input.onAttachmentReadiness = nil
        input.onPlainReturn = nil; input.onPlainBackspace = nil
        input.onMarkedBegin = nil; input.onMarkedProposal = nil; input.onMarkedChanged = nil; input.onMarkedEnd = nil
    }
}
#endif
