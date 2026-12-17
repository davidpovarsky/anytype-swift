#if canImport(SwiftUI)
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

/// This surface owns derived structural content directly. It never creates an
/// AnyEditorBlock, invents _ver, or calls the ordinary PATCH document store.
@MainActor
public final class AnyStructuralEditorPresentation {
    public let id = UUID()
    public private(set) var read: AnyStructuralRead?
    public private(set) var state: AnyStructuralOperationState = .absent
    public private(set) var message: String?
    public private(set) var busy = false
    public private(set) var isComposing = false
    public private(set) var active = true
    public private(set) var requiresDraftReview = false
    public var onChange: (() -> Void)?
    public var captureComposition: (() -> Void)?
    public var onFocus: ((String, NSRange) -> Void)?
    private let native: AnyStructuralDocumentStore
    private let retainDrafts: (AnyJSON) throws -> Void
    private let validateDrafts: (AnyJSON) throws -> Void
    private var task: Task<Void, Never>?
    private var revision: UInt64 = 0
    private var drafts: [String: String] = [:]
    private var selections: [String: NSRange] = [:]
    private var bases: [String: String] = [:]
    private var lastChangeID: String?
    private var lastChangeWasUndo = false

    init(native: AnyStructuralDocumentStore, recovered: AnyJSON?,
         validateDrafts: @escaping (AnyJSON) throws -> Void,
         retainDrafts: @escaping (AnyJSON) throws -> Void) {
        self.native = native; self.retainDrafts = retainDrafts; self.validateDrafts = validateDrafts
        if let rows = recovered?["drafts"]?.array {
            for row in rows {
                guard let id = row["id"]?.string, let text = row["text"]?.string,
                      let sha = row["contentSHA256"]?.string,
                      let location = row["location"]?.integer, let length = row["length"]?.integer,
                      location >= 0, length >= 0, location <= 65_536, length <= 65_536 else { continue }
                drafts[id] = text; bases[id] = sha
                selections[id] = NSRange(location: Int(location), length: Int(length))
            }
            requiresDraftReview = !drafts.isEmpty
        }
    }

    public var hasDrafts: Bool { !drafts.isEmpty || isComposing }
    public var canType: Bool {
        active && !busy && !isComposing && !requiresDraftReview && read != nil && !hasPending
    }
    public var hasPending: Bool {
        if case .pending = state { return true }
        return false
    }
    public var canUndo: Bool { canType && !hasDrafts && lastChangeID != nil && !lastChangeWasUndo }
    public var canRedo: Bool { canType && !hasDrafts && lastChangeID != nil && lastChangeWasUndo }
    public var status: String {
        if busy { return AnyUIErrorText.text("מתבצעת פעולה…", "Working…") }
        if isComposing { return AnyUIErrorText.text("הקלדת טקסט", "Entering text") }
        if requiresDraftReview { return AnyUIErrorText.text("יש לבדוק את הטקסט המקומי לפני ההמשך", "Review the local text before continuing") }
        if hasDrafts { return AnyUIErrorText.text("טיוטה מקומית", "Local draft") }
        switch state {
        case .absent: return AnyUIErrorText.text("העריכה במסמך הזה עדיין לא הופעלה", "Editing has not been enabled for this document")
        case .current: return AnyUIErrorText.text("המסמך נבדק", "Document checked")
        case .pending: return AnyUIErrorText.text("השינוי עדיין לא אושר — יש לבדוק את המצב", "Change not yet confirmed — check status")
        case .conflict: return AnyUIErrorText.text("השינוי מתנגש עם הגרסה הנוכחית", "The change conflicts with the current version")
        case .verifiedProvisional: return AnyUIErrorText.text("השינוי אושר בגרסה שנבדקה", "Change confirmed in the checked version")
        }
    }

    func open() async throws -> AnyStructuralOperationState {
        let value = try await native.open()
        if let request = try await native.retainedPendingKeyboardRequest() { try restorePending(request) }
        accept(value); return value
    }

    func readBacklinks(epochCID: String, projectionSHA256: String) async throws -> AnyNativeBacklinksSnapshot {
        guard active, read?.epochCID == epochCID, read?.projectionSHA256 == projectionSHA256 else {
            throw AnyStructuralEditorError.staleInput
        }
        let backlinks = try await native.readBacklinks(epochCID: epochCID, projectionSHA256: projectionSHA256)
        guard active, read?.epochCID == epochCID, read?.projectionSHA256 == projectionSHA256 else {
            throw AnyStructuralEditorError.staleInput
        }
        return backlinks
    }

    func source(_ block: AnyStructuralBlock) -> String { drafts[block.id] ?? block.displayText }
    func selection(_ id: String) -> NSRange? { selections[id] }

    func preflightChange(blockID: String, text: String, selection: NSRange, composition: Bool = false) throws {
        guard active, !busy, !hasPending, !requiresDraftReview, let block = read?.block(blockID),
              block.supportsPlainKeyboard, text.utf8.count <= 65_536,
              !isComposing || composition else { throw AnyStructuralEditorError.unsupportedSelection("current input owner") }
        _ = try AnyInlineMarkdown(literal: text).sourceRange(for: selection)
        var next = drafts, nextBases = bases, nextSelections = selections
        next[blockID] = text; nextBases[blockID] = block.contentSHA256; nextSelections[blockID] = selection
        try validateDrafts(snapshot(next, bases: nextBases, selections: nextSelections))
    }

    func change(blockID: String, text: String, selection: NSRange, composition: Bool = false,
                notify: Bool = true) throws {
        try preflightChange(blockID: blockID, text: text, selection: selection, composition: composition)
        guard let block = read?.block(blockID) else { throw AnyStructuralEditorError.staleInput }
        // Recovery is retained before the new model draft is advertised.
        var next = drafts, nextBases = bases, nextSelections = selections
        next[blockID] = text; nextBases[blockID] = block.contentSHA256; nextSelections[blockID] = selection
        try retain(next, bases: nextBases, selections: nextSelections)
        drafts = next; bases = nextBases; selections = nextSelections
        revision &+= 1
        if notify { onChange?() }
    }

    func report(_ error: any Error) { message = AnyUIErrorText.describeStructural(error); onChange?() }
    func copyRetainedText() -> String {
        drafts.keys.sorted().map { drafts[$0]! }.joined(separator: "\n\n")
    }

    func beginComposition(blockID: String) -> Bool {
        guard canType, read?.block(blockID)?.supportsPlainKeyboard == true else { return false }
        isComposing = true; return true
    }
    func endComposition() { isComposing = false; onChange?() }

    func submit(blockID: String, action: AnyStructuralKeyboardAction, selection: NSRange) {
        guard canType, let read, let block = read.block(blockID) else { return }
        do {
            let index = read.blocks.firstIndex { $0.id == blockID }
            let previous = index.flatMap { $0 > 0 ? read.blocks[$0-1] : nil }
            let input = try AnyStructuralKeyboardInput(read: read, objectID: native.objectID, blockID: blockID,
                action: action, draft: source(block), selection: selection,
                previousDraft: action == .backspace ? previous.map(source) : nil,
                revision: revision, isComposing: isComposing)
            run { [native] in try await native.apply(input) }
        } catch { message = AnyUIErrorText.describeStructural(error); onChange?() }
    }

    func activate() { run { [native] in try await native.activate() } }
    func reconcile() { run { [native] in try await native.reconcile() } }
    func resume() { run { [native] in try await native.resumePending() } }
    func refresh() {
        guard !hasDrafts, !hasPending else { message = AnyUIErrorText.text("יש לבדוק את הטקסט המקומי לפני בדיקת שינויים במסמך.",
                "Review the local text before checking for document changes."); onChange?(); return }
        run { [native] in try await native.open() }
    }
    func undo(redo: Bool) {
        guard (redo ? canRedo : canUndo), let change = lastChangeID else { return }
        run { [native] in try await native.inverse(changeID: change, redo: redo) } after: { [weak self] value in
            if case .verifiedProvisional = value { self?.lastChangeWasUndo = !redo }
        }
    }

    /// An explicit review can continue a recovered draft only against the
    /// exact original content; changed source remains a conflict, never rebased.
    func approveRecoveredDrafts() {
        guard let read, !busy, !hasPending else { return }
        guard drafts.allSatisfy({ id, _ in read.block(id)?.contentSHA256 == bases[id] }) else {
            message = AnyUIErrorText.text("המסמך השתנה. יש להעתיק את הטקסט המקומי או לבדוק אותו לצד הגרסה הנוכחית.",
                "The document changed. Copy the local text or review it alongside the current version.")
            onChange?(); return
        }
        requiresDraftReview = false; onChange?()
    }

    func revoke() {
        guard active else { return }
        captureComposition?()
        active = false; task?.cancel(); onChange?()
    }
    func drain() async {
        revoke()
        await task?.value
        await native.revoke()
        task = nil
    }

    private func run(_ operation: @escaping @MainActor () async throws -> AnyStructuralOperationState,
                     after: (@MainActor (AnyStructuralOperationState) -> Void)? = nil) {
        guard active, !busy, !isComposing else { return }
        busy = true; message = nil; onChange?()
        task = Task { [weak self] in
            guard let self else { return }
            defer { busy = false; onChange?() }
            do {
                let value = try await operation()
                guard active, !Task.isCancelled else { return }
                let captured: AnyJSON?
                if case .verifiedProvisional(let operation, _, _, _, _) = value {
                    captured = try await native.retainedKeyboardRequest(operationID: operation)
                } else { captured = nil }
                guard active, !Task.isCancelled else { return }
                accept(value)
                if let captured { try reconcileCapturedDraft(captured, result: value) }
                after?(value)
            } catch {
                guard active else { return }
                message = AnyUIErrorText.describeStructural(error)
                // No automatic resend, new operation ID, or draft discard.
                if let pending = try? await native.retainedPendingOperation() {
                    state = .pending(operationID: pending, phase: "original input retained", read: read)
                }
            }
        }
    }

    private func accept(_ value: AnyStructuralOperationState) {
        state = value
        switch value {
        case .absent: read = nil
        case .current(let current): read = current
        case .pending(_, _, let current): read = current
        case .conflict(_, _, let current): read = current; requiresDraftReview = hasDrafts
        case .verifiedProvisional(_, let change, let current, _, _):
            read = current; lastChangeID = change; lastChangeWasUndo = false
        }
        if let read, drafts.contains(where: { id, _ in read.block(id)?.contentSHA256 != bases[id] }) {
            requiresDraftReview = true
        }
        onChange?()
    }

    private func restorePending(_ request: AnyJSON) throws {
        guard request["Contract"]?.string == AnyStructuralContract.keyboard else {
            throw AnyStructuralEditorError.invalidContract("retained input")
        }
        let id = try request.requireString("BlockID"), text = try request.requireString("DraftText")
        guard let location = request["SelectionUTF16"]?.integer,
              let length = request["SelectionLengthUTF16"]?.integer,
              location >= 0, length >= 0, location <= 65_536, length <= 65_536 else {
            throw AnyStructuralEditorError.invalidContract("retained selection")
        }
        var next = drafts, nextBases = bases, nextSelections = selections
        if next[id] == nil {
            next[id] = text; nextBases[id] = try request.requireString("ContentSHA256")
            nextSelections[id] = NSRange(location: Int(location), length: Int(length))
        }
        if request["Action"]?.string == "backspace" {
            let previousID = try request.requireString("PreviousID")
            if next[previousID] == nil {
                let previous = try request.requireString("PreviousDraftText")
                next[previousID] = previous; nextBases[previousID] = try request.requireString("PreviousContentSHA256")
                nextSelections[previousID] = NSRange(location: previous.utf16.count, length: 0)
            }
        }
        try retain(next, bases: nextBases, selections: nextSelections)
        drafts = next; bases = nextBases; selections = nextSelections
        requiresDraftReview = true
    }

    private func reconcileCapturedDraft(_ request: AnyJSON, result: AnyStructuralOperationState) throws {
        guard case .verifiedProvisional(_, _, let read, let focusID, let offset) = result else { return }
        guard try AnyStructuralKeyboardInput.matchesReadback(read, request: request, focusID: focusID) else {
            requiresDraftReview = !drafts.isEmpty
            message = AnyUIErrorText.text("השינוי נרשם, אבל הטקסט הנוכחי שונה. יש לבדוק את הגרסה הנוכחית לפני ההמשך.",
                "The change was recorded, but the current text is different. Review the current version before continuing.")
            return
        }
        var next = drafts, nextBases = bases, nextSelections = selections
        let touched = [(try request.requireString("BlockID"), try request.requireString("DraftText"),
                        try request.requireString("ContentSHA256"))]
            + (request["Action"]?.string == "backspace" ?
               [(try request.requireString("PreviousID"), try request.requireString("PreviousDraftText"),
                 try request.requireString("PreviousContentSHA256"))] : [])
        for (id, text, base) in touched {
            guard next[id]?.utf8.elementsEqual(text.utf8) == true, nextBases[id] == base else { continue }
            next.removeValue(forKey: id); nextBases.removeValue(forKey: id); nextSelections.removeValue(forKey: id)
        }
        // Untouched/newer drafts survive; storage succeeds before local discard.
        try retain(next, bases: nextBases, selections: nextSelections)
        drafts = next; bases = nextBases; selections = nextSelections
        requiresDraftReview = drafts.contains { id, _ in read.block(id)?.contentSHA256 != bases[id] }
        if !requiresDraftReview, let focusID, let offset { onFocus?(focusID, NSRange(location: offset, length: 0)) }
    }

    private func snapshot(_ drafts: [String: String], bases: [String: String], selections: [String: NSRange]) throws -> AnyJSON {
        guard drafts.count <= 2048 else { throw AnyStructuralEditorError.journalFull }
        return .object(["drafts": .array(drafts.keys.sorted().map { id in
            let range = selections[id] ?? .init(location: 0, length: 0)
            return .object(["id": .string(id), "text": .string(drafts[id]!),
                "contentSHA256": .string(bases[id] ?? ""),
                "location": .integer(Int64(range.location)), "length": .integer(Int64(range.length))])
        })])
    }

    private func retain(_ drafts: [String: String], bases: [String: String], selections: [String: NSRange]) throws {
        try retainDrafts(snapshot(drafts, bases: bases, selections: selections))
    }
}
#endif
