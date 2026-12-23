import Foundation
import SwiftUI
import Observation
import Factory
import Services
import AnytypeCore
import SwiftProtobuf
import PinkhaKit

enum PinkhaNativeFootnoteError: Error {
    case emptyBody, invalidSelection, wrongDocument, nestedFootnote
    case saveUnconfirmed, referenceUnresolved, noteUnavailable
}

/// Only immutable native projections cross this task boundary. Native reads,
/// writes and authorization remain with the original MainActor owner.
enum PinkhaNativeFootnoteProjection {
    nonisolated static func make(_ snapshot: PinkhaDocumentExportSnapshot) async throws -> PinkhaFootnoteProjection {
        try Task.checkCancellation()
        let work = Task.detached(priority: .userInitiated) {
            try Task.checkCancellation()
            let result = try PinkhaFootnoteProjection(snapshot: snapshot)
            try Task.checkCancellation()
            return result
        }
        return try await withTaskCancellationHandler {
            let result = try await work.value
            try Task.checkCancellation()
            return result
        } onCancel: {
            work.cancel()
        }
    }
}

/// Native note bodies remain ordinary text blocks. Only the existing canonical
/// anchor marker is attached; the projection owns ordering and numbering.
@MainActor
@Observable
final class PinkhaNativeFootnotesController {
    @ObservationIgnored @Injected(\.blockService) private var blocks: any BlockServiceProtocol
    @ObservationIgnored @Injected(\.objectLifecycleService) private var lifecycle: any ObjectLifecycleServiceProtocol

    let objectID: String
    let spaceID: String
    private(set) var projection: PinkhaFootnoteProjection?
    private(set) var isSaving = false
    private(set) var lastCreatedBlockID: String?
    private(set) var hasUnconfirmedSave = false

    @ObservationIgnored private let snapshot: @MainActor () async throws -> PinkhaDocumentExportSnapshot
    @ObservationIgnored private let createAnchor: @MainActor () async throws -> PinkhaSemanticTextAnchor
    @ObservationIgnored private let selectedBlockID: @MainActor () -> String?
    @ObservationIgnored private let navigate: @MainActor (String) -> Void
    @ObservationIgnored private let navigateReference: (@MainActor (PinkhaSemanticTextAnchor, String) -> Void)?
    @ObservationIgnored private let authorize: @MainActor () throws -> Void
    @ObservationIgnored private weak var nativeOwner: EditorDocumentWriteOwner?
    @ObservationIgnored private var pendingCreation: PendingCreation?

    private struct PendingCreation {
        let blockID: String
        let body: String
        let anchor: PinkhaSemanticTextAnchor
    }

    init(objectID: String, spaceID: String,
         snapshot: @escaping @MainActor () async throws -> PinkhaDocumentExportSnapshot,
         createAnchor: @escaping @MainActor () async throws -> PinkhaSemanticTextAnchor,
         selectedBlockID: @escaping @MainActor () -> String?,
         navigate: @escaping @MainActor (String) -> Void,
         authorize: @escaping @MainActor () throws -> Void,
         navigateReference: (@MainActor (PinkhaSemanticTextAnchor, String) -> Void)? = nil,
         nativeOwner: EditorDocumentWriteOwner? = nil) {
        self.objectID = objectID; self.spaceID = spaceID
        self.snapshot = snapshot; self.createAnchor = createAnchor
        self.selectedBlockID = selectedBlockID; self.navigate = navigate
        self.authorize = authorize; self.navigateReference = navigateReference
        self.nativeOwner = nativeOwner
    }

    var entries: [PinkhaFootnoteProjection.Entry] { projection?.entries ?? [] }
    var issues: [PinkhaFootnoteProjection.Issue] { projection?.issues ?? [] }

    func refresh() async throws {
        let value = try await currentSnapshot()
        try Task.checkCancellation()
        projection = try await project(value)
    }

    @discardableResult
    func add(body: String) async throws -> PinkhaFootnoteProjection.Entry {
        guard !isSaving, !hasUnconfirmedSave else { throw PinkhaNativeFootnoteError.saveUnconfirmed }
        guard !body.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              body.utf16.count <= 65_536 else { throw PinkhaNativeFootnoteError.emptyBody }
        try authorize()
        guard let selected = selectedBlockID() else { throw PinkhaNativeFootnoteError.invalidSelection }
        let owner = try requiredNativeOwner()
        isSaving = true
        defer { isSaving = false }
        let entry = try await owner.performMutation(contextId: objectID) { @MainActor [self] in
            try await addWithOriginalOwner(body: body, selected: selected)
        }
        // The owner performs its final lifetime/dispatch acknowledgement after
        // the closure returns. Keep the uncertain receipt until that also succeeds.
        try owner.validateOwnership()
        try authorize()
        pendingCreation = nil
        hasUnconfirmedSave = false
        return entry
    }

    private func addWithOriginalOwner(body: String, selected: String) async throws -> PinkhaFootnoteProjection.Entry {
        let initial = try await currentSnapshot()
        let initialProjection = try await project(initial)
        guard initial.blocks.contains(where: { $0.id == selected }) else {
            throw PinkhaNativeFootnoteError.invalidSelection
        }
        guard !initialProjection.bodyBlockIDs.contains(selected) else { throw PinkhaNativeFootnoteError.nestedFootnote }
        try Task.checkCancellation()
        try authorize()
        // The native anchor coordinator owns the actual link marks and their Undo.
        let anchor = try await createAnchor()
        guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else { throw PinkhaNativeFootnoteError.wrongDocument }
        let anchored = try await currentSnapshot()
        let anchoredProjection = try await project(anchored)
        guard !anchoredProjection.entries.contains(where: { $0.anchor == anchor }),
              !anchoredProjection.issues.contains(where: { $0.anchor == anchor }) else {
            throw PinkhaNativeFootnoteError.nestedFootnote
        }
        let referenceBlocks = anchored.blocks.filter { !anchoredProjection.bodyBlockIDs.contains($0.id) }
        guard case .resolved = try PinkhaSemanticTextAnchorResolver.resolve(anchor,
            spaceID: spaceID, objectID: objectID,
            blocks: referenceBlocks.map { .init(id: $0.id, content: $0.text) }) else {
            throw PinkhaNativeFootnoteError.referenceUnresolved
        }

        let target = try await blocks.lastBlockId(from: objectID, spaceId: spaceID)
        try Task.checkCancellation()
        try authorize()
        let requestedID = UUID().uuidString
        let info = BlockInformation.empty(id: requestedID, content: .text(.plain(body, contentType: .text)))
            .addFields([PinkhaFootnoteMetadata.key: Google_Protobuf_Value(stringValue: anchor.markerString)])
        // Attach the marker before the single native block-create operation.
        // An uncertain write is checked in place; the UI never silently creates a second note.
        pendingCreation = PendingCreation(blockID: requestedID, body: body, anchor: anchor)
        lastCreatedBlockID = requestedID
        hasUnconfirmedSave = true
        let createdID = try await blocks.add(contextId: objectID, targetId: target, info: info, position: .bottom)
        guard !createdID.isEmpty else { throw PinkhaNativeFootnoteError.saveUnconfirmed }
        pendingCreation = PendingCreation(blockID: createdID, body: body, anchor: anchor)
        lastCreatedBlockID = createdID
        return try await confirmPendingCreation()
    }

    /// Read-only reconciliation after a failed response or a delayed native snapshot.
    /// It does not retry the native create operation.
    @discardableResult
    func checkPendingSave() async throws -> PinkhaFootnoteProjection.Entry {
        guard !isSaving else { throw PinkhaNativeFootnoteError.saveUnconfirmed }
        let owner = try requiredNativeOwner()
        isSaving = true
        defer { isSaving = false }
        let entry = try await confirmPendingCreation()
        try owner.validateOwnership()
        try authorize()
        pendingCreation = nil
        hasUnconfirmedSave = false
        return entry
    }

    func openBody(blockID: String,
                  willNavigate: @MainActor () throws -> Void = {}) async throws {
        let current = try await currentSnapshot()
        guard current.blocks.contains(where: { $0.id == blockID }) else { throw PinkhaNativeFootnoteError.noteUnavailable }
        try Task.checkCancellation()
        _ = try requiredNativeOwner()
        try willNavigate()
        navigate(blockID)
    }

    func returnToReference(anchor: PinkhaSemanticTextAnchor,
                           willNavigate: @MainActor () throws -> Void = {}) async throws {
        let value = try await currentSnapshot()
        let current = try await project(value)
        projection = current
        guard let entry = current.entries.first(where: { $0.anchor == anchor }),
              let body = entry.bodyBlocks.first, let navigateReference else {
            throw PinkhaNativeFootnoteError.referenceUnresolved
        }
        try Task.checkCancellation()
        _ = try requiredNativeOwner()
        try willNavigate()
        // The original host resolves the canonical anchor afresh and carries
        // its actual source text/range together through rendered selection.
        navigateReference(anchor, body.id)
    }

    private func confirmPendingCreation() async throws -> PinkhaFootnoteProjection.Entry {
        guard let pending = pendingCreation else { throw PinkhaNativeFootnoteError.saveUnconfirmed }
        // The host's authorization checks captured account, Space, object and write permissions.
        // Recheck before native readback too, so a dismissed or changed account cannot receive stale state.
        try authorize()
        let owner = try requiredNativeOwner()
        let native = try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                                rpcNames: ["ObjectShow"]) { @MainActor [self] in
            try await lifecycle.openForPreview(contextId: objectID, spaceId: spaceID)
        }
        guard native.rootID == objectID,
              let block = native.blocks.first(where: { $0.id == pending.blockID }),
              case .text(let text) = block.content,
              text.text.utf8.elementsEqual(pending.body.utf8),
              let storedMarker = block.fields.fields[PinkhaFootnoteMetadata.key]?.stringValue,
              storedMarker.utf8.elementsEqual(pending.anchor.markerString.utf8) else {
            throw PinkhaNativeFootnoteError.saveUnconfirmed
        }
        let value = try await currentSnapshot()
        let refreshed = try await project(value)
        projection = refreshed
        guard let entry = refreshed.entries.first(where: {
            $0.anchor == pending.anchor && $0.bodyBlocks.contains(where: { $0.id == pending.blockID })
        }) else { throw PinkhaNativeFootnoteError.saveUnconfirmed }
        return entry
    }

    private func currentSnapshot() async throws -> PinkhaDocumentExportSnapshot {
        let value = try await snapshot()
        try Task.checkCancellation()
        guard value.spaceID == spaceID, value.objectID == objectID else { throw PinkhaNativeFootnoteError.wrongDocument }
        return try value.validated(requireExportable: false)
    }

    private func requiredNativeOwner() throws -> EditorDocumentWriteOwner {
        guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
        try nativeOwner.validateOwnership()
        return nativeOwner
    }

    private func project(_ value: PinkhaDocumentExportSnapshot) async throws -> PinkhaFootnoteProjection {
        let owner = try requiredNativeOwner()
        guard value.objectID.utf8.elementsEqual(objectID.utf8), value.spaceID.utf8.elementsEqual(spaceID.utf8) else {
            throw PinkhaNativeFootnoteError.wrongDocument
        }
        let result = try await PinkhaNativeFootnoteProjection.make(value)
        try Task.checkCancellation()
        guard nativeOwner === owner else { throw EditorDocumentWriteError.rejected(.documentChanged) }
        try owner.validateOwnership()
        return result
    }
}

/// Editing and deletion open the original note block. Its original editor owns
/// rich text, split/merge/move/delete, history and Undo.
struct PinkhaNativeFootnotesView: View {
    let model: PinkhaNativeFootnotesController
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var draft = PinkhaFootnoteDraft()
    @State private var message: String?
    @State private var lastNumber: Int?
    @State private var navigationTask: Task<Void, Never>?
    @State private var navigationGeneration: UInt64 = 0
    @State private var navigationHandoff: UInt64?
    @State private var isPresented = false
    @FocusState private var isDraftFocused: Bool

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: title("הערות שוליים", "Footnotes"), closeTitle: title("סגור", "Close"),
                              closeIdentifier: "pinkha.footnotes.close", isCloseDisabled: isBusy) {
                guard !isBusy else { return }
                cancelNavigation(); dismiss()
            } trailing: {
                PinkhaSheetRefreshButton(accessibilityTitle: title("רענן הערות", "Refresh footnotes"),
                                         accessibilityIdentifier: "pinkha.footnotes.refresh",
                                         isLoading: isBusy) {
                    cancelNavigation(); Task { await refresh() }
                }
                .disabled(isBusy)
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    if let message { PinkhaSheetMessage(text: message) }
                    composer
                    SectionHeaderView(title: title("הערות שוליים", "Footnotes"))
                    if model.entries.isEmpty && model.issues.isEmpty {
                        PinkhaSheetMessage(text: title("אין הערות שוליים במסמך", "This document has no footnotes"))
                    }
                    ForEach(model.entries, id: \.anchor.id) { entryRow($0) }
                    if !model.issues.isEmpty {
                        SectionHeaderView(title: title("הערות הדורשות בדיקה", "Notes needing review"))
                        ForEach(model.issues, id: \.anchor.id) { issueRow($0) }
                    }
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 20)
            }
            .scrollIndicators(.never)
            .refreshable {
                guard !isBusy else { return }
                cancelNavigation(); await refresh()
            }
        }
        .background(Color.Background.secondary)
        .task { isPresented = true; await refresh() }
        .onChange(of: draft.text) { _, _ in
            if navigationHandoff == nil { cancelNavigation() }
        }
        .onDisappear {
            isPresented = false
            // Only the already-validated synchronous handoff is now owned
            // by the parent's actual dismissal/navigation generation.
            if navigationHandoff != navigationGeneration { cancelNavigation() }
        }
        .interactiveDismissDisabled(isBusy)
    }

    @ViewBuilder
    private var composer: some View {
        SectionHeaderView(title: title("הוסף הערת שוליים לבחירה", "Add a footnote to the selection"),
                          increasedTopPadding: false)
        TextEditor(text: $draft.text)
            .font(AnytypeFontBuilder.font(anytypeFont: .bodyRegular))
            .foregroundStyle(Color.Text.primary)
            .scrollContentBackground(.hidden)
            .frame(minHeight: 100)
            .focused($isDraftFocused)
            .accessibilityLabel(title("תוכן ההערה", "Footnote text"))
            .accessibilityIdentifier("pinkha.footnotes.body")
            .pinkhaFramedInput(isFocused: isDraftFocused)
        StandardButton(title("שמור הערת שוליים", "Save footnote"), inProgress: isBusy, style: .primaryMedium) {
            addNote()
        }
        .disabled(isBusy || model.hasUnconfirmedSave || draft.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        .accessibilityIdentifier("pinkha.footnotes.create")
        .padding(.top, 12)
        if model.hasUnconfirmedSave {
            StandardButton(title("בדוק את השמירה הקודמת", "Check the previous save"), style: .secondaryMedium) {
                checkPreviousSave()
            }
            .disabled(isBusy)
            .padding(.top, 8)
        }
        if let lastNumber {
            PinkhaSheetMessage(text: title("נשמרה הערה \(lastNumber)", "Footnote \(lastNumber) saved"))
        }
    }

    private func entryRow(_ entry: PinkhaFootnoteProjection.Entry) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            AnytypeText("\(entry.number). " + entry.bodyBlocks.map(\.text.text).joined(separator: "\n"),
                        style: .bodyRegular)
                .foregroundStyle(Color.Text.primary)
                .textSelection(.enabled)
            HStack(spacing: 8) {
                if let first = entry.bodyBlocks.first {
                    StandardButton(title("ערוך בעורך", "Edit in document"), style: .secondarySmall) { openBody(first.id) }
                }
                StandardButton(title("חזור להפניה", "Return to reference"), style: .secondarySmall) {
                    runNavigation { willNavigate in
                        try await model.returnToReference(anchor: entry.anchor, willNavigate: willNavigate)
                    }
                }
            }
            .disabled(isBusy)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 12)
        .newDivider()
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.footnotes.note.\(entry.anchor.id.uuidString)")
    }

    private func issueRow(_ issue: PinkhaFootnoteProjection.Issue) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                Image(asset: .X18.attention)
                    .foregroundStyle(Color.Control.secondary)
                AnytypeText(issueTitle(issue.reason), style: .uxTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
            }
            AnytypeText(title("הגוף המקורי נשמר. אפשר לפתוח אותו, או לשחזר את ההפניה באמצעות ביטול בעורך.",
                              "The original note body is preserved. Open it, or restore its reference with Undo in the editor."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            ForEach(issue.bodyBlockIDs, id: \.self) { blockID in
                StandardButton(title("פתח את ההערה", "Open note"), style: .secondarySmall) { openBody(blockID) }
                    .disabled(isBusy)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 12)
        .newDivider()
    }

    private var isBusy: Bool { draft.isSubmitting || model.isSaving }
    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ he: String, _ en: String) -> String { isHebrew ? he : en }

    private func refresh() async {
        do { try await model.refresh(); message = nil }
        catch is CancellationError { return }
        catch { show(error) }
    }

    private func addNote() {
        guard !model.isSaving, !model.hasUnconfirmedSave else { return }
        let submittedBody = draft.text
        guard let submission = draft.beginSave() else { return }
        cancelNavigation()
        message = nil; lastNumber = nil
        Task { @MainActor in
            do {
                let entry = try await model.add(body: submittedBody)
                guard draft.finish(submission, acknowledged: true) else { return }
                lastNumber = entry.number; message = nil
            } catch {
                guard draft.finish(submission, acknowledged: false) else { return }
                show(error)
            }
        }
    }

    private func checkPreviousSave() {
        guard !model.isSaving, model.hasUnconfirmedSave,
              let submission = draft.beginConfirmation() else { return }
        cancelNavigation()
        message = nil
        Task { @MainActor in
            do {
                let entry = try await model.checkPendingSave()
                guard draft.finish(submission, acknowledged: true) else { return }
                lastNumber = entry.number; message = nil
            } catch {
                guard draft.finish(submission, acknowledged: false) else { return }
                show(error)
            }
        }
    }

    private func openBody(_ blockID: String) {
        runNavigation { willNavigate in
            try await model.openBody(blockID: blockID, willNavigate: willNavigate)
        }
    }

    private func cancelNavigation() {
        navigationTask?.cancel(); navigationTask = nil
        navigationGeneration &+= 1; navigationHandoff = nil
    }

    private func runNavigation(
        _ action: @escaping @MainActor (@escaping @MainActor () throws -> Void) async throws -> Void
    ) {
        guard !isBusy else { return }
        cancelNavigation()
        guard isPresented else { return }
        let requested = navigationGeneration
        navigationTask = Task { @MainActor in
            defer { if navigationGeneration == requested { navigationTask = nil } }
            do {
                try await action {
                    try Task.checkCancellation()
                    guard isPresented, navigationGeneration == requested else { throw CancellationError() }
                    navigationHandoff = requested
                }
                // The host owns dismissal after handoff. Dismissing here again
                // could close a newer presentation instead of the origin sheet.
            } catch is CancellationError {
                return
            } catch {
                guard isPresented, navigationGeneration == requested else { return }
                navigationHandoff = nil
                show(error)
            }
        }
    }

    private func issueTitle(_ reason: PinkhaFootnoteProjection.Issue.Reason) -> String {
        switch reason {
        case .missingAnchor: title("ההפניה אינה קיימת כעת", "Reference is currently missing")
        case .ambiguousAnchor: title("ההפניה אינה חד־משמעית", "Reference is ambiguous")
        case .emptyNote: title("תוכן ההערה ריק", "Note body is empty")
        case .nestedFootnote: title("נמצאה הפניה בתוך הערה", "A reference is nested inside a note")
        }
    }

    private func show(_ error: Error) {
        switch error {
        case PinkhaNativeFootnoteError.invalidSelection:
            message = title("בחר טקסט במסמך ופתח שוב את הערות השוליים.", "Select text in the document and reopen Footnotes.")
        case PinkhaNativeFootnoteError.nestedFootnote:
            message = title("בחר טקסט בגוף המסמך עבור הפניה חדשה.", "Select text in the document body for a new reference.")
        case PinkhaNativeFootnoteError.saveUnconfirmed:
            message = title("השמירה עדיין לא אומתה. בדוק את השמירה הקודמת לפני יצירת הערה נוספת.",
                            "The save is not yet verified. Check the previous save before creating another note.")
        case PinkhaNativeFootnoteError.referenceUnresolved:
            message = title("לא ניתן לאתר כרגע את ההפניה המדויקת. גוף ההערה נשמר.",
                            "The exact reference could not be located. The note body is preserved.")
        default:
            message = title("לא ניתן להשלים את הפעולה כרגע. הטקסט נשמר בטופס והבלוקים הקיימים נשמרים במסמך.",
                            "The action could not finish. Your form text and existing document blocks are preserved.")
        }
    }
}
